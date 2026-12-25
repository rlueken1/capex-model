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
        objective.csv, pv_cost_by_year.csv, health.csv, fixed_builds.csv and DIR/L.record.json.
        --by-year solves the same evaluation as one LP per model year (the model's window LP on that year with every vintage
        fixed; exact because the years share no row once every build is fixed, gate-8.md F8-0-2); var and use per year come
        from those LPs, inv and fom of the fixed builds from XN_RUN_DIR/pv_cost_by_year.csv.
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


def _solve_eval(ecase):
    """Solve one evaluation LP and audit it; (Solved, health report, stage seconds)."""
    from capex import perf
    from capex import run as crun
    from capex.multiyear.audit import evaluation_report
    stages = perf.Stages()
    sv = crun.solve_case(ecase, stages=stages)
    with stages.stage("audit"):
        health = evaluation_report(sv)
    return sv, health, stages


def _lp_record(sv, health, stages) -> dict:
    sol, checks = sv.sol, health.checks
    return {"status": str(sol.status), "solver_options": sol.options, "solver_version": sol.solver_version,
            "rows": int(sv.lp.a.shape[0]), "cols": int(sv.lp.a.shape[1]), "nnz": int(sv.lp.a.nnz),
            "solve_time_s": sol.solve_time_s, "ipm_iterations": sol.ipm_iterations, "simplex_iterations": sol.simplex_iterations,
            "crossover_iterations": sol.crossover_iterations, "basis_valid": sol.basis_valid, "stage_s": dict(stages.seconds),
            "health_fail": checks.loc[checks["status"] == "fail", "check_id"].tolist(),
            "health_warn": checks.loc[checks["status"] == "warn", "check_id"].tolist()}


def _check_fixed(sv, xhat, my_case, my_lp) -> None:
    """The columns are fixed: the solution must return them (vintage axis of the LP may be a subset of the case's)."""
    from capex.multiyear.lp import BUILD_BLOCKS
    for name in BUILD_BLOCKS:
        pos = [my_case.vintages.index(v) for v in my_lp.vintages]
        got, want = sv.var(name), xhat[name][:, pos]
        keep = my_lp.builds[name].candidate[:, None] & my_lp.builds[name].present
        err = float(np.abs(np.where(keep, got - want, 0.0)).max(initial=0.0))
        if err > 1e-6:
            raise SystemExit(f"evaluation LP moved a fixed {name} column by {err} MW")


def cmd_eval(a: argparse.Namespace) -> int:
    from capex.data import load_case
    from capex.multiyear.foresight import Window, evaluation_case, window_case

    out = a.out / a.label
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.monotonic()
    switches, options = gate5b_run.parse_pairs(a.switch), gate5b_run.parse_pairs(a.option)
    with tempfile.TemporaryDirectory() as tmp:
        case_dir = stage_case(a.case, a.label, switches, options, Path(tmp), None)
        case = load_case(case_dir)
    my = case.my
    xhat = xhat_from(a.builds / "builds.csv", my)
    pd.read_csv(a.builds / "builds.csv")[["resource_id", "vintage", "column", "tech", "x"]].to_csv(out / "fixed_builds.csv", index=False)
    record = {"label": a.label, "case": a.case, "kind": "eval_by_year" if a.by_year else "eval", "builds_from": str(a.builds),
              "switches": switches, "options": options}
    if not a.by_year:
        sv, health, stages = _solve_eval(evaluation_case(case, xhat))
        _check_fixed(sv, xhat, my, sv.case.my)
        for name in ("objective", "pv_cost_by_year", "health"):
            health.audit.tables[name].to_csv(out / f"{name}.csv", index=False)
        record |= _lp_record(sv, health, stages)
    else:
        # Years are separable once every build is fixed (no inter-year row but cap_acc; gate-8.md F8-0-2): year y alone is the
        # model's own window LP on (y,) with every vintage fixed (cost 0 in the LP). var and use of year y come from that LP; the
        # inv and fom rows of the fixed builds are those of the X(n) run (same case, same builds, same coefficients).
        years, pv, health_rows, lps = my.cfg.years, [], [], []
        for k, y in enumerate(years):
            sv, health, stages = _solve_eval(window_case(case, Window(k + 1, k, k, (y,), k == len(years) - 1), xhat))
            _check_fixed(sv, xhat, my, sv.case.my)
            t = health.audit.tables["pv_cost_by_year"]
            pv.append(t[(t["year"] == y) & t["component"].isin(["var", "use"])])
            health_rows.append(health.checks.assign(year_lp=y))
            lps.append({"year": y} | _lp_record(sv, health, stages))
            print(json.dumps({k2: lps[-1][k2] for k2 in ("year", "status", "rows", "cols", "nnz", "solve_time_s", "health_fail")}), flush=True)
            del sv, health
        src = pd.read_csv(a.builds / "pv_cost_by_year.csv")
        pv.append(src[src["component"].isin(["inv", "fom"]) & src["year"].notna()])
        pd.concat(pv, ignore_index=True).sort_values(["year", "component"]).to_csv(out / "pv_cost_by_year.csv", index=False)
        pd.concat(health_rows, ignore_index=True).to_csv(out / "health.csv", index=False)
        record |= {"lps": lps, "status": "Optimal" if all(r["status"] == "Optimal" for r in lps) else "not all optimal",
                   "rows": max(r["rows"] for r in lps), "cols": max(r["cols"] for r in lps), "nnz": max(r["nnz"] for r in lps),
                   "solve_time_s": sum(r["solve_time_s"] for r in lps), "solver_options": lps[0]["solver_options"],
                   "health_fail": sorted({c for r in lps for c in r["health_fail"]}),
                   "health_warn": sorted({c for r in lps for c in r["health_warn"]})}
    record |= {"wall_s": time.monotonic() - t0, "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0}
    (a.out / f"{a.label}.record.json").write_text(json.dumps(record, indent=2, default=str))
    print(json.dumps({k: record[k] for k in ("label", "kind", "status", "rows", "cols", "nnz", "solve_time_s", "wall_s", "peak_rss_mb",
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
    e.add_argument("--by-year", action="store_true", help="one LP per model year (exact: years are separable once builds are fixed)")
    s = sub.add_parser("slim")
    s.add_argument("run_dir", type=Path)
    s.add_argument("--max-mb", type=float, default=40.0)
    a = ap.parse_args(argv)
    return cmd_eval(a) if a.cmd == "eval" else cmd_slim(a)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
