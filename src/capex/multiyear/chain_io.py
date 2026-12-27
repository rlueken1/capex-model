"""Run and write a foresight chain (formulation 7.0.11 item 9): the chain at the top level of the output directory, the
full Gate 7 output set of every window LP under `windows/`, and the non-canonical `run.json` additions (hook 18)."""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from .. import perf, run
from ..audit.fingerprint import Fingerprint
from ..audit.report import HealthReport
from ..audit.solved import Solved
from ..data import Case
from ..warm import cold_record
from .audit import MultiAudit
from .chain import Totals, chain_tables, partial_tables, totals
from .chain_health import chain_checks, stopped_checks
from .foresight import Chain, WindowRun, chain_fingerprint, run_chain

EVALUATION_TABLES = ("objective", "pv_cost_by_year", "health")
STAGES = ("build", "solve", "audit")


def _window_print(w: WindowRun) -> Fingerprint:
    """The window fingerprint with the components and validity of the window's own solve."""
    return replace(run.fingerprint_of(w.solved, w.health), sha256=w.fingerprint)


def _write_windows(out_dir: Path, chain: Chain) -> list[Fingerprint]:
    """`windows/w01 ... wJ*`, `windows/pf` and `windows/eval` (the last two with my.regret = on, J* > 1)."""
    prints = []
    for w in chain.windows:
        prints.append(_window_print(w))
        run.write_outputs(out_dir / "windows" / f"w{w.window.index:02d}", w.solved, w.health, w.stages, prints[-1])
    if chain.pf is not None:
        run.write_outputs(out_dir / "windows" / "pf", *chain.pf)
        target = out_dir / "windows" / "eval"
        target.mkdir(parents=True, exist_ok=True)
        for name in EVALUATION_TABLES:
            chain.evaluation[1].audit.tables[name].to_csv(target / f"{name}.csv", index=False)
    return prints


def _window_record(w: WindowRun) -> dict:
    sol, lp = w.solved.sol, w.solved.lp
    return {"window": w.window.index, "years": list(w.window.years), "decided": list(w.decided), "rows": lp.n_rows,
            "cols": lp.n_cols, "nnz": int(lp.a.nnz), "status": str(sol.status), "solve_time_s": sol.solve_time_s,
            "stage_s": {k: w.stages.seconds.get(k) for k in STAGES},
            "iterations": {"simplex": sol.simplex_iterations, "ipm": sol.ipm_iterations, "crossover": sol.crossover_iterations},
            "z_window_usd": w.solved.z_lp, "health": w.health.status}


def _run_extra(chain: Chain, total: Totals | None) -> dict:
    """`run.json` additions: per-window records, the window and input fingerprints, the chain totals."""
    cfg = chain.case.my.cfg
    solves = [w.solved for w in chain.windows] + [r[0] for r in (chain.pf, chain.evaluation) if r is not None]
    extra = {"foresight": cfg.foresight, "foresight_window": cfg.window, "regret": cfg.regret,
             "windows": [_window_record(w) for w in chain.windows],
             "window_fingerprints": [w.fingerprint for w in chain.windows], "input_fingerprint": chain.input_fingerprint,
             "solve_time_s": sum(s.sol.solve_time_s for s in solves), "z0_usd_yr": chain.case.my.z0}
    if total is None:
        return extra | {"status": f"stopped: my.window_feasible, window {chain.stopped.window.index}", "z_total_usd_yr": None}
    return extra | {"z_total_usd_yr": total.z_chain + chain.case.my.z0, "z_chain_usd": total.z_chain, "z_pf_usd": total.z_pf,
                    "z_eval_usd": total.z_eval, "regret_usd": None if total.z_pf is None else total.net[1] - total.net[2]}


def _stages(chain: Chain, stages: perf.Stages) -> perf.Stages:
    """The run's stage clock with the window stages summed."""
    for name in STAGES:
        stages.seconds[name] = sum(w.stages.seconds.get(name, 0.0) for w in chain.windows)
        stages.rss_mb[name] = max((w.stages.rss_mb.get(name, perf.NAN) for w in chain.windows), default=perf.NAN)
    return stages


def _worst_conditioning(chain: Chain):
    rank = {"fail": 2, "warn": 1}
    return max((w.health.audit.conditioning for w in chain.windows), key=lambda c: rank.get(c.worst, 0))


def _top_level(out_dir: Path, chain: Chain, checks, tables: dict, total: Totals | None, prints: list[Fingerprint],
               stages: perf.Stages, warm_asked: bool) -> tuple[Solved, HealthReport, Fingerprint]:
    last = chain.windows[-1]
    health = HealthReport(checks=checks, audit=MultiAudit(_worst_conditioning(chain), tables | {"health": checks}))
    regret_failed = ((checks["check_id"] == "my.regret_runs") & (checks["status"] == "fail")).any()
    fp = replace(prints[-1], sha256=chain_fingerprint(chain), valid=all(p.valid for p in prints) and not regret_failed)
    unused = {"warm_start": cold_record(last.solved.lp, "foresight chain")} if warm_asked else {}      # 7.3.16 D.2 item 3
    run.write_outputs(out_dir, last.solved, health, _stages(chain, stages), fp, _run_extra(chain, total) | unused,
                      meta_case=chain.case, sols=[w.solved.sol for w in chain.windows])
    return last.solved, health, fp


def run_foresight(case: Case, out_dir: Path, stages: perf.Stages, warm_asked: bool = False) -> tuple[Solved, HealthReport, Fingerprint]:
    """Solve the chain and write its outputs; returns the last solved window, the chain health and the chain fingerprint.
    A chain stopped by the item 6 precheck keeps the finished windows and reports the failing `my.window_feasible` row."""
    chain = run_chain(case)
    prints = _write_windows(out_dir, chain)
    if chain.stopped is not None:
        return _top_level(out_dir, chain, stopped_checks(chain), partial_tables(chain), None, prints, stages, warm_asked)
    total = totals(chain)
    checks = chain_checks(chain, total, chain_fingerprint(chain))
    return _top_level(out_dir, chain, checks, chain_tables(chain, total), total, prints, stages, warm_asked)
