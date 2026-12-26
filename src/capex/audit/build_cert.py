"""Build certificates C1-C7 and C9, linearity L1 (formulation 3.1; F-0.6 cases only).

Both sides are recomputed from case data. The cost side C^data comes from the case's `resources`, `finance`, `deflator`
and `construction_profiles` tables with the annuity code below, which re-codes formulation 5.2 and never imports
`capex.econ`. The rent side is unscaled duals times the availability of the case's period tables; no matrix coefficient
is read.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..data import Case
from . import reserves as reserve_audit
from .duality import DualityReport
from .duals import Economics, head_dual
from .prm import capacity_revenue
from .solved import Solved

EPS_X = 1e-3                       # MW (MWh): status band of a build column
TOL = {"c1": 1e-7, "c3": 1e-6, "c4": 1e-9, "c5": 1e-6, "c6": 1e-7, "c7": 1e-7, "c9": 1e-6}
TOL_C2 = {"standard": 1e-5}        # `exact` (and an absent audit_profile) is 1e-6
TOL_C2_EXACT = 1e-6
COLUMNS = ["resource_id", "zone", "tech", "column", "x", "x_max", "status", "c_data", "c_lp", "rent", "s_solver",
           "s_recomp", "rel_gap", "pass"]

# MACRS half-year-convention percentages (formulation 5.2), normalised on use.
MACRS = {5: (20.00, 32.00, 19.20, 11.52, 11.52, 5.76),
         7: (14.29, 24.49, 17.49, 12.49, 8.93, 8.92, 8.93, 4.46),
         15: (5.00, 9.50, 8.55, 7.70, 6.93, 6.23, 5.90, 5.90, 5.91, 5.90, 5.91, 5.90, 5.91, 5.90, 5.91, 2.95),
         20: (3.750, 7.219, 6.677, 6.177, 5.713, 5.285, 4.888, 4.522, 4.462, 4.461, 4.462, 4.461, 4.462,
              4.461, 4.462, 4.461, 4.462, 4.461, 4.462, 4.461, 2.231)}


@dataclass(frozen=True)
class BuildCert:
    columns: pd.DataFrame      # build_cert.csv: one row per judged column
    summary: pd.DataFrame      # build_cert_summary.csv: term, value, unit
    checks: list[dict]         # health rows of the `build` family


# ------------------------------------------------------------------------------------------------ cost side (5.2)
def _num(row: pd.Series, col: str) -> float:
    value = row.get(col)
    return float(value) if value is not None and pd.notna(value) else np.nan


def _crf(r: float, n: float) -> float:
    return 1.0 / n if abs(r) < 1e-9 else r * (1.0 + r) ** n / ((1.0 + r) ** n - 1.0)


def _kappa(r: float, profile: np.ndarray | None) -> float:
    """Interest during construction, mid-year spending: sum_k phi_k (1+r)^(L-k+0.5); 1 without a profile."""
    if profile is None:
        return 1.0
    k = np.arange(1, len(profile) + 1)
    return float(np.sum(profile * (1.0 + r) ** (len(profile) - k + 0.5)))


def _nominal_wacc(fin: pd.Series) -> float:
    fd, id_, ie, tax = (_num(fin, c) for c in ("debt_frac", "debt_rate_nominal", "equity_rate_nominal", "tax_rate"))
    return fd * id_ * (1.0 - tax) + (1.0 - fd) * ie


def _real_rate_and_pff(fin: pd.Series) -> tuple[float, float]:
    """Real WACC and project finance factor of a finance class (simple_crf: PFF = 1; atb_pff: (1 - T PVD)/(1 - T))."""
    infl = np.nan_to_num(_num(fin, "inflation_frac"))
    derived = not any(np.isnan(_num(fin, c)) for c in ("debt_frac", "debt_rate_nominal", "equity_rate_nominal", "tax_rate"))
    if not np.isnan(_num(fin, "wacc_real_frac")):
        r = _num(fin, "wacc_real_frac")
    elif not np.isnan(_num(fin, "wacc_nominal_frac")):
        r = (1.0 + _num(fin, "wacc_nominal_frac")) / (1.0 + infl) - 1.0
    else:
        r = (1.0 + _nominal_wacc(fin)) / (1.0 + infl) - 1.0
    if fin["mode"] == "simple_crf":
        return r, 1.0
    if not np.isnan(_num(fin, "pff")):
        return r, _num(fin, "pff")
    assert derived, f"finance class {fin.name}: atb_pff needs pff or tax/debt/equity/macrs inputs"
    shares = np.asarray(MACRS[int(_num(fin, "macrs_class_yr"))])
    shares = shares / shares.sum()
    pvd = float(np.sum(shares / (1.0 + _nominal_wacc(fin)) ** np.arange(1, len(shares) + 1)))
    tax = _num(fin, "tax_rate")
    return r, (1.0 - tax * pvd) / (1.0 - tax)


def pv_closed_form(rho: float, start: int, span: float, base: int) -> float:
    """Geometric closed form of sum_{tau=start}^{start+span-1} (1+rho)^-(tau-base), for the `my.*` checks (7.0.7)."""
    df = (1.0 + rho) ** -(start - base)
    return df * span if rho == 0 else df * -np.expm1(-span * np.log1p(rho)) / (rho / (1.0 + rho))


def cost_parts(row: pd.Series, fin: pd.DataFrame, profiles: pd.DataFrame | None, deflator: float,
               capex: str, override: str, fom: str) -> tuple[float, float]:
    """(a, FOM) of one component: (ANN(I), FOM), or (the override, 0); all deflated to the base dollar year."""
    if not np.isnan(_num(row, override)):
        return _num(row, override) * deflator, 0.0
    r, pff = _real_rate_and_pff(fin.loc[row["finance_class"]])
    profile = None
    if pd.notna(row.get("construction_profile_id")):
        sub = profiles[profiles["profile_id"] == row["construction_profile_id"]].sort_values("k")
        profile = sub["share_phi"].to_numpy(float)
    ann = _num(row, capex) * deflator * _kappa(r, profile) * pff * _crf(r, _num(row, "life_yr"))
    return ann, np.nan_to_num(_num(row, fom)) * deflator


def candidate_costs(case: Case) -> dict[str, tuple[float, float]]:
    """{resource_id: (C^P or C^fix in $/MW-yr, C^E in $/MWh-yr or NaN)} of every candidate, from the case tables."""
    res, fin = case.lp_tables["resources"], case.tables["finance"].set_index("finance_class")
    defl = case.tables["deflator"].set_index("year")["gdp_deflator_index"]
    profiles = case.tables.get("construction_profiles")
    out = {}
    for _, row in res[res["status"] == "candidate"].iterrows():
        d = defl[case.base_dollar_year] / defl[int(row["dollar_year"])]
        c_p = sum(cost_parts(row, fin, profiles, d, "capex_usd_mw", "cfix_override_usd_mw_yr", "fom_usd_mw_yr"))
        c_e = (sum(cost_parts(row, fin, profiles, d, "capex_usd_mwh", "cfix_e_override_usd_mwh_yr", "fom_usd_mwh_yr"))
               if row["type"] == "ST" else np.nan)
        out[row["resource_id"]] = (c_p, c_e)
    return out


# ------------------------------------------------------------------------------------------------ rent side (3, 7.2)
def gen_rent(sv: Solved) -> np.ndarray:
    """R_r = sum_{p,t} w_p A rho = -sum y_gen_max A, $/MW-yr (rho = -y/w)."""
    rent = -(head_dual(sv) * sv.case.gen.avail).sum(axis=(1, 2))
    if sv.case.reserves is not None:                      # ramp part (7.3.7)
        rent = rent + reserve_audit.ramp_rent(sv)[:len(sv.case.gen.ids)].sum(axis=(1, 2))
    return rent


def _block_sum(sv: Solved, name: str, n: int) -> np.ndarray:
    """-sum of the duals of a storage row family over everything but resource; resources without a row get 0."""
    out = np.zeros(n)
    blk = sv.lp.rows.get(name)
    if blk is not None and blk.size:
        ix = [list(sv.case.storage.ids).index(r) for r in blk.ids[0]]
        out[ix] = -sv.row_dual(name).reshape(len(ix), -1).sum(axis=1)
    return out


def storage_rents(sv: Solved) -> tuple[np.ndarray, np.ndarray]:
    """(R^P $/MW-yr, R^E $/MWh-yr): R^E from `st_emax` (unlinked) or `st_link_hi` (linked, sum_j rho^E_{r,j}; 7.2)."""
    n = len(sv.case.storage.ids)
    power = _block_sum(sv, "st_pwr", n)
    if sv.case.reserves is not None:                      # reserve power rent and ramp part (7.3.7)
        ramp = reserve_audit.ramp_rent(sv)[len(sv.case.gen.ids):].sum(axis=(1, 2))
        power = power + _block_sum(sv, "res_st_head", n) + ramp
    return power, _block_sum(sv, "st_emax", n) + _block_sum(sv, "st_link_hi", n)


def _duration_duals(sv: Solved) -> tuple[np.ndarray, np.ndarray]:
    """Duals of `st_dur_lo` / `st_dur_hi` per storage resource (0 where the row does not exist)."""
    n = len(sv.case.storage.ids)
    return -_block_sum(sv, "st_dur_lo", n), -_block_sum(sv, "st_dur_hi", n)


def column_status(x: np.ndarray, x_max: np.ndarray) -> np.ndarray:
    return np.where(x <= EPS_X, "at_zero", np.where(x >= x_max - EPS_X, "at_max", "interior"))


# ------------------------------------------------------------------------------------------------ columns
def _cost_lp(sv: Solved, block: str) -> np.ndarray:
    """The block's objective coefficients in $/MW-yr or $/MWh-yr: c~ k_j / (k_C s_obj) (formulation 6.1)."""
    return sv.lp.cols[block].view(sv.lp.c * sv.lp.col_scale) / (sv.lp.scaling.k_c * sv.lp.scaling.s_obj)


def _frame(sv: Solved, idx: np.ndarray, zone: np.ndarray, tech: np.ndarray, ids: tuple, name: str, **v: np.ndarray) -> pd.DataFrame:
    return pd.DataFrame({"resource_id": np.asarray(ids, dtype=object)[idx],
                         "zone": np.asarray(sv.case.zones, dtype=object)[zone[idx]], "tech": tech[idx],
                         "column": name, **{k: a[idx] for k, a in v.items()}})


def _cost_vector(costs: dict, ids: tuple, k: int) -> np.ndarray:
    """C^data of component k per resource (NaN for non-candidates)."""
    return np.array([costs.get(i, (np.nan, np.nan))[k] for i in ids], dtype=float)


def _gen_columns(sv: Solved, costs: dict) -> pd.DataFrame:
    gen = sv.case.gen
    idx = np.flatnonzero(gen.status == "candidate")
    c = _cost_vector(costs, gen.ids, 0)[idx]
    r = (gen_rent(sv) + capacity_revenue(sv)[0])[idx]
    x = sv.var("x")
    return _frame(sv, idx, gen.zone, gen.tech, gen.ids, "x", x=x, x_max=gen.xmax, c_lp=_cost_lp(sv, "x"),
                  s_solver=sv.col_dual("x")).assign(c_data=c, rent=r, s_recomp=c - r)


def _storage_columns(sv: Solved, costs: dict) -> pd.DataFrame:
    """Fixed duration: the combined column xP + delta xE ($/MW-yr); otherwise xP and xE, with the duration duals in s_recomp
    (check 5 formulas)."""
    st = sv.case.storage
    idx = np.flatnonzero(st.status == "candidate")
    if not len(idx):
        return pd.DataFrame(columns=COLUMNS[:-2])
    cp, ce = _cost_vector(costs, st.ids, 0), _cost_vector(costs, st.ids, 1)
    r_p, r_e = storage_rents(sv)
    r_p = r_p + capacity_revenue(sv)[1]
    y_lo, y_hi = _duration_duals(sv)
    s_p = cp - r_p + np.nan_to_num(st.dur_lo) * y_lo + np.nan_to_num(st.dur_hi) * y_hi
    s_e = ce - r_e - y_lo - y_hi
    lp_p, lp_e = _cost_lp(sv, "xP"), _cost_lp(sv, "xE")
    sol_p, sol_e = sv.col_dual("xP"), sv.col_dual("xE")
    fixed = (st.dur_lo == st.dur_hi)                              # NaN == NaN is False: no or one-sided bound -> separate
    d = np.nan_to_num(st.dur_hi)
    same = dict(zone=st.zone, tech=st.tech, ids=st.ids)
    comb = np.intersect1d(idx, np.flatnonzero(fixed))
    sep = np.setdiff1d(idx, comb)
    xp, xe = sv.var("xP"), sv.var("xE")
    frames = [_frame(sv, comb, name="xP+dxE", x=xp, x_max=st.xp_max, c_data=cp + d * ce, c_lp=lp_p + d * lp_e,
                     rent=r_p + d * r_e, s_solver=sol_p + d * sol_e, s_recomp=s_p + d * s_e, **same),
              _frame(sv, sep, name="xP", x=xp, x_max=st.xp_max, c_data=cp, c_lp=lp_p, rent=r_p, s_solver=sol_p,
                     s_recomp=s_p, **same),
              _frame(sv, sep, name="xE", x=xe, x_max=st.xe_max, c_data=ce, c_lp=lp_e, rent=r_e, s_solver=sol_e,
                     s_recomp=s_e, **same)]
    return pd.concat(frames, ignore_index=True)


def _denominator(c_data: pd.Series) -> pd.Series:
    return c_data.where(c_data > 0, 1.0)


def _gaps(cols: pd.DataFrame) -> pd.DataFrame:
    """C2/C3 margin (rel_gap), C4 and C9 relative gaps per judged column. Effective rent = C - s_recomp, which is the
    rent where no duration dual enters (generators, combined storage column, storage without duration rows)."""
    c = _denominator(cols["c_data"])
    margin = -cols["s_recomp"] / c                                            # (R_eff - C)/C
    status = cols["status"]
    rel = np.select([status == "interior", status == "at_zero"], [margin.abs(), margin], default=-margin)
    return pd.DataFrame({"rel_gap": rel, "c4": (cols["c_data"] - cols["c_lp"]).abs() / c,
                         "c9": (cols["s_recomp"] - cols["s_solver"]).abs() / c})


def judge(sv: Solved, cols: pd.DataFrame, status: np.ndarray) -> pd.DataFrame:
    """Add `status`, `rel_gap` (C2 interior, else C3 margin) and `pass` (C2/C3/C4/C9) to the judged columns."""
    cols = cols.assign(status=status)
    gaps = _gaps(cols)
    tol_c2 = TOL_C2.get(sv.case.audit_profile, TOL_C2_EXACT)
    ok2 = np.where(cols["status"] == "interior", gaps["rel_gap"] <= tol_c2, gaps["rel_gap"] <= TOL["c3"])
    cols["rel_gap"] = gaps["rel_gap"]
    cols["pass"] = ok2 & (gaps["c4"] <= TOL["c4"]) & (gaps["c9"] <= TOL["c9"])
    return cols


def build_columns(sv: Solved, costs: dict) -> pd.DataFrame:
    cols = pd.concat([_gen_columns(sv, costs), _storage_columns(sv, costs)], ignore_index=True)
    return judge(sv, cols, column_status(cols["x"].to_numpy(float), cols["x_max"].to_numpy(float)))[COLUMNS]


def duration_violation(sv: Solved) -> float:
    """C9 primal leg: max of xE - dur_hi xP and dur_lo xP - xE (MWh) over candidate storage with a duration row, relative
    to max(1, xE); invisible to the dual recompute when the rows are missing from the LP (M22)."""
    st = sv.case.storage
    cand = st.status == "candidate"
    xp, xe = sv.var("xP"), sv.var("xE")
    shape = (-1,) + (1,) * (xp.ndim - 1)                      # a trailing vintage axis under my.mode = multi
    cand, dur_lo, dur_hi = (a.reshape(shape) for a in (cand, st.dur_lo, st.dur_hi))
    with np.errstate(invalid="ignore"):
        hi = np.where(cand & np.isfinite(dur_hi), xe - dur_hi * xp, 0.0)
        lo = np.where(cand & np.isfinite(dur_lo), dur_lo * xp - xe, 0.0)
    return float((np.maximum(hi, lo) / np.maximum(1.0, xe)).max(initial=0.0))


# ------------------------------------------------------------------------------------------------ C5, C6
def revenue_identity(sv: Solved, eco: Economics) -> float:
    """C5: max relative gap of sum w (pi - MC) g = R K (storage: sum w [pi (d - c) - VOM d] = R^P P + R^E E) over candidates,
    with MC from the case tables; relative to max(1, |R K|)."""
    case, gen, st = sv.case, sv.case.gen, sv.case.storage
    w = case.w[None, :, None]
    cand = gen.status == "candidate"
    lhs = (w * (eco.pi[gen.zone] - gen.mc) * sv.var("g")).sum(axis=(1, 2))
    paid = np.zeros(len(gen.ids) + len(st.ids))
    if case.reserves is not None:
        paid = reserve_audit.revenue(sv) - reserve_audit.tiebreak_cost(sv)     # net price of an award (7.3.16 B.4)
    lhs = lhs + paid[:len(gen.ids)]
    rhs = gen_rent(sv) * (gen.k0 + sv.var("x"))
    gap = (np.abs(lhs - rhs) / np.maximum(1.0, np.abs(rhs)))[cand]
    if len(st.ids):
        r_p, r_e = storage_rents(sv)
        s_lhs = (w * (eco.pi[st.zone] * (sv.var("dis") - sv.var("ch")) - st.vom[:, None, None] * sv.var("dis"))).sum(axis=(1, 2))
        s_lhs = s_lhs + paid[len(gen.ids):]
        s_rhs = r_p * (st.p0 + sv.var("xP")) + r_e * (st.e0 + sv.var("xE"))
        gap = np.concatenate([gap, (np.abs(s_lhs - s_rhs) / np.maximum(1.0, np.abs(s_rhs)))[st.status == "candidate"]])
    return float(gap.max(initial=0.0))


def market_terms(sv: Solved, eco: Economics) -> dict[str, float]:
    """The C6 terms of one year: money paid sum w pi D, rents of existing capacity, congestion rent and blackout rent."""
    case, gen, st = sv.case, sv.case.gen, sv.case.storage
    w = case.w[None, :, None]
    existing = float((gen_rent(sv) * gen.k0).sum())
    if len(st.ids):
        r_p, r_e = storage_rents(sv)
        existing += float((r_p * st.p0 + r_e * st.e0).sum())
    paid = {}
    if case.prm is not None:           # capacity payments to new capacity: they pay part of the investment in Z
        value_g, value_s = capacity_revenue(sv)
        paid = {"capacity_new": -float(value_g @ sv.var("x") + value_s @ sv.var("xP"))}
    if case.reserves is not None:
        paid |= reserve_audit.market_terms(sv)
    return paid | {"money": float((w * eco.pi * case.demand).sum()), "existing": existing,
            "congestion": float((w * eco.mu_link * sv.var("flow")).sum()),
            "blackout": float((w * (eco.pi - case.voll) * sv.var("use")).sum())}


def money_terms(z_lp: float, market: dict[str, float], cols: pd.DataFrame) -> dict[str, float]:
    """C6 (Schweppe et al. 1988): sum w pi D = Z^LP + existing rents + at-max rents + congestion rent + blackout rent."""
    at_max = cols[cols["status"] == "at_max"]
    money = market["money"]
    terms = {"c6_money_usd_yr": money, "c6_z_lp_usd_yr": z_lp, "c6_rent_existing_usd_yr": market["existing"],
             "c6_rent_at_max_usd_yr": float((-at_max["s_recomp"] * at_max["x_max"]).sum()),
             "c6_congestion_rent_usd_yr": market["congestion"], "c6_blackout_rent_usd_yr": market["blackout"]}
    if "capacity_new" in market:
        terms["c6_capacity_rev_new_usd_yr"] = market["capacity_new"]
    value = market.get("reserve_value")
    if value is not None:
        terms |= {"c6_reserve_value": value, "c6_ordc_step_rent": market["ordc_step_rent"]}
    residual = money + (value or 0.0) - sum(v for k, v in terms.items() if k not in ("c6_money_usd_yr", "c6_reserve_value"))
    return {**terms, "c6_residual_usd_yr": residual, "c6_rel_residual": abs(residual) / max(1.0, abs(money))}


# ------------------------------------------------------------------------------------------------ C1, C7, L1
def _solver_terms(sv: Solved, duality: DualityReport) -> dict[str, float]:
    sol, k = sv.sol, sv.lp.scaling.k_c * sv.lp.scaling.s_obj
    return {"c1_z_primal_usd_yr": float(sv.lp.c @ sol.x) / k, "c1_z_dual_duals_usd_yr": duality.z_dual_usd,
            "c1_rel_gap_duals": duality.rel_gap,
            "c1_rel_gap_solver": np.nan if sol.objective_gap is None else sol.objective_gap,
            "c7_optimal": float(sol.optimal),
            "c7_max_primal_infeasibility": np.nan if sol.max_primal_infeasibility is None else sol.max_primal_infeasibility,
            "c7_max_dual_infeasibility": np.nan if sol.max_dual_infeasibility is None else sol.max_dual_infeasibility}


def _unit(term: str) -> str:
    for key, unit in (("usd_yr", "$/yr"), ("c6_reserve_value", "$/yr"), ("c6_ordc_step_rent", "$/yr"), ("infeasibility", "scaled LP units"), ("optimal", "flag")):
        if key in term:
            return unit
    return "ratio"


def _row(check_id: str, value: float, tolerance: float, detail: str = "", fail: bool | None = None) -> dict:
    bad = value > tolerance if fail is None else fail
    return {"check_id": check_id, "family": "build", "status": "fail" if bad else "pass", "value": float(value),
            "tolerance": float(tolerance), "detail": detail}


def _info(check_id: str, detail: str) -> dict:
    return {"check_id": check_id, "family": "build", "status": "pass", "value": np.nan, "tolerance": np.nan, "detail": detail}


def _worst(ids: pd.Series, values: np.ndarray) -> str:
    return f"worst: {ids.iloc[int(np.argmax(values))]}" if len(values) else ""


def _column_checks(sv: Solved, cols: pd.DataFrame, c5: float) -> list[dict]:
    """C2, C3, C4, C5, C9 rows; `no candidates` passes (a case without candidate columns)."""
    names = ["build.zero_profit_data", "build.bound_rent", "build.cost_recompute", "build.revenue_identity_data",
             "build.reduced_cost"]
    if not len(cols):
        return [_info(n, "no candidates") | {"value": 0.0} for n in names]
    gaps = _gaps(cols)
    margin, c4, c9 = (gaps[k].to_numpy(float) for k in ("rel_gap", "c4", "c9"))
    inter = (cols["status"] == "interior").to_numpy()
    tol_c2 = TOL_C2.get(sv.case.audit_profile, TOL_C2_EXACT)
    return [_row(names[0], margin[inter].max(initial=0.0), tol_c2, _worst(cols["resource_id"][inter], margin[inter])),
            _row(names[1], margin[~inter].max(initial=0.0), TOL["c3"], "at_zero: R <= C; at_max: R >= C"),
            _row(names[2], c4.max(), TOL["c4"], _worst(cols["resource_id"], c4)),
            _row(names[3], c5, TOL["c5"], "sum w (pi - MC) g = R K from case data"),
            _row(names[4], max(c9.max(), duration_violation(sv)), TOL["c9"],
                 "s_recomp vs solver column dual, and the duration rows on the primal")]


def _run_checks(sv: Solved, terms: dict[str, float]) -> list[dict]:
    sol = sv.sol
    gaps = [terms["c1_rel_gap_duals"], terms["c1_rel_gap_solver"]]
    c1 = _row("build.dual_objective", np.nanmax(gaps), TOL["c1"], "strong duality and the solver's dual objective")
    if sol.objective_gap is None:
        c1["detail"] = "strong duality (duals); info: solver dual objective not exposed"
    infeas = [terms["c7_max_primal_infeasibility"], terms["c7_max_dual_infeasibility"]]
    if sol.max_primal_infeasibility is None:
        c7 = _info("build.solver_infeas", f"status {sol.status}; info: infeasibilities not exposed")
        c7["status"] = "pass" if sol.optimal else "fail"
    else:
        c7 = _row("build.solver_infeas", max(infeas), TOL["c7"], f"status {sol.status}; scaled units", fail=not sol.optimal or max(infeas) > TOL["c7"])
    c6 = _row("build.money_closure", terms["c6_rel_residual"], TOL["c6"], "sum w pi D = Z + rents + CR + BR"
              + (" + SR - sum w lambda R_bar" if "c6_reserve_value" in terms else ""))
    ints = int(np.count_nonzero(sol.integrality))
    return [c1, c6, c7, _row("build.linear", ints, 0, "integer or binary columns in the solver model")]


def certificates(sv: Solved, cols: pd.DataFrame, duality: DualityReport, market: dict[str, float], c5: float,
                 columns: list[str]) -> BuildCert:
    """The judged-column table, the run-level terms and the `build` health rows from the judged columns."""
    solver, money = _solver_terms(sv, duality), money_terms(sv.z_lp, market, cols)
    c1 = {k: v for k, v in solver.items() if k.startswith("c1")}
    terms = {**c1, **money, **{k: v for k, v in solver.items() if k not in c1}}
    summary = pd.DataFrame({"term": list(terms), "value": list(terms.values()), "unit": [_unit(t) for t in terms]})
    checks = _run_checks(sv, terms)
    return BuildCert(cols[columns], summary, [checks[0], *_column_checks(sv, cols, c5), *checks[1:]])


def build_certificates(sv: Solved, eco: Economics, duality: DualityReport) -> BuildCert:
    """All certificates of one F-0.6 run."""
    cols = build_columns(sv, candidate_costs(sv.case))
    return certificates(sv, cols, duality, market_terms(sv, eco), revenue_identity(sv, eco), COLUMNS)
