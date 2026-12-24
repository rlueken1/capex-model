"""Year tables of data-schema 3.7: validation, per-year case views and the vintage cost data (formulation 7.0.2-7.0.5)."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .. import data as D
from .. import econ
from ..errors import DataError
from .config import MyConfig

BUILD_BLOCKS = ("x", "xP", "xE")


@dataclass(frozen=True)
class Builds:
    """One build family (x, xP or xE): arrays over (resource, vintage); zero for non-candidates."""
    ids: tuple[str, ...]
    candidate: np.ndarray      # (R,)
    xmax: np.ndarray           # (R,V)
    ann: np.ndarray            # (R,V) annuity or override, $/MW-yr
    fom: np.ndarray            # (R,V)
    pva: np.ndarray            # (R,V)
    omega_life: np.ndarray     # (R,V)
    cost: np.ndarray           # (R,V) c_{r,v}
    life_econ: np.ndarray      # (R,)
    life_tech: np.ndarray      # (R,)
    survival: np.ndarray       # (R,V,Y) s_{r,v,y}
    k0: np.ndarray             # (R,Y)
    present: np.ndarray        # (R,V) the build column exists (a foresight window drops vintages dead before it, 7.0.11)
    fixed: np.ndarray          # (R,V) column fixed at `xmax` (an earlier window's decision, or the evaluation LP)
    sunk: np.ndarray           # (R,V) fixed columns whose cost is not in this LP's objective (cost 0; 7.0.11 item 2e)


@dataclass(frozen=True)
class MultiYear:
    cfg: MyConfig                      # of this LP: a foresight window carries its own years, last span and horizon end
    spans: np.ndarray                  # (Y,) calendar years; inf for the last under perpetuity
    omega: np.ndarray                  # (Y,)
    cases: tuple[D.Case, ...]          # one single-year case per model year (original period weights)
    builds: dict[str, Builds]
    existing: pd.DataFrame             # existing_by_year as loaded
    z0: float                          # sum_y omega_y Z0_y
    vintages: tuple[int, ...]          # (V,) vintage axis of the build columns: the model years, after any earlier fixed vintage
    base_year: int                     # y_1 of the case: every discount factor is to this year (7.0.2, 7.0.11 item 2b)
    accounted: bool                    # capacity-by-year columns and `cap_acc` rows (case N >= 2; 7.0.3, 7.0.11 item 2f)

    @property
    def year_pos(self) -> np.ndarray:
        """(Y,) position on the vintage axis of each model year's own vintage."""
        return np.array([self.vintages.index(y) for y in self.cfg.years], dtype=np.int64)


def _complete(df: pd.DataFrame, keys: list[str], values: list[tuple], name: str) -> pd.DataFrame:
    """Exactly one row per expected key; returns the table indexed by `keys` in the expected order."""
    index = pd.MultiIndex.from_tuples(values, names=keys) if values else None
    have = set(zip(*(df[k] for k in keys)))
    if have != set(values) or len(df) != len(values):
        missing = sorted(set(values) - have)
        raise DataError(f"{name}: needs exactly one row per {keys}; missing {missing[:3]}, extra {sorted(have - set(values))[:3]}")
    return df.set_index(keys).loc[index] if values else df.set_index(keys)


def _by_year(df: pd.DataFrame, key: str, ids: list[str], years: tuple[int, ...], column: str, name: str) -> np.ndarray:
    """(ids, years) array of `column` from a complete (key, year) table; blanks stay NaN."""
    year_key = "build_year" if name == "candidate_by_vintage" else "year"
    table = _complete(df, [key, year_key], [(i, y) for i in ids for y in years], name)
    values = table[column] if column in table else pd.Series(np.nan, index=table.index)
    return values.to_numpy(float).reshape(len(ids), len(years))


def _factor(df: pd.DataFrame, key: str, ids: list[str], years: tuple[int, ...], column: str, name: str) -> np.ndarray:
    out = _by_year(df, key, ids, years, column, name)
    if not (np.isfinite(out) & (out >= 0)).all():
        raise DataError(f"{name}: {column} must be finite and >= 0")
    return out


def _existing(tables: dict, res: pd.DataFrame, years: tuple[int, ...]) -> tuple[np.ndarray, np.ndarray]:
    """(K0 MW, E0 MWh) over (resources, years)."""
    df, ids = tables["existing_by_year"], list(res["resource_id"])
    k0 = _factor(df, "resource_id", ids, years, "k0_mw", "existing_by_year")
    e0 = _by_year(df, "resource_id", ids, years, "e0_mwh", "existing_by_year")
    cand = (res["status"] != "existing").to_numpy()
    # F7-11-1 (formulation §7.0.8, DECISIONS 118): a candidate's K0 would be credited twice (cap_acc and the row RHS);
    # candidates may leave e0_mwh blank, existing storage needs a finite e0_mwh >= 0.
    st = ((res["type"] == "ST").to_numpy()) & ~cand
    if not (np.isfinite(e0[st]) & (e0[st] >= 0)).all():
        raise DataError("existing_by_year: storage needs e0_mwh >= 0")
    bad = cand[:, None] & ((k0 != 0) | (np.nan_to_num(e0) != 0))
    if bad.any():
        i, k = map(int, np.argwhere(bad)[0])
        raise DataError(f"existing_by_year: candidate {ids[i]} year {years[k]} needs k0_mw = 0 and e0_mwh 0 or blank")
    return k0, np.nan_to_num(e0)


def _lives(res: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """(n_r economic, L_r technical) per resource; candidates need both (L_r defaults to n_r)."""
    n = D._num(res, "life_yr")
    tech = D._num(res, "tech_life_yr")
    cand = (res["status"] == "candidate").to_numpy()
    if np.isnan(n[cand]).any() or (tech[~np.isnan(tech)] < 1).any() or (n[cand] < 1).any():
        raise DataError("resources: candidates need life_yr >= 1 and tech_life_yr >= 1 under my.mode = multi")
    return n, np.where(np.isnan(tech), n, tech)


def _vintage_rows(tables: dict, res: pd.DataFrame, years: tuple[int, ...], deflator: econ.Deflator
                  ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(annualization rows, xmax rows) per (candidate, vintage), costs through the single annualization function."""
    cand = res[res["status"] == "candidate"].set_index("resource_id", drop=False)
    keys = [(i, y) for i in cand.index for y in years]
    table = _complete(tables["candidate_by_vintage"], ["resource_id", "build_year"], keys, "candidate_by_vintage")
    rows, bounds = [], []
    for year in years:
        sub = table.xs(year, level="build_year") if keys else table
        sub = sub.reindex(cand.index)
        merged = cand.drop(columns=[c for c in D.RESOURCE_COSTS + ["xmax_mw", "xmax_mwh", "dollar_year"] if c in cand])
        merged = merged.join(sub[[c for c in D.RESOURCE_COSTS + ["xmax_mw", "xmax_mwh", "dollar_year"] if c in sub]])
        _check_vintage(merged, set(tables["finance"]["finance_class"]), year)
        factors = D._factors(merged, deflator, D.RESOURCE_COSTS, "candidate_by_vintage")
        rows.append(D.build_annualization(merged.reset_index(drop=True), factors, tables).assign(vintage=year))
        bounds.append(pd.DataFrame({"resource_id": cand.index, "vintage": year, "xmax_mw": D._num(merged, "xmax_mw"),
                                    "xmax_mwh": D._num(merged, "xmax_mwh")}))
    return pd.concat(rows, ignore_index=True), pd.concat(bounds, ignore_index=True)


def _check_vintage(merged: pd.DataFrame, finance: set[str], year: int) -> None:
    for _, r in merged.iterrows():
        bounds = [r.get("xmax_mw", np.nan)] + ([r.get("xmax_mwh", np.nan)] if r["type"] == "ST" else [])
        if not all(pd.notna(b) and b >= 0 and (np.isinf(b) or b < D.XMAX_SENTINEL) for b in bounds):
            raise DataError(f"candidate_by_vintage: {r['resource_id']} {year} needs xmax >= 0 (inf or < 1e6)")
        D._check_candidate_cost(r, r["type"], finance)


def _calendar(cfg: MyConfig) -> tuple[np.ndarray, np.ndarray, float]:
    """(spans, omega, T_end) of formulation 7.0.2."""
    years, y1, rho = cfg.years, cfg.years[0], cfg.rho
    spans = np.array([b - a for a, b in zip(years, years[1:])] + [cfg.tail], float)
    omega = np.array([econ.pv_factor(rho, y, int(d), y1) for y, d in zip(years, spans)])
    if cfg.eoh == "truncate":
        return spans, omega, years[-1] + cfg.tail - 1
    spans[-1] = np.inf
    omega[-1] = econ.pv_factor(rho, years[-1], 1, y1) * (1.0 + rho) / rho
    return spans, omega, np.inf


def annuity_pv(rho: float, vintage: int, n: float, t_end: float, base: int) -> float:
    """PVA_{r,v} of formulation 7.0.5: the annuity years of a vintage inside the horizon, discounted to `base`."""
    paid = int(n) if np.isinf(t_end) else int(min(n, t_end - vintage + 1))
    return econ.pv_factor(rho, vintage, paid, base)


def _builds(block: str, res: pd.DataFrame, cfg: MyConfig, omega: np.ndarray, t_end: float, ann: pd.DataFrame,
            bounds: pd.DataFrame, k0: np.ndarray) -> Builds:
    years, y1 = cfg.years, cfg.years[0]
    comp, xmax_col = {"x": ("cap", "xmax_mw"), "xP": ("P", "xmax_mw"), "xE": ("E", "xmax_mwh")}[block]
    ids = list(res["resource_id"])
    cand = (res["status"] == "candidate").to_numpy()
    n, life = _lives(res)
    shape = (len(ids), len(years))
    a, fom, pva, om_life, xmax = (np.zeros(shape) for _ in range(5))
    surv = np.zeros((*shape, len(years)), bool)
    sel = ann[ann["component"] == comp].set_index(["resource_id", "vintage"]) if len(ann) else ann
    lim = bounds.set_index(["resource_id", "vintage"])
    for i in np.flatnonzero(cand):
        for j, v in enumerate(years):
            row = sel.loc[(ids[i], v)]
            override = row["basis"] == "cfix_override"
            a[i, j] = row["cfix"] if override else row["ann"]
            fom[i, j] = 0.0 if override else row["fom"]
            pva[i, j] = annuity_pv(cfg.rho, v, n[i], t_end, y1)
            surv[i, j] = [v <= y < v + life[i] for y in years]
            om_life[i, j] = sum(o for o, s in zip(omega, surv[i, j]) if s)
            xmax[i, j] = lim.loc[(ids[i], v), xmax_col]
    return Builds(tuple(ids), cand, xmax, a, fom, pva, om_life, a * pva + fom * om_life, n, life, surv, k0,
                  present=np.ones(shape, bool), fixed=np.zeros(shape, bool), sunk=np.zeros(shape, bool))


def _year_case(case: D.Case, used: dict[str, pd.DataFrame], k: int, demand_factor: np.ndarray, phi: dict, res: pd.DataFrame,
               factors: np.ndarray, builds: dict[str, Builds]) -> D.Case:
    """The single-year case of model year k: demand, fuel and existing fleet of the year; no investment cost."""
    periods = list(case.periods)
    mc = D.build_gen(res, factors, pd.DataFrame(), used, {z: i for i, z in enumerate(case.zones)}, periods, phi)[0].mc
    gen, st, x, xp, xe = case.gen, case.storage, builds["x"], builds["xP"], builds["xE"]
    limit = lambda b: (np.where(b.survival[:, :, k], b.xmax, 0.0)).sum(axis=1)  # noqa: E731
    is_st = (res["type"] == "ST").to_numpy()
    fom = {c: np.nan_to_num(D._num(res, c)) * factors for c in ("fom_usd_mw_yr", "fom_usd_mwh_yr")}
    gen_y = replace(gen, k0=x.k0[:, k], mc=mc, xmax=limit(x), cfix=np.zeros(len(gen.ids)),
                    fom0=fom["fom_usd_mw_yr"][~is_st] * x.k0[:, k])
    st_y = replace(st, p0=xp.k0[:, k], e0=xe.k0[:, k], xp_max=limit(xp), xe_max=limit(xe),
                   cp=np.zeros(len(st.ids)), ce=np.zeros(len(st.ids)),
                   fom0=fom["fom_usd_mw_yr"][is_st] * xp.k0[:, k] + fom["fom_usd_mwh_yr"][is_st] * xe.k0[:, k])
    return replace(case, demand=case.demand * demand_factor[:, k][:, None, None], gen=gen_y, storage=st_y)


def attach(case: D.Case, cfg: MyConfig, used: dict[str, pd.DataFrame], deflator: econ.Deflator) -> D.Case:
    """Read and validate the year tables and return the case with its multi-year record."""
    tables = case.tables
    needed = ["existing_by_year", "load_by_year", "fuel_by_year", "candidate_by_vintage"]
    missing = [t for t in needed if t not in tables]
    if missing:
        raise DataError(f"my.mode = multi needs tables {missing}")
    res, years = tables["resources"], cfg.years
    spans, omega, t_end = _calendar(cfg)
    demand_factor = _factor(tables["load_by_year"], "zone", list(case.zones), years, "load_factor", "load_by_year")
    hubs = sorted(case.phi)
    price = _factor(tables["fuel_by_year"], "fuel_hub", hubs, years, "price_factor", "fuel_by_year") \
        if hubs or len(tables["fuel_by_year"]) else np.zeros((0, len(years)))
    k0, e0 = _existing(tables, res, years)
    ann, bounds = _vintage_rows(tables, res, years, deflator)
    is_st = (res["type"] == "ST").to_numpy()
    gens, stores = res[~is_st], res[is_st]
    builds = {"x": _builds("x", gens, cfg, omega, t_end, ann, bounds, k0[~is_st]),
              "xP": _builds("xP", stores, cfg, omega, t_end, ann, bounds, k0[is_st]),
              "xE": _builds("xE", stores, cfg, omega, t_end, ann, bounds, e0[is_st])}
    factors = D._factors(res, deflator, D.RESOURCE_COSTS, "resources")
    cases = tuple(_year_case(case, used, k, demand_factor, {h: case.phi[h] * price[i, k] for i, h in enumerate(hubs)},
                             res, factors, builds) for k in range(len(years)))
    z0 = float(sum(o * (c.gen.fom0.sum() + c.storage.fom0.sum()) for o, c in zip(omega, cases)))
    record = MultiYear(cfg, spans, omega, cases, builds, tables["existing_by_year"], z0, years, years[0], len(years) > 1)
    return replace(case, my=record, annualization=ann)
