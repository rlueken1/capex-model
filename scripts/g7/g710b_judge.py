"""G7-10b judge (gate-7.md section 4 C7-2 and section 5 D7-6). Thresholds are the spec numbers. Missing or failed runs are
reported as such, never filled in. `size` is the only command that imports `capex` (build of the LP, no solve), so that
rows / cols / nnz exist for a run that times out.

  python scripts/g7/g710b_judge.py size CASE_DIR OUT.json
  python scripts/g7/g710b_judge.py judge ROOT [--prior-rss DIR] [--prior-run RUN_ID ...]
ROOT is the merged artifacts of .github/workflows/gate7-g710b.yml: <job>/size.json, <job>/<job>.record.json,
<job>/<job>/health.csv, <job>/rss.txt (sampled VmHWM, covers killed runs). Exit code 0 always (verdicts are in the text)."""
from __future__ import annotations

import argparse
import json
import os
import re
import resource
import subprocess
import time
from pathlib import Path

import numpy as np
import pandas as pd

YEARS = (1, 2, 4, 6)
HEALTH_YEARS = (1, 2)
B_MIN, B_MAX = 0.95, 1.10
SOLVE_MAX_S, SOLVE_YEARS = 30 * 60, 4
RSS_MAX_GIB, RSS_WARN_GIB = 5.0, 4.0
VMHWM = re.compile(r"VmHWM:\s+(\d+) kB")
TIME_V = re.compile(r"Maximum resident set size \(kbytes\): (\d+)")


def size(case_dir: Path, out: Path) -> dict:
    from capex.data import load_case
    from capex.model import Scaling, build_lp
    start = time.monotonic()
    lp = build_lp(load_case(case_dir), Scaling())
    rec = {"rows": lp.n_rows, "cols": lp.n_cols, "nnz": int(lp.a.nnz), "load_build_s": round(time.monotonic() - start, 1),
           "build_peak_rss_gib": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**2, 2)}
    out.write_text(json.dumps(rec))
    return rec


def read_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def table(rows: list[dict]) -> str:
    if not rows:
        return "(no rows)"
    cols = list(dict.fromkeys(k for r in rows for k in r))
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    lines += ["| " + " | ".join(str(r.get(c, "-")) for c in cols) + " |" for r in rows]
    return "\n".join(lines)


def peak_gib(job: Path, record: dict) -> float | None:
    """Largest of the child rusage of the record and the sampled VmHWM."""
    samples = VMHWM.findall((job / "rss.txt").read_text()) if (job / "rss.txt").exists() else []
    values = [int(v) / 1024**2 for v in samples]
    if record.get("peak_rss_mb"):
        values.append(record["peak_rss_mb"] / 1024)
    return max(values) if values else None


def health_text(job: Path) -> str:
    """The check_ids of the health rows that are not `pass`."""
    path = job / job.name / "health.csv"
    if not path.exists():
        return "-"
    rows = pd.read_csv(path)
    bad = rows[rows["status"] != "pass"]
    return ", ".join(f"{c}={s}" for c, s in zip(bad["check_id"], bad["status"])) or "all pass"


def job_row(job: Path) -> dict:
    """One solve job `y<N>_<variant>`."""
    n, variant = job.name.split("_", 1)
    rec, sz = read_json(job / f"{job.name}.record.json"), read_json(job / "size.json")
    done = rec.get("status") == "Optimal"
    stage = rec.get("stage_s") or {}
    gib = peak_gib(job, rec)
    return {"job": job.name, "N_y": int(n[1:]), "variant": variant, "rows": sz.get("rows"), "cols": sz.get("cols"),
            "nnz": sz.get("nnz"), "build s": stage.get("build", sz.get("load_build_s")),
            "solve s": rec.get("median_solve_s") if done else None, "wall s": rec.get("median_wall_s"),
            "peak GiB": None if gib is None else round(gib, 2), "finished": done, "health": rec.get("health"),
            "non-pass checks": health_text(job), "Z": rec.get("z_total_usd_yr"), "iterations": rec.get("iterations")}


def fit_b(nnz: dict[int, int], years: tuple[int, ...]) -> float | None:
    """Least-squares slope of log nnz on log N_y; None unless every year of the set has a size."""
    if not all(nnz.get(n) for n in years):
        return None
    return float(np.polyfit(np.log(years), np.log([nnz[n] for n in years]), 1)[0])


def verdict(ok: bool | None) -> str:
    return "NOT JUDGED (missing run)" if ok is None else ("PASS" if ok else "FAIL")


def c72(rows: list[dict]) -> list[str]:
    ipm = {r["N_y"]: r for r in rows if r["variant"] == "ipm"}
    out = []
    for n in HEALTH_YEARS:
        r = ipm.get(n)
        ok = None if r is None or not r["finished"] else r["health"] in ("pass", "warn") and "=fail" not in r["non-pass checks"]
        out.append(f"C7-2 health N_y={n}: {verdict(ok)} ({'-' if r is None else r['non-pass checks']})")
    nnz = {r["N_y"]: r["nnz"] for r in rows if r["nnz"]}
    b, b_multi = fit_b(nnz, YEARS), fit_b(nnz, YEARS[1:])
    out.append(f"C7-2 nnz fit b over {{1,2,4,6}}: {'-' if b is None else f'{b:.4f}'} -> "
               f"{verdict(None if b is None else B_MIN <= b <= B_MAX)} (limit [{B_MIN}, {B_MAX}]); "
               f"over {{2,4,6}} (reported): {'-' if b_multi is None else f'{b_multi:.4f}'}")
    r = ipm.get(SOLVE_YEARS)
    t = None if r is None else r["solve s"]
    ok = None if r is None else t is not None and t <= SOLVE_MAX_S
    out.append(f"C7-2 N_y=4 solve <= 30 min: {verdict(ok)} (solve {'not finished / none' if t is None else f'{t / 60:.1f} min'})")
    judged = [ipm[n] for n in (1, 2, 4) if n in ipm]
    gib = [r["peak GiB"] for r in judged if r["peak GiB"] is not None]
    complete = len(judged) == 3 and all(r["finished"] for r in judged)
    ok = False if gib and max(gib) > RSS_MAX_GIB else True if complete and len(gib) == 3 else None
    out.append(f"C7-2 peak RSS <= {RSS_MAX_GIB} GiB (IPM, N_y 1,2,4): {verdict(ok)} "
               f"(max {max(gib) if gib else '-'} GiB, warn > {RSS_WARN_GIB})")
    six = ipm.get(6)
    out.append("C7-2 N_y=6 (reported): " + ("no run" if six is None else
               f"finished={six['finished']}, solve s={six['solve s']}, peak GiB={six['peak GiB']}, health={six['health']}"))
    return out


def rss_row(run: str, job: str, gib: float | None) -> dict:
    state = "no figure" if gib is None else "FAIL" if gib > RSS_MAX_GIB else \
        "PASS (warn)" if gib > RSS_WARN_GIB else "PASS"
    return {"run": run, "job": job, "peak RSS GiB": "-" if gib is None else f"{gib:.2f}", "D7-6": state}


def log_peak_gib(text: str) -> float | None:
    """Largest peak RSS a job log prints: the driver's JSON lines (`peak_rss_mb`) or /usr/bin/time -v."""
    values = [float(v) / 1024 for v in re.findall(r'"peak_rss_mb": ([0-9.]+)', text)]
    values += [int(v) / 1024**2 for v in TIME_V.findall(text)]
    return max(values) if values else None


def gh(path: str, *args: str) -> str:
    repo = os.environ.get("GITHUB_REPOSITORY", "{owner}/{repo}")
    return subprocess.run(["gh", "api", f"repos/{repo}/{path}", *args], check=True, capture_output=True, text=True,
                          errors="replace").stdout


def prior_rows(run_id: str) -> list[dict]:
    """One row per job of an earlier Gate 7 run, from its log."""
    try:
        jobs = gh(f"actions/runs/{run_id}/jobs?per_page=100", "--jq", ".jobs[]|[.id,.name]|@tsv").splitlines()
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        return [rss_row(run_id, f"job list not readable ({type(exc).__name__}); see DECISIONS 112/115", None)]
    rows = []
    for line in jobs:
        job_id, name = line.split("\t", 1)
        try:
            gib = log_peak_gib(gh(f"actions/jobs/{job_id}/logs"))
        except subprocess.CalledProcessError:
            gib = None
        rows.append(rss_row(run_id, name[:60], gib))
    return rows


def sampler_rows(directory: Path) -> list[dict]:
    """rss/<job>.txt sampler files of an earlier run's artifacts (G7-10a; covers its killed solves)."""
    rows = []
    for path in sorted(directory.glob("**/rss/*.txt")):
        kib = [int(v) for v in VMHWM.findall(path.read_text())]
        rows.append(rss_row("51564821965 sampler", path.stem, max(kib) / 1024**2 if kib else None))
    return rows


def d76(rows: list[dict], prior_rss: Path | None, prior_runs: list[str]) -> list[str]:
    all_rows = [rss_row("this run", r["job"], r["peak GiB"]) for r in rows]
    for run_id in prior_runs:
        all_rows += prior_rows(run_id)
    if prior_rss is not None:
        all_rows += sampler_rows(prior_rss)
    gib = [float(r["peak RSS GiB"]) for r in all_rows if r["peak RSS GiB"] != "-"]
    ok = None if not gib else all(r["D7-6"] != "FAIL" for r in all_rows)
    head = (f"D7-6 every Gate 7 job peak RSS <= {RSS_MAX_GIB} GiB: {verdict(ok)} (max {max(gib) if gib else '-'} GiB over "
            f"{len(gib)} measured; {len(all_rows) - len(gib)} rows without a figure, listed below)")
    return [head, table(all_rows)]


def judge(root: Path, prior_rss: Path | None, prior_runs: list[str]) -> str:
    rows = [job_row(p) for p in sorted(root.glob("y*_*")) if p.is_dir()]
    detail = d76(rows, prior_rss, prior_runs)
    # verdicts last, so that the tail of the job log carries them
    return "\n\n".join(["## D7-6 rows", detail[1], "## C7-2 runs", table(rows), "## Verdicts",
                        "\n".join([*c72(rows), detail[0]])])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="g710b_judge")
    sub = ap.add_subparsers(dest="command", required=True)
    s = sub.add_parser("size")
    s.add_argument("case_dir", type=Path)
    s.add_argument("out", type=Path)
    j = sub.add_parser("judge")
    j.add_argument("root", type=Path)
    j.add_argument("--prior-rss", type=Path)
    j.add_argument("--prior-run", nargs="*", default=[])
    args = ap.parse_args(argv)
    if args.command == "size":
        print(json.dumps(size(args.case_dir, args.out)))
    else:
        print(judge(args.root, args.prior_rss, args.prior_run))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
