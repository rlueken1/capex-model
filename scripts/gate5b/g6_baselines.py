"""G6-9b (C6-9, gate-6.md §5; benchmarks §8 forward note A): X-family scoreboard baselines at the frozen (N, k) = (16, 4).
For each case root (assemble_roots layout: ROOT/<case>/<tag>) score X<N> against X0 with `capex.scoreboard.run(..., gate="6")`
(every row `status=baseline`, `ref_source_id` = X0 run_id). A case without X0 (`_lcstor`, C6-1 time-out) is scored without a
reference (`ref_*` empty, reported in the summary). Rows are never overwritten: `history.csv` gets a run's rows only if its
run_id is not there yet. Read-only on run folders; runs inside Actions (gate5b-summary.yml), where the artifacts are reachable.
G8-1 (F7-R-4): `--gate 8 --label TEXT` writes the refreshed rows as gate 8 and puts TEXT in the summary title, so the refresh
is labelled (gate-8.md section 8); the gate 6 rows stay in `history.csv`.
Usage: python -I scripts/gate5b/g6_baselines.py ROOTS_DIR DEST_DIR --n 16 [--gate 6] [--label TEXT] CASE [CASE ...]"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))

from capex import scoreboard  # noqa: E402


def score_case(root: Path, dest: Path, case: str, n: int, gate: str) -> str:
    xn, x0 = root / case / f"X{n}", root / case / "X0"
    if not (xn / "run.json").exists():
        return f"| {case} | X{n} missing | | | | |"
    ref = x0 if (x0 / "zone_hourly.csv").exists() else None
    tmp = dest / "_tmp" / case
    res = scoreboard.run(xn, tmp, ref, REPO / "cases" / case, gate=gate)
    table: pd.DataFrame = res["rows"]
    run_id = str(table["run_id"].iloc[0])
    out = dest / run_id
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / "scoreboard.csv", index=False)
    hist = dest / "history.csv"
    old = pd.read_csv(hist, usecols=["run_id"]) if hist.exists() else pd.DataFrame({"run_id": []})
    appended = run_id not in set(old["run_id"].astype(str))
    if appended:
        table.to_csv(hist, mode="a", header=not hist.exists(), index=False)
    w1 = table.loc[(table["metric_id"] == "M1.4") & (table["location"] == "system"), "value"]
    w1s = f"{float(w1.iloc[0]):.4g}" if len(w1) else "n/a"
    statuses = ",".join(sorted(table["status"].astype(str).unique()))
    refid = "" if ref is None else str(table["ref_source_id"].iloc[0])
    return (f"| {case} | {run_id} | {len(table)} | {statuses} | {refid or 'none (no X0)'} | {w1s} |"
            + ("" if appended else " (already in history; not re-appended)"))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("roots", type=Path)
    p.add_argument("dest", type=Path)
    p.add_argument("--n", type=int, default=16)
    p.add_argument("--gate", default="6")
    p.add_argument("--label", default="")
    p.add_argument("cases", nargs="+")
    a = p.parse_args(argv)
    a.dest.mkdir(parents=True, exist_ok=True)
    title = f"# X-family scoreboard baselines, gate {a.gate}, X({a.n}) vs X0 (shoulder k from the roots)"
    lines = [title + (f" — {a.label}" if a.label else ""), "",
             "| case | run_id | rows | status | ref_source_id (X0) | M1.4 system (trimmed W1/mean vs X0) |", "|---|---|---|---|---|---|"]
    rc = 0
    for case in a.cases:
        try:
            lines.append(score_case(a.roots, a.dest, case, a.n, a.gate))
        except Exception as exc:  # report, keep going
            rc = 1
            lines.append(f"| {case} | ERROR {type(exc).__name__}: {exc} | | | | |")
    import shutil
    shutil.rmtree(a.dest / "_tmp", ignore_errors=True)
    print("\n".join(lines))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
