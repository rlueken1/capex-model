"""G9-8 runner for the Gate 9 reserve cases (docs/gates/gate-9.md sections 6, 7). Nothing under src/capex/ is changed.

  run CASE SET CURVE --mode M --out DIR [--fixed-fleet RUN_OUT] [--switch K=V ...] [--option K=V ...] [--time-limit S]
      [--penalty-scale F] [--delta-mw D --pk-from X0_OUT] [--blocks auto|off] [--jobs N] [--warm-from RUN_OUT]
        --blocks auto (G9-8c, default): when no row of the LP couples two representative periods (a fixed fleet without linked
        storage), solve them block by block in N worker processes (default: cores) and stitch one solution (blocks.py); any other
        LP, and `off`, takes the monolithic solve. summary.json `blocks` and the TIMING block say which and why.
        --warm-from (G9-8d, formulation 7.3.16 D.2): start the main solve from RUN_OUT/basis.npz, the optimal basis of an earlier
        `run`; a file that is missing or does not fit gives a cold solve. summary.json `warm_start` and the TIMING block say which.
        --delta-mw (Q20i, benchmarks 6.1; needs --fixed-fleet): change the pk tech capacity of the fixed fleet by D MW, split
        in proportion to the new MW of the run behind --fixed-fleet; pk and C^fix are the Q17r terms of the X0 run --pk-from.
        summary.json `q20i` records them.
        CASE is a `*_res` case (or a toy). SET: S1 | S1p (S1 with `reserves.online_proxy: on`) | S3 | off (the reserves-off twin: the same `_res` case with
        `reserves.enabled: off`, so both are pooled, gate-9.md amendment 2 (e)) | case (switches as written). CURVE: O2 | O8 | na (as written). A staged copy gets the overrides, `python -m capex run` solves it in a child
        process. Writes DIR/summary.json (always, also on a crash or time-out), DIR/run.log, DIR/run/ (kept tables, gzipped)
        and DIR/basis.npz (the optimal basis, for --warm-from).
        Prints one line and the timing block (sessions read job logs only); exit 0 only when the run finished with no failing health check.
  matrix PART      the workflow job list (PART = smoke | blocks | warm | all | c912 | c94 | s3 | proxy | f7r2) as one JSON line.
  table DIR [--part PART]   one table over every summary.json under DIR; with --part, jobs without a summary are listed.
"""
from __future__ import annotations

import argparse
import gzip
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import pandas as pd
import yaml

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS), str(SCRIPTS / "g8"), str(SCRIPTS / "g9")]
import gate5_fullyear  # noqa: E402
import blocks  # noqa: E402
import gate5b_run  # noqa: E402
import pool_tables  # noqa: E402
import q20i  # noqa: E402
import setter_shares  # noqa: E402

PRODUCTS = {"S1": ["spin_up"], "S1p": ["spin_up"], "S3": ["spin_up", "reg_up", "flex_up"]}
PROXY_SETS = ("S1p",)                                               # with `reserves.online_proxy` (formulation 7.3.13)
MODES: dict[str, dict] = {
    "case": {},                                                     # the case's own time structure
    "rep16": {"ts.mode": "clustered", "ts.n_periods": 16, "ts.shoulder.k": 4, "ts.shoulder.hours": 100},   # X(16, 4)
    "rep12": {"ts.mode": "clustered", "ts.n_periods": 12},          # C(n*) of rts_gmlc (Gate 5, n* = 12)
    "full": {"ts.mode": "full_blocks", "storage.inter_period": "all"},                                      # R0 (C9-2)
    # X0 and FY of the X-family (owner 2026-12-25, DECISIONS 156): batteries cyclic per 3-day block (same SOC at start and end),
    # co-optimised for energy and reserves; only `long_duration` storage stays linked. Off twins use the same setting.
    "x0": {"ts.mode": "full_blocks", "storage.inter_period": "flagged"},
    "myopic": {"my.foresight": "myopic"}}
DROPPED = ("duals_raw", "reduced_costs", "binding", "binding_bounds")
MAX_GZ_MB = 100
BASIS = "basis.npz"
STAGE_MARK, BLOCKS_MARK = "RES_RUN stage", "RES_RUN blocks "
TOL_PI, TIEBREAK_DEFAULT, TIEBREAK_TOP = 0.01, 0.01, 1.5            # $/MW per h: price tolerance, eps_0, eps_bar / eps_0
RUN_KEYS = ("status", "valid", "z_total_usd_yr", "z_net_usd_yr", "pool", "solve_time_s", "stage_s", "stage_rss_mb", "rows", "cols", "nnz",
            "iterations", "price_range", "git_commit", "fingerprint", "solver_options", "warm_start")

# ------------------------------------------------------------------------------------------------------------- matrix
# RULED (owner 2026-12-25, DECISIONS 156): X0 and FY use storage.inter_period = flagged (mode `x0`): batteries are cyclic per
# block and co-optimised for energy and reserves; F9-0-5 then applies only to linked long-duration storage.
# Gate text that has no job here because the case, table or code does not exist yet:
#   * C9-1 sensitivity with VRE eligible (needs a second reserve_eligibility table).
#   * The +-1 MW test on battery power and energy (carried; the peaker test is part `f7r2`, G9-11).
X = "rts_gmlc_x"
EXPANSION = {X: ("off", "S1"), f"{X}_lcstor": ("off", "S1", "S1o8"), f"{X}_lcstor_1z": ("off", "S1", "S1o8")}
# G9-10: the `_x` alternate year with reserves is written in the job (throw-away, as in Gate 8): the transform of G7-9 on the
# `_res` case. The spin requirement is a load fraction, so it follows the resampled load.
ALT, ALT_CASE = f"{X}_altyear", f"_g7_rob_{X}_res_altyear"
ALT_PREPARE = f"python scripts/g7/make_robust_variant.py {X}_res altyear"
ALT_SETS = ("off", "S1", "S1o8")
SHOULDER_N, SHOULDER_K, SHOULDER_HOURS, SETS_COMPARED, F7R2_MINUTES = (16, 20), (6, 8), (150, 200), ("off", "S1"), 120     # G9-11
SMOKE_MINUTES, LONG_MINUTES, X0_MINUTES = 80, 240, 350
SMOKE_LIMIT_S = 4200                                                # the as-built one-zone run may not finish (DECISIONS 153)
MONOLITHIC = "--blocks off"                                          # timing of the LP itself, comparable with DECISIONS 161
# F-0.10 amendment 2 (formulation 7.3.16): each measure alone, against S1 as built; no override = all three (the defaults)
AS_BUILT = {"pool.identical": "off", "reserves.tiebreak_eps": "0", "reserves.ramp_form": "row"}
MEASURES = {"built": (), "pool": ("pool.identical",), "eps": ("reserves.tiebreak_eps",), "bound": ("reserves.ramp_form",),
            "poolbound": ("pool.identical", "reserves.ramp_form")}       # exact measures only (eps 0): the eps default question


def job(case: str, pset: str, mode: str = "case", *, curve: str = "O2", tag: str = "", fy: bool = False,
        minutes: int = LONG_MINUTES, limit_s: int = 6000, args: str = "", source: bool = False) -> dict:
    """One matrix entry. `limit_s` is per solve; a job with FY has two, both inside `minutes`. `source` (G9-10): the job first
    solves its reserves-off twin and starts the main solve from that basis (--warm-from, formulation 7.3.16 D.2; results equal)."""
    curve = "na" if pset == "off" else curve
    name = f"{case}_res-{pset}-{curve}" + (f"-{tag}" if tag else "")
    return {"name": name, "case": ALT_CASE if case == ALT else f"{case}_res", "set": pset, "curve": curve, "mode": mode, "fy": fy,
            "minutes": minutes, "limit_s": limit_s, "args": args, "source": source and pset != "off",
            "prepare": ALT_PREPARE if case == ALT else ""}


def smoke_jobs() -> list[dict]:
    """G9-8b smoke, timing of amendment 2: the fixed fleet over the full year and the 1-zone expansion case (its own full
    year, the run that did not finish as built). Per case: reserves off, S1 as built, each measure alone, pooling + bounds without the tie-break cost, all three."""
    out = []
    for case in ("rts_gmlc", f"{X}_lcstor_1z"):
        limits = dict(minutes=SMOKE_MINUTES, limit_s=SMOKE_LIMIT_S)
        out.append(job(case, "off", args=MONOLITHIC, **limits))
        for tag, measures in MEASURES.items():
            args = " ".join([MONOLITHIC, *(f"--switch {k}={v}" for k, v in AS_BUILT.items() if k not in measures)])
            out.append(job(case, "S1", tag=tag, args=args, **limits))
        out.append(job(case, "S1", tag="all", args=MONOLITHIC, **limits))
    return out


def block_jobs() -> list[dict]:
    """G9-8c: the monolithic solve, then the same run by blocks on the same machine (`compare`, block_compare.py): the fixed
    fleet over the full year, and FY(12) of the 1-zone expansion case; reserves off and S1 with the defaults."""
    limits = dict(args=MONOLITHIC, minutes=LONG_MINUTES, limit_s=SMOKE_LIMIT_S)
    out = [job("rts_gmlc", pset, tag="blocks", **limits) for pset in ("off", "S1")]
    out += [job(f"{X}_lcstor_1z", pset, "rep12", tag="fy12-blocks", fy=True, **limits) for pset in ("off", "S1")]
    return [j | {"compare": True} for j in out]


def warm_jobs() -> list[dict]:
    """G9-8d: a run cold and warm from the basis of its source run, on the same machine (`warm`, warm_compare.py). Source:
    the reserves-off twin; for the `delta` jobs (`fy`) the run by full chronology on the same 12-period builds, before 1 MW is
    added to the pk technology. There pk comes from the 12-period run, not from X0: a timing pair, not a judged Q20i."""
    limits = dict(minutes=SMOKE_MINUTES, limit_s=1500)
    one_zone = f"{X}_lcstor_1z"
    out = [job(one_zone, "S1", tag="warm", args=MONOLITHIC, **limits)]
    for tag, args in (("", MONOLITHIC), ("-blocks", "--blocks auto")):
        out.append(job("rts_gmlc", "S1", tag=f"warm{tag}", args=args, **limits))
        out.append(job(one_zone, "S1", "rep12", tag=f"warm-delta{tag}", fy=True, args=args, **limits))
    return [j | {"warm": True} for j in out]


def expansion_jobs() -> list[dict]:
    """C9-3 and the F7-R-2 runs: X(16, 4) + FY(16) per set, X0 apart (not for O8), penalties x0.5 / x2 on `_lcstor_1z`."""
    out = []
    for case, sets in (EXPANSION | {ALT: ALT_SETS}).items():
        for entry in sets:
            pset, curve = entry.removesuffix("o8"), "O8" if entry.endswith("o8") else "O2"
            out.append(job(case, pset, "rep16", curve=curve, tag="rep16", fy=True, source=True))
            if curve == "O2":                  # X0: the off twin and the warm run share one job; a cold source time-out leaves a cold run
                out.append(job(case, pset, "x0", tag="x0", minutes=X0_MINUTES, limit_s=10000 if pset != "off" else 20100, source=True))
    out += [job(f"{X}_lcstor_1z", "S1", "rep16", tag=f"rep16-pen{f}", args=f"--penalty-scale {f}", source=True) for f in (0.5, 2)]
    return out


def f7r2_jobs() -> list[dict]:
    """G9-11, F7-R-2 re-judge (gate-9.md section 7): Q20i on the 9 base runs {_lcstor, _lcstor_1z, _x alternate year} x {off, S1/O2,
    S1/O8} at (16, 4), and on the alternate year at `ts.shoulder` k x hours x N, off and S1/O2 (the two sets the question "narrower
    with the ORDC on" and the restriction rule compare). Steps: scripts/g9/f7r2.py. `x0_job`: the X0 run that defines pk and C^fix;
    O8 has none, so S1/O2 of the same case. `base_job`: finished X(16, 4) + FY(16) run to start from; empty = solve them here."""
    cases, sets = (f"{X}_lcstor", f"{X}_lcstor_1z", ALT), (("off", "O2"), ("S1", "O2"), ("S1", "O8"))
    settings = [(case, pset, curve, None) for case in cases for pset, curve in sets]
    settings += [(ALT, pset, "O2", (n, k, hours)) for n in SHOULDER_N for k in SHOULDER_K for hours in SHOULDER_HOURS for pset in SETS_COMPARED]
    out = []
    for case, pset, curve, grid in settings:
        tag, args = "f7r2-n16-k4-h100", ""
        if grid:
            tag = "f7r2-n{}-k{}-h{}".format(*grid)
            args = "--switch ts.n_periods={} --switch ts.shoulder.k={} --switch ts.shoulder.hours={}".format(*grid)
        out.append(job(case, pset, "rep16", curve=curve, tag=tag, args=args, minutes=F7R2_MINUTES, limit_s=2400) | {
            "q20i": True, "x0_job": job(case, pset, "x0", tag="x0")["name"],
            "base_job": "" if grid else job(case, pset, "rep16", curve=curve, tag="rep16")["name"]})
    return out


def c912_jobs() -> list[dict]:
    """G9-9: only the C9-1 and C9-2 jobs of `all_jobs` (the fixed fleets; they need no X0 run)."""
    return [j for j in all_jobs() if j["case"] in ("rts_gmlc_px_res", "rts_gmlc_px_cp_res", "rts_gmlc_res")]


def fixed_fleet_jobs(psets: tuple[str, ...]) -> list[dict]:
    """The C9-1 (px cases) and C9-2 (rts_gmlc: R0 and C12) runs of the given reserve sets."""
    return [job(case, pset) for case in ("rts_gmlc_px", "rts_gmlc_px_cp") for pset in psets] + [
        job("rts_gmlc", pset, mode, tag=tag) for pset in psets for mode, tag in (("full", "r0"), ("rep12", "c12"))]


def s3_jobs() -> list[dict]:
    """The three-product set: a tested option, in no judged part (gate-9.md amendment 2 (a))."""
    return fixed_fleet_jobs(("S3",))


def proxy_jobs() -> list[dict]:
    """C9-1 with S1 + online proxy (G9-13), and the same set on the C9-2 runs; off and S1 come from a `c912` or `all` run."""
    return fixed_fleet_jobs(PROXY_SETS)


def c94_jobs() -> list[dict]:
    """C9-4: the multi-year cases off and S1, and `_my_prm` once under myopic foresight."""
    multi = [job(case, pset, source=True) for case in (f"{X}_my", f"{X}_my_prm") for pset in ("off", "S1")]
    return multi + [job(f"{X}_my_prm", "S1", "myopic", tag="myopic")]


def all_jobs() -> list[dict]:
    return fixed_fleet_jobs(("off", "S1")) + expansion_jobs() + c94_jobs()


PARTS = {"smoke": smoke_jobs, "blocks": block_jobs, "warm": warm_jobs, "all": all_jobs, "c912": c912_jobs, "c94": c94_jobs, "s3": s3_jobs,
         "proxy": proxy_jobs, "f7r2": f7r2_jobs}


# ------------------------------------------------------------------------------------------------------------ staging
def switches_for(pset: str, curve: str, mode: str) -> dict:
    """Overrides of one run; an off twin gets the time structure only."""
    out = dict(MODES[mode])
    if pset in PRODUCTS:
        out["reserves.products"] = PRODUCTS[pset]
    if pset in PROXY_SETS:
        out["reserves.online_proxy"] = "on"
    if pset != "off" and curve != "na":
        out["reserves.curve"] = curve
    return out


def repin_table(case_dir: Path, name: str, edit) -> None:
    """Replace one table of a staged case by `edit(table)`, written inside the staged folder and re-pinned."""
    path = case_dir / "case.yaml"
    cfg = yaml.safe_load(path.read_text())
    out = case_dir / f"staged_{name}.csv"
    edit(pd.read_csv(case_dir / cfg["tables"][name]["file"])).to_csv(out, index=False)
    cfg["tables"][name] = {"file": out.name, "sha256": gate5_fullyear._pin(out)}
    path.write_text(yaml.safe_dump(cfg, sort_keys=False))


def read_table(run_out: Path, name: str) -> pd.DataFrame:
    """A table of an earlier `run` --out folder (kept tables are gzipped), one row per member of a pool."""
    found = sorted((run_out / "run").glob(f"{name}.csv*"))
    if not found:
        raise FileNotFoundError(f"no {name} table under {run_out / 'run'}")
    table, members = pd.read_csv(found[0]), pool_tables.read_members(run_out / "run")
    if name == "objective" and members is not None:                 # else a cost by technology misses the pooled units (G9-11)
        return pool_tables.objective_by_member(table, members)
    return pool_tables.by_member(name, table, members)


def pk_terms(x0_out: Path, case_dir: Path) -> dict:
    """pk and C^fix_pk (Q17r terms, benchmarks G6 row) of an X0 run; the resource table is the X0 run's case."""
    sys.path[:0] = [str(SCRIPTS / "gate5b"), str(REPO / "tests")]
    import g5b6b_q
    cfg = yaml.safe_load((case_dir / "case.yaml").read_text())
    res = pd.read_csv(case_dir / cfg["tables"]["resources"]["file"])
    with tempfile.TemporaryDirectory() as tmp:
        for name in ("capacity", "objective", "dispatch", "periods"):
            read_table(x0_out, name).to_csv(Path(tmp) / f"{name}.csv", index=False)
        return g5b6b_q.q17r_inputs(g5b6b_q.t5.Run(Path(tmp), res), float(cfg["voll_usd_mwh"]))


def apply_delta(case_dir: Path, args: argparse.Namespace) -> dict:
    """Q20i: repin `resources` of the staged fixed fleet with the pk capacity changed by --delta-mw."""
    terms = pk_terms(args.pk_from, REPO / "cases" / args.case)
    deltas: dict = {}

    def edit(resources: pd.DataFrame) -> pd.DataFrame:
        deltas.update(q20i.pk_deltas(read_table(args.fixed_fleet, "capacity"), resources, terms["pk"], args.delta_mw))
        resources["k0_mw"] = resources["k0_mw"].astype(float) + resources["resource_id"].map(deltas).fillna(0.0)
        return resources

    repin_table(case_dir, "resources", edit)
    return {"delta_mw": args.delta_mw, "pk": terms["pk"], "cfix_usd_mw_yr": terms["cfix_pk"], "deltas_mw": deltas}


def switch_reserves_off(case_dir: Path) -> None:
    """The staged case with `reserves.enabled: off` and without the sub-keys, which are valid only with reserves on."""
    path = case_dir / "case.yaml"
    cfg = yaml.safe_load(path.read_text())
    if "reserves.enabled" in (cfg.get("switches") or {}):
        kept = {k: v for k, v in cfg["switches"].items() if not k.startswith("reserves.")}
        cfg["switches"] = kept | {"reserves.enabled": "off"}
        path.write_text(yaml.safe_dump(cfg, sort_keys=False))


def stage(args: argparse.Namespace, dest: Path) -> Path:
    fixed = read_table(args.fixed_fleet, "capacity") if args.fixed_fleet else None
    switches = switches_for(args.set, args.curve, args.mode) | gate5b_run.parse_pairs(args.switch)
    case_dir = gate5b_run.stage_case(args.case, "case", switches, gate5b_run.parse_pairs(args.option), dest, fixed)
    if args.set == "off":
        switch_reserves_off(case_dir)
    cfg = yaml.safe_load((case_dir / "case.yaml").read_text())
    if fixed is not None and args.set != "off" and "reserve_eligibility" in cfg["tables"]:  # unbuilt candidates are gone
        kept = set(pd.read_csv(case_dir / cfg["tables"]["resources"]["file"])["resource_id"])
        repin_table(case_dir, "reserve_eligibility", lambda t: t[t["resource_id"].isin(kept)])
    if args.delta_mw:
        args.q20i = apply_delta(case_dir, args)
    if args.penalty_scale != 1.0:
        repin_table(case_dir, "ordc_curve",
                    lambda t: t.assign(penalty_usd_mwh=t["penalty_usd_mwh"] * args.penalty_scale))
    return case_dir


# -------------------------------------------------------------------------------------------------------------- solve
class LoggedSolver(blocks.BlockSolver):
    """The block solver, with its record as one flushed line of the run log."""

    def solve(self, lp):
        sol = super().solve(lp)
        print(BLOCKS_MARK + json.dumps(self.record), flush=True)
        return sol


def child(case_dir: str, run_dir: str, mode: str, jobs: str, warm_from: str = "") -> int:
    """`python -m capex run`, with a flushed log line at the start of every stage so a killed run shows how far it got, the
    main solve of the run handed to the block solver (`--blocks mode --jobs jobs`), started from the basis file `warm_from`
    if one is named, and its optimal basis written next to `run_dir`."""
    from contextlib import contextmanager
    from capex import cli, perf, run, warm
    run.make_solver = lambda config, warm=None: LoggedSolver(config, mode, int(jobs), warm)
    original = perf.Stages.stage

    def run_and_store(case: str, out: str):
        result = run.run_case(case, out, warm=warm_from or None)
        solved = result[0]
        if solved.sol.basis is not None:
            warm.save(Path(run_dir).with_name(BASIS), warm.store(solved.lp, solved.sol, solved.case.case_id))
        return result

    cli.run_case = run_and_store

    @contextmanager
    def marked(self, name):
        print(f"{STAGE_MARK} {name}", flush=True)
        with original(self, name):
            yield

    perf.Stages.stage = marked
    return cli.main(["run", case_dir, "--out", run_dir])


def solve(case_dir: Path, run_dir: Path, log: Path, limit_s: float, mode: str, jobs: int, warm_from: Path | None) -> dict:
    """The child run under a wall-clock limit: wall seconds, peak RSS of the child (its block workers count one by one: the
    largest process, not the sum), return code, time-out flag. A time-out kills the workers too (their process group)."""
    start, expired = time.monotonic(), threading.Event()
    with log.open("w") as sink:
        proc = subprocess.Popen([sys.executable, __file__, "child", str(case_dir), str(run_dir), mode, str(jobs), str(warm_from or "")],
                                stdout=sink, stderr=sink, start_new_session=True)

        def kill() -> None:
            expired.set()
            os.killpg(proc.pid, signal.SIGKILL)

        timer = threading.Timer(limit_s, kill)
        timer.start()
        _, status, usage = os.wait4(proc.pid, 0)
        timer.cancel()
    return {"wall_s": time.monotonic() - start, "peak_rss_mb": usage.ru_maxrss / 1024.0,
            "returncode": os.waitstatus_to_exitcode(status), "timed_out": expired.is_set()}


def stage_reached(log: Path) -> str | None:
    marks = [line.split()[-1] for line in log.read_text(errors="replace").splitlines() if line.startswith(STAGE_MARK)]
    return marks[-1] if marks else None


def block_record(log: Path) -> dict | None:
    """How the last solve of the run was done (`blocks.BlockSolver.record`); None when no solve ended."""
    lines = [line for line in log.read_text(errors="replace").splitlines() if line.startswith(BLOCKS_MARK)]
    return json.loads(lines[-1].removeprefix(BLOCKS_MARK)) if lines else None


def last_line(log: Path) -> str:
    return next((line for line in reversed(log.read_text(errors="replace").splitlines()) if line.strip()), "")


def outcome(solved: dict, run_written: bool) -> str:
    if solved["timed_out"]:
        return "time_limit"
    if solved["returncode"] == 0:
        return "ok"
    return "health_fail" if run_written else "error"


# ------------------------------------------------------------------------------------------------------------ summary
def table(run_dir: Path, name: str) -> pd.DataFrame | None:
    path = run_dir / f"{name}.csv"
    if not path.exists() or not path.read_text(errors="replace").strip():
        return None
    return pd.read_csv(path)


def records(frame: pd.DataFrame) -> list[dict]:
    return json.loads(frame.to_json(orient="records"))


def years(frame: pd.DataFrame) -> list[str]:
    return ["year"] if "year" in frame.columns else []


def health_summary(run_dir: Path) -> dict:
    checks = table(run_dir, "health")
    if checks is None:
        return {}
    bad = checks[checks["status"].isin(["warn", "fail"])]
    out = {"health_counts": checks["status"].value_counts().to_dict(),
           "health_not_pass": records(bad[["check_id", "status", "value", "detail"]])}
    info = checks[checks["check_id"] == "reserves.nonvacuous"]
    return out | ({"reserves_nonvacuous": records(info[["value", "detail"]])} if len(info) else {})


def price_summary(run_dir: Path) -> dict:
    """UNEXPLAINED weighted hours of both price-setter reports and the load-weighted mean energy price."""
    out: dict = {}
    energy = table(run_dir, "price_setter_summary")
    if energy is not None:
        out["unexplained_energy_hours"] = float(energy.loc[energy["class"] == "UNEXPLAINED", "weighted_hours"].sum())
    reserve = table(run_dir, "reserve_price_setter")
    if reserve is not None:
        out["unexplained_reserve_hours"] = float(reserve.loc[reserve["class"] == "UNEXPLAINED", "weight_hours"].sum())
    zonal = table(run_dir, "zone_hourly")
    if zonal is not None:
        load = zonal["demand_mw"] * zonal["weight_hours"]
        cost, mwh = ((s.groupby(zonal["year"]) if years(zonal) else s.groupby(lambda _: "all")).sum()
                     for s in (load * zonal["lmp_usd_mwh"], load))
        out["energy_price_load_weighted_usd_mwh"] = {str(k): float(v) for k, v in (cost / mwh).items()}
    return out


def priced_threshold(case_dir: Path) -> float:
    """theta_lambda = tol_pi + 1.5 eps_0, $/MW per h: a reserve price above it is a priced hour (formulation 7.3.16 B.5)."""
    cfg = yaml.safe_load((case_dir / "case.yaml").read_text())
    tol = (cfg.get("tolerances") or {}).get("tol_pi_abs", TOL_PI)
    return tol + TIEBREAK_TOP * float((cfg.get("switches") or {}).get("reserves.tiebreak_eps", TIEBREAK_DEFAULT))


def reserve_summary(run_dir: Path, theta: float) -> dict:
    """Priced hours (lambda > `theta`) and Q21 value over them, mean price per product and area, payment and value (formulation 7.3.7), shortage by ORDC step."""
    prices = table(run_dir, "reserve_prices")
    if prices is None:
        return {}
    prices = prices.assign(
        payment_usd_yr=prices["price_usd_mwh"] * prices["award_mw"] * prices["weight_hours"],
        value_usd_yr=prices["price_usd_mwh"] * prices["curve_top_mw"] * prices["weight_hours"],
        price_weight=prices["price_usd_mwh"] * prices["weight_hours"])
    hour = [*years(prices), "period", "t"]
    priced = prices[prices["price_usd_mwh"] > theta].drop_duplicates(hour)
    group = [*years(prices), "product", "reserve_area"]
    sums = prices.groupby(group, sort=False)[["price_weight", "weight_hours", "payment_usd_yr", "value_usd_yr"]].sum()
    sums["mean_price_usd_mwh"] = sums.pop("price_weight") / sums.pop("weight_hours")
    totals = prices.groupby(years(prices) or (lambda _: "all"))[["payment_usd_yr", "value_usd_yr"]].sum()
    n_years = prices["year"].nunique() if years(prices) else 1
    short = table(run_dir, "reserve_shortage")
    return {"priced_threshold_usd_mwh": theta, "priced_hours_per_year": float(priced["weight_hours"].sum()) / n_years,
            "q21_value_usd_yr": q21_value(prices, theta) / n_years,
            "reserve_by_product_area": records(sums.reset_index()),
            "reserve_totals": {str(k): v for k, v in totals.to_dict("index").items()},
            "shortage_by_step": [] if short is None else records(short)}


def q21_value(prices: pd.DataFrame, theta: float) -> float:
    """Q21 reserve metric V = sum of lambda R_bar w over priced hours (benchmarks 6.1), $/yr, from a `reserve_prices` table."""
    rows = prices[prices["price_usd_mwh"] > theta]
    return float((rows["price_usd_mwh"] * rows["curve_top_mw"] * rows["weight_hours"]).sum())


def resource_summary(run_dir: Path, case_dir: Path) -> dict:
    """Builds by technology, total reserve revenue of `rents`, technology shares of generation."""
    cfg = yaml.safe_load((case_dir / "case.yaml").read_text())
    res = pd.read_csv(case_dir / cfg["tables"]["resources"]["file"])
    tech = res["tech"] if "tech" in res.columns else res["type"]
    techs = dict(zip(res["resource_id"].astype(str), tech.astype(str)))
    pools = pool_tables.read_members(run_dir)
    techs |= {} if pools is None else dict(zip(pools["pool_id"], pools["tech"]))
    out: dict = {}
    capacity, rents, dispatch, zonal = (table(run_dir, n) for n in ("capacity", "rents", "dispatch", "zone_hourly"))
    if capacity is not None:
        keys = [*years(capacity), "tech"]
        built = capacity.assign(tech=capacity["resource_id"].astype(str).map(techs))
        out["builds_by_tech"] = records(built.groupby(keys)[["new_mw", "new_mwh"]].sum().reset_index())
    if rents is not None and "reserve_rev" in rents.columns:
        out["rents_reserve_rev_usd_yr"] = float(rents["reserve_rev"].sum())
    if dispatch is not None and zonal is not None:
        hour = [*years(dispatch), "period", "t"]
        merged = dispatch.merge(zonal[[*hour, "weight_hours"]].drop_duplicates(hour), on=hour, how="left")
        merged["tech"] = merged["resource"].astype(str).map(techs)
        merged["mwh"] = (merged["g_mw"].fillna(0.0) + merged["discharge_mw"].fillna(0.0)) * merged["weight_hours"]
        energy = merged.groupby([*years(dispatch), "tech"])["mwh"].sum()
        total = energy.groupby(level=0).transform("sum") if years(dispatch) else energy.sum()
        out["generation_share_by_tech"] = records((energy / total).rename("share").reset_index())
    return out


def summarise(run_dir: Path, case_dir: Path) -> dict:
    run_file = run_dir / "run.json"
    if not run_file.exists():
        return {}
    run = json.loads(run_file.read_text())
    out = {("run_status" if k == "status" else k): run.get(k) for k in RUN_KEYS}
    out["z_net_usd_yr"] = run.get("z_net_usd_yr", run.get("z_total_usd_yr"))      # no tie-break cost: Z itself
    out["cpu_model"] = (run.get("machine") or {}).get("cpu_model")
    return out | health_summary(run_dir) | price_summary(run_dir) | reserve_summary(run_dir, priced_threshold(case_dir)) | resource_summary(run_dir, case_dir)


def keep_tables(run_dir: Path) -> dict:
    """Drop the bulk dual tables, gzip every other CSV (dropped too above MAX_GZ_MB); what was kept and dropped."""
    kept, dropped = [], []
    for path in sorted(run_dir.glob("*.csv")):
        if path.stem in DROPPED:
            dropped.append(path.name)
            path.unlink()
            continue
        packed = path.with_name(path.name + ".gz")
        with path.open("rb") as source, gzip.open(packed, "wb") as sink:
            shutil.copyfileobj(source, sink)
        path.unlink()
        if packed.stat().st_size > MAX_GZ_MB * 2**20:
            dropped.append(path.name)
            packed.unlink()
        else:
            kept.append(packed.name)
    return {"kept": kept, "dropped": dropped}


def write_shares(run_dir: Path) -> None:
    source = run_dir / setter_shares.NAME
    if source.exists():
        text, problems = setter_shares.report(source, run_dir.name)
        (run_dir / "setter_shares.md").write_text("\n".join([text, *problems]))


def one_line(s: dict) -> str:
    return (f"{s['case']} {s['set']} {s['curve']} {s['mode']}: {s['status']} (stage {s.get('stage_reached')}), "
            f"solve {cell(s.get('solve_time_s'))} s, total {cell(s.get('wall_s'))} s, rows {cell(s.get('rows'))}, "
            f"peak RSS {cell(s.get('peak_rss_mb'))} MB, health {s.get('health_counts')}, "
            f"priced reserve h {cell(s.get('priced_hours_per_year'))}")


def block_fields(record: dict | None) -> dict[str, str]:
    """TIMING lines on how the LP was solved: by blocks (count, workers, seconds) or whole, with the reason."""
    if not record:
        return {}
    if record["mode"] != "blocks":
        return {"blocks": f"monolithic ({record['reason']})"}
    per, proof = record.get("block_solve_s"), record.get("certificate")
    out = {"blocks": str(record["blocks"]), "workers": str(record["workers"]), "blocks_wall_s": f"{record['wall_s']:,.2f}"}
    if per:
        out |= {"block_s": " ".join(f"{k} {v:,.3f}" for k, v in per.items()), "worker_mb": cell(record["worker_peak_rss_mb"]),
                "certificate": " ".join(f"{k} {v:.1e}" for k, v in proof.items())}
    return out


def warm_fields(record: dict | None) -> dict[str, str]:
    """TIMING line on the warm start: source, matched share and iterations, or why the solve was cold; none when not asked."""
    if not record:
        return {}
    if not record["used"]:
        return {"warm": f"not used ({record['fallback']}), {record['simplex_iterations']:,} iterations"}
    shares = ", ".join(f"{k} matched {record[f'{k}_matched']:,} of {record[k]:,} ({record[f'{k}_matched'] / record[k]:.1%})" for k in ("cols", "rows"))
    return {"warm": f"from {record['source_case_id']}: {shares}, {record['simplex_iterations']:,} iterations"}


def timing_block(s: dict) -> str:
    """What the performance criterion reads, for the job log: size, stage seconds, memory, Z and Z_net."""
    done = "" if s["status"] in ("ok", "health_fail") else f"  NOT FINISHED ({s['status']} after {cell(s.get('wall_s'))} s, stage {s.get('stage_reached')})"
    stages, full = s.get("stage_s") or {}, lambda v: "" if v is None else f"{v:,.2f}"  # noqa: E731
    fields = {**{k: cell(s.get(k)) for k in ("rows", "cols", "nnz")},
              **{f"{k}_s": full(stages.get(k)) for k in ("build", "solve", "audit")}, "total_s": full(s.get("wall_s")),
              "peak_rss_mb": cell(s.get("peak_rss_mb")), "z_usd_yr": full(s.get("z_total_usd_yr")),
              "z_net_usd_yr": full(s.get("z_net_usd_yr")), "switches": " ".join(s["switches"]) or "(defaults)", **block_fields(s.get("blocks")),
              **warm_fields(s.get("warm_start"))}
    return "\n".join([f"TIMING {s['case']} {s['set']}{done}", *(f"  {k:<14}{v}" for k, v in fields.items())])


def cmd_run(args: argparse.Namespace) -> int:
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(out / "run", ignore_errors=True)
    source = args.warm_from and args.warm_from.resolve() / BASIS
    if source != out.resolve() / BASIS:
        (out / BASIS).unlink(missing_ok=True)                       # of an earlier run; a run may start from its own
    summary = {"case": args.case, "set": args.set, "curve": args.curve, "mode": "fy" if args.fixed_fleet else args.mode,
               "penalty_scale": args.penalty_scale, "switches": args.switch, "options": args.option,
               "time_limit_s": args.time_limit, "status": "stage_error"}
    path = out / "summary.json"
    path.write_text(json.dumps(summary, indent=2))
    try:
        with tempfile.TemporaryDirectory() as tmp:
            case_dir = stage(args, Path(tmp))
            shutil.copyfile(case_dir / "case.yaml", out / "case.staged.yaml")
            if getattr(args, "q20i", None):
                summary["q20i"] = args.q20i
            summary["status"] = "error"
            solved = solve(case_dir, out / "run", out / "run.log", args.time_limit, args.blocks, args.jobs, source)
            summary |= solved | {"status": outcome(solved, (out / "run" / "run.json").exists()),
                                 "stage_reached": stage_reached(out / "run.log"), "blocks": block_record(out / "run.log")}
            if summary["status"] == "error":
                summary["message"] = last_line(out / "run.log")
            summary |= summarise(out / "run", case_dir)
        if (out / "run").exists():
            write_shares(out / "run")
            summary["files"] = keep_tables(out / "run")
    except Exception as exc:                                       # summary.json must record any failure
        summary |= {"status": "stage_error" if summary["status"] == "stage_error" else "summary_error",
                    "message": f"{type(exc).__name__}: {exc}"}
    path.write_text(json.dumps(summary, indent=2, default=str))
    print(one_line(summary), summary.get("message", ""))
    print(timing_block(summary))
    return 0 if summary["status"] == "ok" else 1


# ------------------------------------------------------------------------------------------------------------ collect
HEAD = ["job", "set", "curve", "mode", "status", "blocks", "rows", "cols", "nnz", "build s", "solve s", "audit s", "total s", "solve / off",
        "total / off", "peak RSS MB", "Z $/yr", "Z_net $/yr", "health", "priced reserve h", "payment $/yr"]


def cell(value: object) -> str:
    if value is None:
        return ""
    return f"{value:,.0f}" if isinstance(value, (int, float)) and abs(value) >= 100 else (
        f"{value:.3g}" if isinstance(value, float) else str(value))


def payment(summary: dict) -> float | None:
    totals = summary.get("reserve_totals")
    return sum(t["payment_usd_yr"] for t in totals.values()) if totals else None


def read_summary(path: Path) -> dict:
    """One summary.json; the by-blocks twin of a `blocks` job (folder `blocks`) and a warm run (folder `warm`) are marked in
    `mode`, so ratios pair like with like."""
    s = json.loads(path.read_text())
    mark = {"blocks": " by blocks", "warm": " warm", "minus": " -1 MW", "plus": " +1 MW"}.get(path.parent.name, "")
    return s | {"mode": s["mode"] + mark}


def collect_rows(root: Path, jobs: list[dict]) -> list[str]:
    """Markdown rows, one per summary.json (artifact folder = its parent's parent), then one per job without any."""
    found = [(p.parent.parent.name.removeprefix("g9-res-"), read_summary(p)) for p in sorted(root.rglob("summary.json"))]
    off = {(s["case"], key, s["mode"]): s for name, s in found if s["set"] == "off" for key in (name.partition("-na")[2], name)}
    rows = []
    for name, s in found:
        tag = name.partition(f"-{s['curve']}")[2]
        mode = s["mode"].removesuffix(" warm")                      # the off twin of a warm run is its cold source, same job
        twin = next((off[k] for k in ((s["case"], key, mode) for key in (name, tag, "")) if k in off), None)
        ratios = [s[k] / twin[k] if twin and s.get(k) and twin.get(k) else None for k in ("solve_time_s", "wall_s")]
        counts = s.get("health_counts") or {}
        stages = s.get("stage_s") or {}
        values = [name, s["set"], s["curve"], s["mode"], s["status"], cell((s.get("blocks") or {}).get("blocks")), *(cell(s.get(k)) for k in ("rows", "cols", "nnz")),
                  cell(stages.get("build")), cell(s.get("solve_time_s")), cell(stages.get("audit")), cell(s.get("wall_s")),
                  *(f"{r:.2f}" if r else "" for r in ratios), cell(s.get("peak_rss_mb")), cell(s.get("z_total_usd_yr")),
                  cell(s.get("z_net_usd_yr")),
                  " ".join(f"{k} {v}" for k, v in sorted(counts.items())), cell(s.get("priced_hours_per_year")),
                  cell(payment(s))]
        rows.append("| " + " | ".join(values) + " |")
    seen = {name for name, _ in found}
    rows += [f"| {j['name']} | {j['set']} | {j['curve']} | {j['mode']} | no artifact |" + " |" * (len(HEAD) - 5)
             for j in jobs if j["name"] not in seen]
    return rows


def cmd_table(args: argparse.Namespace) -> int:
    print("| " + " | ".join(HEAD) + " |\n|" + "---|" * len(HEAD))
    print("\n".join(collect_rows(args.dir, PARTS[args.part]() if args.part else [])))
    return 0


def parser() -> argparse.ArgumentParser:
    top = argparse.ArgumentParser(description=__doc__)
    sub = top.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("case")
    run.add_argument("set", choices=[*PRODUCTS, "off", "case"])
    run.add_argument("curve", choices=["O2", "O8", "na"])
    run.add_argument("--mode", choices=list(MODES), default="case")
    run.add_argument("--out", type=Path, required=True)
    run.add_argument("--fixed-fleet", type=Path, help="--out folder of an earlier run: FY(n) on its builds, full chronology")
    run.add_argument("--switch", action="append", default=[])
    run.add_argument("--option", action="append", default=[])
    run.add_argument("--time-limit", type=float, default=6000.0)
    run.add_argument("--penalty-scale", type=float, default=1.0)
    run.add_argument("--delta-mw", type=float, default=0.0, help="Q20i: MW added to the pk tech of the fixed fleet")
    run.add_argument("--pk-from", type=Path, help="--out folder of the X0 run that defines pk and C^fix")
    run.add_argument("--blocks", choices=blocks.MODES, default="auto", help="solve independent periods in parallel where exact")
    run.add_argument("--jobs", type=int, default=blocks.cores(), help="worker processes of --blocks auto (default: cores)")
    run.add_argument("--warm-from", type=Path, help="--out folder of an earlier run: start the main solve from its basis.npz")
    matrix = sub.add_parser("matrix")
    matrix.add_argument("part", choices=list(PARTS))
    collect = sub.add_parser("table")
    collect.add_argument("dir", type=Path)
    collect.add_argument("--part", choices=list(PARTS))
    return top


def main(argv: list[str]) -> int:
    if argv and argv[0] == "child":
        return child(*argv[1:])
    args = parser().parse_args(argv)
    if args.command == "matrix":
        print(json.dumps(PARTS[args.part]()))
        return 0
    if args.command == "run" and args.delta_mw and not (args.fixed_fleet and args.pk_from):
        raise SystemExit("--delta-mw needs --fixed-fleet and --pk-from")
    if args.command == "run" and args.fixed_fleet:
        args.mode = "x0"                                            # FY: same storage rule as X0 (DECISIONS 156)
    return cmd_run(args) if args.command == "run" else cmd_table(args)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
