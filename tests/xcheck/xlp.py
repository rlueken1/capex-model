"""Independent capacity-expansion LP for the Gate 5b cross-check (gate-5b.md section 6; formulation F-0.6 sections 2 and 7.2).

This module must NOT import `capex` (asserted in tests/xcheck/test_xcheck_independence.py). It is written from the equations
of formulation section 2.1-2.3 (variables, `bal`, `gen_max`, `st_pwr`, `st_soc`, `st_emax`, `st_dur_*`, objective) and 7.2
(linked storage), assembled directly in `highspy` and solved with IPM + crossover (a different algorithm from the model's dual
simplex). Inputs are case CSVs (`read_case`) or, for aggregated X(n) runs, the period arrays the caller passes in
(`Prob.replace_periods`): the aggregation itself is not under test here (Gate 5 T6 covered it), the LP assembly and solve are.
"""
from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field, replace
from pathlib import Path

import highspy
import numpy as np
import pandas as pd
import scipy.sparse as sp
import yaml

H = 72                       # hours per period


@dataclass
class Prob:
    zones: list
    w: np.ndarray                         # (P,) weights
    D: np.ndarray                         # (Z,P,H) demand MW
    voll: float
    # generators / VRE (all resources with a g column)
    g_id: list
    g_zone: np.ndarray                    # int
    g_k0: np.ndarray
    g_xmax: np.ndarray
    g_cost: np.ndarray                    # C^fix (\$/MW-yr), nan for existing
    g_mc: np.ndarray                      # (G,P,H) \$/MWh
    g_av: np.ndarray                      # (G,P,H)
    g_tech: list
    # storage
    s_id: list
    s_zone: np.ndarray
    s_p0: np.ndarray
    s_e0: np.ndarray
    s_xpmax: np.ndarray
    s_xemax: np.ndarray
    s_etac: np.ndarray
    s_etad: np.ndarray
    s_sig: np.ndarray
    s_vom: np.ndarray
    s_cp: np.ndarray
    s_ce: np.ndarray
    s_dlo: np.ndarray                     # nan = no bound
    s_dhi: np.ndarray
    s_tech: list
    s_linked: np.ndarray                  # bool
    # links: origin, end (int), fwd, rev MW
    l_o: np.ndarray
    l_e: np.ndarray
    l_fwd: np.ndarray
    l_rev: np.ndarray
    block_map: pd.DataFrame | None = None  # columns block_j, period_id, hours (needed when s_linked.any())
    period_ids: list = field(default_factory=list)

    def replace_periods(self, *, w, D, g_mc, g_av, period_ids=None, block_map=None) -> "Prob":
        return replace(self, w=np.asarray(w, float), D=np.asarray(D, float), g_mc=np.asarray(g_mc, float),
                       g_av=np.asarray(g_av, float), period_ids=list(period_ids or []), block_map=block_map)


# ------------------------------------------------------------------------------------------------------ reading CSVs
def crf(r: float, n: float) -> float:
    return 1.0 / n if abs(r) < 1e-9 else r * (1 + r) ** n / ((1 + r) ** n - 1)


def _read(case_dir: Path, spec: dict) -> pd.DataFrame:
    return pd.read_csv((case_dir / spec["file"]).resolve())


def read_case(case_dir, switches: dict | None = None) -> Prob:
    """Read a case directory (cases/<id>/case.yaml + CSV tables) into a `Prob` without any capex code."""
    case_dir = Path(case_dir)
    cfg = yaml.safe_load((case_dir / "case.yaml").read_text())
    sw = {**(cfg.get("switches") or {}), **(switches or {})}
    tb = cfg["tables"]
    per = _read(case_dir, tb["periods"])
    pids = list(per["period_id"])
    w = per["weight_blocks"].to_numpy(float)
    zones = list(_read(case_dir, tb["zones"])["zone_id"])
    zix = {z: i for i, z in enumerate(zones)}
    pix = {p: i for i, p in enumerate(pids)}
    ld = _read(case_dir, tb["load"])
    D = np.zeros((len(zones), len(pids), H))
    D[ld["zone"].map(zix).to_numpy(), ld["period_id"].map(pix).to_numpy(), ld["t"].to_numpy() - 1] = ld["demand_mw"].to_numpy()
    res = _read(case_dir, tb["resources"])
    fin = _read(case_dir, tb["finance"]).set_index("finance_class")
    defl = _read(case_dir, tb["deflator"]) if "deflator" in tb else pd.read_csv(Path(__file__).resolve().parents[2] / "data/common/deflator.csv")
    dmap = dict(zip(defl["year"].astype(int), defl["gdp_deflator_index"]))
    base = int(cfg["base_dollar_year"])
    av = _read(case_dir, tb["availability"]) if "availability" in tb else None
    fuel_price = None
    if "fuel_prices" in tb:
        fm = dict(zip(*_read(case_dir, tb["fuel_map"])[["fuel", "fuel_hub"]].T.to_numpy()))
        fp = _read(case_dir, tb["fuel_prices"])
        fuel_price = {hub: _grid(sub, pix) for hub, sub in fp.groupby("fuel_hub")}
        fuel_hub = fm
    num = lambda r, k: float(r[k]) if (k in r.index and not pd.isna(r[k])) else float("nan")
    fac = lambda r: dmap[base] / dmap[int(r["dollar_year"])]

    def annuity(capex, fom, r):
        fc = r["finance_class"] if ("finance_class" in r.index and isinstance(r["finance_class"], str)) else cfg["finance_default"]
        f = fin.loc[fc]
        assert f["mode"] == "simple_crf"
        return (capex * crf(float(f["wacc_real_frac"]), float(r["life_yr"])) + (0.0 if math.isnan(fom) else fom)) * fac(r)

    G, S = res[res["type"] != "ST"], res[res["type"] == "ST"]
    g_mc = np.zeros((len(G), len(pids), H))
    g_av = np.ones((len(G), len(pids), H))
    cost = np.full(len(G), np.nan)
    for i, (_, r) in enumerate(G.iterrows()):
        mo = num(r, "mc_override_usd_mwh")
        if not math.isnan(mo):
            g_mc[i] = mo * fac(r)
        else:
            hr, vom = num(r, "heat_rate_mmbtu_mwh"), num(r, "vom_usd_mwh")
            vom = 0.0 if math.isnan(vom) else vom
            if math.isnan(hr) or not isinstance(r.get("fuel"), str):
                g_mc[i] = vom * fac(r)                       # no fuel (wind, solar, hydro, ...): MC = VOM
            else:
                g_mc[i] = (hr * fuel_price[fuel_hub[r["fuel"]]] + vom) * fac(r)
        if av is not None and r["resource_id"] in set(av["resource_id"]):
            sub = av[av["resource_id"] == r["resource_id"]]
            g_av[i] = _grid(sub, pix, "availability_frac")
        if r["status"] == "candidate":
            co = num(r, "cfix_override_usd_mw_yr")
            cost[i] = co * fac(r) if not math.isnan(co) else annuity(float(r["capex_usd_mw"]), num(r, "fom_usd_mw_yr"), r)
    cp, ce = np.full(len(S), np.nan), np.full(len(S), np.nan)
    for i, (_, r) in enumerate(S.iterrows()):
        if r["status"] == "candidate":
            co = num(r, "cfix_override_usd_mw_yr")
            if not math.isnan(co):
                cp[i], ce[i] = co * fac(r), float(r["cfix_e_override_usd_mwh_yr"]) * fac(r)
            else:
                cp[i] = annuity(float(r["capex_usd_mw"]), num(r, "fom_usd_mw_yr"), r)
                ce[i] = annuity(float(r["capex_usd_mwh"]), num(r, "fom_usd_mwh_yr"), r)
    nanf = lambda col, default=float("nan"): np.array([num(r, col) if not math.isnan(num(r, col)) else default for _, r in S.iterrows()], float)
    ld_flag = S["long_duration"].fillna(False).astype(str).str.lower().isin(["true", "1"]).to_numpy() if "long_duration" in S else np.zeros(len(S), bool)
    inter = sw.get("storage.inter_period", "flagged")
    linked = ld_flag if inter == "flagged" else (np.ones(len(S), bool) if inter == "all" else np.zeros(len(S), bool))
    block_map = pd.DataFrame({"period_id": pids, "hours": H}) if linked.any() else None   # full_blocks: each block its own period
    links = _read(case_dir, tb["links"]) if "links" in tb else pd.DataFrame(columns=["zone_from", "zone_to", "ntc_fwd_mw", "ntc_rev_mw"])
    return Prob(
        zones=zones, w=w, D=D, voll=float(cfg["voll_usd_mwh"]), g_id=list(G["resource_id"]),
        g_zone=G["zone"].map(zix).to_numpy(int), g_k0=G["k0_mw"].to_numpy(float),
        g_xmax=G["xmax_mw"].astype(float).to_numpy(), g_cost=cost, g_mc=g_mc, g_av=g_av, g_tech=list(G["tech"]),
        s_id=list(S["resource_id"]), s_zone=S["zone"].map(zix).to_numpy(int), s_p0=S["k0_mw"].to_numpy(float),
        s_e0=nanf("e0_mwh", 0.0), s_xpmax=S["xmax_mw"].astype(float).to_numpy(), s_xemax=nanf("xmax_mwh", 0.0),
        s_etac=nanf("eta_c_frac", 1.0), s_etad=nanf("eta_d_frac", 1.0), s_sig=nanf("selfdis_frac_h", 0.0),
        s_vom=nanf("vom_usd_mwh", 0.0), s_cp=cp, s_ce=ce, s_dlo=nanf("dur_min_h"), s_dhi=nanf("dur_max_h"),
        s_tech=list(S["tech"]), s_linked=linked, block_map=block_map,
        l_o=links["zone_from"].map(zix).to_numpy(int), l_e=links["zone_to"].map(zix).to_numpy(int),
        l_fwd=links["ntc_fwd_mw"].to_numpy(float), l_rev=links["ntc_rev_mw"].to_numpy(float), period_ids=pids)


def _grid(sub: pd.DataFrame, pix: dict, col: str = "price_usd_mmbtu") -> np.ndarray:
    a = np.zeros((len(pix), H))
    a[sub["period_id"].map(pix).to_numpy(), sub["t"].to_numpy() - 1] = sub[col].to_numpy()
    return a


# ---------------------------------------------------------------------------------------------------------- the LP
class _Cols:
    """Column / row allocator."""
    def __init__(self):
        self.n = 0
        self.lo, self.hi, self.c, self.names = [], [], [], {}

    def add(self, name, size, lo, hi, cost):
        start = self.n
        self.names[name] = (start, size)
        self.lo.append(np.broadcast_to(np.asarray(lo, float), (size,)).copy())
        self.hi.append(np.broadcast_to(np.asarray(hi, float), (size,)).copy())
        self.c.append(np.broadcast_to(np.asarray(cost, float), (size,)).copy())
        self.n += size
        return np.arange(start, start + size)


@dataclass
class Result:
    z: float
    x: np.ndarray
    xp: np.ndarray
    xe: np.ndarray
    g: np.ndarray
    pi: np.ndarray                         # (Z,P,H)
    flow: np.ndarray
    use: np.ndarray
    status: str
    cols: dict
    sol: object = None
    ipm_iters: int = 0
    crossover_iters: int = 0
    basis_valid: bool = False


def build_and_solve(p: Prob, method: str = "ipm", presolve: str = "auto", extra_row=None, objective: np.ndarray | None = None, sense: int = 1,
                    z_cap: float | None = None, tol: float = 1e-9) -> Result:
    """Assemble the section 2 LP and solve it (default: IPM + crossover).
    `objective`/`sense`/`z_cap`: build-range mode, min/max a column combination subject to LP cost <= z_cap."""
    Z, P = p.D.shape[0], p.D.shape[1]
    G, S, L = len(p.g_id), len(p.s_id), len(p.l_o)
    SC = 1e-6                                           # objective scale (M\$)
    cols = _Cols()
    cand_g = ~np.isnan(p.g_cost)
    xhi = np.where(cand_g, p.g_xmax, 0.0)
    ix = cols.add("x", G, 0.0, xhi, np.where(cand_g, p.g_cost, 0.0) * SC)
    cand_s = ~np.isnan(p.s_cp)
    ixp = cols.add("xP", S, 0.0, np.where(cand_s, p.s_xpmax, 0.0), np.where(cand_s, p.s_cp, 0.0) * SC)
    ixe = cols.add("xE", S, 0.0, np.where(cand_s, p.s_xemax, 0.0), np.where(cand_s, p.s_ce, 0.0) * SC)
    w3 = p.w[None, :, None]
    ig = cols.add("g", G * P * H, 0.0, np.inf, (p.w[None, :, None] * p.g_mc).ravel() * SC).reshape(G, P, H)
    ic = cols.add("c", S * P * H, 0.0, np.inf, 0.0).reshape(S, P, H)
    idd = cols.add("d", S * P * H, 0.0, np.inf, (p.w[None, :, None] * p.s_vom[:, None, None] * np.ones((S, P, H))).ravel() * SC).reshape(S, P, H)
    lk = p.s_linked
    # unlinked: e >= 0 ; linked: e free (intra-period change since period start)
    e_lo = np.where(lk, -np.inf, 0.0)[:, None, None] * np.ones((S, P, H))
    ie = cols.add("e", S * P * H, e_lo.ravel(), np.inf, 0.0).reshape(S, P, H)
    iflow = cols.add("f", L * P * H, np.repeat(-p.l_rev, P * H), np.repeat(p.l_fwd, P * H), 0.0).reshape(L, P, H)
    iu = cols.add("u", Z * P * H, 0.0, p.D.ravel(), (np.broadcast_to(p.w[None, :, None], (Z, P, H)) * p.voll).ravel() * SC).reshape(Z, P, H)
    # linked storage envelope columns
    nb = 0
    if lk.any():
        bm = p.block_map
        assert bm is not None, "linked storage needs the block map"
        blocks = bm.reset_index(drop=True)
        nb = len(blocks)
        lr = np.flatnonzero(lk)
        ihi = cols.add("ehi", len(lr) * P, 0.0, np.inf, 0.0).reshape(len(lr), P)
        ilo = cols.add("elo", len(lr) * P, -np.inf, 0.0, 0.0).reshape(len(lr), P)
        ib = cols.add("B", len(lr) * nb, 0.0, np.inf, 0.0).reshape(len(lr), nb)
    n = cols.n
    rows_i, rows_j, rows_v = [], [], []
    rlo, rhi = [], []
    nr = [0]

    def add_rows(m, lo, hi):
        start = nr[0]
        nr[0] += m
        rlo.append(np.broadcast_to(np.asarray(lo, float), (m,)).copy())
        rhi.append(np.broadcast_to(np.asarray(hi, float), (m,)).copy())
        return start + np.arange(m)

    def put(r, c, v):
        r, c = np.broadcast_arrays(np.asarray(r), np.asarray(c))
        rows_i.append(r.ravel())
        rows_j.append(c.ravel())
        rows_v.append(np.broadcast_to(np.asarray(v, float), r.shape).ravel())

    zz = np.arange(Z)[:, None, None]
    pp = np.arange(P)[None, :, None]
    tt = np.arange(H)[None, None, :]
    bal = add_rows(Z * P * H, p.D.ravel(), p.D.ravel()).reshape(Z, P, H)
    for k in range(G):
        put(bal[p.g_zone[k]], ig[k], 1.0)
    for k in range(S):
        put(bal[p.s_zone[k]], idd[k], 1.0)
        put(bal[p.s_zone[k]], ic[k], -1.0)
    for k in range(L):
        put(bal[p.l_e[k]], iflow[k], 1.0)
        put(bal[p.l_o[k]], iflow[k], -1.0)
    put(bal, iu, 1.0)
    # gen_max: g - A x <= A K0
    gm = add_rows(G * P * H, -np.inf, (p.g_av * p.g_k0[:, None, None]).ravel()).reshape(G, P, H)
    put(gm, ig, 1.0)
    put(gm, ix[:, None, None] + 0 * ig, -p.g_av)
    if S:
        sp_ = add_rows(S * P * H, -np.inf, np.broadcast_to(p.s_p0[:, None, None], (S, P, H)).ravel()).reshape(S, P, H)
        put(sp_, ic, 1.0)
        put(sp_, idd, 1.0)
        put(sp_, ixp[:, None, None] + 0 * ic, -1.0)
        # st_soc: e_t - (1-sig) e_{t-} - etac c + d/etad = 0 ; t- cyclic (unlinked) or e_0 = 0 (linked)
        soc = add_rows(S * P * H, 0.0, 0.0).reshape(S, P, H)
        put(soc, ie, 1.0)
        tm = (np.arange(H) - 1) % H
        for k in range(S):
            sig = p.s_sig[k]
            if lk[k]:
                put(soc[k][:, 1:], ie[k][:, :-1], -(1 - sig))
            else:
                put(soc[k], ie[k][:, tm], -(1 - sig))
        put(soc, ic, -p.s_etac[:, None, None])
        put(soc, idd, (1.0 / p.s_etad)[:, None, None])
        # st_emax (unlinked only): e - xE <= E0
        ul = np.flatnonzero(~lk)
        if len(ul):
            em = add_rows(len(ul) * P * H, -np.inf, np.broadcast_to(p.s_e0[ul][:, None, None], (len(ul), P, H)).ravel()).reshape(len(ul), P, H)
            put(em, ie[ul], 1.0)
            put(em, ixe[ul][:, None, None] + 0 * ie[ul], -1.0)
        # durations
        for k in range(S):
            if cand_s[k] and not math.isnan(p.s_dlo[k]):
                r = add_rows(1, 0.0, np.inf)
                put(r, ixe[k], 1.0)
                put(r, ixp[k], -p.s_dlo[k])
            if cand_s[k] and not math.isnan(p.s_dhi[k]):
                r = add_rows(1, -np.inf, 0.0)
                put(r, ixe[k], 1.0)
                put(r, ixp[k], -p.s_dhi[k])
        if lk.any():
            bm = p.block_map.reset_index(drop=True)
            pid_ix = {q: i for i, q in enumerate(p.period_ids)}
            rep = bm["period_id"].map(pid_ix).to_numpy()          # rep(j)
            hj = bm["hours"].to_numpy(int)
            for a, k in enumerate(np.flatnonzero(lk)):
                sig = p.s_sig[k]
                # envelopes: e - ehi <= 0 ; e - elo >= 0
                r1 = add_rows(P * H, -np.inf, 0.0).reshape(P, H)
                put(r1, ie[k], 1.0)
                put(r1, ihi[a][:, None] + 0 * ie[k], -1.0)
                r2 = add_rows(P * H, 0.0, np.inf).reshape(P, H)
                put(r2, ie[k], 1.0)
                put(r2, ilo[a][:, None] + 0 * ie[k], -1.0)
                # st_link[j]: B_{j+} - (1-sig)^h_j B_j - e_{rep(j), h_j} = 0 (cyclic over blocks)
                jn = (np.arange(nb) + 1) % nb
                rl = add_rows(nb, 0.0, 0.0)
                put(rl, ib[a][jn], 1.0)
                put(rl, ib[a], -(1 - sig) ** hj)
                put(rl, ie[k][rep, hj - 1], -1.0)
                # st_link_hi: B_j + ehi_rep <= xE + E0 ; st_link_lo: (1-sig)^72 B_j + elo_rep >= 0
                rh = add_rows(nb, -np.inf, p.s_e0[k])
                put(rh, ib[a], 1.0)
                put(rh, ihi[a][rep], 1.0)
                put(rh, np.full(nb, ixe[k]), -1.0)
                ro = add_rows(nb, 0.0, np.inf)
                put(ro, ib[a], (1 - sig) ** H)
                put(ro, ilo[a][rep], 1.0)
    cost = np.concatenate(cols.c)
    lo, hi = np.concatenate(cols.lo), np.concatenate(cols.hi)
    A = sp.csr_matrix((np.concatenate(rows_v), (np.concatenate(rows_i), np.concatenate(rows_j))), shape=(nr[0], n))
    rl_, rh_ = np.concatenate(rlo), np.concatenate(rhi)
    if objective is not None:                              # build-range mode: add cost row and optimise `objective`
        A = sp.vstack([A, sp.csr_matrix(cost[None, :])]).tocsr()
        rl_ = np.append(rl_, -np.inf)
        rh_ = np.append(rh_, z_cap * SC)
        cost = sense * objective
    inf = highspy.kHighsInf
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = n, A.shape[0]
    lp.col_cost_ = cost
    lp.col_lower_, lp.col_upper_ = np.where(np.isinf(lo), -inf, lo), np.where(np.isinf(hi), inf, hi)
    lp.row_lower_, lp.row_upper_ = np.where(np.isinf(rl_), -inf, rl_), np.where(np.isinf(rh_), inf, rh_)
    csc = A.tocsc()
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = csc.indptr, csc.indices, csc.data
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.setOptionValue("solver", method)
    h.setOptionValue("run_crossover", "on")
    h.setOptionValue("presolve", ("on" if A.shape[0] > 5000 else "off") if presolve == "auto" else presolve)
    h.setOptionValue("primal_feasibility_tolerance", tol)
    h.setOptionValue("dual_feasibility_tolerance", tol)
    h.setOptionValue("ipm_optimality_tolerance", 1e-10)
    h.passModel(lp)
    h.run()
    ok = h.getModelStatus() == highspy.HighsModelStatus.kOptimal
    s = h.getSolution()
    xs = np.array(s.col_value)
    rd = np.array(s.row_dual)
    pi = (rd[:Z * P * H].reshape(Z, P, H) / SC) / p.w[None, :, None] if len(rd) else np.zeros((Z, P, H))
    zval = float(cost @ xs) / SC if objective is None else float(np.concatenate(cols.c) @ xs) / SC
    return Result(z=zval, x=xs[ix], xp=xs[ixp], xe=xs[ixe], g=xs[ig.ravel()].reshape(G, P, H),
                  pi=pi, flow=xs[iflow.ravel()].reshape(L, P, H) if L else np.zeros((0, P, H)), use=xs[iu.ravel()].reshape(Z, P, H),
                  status="Optimal" if ok else str(h.getModelStatus()), cols=cols.names, sol=xs,
                  ipm_iters=int(h.getInfo().ipm_iteration_count), crossover_iters=int(h.getInfo().crossover_iteration_count),
                  basis_valid=h.getInfo().basis_validity == highspy.BasisValidity.kBasisValidityValid)


def build_range(p: Prob, groups: dict, z_star: float, eps: float = 1e-6) -> pd.DataFrame:
    """min / max of sum of the named build columns subject to LP cost <= z_star (1 + eps). `groups`: name -> list of
    ('x'|'xP'|'xE', index) pairs. Independent re-statement of gate-5b section 4 (build ranges)."""
    base = build_and_solve(p, "ipm")
    names = base.cols
    rows = []
    for gname, members in groups.items():
        obj = None
        for sense in (+1, -1):
            n = sum(sz for _, sz in names.values())
            obj = np.zeros(n)
            for kind, i in members:
                obj[names[kind][0] + i] = 1.0
            r = build_and_solve(p, "ipm", objective=obj, sense=sense, z_cap=z_star * (1 + eps))
            val = float(sum(r.sol[names[kind][0] + i] for kind, i in members))
            rows.append((gname, sense, val, r.status))
    out = {}
    for g, s, v, st in rows:
        out.setdefault(g, {})["min" if s == 1 else "max"] = v
    return pd.DataFrame([dict(group=g, x_min=v["min"], x_max=v["max"]) for g, v in out.items()])
