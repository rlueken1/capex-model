"""G7-10a (gate-7.md D7-4, DECISIONS 102(9)): write cases/rts_gmlc_x_lcstor_1z, the reduced-zone fallback of `rts_gmlc_x_lcstor`.

The three zones become one copper plate `rts` (no links); load is summed by hour. Existing units only change zone. Candidate
thermal and storage columns that are identical across zones are merged per tech (build limits summed); VRE candidates keep one
column per source zone because their availability profiles differ. Deterministic; every changed cell is `derived`.

Usage: python scripts/g7/make_lcstor_1z.py"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from convert_rts_gmlc import write_csv  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SRC = REPO / "cases" / "rts_gmlc_x_lcstor"
DST = REPO / "cases" / "rts_gmlc_x_lcstor_1z"
ZONE = "rts"
PROV = dict(source_id="rts_gmlc_x_assumed", vintage="G7-10a", retrieved="2026-12-24", method="derived", confidence="low", est_level=1)
ZONE_BASIS = "derived: the three rts_gmlc zones merged into one copper plate, no links (D7-4 reduced-zone fallback)"
LOAD_BASIS = "derived: hourly sum of the three zone loads of rts_gmlc_x (gross, copper plate)"
MERGE_BASIS = "derived: identical candidate columns of zones r1-r3 merged per tech, build limits summed (D7-4 reduced-zone fallback)"
NOT_COMPARED = ["resource_id", "zone", "xmax_mw", "xmax_mwh", "basis"]


def merge_resources(res: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """(one-zone resources, {source resource_id: merged id}); dropped ids are exactly those merged into another row's id."""
    merged = (res["status"] == "candidate") & res["type"].isin(["TH", "ST"])
    rows, ids = [], {}
    for tech, group in res[merged].groupby("tech", sort=True):
        values = group.drop(columns=NOT_COMPARED)
        assert len(values.drop_duplicates()) == 1, f"candidate {tech} differs between zones: cannot merge"
        row = group.iloc[0].copy()
        row["resource_id"] = f"x_{ZONE}_{tech}"
        row["xmax_mw"], row["xmax_mwh"] = group["xmax_mw"].sum(min_count=1), group["xmax_mwh"].sum(min_count=1)
        row["basis"] = f"{MERGE_BASIS}; first source row: {row['basis']}"
        rows.append(row)
        ids |= {r: row["resource_id"] for r in group["resource_id"]}
    out = pd.concat([res[~merged], pd.DataFrame(rows)], ignore_index=True).assign(zone=ZONE)
    return out, ids


def merge_cells(cells: pd.DataFrame, res: pd.DataFrame, ids: dict[str, str]) -> pd.DataFrame:
    """Source per-cell provenance re-keyed to the merged ids (first source zone wins), plus a `derived` override of every zone cell."""
    cells = cells[cells["table"] == "resources"].assign(row_key=lambda d: d["row_key"].replace(ids))
    cells = cells.assign(column=cells["column"].str.split(",")).explode("column")
    cells = cells[cells["column"] != "zone"].drop_duplicates(["row_key", "column"])
    zone = pd.DataFrame([dict(table="resources", row_key=r, column="zone", basis=ZONE_BASIS, **PROV) for r in res["resource_id"]])
    return pd.concat([cells, zone], ignore_index=True)[cells.columns]


def main() -> None:
    cfg = yaml.safe_load((SRC / "case.yaml").read_text())
    tables = cfg["tables"]
    path = {k: (SRC / v["file"]).resolve() for k, v in tables.items()}
    res, ids = merge_resources(pd.read_csv(path["resources"]))
    load = pd.read_csv(path["load"]).groupby(["period_id", "t"], as_index=False, sort=False)["demand_mw"].sum()
    load.insert(0, "zone", ZONE)
    load["demand_mw"] = load["demand_mw"].round(4)
    meta = pd.read_csv(path["load_meta"]).iloc[:1].assign(zone=ZONE, basis=LOAD_BASIS, **PROV)
    zones = pd.DataFrame([dict(zone_id=ZONE, name="RTS-GMLC single zone (copper plate, regions 1-3 merged)", rto="RTS-GMLC",
                               basis=ZONE_BASIS, **{k: v for k, v in PROV.items() if k != "est_level"})])
    assumptions = pd.read_csv(SRC / "assumptions.csv")
    note = dict(id="Z1", parameter="zone_aggregation", applies_to="all zones", value="one copper-plate zone", method="derived",
                est_level=1, confidence="low", source_id=PROV["source_id"], basis=MERGE_BASIS, status="used")
    DST.mkdir(exist_ok=True)
    owned = {"zones": zones, "load": load, "load_meta": meta, "resources": res}
    for name, df in owned.items():
        write_csv(df, DST / f"{name}.csv")
    write_csv(merge_cells(pd.read_csv(SRC / "provenance_cells.csv"), res, ids), DST / "provenance_cells.csv")
    write_csv(pd.concat([assumptions, pd.DataFrame([note])[assumptions.columns]], ignore_index=True), DST / "assumptions.csv")
    out_tables = {}
    for name, spec in tables.items():
        if name == "links":
            continue
        file = f"{name}.csv" if name in owned else (spec["file"] if name in ("sources", "deflator") else f"../{path[name].parent.name}/{path[name].name}")
        out_tables[name] = {"file": file}
        if name != "sources":
            out_tables[name]["sha256"] = hashlib.sha256((DST / file).resolve().read_bytes()).hexdigest()
    cfg |= {"case_id": DST.name, "tables": out_tables,
            "description": "rts_gmlc_x_lcstor on one copper-plate zone (gate-7.md D7-4 reduced-zone fallback)"}
    (DST / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    (DST / "README.md").write_text(
        f"# cases/{DST.name}\n\nGenerated by `python scripts/g7/make_lcstor_1z.py` from `cases/rts_gmlc_x_lcstor` (deterministic). "
        "Reduced-zone fallback of gate-7.md D7-4 (DECISIONS 102(9)): one copper-plate zone, no links, hourly load summed, identical "
        "thermal and storage candidates merged per tech, VRE candidates kept per source zone. Test system, internal use only "
        "(DECISIONS 34). Changed cells are `derived`, confidence low.\n")


if __name__ == "__main__":
    main()
