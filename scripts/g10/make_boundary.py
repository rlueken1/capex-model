#!/usr/bin/env python3
"""Gate 10, G10-3a (builder): the boundary case of gate-10.md section 2, a data-only step on any copy of `cases/pjm_dom_2023`.

Adds zone `pjm_rest` (constant load, one market resource whose hourly cost is the Western Hub day-ahead price) and the link
`dom_pjm_rest` from the committed rows of `cases/raw/pjm_dom_2023/g10/`. The hub price table is built here from the EIA file and
is never committed (data rule): nominal $/MWh as fuel hub `west_hub_da` at heat rate 1, max(0, price), deflated by the loader.
Model hour = local (day, hour ending), as in `scripts/g14/score.py`; the two clock-change days are left out of the file whole
(their hour numbers are not local hours) and filled like the hours without a value.
Fill rule (gate-10.md section 2): mean of the present hours with the same hour of day and weekday class (Mon-Fri / Sat-Sun) in the
same calendar month; a month without that cell takes the mean of the July and September cell means.
`--limit-factor` scales F for the switch (0 = island, C10-2) and the reported F/2 and 2F runs; F itself is never changed.

Usage: python scripts/g10/make_boundary.py <case dir> <out dir> --actual <folder with pjm_lmp_da_hr_hubs_2023.csv> [--limit-factor 1.0]
       (writes <out dir>/<case_id>_b<factor> and prints counts and means only, no hourly value)
"""
from __future__ import annotations

import argparse
import hashlib
import shutil
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
G10 = ROOT / "cases/raw/pjm_dom_2023/g10"
HUB_FILE, HUB_COLUMN, HUB = "pjm_lmp_da_hr_hubs_2023.csv", "Western Hub LMP", "west_hub_da"
CLOCK_DAYS = ("2023-03-12", "2023-11-05")
PROVENANCE = ["source_id", "vintage", "retrieved", "method", "confidence", "basis"]


def read_hub(folder: Path) -> pd.DataFrame:
    """Local (day, he) -> nominal hub price for the hours the file has; clock-change days left out whole."""
    d = pd.read_csv(folder / HUB_FILE, skiprows=3)
    d = d[~d["Local Date"].isin(CLOCK_DAYS)]
    t = pd.DataFrame({"day": pd.to_datetime(d["Local Date"]), "he": d["Hour Number"].astype(int), "hub": pd.to_numeric(d[HUB_COLUMN], errors="coerce")})
    t = t.dropna(subset=["hub"])
    if t.duplicated(["day", "he"]).any():
        raise SystemExit(f"{HUB_FILE}: duplicate local hours")
    return t


def model_hours(case: Path) -> pd.DataFrame:
    """One row per (period_id, t) of zone `dom` in load.csv with its local day and hour ending."""
    load, periods = pd.read_csv(case / "load.csv"), pd.read_csv(case / "periods.csv")
    h = load.loc[load["zone"] == "dom", ["period_id", "t"]].reset_index(drop=True)
    start = h["period_id"].map(pd.to_datetime(periods.set_index("period_id")["source_start_date"]))
    h["day"] = start + pd.to_timedelta((h["t"] - 1) // 24, unit="D")
    h["he"] = (h["t"] - 1) % 24 + 1
    return h


def fill(hours: pd.DataFrame, hub: pd.DataFrame) -> pd.DataFrame:
    """`hours` (day, he) with columns `hub` (nominal, as in the file where present, else the fill rule), `present`, `price` = max(0, hub)."""
    f = hours.merge(hub, on=["day", "he"], how="left")
    f["present"] = f["hub"].notna()
    f["month"], f["wd"] = f["day"].dt.month, f["day"].dt.weekday < 5
    cell = f[f["present"]].groupby(["month", "he", "wd"])["hub"].mean()
    key = pd.MultiIndex.from_frame(f[["month", "he", "wd"]])
    own = pd.Series(cell.reindex(key).to_numpy(), index=f.index)
    summer = [pd.Series(cell.reindex(pd.MultiIndex.from_arrays([np.full(len(f), m), f["he"], f["wd"]])).to_numpy(), index=f.index) for m in (7, 9)]
    f["hub"] = f["hub"].fillna(own).fillna((summer[0] + summer[1]) / 2.0)
    if f["hub"].isna().any():
        raise SystemExit("a model hour has no hub price after the fill rule")
    f["price"] = f["hub"].clip(lower=0.0).round(6)
    return f.drop(columns=["month", "wd"])


def append(dest: Path, name: str, rows: pd.DataFrame) -> None:
    old = pd.read_csv(dest / name)
    pd.concat([old, rows.reindex(columns=old.columns)], ignore_index=True).to_csv(dest / name, index=False, lineterminator="\n")


def build(case: Path, out: Path, actual: Path, factor: float = 1.0) -> Path:
    cfg = yaml.safe_load((case / "case.yaml").read_text())
    dest = out / f"{cfg['case_id']}_b{factor:g}"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(case, dest)
    today = date.today().isoformat()
    f = fill(model_hours(dest), read_hub(actual))

    append(dest, "zones.csv", pd.read_csv(G10 / "boundary_zones.csv"))
    links = pd.read_csv(G10 / "boundary_links.csv")
    limit = float(links["ntc_fwd_mw"].iloc[0])
    if factor != 1.0:
        links[["ntc_fwd_mw", "ntc_rev_mw"]] *= factor
        links["basis"] += f" Gate 10 variant: limit times {factor:g} (0 = island switch of C10-2; 0.5 and 2 reported, not judged)."
    links.to_csv(dest / "links.csv", index=False, lineterminator="\n")
    zone_load = pd.read_csv(G10 / "boundary_load.csv")
    rest = f[["period_id", "t"]].assign(zone=zone_load["zone"].iloc[0], demand_mw=float(zone_load["demand_mw"].iloc[0]))
    append(dest, "load.csv", rest)
    append(dest, "load_meta.csv", zone_load)
    append(dest, "resources.csv", pd.read_csv(G10 / "boundary_resources.csv"))
    fuel = pd.read_csv(G10 / "boundary_fuel.csv").assign(retrieved=today)
    n_fill, n_neg = int((~f["present"]).sum()), int((f["hub"] < 0).sum())
    fuel["basis"] += f"; this build: {len(f) - n_fill} model hours observed, {n_fill} estimated by the fill rule (the two clock-change days included), {n_neg} below 0 set to 0"
    append(dest, "fuel_map.csv", fuel)
    append(dest, "fuel_prices_meta.csv", fuel)
    append(dest, "fuel_prices.csv", f[["period_id", "t"]].assign(fuel_hub=HUB, price_usd_mmbtu=f["price"]))
    src = pd.concat([pd.read_csv(dest / "sources.csv"), pd.read_csv(G10 / "boundary_sources.csv")]).drop_duplicates("source_id")
    src.to_csv(dest / "sources.csv", index=False, lineterminator="\n")

    cfg["case_id"] = dest.name
    cfg["description"] = f"{cfg['description']}; Gate 10 price boundary (zone pjm_rest at the Western Hub day-ahead price, link limit {limit * factor:,.0f} MW)"
    cfg["tables"]["links"] = {"file": "links.csv", "sha256": ""}
    for entry in cfg["tables"].values():
        entry["sha256"] = hashlib.sha256((dest / entry["file"]).read_bytes()).hexdigest()
    (dest / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    sha = hashlib.sha256((actual / HUB_FILE).read_bytes()).hexdigest()
    print(f"G10 BOUNDARY {dest.name}: link limit {limit * factor:,.1f} MW (F = {limit:,.1f}); hub file sha256 {sha[:12]}; model hours {len(f)}: "
          f"{len(f) - n_fill} with a hub price, {n_fill} filled, {n_neg} below 0 set to 0; mean of the hours with a price {f.loc[f['present'], 'hub'].mean():.2f}, "
          f"of the filled hours {f.loc[~f['present'], 'hub'].mean():.2f} $/MWh nominal")
    return dest


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("out")
    ap.add_argument("--actual", required=True)
    ap.add_argument("--limit-factor", type=float, default=1.0)
    a = ap.parse_args()
    build(Path(a.case), Path(a.out), Path(a.actual), a.limit_factor)
