"""Hook 13 outputs and fingerprint component (formulation 7.1.9, 8.10, 8.13)."""
from __future__ import annotations

import hashlib
import json

import pandas as pd

from .aggregate import AGGREGATION_VERSION
from .config import INTER_PERIOD


def output_tables(case) -> dict[str, pd.DataFrame]:
    """`periods`, `block_map` and, for clustered runs, `ts_fit` and `ts_rescale` (written as CSV by the run)."""
    rec = case.ts
    tables = {"periods": rec.periods, "block_map": case.block_map}
    if rec.fit is not None:
        tables |= {"ts_fit": rec.fit, "ts_rescale": rec.rescale}
    return tables


def meta_json(case) -> str:
    """`periods_meta.json`: config, features and dropped series, forced picks, merge history and its hash."""
    return json.dumps(case.ts.meta, indent=2, sort_keys=True, default=str) + "\n"


def _sha(table: pd.DataFrame) -> str:
    return hashlib.sha256(table.to_csv(index=False).encode()).hexdigest()


def fingerprint_component(case) -> dict:
    """F-0.5 cases only: `ts.*` and `storage.inter_period` in effect (defaults written out), aggregation code version,
    `seed: none` and the SHA-256 of `periods.csv` and `block_map.csv`."""
    return {"config": case.ts.config.as_dict(), INTER_PERIOD: (case.switches or {}).get(INTER_PERIOD, "flagged"),
            "aggregation_version": AGGREGATION_VERSION, "seed": "none", "periods_sha256": _sha(case.ts.periods),
            "block_map_sha256": _sha(case.block_map)}
