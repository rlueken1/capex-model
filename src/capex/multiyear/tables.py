"""Multi-year output tables (data-schema 5): builds by vintage, capacity and PV cost by year, objective."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .. import econ
from ..audit.prm import capacity_revenue
from ..audit.solved import Solved
from .cert import fixed_status
from .data import BUILD_BLOCKS
from .lp import CAP_BLOCKS
from .rents import Rents

BUILD_COLUMNS = ["resource_id", "vintage", "column", "zone", "tech", "x", "x_max", "status", "ann_usd", "pva", "fom_usd",
                 "omega_life", "c_pv_usd", "life_econ_yr", "life_tech_yr", "pv_rent_usd", "zero_profit_gap_rel"]


def _gap(status: np.ndarray, diff: np.ndarray, cost: np.ndarray, fixed: np.ndarray) -> np.ndarray:
    """Relative zero-profit violation of rent - cost: two-sided when interior, one-sided at a bound, 0 if fixed at 0."""
    gap = np.where(status == "interior", np.abs(diff), np.maximum(np.where(status == "at_zero", diff, -diff), 0.0))
    return np.where(fixed, 0.0, gap / np.maximum(np.abs(cost), 1.0))


def builds(sv: Solved, rent: Rents) -> pd.DataFrame:
    """builds.csv: one row per candidate build column."""
    my, case, frames = sv.case.my, sv.case, []
    for name in BUILD_BLOCKS:
        b, unit = my.builds[name], case.gen if name == "x" else case.storage
        x = sv.var(name)
        diff = rent.effective[name] - b.cost
        status = fixed_status(x, b.xmax, diff > 0)
        tol = np.maximum(case.tolerances.tol_q_abs_mw, case.tolerances.tol_q_rel * x)
        status = np.where((status == "interior") & (x <= tol), "at_zero", status)
        gap = _gap(status, diff, b.cost, b.xmax <= tol)
        for i in np.flatnonzero(b.candidate):
            frames.append(pd.DataFrame({
                "resource_id": b.ids[i], "vintage": my.cfg.years, "column": name, "zone": case.zones[unit.zone[i]],
                "tech": unit.tech[i], "x": x[i], "x_max": b.xmax[i], "status": status[i], "ann_usd": b.ann[i],
                "pva": b.pva[i], "fom_usd": b.fom[i], "omega_life": b.omega_life[i], "c_pv_usd": b.cost[i],
                "life_econ_yr": b.life_econ[i], "life_tech_yr": b.life_tech[i], "pv_rent_usd": rent.pv[name][i],
                "zero_profit_gap_rel": gap[i]}))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=BUILD_COLUMNS)


def capacity_by_year(sv: Solved) -> pd.DataFrame:
    my, frames = sv.case.my, []
    for name in BUILD_BLOCKS:
        b = my.builds[name]
        x = sv.var(name)
        total = b.k0 + np.einsum("rvy,rv->ry", b.survival.astype(float), x)
        if CAP_BLOCKS[name] in sv.lp.cols:
            total[b.candidate] = sv.var(CAP_BLOCKS[name])
        for i, rid in enumerate(b.ids):
            alive = [" ".join(str(v) for v, s, q in zip(my.cfg.years, b.survival[i, :, k], x[i]) if s and q > 0)
                     for k in range(len(my.cfg.years))]
            frames.append(pd.DataFrame({"resource_id": rid, "year": my.cfg.years, "column": name, "existing": b.k0[i],
                                        "new": total[i] - b.k0[i], "total": total[i], "alive_vintages": alive}))
    return pd.concat(frames, ignore_index=True)


@dataclass(frozen=True)
class Investment:
    """Fixed cost of the builds per family, over (resources, years)."""
    annual: dict[str, np.ndarray]     # annuities + FOM paid in the model year y_k itself
    inv: dict[str, np.ndarray]        # annuities paid over the span, undiscounted and PV
    inv_pv: dict[str, np.ndarray]
    fom: dict[str, np.ndarray]        # FOM over the span, undiscounted and PV
    fom_pv: dict[str, np.ndarray]


def investment(sv: Solved) -> Investment:
    """Annuities in the calendar years they are paid, FOM while the unit is alive."""
    my = sv.case.my
    cfg = my.cfg
    out = Investment({}, {}, {}, {}, {})
    for name in BUILD_BLOCKS:
        b, x = my.builds[name], sv.var(name)
        annual, inv, inv_pv, fom, fom_pv = (np.zeros(b.k0.shape) for _ in range(5))
        for i, j in zip(*np.nonzero(x * (b.ann + b.fom))):
            v, ann, om = cfg.years[j], b.ann[i, j] * x[i, j], b.fom[i, j] * x[i, j]
            for k, (start, span) in enumerate(zip(cfg.years, my.spans)):
                first = max(start, v)
                paid = int(min(start + span, v + b.life_econ[i]) - first)
                if paid > 0:
                    inv[i, k] += ann * paid
                    inv_pv[i, k] += ann * econ.pv_factor(cfg.rho, first, paid, cfg.years[0])
                if v <= start < v + b.life_econ[i]:
                    annual[i, k] += ann
                if b.survival[i, j, k]:
                    annual[i, k] += om
                    fom[i, k] += om * my.spans[k] if om else 0.0
                    fom_pv[i, k] += om * my.omega[k]
        for store, value in zip((out.annual, out.inv, out.inv_pv, out.fom, out.fom_pv), (annual, inv, inv_pv, fom, fom_pv)):
            store[name] = value
    return out


def year_columns(sv: Solved, view: Solved, k: int, rents_table: pd.DataFrame, capacity: pd.DataFrame,
                 builds_table: pd.DataFrame, cost: Investment) -> tuple[pd.DataFrame, pd.DataFrame]:
    """`rents` and `capacity` of model year k: the columns that need investment cost, read from vintage y_k (whose cost,
    status and reduced cost they report) and from what every alive build pays in y_k; the single-year columns at N = 1
    (formulation 7.0.12)."""
    my, gen, st = sv.case.my, sv.case.gen, sv.case.storage
    x, xp, xe = (my.builds[n] for n in BUILD_BLOCKS)
    ids = [*gen.ids, *st.ids]
    assert list(rents_table["resource_id"]) == ids == list(capacity["resource_id"]), "tables out of resource order"
    cand = np.concatenate([x.candidate, xp.candidate])
    delta = np.nan_to_num(st.dur_lo)
    cfix = np.concatenate([x.ann[:, k] + x.fom[:, k], xp.ann[:, k] + xp.fom[:, k] + delta * (xe.ann[:, k] + xe.fom[:, k])])
    fom0 = np.concatenate([view.case.gen.fom0, view.case.storage.fom0])
    fixed = fom0 + np.concatenate([cost.annual["x"][:, k], cost.annual["xP"][:, k] + cost.annual["xE"][:, k]])
    n = len(gen.ids)
    rent = np.concatenate([rents_table["rent_cap_usd_mw_yr"].to_numpy(float)[:n],
                           rents_table["rent_pwr"].to_numpy(float)[n:] + delta * rents_table["rent_en"].to_numpy(float)[n:]])
    now = builds_table[builds_table["vintage"] == my.cfg.years[k]]
    status = dict(zip(zip(now["column"], now["resource_id"]), now["status"]))
    build_status = np.array([status.get(("x" if i < len(gen.ids) else "xP", r), "existing") for i, r in enumerate(ids)])
    worst = builds_table.groupby("resource_id")["zero_profit_gap_rel"].max().reindex(ids).to_numpy(float)
    cap_rev = rents_table["cap_rev"] if "cap_rev" in rents_table else 0.0
    rents_table = rents_table.assign(
        cfix=cfix, fixed_cost=fixed, profit=rents_table["energy_revenue"] - rents_table["variable_cost"] - fixed + cap_rev,
        build_status=build_status, excess_rent=np.where(cand, rent + np.concatenate(capacity_revenue(view)) - cfix, np.nan),
        zero_profit_ok=~cand | (worst <= sv.case.tolerances.zero_profit_rel),
        rent_note=np.where(build_status == "at_zero", "non-unique (bound)", ""))
    return rents_table, capacity.assign(at_xmax=_at_xmax(sv, k), x_reduced_cost_usd_mw_yr=_reduced_cost(sv, view, k))


def _at_xmax(sv: Solved, k: int) -> np.ndarray:
    """Vintage y_k at its build bound (the single-year rule of `capacity.csv`)."""
    my = sv.case.my
    x, xp, xe = sv.var("x")[:, k], sv.var("xP")[:, k], sv.var("xE")[:, k]
    bound = {n: my.builds[n].xmax[:, k] for n in BUILD_BLOCKS}
    gen = np.isfinite(bound["x"]) & (bound["x"] > 0) & (x >= bound["x"] - 1e-6)
    storage = (bound["xP"] > 0) & (xp >= bound["xP"] - 1e-6) & (xe >= bound["xE"] - 1e-6)
    return np.concatenate([gen, storage])


def _reduced_cost(sv: Solved, view: Solved, k: int) -> np.ndarray:
    """$/MW-yr: the vintage column's PV reduced cost over its Omega; non-candidates have no column (year solve's value)."""
    my, out = sv.case.my, []
    for name in ("x", "xP"):
        b = my.builds[name]
        levelled = sv.col_dual(name)[:, k] / np.where(b.candidate, b.omega_life[:, k], 1.0)
        out.append(np.where(b.candidate, levelled, view.col_dual(name)))
    return np.concatenate(out)


def _with_investment(sv: Solved, table: pd.DataFrame, cost: Investment, k: int) -> pd.DataFrame:
    """One year's objective table: the Z_inv rows (zero in the year view) from the vintage costs, pv_usd, new total."""
    gen, st = sv.case.gen.ids, sv.case.storage.ids
    ids = [*gen, *st]

    def both(part: dict) -> np.ndarray:
        return np.concatenate([part["x"][:, k], part["xP"][:, k] + part["xE"][:, k]])
    rows = table[table["component"] != "total"].reset_index(drop=True)
    rows["pv_usd"] = rows["value_usd_yr"] * sv.case.my.omega[k]
    inv = rows["component"] == "Z_inv"
    assert list(rows.loc[inv, "id"]) == ids, "Z_inv rows out of resource order"
    rows.loc[inv, "value_usd_yr"] = both(cost.annual)
    rows.loc[inv, "pv_usd"] = both(cost.inv_pv) + both(cost.fom_pv)
    total = {"component": "total", "id": "", "fuel": "", "value_usd_yr": rows["value_usd_yr"].sum(),
             "pv_usd": rows["pv_usd"].sum()}
    return pd.concat([rows, pd.DataFrame([total])], ignore_index=True)


def objective(sv: Solved, tables: list[pd.DataFrame], cost: Investment) -> pd.DataFrame:
    years = sv.case.my.cfg.years
    return pd.concat([_with_investment(sv, t, cost, k).assign(year=y) for k, (t, y) in enumerate(zip(tables, years))],
                     ignore_index=True)


def pv_cost(sv: Solved, tables: list[pd.DataFrame], cost: Investment) -> pd.DataFrame:
    """pv_cost_by_year.csv: components by model year, plus the total row (= Z incl. PV Z0)."""
    my, rows = sv.case.my, []
    for k, year in enumerate(my.cfg.years):
        annual = tables[k].groupby("component")["value_usd_yr"].sum()
        parts = {name: (sum(a[:, k].sum() for a in part.values()), sum(a[:, k].sum() for a in pv.values()))
                 for name, part, pv in (("inv", cost.inv, cost.inv_pv), ("fom", cost.fom, cost.fom_pv))}
        for name, source in (("var", "Z_var"), ("use", "Z_use"), ("z0", "Z0")):
            value = annual.get(source, 0.0)
            parts[name] = (value * my.spans[k] if value else 0.0, value * my.omega[k])
        rows += [{"year": year, "component": c, "undiscounted_usd": u, "pv_usd": p, "omega": my.omega[k]}
                 for c, (u, p) in parts.items()]
    table = pd.DataFrame(rows)
    total = {"year": "", "component": "total", "undiscounted_usd": table["undiscounted_usd"].sum(),
             "pv_usd": table["pv_usd"].sum(), "omega": np.nan}
    return pd.concat([table, pd.DataFrame([total])], ignore_index=True)
