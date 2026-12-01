"""The weighted rep-period price sample of one run, read from its audit outputs only (formulation 7.1.10 C1)."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

SYSTEM = "system"
INTERVAL_FLAGS = ("DEGENERATE", "INVESTMENT_MARGIN", "BLACKOUT")     # price-setter flags of hours with a price interval (C2)


@dataclass(frozen=True)
class Prices:
    """One location's hourly prices over (period, t): scoring value (interval midpoint), envelope and interval flag."""
    mid: np.ndarray
    lo: np.ndarray
    hi: np.ndarray
    degenerate: np.ndarray


@dataclass(frozen=True)
class Sample:
    """`periods.csv`, `block_map.csv` and the prices of every location (zones, plus the load-weighted system if > 1 zone)."""
    periods: pd.DataFrame
    blocks: pd.DataFrame
    prices: dict[str, Prices]

    @property
    def weights(self) -> np.ndarray:
        return self.periods["weight_blocks"].to_numpy(float)

    @property
    def year(self) -> int:
        return int(str(self.blocks["block_start_date"].iloc[0])[:4])

    @property
    def rep(self) -> np.ndarray:
        """(J,) period position of each real block (block order)."""
        pos = {p: i for i, p in enumerate(self.periods["period_id"])}
        return self.blocks.sort_values("block_j")["period_id"].map(pos).to_numpy(np.int64)


def _grid(frame: pd.DataFrame, zones: list[str], periods: list[str], column: str) -> np.ndarray:
    """(Z,P,T) array of a (zone, period, t) table."""
    key = pd.MultiIndex.from_product([zones, periods, range(1, frame["t"].max() + 1)])
    return frame.set_index(["zone", "period", "t"])[column].reindex(key).to_numpy(float).reshape(len(zones), len(periods), -1)


def _interval(run_dir: Path, zones: list[str], periods: list[str], price: np.ndarray) -> Prices:
    """Zone prices (Z,P,T) with the §4 intervals: midpoint of [price_lo, price_hi] where the price-setter gives one (C2)."""
    lo, hi, degenerate = price, price, np.zeros(price.shape, bool)
    path = run_dir / "price_setter.csv"
    if path.exists():
        ps = pd.read_csv(path).rename(columns={"period_id": "period"})
        flagged = ps["flags"].fillna("").str.contains("|".join(INTERVAL_FLAGS)).astype(float)
        degenerate = _grid(ps.assign(flagged=flagged), zones, periods, "flagged").astype(bool)
        lo_ps, hi_ps = (_grid(ps, zones, periods, c) for c in ("price_lo", "price_hi"))
        lo, hi = np.where(degenerate & ~np.isnan(lo_ps), lo_ps, price), np.where(degenerate & ~np.isnan(hi_ps), hi_ps, price)
    return Prices(np.where(degenerate, (lo + hi) / 2, price), lo, hi, degenerate)


def _system(z: Prices, demand: np.ndarray) -> Prices:
    """Load-weighted system price pi^sys = sum_z D pi / sum_z D (C1); an hour is degenerate if any zone's is."""
    share = demand / demand.sum(axis=0)
    mix = lambda a: (share * a).sum(axis=0)                                  # noqa: E731
    return Prices(mix(z.mid), mix(z.lo), mix(z.hi), z.degenerate.any(axis=0))


def read_sample(run_dir: Path) -> Sample:
    """Read `zone_hourly.csv`, `price_setter.csv` (if any), `periods.csv` and `block_map.csv` of a run directory."""
    periods, blocks = pd.read_csv(run_dir / "periods.csv"), pd.read_csv(run_dir / "block_map.csv")
    zh = pd.read_csv(run_dir / "zone_hourly.csv")
    zones, pids = list(dict.fromkeys(zh["zone"])), list(periods["period_id"])
    price, demand = _grid(zh, zones, pids, "lmp_usd_mwh"), _grid(zh, zones, pids, "demand_mw")
    z = _interval(run_dir, zones, pids, price)
    prices = {zone: Prices(z.mid[i], z.lo[i], z.hi[i], z.degenerate[i]) for i, zone in enumerate(zones)}
    if len(zones) > 1:
        prices[SYSTEM] = _system(z, demand)
    return Sample(periods, blocks, prices)
