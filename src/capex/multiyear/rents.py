"""Rents of the multi-year solve from the hourly duals (formulation 7.0.6): per year, PV per vintage, and with the
duration duals the effective rent that the stationarity of a build column compares with its cost."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..audit.build_cert import gen_rent, storage_rents
from ..audit.prm import capacity_revenue
from ..audit.solved import Solved
from .data import BUILD_BLOCKS
from .recompute import Recomputed


@dataclass(frozen=True)
class Rents:
    by_year: dict[str, np.ndarray]     # R, R^P, R^E over (resources, years), undiscounted
    pv: dict[str, np.ndarray]          # sum_y omega_y s R over (resources, vintages)
    effective: dict[str, np.ndarray]   # pv, plus what the `st_dur_*` duals carry between power and energy


def _duration_duals(sv: Solved, row: str) -> np.ndarray:
    """Dual of a vintage duration row over (storage resources, vintages); 0 where the row does not exist."""
    st, out = sv.case.storage, np.zeros(sv.var("xP").shape)
    block = sv.lp.rows.get(row)
    if block is not None and block.size:
        index = [list(st.ids).index(r) for r in block.ids[0]]
        out[np.ix_(index, sv.case.my.year_pos)] = sv.row_dual(row).reshape(len(index), -1)
    return out


def rents(sv: Solved, views: list[Solved], own: Recomputed) -> Rents:
    """`views` are the per-year solves, whose duals are already divided by omega_y. Under ra.prm the power rents
    include the capacity payment eps kappa (7.9.3)."""
    storage = [storage_rents(v) for v in views]
    paid = [capacity_revenue(v) for v in views]
    by_year = {"x": np.stack([gen_rent(v) + g for v, (g, _) in zip(views, paid)], axis=1),
               "xP": np.stack([p + s for (p, _), (_, s) in zip(storage, paid)], axis=1),
               "xE": np.stack([e for _, e in storage], axis=1)}
    pv = {name: np.einsum("y,rvy,ry->rv", own.omega, own.families[name].survival.astype(float), by_year[name])
          for name in BUILD_BLOCKS}
    st = sv.case.storage
    lo, hi = _duration_duals(sv, "st_dur_lo"), _duration_duals(sv, "st_dur_hi")
    effective = {"x": pv["x"],
                 "xP": pv["xP"] - np.nan_to_num(st.dur_lo)[:, None] * lo - np.nan_to_num(st.dur_hi)[:, None] * hi,
                 "xE": pv["xE"] + lo + hi}
    return Rents(by_year, pv, effective)
