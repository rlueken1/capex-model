"""Performance probe for Gate 5b §8 (P29, prep; reported only — judged timings come from GitHub Actions).

  probe CASE --n 4 8 12 --solvers S2 [--repeats 3] --out DIR   one fresh child process per (n, solver, repeat);
                                                               writes DIR/<case>_X<n>_<solver>_r<k>.json
  table DIR                                                    markdown summary (median over repeats) on stdout
  machine                                                      machine record as JSON on stdout
  fit DIR [--solver S2]                                        P30: t = a*nnz^b per dimension (periods, zones/rep,
                                                               candidates/tr, nodal), flags b > 1.5 and build > solve
  probe ... --set tx.model=transport                           extra case switches (P30: nodal transport variant);
                                                               the record and file name carry a tag

Stages X(n) exactly as scripts/gate5_fullyear.py (F-0.5 variant, ts.mode clustered, ts.n_periods n) and times, in-process:
load (case read + validation), ts (the aggregation inside load_case, timed by wrapping capex.ts.apply), LP build, solve
(HiGHS run time), audit (health_report), write (output tables). Peak RSS = VmHWM read after each stage. The solve mirrors
capex.solver.HighsSolver (same options merge) so it can also read HiGHS iteration counts and presolve/crossover timings;
no src/capex code is changed. Solver matrix (gate-5b §8; S2 is the model default, DECISIONS 81(5)):
  S1 dual simplex presolve on | S2 presolve off (default) | S1p S1 + parallel on, threads 2 | S3 IPM + crossover |
  S4 IPM, crossover off (no basis: audit skipped, timing record only) | S5 PDLP (report only, audit skipped).
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))

SOLVERS = {
    "S1": {"presolve": "on"},
    "S2": {},
    "S1p": {"presolve": "on", "parallel": "on", "threads": 2},
    "S3": {"solver": "ipm", "run_crossover": "on", "presolve": "on"},
    "S4": {"solver": "ipm", "run_crossover": "off", "presolve": "on"},
    "S5": {"solver": "pdlp", "presolve": "on"},
}
BASIC = {"S1", "S2", "S1p", "S3"}         # runs that end with a basis: audit + certificates-ready outputs
STAGES = ("load", "ts", "build", "solve", "audit", "write")


def vm_hwm_mb() -> float:
    for line in Path("/proc/self/status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            return int(line.split()[1]) / 1024.0
    return float("nan")


def machine() -> dict:
    cpu = next((ln.split(":", 1)[1].strip() for ln in Path("/proc/cpuinfo").read_text().splitlines()
                if ln.startswith("model name")), "unknown")
    mem = next(ln.split()[1] for ln in Path("/proc/meminfo").read_text().splitlines() if ln.startswith("MemTotal"))
    import highspy
    return {"nproc": os.cpu_count(), "cpu": cpu, "mem_total_gb": round(int(mem) / 1024 ** 2, 2),
            "os": platform.platform(), "python": platform.python_version(), "highs": highspy.Highs().version(),
            "github_actions": bool(os.environ.get("GITHUB_ACTIONS"))}


def _timings_from_log(text: str) -> dict:
    """HiGHS logs 'Presolve ... ' and 'Crossover ...' lines with elapsed seconds; take what is there."""
    out = {}
    m = re.search(r"Presolve.*?(\d+\.\d+)s\s*$", text, re.M)
    if m:
        out["presolve_log_s"] = float(m.group(1))
    m = re.search(r"Crossover.*?(\d+\.\d+)s", text)
    if m:
        out["crossover_log_s"] = float(m.group(1))
    return out


def highs_solve(lp, options: dict, log_path: Path):
    """capex.solver.HighsSolver.solve with logging on and HiGHS info captured."""
    import highspy
    import numpy as np
    import scipy.sparse as sp
    from capex.solver import DEFAULT_HIGHS_OPTIONS, HIGHS_STATUS, Solution, SolveStatus
    opts = {**DEFAULT_HIGHS_OPTIONS, **options}
    inf = highspy.kHighsInf
    model = highspy.HighsLp()
    model.num_col_, model.num_row_ = lp.n_cols, lp.n_rows
    model.col_cost_ = lp.c
    model.col_lower_, model.col_upper_ = np.nan_to_num(lp.col_lo, neginf=-inf), np.nan_to_num(lp.col_hi, posinf=inf)
    model.row_lower_, model.row_upper_ = np.nan_to_num(lp.row_lo, neginf=-inf), np.nan_to_num(lp.row_hi, posinf=inf)
    csc = sp.csc_matrix(lp.a)
    model.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    model.a_matrix_.start_, model.a_matrix_.index_, model.a_matrix_.value_ = csc.indptr, csc.indices, csc.data
    h = highspy.Highs()
    for key, value in {"output_flag": True, "log_to_console": False, "log_file": str(log_path), **opts}.items():
        h.setOptionValue(key, value)
    h.passModel(model)
    t0 = time.perf_counter()
    h.run()
    wall = time.perf_counter() - t0
    info, sol = h.getInfo(), h.getSolution()
    status = HIGHS_STATUS.get(h.getModelStatus(), SolveStatus.OTHER)
    solution = Solution(
        x=np.array(sol.col_value), row_dual=np.array(sol.row_dual), col_dual=np.array(sol.col_dual),
        row_activity=np.array(sol.row_value), objective=float(info.objective_function_value), status=status,
        iterations=int(info.simplex_iteration_count + info.ipm_iteration_count),
        basis_valid=info.basis_validity == highspy.BasisValidity.kBasisValidityValid,
        crossover_ran=info.crossover_iteration_count > 0, solver_name="highs", solver_version=h.version(),
        options=dict(opts), solve_time_s=wall)
    rec = {"highs_run_time_s": h.getRunTime(), "simplex_iter": int(info.simplex_iteration_count),
           "ipm_iter": int(info.ipm_iteration_count), "crossover_iter": int(info.crossover_iteration_count),
           "pdlp_iter": int(getattr(info, "pdlp_iteration_count", 0)), "status": str(status),
           "objective": float(info.objective_function_value), "basis_valid": solution.basis_valid}
    h.clear()
    rec.update(_timings_from_log(log_path.read_text(errors="replace") if log_path.exists() else ""))
    return solution, rec


def _parse_set(items: list[str]) -> dict:
    out = {}
    for it in items or []:
        k, v = it.split("=", 1)
        out[k] = v
    return out


def _tag(extra: dict) -> str:
    return "".join(f"_{k.split('.')[-1]}-{v}" for k, v in sorted(extra.items()))


def child(case: str, n: int, solver: str, out_json: Path, extra: dict | None = None) -> None:
    import capex.data as cdata
    from capex.audit.report import health_report
    from capex.audit.solved import Solved
    from capex.config import Scaling
    from capex.model import build_lp
    from capex.run import write_outputs
    from gate5_fullyear import stage_variant

    t_ts = [0.0]
    real_apply = cdata.tsmod.apply

    def timed_apply(*a, **k):
        t0 = time.perf_counter()
        try:
            return real_apply(*a, **k)
        finally:
            t_ts[0] += time.perf_counter() - t0

    cdata.tsmod.apply = timed_apply
    extra = extra or {}
    rec: dict = {"case": case + _tag(extra), "n": n, "solver": solver, "options": SOLVERS[solver], "extra_switches": extra}
    t, rss = {}, {}
    with tempfile.TemporaryDirectory() as tmp:
        case_dir = stage_variant(case, f"X{n}", {"ts.mode": "clustered", "ts.n_periods": n, **extra}, Path(tmp))
        t0 = time.perf_counter()
        cs = cdata.load_case(case_dir)
        load_all = time.perf_counter() - t0
        t["ts"], t["load"] = t_ts[0], load_all - t_ts[0]
        rss["load"] = rss["ts"] = vm_hwm_mb()
        t0 = time.perf_counter()
        lp = build_lp(cs, Scaling() if cs.switches.get("scaling", True) else Scaling.off())
        t["build"] = time.perf_counter() - t0
        rss["build"] = vm_hwm_mb()
        rec.update(rows=int(lp.n_rows), cols=int(lp.n_cols), nnz=int(lp.a.nnz))
        sol, info = highs_solve(lp, SOLVERS[solver], Path(tmp) / "highs.log")
        t["solve"] = info["highs_run_time_s"]
        rss["solve"] = vm_hwm_mb()
        rec.update(info)
        if solver in BASIC and sol.optimal and sol.basis_valid:
            sv = Solved(cs, lp, sol)
            t0 = time.perf_counter()
            health = health_report(sv)
            t["audit"] = time.perf_counter() - t0
            rss["audit"] = vm_hwm_mb()
            t0 = time.perf_counter()
            write_outputs(Path(tmp) / "out", sv, health)
            t["write"] = time.perf_counter() - t0
            rss["write"] = vm_hwm_mb()
            cap = __import__("pandas").read_csv(Path(tmp) / "out" / "capacity.csv")
            rec["health"] = health.status
            rec["health_fail"] = sorted(health.checks.loc[health.checks["status"] == "fail", "check_id"].astype(str))
            rec["new_mw"] = _new_mw(cap)
    rec["t"], rec["rss_mb"] = t, rss
    out_json.write_text(json.dumps(rec, indent=1, default=str))


def _new_mw(cap) -> dict:
    """Built MW per candidate resource (capacity.csv as written by capex.run._capacity)."""
    g = cap[cap["new_mw"] > 1e-6].set_index("resource_id")["new_mw"]
    return {str(k): round(float(v), 1) for k, v in g.items()}


def probe(case: str, ns: list[int], solvers: list[str], repeats: int, out: Path, timeout: int,
          extra: dict | None = None) -> None:
    extra = extra or {}
    out.mkdir(parents=True, exist_ok=True)
    for n in ns:
        for s in solvers:
            for k in range(repeats):
                path = out / f"{case}{_tag(extra)}_X{n}_{s}_r{k}.json"
                if path.exists():
                    continue
                t0 = time.monotonic()
                try:
                    proc = subprocess.run([sys.executable, __file__, "_child", case, str(n), s, str(path), json.dumps(extra)],
                                          capture_output=True, text=True, timeout=timeout)
                    err = proc.returncode and (proc.stderr[-2000:] or f"exit code {proc.returncode}")
                except subprocess.TimeoutExpired:
                    err = f"timeout after {timeout}s"
                wall = time.monotonic() - t0
                if err:
                    path.write_text(json.dumps({"case": case + _tag(extra), "n": n, "solver": s, "error": err, "wall_s": wall}))
                    print(f"{case} X{n} {s} r{k}: ERROR {str(err)[-300:]}", flush=True)
                    break
                rec = json.loads(path.read_text())
                rec["wall_s"] = wall
                path.write_text(json.dumps(rec, indent=1))
                print(f"{case} X{n} {s} r{k}: solve {rec['t']['solve']:.2f}s wall {wall:.1f}s", flush=True)
                if wall > 300:
                    break                                        # gate-5b §8: 1 solve if > 5 min


def table(out: Path) -> str:
    groups: dict = {}
    for p in sorted(out.glob("*.json")):
        r = json.loads(p.read_text())
        groups.setdefault((r["case"], r["n"], r["solver"]), []).append(r)
    lines = ["| case | n | solver | rows | cols | nnz | k | load s | ts s | build s | solve s | audit s | write s | "
             "wall s | peak RSS MB | simplex it | ipm it | xover it | objective | status |",
             "|" + "---|" * 20]
    for (case, n, s), rs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], list(SOLVERS).index(kv[0][2]))):
        ok = [r for r in rs if "error" not in r]
        if not ok:
            lines.append(f"| {case} | {n} | {s} | | | | 0 | | | | | | | {rs[0]['wall_s']:.0f} | | | | | | {str(rs[0]['error'])[:60]} |")
            continue
        med = lambda st: statistics.median(r["t"].get(st, float("nan")) for r in ok)
        r0 = ok[0]
        cells = [case, n, s, r0["rows"], r0["cols"], r0["nnz"], len(ok)] + [
            f"{med(st):.2f}" if st in r0["t"] else "–" for st in STAGES] + [
            f"{statistics.median(r['wall_s'] for r in ok):.1f}", f"{max(max(r['rss_mb'].values()) for r in ok):.0f}",
            r0["simplex_iter"], r0["ipm_iter"], r0["crossover_iter"], f"{r0['objective']:.6e}", r0["status"]]
        lines.append("| " + " | ".join(str(c) for c in cells) + " |")
    return "\n".join(lines)


# P30 dimensions: label -> (members as (case, n)); the base point rts_gmlc_x X(12) anchors rep and tr.
DIMENSIONS = {
    "periods (rts_gmlc_x, n)": [("rts_gmlc_x", n) for n in (4, 8, 12, 16, 24, 32, 48)],
    "zones (rep, n=12)": [("rts_gmlc_x", 12)] + [(f"rts_gmlc_x_rep{m}", 12) for m in (2, 4, 7)],
    "candidates (tr, n=12)": [("rts_gmlc_x", 12)] + [(f"rts_gmlc_x_tr{m}", 12) for m in (2, 4, 8)],
    "nodal dcpf (n=4,8,12)": [("rts_gmlc_x_nodal", n) for n in (4, 8, 12)],
    "nodal transport (n=4,8,12)": [("rts_gmlc_x_nodal_model-transport", n) for n in (4, 8, 12)],
}


def fit(dirs: list[Path], solver: str) -> str:
    """Least squares on log t = log a + b log nnz per dimension (median solve over repeats); flags per gate-5b §8."""
    import numpy as np
    recs: dict = {}
    for d in dirs:
        for p in sorted(d.glob("*.json")):
            r = json.loads(p.read_text())
            if r.get("solver") == solver and "error" not in r:
                recs.setdefault((r["case"], r["n"]), []).append(r)
    lines = ["| dimension | points | nnz range | solve s range | b (solve) | b (wall) | flag b > 1.5 | build > solve |",
             "|---|---|---|---|---|---|---|---|"]
    for name, members in DIMENSIONS.items():
        pts = []
        for key in members:
            rs = recs.get(key)
            if rs:
                pts.append((rs[0]["nnz"], statistics.median(r["t"]["solve"] for r in rs),
                            statistics.median(r["wall_s"] for r in rs), statistics.median(r["t"]["build"] for r in rs)))
        if len(pts) < 2:
            lines.append(f"| {name} | {len(pts)} | | | | | not enough points | |")
            continue
        x = np.log([p[0] for p in pts])
        b_s = float(np.polyfit(x, np.log([p[1] for p in pts]), 1)[0])
        b_w = float(np.polyfit(x, np.log([p[2] for p in pts]), 1)[0])
        bs = [p for p in pts if p[3] > p[1]]
        lines.append(f"| {name} | {len(pts)} | {min(p[0] for p in pts):,}–{max(p[0] for p in pts):,} | "
                     f"{min(p[1] for p in pts):.1f}–{max(p[1] for p in pts):.1f} | {b_s:.2f} | {b_w:.2f} | "
                     f"{'**warn**' if b_s > 1.5 else 'no'} | {'**yes**' if bs else 'no'} |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "_child":
        child(argv[1], int(argv[2]), argv[3], Path(argv[4]), json.loads(argv[5]) if len(argv) > 5 else {})
        return 0
    ap = argparse.ArgumentParser(prog="perf_probe")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("probe")
    p.add_argument("case")
    p.add_argument("--n", type=int, nargs="+", required=True)
    p.add_argument("--solvers", nargs="+", default=["S2"], choices=list(SOLVERS))
    p.add_argument("--repeats", type=int, default=3)
    p.add_argument("--timeout", type=int, default=1800)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="extra case switch")
    t = sub.add_parser("table")
    t.add_argument("out", type=Path)
    sub.add_parser("machine")
    f = sub.add_parser("fit")
    f.add_argument("dirs", type=Path, nargs="+")
    f.add_argument("--solver", default="S2")
    a = ap.parse_args(argv)
    if a.cmd == "probe":
        probe(a.case, a.n, a.solvers, a.repeats, a.out, a.timeout, _parse_set(a.set))
    elif a.cmd == "fit":
        print(fit(a.dirs, a.solver))
    elif a.cmd == "table":
        print(table(a.out))
    else:
        print(json.dumps(machine(), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
