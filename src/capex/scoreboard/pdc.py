"""Weighted price-duration curve metrics (formulation 7.1.10 C1, C2): exact Wasserstein-1, trimmed form, envelopes."""
from __future__ import annotations

import numpy as np

from ..dist import quantile_at, w1, weighted_cdf
from .sample import Prices

QUANTILES = (0.05, 0.25, 0.50, 0.75, 0.95, 0.99)     # signed quantile errors (C2)
PLOT_GRID = (np.arange(1000) + 0.5) / 1000           # u = 0.0005, 0.0015, ..., 0.9995 (C7)
HIGH_PRICE = 100.0                                   # $/MWh: share of hours above (C2)


def pdc_metrics(*, model_price: np.ndarray, model_weight: np.ndarray, ref_price: np.ndarray, ref_weight: np.ndarray,
                model_lo: np.ndarray | None = None, model_hi: np.ndarray | None = None,
                degenerate: np.ndarray | None = None, trim: float = 0.95) -> dict:
    """W1 of the weighted model sample to the reference, full and trimmed to u <= `trim`, with the lower / upper envelope
    (all interval hours at their lower / upper end) and `degenerate_midpoint` (an interval hour is in the sample). Relative
    values divide by the reference mean."""
    ref = weighted_cdf(np.asarray(ref_price, float), np.asarray(ref_weight, float))
    norm = float(np.average(ref_price, weights=ref_weight))
    dist = lambda v, hi=1.0: w1(weighted_cdf(np.asarray(v, float), np.asarray(model_weight, float)), ref, 0.0, hi)   # noqa: E731
    full, cut = dist(model_price), dist(model_price, trim)
    return {"w1": full, "w1_rel": full / norm, "w1_trim": cut, "w1_trim_rel": cut / norm,
            "w1_lo": dist(model_price if model_lo is None else model_lo), "w1_hi": dist(model_price if model_hi is None else model_hi),
            "norm": norm, "degenerate_midpoint": bool(degenerate is not None and np.any(degenerate))}


def flat(prices: Prices, weights: np.ndarray, field: str = "mid") -> tuple[np.ndarray, np.ndarray]:
    """(values, weights) of a location's sample: every hour of period p counts w_p real hours (C1)."""
    values = getattr(prices, field)
    return values.ravel(), np.repeat(weights, values.shape[1])


def signed_errors(model: tuple[np.ndarray, np.ndarray], ref: tuple[np.ndarray, np.ndarray]) -> dict[float, float]:
    """Q-hat(u) - Q(u) at the C2 probabilities."""
    u = np.asarray(QUANTILES)
    err = quantile_at(weighted_cdf(*model), u) - quantile_at(weighted_cdf(*ref), u)
    return dict(zip(QUANTILES, err))


def shares(sample: tuple[np.ndarray, np.ndarray]) -> dict[str, float]:
    """Weighted shares of hours with pi > $100 and pi <= 0 (C2)."""
    price, weight = sample
    share = lambda mask: float(weight[mask].sum() / weight.sum())             # noqa: E731
    return {"above_100": share(price > HIGH_PRICE), "at_or_below_0": share(price <= 0)}


def curve(sample: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    """Quantile curve on the plotting grid (for `pdc.csv`; the metrics above are exact, not from this grid)."""
    return quantile_at(weighted_cdf(*sample), PLOT_GRID)
