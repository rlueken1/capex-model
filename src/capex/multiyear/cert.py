"""Build certificates per build column (r, v) (formulation 7.0.6, 3.1): cost and rent from case data and duals."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..audit.build_cert import (COLUMNS, EPS_X, BuildCert, certificates, column_status, judge, market_terms,
                                revenue_identity)
from ..audit.duality import duality_report
from ..audit.duals import economic_duals
from ..audit.solved import Solved
from .recompute import Recomputed
from .rents import Rents

CERT_COLUMNS = [COLUMNS[0], "vintage", *COLUMNS[1:]]


def _cost_lp(sv: Solved, name: str) -> np.ndarray:
    """The block's objective coefficients, unscaled (formulation 6.1)."""
    return sv.lp.cols[name].view(sv.lp.c * sv.lp.col_scale) / (sv.lp.scaling.k_c * sv.lp.scaling.s_obj)


def _values(sv: Solved, own: Recomputed, rent: Rents, name: str) -> dict[str, np.ndarray]:
    """(resources, vintages) arrays of one build family."""
    c = own.families[name].cost
    b = sv.case.my.builds[name]
    return {"x": sv.var(name), "x_max": b.xmax, "c_data": c, "c_lp": _cost_lp(sv, name), "rent": rent.pv[name],
            "s_solver": sv.col_dual(name), "s_recomp": c - rent.effective[name], "fixed": b.fixed}


def _frame(sv: Solved, ids: tuple, zone: np.ndarray, tech: np.ndarray, keep: np.ndarray, column: str,
           values: dict[str, np.ndarray]) -> pd.DataFrame:
    r, v = np.nonzero(keep[:, None] & sv.case.my.builds["x" if column == "x" else "xP"].present)
    return pd.DataFrame({"resource_id": np.asarray(ids, dtype=object)[r], "vintage": np.asarray(sv.case.my.vintages)[v],
                         "zone": np.asarray(sv.case.zones, dtype=object)[zone[r]], "tech": tech[r], "column": column,
                         **{k: a[r, v] for k, a in values.items()}})


def _combined(power: dict, energy: dict, delta: np.ndarray) -> dict[str, np.ndarray]:
    """Fixed duration: the column xP + delta xE in $/MW-yr (x and x_max are the power column's)."""
    out = {k: power[k] + delta[:, None] * energy[k] for k in ("c_data", "c_lp", "rent", "s_solver", "s_recomp")}
    return {"x": power["x"], "x_max": power["x_max"], "fixed": power["fixed"], **out}


def _columns(sv: Solved, own: Recomputed, rent: Rents) -> pd.DataFrame:
    gen, st = sv.case.gen, sv.case.storage
    frames = [_frame(sv, gen.ids, gen.zone, gen.tech, gen.status == "candidate", "x", _values(sv, own, rent, "x"))]
    cand = st.status == "candidate"
    if cand.any():
        power, energy = _values(sv, own, rent, "xP"), _values(sv, own, rent, "xE")
        fixed = st.dur_lo == st.dur_hi                                 # NaN != NaN -> separate columns
        where = (st.ids, st.zone, st.tech)
        frames += [_frame(sv, *where, cand & fixed, "xP+dxE", _combined(power, energy, np.nan_to_num(st.dur_hi))),
                   _frame(sv, *where, cand & ~fixed, "xP", power), _frame(sv, *where, cand & ~fixed, "xE", energy)]
    return pd.concat(frames, ignore_index=True)


def fixed_status(x: np.ndarray, x_max: np.ndarray, rent_above_cost: np.ndarray, fixed: np.ndarray | bool = False) -> np.ndarray:
    """Status band of a build column; a column fixed at 0 (X^max = 0) or at an earlier window's decision (`fixed`) sits
    on both bounds, so it is reported on the side its reduced cost allows (formulation 7.0.14 item 2, 7.0.11 item 7)."""
    return np.where(fixed | (x_max <= EPS_X), np.where(rent_above_cost, "at_max", "at_zero"), column_status(x, x_max))


def _market(views: list[Solved], omega: np.ndarray) -> tuple[dict[str, float], float]:
    """The C6 terms in present value, and C5 as the worst year."""
    total: dict[str, float] = {}
    c5 = 0.0
    for view, weight in zip(views, omega):
        eco = economic_duals(view)
        for key, value in market_terms(view, eco).items():
            total[key] = total.get(key, 0.0) + weight * value
        c5 = max(c5, revenue_identity(view, eco))
    return total, c5


def build_certificates(sv: Solved, views: list[Solved], own: Recomputed, rent: Rents) -> BuildCert:
    cols = _columns(sv, own, rent)
    status = fixed_status(cols["x"].to_numpy(float), cols["x_max"].to_numpy(float), cols["s_recomp"].to_numpy(float) < 0,
                          cols["fixed"].to_numpy(bool))
    cols = judge(sv, cols, status)
    market, c5 = _market(views, own.omega)
    return certificates(sv, cols, duality_report(sv), market, c5, CERT_COLUMNS)
