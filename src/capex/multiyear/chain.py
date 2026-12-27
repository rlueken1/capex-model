"""Reported results of a foresight chain (formulation 7.0.11 items 3, 4, 7, 9): every year from its decision window,
builds x^, the chain accounting, `foresight_chain.csv`, `regret.csv`, `unrecovered.csv` and
`unrecovered_summary.csv`."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .. import ts
from ..audit.solved import Solved
from ..reserves.outputs import tiebreak_total
from . import tables
from .data import BUILD_BLOCKS
from .foresight import Chain, WindowRun

CASE_TABLES = ("annualization", "existing_by_year", "pool_members")      # the same in every window: case data, echoed
OPERATING = ("Z_var", "Z_use", "reserve_shortage", "reserve_tiebreak")      # components of a year's dispatch cost (7.0.11 item 4)
OWN_TABLES = ("builds", "objective", "pv_cost_by_year", "health")
CHAIN_COLUMNS = ["window", "first_year", "last_year", "years", "t_end", "eoh", "decided_vintages", "fixed_vintages",
                 "n_fixed_cols", "n_free_cols", "rows", "cols", "nnz", "z_window_usd", "z_chain_term_usd", "status"]
CHAIN_INTEGERS = ("window", "first_year", "last_year", "t_end", "n_fixed_cols", "n_free_cols", "rows", "cols", "nnz")
REGRET_COLUMNS = ["year", "z_pf_undisc_usd", "z_pf_pv_usd", "z_chain_undisc_usd", "z_chain_pv_usd", "z_eval_undisc_usd",
                  "z_eval_pv_usd", "regret_undisc_usd", "regret_pv_usd", "regret_rel"]
UNRECOVERED_COLUMNS = ["resource_id", "vintage", "column", "zone", "tech", "x", "decision_window", "c_case_pv_usd",
                       "c_window_pv_usd", "pv_rent_chain_usd", "net_usd_per_unit", "unrecovered_usd", "rent_note",
                       "net_usd", "cost_usd", "non_unique"]
SUMMARY_COLUMNS = ["vintage", "tech", "unrecovered_usd", "unrecovered_non_unique_usd", "non_unique_pct", "net_usd",
                   "cost_usd", "unrecovered_pct"]
SUMMARY_SUMS = ["unrecovered_usd", "unrecovered_non_unique_usd", "net_usd", "cost_usd"]


@dataclass(frozen=True)
class Totals:
    """PV to y_1 without the constant Z0 (item 4)."""
    z_chain: float
    z_eval: float | None       # None under my.regret = off
    z_pf: float | None
    terms: tuple[float, ...]   # chain term of every window; sums to z_chain
    tiebreak: tuple[float, float, float] = (0.0, 0.0, 0.0)     # Z_tb inside z_chain, z_eval, z_pf (7.3.16 B.3)

    @property
    def regret(self) -> float | None:
        """Of the LP objectives, for which the sign rule holds."""
        return None if self.z_pf is None else self.z_eval - self.z_pf

    @property
    def net(self) -> tuple[float, float | None, float | None]:
        """(Z_chain, Z_eval, Z_PF) without the tie-break cost: the costs that are reported (7.3.16 B.3)."""
        return tuple(None if z is None else z - tb for z, tb in zip((self.z_chain, self.z_eval, self.z_pf), self.tiebreak))


def decision_window(chain: Chain, year: int) -> WindowRun:
    """LP_{j(y)}: the window that decided year y."""
    return next(w for w in chain.windows if year in w.decided)


def _operating(run: WindowRun, year: int) -> float:
    """omega_y (Z^var + Z^use + Z^res + Z^tb) of one year of a window, from its single-year objective table."""
    my = run.solved.case.my
    k = my.cfg.years.index(year)
    table = run.health.audit.objectives[k]
    return float(my.omega[k] * table.loc[table["component"].isin(OPERATING), "value_usd_yr"].sum())


def _investment(chain: Chain, years: tuple[int, ...]) -> float:
    """sum_r c^case x^ over the vintages `years` (storage: xP and xE terms alike)."""
    my = chain.case.my
    cols = [my.vintages.index(y) for y in years]
    return float(sum(np.nansum(my.builds[n].cost[:, cols] * chain.xhat[n][:, cols]) for n in BUILD_BLOCKS))


def totals(chain: Chain) -> Totals:
    """Z^chain (item 4 i) by window, Z^eval and Z^PF; a single window is the perfect-foresight LP (item 11)."""
    if chain.single:
        z = chain.windows[0].solved.z_lp
        return Totals(z, z, z, (z,), (tiebreak_total(chain.windows[0].health.audit.tables["objective"]),) * 3)
    terms = tuple(_investment(chain, w.decided) + sum(_operating(w, y) for y in w.decided) for w in chain.windows)
    own = float(sum(o * tiebreak_total(t) for o, t in zip(chain.case.my.omega, _year_objectives(chain))))
    if chain.pf is None:
        return Totals(float(sum(terms)), None, None, terms, (own, 0.0, 0.0))
    other = (tiebreak_total(run[1].audit.tables["objective"]) for run in (chain.evaluation, chain.pf))
    return Totals(float(sum(terms)), chain.evaluation[0].z_lp, chain.pf[0].z_lp, terms, (own, *other))


def _decided_rows(table: pd.DataFrame, decided: tuple[int, ...]) -> pd.DataFrame:
    """Rows of a window table that belong to the decided years (key `year`, else `vintage`)."""
    key = pd.Series(np.nan, index=table.index, dtype=float)
    for column in ("vintage", "year"):
        if column in table:
            key = pd.to_numeric(table[column], errors="coerce").fillna(key)
    return table[key.isin(decided)]


def _stacked(chain: Chain, name: str) -> pd.DataFrame:
    """One Gate 7 table of the chain: the decided rows of every window; a table without a year or vintage key is
    listed per window."""
    frames = [(w, w.health.audit.tables[name]) for w in chain.windows if name in w.health.audit.tables]
    if any(c in t for _, t in frames for c in ("year", "vintage")):
        return pd.concat([_decided_rows(t, w.decided) for w, t in frames], ignore_index=True)
    return pd.concat([t.assign(window=w.window.index)[["window", *t.columns]] for w, t in frames], ignore_index=True)


def chain_rents(chain: Chain) -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    """(PV rent, effective PV rent) per build column (resources, case vintages) under the chain duals: the rent of
    year y from LP_{j(y)}, the duration duals of a vintage from its decision window (item 7)."""
    my = chain.case.my
    pv, effective = {}, {}
    for name in BUILD_BLOCKS:
        b = my.builds[name]
        by_year, carried = np.zeros(b.k0.shape), np.zeros(b.xmax.shape)
        for k, year in enumerate(my.cfg.years):
            rent, wmy = decision_window(chain, year).health.audit.rent, decision_window(chain, year).solved.case.my
            by_year[:, k] = rent.by_year[name][:, wmy.cfg.years.index(year)]
            j = wmy.vintages.index(year)
            carried[:, k] = (rent.effective[name] - rent.pv[name])[:, j]
        pv[name] = np.einsum("y,rvy,ry->rv", my.omega, b.survival.astype(float), by_year)
        effective[name] = pv[name] + carried
    return pv, effective


def builds(chain: Chain, pv_rent: dict[str, np.ndarray]) -> pd.DataFrame:
    """builds.csv of the chain: x = x^, coefficients of the case, status and gap from the decision window (item 9)."""
    my = chain.case.my
    frames = [_decided_rows(w.health.audit.tables["builds"], w.decided) for w in chain.windows]
    table = pd.concat(frames, ignore_index=True)
    order = {(n, rid, v): (i, j) for n in BUILD_BLOCKS for i, rid in enumerate(my.builds[n].ids)
             for j, v in enumerate(my.vintages)}
    keys = list(zip(table["column"], table["resource_id"], table["vintage"]))
    for column, values in (("x", chain.xhat), ("pva", {n: my.builds[n].pva for n in BUILD_BLOCKS}),
                           ("omega_life", {n: my.builds[n].omega_life for n in BUILD_BLOCKS}),
                           ("c_pv_usd", {n: my.builds[n].cost for n in BUILD_BLOCKS}), ("pv_rent_usd", pv_rent)):
        table[column] = [values[n][order[n, rid, v]] for n, rid, v in keys]
    rank = [(BUILD_BLOCKS.index(n), *order[n, rid, v]) for n, rid, v in keys]
    return table.iloc[sorted(range(len(rank)), key=rank.__getitem__)].reset_index(drop=True)


def _year_objectives(chain: Chain) -> list[pd.DataFrame]:
    """The single-year objective table of every case year, from its decision window."""
    out = []
    for year in chain.case.my.cfg.years:
        run = decision_window(chain, year)
        out.append(run.health.audit.objectives[run.solved.case.my.cfg.years.index(year)])
    return out


def accounting(chain: Chain) -> dict[str, pd.DataFrame]:
    """`objective` and `pv_cost_by_year` of the chain (item 4 i): x^ at the case coefficients, operation of year y from
    its decision window; the total is Z^chain plus the constant PV Z0."""
    case = chain.case
    cost = tables.investment(case.my, chain.xhat)
    objectives = _year_objectives(chain)
    return {"objective": tables.objective(case, objectives, cost), "pv_cost_by_year": tables.pv_cost(case.my, objectives, cost)}


def _n_columns(sv: Solved, fixed: bool) -> int:
    builds_ = sv.case.my.builds
    return int(sum((b.candidate[:, None] & b.present & (b.fixed == fixed)).sum() for b in builds_.values()))


def _chain_row(run: WindowRun, term: float) -> dict:
    sv, w = run.solved, run.window
    my = sv.case.my
    fixed = sorted({my.vintages[j] for b in my.builds.values()
                    for j in np.flatnonzero((b.candidate[:, None] & b.present & b.fixed).any(axis=0))})
    t_end = "inf" if my.cfg.eoh == "perpetuity" else my.cfg.years[-1] + my.cfg.tail - 1
    return {"window": w.index, "first_year": w.years[0], "last_year": w.years[-1], "years": ";".join(map(str, w.years)),
            "t_end": t_end, "eoh": my.cfg.eoh, "decided_vintages": ";".join(map(str, run.decided)),
            "fixed_vintages": ";".join(map(str, fixed)), "n_fixed_cols": _n_columns(sv, True),
            "n_free_cols": _n_columns(sv, False), "rows": sv.lp.n_rows, "cols": sv.lp.n_cols, "nnz": int(sv.lp.a.nnz),
            "z_window_usd": sv.z_lp, "z_chain_term_usd": term, "status": str(sv.sol.status)}


def _stopped_row(chain: Chain) -> dict:
    """The window the item 6 precheck stopped: its years and status, the LP columns blank (7.0.15 item 8)."""
    w = chain.stopped.window
    return {"window": w.index, "first_year": w.years[0], "last_year": w.years[-1], "years": ";".join(map(str, w.years)),
            "status": f"infeasible: prm {chain.stopped.year}"}


def _blank_integers(table: pd.DataFrame) -> pd.DataFrame:
    """Integer columns that a blank cell turned into floats, as nullable integers: written `2025`, blank where unknown.
    (`t_end` stays as it is when it holds `inf`.)"""
    floats = [c for c in CHAIN_INTEGERS if pd.api.types.is_float_dtype(table[c])]
    return table.astype({c: "Int64" for c in floats})


def foresight_chain(chain: Chain, total: Totals) -> pd.DataFrame:
    """foresight_chain.csv: one row per window; a window stopped by the item 6 precheck is listed with its status."""
    rows = [_chain_row(run, term) for run, term in zip(chain.windows, total.terms)]
    if chain.stopped is None:
        return pd.DataFrame(rows, columns=CHAIN_COLUMNS)
    return _blank_integers(pd.DataFrame([*rows, _stopped_row(chain)], columns=CHAIN_COLUMNS))


def _by_year(pv_cost: pd.DataFrame, years: tuple[int, ...]) -> pd.DataFrame:
    """(undiscounted, PV) cost by model year without the constant Z0 and the tie-break cost."""
    rows = pv_cost[~pv_cost["component"].isin(["total", "z0", "res_tb"])]
    sums = rows.groupby(rows["year"].astype(int))[["undiscounted_usd", "pv_usd"]].sum()
    return sums.reindex(list(years))


def regret(chain: Chain, total: Totals, chain_cost: pd.DataFrame) -> pd.DataFrame:
    """regret.csv: Z^PF, Z^chain, Z^eval and the regret by model year and in total (item 9); the pf, eval and regret
    columns are blank under my.regret = off. Under `perpetuity` the last span is infinite: the undiscounted regret of
    y_N and of the total is blank (7.0.16 item 7)."""
    years = chain.case.my.cfg.years
    blank = pd.DataFrame(np.nan, index=list(years), columns=["undiscounted_usd", "pv_usd"])
    parts = {"chain": _by_year(chain_cost, years), "pf": blank, "eval": blank}
    if chain.single:
        parts["pf"] = parts["eval"] = parts["chain"]
    elif chain.pf is not None:
        parts["pf"] = _by_year(chain.pf[1].audit.tables["pv_cost_by_year"], years)
        parts["eval"] = _by_year(chain.evaluation[1].audit.tables["pv_cost_by_year"], years)
    table = pd.DataFrame({"year": list(years)})
    for name, part in parts.items():
        table[f"z_{name}_undisc_usd"] = part["undiscounted_usd"].to_numpy()
        table[f"z_{name}_pv_usd"] = part["pv_usd"].to_numpy()
    table["regret_undisc_usd"] = table["z_eval_undisc_usd"] - table["z_pf_undisc_usd"]
    table["regret_pv_usd"] = table["z_eval_pv_usd"] - table["z_pf_pv_usd"]
    last = {c: table[c].sum(min_count=1) for c in table.columns if c != "year"}
    z_chain, z_eval, z_pf = total.net
    last |= {"year": "total", "z_chain_pv_usd": z_chain}
    if z_pf is not None:
        last |= {"z_pf_pv_usd": z_pf, "z_eval_pv_usd": z_eval, "regret_pv_usd": z_eval - z_pf,
                 "regret_rel": (z_eval - z_pf) / z_pf if z_pf else 0.0}
    out = pd.concat([table.assign(regret_rel=np.nan), pd.DataFrame([last])], ignore_index=True)[REGRET_COLUMNS]
    if chain.case.my.cfg.eoh == "perpetuity":
        out.loc[out["year"].isin([years[-1], "total"]), "regret_undisc_usd"] = np.nan
    return out


def _at_limit(sv: Solved, name: str, k: int) -> np.ndarray:
    """Per resource of the family: at its capacity limit in at least one hour of year k (g = A K within tol_q, K > 0;
    storage: the power or the energy limit)."""
    my, tol = sv.case.my, sv.case.tolerances
    b = my.builds[name]
    total = b.k0[:, k] + np.einsum("rv,rv->r", b.survival[:, :, k].astype(float), sv.var(name))
    slack = np.maximum(tol.tol_q_abs_mw, tol.tol_q_rel * total)[:, None, None]
    if name == "x":
        limit = my.cases[k].gen.avail * total[:, None, None]
        hit = np.abs(sv.var("g")[:, k] - limit) <= slack
    else:
        limit = np.broadcast_to(total[:, None, None], sv.var("soc")[:, k].shape)
        level = sv.var("soc")[:, k] if name == "xE" else np.maximum(sv.var("ch")[:, k], sv.var("dis")[:, k])
        hit = np.abs(level - limit) <= slack
    return (hit & (limit > slack)).any(axis=(1, 2))


def _pinned(run: WindowRun, name: str, k: int) -> np.ndarray:
    """Per resource: a free build column of the resource alive in year k is interior in this window."""
    my = run.solved.case.my
    b = my.builds[name]
    table = run.health.audit.tables["builds"]
    interior = table[(table["column"] == name) & (table["status"] == "interior")]
    out = np.zeros(len(b.ids), bool)
    for rid, vintage in zip(interior["resource_id"], interior["vintage"]):
        i, j = b.ids.index(rid), my.vintages.index(vintage)
        out[i] |= bool(b.survival[i, j, k] and not b.fixed[i, j])
    return out


def non_unique(chain: Chain) -> dict[str, np.ndarray]:
    """(resources, case vintages): the chain rent of the build is not pinned in some year it is alive (item 7)."""
    my = chain.case.my
    out = {}
    for name in BUILD_BLOCKS:
        loose = np.zeros(my.builds[name].k0.shape, bool)
        for k, year in enumerate(my.cfg.years):
            run = decision_window(chain, year)
            kw = run.solved.case.my.cfg.years.index(year)
            loose[:, k] = _at_limit(run.solved, name, kw) & ~_pinned(run, "xP" if name == "xE" else name, kw)
        out[name] = (my.builds[name].survival & loose[:, None, :]).any(axis=2)
    return out


def _unrecovered_row(chain: Chain, name: str, i: int, j: int, rent: float, loose: bool) -> dict:
    """One decided build column (resource i, case vintage j) of family `name`."""
    case, my = chain.case, chain.case.my
    b, unit, vintage = my.builds[name], case.gen if name == "x" else case.storage, my.vintages[j]
    run = decision_window(chain, vintage)
    wmy = run.solved.case.my
    x, net = float(chain.xhat[name][i, j]), float(rent - b.cost[i, j])
    return {"resource_id": b.ids[i], "vintage": vintage, "column": name, "zone": case.zones[unit.zone[i]],
            "tech": unit.tech[i], "x": x, "decision_window": run.window.index, "c_case_pv_usd": b.cost[i, j],
            "c_window_pv_usd": wmy.builds[name].cost[i, wmy.vintages.index(vintage)], "pv_rent_chain_usd": rent,
            "net_usd_per_unit": net, "unrecovered_usd": max(0.0, -net) * x, "rent_note": "non-unique" if loose else "",
            "net_usd": net * x, "cost_usd": b.cost[i, j] * x, "non_unique": "true" if loose else "false"}


def _net_storage(table: pd.DataFrame) -> pd.DataFrame:
    """Power and energy of one storage vintage are one asset: net, cost, the non-unique flag and the unrecovered cost
    on the `xP` row, blank on the `xE` row (7.0.16 item 5, 7.0.17 item 2)."""
    storage = table[table["column"] != "x"]
    asset = [storage["resource_id"], storage["vintage"]]
    power = storage["column"] == "xP"
    net = storage["net_usd"].groupby(asset).transform("sum")
    cost = storage["cost_usd"].groupby(asset).transform("sum")
    loose = (storage["non_unique"] == "true").groupby(asset).transform("any")
    table.loc[storage.index, "unrecovered_usd"] = ((-net).clip(lower=0.0) + 0.0).where(power)
    table.loc[storage.index, "net_usd"] = net.where(power)
    table.loc[storage.index, "cost_usd"] = cost.where(power)
    table.loc[storage.index, "non_unique"] = loose.map({True: "true", False: "false"}).where(power)
    return table


def unrecovered(chain: Chain, effective: dict[str, np.ndarray]) -> pd.DataFrame:
    """unrecovered.csv: one row per decided build column with x^ > 0 (item 7); a report, not a check."""
    my, loose = chain.case.my, non_unique(chain)
    rows = [_unrecovered_row(chain, name, i, j, effective[name][i, j], loose[name][i, j]) for name in BUILD_BLOCKS
            for i, j in zip(*np.nonzero(my.builds[name].candidate[:, None] & (chain.xhat[name] > 0)))]
    return _net_storage(pd.DataFrame(rows, columns=UNRECOVERED_COLUMNS))


def _percent(part: pd.Series, whole: pd.Series) -> pd.Series:
    """100 x part / whole; blank where whole is 0."""
    return 100.0 * part / whole.where(whole != 0)


def unrecovered_summary(table: pd.DataFrame) -> pd.DataFrame:
    """unrecovered_summary.csv: sums over the assets by (vintage, tech), vintage, tech and in total (7.0.17 item 3); the
    clip of `unrecovered_usd` is per asset, before summing."""
    assets = table[table["unrecovered_usd"].notna()]
    assets = assets.assign(vintage=assets["vintage"].astype(str), unrecovered_non_unique_usd=assets["unrecovered_usd"].where(
        assets["non_unique"] == "true", 0.0)).astype(dict.fromkeys(SUMMARY_SUMS, float))
    groups = [assets.groupby(keys, as_index=False)[SUMMARY_SUMS].sum()
              for keys in (["vintage", "tech"], ["vintage"], ["tech"])]
    out = pd.concat([*groups, assets[SUMMARY_SUMS].sum().to_frame().T], ignore_index=True)
    out = out.fillna({"vintage": "total", "tech": "total"})
    out["non_unique_pct"] = _percent(out["unrecovered_non_unique_usd"], out["unrecovered_usd"])
    out["unrecovered_pct"] = _percent(out["unrecovered_usd"], out["cost_usd"])
    return out[SUMMARY_COLUMNS]


def _reported(chain: Chain, pv_rent: dict[str, np.ndarray]) -> dict[str, pd.DataFrame]:
    """The Gate 7 tables of the chain (item 9). A single window is the perfect-foresight run: its tables as they are."""
    last = chain.windows[-1].health.audit.tables
    if chain.single:
        return {name: table for name, table in last.items() if name != "health"}
    periods = ts.output_tables(chain.case) if chain.case.ts is not None else {}      # of every case year (7.0.12 item 6)
    out = {name: last[name] if name in CASE_TABLES else _stacked(chain, name) for name in last
           if name not in OWN_TABLES + tuple(periods)}
    return out | periods | {"builds": builds(chain, pv_rent)} | accounting(chain)


def chain_tables(chain: Chain, total: Totals) -> dict[str, pd.DataFrame]:
    """Top-level output tables (item 9) without `health`: the chain, `foresight_chain`, `regret`, `unrecovered` and
    `unrecovered_summary`."""
    pv_rent, effective = chain_rents(chain)
    out = _reported(chain, pv_rent)
    assets = unrecovered(chain, effective)
    return out | {"foresight_chain": foresight_chain(chain, total), "regret": regret(chain, total, out["pv_cost_by_year"]),
                  "unrecovered": assets, "unrecovered_summary": unrecovered_summary(assets)}


def partial_tables(chain: Chain) -> dict[str, pd.DataFrame]:
    """What a chain stopped by the item 6 precheck still reports: the finished windows."""
    terms = tuple(np.nan for _ in chain.windows)
    return {"foresight_chain": foresight_chain(chain, Totals(np.nan, None, None, terms))}
