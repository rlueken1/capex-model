#!/usr/bin/env python3
"""Write cases/rts_gmlc_x_my_shift2 and cases/rts_gmlc_x_my_shift2_1z (Gate 8 follow-up 13, DECISIONS 145(13)).

Same mechanism, base case and provenance conventions as `make_rts_gmlc_x_my_shift.py` (G8-7); the difference is that the net-load
peak changes season INSIDE the reported years: summer in 2025, winter in 2030, 2035 and the tail year 2040.
  1. existing wind and solar x 1.5 (2030), x 2.0 (2035, 2040), as in rts_gmlc_x_my_shift.
  2. load_hourly_by_year, from the 2025 base (= rts_gmlc_x load):
     non-heating hours x (1 + 1 %)^(year - 2025);
     heating-season hours (Dec-Feb of the 2020 source calendar) x HEAT_FACTOR[year];
     of those, the electrification peak hours (hours of day 7-9 and 18-21, 1-based) x EVENING_FACTOR[year] in addition.
SYNTHETIC TEST SHAPE, not a forecast: the factors are step values chosen so that the winter net-load peak passes the summer one by
2030. Every new value is method = assumed, confidence low, with a banner in its basis. Deterministic; no network.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import make_rts_gmlc_x_my_shift as s  # noqa: E402  (also puts scripts/g7 on the path)

BASE = s.BASE
OUT = ROOT / "cases" / "rts_gmlc_x_my_shift2"
OUT_1Z = ROOT / "cases" / "rts_gmlc_x_my_shift2_1z"
HEAT_FACTOR = {2025: 1.0, 2030: 1.20, 2035: 1.30, 2040: 1.38}
EVENING_FACTOR = {2025: 1.0, 2030: 1.20, 2035: 1.20, 2040: 1.20}
PEAK_HOURS = (7, 8, 9, 18, 19, 20, 21)          # hour of day, 1-based: (t - 1) % 24 + 1
G_OTHER = 0.01
BANNER = "ASSUMED BANNER (DECISIONS 145(13); synthetic test shape, not a forecast): "
LOAD_BASIS = (BANNER + "from the 2025 base = rts_gmlc_x load.csv: non-heating hours +1 %/yr compounded; heating-season hours (Dec-Feb of "
              "the 2020 source calendar) x 1.20 (2030), 1.30 (2035), 1.38 (2040); heating-season hours 7-9 and 18-21 of the day a "
              "further x 1.20 from 2030 (electrification-style winter morning/evening load); net-load peak moves to winter by 2030")

# The shared helpers of the G8-7 generator read these module constants.
s.SRC, s.VINTAGE = "rts_gmlc_x_my_shift2_assumed", "G8-13"
s.VRE_BASIS = (BANNER + "existing wind and solar (tech wind, solar_pv, solar_rtpv) x {f} of the base-year MW in {y} (x 1.5 in 2030, "
               "x 2.0 in 2035, held in the tail year 2040); exogenous additions with the unit's own profile; F7-0-2: no age retirement")
s.FLAT_BASIS = s.FLAT_BASIS.replace("rts_gmlc_x_my_shift", "rts_gmlc_x_my_shift2")


def hourly_load(load: pd.DataFrame, periods: pd.DataFrame, years: list[int]) -> pd.DataFrame:
    heat = s.heating_mask(load, periods)
    peak = heat & np.isin((load["t"].to_numpy() - 1) % 24 + 1, PEAK_HOURS)
    parts = []
    for y in years:
        f = np.where(heat, HEAT_FACTOR[y], (1 + G_OTHER) ** (y - years[0])) * np.where(peak, EVENING_FACTOR[y], 1.0)
        parts.append(pd.DataFrame({"zone": load["zone"], "year": y, "period_id": load["period_id"], "t": load["t"],
                                   "demand_mw": (load["demand_mw"].to_numpy(float) * f).round(4)}))
    return s.prov(pd.concat(parts, ignore_index=True), LOAD_BASIS)


def peak_table(hourly, periods, ex, res, avail) -> pd.DataFrame:
    """s.peak_table plus the season of each peak and the summer (Jun-Aug) / winter (Dec-Feb) net-load peaks; derived."""
    out = s.peak_table(hourly, periods, ex, res, avail)
    season = lambda d: "winter" if int(d[5:7]) in (12, 1, 2) else "summer" if int(d[5:7]) in (6, 7, 8) else "shoulder"  # noqa: E731
    out["load_peak_season"] = out["load_peak_date"].map(season)
    out["net_load_peak_season"] = out["net_load_peak_date"].map(season)
    start = periods.set_index("period_id")["source_start_date"]
    month = np.array([(pd.Timestamp(start[p]) + pd.Timedelta(days=int((t - 1) // 24))).month
                      for p, t in zip(hourly["period_id"], hourly["t"])])
    tech = res.set_index("resource_id")["tech"]
    vre = res.loc[(res["status"] == "existing") & res["tech"].isin(s.VRE_TECHS + ("csp",)), "resource_id"]
    a = avail[avail["resource_id"].isin(vre) & avail["resource_id"].map(tech).notna()]
    a = a.pivot_table(index=["period_id", "t"], columns="resource_id", values="availability_frac", sort=True)
    for name, months in (("summer", (6, 7, 8)), ("winter", (12, 1, 2))):
        vals = []
        for y in out["year"]:
            h = hourly[(hourly["year"] == y) & np.isin(month, months)]
            load = h.groupby(["period_id", "t"])["demand_mw"].sum()
            k0 = ex[ex["year"] == y].set_index("resource_id")["k0_mw"].reindex(a.columns)
            vals.append(round(float((load - (a * k0).sum(axis=1).reindex(load.index)).max()), 1))
        out[f"{name}_net_load_peak_mw"] = vals
    return out


NOTES = [
    ("S1", "load_growth", "all zones, hourly",
     "heating-season x 1.20/1.30/1.38 (2030/35/40), hours 7-9 and 18-21 of it a further x 1.20; other hours +1 %/yr",
     LOAD_BASIS + "; replaces load_by_year (+1.5 %/yr uniform in rts_gmlc_x_my)"),
    ("S2", "existing_vre_by_year", "existing wind, solar_pv, solar_rtpv", "x 1.0 (2025), x 1.5 (2030), x 2.0 (2035, 2040)",
     s.VRE_BASIS.format(f="1.5 / 2.0", y="2030 / 2035") + "; CSP and hydro flat; candidates k0 = 0 (DECISIONS 118)"),
    ("S3", "heating_season", "case", "calendar months 12, 1, 2 of the source year 2020",
     BANNER + "definition of heating-season hours: the date of the hour in the 2020 source calendar (block start date + day of block) "
     "falls in December, January or February; 91 days = 2,184 h of 8,784"),
]


SOURCE_DESC = ("Synthetic test shape of the rts_gmlc_x_my_shift2 cases (DECISIONS 145(13)): existing wind and solar x 1.5 (2030) / x 2.0 "
               "(2035), heating-season load x 1.20/1.30/1.38 with hours 7-9 and 18-21 a further x 1.20, other hours +1 %/yr; net-load "
               "peak moves to winter by 2030; not a forecast (scripts/make_rts_gmlc_x_my_shift2.py)")


def main() -> None:
    man = yaml.safe_load((BASE / "case.yaml").read_text())
    years = [int(y) for y in man["switches"]["my.years"]]
    assert years == list(HEAT_FACTOR)
    path = {k: (BASE / v["file"]).resolve() for k, v in man["tables"].items()}
    res = pd.read_csv(path["resources"])
    load = pd.read_csv(path["load"])
    periods = pd.read_csv(path["periods"])
    base_ass = pd.read_csv(BASE / "assumptions.csv", dtype=str, keep_default_na=False)
    cells = pd.read_csv(BASE / "provenance_cells.csv", dtype=str, keep_default_na=False)
    assert set(periods["rep_kind"]) == {"full_block"} and len(load) == 3 * len(periods) * 72

    # ---- three-zone case
    OUT.mkdir(exist_ok=True)
    hourly = hourly_load(load, periods, years)
    own = {"existing_by_year": s.existing(res, years), "load_hourly_by_year": hourly}
    tables = {}
    for name, entry in man["tables"].items():
        if name == "load_by_year":
            continue
        f = entry["file"]
        tables[name] = {**entry, "file": f if f.startswith("..") else f"../rts_gmlc_x_my/{f}"}
    for name, df in own.items():
        fn = f"{name}.csv.gz" if name == "load_hourly_by_year" else f"{name}.csv"
        s.write(df, OUT / fn)
        tables[name] = {"file": fn, "sha256": s.sha(OUT / fn)}
    s.write(cells, OUT / "provenance_cells.csv")
    # Case-local source registry: data/common/sources.csv is hash-pinned by other cases (T7f, T8b), so it is copied, not edited.
    common = pd.read_csv((BASE / man["tables"]["sources"]["file"]).resolve(), dtype=str, keep_default_na=False)
    s.write(pd.concat([common, pd.DataFrame([{"source_id": s.SRC, "description": SOURCE_DESC}])]), OUT / "sources.csv")
    tables["sources"] = {"file": "sources.csv", "sha256": s.sha(OUT / "sources.csv")}
    s.write(s.assumptions(base_ass, NOTES), OUT / "assumptions.csv")
    peaks = peak_table(hourly, periods, own["existing_by_year"], res, pd.read_csv(path["availability"]))
    s.write(peaks, OUT / "peak_by_year.csv")
    what = ("rts_gmlc_x_my with a net-load peak that moves from summer (2025) to winter (2030 on): existing wind and solar x 1.5 / "
            "x 2.0, electrification-style winter morning/evening load (load_hourly_by_year)")
    out_man = {**man, "case_id": OUT.name, "formulation_version": "F-0.9",
               "description": f"{what}; DECISIONS 145(13). Synthetic test shape, all trajectories assumed. F7-0-2: no age retirement.",
               "tables": tables}
    (OUT / "case.yaml").write_text(yaml.safe_dump(out_man, sort_keys=False, width=110))
    show = peaks[["year", "annual_twh", "load_peak_mw", "load_peak_date", "load_peak_hour", "load_peak_season", "net_load_peak_mw",
                  "net_load_peak_date", "net_load_peak_hour", "net_load_peak_season", "summer_net_load_peak_mw",
                  "winter_net_load_peak_mw"]]
    tail = (
        "\n**SYNTHETIC TEST SHAPE (assumed), internal test data, not a forecast.** Sibling of `rts_gmlc_x_my_shift`, whose net-load "
        "peak moves only in the tail year 2040. Changes against `rts_gmlc_x_my` (same years, rho 0.07, candidate costs, flat fuel):\n"
        "1. `existing_by_year.csv`: existing wind and solar x 1.5 in 2030, x 2.0 in 2035 and 2040 (as in `_shift`).\n"
        "2. `load_hourly_by_year.csv.gz`: non-heating hours +1 %/yr; heating-season (December, January, February) hours x 1.20 (2030), "
        "x 1.30 (2035), x 1.38 (2040) of the 2025 base; hours 7-9 and 18-21 of those days a further x 1.20 from 2030.\n\n"
        "Peaks by year (`peak_by_year.csv`, derived; net load = load minus existing wind, solar and CSP at the year's MW; dates on "
        "the 2020 source calendar):\n\n```\n" + show.T.to_string(header=False) + "\n```\n\n"
        "Setting: ts.shoulder on, N = 16, k = 4, `my.ts` default `shared` (formulation F-0.9).\n"
        "F7-0-2: no age retirement. Test system, internal use only (DECISIONS 34).\n")
    (OUT / "README.md").write_text(f"# cases/{OUT.name}\n\n{what} (DECISIONS 145(13)). Written by "
                                   "`scripts/make_rts_gmlc_x_my_shift2.py`; do not edit by hand.\n" + tail)

    # ---- one-zone copper plate (merge rules of rts_gmlc_x_my_shift_1z)
    OUT_1Z.mkdir(exist_ok=True)
    d = dict(source_id=s.SRC, vintage=s.VINTAGE, retrieved=s.RETRIEVED, method="derived", confidence="low")
    zone_basis = "derived: the three rts_gmlc zones merged into one copper plate, no links (as rts_gmlc_x_my_shift_1z)"
    res1, ids = s.merge_resources(res)
    load1 = load.groupby(["period_id", "t"], as_index=False, sort=False)["demand_mw"].sum()
    load1.insert(0, "zone", s.ZONE)
    load1["demand_mw"] = load1["demand_mw"].round(4)
    meta1 = pd.read_csv(path["load_meta"]).iloc[:1].assign(zone=s.ZONE, **d, est_level=1,
                                                           basis="derived: hourly sum of the three zone loads of rts_gmlc_x (gross, copper plate)")
    zones1 = pd.DataFrame([dict(zone_id=s.ZONE, name="RTS-GMLC single zone (copper plate, regions 1-3 merged)", rto="RTS-GMLC",
                                basis=zone_basis, **d)])
    hourly1 = hourly.groupby(["year", "period_id", "t"], as_index=False, sort=False)["demand_mw"].sum()
    hourly1["demand_mw"] = hourly1["demand_mw"].round(4)
    hourly1.insert(0, "zone", s.ZONE)
    hourly1 = s.prov(hourly1, "derived: hourly sum over the three zones of rts_gmlc_x_my_shift2 load_hourly_by_year; " + LOAD_BASIS)
    cbv = pd.read_csv(path["candidate_by_vintage"], dtype=str, keep_default_na=False)
    cbv1 = cbv.assign(resource_id=cbv["resource_id"].replace(ids))
    assert len(cbv1.drop(columns=["basis"]).drop_duplicates()) == len(cbv1.drop_duplicates(["resource_id", "build_year"]))
    cbv1 = cbv1.drop_duplicates(["resource_id", "build_year"]).reset_index(drop=True)
    merged = cbv1["resource_id"].isin(set(ids.values()))
    cbv1.loc[merged, "basis"] = "derived: identical candidate rows of zones r1-r3 merged per tech (limits inf); first source row: " + cbv1.loc[merged, "basis"]
    owned = {"zones": zones1, "load": load1, "load_meta": meta1, "resources": res1, "existing_by_year": s.existing(res1, years),
             "load_hourly_by_year": hourly1, "candidate_by_vintage": cbv1}
    t1 = {}
    for name, entry in tables.items():
        if name == "links":
            continue
        if name in owned:
            fn = f"{name}.csv.gz" if name == "load_hourly_by_year" else f"{name}.csv"
            s.write(owned[name], OUT_1Z / fn)
            t1[name] = {"file": fn, "sha256": s.sha(OUT_1Z / fn)}
        elif name == "sources":
            t1[name] = {**entry, "file": f"../{OUT.name}/sources.csv"}
        else:
            t1[name] = dict(entry)
            assert (OUT_1Z / entry["file"]).resolve() == (OUT / entry["file"]).resolve()
    s.write(s.merge_cells(pd.read_csv(BASE / "provenance_cells.csv"), res1, ids).assign(
        vintage=lambda c: c["vintage"].where(c["column"] != "zone", s.VINTAGE)), OUT_1Z / "provenance_cells.csv")
    s.write(s.assumptions(base_ass, NOTES + [("S4", "zone_aggregation", "all zones", "one copper-plate zone",
                                              zone_basis + "; identical thermal and storage candidates merged per tech, VRE candidates per source zone")]),
            OUT_1Z / "assumptions.csv")
    s.write(peaks, OUT_1Z / "peak_by_year.csv")        # system-level numbers: the same on one zone
    man1 = {**out_man, "case_id": OUT_1Z.name, "tables": t1,
            "description": "rts_gmlc_x_my_shift2 on one copper-plate zone; DECISIONS 145(13). Synthetic test shape, all "
                           "trajectories assumed. F7-0-2: no age retirement."}
    (OUT_1Z / "case.yaml").write_text(yaml.safe_dump(man1, sort_keys=False, width=110))
    (OUT_1Z / "README.md").write_text(
        f"# cases/{OUT_1Z.name}\n\n`rts_gmlc_x_my_shift2` on one copper-plate zone `rts` (size fallback for a full-chronology "
        "reference). Written by `scripts/make_rts_gmlc_x_my_shift2.py`: no links, hourly load summed, identical thermal and storage "
        "candidates merged per tech, VRE candidates kept per source zone; merged values `derived`.\n" + tail)
    print(show.to_string(index=False))


if __name__ == "__main__":
    main()
