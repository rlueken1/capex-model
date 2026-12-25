"""G8-8 part B runner (gate-8.md section 5 C8-2, section 4 `my.eoh`; benchmarks row G8 (c)).

  run CASE --label L --out DIR [--switch K=V ...] [--option K=V ...]
        as scripts/gate5b_run.py run. When an F-0.9 switch (`my.ts`, `my.eoh`, `my.foresight*`, `my.regret`) is overridden the
        `--switch KEY=null` removes a switch of the case (X0^my: the clustering switches, which need `ts.mode = clustered`).
        staged copy gets `formulation_version: F-0.9` (an F-0.9 case with `shared` / `truncate` has the F-0.8 LP, formulation
        7.0.5, 7.0.12 item 8). No other change to the case.
  eval CASE --label L --out DIR --builds XN_RUN_DIR [--switch K=V ...] [--option K=V ...]
        Q16 on the X0^my basis: the staged case (pass the X0^my switches) with EVERY build column fixed at the builds of
        XN_RUN_DIR/builds.csv and its case cost kept: `capex.multiyear.foresight.evaluation_case`, the model's own evaluation
        LP (formulation 7.0.11 item 4 ii), solved by `capex.run.solve_case`, audited by `evaluation_report`. Writes DIR/L/
        objective.csv, pv_cost_by_year.csv, health.csv, use_by_year.csv, fixed_builds.csv and DIR/L.record.json.
  slim RUN_DIR [--max-mb M]     drop every file above M MiB (default 40) from a run folder (after the digest is written).

Only `capex` public functions are called; nothing under src/capex/ is changed.
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gate5b_run  # noqa: E402

F09_KEYS = ("my.ts", "my.eoh", "my.foresight", "my.foresight_window", "my.regret")
_stage = gate5b_run.stage_case


def stage_case(case, label, switches, options, dest, fixed_fleet):
    case_dir = _stage(case, label, switches, options, dest, fixed_fleet)
    path = case_dir / "case.yaml"
    cfg = yaml.safe_load(path.read_text())
    cfg["switches"] = {k: v for k, v in cfg["switches"].items() if v is not None}      # KEY=null removes a case switch
    if any(k in switches for k in F09_KEYS):
        cfg["formulation_version"] = "F-0.9"
    path.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return case_dir


def xhat_from(builds_csv: Path, my) -> dict[str, np.ndarray]:
    """The (resources, vintages) build arrays of a run's builds.csv on the axes of `my`; every candidate cell must be found."""
    from capex.multiyear.lp import BUILD_BLOCKS
    table = pd.read_csv(builds_csv)
    out = {}
    for name in BUILD_BLOCKS:
        b = my.builds[name]
        rows = table[table["column"] == name].set_index(["resource_id", "vintage"])["x"]
        if rows.index.has_duplicates:
            raise SystemExit(f"builds.csv has duplicate keys for column {name}")
        values = np.zeros(b.xmax.shape)
        for i, rid in enumerate(b.ids):
            if not b.candidate[i]:
                continue
            for j, v in enumerate(my.vintages):
                key = (rid, v)
                if key in rows.index:
                    values[i, j] = float(rows.loc[key])
                elif b.xmax[i, j] > 0:
                    raise SystemExit(f"builds.csv has no row for {name}[{rid},{v}] (x_max {b.xmax[i, j]})")
        if (values > b.xmax * (1 + 1e-9) + 1e-9).any():
            raise SystemExit(f"a fixed {name} build exceeds the case X^max")
        used = sum(1 for (rid, v) in rows.index if rid in set(b.ids))
        if used != len(rows):
            raise SystemExit(f"builds.csv has {len(rows) - used} {name} rows with unknown resources")
        out[name] = values
    return out


def cmd_eval(a: argparse.Namespace) -> int:
    from capex import run as crun
    from capex.data import load_case
    from capex.multiyear.audit import evaluation_report
    from capex.multiyear.foresight import evaluation_case
    from capex.multiyear.lp import BUILD_BLOCKS
    from capex import perf

    out = a.out / a.label
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        case_dir = stage_case(a.case, a.label, gate5b_run.parse_pairs(a.switch), gate5b_run.parse_pairs(a.option), Path(tmp), None)
        case = load_case(case_dir)
    my = case.my
    xhat = xhat_from(a.builds / "builds.csv", my)
    ecase = evaluation_case(case, xhat)
    stages = perf.Stages()
    sv = crun.solve_case(ecase, stages=stages)
    for name in BUILD_BLOCKS:                       # the columns are fixed: the solution must return them
        got, want = sv.var(name), xhat[name]
        cand = np.broadcast_to(my.builds[name].candidate[:, None], want.shape)
        err = float(np.abs(np.where(cand, got - want, 0.0)).max(initial=0.0))
        if err > 1e-6:
            raise SystemExit(f"evaluation LP moved a fixed {name} column by {err} MW")
    with stages.stage("audit"):
        health = evaluation_report(sv)
    for name in ("objective", "pv_cost_by_year", "health"):
        health.audit.tables[name].to_csv(out / f"{name}.csv", index=False)
    fixed = pd.read_csv(a.builds / "builds.csv")[["resource_id", "vintage", "column", "tech", "x"]]
    fixed.to_csv(out / "fixed_builds.csv", index=False)
    sol = sv.sol
    checks = health.checks
    record = {
        "label": a.label, "case": a.case, "kind": "eval", "builds_from": str(a.builds), "switches": gate5b_run.parse_pairs(a.switch),
        "options": gate5b_run.parse_pairs(a.option), "status": str(sol.status), "solver_options": sol.options,
        "solver_version": sol.solver_version, "rows": int(sv.lp.a.shape[0]) if hasattr(sv.lp, "a") else None,
        "cols": int(sv.lp.a.shape[1]) if hasattr(sv.lp, "a") else None, "nnz": int(sv.lp.a.nnz) if hasattr(sv.lp, "a") else None,
        "solve_time_s": sol.solve_time_s, "ipm_iterations": sol.ipm_iterations, "simplex_iterations": sol.simplex_iterations,
        "crossover_iterations": sol.crossover_iterations, "basis_valid": sol.basis_valid, "objective_scaled": sol.objective,
        "stage_s": dict(stages.seconds), "wall_s": time.monotonic() - t0,
        "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0,
        "health_fail": checks.loc[checks["status"] == "fail", "check"].tolist() if "status" in checks else None,
        "health_warn": checks.loc[checks["status"] == "warn", "check"].tolist() if "status" in checks else None,
    }
    (a.out / f"{a.label}.record.json").write_text(json.dumps(record, indent=2, default=str))
    print(json.dumps({k: record[k] for k in ("label", "status", "rows", "cols", "nnz", "solve_time_s", "wall_s", "peak_rss_mb",
                                               "health_fail", "health_warn")}, default=str))
    return 0


def cmd_slim(a: argparse.Namespace) -> int:
    for f in sorted(a.run_dir.rglob("*")):
        if f.is_file() and not f.is_symlink() and f.stat().st_size > a.max_mb * 2**20:
            print(f"drop {f} ({f.stat().st_size / 2**20:.0f} MiB)")
            f.unlink()
    return 0


def main(argv: list[str]) -> int:
    if argv and argv[0] == "run":
        gate5b_run.stage_case = stage_case
        return gate5b_run.main(argv)
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("eval")
    e.add_argument("case")
    e.add_argument("--label", required=True)
    e.add_argument("--out", type=Path, required=True)
    e.add_argument("--builds", type=Path, required=True)
    e.add_argument("--switch", action="append", default=[])
    e.add_argument("--option", action="append", default=[])
    s = sub.add_parser("slim")
    s.add_argument("run_dir", type=Path)
    s.add_argument("--max-mb", type=float, default=40.0)
    a = ap.parse_args(argv)
    return cmd_eval(a) if a.cmd == "eval" else cmd_slim(a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
