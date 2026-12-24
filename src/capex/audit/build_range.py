"""Build ranges (formulation 3.1, switch `audit.build_range`): per tech group, min and max of the summed build columns
over the optimal face, solved on the main LP plus one row c'x <= Z*(1 + eps). F-0.7 amendment (G6-5, DECISIONS 97):
a bound-implied extreme (x* at the group's summed column bound) is written without a solve; the rest warm-start from the
main basis on one HiGHS instance, each capped at max(RANGE_CAP_FLOOR_S, RANGE_CAP_REL x main solve)."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
import scipy.sparse as sp

from ..data import build_range_mode
from ..model import LP
from ..solver import Extreme, SolveStatus, make_solver
from .solved import Solved

EPS = 1e-6                  # relative slack on the objective cap
UNIQUE_REL = 1e-3           # unique: width <= UNIQUE_REL x sum of all candidate MW
RANGE_CAP_REL = 2.0         # per auxiliary solve time cap, x the main solve time ...
RANGE_CAP_FLOOR_S = 30.0    # ... but never below this (seconds)
BOUND_TOL = 1e-9            # x* within this (scaled units, per column) of its bound -> bound-implied extreme
COLUMNS = ["tech", "measure", "x_star", "x_min", "x_max", "width", "unique", "status_min", "status_max", "z_star", "eps"]


@dataclass(frozen=True)
class BuildRange:
    table: pd.DataFrame        # build_range.csv
    checks: list[dict]         # health rows: build.range_solve


def _groups(sv: Solved) -> dict[tuple, np.ndarray]:
    """{(tech, measure): LP column positions} of every candidate build column; storage MW is `mw`, storage MWh `mwh`.
    Under my.mode = multi the key is (tech, measure, vintage) (formulation 7.0.6); the fixed columns of a foresight
    window have no range (7.0.11 item 2e)."""
    gen, st, cols = sv.case.gen, sv.case.storage, sv.lp.cols
    my = sv.case.my
    out: dict[tuple, list[int]] = {}
    for block, tech, status, measure in (("x", gen.tech, gen.status, "mw"), ("xP", st.tech, st.status, "mw"),
                                         ("xE", st.tech, st.status, "mwh")):
        for i in np.flatnonzero(status == "candidate"):
            if my is None:
                out.setdefault((str(tech[i]), measure), []).append(cols[block].offset + int(i))
                continue
            free = my.builds[block].present[i] & ~my.builds[block].fixed[i]
            for j in np.flatnonzero(free):
                out.setdefault((str(tech[i]), measure, my.vintages[j]), []).append(int(cols[block].idx(i, j)))
    return {k: np.array(v, dtype=np.int64) for k, v in sorted(out.items())}


def _selected(sv: Solved, groups: dict) -> dict:
    mode = build_range_mode(sv.case.switches.get("audit.build_range"))
    if mode is True:
        return groups
    return {k: v for k, v in groups.items() if k[0] in mode}


def _capped(lp: LP, cap: float) -> LP:
    """The same LP plus the row c'x <= cap (scaled units); the caller swaps the objective."""
    return replace(lp, a=sp.vstack([lp.a, sp.csr_matrix(lp.c[None, :])]).tocsr(), row_lo=np.append(lp.row_lo, -np.inf),
                   row_hi=np.append(lp.row_hi, cap))


def _bound_implied(sv: Solved, idx: np.ndarray, sense: int) -> bool:
    """x* is feasible on the capped face, so x* at the summed column bound in the solve's direction is that extreme."""
    x, bound = sv.sol.x[idx], (sv.lp.col_lo if sense == 1 else sv.lp.col_hi)[idx]
    return bool(np.all(np.isfinite(bound)) and np.all(np.abs(x - bound) <= BOUND_TOL * np.maximum(1.0, np.abs(bound))))


def _solve_extremes(sv: Solved, capped: LP, objectives: list[np.ndarray]) -> list[Extreme]:
    solver = make_solver(sv.case.solver_config)
    cap_s = max(RANGE_CAP_FLOOR_S, RANGE_CAP_REL * sv.sol.solve_time_s)
    if hasattr(solver, "extremes"):
        return solver.extremes(capped, objectives, sv.sol.basis, cap_s)
    out = []                                  # adapters without a warm-start route: one cold solve each, uncapped
    for c in objectives:
        sol = solver.solve(replace(capped, c=c))
        out.append(Extreme(float(sol.objective) if sol.optimal else np.nan, sol.status, sol.solve_time_s, False))
    return out


def build_ranges(sv: Solved) -> BuildRange:
    groups = _groups(sv)
    selected = _selected(sv, groups)
    lp, scale = sv.lp, sv.lp.col_scale
    z_scaled = float(lp.c @ sv.sol.x)
    capped = _capped(lp, z_scaled + EPS * abs(z_scaled))
    total_mw = sum(float(sv.x[idx].sum()) for key, idx in groups.items() if key[1] == "mw")
    jobs, results = [], {}
    for key, idx in selected.items():
        weight = np.zeros(lp.n_cols)
        weight[idx] = 1.0 / scale[idx]
        for sense in (1, -1):
            if _bound_implied(sv, idx, sense):
                bound = (sv.col_lo if sense == 1 else sv.col_hi)[idx]
                results[key, sense] = (float(bound.sum()), SolveStatus.OPTIMAL, "bound")
            else:
                jobs.append((key, sense, sense * weight))
    for (key, sense, _), ext in zip(jobs, _solve_extremes(sv, capped, [c for *_, c in jobs])):
        results[key, sense] = (sense * ext.objective, ext.status, "time limit" if ext.time_limit else "solved")
    rows, how = [], []
    columns = COLUMNS if sv.case.my is None else [COLUMNS[0], "vintage", *COLUMNS[1:]]
    for key, idx in selected.items():
        (lo, s_lo, h_lo), (hi, s_hi, h_hi) = results[key, 1], results[key, -1]
        rows.append({"tech": key[0], "measure": key[1], "x_star": float(sv.x[idx].sum()), "x_min": lo, "x_max": hi,
                     "width": hi - lo, "status_min": str(s_lo), "status_max": str(s_hi), "z_star": sv.z_lp, "eps": EPS,
                     **({"vintage": key[2]} if sv.case.my is not None else {})})
        how += [h_lo, h_hi]
    table = pd.DataFrame(rows, columns=[c for c in columns if c != "unique"])
    table.insert(columns.index("unique"), "unique", table["width"] <= UNIQUE_REL * total_mw)
    return BuildRange(table, [_check(table, how)])


def _check(table: pd.DataFrame, how: list[str]) -> dict:
    nan = table[["x_min", "x_max"]].isna().any(axis=1)
    bad = int(nan.sum())
    detail = (f"{len(table)} group(s), 2 extremes each: {how.count('solved')} solved, "
              f"{how.count('bound')} bound-implied, {how.count('time limit')} at the time limit")
    if bad:
        detail += f"; non-optimal: {', '.join(table['tech'][nan] + '/' + table['measure'][nan])}"
    return {"check_id": "build.range_solve", "family": "build", "status": "warn" if bad else "pass", "value": float(bad),
            "tolerance": 0.0, "detail": detail}
