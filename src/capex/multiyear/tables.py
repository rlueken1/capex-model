"""Multi-year output tables (data-schema 5): builds by vintage, capacity and PV cost by year, objective."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .. import econ
from ..audit.prm import capacity_revenue
from ..audit.solved import Solved
from ..data import Case
from .cert import fixed_status
from .data import BUILD_BLOCKS, Builds, MultiYear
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
        status = fixed_status(x, b.xmax, diff > 0, b.fixed)
        tol = np.maximum(case.tolerances.tol_q_abs_mw, case.tolerances.tol_q_rel * x)
        status = np.where((status == "interior") & (x <= tol), "at_zero", status)
        gap = _gap(status, diff, b.cost, b.fixed | (b.xmax <= tol))
        for i in np.flatnonzero(b.candidate):
            here = b.present[i]
            frames.append(pd.DataFrame({
                "resource_id": b.ids[i], "vintage": np.asarray(my.vintages)[here], "column": name,
                "zone": case.zones[unit.zone[i]], "tech": unit.tech[i], "x": x[i, here], "x_max": b.xmax[i, here],
                "status": status[i, here], "ann_usd": b.ann[i, here], "pva": b.pva[i, here], "fom_usd": b.fom[i, here],
                "omega_life": b.omega_life[i, here], "c_pv_usd": b.cost[i, here], "life_econ_yr": b.life_econ[i],
                "life_tech_yr": b.life_tech[i], "pv_rent_usd": rent.pv[name][i, here], "zero_profit_gap_rel": gap[i, here]}))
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
            alive = [" ".join(str(v) for v, s, q in zip(my.vintages, b.survival[i, :, k], x[i]) if s and q > 0)
                     for k in range(len(my.cfg.years))]
            frames.append(pd.DataFrame({"resource_id": rid, "year": my.cfg.years, "column": name, "existing": b.k0[i],
                                        "new": total[i] - b.k0[i], "total": total[i], "alive_vintages": alive}))
    return pd.concat(frames, ignore_index=True)


@dataclass(frozen=True)
class Investment:
    """Fixed cost of the builds per family, over (resources, years)."""
    annual: dict[str, np.ndarray]     # annuities + FOM every alive build pays in the model year y_k itself
    charged: dict[str, np.ndarray]    # the part of `annual` in this LP's objective (not the sunk fixed columns, 7.0.11)
    inv: dict[str, np.ndarray]        # annuities charged over the span, undiscounted and PV
    inv_pv: dict[str, np.ndarray]
    fom: dict[str, np.ndarray]        # FOM charged over the span, undiscounted and PV
    fom_pv: dict[str, np.ndarray]


def _family_investment(my: MultiYear, b: Builds, x: np.ndarray) -> tuple[np.ndarray, ...]:
    """(annual, charged, inv, inv_pv, fom, fom_pv) of one build family; a window's sunk columns pay (`annual`) but are
    not charged to this LP."""
    cfg = my.cfg
    annual, charged, inv, inv_pv, fom, fom_pv = (np.zeros(b.k0.shape) for _ in range(6))
    endless = cfg.perpetual_annuity and np.isinf(my.spans[-1])        # F-0.9 perpetuity rule (7.0.5)
    for i, j in zip(*np.nonzero(x * (b.ann + b.fom))):
        v, ann, om = my.vintages[j], b.ann[i, j] * x[i, j], b.fom[i, j] * x[i, j]
        own = 0.0 if b.sunk[i, j] else 1.0
        paying = np.inf if endless and b.survival[i, j, -1] else b.life_econ[i]      # years of annuity from v
        for k, (start, span) in enumerate(zip(cfg.years, my.spans)):
            first = max(start, v)
            paid = min(start + span, v + paying) - first
            if paid > 0 and own and ann:
                inv[i, k] += ann * paid
                inv_pv[i, k] += ann * _pv_years(cfg.rho, first, paid, my.base_year)
            if v <= start < v + paying:
                annual[i, k] += ann
                charged[i, k] += own * ann
            if b.survival[i, j, k]:
                annual[i, k] += om
                charged[i, k] += own * om
                fom[i, k] += own * om * my.spans[k] if om else 0.0
                fom_pv[i, k] += own * om * my.omega[k]
    return annual, charged, inv, inv_pv, fom, fom_pv


def _pv_years(rho: float, first: int, paid: float, base: int) -> float:
    """PV of one unit a year for `paid` years from `first` (for ever when infinite)."""
    return econ.pv_perpetuity(rho, first, base) if np.isinf(paid) else econ.pv_factor(rho, first, int(paid), base)


def investment(my: MultiYear, x: dict[str, np.ndarray]) -> Investment:
    """Annuities in the calendar years they are paid, FOM while the unit is alive, for the builds `x` (resource, vintage)."""
    out = Investment({}, {}, {}, {}, {}, {})
    for name in BUILD_BLOCKS:
        parts = _family_investment(my, my.builds[name], x[name])
        for store, value in zip((out.annual, out.charged, out.inv, out.inv_pv, out.fom, out.fom_pv), parts):
            store[name] = value
    return out


def year_columns(sv: Solved, view: Solved, k: int, rents_table: pd.DataFrame, capacity: pd.DataFrame,
                 builds_table: pd.DataFrame, cost: Investment) -> tuple[pd.DataFrame, pd.DataFrame]:
    """`rents` and `capacity` of model year k: the columns that need investment cost, read from vintage y_k (whose cost,
    status and reduced cost they report) and from what every alive build pays in y_k; the single-year columns at N = 1
    (formulation 7.0.14)."""
    my, gen, st = sv.case.my, sv.case.gen, sv.case.storage
    x, xp, xe = (my.builds[n] for n in BUILD_BLOCKS)
    ids, j = [*gen.ids, *st.ids], my.year_pos[k]
    assert list(rents_table["resource_id"]) == ids == list(capacity["resource_id"]), "tables out of resource order"
    cand = np.concatenate([x.candidate, xp.candidate])
    delta = np.nan_to_num(st.dur_lo)
    cfix = np.concatenate([x.ann[:, j] + x.fom[:, j], xp.ann[:, j] + xp.fom[:, j] + delta * (xe.ann[:, j] + xe.fom[:, j])])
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
    paid = rents_table["reserve_rev"] if "reserve_rev" in rents_table else 0.0
    extra = rents_table["reserve_tiebreak_cost"] if "reserve_tiebreak_cost" in rents_table else 0.0
    rents_table = rents_table.assign(
        cfix=cfix, fixed_cost=fixed, profit=rents_table["energy_revenue"] + paid - extra - rents_table["variable_cost"] - fixed + cap_rev,
        build_status=build_status, excess_rent=np.where(cand, rent + np.concatenate(capacity_revenue(view)) - cfix, np.nan),
        zero_profit_ok=~cand | (worst <= sv.case.tolerances.zero_profit_rel),
        rent_note=np.where(build_status == "at_zero", "non-unique (bound)", ""))
    return rents_table, capacity.assign(at_xmax=_at_xmax(sv, j), x_reduced_cost_usd_mw_yr=_reduced_cost(sv, view, j))


def _at_xmax(sv: Solved, j: int) -> np.ndarray:
    """The year's own vintage (position j on the vintage axis) at its build bound (the single-year rule of `capacity.csv`)."""
    my = sv.case.my
    x, xp, xe = sv.var("x")[:, j], sv.var("xP")[:, j], sv.var("xE")[:, j]
    bound = {n: my.builds[n].xmax[:, j] for n in BUILD_BLOCKS}
    gen = np.isfinite(bound["x"]) & (bound["x"] > 0) & (x >= bound["x"] - 1e-6)
    storage = (bound["xP"] > 0) & (xp >= bound["xP"] - 1e-6) & (xe >= bound["xE"] - 1e-6)
    return np.concatenate([gen, storage])


def _reduced_cost(sv: Solved, view: Solved, j: int) -> np.ndarray:
    """$/MW-yr: the vintage column's PV reduced cost over its Omega; non-candidates have no column (year solve's value)."""
    my, out = sv.case.my, []
    for name in ("x", "xP"):
        b = my.builds[name]
        levelled = sv.col_dual(name)[:, j] / np.where(b.candidate, b.omega_life[:, j], 1.0)
        out.append(np.where(b.candidate, levelled, view.col_dual(name)))
    return np.concatenate(out)


def _with_investment(case: Case, table: pd.DataFrame, cost: Investment, k: int) -> pd.DataFrame:
    """One year's objective table: the Z_inv rows (zero in the year view) from the vintage costs, pv_usd, new total."""
    ids = [*case.gen.ids, *case.storage.ids]

    def both(part: dict) -> np.ndarray:
        return np.concatenate([part["x"][:, k], part["xP"][:, k] + part["xE"][:, k]])
    rows = table[table["component"] != "total"].reset_index(drop=True)
    rows["pv_usd"] = rows["value_usd_yr"] * case.my.omega[k]
    inv = rows["component"] == "Z_inv"
    assert list(rows.loc[inv, "id"]) == ids, "Z_inv rows out of resource order"
    rows.loc[inv, "value_usd_yr"] = both(cost.charged)
    rows.loc[inv, "pv_usd"] = both(cost.inv_pv) + both(cost.fom_pv)
    total = {"component": "total", "id": "", "fuel": "", "value_usd_yr": rows["value_usd_yr"].sum(),
             "pv_usd": rows["pv_usd"].sum()}
    return pd.concat([rows, pd.DataFrame([total])], ignore_index=True)


def objective(case: Case, tables: list[pd.DataFrame], cost: Investment) -> pd.DataFrame:
    """objective.csv: `tables` are the single-year objective tables of the model years of `case.my`."""
    years = case.my.cfg.years
    return pd.concat([_with_investment(case, t, cost, k).assign(year=y) for k, (t, y) in enumerate(zip(tables, years))],
                     ignore_index=True)


def pv_cost(my: MultiYear, tables: list[pd.DataFrame], cost: Investment) -> pd.DataFrame:
    """pv_cost_by_year.csv: components by model year, plus the total row (= Z incl. PV Z0)."""
    rows = []
    for k, year in enumerate(my.cfg.years):
        annual = tables[k].groupby("component")["value_usd_yr"].sum()
        parts = {name: (sum(a[:, k].sum() for a in part.values()), sum(a[:, k].sum() for a in pv.values()))
                 for name, part, pv in (("inv", cost.inv, cost.inv_pv), ("fom", cost.fom, cost.fom_pv))}
        block = my.cases[k].reserves
        reserve = (("res", "reserve_shortage"),) if block is not None else ()
        reserve += (("res_tb", "reserve_tiebreak"),) if block is not None and block.tiebreak_eps else ()
        for name, source in (("var", "Z_var"), ("use", "Z_use"), *reserve, ("z0", "Z0")):
            value = annual.get(source, 0.0)
            parts[name] = (value * my.spans[k] if value else 0.0, value * my.omega[k])
        rows += [{"year": year, "component": c, "undiscounted_usd": u, "pv_usd": p, "omega": my.omega[k]}
                 for c, (u, p) in parts.items()]
    table = pd.DataFrame(rows)
    total = {"year": "", "component": "total", "undiscounted_usd": table["undiscounted_usd"].sum(),
             "pv_usd": table["pv_usd"].sum(), "omega": np.nan}
    return pd.concat([table, pd.DataFrame([total])], ignore_index=True)
