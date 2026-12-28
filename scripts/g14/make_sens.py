#!/usr/bin/env python3
"""Gate 14, G14-2 (builder): write the five data-only sensitivity cases of gate-14.md C14-4 from the G14-1 tables.

(a) imports: load minus the derived monthly net import, flat within the month.  (b) CO2: RGGI allowance cost added to `vom_usd_mwh`
of the listed Virginia units.  (c) outages: `k0_mw` of fossil and hydro units times (1 - class outage factor); in a fixed-fleet run
this is the same LP as lower availability.  (d) distribution solar: the plants below 69 kV removed.  (e) all four.
Input tables only; every changed cell gets a provenance override. Cases are written outside the repo (they are rebuilt from the tables).
Usage: python scripts/g14/make_sens.py <out dir> [a b c d e]
"""
from __future__ import annotations

import hashlib
import shutil
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
BASE, G14 = ROOT / "cases/pjm_dom_2023", ROOT / "cases/raw/pjm_dom_2023/g14"
RUNS = {"a": "a", "b": "b", "c": "c", "d": "d", "e": "abcd"}
TODAY = "2026-12-28"
DERATED = ("coal", "combined_cycle", "ct_gas", "ct_oil", "ct_other", "diesel", "steam_gas", "steam_other", "hydro")   # C14-4 (c): fossil and hydro
FOSSIL = ("coal", "gas", "distillate")   # as in sens_b_co2.csv; landfill gas, waste and wood units are not derated (G14-4 finding)


def cell(rid: str, column: str, source: str, vintage: str, basis: str, confidence: str) -> dict:
    return {"table": "resources", "row_key": rid, "column": column, "source_id": source, "vintage": vintage, "retrieved": TODAY,
            "method": "derived", "basis": basis, "confidence": confidence, "est_level": 4}


def override(cells: pd.DataFrame, new: list[dict]) -> pd.DataFrame:
    """Replace the override of each (row, column) in `new`; column lists of existing rows are split first."""
    c = cells.assign(column=cells["column"].str.split(",")).explode("column")
    c["column"] = c["column"].str.strip()
    add = pd.DataFrame(new)
    key = pd.MultiIndex.from_frame(add[["row_key", "column"]])
    c = c[~pd.MultiIndex.from_frame(c[["row_key", "column"]]).isin(key) | (c["table"] != "resources")]
    return pd.concat([c, add], ignore_index=True)


def imports(load: pd.DataFrame, periods: pd.DataFrame, column: str) -> pd.DataFrame:
    flat = pd.read_csv(G14 / "sens_a_net_imports.csv").set_index("month")[column]
    start = load["period_id"].map(pd.to_datetime(periods.set_index("period_id")["source_start_date"]))
    month = (start + pd.to_timedelta((load["t"] - 1) // 24, unit="D")).dt.month
    out = load.assign(demand_mw=(load["demand_mw"] - month.map(flat)).round(2))
    if (out["demand_mw"] <= 0).any():
        raise SystemExit("load not positive after imports")
    return out


def build(run: str, out: Path) -> Path:
    steps, dest = RUNS[run], out / f"pjm_dom_2023_g14{run}"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(BASE, dest)
    res, cells = pd.read_csv(dest / "resources.csv"), pd.read_csv(dest / "provenance_cells.csv")
    new: list[dict] = []
    if "a" in steps:
        column = "net_import_run_e_flat_mw" if run == "e" else "net_import_flat_mw"
        imports(pd.read_csv(dest / "load.csv"), pd.read_csv(dest / "periods.csv"), column).to_csv(dest / "load.csv", index=False, lineterminator="\n")
        meta = pd.read_csv(dest / "load_meta.csv")
        meta["method"], meta["confidence"], meta["est_level"] = "derived", "low", 2
        meta["basis"] = meta["basis"] + f"; Gate 14 run ({run}): minus the derived monthly net import, flat within the month (cases/raw/pjm_dom_2023/g14/sens_a_net_imports.csv, {column})"
        meta.to_csv(dest / "load_meta.csv", index=False, lineterminator="\n")
    if "d" in steps:
        gone = set(pd.read_csv(G14 / "sens_d_dist_solar.csv")["resource_id"])
        res = res[~res["resource_id"].isin(gone)]
        cells = cells[~cells["row_key"].isin(gone)]
        for name in ("availability.csv.gz", "availability_meta.csv"):
            t = pd.read_csv(dest / name)
            t[~t["resource_id"].isin(gone)].to_csv(dest / name, index=False, lineterminator="\n")
    if "b" in steps:
        co2 = pd.read_csv(G14 / "sens_b_co2.csv").set_index("resource_id")
        defl = pd.read_csv(dest / "deflator.csv").set_index("year")["gdp_deflator_index"]
        hit = res["resource_id"].isin(co2.index)
        if not (res.loc[hit, "dollar_year"] == 2023).all():
            raise SystemExit("CO2 adder assumes 2023 dollars in resources.csv")
        adder = res.loc[hit, "resource_id"].map(co2["co2_adder_usd_mwh_2024"]) * float(defl.loc[2023] / defl.loc[2024])
        res.loc[hit, "vom_usd_mwh"] = (res.loc[hit, "vom_usd_mwh"] + adder).round(4)
        new += [cell(r, "vom_usd_mwh", "epa_ghg_factors", "2023", "Gate 13 variable cost plus the 2023 RGGI allowance cost of the unit "
                     "(cases/raw/pjm_dom_2023/g14/sens_b_co2.csv, in 2023 dollars); Gate 14 run (b)", "medium") for r in res.loc[hit, "resource_id"]]
    if "c" in steps:
        rate = pd.read_csv(G14 / "sens_c_outages.csv").set_index("tech")["derate_frac"]
        hit = res["tech"].isin(DERATED) & (res["fuel"].isin(FOSSIL) | (res["tech"] == "hydro"))
        res.loc[hit, "k0_mw"] = (res.loc[hit, "k0_mw"] * (1.0 - res.loc[hit, "tech"].map(rate))).round(4)
        new += [cell(r, "k0_mw", "imm", "SOM 2023", "EIA-860 capacity times (1 - EFOF - EPOF - EMOF) of the unit's class, 2023, PJM-wide "
                     "(cases/raw/pjm_dom_2023/g14/sens_c_outages.csv); Gate 14 run (c)", "medium") for r in res.loc[hit, "resource_id"]]
    res.to_csv(dest / "resources.csv", index=False, lineterminator="\n")
    (override(cells, new) if new else cells).to_csv(dest / "provenance_cells.csv", index=False, lineterminator="\n")
    src = pd.concat([pd.read_csv(dest / "sources.csv"), pd.read_csv(G14 / "sources_g14.csv")]).drop_duplicates("source_id")
    src.to_csv(dest / "sources.csv", index=False, lineterminator="\n")
    cfg = yaml.safe_load((dest / "case.yaml").read_text())
    cfg["case_id"] = dest.name
    cfg["description"] = f"{cfg['description']}; Gate 14 data-only sensitivity run ({run})"
    for entry in cfg["tables"].values():
        entry["sha256"] = hashlib.sha256((dest / entry["file"]).read_bytes()).hexdigest()
    (dest / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return dest


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    for r in sys.argv[2:] or list(RUNS):
        print(build(r, out))
