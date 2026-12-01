"""Daily max-min price spreads of the representative days (formulation 7.1.10 C4)."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .calendar import Hours
from .sample import Prices, Sample

DAY_H = 24


def day_counts(sample: Sample) -> np.ndarray:
    """(P,3) n_{p,k}: real days standing for day k of period p; a remainder block contributes only its first r_y days."""
    blocks = sample.blocks.sort_values("block_j")
    counts = np.zeros((len(sample.periods), 3), dtype=np.int64)
    for rep, hours in zip(sample.rep, blocks["hours"]):
        counts[rep, : hours // DAY_H] += 1
    return counts


def _day_view(values: np.ndarray) -> np.ndarray:
    return values.reshape(values.shape[0], -1, DAY_H)


def spreads(prices: Prices) -> tuple[np.ndarray, np.ndarray]:
    """(P,3) spread max - min of each representative day and whether the day holds an interval hour."""
    day = _day_view(prices.mid)
    return day.max(axis=2) - day.min(axis=2), _day_view(prices.degenerate).any(axis=2)


def spread_table(sample: Sample, location: str) -> pd.DataFrame:
    """`daily_spread.csv` rows of one location."""
    delta, flagged = spreads(sample.prices[location])
    n = day_counts(sample)
    p, k = np.indices(n.shape)
    keep = n.ravel() > 0
    return pd.DataFrame({"location": location, "period_id": sample.periods["period_id"].to_numpy()[p.ravel()][keep],
                         "day_k": k.ravel()[keep] + 1, "n_days": n.ravel()[keep], "spread_usd_mwh": delta.ravel()[keep],
                         "degenerate_midpoint": flagged.ravel()[keep]})


def monthly_mean_spread(sample: Sample, hours: Hours, location: str) -> pd.Series:
    """M1.5: mean over real days of the spread of the representative day, by calendar month (each real day its own month)."""
    delta, _ = spreads(sample.prices[location])
    month, real = hours.month[:, ::DAY_H], hours.valid[:, ::DAY_H]
    value = delta[hours.period[:, None], np.arange(3)]
    return pd.Series(value[real]).groupby(month[real]).mean().rename_axis("month")
