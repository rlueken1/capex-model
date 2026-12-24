"""`ra.prm` under my.mode = multi (formulation 7.9.3-7.9.4): capacity price per year and PV zero profit with kappa."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..audit import prm
from ..audit.report import Audit
from ..audit.solved import Solved
from .recompute import Recomputed
from .rents import Rents

TOL_PRICE = 1e-6


@dataclass(frozen=True)
class MultiPrm:
    price: pd.DataFrame
    zero_profit: tuple[float, str]


def _family(sv: Solved, own: Recomputed, rent: Rents, name: str) -> tuple[np.ndarray, np.ndarray]:
    """(c_{r,v}, effective PV rent) per MW of build; storage adds delta x the energy column (fixed duration)."""
    cost, pv = own.families[name].cost, rent.effective[name]
    if name == "xP":
        delta = np.nan_to_num(sv.case.storage.dur_lo)[:, None]
        cost, pv = cost + delta * own.families["xE"].cost, pv + delta * rent.effective["xE"]
    return cost, pv


def _columns(sv: Solved, own: Recomputed, rent: Rents, states: list[prm.State], builds: pd.DataFrame) -> pd.DataFrame:
    """One row per free candidate build column (r, v) with X^max > 0 (7.0.11 item 6); `unit` indexes generators then storage."""
    my = sv.case.my
    status = builds.set_index(["column", "resource_id", "vintage"])["status"]
    paid = np.stack([s.acc.eps * s.kappa * (s.slack > s.tol_q) for s in states], axis=1)    # (units, Y)
    frames, first = [], 0
    for name in ("x", "xP"):
        b = my.builds[name]
        cost, pv = _family(sv, own, rent, name)
        open_ = b.candidate[:, None] & (b.xmax > sv.case.tolerances.tol_q_abs_mw) & ~b.fixed   # fixed columns never set kappa
        r, v = np.nonzero(open_)
        ids, vintages = np.asarray(b.ids, dtype=object)[r], np.asarray(my.vintages)[v]
        slack_rev = np.einsum("y,rvy,ry->rv", own.omega, own.families[name].survival.astype(float),
                              paid[first:first + len(b.ids)])
        frames.append(pd.DataFrame({
            "setter": [f"{i}@{y}" for i, y in zip(ids, vintages)], "unit": first + r, "r": r, "v": v, "column": name,
            "status": [status[(name, i, y)] for i, y in zip(ids, vintages)], "cost": cost[r, v],
            "short": cost[r, v] - pv[r, v], "slack_rev": slack_rev[r, v]}))
        first += len(b.ids)
    return pd.concat(frames, ignore_index=True)


def _energy_rent(sv: Solved, rent: Rents, states: list[prm.State], k: int) -> np.ndarray:
    """R of year k per unit (rents by year include eps kappa)."""
    delta = np.nan_to_num(sv.case.storage.dur_lo)
    total = np.concatenate([rent.by_year["x"][:, k], rent.by_year["xP"][:, k] + delta * rent.by_year["xE"][:, k]])
    return total - states[k].acc.eps * states[k].kappa


def _year_columns(sv: Solved, own: Recomputed, rent: Rents, states: list[prm.State], cols: pd.DataFrame,
                  k: int) -> pd.DataFrame:
    """The columns alive in year k, with that year's rating, rent and slope omega_k eps."""
    alive = np.zeros(len(cols), bool)
    for name in ("x", "xP"):
        sel = (cols["column"] == name).to_numpy()
        alive[sel] = own.families[name].survival[cols.loc[sel, "r"], cols.loc[sel, "v"], k]
    out = cols[alive]
    unit = out["unit"].to_numpy(int)
    return out.assign(eps=states[k].acc.eps[unit], slope=own.omega[k] * states[k].acc.eps[unit],
                      rent=_energy_rent(sv, rent, states, k)[unit],
                      ok=out["short"].abs() <= TOL_PRICE * np.maximum(out["cost"].abs(), 1.0))


def multi_prm(sv: Solved, views: list[Solved], audits: list[Audit], own: Recomputed, rent: Rents,
              builds: pd.DataFrame) -> MultiPrm:
    states = [prm.state(v) for v in views]
    cols = _columns(sv, own, rent, states, builds)
    rows = []
    for k, (view, audit) in enumerate(zip(views, audits)):
        setter = audit.price_setter
        seen = None if setter is None else prm.hours(view, audit.economics, setter.table)
        rows.append(prm.price_row(states[k], _year_columns(sv, own, rent, states, cols, k), seen))
    return MultiPrm(pd.DataFrame(rows), prm.zero_profit_gap(cols))
