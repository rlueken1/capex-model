"""G5b-6b: n-convergence of X(n) builds when X0 is NOT available (information only, never a Q3 verdict).
Usage: python -I scripts/gate5b/g5b6b_nconv.py CASE ROOT [--ref 24] [--ns 8,12,16,24]
Prints Z and per-tech new MW per n and the Q3 rule applied with X(ref) in place of X0 (labelled 'vs X(ref)')."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]


def built(case: str, d: Path) -> pd.Series:
    res = pd.read_csv(REPO / "cases" / case / "resources.csv", usecols=["resource_id", "tech"]).set_index("resource_id")["tech"]
    cap = pd.read_csv(d / "capacity.csv")
    return cap.groupby(cap["resource_id"].map(res))["new_mw"].sum()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("root", type=Path)
    ap.add_argument("--ns", default="8,12,16,24")
    ap.add_argument("--ref", type=int, default=24)
    a = ap.parse_args()
    ns = [int(v) for v in a.ns.split(",") if (a.root / f"X{v}" / "run.json").exists()]
    rows, z = {}, {}
    for n in ns:
        rows[n] = built(a.case, a.root / f"X{n}")
        z[n] = float(json.loads((a.root / f"X{n}" / "run.json").read_text())["z_total_usd_yr"])
    t = pd.DataFrame(rows).fillna(0.0)
    t = t[(t.abs().sum(axis=1) > 0)]
    print(f"## {a.case}: new MW by tech\n{t.round(1).to_string()}\nZ: " + ", ".join(f"X{n} {z[n]:,.0f}" for n in ns))
    if a.ref in rows:
        ref, tot = rows[a.ref], rows[a.ref].sum()
        for n in ns:
            if n == a.ref:
                continue
            lim = (0.10 * ref).clip(lower=0.02 * tot)
            d = (rows[n].reindex(ref.index).fillna(0) - ref).abs()
            bad = [f"{k} {d[k]:.0f}>{lim[k]:.0f}" for k in ref.index if d[k] > lim[k]]
            print(f"X({n}) vs X({a.ref}) Q3-rule: {'all within' if not bad else 'outside: ' + '; '.join(bad)}; |dZ|/Z = {abs(z[n]-z[a.ref])/z[a.ref]:.3%}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
