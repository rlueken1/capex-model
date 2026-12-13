"""Fit report `ts_fit.csv` (formulation 7.1.8): how well the weighted periods reproduce the actual year, on data before the solve."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from ..dist import quantile_rmse, w1, weighted_cdf
from .features import DAILY
from .plan import Plan
from .profiles import PeriodData
from .source import DAY_H, T_BLOCK, Fleet, Source

COLUMNS = ["series", "metric", "value"]
RAMP_SERIES = "system_net_load"


def _mix(weights: np.ndarray, a: np.ndarray) -> np.ndarray:
    """sum_r weights_r a_r over the leading axis."""
    return np.tensordot(weights, a, axes=(0, 0)) if len(weights) else 0.0 * a.sum(axis=0)


def series_set(src: Source, fleet: Fleet, demand: np.ndarray, avail: np.ndarray, daily_phi: np.ndarray) -> dict[str, np.ndarray]:
    """Fit series for any layout of the trailing axes: demand (Z,...), availability of `src.avail_ids` (R,...), daily price (K,...)."""
    vre = avail[[src.avail_ids.index(r) for r in fleet.vre_ids]]
    out: dict[str, np.ndarray] = {}
    for i, z in enumerate(src.zones):
        in_zone = fleet.vre_zone == z
        out[f"load:{z}"] = demand[i]
        for group in ("wind", "solar"):
            k = fleet.kappa(group) * in_zone
            if k.sum() > 0:
                out[f"{group}:{z}"] = _mix(k / k.sum(), vre)
        out[f"net_load:{z}"] = demand[i] - _mix(fleet.vre_k0 * in_zone, vre)
    out["system_load"] = demand.sum(axis=0)
    out["system_net_load"] = out["system_load"] - _mix(fleet.vre_k0, vre)
    out.update({f"fuel:{h}": daily_phi[k] for k, h in enumerate(src.hubs)})
    return out


def _rel(num: float, den: float) -> float:
    return float(num / den) if den != 0 else math.nan


def _distribution_metrics(actual: np.ndarray, model: np.ndarray, w: np.ndarray) -> dict[str, float]:
    """Peak, trough and duration-curve metrics of one series; the model sample is (P, m) with weight w_p per value."""
    scale = float(np.abs(actual).mean())
    a_cdf, m_cdf = weighted_cdf(actual, np.ones(actual.size)), weighted_cdf(model.ravel(), np.repeat(w, model.shape[1]))
    return {"peak_err": _rel(model.max() - actual.max(), actual.max()), "trough_err": _rel(model.min() - actual.min(), actual.min()),
            "dc_w1_rel": _rel(w1(a_cdf, m_cdf), scale), "dc_nrmse": _rel(quantile_rmse(a_cdf, m_cdf), scale)}


def _profile_nrmse(src: Source, plan: Plan, actual: np.ndarray, model: np.ndarray) -> float:
    """sqrt(sum_j omega_j sum_h (q - q_hat)^2 / sum_j omega_j h_j) / mean|q|, q_hat = the representative's values."""
    full, rem = src.blocks(actual, model.shape[1])
    sse = float(((full - model[plan.rep[:src.n_blocks]]) ** 2).sum())
    n = src.n_blocks * model.shape[1]
    if rem.size:
        sse += src.r_days / 3 * float(((rem - model[plan.rep[src.n_blocks]][:rem.size]) ** 2).sum())
        n += src.r_days / 3 * rem.size
    return _rel(math.sqrt(sse / n), float(np.abs(actual).mean()))


def _ramp_w1(src: Source, actual: np.ndarray, model: np.ndarray, w: np.ndarray) -> float:
    """dc_w1_rel of the 1-h ramps within blocks (t = 2..72)."""
    full, rem = src.blocks(actual)
    ramps = np.concatenate([np.diff(full, axis=1).ravel(), np.diff(rem)])
    m_ramps = np.diff(model, axis=1)
    cdf = weighted_cdf(m_ramps.ravel(), np.repeat(w, m_ramps.shape[1]))
    return _rel(w1(weighted_cdf(ramps, np.ones(ramps.size)), cdf), float(np.abs(ramps).mean()))


CONSTANT_REL_VAR = 1e-18


def _is_constant(x: np.ndarray, var: float) -> bool:
    """Weighted variance at float-noise level relative to the series' scale max|x| (exactly 0 included)."""
    return var <= CONSTANT_REL_VAR * float(np.abs(x).max()) ** 2


def _wcorr(a: np.ndarray, b: np.ndarray, w: np.ndarray) -> float:
    """Weighted Pearson correlation; NaN if either series is constant.

    A series is constant when its weighted variance <= 1e-18 * max|x|**2 (relative std <= 1e-9), a scale-invariant
    test that also catches float-noise variance left by subtracting the mean of a constant series (e.g. 3.88722)."""
    p = w / w.sum()
    da, db = a - (p * a).sum(), b - (p * b).sum()
    va, vb = (p * da * da).sum(), (p * db * db).sum()
    if _is_constant(a, va) or _is_constant(b, vb):
        return math.nan
    return float((p * da * db).sum() / math.sqrt(va * vb))


def _daily_means(x: np.ndarray, per_block: int) -> np.ndarray:
    """Hourly series -> daily means (fuel series are already daily)."""
    return x if per_block == DAILY else x.reshape(*x.shape[:-1], -1, DAY_H).mean(axis=-1)


def corr_max_abs(actual: dict[str, np.ndarray], model: dict[str, np.ndarray], w: np.ndarray) -> float:
    """max over series pairs |rho_model - rho_actual|; pairs involving a fuel series use daily means."""
    names, worst = list(actual), 0.0
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            daily = a.startswith("fuel:") or b.startswith("fuel:")
            x, y = (_pair(actual[n], model[n], daily) for n in (a, b))
            ra, rm = _wcorr(x[0], y[0], np.ones(x[0].size)), _wcorr(x[1].ravel(), y[1].ravel(), np.repeat(w, x[1].shape[1]))
            if not (math.isnan(ra) or math.isnan(rm)):
                worst = max(worst, abs(rm - ra))
    return worst


def _pair(actual: np.ndarray, model: np.ndarray, daily: bool) -> tuple[np.ndarray, np.ndarray]:
    """(actual flat, model (P, m)) at hourly or daily resolution."""
    if actual.size == 0 or not daily or model.shape[1] == DAILY:
        return actual, model
    return actual.reshape(-1, DAY_H).mean(axis=1), model.reshape(model.shape[0], -1, DAY_H).mean(axis=2)


TAIL_RANKS = (1, 13, 50, 100)


def nl_tail_rows(actual: np.ndarray, model: np.ndarray, w: np.ndarray, hours: int) -> list[tuple[str, str, float]]:
    """`nl_tail_err_h@<r>` (F-0.7) for r in {1, 13, 50, 100, H} (distinct, <= H_y): weighted model hours with NL >= L_r minus
    actual hours >= L_r, L_r = r-th largest actual hourly value; model = post-rescale (P, 72) with weight w_p."""
    desc = np.sort(actual)[::-1]
    rows = []
    for r in sorted({*TAIL_RANKS, hours} & set(range(1, actual.size + 1))):
        level = desc[r - 1]
        value = float((w * (model >= level).sum(axis=1)).sum()) - float((actual >= level).sum())
        rows.append((RAMP_SERIES, f"nl_tail_err_h@{r}", value))
    return rows


def fit_report(src: Source, fleet: Fleet, plan: Plan, w: np.ndarray, pre: PeriodData, post: PeriodData,
               shoulder_hours: int | None = None) -> pd.DataFrame:
    """One row per (series, metric): energy_err_pre, peak_err, trough_err, dc_w1_rel, dc_nrmse, profile_nrmse, ramp_dc_w1_rel
    (system net load only), `nl_tail_err_h@<r>` (only with `ts.shoulder.k` > 0: `shoulder_hours` = H) and the global corr_max_abs."""
    actual = series_set(src, fleet, src.demand, src.avail, src.daily(src.phi))
    model = series_set(src, fleet, post.demand, post.avail, post.phi[:, :, ::DAY_H])
    model_pre = series_set(src, fleet, pre.demand, pre.avail, pre.phi[:, :, ::DAY_H])
    rows = []
    for name, a in actual.items():
        m, per_block = model[name].reshape(plan.n_periods, -1), (DAILY if name.startswith("fuel:") else T_BLOCK)
        energy = _rel(float((w[:, None] * model_pre[name].reshape(plan.n_periods, -1)).sum()) - float(a.sum()), float(a.sum()))
        metrics = {"energy_err_pre": energy, **_distribution_metrics(a, m, w),
                   "profile_nrmse": _profile_nrmse(src, plan, a, m)}
        if name == RAMP_SERIES:
            metrics["ramp_dc_w1_rel"] = _ramp_w1(src, a, m, w)
        rows += [(name, k, v) for k, v in metrics.items()]
    if shoulder_hours is not None:
        rows += nl_tail_rows(actual[RAMP_SERIES], model[RAMP_SERIES].reshape(plan.n_periods, -1), w, shoulder_hours)
    rows.append(("corr", "corr_max_abs", corr_max_abs(actual, {k: v.reshape(plan.n_periods, -1) for k, v in model.items()}, w)))
    return pd.DataFrame(rows, columns=COLUMNS)
