#!/usr/bin/env python3
"""Gate 13, G13-4 (criterion C13-3) — part 1: load, periods, hourly fuel prices and the small tables of `pjm_dom_2023`.

Reads the two EIA-930 sub-region files of 2023 (source `eia930`, pinned) and cases/pjm_dom_2023/fuel_prices_daily.csv (G13-3).
Writes into cases/pjm_dom_2023/: periods.csv (121 three-day blocks + a 2-day remainder), load.csv, load_meta.csv, zones.csv,
finance.csv, fuel_prices.csv; and reports/gate13-data/hourly.json.
Still to come (part 2, needs the Actions extracts): availability.csv (solar, wind, hydro, nuclear, in-year entry and retirement), case.yaml.

Usage: python scripts/g13/make_hourly.py <EIA930_SUBREGION_2023_Jan_Jun.csv> <EIA930_SUBREGION_2023_Jul_Dec.csv>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RETRIEVED = "2026-12-27"


def main(f1: Path, f2: Path) -> None:
    out = ROOT / "cases" / "pjm_dom_2023"
    d = pd.concat([pd.read_csv(f, low_memory=False) for f in (f1, f2)])
    d = d[(d["Balancing Authority"] == "PJM") & (d["Sub-Region"] == "DOM")].copy()
    d["date"] = pd.to_datetime(d["Data Date"], format="%m/%d/%Y")
    days = pd.date_range("2023-01-01", "2023-12-31", freq="D")
    # local prevailing time, 24 hours per calendar day (data-schema section 0). The two clock-change days (23 and 25 rows in the
    # file) carry no values in EIA-930 at all and are filled as whole days.
    grid = pd.DataFrame({"date": np.repeat(days, 24), "h": np.tile(np.arange(1, 25), 365)})
    m = grid.merge(d[["date", "Hour Number", "Demand (MW)"]].rename(columns={"Hour Number": "h", "Demand (MW)": "mw"}), on=["date", "h"], how="left")
    assert len(m) == 8760
    raw_rows, raw_empty = len(d), int(d["Demand (MW)"].isna().sum())
    v = m.mw.to_numpy(dtype=float).copy().reshape(365, 24)
    filled = np.isnan(v).copy()
    for di in np.where(filled.all(axis=1))[0]:          # whole day missing: mean of the same weekday one week before and after
        v[di] = (v[di - 7] + v[di + 7]) / 2.0
    flat = v.reshape(-1)
    idx = np.arange(8760)
    gap = np.isnan(flat)
    flat[gap] = np.interp(idx[gap], idx[~gap], flat[~gap])   # single hours: straight line between the neighbours
    n_filled = int(filled.sum())

    per = [dict(period_id=f"p{j + 1:03d}", weight_blocks=1.0, rep_kind="full_block", days_represented=3.0,
                source_start_date=days[3 * j].strftime("%Y-%m-%d")) for j in range(121)]
    per.append(dict(period_id="p122", weight_blocks=2.0 / 3.0, rep_kind="remainder", days_represented=2.0, source_start_date="2023-12-30"))
    pd.DataFrame(per).to_csv(out / "periods.csv", index=False)
    pid = np.array([f"p{min(k // 72, 121) + 1:03d}" for k in idx])
    t = np.where(idx < 121 * 72, idx % 72, idx - 121 * 72) + 1
    pd.DataFrame({"zone": "dom", "period_id": pid, "t": t, "demand_mw": np.round(flat, 1)}).to_csv(out / "load.csv", index=False)
    pd.DataFrame([dict(zone="dom", net_of_btm=True, year=2023, source_id="eia930", vintage="2023-subregion", retrieved=RETRIEVED,
                       method="observed", confidence="medium",
                       basis=f"EIA-930 hourly demand, balancing authority PJM, sub-region DOM, 2023 (six-month files); hour ending, local prevailing time; "
                             f"{n_filled} of 8,760 hours carry no value in the file (12 March and 5 November, the clock-change days, and one hour on 4 November) "
                             "and are filled: whole days with the mean of the same weekday one week before and after, the single hour by interpolation. "
                             "Demand as metered by PJM: net of generation behind the meter")]).to_csv(out / "load_meta.csv", index=False)
    pd.DataFrame([dict(zone_id="dom", name="Dominion zone (PJM), one-zone slice 2023", rto="PJM", source_id="eia860", vintage="2023", retrieved=RETRIEVED,
                       method="derived", confidence="medium", basis="zone = plants mapped in cases/raw/pjm_dom_2023/zone_map.csv", est_level=2)]).to_csv(out / "zones.csv", index=False)
    pd.DataFrame([dict(finance_class="dom_unused", mode="simple_crf", wacc_real_frac=0.07, source_id="pjm_dom_2023_assumed", vintage="G13-4", retrieved=RETRIEVED,
                       method="assumed", confidence="low", basis="placeholder required by the loader; fixed-fleet case, never used")]).to_csv(out / "finance.csv", index=False)

    fd = pd.read_csv(out / "fuel_prices_daily.csv")
    frames = []
    day_of = idx // 24
    for hub, g in fd.groupby("fuel_hub", sort=False):
        p = g.sort_values("date").price_usd_mmbtu.to_numpy()
        assert len(p) == 365
        frames.append(pd.DataFrame({"fuel_hub": hub, "period_id": pid, "t": t, "price_usd_mmbtu": p[day_of]}))
    pd.concat(frames).to_csv(out / "fuel_prices.csv", index=False)

    rep = {"load": {"hours": 8760, "raw_rows": raw_rows, "raw_empty": raw_empty, "filled": n_filled, "allowed_filled": 24,
                    "energy_twh": round(float(flat.sum()) / 1e6, 3), "peak_mw": round(float(flat.max()), 1),
                    "peak_at": f"{days[int(flat.argmax()) // 24].date()} hour {int(flat.argmax()) % 24 + 1}",
                    "min_mw": round(float(flat.min()), 1)},
           "periods": {"full_blocks": 121, "remainder_days": 2}}
    (ROOT / "reports/gate13-data/hourly.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
