"""G6-9a (C6-9, gate-5b.md section 2 "Negative control"; gate-6.md section 5): the pre-P15 case `rts_gmlc_x_pre15` must build
nothing — Z_inv = 0 and every candidate's rent <= its cost (reduced cost >= 0, certificate C3 / `build.bound_rent`).

Reads one run folder (objective.csv, build_cert.csv, health.csv). Criteria (judged on every run of the case it is given):
  N1  Z_inv = sum of objective.csv rows `Z_inv`              <= 1e-6 * |Z total|   (zero up to solver tolerance)
  N2  every build_cert.csv column x                           <= 1e-6 MW (MWh)
  N3  every candidate column: rent <= c_lp * (1 + 1e-6) + 1e-6   (reduced cost s = c - rent >= 0, i.e. rent <= cost)
  N4  health.csv has no `fail` row (C1-C9, L1, UNEXPLAINED as on every run)
Read-only; no capex import. Usage: python -I scripts/gate5b/g6_negctl.py RUN_DIR [RUN_DIR ...]
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

TOL_REL, TOL_ABS = 1e-6, 1e-6


def check(d: Path) -> tuple[bool, list[str]]:
    obj = list(csv.DictReader((d / "objective.csv").open()))
    z_inv = sum(float(r["value_usd_yr"]) for r in obj if r["component"] == "Z_inv")
    z_tot = sum(float(r["value_usd_yr"]) for r in obj if r["component"] == "total")
    cert = list(csv.DictReader((d / "build_cert.csv").open()))
    health = list(csv.DictReader((d / "health.csv").open()))
    x_max = max((float(r["x"]) for r in cert), default=0.0)
    s_min = min(((float(r["c_lp"]) - float(r["rent"])) / max(1.0, abs(float(r["c_lp"]))) for r in cert), default=0.0)
    built = [r["resource_id"] + "/" + r["column"] for r in cert if float(r["x"]) > TOL_ABS]
    over = [r["resource_id"] + "/" + r["column"] for r in cert
            if float(r["rent"]) > float(r["c_lp"]) * (1 + TOL_REL) + TOL_ABS]
    fails = [r["check_id"] for r in health if r["status"] == "fail"]
    n1 = abs(z_inv) <= TOL_REL * max(1.0, abs(z_tot))
    rows = [f"N1 Z_inv = {z_inv:.6g} $/yr (Z total {z_tot:.6g})            {'PASS' if n1 else 'FAIL'}",
            f"N2 max candidate x = {x_max:.3g}; built: {built or 'none'}      {'PASS' if not built else 'FAIL'}",
            f"N3 min (cost - rent)/cost = {s_min:.4g} over {len(cert)} columns; rent > cost: {over or 'none'}   "
            f"{'PASS' if not over else 'FAIL'}",
            f"N4 health fail rows: {fails or 'none'}   {'PASS' if not fails else 'FAIL'}"]
    return n1 and not built and not over and not fails, rows


def main() -> int:
    worst = True
    for a in sys.argv[1:]:
        d = Path(a)
        if not (d / "build_cert.csv").exists():
            print(f"## {d.name}: no run outputs (not available)")
            continue
        ok, rows = check(d)
        worst &= ok
        print(f"## negative control {d.name}: {'PASS' if ok else 'FAIL'}")
        print("\n".join("   " + r for r in rows))
    return 0 if worst else 1


if __name__ == "__main__":
    sys.exit(main())
