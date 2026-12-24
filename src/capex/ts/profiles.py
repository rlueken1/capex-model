"""Period data (the representative block's D, A, phi) and annual-total rescaling (formulation 7.1.5, 7.1.6)."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .config import TsConfig
from .features import DAILY
from .plan import Plan
from .source import DAY_H, Fleet, Source

SNAP = 1e-12
RESCALE_COLUMNS = ["series", "s_q", "residual", "residual_rel"]


@dataclass(frozen=True)
class PeriodData:
    """Hourly data of the P periods: demand (Z,P,72), availability (R,P,72) of `src.avail_ids`, daily-constant price (K,P,72)."""
    demand: np.ndarray
    avail: np.ndarray
    phi: np.ndarray


def copy_blocks(src: Source, rep_block: np.ndarray) -> PeriodData:
    """The representative blocks' data: phi_{f,p,t} is the price of day ceil(t/24) of the block (formulation 1.4)."""
    daily = src.blocks(src.daily(src.phi), DAILY)[0]
    return PeriodData(src.blocks(src.demand)[0][:, rep_block], src.blocks(src.avail)[0][:, rep_block],
                      np.repeat(daily[:, rep_block], DAY_H, axis=2))


def factors(total: np.ndarray, pre: np.ndarray, w: np.ndarray, forced: np.ndarray) -> np.ndarray:
    """s_q = (T_q - F_q)/C_q per series (7.1.6): T actual annual sum, F forced share, C non-forced share; snapped to 1."""
    per_period = pre.sum(axis=2) * w
    c, f = per_period[:, ~forced].sum(axis=1), per_period[:, forced].sum(axis=1)
    with np.errstate(divide="ignore", invalid="ignore"):
        s = np.where(c == 0, 1.0, (total - f) / c)
    return np.where(np.abs(s - 1) <= SNAP, 1.0, s)


def _scaled(pre: np.ndarray, s: np.ndarray, forced: np.ndarray) -> np.ndarray:
    post = pre.copy()
    post[:, ~forced] = pre[:, ~forced] * s[:, None, None]
    return post


def _rows(name: str, keys: list[str], s: np.ndarray, residual: np.ndarray, total: np.ndarray) -> list[dict]:
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.where(total == 0, 0.0, residual / total)
    return [{"series": f"{name}:{k}", "s_q": float(a), "residual": float(r), "residual_rel": float(q)}
            for k, a, r, q in zip(keys, s, residual, rel)]


def rescale(src: Source, fleet: Fleet, plan: Plan, cfg: TsConfig, w: np.ndarray, pre: PeriodData
            ) -> tuple[PeriodData, pd.DataFrame]:
    """Rescale non-forced periods to the actual annual load, VRE availability and fuel-price sums; forced periods never.
    Availability is then clipped at 1 and the clipped energy reported as `residual`."""
    forced, rows = plan.is_forced, []
    demand, avail, phi = pre.demand, pre.avail, pre.phi
    if cfg.rescale_on("load"):
        s = factors(src.demand.sum(axis=1), pre.demand, w, forced)
        demand = _scaled(pre.demand, s, forced)
        rows += _rows("load", list(src.zones), s, np.zeros(len(s)), src.demand.sum(axis=1))
    vre = [src.avail_ids.index(r) for r in fleet.vre_ids]
    if cfg.rescale_on("vre") and vre:
        total = src.avail[vre].sum(axis=1)
        s = factors(total, pre.avail[vre], w, forced)
        raw = _scaled(pre.avail[vre], s, forced)
        clipped = (np.maximum(raw - 1.0, 0.0).sum(axis=2) * w)[:, ~forced].sum(axis=1)
        avail = pre.avail.copy()
        avail[vre] = np.minimum(1.0, raw)
        rows += _rows("vre", list(fleet.vre_ids), s, clipped, total)
    if cfg.rescale_on("fuel") and src.hubs:
        total = DAY_H * src.daily(src.phi).sum(axis=1)
        s = factors(total, pre.phi, w, forced)
        phi = _scaled(pre.phi, s, forced)
        rows += _rows("fuel", list(src.hubs), s, np.zeros(len(s)), total)
    return replace(pre, demand=demand, avail=avail, phi=phi), pd.DataFrame(rows, columns=RESCALE_COLUMNS)


def sample_load(src: Source, rep_block: np.ndarray, forced: np.ndarray, w: np.ndarray, rescaled: bool
                ) -> tuple[np.ndarray, pd.DataFrame]:
    """Demand (Z,P,72) of given periods read from another hourly source on the same blocks, and its `ts_rescale` rows
    (formulation 7.0.12 item 4): the representative block's hours, times the source's own 7.1.6 load factor on the
    non-forced periods when `rescaled`."""
    pre = src.blocks(src.demand)[0][:, rep_block]
    if not rescaled:
        return pre, pd.DataFrame(columns=RESCALE_COLUMNS)
    total = src.demand.sum(axis=1)
    s = factors(total, pre, w, forced)
    return _scaled(pre, s, forced), pd.DataFrame(_rows("load", list(src.zones), s, np.zeros(len(s)), total),
                                                 columns=RESCALE_COLUMNS)
