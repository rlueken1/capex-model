"""Gate 14 scoreboard rows against an actual hourly price series and EIA-923 generation (benchmarks section 8.1).

Pure functions over one hourly frame (`day`, `he`, `model`, `actual`, `scored`, optional `loss`, `congestion`, `hub`); no file reading."""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import linprog
from scipy.sparse import eye, hstack

from . import pdc
from .calendar import ON_PEAK_HE
from .rows import Rows
from .sample import Sample

MIN_MONTH_HOURS = 600
STORAGE_MW, STORAGE_MWH, STORAGE_ETA = 100.0, 400.0, 0.85 ** 0.5
FUELS = ("coal", "gas", "nuclear", "hydro", "wind", "solar", "other")
CLASSES = ("gas_cc", "gas_ct_steam", "coal", "nuclear", "hydro", "wind", "solar")


def model_hours(sample: Sample, location: str) -> pd.DataFrame:
    """One row per model hour of a `full_blocks` run: local `day`, hour ending `he`, midpoint price `model`, block weight `weight`."""
    mid = sample.prices[location].mid
    start = pd.to_datetime(sample.periods["source_start_date"]).to_numpy("datetime64[D]")
    hours = sample.periods["days_represented"].to_numpy(float).round().astype(int) * 24 if "days_represented" in sample.periods else None
    frames = []
    for p in range(mid.shape[0]):
        n = mid.shape[1] if hours is None else min(mid.shape[1], hours[p])
        t = np.arange(n)
        frames.append(pd.DataFrame({"day": start[p] + (t // 24).astype("timedelta64[D]"), "he": t % 24 + 1, "model": mid[p, :n],
                                    "weight": sample.weights[p]}))
    return pd.concat(frames, ignore_index=True)


def with_calendar(frame: pd.DataFrame) -> pd.DataFrame:
    """Adds `month`, `onpeak`, `counted` (month with >= 600 scored hours) and `complete` (day with 24 scored hours)."""
    f = frame.copy()
    day = pd.to_datetime(f["day"])
    f["month"] = day.dt.month
    f["onpeak"] = (day.dt.weekday < 5) & f["he"].between(*ON_PEAK_HE)
    f["counted"] = f.groupby("month")["scored"].transform("sum") >= MIN_MONTH_HOURS
    f["complete"] = f.groupby("day")["scored"].transform("sum") == 24
    return f


def arbitrage(prices: np.ndarray) -> float:
    """Revenue ($) of the section 8.1 storage unit over one day of hourly prices (perfect foresight, empty at both ends)."""
    n = len(prices)
    lag = eye(n, format="csr") - eye(n, k=-1, format="csr")                       # s_t - s_(t-1)
    a_eq = hstack([-STORAGE_ETA * eye(n), eye(n) / STORAGE_ETA, lag]).tocsr()     # variables: charge, discharge, state
    bounds = [(0, STORAGE_MW)] * (2 * n) + [(0, STORAGE_MWH)] * (n - 1) + [(0, 0)]
    res = linprog(np.concatenate([prices, -prices, np.zeros(n)]), A_eq=a_eq, b_eq=np.zeros(n), bounds=bounds, method="highs")
    if res.status != 0:
        raise RuntimeError(f"storage arbitrage LP: {res.message}")
    return float(-res.fun)


def price_rows(rows: Rows, location: str, frame: pd.DataFrame, route: str, year: int) -> None:
    """Every price row of section 8.1 for one location."""
    f = with_calendar(frame)
    s = f[f["scored"]]
    note = lambda text: f"{route}; {text}"                                         # noqa: E731
    block = np.where(s["onpeak"], "onpeak", "offpeak")
    monthly = s.groupby(["month", block]).agg(model=("model", "mean"), actual=("actual", "mean"), n=("model", "size"),
                                              counted=("counted", "first")).reset_index(names=["month", "block"])
    for m in monthly.itertuples():
        for side in ("model", "actual"):
            rows.add(location, f"M1.1.{side}", getattr(m, side), "usd_mwh", block=m.block, period=f"{year}-{m.month:02d}", n_obs=m.n,
                     notes=note("counted" if m.counted else "reported, month has < 600 scored hours"))
    c = monthly[monthly["counted"]]
    mae = float((c["model"] - c["actual"]).abs().mean())
    rows.add(location, "M1.1", mae / c["actual"].mean(), "rel", n_obs=len(c), notes=note("MAE over counted month-blocks / actual mean"))
    rows.add(location, "M1.1.usd_mwh", mae, "usd_mwh", n_obs=len(c), notes=note("MAE over counted month-blocks"))
    for name, g in (("onpeak", s[s["onpeak"]]), ("offpeak", s[~s["onpeak"]]), ("all", s)):
        bias = float(g["model"].mean() - g["actual"].mean())
        rows.add(location, "M1.2", bias / g["actual"].mean(), "rel", block=name, n_obs=len(g), notes=note("signed bias over scored hours / actual mean"))
        rows.add(location, "M1.2.usd_mwh", bias, "usd_mwh", block=name, n_obs=len(g), notes=note("signed bias over scored hours"))
    for column, metric in (("loss", "M1.2.actual_loss"), ("congestion", "M1.2.actual_congestion")):
        if column in s:
            rows.add(location, metric, s[column].mean(), "usd_mwh", n_obs=len(s), notes=note(f"mean actual {column} component, reported"))
    if "hub" in s:
        both = s[s["hub"].notna()]
        rows.add(location, "M1.6.actual", (both["actual"] - both["hub"]).mean(), "usd_mwh", n_obs=len(both), notes=note("mean actual zone minus Western Hub, reported"))
    ones = np.ones(len(s))
    model, actual = (s["model"].to_numpy(float), ones), (s["actual"].to_numpy(float), ones)
    m = pdc.pdc_metrics(model_price=model[0], model_weight=ones, ref_price=actual[0], ref_weight=ones)
    rows.add(location, "M1.4", m["w1_trim_rel"], "rel", n_obs=len(s), notes=note("trimmed W1 [0,0.95] / actual mean"))
    rows.add(location, "M1.4.full", m["w1_rel"], "rel", n_obs=len(s), notes=note("W1 / actual mean"))
    for u, err in pdc.signed_errors(model, actual).items():
        rows.add(location, f"M1.4.q{round(100 * u):02d}", err, "usd_mwh", n_obs=len(s), notes=note("signed quantile error"))
    for key, value in pdc.shares(model).items():
        rows.add(location, f"M1.4.share_{key}", value, "share", n_obs=len(s), notes=note("model share of scored hours, reported"))
    days = f[f["complete"]].sort_values(["day", "he"])
    daily = days.groupby("day").agg(month=("month", "first"), counted=("counted", "first"), model=("model", np.ptp), actual=("actual", np.ptp))
    spread = daily[daily["counted"]].groupby("month").agg(model=("model", "mean"), actual=("actual", "mean"), n=("model", "size"))
    for month, r in spread.iterrows():
        for side in ("model", "actual"):
            rows.add(location, f"M1.5.{side}", r[side], "usd_mwh", period=f"{year}-{month:02d}", n_obs=int(r["n"]), notes=note("mean daily max-min, complete days"))
    rows.add(location, "M1.5", (spread["model"].sum() - spread["actual"].sum()) / spread["actual"].sum(), "rel", n_obs=len(spread),
             notes=note("rel bias of the monthly mean daily spreads"))
    rows.add(location, "M1.5.r", float(np.corrcoef(spread["model"], spread["actual"])[0, 1]), "r", n_obs=len(spread), notes=note("Pearson r of the monthly values"))
    wide = c.pivot(index="month", columns="block", values=["model", "actual"])
    gap = pd.DataFrame({side: wide[side]["onpeak"] - wide[side]["offpeak"] for side in ("model", "actual")})
    hours = c.groupby("month")["n"].sum()
    for month, r in gap.iterrows():
        for side in ("model", "actual"):
            rows.add(location, f"M3.1.{side}", r[side], "usd_mwh", period=f"{year}-{month:02d}", n_obs=int(hours[month]), notes=note("on-peak minus off-peak mean"))
    rows.add(location, "M3.1", (gap["model"] - gap["actual"]).abs().mean() / gap["actual"].mean(), "rel", n_obs=len(gap),
             notes=note("MAE over counted months / mean actual spread"))
    revenue = {side: sum(arbitrage(g[side].to_numpy(float)) for _, g in days.groupby("day")) / (STORAGE_MW * 1000.0) for side in ("model", "actual")}
    n_days = days["day"].nunique()
    for side, value in revenue.items():
        rows.add(location, f"M8.1.{side}", value, "usd_kw", n_obs=n_days, notes=note("perfect-foresight arbitrage over the complete scored days, not annualised"))
    rows.add(location, "M8.1", (revenue["model"] - revenue["actual"]) / revenue["actual"], "rel", n_obs=n_days, notes=note("rel error of the arbitrage revenue"))


def generation_rows(rows: Rows, location: str, fuel: pd.DataFrame, cf: pd.DataFrame, load_twh: float, ref_total_twh: float, source: str) -> None:
    """M6 rows. `fuel`: index fuel, columns model, actual (TWh). `cf`: index class, columns model, actual (TWh), potential (TWh at full output)."""
    fuel, cf = fuel.reindex(FUELS).fillna(0.0), cf.reindex(CLASSES)
    share = fuel / fuel.sum()
    for name, r in fuel.iterrows():
        rows.add(location, "M6.1.model", r["model"], "twh", block=name, notes=f"{source}; full year, block weights")
        rows.add(location, "M6.1.actual", r["actual"], "twh", block=name, notes=f"{source}; EIA-923 net generation of the mapped plants")
        rows.add(location, "M6.1", 100.0 * (share.loc[name, "model"] - share.loc[name, "actual"]), "pp", block=name, notes=f"{source}; share of generation, model minus actual")
        if r["actual"] > 0:
            rows.add(location, "M6.1.twh", (r["model"] - r["actual"]) / r["actual"], "rel", block=name, notes=f"{source}; rel error in TWh")
    for name, r in cf.iterrows():
        rows.add(location, "M6.2.model", r["model"] / r["potential"], "share", block=name, notes=f"{source}; capacity factor")
        rows.add(location, "M6.2.actual", r["actual"] / r["potential"], "share", block=name, notes=f"{source}; capacity factor on the case capacity")
        rows.add(location, "M6.2", 100.0 * (r["model"] - r["actual"]) / r["potential"], "pp", block=name, notes=f"{source}; capacity factor error")
    rows.add(location, "M6.3", ref_total_twh - load_twh, "twh", notes=f"{source}; EIA-923 in-zone net generation minus load, reported, not judged")
