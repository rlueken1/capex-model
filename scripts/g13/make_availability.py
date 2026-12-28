#!/usr/bin/env python3
"""Gate 13, G13-4 (criterion C13-3) — part 2: availability and the case manifest of `pjm_dom_2023`.

Inputs: the EIA-923 2023 schedules 2-5 workbook (monthly net generation by plant and prime mover), and two extracts printed by
Actions runs and saved under cases/raw/pjm_dom_2023/: nrc_status_2023.txt (NRC daily % power of North Anna 1, 2 and Surry 1, 2)
and solar_zone_2023.csv (zone-total hourly solar from the LBNL plant-level estimates; scripts/g13/actions_solar.py).
Writes cases/pjm_dom_2023/availability.csv.gz, availability_meta.csv, deflator.csv, case.yaml and reports/gate13-data/availability.json.

Availability rows (omitted rows = 1):
  solar   each plant: zone hourly shape of the month x the plant's EIA-923 monthly energy / capacity in service
  wind, hydro   each plant: EIA-923 monthly energy / (capacity in service x hours), flat within the month
  nuclear each unit: NRC daily % power
  an hour in which a unit could give less than 0.025 MW is set to 0 (conditioning; G13-6)
  any generating unit that entered or left service during 2023 (not storage): 0 before the in-service month and after the retirement month
Usage: python scripts/g13/make_availability.py <EIA-923 schedules workbook>
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "cases/raw/pjm_dom_2023"
OUT = ROOT / "cases/pjm_dom_2023"
RETRIEVED = "2026-12-27"
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
PM = {"solar": ["PV"], "wind": ["WT", "WS"], "hydro": ["HY"]}
FLOOR_MW = 0.025      # MW; see the note where the table is written
NUCLEAR = {"North Anna 1": "p6168_1", "North Anna 2": "p6168_2", "Surry 1": "p3806_1", "Surry 2": "p3806_2"}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(x923: Path) -> None:
    res = pd.read_csv(OUT / "resources.csv", dtype={"x_eia_gen_id": str})
    days = pd.date_range("2023-01-01", "2023-12-31", freq="D")
    idx = np.arange(8760)
    month_h = days.month.to_numpy()[idx // 24]                 # month (1..12) of each hour
    hours_m = np.bincount(month_h, minlength=13)[1:]
    ym = days.year.to_numpy()[idx // 24] * 100 + month_h       # 202301..202312

    def in_service(r) -> np.ndarray:
        on = np.ones(8760, bool)
        if isinstance(r.x_in_service, str) and r.x_in_service >= "2023-01":
            on &= ym >= int(r.x_in_service.replace("-", ""))
        if isinstance(r.x_retired, str) and r.x_retired:
            on &= ym <= int(r.x_retired.replace("-", ""))
        return on

    p1 = pd.read_excel(x923, sheet_name="Page 1 Generation and Fuel Data", header=5)
    p1.columns = [str(c).replace("\n", " ").strip() for c in p1.columns]
    cols = ["Netgen " + m for m in MONTHS]
    for c in cols:
        p1[c] = pd.to_numeric(p1[c], errors="coerce")

    sol = pd.read_csv(RAW / "solar_zone_2023.csv")
    shape = sol.zone_mw.to_numpy(dtype=float)
    assert len(shape) == 8760
    shape_m = np.array([shape[month_h == m].sum() for m in range(1, 13)])

    series, meta, rep = {}, [], {}
    for tech in ("solar", "wind", "hydro"):
        rr = res[res.tech == tech]
        e = p1[p1["Plant Id"].isin(rr.x_eia_plant_id) & p1["Reported Prime Mover"].isin(PM[tech])].groupby("Plant Id")[cols].sum().clip(lower=0)
        on = {r.resource_id: in_service(r) for r in rr.itertuples()}
        # capacity in service by plant and month (MW-hours of availability per month)
        cap_h = {}
        for pid, g in rr.groupby("x_eia_plant_id"):
            cap_h[pid] = np.array([sum(r.k0_mw * on[r.resource_id][month_h == m].sum() for r in g.itertuples()) for m in range(1, 13)])
        known = [p for p in cap_h if p in e.index]
        zone_cf = np.array([sum(e.loc[p, cols[m]] for p in known) / max(sum(cap_h[p][m] for p in known), 1e-9) for m in range(12)])
        clipped_mwh, case_mwh = 0.0, np.zeros(12)
        for pid, g in rr.groupby("x_eia_plant_id"):
            lvl3 = pid not in e.index
            with np.errstate(divide="ignore", invalid="ignore"):
                cf = zone_cf.copy() if lvl3 else np.where(cap_h[pid] > 0, e.loc[pid, cols].to_numpy(dtype=float) / cap_h[pid], 0.0)
            if tech == "solar":
                a = shape / shape_m[month_h - 1] * (cf * hours_m)[month_h - 1]     # month energy kept, hourly shape of the zone
            else:
                a = cf[month_h - 1]
            clipped_mwh += float((np.clip(a, 1, None) - 1).sum() * g.k0_mw.sum())
            a = np.clip(a, 0.0, 1.0)
            for r in g.itertuples():
                s = np.where(on[r.resource_id], a, 0.0)
                series[r.resource_id] = s
                case_mwh += np.array([(s[month_h == m] * r.k0_mw).sum() for m in range(1, 13)])
                if lvl3:
                    basis = (f"no 2023 generation for plant {pid} in EIA-923: zone-average monthly capacity factor of {tech} "
                             "(fit vre_cf_zone_2023, MW-weighted over the in-zone plants that report)")
                    meta.append((r.resource_id, 2023, 2023, "eia923", "2023", "estimated", "low", basis, 3))
                elif tech == "solar":
                    basis = ("hourly shape: zone total of the LBNL plant-level hourly estimates (gen_clean, in-zone plants, Actions run in "
                             "reports/gate13-data/hourly.md), scaled so each month's energy equals the plant's EIA-923 2023 net generation; "
                             "0 before the in-service month")
                    meta.append((r.resource_id, 2023, 2023, "lbnl_solar", "2012-2023", "estimated", "medium", basis, 2))
                else:
                    basis = (f"EIA-923 2023 monthly net generation of plant {pid} ({'/'.join(PM[tech])}) / (capacity in service x hours of the month), "
                             "flat within the month")
                    meta.append((r.resource_id, 2023, 2023, "eia923", "2023", "derived", "medium", basis, 2))
        e923 = e.loc[known, cols].sum().to_numpy(dtype=float)
        with np.errstate(divide="ignore", invalid="ignore"):
            dev = np.where(e923 > 0, case_mwh_known(series, rr, known, month_h) / e923 - 1, 0.0)
        rep[tech] = {"plants": int(rr.x_eia_plant_id.nunique()), "plants_in_eia923": len(known), "resources": int(len(rr)),
                     "level3_mw": round(float(rr[~rr.x_eia_plant_id.isin(known)].k0_mw.sum()), 1),
                     "eia923_gwh_by_month": [round(v / 1e3, 1) for v in e923], "case_gwh_by_month_all_plants": [round(v / 1e3, 1) for v in case_mwh],
                     "max_abs_month_dev_mapped_plants": round(float(np.abs(dev).max()), 5), "clipped_mwh": round(clipped_mwh, 1)}

    # nuclear: NRC daily % power
    nrc = pd.read_csv(RAW / "nrc_status_2023.txt", sep="|", header=None, names=["date", "unit", "power"])
    nrc["date"] = pd.to_datetime(nrc.date.str.split(" ").str[0], format="%m/%d/%Y")
    rep["nuclear"] = {}
    for unit, rid in NUCLEAR.items():
        assert rid in set(res.resource_id), rid
        s = nrc[nrc.unit == unit].set_index("date").power.reindex(days)
        missing = int(s.isna().sum())
        s = s.ffill().bfill().to_numpy(dtype=float) / 100.0
        series[rid] = np.clip(s, 0, 1)[idx // 24]
        meta.append((rid, 2023, "", "nrc_status", "2023", "observed", "medium",
                     f"NRC daily power reactor status 2023, {unit}: % of power of the one daily reading, applied to the 24 hours of the day", ""))
        rep["nuclear"][unit] = {"days": 365 - missing, "missing_days": missing, "mean_availability": round(float(s.mean()), 4), "days_at_zero": int((s == 0).sum())}

    # thermal units that entered or left during 2023 (the loader takes no availability for storage: a battery that entered
    # during 2023 counts as in service all year)
    n_dates = 0
    for r in res[res.type == "TH"].itertuples():
        on = in_service(r)
        if not on.all():
            series[r.resource_id] = series.get(r.resource_id, np.ones(8760)) * on
            n_dates += 1
            if r.resource_id not in {m[0] for m in meta}:
                meta.append((r.resource_id, 2023, "", "eia860", "2023", "derived", "high",
                             f"in service {r.x_in_service}, retired {r.x_retired}: availability 0 outside those months (EIA-860 2023)", 1))
    rep["units_with_in_year_dates"] = n_dates

    pid = np.array([f"p{min(k // 72, 121) + 1:03d}" for k in idx])
    t = np.where(idx < 121 * 72, idx % 72, idx - 121 * 72) + 1
    # G13-6 (C13-2, health pass): an hour in which a unit could give less than FLOOR_MW is set to 0. Dawn and dusk hours of small
    # solar plants put right-hand sides of 0.001 MW next to the 22,050 MW peak (conditioning.rhs_ratio 2.2e7, warn above 1e6).
    k0 = res.set_index("resource_id").k0_mw
    floored_mwh = 0.0
    for k, v in series.items():
        low = (v > 0) & (v * k0[k] < FLOOR_MW)
        floored_mwh += float((v[low] * k0[k]).sum())
        v[low] = 0.0
    rep["floor_mw"], rep["floored_mwh"] = FLOOR_MW, round(floored_mwh, 1)
    frames = [pd.DataFrame({"resource_id": k, "period_id": pid, "t": t, "availability_frac": np.round(v, 5)}) for k, v in series.items()]
    av = pd.concat(frames, ignore_index=True)
    av.to_csv(OUT / "availability.csv.gz", index=False, compression={"method": "gzip", "mtime": 0})
    pd.DataFrame(meta, columns=["resource_id", "profile_year", "weather_year", "source_id", "vintage", "method", "confidence", "basis", "est_level"]
                 ).assign(retrieved=RETRIEVED).to_csv(OUT / "availability_meta.csv", index=False)

    # deflator for this case: costs are 2023 $, the model's base is 2024 $ (DECISIONS 24)
    pd.DataFrame([dict(year=2023, gdp_deflator_index=97.64, is_projection=False), dict(year=2024, gdp_deflator_index=100.0, is_projection=False)]).assign(
        source_id="bea_gdpdef", vintage="recalled 2026-12", retrieved=RETRIEVED, method="estimated",
        basis="BEA GDP implicit price deflator, 2024 = 100: 2023 = 97.64 (annual index 122.27 / 125.23, recalled; verify against NIPA table 1.1.9)",
        confidence="low", est_level=4).to_csv(OUT / "deflator.csv", index=False)

    files = {"periods": "periods.csv", "zones": "zones.csv", "load": "load.csv", "load_meta": "load_meta.csv", "resources": "resources.csv",
             "finance": "finance.csv", "availability": "availability.csv.gz", "availability_meta": "availability_meta.csv",
             "fuel_map": "fuel_map.csv", "fuel_prices": "fuel_prices.csv", "fuel_prices_meta": "fuel_prices_meta.csv",
             "sources": "sources.csv", "deflator": "deflator.csv"}
    manifest = dict(case_id="pjm_dom_2023",
                    description="PJM Dominion zone, 2023, fixed fleet, one zone, no imports: 121 three-day blocks + a 2-day remainder (Gate 13 data slice)",
                    schema_version="S-0.1", formulation_version="F-0.10", base_dollar_year=2024, model_year=2023, dt_h=1.0,
                    voll_usd_mwh=10000, voll_dollar_year=2024, finance_default="dom_unused", seed=0, solver={"name": "highs"}, switches={},
                    audit_profile="standard", tables={n: {"file": f, "sha256": sha(OUT / f)} for n, f in files.items()})
    (OUT / "case.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False))
    (ROOT / "reports/gate13-data/availability.json").write_text(json.dumps(rep, indent=1) + "\n")
    print(json.dumps(rep, indent=1))
    print("availability rows", len(av), "resources", len(series))


def case_mwh_known(series, rr, known, month_h) -> np.ndarray:
    out = np.zeros(12)
    for r in rr[rr.x_eia_plant_id.isin(known)].itertuples():
        out += np.array([(series[r.resource_id][month_h == m] * r.k0_mw).sum() for m in range(1, 13)])
    return out


if __name__ == "__main__":
    main(Path(sys.argv[1]))
