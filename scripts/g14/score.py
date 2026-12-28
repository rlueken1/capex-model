#!/usr/bin/env python3
"""Gate 14, G14-2 (builder): score one full-year run of `pjm_dom_2023` (or a sensitivity copy) against actual 2023 prices and EIA-923.

Rows of docs/benchmarks.md section 8.1 (gate-14.md C14-2, C14-3) through `capex.scoreboard`, written to <out>/<label>.csv.
Route B actuals: the three EIA wholesale-market files, read from a folder, never copied; this script prints aggregates only and writes
no hourly or daily actual value. Route A (PJM Data Miner) is not built: carried until the key exists (PLAN.md).

Usage: python scripts/g14/score.py --run <run dir> --case cases/pjm_dom_2023 --actual <folder with the EIA files> --eia923 <folder>
                                   --label baseline --out reports/scoreboard/g14 [--exclude-solar <sens_d_dist_solar.csv>] [--mask-out <csv>]
"""
from __future__ import annotations

import argparse
import calendar
import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "g13"))
import judge as J  # noqa: E402  (EIA-923 reader)

from capex.scoreboard import actual as A  # noqa: E402
from capex.scoreboard.rows import COLUMNS, Rows, gate_meta, run_meta  # noqa: E402
from capex.scoreboard.sample import read_sample  # noqa: E402

LOCATION = "dom"
FILES = {"zones": ("pjm_lmp_da_hr_zones_2023.csv", "bc0a2ad2f6602b0fabb5b895ce4d69531442b4bb510506bf3df2aa83a00b6833"),
         "hubs": ("pjm_lmp_da_hr_hubs_2023.csv", "2a79138281c8cb904e7b1155b3522d85d2f85a1904e950824c8b109889620790"),
         "load": ("pjm_load_act_hr_2023.csv", "8a043e9d4e0ca32d567c8fa22ab39f4f49ea704f90c152b6d7b79752ccc2917e")}
CLOCK_DAYS = ("2023-03-12", "2023-11-05")
FILLED_EXTRA = (("2023-11-04", 1),)                 # with the two clock-change days: the 49 filled load hours (load_meta.csv)
UNSCORED_DAYS = ("2023-12-30", "2023-12-31")
REF_JAN_SEP, REF_TOL = 37.41, 0.03                  # gate-14.md C14-1 route B
MODEL_FUEL = {"coal": "coal", "gas": "gas", "nuclear": "nuclear"}
MODEL_CLASS = {"combined_cycle": "gas_cc", "ct_gas": "gas_ct_steam", "steam_gas": "gas_ct_steam", "coal": "coal", "nuclear": "nuclear",
               "hydro": "hydro", "wind": "wind", "solar": "solar"}
EIA_FUEL = {"NG": "gas", "NUC": "nuclear", "WAT": "hydro", "WND": "wind", "SUN": "solar"}
NINE = (1, 2, 3, 4, 5, 6, 10, 11, 12)               # gate-10.md section 2: the counted months of Gate 14


def read_route_b(folder: Path) -> tuple[pd.DataFrame, dict]:
    """Hourly actuals keyed by local (day, he); the two clock-change days are left out whole. Second value: whether the pinned hashes
    all match (`pinned`) and the hours with a value in each file as downloaded."""
    out, info = None, {"pinned": True}
    cols = {"zones": {"Dominion Energy LMP": "actual", "Dominion Energy (Energy)": "energy", "Dominion Energy (Congestion)": "congestion",
                      "Dominion Energy (Loss)": "loss"},
            "hubs": {"Western Hub LMP": "hub"}, "load": {"Dominion Energy Actual Load (MW)": "load_actual"}}
    for key, (name, sha) in FILES.items():
        path = folder / name
        info["pinned"] &= hashlib.sha256(path.read_bytes()).hexdigest() == sha
        d = pd.read_csv(path, skiprows=3)
        info[key] = int((pd.to_numeric(d[next(iter(cols[key]))], errors="coerce").fillna(0) != 0).sum())
        d = d[~d["Local Date"].isin(CLOCK_DAYS)]
        t = pd.DataFrame({"day": pd.to_datetime(d["Local Date"]), "he": d["Hour Number"].astype(int)})
        for src, dst in cols[key].items():
            t[dst] = pd.to_numeric(d[src], errors="coerce").to_numpy()
        if t.duplicated(["day", "he"]).any():
            raise SystemExit(f"{name}: duplicate local hours")
        out = t if out is None else out.merge(t, on=["day", "he"], how="outer")
    out.loc[out["load_actual"] == 0, "load_actual"] = np.nan          # zeros are missing values (gate-14.md section 3)
    return out, info


def hourly(run: Path, case: Path, actual: pd.DataFrame) -> pd.DataFrame:
    """Model hours joined with the actuals on local hour, actual prices in real base-year dollars, and the scored-hours mask."""
    sample = read_sample(run)
    f = A.model_hours(sample, LOCATION)
    zh = pd.read_csv(run / "zone_hourly.csv")
    f["load_case"] = _case_load(zh, sample)
    f = f.merge(actual, on=["day", "he"], how="left")
    defl = pd.read_csv(case / "deflator.csv").set_index("year")["gdp_deflator_index"]
    factor = float(defl.loc[2024] / defl.loc[2023])
    for c in ("actual", "energy", "congestion", "loss", "hub"):
        f[c + "_nominal"] = f[c]
        f[c] = f[c] * factor
    day = f["day"].dt.strftime("%Y-%m-%d")
    f["filled"] = day.isin(CLOCK_DAYS)
    for d, he in FILLED_EXTRA:
        f["filled"] |= (day == d) & (f["he"] == he)
    f["scored"] = f["actual"].notna() & ~f["filled"] & ~day.isin(UNSCORED_DAYS)
    return f


def _case_load(zh: pd.DataFrame, sample) -> np.ndarray:
    order = {p: i for i, p in enumerate(sample.periods["period_id"])}
    z = zh[zh["zone"] == LOCATION].assign(o=lambda d: d["period"].map(order)).sort_values(["o", "t"])
    return z["demand_mw"].to_numpy(float)


def c14_1(f: pd.DataFrame, info: dict) -> list[str]:
    """Aggregates the judge of C14-1 needs (route B); printed, never the hourly values."""
    has = f["actual_nominal"].notna()
    comp = (f["energy_nominal"] + f["congestion_nominal"] + f["loss_nominal"] - f["actual_nominal"]).abs().max()
    js = f[has & (f["day"].dt.month <= 9)]
    lw = float((js["actual_nominal"] * js["load_case"]).sum() / js["load_case"].sum())
    both = f[f["load_actual"].notna() & ~f["filled"]]
    lines = [f"route B files match the pinned hashes: {info['pinned']}",
             f"hours in the files with a Dominion price {info['zones']}, a Western Hub price {info['hubs']} (need >= 7,500), a Dominion load {info['load']}",
             f"largest |energy + congestion + loss - LMP| {comp:.4f} $/MWh",
             f"Dominion January-September mean over the hours present, nominal: load-weighted (case load) {lw:.2f} against {REF_JAN_SEP} "
             f"({lw / REF_JAN_SEP - 1:+.1%}, band +-{REF_TOL:.0%}); simple {js['actual_nominal'].mean():.2f} against 35.12",
             f"Western Hub mean over the hours present, nominal {f['hub_nominal'].mean():.2f}",
             f"load over {len(both)} common hours: case energy / second source {both['load_case'].sum() / both['load_actual'].sum():.4f} (band +-2 %), "
             f"peak {both['load_case'].max() / both['load_actual'].max():.4f} (band +-3 %)",
             f"scored hours {int(f['scored'].sum())} of {len(f)}; filled load hours {int(f['filled'].sum())}"]
    return lines


def link_flows(run: Path, case: Path) -> pd.DataFrame | None:
    """Per model hour: net flow into LOCATION (`import_mw`), its limit hit in either direction, `weight_hours`, calendar `month`. None for a one-zone case."""
    if not (case / "links.csv").exists():
        return None
    links = pd.read_csv(case / "links.csv").set_index("link_id")
    sign = (links["zone_to"] == LOCATION).astype(float) - (links["zone_from"] == LOCATION).astype(float)
    w = pd.read_csv(run / "zone_hourly.csv", usecols=["zone", "period", "t", "weight_hours"])
    fl = pd.read_csv(run / "flows.csv", usecols=["link", "period", "t", "flow_mw"]).merge(w[w["zone"] == LOCATION], on=["period", "t"])
    fl["import_mw"] = fl["flow_mw"] * fl["link"].map(sign)
    cap_in = fl["link"].map(links["ntc_fwd_mw"].where(sign > 0, links["ntc_rev_mw"]))
    cap_out = fl["link"].map(links["ntc_rev_mw"].where(sign > 0, links["ntc_fwd_mw"]))
    fl["at_import_limit"], fl["at_export_limit"] = fl["import_mw"] >= cap_in - 1e-3, fl["import_mw"] <= -cap_out + 1e-3
    fl["month"] = model_month(fl, case)
    return fl


def model_month(hours: pd.DataFrame, case: Path) -> pd.Series:
    """Calendar month of each model hour (`period`, `t`): the block's start date plus whole days (30-31 December ride on the block that carries them)."""
    start = hours["period"].map(pd.to_datetime(pd.read_csv(case / "periods.csv").set_index("period_id")["source_start_date"]))
    return (start + pd.to_timedelta((hours["t"] - 1) // 24, unit="D")).dt.month


def model_generation(run: Path, res: pd.DataFrame, case: Path, months: tuple | None = None) -> tuple[pd.DataFrame, dict]:
    """Weighted MWh per case resource of zone LOCATION (pool output split by member share) and the zone's energy balance terms (MWh).
    `res` must hold every resource of the run's case with its zone (Gate 10 zone filter: a boundary zone's resources are left out).
    `months`: only model hours of these calendar months."""
    w = pd.read_csv(run / "zone_hourly.csv", usecols=["zone", "period", "t", "demand_mw", "unserved_mw", "weight_hours"])
    w = w[w["zone"] == LOCATION].drop(columns="zone")
    if months is not None:
        w = w[model_month(w, case).isin(months)]
    d = pd.read_csv(run / "dispatch.csv", usecols=["resource", "period", "t", "g_mw", "charge_mw", "discharge_mw"]).merge(w[["period", "t", "weight_hours"]], on=["period", "t"])
    d[["g_mw", "charge_mw", "discharge_mw"]] = d[["g_mw", "charge_mw", "discharge_mw"]].fillna(0.0).mul(d["weight_hours"], axis=0)
    pool = d.groupby("resource")[["g_mw", "charge_mw", "discharge_mw"]].sum()
    members = pd.read_csv(run / "pool_members.csv")[["pool_id", "resource_id", "share"]]
    single = pd.DataFrame({"pool_id": pool.index.difference(members["pool_id"]), "share": 1.0}).assign(resource_id=lambda x: x["pool_id"])
    m = pd.concat([members, single]).merge(pool["g_mw"].rename("mwh"), left_on="pool_id", right_index=True)
    m["mwh"] *= m["share"]
    gen = m.merge(res, on="resource_id", how="left")
    if gen["tech"].isna().any():
        raise SystemExit("run resource not in the case")
    gen = gen[gen["zone"] == LOCATION]
    pool = pool[pool.index.isin(gen["pool_id"])]
    balance = {"generation": float(pool["g_mw"].sum()), "storage_loss": float(pool["charge_mw"].sum() - pool["discharge_mw"].sum()),
               "load": float((w["demand_mw"] * w["weight_hours"]).sum()), "unserved": float((w["unserved_mw"] * w["weight_hours"]).sum()),
               "net_import": 0.0}
    flows = link_flows(run, case)
    if flows is not None:
        flows = flows.merge(w[["period", "t"]], on=["period", "t"])
        balance["net_import"] = float((flows["import_mw"] * flows["weight_hours"]).sum())
    return gen, balance


def potential_mwh(res: pd.DataFrame, months: tuple | None = None) -> pd.Series:
    """k0_mw x hours of 2023 in the months from in-service to retirement (both inclusive); `months`: only these calendar months."""
    month = pd.period_range("2023-01", "2023-12", freq="M")
    hours = np.array([p.days_in_month * 24 if months is None or p.month in months else 0 for p in month], float)
    first = pd.PeriodIndex(res["x_in_service"].fillna("1900-01"), freq="M")
    last = pd.PeriodIndex(res["x_retired"].fillna("2100-01"), freq="M")
    on = (first.to_numpy()[:, None] <= month.to_numpy()[None, :]) & (last.to_numpy()[:, None] >= month.to_numpy()[None, :])
    return pd.Series(res["k0_mw"].to_numpy(float) * (on * hours).sum(axis=1), index=res.index)


def generation_tables(run: Path, case: Path, raw: Path, eia923: Path, exclude_solar: set, months: tuple | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict, list]:
    """`months`: model hours, EIA-923 monthly net generation and potential of these calendar months only (gate-10.md C10-3)."""
    res = pd.read_csv(case / "resources.csv")
    gen, balance = model_generation(run, res, case, months)
    res = res[res["zone"] == LOCATION]
    zm = pd.read_csv(raw / "zone_map.csv")
    p1 = J.load_eia923(eia923)["page1"]
    p1 = p1[J.num(p1["Plant Id"]).isin(set(zm[zm.decision == "in"].plant_id))].copy()
    p1["plant"], p1["mwh"] = J.num(p1["Plant Id"]).astype(int), J.num(p1["Net Generation (Megawatthours)"]).fillna(0.0)
    code, pm = p1["Reported Fuel Type Code"].astype(str).str.strip(), p1["Reported Prime Mover"].astype(str).str.strip()
    ref_total = float(p1["mwh"].sum())
    p1 = p1[pm != "PS"]
    code, pm = code[p1.index], pm[p1.index]
    p1["fuel"] = np.where(code.isin(J.COAL), "coal", code.map(EIA_FUEL).fillna("other"))
    p1["cls"] = np.select([(code == "NG") & pm.isin(J.CC_PM), (code == "NG") & pm.isin(["GT", "ST"]), code.isin(J.COAL)],
                          ["gas_cc", "gas_ct_steam", "coal"], default=p1["fuel"].where(p1["fuel"].isin(["nuclear", "hydro", "wind", "solar"])))
    sun = p1[p1["fuel"] == "solar"].groupby("plant")["mwh"].sum()                                      # full year: the same plants in every month set
    if months is not None:
        p1["mwh"] = sum(J.num(p1[f"Netgen {calendar.month_name[m]}"]).fillna(0.0) for m in months)
    case_solar = set(res.loc[res.tech == "solar", "x_eia_plant_id"].astype(int))
    no_923 = sorted(p for p in case_solar if sun.get(p, 0.0) == 0.0)
    drop = set(no_923) | exclude_solar
    p1 = p1[~((p1["fuel"] == "solar") & p1["plant"].isin(drop))]
    keep = lambda t: t[~((t["tech"] == "solar") & t["x_eia_plant_id"].astype(int).isin(drop))]             # noqa: E731
    gen, units = keep(gen[gen["type"].isin(["TH", "VRE"])]), keep(res[res["type"].isin(["TH", "VRE"])])
    m_fuel = np.where(gen["type"] == "VRE", gen["tech"], gen["fuel"].map(MODEL_FUEL).fillna("other"))
    fuel = pd.DataFrame({"model": gen.groupby(m_fuel)["mwh"].sum(), "actual": p1.groupby("fuel")["mwh"].sum()}) / 1e6
    gas_or_not = lambda t: t["tech"].map(MODEL_CLASS).where(~t["tech"].isin(["combined_cycle", "ct_gas", "steam_gas"]) | (t["fuel"] == "gas"))  # noqa: E731
    cf = pd.DataFrame({"model": gen.groupby(gas_or_not(gen))["mwh"].sum(), "actual": p1.groupby("cls")["mwh"].sum(),
                       "potential": potential_mwh(units, months).groupby(gas_or_not(units)).sum()}) / 1e6
    balance["reference_total"] = ref_total
    return fuel, cf, balance, no_923


def price_setters(run: Path) -> pd.DataFrame:
    s = pd.read_csv(run / "price_setter_summary.csv")
    return s[s["zone"] == LOCATION].groupby(["tech", "class"])["share_weighted_hours"].sum().round(4).reset_index()


def g10_rows(rows: Rows, f: pd.DataFrame, run: Path, case: Path, cf9: pd.DataFrame, route: str) -> None:
    """Extra rows of gate-10.md: nine-month M6.2 by class (C10-3), zone minus hub by month (C10-4, reported), model net import and hours at the link limit."""
    for name, r in cf9.reindex(A.CLASSES).iterrows():
        note = "EIA-923 2023; nine counted months (January-June, October-December), gate-10.md C10-3"
        rows.add(LOCATION, "M6.2.nine.model", r["model"] / r["potential"], "share", block=name, notes=f"{note}; capacity factor")
        rows.add(LOCATION, "M6.2.nine.actual", r["actual"] / r["potential"], "share", block=name, notes=f"{note}; capacity factor on the case capacity")
        rows.add(LOCATION, "M6.2.nine", 100.0 * (r["model"] - r["actual"]) / r["potential"], "pp", block=name, notes=f"{note}; capacity factor error")
    s = A.with_calendar(f)
    s = s[s["scored"] & s["counted"] & s["hub"].notna()]
    for month, g in s.groupby("month"):
        for side in ("model", "actual"):
            rows.add(LOCATION, f"M1.6.{side}", (g[side] - g["hub"]).mean(), "usd_mwh", period=f"2023-{month:02d}", n_obs=len(g),
                     notes=f"{route}; mean zone price minus Western Hub over scored hours, reported")
    rows.add(LOCATION, "M1.6.model", (s["model"] - s["hub"]).mean(), "usd_mwh", n_obs=len(s), notes=f"{route}; mean zone price minus Western Hub, scored hours of counted months, reported")
    flows = link_flows(run, case)
    if flows is not None:
        twh = (flows["import_mw"] * flows["weight_hours"]).groupby(flows["month"]).sum() / 1e6
        for month, v in twh.items():
            rows.add(LOCATION, "G10.net_import", v, "twh", period=f"2023-{month:02d}", notes="model net import of the zone, block weights, reported")
        rows.add(LOCATION, "G10.net_import", twh.sum(), "twh", notes="model net import of the zone, full year, block weights, reported")
        for side in ("import", "export"):
            rows.add(LOCATION, "G10.hours_at_limit", (flows[f"at_{side}_limit"] * flows["weight_hours"]).sum(), "hours", block=side,
                     notes="weighted hours of the year with the link at its limit, reported")


def main() -> None:
    ap = argparse.ArgumentParser()
    for a in ("--run", "--case", "--actual", "--eia923", "--label", "--out"):
        ap.add_argument(a, required=True)
    ap.add_argument("--raw", default=str(ROOT / "cases/raw/pjm_dom_2023"))
    ap.add_argument("--exclude-solar", default=None)
    ap.add_argument("--mask-out", default=None)
    ap.add_argument("--self-test", action="store_true", help="score the actual series against itself (every error row must be 0, r = 1)")
    ap.add_argument("--g10", action="store_true", help="add the Gate 10 rows (nine-month M6.2, zone minus hub by month, net import, hours at the link limit)")
    ap.add_argument("--hub-predictor", action="store_true", help="score the actual Western Hub price as the zone price (gate-10.md section 2); price rows only")
    a = ap.parse_args()
    run, case, out = Path(a.run), Path(a.case), Path(a.out)
    actual, info = read_route_b(Path(a.actual))
    pinned = info["pinned"]
    f = hourly(run, case, actual)
    print(f"G14 SCORE {a.label}: run {run}")
    for line in c14_1(f, info):
        print("  C14-1 |", line)
    if a.self_test:
        f["model"] = f["actual"].where(f["actual"].notna(), f["model"])
    if a.hub_predictor:
        f["model"] = f["hub"]
        f["scored"] &= f["hub"].notna()
    route = "route B" + ("" if pinned else " (file hashes differ from the pins)")
    meta = run_meta(run) | gate_meta("14", None) | {"ref_source_id": "eia_wm_da_zones", "ref_vintage": FILES["zones"][1][:12], "split": "dev"}
    rows = Rows(meta, 2023)
    A.price_rows(rows, LOCATION, f, route, 2023)
    exclude = set(pd.read_csv(a.exclude_solar)["plant_id"].astype(int)) if a.exclude_solar else set()
    fuel, cf, bal, no_923 = generation_tables(run, case, Path(a.raw), Path(a.eia923), exclude)
    A.generation_rows(rows, LOCATION, fuel, cf, bal["load"] / 1e6, bal["reference_total"] / 1e6, "EIA-923 2023")
    low = f["scored"] & (f["model"] <= 0.01)
    rows.add(LOCATION, "M1.4.hours_le_0.01", int(low.sum()), "hours", n_obs=int(f["scored"].sum()), notes=f"{route}; scored hours with a model price <= 0.01 $/MWh, reported")
    if a.g10:
        g10_rows(rows, f, run, case, generation_tables(run, case, Path(a.raw), Path(a.eia923), exclude, NINE)[1], route)
    table = pd.DataFrame(rows.rows, columns=COLUMNS)
    if a.hub_predictor:
        table = table[table["metric_id"].str.match(r"M1\.|M3\.|M8\.")]
    table.loc[table["metric_id"].str.startswith("M6"), "lmp_components"] = None
    out.mkdir(parents=True, exist_ok=True)
    table.to_csv(out / f"{a.label}{'_self' if a.self_test else ''}.csv", index=False, lineterminator="\n")
    residual = bal["generation"] - bal["storage_loss"] + bal["unserved"] + bal["net_import"] - bal["load"]
    print(f"  C14-3 | energy balance: generation {bal['generation'] / 1e6:.3f} - storage losses {bal['storage_loss'] / 1e6:.3f} + unserved {bal['unserved'] / 1e6:.4f} "
          f"+ net import {bal['net_import'] / 1e6:.3f} - load {bal['load'] / 1e6:.3f} TWh = {residual:.1f} MWh ({residual / bal['load']:+.5%} of load)")
    print(f"  C14-3 | solar plants of the case without EIA-923 solar generation, left out of both sides: {len(no_923)}: {no_923}")
    if exclude:
        print(f"  C14-3 | distribution solar plants left out of both sides: {len(exclude)}")
    print("  price-setter shares (no reference):", "; ".join(f"{r.tech} {r._2} {r.share_weighted_hours:.3f}" for r in price_setters(run).itertuples()))
    show = table[(table["period"] == "annual") & ~table["metric_id"].str.contains(r"\.q\d|share_")][["metric_id", "block", "value", "unit", "n_obs"]]
    print(show.to_string(index=False))
    if a.mask_out:
        f.assign(has_price=f["actual"].notna())[["day", "he", "has_price", "filled", "scored"]].to_csv(a.mask_out, index=False, lineterminator="\n")
    print(f"rows {len(table)} -> {out / (a.label + '.csv')}")


if __name__ == "__main__":
    main()
