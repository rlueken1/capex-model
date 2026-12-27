"""Must-run watch (formulation 7.1.10; gate-5.md 8 e): zero-price hours and dispatch below Pmin for nuclear, coal, gas CC."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..data import read_manifest, read_tables, read_tolerances
from .sample import SYSTEM, Sample

WATCH_TECHS = ("nuclear", "coal", "gas_cc")
ZERO_PRICE = 0.01              # $/MWh: hours with the system price at or below it
COLUMNS = ["tech", "resource_id", "weighted_hours_below_pmin", "share_below_pmin", "energy_below_pmin_mwh"]


def _pmin(case_dir: Path, run_dir: Path) -> pd.DataFrame:
    """(resource_id, tech, pmin) of the watched units with `x_pmin_mw` given; a pool of the run carries the sum over its
    members (formulation 7.3.16 A.6)."""
    res = read_tables(case_dir, read_manifest(case_dir))["resources"]
    pmin = pd.to_numeric(res["x_pmin_mw"], errors="coerce") if "x_pmin_mw" in res.columns else pd.Series(np.nan, index=res.index)
    keep = res["tech"].isin(WATCH_TECHS) & (res["type"] == "TH") & pmin.notna()
    units = pd.DataFrame({"resource_id": res["resource_id"], "tech": res["tech"], "pmin": pmin})[keep]
    if not (run_dir / "pool_members.csv").exists():
        return units
    members = pd.read_csv(run_dir / "pool_members.csv").set_index("resource_id")["pool_id"]
    units["resource_id"] = units["resource_id"].map(members).fillna(units["resource_id"])
    return units.groupby(["resource_id", "tech"], as_index=False, sort=False)["pmin"].sum()


def _unit_rows(run_dir: Path, sample: Sample, units: pd.DataFrame, tol_q: float) -> list[dict]:
    """Weighted unit-hours with g < Pmin - tol_q (including g = 0), their share of all weighted hours and the energy below Pmin."""
    dispatch = pd.read_csv(run_dir / "dispatch.csv")
    weight = dict(zip(sample.periods["period_id"], sample.weights))
    total_h = 72 * sample.weights.sum()
    rows = []
    for unit in units.itertuples():
        g = dispatch[dispatch["resource"] == unit.resource_id]
        w = g["period"].map(weight).to_numpy()
        gap = unit.pmin - g["g_mw"].to_numpy()
        hours = float(w[gap > tol_q].sum())
        rows.append({"tech": unit.tech, "resource_id": unit.resource_id, "weighted_hours_below_pmin": hours,
                     "share_below_pmin": hours / total_h, "energy_below_pmin_mwh": float((w * np.maximum(gap, 0.0)).sum())})
    return rows


def _case_tol_q(case_dir: Path) -> float:
    """The case's own `tol_q_abs_mw` (case.yaml `tolerances`, read as the audit reads it)."""
    manifest = read_manifest(case_dir)
    dcpf = (manifest.get("switches") or {}).get("tx.model", "transport") == "dcpf"
    return read_tolerances(manifest, dcpf).tol_q_abs_mw


def must_run_watch(run_dir: Path, sample: Sample, case_dir: Path | None) -> pd.DataFrame:
    """`must_run_watch.csv`: a `system` row (weighted hours at pi <= $0.01) and, if `case_dir` is given, one row per watched unit."""
    price = sample.prices[SYSTEM if SYSTEM in sample.prices else next(iter(sample.prices))].mid
    zero_h = float((sample.weights * (price <= ZERO_PRICE).sum(axis=1)).sum())
    system = {"tech": "system", "resource_id": "system", "weighted_hours_below_pmin": zero_h,
              "share_below_pmin": zero_h / (72 * sample.weights.sum()), "energy_below_pmin_mwh": np.nan}
    units = [] if case_dir is None else _unit_rows(run_dir, sample, _pmin(case_dir, run_dir), _case_tol_q(case_dir))
    return pd.DataFrame([system, *units], columns=COLUMNS)
