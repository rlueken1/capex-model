"""Audit of the operating-reserve block (formulation 7.3.7, 7.3.10): its own reading of the reserve tables, the primal in
audit shapes, the rent terms the certificates add and the `reserves.*` health checks.

Data are resolved here from the case tables with this module's own code (A7); no matrix coefficient is read. The `as
built` legs (the `res_req` RHS, the bound of the deepest step, the `res_q` costs) are the only reads of the LP's own data;
the dual of a ramp limit written as a bound is found by the finite bound of its column."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from ..data import Case
from ..reserves import outputs as reserve_outputs
from .solved import Solved

if TYPE_CHECKING:
    from .report import Audit

RAMP_LIMIT_GEN, RAMP_LIMIT_STORAGE = 1.0, 2.0       # rr x tau from which the ramp row is omitted (formulation 7.3.5)
MONEY_REL = 1e-9
PROXY_KEY = "reserves.online_proxy"                   # formulation 7.3.13
TIEBREAK_KEY, TIEBREAK_DEFAULT = "reserves.tiebreak_eps", 0.01                # formulation 7.3.16 B
GRADE_TOP = 1.5                                      # eps_bar / eps_0
GRADE_REL, TIEBREAK_REL, PENALTY_SHARE = 1e-12, 1e-9, 1e-3


@dataclass(frozen=True)
class Data:
    """K products, A areas, S steps, R resources (generators then storage), over (P, T) hours."""
    products: tuple[str, ...]
    areas: tuple[str, ...]
    tau: np.ndarray          # (K,) min
    sigma: np.ndarray        # (K,) h
    nests: np.ndarray        # (K,K) [k', k]: an award of k' counts toward k
    in_area: np.ndarray      # (A,Z)
    has_req: np.ndarray      # (K,A)
    requirement: np.ndarray  # (K,A,P,T) R, MW
    width: np.ndarray        # (K,A,S,P,T) Delta, MW
    penalty: np.ndarray      # (K,A,S) $/MWh, base dollars
    n_steps: np.ndarray      # (K,A)
    eligible: np.ndarray     # (R,K)
    ramp: np.ndarray         # (R,) 1/min
    zone: np.ndarray         # (R,)
    eps0: float              # $/MW per h
    eps: np.ndarray          # (R,K) tie-break cost of an award, $/MW per h (0 where not eligible)
    proxy: bool              # reserves.online_proxy (formulation 7.3.13)
    online: np.ndarray       # (R,) bool: thermal units whose awards are tied to their output (m > 0 under the proxy)
    h: np.ndarray            # (R,) h = 1/m - 1, MW of award per MW of output (0 where not `online`)

    @property
    def top(self) -> np.ndarray:
        """R_bar (K,A,P,T)."""
        return self.width.sum(axis=2)

    def effective(self, values: np.ndarray) -> np.ndarray:
        """Per-requirement values (K,A,...) as per-award values (K',Z,...): sum_k N_{k'k} v_{k,a_k(z)}."""
        mine = values * self.has_req.reshape(*self.has_req.shape, *[1] * (values.ndim - 2))
        return np.einsum("jk,az,ka...->jz...", self.nests.astype(float), self.in_area.astype(float), mine)

    def counted(self, awards: np.ndarray) -> np.ndarray:
        """(R,K',...) awards counted toward each requirement: (K,A,...)."""
        return np.einsum("jk,ar,rj...->ka...", self.nests.astype(float), self.in_area[:, self.zone].astype(float), awards)


def _nests(table: pd.DataFrame, products: tuple[str, ...]) -> np.ndarray:
    below = {r.product_id: [n.strip() for n in str(r.nests_into).split(";") if n.strip() and n.strip() != "nan"]
             for r in table.itertuples()}

    def reached(start: str) -> set[str]:
        seen, todo = {start}, [start]
        while todo:
            for name in below[todo.pop()]:
                if name not in seen:
                    seen.add(name)
                    todo.append(name)
        return seen
    return np.array([[k in reached(j) for k in products] for j in products], bool)


def _series(case: Case, req: pd.DataFrame, column: str, products: tuple, areas: tuple) -> np.ndarray:
    """(K,A,P,T) of an hourly requirement column, each period read from the source block it carries."""
    wide = req.pivot_table(index=["product_id", "reserve_area"], columns=["period_id", "t"], values=column)
    source = case.tables["periods"]
    ids = source.loc[source["rep_kind"] != "remainder", "period_id"].to_numpy()[case.ts.rep_block]
    hours = sorted(req["t"].unique())
    at = wide.columns.get_indexer(pd.MultiIndex.from_product([ids, hours]))
    if (at < 0).any():
        raise KeyError(f"reserve_requirements: {column} lacks hours of a source block")
    out = np.zeros((len(products), len(areas), len(ids), len(hours)))
    for (product, area), row in zip(wide.index, wide.to_numpy()):
        out[products.index(product), areas.index(area)] = row[at].reshape(len(ids), len(hours))
    return out


def _grades(eps0: float, eligible: np.ndarray, in_area: np.ndarray, has_req: np.ndarray, zone: np.ndarray) -> np.ndarray:
    """eps_{r,k} by counting each provider's place in the list of its product and area (formulation 7.3.16 B.2)."""
    out = np.zeros(eligible.shape)
    for k in range(eligible.shape[1]):
        for area in in_area[has_req[k]]:
            mine = [r for r in range(len(zone)) if eligible[r, k] and area[zone[r]]]
            for n, r in enumerate(mine):
                out[r, k] = eps0 + eps0 * (n + k / eligible.shape[1]) / (2 * len(mine))
    return out


def data(case: Case) -> Data:
    tables, gen, st = case.tables, case.gen, case.storage
    catalog = tables["reserve_products"]
    chosen = case.switches.get("reserves.products", list(catalog["product_id"]))
    selected = catalog[catalog["product_id"].isin(chosen)]
    products = tuple(selected["product_id"])
    req = tables["reserve_requirements"]
    req = req[req["product_id"].isin(products)]
    members = tables["reserve_areas"]
    pairs = set(req[["product_id", "reserve_area"]].drop_duplicates().itertuples(index=False, name=None))
    required = {a for _, a in pairs}
    areas = tuple(a for a in dict.fromkeys(members["reserve_area"]) if a in required)
    in_area = np.array([[z in set(members.loc[members["reserve_area"] == a, "zone"]) for z in case.zones] for a in areas])
    has_req = np.array([[(k, a) in pairs for a in areas] for k in products])
    area_demand = np.einsum("az,zpt->apt", in_area.astype(float), case.demand)
    requirement = (_series(case, req, "load_frac", products, areas) * area_demand[None]
                   + _series(case, req, "requirement_mw", products, areas))

    curve = tables["ordc_curve"]
    if "reserves.curve" in case.switches:
        curve = curve[curve["curve_id"].astype(str) == str(case.switches["reserves.curve"])]
    curve = curve[curve["product_id"].isin(products)]
    deflator = tables["deflator"].set_index("year")["gdp_deflator_index"]
    price = curve["penalty_usd_mwh"] * deflator[case.base_dollar_year] / deflator.loc[curve["dollar_year"]].to_numpy()
    n_max = int(curve["step_s"].max())
    alpha, penalty = np.zeros((2, len(products), len(areas), n_max))
    n_steps = np.zeros(has_req.shape, int)
    for row, value in zip(curve.itertuples(), price):
        if row.reserve_area not in areas:
            continue
        ix = products.index(row.product_id), areas.index(row.reserve_area), int(row.step_s) - 1
        alpha[ix], penalty[ix] = row.width_req_frac, value
        n_steps[ix[:2]] = max(n_steps[ix[:2]], ix[2] + 1)

    ids = [*gen.ids, *st.ids]
    zone = np.r_[gen.zone, st.zone]
    table = case.lp_tables["reserve_eligibility"].set_index(["resource_id", "product_id"])
    reachable = (in_area.T[zone].astype(int) @ has_req.T.astype(int)) > 0
    eligible = np.array([[table.loc[(r, k), "eligible"] == 1 for k in products] for r in ids]) & reachable
    ramp = np.array([table.loc[(r, products[int(np.argmax(e))]), "ramp_frac_min"] if e.any() else 0.0
                     for r, e in zip(ids, eligible)], float)
    proxy = case.switches.get(PROXY_KEY) in ("on", True)
    share = np.array([table.loc[(r, products[int(np.argmax(e))]), "min_load_frac"] if proxy and e.any() and kind == "TH" else 0.0
                      for r, e, kind in zip(gen.ids, eligible, gen.kind)] + [0.0] * len(st.ids), float)
    online = share > 0
    eps0 = float(case.switches.get(TIEBREAK_KEY, TIEBREAK_DEFAULT))
    return Data(products, areas, selected["response_time_min"].to_numpy(float), selected["sustain_h"].to_numpy(float),
                _nests(catalog, products), in_area, has_req, requirement * has_req[:, :, None, None],
                alpha[:, :, :, None, None] * requirement[:, :, None], penalty, n_steps, eligible, ramp, zone,
                eps0, _grades(eps0, eligible, in_area, has_req, zone), proxy, online,
                np.divide(1.0 - share, share, out=np.zeros(len(share)), where=online))


# ------------------------------------------------------------------------------------------------ rent terms (7.3.7)
def ramp_dual(sv: Solved) -> np.ndarray:
    """Raw dual (<= 0) of every ramp limit, (R,K,P,T): of the row `res_ramp`, or the reduced cost of the award column that
    carries the limit as its upper bound (formulation 7.3.16 C); 0 where the limit is not written."""
    bounded = np.isfinite(sv.lp.cols["res_q"].view(sv.col_hi)) & _present(sv, "res_q")
    return sv.row_dual("res_ramp") + np.where(bounded, np.minimum(sv.col_dual("res_q"), 0.0), 0.0)


def ramp_rent(sv: Solved) -> np.ndarray:
    """sum_tau rr tau x (-y of `res_ramp`, row or bound): the ramp part of a resource's rent per MW of capacity, (R,P,T)."""
    d = sv.reserve_data
    weight = (d.ramp[:, None] * d.tau[None, :])[:, :, None, None]
    return -(ramp_dual(sv) * weight).sum(axis=1)


def storage_row(sv: Solved, name: str) -> np.ndarray:
    """A storage row family of the block over all storage resources, (S,P,T); 0 where the row does not exist."""
    out = np.zeros(sv.var("soc").shape)
    block = sv.lp.rows.get(name)
    if block is not None and block.size:
        ix = [list(sv.case.storage.ids).index(r) for r in block.ids[0]]
        out[ix] = sv.row_dual(name)
    return out


def online_rent(sv: Solved) -> np.ndarray:
    """nu = -y / w of `res_online`, $/MW per h, (R,P,T); 0 where the row does not exist (formulation 7.3.13)."""
    out = np.zeros((len(sv.reserve_data.h), *sv.var("g").shape[1:]))
    block = sv.lp.rows.get("res_online")
    if block is not None and block.size:
        out[[list(sv.case.gen.ids).index(r) for r in block.ids[0]]] = -sv.row_dual("res_online") / sv.case.w[None, :, None]
    return out


def revenue(sv: Solved) -> np.ndarray:
    """sum w lambda_eff q per resource, $/yr."""
    d = sv.reserve_data
    paid = sv.reserve_prices.clearing[:, d.zone].swapaxes(0, 1)
    return (sv.case.w[None, None, :, None] * paid * sv.var("res_q")).sum(axis=(1, 2, 3))


def tiebreak_cost(sv: Solved) -> np.ndarray:
    """sum w eps q per resource, $/yr (formulation 7.3.16 B.4)."""
    return (sv.case.w[:, None] * sv.reserve_data.eps[:, :, None, None] * sv.var("res_q")).sum(axis=(1, 2, 3))


def net_price(d: Data, lam: np.ndarray) -> np.ndarray:
    """lambda_net_{r,k} = lambda_eff_k - eps_{r,k} at the resource's zone, (R,K,P,T)."""
    return d.effective(lam)[:, d.zone].swapaxes(0, 1) - d.eps[:, :, None, None]


def market_terms(sv: Solved) -> dict[str, float]:
    """The two C6 terms: reserve value sum w lambda R_bar and the rent of the bounded ORDC steps."""
    d, w = sv.reserve_data, sv.case.w[None, None, :, None]
    lam = sv.reserve_prices.requirement
    short = sv.var("res_short")
    bounded = np.arange(short.shape[2])[None, None, :] < d.n_steps[:, :, None] - 1
    rent = np.maximum(0.0, lam[:, :, None] - d.penalty[..., None, None]) * short * bounded[..., None, None]
    return {"reserve_value": float((w * lam * d.top).sum()), "ordc_step_rent": float((w[:, :, None] * rent).sum())}


# ------------------------------------------------------------------------------------------------ primal
@dataclass(frozen=True)
class Primal:
    """The solved block and the unit states it shares capacity with, (R or S, P, T)."""
    d: Data
    q: np.ndarray            # (R,K,P,T)
    short: np.ndarray        # (K,A,S,P,T)
    lam: np.ndarray          # (K,A,P,T)
    g: np.ndarray            # (G,P,T)
    ch: np.ndarray           # (S,P,T)
    dis: np.ndarray
    soc: np.ndarray
    icap: np.ndarray         # (R,) K or P, MW
    cap: np.ndarray          # (R,P,T) A K or P
    tol_q: np.ndarray        # (R,)


def primal(sv: Solved, d: Data) -> Primal:
    gen, st, t = sv.case.gen, sv.case.storage, sv.case.tolerances
    icap = np.r_[gen.k0 + sv.var("x"), st.p0 + sv.var("xP")]
    g = sv.var("g")
    cap = np.concatenate([gen.avail * icap[:len(gen.ids), None, None],
                          np.broadcast_to(icap[len(gen.ids):, None, None], (len(st.ids), *g.shape[1:]))])
    return Primal(d, sv.var("res_q"), sv.var("res_short"), sv.reserve_prices.requirement, g, sv.var("ch"), sv.var("dis"),
                  sv.var("soc"), icap, cap, np.maximum(t.tol_q_abs_mw, t.tol_q_rel * icap))


def ramp_excess(p: Primal) -> np.ndarray:
    """sum_{tau_k' <= tau_k} q - rr tau_k K, (R,K,P,T), for every product's tau, also where the row is omitted."""
    d = p.d
    within = (d.tau[None, :] <= d.tau[:, None]).astype(float)                   # [k, k']
    used = np.einsum("kj,rjpt->rkpt", within, p.q)
    return used - (d.ramp * p.icap)[:, None, None, None] * d.tau[None, :, None, None]


def ramp_rows(d: Data, n_gen: int) -> np.ndarray:
    """(R,K): the eligible response times whose ramp row is written."""
    limit = np.where(np.arange(len(d.ramp)) < n_gen, RAMP_LIMIT_GEN, RAMP_LIMIT_STORAGE)
    return d.eligible & (d.ramp[:, None] * d.tau[None, :] < limit[:, None])


# ------------------------------------------------------------------------------------------------ health checks
def price_tol(sv: Solved, price: np.ndarray) -> np.ndarray:
    t = sv.case.tolerances
    return np.maximum(t.tol_pi_abs, t.tol_pi_rel * np.abs(price))


def _present(sv: Solved, name: str) -> np.ndarray:
    """Which members of a column family exist."""
    block = sv.lp.cols[name]
    return block.view(np.ones(block.offset + block.size, bool))


def _balance(sv: Solved, p: Primal) -> float:
    d, has = p.d, p.d.has_req[:, :, None, None]
    total = d.counted(p.q) + p.short.sum(axis=2)
    bounded = np.arange(p.short.shape[2])[None, None, :] < d.n_steps[:, :, None] - 1
    built = sv.lp.rows["res_req"].view(sv.row_lo)
    legs = (np.maximum(d.top - total, 0.0), np.abs(built - d.top),
            np.maximum(p.short - d.width, 0.0) * bounded[..., None, None],
            np.where(p.lam > price_tol(sv, p.lam), np.maximum(total - d.top, 0.0), 0.0))
    return float(max((np.where(has if v.ndim == 4 else has[:, :, None], v, 0.0)).max(initial=0.0) for v in legs))


def _headroom(sv: Solved, p: Primal) -> float:
    n = len(sv.case.gen.ids)
    used = p.q.sum(axis=1)
    used = used + np.concatenate([p.g, p.dis - p.ch])
    over = np.where(p.d.eligible.any(axis=1)[:n, None, None], used[:n] - p.cap[:n], 0.0)
    over_st = np.where(p.d.eligible.any(axis=1)[n:, None, None], used[n:] - p.cap[n:], 0.0)
    return float(max(over.max(initial=0.0), over_st.max(initial=0.0), 0.0))


def _storage_energy(sv: Solved, p: Primal) -> float:
    n = len(sv.case.gen.ids)
    held = np.einsum("k,rkpt->rpt", p.d.sigma, p.q[n:]) / sv.case.storage.eta_d[:, None, None]
    over = np.where(p.d.eligible[n:].any(axis=1)[:, None, None], held - p.soc, 0.0)
    return float(np.maximum(over, 0.0).max(initial=0.0))


def _online(p: Primal) -> float:
    n = len(p.g)
    over = p.q[:n].sum(axis=1) - p.d.h[:n, None, None] * p.g
    return float(np.maximum(over, 0.0)[p.d.online[:n]].max(initial=0.0))


def _eligibility(sv: Solved, p: Primal) -> int:
    built = _present(sv, "res_q").any(axis=(2, 3))
    n_linked = 0
    if "st_link" in sv.lp.rows:
        ids = list(sv.case.storage.ids)
        n_linked = int(built[[len(sv.case.gen.ids) + ids.index(r) for r in sv.lp.rows["st_link"].ids[0]]].sum())
    return int((built != p.d.eligible).sum()) + n_linked


def _ordc_order(sv: Solved, p: Primal) -> int:
    d, t = p.d, sv.case.tolerances.tol_q_abs_mw
    s = np.arange(p.short.shape[2])[None, None, :]
    exists = (s < d.n_steps[:, :, None])[..., None, None]
    deepest = (s == d.n_steps[:, :, None] - 1)[..., None, None]
    full = p.short >= d.width - t
    open_below = np.cumsum(~full & exists, axis=2) - (~full & exists)          # shallower steps that are not full
    order = (p.short > t) & exists & (open_below > 0)
    interior = exists & (p.short > t) & (deepest | (p.short < d.width - t))
    penalty = d.penalty[..., None, None]
    price = np.abs(p.lam[:, :, None] - penalty) > price_tol(sv, penalty)
    top = np.take_along_axis(d.penalty, np.maximum(d.n_steps - 1, 0)[:, :, None], axis=2)[:, :, 0]
    above = d.has_req[:, :, None, None] & (p.lam > (top + price_tol(sv, top))[:, :, None, None])
    bound = sv.lp.cols["res_short"].view(sv.col_hi)
    built = np.broadcast_to(deepest, bound.shape) & np.isfinite(bound) & _present(sv, "res_short")
    return int(order.sum() + (interior & price).sum() + above.sum() + built.any(axis=(3, 4)).sum())


def _relation(sv: Solved, price: np.ndarray, gap: np.ndarray, positive: np.ndarray, where: np.ndarray) -> float:
    """Worst ratio to tol_pi of a stationarity relation: |gap| where the variable is positive, else its violation."""
    wrong = np.where(positive, np.abs(gap), np.maximum(gap, 0.0))
    return float(np.where(where, wrong / price_tol(sv, price), 0.0).max(initial=0.0))


def _duals(sv: Solved, p: Primal, pi: np.ndarray) -> float:
    """The relations of formulation 7.3.7 for q and, on providers, g, d and c, in units of tol_pi."""
    case, d, st = sv.case, p.d, sv.case.storage
    n = len(case.gen.ids)
    w = case.w[None, :, None]
    mu_head = -sv.row_dual("res_head") / w if "res_head" in sv.lp.rows else np.zeros(p.g.shape)
    mu_h, psi = -storage_row(sv, "res_st_head") / w, -storage_row(sv, "res_st_soc") / w
    rho_p, v = -sv.row_dual("st_pwr") / w, -sv.row_dual("st_soc") / w
    ramp = -ramp_dual(sv) / w[:, None]
    above = (d.tau[None, :] >= d.tau[:, None]).astype(float)                    # [k, j]: rows tau_j >= tau_k
    nu = online_rent(sv)[:n]
    rho_rr = np.einsum("kj,rjpt->rkpt", above, ramp)
    paid = net_price(d, p.lam)
    cost = np.concatenate([np.broadcast_to((mu_head + nu)[:, None], paid[:n].shape),
                           mu_h[:, None] + (d.sigma[None, :, None, None] / st.eta_d[:, None, None, None]) * psi[:, None]])
    tol_q = p.tol_q[:, None, None, None]
    worst = _relation(sv, paid, paid - cost - rho_rr, p.q > tol_q, d.eligible[:, :, None, None])
    provider = d.eligible.any(axis=1)[:, None, None]
    tq = p.tol_q[:, None, None]
    price = pi[d.zone]
    mc = np.broadcast_to(case.gen.mc, p.g.shape)
    worst = max(worst, _relation(sv, price[:n], price[:n] - mc - mu_head + d.h[:n, None, None] * nu, p.g > tq[:n], provider[:n]))
    k_dis = st.vom[:, None, None] + v / st.eta_d[:, None, None]
    worst = max(worst, _relation(sv, price[n:], price[n:] - k_dis - rho_p - mu_h, p.dis > tq[n:], provider[n:]))
    k_ch = st.eta_c[:, None, None] * v
    return max(worst, _relation(sv, price[n:], k_ch - rho_p + mu_h - price[n:], p.ch > tq[n:], provider[n:]))


def _money(sv: Solved, p: Primal, tables: dict[str, pd.DataFrame], audit: Audit) -> float:
    """Worst relative gap between the payments from the output tables, sum w lambda Nq and sum `reserve_rev`; with a
    tie-break cost also between sum `reserve_tiebreak_cost` and Z_tb."""
    rents = audit.rents
    keys = ["product", "reserve_area", "period", "t"]
    pay = tables["reserve_awards"].merge(tables["reserve_prices"][[*keys, "weight_hours"]], on=keys, how="left")
    total = float((pay["clearing_price_usd_mwh"] * pay["award_mw"] * pay["weight_hours"]).sum())
    by_req = float((sv.case.w[None, None, :, None] * p.lam * p.d.counted(p.q)).sum())
    scale = max(1.0, abs(total))
    gap = max(abs(total - by_req), abs(total - float(rents["reserve_rev"].sum()))) / scale
    if not p.d.eps0:
        return gap
    extra = reserve_outputs.tiebreak_total(audit.objective)
    return max(gap, abs(extra - float(rents["reserve_tiebreak_cost"].sum())) / max(1.0, abs(extra)))


def _weighted_hours(sv: Solved, mask: np.ndarray) -> float:
    return float((sv.case.w[:, None] * mask).sum())


def _voll_order(sv: Solved, p: Primal) -> tuple[int, float]:
    """(hours with a priced thermal or VRE award where load is shed, weighted hours of the same for storage)."""
    n = len(sv.case.gen.ids)
    net = net_price(p.d, p.lam)
    holds = ((p.q > p.tol_q[:, None, None, None]) & (net > price_tol(sv, net))).any(axis=1)
    holds &= sv.var("use")[p.d.zone] > p.tol_q[:, None, None]
    return int(holds[:n].sum()), _weighted_hours(sv, holds[n:].any(axis=0)) if len(sv.case.storage.ids) else 0.0


def _nonvacuous(sv: Solved, p: Primal) -> tuple[float, str]:
    theta = price_tol(sv, p.lam) + GRADE_TOP * p.d.eps0                         # priced hour (formulation 7.3.16 B.5)
    hours = _weighted_hours(sv, (p.d.has_req[:, :, None, None] & (p.lam > theta)).any(axis=(0, 1)))
    short = (sv.case.w[:, None] * p.short).sum(axis=(0, 1, 3, 4))
    active = (sv.case.w[:, None] * (p.short > sv.case.tolerances.tol_q_abs_mw)).sum(axis=(0, 1, 3, 4))
    steps = "; ".join(f"step {s + 1}: {h:.6g} h {m:.6g} MWh" for s, (h, m) in enumerate(zip(active, short)))
    return hours, ("vacuous; " if hours == 0 else "") + steps


def _ramp(sv: Solved, p: Primal) -> float:
    """MW: (i) the excess over every cumulative ramp limit, also where it is not written; (ii) the slack of a limit with
    a positive dual (a bound or row written with the wrong capacity)."""
    excess = ramp_excess(p)
    rho = -ramp_dual(sv) / sv.case.w[:, None]
    slack = np.where((rho > price_tol(sv, rho)) & (excess < -p.tol_q[:, None, None, None]), -excess, 0.0)
    return float(max(np.maximum(excess, 0.0)[p.d.eligible.any(axis=1)].max(initial=0.0), slack.max(initial=0.0)))


def _tiebreak_limits(case: Case, d: Data) -> bool:
    """The loader limits of formulation 7.3.16 B.1 hold."""
    return 0 <= d.eps0 <= case.tolerances.tol_pi_abs and GRADE_TOP * d.eps0 <= PENALTY_SHARE * d.penalty[..., 0][d.has_req].min()


def tiebreak_checks(sv: Solved, objective: pd.DataFrame) -> list[dict]:
    """`reserves.tiebreak` (formulation 7.3.16 B.8) on the whole LP, every model year together: the `res_q` costs as built
    against the grades recomputed from the tables, Z_tb recomputed against `objective`, the loader limits."""
    if sv.case.reserves is None or not sv.case.reserves.tiebreak_eps:
        return []
    my = sv.case.my
    weighted = [(1.0, sv.case)] if my is None else list(zip(my.omega, my.cases))
    built, award = (sv.lp.cols["res_q"].view(v) for v in (sv.lp.c * sv.lp.col_scale / (sv.lp.scaling.k_c * sv.lp.scaling.s_obj), sv.x))
    read = [sv.reserve_data] if my is None else [data(case) for case in my.cases]
    legs, recomputed, ceiling = [0.0], 0.0, 0.0
    for y, ((omega, case), d) in enumerate(zip(weighted, read)):
        w = (omega * case.w)[:, None]
        cost, q = (v if my is None else v[:, :, y] for v in (built, award))
        expected = w * d.eps[:, :, None, None]
        legs.append(float((np.abs(cost - expected)[d.eligible] / np.broadcast_to(expected, cost.shape)[d.eligible]).max(initial=0.0)))
        recomputed += float((expected * q).sum())
        ceiling += float(GRADE_TOP * d.eps0 * (w * d.top).sum())
    extra, z = reserve_outputs.tiebreak_total(objective), max(abs(sv.z_total), 1.0)
    gap = abs(recomputed - extra) / max(abs(extra), 1.0)
    bad = max(legs) > GRADE_REL or gap > TIEBREAK_REL or not _tiebreak_limits(weighted[0][1], read[0])
    return [{"check_id": "reserves.tiebreak", "family": "reserves", "status": "fail" if bad else "pass",
             "value": max(*legs, gap), "tolerance": TIEBREAK_REL,
             "detail": f"res_q cost vs recomputed grades, rel {max(legs):.3g} (tolerance {GRADE_REL:g}); Z_tb vs objective, rel {gap:.3g}; "
                       f"Z_tb {extra:.6f} $ ({extra / z:.3g} of Z), bound on Z_net - Z0* B_tb {ceiling - extra:.6f} $ ({(ceiling - extra) / z:.3g} of Z)"}]


def checks(sv: Solved, audit: Audit, tables: dict[str, pd.DataFrame]) -> list[dict]:
    """Family `reserves` (formulation 7.3.10). `tables` are the block's raw output tables."""
    from .report import _check, _info, _profile_check
    p = primal(sv, sv.reserve_data)
    pi = audit.economics.pi

    def exact(name: str, value: float, detail: str) -> dict:
        return _profile_check(sv, f"reserves.{name}", "reserves", value, 1e-6, detail)

    thermal, stored = _voll_order(sv, p)
    setter = audit.price_setter
    unexplained = [] if setter is None else [_check(
        "reserves.price_setter", "reserves", int((setter.reserve["class"] == "UNEXPLAINED").sum()), 0,
        "UNEXPLAINED rows of reserve_price_setter")]
    hours, steps = _nonvacuous(sv, p)
    online = [exact("online", _online(p), "max(0, sum q - (1/m - 1) g) of thermal units under the online proxy, MW")] if p.d.proxy else []
    return [exact("balance", _balance(sv, p), "shortfall, RHS, step width and priced surplus of res_req, MW"),
            exact("headroom", _headroom(sv, p), "max(0, g + q - AK); storage max(0, d - c + q - P), MW"),
            exact("ramp", _ramp(sv, p), "cumulative ramp limit at every tau; slack of a limit with a positive dual, MW"),
            exact("storage_soc", _storage_energy(sv, p), "max(0, sum sigma q / eta_d - e), MWh"),
            *online,
            _check("reserves.eligibility", "reserves", _eligibility(sv, p), 0, "res_q columns vs eligibility"),
            _check("reserves.ordc_order", "reserves", _ordc_order(sv, p), 0,
                   "step order, lambda = P_s on a partial step, lambda <= P_S, no bound on step S"),
            _check("reserves.duals", "reserves", _duals(sv, p, pi), 1.0, "stationarity of q, g, d, c in units of tol_pi"),
            _check("reserves.money", "reserves", _money(sv, p, tables, audit), MONEY_REL,
                   "reserve payments: awards x prices vs lambda N q vs rents, relative"),
            _check("reserves.voll_order", "reserves", thermal, 0,
                   f"thermal/VRE priced awards while load is shed; storage (info): {stored:.6g} h"),
            *unexplained, _info("reserves.nonvacuous", "reserves", hours, steps)]
