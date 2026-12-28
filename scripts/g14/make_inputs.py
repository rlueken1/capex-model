#!/usr/bin/env python3
"""Gate 14, G14-1 (data lead): reference numbers and the inputs of sensitivity runs (a)-(d) of docs/gates/gate-14.md C14-4.

Writes cases/raw/pjm_dom_2023/g14/*.csv, every row with provenance. Published numbers were read in Actions run 52319272348
(`gate13-inspect`, scripts/g14/actions_refs.py: caption, row and page footer printed from the PDF) and are typed in below.
Derived tables need the pinned EIA-923 2023 folder (data/manifests/eia923.csv).
Usage: python scripts/g14/make_inputs.py <extracted f923_2023.zip folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "g13"))
import judge as J  # noqa: E402  (EIA-923 reader of the Gate 13 judge)

CASE, RAW = ROOT / "cases/pjm_dom_2023", ROOT / "cases/raw/pjm_dom_2023"
OUT = RAW / "g14"
TODAY = "2026-12-28"
RUN = "Actions run 52319272348 (gate13-inspect, pdftotext of the publisher's PDF: caption, row and page footer printed)"
SOM = "Monitoring Analytics, 2023 State of the Market Report for PJM"
Q3 = "Monitoring Analytics, 2023 Quarterly State of the Market Report for PJM: January through September"
DEFL_2023 = 122.451 / 125.587  # BEA GDP implicit price deflator, 2023 over 2024 (FRED A191RD3A086NBEA, read in the same run)
RGGI = {59: ("2023-03-08", 12.50), 60: ("2023-06-07", 12.73), 61: ("2023-09-06", 13.85), 62: ("2023-12-06", 14.88)}
KG_PER_SHORT_TON = 907.18474
# kg CO2 per MMBtu, EPA 40 CFR Part 98 Table C-1 (recalled, not opened: confidence medium)
EF = {"gas": 53.06, "coal": 93.28, "distillate": 73.96}
# Table 5-33, 2023 row: EFOF, EPOF, EMOF, EAF (%)
T533 = {"Coal": (7.9, 13.6, 7.0, 71.6), "Combined Cycle": (2.9, 11.6, 2.1, 83.4), "Combustion Turbine": (2.3, 6.6, 2.2, 88.9),
        "Diesel": (12.1, 0.3, 3.6, 84.0), "Hydroelectric": (3.3, 14.6, 3.7, 78.4), "Nuclear": (0.7, 4.1, 1.6, 93.6),
        "Other": (4.5, 9.2, 6.8, 79.4)}
TECH_CLASS = {"coal": "Coal", "combined_cycle": "Combined Cycle", "ct_gas": "Combustion Turbine", "ct_oil": "Combustion Turbine",
              "ct_other": "Combustion Turbine", "diesel": "Diesel", "steam_gas": "Other", "steam_other": "Other",
              "hydro": "Hydroelectric", "pumped_storage": "Hydroelectric"}


def prov(source_id, vintage, method, basis, confidence, est_level=""):
    return dict(source_id=source_id, vintage=vintage, retrieved=TODAY, method=method, basis=basis, confidence=confidence, est_level=est_level)


def reference_numbers() -> pd.DataFrame:
    r = []

    def add(q, v, unit, page, **p):
        r.append(dict(quantity=q, value=v, unit=unit, page=page, **p))
    t116 = f"{SOM}, Section 11, Table 11-6 'Zonal day-ahead load-weighted average LMP components (Dollars per MWh): 2022 and 2023', row DOM, 2023; {RUN}"
    for q, v in [("dom_da_lmp_load_weighted_2023", 37.82), ("dom_da_energy_component_2023", 31.88),
                 ("dom_da_congestion_component_2023", 5.17), ("dom_da_loss_component_2023", 0.77)]:
        add(q, v, "USD/MWh nominal", 622, **prov("imm", "SOM 2023", "observed", t116, "high"))
    t118 = (f"{SOM}, Section 11, Table 11-8 'Hub day-ahead average LMP components (Dollars per MWh): 2022 and 2023', row Western Hub, 2023 "
            f"(energy 30.31, congestion 2.53, loss 0.23); the title says 'average', not load-weighted: read as a simple average of hours; {RUN}")
    add("western_hub_da_lmp_2023", 33.07, "USD/MWh nominal", 623, **prov("imm", "SOM 2023", "observed", t118, "high"))
    t354 = (f"{Q3}, Section 3, Table 3-54 'Day-ahead zonal average and load-weighted average LMP (Dollars per MWh): January through "
            f"September, 2022 and 2023', row DOM; printed page 197 (gate-14.md says 198); {RUN}")
    add("dom_da_lmp_load_weighted_jan_sep_2023", 37.41, "USD/MWh nominal", 197, **prov("imm", "2023 Q3", "observed", t354, "high"))
    add("dom_da_lmp_simple_jan_sep_2023", 35.12, "USD/MWh nominal", 197, **prov("imm", "2023 Q3", "observed", t354, "high"))
    for n, (day, price) in RGGI.items():
        add(f"rggi_clearing_price_auction_{n}", price, "USD/short ton CO2 nominal", 1,
            **prov("rggi_auctions", day, "observed", f"RGGI, Inc. press release, Auction {n} ({day}): 'sold at the auction at a clearing price of ${price:.2f}'; {RUN}", "high"))
    mean = sum(p for _, p in RGGI.values()) / 4
    add("rggi_mean_2023_nominal", round(mean, 2), "USD/short ton CO2 nominal", "",
        **prov("rggi_auctions", "2023", "derived", "simple mean of the four 2023 auction clearing prices (59-62)", "high", 2))
    add("rggi_mean_2023_real_2024", round(mean / DEFL_2023, 4), "USD/short ton CO2, 2024 USD", "",
        **prov("rggi_auctions", "2023", "derived", "mean of the four 2023 clearing prices divided by the deflator 2023/2024 = 122.451/125.587", "high", 2))
    add("rggi_unit_threshold_mw", 25, "MW nameplate", "",
        **prov("va_reg", "9VAC5-140-6040 A", "observed", "Virginia Register, 9VAC5-140-6040 A: 'Any fossil fuel-fired unit that serves an electricity generator with a nameplate "
               "capacity equal to or greater than 25 MWe shall be a CO2 budget unit'; Part VII repealed effective December 31, 2023, allowances for the remaining obligation "
               f"due by March 1, 2024 (register.dls.virginia.gov/details.aspx?id=10564); {RUN}", "high"))
    add("gdp_deflator_2023_over_2024", round(DEFL_2023, 5), "ratio", "",
        **prov("bea_gdpdef", "FRED A191RD3A086NBEA, read 2026-12-28", "observed", f"BEA GDP implicit price deflator, annual, index 2017 = 100: 2023 = 122.451, 2024 = 125.587; {RUN}", "high"))
    return pd.DataFrame(r)


def month_load() -> pd.Series:
    load, per = pd.read_csv(CASE / "load.csv"), pd.read_csv(CASE / "periods.csv")
    d = load.merge(per[["period_id", "source_start_date"]], on="period_id")
    day = pd.to_datetime(d.source_start_date) + pd.to_timedelta((d.t - 1) // 24, unit="D")
    return d.groupby(day.dt.month).demand_mw.sum()


def net_imports(p1: pd.DataFrame, fleet: pd.DataFrame) -> pd.DataFrame:
    zm = pd.read_csv(RAW / "zone_map.csv")
    d = p1[J.num(p1["Plant Id"]).isin(set(zm[zm.decision == "in"].plant_id))]
    ds_plants = set(fleet[(fleet["class"] == "solar") & (fleet.transmission_connected == 0)].plant_id)
    ds = d[J.num(d["Plant Id"]).isin(ds_plants) & (d["Reported Fuel Type Code"].astype(str).str.strip() == "SUN")]
    load = month_load()
    rows = []
    for i, m in enumerate(J.MONTHS, 1):
        hours = pd.Period(f"2023-{i:02d}").days_in_month * 24 + (-1 if i == 3 else 1 if i == 11 else 0)
        gen, dsg = J.num(d[f"Netgen {m}"]).fillna(0).sum(), J.num(ds[f"Netgen {m}"]).fillna(0).sum()
        ni = load[i] - gen
        rows.append(dict(month=i, hours_local=hours, load_mwh=round(load[i], 1), in_zone_net_generation_mwh=round(gen, 1),
                         net_import_mwh=round(ni, 1), net_import_flat_mw=round(ni / hours, 2),
                         distribution_solar_net_generation_mwh=round(dsg, 1), net_import_run_e_mwh=round(ni + dsg, 1),
                         net_import_run_e_flat_mw=round((ni + dsg) / hours, 2),
                         **prov("eia923", "2023 final revision", "derived",
                                "case load of the month (cases/pjm_dom_2023/load.csv, EIA-930 sub-region DOM, local hour ending) minus EIA-923 2023 page 1 net generation "
                                "of every in-zone plant (zone_map.csv decision = in; all fuels and prime movers, pumped storage counted at its negative net), flat MW = "
                                "energy / local hours of the month; run (e) adds back the EIA-923 solar generation of the plants below 69 kV; inherits zone-map, loss "
                                "and metering error and EIA's monthly allocation of annual reporters; not a published figure", "low", 2)))
    return pd.DataFrame(rows)


def co2_units(res: pd.DataFrame, fleet: pd.DataFrame, price_2024: float) -> pd.DataFrame:
    f = fleet[["plant_id", "generator_id", "state"]].astype({"generator_id": str})
    x = res[res.type == "TH"].merge(f, left_on=["x_eia_plant_id", "x_eia_gen_id"], right_on=["plant_id", "generator_id"], how="left")
    assert x.state.notna().all()
    x = x[(x.state == "VA") & x.fuel.isin(EF) & (x.x_nameplate_mw >= 25)].copy()
    x["co2_kg_per_mmbtu"] = x.fuel.map(EF)
    x["co2_short_ton_per_mwh"] = (x.heat_rate_mmbtu_mwh * x.co2_kg_per_mmbtu / KG_PER_SHORT_TON).round(5)
    x["co2_adder_usd_mwh_2024"] = (x.co2_short_ton_per_mwh * price_2024).round(4)
    cols = ["resource_id", "x_plant_name", "state", "tech", "fuel", "x_nameplate_mw", "k0_mw", "heat_rate_mmbtu_mwh", "co2_kg_per_mmbtu",
            "co2_short_ton_per_mwh", "co2_adder_usd_mwh_2024"]
    p = prov("epa_ghg_factors", "40 CFR 98 Table C-1 (recalled 2026-12)", "derived",
             f"adder = case heat rate x fuel CO2 factor (EPA 40 CFR Part 98 Table C-1, kg/MMBtu: natural gas 53.06, bituminous coal 93.28, distillate No. 2 73.96; "
             f"recalled, not opened) / 907.18474 kg per short ton x {price_2024:.4f} USD/short ton (2024 USD, reference_numbers.csv rggi_mean_2023_real_2024); "
             "unit list = Virginia (EIA-860 state), fuel coal, gas or distillate, generator nameplate >= 25 MW (9VAC5-140-6040 A); heat rates are plant annual "
             "averages or estimates as labelled in the case", "medium", 4)
    return x[cols].assign(**p)


def outages(res: pd.DataFrame) -> pd.DataFrame:
    mw = res.groupby("tech").k0_mw.sum()
    rows = []
    for tech, cls in TECH_CLASS.items():
        f, p, m, eaf = T533[cls]
        note = ""
        if tech == "hydro":
            note = ("case hydro availability already equals observed EIA-923 monthly energy, which includes outages: a derate counts them twice "
                    "(gate-14.md C14-4 (c) says fossil and hydro; question for the gate review)")
        if tech == "pumped_storage":
            note = "not named by C14-4 (c); rate given in case the review moves the hydro derate here"
        rows.append(dict(tech=tech, market_monitor_class=cls, efof_pct=f, epof_pct=p, emof_pct=m, eaf_pct=eaf, derate_frac=round((f + p + m) / 100, 4),
                         case_mw=round(float(mw.get(tech, 0.0)), 1), note=note,
                         **prov("imm", "SOM 2023", "observed" if not note else "observed",
                                f"{SOM}, Section 5, Table 5-33 'EFOF, EPOF, EMOF and EAF by unit type: 2007 to 2023', 2023 row, column {cls}, printed page 346; "
                                f"derate = EFOF + EPOF + EMOF, flat over the year; PJM-wide class value, not Dominion; class mapping of the case tech by the data lead; {RUN}",
                                "medium")))
    return pd.DataFrame(rows)


def dist_solar(res: pd.DataFrame, fleet: pd.DataFrame, p1: pd.DataFrame) -> pd.DataFrame:
    f = fleet[(fleet["class"] == "solar") & (fleet.transmission_connected == 0)].astype({"generator_id": str})
    x = res.merge(f[["plant_id", "generator_id", "grid_voltage_kv"]], left_on=["x_eia_plant_id", "x_eia_gen_id"], right_on=["plant_id", "generator_id"])
    sun = p1[p1["Reported Fuel Type Code"].astype(str).str.strip() == "SUN"]
    gen = J.num(sun["Net Generation (Megawatthours)"]).groupby(J.num(sun["Plant Id"])).sum()
    x["plant_net_generation_2023_mwh"] = x.plant_id.map(gen).fillna(0.0).round(1)
    cols = ["resource_id", "plant_id", "x_plant_name", "k0_mw", "grid_voltage_kv", "x_in_service", "plant_net_generation_2023_mwh"]
    p = prov("eia860", "2023", "derived",
             "solar generators of in-zone plants whose EIA-860 2023 plant-file grid voltage is below 69 kV (fleet.csv transmission_connected = 0); they may already be "
             "netted from metered load, so run (d) removes all of them: an upper bound (gate-13 review M13-6, K13-11); plant generation = EIA-923 2023 page 1, fuel SUN "
             "(plant total, repeated on each generator row)", "medium", 2)
    return x[cols].assign(**p)


SOURCES = [
    ("imm", "Monitoring Analytics (PJM Market Monitor), State of the Market Report for PJM 2023 (Sections 5, 11, 12) and 2023 Q3 quarterly report (Section 3); numbers transcribed with page, PDFs not stored"),
    ("rggi_auctions", "RGGI, Inc. auction press releases, Auctions 59-62 (2023): clearing prices"),
    ("va_reg", "Virginia Register of Regulations, 9VAC5-140 Part VII (CO2 Budget Trading Program; applicability 9VAC5-140-6040; repeal effective 2023-12-31)"),
    ("epa_ghg_factors", "EPA 40 CFR Part 98 Subpart C Table C-1: default CO2 emission factors by fuel"),
]


def main(eia923: Path) -> None:
    OUT.mkdir(exist_ok=True)
    p1 = J.load_eia923(eia923)["page1"]
    res, fleet = pd.read_csv(CASE / "resources.csv"), pd.read_csv(RAW / "fleet.csv")
    ref = reference_numbers()
    price = float(ref.set_index("quantity").value["rggi_mean_2023_real_2024"])
    tables = {"reference_numbers": ref, "sens_a_net_imports": net_imports(p1, fleet), "sens_b_co2": co2_units(res, fleet, price),
              "sens_c_outages": outages(res), "sens_d_dist_solar": dist_solar(res, fleet, p1),
              "sources_g14": pd.DataFrame(SOURCES, columns=["source_id", "description"])}
    for name, t in tables.items():
        blank = int(t.drop(columns=[c for c in ("page", "est_level", "note", "grid_voltage_kv") if c in t]).isna().sum().sum())
        t.to_csv(OUT / f"{name}.csv", index=False, lineterminator="\n")
        print(f"{name}: {len(t)} rows, blank cells {blank}")
    a, b, d = tables["sens_a_net_imports"], tables["sens_b_co2"], tables["sens_d_dist_solar"]
    print(a[["month", "load_mwh", "in_zone_net_generation_mwh", "net_import_mwh", "net_import_flat_mw", "net_import_run_e_flat_mw"]].to_string(index=False))
    print(f"year: load {a.load_mwh.sum()/1e6:.3f} TWh, in-zone generation {a.in_zone_net_generation_mwh.sum()/1e6:.3f} TWh, net import {a.net_import_mwh.sum()/1e6:.3f} TWh "
          f"({a.net_import_mwh.sum()/a.load_mwh.sum():.1%} of load); distribution solar {a.distribution_solar_net_generation_mwh.sum()/1e6:.3f} TWh")
    print(b.groupby(["tech", "fuel"]).agg(units=("k0_mw", "size"), mw=("k0_mw", "sum"), adder_mean=("co2_adder_usd_mwh_2024", "mean"),
                                           adder_min=("co2_adder_usd_mwh_2024", "min"), adder_max=("co2_adder_usd_mwh_2024", "max")).round(2).to_string())
    print(f"CO2 price {price:.4f} USD/short ton (2024 USD); units {len(b)}, {b.k0_mw.sum():.1f} MW")
    print(tables["sens_c_outages"][["tech", "market_monitor_class", "derate_frac", "case_mw"]].to_string(index=False))
    print(f"distribution solar: {len(d)} generators, {d.k0_mw.sum():.1f} MW, {d.plant_id.nunique()} plants, "
          f"{d.drop_duplicates('plant_id').plant_net_generation_2023_mwh.sum()/1e6:.3f} TWh; plants with no EIA-923 generation: "
          f"{(d.drop_duplicates('plant_id').plant_net_generation_2023_mwh == 0).sum()}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
