"""`my.ts = per_year` (formulation 7.0.12 items 1-2): the 7.1 transform run once per model year on the year's source data,
before any LP. Mutation point M33 is the per-year call of `capex.ts.aggregate._clustered` inside `ts.apply`."""
from __future__ import annotations

import pandas as pd

from .. import data as D
from .. import ts as tsmod
from ..errors import DataError
from ..ts.source import read_source
from .config import MyConfig
from .data import YearInputs, year_inputs


def year_tables(tables: dict[str, pd.DataFrame], inputs: YearInputs, k: int, zones: list[str]) -> dict[str, pd.DataFrame]:
    """Year source data of item 1: load lambda_{z,y} D (or the hourly table), fuel gamma_{f,y} phi and the exogenous
    fleet K0_{r,y}, P0_{r,y} of `existing_by_year` in place of the resources.csv fleet; availability as in the case."""
    out = dict(tables)
    if inputs.hourly is not None:
        out["load"] = inputs.hourly[k]
    else:
        load = tables["load"]
        out["load"] = load.assign(demand_mw=load["demand_mw"] * load["zone"].map(dict(zip(zones, inputs.load_factor[:, k]))))
    if "fuel_prices" in tables:
        fuel = tables["fuel_prices"]
        gamma = dict(zip(inputs.hubs, inputs.price[:, k]))
        out["fuel_prices"] = fuel.assign(price_usd_mmbtu=fuel["price_usd_mmbtu"] * fuel["fuel_hub"].map(gamma))
    out["resources"] = tables["resources"].assign(k0_mw=inputs.k0[:, k])
    return out


def transform(tables: dict[str, pd.DataFrame], manifest: dict, cfg: MyConfig, model_year: int, zones: list[str]
              ) -> tuple[tsmod.Applied, ...]:
    """The aggregation of every model year with the case's `ts.*` settings (item 2); a 7.1 load error names the year."""
    inputs = year_inputs(tables, cfg, zones)
    if inputs.hourly is not None:     # `load.csv` is then in no year's LP; validate it as under shared (7.0.16 item 8)
        read_source({"periods": tables["periods"], "load": tables["load"]}, D.days_in_year(model_year), zones)
    out = []
    for k, year in enumerate(cfg.years):
        try:
            out.append(tsmod.apply(year_tables(tables, inputs, k, zones), manifest, model_year, D.days_in_year(model_year), zones))
        except DataError as exc:
            raise DataError(f"my.ts = per_year, model year {year}: {exc}") from exc
    return tuple(out)
