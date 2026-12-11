"""Helpers for .github/workflows/gate5b-expansion.yml and the Gate 5b light CI job (G5b-5; docs/gates/gate-5b.md sections 2, 7, 8).

  run CASE --label L --out DIR [--switch K=V ...] [--option K=V ...] [--fixed-fleet RUN_DIR] [--repeats N] [--slim]
        Stage a variant of cases/CASE with the extra switches and `solver.options`, solve it with `python -m capex run`
        in a fresh child process (median of N solves; one solve when the first takes more than 300 s, gate-5b.md section 8),
        write DIR/L/ (the first solve's outputs) and DIR/L.log (child output) and DIR/L.record.json: machine block, config, wall / solve / peak-RSS of
        every solve, rows/cols/nnz, iterations, stage times and RSS, health, valid flag and the build_cert_summary terms.
        --fixed-fleet RUN_DIR replaces every candidate by its built size from RUN_DIR/capacity.csv (FY(n)).
  machine --out FILE [--threads N]   the machine block (capex.perf.machine) as JSON, written before any solve.
  summary DIR   markdown table of every DIR/*.record.json for $GITHUB_STEP_SUMMARY; also writes DIR/records.json.

A solver option that is not in the F-0.6 allow-list makes the run fail with the loader's DataError (DECISIONS 84).
Only `python -m capex run` and `capex.perf` are used; nothing under src/capex/ is changed.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate5_fullyear import stage_variant  # noqa: E402

SLIM_KEEP = ("run.json", "build_cert_summary.csv", "build_cert.csv", "build_range.csv", "health.csv", "capacity.csv", "objective.csv")
LONG_SOLVE_S = 300.0                                  # above this the first solve is the only one (section 8)


def parse_pairs(items: list[str]) -> dict:
    """['ts.n_periods=12', 'presolve=off'] -> {'ts.n_periods': 12, 'presolve': 'off'}; values parsed as YAML scalars."""
    out = {}
    for item in items:
        key, sep, value = item.partition("=")
        if not sep:
            raise SystemExit(f"expected KEY=VALUE, got {item!r}")
        out[key] = yaml.safe_load(value)
    return out


def stage_case(case: str, label: str, switches: dict, options: dict, dest: Path, fixed_fleet: pd.DataFrame | None) -> Path:
    """cases/<case> as a variant dir with `switches` merged and `solver.options` merged over the case's own options."""
    case_dir = stage_variant(case, label, switches, dest, fixed_fleet=fixed_fleet)
    if options:
        cfg = yaml.safe_load((case_dir / "case.yaml").read_text())
        solver = cfg.get("solver") or {"name": "highs"}
        solver["options"] = {**(solver.get("options") or {}), **options}
        cfg["solver"] = solver
        (case_dir / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return case_dir


def run_child(case_dir: Path, run_dir: Path, log: Path) -> dict:
    """One fresh `python -m capex run` (stdout and stderr appended to `log`); wall seconds, peak RSS of that child alone
    (wait4 rusage), return code."""
    start = time.monotonic()
    with log.open("a") as sink:
        proc = subprocess.Popen([sys.executable, "-m", "capex", "run", str(case_dir), "--out", str(run_dir)], stdout=sink, stderr=sink)
        _, status, usage = os.wait4(proc.pid, 0)
    return {"wall_s": time.monotonic() - start, "peak_rss_mb": usage.ru_maxrss / 1024.0,
            "returncode": os.waitstatus_to_exitcode(status)}


def read_outputs(run_dir: Path) -> dict:
    """The `run.json` performance fields and the `build_cert_summary.csv` terms of one run folder ({} when absent)."""
    out: dict = {}
    run_file = run_dir / "run.json"
    if run_file.exists():
        run = json.loads(run_file.read_text())
        keys = ("run_id", "case_id", "formulation_version", "solver_version", "solver_options", "machine", "status", "valid",
                "rows", "cols", "nnz", "solve_time_s", "stage_s", "stage_rss_mb", "iterations", "crossover_ran",
                "z_total_usd_yr", "health", "git_commit", "dirty_diff_hash")
        out |= {k: run.get(k) for k in keys}
    cert_file = run_dir / "build_cert_summary.csv"
    if cert_file.exists():
        cert = pd.read_csv(cert_file)
        out["build_cert_summary"] = dict(zip(cert["term"], cert["value"]))
    return out


def measure(case: str, label: str, out: Path, switches: dict, options: dict, repeats: int, fixed_run: Path | None) -> dict:
    """Solve `repeats` times in fresh processes (first solve kept in out/label), return the record."""
    fixed = pd.read_csv(fixed_run / "capacity.csv") if fixed_run is not None else None
    solves: list[dict] = []
    for i in range(repeats):
        with tempfile.TemporaryDirectory() as tmp:
            case_dir = stage_case(case, label, switches, options, Path(tmp), fixed)
            run_dir = out / label if i == 0 else Path(tmp) / "repeat"
            solves.append(run_child(case_dir, run_dir, out / f"{label}.log")
                          | {"solve_s": read_outputs(run_dir).get("solve_time_s")})
        if i == 0 and (solves[0]["returncode"] != 0 or solves[0]["wall_s"] > LONG_SOLVE_S):
            break
    first = read_outputs(out / label)
    machine = first.get("machine") or {}
    return {"label": label, "case": case, "switches": switches, "options": options, "fixed_fleet": str(fixed_run) if fixed_run else None,
            "n_solves": len(solves), "solves": solves, "returncode": max(s["returncode"] for s in solves),
            "median_wall_s": statistics.median(s["wall_s"] for s in solves),
            "median_solve_s": statistics.median(s["solve_s"] for s in solves if s["solve_s"] is not None) if any(
                s["solve_s"] is not None for s in solves) else None,
            "peak_rss_mb": max(s["peak_rss_mb"] for s in solves), "machine": machine, **first}


def slim(run_dir: Path) -> None:
    """Drop the bulk outputs (dispatch, duals, zone_hourly, ...) of a timing run; keep what the records and the audit read."""
    for entry in run_dir.iterdir():
        if entry.name not in SLIM_KEEP:
            shutil.rmtree(entry) if entry.is_dir() else entry.unlink()


def cmd_machine(args: argparse.Namespace) -> int:
    from capex.perf import machine
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(machine(args.threads), indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    args.out.mkdir(parents=True, exist_ok=True)
    if (args.out / args.label).exists():
        shutil.rmtree(args.out / args.label)
    (args.out / f"{args.label}.log").unlink(missing_ok=True)
    record = measure(args.case, args.label, args.out, parse_pairs(args.switch), parse_pairs(args.option), args.repeats,
                     args.fixed_fleet)
    if args.slim and (args.out / args.label).exists():
        slim(args.out / args.label)
    (args.out / f"{args.label}.record.json").write_text(json.dumps(record, indent=2, default=str))
    print(json.dumps({k: record.get(k) for k in ("label", "median_wall_s", "median_solve_s", "peak_rss_mb", "returncode", "health",
                                                  "rows", "cols", "nnz")}))
    return record["returncode"]


def cell(value: object, fmt: str) -> str:
    return "n/a" if value is None else format(value, fmt)


def cmd_summary(args: argparse.Namespace) -> int:
    records = [json.loads(p.read_text()) for p in sorted(args.directory.glob("*.record.json"))]
    (args.directory / "records.json").write_text(json.dumps(records, indent=2))
    lines = ["| label | case | wall s (median) | solve s | peak RSS MB | rows | nnz | health | valid | solves | exit |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    lines += [f"| {r['label']} | {r['case']} | {r['median_wall_s']:.1f} | {cell(r['median_solve_s'], '.1f')} | {r['peak_rss_mb']:.0f} "
              f"| {cell(r.get('rows'), ',')} | {cell(r.get('nnz'), ',')} | {r.get('health', 'n/a')} | {r.get('valid', 'n/a')} "
              f"| {r['n_solves']} | {r['returncode']} |" for r in records]
    machines = {json.dumps(r["machine"], sort_keys=True) for r in records if r.get("machine")}
    lines += ["", *[f"machine: `{m}`" for m in sorted(machines)]]
    print("\n".join(lines))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gate5b_run")
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run")
    r.add_argument("case")
    r.add_argument("--label", required=True)
    r.add_argument("--out", type=Path, required=True)
    r.add_argument("--switch", action="append", default=[], metavar="KEY=VALUE")
    r.add_argument("--option", action="append", default=[], metavar="KEY=VALUE")
    r.add_argument("--fixed-fleet", type=Path, metavar="RUN_DIR")
    r.add_argument("--repeats", type=int, default=1)
    r.add_argument("--slim", action="store_true", help="keep only the small outputs of the run folder (timing runs)")
    r.set_defaults(func=cmd_run)
    m = sub.add_parser("machine")
    m.add_argument("--out", type=Path, required=True)
    m.add_argument("--threads", type=int, default=1)
    m.set_defaults(func=cmd_machine)
    s = sub.add_parser("summary")
    s.add_argument("directory", type=Path)
    s.set_defaults(func=cmd_summary)
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
