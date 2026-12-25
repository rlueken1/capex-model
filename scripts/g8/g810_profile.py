"""G8-10 F7-R-1 root-cause profile (gate-8.md section 7). Timing record only, never judged: the LP of CASE_DIR is built by
`capex` (same scaling switch and solver options as `capex run`) and solved once by HiGHS with the solver log kept, which
`capex run` discards. `parse` reads the phase times out of that log.

  python scripts/g8/g810_profile.py solve CASE_DIR OUT_DIR [--option K=V ...]   writes OUT_DIR/highs.log, profile.json
  python scripts/g8/g810_profile.py parse LOG                                   prints the parsed phases as JSON
Only the F-0.6 solver-option keys are accepted (the loader checks the case's own; --option keys are checked here)."""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import yaml

IPM_ROW = re.compile(r"^\s+(\d+)\*?\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+([\d.]+)s?$", re.M)
IPX_RUNTIME = re.compile(r"^\s+Runtime:\s+([\d.]+)s$", re.M)
PRESOLVED = re.compile(r"^(\d+) rows, (\d+) cols, (\d+) nonzeros\s+(\d+)s$", re.M)
KEYED = re.compile(r"^\s+(Number of [\w ]+):\s+(\S+)$", re.M)
QUARTERS = 4


def parse(log: str) -> dict:
    """Phase times of one HiGHS log [s]. `ipm_s` is the time stamp of the last interior-point iteration row, `ipx_s` the IPX
    runtime line (interior point + IPX crossover pushes), so `crossover_s = ipx_s - ipm_s`; the simplex clean-up after
    crossover is `solve_s - ipx_s - presolve_s` and is filled in by `solve` (the log has no total). Absent phases are None.
    `ipm_s_per_iteration_by_quarter` splits the interior-point iterations into four equal runs (early to late). IPX prints no
    factorisation or KKT-solver counters at any HiGHS log level, so fill and inner iterations cannot be read here."""
    head, has_cross, _ = log.partition("Running crossover")
    ipm = IPM_ROW.findall(head)
    runtime = IPX_RUNTIME.search(log)
    passes = PRESOLVED.findall(log.partition("Presolve reductions:")[0])
    stamps = [float(r[6]) for r in ipm]
    cuts = [round(i * (len(stamps) - 1) / QUARTERS) for i in range(QUARTERS + 1)] if len(stamps) > QUARTERS else []
    return {
        "ipm_iterations": int(ipm[-1][0]) if ipm else None,
        "ipm_s": float(ipm[-1][6]) if ipm else None,
        "ipm_s_per_iteration": round(float(ipm[-1][6]) / max(int(ipm[-1][0]), 1), 3) if ipm else None,
        "ipx_s": float(runtime[1]) if runtime else None,
        "crossover_s": round(float(runtime[1]) - float(ipm[-1][6]), 3) if has_cross and runtime and ipm else None,
        "ipm_s_per_iteration_by_quarter": [round((stamps[b] - stamps[a]) / (b - a), 3) for a, b in zip(cuts, cuts[1:])],
        "presolve_s": float(passes[-1][3]) if passes else None,
        "presolved": dict(zip(("rows", "cols", "nnz"), map(int, passes[-1][:3]))) if passes else None,
        "ipx_numbers": {k.strip(): v for k, v in KEYED.findall(log)},
    }


def solve(case_dir: Path, out: Path, options: dict) -> dict:
    import highspy

    from capex.config import Scaling
    from capex.data import F06_SOLVER_OPTIONS, load_case
    from capex.model import build_lp
    from capex.solver import DEFAULT_HIGHS_OPTIONS, _highs_lp, normalize_options
    unknown = sorted(set(options) - set(F06_SOLVER_OPTIONS))
    if unknown:
        raise SystemExit(f"solver option {unknown[0]!r} is not an F-0.6 key")
    case = load_case(case_dir)
    lp = build_lp(case, Scaling() if case.switches.get("scaling", True) else Scaling.off())
    merged = normalize_options({**DEFAULT_HIGHS_OPTIONS, **(case.solver_config.get("options") or {}), **options})
    out.mkdir(parents=True, exist_ok=True)
    log_path = out / "highs.log"
    log_path.unlink(missing_ok=True)
    h = highspy.Highs()
    for key, value in {"output_flag": True, "log_to_console": False, "log_file": str(log_path), **merged}.items():
        if h.setOptionValue(key, value) == highspy.HighsStatus.kError:
            raise SystemExit(f"HiGHS rejected option {key}={value!r}")
    h.passModel(_highs_lp(lp))
    start = time.perf_counter()
    h.run()
    solve_s = time.perf_counter() - start
    h.setOptionValue("log_file", "")
    info = h.getInfo()
    rec = {"case": case.case_id, "options": merged, "rows": lp.n_rows, "cols": lp.n_cols, "nnz": int(lp.a.nnz),
           "status": h.modelStatusToString(h.getModelStatus()), "solve_s": round(solve_s, 2),
           "objective": float(info.objective_function_value), "simplex_iterations": int(info.simplex_iteration_count),
           "ipm_iterations_info": int(info.ipm_iteration_count), "crossover_iterations": int(info.crossover_iteration_count),
           **parse(log_path.read_text())}
    if rec["ipx_s"] is not None:
        rec["cleanup_simplex_s"] = round(solve_s - rec["ipx_s"] - (rec["presolve_s"] or 0.0), 2)
        rec["crossover_share"] = round((rec["crossover_s"] or 0.0) / solve_s, 4)
        rec["ipm_share"] = round(rec["ipm_s"] / solve_s, 4)
    (out / "profile.json").write_text(json.dumps(rec, indent=1))
    return rec


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="g810_profile")
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("solve")
    s.add_argument("case_dir", type=Path)
    s.add_argument("out", type=Path)
    s.add_argument("--option", action="append", default=[])
    p = sub.add_parser("parse")
    p.add_argument("log", type=Path)
    args = ap.parse_args(argv)
    if args.command == "parse":
        print(json.dumps(parse(args.log.read_text()), indent=1))
        return 0
    options = {k: yaml.safe_load(v) for k, _, v in (item.partition("=") for item in args.option)}
    print("PROFILE", json.dumps(solve(args.case_dir, args.out, options)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
