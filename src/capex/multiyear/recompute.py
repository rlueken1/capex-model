"""Audit's own recomputation of the multi-year coefficients from case data (formulation 7.0.6-7.0.7).

Closed forms only: nothing here imports `capex.econ` or reads the LP; annuity and discounting are the build-certificate code."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .. import data as D
from ..audit.build_cert import cost_parts, pv_closed_form
from ..data import Case
from .config import F09_VERSIONS
from .data import BUILD_BLOCKS

# (capex, override, FOM, vintage bound) columns of each build family
COMPONENTS = {"x": ("capex_usd_mw", "cfix_override_usd_mw_yr", "fom_usd_mw_yr"),
              "xP": ("capex_usd_mw", "cfix_override_usd_mw_yr", "fom_usd_mw_yr"),
              "xE": ("capex_usd_mwh", "cfix_e_override_usd_mwh_yr", "fom_usd_mwh_yr")}


@dataclass(frozen=True)
class Family:
    """One build family: arrays over (resource, vintage[, year]) in the order of `MultiYear.builds`."""
    survival: np.ndarray      # (R,V,Y)
    pva: np.ndarray           # (R,V)
    omega_life: np.ndarray    # (R,V)
    cost: np.ndarray          # (R,V) c_{r,v}; zero for non-candidates


@dataclass(frozen=True)
class Recomputed:
    omega: np.ndarray         # (Y,)
    families: dict[str, Family]


def _calendar(case: Case) -> tuple[np.ndarray, float]:
    """(omega, T_end) of formulation 7.0.2 for the years of this LP, discounted to the case base year; a foresight window
    ends with the last span it holds (7.0.11 item 2c)."""
    cfg = case.my.cfg
    years, rho, y1 = cfg.years, cfg.rho, case.my.base_year
    spans = [b - a for a, b in zip(years, years[1:])] + [cfg.tail]
    omega = np.array([pv_closed_form(rho, y, d, y1) for y, d in zip(years, spans)])
    if cfg.eoh == "truncate":
        return omega, years[-1] + cfg.tail - 1
    omega[-1] = pv_closed_form(rho, years[-1], 1, y1) * (1.0 + rho) / rho
    return omega, np.inf


def lives(case: Case) -> pd.DataFrame:
    """Per resource id: economic life n and technical life L (default n), from resources.csv."""
    res = case.lp_tables["resources"].set_index("resource_id")
    n = pd.Series(D._num(res, "life_yr"), index=res.index)
    tech = pd.Series(D._num(res, "tech_life_yr"), index=res.index)
    return pd.DataFrame({"n": n, "life": tech.fillna(n)})


def alive(case: Case, ids: tuple[str, ...]) -> np.ndarray:
    """s_{r,v,y} = 1 if v <= y < v + L_r: (resources, vintages, years)."""
    years, vintages = np.asarray(case.my.cfg.years), np.asarray(case.my.vintages)
    life = lives(case)["life"].reindex(list(ids)).to_numpy(float)
    age = years[None, :] - vintages[:, None]
    return (age[None] >= 0) & (age[None] < np.nan_to_num(life)[:, None, None])


def _vintage_cost(case: Case, name: str, resource: str, vintage: int) -> tuple[float, float]:
    """(a_{r,v}, FOM_{r,v}) from resources.csv and the candidate_by_vintage row, deflated to the base year."""
    tables = case.lp_tables
    row = tables["resources"].set_index("resource_id").loc[resource].copy()
    by_vintage = tables["candidate_by_vintage"].set_index(["resource_id", "build_year"]).loc[(resource, vintage)]
    for column in [*D.RESOURCE_COSTS, "dollar_year"]:
        row[column] = by_vintage.get(column, np.nan)
    deflator = tables["deflator"].set_index("year")["gdp_deflator_index"]
    factor = deflator[case.base_dollar_year] / deflator[int(row["dollar_year"])]
    return cost_parts(row, tables["finance"].set_index("finance_class"), tables.get("construction_profiles"), factor,
                      *COMPONENTS[name])


def _family(case: Case, name: str, omega: np.ndarray, t_end: float) -> Family:
    """A vintage that is not a model year of this LP is an earlier window's decision: sunk, cost 0 (7.0.11 item 2e)."""
    my, b = case.my, case.my.builds[name]
    survival = alive(case, b.ids)
    n = lives(case)["n"].reindex(list(b.ids)).to_numpy(float)
    pva, cost = np.zeros(b.cost.shape), np.zeros(b.cost.shape)
    omega_life = np.where(b.candidate[:, None], (survival * omega).sum(axis=2), 0.0)
    endless = np.isinf(t_end) and case.formulation_version in F09_VERSIONS         # F-0.9 perpetuity rule (7.0.5)
    for i in np.flatnonzero(b.candidate):
        for j, v in enumerate(my.vintages):
            if v not in my.cfg.years:
                continue
            a, fom = _vintage_cost(case, name, b.ids[i], v)
            paid = n[i] if np.isinf(t_end) else min(n[i], t_end - v + 1)
            pva[i, j] = pv_closed_form(my.cfg.rho, v, paid, my.base_year)
            if endless and survival[i, j, -1]:              # alive at the start of y_N: DF(v) (1 + rho) / rho
                pva[i, j] = pv_closed_form(my.cfg.rho, v, 1, my.base_year) * (1.0 + my.cfg.rho) / my.cfg.rho
            cost[i, j] = a * pva[i, j] + fom * omega_life[i, j]
    return Family(survival, pva, omega_life, cost)


def recompute(case: Case) -> Recomputed:
    omega, t_end = _calendar(case)
    return Recomputed(omega, {name: _family(case, name, omega, t_end) for name in BUILD_BLOCKS})
