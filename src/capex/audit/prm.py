"""Hook 17 (formulation 7.9.3-7.9.5): capacity price, its price-setter, capacity mix and the `prm.*` recomputations.

Accreditation and requirement are recomputed here from the case tables; no matrix coefficient or RHS is read."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..data import days_in_year
from ..prm import AREA
from .duals import Economics
from .solved import Solved

TOL_ZERO_PROFIT = 1e-6
NOTE = ("ra.prm is on: CAPACITY_RENT / INVESTMENT_MARGIN hours recover investment cost net of the capacity payment "
        "epsilon x kappa (capacity_price.csv).")


@dataclass(frozen=True)
class Accreditation:
    year: int
    req: float                # MW UCAP
    classes: np.ndarray       # (generators then storage,)
    eps: np.ndarray


def accreditation(sv: Solved) -> Accreditation:
    case, year = sv.case, sv.case.prm.year
    ids = [*case.gen.ids, *case.storage.ids]
    classes = case.lp_tables["resources"].set_index("resource_id").loc[ids, "elcc_class"].to_numpy()
    elcc = case.tables["elcc"].set_index(["class", "year"])["elcc_frac"]
    need = case.tables["ra_requirement"].set_index("year").loc[year]
    pool = need.get("pool_ucap_frac", 1.0)
    req = float(need["peak_mw"] * (1.0 + need["irm_frac"]) * (1.0 if pd.isna(pool) else pool))
    return Accreditation(year, req, classes, elcc.loc[[(c, year) for c in classes]].to_numpy(float))


def capacity_revenue(sv: Solved) -> tuple[np.ndarray, np.ndarray]:
    """epsilon_r x kappa in $/MW-yr for (generators, storage); zeros when ra.prm is off."""
    n, n_st = len(sv.case.gen.ids), len(sv.case.storage.ids)
    if sv.case.prm is None:
        return np.zeros(n), np.zeros(n_st)
    value = accreditation(sv).eps * sv.row_dual("prm")[0]
    return value[:n], value[n:]


@dataclass(frozen=True)
class State:
    """The solved row of one model year, from case data and the primal."""
    acc: Accreditation
    kappa: float              # $/MW-yr UCAP
    icap: np.ndarray          # (units,) MW
    ucap: np.ndarray
    slack: float              # UCAP - Req, MW
    tol_q: float

    @property
    def tol_kappa(self) -> float:
        return max(1.0, 1e-6 * self.kappa)


def state(sv: Solved) -> State:
    acc, t = accreditation(sv), sv.case.tolerances
    icap = np.concatenate([sv.case.gen.k0 + sv.var("x"), sv.case.storage.p0 + sv.var("xP")])
    ucap = acc.eps * icap
    return State(acc, float(sv.row_dual("prm")[0]), icap, ucap, float(ucap.sum() - acc.req),
                 max(t.tol_q_abs_mw, t.tol_q_rel * acc.req))


def mix(st: State) -> pd.DataFrame:
    """capacity_mix.csv: installed and accredited MW by ELCC class."""
    table = pd.DataFrame({"class": st.acc.classes, "icap_mw": st.icap, "ucap_mw": st.ucap})
    table = table.groupby("class", as_index=False)[["icap_mw", "ucap_mw"]].sum()
    return table.assign(area=AREA, year=st.acc.year)[["area", "year", "class", "icap_mw", "ucap_mw"]]


@dataclass(frozen=True)
class Hours:
    """Per unit (generators then storage): does it earn energy rent in an hour with an unambiguous price, and is it ever
    at its capacity (formulation 7.9.4, sub-tag DEGENERATE)."""
    earns_outside: np.ndarray
    at_cap: np.ndarray


def _unit_hours(sv: Solved, eco: Economics) -> tuple[np.ndarray, np.ndarray]:
    """(earns rent, at capacity) over (units, P, T)."""
    gen, st, t = sv.case.gen, sv.case.storage, sv.case.tolerances
    k = (gen.k0 + sv.var("x"))[:, None, None]
    p, e = (st.p0 + sv.var("xP"))[:, None, None], (st.e0 + sv.var("xE"))[:, None, None]
    tol = t.tol_q_abs_mw
    earns = np.concatenate([gen.avail * eco.rho > t.tol_pi_abs,
                            (eco.rho_p > t.tol_pi_abs) | (eco.rho_e > t.tol_pi_abs)])
    used = sv.var("g")
    if sv.case.reserves is not None:               # `g = A K` reads "res_head binding" (7.3.7)
        used = used + sv.var("res_q")[:len(gen.ids)].sum(axis=1)
    at_cap = np.concatenate([(gen.avail > 0) & (used >= gen.avail * k - tol),
                             (sv.var("ch") + sv.var("dis") >= p - tol) | (sv.var("soc") >= e - tol)])
    return earns, at_cap


def hours(sv: Solved, eco: Economics, setter_table: pd.DataFrame) -> Hours:
    """`setter_table` is the hourly price-setter table (rows in zone, period, t order)."""
    ambiguous = ((setter_table["primary_class"] == "CAPACITY_RENT")
                 | setter_table["flags"].str.contains("DEGENERATE", na=False)).to_numpy().reshape(eco.pi.shape)
    earns, at_cap = _unit_hours(sv, eco)
    zone = np.concatenate([sv.case.gen.zone, sv.case.storage.zone])
    return Hours((earns & ~ambiguous[zone]).any(axis=(1, 2)), at_cap.any(axis=(1, 2)))


def single_columns(sv: Solved, st: State, rents: pd.DataFrame) -> pd.DataFrame:
    """One row per candidate build column of a single-year solve (rents table: excess_rent = R + eps kappa - C).

    short = C - R - eps kappa; slope = d(rent)/d(kappa) = eps; slack_rev = the capacity payment a slack row must not pay."""
    unit = np.flatnonzero(rents["build_status"].to_numpy() != "existing")
    xmax = np.concatenate([sv.case.gen.xmax, sv.case.storage.xp_max])[unit]
    unit = unit[xmax > sv.case.tolerances.tol_q_abs_mw]
    eps, cost = st.acc.eps[unit], rents["cfix"].to_numpy(float)[unit]
    excess = rents["excess_rent"].to_numpy(float)[unit]
    with np.errstate(divide="ignore", invalid="ignore"):
        ok = np.abs(excess / eps) <= st.tol_kappa
    return pd.DataFrame({
        "setter": rents["resource_id"].to_numpy()[unit], "unit": unit, "eps": eps,
        "status": rents["build_status"].to_numpy()[unit], "cost": cost, "rent": excess + cost - eps * st.kappa,
        "short": -excess, "slope": eps, "ok": ok, "slack_rev": eps * st.kappa * (st.slack > st.tol_q)})


def _degenerate(setters: pd.DataFrame, seen: Hours) -> bool:
    """Every setter with rent earns it only in ambiguous hours and none has zero rent without an at-cap hour."""
    unit = setters["unit"].to_numpy(int)
    paid = setters["rent"].to_numpy(float) > 1e-6 * np.maximum(setters["cost"].to_numpy(float), 1.0)
    return not (seen.earns_outside[unit] & paid).any() and not (~paid & ~seen.at_cap[unit]).any()


def _interval(st: State, live: pd.DataFrame) -> tuple[float, float]:
    """[kappa_lo, kappa_hi] left open by the columns at their bounds."""
    implied = st.kappa + live["short"] / live["slope"]
    lo = max(0.0, implied[live["status"] == "at_max"].max() if (live["status"] == "at_max").any() else 0.0)
    hi = implied[live["status"] == "at_zero"].min() if (live["status"] == "at_zero").any() else np.inf
    return float(lo), float(hi)


def _classify(st: State, cols: pd.DataFrame, seen: Hours | None) -> tuple[str, list[str], float, float]:
    """(class, setter ids, kappa_lo, kappa_hi) in the order of formulation 7.9.4."""
    none = (np.nan, np.nan)
    if st.slack < -st.tol_q:
        return "UNEXPLAINED", [], *none
    if st.slack > st.tol_q:
        return "PRM_SLACK" if st.kappa <= st.tol_kappa else "UNEXPLAINED", [], *none
    live = cols[cols["eps"] > 0]
    setters = live[live["status"] == "interior"]
    lo, hi = _interval(st, live)
    if not len(setters):
        inside = lo - st.tol_kappa <= st.kappa <= hi + st.tol_kappa
        return "PRM_DEGENERATE" if inside else "UNEXPLAINED", [], lo, hi
    if not setters["ok"].all():
        return "UNEXPLAINED", [], *none
    ids = sorted(setters["setter"])
    if seen is not None and _degenerate(setters, seen):
        return "PRM_MARGINAL_BUILD:DEGENERATE", ids, lo, hi
    return "PRM_MARGINAL_BUILD", ids, *none


def price_row(st: State, cols: pd.DataFrame, seen: Hours | None) -> dict:
    """The capacity_price.csv row of one area-year."""
    name, ids, lo, hi = _classify(st, cols, seen)
    return {"area": AREA, "year": st.acc.year, "kappa_mw_yr": st.kappa,
            "kappa_mw_day": st.kappa / days_in_year(st.acc.year), "class": name, "setter_ids": ";".join(ids),
            "kappa_lo": lo, "kappa_hi": hi, "req_mw": st.acc.req, "ucap_mw": float(st.ucap.sum()), "slack_mw": st.slack}


def recompute_gap(sv: Solved, st: State) -> float:
    """`prm.recompute` in units of its tolerances: max of shortfall / tol_q and the complementary slackness kappa x slack."""
    k = sv.lp.scaling.k_c * sv.lp.scaling.s_obj
    slackness = abs(st.kappa * st.slack) * k / max(1.0, abs(sv.z_lp) * k)
    return max(max(-st.slack, 0.0) / st.tol_q, slackness / sv.case.tolerances.comp_slack_scaled)


def zero_profit_gap(cols: pd.DataFrame) -> tuple[float, str]:
    """(worst relative violation, column) of the zero-profit identity with no capacity payment from a slack row."""
    short = (cols["short"] + cols["slack_rev"]).to_numpy(float)
    status = cols["status"].to_numpy()
    gap = np.select([status == "interior", status == "at_zero"], [np.abs(short), np.maximum(-short, 0.0)],
                    np.maximum(short, 0.0)) / np.maximum(np.abs(cols["cost"].to_numpy(float)), 1.0)
    if not len(gap):
        return 0.0, "no candidates"
    i = int(np.argmax(gap))
    return float(gap[i]), f"{cols['setter'].iloc[i]} {status[i]}"


@dataclass(frozen=True)
class PrmReport:
    price: pd.DataFrame               # capacity_price.csv
    mix: pd.DataFrame                 # capacity_mix.csv
    recompute: float
    zero_profit: tuple[float, str]


def prm_report(sv: Solved, eco: Economics, rents: pd.DataFrame, setter_table: pd.DataFrame | None) -> PrmReport:
    """All hook-17 results of one single-year solve."""
    st = state(sv)
    cols = single_columns(sv, st, rents)
    seen = None if setter_table is None else hours(sv, eco, setter_table)
    return PrmReport(pd.DataFrame([price_row(st, cols, seen)]), mix(st), recompute_gap(sv, st), zero_profit_gap(cols))
