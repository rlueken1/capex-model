"""Price ranges in non-unique hours (formulation 4.1, F-0.10; carry M8-7): the annual mean price at the low ends, the
solver point and the high ends of the price-setter intervals. Reporting only: written to `run.json` `price_range`."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _mean(price: pd.Series, weight: pd.Series) -> float | None:
    """Weighted annual mean; None (JSON null) when an interval end in it is infinite."""
    value = float(np.dot(price, weight) / weight.sum())
    return value if np.isfinite(value) else None


def _records(table: pd.DataFrame, names: dict[str, str]) -> list[dict]:
    """One record per group of the key columns `names` (column -> record key)."""
    lo, hi = (pd.to_numeric(table[c], errors="coerce") for c in ("price_lo", "price_hi"))
    wide = lo < hi
    ps = table.assign(lo=table["price"].mask(wide, lo), hi=table["price"].mask(wide, hi), wide=wide)
    return [{**{names[k]: v.item() if isinstance(v, np.generic) else v for k, v in zip(names, key)},
             "mean_lo": _mean(rows["lo"], rows["weight_hours"]),
             "mean_solver": _mean(rows["price"], rows["weight_hours"]),
             "mean_hi": _mean(rows["hi"], rows["weight_hours"]),
             "hours_nonunique": float(rows.loc[rows["wide"], "weight_hours"].sum())}
            for key, rows in ps.groupby(list(names), sort=False)]


def price_range(price_setter: pd.DataFrame | None, reserve: pd.DataFrame | None = None) -> list[dict]:
    """One record per zone (and model year) of a `price_setter` table, then one per (product, area) of a
    `reserve_price_setter` table: `mean_lo`, `mean_solver`, `mean_hi` and `hours_nonunique` (weighted h/yr with
    `price_lo` < `price_hi`; every other hour enters at the solver price). Empty without a price-setter table (no basic
    solution)."""
    out: list[dict] = []
    for table, names in ((price_setter, {"zone": "zone"}), (reserve, {"product": "product", "reserve_area": "area"})):
        if table is not None:
            year = {"year": "year"} if "year" in table.columns else {}
            out += _records(table, year | names)
    return out
