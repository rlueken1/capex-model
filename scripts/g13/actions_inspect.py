#!/usr/bin/env python3
"""Gate 13, G13-4: look inside the LBNL plant-level hourly solar zip (run in Actions; stdlib only + the `unzip` program).

The zip (5.1 GB, one CSV per EIA plant id) uses a compression method Python's zipfile cannot read, so members are read with `unzip -p`.
Prints the first and last lines of a few in-zone plant files, and the lines of the first days of 2023.
Usage: python scripts/g13/actions_inspect.py <lbnl zip> <plant id> [<plant id> ...]
"""
from __future__ import annotations

import subprocess
import sys

if __name__ == "__main__":
    z = sys.argv[1]
    for pid in sys.argv[2:]:
        r = subprocess.run(["unzip", "-p", z, f"{pid}.csv"], capture_output=True)
        if r.returncode != 0:
            print(f"PLANT {pid}: unzip exit {r.returncode}: {r.stderr.decode()[:300]}")
            continue
        lines = r.stdout.decode("utf-8", "replace").splitlines()
        print(f"PLANT {pid}: {len(lines)} lines")
        for ln in lines[:4] + lines[-2:]:
            print("   |", ln[:500])
        y23 = [ln for ln in lines if "2023-01-0" in ln or "1/1/2023" in ln or "2023-07-01" in ln]
        print(f"   lines matching early 2023 or 1 July 2023: {len(y23)}")
        for ln in y23[:30] + y23[-30:]:
            print("   >", ln[:500])
