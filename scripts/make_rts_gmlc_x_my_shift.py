#!/usr/bin/env python3
"""Write cases/rts_gmlc_x_my_shift and cases/rts_gmlc_x_my_shift_1z (G8-7; gate-8.md section 5 C8-2, owner q8, q9).

`rts_gmlc_x_my_shift` = `rts_gmlc_x_my` (same years, rho, candidate costs by vintage, flat fuel) with two assumed changes that move
the net-load peak, so that `my.ts = per_year` has something to find:
  1. existing wind and solar (tech wind, solar_pv, solar_rtpv; existing resources only) x 1.5 in 2030 and x 2.0 in 2035, held at
     x 2.0 in the tail year 2040, in existing_by_year.csv. Candidate rows keep k0 = 0 (DECISIONS 118). CSP and hydro stay flat.
  2. winter-weighted load growth through load_hourly_by_year.csv.gz (F-0.9 section 7.0.12 item 4; replaces load_by_year.csv):
     heating-season hours +3 %/yr, all other hours +1 %/yr, compounded from the 2025 base (= the rts_gmlc_x load).
     Heating season = calendar months December, January, February of the source year (2020) of the hour, i.e. the date
     `source_start_date` of its 72-h source block + (t - 1) // 24 days.
`rts_gmlc_x_my_shift_1z` = the same on one copper-plate zone (X0^my fallback, owner q9), built as `rts_gmlc_x_lcstor_1z`
(DECISIONS 115(2); scripts/g7/make_lcstor_1z.py): zones merged, no links, hourly load summed, identical thermal and storage
candidates merged per tech, VRE candidates kept per source zone.
Deterministic; no network. Every new value is method = assumed, confidence low, with a banner in its basis; sums are derived.
Formulation F-0.9: the loader accepts these cases only after G8-6 (load_hourly_by_year).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "g7"))
from make_lcstor_1z import ZONE, merge_cells, merge_resources  # noqa: E402

BASE = ROOT / "cases" / "rts_gmlc_x_my"
OUT = ROOT / "cases" / "rts_gmlc_x_my_shift"
OUT_1Z = ROOT / "cases" / "rts_gmlc_x_my_shift_1z"
SRC = "rts_gmlc_x_my_shift_assumed"
VINTAGE = "G8-7"
RETRIEVED = "2026-12-24"
VRE_FACTOR = {2025: 1.0, 2030: 1.5, 2035: 2.0, 2040: 2.0}
VRE_TECHS = ("wind", "solar_pv", "solar_rtpv")
HEATING_MONTHS = (12, 1, 2)
G_HEAT, G_OTHER = 0.03, 0.01
BANNER = "ASSUMED BANNER (gate-8.md C8-2, owner q8; internal test data, not a forecast): "
LOAD_BASIS = (BANNER + "heating-season hours (Dec-Feb of the 2020 source calendar) +3 %/yr, all other hours +1 %/yr, compounded from "
              "the 2025 base = rts_gmlc_x load.csv; so the net-load peak moves toward winter")
VRE_BASIS = (BANNER + "existing wind and solar (tech wind, solar_pv, solar_rtpv) x {f} of the base-year MW in {y} (x 1.5 in 2030, x 2.0 in "
             "2035, held in the tail year 2040); exogenous additions with the unit's own profile; F7-0-2: no age retirement")
FLAT_BASIS = ("F7-0-2 BANNER: no age retirement. RTS-GMLC has no commissioning years, so existing capacity is held at its base-year "
              "value in every model year (assumed; gate-7.md F7-0-2); not a wind/solar unit, so not scaled in rts_gmlc_x_my_shift")
P = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]


def prov(df: pd.DataFrame, basis, method: str = "assumed", confidence: str = "low") -> pd.DataFrame:
    return df.assign(source_id=SRC, vintage=VINTAGE, retrieved=RETRIEVED, method=method, basis=basis, confidence=confidence)


def write(df: pd.DataFrame, path: Path) -> None:
    if path.suffix == ".gz":        # mtime 0, no embedded name -> byte-reproducible
        with open(path, "wb") as fh:
            df.to_csv(fh, index=False, compression={"method": "gzip", "mtime": 0, "filename": ""}, lineterminator="\n")
    else:
        df.to_csv(path, index=False, lineterminator="\n")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def heating_mask(load: pd.DataFrame, periods: pd.DataFrame) -> np.ndarray:
    start = periods.set_index("period_id")["source_start_date"].map(dt.date.fromisoformat)
    month = np.array([(start[p] + dt.timedelta(days=int((t - 1) // 24))).month for p, t in zip(load["period_id"], load["t"])])
    return np.isin(month, HEATING_MONTHS)


def hourly_load(load: pd.DataFrame, periods: pd.DataFrame, years: list[int]) -> pd.DataFrame:
    heat = heating_mask(load, periods)
    parts = []
    for y in years:
        f = np.where(heat, (1 + G_HEAT) ** (y - years[0]), (1 + G_OTHER) ** (y - years[0]))
        parts.append(pd.DataFrame({"zone": load["zone"], "year": y, "period_id": load["period_id"], "t": load["t"],
                                   "demand_mw": (load["demand_mw"].to_numpy(float) * f).round(4)}))
    return prov(pd.concat(parts, ignore_index=True), LOAD_BASIS)


def existing(res: pd.DataFrame, years: list[int]) -> pd.DataFrame:
    rows = []
    for r in res.itertuples():
        scaled = r.status == "existing" and r.tech in VRE_TECHS
        for y in years:
            f = VRE_FACTOR[y] if scaled else 1.0
            rows.append({"resource_id": r.resource_id, "year": y, "k0_mw": round(r.k0_mw * f, 6),
                         "e0_mwh": r.e0_mwh if r.type == "ST" else None,
                         "_b": VRE_BASIS.format(f=f, y=y) if scaled else FLAT_BASIS})
    df = pd.DataFrame(rows)
    return prov(df.drop(columns="_b"), df["_b"])


def peak_table(hourly: pd.DataFrame, periods: pd.DataFrame, ex: pd.DataFrame, res: pd.DataFrame, avail: pd.DataFrame) -> pd.DataFrame:
    """System load peak and net-load peak (load - existing wind/solar/CSP output at the year's K0) per model year; derived."""
    start = periods.set_index("period_id")["source_start_date"].map(dt.date.fromisoformat)
    day = lambda p, t: start[p] + dt.timedelta(days=int((t - 1) // 24))          # noqa: E731
    tech = res.set_index("resource_id")["tech"]
    a = avail[avail["resource_id"].map(tech).isin(VRE_TECHS + ("csp",)) & avail["resource_id"].isin(
        res.loc[res["status"] == "existing", "resource_id"])]
    a = a.pivot_table(index=["period_id", "t"], columns="resource_id", values="availability_frac", sort=True)
    out = []
    for y, g in hourly.groupby("year"):
        load = g.groupby(["period_id", "t"])["demand_mw"].sum().sort_index()
        k0 = ex[ex["year"] == y].set_index("resource_id")["k0_mw"].reindex(a.columns)
        net = load - (a * k0).sum(axis=1).reindex(load.index)
        (p, t), (pn, tn) = load.idxmax(), net.idxmax()
        top = net.sort_values(ascending=False).head(100).index
        heat = sum(day(pp, tt).month in HEATING_MONTHS for pp, tt in top)
        hs = sum(float(v) for (pp, tt), v in load.items() if day(pp, tt).month in HEATING_MONTHS)
        out.append(dict(year=int(y), annual_twh=round(float(load.sum()) / 1e6, 4), heating_season_energy_share=round(hs / float(load.sum()), 4),
                        load_peak_mw=round(float(load.max()), 1), load_peak_date=day(p, t).isoformat(), load_peak_hour=int((t - 1) % 24) + 1,
                        net_load_peak_mw=round(float(net.max()), 1), net_load_peak_date=day(pn, tn).isoformat(),
                        net_load_peak_hour=int((tn - 1) % 24) + 1, top100_net_load_hours_in_heating_season=int(heat)))
    return pd.DataFrame(out)


def assumptions(base: pd.DataFrame, extra: list[dict]) -> pd.DataFrame:
    base = base[base["id"] != "M4"]              # the +1.5 %/yr uniform growth row of rts_gmlc_x_my does not apply here
    rows = [dict(id=i, parameter=p, applies_to=a, value=v, method="assumed", est_level="", confidence="low", source_id=SRC, basis=b,
                 status="used") for i, p, a, v, b in extra]
    return pd.concat([base, pd.DataFrame(rows)], ignore_index=True)


NOTES = [
    ("S1", "load_growth", "all zones, hourly", "heating season (Dec-Feb) +3 %/yr, other hours +1 %/yr; load_hourly_by_year.csv.gz",
     LOAD_BASIS + "; replaces load_by_year (+1.5 %/yr uniform in rts_gmlc_x_my)"),
    ("S2", "existing_vre_by_year", "existing wind, solar_pv, solar_rtpv", "x 1.0 (2025), x 1.5 (2030), x 2.0 (2035, 2040)",
     VRE_BASIS.format(f="1.5 / 2.0", y="2030 / 2035") + "; CSP and hydro flat; candidates k0 = 0 (DECISIONS 118)"),
    ("S3", "heating_season", "case", "calendar months 12, 1, 2 of the source year 2020",
     BANNER + "definition of heating-season hours: the date of the hour in the 2020 source calendar (block start date + day of block) "
     "falls in December, January or February; 91 days = 2,184 h of 8,784"),
]


def main() -> None:
    man = yaml.safe_load((BASE / "case.yaml").read_text())
    years = [int(y) for y in man["switches"]["my.years"]]
    assert years == list(VRE_FACTOR)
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
    own = {"existing_by_year": existing(res, years), "load_hourly_by_year": hourly}
    tables = {}
    for name, entry in man["tables"].items():
        if name == "load_by_year":                 # F-0.9 7.0.12 item 4: exactly one of load_by_year / load_hourly_by_year
            continue
        f = entry["file"]
        tables[name] = {**entry, "file": f if f.startswith("..") else f"../rts_gmlc_x_my/{f}"}
    for name, df in own.items():
        fn = f"{name}.csv.gz" if name == "load_hourly_by_year" else f"{name}.csv"
        write(df, OUT / fn)
        tables[name] = {"file": fn, "sha256": sha(OUT / fn)}
    write(cells, OUT / "provenance_cells.csv")
    write(assumptions(base_ass, NOTES), OUT / "assumptions.csv")
    peaks = peak_table(hourly, periods, own["existing_by_year"], res, pd.read_csv(path["availability"]))
    write(peaks, OUT / "peak_by_year.csv")
    what = ("rts_gmlc_x_my with a moving net-load peak: existing wind and solar x 1.5 (2030) / x 2.0 (2035), heating-season load "
            "+3 %/yr vs +1 %/yr other hours (load_hourly_by_year)")
    out_man = {**man, "case_id": OUT.name, "formulation_version": "F-0.9",
               "description": f"{what}; G8-7, gate-8.md C8-2. All trajectories assumed. F7-0-2: no age retirement.", "tables": tables}
    (OUT / "case.yaml").write_text(yaml.safe_dump(out_man, sort_keys=False, width=110))
    readme_tail = (
        "\n**ASSUMED, internal test data, not a forecast.** Changes against `rts_gmlc_x_my` (same years 2025/2030/2035 + tail 2040, "
        "rho 0.07, candidate costs by vintage, flat fuel):\n"
        "1. `existing_by_year.csv`: existing wind and solar (tech `wind`, `solar_pv`, `solar_rtpv`) x 1.5 in 2030, x 2.0 in 2035 and "
        "2040; CSP, hydro and all other units flat; candidate rows 0 (DECISIONS 118).\n"
        "2. `load_hourly_by_year.csv.gz` (F-0.9 section 7.0.12 item 4; key `zone, year, period_id, t`; replaces `load_by_year.csv`): "
        "heating-season hours +3 %/yr, other hours +1 %/yr from the 2025 base (= `rts_gmlc_x` load). **Heating season = December, "
        "January, February** of the 2020 source calendar (date of the hour = block start date + day of block).\n\n"
        "System load and net load (load minus existing wind, solar and CSP output at the year's MW) by year (`peak_by_year.csv`, "
        "derived; dates on the 2020 source calendar):\n\n```\n" + peaks.T.to_string(header=False) + "\n```\n\n"
        "**Finding for the review:** with these owner-approved rates the load peak stays in summer in every year; the net-load peak "
        "moves to winter only in the tail year 2040, and the reported years 2025-2035 see the winter share of the top-100 net-load hours "
        "grow (last row) rather than a moved peak hour.\n\n"
        "**Formulation F-0.9: the loader accepts this case only after G8-6** (`load_hourly_by_year`). Setting: ts.shoulder on, N = 16, "
        "k = 4, `my.ts` default `shared`; G8-8 runs `shared`, `per_year` and the full-chronology reference X0^my.\n"
        "F7-0-2: no age retirement. Test system, internal use only (DECISIONS 34).\n")
    (OUT / "README.md").write_text(f"# cases/{OUT.name}\n\n{what} (gate-8.md section 5 C8-2, G8-7). Written by "
                                   "`scripts/make_rts_gmlc_x_my_shift.py`; do not edit by hand.\n" + readme_tail)

    # ---- one-zone copper plate (as rts_gmlc_x_lcstor_1z)
    OUT_1Z.mkdir(exist_ok=True)
    d = dict(source_id=SRC, vintage=VINTAGE, retrieved=RETRIEVED, method="derived", confidence="low")
    zone_basis = "derived: the three rts_gmlc zones merged into one copper plate, no links (gate-8.md C8-2 X0^my fallback, owner q9)"
    res1, ids = merge_resources(res)
    load1 = load.groupby(["period_id", "t"], as_index=False, sort=False)["demand_mw"].sum()
    load1.insert(0, "zone", ZONE)
    load1["demand_mw"] = load1["demand_mw"].round(4)
    meta1 = pd.read_csv(path["load_meta"]).iloc[:1].assign(zone=ZONE, **d, est_level=1,
                                                           basis="derived: hourly sum of the three zone loads of rts_gmlc_x (gross, copper plate)")
    zones1 = pd.DataFrame([dict(zone_id=ZONE, name="RTS-GMLC single zone (copper plate, regions 1-3 merged)", rto="RTS-GMLC",
                                basis=zone_basis, **d)])
    hourly1 = hourly.groupby(["year", "period_id", "t"], as_index=False, sort=False)["demand_mw"].sum()
    hourly1["demand_mw"] = hourly1["demand_mw"].round(4)
    hourly1.insert(0, "zone", ZONE)
    hourly1 = prov(hourly1, "derived: hourly sum over the three zones of rts_gmlc_x_my_shift load_hourly_by_year; " + LOAD_BASIS, "assumed")
    ex1 = existing(res1, years)
    cbv = pd.read_csv(path["candidate_by_vintage"], dtype=str, keep_default_na=False)
    cbv1 = cbv.assign(resource_id=cbv["resource_id"].replace(ids))
    dup = cbv1.drop(columns=["basis"]).drop_duplicates()
    assert len(dup) == len(cbv1.drop_duplicates(["resource_id", "build_year"])), "merged candidates differ by zone in candidate_by_vintage"
    cbv1 = cbv1.drop_duplicates(["resource_id", "build_year"]).reset_index(drop=True)
    merged = cbv1["resource_id"].isin(set(ids.values()))
    cbv1.loc[merged, "basis"] = "derived: identical candidate rows of zones r1-r3 merged per tech (limits inf); first source row: " + cbv1.loc[merged, "basis"]
    assert set(cbv1["resource_id"]) == set(res1.loc[res1["status"] == "candidate", "resource_id"])
    owned = {"zones": zones1, "load": load1, "load_meta": meta1, "resources": res1, "existing_by_year": ex1,
             "load_hourly_by_year": hourly1, "candidate_by_vintage": cbv1}
    t1 = {}
    for name, entry in tables.items():
        if name == "links":
            continue
        if name in owned:
            fn = f"{name}.csv.gz" if name == "load_hourly_by_year" else f"{name}.csv"
            write(owned[name], OUT_1Z / fn)
            t1[name] = {"file": fn, "sha256": sha(OUT_1Z / fn)}
        else:
            f = entry["file"]                                  # every remaining reference resolves the same from a sibling case dir
            t1[name] = dict(entry, file=f)
            assert (OUT_1Z / f).resolve() == (OUT / f).resolve()
    write(merge_cells(pd.read_csv(BASE / "provenance_cells.csv"), res1, ids).assign(
        vintage=lambda c: c["vintage"].where(c["column"] != "zone", VINTAGE)), OUT_1Z / "provenance_cells.csv")
    write(assumptions(base_ass, NOTES + [("S4", "zone_aggregation", "all zones", "one copper-plate zone",
                                          zone_basis + "; identical thermal and storage candidates merged per tech, VRE candidates per source zone")]),
          OUT_1Z / "assumptions.csv")
    write(peaks, OUT_1Z / "peak_by_year.csv")          # system-level numbers: the same on one zone
    man1 = {**out_man, "case_id": OUT_1Z.name, "tables": t1,
            "description": f"rts_gmlc_x_my_shift on one copper-plate zone (gate-8.md C8-2 X0^my size fallback, owner q9); G8-7. "
                           "All trajectories assumed. F7-0-2: no age retirement."}
    (OUT_1Z / "case.yaml").write_text(yaml.safe_dump(man1, sort_keys=False, width=110))
    (OUT_1Z / "README.md").write_text(
        f"# cases/{OUT_1Z.name}\n\n`rts_gmlc_x_my_shift` on one copper-plate zone `rts` (gate-8.md section 5 C8-2: the judged "
        "full-chronology reference if the three-zone X0^my run times out, owner q9). Written by "
        "`scripts/make_rts_gmlc_x_my_shift.py` with the merge rules of `scripts/g7/make_lcstor_1z.py` (DECISIONS 115(2)): no links, "
        "hourly load summed, identical thermal and storage candidates merged per tech, VRE candidates kept per source zone; "
        "merged values `derived`.\n" + readme_tail)
    print(peaks.to_string(index=False))
    print("existing VRE MW by year:", own["existing_by_year"].merge(res[["resource_id", "tech"]]).query("tech in @VRE_TECHS")
          .groupby("year")["k0_mw"].sum().round(1).to_dict())


if __name__ == "__main__":
    main()
