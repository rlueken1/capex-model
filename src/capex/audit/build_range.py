"""Build ranges (formulation 3.1, switch `audit.build_range`): per tech group, min and max of the summed build columns
over the optimal face, solved on the main LP plus one row c'x <= Z*(1 + eps)."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd
import scipy.sparse as sp

from ..data import build_range_mode
from ..errors import ModelError
from ..model import LP
from ..solver import make_solver
from .solved import Solved

EPS = 1e-6                  # relative slack on the objective cap
UNIQUE_REL = 1e-3           # unique: width <= UNIQUE_REL x sum of all candidate MW
COLUMNS = ["tech", "measure", "x_star", "x_min", "x_max", "width", "unique", "status_min", "status_max", "z_star", "eps"]


@dataclass(frozen=True)
class BuildRange:
    table: pd.DataFrame        # build_range.csv
    checks: list[dict]         # health rows: build.range_solve


def _groups(sv: Solved) -> dict[tuple[str, str], np.ndarray]:
    """{(tech, measure): LP column positions} of every candidate build column; storage MW is `mw`, storage MWh `mwh`."""
    gen, st, cols = sv.case.gen, sv.case.storage, sv.lp.cols
    out: dict[tuple[str, str], list[int]] = {}
    for block, tech, status, measure in (("x", gen.tech, gen.status, "mw"), ("xP", st.tech, st.status, "mw"),
                                         ("xE", st.tech, st.status, "mwh")):
        for i in np.flatnonzero(status == "candidate"):
            out.setdefault((str(tech[i]), measure), []).append(cols[block].offset + int(i))
    return {k: np.array(v, dtype=np.int64) for k, v in sorted(out.items())}


def _selected(sv: Solved, groups: dict) -> dict:
    mode = build_range_mode(sv.case.switches.get("audit.build_range"))
    if mode is True:
        return groups
    unknown = sorted(set(mode) - {tech for tech, _ in groups})
    if unknown:
        raise ModelError(f"audit.build_range names tech(s) without a candidate column: {unknown}")
    return {k: v for k, v in groups.items() if k[0] in mode}


def _capped(lp: LP, cap: float) -> LP:
    """The same LP plus the row c'x <= cap (scaled units); the caller swaps the objective."""
    return replace(lp, a=sp.vstack([lp.a, sp.csr_matrix(lp.c[None, :])]).tocsr(), row_lo=np.append(lp.row_lo, -np.inf),
                   row_hi=np.append(lp.row_hi, cap))


def _extreme(sv: Solved, capped: LP, solver, weight: np.ndarray, sense: int) -> tuple[float, str]:
    """min (sense=1) or max (sense=-1) of the weighted column sum, in I/O units; NaN unless Optimal."""
    sol = solver.solve(replace(capped, c=sense * weight))
    return (float(weight @ sol.x) if sol.optimal else np.nan), str(sol.status)


def build_ranges(sv: Solved) -> BuildRange:
    groups = _groups(sv)
    selected = _selected(sv, groups)
    lp, scale = sv.lp, sv.lp.col_scale
    z_scaled = float(lp.c @ sv.sol.x)
    capped = _capped(lp, z_scaled + EPS * abs(z_scaled))
    solver = make_solver(sv.case.solver_config)
    total_mw = sum(float(sv.x[idx].sum()) for (_, measure), idx in groups.items() if measure == "mw")
    rows = []
    for (tech, measure), idx in selected.items():
        weight = np.zeros(lp.n_cols)
        weight[idx] = 1.0 / scale[idx]
        (lo, s_lo), (hi, s_hi) = (_extreme(sv, capped, solver, weight, s) for s in (1, -1))
        rows.append({"tech": tech, "measure": measure, "x_star": float(sv.x[idx].sum()), "x_min": lo, "x_max": hi,
                     "width": hi - lo, "status_min": s_lo, "status_max": s_hi, "z_star": sv.z_lp, "eps": EPS})
    table = pd.DataFrame(rows, columns=[c for c in COLUMNS if c != "unique"])
    table.insert(COLUMNS.index("unique"), "unique", table["width"] <= UNIQUE_REL * total_mw)
    return BuildRange(table, [_check(table)])


def _check(table: pd.DataFrame) -> dict:
    bad = int(table[["x_min", "x_max"]].isna().any(axis=1).sum())
    detail = f"{len(table)} group(s), 2 auxiliary LPs each" + (f"; non-optimal: {', '.join(table['tech'][table[['x_min', 'x_max']].isna().any(axis=1)])}" if bad else "")
    return {"check_id": "build.range_solve", "family": "build", "status": "warn" if bad else "pass", "value": float(bad),
            "tolerance": 0.0, "detail": detail}
