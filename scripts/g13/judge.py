#!/usr/bin/env python3
"""Judge of Gate 13 criteria C13-1 ... C13-4 (item G13-6; written from docs/gates/gate-13.md, not from the builder's scripts).

Without --eia* it reads committed files only: numbers that rest on a file the builder derived are labelled so, and numbers
that need the raw EIA files are NOT JUDGED. With --eia* the numbers are re-derived from the raw EIA files.
Verdict of a criterion: FAIL if any judged number fails, else INCOMPLETE if any is NOT JUDGED, else PASS.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

BUILDER = "builder file, not re-derived"
P5 = ("source_id", "vintage", "method", "basis", "confidence")
METHODS = {"observed", "derived", "estimated", "assumed"}
FOSSIL = {"coal", "gas", "distillate"}
HR_LO, HR_HI = 6.0, 20.0
CC_PM = {"CA", "CT", "CS", "CC"}
COAL = {"BIT", "SUB", "LIG", "ANT", "RC", "WC", "SGC"}
OIL = {"DFO", "RFO", "JF", "KER", "PC", "WO"}
STATES = {"VA", "NC", "WV"}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December"]
# class of this judge -> unit type of Table 12-1; bands of the criterion
IMM_TYPE = {"combined_cycle": "Combined Cycle", "ct_gas": "CT - Natural Gas", "coal": "Steam - Coal",
            "nuclear": "Nuclear", "solar": "Solar"}
VRE_FUEL = {"solar": {"SUN"}, "wind": {"WND"}, "hydro": {"WAT"}}


@dataclass
class Row:
    quantity: str
    value: object = None
    ref: object = None
    diff: str = ""
    band: str = ""
    status: str = "INFO"      # PASS | FAIL | NOT JUDGED | INFO
    note: str = ""
    judged: bool = True       # False: printed (with its own PASS/FAIL) but not part of the verdict


# ---------------------------------------------------------------- band logic
def band(quantity, value, ref, tol, note="", judged=True) -> Row:
    """|value / ref - 1| <= tol, edge included."""
    b = f"±{tol:.0%}"
    if ref is None or pd.isna(ref) or ref == 0:
        return Row(quantity, value, None, "", b, "NOT JUDGED", note or "no reference", judged)
    if value is None or pd.isna(value):
        return Row(quantity, value, ref, "", b, "FAIL", "no value in the case; " + note, judged)
    d = value / ref - 1
    return Row(quantity, value, ref, f"{d:+.2%}", b, "PASS" if abs(d) <= tol + 1e-12 else "FAIL", note, judged)


def at_most(quantity, value, limit, note="", judged=True, fmt="≤ {}") -> Row:
    ok = value is not None and not pd.isna(value) and value <= limit + 1e-12
    return Row(quantity, value, None, "", fmt.format(limit), "PASS" if ok else "FAIL", note, judged)


def at_least(quantity, value, limit, note="") -> Row:
    ok = value is not None and not pd.isna(value) and value >= limit - 1e-12
    return Row(quantity, value, None, "", f"≥ {limit}", "PASS" if ok else "FAIL", note)


def equal(quantity, value, target, note="") -> Row:
    return Row(quantity, value, target, "", "= " + str(target), "PASS" if value == target else "FAIL", note)


def info(quantity, value, note="") -> Row:
    return Row(quantity, value, note=note, judged=False)


def not_judged(quantity, note, ref=None) -> Row:
    return Row(quantity, None, ref, status="NOT JUDGED", note=note)


def verdict(rows) -> str:
    s = [r.status for r in rows if r.judged and r.status != "INFO"]
    if "FAIL" in s:
        return "FAIL"
    return "INCOMPLETE" if "NOT JUDGED" in s or not s else "PASS"


# ---------------------------------------------------------------- readers
def blank(s) -> pd.Series:
    s = pd.Series(s)
    return s.isna() | s.astype(str).str.strip().isin(["", "nan", "None", "."])


def num(s) -> pd.Series:
    return pd.to_numeric(pd.Series(s).astype(str).str.replace(",", "").str.strip(), errors="coerce")


def key(plant, gen) -> pd.Series:
    return num(plant).astype("Int64").astype(str) + "/" + pd.Series(gen).astype(str).str.strip()


def read_csv(path, **kw) -> pd.DataFrame:
    return pd.read_csv(path, **kw)


def read_case(case: Path, name: str, **kw):
    for n in (name, name + ".gz"):
        if (case / n).exists():
            return read_csv(case / n, **kw)
    return None


def workbook(folder: Path, pattern: str):
    """An xlsx whose name matches `pattern`, from extracted files or from any zip in `folder`."""
    rx = re.compile(pattern)
    for p in sorted(Path(folder).rglob("*.xlsx")):
        if rx.search(p.name):
            return p
    for z in sorted(Path(folder).rglob("*.zip")):
        with zipfile.ZipFile(z) as zf:
            for m in zf.namelist():
                if rx.search(Path(m).name):
                    return io.BytesIO(zf.read(m))
    raise FileNotFoundError(f"no workbook matching {pattern} in {folder}")


def clean(df) -> pd.DataFrame:
    df.columns = [re.sub(r"\s+", " ", str(c)).strip() for c in df.columns]
    return df


def load_eia860(folder: Path) -> dict:
    x = pd.ExcelFile(workbook(folder, r"^3_1_Generator.*\.xlsx$"))
    plant = clean(pd.read_excel(workbook(folder, r"^2___Plant.*\.xlsx$"), header=1))
    return {"operable": clean(x.parse("Operable", header=1)), "retired": clean(x.parse("Retired and Canceled", header=1)),
            "plant": plant[num(plant["Plant Code"]).notna()]}


def load_eia923(folder: Path) -> dict:
    x = pd.ExcelFile(workbook(folder, r"Schedules_2_3_4_5.*\.xlsx$"))
    sheet = {k: next(s for s in x.sheet_names if s.startswith(k)) for k in ("Page 1 Generation", "Page 5")}
    return {"page1": clean(x.parse(sheet["Page 1 Generation"], header=5)), "page5": clean(x.parse(sheet["Page 5"], header=4))}


def load_eia930(folder: Path) -> pd.DataFrame:
    parts = []
    for f in sorted(Path(folder).rglob("*SUBREGION*.csv")):
        d = clean(pd.read_csv(f, dtype=str))
        parts.append(d[(d["Balancing Authority"] == "PJM") & (d["Sub-Region"] == "DOM")])
    if not parts:
        raise FileNotFoundError(f"no EIA-930 SUBREGION csv in {folder}")
    d = pd.concat(parts)
    return pd.DataFrame({"mw": num(d["Demand (MW)"]).values,
                         "local_end": pd.to_datetime(d["Local Time at End of Hour"]).values,
                         "utc_end": pd.to_datetime(d["UTC Time at End of Hour"]).values}).sort_values("utc_end")


# ---------------------------------------------------------------- classes
def fuel_cat(code) -> str:
    c = str(code).strip()
    return ("coal" if c in COAL else "gas" if c == "NG" else "oil" if c in OIL else "nuclear" if c == "NUC"
            else "other")


def unit_class(pm, fuel) -> str:
    """This judge's class of an EIA prime mover and first energy source (Table 12-1 unit types)."""
    pm, f = str(pm).strip(), fuel_cat(fuel)
    if pm in CC_PM:
        return "combined_cycle"
    if pm == "GT":
        return {"gas": "ct_gas", "oil": "ct_oil"}.get(f, "ct_other")
    if pm == "ST":
        return {"coal": "coal", "nuclear": "nuclear", "gas": "steam_gas", "oil": "steam_oil"}.get(f, "steam_other")
    return {"PV": "solar", "WT": "wind", "WS": "wind", "HY": "hydro", "PS": "pumped_storage", "BA": "battery",
            "IC": "ic"}.get(pm, "other")


def eia860_units(e860: dict, plants: set | None) -> pd.DataFrame:
    """Every generator operable at any time in 2023 (sheet Operable, operating year <= 2023; sheet Retired, retired 2023)."""
    out = []
    for sheet in ("operable", "retired"):
        g = e860[sheet]
        g = g[num(g["Plant Code"]).notna()]
        keep = num(g["Operating Year"]) <= 2023
        if sheet == "retired":
            keep = (num(g["Retirement Year"]) == 2023) & (g["Status"].astype(str).str.strip() == "RE")
        g = g[keep.values]
        d = pd.DataFrame({"plant": num(g["Plant Code"]).astype(int).values,
                          "key": key(g["Plant Code"], g["Generator ID"]).values,
                          "pm": g["Prime Mover"].astype(str).str.strip().values,
                          "fuel": g["Energy Source 1"].astype(str).str.strip().values,
                          "nameplate": num(g["Nameplate Capacity (MW)"]).values,
                          "summer": num(g["Summer Capacity (MW)"]).values})
        ym = lambda y, m: num(g[y]).astype("Int64").astype(str) + "-" + num(g[m]).astype("Int64").astype(str).str.zfill(2)
        d["in_service"] = ym("Operating Year", "Operating Month").values
        d["retired"] = ym("Retirement Year", "Retirement Month").values if sheet == "retired" else ""
        d["at_year_end"] = sheet == "operable"
        out.append(d)
    d = pd.concat(out, ignore_index=True)
    d["class"] = [unit_class(p, f) for p, f in zip(d.pm, d.fuel)]
    d["mw"] = np.where(d["class"].isin(["solar", "wind"]), d.nameplate, d.summer)
    return d if plants is None else d[d.plant.isin(plants)].reset_index(drop=True)


# ---------------------------------------------------------------- C13-1
def class_mw_rows(units: pd.DataFrame, table: pd.DataFrame, label: str, judged: bool, note="") -> list[Row]:
    """units: columns class, mw (only units operable at year end). Total ±5 %, five classes ±10 %."""
    ref = table.set_index("unit_type")["dom_mw"].astype(float)
    rows = [band(f"{label}: zone total, MW", float(units.mw.sum()), ref.get("Total"), 0.05, note, judged)]
    by = units.groupby("class")["mw"].sum()
    for c, t in IMM_TYPE.items():
        rows.append(band(f"{label}: {t}, MW", float(by.get(c, 0.0)), ref.get(t), 0.10, note, judged))
    return rows


def zone_map_rows(zone: pd.DataFrame, e860: dict | None = None) -> list[Row]:
    bad = zone[~zone["decision"].astype(str).str.strip().isin(["in", "out"]) | blank(zone["reason"]).values]
    dup = int(zone["plant_id"].duplicated().sum())
    rows = [equal("plants without an in/out decision and a written reason", len(bad) + dup, 0,
                  "ids: " + ", ".join(map(str, bad["plant_id"].head(10))) if len(bad) else "")]
    if e860 is None:
        rows.append(not_judged("PJM-area plants of VA, NC, WV absent from the zone map", "needs --eia860"))
        return rows
    p = e860["plant"]
    p = p[p["State"].astype(str).str.strip().isin(STATES)]
    alive = set(eia860_units(e860, None).plant)
    ids, ba = num(p["Plant Code"]).astype(int), p["Balancing Authority Code"].astype(str).str.strip()
    mapped = set(num(zone["plant_id"]).astype(int))
    miss = sorted(set(ids[(ba == "PJM").values]) & alive - mapped)
    nob = sorted(set(ids[blank(ba).values]) & alive - mapped)
    rows.append(equal("PJM-area plants of VA, NC, WV absent from the zone map", len(miss), 0,
                      "EIA-860 balancing authority PJM, a unit operable in 2023" + (f"; {miss[:10]}" if miss else "")))
    rows.append(info("plants of VA, NC, WV with blank balancing authority, not in the zone map", len(nob),
                     f"{nob[:12]}" if nob else ""))
    return rows


def completeness_rows(units: pd.DataFrame, fleet: pd.DataFrame, res: pd.DataFrame) -> list[Row]:
    """units: eia860_units of the in-zone plants."""
    fk, rk = key(fleet.plant_id, fleet.generator_id), key(res.x_eia_plant_id, res.x_eia_gen_id)
    rows = []
    for name, k in (("fleet.csv", fk), ("resources.csv", rk)):
        miss, extra = sorted(set(units.key) - set(k)), sorted(set(k) - set(units.key))
        rows.append(equal(f"in-zone 2023 generators missing from {name}", len(miss), 0,
                          f"of {len(units)} in EIA-860; {miss[:8] if miss else ''}"))
        rows.append(equal(f"generators in {name} that EIA-860 does not have (or listed twice)",
                          len(extra) + int(k.duplicated().sum()), 0, f"{extra[:8]}" if extra else ""))
    c = pd.DataFrame({"key": rk.values, "is": res.x_in_service.astype(str).values,
                      "rt": res.x_retired.fillna("").astype(str).values, "k0": res.k0_mw.astype(float).values,
                      "ye": res.x_operable_2023_12_31.astype(int).values}).drop_duplicates("key")
    m = units.merge(c, on="key")
    rows.append(equal("units with in-service date blank or not EIA-860's", int((m.in_service != m["is"]).sum()), 0))
    ret = m[~m.at_year_end]
    rows.append(equal("2023 retirements with retirement date blank or not EIA-860's",
                      int((ret.retired != ret.rt).sum()), 0, f"of {len(ret)} retired units"))
    rows.append(equal("units whose year-end flag differs from EIA-860", int((m.at_year_end != (m.ye == 1)).sum()), 0))
    d = (m.k0 - m.mw).abs()
    rows.append(equal("units whose case MW differs from EIA-860 by > 0.05 MW", int((d > 0.05).sum()), 0,
                      f"sum of differences {(m.k0 - m.mw).sum():.1f} MW; summer MW, nameplate for wind and solar"))
    return rows


def committed_date_rows(res: pd.DataFrame) -> list[Row]:
    ret = res[res.x_operable_2023_12_31.astype(int) == 0]
    return [equal("units with a blank in-service date", int(blank(res.x_in_service).sum()), 0, BUILDER),
            equal("units not operable at year end with a blank retirement date", int(blank(ret.x_retired).sum()), 0, BUILDER),
            not_judged("every EIA-860 generator of an in-zone plant is in the case", "needs --eia860")]


def judge_c1(res, fleet, zone, table, e860=None) -> list[Row]:
    rows = zone_map_rows(zone, e860)
    pm_fuel = fleet.assign(key=key(fleet.plant_id, fleet.generator_id)).drop_duplicates("key").set_index("key")
    u = pd.DataFrame({"key": key(res.x_eia_plant_id, res.x_eia_gen_id).values, "plant": num(res.x_eia_plant_id).values,
                      "mw": res.k0_mw.astype(float).values, "ye": res.x_operable_2023_12_31.astype(int).values})
    src = "case MW; prime mover, fuel and year-end flag from fleet.csv/resources.csv: " + BUILDER
    u["class"] = [unit_class(pm_fuel.prime_mover.get(k), pm_fuel.energy_source_1.get(k)) for k in u.key]
    volt, vnote = None, ""
    if "grid_voltage_kv" in fleet.columns:
        volt = fleet.assign(p=num(fleet.plant_id), v=num(fleet.grid_voltage_kv)).groupby("p")["v"].first()
        vnote = "voltage column of fleet.csv: " + BUILDER
    if e860 is None:
        rows += committed_date_rows(res)
    else:
        inz = set(num(zone[zone.decision.astype(str).str.strip() == "in"].plant_id).astype(int))
        units = eia860_units(e860, inz)
        rows += completeness_rows(units, fleet, res)
        e = units.set_index("key")
        u["class"] = e["class"].reindex(u.key).fillna("not in EIA-860").values
        u["ye"] = e.at_year_end.reindex(u.key).eq(True).astype(int).values
        src = "case MW; class and year-end status re-derived from EIA-860"
        p = e860["plant"]
        wv = pd.Series(num(p["Grid Voltage (kV)"]).values, index=num(p["Plant Code"]).astype(int).values)
        if volt is not None:
            a, b = volt.reindex(sorted(inz & set(volt.index))), wv.reindex(sorted(inz & set(volt.index)))
            rows.append(equal("plants whose grid_voltage_kv in fleet.csv differs from EIA-860",
                              int((~np.isclose(a, b, equal_nan=True)).sum()), 0))
        volt, vnote = wv, "voltage from the EIA-860 plant file, field Grid Voltage (kV)"
    ye = u[u.ye == 1]
    rows += class_mw_rows(ye, table, "attempt 1 (all units)", False, src)
    if volt is None:
        rows.append(not_judged("attempt 2 (plants at >= 69 kV): total and five classes",
                               "no grid_voltage_kv in fleet.csv; needs --eia860"))
        return rows
    v = volt.reindex(ye.plant).values
    t2 = ye[np.nan_to_num(v, nan=0.0) >= 69]
    rows += class_mw_rows(t2, table, "attempt 2 (>= 69 kV)", True, src + "; " + vnote)
    ref = table.set_index("unit_type")["dom_mw"].astype(float)
    sens = []
    for kv in (34, 46, 100, 138):
        d = ye[np.nan_to_num(v, nan=0.0) >= kv]
        sens.append(f"≥ {kv} kV: total {d.mw.sum() / ref['Total'] - 1:+.1%}, solar "
                    f"{d.mw[d['class'] == 'solar'].sum() / ref['Solar'] - 1:+.1%}")
    rows.append(info("attempt 2 at other voltage limits", "", "; ".join(sens)))
    out = ye[~ye.index.isin(t2.index)]
    rows.append(info("attempt 2 leaves out, MW", float(out.mw.sum()),
                     f"{len(out)} units; " + ", ".join(f"{c} {m:.0f}" for c, m in out.groupby("class").mw.sum().items())))
    rows.append(info("of that, plants with no voltage reported, MW", float(ye[np.isnan(v)].mw.sum())))
    return rows


# ---------------------------------------------------------------- C13-2
def provenance_blanks(res: pd.DataFrame, cells: pd.DataFrame | None, sources: set | None = None) -> tuple[list[str], int]:
    """Cells needed by type with a blank value or incomplete provenance; and the count resting on the row default."""
    over = {}
    if cells is not None:
        c = cells[cells.table == "resources"]
        for rec in c.to_dict("records"):
            for col in str(rec["column"]).split(","):
                over[(str(rec["row_key"]), col.strip())] = rec
    need = {"TH": ["heat_rate_mmbtu_mwh", "vom_usd_mwh", "fom_usd_mw_yr"], "VRE": ["fom_usd_mw_yr"],
            "ST": ["e0_mwh", "eta_c_frac", "eta_d_frac", "selfdis_frac_h", "vom_usd_mwh", "fom_usd_mw_yr"]}
    empty = lambda v: v is None or (isinstance(v, float) and np.isnan(v)) or str(v).strip() == ""
    bad, default = [], 0
    for r in res.to_dict("records"):
        for col in need[r["type"]]:
            p = over.get((str(r["resource_id"]), col)) or over.get(("*", col))
            default += p is None
            p = p or r
            why = [f for f in P5 if empty(p.get(f))]
            if empty(r.get(col)):
                why.append("value")
            if not empty(p.get("method")) and str(p["method"]).strip() not in METHODS:
                why.append("method not in list")
            if p is not r and str(p.get("method")).strip() in ("derived", "estimated") and empty(p.get("est_level")):
                why.append("est_level")
            if sources is not None and not empty(p.get("source_id")) and str(p["source_id"]).strip() not in sources:
                why.append("source_id unknown")
            if why:
                bad.append(f"{r['resource_id']}.{col}: {'+'.join(why)}")
    return bad, default


def hr_level(res: pd.DataFrame, cells: pd.DataFrame | None) -> pd.Series:
    c = cells[(cells.table == "resources") & cells.column.astype(str).str.contains("heat_rate_mmbtu_mwh")]
    return res.resource_id.map(c.drop_duplicates("row_key").set_index("row_key")["est_level"])


def fossil_share(res: pd.DataFrame, level: pd.Series, agrees: pd.Series | None = None) -> float:
    """MW share of year-end fossil units with a level 1-2 heat rate inside 6-20 (and, if given, confirmed by EIA-923)."""
    f = (res.x_operable_2023_12_31.astype(int) == 1) & res.fuel.isin(FOSSIL) & (res.type == "TH")
    ok = f & level.isin([1, 2]).values & res.heat_rate_mmbtu_mwh.between(HR_LO, HR_HI)
    if agrees is not None:
        ok &= agrees.values
    return float(res.k0_mw[ok].sum() / res.k0_mw[f].sum()) if f.any() else float("nan")


def pm_group(pm) -> str:
    return "CC" if str(pm).strip() in CC_PM else str(pm).strip()


def heat_rates_923(page1: pd.DataFrame) -> pd.DataFrame:
    """Plant x prime-mover-group annual heat rate: electric fuel MMBtu / net generation MWh; class by main fuel."""
    d = pd.DataFrame({"plant": num(page1["Plant Id"]), "group": page1["Reported Prime Mover"].map(pm_group),
                      "fuel": page1["Reported Fuel Type Code"].astype(str).str.strip(),
                      "mmbtu": num(page1["Elec Fuel Consumption MMBtu"]).fillna(0),
                      "mwh": num(page1["Net Generation (Megawatthours)"]).fillna(0)}).dropna(subset=["plant"])
    d = d[d.group.isin(["CC", "GT", "ST", "IC"])]
    d["plant"] = d.plant.astype(int)
    main = d.sort_values("mmbtu").groupby(["plant", "group"]).fuel.last()
    h = d.groupby(["plant", "group"])[["mmbtu", "mwh"]].sum()
    h["hr"] = np.where(h.mwh > 0, h.mmbtu / h.mwh.where(h.mwh > 0), np.nan)
    h["class"] = [unit_class("CT" if g == "CC" else g, f) for (_, g), f in main.reindex(h.index).items()]
    return h


def backtest_923(h: pd.DataFrame, units: pd.DataFrame) -> pd.DataFrame:
    """Leave-one-out national class median against each case plant-group's observed value. units: plant, group, class."""
    ok = h[h.hr.between(HR_LO, HR_HI)]
    rows = []
    for (p, g), d in units.groupby(["plant", "group"]):
        if (p, g) not in ok.index:
            continue
        cl = d["class"].iloc[0]
        peers = ok[(ok["class"] == cl) & (ok.index != (p, g))].hr
        if len(peers):
            obs, est = float(ok.hr[(p, g)]), float(peers.median())
            rows.append({"plant": p, "group": g, "class": cl, "observed": obs, "estimate": est, "n_units": len(d),
                         "abs_err": abs(est / obs - 1)})
    return pd.DataFrame(rows, columns=["plant", "group", "class", "observed", "estimate", "n_units", "abs_err"])


def backtest_median(bt: pd.DataFrame) -> float:
    """Median of |estimate/observed - 1| recomputed from the observed and estimate columns."""
    return float((bt.estimate / bt.observed - 1).abs().median()) if len(bt) else float("nan")


def run_rows(run: Path | None, case_id: str | None, periods: pd.DataFrame | None = None) -> list[Row]:
    """Full-year run = 8,760 weighted hours AND every full 3-day block of the case modelled as itself (no sampling). Only the
    1-2 remainder days may be carried by another block's weight (formulation 1.2, 7.1); they are printed as INFO."""
    if run is None:
        return [not_judged(q, "needs --run-out") for q in
                ("run health", "UNEXPLAINED zone-hours", "assumptions book written")]
    run = Path(run)
    meta = json.loads((run / "run.json").read_text()) if (run / "run.json").exists() else {}
    rows = [equal("run is of this case", meta.get("case_id"), case_id,
                  f"commit {str(meta.get('git_commit'))[:9]}, fingerprint {str(meta.get('fingerprint'))[:12]}")]
    if (run / "zone_hourly.csv").exists():
        z = read_csv(run / "zone_hourly.csv")
        w = float(z.weight_hours.sum())
        rows.append(equal("weighted hours of the year in the run", round(w, 3), 8760.0))
        per = periods if periods is not None else pd.DataFrame({"period_id": [], "days_represented": [], "rep_kind": []})
        rest = per["rep_kind"].eq("remainder") if "rep_kind" in per else pd.Series(False, index=per.index)
        want = {(str(p), t) for p, d in zip(per.period_id[~rest], per.days_represented[~rest])
                for t in range(1, int(round(float(d) * 24)) + 1)}
        got = set(zip(z["period"].astype(str), z["t"].astype(int)))
        rows.append(equal("hours of the case's full blocks not modelled as themselves",
                          len(want - got) if want else None, 0, f"{len(want)} hours in full blocks, {len(got)} in the run"))
        gone = [(str(p), int(round(float(d) * 24))) for p, d in zip(per.period_id[rest], per.days_represented[rest])
                if str(p) not in set(z["period"].astype(str))]
        rows.append(info("remainder hours represented by another block", sum(h for _, h in gone),
                         f"{', '.join(p for p, _ in gone)}: not dispatched on their own data (formulation 1.2); finding for Gate 14" if gone else ""))
        us = float((z.unserved_mw * z.weight_hours).sum())
        rows.append(info("unserved energy, GWh (reported, not judged)", us / 1e3,
                         f"{us / (z.demand_mw * z.weight_hours).sum():.2%} of load, "
                         f"{int((z.unserved_mw > 1e-6).sum())} hours"))
    else:
        rows.append(equal("weighted hours of the year in the run", None, 8760.0, "zone_hourly.csv missing"))
    hv, un_health = None, 0
    if (run / "health.csv").exists():
        hc = read_csv(run / "health.csv")
        un_health = int(num(hc[hc.check_id == "price_setter.unexplained"]["value"]).max() if
                        (hc.check_id == "price_setter.unexplained").any() else 0)
        fails = hc[hc.status == "fail"].check_id.tolist()
        hv = meta.get("health") if not fails else "fail"
        note = "; ".join(filter(None, ["failed: " + ", ".join(fails) if fails else "",
                                       "warned: " + ", ".join(hc[hc.status == "warn"].check_id) if (hc.status == "warn").any() else ""]))
    else:
        note = "health.csv missing"
    rows.append(equal("run health", hv, "pass", note))
    un = None
    if (run / "price_setter.csv").exists():
        ps = read_csv(run / "price_setter.csv", low_memory=False)
        un = int(ps.primary_class.isna().sum() + (ps.primary_class == "UNEXPLAINED").sum())
        un = max(un, un_health)
        g = ps.groupby("primary_class").weight_hours.sum().sort_values(ascending=False)
        rows.append(info("price-setter shares by class (reported)", "", ", ".join(f"{k} {v / g.sum():.1%}" for k, v in g.items())))
        g = ps.assign(t=ps.setter_tech.fillna("(none)")).groupby("t").weight_hours.sum().sort_values(ascending=False)
        rows.append(info("price-setter shares by technology (reported)", "", ", ".join(f"{k} {v / g.sum():.1%}" for k, v in g.head(10).items())))
    rows.append(equal("UNEXPLAINED zone-hours", un, 0, "counted from price_setter.csv; the larger of that and health.csv"))
    book = run / "assumptions.md"
    rows.append(equal("assumptions book written", book.exists() and book.stat().st_size > 0, True))
    return rows


def judge_c2(res, cells, fleet, sources=None, backtest=None, e923=None, run=None, case_id=None, periods=None) -> list[Row]:
    bad, default = provenance_blanks(res, cells, sources)
    rows = [equal("blank provenance cells (heat rate, VOM, FOM, storage parameters)", len(bad), 0, "; ".join(bad[:5])),
            info("cells resting on the row default (EIA-860) instead of their own provenance", default)]
    level = hr_level(res, cells)
    share_note = "level label and value: " + BUILDER
    pm = fleet.assign(key=key(fleet.plant_id, fleet.generator_id)).drop_duplicates("key").set_index("key")
    k = key(res.x_eia_plant_id, res.x_eia_gen_id)
    agrees = None
    if e923 is not None:
        h = heat_rates_923(e923["page1"])
        idx = [(int(p), pm_group(pm.prime_mover.get(q))) for p, q in zip(num(res.x_eia_plant_id), k)]
        mine = pd.Series([h.hr.get(i, np.nan) for i in idx], index=res.index)
        agrees = (res.heat_rate_mmbtu_mwh / mine - 1).abs() <= 0.01
        lab = level.isin([1, 2]) & (res.type == "TH")
        off = res[lab & ~agrees]
        rows.append(equal("units labelled observed whose heat rate is not EIA-923's within 1 %", len(off), 0,
                          f"of {int(lab.sum())}; {off.resource_id.head(8).tolist() if len(off) else ''}"))
        hid = (res.type == "TH") & ~level.isin([1, 2]) & mine.between(HR_LO, HR_HI)
        rows.append(info("units estimated although EIA-923 has a value inside 6-20", int(hid.sum())))
        share_note = "re-derived: label level 1-2, value inside 6-20 and within 1 % of EIA-923 fuel / net generation"
    rows.append(at_least("share of year-end fossil MW with an observed heat rate", fossil_share(res, level, agrees), 0.80, share_note))
    if e923 is not None:
        t = pd.DataFrame({"plant": [i[0] for i in idx], "group": [i[1] for i in idx],
                          "class": [unit_class(pm.prime_mover.get(q), pm.energy_source_1.get(q)) for q in k]})[(res.type == "TH").values]
        bt = backtest_923(h, t)
        rows.append(at_most("level-3 back-test, median absolute error (re-derived)", backtest_median(bt), 0.10,
                            f"national class median without the plant itself, {len(bt)} plant x prime-mover groups"))
        per = bt.loc[bt.index.repeat(bt.n_units)]
        rows.append(info("same, each generator counted once", backtest_median(per), f"{len(per)} generators"))
        rows.append(info("same, by class (median error)", "", ", ".join(
            f"{c} {backtest_median(d):.1%} (n={len(d)})" for c, d in bt.groupby("class"))))
        l3 = level.eq(3)
        rows.append(info("units carrying a level-3 estimate", int(l3.sum()), ", ".join(
            f"{c} {n}" for c, n in res[l3].tech.value_counts().items())))
    if backtest is None:
        if e923 is None:
            rows.append(not_judged("level-3 back-test, median absolute error", "no back-test file"))
    else:
        rows.append(at_most("level-3 back-test, median absolute error (builder's rows)", backtest_median(backtest), 0.10,
                            f"{len(backtest)} rows; {BUILDER}", judged=e923 is None))
    return rows + run_rows(run, case_id, periods)


# ---------------------------------------------------------------- C13-3
def hour_frame(periods: pd.DataFrame) -> pd.DataFrame:
    """period_id, t, start (clock time at which the hour begins)."""
    p = periods.loc[periods.index.repeat((periods.days_represented.astype(float) * 24).round().astype(int))]
    t = p.groupby("period_id").cumcount() + 1
    return pd.DataFrame({"period_id": p.period_id.values, "t": t.values,
                         "start": (pd.to_datetime(p.source_start_date) + pd.to_timedelta(t.values - 1, unit="h")).values})


def filled_hours(load: pd.DataFrame, e930: pd.DataFrame) -> tuple[int, int, str]:
    """(hours the source leaves empty, hours where the case replaces a reported value, alignment). load: start, demand_mw."""
    v = load.demand_mw.astype(float).values
    clock = e930.dropna(subset=["mw"]).drop_duplicates("local_end").set_index("local_end").mw
    cand = {"clock time": clock.reindex(load.start + pd.Timedelta(hours=1)).values}
    if len(e930) == len(load):
        cand["consecutive hours"] = e930.mw.values
    score = {n: (int(np.isnan(r).sum()), int((np.abs(v - r) > 0.5).sum())) for n, r in cand.items()}
    best = min(score, key=lambda n: sum(score[n]))
    return *score[best], best


def filled_row(load, meta, e930) -> Row:
    q = "load hours filled (no value at the source)"
    if e930 is not None:
        empty, changed, how = filled_hours(load, e930)
        return at_most(q, empty + changed, 24, f"counted from EIA-930 PJM/DOM: {empty} empty, {changed} reported but replaced; aligned on {how}")
    m = re.search(r"(\d+) of 8,?760 hours", " ".join(meta.basis.astype(str)) if meta is not None else "")
    if not m:
        return not_judged(q, "no count in load_meta.csv; needs --eia930")
    return at_most(q, int(m.group(1)), 24, "count stated in load_meta.csv: " + BUILDER)


def load_rows(load, periods, meta=None, e930=None, second=None) -> list[Row]:
    h = hour_frame(periods)
    m = h.merge(load.drop_duplicates(["period_id", "t"]), on=["period_id", "t"], how="left")
    good = int((num(m.demand_mw).values > 0).sum())
    stray = len(load) - int(m.demand_mw.notna().sum())
    rows = [equal("load hours with a value", good if stray == 0 else f"{good} (+{stray} stray rows)", 8760),
            filled_row(m, meta, e930)]
    val = {"energy_twh": float(m.demand_mw.sum() / 1e6), "peak_mw": float(m.demand_mw.max())}
    for q, name, tol in (("energy_twh", "annual energy, TWh", 0.02), ("peak_mw", "annual peak, MW", 0.03)):
        s = None if second is None else second[second.quantity.astype(str).str.strip() == q]
        if s is None or not len(s) or pd.isna(num(s["value"]).iloc[0]):
            r = band(name, val[q], None, tol, "no row in load_second_source.csv")
        else:
            page = "" if not blank(s["page"]).iloc[0] else "; page number not confirmed"
            r = band(name, val[q], float(num(s["value"]).iloc[0]), tol, f"second source {s['source_id'].iloc[0]}{page}")
        rows.append(r)
    return rows


def case_month_energy(res, avail, periods) -> pd.DataFrame:
    """MWh by (tech, plant, month) of solar, wind, hydro: k0_mw x availability_frac."""
    r = res[(res.type == "VRE") & res.tech.isin(VRE_FUEL)]
    h = hour_frame(periods)
    h["month"] = h.start.dt.month
    a = avail[avail.resource_id.isin(set(r.resource_id))].merge(h[["period_id", "t", "month"]], on=["period_id", "t"])
    s = a.groupby(["resource_id", "month"]).availability_frac.sum().reset_index()
    s = s.merge(r[["resource_id", "tech", "k0_mw", "x_eia_plant_id"]], on="resource_id")
    s["mwh"] = s.availability_frac * s.k0_mw.astype(float)
    return s.assign(plant=num(s.x_eia_plant_id).astype(int)).groupby(["tech", "plant", "month"]).mwh.sum().reset_index()


def netgen_month(page1: pd.DataFrame, plants: set) -> pd.DataFrame:
    """MWh by (tech, plant, month) from EIA-923 page 1; pumped storage excluded."""
    d = page1[num(page1["Plant Id"]).isin(plants)]
    fuel, pm = d["Reported Fuel Type Code"].astype(str).str.strip(), d["Reported Prime Mover"].astype(str).str.strip()
    out = []
    for tech, codes in VRE_FUEL.items():
        x = d[(fuel.isin(codes) & (pm != "PS")).values]
        for i, m in enumerate(MONTHS, 1):
            out.append(pd.DataFrame({"tech": tech, "plant": num(x["Plant Id"]).astype(int).values, "month": i,
                                     "mwh": num(x[f"Netgen {m}"]).fillna(0).values}))
    return pd.concat(out).groupby(["tech", "plant", "month"]).mwh.sum().reset_index()


def monthly_rows(case_e: pd.DataFrame, ref_e: pd.DataFrame, res: pd.DataFrame) -> list[Row]:
    """Worst month per technology, ±2 %. Mapped plants = in-zone plants with 2023 generation in EIA-923."""
    rows = []
    yr = ref_e.groupby(["tech", "plant"]).mwh.apply(lambda s: s.abs().sum())
    for tech in VRE_FUEL:
        mapped = {p for (t, p), v in yr.items() if t == tech and v > 0}
        c, r = case_e[case_e.tech == tech], ref_e[(ref_e.tech == tech) & ref_e.plant.isin(mapped)]
        rm = r.groupby("month").mwh.sum().reindex(range(1, 13), fill_value=0.0)
        inside = c[c.plant.isin(mapped)]
        cm = inside.groupby("month").mwh.sum().reindex(range(1, 13), fill_value=0.0)
        if not len(mapped):
            rows.append(not_judged(f"{tech}: monthly energy", "no EIA-923 generation for the in-zone plants"))
            continue
        d = (cm / rm - 1).replace([np.inf, -np.inf], np.nan).fillna(np.inf)
        w = d.abs().idxmax()
        x = band(f"{tech}: worst month ({MONTHS[w - 1][:3]}), GWh", cm[w] / 1e3, rm[w] / 1e3, 0.02,
                 f"{int((d.abs() <= 0.02 + 1e-12).sum())} of 12 months inside; year {cm.sum() / 1e3:.1f} vs {rm.sum() / 1e3:.1f} GWh; {len(mapped)} mapped plants")
        rows.append(x)
        pp = inside.merge(r, on=["plant", "month"], how="outer", suffixes=("", "_ref")).fillna({"mwh": 0, "mwh_ref": 0})
        e = (pp.mwh - pp.mwh_ref).abs()
        rows.append(info(f"{tech}: sum of absolute plant-month differences, share of the year", float(e.sum() / rm.sum()),
                         "shows errors that cancel in the zone sum"))
        o = c[~c.plant.isin(mapped)]
        rr = res[(res.tech == tech) & ~num(res.x_eia_plant_id).isin(mapped).values]
        rows.append(info(f"{tech}: plants with no 2023 generation in EIA-923, MW", float(rr.k0_mw.sum()),
                         f"{rr.x_eia_plant_id.nunique()} plants, {o.mwh.sum() / 1e3:.1f} GWh in the case"))
        if o.mwh.sum() > 0:
            a = (cm + o.groupby("month").mwh.sum().reindex(range(1, 13), fill_value=0.0)) / rm - 1
            rows.append(info(f"{tech}: worst month with those plants counted", f"{a[a.abs().idxmax()]:+.1%}",
                             f"{MONTHS[a.abs().idxmax() - 1][:3]}; {int((a.abs() <= 0.02).sum())} of 12 months inside ±2 %"))
    return rows


def judge_c3(res, load, load_meta, periods, avail, zone, second=None, e930=None, e923=None) -> list[Row]:
    rows = load_rows(load, periods, load_meta, e930, second)
    if e923 is None:
        return rows + [not_judged(f"{t}: monthly energy against EIA-923", "needs --eia923") for t in VRE_FUEL]
    inz = set(num(zone[zone.decision.astype(str).str.strip() == "in"].plant_id).astype(int))
    return rows + monthly_rows(case_month_energy(res, avail, periods), netgen_month(e923["page1"], inz), res)


# ---------------------------------------------------------------- C13-4
def receipts_cost(page5: pd.DataFrame, plants: set) -> tuple[float, int]:
    """Receipts-weighted 2023 gas cost, $/MMBtu, of the plants that publish cost (cents/MMBtu x quantity x heat content)."""
    d = page5[num(page5["Plant Id"]).isin(plants).values & (page5["ENERGY_SOURCE"].astype(str).str.strip() == "NG").values]
    c, w = num(d["FUEL_COST"]), num(d["QUANTITY"]) * num(d["Average Heat Content"])
    ok = c.notna() & (w > 0)
    return (float((c[ok] * w[ok]).sum() / w[ok].sum() / 100) if ok.any() else float("nan")), int(d["Plant Id"][ok.values].nunique())


def missing_fuels(res, fuel_map, prices, meta, hours=8760) -> list[str]:
    """Fuels used by a TH unit without a full-year 2023 price or without complete provenance."""
    out = []
    hub = dict(zip(fuel_map.fuel, fuel_map.fuel_hub))
    m = meta.set_index("fuel_hub")
    th = res[res.type == "TH"]
    if blank(th.fuel).any():
        out.append("(unit without fuel)")
    for f in sorted(th.fuel.dropna().unique()):
        h = hub.get(f)
        p = prices[prices.fuel_hub == h]
        n = int(num(p.price_usd_mmbtu).notna().sum())
        if h is None or n != hours or p.duplicated(["period_id", "t"]).any():
            out.append(f"{f}: {n} of {hours} hourly prices")
        elif h not in m.index or any(blank([m.loc[h].get(c)]).iloc[0] for c in P5) or m.loc[h]["method"] not in METHODS \
                or int(m.loc[h]["dollar_year"]) != 2023:
            out.append(f"{f}: provenance incomplete")
    return out


def gas_days(daily: pd.DataFrame) -> int:
    g = daily[daily.fuel_hub == "dom_gas"]
    d = pd.to_datetime(g.date[(num(g.price_usd_mmbtu) > 0).values])
    return int(d[d.dt.year == 2023].dt.normalize().nunique())


def judge_c4(res, daily, prices, fuel_map, meta, periods, zone, e923=None) -> list[Row]:
    g = daily[daily.fuel_hub == "dom_gas"]
    mean = float(num(g.price_usd_mmbtu).mean())
    rows = [equal("daily gas values of 2023", gas_days(daily), 365)]
    q = "annual mean gas price, $/MMBtu"
    if e923 is None:
        rows.append(band(q, mean, None, 0.10, "reference is EIA-923 page 5; needs --eia923"))
    else:
        inz = set(num(zone[zone.decision.astype(str).str.strip() == "in"].plant_id).astype(int))
        ref, n = receipts_cost(e923["page5"], inz)
        rows.append(band(q, mean, ref, 0.10, f"re-derived from {n} in-zone plants that publish cost; close to circular: "
                         "after DECISIONS 172 the series is scaled to the same receipts"))
    h = hour_frame(periods)
    m = prices[prices.fuel_hub == "dom_gas"].merge(h, on=["period_id", "t"])
    day = g.assign(d=pd.to_datetime(g.date)).drop_duplicates("d").set_index("d").price_usd_mmbtu.astype(float)
    x = (m.price_usd_mmbtu.astype(float).values - day.reindex(m.start.dt.normalize()).values)
    rows.append(equal("hours where the model's gas price is not the daily value", int((~(np.abs(x) <= 1e-3)).sum()), 0))
    miss = missing_fuels(res, fuel_map, prices, meta, len(h))
    rows.append(equal("fuels used by a unit without a 2023 price with provenance", len(miss), 0, "; ".join(miss)))
    a = meta[meta.method.isin(["assumed"])]
    used = set(res[res.type == "TH"].fuel.dropna().map(dict(zip(fuel_map.fuel, fuel_map.fuel_hub))))
    rows.append(info("fuel hubs in use whose price is an assumption", len(set(a.fuel_hub) & used),
                     ", ".join(sorted(set(a.fuel_hub) & used))))
    return rows


# ---------------------------------------------------------------- output
def fmt(v) -> str:
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "-"
    if isinstance(v, float):
        return f"{v:,.1f}" if abs(v) >= 1000 else f"{v:.4g}"
    return str(v)


def tables(results: dict[str, list[Row]]) -> str:
    out = []
    for c, rows in results.items():
        out += [f"## {c}: {verdict(rows)}", "", "| quantity | case value | reference | difference | band | result | note |",
                "|---|---|---|---|---|---|---|"]
        for r in rows:
            s = r.status if r.judged or r.status == "INFO" else f"{r.status} (not the verdict)"
            out.append("| " + " | ".join([r.quantity, fmt(r.value), fmt(r.ref), r.diff, r.band, s, r.note.strip().replace("|", "/")]) + " |")
        out.append("")
    return "\n".join(out)


def verdict_line(results) -> str:
    return "GATE13 JUDGE: " + " ".join(f"{c}={verdict(r)}" for c, r in results.items())


def judge(case: Path, raw: Path, eia860=None, eia923=None, eia930=None, run_out=None, backtest=None) -> dict[str, list[Row]]:
    case, raw = Path(case), Path(raw)
    res = read_case(case, "resources.csv", dtype={"x_eia_gen_id": str})
    cells, periods = read_case(case, "provenance_cells.csv"), read_case(case, "periods.csv")
    fleet, zone = read_csv(raw / "fleet.csv", dtype={"generator_id": str}), read_csv(raw / "zone_map.csv")
    src = read_case(case, "sources.csv")
    second = raw / "load_second_source.csv"
    backtest = Path(backtest) if backtest else Path(__file__).resolve().parents[2] / "reports/gate13-data/heat_rate_backtest.csv"
    cy = case / "case.yaml"
    cid = re.search(r"^case_id:\s*(\S+)", cy.read_text(), re.M) if cy.exists() else None
    e860 = load_eia860(eia860) if eia860 else None
    e923 = load_eia923(eia923) if eia923 else None
    e930 = load_eia930(eia930) if eia930 else None
    return {
        "C13-1": judge_c1(res, fleet, zone, read_csv(raw / "market_monitor_table_12_1.csv"), e860),
        "C13-2": judge_c2(res, cells, fleet, None if src is None else set(src.source_id),
                          read_csv(backtest) if backtest.exists() else None, e923, run_out, cid.group(1) if cid else None, periods),
        "C13-3": judge_c3(res, read_case(case, "load.csv"), read_case(case, "load_meta.csv"), periods,
                          read_case(case, "availability.csv"), zone, read_csv(second) if second.exists() else None, e930, e923),
        "C13-4": judge_c4(res, read_case(case, "fuel_prices_daily.csv"), read_case(case, "fuel_prices.csv"),
                          read_case(case, "fuel_map.csv"), read_case(case, "fuel_prices_meta.csv"), periods, zone, e923)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--case", required=True, type=Path)
    ap.add_argument("--raw", required=True, type=Path)
    for o in ("--eia860", "--eia923", "--eia930", "--run-out", "--out-md", "--backtest"):
        ap.add_argument(o, type=Path)
    ap.add_argument("--strict", action="store_true", help="exit 1 if any criterion is not PASS")
    a = ap.parse_args(argv)
    results = judge(a.case, a.raw, a.eia860, a.eia923, a.eia930, a.run_out, a.backtest)
    given = [o for o in ("eia860", "eia923", "eia930", "run_out") if getattr(a, o)]
    text = f"# Gate 13 judge (C13-1 to C13-4)\n\nInputs besides the committed files: {', '.join(given) or 'none'}.\n\n" + tables(results)
    line = verdict_line(results)
    print(text + "\n" + line)
    if a.out_md:
        a.out_md.write_text(text + "\n`" + line + "`\n")
    return int(a.strict and any(verdict(r) != "PASS" for r in results.values()))


if __name__ == "__main__":
    sys.exit(main())
