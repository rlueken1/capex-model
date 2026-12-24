"""G7-9 (gate-7.md D7-3, F6-R-2): write cases/_g7_rob_<case>_<kind>, a throw-away robustness variant of an X-family case.
Generated at run time (Actions / smoke), never committed. Both transforms are `assumed` stress designs.

  stress   all hours x1.05; the 100 highest system-load hours (sum over zones; ties by period, t) get a factor that falls
           linearly with rank from 1.10 (rank 1) towards 1.05 (continuous at rank 101). Same factor in every zone.
  altyear  alternate year: in each calendar month, the 7-day chunks counted from the 1st (days 1-7, 8-14, 15-21, 22-28) are
           resampled WITH replacement (numpy default_rng(SEED), months in order); days 29+ stay. One day map is applied to
           every hourly table (load and availability), so load, wind, solar and hydro stay coincident.

Usage: python scripts/g7/make_robust_variant.py CASE stress|altyear"""
from __future__ import annotations

import argparse
import hashlib
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
SEED = 1                       # fixed before any result was seen
TOP, ALL_MULT, TOP_MULT = 100, 1.05, 1.10
HOURLY = ("load", "availability")


def stress(load: pd.DataFrame) -> pd.DataFrame:
    system = load.groupby(["period_id", "t"])["demand_mw"].sum().sort_index()
    top = system.sort_values(ascending=False, kind="stable").head(TOP)
    factor = pd.Series(ALL_MULT, index=system.index)
    factor.loc[top.index] = TOP_MULT - (TOP_MULT - ALL_MULT) * np.arange(len(top)) / TOP
    key = pd.MultiIndex.from_frame(load[["period_id", "t"]])
    return load.assign(demand_mw=load["demand_mw"].to_numpy() * factor.reindex(key).to_numpy())


def day_map(periods: pd.DataFrame) -> tuple[dict, pd.DataFrame]:
    """(period_id, day 0..2) -> (source period_id, source day), and the day table used to build it."""
    p = periods.sort_values("source_start_date")
    days = pd.DataFrame([(r.period_id, k, pd.Timestamp(r.source_start_date) + pd.Timedelta(days=k))
                         for r in p.itertuples() for k in range(int(r.days_represented))],
                        columns=["period_id", "k", "date"])
    assert days["date"].is_unique and (days["date"].diff().dropna() == pd.Timedelta(days=1)).all(), "periods not contiguous"
    rng = np.random.default_rng(SEED)
    source = np.arange(len(days))
    for _, idx in days.groupby([days["date"].dt.year, days["date"].dt.month]).indices.items():
        weeks = len(idx) // 7
        for slot, pick in enumerate(rng.integers(0, weeks, size=weeks)):
            source[idx[7 * slot: 7 * slot + 7]] = idx[7 * pick: 7 * pick + 7]
    key = list(zip(days["period_id"], days["k"]))
    return {key[i]: key[j] for i, j in enumerate(source)}, days.assign(source=source)


def resample(df: pd.DataFrame, mapping: dict) -> pd.DataFrame:
    ids = [c for c in ("zone", "resource_id") if c in df.columns]
    day, hour = (df["t"] - 1) // 24, (df["t"] - 1) % 24
    keys = [mapping[k] for k in zip(df["period_id"], day)]
    want = df[ids].assign(period_id=[k[0] for k in keys], t=[k[1] * 24 for k in keys] + hour.to_numpy() + 1)
    got = want.merge(df, on=ids + ["period_id", "t"], how="left", validate="many_to_one")
    values = [c for c in df.columns if c not in ids + ["period_id", "t"]]
    assert not got[values].isna().any().any(), "resampled hour missing in the source table"
    return df.assign(**{c: got[c].to_numpy() for c in values})


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("kind", choices=["stress", "altyear"])
    a = ap.parse_args()
    base = REPO / "cases" / a.case
    dst = REPO / "cases" / f"_g7_rob_{a.case}_{a.kind}"
    shutil.rmtree(dst, ignore_errors=True)
    dst.mkdir()
    cfg = yaml.safe_load((base / "case.yaml").read_text())
    for spec in cfg["tables"].values():
        spec["file"] = str((base / spec["file"]).resolve())
    for f in base.iterdir():                       # side files read by convention (provenance_cells, assumptions)
        if f.name != "case.yaml":
            (dst / f.name).symlink_to(f.resolve())
    before = pd.read_csv(cfg["tables"]["load"]["file"])
    mapping = day_map(pd.read_csv(cfg["tables"]["periods"]["file"]))[0] if a.kind == "altyear" else None
    for key in HOURLY:
        if key not in cfg["tables"] or (a.kind == "stress" and key != "load"):
            continue
        df = pd.read_csv(cfg["tables"][key]["file"])
        out = stress(df) if a.kind == "stress" else resample(df, mapping)
        name = f"{key}_{a.kind}" + (".csv.gz" if cfg["tables"][key]["file"].endswith(".gz") else ".csv")
        out.to_csv(dst / name, index=False, compression={"method": "gzip", "mtime": 0} if name.endswith(".gz") else None)
        cfg["tables"][key] = {"file": name, "sha256": hashlib.sha256((dst / name).read_bytes()).hexdigest()}
        if key == "load":
            s0, s1 = (x.groupby(["period_id", "t"])["demand_mw"].sum() for x in (before, out))
            print(f"{a.case} {a.kind}: energy {s0.sum():,.0f} -> {s1.sum():,.0f} MWh ({s1.sum() / s0.sum() - 1:+.3%}); "
                  f"peak {s0.max():,.1f} -> {s1.max():,.1f} MW ({s1.max() / s0.max() - 1:+.3%})")
    cfg["case_id"] = dst.name
    (dst / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


if __name__ == "__main__":
    main()
