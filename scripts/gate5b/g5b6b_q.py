"""G5b-6b verifier analysis: gate-5b.md section 7 metrics (Q2, Q3, Q3g, Q15-Q18) of one X-family case from run folders.

Read-only on run outputs; imports only the verifier harness tests/test_gate5_comparison.py (Run, q2/q3/q15) and tests/g5pdc.py.
Usage:  python -I scripts/gate5b/g5b6b_q.py CASE ROOT [--ns 8,12,16,24] [--nstar 12]
ROOT holds the run folders X0/, FY<n*>/, X<n>/ (each a run output folder as written by `capex run`). Missing folders are
reported as "not available", never filled in. Thresholds are the spec numbers and are not parameters.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "tests"))
import g5pdc as g                              # noqa: E402
import test_gate5_comparison as t5             # noqa: E402

CASE = ""
Q16_MAX, Q17_MULT, Q17_ABS, Q18_Q05, Q18_SHARE_PP = 0.01, 1.25, 1e-6, 0.10, 2.0


def load(case: str, d: Path) -> t5.Run | None:
    if not (d / "run.json").exists():
        return None
    res = pd.read_csv(REPO / "cases" / case / "resources.csv", usecols=["resource_id", "zone", "type", "tech"])
    return t5.Run(d, res)


def z_total(r: t5.Run) -> float:
    return float(json.loads((r.d / "run.json").read_text())["z_total_usd_yr"])


def z_fy_comparable(fy: t5.Run, xn: t5.Run) -> float:
    """Full-year cost of the X(n*) fleet on the X0 basis (as tests/gate5b/test_certs.py C8): the FY run carries the fleet as existing
    (Z_inv = 0, fleet fixed cost in Z0), so replace the candidates' Z0 rows by the fleet's annualised capex = Z_inv of the X(n*) run."""
    obj = fy.t("objective")
    z0_fleet = float(obj[(obj["component"] == "Z0") & obj["id"].isin(cand_ids(fy))]["value_usd_yr"].sum())
    return z_total(fy) - z0_fleet + xn.z("Z_inv")


def cand_ids(r: t5.Run) -> set:
    full = pd.read_csv(REPO / "cases" / CASE / "resources.csv", usecols=["resource_id", "status"])
    return set(full.loc[full["status"] == "candidate", "resource_id"])


def use_and_energy(r: t5.Run) -> tuple[float, float, int]:
    w = r.zh["period"].map(r.w)
    hours = int(round(((r.zh["unserved_mw"] > 1e-6) * w).sum()))   # weighted zone-hours with USE (listing only)
    return float((r.zh["unserved_mw"] * w).sum()), float((r.zh["demand_mw"] * w).sum()), hours


def q3_table(x: t5.Run, x0: t5.Run, ranges: pd.DataFrame | None) -> pd.DataFrame:
    t = t5.q3(x, x0)
    t["x0_total_share"] = t["x0"] / t["x0"].sum() if t["x0"].sum() > 0 else np.nan
    t["range_pending"] = False
    if ranges is not None:
        r = ranges[ranges["measure"] == "mw"].groupby("tech")[["unique"]].all()
        t["range_pending"] = [bool(t.index[i] in r.index and not r.loc[t.index[i], "unique"]) for i in range(len(t))]
    return t


def q3g(x0: t5.Run) -> tuple[bool, str]:
    b = x0.built_by_tech()
    tot = float(b.sum())
    big = [k for k, v in b.items() if tot > 0 and v >= 0.02 * tot]
    return (tot > 0 and len(big) >= 2), f"sum x_X0 = {tot:,.1f} MW; techs >= 2%: {big}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("root", type=Path)
    ap.add_argument("--ns", default="8,12,16,24")
    ap.add_argument("--nstar", type=int, default=12)
    a = ap.parse_args()
    global CASE
    CASE = a.case
    x0 = load(a.case, a.root / "X0")
    rng_path = a.root / "X0r" / "build_range.csv"
    ranges = pd.read_csv(rng_path) if rng_path.exists() else None
    print(f"## {a.case}")
    if x0 is None:
        print("X0: not available -> Q2, Q3, Q3g, Q16, Q17, Q18 not judged")
    else:
        ok, why = q3g(x0)
        print(f"Q3g: {'PASS' if ok else 'FAIL'} ({why}); Z_X0 = {z_total(x0):,.2f}")
        if ranges is not None:
            print(ranges[["tech", "measure", "x_star", "x_min", "x_max", "unique"]].to_string(index=False))
    for n in (int(v) for v in a.ns.split(",")):
        x = load(a.case, a.root / f"X{n}")
        if x is None:
            print(f"\nX({n}): not available")
            continue
        print(f"\n### X({n})  Z = {z_total(x):,.2f}")
        if x0 is not None:
            q2 = abs(z_total(x) - z_total(x0)) / z_total(x0)
            print(f"Q2 = {q2:.3e} (limit 0.02) {'PASS' if q2 <= 0.02 else 'FAIL'}")
            print(q3_table(x, x0, ranges).round(3).to_string())
        fy = load(a.case, a.root / f"FY{n}")
        if fy is not None:
            q = t5.q15(x, fy)
            print(f"Q15 = {q['value']:.4g} (limit 0.05) {'PASS' if q['ok'] else 'FAIL'}; full W1/mean = {q['w1_rel']:.4g}")
            if x0 is not None:
                zf = z_fy_comparable(fy, x)
                q16 = (zf - z_total(x0)) / z_total(x0)
                print(f"Q16 (Z_FY on X0 basis = {zf:,.2f}; raw FY total {z_total(fy):,.2f}) = {q16:.3e} (limit 0.01, >= 0 by C8) {'PASS' if 0 <= q16 + 1e-9 and q16 <= Q16_MAX else 'FAIL'}")
                u_fy, e_fy, h_fy = use_and_energy(fy)
                u0, e0, h0 = use_and_energy(x0)
                lim = Q17_MULT * u0 + Q17_ABS * e0
                print(f"Q17 USE_FY = {u_fy:,.4f} MWh vs limit {lim:,.4f} (USE_X0 {u0:,.4f}, E_annual {e0:,.0f}) "
                      f"{'PASS' if u_fy <= lim else 'FAIL'}; USE weighted zone-hours FY {h_fy}, X0 {h0}")
                m = g.pdc_metrics(x.sample(None), x0.sample(None))
                q05, (sx, s0) = m["q_err"][0.05], m["share_le0"]
                ok18 = abs(q05) <= Q18_Q05 * m["norm"] and abs(sx - s0) * 100 <= Q18_SHARE_PP
                print(f"Q18 q05 err = {q05:.4g} $/MWh ({q05 / m['norm']:.4g} x mean {m['norm']:.3f}; limit 0.10), share <= $0: X {sx:.4%} "
                      f"vs X0 {s0:.4%} (diff {abs(sx - s0) * 100:.3f} pp; limit 2) {'PASS' if ok18 else 'FAIL'}; "
                      f"W1_trim(X, X0)/mean = {m['w1_rel_trim']:.4g} (info)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
