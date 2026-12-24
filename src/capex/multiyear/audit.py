"""Multi-year audit: each model year is read as a single-year solve (duals / omega_y) and runs the Gate 1-6 hooks
(formulation 7.0.6-7.0.7); whole-LP checks run on the multi-year solve. The `my.*` checks (a)-(e) are G7-4b."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .. import econ, model, run
from ..audit import conditioning as cond
from ..audit import duals, report
from ..audit.duality import duality_report
from ..audit.solved import Solved
from .data import BUILD_BLOCKS
from .lp import CAP_BLOCKS, year_index

# per-year checks that do not hold on one year of a multi-year solve (replaced by whole-LP or `my.*` checks)
NOT_PER_YEAR = ("strong_duality", "comp_slack", "dual_sign", "zero_profit", "storage_reduced_costs", "decomposition")
RENT_DROP = ["cfix", "fixed_cost", "profit", "build_status", "excess_rent", "zero_profit_ok", "rent_note"]


@dataclass(frozen=True)
class MultiAudit:
    conditioning: cond.Conditioning
    tables: dict[str, pd.DataFrame]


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
    audit = report.run_audit(sv, certificates=False)
    checks = report.health_checks(sv, audit)
    skip = checks["check_id"].isin(NOT_PER_YEAR) | (checks["family"] == "conditioning")
    skip |= checks["check_id"].str.startswith("ts.")    # data copy of the shared periods: once, on the base case
    return audit, checks[~skip]


def _worst(checks: list[pd.DataFrame], years: tuple[int, ...]) -> pd.DataFrame:
    """One row per check_id: the worst status, then the largest value, over years; the detail names that year (7.0.11 item 5)."""
    table = pd.concat([c.assign(year=y) for c, y in zip(checks, years)], ignore_index=True)
    order = list(dict.fromkeys(table["check_id"]))
    table["rank"] = table["status"].map({"fail": 2, "warn": 1}).fillna(0)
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
            year_of[sl] = np.indices(b.shape)[b.dims.index("year")].ravel()
    a = sv.lp.a.tocoo()
    exempt = np.zeros(sv.lp.n_rows, bool)
    for name in ("cap_acc", "st_dur_lo", "st_dur_hi"):
        if name in sv.lp.rows:
            exempt[sv.lp.rows[name].offset:sv.lp.rows[name].offset + sv.lp.rows[name].size] = True
    use = ~exempt[a.row]
    bad = np.zeros(sv.lp.n_rows, bool)
    bad[a.row[use & build[a.col]]] = len(sv.case.my.cfg.years) > 1
    dated = use & (year_of[a.col] >= 0)
    span = pd.Series(year_of[a.col][dated]).groupby(a.row[dated]).nunique()
    bad[span[span > 1].index.to_numpy(int)] = True
    return int(bad.sum())


def _whole_checks(sv: Solved, conditioning: cond.Conditioning) -> list[dict]:
    d, tol = duality_report(sv), sv.case.tolerances
    return [report._check("strong_duality", "strong_duality", d.rel_gap, tol.strong_duality_rel,
                          f"primal {d.z_primal_usd:.6f} dual {d.z_dual_usd:.6f} $ (excl. Z0)"),
            report._check("comp_slack", "comp_slack", d.comp_slack, tol.comp_slack_scaled),
            report._check("dual_sign", "dual_sign", d.sign_violation, tol.dual_sign_scaled),
            report._check("storage.no_interyear", "storage", _interyear_rows(sv), 0, "rows coupling two model years"),
            *report._conditioning_checks(conditioning),
            *(report.ts_checks(Solved(sv.case, sv.lp, sv.sol)) if sv.case.ts is not None else [])]


def _stack(frames: list[pd.DataFrame], years: tuple[int, ...]) -> pd.DataFrame:
    return pd.concat([f.assign(year=y) for f, y in zip(frames, years)], ignore_index=True)


def _rent_by_year(audits: list[report.Audit], block: str, ids: tuple) -> np.ndarray:
    """R_{r,y} (x), R^P (xP) or R^E (xE) over (resources, years), undiscounted."""
    column = {"x": "rent_cap_usd_mw_yr", "xP": "rent_pwr", "xE": "rent_en"}[block]
    return np.stack([a.rents.set_index("resource_id")[column].reindex(ids).to_numpy(float) for a in audits], axis=1)


def _builds_table(sv: Solved, audits: list[report.Audit]) -> pd.DataFrame:
    """builds.csv: one row per candidate build column (data-schema 5)."""
    my, case = sv.case.my, sv.case
    frames = []
    for name in BUILD_BLOCKS:
        b, unit = my.builds[name], case.gen if name == "x" else case.storage
        x, rent = sv.var(name), _rent_by_year(audits, name, b.ids)
        pv_rent = np.einsum("y,rvy,ry->rv", my.omega, b.survival.astype(float), rent)
        tol = np.maximum(case.tolerances.tol_q_abs_mw, case.tolerances.tol_q_rel * x)
        status = np.where(x <= tol, "at_zero", np.where(x >= b.xmax - tol, "at_max", "interior"))
        diff = pv_rent - b.cost
        gap = np.where(status == "interior", np.abs(diff), np.maximum(np.where(status == "at_zero", diff, -diff), 0.0))
        gap = gap / np.maximum(np.abs(b.cost), 1.0) if name == "x" else np.full(x.shape, np.nan)
        for i in np.flatnonzero(b.candidate):
            frames.append(pd.DataFrame({
                "resource_id": b.ids[i], "vintage": my.cfg.years, "column": name, "zone": case.zones[unit.zone[i]],
                "tech": unit.tech[i], "x": x[i], "x_max": b.xmax[i], "status": status[i], "ann_usd": b.ann[i],
                "pva": b.pva[i], "fom_usd": b.fom[i], "omega_life": b.omega_life[i], "c_pv_usd": b.cost[i],
                "life_econ_yr": b.life_econ[i], "life_tech_yr": b.life_tech[i], "pv_rent_usd": pv_rent[i],
                "zero_profit_gap_rel": gap[i]}))
    columns = ["resource_id", "vintage", "column", "zone", "tech", "x", "x_max", "status", "ann_usd", "pva", "fom_usd",
               "omega_life", "c_pv_usd", "life_econ_yr", "life_tech_yr", "pv_rent_usd", "zero_profit_gap_rel"]
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=columns)


def _capacity_by_year(sv: Solved) -> pd.DataFrame:
    my, frames = sv.case.my, []
    for name in BUILD_BLOCKS:
        b = my.builds[name]
        x = sv.var(name)
        new = np.einsum("rvy,rv->ry", b.survival.astype(float), x)
        total = b.k0 + new
        if CAP_BLOCKS[name] in sv.lp.cols:
            total[b.candidate] = sv.var(CAP_BLOCKS[name])
        for i, rid in enumerate(b.ids):
            alive = [" ".join(str(v) for v, s, q in zip(my.cfg.years, b.survival[i, :, k], x[i]) if s and q > 0)
                     for k in range(len(my.cfg.years))]
            frames.append(pd.DataFrame({"resource_id": rid, "year": my.cfg.years, "column": name, "existing": b.k0[i],
                                        "new": total[i] - b.k0[i], "total": total[i], "alive_vintages": alive}))
    return pd.concat(frames, ignore_index=True)


def _investment(sv: Solved) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(inv, inv PV, fom, fom PV) per model year: annuities in the calendar years they are paid, FOM while alive."""
    my = sv.case.my
    cfg, out = my.cfg, np.zeros((4, len(my.cfg.years)))
    for name in BUILD_BLOCKS:
        b, x = my.builds[name], sv.var(name)
        for i, j in zip(*np.nonzero(x * (b.ann + b.fom))):
            v = cfg.years[j]
            for k, (start, span) in enumerate(zip(cfg.years, my.spans)):
                first = max(start, v)
                paid = int(min(start + span, v + b.life_econ[i]) - first)
                if paid > 0:
                    out[0, k] += b.ann[i, j] * x[i, j] * paid
                    out[1, k] += b.ann[i, j] * x[i, j] * econ.pv_factor(cfg.rho, first, paid, cfg.years[0])
                if b.survival[i, j, k]:
                    out[2, k] += b.fom[i, j] * x[i, j] * my.spans[k]
                    out[3, k] += b.fom[i, j] * x[i, j] * my.omega[k]
    return out[0], out[1], out[2], out[3]


def _pv_cost(sv: Solved, audits: list[report.Audit]) -> pd.DataFrame:
    """pv_cost_by_year.csv: components by model year, plus the total row (= Z incl. PV Z0)."""
    my = sv.case.my
    inv, inv_pv, fom, fom_pv = _investment(sv)
    rows = []
    for k, year in enumerate(my.cfg.years):
        annual = audits[k].objective.groupby("component")["value_usd_yr"].sum()
        parts = {"inv": (inv[k], inv_pv[k]), "fom": (fom[k], fom_pv[k])}
        parts |= {name: (annual.get(src, 0.0) * my.spans[k], annual.get(src, 0.0) * my.omega[k])
                  for name, src in (("var", "Z_var"), ("use", "Z_use"), ("z0", "Z0"))}
        rows += [{"year": year, "component": c, "undiscounted_usd": u, "pv_usd": p, "omega": my.omega[k]}
                 for c, (u, p) in parts.items()]
    table = pd.DataFrame(rows)
    total = {"year": "", "component": "total", "undiscounted_usd": table["undiscounted_usd"].sum(),
             "pv_usd": table["pv_usd"].sum(), "omega": np.nan}
    return pd.concat([table, pd.DataFrame([total])], ignore_index=True)


def _year_tables(views: list[Solved], audits: list[report.Audit], years: tuple[int, ...]) -> dict[str, pd.DataFrame]:
    """The single-year output tables of every model year, stacked with the key column `year`."""
    per_year = [run.output_tables(v, report.HealthReport(checks=pd.DataFrame(), audit=a)) for v, a in zip(views, audits)]
    skip = ("annualization", "health", "duals_raw", "reduced_costs", "binding", "binding_bounds", "objective", "capacity")
    out = {name: _stack([t[name] for t in per_year], years) for name in per_year[0]
           if name not in skip and not (views[0].case.ts is not None and name in run.ts.output_tables(views[0].case))}
    out["rents"] = out["rents"].drop(columns=RENT_DROP)
    out["capacity"] = _stack([t["capacity"].drop(columns=["at_xmax", "x_reduced_cost_usd_mw_yr"]) for t in per_year], years)
    out["objective"] = _stack([a.objective for a in audits], years)
    return out


def health_report(sv: Solved) -> report.HealthReport:
    """Audit and health checks of a multi-year solve; one health row per check_id."""
    my = sv.case.my
    years = my.cfg.years
    views = [year_view(sv, k) for k in range(len(years))]
    results = [_year_audit(v) for v in views]
    audits = [a for a, _ in results]
    balance = max(float(np.abs(a.balance_residual).max(initial=0.0)) for a in audits)
    conditioning = cond.conditioning_report(sv, balance)
    checks = pd.concat([_worst([c for _, c in results], years), pd.DataFrame(_whole_checks(sv, conditioning))],
                       ignore_index=True)
    tables = _year_tables(views, audits, years)
    tables["objective"] = tables["objective"].assign(
        pv_usd=tables["objective"]["value_usd_yr"] * tables["objective"]["year"].map(dict(zip(years, my.omega))))
    if sv.case.ts is not None:
        tables |= run.ts.output_tables(sv.case)
    tables |= {"duals_raw": duals.raw_duals(sv), "reduced_costs": duals.reduced_costs(sv),
               "annualization": sv.case.annualization, "builds": _builds_table(sv, audits),
               "capacity_by_year": _capacity_by_year(sv), "existing_by_year": my.existing,
               "pv_cost_by_year": _pv_cost(sv, audits), "health": checks}
    return report.HealthReport(checks=checks, audit=MultiAudit(conditioning, tables))
