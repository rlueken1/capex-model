"""Hook 6 additions and the `storage.link_*` health values for linked storage (formulation 7.2, 8.13)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .. import storage_link as sl
from .duals import Economics
from .solved import Solved

TOL_DUAL_REL = 1e-7


@dataclass(frozen=True)
class LinkReport:
    """Recomputed values behind `storage.link_recompute`, `storage.link_bounds`, `storage.link_duals` and the two output tables."""
    recompute: float       # max MWh deviation of st_soc, B_j (incl. year closure) and e^chr from the chronological recursion
    bounds: float          # max MWh violation of 0 <= e^chr <= E_r
    duals: float           # max relative stationarity residual of soc_hi / soc_lo
    storage_link: pd.DataFrame
    soc_chron: pd.DataFrame


def _stationarity(sv: Solved, link: sl.Linking) -> float:
    """7.2 dual table: for each envelope column, sum_t y^imax = sum_{j: rep(j)=p} y^hi when e_hi > 0 (sum_t y^imin = sum y^lo when
    e_lo < 0); at the variable's bound only the sign of the residual is restricted. Relative to max(1, |sum y|)."""
    tol_q = sv.case.tolerances.tol_q_abs_mw
    worst = 0.0
    for env, row, limit, sign in (("soc_hi", "st_imax", "st_link_hi", 1.0), ("soc_lo", "st_imin", "st_link_lo", -1.0)):
        y_env, acc = sv.row_dual(row).sum(axis=2), np.zeros((len(link.res), len(sv.case.periods)))
        np.add.at(acc, (slice(None), link.rep), sv.row_dual(limit))
        resid = y_env - acc
        interior = np.abs(sv.var(env)) > tol_q
        violation = np.where(interior, np.abs(resid), np.maximum(-sign * resid, 0.0))
        worst = max(worst, float((violation / np.maximum(1.0, np.abs(y_env))).max(initial=0.0)))
    return worst


def real_hours(link: sl.Linking) -> np.ndarray:
    """(J,T) bool: hour t of block j is a calendar hour, t <= h_j (the remainder block has h_r < T hours; 7.2)."""
    return np.arange(sl.T)[None, :] < link.hours[:, None]


def _tables(sv: Solved, eco: Economics, link: sl.Linking, b: np.ndarray, local: np.ndarray, chron: np.ndarray
            ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """`storage_link.csv` and `soc_chron.csv` (7.2 outputs); the link residual is B_{j+} - (1-sigma)^{h_j} B_j - e_{rep(j),h_j}
    recomputed from case data."""
    case, st = sv.case, sv.case.storage
    ids = np.asarray(st.ids, dtype=object)[link.res]
    n_l, n_j = b.shape
    sig = st.sigma[link.res][:, None]
    nxt = np.roll(b, -1, axis=1)
    residual = nxt - ((1 - sig) ** link.hours * b + local[np.arange(n_l)[:, None], np.arange(n_j), link.hours - 1])
    cap = (st.e0 + sv.var("xE"))[link.res]
    cycles = (case.w[None, :, None] * sv.var("dis")[link.res]).sum(axis=(1, 2)) / np.where(cap > 0, cap, np.nan)
    r, j = np.indices(b.shape)
    table = pd.DataFrame({
        "resource_id": ids[r.ravel()], "block_j": np.asarray(link.blocks)[j.ravel()], "soc_start_mwh": b.ravel(),
        "link_value_usd_mwh": -sv.row_dual("st_link").ravel(), "rent_en_usd_mwh": eco.rho_e_block[link.res].ravel(),
        "link_residual_mwh": residual.ravel(), "equiv_cycles_yr": np.repeat(cycles, n_j)})
    r, j, t = np.indices(chron.shape)
    real = real_hours(link)[j, t].ravel()
    soc = pd.DataFrame({"resource_id": ids[r.ravel()][real], "block_j": np.asarray(link.blocks)[j.ravel()][real],
                        "t": t.ravel()[real] + 1, "soc_mwh": chron.ravel()[real]})
    return table, soc


def link_report(sv: Solved, eco: Economics, link: sl.Linking) -> LinkReport:
    """Everything the linked-storage checks and outputs need, from the unscaled primal and case data (never matrix coefficients)."""
    case, st = sv.case, sv.case.storage
    e_rep = sv.var("soc")[link.res][:, link.rep, :]
    b = sv.var("soc_b")
    local = sl.local_trajectory(case, link, sv.var("ch"), sv.var("dis"))
    start = sl.chronological_start(case, link, local, b[:, 0])
    reported = sl.chronological_soc(case, link, b, e_rep)
    recomputed = sl.chronological_soc(case, link, start[:, :-1], local)
    recompute = max(float(np.abs(local - e_rep).max()), float(np.abs(start[:, :-1] - b).max()),
                    float(np.abs(start[:, -1] - b[:, 0]).max()), float(np.abs(recomputed - reported).max()))
    cap = (st.e0 + sv.var("xE"))[link.res][:, None, None]
    violation = np.maximum(-reported, reported - cap)
    bounds = float(violation[:, real_hours(link)].max(initial=0.0))
    table, soc = _tables(sv, eco, link, b, local, reported)
    return LinkReport(recompute, max(0.0, bounds), _stationarity(sv, link), table, soc)
