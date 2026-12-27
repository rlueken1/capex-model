"""Multi-year audit: each model year is read as a single-year solve (duals / omega_y) and runs the Gate 1-6 hooks
(formulation 7.0.6-7.0.7); whole-LP checks, the `my.*` checks, certificates and ranges run on the multi-year solve."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .. import model, pool, run
from ..audit import conditioning as cond
from ..audit import duals, report
from ..audit.build_range import build_ranges
from ..audit.duality import duality_report
from ..audit.solved import Solved
from ..data import build_range_mode
from . import health, tables, ts_audit
from .prm import multi_prm
from .cert import build_certificates
from .data import BUILD_BLOCKS
from .lp import year_index
from .recompute import Recomputed, recompute
from .rents import Rents, rents

# per-year checks that do not hold on one year of a multi-year solve (replaced by whole-LP or `my.*` checks)
NOT_PER_YEAR = ("strong_duality", "comp_slack", "dual_sign", "zero_profit", "storage_reduced_costs", "decomposition",
                "prm.zero_profit", "capacity_price.unexplained")
STATUS_RANK = {"fail": 3, "warn": 2, "skipped": 1}      # worst of several years or windows; `pass` ranks 0 (7.0.16 item 6)


@dataclass(frozen=True)
class MultiAudit:
    conditioning: cond.Conditioning
    tables: dict[str, pd.DataFrame]
    objectives: tuple[pd.DataFrame, ...] = ()     # the single-year objective table of every model year (no investment)
    rent: Rents | None = None                     # rents per year and per vintage (None for the evaluation LP)


def year_view(sv: Solved, k: int) -> Solved:
    """Year k as a single-year solve: build columns hold the capacity new in year k, duals are undiscounted."""
    my = sv.case.my
    case, n, omega = my.cases[k], len(my.cfg.years), my.omega[k]
    lp = model.build_lp(case, sv.lp.scaling)
    cmap = year_index(lp.cols, sv.lp.cols, lp.n_cols, n, k)
    rmap = year_index(lp.rows, sv.lp.rows, lp.n_rows, n, k)
    x, y, s = sv.sol.x[cmap], sv.sol.row_dual[rmap] / omega, sv.sol.col_dual[cmap] / omega
    reduced = lp.c - lp.a.T @ y
    for name in BUILD_BLOCKS:
        b, blk = my.builds[name], lp.cols[name]
        blk.view(x)[:] = (b.survival[:, :, k] * sv.lp.cols[name].view(sv.sol.x)).sum(axis=1)
        blk.view(s)[:] = blk.view(reduced)
    sol = replace(sv.sol, x=x, col_dual=s, row_dual=y, row_activity=lp.a @ x, objective=float(lp.c @ x))
    return Solved(case, lp, sol)


def _year_audit(sv: Solved) -> tuple[report.Audit, pd.DataFrame]:
    audit = report.run_audit(sv, whole_lp=False)
    checks = report.health_checks(sv, audit)
    skip = checks["check_id"].isin(NOT_PER_YEAR) | (checks["family"] == "conditioning")
    skip |= checks["check_id"].str.startswith("ts.")    # the `ts` family is judged on the source data: `_ts_checks`
    return audit, checks[~skip]


def _worst(checks: list[pd.DataFrame], years: tuple[int, ...]) -> pd.DataFrame:
    """One row per check_id: the worst status, then the largest value, over years; the detail names that year (7.0.13 item 5)."""
    table = pd.concat([c.assign(year=y) for c, y in zip(checks, years)], ignore_index=True)
    order = list(dict.fromkeys(table["check_id"]))
    table["rank"] = table["status"].map(STATUS_RANK).fillna(0)
    top = table.sort_values(["rank", "value"], ascending=False, kind="stable").drop_duplicates("check_id")
    top = top.set_index("check_id").loc[order].reset_index()
    top["detail"] = top["detail"] + "; worst year " + top["year"].astype(str)
    return top.drop(columns=["rank", "year"])


def _interyear_rows(sv: Solved) -> int:
    """Check (f): rows other than `cap_acc` / `st_dur_*` that couple two years or touch a build column."""
    year_of, build = np.full(sv.lp.n_cols, -1), np.zeros(sv.lp.n_cols, bool)
    for name, b in sv.lp.cols.items():
        sl = slice(b.offset, b.offset + b.size)
        if name in BUILD_BLOCKS:
            build[sl] = True
        elif "year" in b.dims:
            year_of[sl] = b.members(np.indices(b.shape)[b.dims.index("year")])
    a = sv.lp.a.tocoo()
    exempt = np.zeros(sv.lp.n_rows, bool)
    for name in ("cap_acc", "st_dur_lo", "st_dur_hi"):
        if name in sv.lp.rows:
            exempt[sv.lp.rows[name].offset:sv.lp.rows[name].offset + sv.lp.rows[name].size] = True
    use = ~exempt[a.row]
    bad = np.zeros(sv.lp.n_rows, bool)
    bad[a.row[use & build[a.col]]] = sv.case.my.accounted
    dated = use & (year_of[a.col] >= 0)
    span = pd.Series(year_of[a.col][dated]).groupby(a.row[dated]).nunique()
    bad[span[span > 1].index.to_numpy(int)] = True
    return int(bad.sum())


def _whole_checks(sv: Solved, conditioning: cond.Conditioning, fit: ts_audit.FitByYear | None) -> list[dict]:
    d, tol = duality_report(sv), sv.case.tolerances
    return [report._check("strong_duality", "strong_duality", d.rel_gap, tol.strong_duality_rel,
                          f"primal {d.z_primal_usd:.6f} dual {d.z_dual_usd:.6f} $ (excl. Z0)"),
            report._check("comp_slack", "comp_slack", d.comp_slack, tol.comp_slack_scaled),
            report._check("dual_sign", "dual_sign", d.sign_violation, tol.dual_sign_scaled),
            report._check("storage.no_interyear", "storage", _interyear_rows(sv), 0, "rows coupling two model years"),
            *report._conditioning_checks(conditioning), *_ts_checks(sv, fit)]


def _ts_checks(sv: Solved, fit: ts_audit.FitByYear | None) -> list[dict]:
    """The `ts` family (7.0.12 item 5): of the shared periods, or under `my.ts = per_year` the worst year of every
    check and `my.ts_year`."""
    if sv.case.ts is None:
        return []
    if not sv.case.my.cfg.per_year:
        return ts_audit.shared_checks(sv, fit)
    return [*_worst(ts_audit.year_checks(sv), sv.case.my.cfg.years).to_dict("records"), ts_audit.ts_year_check(sv)]


def _stack(frames: list[pd.DataFrame], years: tuple[int, ...]) -> pd.DataFrame:
    return pd.concat([f.assign(year=y) for f, y in zip(frames, years)], ignore_index=True)


def _year_tables(sv: Solved, views: list[Solved], audits: list[report.Audit], rent: Rents) -> dict[str, pd.DataFrame]:
    """The single-year output tables of every model year, stacked with the key column `year`, and the `my.*` tables."""
    years = sv.case.my.cfg.years
    per_year = [run.output_tables(v, report.HealthReport(checks=pd.DataFrame(), audit=a)) for v, a in zip(views, audits)]
    cost = tables.investment(sv.case.my, {name: sv.var(name) for name in BUILD_BLOCKS})
    builds = tables.builds(sv, rent)
    for k, (view, t) in enumerate(zip(views, per_year)):
        t["rents"], t["capacity"] = tables.year_columns(sv, view, k, t["rents"], t["capacity"], builds, cost)
    skip = ("annualization", "health", "duals_raw", "reduced_costs", "binding_bounds", "objective", "capacity_price",
            "pool_members")
    out = {name: _stack([t[name] for t in per_year], years) for name in per_year[0]
           if name not in skip and not (views[0].case.ts is not None and name in run.ts.output_tables(views[0].case))}
    objectives = [a.objective for a in audits]
    return out | {"builds": builds, "capacity_by_year": tables.capacity_by_year(sv), "existing_by_year": sv.case.my.existing,
                  "objective": tables.objective(sv.case, objectives, cost),
                  "pv_cost_by_year": tables.pv_cost(sv.case.my, objectives, cost)}


def _my_checks(sv: Solved, own: Recomputed, rent: Rents, out: dict[str, pd.DataFrame], ratio: float) -> list[dict]:
    return [health.weights(sv, own), health.omega(sv, own, out["builds"]),
            health.capacity(sv, out["builds"], out["capacity_by_year"]),
            health.zero_profit(sv, own, rent, out["builds"]),
            health.decomposition(sv, out["pv_cost_by_year"], out["objective"]),
            health.omega_ratio(ratio), *health.tech_life_span(sv)]


def _per_year_unexplained(checks: pd.DataFrame, audits: list[report.Audit], years: tuple[int, ...]) -> pd.DataFrame:
    """UNEXPLAINED is also reported per year (formulation 7.0.13 item 5)."""
    counts = [f"{y}: {a.price_setter.unexplained}" for a, y in zip(audits, years) if a.price_setter is not None]
    row = checks["check_id"] == "price_setter.unexplained"
    checks.loc[row, "detail"] = checks.loc[row, "detail"] + f"; per year {', '.join(counts)}"
    return checks


def health_report(sv: Solved) -> report.HealthReport:
    """Audit and health checks of a multi-year solve; one health row per check_id."""
    my = sv.case.my
    years = my.cfg.years
    views = [year_view(sv, k) for k in range(len(years))]
    results = [_year_audit(v) for v in views]
    audits = [a for a, _ in results]
    balance = max(float(np.abs(a.balance_residual).max(initial=0.0)) for a in audits)
    conditioning = cond.conditioning_report(sv, balance)
    ratio = float(my.omega.max() / my.omega.min())
    conditioning.metrics["omega_ratio"] = ratio
    own = recompute(sv.case)
    rent = rents(sv, views, own)
    cert = build_certificates(sv, views, own, rent)
    ranges = build_ranges(sv) if build_range_mode(sv.case.switches.get("audit.build_range")) else None
    out = _year_tables(sv, views, audits, rent)
    worst = _per_year_unexplained(_worst([c for _, c in results], years), audits, years)
    fit = ts_audit.fit_by_year(sv.case)
    whole = [*_whole_checks(sv, conditioning, fit), *_my_checks(sv, own, rent, out, ratio), *cert.checks, *report.run_checks(sv, out["objective"]),
             *(ranges.checks if ranges else [])]
    if sv.case.prm is not None:
        capacity = multi_prm(sv, views, audits, own, rent, out["builds"])
        out["capacity_price"] = capacity.price
        rows = report.prm_checks(0.0, capacity.zero_profit, capacity.price)
        whole += [r for r in rows if r["check_id"] in NOT_PER_YEAR]           # prm.recompute is per year
    checks = report._skip_without_basis(sv, pd.concat([worst, pd.DataFrame(whole)], ignore_index=True))
    if sv.case.ts is not None:
        out |= run.ts.output_tables(sv.case)
    if fit is not None:
        out["ts_fit_by_year"] = fit.table
    if sv.case.pool is not None:
        out["pool_members"] = pool.members_table(sv.case.pool)
    if ranges:
        out["build_range"] = ranges.table
    out |= {"duals_raw": duals.raw_duals(sv), "reduced_costs": duals.reduced_costs(sv),
            "binding_bounds": duals.binding_bounds(sv), "annualization": sv.case.annualization,
            "build_cert": cert.columns, "build_cert_summary": cert.summary, "health": checks}
    return report.HealthReport(checks=checks, audit=MultiAudit(conditioning, out, tuple(a.objective for a in audits), rent))


def evaluation_report(sv: Solved) -> report.HealthReport:
    """Audit of the evaluation LP (formulation 7.0.11 item 4 ii): every build column is fixed at its case cost, so no
    zero-profit condition, certificate or build range applies; the dispatch checks per year, the whole-LP checks and
    the objective accounting remain. Tables: `objective`, `pv_cost_by_year`, `health`."""
    my = sv.case.my
    years = my.cfg.years
    views = [year_view(sv, k) for k in range(len(years))]
    results = [_year_audit(v) for v in views]
    audits = [a for a, _ in results]
    balance = max(float(np.abs(a.balance_residual).max(initial=0.0)) for a in audits)
    conditioning = cond.conditioning_report(sv, balance)
    cost = tables.investment(my, {name: sv.var(name) for name in BUILD_BLOCKS})
    objectives = [a.objective for a in audits]
    out = {"objective": tables.objective(sv.case, objectives, cost), "pv_cost_by_year": tables.pv_cost(my, objectives, cost)}
    own = recompute(sv.case)
    whole = [*_whole_checks(sv, conditioning, ts_audit.fit_by_year(sv.case)), health.weights(sv, own),
             health.decomposition(sv, out["pv_cost_by_year"], out["objective"]), *report.run_checks(sv, out["objective"])]
    worst = _per_year_unexplained(_worst([c for _, c in results], years), audits, years)
    checks = report._skip_without_basis(sv, pd.concat([worst, pd.DataFrame(whole)], ignore_index=True))
    return report.HealthReport(checks=checks, audit=MultiAudit(conditioning, out | {"health": checks}, tuple(objectives)))
