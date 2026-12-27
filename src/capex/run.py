"""End-to-end run: load case, build LP, solve, audit, write output tables."""
from __future__ import annotations

import json
import uuid
from collections.abc import Sequence
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import F010_FORMULATIONS, F06_FORMULATIONS, SCHEMA_VERSION, perf, pool, reserves, ts
from .audit import assumptions, duals, network
from .audit.fingerprint import Fingerprint, run_fingerprint
from .audit.price_range import price_range
from .audit.report import HealthReport, health_report
from .audit.solved import Solved
from .cells import write_csv
from .config import Scaling
from .data import Case, load_case
from .model import build_lp
from .reserves import outputs as reserve_outputs
from .solver import Solution, Solver, SolverError, make_solver
from .warm import WarmSource


def solve_case(case: Case, scaling: Scaling | None = None, solver: Solver | None = None,
               stages: perf.Stages | None = None, warm: WarmSource | None = None) -> Solved:
    """Build the LP and solve it; raises SolverError unless optimal. `stages` records the build and solve stage; `warm` is
    a stored basis (or its file) to start the case's own solver from (formulation 7.3.16 D.2)."""
    if solver is not None and warm is not None:
        raise ValueError("solve_case: give the warm start to the solver, or no solver")
    stages = stages or perf.Stages()
    scaling = scaling or (Scaling() if case.switches.get("scaling", True) else Scaling.off())
    with stages.stage("build"):
        lp = build_lp(case, scaling)
    with stages.stage("solve"):
        sol = (solver or make_solver(case.solver_config, warm=warm)).solve(lp)
    if not sol.optimal:
        raise SolverError(f"{case.case_id}: solver status {sol.status}")
    return Solved(case, lp, sol)


def _dispatch(sv: Solved) -> pd.DataFrame:
    gen = sv.case.gen
    curt = np.where((gen.kind == "VRE")[:, None, None],
                    gen.avail * (gen.k0 + sv.var("x"))[:, None, None] - sv.var("g"), 0.0)
    g = sv.lp.cols["g"].frame().drop(columns="label").assign(g_mw=sv.var("g").ravel(), curtail_mw=curt.ravel())
    s = sv.lp.cols["soc"].frame().drop(columns="label").assign(
        charge_mw=sv.var("ch").ravel(), discharge_mw=sv.var("dis").ravel(), soc_mwh=sv.var("soc").ravel())
    return pd.concat([g, s], ignore_index=True)


def _capacity(sv: Solved) -> pd.DataFrame:
    gen, st = sv.case.gen, sv.case.storage
    x, xp, xe = sv.var("x"), sv.var("xP"), sv.var("xE")
    g = pd.DataFrame({"resource_id": gen.ids, "existing_mw": gen.k0, "new_mw": x, "existing_mwh": np.nan,
                      "new_mwh": np.nan, "at_xmax": np.isfinite(gen.xmax) & (gen.xmax > 0) & (x >= gen.xmax - 1e-6),
                      "x_reduced_cost_usd_mw_yr": sv.col_dual("x")})
    s = pd.DataFrame({"resource_id": st.ids, "existing_mw": st.p0, "new_mw": xp, "existing_mwh": st.e0, "new_mwh": xe,
                      "at_xmax": (st.xp_max > 0) & (xp >= st.xp_max - 1e-6) & (xe >= st.xe_max - 1e-6),
                      "x_reduced_cost_usd_mw_yr": sv.col_dual("xP")})
    return pd.concat([g, s], ignore_index=True)


def _flows(sv: Solved, eco: duals.Economics) -> pd.DataFrame:
    lk = sv.case.links
    flow = sv.var("flow")
    at_bound = (flow >= lk.f_plus[:, None, None] - 1e-6) | (flow <= -lk.f_minus[:, None, None] + 1e-6)
    return sv.lp.cols["flow"].frame().drop(columns="label").assign(
        flow_mw=flow.ravel(), congestion_rent_usd_mwh=eco.mu_link.ravel(), at_bound=at_bound.ravel())


def _reported_sum(values: list[float | None]) -> float | None:
    known = [v for v in values if v is not None]
    return sum(known) if known else None


def _stage_s(sols: Sequence[Solution], stages: perf.Stages) -> dict:
    """`stage_s` of hook 15: `solve` is the adapter's solve time; `presolve` and `crossover` only where the HiGHS log
    reports them. A chain passes the solutions of its decision windows, summed (formulation 7.0.16 item 3)."""
    sec = stages.seconds
    return {"load": sec.get("load"), "ts": sec.get("ts"), "build": sec.get("build"),
            "solve": sum(s.solve_time_s for s in sols), "presolve": _reported_sum([s.presolve_s for s in sols]),
            "crossover": _reported_sum([s.crossover_s for s in sols]), "audit": sec.get("audit"), "write": sec.get("write")}


def _ignored_tables(case: Case) -> dict:
    """Reserve tables listed by a case with reserves off: neither read nor hashed, only named here (A2)."""
    listed = [n for n in case.config["tables"] if n in reserves.TABLES and n not in case.tables]
    return {"ignored_tables": listed} if listed else {}


def run_json(sv: Solved, health: HealthReport, fp: Fingerprint, stages: perf.Stages | None = None,
             sols: Sequence[Solution] | None = None) -> dict:
    c, sol = sv.case, sv.sol
    stages = stages or perf.Stages()
    comps = fp.components
    pooled = {"pool": pool.counts(c)} if c.formulation_version in F010_FORMULATIONS else {}
    return {
        "run_id": uuid.uuid4().hex, "fingerprint": str(fp), "fingerprint_sha256": fp.sha256, "valid": fp.valid,
        "case_id": c.case_id, "formulation_version": c.formulation_version, "schema_version": SCHEMA_VERSION,
        "git_commit": comps["git_commit"], "dirty_diff_hash": comps["dirty_diff_hash"], "solver": sol.solver_name,
        "solver_version": sol.solver_version, "solver_options": sol.options, "python": comps["python"],
        "packages": comps["packages"], "seed": c.seed, "timestamp": datetime.now(timezone.utc).isoformat(),
        "solve_time_s": sol.solve_time_s, "rows": sv.lp.n_rows, "cols": sv.lp.n_cols, "nnz": int(sv.lp.a.nnz),
        **_ignored_tables(c), **pooled, **({"warm_start": sol.warm} if sol.warm else {}),
        "status": sol.status, "excluded_links": list(c.excluded_links), "crossover_ran": sol.crossover_ran,
        "machine": perf.machine(sol.options.get("threads")), "stage_s": _stage_s(sols or [sol], stages),
        "iterations": {"simplex": sol.simplex_iterations, "ipm": sol.ipm_iterations, "crossover": sol.crossover_iterations},
        "stage_rss_mb": stages.rss_mb, "z_total_usd_yr": sv.z_total, "z0_usd_yr": sv.z0, "health": health.status, "scaling": comps["scaling"]}


def fingerprint_of(sv: Solved, health: HealthReport) -> Fingerprint:
    s = sv.lp.scaling
    basis_ok = sv.sol.basis_valid or sv.case.formulation_version not in F06_FORMULATIONS    # F-0.6: no basis = timing record
    return run_fingerprint(sv.case, sv.sol, {"k_p": s.k_p, "k_c": s.k_c, "s_obj": s.s_obj},
                           valid=health.audit.conditioning.worst != "fail" and basis_ok)


def output_tables(sv: Solved, health: HealthReport) -> dict[str, pd.DataFrame]:
    a = health.audit
    if sv.case.my is not None:
        return a.tables
    tables = {
        "dispatch": _dispatch(sv), "zone_hourly": duals.economic_table(sv, a.economics),
        "flows": _flows(sv, a.economics), "capacity": _capacity(sv), "duals_raw": a.raw_duals,
        "reduced_costs": a.reduced_costs, "rents": a.rents, "objective": a.objective, "binding": a.binding,
        "binding_bounds": a.binding_bounds, "annualization": sv.case.annualization, "storage": a.storage.hourly,
        "storage_closure": a.storage.closure, "curtailment": a.curtail_unserved["curtailment"],
        "unserved": a.curtail_unserved["unserved"], "health": health.checks}
    if a.price_setter is not None:
        tables |= {"price_setter": a.price_setter.table, "price_setter_summary": a.price_setter.summary,
                   "link_issues": a.price_setter.link_issues}
    if sv.case.ts is not None:
        tables |= ts.output_tables(sv.case)
    if a.link is not None:
        tables |= {"storage_link": a.link.storage_link, "soc_chron": a.link.soc_chron}
    if a.build_cert is not None:
        tables |= {"build_cert": a.build_cert.columns, "build_cert_summary": a.build_cert.summary}
    if a.build_range is not None:
        tables["build_range"] = a.build_range.table
    if a.prm is not None:
        tables |= {"capacity_price": a.prm.price, "capacity_mix": a.prm.mix}
    if sv.case.pool is not None:
        tables["pool_members"] = pool.members_table(sv.case.pool)
    if sv.case.reserves is not None:
        tables |= reserve_outputs.output_tables(sv)
        if a.price_setter is not None:
            tables["reserve_price_setter"] = a.price_setter.reserve
    if a.network is not None:
        tables["zone_hourly"] = tables["zone_hourly"].assign(**network.zone_hourly_columns(sv, a.network))
        tables |= {"angles": network.angles_table(sv, a.network), "islands": network.islands_table(sv.case, a.network)}
        if a.price_setter is not None:
            tables["price_setter_loop"] = a.price_setter.loop
    return tables


def write_outputs(out_dir: Path, sv: Solved, health: HealthReport, stages: perf.Stages | None = None,
                  fingerprint: Fingerprint | None = None, extra: dict | None = None,
                  meta_case: Case | None = None, sols: Sequence[Solution] | None = None) -> Fingerprint:
    """Write all output tables (CSV), conditioning.json, run.json, assumptions.md and health_report.md.
    The `write` stage of `run.json` covers the output tables (run.json cannot time its own write). A foresight chain
    passes its own `fingerprint` and the `extra` keys of `run.json` (formulation 7.0.11 items 9, 11), its whole case
    for `periods_meta.json` and the window solutions for `stage_s` (formulation 7.0.16 items 2, 3)."""
    stages = stages or perf.Stages()
    out_dir.mkdir(parents=True, exist_ok=True)
    with stages.stage("write"):
        tables = output_tables(sv, health)
        for name, table in tables.items():
            write_csv(table, out_dir / f"{name}.csv")
    fp = fingerprint or fingerprint_of(sv, health)
    run = run_json(sv, health, fp, stages, sols) | (extra or {})
    if sv.case.reserves is not None and sv.case.reserves.tiebreak_eps and "objective" in tables:
        run["z_net_usd_yr"] = run["z_total_usd_yr"] - reserve_outputs.tiebreak_total(tables["objective"])
    run["price_range"] = price_range(tables.get("price_setter"), tables.get("reserve_price_setter"))
    (out_dir / "run.json").write_text(json.dumps(run, indent=2, default=str))
    if sv.case.ts is not None:
        (out_dir / "periods_meta.json").write_text(ts.meta_json(meta_case or sv.case))
    (out_dir / "conditioning.json").write_text(json.dumps(
        {"metrics": health.audit.conditioning.metrics, "status": health.audit.conditioning.status}, indent=2, default=str))
    (out_dir / "assumptions.md").write_text(assumptions.assumptions_book(sv.case, run["run_id"], run["fingerprint"]))
    (out_dir / "health_report.md").write_text(health.to_markdown(sv.case.case_id, sv.case.prm is not None))
    return fp


def run_case(case_dir: str | Path, out_dir: str | Path, warm: WarmSource | None = None
             ) -> tuple[Solved, HealthReport, Fingerprint]:
    """Load, solve, audit and write one case, starting the main solve from the stored basis `warm` if given. Under
    `my.foresight = myopic | rolling` the run is a chain of window LPs (formulation 7.0.11): the returned solve is the last
    window's, the health report and the fingerprint are the chain's, and `warm` is only recorded as not used."""
    stages = perf.Stages()
    with stages.stage("load"):
        case = load_case(case_dir)
    stages.seconds["ts"] = case.ts_seconds
    stages.seconds["load"] -= case.ts_seconds
    if case.my is not None and case.my.cfg.foresight != "perfect":
        from .multiyear import chain_io     # imports this module
        return chain_io.run_foresight(case, Path(out_dir), stages, warm_asked=warm is not None)
    sv = solve_case(case, stages=stages, warm=warm)
    with stages.stage("audit"):
        health = health_report(sv)
    return sv, health, write_outputs(Path(out_dir), sv, health, stages)
