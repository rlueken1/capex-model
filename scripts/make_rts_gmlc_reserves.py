#!/usr/bin/env python3
"""Write cases/raw/rts_gmlc_reserves/ (Gate 9, G9-7): RTS-GMLC reserve products, requirements, eligibility, capability and the
ORDC curves O2 / O8 of docs/gates/gate-9.md sections 2, 3 and 5. Deterministic; no network.

The tables are STAGED under cases/raw/: the loader of F-0.9 rejects unknown table names, so the `*_res` case variants are left to
the builder (G9-5), who lists these files in their case.yaml. Table and column names are provisional until the F-0.10 data-schema
is final: rename them in `TABLES` only (one line per table).

Usage: python scripts/make_rts_gmlc_reserves.py [--out DIR]
"""
from __future__ import annotations

import argparse
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "cases"
RAW = CASES / "raw" / "rts_gmlc" / "RTS_Data"
OUT = CASES / "raw" / "rts_gmlc_reserves"

# internal table name -> (file name, {internal column -> written column}). Columns not listed keep their internal name.
TABLES = {
    "products": ("reserve_products.csv", {}),
    "areas": ("reserve_areas.csv", {}),
    "requirements": ("reserve_requirements.csv.gz", {}),
    "requirements_meta": ("reserve_requirements_meta.csv", {}),
    "eligibility": ("reserve_eligibility_{case}.csv", {}),
    "ordc": ("ordc_curve.csv", {}),
    "cells": ("provenance_cells.csv", {}),
    "sources": ("sources.csv", {}),
}

SRC, VINTAGE, RETRIEVED_SRC = "rts_gmlc", "rts_gmlc@3ece0d3", "2026-11-26"
ASRC, AVINTAGE, ARETRIEVED = "rts_gmlc_reserves_assumed", "G9-7", "2026-12-25"
ASRC_DESC = ("Assumed reserve inputs of the RTS-GMLC reserve runs (docs/gates/gate-9.md, DECISIONS 148): ORDC curves O2 and O8, sustain "
             "duration 1 h, candidate battery ramp 1/min and eligibility, VRE and linked-storage ineligibility; not PJM data "
             "(scripts/make_rts_gmlc_reserves.py)")

ZONES_3 = ["r1", "r2", "r3"]
SPIN_FRAC = 0.030          # DAY_AHEAD_regional_Spin_Up_R{1,2,3} = 3.000 % of area load in every hour (back-tested in the test file)
SUSTAIN_H = 1.0
BATTERY_RR = 1.0           # ramp fraction per minute, candidate batteries
VOLL = 10000.0
PRODUCTS = ["spin_up", "reg_up", "flex_up"]
SOURCE_PRODUCT = {"spin_up": "Spin_Up_R1", "reg_up": "Reg_Up", "flex_up": "Flex_Up"}
SERIES_FILE = {"reg_up": "Reg_Up", "flex_up": "Flex_Up"}
SOURCE_CATEGORY = {"gas_ct": "Gas CT", "gas_cc": "Gas CC", "oil_ct": "Oil CT", "oil_st": "Oil ST", "coal": "Coal",
                   "solar_pv": "Solar PV", "wind": "Wind", "csp": "CSP"}       # reserves.csv "Eligible Device SubCategories"
VRE = ("solar_pv", "wind", "csp")
THERMAL = ("gas_ct", "gas_cc", "oil_ct", "oil_st", "coal")

# eligibility case -> (case directory whose resources.csv it keys on, copper plate?)
ELIG_CASES = {
    "rts_gmlc": ("rts_gmlc", False),
    "rts_gmlc_px": ("rts_gmlc_px", False),
    "rts_gmlc_px_cp": ("rts_gmlc_px_cp", True),
    "rts_gmlc_x": ("rts_gmlc_x", False),                 # also rts_gmlc_x_my and the alternate-year variant of rts_gmlc_x
    "rts_gmlc_x_lcstor": ("rts_gmlc_x_lcstor", False),
    "rts_gmlc_x_lcstor_1z": ("rts_gmlc_x_lcstor_1z", True),
    "rts_gmlc_x_my_prm": ("rts_gmlc_x_my_prm", False),
}
LOAD_1Z = CASES / "rts_gmlc_x_lcstor_1z" / "load.csv"    # only its zone id is used

# ORDC (gate-9.md section 3). Steps shallow -> deep; width as a multiple of the requirement R of the hour.
O2 = {"spin_up": [(0.10, 300.0), (1.00, 850.0)], "reg_up": [(1.00, 900.0)], "flex_up": [(1.00, 250.0)]}
O8_PENALTY = [304.0, 521.0, 846.0, 1303.0, 1908.0, 2660.0, 3538.0, 4503.0]
O8_WIDTH = 0.25


def meta(method: str, basis: str, confidence: str, src: str = SRC, est_level: int | None = None) -> dict:
    observed = src == SRC
    return dict(source_id=src, vintage=VINTAGE if observed else AVINTAGE, retrieved=RETRIEVED_SRC if observed else ARETRIEVED,
                method=method, basis=basis, confidence=confidence, est_level="" if est_level is None else est_level)


def assumed(basis: str, confidence: str = "low") -> dict:
    return meta("assumed", basis, confidence, ASRC)


def source_reserves() -> pd.DataFrame:
    return pd.read_csv(RAW / "SourceData" / "reserves.csv").set_index("Reserve Product")


def hourly_source(name: str, periods: pd.DataFrame) -> np.ndarray:
    """System-wide day-ahead requirement in (period_id, t) order of `periods` (72 h blocks from source_start_date)."""
    d = pd.read_csv(RAW / "timeseries_data_files" / "Reserves" / f"DAY_AHEAD_regional_{name}.csv")
    d = d.melt(id_vars=["Year", "Month", "Day"], var_name="hour", value_name="mw")
    stamp = pd.to_datetime(d[["Year", "Month", "Day"]]) + pd.to_timedelta(d["hour"].astype(int) - 1, unit="h")
    s = pd.Series(d["mw"].to_numpy(float), index=stamp).sort_index()
    hours = np.concatenate([pd.date_range(start, periods=72, freq="h").to_numpy() for start in periods["source_start_date"]])
    out = s.reindex(pd.DatetimeIndex(hours))
    assert out.notna().all(), name
    return out.to_numpy()


def product_table() -> tuple[pd.DataFrame, pd.DataFrame]:
    src = source_reserves()
    rows, cells = [], []
    for k in PRODUCTS:
        tau = float(src.loc[SOURCE_PRODUCT[k], "Timeframe (sec)"]) / 60.0
        rows.append(dict(product_id=k, direction="up", response_time_min=tau, sustain_h=SUSTAIN_H, nests_into="",
                         area_scope="zone" if k == "spin_up" else "system", in_set_s1=int(k == "spin_up"), in_set_s3=1,
                         **meta("observed", f"reserves.csv {SOURCE_PRODUCT[k]}: Timeframe (sec) / 60, Direction, Eligible Regions "
                                            "(spin per area R1-R3, the others over (1,2,3))", "high")))
        cells.append(dict(table="products", row_key=k, column="sustain_h",
                          **assumed("assumed 1 h (one model time step): RTS-GMLC gives only the response time; gate-9.md F9-0-2, q8")))
        cells.append(dict(table="products", row_key=k, column="nests_into",
                          **assumed("assumed blank: RTS-GMLC products are not documented as nested (gate-9.md section 1)", "medium")))
        for col in ("in_set_s1", "in_set_s3"):
            cells.append(dict(table="products", row_key=k, column=col,
                              **assumed("assumed: test product sets S1 and S3 (gate-9.md section 1, owner q2)", "high")))
    return pd.DataFrame(rows), pd.DataFrame(cells)


def area_table(zone_1z: str | None) -> pd.DataFrame:
    rows = []
    if zone_1z is None:
        for z in ZONES_3:
            rows.append(dict(reserve_area=z, zone=z, **meta("observed", "reserves.csv Eligible Regions of Spin_Up_R1..R3 = bus.csv Area = zone", "high")))
        rows += [dict(reserve_area="system", zone=z, **meta("observed", "reserves.csv Eligible Regions (1,2,3) of Reg_Up, Flex_Up", "high"))
                 for z in ZONES_3]
    else:
        b = "derived: the three areas merged with the three zones into one copper plate; area spin requirements are pooled"
        rows = [dict(reserve_area=a, zone=zone_1z, **meta("derived", b, "low", est_level=1)) for a in (zone_1z, "system")]
    return pd.DataFrame(rows)


def requirement_tables(periods: pd.DataFrame, spin_areas: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Requirement R(product, area, period, t) = load_frac * load of the area's zones (of the CASE) + requirement_mw."""
    pid = np.repeat(periods["period_id"].to_numpy(), 72)
    t = np.tile(np.arange(1, 73), len(periods))
    parts, metas = [], []
    for k in PRODUCTS:
        for a in (spin_areas if k == "spin_up" else ["system"]):
            frac = SPIN_FRAC if k == "spin_up" else 0.0
            mw = np.zeros(len(pid)) if k == "spin_up" else hourly_source(SERIES_FILE[k], periods)
            parts.append(pd.DataFrame(dict(product_id=k, reserve_area=a, period_id=pid, t=t, load_frac=frac, requirement_mw=mw)))
            if k == "spin_up":
                m = meta("derived", "DAY_AHEAD_regional_Spin_Up_R{1,2,3}.csv = 3.000 % of area load (DAY_AHEAD_regional_Load) in every "
                                    "hour; stored as a load fraction so it follows case load scaling (gate-9.md F9-0-4); requirement_mw = 0",
                         "high", est_level=1)
            else:
                m = meta("observed", f"DAY_AHEAD_regional_{SERIES_FILE[k]}.csv hourly MW, system-wide, mapped to periods.csv "
                                     "source_start_date; not rescaled with case load; reserves.csv single MW value not used", "high")
            metas.append(dict(product_id=k, reserve_area=a, load_frac=frac, **m))
    return pd.concat(parts, ignore_index=True), pd.DataFrame(metas)


def ordc_table(spin_areas: list[str]) -> pd.DataFrame:
    norm = NormalDist()
    # O8: VOLL * P(loss > reserve at the step midpoint), sigma = R; step s (1 = shallow) covers [2 - 0.25 s, 2.25 - 0.25 s] * R.
    derived = [round(VOLL * (1.0 - norm.cdf(2.0 - O8_WIDTH * s + O8_WIDTH / 2))) for s in range(1, 9)]
    assert derived == [int(p) for p in O8_PENALTY], derived
    o2b = "assumed test curve O2 (gate-9.md section 3; shape and levels of PJM's two-step curve as recalled, not sourced); "
    o2_step = {("spin_up", 1): "300 $/MWh on an extension of 10 % above the requirement",
               ("spin_up", 2): "850 $/MWh on the requirement",
               ("reg_up", 1): "one step 900 $/MWh (order by quality, distinct to avoid ties)",
               ("flex_up", 1): "one step 250 $/MWh (order by quality, distinct to avoid ties)"}
    rows = []
    for curve in ("O2", "O8"):
        for k in (PRODUCTS if curve == "O2" else ["spin_up"]):
            steps = O2[k] if curve == "O2" else [(O8_WIDTH, p) for p in O8_PENALTY]
            for a in (spin_areas if k == "spin_up" else ["system"]):
                for s, (width, pen) in enumerate(steps, start=1):
                    basis = (o2b + o2_step[k, s]) if curve == "O2" else (
                        "assumed sensitivity curve O8 (gate-9.md section 3): 8 steps of 0.25 R over 0-2 R; penalty = VOLL x "
                        "P(loss > reserve at step midpoint), normal error with sigma = R")
                    rows.append(dict(curve_id=curve, product_id=k, reserve_area=a, step_s=s, width_req_frac=width,
                                     penalty_usd_mwh=pen, unbounded=int(s == len(steps)), dollar_year=2024, **assumed(basis)))
    return pd.DataFrame(rows)


def tech_values(res: pd.DataFrame, column: str) -> dict:
    """tech -> median over existing units of column / k0_mw (all units of a CT / CC tech share one value in gen.csv)."""
    e = res[(res["status"] == "existing") & res[column].notna() & (res["k0_mw"] > 0)]
    return (e[column] / e["k0_mw"]).groupby(e["tech"]).median().to_dict()


def eligibility_table(res: pd.DataFrame, pool: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """One row per (resource, product). `pool` supplies the existing-unit ramp and min-load fractions for candidates."""
    ramp, pmin = tech_values(pool, "x_ramp_mw_min"), tech_values(pool, "x_pmin_mw")
    tau = dict(zip(products["product_id"], products["response_time_min"]))
    rows = []
    for r in res.sort_values("resource_id").itertuples():
        cand, tech = r.status == "candidate", r.tech
        battery = tech.startswith("battery") and not bool(r.long_duration)
        listed = tech in SOURCE_CATEGORY
        ok = (listed and tech not in VRE) or (cand and battery)
        rr, mload = np.nan, np.nan
        if cand and battery:
            rr = BATTERY_RR
            m = assumed("assumed: candidate batteries eligible for all products with ramp 1/min (the source has no batteries); "
                        "gate-9.md q7")
        elif cand and listed:
            rr = ramp[tech]
            mload = pmin[tech] if tech in THERMAL else np.nan
            m = meta("derived", f"candidate {tech}: ramp MW/min and PMin over PMax of the existing {tech} units (median; gen.csv)"
                                + ("; not eligible: variable renewables are excluded (assumed, gate-9.md q7)" if tech in VRE else ""),
                     "medium", est_level=3)
        elif listed:
            rr = float(r.x_ramp_mw_min) / float(r.k0_mw)
            mload = float(r.x_pmin_mw) / float(r.k0_mw) if tech in THERMAL else np.nan
            if tech in VRE:
                m = assumed("assumed deviation (gate-9.md q7): the source list includes this category (see eligible_source_list) "
                            "but variable renewables are not eligible here; ramp from gen.csv", "medium")
            else:
                m = meta("derived", "reserves.csv eligible subcategory; ramp_frac_min = gen.csv Ramp Rate MW/Min / PMax MW; "
                                    "min_load_frac = PMin / PMax", "high", est_level=1)
        elif bool(r.long_duration):
            m = assumed("assumed: linked long-duration storage is not eligible (gate-9.md F9-0-5: eligible and linked is a DataError)")
        elif cand:
            raise ValueError(f"no eligibility rule for candidate {r.resource_id} ({tech})")
        else:
            m = meta("observed", "reserves.csv Eligible Device SubCategories does not list hydro, nuclear, rooftop PV or storage", "high")
        for k in PRODUCTS:
            frac = min(rr * tau[k], 1.0) if np.isfinite(rr) else np.nan
            cap10 = min(rr * 10.0, 1.0) if np.isfinite(rr) else np.nan
            rows.append(dict(resource_id=r.resource_id, product_id=k, zone=r.zone, tech=tech, status=r.status, k0_mw=float(r.k0_mw),
                             eligible=int(ok), eligible_source_list=int(listed), response_time_min=tau[k], ramp_frac_min=rr,
                             capability_frac=frac if ok else 0.0,
                             capability_mw=np.nan if cand else (frac * r.k0_mw if ok else 0.0),
                             capability_10min_mw=np.nan if cand else (cap10 * r.k0_mw if ok else 0.0),
                             min_load_frac=mload, **m))
    return pd.DataFrame(rows)


def write(name: str, df: pd.DataFrame, out: Path, **fmt) -> None:
    file, rename = TABLES[name]
    path = out / file.format(**fmt)
    path.parent.mkdir(parents=True, exist_ok=True)
    df = df.rename(columns=rename)
    if path.suffix == ".gz":        # mtime 0, no embedded name -> byte-reproducible
        with open(path, "wb") as fh:
            df.to_csv(fh, index=False, float_format="%.10g", lineterminator="\n",
                      compression={"method": "gzip", "mtime": 0, "filename": ""})
    else:
        df.to_csv(path, index=False, float_format="%.10g", lineterminator="\n")


def build(out: Path = OUT) -> None:
    periods = pd.read_csv(CASES / "rts_gmlc" / "periods.csv")
    zone_1z = str(pd.read_csv(LOAD_1Z, usecols=["zone"])["zone"].iloc[0])
    products, cells = product_table()
    write("products", products, out)
    write("cells", cells, out)
    for sub, z1, spin in (("", None, ZONES_3), ("1z", zone_1z, [zone_1z])):
        d = out / sub if sub else out
        write("areas", area_table(z1), d)
        req, req_meta = requirement_tables(periods, spin)
        write("requirements", req, d)
        write("requirements_meta", req_meta, d)
        write("ordc", ordc_table(spin), d)
    for case, (case_dir, _) in ELIG_CASES.items():
        import yaml
        manifest = yaml.safe_load((CASES / case_dir / "case.yaml").read_text())
        res = pd.read_csv((CASES / case_dir / manifest["tables"]["resources"]["file"]).resolve())
        # candidates take the ramp of the full existing fleet of rts_gmlc (the x cases retire some units)
        pool = pd.read_csv(CASES / "rts_gmlc" / "resources.csv")
        write("eligibility", eligibility_table(res, pool, products), out, case=case)
    common = pd.read_csv(ROOT / "data" / "common" / "sources.csv", dtype=str, keep_default_na=False)
    write("sources", pd.concat([common, pd.DataFrame([{"source_id": ASRC, "description": ASRC_DESC}])]), out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, default=OUT)
    build(ap.parse_args().out)
