#!/usr/bin/env python3
"""Gate 10, G10-1 (data lead): gas level `V` of gate-10.md section 2, a data-only step on any copy of `cases/pjm_dom_2023`.

`dom_gas` keeps its daily (Henry Hub) shape; each month is multiplied by N3045VA3 / receipts cost of that month, both from
`reports/gate13-data/units.json` (key `gas`), so each month's mean equals EIA series N3045VA3 (Virginia, price of natural gas delivered to
electric power consumers). Changes `fuel_prices.csv`, `fuel_prices_daily.csv`, the `dom_gas` row of `fuel_prices_meta.csv`, the hashes in `case.yaml`.
Usage: python scripts/g10/gas_v.py <case dir> <out dir>     (writes <out dir>/<case_id>_gasv and prints the day-weighted 2023 mean)
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
HUB, TARGET, TODAY = "dom_gas", 3.2616, "2026-12-28"   # C10-1: day-weighted 2023 mean within 0.5 % of TARGET, nominal $/MMBtu


def ratios() -> pd.Series:
    g = json.loads((ROOT / "reports/gate13-data/units.json").read_text())["gas"]
    return pd.Series([v / r for v, r in zip(g["monthly_n3045va3"], g["monthly_receipts_cost"])], index=range(1, 13))


def apply(case: Path) -> float:
    """Rescale the case in place; return the day-weighted 2023 mean of the new daily series (nominal $/MMBtu)."""
    k = ratios()
    daily = pd.read_csv(case / "fuel_prices_daily.csv")
    hit = daily["fuel_hub"] == HUB
    daily.loc[hit, "price_usd_mmbtu"] = (daily.loc[hit, "price_usd_mmbtu"] * pd.to_datetime(daily.loc[hit, "date"]).dt.month.map(k)).round(4)
    daily.to_csv(case / "fuel_prices_daily.csv", index=False, lineterminator="\n")
    hourly, periods = pd.read_csv(case / "fuel_prices.csv"), pd.read_csv(case / "periods.csv")
    hit = hourly["fuel_hub"] == HUB
    start = hourly.loc[hit, "period_id"].map(pd.to_datetime(periods.set_index("period_id")["source_start_date"]))
    day = start + pd.to_timedelta((hourly.loc[hit, "t"] - 1) // 24, unit="D")
    new = day.dt.strftime("%Y-%m-%d").map(daily[daily["fuel_hub"] == HUB].set_index("date")["price_usd_mmbtu"])   # the hourly table carries the day's price
    if new.isna().any():
        raise SystemExit("a model day has no daily gas price")
    hourly.loc[hit, "price_usd_mmbtu"] = new
    hourly.to_csv(case / "fuel_prices.csv", index=False, lineterminator="\n")
    meta = pd.read_csv(case / "fuel_prices_meta.csv")
    row = meta["fuel_hub"] == HUB
    meta.loc[row, ["source_id", "vintage", "retrieved", "method", "confidence"]] = ["gas_basis_fallback", "HH daily + EIA N3045VA3 2023", TODAY, "estimated", "medium"]
    meta.loc[row, "basis"] = ("Henry Hub daily spot (EIA RNGWHHD; 249 trading days, other days = last trading day) scaled so each month's mean equals EIA series "
                              "N3045VA3 (Virginia natural gas price delivered to electric power consumers, monthly, $/Mcf at 1.043 MMBtu/Mcf); Gate 10 gas level V "
                              "(gate-10.md section 2; month ratios from reports/gate13-data/units.json)")
    meta.to_csv(case / "fuel_prices_meta.csv", index=False, lineterminator="\n")
    cfg = yaml.safe_load((case / "case.yaml").read_text())
    cfg["case_id"] = f"{cfg['case_id']}_gasv"
    cfg["description"] = f"{cfg['description']}; Gate 10 gas level V (N3045VA3)"
    for entry in cfg["tables"].values():
        entry["sha256"] = hashlib.sha256((case / entry["file"]).read_bytes()).hexdigest()
    (case / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    d = daily[(daily["fuel_hub"] == HUB) & daily["date"].str.startswith("2023")]
    return float(d["price_usd_mmbtu"].mean())


def build(case: Path, out: Path) -> Path:
    dest = out / f"{yaml.safe_load((case / 'case.yaml').read_text())['case_id']}_gasv"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(case, dest)
    mean = apply(dest)
    print(f"G10 GAS V {dest.name}: day-weighted 2023 mean {mean:.4f} $/MMBtu nominal, target {TARGET} ({100 * (mean / TARGET - 1):+.2f} %)")
    return dest


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
