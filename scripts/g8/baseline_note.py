"""G8-1 (gate-8.md section 7, F7-R-4; DECISIONS 120(4), 112(3)): the lines a refreshed X-family baseline file carries besides
the section-7 Q lines of scripts/gate5b/g5b6b_q.py. Read-only on run folders; no solve; no threshold of its own (Q20 is the
G7-9 verifier judge `scripts/g7/g79_judge.py::q20`, called as is).

  python -I scripts/g8/baseline_note.py CASE ROOT [--prev PREV_ROOT] [--n 16]

ROOT and PREV_ROOT hold <tag>/ run folders of CASE (assemble_roots layout: X0, X0r, X<n>, FY<n>). Prints
  1. provenance per run: run_id, git commit, the solver options the run recorded (run.json `solver_options`, presolve first);
  2. Q20 at (n, k) from X(n), FY(n), X0 (only for n = 16, the tags the judge reads);
  3. new MW by tech and zone of X(n) and of X0, next to the previous accepted baseline (PREV_ROOT) where it exists, and
     whether the move is a zone split only (same Z and same MW by tech, rel 1e-6) or more than that. Nothing is filled in:
     a missing run is printed as missing."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
REL = 1e-6
MOVED_MW = 1e-3


def run_json(d: Path) -> dict | None:
    path = d / "run.json"
    return json.loads(path.read_text()) if path.exists() else None


def provenance_line(tag: str, d: Path) -> str:
    rj = run_json(d)
    if rj is None:
        return f"{tag:5s} missing"
    opts = dict(rj.get("solver_options") or {})
    presolve = opts.pop("presolve", "not recorded")
    rest = ", ".join(f"{k}={v}" for k, v in sorted(opts.items()))
    return (f"{tag:5s} presolve={presolve} | status {rj.get('status')} | health {rj.get('health')} | run_id {rj.get('run_id')} | "
            f"commit {str(rj.get('git_commit'))[:10]} | {rj.get('solver')} {rj.get('solver_version')} | {rest}")


def candidates(case: str) -> pd.DataFrame:
    res = pd.read_csv(REPO / "cases" / case / "resources.csv", usecols=["resource_id", "zone", "tech", "status"])
    return res[res["status"] == "candidate"].set_index("resource_id")


def new_mw(d: Path, cand: pd.DataFrame) -> pd.Series:
    """New MW of the candidates by (tech, zone) from capacity.csv; candidates without a row count 0."""
    cap = pd.read_csv(d / "capacity.csv").set_index("resource_id")["new_mw"].reindex(cand.index).fillna(0.0)
    return cap.groupby([cand["tech"], cand["zone"]]).sum()


def split_verdict(z_new: float, z_old: float, new: pd.Series, old: pd.Series) -> str:
    rel = lambda a, b: abs(a - b) / max(1.0, abs(b))
    by_tech = pd.DataFrame({"new": new.groupby(level=0).sum(), "old": old.groupby(level=0).sum()}).fillna(0.0)
    worst_tech = max((rel(r.new, r.old) for r in by_tech.itertuples()), default=0.0)
    moved = int(((new - old).abs() > MOVED_MW).sum())
    z_rel = rel(z_new, z_old) if z_old else float("nan")
    if moved == 0:
        kind = "same zone split as the previous baseline"
    elif z_rel <= REL and worst_tech <= REL:
        kind = "DEGENERATE ZONE SPLIT (same Z and same MW by tech at rel 1e-6; another optimal vertex)"
    else:
        kind = "NOT a zone split only (Z or MW by tech differ beyond rel 1e-6)"
    return f"Z rel diff {z_rel:.2e}; MW by tech worst rel diff {worst_tech:.2e}; (tech, zone) cells moved > {MOVED_MW} MW: {moved} -> {kind}"


def zone_split(tag: str, d: Path, prev: Path | None, cand: pd.DataFrame) -> list[str]:
    rj = run_json(d)
    if rj is None:
        return [f"### {tag}: run missing"]
    new = new_mw(d, cand)
    out = [f"### {tag} new MW by tech and zone"]
    prev_rj = run_json(prev) if prev is not None else None
    if prev_rj is None:
        built = new[new.abs() > MOVED_MW]
        out += [built.unstack(fill_value=0.0).round(3).to_string() if len(built) else "no new MW",
                "previous accepted baseline: no run of this tag (nothing to compare)"]
        return out
    old = new_mw(prev, cand).reindex(new.index).fillna(0.0)
    t = pd.DataFrame({"new": new, "previous": old, "diff": new - old})
    t = t[(t[["new", "previous"]].abs() > MOVED_MW).any(axis=1)]
    out.append(t.round(3).to_string() if len(t) else "no new MW in either run")
    out.append(f"previous: run_id {prev_rj.get('run_id')}, presolve={(prev_rj.get('solver_options') or {}).get('presolve', 'not recorded')}")
    out.append(split_verdict(float(rj["z_total_usd_yr"]), float(prev_rj["z_total_usd_yr"]), new, old))
    return out


def q20_line(case: str, root: Path) -> str:
    for p in (REPO / "scripts", REPO / "scripts/g7"):
        sys.path.insert(0, str(p))
    import g79_judge
    r = g79_judge.q20(root.parent, case)
    if "(R-C)/C" not in r:
        return f"Q20: {r['verdict']}"
    return (f"Q20 (R_FY - C_fix)/C_fix = {r['(R-C)/C']} (limit |.| <= {g79_judge.Q20_MAX}) {r['verdict'].strip('*')}; pk = {r['pk']}, "
            f"X(16) pk {r['X(16) pk MW']} MW, X0 pk {r['X0 pk MW']} MW, C_fix {r['C_fix $/MW-yr']} $/MW-yr, R_FY {r['R_FY $/MW-yr']} $/MW-yr "
            f"(from {r['from']}; from FY prices {r['R from FY prices']}); W1[.95,1]/mean {r['W1[.95,1]/mean']} (info); "
            f"health X16/FY16 {r['health X16/FY16']}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("root", type=Path)
    ap.add_argument("--prev", type=Path)
    ap.add_argument("--n", type=int, default=16)
    a = ap.parse_args()
    tags = ("X0", "X0r", f"X{a.n}", f"FY{a.n}")
    print("## Baseline provenance (G8-1, F7-R-4: refreshed once under the presolve-on default, DECISIONS 103, 120(4))")
    print("\n".join(provenance_line(t, a.root / t) for t in tags))
    print(f"\n## Q20 at ({a.n}, k of this file)")
    if a.n != 16:
        print("Q20: not judged (the judge reads X16 / FY16)")
    else:
        try:
            print(q20_line(a.case, a.root))
        except Exception as exc:                 # reported, never filled in
            print(f"Q20: not computable ({type(exc).__name__}: {exc})")
    print("\n## Degenerate zone split (DECISIONS 112(3)): where candidates of one tech cost the same in several zones and the links")
    print("between them are slack, the split of that tech's new MW over zones is not unique. Q2/Q3 read system totals by tech;")
    print("FY(n) fixes this X(n) split, so Q15, Q16, Q17r and Q20 can move with it.")
    cand = candidates(a.case)
    for t in (f"X{a.n}", "X0"):
        print("\n".join(zone_split(t, a.root / t, None if a.prev is None else a.prev / t, cand)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
