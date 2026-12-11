"""Scoreboard rows (benchmarks section 8): one long-format row per metric value; every price row says what LMP it is."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from ..dist import quantile_at, weighted_cdf
from . import pdc
from .calendar import Hours, monthly_means, onpeak_mismatch_share
from .sample import Sample
from .spreads import monthly_mean_spread, spread_table

COLUMNS = ["run_id", "fingerprint", "formulation_version", "git_commit", "gate", "case", "year", "split", "ts_mode", "features_on",
           "location", "metric_id", "block", "period", "value", "unit", "n_obs", "target_good", "target_acceptable", "status",
           "prev_run_id", "prev_value", "delta", "ref_source_id", "ref_vintage", "degenerate_midpoint", "curve_basis",
           "lmp_components", "notes"]
LMP_COMPONENTS = "energy+congestion"      # no marginal-loss component (formulation 7.4a: loss 0)
SPREAD_QUANTILES = (0.10, 0.50, 0.90)     # M4
SPREAD_HIGH = 30.0                        # $/MWh: M4 share of days with a spread of at least this


def run_meta(run_dir: Path) -> dict:
    """Run identity columns from `run.json` (and the aggregation mode from `periods_meta.json`)."""
    run = json.loads((run_dir / "run.json").read_text())
    meta = json.loads((run_dir / "periods_meta.json").read_text())
    mode = meta["config"]["mode"]
    return {"run_id": run["run_id"], "fingerprint": run["fingerprint"], "formulation_version": run["formulation_version"],
            "git_commit": run["git_commit"], "case": run["case_id"], "ts_mode": mode,
            "curve_basis": "fullyear" if mode == "full_blocks" else "weighted_rep"}


def gate_meta(gate: str, reference_dir: Path | None) -> dict:
    """Forward note A (benchmarks section 8): the gate that wrote the rows and, for rows scored against another model run,
    that run's `run_id` (`ref_source_id`) and fingerprint (`ref_vintage`)."""
    meta = {"gate": gate}
    if reference_dir is not None:
        ref = json.loads((reference_dir / "run.json").read_text())
        meta |= {"ref_source_id": ref["run_id"], "ref_vintage": ref["fingerprint"]}
    return meta


class Rows:
    """Row collector with the fixed per-run columns filled in; every metric row is `baseline` (no target is enforced yet)."""

    def __init__(self, meta: dict, year: int) -> None:
        self.base = {**{c: None for c in COLUMNS}, **meta, "year": year, "lmp_components": LMP_COMPONENTS, "status": "baseline"}
        self.rows: list[dict] = []

    def add(self, location: str, metric_id: str, value: float, unit: str, *, block: str = "all", period: str = "annual",
            n_obs: int | None = None, degenerate: bool = False, notes: str = "") -> None:
        self.rows.append({**self.base, "location": location, "metric_id": metric_id, "block": block, "period": period,
                          "value": float(value), "unit": unit, "n_obs": n_obs, "degenerate_midpoint": bool(degenerate), "notes": notes})


def _monthly(rows: Rows, location: str, monthly: pd.DataFrame, year: int) -> None:
    for m in monthly.itertuples():
        rows.add(location, "M1.1.model", m.value, "usd_mwh", block=m.block, period=f"{year}-{m.month:02d}", n_obs=m.n_obs,
                 degenerate=m.degenerate_midpoint, notes="reconstruction calendar, model monthly mean")


def _annual_mean(group: pd.DataFrame, value: str, count: str) -> float:
    return float((group[value] * group[count]).sum() / group[count].sum())


def _vs_monthly(rows: Rows, location: str, model: pd.DataFrame, ref: pd.DataFrame) -> None:
    """M1.1 (MAE over month-blocks / reference mean) and M1.2 (annual on/off-peak mean, relative error)."""
    both = model.merge(ref, on=["month", "block"], suffixes=("", "_ref"))
    rows.add(location, "M1.1", np.abs(both["value"] - both["value_ref"]).mean() / both["value_ref"].mean(), "rel",
             n_obs=len(both), degenerate=bool(both["degenerate_midpoint"].any()), notes="MAE over month-blocks / reference mean")
    for block, g in both.groupby("block"):
        ref_mean = _annual_mean(g, "value_ref", "n_obs_ref")
        rows.add(location, "M1.2", abs(_annual_mean(g, "value", "n_obs") - ref_mean) / ref_mean, "rel", block=block,
                 degenerate=bool(g["degenerate_midpoint"].any()), notes="abs annual mean error / reference mean")


def _pdc(rows: Rows, location: str, model: tuple, ref: tuple, flags: dict) -> dict:
    """M1.4 rows: trimmed (enforced form), full, envelopes, signed quantile errors; returns the metric dict."""
    m = pdc.pdc_metrics(model_price=model[0], model_weight=model[1], ref_price=ref[0], ref_weight=ref[1], model_lo=flags["lo"],
                        model_hi=flags["hi"], degenerate=flags["degenerate"])
    flag = m["degenerate_midpoint"]
    rows.add(location, "M1.4", m["w1_trim_rel"], "rel", degenerate=flag, notes="trimmed W1 [0,0.95] / reference mean")
    for metric_id, value in (("M1.4.full", m["w1_rel"]), ("M1.4.lower_envelope", m["w1_lo"] / m["norm"]),
                             ("M1.4.upper_envelope", m["w1_hi"] / m["norm"])):
        rows.add(location, metric_id, value, "rel", degenerate=flag, notes="W1 / reference mean; interval hours at mid / lower / upper")
    for u, err in pdc.signed_errors(model, ref).items():
        rows.add(location, f"M1.4.q{round(100 * u):02d}", err, "usd_mwh", degenerate=flag, notes="signed quantile error")
    return m


def _shares(rows: Rows, location: str, model: tuple, flag: bool) -> None:
    for key, value in pdc.shares(model).items():
        rows.add(location, f"M1.4.share_{key}", value, "share", degenerate=flag, notes="weighted share of hours")


def _spread_dist(rows: Rows, table: pd.DataFrame) -> None:
    """M4: p10 / p50 / p90 of the daily spread over the real days, and the share of days at or above $30."""
    cdf = weighted_cdf(table["spread_usd_mwh"].to_numpy(), table["n_days"].to_numpy(float))
    loc, flag = table["location"].iloc[0], bool(table["degenerate_midpoint"].any())
    for u, v in zip(SPREAD_QUANTILES, quantile_at(cdf, np.asarray(SPREAD_QUANTILES))):
        rows.add(loc, f"M4.p{round(100 * u):02d}", v, "usd_mwh", degenerate=flag, notes="daily max-min over real days")
    high = table.loc[table["spread_usd_mwh"] >= SPREAD_HIGH, "n_days"].sum()
    rows.add(loc, "M4.share_ge30", high / table["n_days"].sum(), "share", degenerate=flag, notes="share of days with spread >= $30")


def build(sample: Sample, hours: Hours, meta: dict, ref: tuple[Sample, Hours] | None) -> tuple[Rows, dict, list[dict]]:
    """All scoreboard rows of a run, the C2 metric dict per location against `ref` (a reference run) and the monthly means."""
    rows, metrics, monthly_all = Rows(meta, sample.year), {}, []
    rows.add("all", "M1.1.onpeak_mismatch_share", onpeak_mismatch_share(hours), "share",
             notes="share of reconstructed on-peak hours whose representative hour was off-peak")
    for loc, prices in sample.prices.items():
        monthly = monthly_means(hours, prices)
        _monthly(rows, loc, monthly, sample.year)
        monthly_all += monthly.assign(location=loc).to_dict("records")
        model = pdc.flat(prices, sample.weights)
        spreads = spread_table(sample, loc)
        _spread_dist(rows, spreads)
        mean_spread = monthly_mean_spread(sample, hours, loc)
        for month, v in mean_spread.items():
            rows.add(loc, "M1.5.model", v, "usd_mwh", period=f"{sample.year}-{month:02d}", notes="monthly mean of daily max-min")
        if ref is None:
            _shares(rows, loc, model, bool(prices.degenerate.any()))
            continue
        r_sample, r_hours = ref
        r_prices = r_sample.prices[loc]
        _vs_monthly(rows, loc, monthly, monthly_means(r_hours, r_prices))
        flags = {"lo": pdc.flat(prices, sample.weights, "lo")[0], "hi": pdc.flat(prices, sample.weights, "hi")[0],
                 "degenerate": prices.degenerate.ravel()}
        metrics[loc] = _pdc(rows, loc, model, pdc.flat(r_prices, r_sample.weights), flags)
        _shares(rows, loc, model, metrics[loc]["degenerate_midpoint"])
        r_mean = monthly_mean_spread(r_sample, r_hours, loc).reindex(mean_spread.index)
        rows.add(loc, "M1.5", (mean_spread.sum() - r_mean.sum()) / r_mean.sum(), "rel", notes="rel bias of monthly mean daily spread")
        rows.add(loc, "M1.5.r", float(np.corrcoef(mean_spread, r_mean)[0, 1]), "r", n_obs=len(mean_spread),
                 notes="Pearson r of the monthly mean daily spreads")
    return rows, metrics, monthly_all


def pdc_table(sample: Sample, ref: Sample | None) -> pd.DataFrame:
    """`pdc.csv`: model, model_lo, model_hi and reference quantile curves on the plotting grid per location (C7)."""
    frames = []
    for loc, prices in sample.prices.items():
        curves = {"model": pdc.curve(pdc.flat(prices, sample.weights)), "model_lo": pdc.curve(pdc.flat(prices, sample.weights, "lo")),
                  "model_hi": pdc.curve(pdc.flat(prices, sample.weights, "hi"))}
        if ref is not None:
            curves["reference"] = pdc.curve(pdc.flat(ref.prices[loc], ref.weights))
        frames += [pd.DataFrame({"location": loc, "year": sample.year, "curve": name, "u": pdc.PLOT_GRID, "price": values})
                   for name, values in curves.items()]
    return pd.concat(frames, ignore_index=True)
