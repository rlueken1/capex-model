"""Data-lead smoke check (not a verifier test): solve cases/T5b_* and compare with docs/gates/gate-5b.md section 3.

    python scripts/check_t5b_toys.py [OUTDIR]       (needs highspy; PYTHONPATH is set for the child runs)
Tolerances: Z and builds rel 1e-7 (abs 1e-6 for zero builds); block-average prices abs 1e-4 $/MWh.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
W = 365 / 3
HEALTH: list[tuple[str, str, str]] = []
ROWS: list[tuple[str, str, float, float, bool]] = []


def chk(case, what, got, exp, tol, rel=False):
    err = abs(got - exp) / max(abs(exp), 1.0) if rel else abs(got - exp)
    ROWS.append((case, what, got, exp, err <= tol))


def solve(case, out):
    o = Path(out) / case
    env = {**os.environ, "PYTHONPATH": str(REPO / "src")}
    r = subprocess.run([sys.executable, "-m", "capex", "run", str(REPO / "cases" / case), "--out", str(o)],
                       capture_output=True, text=True, env=env, cwd=REPO)
    if not (o / "capacity.csv").exists():
        print(r.stdout[-2000:], r.stderr[-2000:])
        raise SystemExit(f"{case}: run failed")
    if r.returncode != 0:     # outputs are written even when a health check fails; report it, judge the numbers anyway
        h = pd.read_csv(o / "health.csv")
        for _, row in h[h.status.astype(str) == "fail"].iterrows():
            HEALTH.append((case, str(row.check_id), str(row.value)))
    return o


def load(o):
    cap = pd.read_csv(o / "capacity.csv").set_index("resource_id")
    obj = pd.read_csv(o / "objective.csv")
    zh = pd.read_csv(o / "zone_hourly.csv")
    fl = pd.read_csv(o / "flows.csv")
    return cap, float(obj.loc[obj.component == "total", "value_usd_yr"].sum()), zh, fl


def mean_pi(zh, zone, ts):
    d = zh[(zh.zone == zone) & zh.t.isin(list(ts))]
    return float(d.lmp_usd_mwh.mean())


def builds(case, cap, exp):
    for r, (mw, mwh) in exp.items():
        chk(case, f"x^P {r}", float(cap.loc[r, "new_mw"]), mw, 1e-7, rel=True)
        if mwh is not None:
            chk(case, f"x^E {r}", float(cap.loc[r, "new_mwh"]), mwh, 1e-7, rel=True)


def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(tempfile.mkdtemp())
    Z = {}
    c = "T5b_screen"
    cap, z, zh, _ = load(solve(c, out))
    builds(c, cap, {"base": (80, None), "mid": (80, None), "peak": (40, None)})
    chk(c, "Z", z, 60589000, 1e-7, rel=True)
    chk(c, "USE t=1 MW", float(zh[zh.t == 1].unserved_mw.iloc[0]), 30, 1e-6)
    p200 = 70 + (80000 - 430 * W) / (5 * W)
    chk(c, "pi t=1 (VOLL)", mean_pi(zh, "A", [1]), 500, 1e-4)
    chk(c, "pi 200h block mean", mean_pi(zh, "A", range(2, 7)), p200, 1e-4)
    chk(c, "pi 160h block mean", mean_pi(zh, "A", range(7, 25)), 48.6301, 1e-4)
    chk(c, "pi 120h block (unique)", mean_pi(zh, "A", range(25, 49)), 30, 1e-4)
    chk(c, "pi 80h block mean", mean_pi(zh, "A", range(49, 73)), 21.3699, 1e-4)

    for c, ce in (("T5b_arb", 1000), ("T5b_arb_b", 4000)):
        cap, z, zh, _ = load(solve(c, out))
        Z[c] = z
        a = c == "T5b_arb"
        builds(c, cap, {"bat": ((50, 1620) if a else (0, 0))})
        chk(c, "Z", z, 22136600 if a else 26280000, 1e-7, rel=True)
        chk(c, "USE MWh", float(zh.unserved_mw.sum()), 0, 1e-6)
        if a:
            chk(c, "pi high hours", mean_pi(zh, "A", range(37, 73)), 60, 1e-4)
            chk(c, "pi low-hour mean", mean_pi(zh, "A", range(1, 37)), 48.6 - 42400 / (36 * W), 1e-4)
        else:
            chk(c, "reduced cost >= 0 (rent<=cost)", min(float(cap.loc["bat", "x_reduced_cost_usd_mw_yr"]), 0.0), 0.0, 1e-6)

    sun = [t for t in range(1, 73) if 7 <= (t - 1) % 24 + 1 <= 18]
    night = [t for t in range(1, 73) if t not in sun]
    for c in ("T5b_vres", "T5b_vres_b"):
        cap, z, zh, _ = load(solve(c, out))
        a = c == "T5b_vres"
        builds(c, cap, {"pv": ((200, None) if a else (100, None)), "bat": ((100, 1200) if a else (0, 0))})
        gas = float(pd.read_csv(Path(out) / c / "dispatch.csv").query("resource=='gas'").g_mw.sum())
        chk(c, "gas dispatch (MWh/period)", gas, 0.0 if a else 100.0 * 36, 1e-6, rel=not a)
        chk(c, "Z", z, 16000000 if a else 25900000, 1e-7, rel=True)
        chk(c, "USE MWh", float(zh.unserved_mw.sum()), 0, 1e-6)
        if a:
            chk(c, "pi day mean", mean_pi(zh, "A", sun), 40000 / 4380, 1e-4)
            chk(c, "pi night mean", mean_pi(zh, "A", night), 40000 / 4380 + 80000 / 4380, 1e-4)
        else:
            chk(c, "pi night mean", mean_pi(zh, "A", night), 50, 1e-4)

    for c in ("T5b_2zone", "T5b_2zone_b"):
        cap, z, zh, fl = load(solve(c, out))
        Z[c] = z
        a = c == "T5b_2zone"
        builds(c, cap, {"a_base": ((110, None) if a else (150, None)), "b_base": ((40, None) if a else (0, None)),
                        "b_peak": ((60, None))})
        chk(c, "Z", z, 50688000 if a else 47184000, 1e-7, rel=True)
        chk(c, "USE MWh", float(zh.unserved_mw.sum()), 0, 1e-6)
        mu = float((fl.congestion_rent_usd_mwh * W).sum())
        chk(c, "sum w*mu $/MW-yr", mu, 87600 if a else 0, 1e-3)
        if a:
            chk(c, "flow all hours (MW)", float(fl.flow_mw.min()), 60, 1e-6)
            chk(c, "flow all hours (max)", float(fl.flow_mw.max()), 60, 1e-6)
            chk(c, "pi_A mean", mean_pi(zh, "A", range(1, 73)), 31.4155, 1e-4)
            chk(c, "pi_B off-peak mean", mean_pi(zh, "B", range(1, 67)), 32.9265, 1e-4)
            chk(c, "pi_B peak mean", mean_pi(zh, "B", range(67, 73)), 134.7945, 1e-4)
    chk("T5b_2zone(_b)", "Za - Zb", Z["T5b_2zone"] - Z["T5b_2zone_b"], 3504000, 1e-7, rel=True)

    print(f"{'case':<14}{'quantity':<34}{'computed':>18}{'expected':>18}  result")
    for case, what, got, exp, ok in ROWS:
        print(f"{case:<14}{what:<34}{got:>18.6f}{exp:>18.6f}  {'PASS' if ok else 'FAIL'}")
    bad = [r for r in ROWS if not r[4]]
    for case, name, val in HEALTH:
        print(f"HEALTH FAIL (run exit != 0)  {case}: {name} = {val}")
    print(f"\n{len(ROWS) - len(bad)}/{len(ROWS)} pass")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
