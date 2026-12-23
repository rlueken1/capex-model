#!/usr/bin/env python3
"""G6-7b: collect a GenX cross-check run into reports/genx-data/n<N>/ (the session workspace cannot read Actions artifacts).

Usage:  python scripts/genx_crosscheck/summarize.py GENX_CASE_DIR OURS_OUT_DIR REPORT_DIR --run-id ID --sha SHA

Copies GenX's small result CSVs (results/*.csv; N x 72 h, so a few hundred kB), the generated GenX inputs (system/, resources/,
settings/genx_settings.yml, highs_settings.yml, crosscheck_manifest.json, run_info.txt) and our side's run of the same case and N
(objective, capacity, periods, health, unserved, run.json, periods_meta.json). Writes summary.md: GenX status / objective /
capacities next to ours, as listed numbers only. Judging against gate-6.md section 4 tolerances is G6-8 (verifier), not here.
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

import pandas as pd

OURS = ["objective.csv", "capacity.csv", "periods.csv", "health.csv", "unserved.csv", "run.json", "periods_meta.json"]
# hourly tables of ours are not kept: G6-8 re-solves our side locally in ~2 s (python -m capex run cases/genx_3zone --out ...)


def results_dir(case: Path) -> Path | None:
    c = sorted((d for d in case.glob("results*") if d.is_dir()), key=lambda d: d.stat().st_mtime)
    return c[-1] if c else None


def table(path: Path, n: int = 40) -> str:
    try:
        return "```\n" + pd.read_csv(path).head(n).to_string(index=False) + "\n```"
    except Exception as e:  # noqa: BLE001 -- report, never fail the summary
        return f"(could not read {path.name}: {e})"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("genx_case")
    ap.add_argument("ours")
    ap.add_argument("report")
    ap.add_argument("--run-id", default="local")
    ap.add_argument("--sha", default="")
    a = ap.parse_args(argv)
    case, ours, rep = Path(a.genx_case), Path(a.ours), Path(a.report)
    for sub in ("genx_results", "genx_inputs", "ours"):   # only what this script writes: comparison.csv (G6-8) must survive a re-run
        if (rep / sub).exists():
            shutil.rmtree(rep / sub)
    (rep / "genx_results").mkdir(parents=True)
    (rep / "genx_inputs").mkdir()
    (rep / "ours").mkdir()
    res = results_dir(case)
    if res is not None:
        for f in sorted(res.glob("*.csv")):
            shutil.copy2(f, rep / "genx_results" / f.name)
    for sub in ("system", "resources"):
        if (case / sub).exists():
            shutil.copytree(case / sub, rep / "genx_inputs" / sub)
    for f in ("settings/genx_settings.yml", "settings/highs_settings.yml", "crosscheck_manifest.json", "run_info.txt"):
        if (case / f).exists():
            shutil.copy2(case / f, rep / "genx_inputs" / Path(f).name)
    for f in OURS:
        if (ours / f).exists():
            shutil.copy2(ours / f, rep / "ours" / f)

    lines = [f"# GenX cross-check run (G6-7b) -- Actions run {a.run_id}, commit {a.sha}", "",
             "Matched options per docs/gates/gate-6.md section 4 and cases/genx_3zone/genx_matched_options.csv; GenX reads OUR",
             "periods and weights (genx_inputs/crosscheck_manifest.json). Numbers listed only; judged in G6-8.", ""]
    info = case / "run_info.txt"
    lines += ["## GenX run info", "```", info.read_text().strip() if info.exists() else "run_info.txt missing (GenX run failed?)", "```", ""]
    if res is None:
        lines += ["**No GenX results folder** -- see the workflow log."]
    else:
        lines += [f"## GenX results ({res.name}/)", ""]
        for f in ("status.csv", "costs.csv", "capacity.csv", "nse.csv"):
            if (res / f).exists():
                lines += [f"### {f}", table(res / f), ""]
        lines += ["Files: " + ", ".join(sorted(p.name for p in res.glob('*.csv'))), ""]
    lines += ["## Ours (same case, same N)", ""]
    for f in ("objective.csv", "capacity.csv"):
        if (ours / f).exists():
            lines += [f"### {f}", table(ours / f), ""]
    (rep / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
