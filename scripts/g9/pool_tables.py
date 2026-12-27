"""Member view of a pooled run's tables (formulation 7.3.16 A.6): `pool_members.csv` splits every pool pro rata, extensive
columns x `share`, everything else unchanged. For tools that match a run's resource ids to the case's `resources.csv`."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

MEMBERS = "pool_members.csv"
# MW, MWh and $/yr columns per table; the id column is `resource_id`, or `resource` in the hourly tables
EXTENSIVE = {
    "dispatch": ["g_mw", "curtail_mw", "charge_mw", "discharge_mw", "soc_mwh"],
    "storage": ["soc_mwh", "charge_mw", "discharge_mw"],
    "capacity": ["existing_mw", "new_mw", "existing_mwh", "new_mwh"],
    "reserve_awards": ["award_mw"],
    "rents": ["energy_revenue", "variable_cost", "fixed_cost", "profit", "revenue_identity_residual", "reserve_rev",
              "reserve_tiebreak_cost", "ucap_mw", "cap_rev"]}


def read_members(run_dir: Path) -> pd.DataFrame | None:
    """The run's `pool_members` table (plain or gzipped); None for a run without pools."""
    found = sorted(run_dir.glob(f"{MEMBERS}*"))
    return pd.read_csv(found[0]) if found else None


def by_member(name: str, table: pd.DataFrame, members: pd.DataFrame | None) -> pd.DataFrame:
    """Table `name` with one row per member in place of every pool row."""
    if members is None or name not in EXTENSIVE:
        return table
    key = "resource_id" if "resource_id" in table.columns else "resource"
    split = members.rename(columns={"resource_id": "member"})[["pool_id", "member", "share"]]
    out = table.merge(split, left_on=key, right_on="pool_id", how="left")
    share = out["share"].fillna(1.0)
    for column in [c for c in EXTENSIVE[name] if c in out.columns]:
        out[column] = out[column] * share
    out[key] = out["member"].fillna(out[key])
    return out[table.columns]


def objective_by_member(objective: pd.DataFrame, members: pd.DataFrame) -> pd.DataFrame:
    """The `objective` rows of a pool split pro rata to its members, so that a cost by technology includes pooled units."""
    split = members[["pool_id", "resource_id", "share"]]
    out = objective.merge(split, left_on="id", right_on="pool_id", how="left")
    share = out["share"].fillna(1.0)
    values = {c: out[c] * share for c in ("value_usd_yr", "pv_usd") if c in out}
    return out.assign(id=out["resource_id"].fillna(out["id"]), **values)[objective.columns]
