"""G7-1 (D7-1, gate-7.md section 5): compare two run directories of the same case, A (reference, e.g. presolve off / old
golden) and B (candidate, presolve on), file by file.

  python -I scripts/g7/presolve_compare.py A_DIR B_DIR [--label NAME] [--md]

Rules (gate-7.md D7-1): total objective Z (sum of objective.csv value_usd_yr) equal to rel 1e-9; health statuses
(check_id -> status) unchanged and no fail in B; every canonical output file equal (numbers to rel 1e-9 / abs 1e-6, text
exactly, assumptions.md without run_id/fingerprint lines) or else listed with its kind, so a degenerate vertex can be
explained per file. Kinds: primal (an alternative optimal primal point: dispatch, flows, storage, capacity ...), dual (an
alternative optimal dual vertex: prices, reduced costs, rents, price-setter ...), meta (fingerprint, run metadata).
Exit 0 when Z and health pass (file differences are reported, not failed); 1 otherwise. Reads CSV/JSON/MD only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import pandas as pd

DUAL = ("price", "reduced_cost", "duals", "rent", "setter", "binding", "lmp", "cert", "capacity_price", "zone_hourly", "link_issues")
META = ("health.csv", "components.json", "run.json", "conditioning.json", "assumptions.md", "health_report.md", "record.json")
REL, ABS = 1e-9, 1e-6


def kind(name: str) -> str:
    if name in META or name.endswith(".log"):
        return "meta"
    return "dual" if any(k in name for k in DUAL) else "primal"


def z_total(d: Path) -> float:
    return float(pd.read_csv(d / "objective.csv")["value_usd_yr"].sum())


def health_map(d: Path) -> dict:
    h = pd.read_csv(d / "health.csv", dtype=str, keep_default_na=False)
    return dict(zip(h["check_id"], h["status"]))


def csv_diff(a: Path, b: Path) -> str | None:
    A = pd.read_csv(a, dtype=str, keep_default_na=False)
    B = pd.read_csv(b, dtype=str, keep_default_na=False)
    if list(A.columns) != list(B.columns):
        return f"columns differ: {list(A.columns)} vs {list(B.columns)}"
    if len(A) != len(B):
        return f"rows {len(A)} vs {len(B)}"
    worst, cols = 0.0, set()
    for c in A.columns:
        na, nb = pd.to_numeric(A[c], errors="coerce"), pd.to_numeric(B[c], errors="coerce")
        num = na.notna() & nb.notna()
        txt = ~num & (A[c] != B[c])
        if txt.any():
            cols.add(c)
            worst = math.inf
        d = (na[num] - nb[num]).abs()
        tol = (ABS + REL * pd.concat([na[num].abs(), nb[num].abs()], axis=1).max(axis=1))
        bad = d > tol
        if bad.any():
            cols.add(c)
            worst = max(worst, float(d[bad].max()))
    if not cols:
        return None
    return f"{len(cols)} column(s) differ ({', '.join(sorted(cols))}); max |diff| {worst:.6g}"


def text_diff(a: Path, b: Path) -> str | None:
    def lines(p):
        return [ln for ln in p.read_text().splitlines() if not ln.startswith(("- run_id: ", "- fingerprint: "))]
    la, lb = lines(a), lines(b)
    if la == lb:
        return None
    n = sum(1 for x, y in zip(la, lb) if x != y) + abs(len(la) - len(lb))
    return f"{n} line(s) differ"


def compare(a: Path, b: Path) -> dict:
    za, zb = z_total(a), z_total(b)
    rel = abs(za - zb) / max(1.0, abs(za))
    ha, hb = health_map(a), health_map(b)
    # a row only in B (a check added by a later formulation version) counts only if it is not a pass
    changed = {k: (ha.get(k), hb.get(k)) for k in sorted(set(ha) | set(hb))
               if ha.get(k) != hb.get(k) and not (k not in ha and hb.get(k) == "pass")}
    added = sorted(k for k in hb if k not in ha)
    fails = sorted(k for k, s in hb.items() if s == "fail")
    files = []
    for f in sorted({p.name for p in a.iterdir() if p.is_file()} | {p.name for p in b.iterdir() if p.is_file()}):
        pa, pb = a / f, b / f
        if not pa.exists() or not pb.exists():
            files.append({"file": f, "kind": kind(f), "diff": "only in " + ("B" if pb.exists() else "A")})
            continue
        try:
            d = csv_diff(pa, pb) if f.endswith(".csv") else text_diff(pa, pb)
        except Exception as e:  # unreadable or empty CSV: compare as text
            d = text_diff(pa, pb) if pa.suffix != ".gz" else f"not compared ({e.__class__.__name__})"
        if d:
            files.append({"file": f, "kind": kind(f), "diff": d})
    ok = rel <= REL and not changed and not fails
    return {"z_a": za, "z_b": zb, "z_rel": rel, "health_changed": changed, "health_fail_b": fails, "health_added": added, "files": files, "pass": ok}


def md(label: str, r: dict) -> str:
    out = [f"### {label}: {'PASS' if r['pass'] else 'FAIL'}",
           f"Z A {r['z_a']:.6f}, B {r['z_b']:.6f}, rel {r['z_rel']:.2e}; health changed: {r['health_changed'] or 'none'}; "
           f"fails in B: {r['health_fail_b'] or 'none'}" + (f"; rows new in B (pass): {r['health_added']}" if r["health_added"] else "")]
    if r["files"]:
        out.append("| file | kind | difference |\n|---|---|---|")
        out += [f"| {f['file']} | {f['kind']} | {f['diff']} |" for f in r["files"]]
    else:
        out.append("All canonical files equal.")
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("a")
    ap.add_argument("b")
    ap.add_argument("--label", default="")
    ap.add_argument("--md", action="store_true")
    x = ap.parse_args()
    r = compare(Path(x.a), Path(x.b))
    print(md(x.label or Path(x.b).name, r) if x.md else json.dumps(r, indent=1, default=str))
    sys.exit(0 if r["pass"] else 1)


if __name__ == "__main__":
    main()
