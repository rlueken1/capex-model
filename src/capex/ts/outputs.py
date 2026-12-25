"""Hook 13 outputs and fingerprint component (formulation 7.1.9, 8.10, 8.13)."""
from __future__ import annotations

import hashlib
import json

import pandas as pd

from .aggregate import AGGREGATION_VERSION
from ..multiyear.config import HOURLY_BY_YEAR
from .config import INTER_PERIOD


def _stack(frames: list[pd.DataFrame], years: tuple[int, ...]) -> pd.DataFrame:
    """Per-year tables under the leading key column `year` (formulation 7.0.12 item 6)."""
    out = pd.concat([f.assign(year=y) for f, y in zip(frames, years)], ignore_index=True)
    return out[["year", *frames[0].columns]]


def _by_year(case) -> dict[str, pd.DataFrame]:
    """`my.ts = per_year`: `periods_by_year` in place of `periods`; `block_map`, `ts_fit`, `ts_rescale` keyed by year."""
    years, records = case.my.cfg.years, [c.ts for c in case.my.cases]
    return {"periods_by_year": _stack([r.periods for r in records], years),
            "block_map": _stack([c.block_map for c in case.my.cases], years),
            "ts_fit": _stack([r.fit for r in records], years), "ts_rescale": _stack([r.rescale for r in records], years)}


def output_tables(case) -> dict[str, pd.DataFrame]:
    """`periods`, `block_map` and, for clustered runs, `ts_fit` and `ts_rescale` (written as CSV by the run). Multi-year:
    the per-year set under `my.ts = per_year`; with `load_hourly_by_year` on shared periods `ts_rescale` per year."""
    rec, my = case.ts, case.my
    if my is not None and my.cfg.per_year:
        return _by_year(case)
    tables = {"periods": rec.periods, "block_map": case.block_map}
    if rec.fit is not None:
        hourly = my is not None and HOURLY_BY_YEAR in case.tables
        rescale = _stack([c.ts.rescale for c in my.cases], my.cfg.years) if hourly else rec.rescale
        tables |= {"ts_fit": rec.fit, "ts_rescale": rescale}
    return tables


def meta_json(case) -> str:
    """`periods_meta.json`: config, features and dropped series, forced picks, merge history and its hash; one such
    object per model year under `by_year` with `my.ts = per_year`."""
    meta = case.ts.meta
    if case.my is not None and case.my.cfg.per_year:
        meta = {"by_year": {str(y): c.ts.meta for y, c in zip(case.my.cfg.years, case.my.cases)}}
    return json.dumps(meta, indent=2, sort_keys=True, default=str) + "\n"


def _sha(table: pd.DataFrame) -> str:
    return hashlib.sha256(table.to_csv(index=False).encode()).hexdigest()


def fingerprint_component(case) -> dict:
    """F-0.5 cases only: `ts.*` and `storage.inter_period` in effect (defaults written out), aggregation code version,
    `seed: none` and the SHA-256 of `periods.csv` (`periods_by_year.csv` under `my.ts = per_year`) and `block_map.csv`."""
    tables = output_tables(case)
    periods = tables["periods_by_year"] if "periods_by_year" in tables else tables["periods"]
    return {"config": case.ts.config.as_dict(), INTER_PERIOD: (case.switches or {}).get(INTER_PERIOD, "flagged"),
            "aggregation_version": AGGREGATION_VERSION, "seed": "none", "periods_sha256": _sha(periods),
            "block_map_sha256": _sha(tables["block_map"])}
