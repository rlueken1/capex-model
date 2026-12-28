#!/usr/bin/env python3
"""Gate 13, G13-3 (criteria C13-2 data part, C13-4): unit characteristics and fuel prices of `pjm_dom_2023`.

Inputs (all pinned or recorded by data/manifests/): EIA-860 2023 workbooks, the EIA-923 2023 schedules 2-5 workbook,
Henry Hub daily (RNGWHHDd.xls), Virginia power-sector gas price monthly (N3045VA3m.xls), and
cases/raw/pjm_dom_2023/fleet.csv (G13-2).

Writes into cases/pjm_dom_2023/: resources.csv, provenance_cells.csv, fuel_map.csv, fuel_prices_daily.csv,
fuel_prices_meta.csv; and reports/gate13-data/units.json (numbers for the report and for the G13-6 judge).

Usage: python scripts/g13/make_units.py <eia860 dir> <eia923 schedules workbook> <RNGWHHDd.xls> <N3045VA3m.xls>
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from make_fleet import comparison_class  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
RETRIEVED = "2026-12-27"
HR_LO, HR_HI = 6.0, 20.0
FOSSIL = ["combined_cycle", "ct_gas", "ct_oil", "ct_other", "diesel", "coal", "steam_gas", "steam_oil"]
THERMAL = FOSSIL + ["steam_other", "nuclear"]
FUEL = {"NG": "gas", "BIT": "coal", "SUB": "coal", "RC": "coal", "WC": "coal", "DFO": "distillate", "KER": "distillate",
        "JF": "distillate", "NUC": "nuclear", "WDS": "wood", "BLQ": "wood", "MSW": "msw", "LFG": "lfg", "OBG": "lfg"}
# Level 4 defaults: EIA / Sargent & Lundy, "Capital Cost and Performance Characteristics for Utility-Scale Electric Power
# Generating Technologies", January 2024 (report SL-018001 Rev A), Table 1-2, 2023 $. (case, FOM $/kW-yr, VOM $/MWh)
SL = {"combined_cycle": (5, 12.12, 3.41), "ct_gas": (3, 9.56, 5.70), "ct_oil": (3, 9.56, 5.70), "ct_other": (3, 9.56, 5.70),
      "diesel": (3, 9.56, 5.70), "coal": (1, 61.60, 6.40), "steam_gas": (1, 61.60, 6.40), "steam_oil": (1, 61.60, 6.40),
      "steam_other": (1, 61.60, 6.40), "nuclear": (9, 156.20, 2.52), "hydro": (12, 33.54, 0.0), "pumped_storage": (12, 33.54, 0.0),
      "wind": (13, 33.06, 0.0), "solar": (16, 20.23, 0.0), "battery": (19, 40.00, 0.0)}
SL_PROXY = {"ct_oil", "ct_other", "diesel", "steam_gas", "steam_oil", "steam_other", "pumped_storage"}
SL_CITE = ("EIA / Sargent & Lundy, Capital Cost and Performance Characteristics for Utility-Scale Electric Power Generating Technologies "
           "(Jan 2024, SL-018001 Rev A), Table 1-2, case {case}, 2023 $; new-unit value used for an existing unit{proxy}; "
           "table read through an automated text extract, cells not checked against the PDF")


def group(pm: str) -> str:
    return "CC" if pm in ("CA", "CT", "CS") else pm


def rid(plant: int, gen: str) -> str:
    return f"p{plant}_" + re.sub(r"[^a-z0-9]+", "_", str(gen).lower()).strip("_")


def main(d860: Path, x923: Path, hh_xls: Path, va_xls: Path) -> None:
    out = ROOT / "cases" / "pjm_dom_2023"
    out.mkdir(parents=True, exist_ok=True)
    fleet = pd.read_csv(ROOT / "cases/raw/pjm_dom_2023/fleet.csv", dtype={"generator_id": str})
    fleet["g"] = fleet.prime_mover.map(group)

    # ---------- heat rates: EIA-923 page 1, plant x prime-mover group (combined cycle = CA + CT), all fuels, year 2023
    p1 = pd.read_excel(x923, sheet_name="Page 1 Generation and Fuel Data", header=5)
    p1.columns = [str(c).replace("\n", " ").strip() for c in p1.columns]
    for c in ("Elec Fuel Consumption MMBtu", "Net Generation (Megawatthours)"):
        p1[c] = pd.to_numeric(p1[c], errors="coerce")
    p1["g"] = p1["Reported Prime Mover"].map(group)
    a = p1.groupby(["Plant Id", "g"]).agg(mmbtu=("Elec Fuel Consumption MMBtu", "sum"), mwh=("Net Generation (Megawatthours)", "sum")).reset_index()
    a["hr"] = a.mmbtu / a.mwh
    a["ok"] = (a.mwh > 0) & a.hr.between(HR_LO, HR_HI)

    # national peer groups (level 3): class of each plant x group from EIA-860 (largest generator's class), observed values only
    g = pd.read_excel(d860 / "3_1_Generator_Y2023.xlsx", sheet_name="Operable", header=1)
    g = g[pd.to_numeric(g["Plant Code"], errors="coerce").notna()].copy()
    g["Plant Code"] = g["Plant Code"].astype(int)
    g["mw"] = pd.to_numeric(g["Nameplate Capacity (MW)"], errors="coerce")
    g["g"] = g["Prime Mover"].map(group)
    g["class"] = [comparison_class(x, y) for x, y in zip(g["Prime Mover"], g["Energy Source 1"])]
    pc = g.sort_values("mw", ascending=False).groupby(["Plant Code", "g"]).agg(cls=("class", "first"), mw=("mw", "sum")).reset_index()
    nat = a[a.ok].merge(pc, left_on=["Plant Id", "g"], right_on=["Plant Code", "g"])
    nat = nat[nat.cls.isin(THERMAL)]
    peer_median = nat.groupby("cls").hr.median()
    peer_n = nat.groupby("cls").size()

    th = fleet[fleet["class"].isin(THERMAL)].merge(a, left_on=["plant_id", "g"], right_on=["Plant Id", "g"], how="left")
    th["ok"] = th.ok.fillna(False).astype(bool)
    hr_obs = {rid(p, q): h for p, q, h, ok in zip(th.plant_id, th.generator_id, th.hr, th.ok) if ok}

    # back-test of the level-3 estimate on the in-zone plant groups that have an observed value (own plant left out of the median)
    bt = []
    for (pid, grp), dd in th[th.ok].groupby(["plant_id", "g"]):
        cls = dd["class"].iloc[0]
        est = nat[(nat.cls == cls) & (nat["Plant Id"] != pid)].hr.median()
        bt.append((int(pid), grp, cls, float(dd.hr.iloc[0]), float(est), float(dd.summer_mw.sum())))
    bt = pd.DataFrame(bt, columns=["plant_id", "group", "class", "observed", "estimate", "summer_mw"])
    bt["abs_err"] = (bt.estimate - bt.observed).abs() / bt.observed
    foss = th[th["class"].isin(FOSSIL)]
    foss_ye = foss[foss.operable_2023_12_31 == 1]

    # ---------- storage energy
    es = pd.read_excel(d860 / "3_4_Energy_Storage_Y2023.xlsx", header=1)
    es = es[pd.to_numeric(es["Plant Code"], errors="coerce").notna()]
    e_mwh = {rid(int(p), q): float(e) for p, q, e in zip(es["Plant Code"], es["Generator ID"], pd.to_numeric(es["Nameplate Energy Capacity (MWh)"], errors="coerce")) if e == e}

    # ---------- resources.csv + cell provenance
    rows, cells = [], []

    def cell(key, col, src, vint, method, basis, conf, lvl):
        cells.append(("resources", key, col, src, vint, RETRIEVED, method, basis, conf, lvl))

    for r in fleet.itertuples():
        key, cls = rid(r.plant_id, r.generator_id), r._12
        case, fom, vom = SL[cls]
        typ = "TH" if cls in THERMAL else "ST" if cls in ("battery", "pumped_storage") else "VRE"
        row = dict(resource_id=key, zone="dom", type=typ, tech=cls, fuel=FUEL.get(r.energy_source_1, "") if typ == "TH" else "",
                   status="existing", k0_mw=r.compare_mw, e0_mwh="", xmax_mw=0.0, xmax_mwh="", heat_rate_mmbtu_mwh="",
                   vom_usd_mwh=vom if typ != "VRE" else "", fom_usd_mw_yr=round(fom * 1000, 1), eta_c_frac="", eta_d_frac="",
                   selfdis_frac_h="", long_duration="", dollar_year=2023,
                   x_eia_plant_id=r.plant_id, x_eia_gen_id=r.generator_id, x_plant_name=r.plant_name, x_in_service=r.in_service,
                   x_retired=r.retired if isinstance(r.retired, str) else "", x_operable_2023_12_31=r.operable_2023_12_31,
                   x_nameplate_mw=r.nameplate_mw, x_winter_mw=r.winter_mw)
        cite = SL_CITE.format(case=case, proxy=" (nearest technology in the table, no case for this unit type)" if cls in SL_PROXY else "")
        cell(key, "fom_usd_mw_yr" + (",vom_usd_mwh" if typ != "VRE" else ""), "eia_sl_costs", "2024-01", "estimated", cite, "low", 4)
        if typ == "TH":
            if key in hr_obs:
                row["heat_rate_mmbtu_mwh"] = round(hr_obs[key], 4)
                cell(key, "heat_rate_mmbtu_mwh", "eia923", "2023", "derived",
                     "EIA-923 2023 page 1: fuel consumed for electricity (MMBtu, all fuels) / net generation (MWh), plant x prime mover "
                     "(combined cycle = CA + CT), year total; annual average rate, the only rate known (data-schema 3.3)", "medium", 2)
            else:
                row["heat_rate_mmbtu_mwh"] = round(float(peer_median[cls]), 4)
                cell(key, "heat_rate_mmbtu_mwh", "eia923", "2023", "estimated",
                     f"fit hr_peer_{cls}_2023: median of EIA-923 2023 plant-level heat rates of U.S. plants of class {cls} with a value in "
                     f"{HR_LO:g}-{HR_HI:g} MMBtu/MWh (n = {int(peer_n[cls])}); the unit's own 2023 value is missing or outside that range; "
                     "back-test in reports/gate13-data/units.md", "low", 3)
        if typ == "ST":
            row["selfdis_frac_h"], row["long_duration"] = 0.0, False
            if cls == "pumped_storage":
                row["e0_mwh"] = round(24000.0 * r.compare_mw / fleet.loc[fleet["class"] == "pumped_storage", "compare_mw"].sum(), 1)
                row["eta_c_frac"] = row["eta_d_frac"] = round(0.79 ** 0.5, 4)
                cell(key, "e0_mwh,eta_c_frac,eta_d_frac", "pjm_dom_2023_assumed", "G13-3", "estimated",
                     "Bath County pumped storage: 24,000 MWh upper-reservoir energy and 79 % round-trip efficiency as stated by the owner "
                     "(Dominion Energy public plant description; recalled, verify), energy shared by unit MW, efficiency split equally", "low", 4)
            else:
                row["e0_mwh"] = e_mwh.get(key, 4.0 * r.compare_mw)
                row["eta_c_frac"] = row["eta_d_frac"] = round(0.85 ** 0.5, 4)
                cell(key, "eta_c_frac,eta_d_frac", "eia_sl_costs", "2024-01", "estimated",
                     "lithium-ion round-trip efficiency 85 % (typical of the battery case 19 of the Sargent & Lundy report; recalled, verify), split equally", "low", 4)
                if key in e_mwh:
                    cell(key, "e0_mwh", "eia860", "2023", "observed", "EIA-860 2023 Schedule 3.4 Nameplate Energy Capacity (MWh)", "high", "")
                else:
                    cell(key, "e0_mwh", "eia860", "2023", "estimated", "no energy capacity in EIA-860 Schedule 3.4: 4 hours assumed", "low", 4)
            cell(key, "selfdis_frac_h", "pjm_dom_2023_assumed", "G13-3", "assumed", "no self-discharge modelled", "low", "")
        row.update(source_id="eia860", vintage="2023", retrieved=RETRIEVED, method="observed", confidence="high",
                   basis="EIA-860 2023 generator file: k0_mw = summer capacity (nameplate for wind and solar), dates, ids; "
                         "tech = comparison class of scripts/g13/make_fleet.py. Row default; other cells in provenance_cells.csv")
        rows.append(row)
    res = pd.DataFrame(rows)
    assert res.resource_id.is_unique and res.resource_id.str.fullmatch(r"[a-z0-9_]{1,48}").all()
    assert (res.loc[res.type == "TH", "fuel"] != "").all()
    res.to_csv(out / "resources.csv", index=False)
    pd.DataFrame(cells, columns=["table", "row_key", "column", "source_id", "vintage", "retrieved", "method", "basis", "confidence", "est_level"]).to_csv(out / "provenance_cells.csv", index=False)

    # ---------- fuel prices
    p5 = pd.read_excel(x923, sheet_name="Page 5 Fuel Receipts and Costs", header=4)
    p5.columns = [str(c).replace("\n", " ").strip() for c in p5.columns]
    p5 = p5[p5["Plant Id"].isin(set(fleet.plant_id))].copy()
    p5["cost"] = pd.to_numeric(p5["FUEL_COST"], errors="coerce") / 100.0   # cents/MMBtu -> $/MMBtu
    p5["qty"] = pd.to_numeric(p5["QUANTITY"], errors="coerce")
    p5["mmbtu"] = p5.qty * pd.to_numeric(p5["Average Heat Content"], errors="coerce")

    def wcost(d):
        d = d[d.cost.notna()]
        return float((d.cost * d.mmbtu).sum() / d.mmbtu.sum()), float(d.mmbtu.sum()), int(d["Plant Id"].nunique())

    gasr = p5[p5.ENERGY_SOURCE == "NG"]
    gas_rec, gas_rec_mmbtu, gas_rec_plants = wcost(gasr)
    heat_content = float(gasr.mmbtu.sum() / gasr.qty.sum())      # MMBtu per Mcf, in-zone receipts
    coal, coal_mmbtu, coal_plants = wcost(p5[p5.FUEL_GROUP == "Coal"])
    dfo, dfo_mmbtu, dfo_plants = wcost(p5[p5.ENERGY_SOURCE == "DFO"])
    month_w = gasr[gasr.cost.notna()].groupby("MONTH").mmbtu.sum()

    hh = pd.read_excel(hh_xls, sheet_name="Data 1", header=2)
    hh.columns = ["date", "p"]
    hh = hh.dropna().set_index("date").p
    days = pd.date_range("2023-01-01", "2023-12-31", freq="D")
    traded = int(hh.index.isin(days).sum())
    hhd = hh.reindex(pd.date_range("2022-12-20", "2023-12-31", freq="D")).ffill().reindex(days)   # weekends, holidays: last trading day
    va = pd.read_excel(va_xls, sheet_name="Data 1", header=2)
    va.columns = ["date", "p"]
    va = va.dropna()
    va = va[(va.date >= "2023-01-01") & (va.date < "2024-01-01")]
    va_mmbtu = pd.Series(va.p.values / heat_content, index=va.date.dt.month.values)
    assert len(va_mmbtu) == 12
    # Owner ruling 2026-12-28 (DECISIONS 172): each month is scaled to the receipts-weighted gas cost of the in-zone plants that
    # publish cost (EIA-923 page 5), not to the Virginia state series N3045VA3, which ran 11.8 % below those receipts in 2023.
    gc = gasr[gasr.cost.notna()]
    rec_m = (gc.cost * gc.mmbtu).groupby(gc.MONTH).sum() / gc.mmbtu.groupby(gc.MONTH).sum()
    assert len(rec_m) == 12
    scale = rec_m / hhd.groupby(hhd.index.month).mean()
    gas = hhd * scale.reindex(hhd.index.month).values
    gas_mean = float(gas.mean())
    gas_mean_w = float((gas.groupby(gas.index.month).mean() * month_w).sum() / month_w.sum())

    hubs = {
        "dom_gas": (gas.round(4).values, "gas_basis_fallback", "HH daily + EIA-923 2023 receipts", "estimated", "medium", 3,
                    f"Henry Hub daily spot (EIA RNGWHHD; {traded} trading days, other days = last trading day) scaled so each month's mean equals the "
                    f"receipts-weighted delivered gas cost of the {gas_rec_plants} in-zone plants that publish cost in EIA-923 2023 page 5 "
                    "(owner ruling, DECISIONS 172; second attempt of C13-4: the first, scaled to EIA N3045VA3, was 11.8 % below the receipts). "
                    "The method cannot see daily regional spikes (cold snaps): within a month the shape is Henry Hub's"),
        "dom_coal": (np.full(365, round(coal, 4)), "eia923", "2023", "derived", "medium", 2,
                     f"EIA-923 2023 page 5 fuel receipts, in-zone plants that publish cost ({coal_plants} plants, {coal_mmbtu/1e6:.1f} million MMBtu): "
                     "receipts-weighted delivered cost, year total, constant over the year"),
        "dom_distillate": (np.full(365, round(dfo, 4)), "eia923", "2023", "derived", "medium", 2,
                           f"EIA-923 2023 page 5 fuel receipts (DFO), in-zone plants that publish cost ({dfo_plants} plants, {dfo_mmbtu/1e6:.2f} million MMBtu): "
                           "receipts-weighted delivered cost, year total, constant; also used for kerosene and jet fuel units"),
        "dom_nuclear": (np.full(365, 0.60), "pjm_dom_2023_assumed", "G13-3", "estimated", "low", 4,
                        "nuclear fuel about 6 mills/kWh (EIA Electric Power Annual, Table 8.4, average operating expenses of major investor-owned "
                        "utilities; recalled, verify) / 10.45 MMBtu/MWh"),
        "dom_wood": (np.full(365, 2.50), "pjm_dom_2023_assumed", "G13-3", "assumed", "low", "",
                     "wood and black liquor: no public delivered price for these plants; 2.50 $/MMBtu assumed (order of 30 $/ton wood chips)"),
        "dom_msw": (np.full(365, 0.0), "pjm_dom_2023_assumed", "G13-3", "assumed", "low", "", "municipal solid waste: no fuel cost assumed (tipping fees not modelled)"),
        "dom_lfg": (np.full(365, 0.0), "pjm_dom_2023_assumed", "G13-3", "assumed", "low", "", "landfill and other biogas: no fuel cost assumed"),
    }
    used = set(res.loc[res.type == "TH", "fuel"])
    assert used <= {h[4:] for h in hubs}, used
    pd.DataFrame({"fuel": sorted(used), "fuel_hub": ["dom_" + f for f in sorted(used)]}).to_csv(out / "fuel_map.csv", index=False)
    daily = pd.concat([pd.DataFrame({"fuel_hub": h, "date": days.strftime("%Y-%m-%d"), "price_usd_mmbtu": v[0], "dollar_year": 2023}) for h, v in hubs.items()])
    daily.to_csv(out / "fuel_prices_daily.csv", index=False)
    pd.DataFrame([dict(fuel_hub=h, dollar_year=2023, price_basis="nominal_as_reported", license_class="public", source_id=v[1], vintage=v[2],
                       retrieved=RETRIEVED, method=v[3], confidence=v[4], basis=v[6], est_level=v[5]) for h, v in hubs.items()]).to_csv(out / "fuel_prices_meta.csv", index=False)

    src = [("eia860", "EIA Form 860, 2023 final: generators, capacity, dates, storage energy"),
           ("eia923", "EIA Form 923, 2023 final revision: generation and fuel use (heat rates), fuel receipts and costs"),
           ("gas_basis_fallback", "Estimated daily gas price: Henry Hub daily spot (EIA RNGWHHD) scaled month by month to the EIA-923 receipts cost of the in-zone plants (DECISIONS 27, 172)"),
           ("eia930", "EIA Form 930 hourly demand by balancing-authority sub-region (PJM / DOM), 2023 six-month files"),
           ("nrc_status", "NRC daily power reactor status reports 2023 (% power per unit, one reading a day)"),
           ("lbnl_solar", "LBNL plant-level hourly solar generation estimates 2012-2023 by EIA plant id (OpenEI submission 6200), CC-BY"),
           ("bea_gdpdef", "BEA GDP implicit price deflator (data/common/deflator.csv)"),
           ("eia_sl_costs", "EIA / Sargent & Lundy, Capital Cost and Performance Characteristics for Utility-Scale Electric Power Generating Technologies, January 2024, Table 1-2 (fixed and variable O&M, 2023 $)"),
           ("pjm_dom_2023_assumed", "Assumed inputs of pjm_dom_2023 with no usable public value: nuclear, wood, waste and biogas fuel prices, Bath County energy and efficiency, battery efficiency (scripts/g13/make_units.py)")]
    pd.DataFrame(src, columns=["source_id", "description"]).to_csv(out / "sources.csv", index=False)

    rep = {
        "fossil_mw_2023_units": round(float(foss.summer_mw.sum()), 1),
        "fossil_observed_share_2023_units": round(float((foss.summer_mw * foss.ok).sum() / foss.summer_mw.sum()), 4),
        "fossil_observed_share_year_end": round(float((foss_ye.summer_mw * foss_ye.ok).sum() / foss_ye.summer_mw.sum()), 4),
        "heat_rate_by_class": {c: {"units": int(len(d)), "mw": round(float(d.summer_mw.sum()), 1), "observed_mw": round(float((d.summer_mw * d.ok).sum()), 1),
                                   "median_observed": round(float(d[d.ok].hr.median()), 3) if d.ok.any() else None,
                                   "peer_median": round(float(peer_median[c]), 3), "peer_n": int(peer_n[c])} for c, d in th.groupby("class")},
        "backtest": {"plant_groups": int(len(bt)), "median_abs_err": round(float(bt.abs_err.median()), 4),
                     "median_abs_err_fossil": round(float(bt[bt["class"].isin(FOSSIL)].abs_err.median()), 4),
                     "mw_weighted_mean_abs_err": round(float((bt.abs_err * bt.summer_mw).sum() / bt.summer_mw.sum()), 4),
                     "by_class": {c: {"n": int(len(d)), "median_abs_err": round(float(d.abs_err.median()), 4)} for c, d in bt.groupby("class")}},
        "blank_cells": {c: int((res.loc[m, c].astype(str) == "").sum()) for c, m in (
            ("heat_rate_mmbtu_mwh", res.type == "TH"), ("vom_usd_mwh", res.type != "VRE"), ("fom_usd_mw_yr", res.type != ""),
            ("e0_mwh", res.type == "ST"), ("eta_c_frac", res.type == "ST"))},
        "gas": {"days": int(len(gas)), "annual_mean": round(gas_mean, 4), "receipts_weighted_cost": round(gas_rec, 4),
                "ratio_minus_1": round(gas_mean / gas_rec - 1, 4), "annual_mean_weighted_by_monthly_receipts": round(gas_mean_w, 4),
                "ratio_minus_1_weighted": round(gas_mean_w / gas_rec - 1, 4), "receipt_plants_with_cost": gas_rec_plants,
                "receipts_mmbtu_with_cost": round(gas_rec_mmbtu), "heat_content_mmbtu_mcf": round(heat_content, 4),
                "henry_hub_mean": round(float(hhd.mean()), 4), "first_attempt_n3045va3_annual_mean": round(float((va_mmbtu.reindex(hhd.index.month).values).mean()), 4),
                "monthly_receipts_cost": [round(float(v), 3) for v in rec_m], "monthly_n3045va3": [round(float(v), 3) for v in va_mmbtu], "min": round(float(gas.min()), 3), "max": round(float(gas.max()), 3)},
        "coal_usd_mmbtu": round(coal, 4), "distillate_usd_mmbtu": round(dfo, 4), "fuels_used": sorted(used),
        "resources": {t: int(n) for t, n in res.type.value_counts().items()},
    }
    (ROOT / "reports/gate13-data/units.json").write_text(json.dumps(rep, indent=1) + "\n")
    bt.sort_values("abs_err", ascending=False).round(3).to_csv(ROOT / "reports/gate13-data/heat_rate_backtest.csv", index=False)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main(*[Path(x) for x in sys.argv[1:5]])
