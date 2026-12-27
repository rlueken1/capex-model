"""Reserve tables (data-schema 3.9) into dense arrays, with the loader rules of formulation 7.3.1-7.3.2."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .. import econ
from ..errors import DataError
from .config import PROXY, TABLES, TIEBREAK, online_proxy, ramp_form, tiebreak_eps

TIEBREAK_PENALTY_SHARE = 1e-3     # the largest tie-break cost may be this share of the smallest first-step penalty (7.3.16 B.1)
TIEBREAK_TOP = 1.5                # largest grade over eps_0 (7.3.16 B.2)


@dataclass(frozen=True)
class Reserves:
    """The block's data for one model year. K products (table order), A areas, S steps, R resources (generators, then
    storage), P periods."""
    products: tuple[str, ...]
    areas: tuple[str, ...]
    tau: np.ndarray          # (K,) min
    sigma: np.ndarray        # (K,) h
    nests: np.ndarray        # (K,K) bool, transitive with the diagonal: [k', k] = an award of k' counts toward k
    in_area: np.ndarray      # (A,Z) bool
    has_req: np.ndarray      # (K,A) bool: a in A_k
    alpha: np.ndarray        # (K,A,S) step width as a share of the requirement
    penalty: np.ndarray      # (K,A,S) $/MWh, base dollars
    n_steps: np.ndarray      # (K,A) int
    load_frac: np.ndarray    # (K,A,P,72)
    fixed_mw: np.ndarray     # (K,A,P,72)
    eligible: np.ndarray     # (R,K) bool: the set E
    ramp: np.ndarray         # (R,) 1/min (0 where not eligible)
    curve_id: str
    voll_margin: float       # $/MWh: VOLL - max MC - max sum of deepest penalties (formulation F9-0-7)
    tiebreak_eps: float      # eps_0, $/MW per h (7.3.16 B); 0 = no tie-break cost
    ramp_form: str           # `bound` | `row` (7.3.16 C)
    online_proxy: bool       # `res_online` rows (7.3.13)
    min_load: np.ndarray     # (R,) m_r of eligible thermal units, share of capacity; 0 = no `res_online` row, all 0 when off

    def requirement(self, demand: np.ndarray) -> np.ndarray:
        """R_{k,a,p,t} = f x area demand of `bal` + m, MW, (K,A,P,72)."""
        area = np.einsum("az,zpt->apt", self.in_area.astype(float), demand)
        return (self.load_frac * area[None] + self.fixed_mw) * self.has_req[:, :, None, None]

    def widths(self, demand: np.ndarray) -> np.ndarray:
        """Delta_{k,a,s,p,t}, MW, (K,A,S,P,72)."""
        return self.alpha[:, :, :, None, None] * self.requirement(demand)[:, :, None]

    def in_zone(self, values: np.ndarray) -> np.ndarray:
        """Per-area values (K,A,...) as per-zone values (K,Z,...); areas of one product are disjoint."""
        return np.einsum("ka...,az->kz...", values * self.has_req.reshape(*self.has_req.shape, *[1] * (values.ndim - 2)),
                         self.in_area.astype(float))


def _selected_products(tables: dict[str, pd.DataFrame], switches: dict) -> pd.DataFrame:
    table = tables["reserve_products"]
    if (table["direction"] != "up").any():
        raise DataError("reserve_products: direction must be 'up'")
    if not ((table["response_time_min"] > 0) & (table["sustain_h"] >= 0)).all():
        raise DataError("reserve_products: response_time_min > 0 and sustain_h >= 0 required")
    chosen = switches.get("reserves.products", list(table["product_id"]))
    if not isinstance(chosen, list) or not chosen or not set(chosen) <= set(table["product_id"]):
        raise DataError(f"switch reserves.products must be a non-empty list of product ids, got {chosen!r}")
    return table[table["product_id"].isin(chosen)].reset_index(drop=True)


def _nesting(table: pd.DataFrame, selected: tuple[str, ...]) -> np.ndarray:
    """N over the selected products: the transitive closure of `nests_into` over every product of the table."""
    ids = list(table["product_id"])
    direct = np.zeros((len(ids), len(ids)), bool)
    for i, text in enumerate(table["nests_into"]):
        for name in [n.strip() for n in str(text).split(";") if n.strip()] if pd.notna(text) else []:
            if name not in ids:
                raise DataError(f"reserve_products: nests_into names unknown product {name!r}")
            direct[i, ids.index(name)] = True
    reach = direct.copy()
    for k in range(len(ids)):                       # Warshall closure
        reach |= np.outer(reach[:, k], reach[k])
    if reach.diagonal().any():
        raise DataError("reserve_products: nests_into is cyclic")
    pos = [ids.index(i) for i in selected]
    return (reach | np.eye(len(ids), dtype=bool))[np.ix_(pos, pos)]


def _areas(tables: dict[str, pd.DataFrame], zones: tuple[str, ...], req: pd.DataFrame,
           products: tuple[str, ...]) -> tuple[tuple[str, ...], np.ndarray, np.ndarray]:
    """(areas with a requirement in table order, their zones (A,Z), A_k as (K,A))."""
    table = tables["reserve_areas"]
    if not table["zone"].isin(zones).all():
        raise DataError(f"reserve_areas: unknown zone {sorted(set(table['zone']) - set(zones))}")
    used = set(req["reserve_area"])
    if not used <= set(table["reserve_area"]):
        raise DataError(f"reserve_requirements: areas not in reserve_areas: {sorted(used - set(table['reserve_area']))}")
    areas = tuple(a for a in dict.fromkeys(table["reserve_area"]) if a in used)
    member = np.array([[z in set(table.loc[table["reserve_area"] == a, "zone"]) for z in zones] for a in areas], bool)
    pairs = set(zip(req["product_id"], req["reserve_area"]))
    return areas, member.reshape(len(areas), len(zones)), np.array([[(k, a) in pairs for a in areas] for k in products], bool)


def _check_areas(areas: tuple[str, ...], in_area: np.ndarray, has_req: np.ndarray, nests: np.ndarray,
                 products: tuple[str, ...]) -> None:
    """Areas of one product are disjoint; a nested product's area lies inside one area of the outer product or meets none."""
    for k, product in enumerate(products):
        own = in_area[has_req[k]]
        if (own.sum(axis=0) > 1).any():
            raise DataError(f"reserve_areas: two areas of product {product} share a zone")
        for inner in np.flatnonzero(nests[:, k]):
            for a in np.flatnonzero(has_req[inner]):
                meets = own[(own & in_area[a]).any(axis=1)]
                if len(meets) and not (len(meets) == 1 and (meets[0] | ~in_area[a]).all()):
                    raise DataError(f"reserve_areas: area {areas[a]} of {products[inner]} straddles the areas of {product}")


def _series(req: pd.DataFrame, load: pd.DataFrame, products: tuple[str, ...], areas: tuple[str, ...],
            has_req: np.ndarray, source_ids: list[str]) -> tuple[np.ndarray, np.ndarray]:
    """(load_frac, requirement_mw) on the representative source periods `source_ids`, each (K,A,P,72). Every series
    must cover exactly the hours of the source `load` table."""
    hours = load[["period_id", "t"]].drop_duplicates()
    want = hours.shape[0] * int(has_req.sum())
    merged = req.merge(hours, on=["period_id", "t"])
    if len(req) != want or len(merged) != want:
        raise DataError("reserve_requirements: must cover every (product, area) x source period x hour exactly once")
    if not ((req["load_frac"] >= 0) & (req["requirement_mw"] >= 0)).all():
        raise DataError("reserve_requirements: load_frac and requirement_mw must be >= 0")
    pids = list(dict.fromkeys(load["period_id"]))
    dense = np.zeros((2, len(products), len(areas), len(pids), int(load["t"].max())))
    ix = (req["product_id"].map(products.index).to_numpy(), req["reserve_area"].map(areas.index).to_numpy(),
          req["period_id"].map(pids.index).to_numpy(), req["t"].to_numpy(int) - 1)
    for n, column in enumerate(("load_frac", "requirement_mw")):
        dense[(n, *ix)] = req[column].to_numpy(float)
    return tuple(dense[:, :, :, [pids.index(p) for p in source_ids]])


def _check_series_meta(meta: pd.DataFrame, req: pd.DataFrame, products: tuple[str, ...]) -> None:
    """Every (product, area) of the hourly table has a provenance row; a constant load_frac must equal it."""
    stated = meta[meta["product_id"].isin(products)].set_index(["product_id", "reserve_area"])["load_frac"]
    for key, series in req.groupby(["product_id", "reserve_area"])["load_frac"]:
        if key not in stated.index:
            raise DataError(f"reserve_requirements_meta: missing row {key}")
        if series.nunique() == 1 and not np.isclose(series.iloc[0], stated.loc[key], rtol=1e-12, atol=0):
            raise DataError(f"reserve_requirements_meta: load_frac of {key} differs from the hourly column")


def _curve_rows(tables: dict[str, pd.DataFrame], switches: dict) -> tuple[str, pd.DataFrame]:
    table = tables["ordc_curve"]
    ids = list(dict.fromkeys(table["curve_id"].astype(str)))
    chosen = switches.get("reserves.curve", ids[0] if len(ids) == 1 else None)
    if chosen not in ids:
        raise DataError(f"switch reserves.curve must name one of the curves {ids}, got {chosen!r}")
    return chosen, table[table["curve_id"].astype(str) == chosen]


def _curve(rows: pd.DataFrame, products: tuple[str, ...], areas: tuple[str, ...], has_req: np.ndarray,
           deflator: econ.Deflator) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(alpha (K,A,S), penalty (K,A,S) in base dollars, number of steps (K,A))."""
    rows = rows[rows["product_id"].isin(products)]
    n_max = int(rows["step_s"].max()) if len(rows) else 0
    alpha, penalty = np.zeros((2, *has_req.shape, n_max))
    n_steps = np.zeros(has_req.shape, int)
    for k, a in zip(*np.nonzero(has_req)):
        sub = rows[(rows["product_id"] == products[k]) & (rows["reserve_area"] == areas[a])].sort_values("step_s")
        s, where = len(sub), f"ordc_curve ({products[k]}, {areas[a]})"
        if not s or list(sub["step_s"]) != list(range(1, s + 1)):
            raise DataError(f"{where}: steps must be numbered 1..S")
        price = sub["penalty_usd_mwh"].to_numpy(float) * econ.deflator_factor(sub["dollar_year"].to_numpy(int), deflator)
        width = sub["width_req_frac"].to_numpy(float)
        if not ((price > 0).all() and (np.diff(price) > 0).all()):
            raise DataError(f"{where}: penalties must be positive and strictly increasing with the step")
        if not (width >= 0).all():
            raise DataError(f"{where}: width_req_frac must be >= 0")
        if list(sub["unbounded"]) != [0] * (s - 1) + [1]:
            raise DataError(f"{where}: unbounded must be 1 on step S and 0 elsewhere")
        alpha[k, a, :s], penalty[k, a, :s], n_steps[k, a] = width, price, s
    return alpha, penalty, n_steps


def _eligibility(tables: dict[str, pd.DataFrame], ids: list[str], zone: np.ndarray, products: tuple[str, ...],
                 in_area: np.ndarray, has_req: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(E as (R,K), ramp fraction per resource)."""
    table = tables["reserve_eligibility"]
    if not table["resource_id"].isin(ids).all():
        raise DataError(f"reserve_eligibility: unknown resource_id {sorted(set(table['resource_id']) - set(ids))}")
    keyed = table.set_index(["resource_id", "product_id"])
    keys = pd.MultiIndex.from_product([ids, products], names=keyed.index.names)
    absent = keys.difference(keyed.index)
    if len(absent):
        raise DataError(f"reserve_eligibility: missing row {absent[0]}")
    rows = keyed.loc[keys]
    if not rows["eligible"].isin([0, 1]).all():
        raise DataError("reserve_eligibility: eligible must be 0 or 1")
    yes = rows["eligible"].to_numpy(int).reshape(len(ids), len(products)) == 1
    rates = rows["ramp_frac_min"].to_numpy(float) if "ramp_frac_min" in rows else np.full(len(rows), np.nan)
    rates = np.where(yes, rates.reshape(yes.shape), 0.0)
    ramp = rates.max(axis=1, initial=0.0)
    if (yes & ~(rates > 0)).any() or (yes & (rates != ramp[:, None])).any():
        raise DataError("reserve_eligibility: an eligible resource needs one ramp_frac_min > 0 over its products")
    reachable = (in_area.T[zone].astype(int) @ has_req.T.astype(int)) > 0       # (R,K): z(r) in an area of k
    return yes & reachable, np.where((yes & reachable).any(axis=1), ramp, 0.0)


def _min_load(case, products: tuple[str, ...], eligible: np.ndarray) -> np.ndarray:
    """(R,) `min_load_frac` of the eligible thermal units under the proxy, else 0 (formulation 7.3.13)."""
    out = np.zeros(len(eligible))
    if not online_proxy(case.switches):
        return out
    table = case.tables["reserve_eligibility"]
    if "min_load_frac" not in table:
        raise DataError(f"reserve_eligibility: switch {PROXY} = on needs the column min_load_frac")
    shares = table.pivot(index="resource_id", columns="product_id", values="min_load_frac")
    n = len(case.gen.ids)
    share = shares.reindex(index=list(case.gen.ids), columns=list(products)).to_numpy(float)
    held = eligible[:n] & (case.gen.kind == "TH")[:, None]
    out[:n] = np.where(held, share, 0.0).max(axis=1, initial=0.0)
    wrong = held & ~((share >= 0) & (share <= 1) & (share == out[:n, None]))         # a blank fails every comparison
    if wrong.any():
        raise DataError(f"reserve_eligibility: under {PROXY} an eligible thermal resource needs one min_load_frac in [0, 1] "
                        f"over its products: {case.gen.ids[int(np.flatnonzero(wrong.any(axis=1))[0])]}")
    return out


def _voll_margin(case, nests: np.ndarray, in_area: np.ndarray, has_req: np.ndarray, penalty: np.ndarray,
                 n_steps: np.ndarray) -> float:
    """VOLL - max MC - max over (k', zone) of the deepest penalties an award of k' counts toward (rule F9-0-7)."""
    deepest = np.take_along_axis(penalty, np.maximum(n_steps - 1, 0)[:, :, None], axis=2)[:, :, 0] * has_req
    per_zone = deepest @ in_area.astype(float)                                   # (K,Z)
    total = np.where(has_req @ in_area.astype(int) > 0, nests.astype(float) @ per_zone, 0.0)
    cases = case.my.cases if case.my is not None else (case,)
    mc = max(float(c.gen.mc[c.gen.kind == "TH"].max(initial=0.0)) for c in cases)
    margin = case.voll - mc - float(total.max(initial=0.0))
    if margin <= 0:
        raise DataError(f"ordc_curve: VOLL order rule violated: deepest penalties {total.max():.6g} >= VOLL - max MC "
                        f"{case.voll - mc:.6g} $/MWh")
    return margin


def _tiebreak(case, penalty: np.ndarray, has_req: np.ndarray) -> float:
    """eps_0 after the limits of 7.3.16 B.1: within the price tolerance, and an award cheaper than any shortage step."""
    eps, tol = tiebreak_eps(case.switches), case.tolerances.tol_pi_abs
    first = float(penalty[:, :, 0][has_req].min())
    if eps > tol:
        raise DataError(f"switch {TIEBREAK} = {eps:g} exceeds the absolute price tolerance {tol:g} $/MWh")
    if TIEBREAK_TOP * eps > TIEBREAK_PENALTY_SHARE * first:
        raise DataError(f"switch {TIEBREAK} = {eps:g}: {TIEBREAK_TOP:g} eps exceeds {TIEBREAK_PENALTY_SHARE:g} x the smallest "
                        f"first-step penalty {first:g} $/MWh")
    return eps


def _year(case, static: dict):
    """`case` with the record of one model year: the hourly series sampled on the year's representative blocks."""
    source = case.tables["periods"]
    ids = list(source.loc[source["rep_kind"] != "remainder", "period_id"])
    source_ids = [ids[j] for j in case.ts.rep_block]
    load_frac, fixed_mw = _series(static["req"], case.tables["load"], static["record"]["products"],
                                  static["record"]["areas"], static["record"]["has_req"], source_ids)
    return replace(case, reserves=Reserves(load_frac=load_frac, fixed_mw=fixed_mw, **static["record"]))


def attach(case, deflator: econ.Deflator):
    """The case with `reserves`; under my.mode = multi every year case carries its own (the whole case: the first's)."""
    from ..storage_link import linked_mask      # imports data
    missing = [t for t in TABLES if t not in case.tables]
    if missing:
        raise DataError(f"reserves.enabled = on needs tables {missing}")
    tables, switches = case.tables, case.switches
    selected = _selected_products(tables, switches)
    products = tuple(selected["product_id"])
    known = set(tables["reserve_products"]["product_id"])
    for name in ("reserve_requirements", "reserve_requirements_meta", "reserve_eligibility", "ordc_curve"):
        if not tables[name]["product_id"].isin(known).all():
            raise DataError(f"{name}: unknown product_id {sorted(set(tables[name]['product_id']) - known)}")
    req = tables["reserve_requirements"]
    req = req[req["product_id"].isin(products)]
    areas, in_area, has_req = _areas(tables, case.zones, req, products)
    nests = _nesting(tables["reserve_products"], products)
    _check_areas(areas, in_area, has_req, nests, products)
    _check_series_meta(tables["reserve_requirements_meta"], req, products)
    curve_id, rows = _curve_rows(tables, switches)
    alpha, penalty, n_steps = _curve(rows, products, areas, has_req, deflator)
    ids = [*case.gen.ids, *case.storage.ids]
    eligible, ramp = _eligibility(tables, ids, np.r_[case.gen.zone, case.storage.zone], products, in_area, has_req)
    linked = linked_mask(case) & eligible[len(case.gen.ids):].any(axis=1)
    if linked.any():
        raise DataError("reserves: linked storage cannot be eligible (formulation F9-0-5): "
                        f"{list(np.asarray(case.storage.ids, dtype=object)[linked])}")
    record = dict(products=products, areas=areas, tau=selected["response_time_min"].to_numpy(float),
                  sigma=selected["sustain_h"].to_numpy(float), nests=nests, in_area=in_area, has_req=has_req, alpha=alpha,
                  penalty=penalty, n_steps=n_steps, eligible=eligible, ramp=ramp, curve_id=curve_id,
                  voll_margin=_voll_margin(case, nests, in_area, has_req, penalty, n_steps),
                  tiebreak_eps=_tiebreak(case, penalty, has_req), ramp_form=ramp_form(switches),
                  online_proxy=online_proxy(switches), min_load=_min_load(case, products, eligible))
    static = {"req": req, "record": record}
    if case.my is None:
        return _year(case, static)
    cases = tuple(_year(c, static) for c in case.my.cases)
    return replace(case, my=replace(case.my, cases=cases), reserves=cases[0].reserves)
