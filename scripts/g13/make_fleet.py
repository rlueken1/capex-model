#!/usr/bin/env python3
"""Gate 13, G13-2 (criterion C13-1): Dominion-zone map and 2023 fleet from EIA-860 2023.

Reads the extracted EIA-860 2023 workbooks (source `eia860`, pinned in data/manifests/eia860.csv) and writes
  cases/raw/pjm_dom_2023/zone_map.csv   every PJM-area plant in VA, NC, WV: in or out of the zone, with the rule and reason
  cases/raw/pjm_dom_2023/fleet.csv      every generator of an in-zone plant that was operable at any time in 2023
  cases/raw/pjm_dom_2023/fleet_summary.csv  MW operable on 31 Dec 2023 by comparison class (for the Table 12-1 check)

Usage: python scripts/g13/make_fleet.py <dir with 2___Plant_Y2023.xlsx and 3_1_Generator_Y2023.xlsx> [out_dir]
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

RETRIEVED = "2026-12-27"
STATES = ["VA", "NC", "WV"]
VEPCO = "Virginia Electric & Power Co"
TRANSMISSION_KV = 69.0     # no in-zone plant reports a voltage between 37 and 69 kV

# Transmission-owner rules for plants whose owner field is not Dominion's (hand-reviewed, gate-13.md section 3).
TO_OUT = {
    "Appalachian Power Co": "AEP zone (Appalachian Power, western Virginia / West Virginia)",
    "Ohio Power Co": "AEP zone", "Wheeling Power Co": "AEP zone",
    "Monongahela Power Co": "APS zone (FirstEnergy, West Virginia)", "West Penn Power Company": "APS zone",
    "The Potomac Edison Company": "APS zone (Potomac Edison)", "The Potomac Edison Co": "APS zone (Potomac Edison)",
    "Allegheny Electric Coop Inc": "APS zone", "Mid-Atlantic Interstate Transmission, LLC": "FirstEnergy system, not Dominion",
    "American Transmission Systems Inc": "ATSI zone",
    "Delmarva Power": "DPL zone (Eastern Shore)", "A & N Electric Coop": "DPL zone (Eastern Shore co-operative)",
    "Potomac Electric Power Co": "Pepco zone",
    "City of Danville": "AEP zone (Danville municipal system)", "City of Danville - (VA)": "AEP zone (Danville municipal system)",
    "City of Martinsville - (VA)": "AEP zone municipal", "City of Radford - (VA)": "AEP zone municipal",
    "City of Salem - (VA)": "AEP zone municipal", "Town of Bedford - (VA)": "AEP zone municipal",
    "Virginia Tech Electric Service": "AEP zone municipal (Blacksburg)",
    "Duke Energy Progress - (NC)": "Duke Energy Progress system, not PJM-connected",
}
TO_IN = {
    "City of Franklin - (VA)": "municipal system served from Dominion transmission (Southampton County)",
    "City of Harrisonburg - (VA)": "municipal system served from Dominion transmission",
    "City of Manassas - (VA)": "municipal system inside Dominion's northern Virginia area",
    "Town of Culpeper- (VA)": "municipal system served from Dominion transmission",
    "Community Electric Coop": "co-operative in south-east Virginia, Dominion zone by location",
    "Central Virginia Electric Coop": "co-operative in central Virginia, Dominion zone by location",
    "Southside Electric Coop, Inc": "co-operative in southside Virginia, Dominion zone by location",
    "Mecklenburg Electric Cooperative": "co-operative in southside Virginia, Dominion zone by location",
    "Northern Virginia Elec Coop": "co-operative in northern Virginia, Dominion zone by location",
    "Cape Hatteras Elec Member Corp": "north-east North Carolina, balancing authority PJM: Dominion zone by location",
    "Tideland Electric Member Corp": "north-east North Carolina, balancing authority PJM: Dominion zone by location",
    "Edgecombe-Martin County E M C": "north-east North Carolina, balancing authority PJM: Dominion zone by location",
    "Halifax Electric Member Corp": "north-east North Carolina, balancing authority PJM: Dominion zone by location",
    "Town of Edenton - (NC)": "north-east North Carolina, balancing authority PJM: Dominion zone by location",
    "Town of Scotland Neck - (NC)": "north-east North Carolina, balancing authority PJM: Dominion zone by location",
    "Town of Windsor- (NC)": "north-east North Carolina, balancing authority PJM: Dominion zone by location",
    "Duke Energy Carolinas, LLC": "owner field names Duke but balancing authority is PJM and the county is in north-east North Carolina: Dominion zone by location",
}
# Co-operatives whose territory spans two zones: by county (gate-13.md: "co-operative plants by location").
COUNTY_OUT = {
    "Old Dominion Electric Coop": {"Northampton": "Eastern Shore: DPL zone"},
    "Rappahannock Electric Coop": {"Frederick": "former Allegheny territory: APS zone", "Clarke": "former Allegheny territory: APS zone",
                                   "Warren": "former Allegheny territory: APS zone", "Shenandoah": "former Allegheny territory: APS zone"},
    "Shenandoah Valley Elec Coop": {"Frederick": "former Allegheny territory: APS zone", "Page": "LMP node at Riverton (Potomac Edison): APS zone",
                                    "Shenandoah": "former Allegheny territory: APS zone", "Warren": "former Allegheny territory: APS zone"},
}
# Plants with no transmission owner in EIA-860 (none had a generator operable in 2023): by location.
PLANT_HAND = {
    58804: ("in", "no transmission owner reported; Martin County, north-east North Carolina, balancing authority PJM: Dominion zone by location"),
    62386: ("out", "no transmission owner reported; Monongalia County, West Virginia: APS zone"),
    62387: ("out", "no transmission owner reported; Monongalia County, West Virginia: APS zone"),
}
COAL = {"BIT", "SUB", "LIG", "RC", "WC", "ANT", "SGC"}
OIL = {"DFO", "RFO", "KER", "JF", "WO", "PC"}


def comparison_class(pm: str, es: str) -> str:
    """Class used to compare with the Market Monitor's capacity table (unit type by prime mover and first fuel)."""
    if pm in ("CA", "CT", "CS"):
        return "combined_cycle"
    if pm == "GT":
        return "ct_gas" if es == "NG" else "ct_oil" if es in OIL else "ct_other"
    if pm == "IC":
        return "diesel"
    if pm == "ST":
        return ("nuclear" if es == "NUC" else "coal" if es in COAL else "steam_gas" if es == "NG"
                else "steam_oil" if es in OIL else "steam_other")
    return {"PV": "solar", "WT": "wind", "WS": "wind", "BA": "battery", "HY": "hydro", "PS": "pumped_storage",
            "FC": "fuel_cell"}.get(pm, "other")


def ym(y, m) -> str:
    return "" if pd.isna(y) else f"{int(y):04d}-{int(1 if pd.isna(m) else m):02d}"


def main(src: Path, out: Path) -> None:
    p = pd.read_excel(src / "2___Plant_Y2023.xlsx", header=1)
    p = p[pd.to_numeric(p["Plant Code"], errors="coerce").notna()].copy()
    p["Plant Code"] = p["Plant Code"].astype(int)
    p["TO"] = p["Transmission or Distribution System Owner"].fillna("").str.replace("&amp;", "&")
    p["BA"] = p["Balancing Authority Code"].fillna("")
    volt = pd.to_numeric(p.set_index("Plant Code")["Grid Voltage (kV)"], errors="coerce")
    frames = []
    for sh in ("Operable", "Retired and Canceled"):
        g = pd.read_excel(src / "3_1_Generator_Y2023.xlsx", sheet_name=sh, header=1)
        g["sheet"] = sh
        frames.append(g)
    g = pd.concat(frames, ignore_index=True)
    g = g[pd.to_numeric(g["Plant Code"], errors="coerce").notna()].copy()
    g["Plant Code"] = g["Plant Code"].astype(int)
    num = ["Operating Year", "Operating Month", "Retirement Year", "Retirement Month", "Planned Retirement Year",
           "Planned Retirement Month", "Nameplate Capacity (MW)", "Summer Capacity (MW)", "Winter Capacity (MW)"]
    for c in num:
        g[c] = pd.to_numeric(g[c], errors="coerce")
    # operable at any time in 2023: on the Operable sheet (existing on 31 Dec 2023) or retired in 2023 or later
    g = g[((g["sheet"] == "Operable") & (g["Operating Year"] <= 2023))
          | ((g["Status"] == "RE") & (g["Retirement Year"] >= 2023) & (g["Operating Year"] <= 2023))].copy()

    # ---- zone map: every plant in VA, NC, WV that is PJM-area (balancing authority PJM, or Dominion as transmission owner)
    z = p[p["State"].isin(STATES) & ((p["BA"] == "PJM") | (p["TO"] == VEPCO))].copy()
    rows = []
    for r in z.itertuples():
        to, county, ba = r.TO, r.County, r.BA
        if r[3] in PLANT_HAND:
            dec, rule, why, conf = PLANT_HAND[r[3]][0], "hand_plant", PLANT_HAND[r[3]][1], "medium"
        elif ba != "PJM":
            dec, rule, why, conf = "out", "balancing_authority", f"owner field names Dominion but balancing authority is {ba or 'blank'}", "medium"
        elif to == VEPCO:
            dec, rule, why, conf = "in", "transmission_owner", "balancing authority PJM and transmission owner Virginia Electric & Power", "high"
        elif to in COUNTY_OUT:
            if county in COUNTY_OUT[to]:
                dec, rule, why, conf = "out", "hand_county", COUNTY_OUT[to][county], "medium"
            else:
                dec, rule, why, conf = "in", "hand_county", f"co-operative plant in {county} County, Dominion zone by location", "medium"
        elif to in TO_OUT:
            dec, rule, why, conf = "out", "hand_owner", TO_OUT[to], "high" if "zone" in TO_OUT[to] else "medium"
        elif to in TO_IN:
            dec, rule, why, conf = "in", "hand_owner", TO_IN[to], "medium"
        else:
            dec, rule, why, conf = "unassigned", "", f"no rule for transmission owner {to!r}", ""
        rows.append((r[3], r[4], r.State, county, ba, to, dec, rule, why, conf))
    zm = pd.DataFrame(rows, columns=["plant_id", "plant_name", "state", "county", "balancing_authority", "transmission_owner",
                                     "decision", "rule", "reason", "confidence"])
    # plant-specific notes that the criteria name
    note = {3954: "Mount Storm (WV): Dominion plant on Dominion transmission; in (gate-13.md section 3)",
            56808: "Virginia City Hybrid Energy Center: Dominion-owned, but EIA-860 names Appalachian Power as transmission owner (Wise County); "
                   "out, to be confirmed by the coal class of the Market Monitor table (in or out moves coal by about 600 MW)"}
    for pid, txt in note.items():
        zm.loc[zm.plant_id == pid, "reason"] = txt
    zm.loc[zm.plant_id == 56808, "confidence"] = "low"
    mw23 = g.groupby("Plant Code")["Nameplate Capacity (MW)"].sum()
    zm["nameplate_mw_2023"] = zm.plant_id.map(mw23).fillna(0).round(1)
    zm = zm.sort_values(["state", "plant_id"])
    for c, v in (("source_id", "eia860"), ("vintage", "2023"), ("retrieved", RETRIEVED), ("method", "derived"),
                 ("basis", "EIA-860 2023 Schedule 2 plant file (balancing authority, transmission owner, county) + hand rule in scripts/g13/make_fleet.py"),
                 ("est_level", 2)):
        zm[c] = v

    # ---- fleet
    inz = set(zm.loc[zm.decision == "in", "plant_id"])
    f = g[g["Plant Code"].isin(inz)].copy()
    f["class"] = [comparison_class(a, b) for a, b in zip(f["Prime Mover"], f["Energy Source 1"])]
    op_ye = f["sheet"] == "Operable"
    # MW compared with the Market Monitor: summer capacity; nameplate for wind and solar (gate-13.md section 3)
    cmp_mw = f["Summer Capacity (MW)"].where(~f["class"].isin(["solar", "wind"]), f["Nameplate Capacity (MW)"])
    fl = pd.DataFrame({
        "plant_id": f["Plant Code"], "generator_id": f["Generator ID"].astype(str), "plant_name": f["Plant Name"],
        "state": f["State"], "county": f["County"], "utility_name": f["Utility Name"],
        "technology": f["Technology"], "prime_mover": f["Prime Mover"], "unit_code": f["Unit Code"].fillna(""),
        "energy_source_1": f["Energy Source 1"], "energy_source_2": f["Energy Source 2"].fillna(""),
        "class": f["class"], "status_2023": f["Status"],
        "nameplate_mw": f["Nameplate Capacity (MW)"], "summer_mw": f["Summer Capacity (MW)"], "winter_mw": f["Winter Capacity (MW)"],
        "compare_mw": cmp_mw,
        "in_service": [ym(y, m) for y, m in zip(f["Operating Year"], f["Operating Month"])],
        "retired": [ym(y, m) for y, m in zip(f["Retirement Year"], f["Retirement Month"])],
        "planned_retirement": [ym(y, m) for y, m in zip(f["Planned Retirement Year"], f["Planned Retirement Month"])],
        "operable_2023_12_31": op_ye.astype(int),
        # C13-1 second attempt (G13-6): the Market Monitor's table lists units interconnected through PJM; EIA-860 lists every
        # plant of 1 MW and more, also those on distribution systems. Compared: plants connected at 69 kV and above, every class.
        "grid_voltage_kv": f["Plant Code"].map(volt),
    }).sort_values(["plant_id", "generator_id"])
    fl["transmission_connected"] = (fl["grid_voltage_kv"] >= TRANSMISSION_KV).astype(int)
    for c, v in (("source_id", "eia860"), ("vintage", "2023"), ("retrieved", RETRIEVED), ("method", "observed"),
                 ("basis", "EIA-860 2023 Schedule 3 generator file, sheets Operable and Retired and Canceled; class and compare_mw derived by scripts/g13/make_fleet.py"),
                 ("confidence", "high")):
        fl[c] = v

    ye = fl[fl.operable_2023_12_31 == 1].assign(compare_mw_transmission=lambda d: d.compare_mw * d.transmission_connected)
    s = ye.groupby("class").agg(units=("generator_id", "size"), nameplate_mw=("nameplate_mw", "sum"),
                                summer_mw=("summer_mw", "sum"), compare_mw=("compare_mw", "sum"),
                                compare_mw_transmission=("compare_mw_transmission", "sum")).round(1).reset_index()
    tot = pd.DataFrame([["total", len(ye), round(ye.nameplate_mw.sum(), 1), round(ye.summer_mw.sum(), 1), round(ye.compare_mw.sum(), 1),
                         round(ye.compare_mw_transmission.sum(), 1)]], columns=s.columns)
    s = pd.concat([s, tot], ignore_index=True)

    out.mkdir(parents=True, exist_ok=True)
    zm.to_csv(out / "zone_map.csv", index=False)
    fl.to_csv(out / "fleet.csv", index=False)
    s.to_csv(out / "fleet_summary.csv", index=False)
    print(zm.groupby(["decision", "rule"]).agg(plants=("plant_id", "size"), mw=("nameplate_mw_2023", "sum")).round(0).to_string())
    print(f"fleet rows {len(fl)}; operable 31 Dec 2023: {len(ye)}; retired in 2023: {(fl.operable_2023_12_31 == 0).sum()}")
    print(s.to_string(index=False))
    un = zm[zm.decision == "unassigned"]
    if len(un):
        print(un[["plant_id", "plant_name", "state", "county", "transmission_owner", "nameplate_mw_2023"]].to_string())
        raise SystemExit(f"{len(un)} plants unassigned")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else Path("cases/raw/pjm_dom_2023"))
