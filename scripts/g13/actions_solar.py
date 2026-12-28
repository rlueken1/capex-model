#!/usr/bin/env python3
"""Gate 13, G13-4: zone-total hourly solar profile of 2023 from the LBNL plant-level estimates (run in Actions; stdlib + `unzip`).

For every in-zone solar plant of cases/raw/pjm_dom_2023/fleet.csv the member <plant id>.csv is read with `unzip -p` (the zip's
compression method is not readable by Python). Column `gen_clean` (MW, hour beginning, UTC) is put on the case's clock: local
prevailing time (America/New_York), hour ending, 24 hours per calendar day (the hour skipped in March is 0, the hour repeated
in November is averaged; both are night hours).
Printed to the log, nothing is committed or uploaded:
  SOLAR_H,<hour index 0..8759>,<zone total MW>      8,760 lines
  SOLAR_M,<plant id>,<12 monthly MWh>               one line per plant found
  SOLAR_MISSING,<plant id>                          plants with no member in the zip
Usage: python scripts/g13/actions_solar.py <lbnl zip> <fleet.csv>
"""
from __future__ import annotations

import csv
import subprocess
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

NY = ZoneInfo("America/New_York")
JAN1 = datetime(2023, 1, 1).date()


def main(z: str, fleet: str) -> None:
    plants = sorted({int(r["plant_id"]) for r in csv.DictReader(open(fleet)) if r["class"] == "solar"})
    tot = [0.0] * 8760
    cnt_template = None
    found = 0
    for pid in plants:
        r = subprocess.run(["unzip", "-p", z, f"{pid}.csv"], capture_output=True)
        if r.returncode != 0 or not r.stdout:
            print(f"SOLAR_MISSING,{pid}")
            continue
        rows = csv.reader(r.stdout.decode("utf-8", "replace").splitlines())
        head = next(rows)
        col = head.index("gen_clean")
        val = [0.0] * 8760
        cnt = [0] * 8760
        for row in rows:
            ts = row[0]
            if not (ts.startswith("2023") or ts.startswith("2024-01-01")):
                continue
            loc = datetime.strptime(ts[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc).astimezone(NY)
            day = (loc.date() - JAN1).days
            if not 0 <= day < 365:
                continue
            k = day * 24 + loc.hour            # hour beginning h -> hour ending h + 1 -> index h
            v = row[col]
            val[k] += float(v) if v not in ("", "nan") else 0.0
            cnt[k] += 1
        val = [v / c if c > 1 else v for v, c in zip(val, cnt)]
        if cnt_template is None:
            cnt_template = cnt
        month = [0.0] * 12
        for k, v in enumerate(val):
            month[datetime.fromordinal(JAN1.toordinal() + k // 24).month - 1] += v
            tot[k] += v
        print("SOLAR_M," + str(pid) + "," + ",".join(f"{m:.1f}" for m in month))
        found += 1
    print(f"SOLAR_SUMMARY plants={len(plants)} found={found} annual_gwh={sum(tot) / 1e3:.1f} "
          f"hours_with_no_row={sum(1 for c in (cnt_template or []) if c == 0)} hours_with_two_rows={sum(1 for c in (cnt_template or []) if c == 2)}")
    for k, v in enumerate(tot):
        print(f"SOLAR_H,{k},{v:.2f}")
    print("SOLAR_END")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
