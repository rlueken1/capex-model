"""Chronological reconstruction on the real calendar: monthly on/off-peak means and the on-peak mismatch (formulation 7.1.10 C3)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .sample import Prices, Sample

T_BLOCK = 72
BLOCKS = ("offpeak", "onpeak")
ON_PEAK_HE = (8, 23)           # PJM on-peak: HE08-HE23, Monday-Friday, no holidays (benchmarks section 2)


@dataclass(frozen=True)
class Hours:
    """Every reconstructed hour (J,72): its calendar month, on-peak flag, source (period, t) and whether it exists (remainder < 72 h)."""
    month: np.ndarray
    onpeak: np.ndarray
    rep_onpeak: np.ndarray
    period: np.ndarray
    valid: np.ndarray


def _onpeak(first_day: np.ndarray, hour: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(month, on-peak) of hour t (0-based) after `first_day` (datetime64[D], per block)."""
    day = first_day[:, None] + (hour // 24).astype("timedelta64[D]")
    weekday = (day.astype("int64") + 3) % 7                      # 1970-01-01 was a Thursday; Monday = 0
    he = hour % 24 + 1
    month = day.astype("datetime64[M]").astype("int64") % 12 + 1
    return month, (weekday < 5) & (he >= ON_PEAK_HE[0]) & (he <= ON_PEAK_HE[1])


def reconstruct(sample: Sample) -> Hours:
    """Each real block j takes its representative's hours t = 1..h_j but its own calendar (7.1.7)."""
    blocks = sample.blocks.sort_values("block_j")
    hour = np.broadcast_to(np.arange(T_BLOCK), (len(blocks), T_BLOCK))
    month, onpeak = _onpeak(pd.to_datetime(blocks["block_start_date"]).to_numpy("datetime64[D]"), hour)
    rep_start = pd.to_datetime(sample.periods["source_start_date"]).to_numpy("datetime64[D]")[sample.rep]
    _, rep_onpeak = _onpeak(rep_start, hour)
    return Hours(month, onpeak, rep_onpeak, sample.rep, hour < blocks["hours"].to_numpy()[:, None])


def onpeak_mismatch_share(hours: Hours) -> float:
    """Share of reconstructed on-peak hours whose representative hour was itself off-peak (reported, C3)."""
    real = hours.valid & hours.onpeak
    return float((real & ~hours.rep_onpeak).sum() / real.sum()) if real.any() else 0.0


def monthly_means(hours: Hours, prices: Prices) -> pd.DataFrame:
    """Mean reconstructed price per (month, block), the hours counted, and whether any of them is an interval hour (C3)."""
    price = prices.mid[hours.period]
    degenerate = prices.degenerate[hours.period]
    key = (hours.month * 2 + hours.onpeak)[hours.valid]
    count = np.bincount(key, minlength=26)
    total = np.bincount(key, weights=price[hours.valid], minlength=26)
    flagged = np.bincount(key, weights=degenerate[hours.valid], minlength=26) > 0
    present = np.flatnonzero(count)
    return pd.DataFrame({"month": present // 2, "block": [BLOCKS[k % 2] for k in present], "value": total[present] / count[present],
                         "n_obs": count[present], "degenerate_midpoint": flagged[present]})
