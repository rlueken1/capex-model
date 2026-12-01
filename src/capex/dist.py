"""Weighted empirical distributions: left-continuous quantiles and the exact Wasserstein-1 distance (formulation 7.1.8, 7.1.10 C2)."""
from __future__ import annotations

import math

import numpy as np


def weighted_cdf(values: np.ndarray, weights: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(sorted values, cumulative weight share); the last share is exactly 1."""
    order = np.argsort(values, kind="stable")
    share = np.cumsum(weights[order]) / weights.sum()
    share[-1] = 1.0
    return values[order], share


def quantile_at(cdf: tuple[np.ndarray, np.ndarray], u: np.ndarray) -> np.ndarray:
    """Q(u) = inf{x : F(x) >= u} (left-continuous, no interpolation)."""
    values, share = cdf
    return values[np.minimum(np.searchsorted(share, u, side="left"), len(values) - 1)]


def w1(a: tuple[np.ndarray, np.ndarray], b: tuple[np.ndarray, np.ndarray], lo: float = 0.0, hi: float = 1.0) -> float:
    """Exact integral of |Q_a - Q_b| over u in [lo, hi]: both quantile functions are step functions, merged on the
    union of their breakpoints (no binning)."""
    breaks = np.unique(np.clip(np.concatenate([[lo, hi], a[1], b[1]]), lo, hi))
    mid = (breaks[:-1] + breaks[1:]) / 2
    return math.fsum(np.abs(quantile_at(a, mid) - quantile_at(b, mid)) * np.diff(breaks))


def quantile_rmse(a: tuple[np.ndarray, np.ndarray], b: tuple[np.ndarray, np.ndarray], n: int = 100) -> float:
    """RMSE of the two quantile functions at u = (i + 0.5)/n."""
    u = (np.arange(n) + 0.5) / n
    return float(np.sqrt(np.mean((quantile_at(a, u) - quantile_at(b, u)) ** 2)))
