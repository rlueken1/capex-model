"""Gate 5 verifier library for the weighted PDC and calendar metrics (G5-4 part B). Written from docs/formulation.md F-0.5
section 7.1.10 (C1-C4), docs/gates/gate-5.md sections 3 (T6h, T6i) and 4, and docs/benchmarks.md only. Nothing here imports
capex. Unit-tested against hand values in tests/test_g5pdc.py and used by tests/test_gate5_comparison.py.

(File name: the brief asked for tests/g5lib.py, but part A of G5-4 wrote its own tests/g5lib.py concurrently, with its own
independent PDC code; the two are cross-checked in tests/test_g5pdc.py. This one is named g5pdc to avoid the collision.)

Conventions (formulation 7.1.10):
* A weighted sample is a list of (value, weight) pairs; each modeled hour of period p counts w_p real hours, total mass H_y.
* F(x) = (1/H) sum_{v <= x} w ; Q(u) = inf{x : F(x) >= u} (left-continuous, no interpolation). Q(0) is the minimum value.
  Cumulative masses are compared with a relative slack of 1e-12 so that hand values such as u = 0.5 on an exactly
  half-mass breakpoint are not lost to rounding (the slack is ten orders of magnitude below any spec tolerance).
* W1 = integral_0^1 |Q_a - Q_b| du, EXACT: both Q are step functions, merged on the union of their breakpoints (no
  binning). Trimmed W1 integrates over [0, 0.95]. `w1_rel` divides by the mean of the REFERENCE sample.
* Degenerate hours (price interval [lo, hi]): the sample uses the midpoint; envelopes use lo / hi; every metric that
  includes such an hour carries degenerate_midpoint = True. For a trimmed metric an hour is "included" when the mass
  below it (hours sorted by midpoint price, stable) is < U * total, i.e. when it contributes mass inside [0, U].
* On-peak (benchmarks section 2, formulation C3): hour-ending HE08..HE23, Monday-Friday, no holidays (RTS-GMLC). Hour t of
  a block starting at date d (t = 1..h) is clock hour t-1 of day d + (t-1)//24 and is HE = ((t-1) % 24) + 1.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

SLACK = 1e-12
QUANTILES = (0.05, 0.25, 0.50, 0.75, 0.95, 0.99)
TRIM = 0.95
ON_PEAK_HE = range(8, 24)               # HE08 .. HE23


# ====================================================================================================== weighted curve
def curve(values, weights) -> tuple[np.ndarray, np.ndarray]:
    """Sorted unique values and F at each (right-closed cumulative fraction), merging ties; zero weights dropped."""
    v = np.asarray(values, float).ravel()
    w = np.asarray(weights, float).ravel()
    if v.shape != w.shape:
        raise ValueError("values and weights must have the same size")
    keep = w > 0
    v, w = v[keep], w[keep]
    order = np.argsort(v, kind="stable")
    v, w = v[order], w[order]
    uniq, start = np.unique(v, return_index=True)
    mass = np.add.reduceat(w, start)
    return uniq, np.cumsum(mass) / mass.sum()


def quantile(values, weights, u: float) -> float:
    """Left-continuous Q(u) = inf{x : F(x) >= u}; Q(u <= 0) = min value."""
    v, f = curve(values, weights)
    return float(v[min(int(np.searchsorted(f, u * (1 - SLACK), side="left")), len(v) - 1)])


def _q_on(v: np.ndarray, f: np.ndarray, u: np.ndarray) -> np.ndarray:
    return v[np.minimum(np.searchsorted(f, u * (1 - SLACK), side="left"), len(v) - 1)]


def w1(a, b, upper: float = 1.0) -> float:
    """Exact integral_0^upper |Q_a - Q_b| du. a, b = (values, weights). Both quantile functions are constant between
    consecutive breakpoints (the cumulative fractions of either sample); the integrand is evaluated at each interval midpoint
    (never at a breakpoint, so left-continuity cannot matter) and multiplied by the interval length."""
    va, fa = curve(*a)
    vb, fb = curve(*b)
    cuts = np.unique(np.r_[0.0, fa, fb, upper])
    cuts = cuts[(cuts >= 0.0) & (cuts <= upper)]
    lo, hi = cuts[:-1], cuts[1:]
    mid = 0.5 * (lo + hi)
    return float(np.sum(np.abs(_q_on(va, fa, mid) - _q_on(vb, fb, mid)) * (hi - lo)))


def w1_cdf(a, b) -> float:
    """Full W1 by the CDF identity integral |F_a - F_b| dx (independent of the quantile merge; used as a cross-check)."""
    va, fa = curve(*a)
    vb, fb = curve(*b)
    xs = np.unique(np.r_[va, vb])
    fa_x = np.r_[0.0, fa][np.searchsorted(va, xs, side="right")]
    fb_x = np.r_[0.0, fb][np.searchsorted(vb, xs, side="right")]
    return float(np.sum(np.abs(fa_x - fb_x)[:-1] * np.diff(xs)))


def mean(sample) -> float:
    v, w = (np.asarray(x, float).ravel() for x in sample)
    return float((v * w).sum() / w.sum())


def share(sample, pred) -> float:
    """Weighted share of hours with pred(value) true."""
    v, w = (np.asarray(x, float).ravel() for x in sample)
    return float(w[pred(v)].sum() / w.sum())


# ====================================================================================================== period samples
@dataclass(frozen=True)
class Sample:
    """Flattened (period, hour) prices with weights; `lo`/`hi`/`degen` describe degenerate hours (price intervals)."""
    price: np.ndarray           # midpoint where degenerate
    w: np.ndarray               # weight of every hour (w_p repeated)
    lo: np.ndarray
    hi: np.ndarray
    degen: np.ndarray

    @property
    def mid(self):
        return self.price, self.w

    @property
    def env_lo(self):
        return self.lo, self.w

    @property
    def env_hi(self):
        return self.hi, self.w

    def trimmed_includes_degenerate(self, upper: float = TRIM) -> bool:
        """True when a degenerate hour carries mass inside [0, upper] (hours sorted by midpoint price, stable)."""
        order = np.argsort(self.price, kind="stable")
        before = np.cumsum(self.w[order]) - self.w[order]
        inside = before < upper * self.w.sum() * (1 - SLACK)
        return bool((self.degen[order] & inside).any())


def make_sample(price_pt, w_p, lo_pt=None, hi_pt=None) -> Sample:
    """price_pt (P, T); w_p (P,). If lo/hi (P, T) are given, hours with lo != hi are degenerate and the price is their
    midpoint (the `price_pt` argument is then ignored at those hours)."""
    price = np.array(price_pt, float)
    p, t = price.shape
    lo = price.copy() if lo_pt is None else np.array(lo_pt, float)
    hi = price.copy() if hi_pt is None else np.array(hi_pt, float)
    degen = lo != hi
    mid = np.where(degen, 0.5 * (lo + hi), price)
    w = np.repeat(np.asarray(w_p, float), t).reshape(p, t)
    return Sample(mid.ravel(), w.ravel(), lo.ravel(), hi.ravel(), degen.ravel())


def system_price(demand_zpt, price_zpt) -> np.ndarray:
    """Load-weighted system price pi^sys_{p,t} = sum_z D pi / sum_z D (formulation C1)."""
    d, p = np.asarray(demand_zpt, float), np.asarray(price_zpt, float)
    return (d * p).sum(axis=0) / d.sum(axis=0)


def pdc_metrics(model: Sample, ref: Sample) -> dict:
    """The Q7 / M1.4 metric set of formulation C2: full and trimmed w1_rel (normaliser = reference mean), signed quantile
    errors, shares > 100 and <= 0, lo/hi envelope distances, degenerate_midpoint (model or reference sample)."""
    norm = mean(ref.mid)
    out = {"norm": norm,
           "w1_rel": w1(model.mid, ref.mid) / norm,
           "w1_rel_trim": w1(model.mid, ref.mid, TRIM) / norm,
           "w1_rel_lo": w1(model.env_lo, ref.mid) / norm, "w1_rel_hi": w1(model.env_hi, ref.mid) / norm,
           "w1_rel_trim_lo": w1(model.env_lo, ref.mid, TRIM) / norm,
           "w1_rel_trim_hi": w1(model.env_hi, ref.mid, TRIM) / norm,
           "q_err": {u: quantile(*model.mid, u) - quantile(*ref.mid, u) for u in QUANTILES},
           "share_gt100": (share(model.mid, lambda v: v > 100.0), share(ref.mid, lambda v: v > 100.0)),
           "share_le0": (share(model.mid, lambda v: v <= 0.0), share(ref.mid, lambda v: v <= 0.0)),
           "degenerate_midpoint": bool(model.degen.any() or ref.degen.any()),
           "degenerate_midpoint_trim": bool(model.trimmed_includes_degenerate() or ref.trimmed_includes_degenerate())}
    return out


# ====================================================================================================== calendar (C3, C4)
def is_on_peak(day: date, t: int) -> bool:
    """Hour t (1-based) of day offset (t-1)//24 from `day`; on-peak = HE08..HE23 on Monday-Friday."""
    d = day + timedelta(days=(t - 1) // 24)
    return d.weekday() < 5 and (((t - 1) % 24) + 1) in ON_PEAK_HE


@dataclass(frozen=True)
class Blocks:
    """block_map (formulation 7.1.9 / data-schema 2.2) plus the representative periods' own start dates.
    rep[j] = row of the period matrix representing real block j; hours[j] in {72, 24 r_y}."""
    start: tuple          # real block start dates
    rep: np.ndarray       # (J,) int row index into the period price matrix
    hours: np.ndarray     # (J,) int
    rep_start: tuple      # (P,) source_start_date of each period's representative block


def block_weights(blocks: Blocks, n_periods: int) -> np.ndarray:
    """w_p = sum_{j: rep(j)=p} omega_j with omega_j = hours_j / 72 (so the remainder counts r_y/3)."""
    w = np.zeros(n_periods)
    np.add.at(w, blocks.rep, np.asarray(blocks.hours, float) / 72.0)
    return w


def monthly_onoff(pi_pt, blocks: Blocks) -> tuple[pd.DataFrame, float]:
    """Monthly on/off-peak mean of the chronological reconstruction pi_hat[j,t] = pi[rep(j), t] on the REAL calendar, and
    onpeak_mismatch_share = share of reconstructed on-peak hours whose representative hour (on its own source date) is
    off-peak. Returns (DataFrame[month, block, mean, n_hours], share). The remainder's h_r hours count once."""
    pi = np.asarray(pi_pt, float)
    rows, n_on, n_mis = [], 0, 0
    for d0, p, h in zip(blocks.start, blocks.rep, blocks.hours):
        for t in range(1, int(h) + 1):
            real_on = is_on_peak(d0, t)
            rep_on = is_on_peak(blocks.rep_start[p], t)
            day = d0 + timedelta(days=(t - 1) // 24)
            rows.append((day.month, "onpeak" if real_on else "offpeak", pi[p, t - 1]))
            if real_on:
                n_on += 1
                n_mis += int(not rep_on)
    df = pd.DataFrame(rows, columns=["month", "block", "price"])
    g = df.groupby(["month", "block"])["price"].agg(["mean", "size"]).rename(columns={"size": "n_hours"}).reset_index()
    return g, (n_mis / n_on if n_on else 0.0)


def daily_spreads(pi_pt, blocks: Blocks, degen_pt=None) -> pd.DataFrame:
    """C4: one row per (period p, day k): spread = max - min over hours 24(k-1)+1..24k, n_days = number of real days standing
    for it (sum over (p,k) = D_y; a remainder block of r_y days contributes only to k <= r_y)."""
    pi = np.asarray(pi_pt, float)
    deg = np.zeros_like(pi, bool) if degen_pt is None else np.asarray(degen_pt, bool)
    n = np.zeros((pi.shape[0], 3))
    for p, h in zip(blocks.rep, blocks.hours):
        n[p, : int(h) // 24] += 1.0
    rows = []
    for p in range(pi.shape[0]):
        for k in range(3):
            day = pi[p, 24 * k:24 * (k + 1)]
            rows.append((p, k + 1, n[p, k], day.max() - day.min(), bool(deg[p, 24 * k:24 * (k + 1)].any())))
    return pd.DataFrame(rows, columns=["period", "day_k", "n_days", "spread", "degenerate_midpoint"])


def monthly_daily_spread(pi_pt, blocks: Blocks) -> pd.Series:
    """M1.5 / Q9: monthly mean over real days of the daily spread Delta_{rep(j),k} (each real day gets its own month)."""
    pi = np.asarray(pi_pt, float)
    rows = []
    for d0, p, h in zip(blocks.start, blocks.rep, blocks.hours):
        for k in range(int(h) // 24):
            day = pi[p, 24 * k:24 * (k + 1)]
            rows.append(((d0 + timedelta(days=k)).month, day.max() - day.min()))
    df = pd.DataFrame(rows, columns=["month", "spread"])
    return df.groupby("month")["spread"].mean()


# ====================================================================================================== small statistics
def rel_bias(model, ref) -> float:
    """mean(model - ref) / mean(ref) (benchmarks section 3: bias = model - actual, rel = / actual mean)."""
    m, r = np.asarray(model, float), np.asarray(ref, float)
    return float((m - r).mean() / r.mean())


def mae_rel(model, ref) -> float:
    m, r = np.asarray(model, float), np.asarray(ref, float)
    return float(np.abs(m - r).mean() / r.mean())


def pearson(a, b) -> float:
    return float(np.corrcoef(np.asarray(a, float), np.asarray(b, float))[0, 1])
