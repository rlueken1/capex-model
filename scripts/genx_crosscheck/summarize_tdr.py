#!/usr/bin/env python3
"""G6-7c: native-TDR comparison (docs/gates/gate-6.md section 4, "reported, not judged"; no tolerance is applied here).

Usage:  python scripts/genx_crosscheck/summarize_tdr.py GENX_CASE_DIR REPORT_DIR [--case genx_3zone] [--run-id ID] [--sha SHA]

GENX_CASE_DIR is a case written by make_genx_case.py --tdr native and solved by run_genx.jl: GenX clustered the example's 8,760 h
into its own rep periods (TDR_results/, results/). This script
  1. solves OUR side of cases/<case> with ts.mode = clustered and N = round(GenX hours / 72) periods (same total hours, to a period);
  2. checks both built fleets on the full year: a fixed-fleet dispatch over all 8,760 h (the check DECISIONS 3 allows; no
     full-year expansion), and the same for our sample with ts.shoulder on (reported only). Full-year cost = fleet's annual fixed cost + dispatch cost + unserved energy at VOLL;
  3. writes REPORT_DIR/summary.md, comparison.csv (metric, location, ours, genx, diff = ours - GenX) and small copies of the results.
Annual load of a sample = sum(weight x demand); mean prices are time- and load-weighted with each model's own weights.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(REPO / "scripts")]
from compare import read_genx_annual, read_genx_costs, read_genx_hourly  # noqa: E402
from gate5_fullyear import stage_variant  # noqa: E402

ZONES = {"1": "ma", "2": "ct", "3": "me"}
SHOULDER_K = 4                                        # DECISIONS 98 (owner): ts.shoulder frozen at k = 4
OURS_KEEP = ("objective.csv", "capacity.csv", "periods.csv", "health.csv", "ts_fit.csv", "run.json", "periods_meta.json")
GENX_KEEP = ("status.csv", "costs.csv", "capacity.csv", "nse.csv", "prices.csv", "power.csv", "charge.csv", "time_weights.csv")


def solve(case: str, label: str, switches: dict, tmp: Path, fleet: pd.DataFrame | None = None) -> Path:
    """Solve a variant of cases/<case> with `python -m capex run`; the case's ts.n_periods is dropped in full-year mode."""
    d = stage_variant(case, label, switches, tmp / "cases", fixed_fleet=fleet)
    man = yaml.safe_load((d / "case.yaml").read_text())
    if man["switches"]["ts.mode"] != "clustered":
        man["switches"].pop("ts.n_periods", None)
        (d / "case.yaml").write_text(yaml.safe_dump(man, sort_keys=False))
    out = tmp / label
    p = subprocess.run([sys.executable, "-m", "capex", "run", str(d), "--out", str(out)], cwd=REPO, capture_output=True, text=True)
    if not (out / "objective.csv").exists():
        raise SystemExit(f"{label} failed:\n{p.stdout[-2000:]}\n{p.stderr[-2000:]}")
    return out


def cost(run: Path, component: str) -> float:
    ob = pd.read_csv(run / "objective.csv")
    return float(ob.loc[ob["component"] == component, "value_usd_yr"].sum())


def wmean(x, w) -> float:
    return float(np.sum(np.asarray(x) * np.asarray(w)) / np.sum(np.asarray(w)))


def ours_metrics(run: Path, res: pd.DataFrame) -> dict:
    zh = pd.read_csv(run / "zone_hourly.csv")
    disp = pd.read_csv(run / "dispatch.csv")
    w = disp["period"].map(pd.read_csv(run / "periods.csv").set_index("period_id")["weight_blocks"])
    e = ((disp["g_mw"].fillna(0) + disp["discharge_mw"].fillna(0)) * w).groupby(disp["resource"]).sum()
    cap = pd.read_csv(run / "capacity.csv").set_index("resource_id")
    m = {("objective_musd", "system"): cost(run, "total") / 1e6,
         ("fixed_cost_musd", "system"): cost(run, "Z_inv") / 1e6,
         ("annual_load_twh", "system"): float((zh["demand_mw"] * zh["weight_hours"]).sum()) / 1e6,
         ("peak_load_mw", "system"): float(zh.groupby(["period", "t"])["demand_mw"].sum().max()),
         ("unserved_mwh", "system"): float((zh["unserved_mw"] * zh["weight_hours"]).sum())}
    for r in res["resource_id"]:
        m["build_mw", r] = float(cap["new_mw"].get(r, 0.0))
    for r in res["resource_id"]:
        m["energy_twh", r] = float(e.get(r, 0.0)) / 1e6
    for z, g in zh.groupby("zone", sort=False):
        m["price_time_wtd", z] = wmean(g["lmp_usd_mwh"], g["weight_hours"])
        m["price_load_wtd", z] = wmean(g["lmp_usd_mwh"], g["weight_hours"] * g["demand_mw"])
    return m


def genx_metrics(case: Path, res: pd.DataFrame) -> dict:
    r, tdr = case / "results", case / "TDR_results"
    names = dict(zip(res["x_genx_name"], res["resource_id"]))
    costs = read_genx_costs(r / "costs.csv")["Total"].astype(float)
    cap = pd.read_csv(r / "capacity.csv").set_index("Resource")["NewCap"].rename(index=names)
    e = read_genx_annual(r / "power.csv").rename(index=names)
    w = pd.read_csv(r / "time_weights.csv")["Weight"].to_numpy(float)
    dem = pd.read_csv(tdr / "Demand_data.csv")[[f"Demand_MW_z{i}" for i in ZONES]].to_numpy(float)
    if len(dem) != len(w) or abs(w.sum() - 8760) > 1e-3:
        raise SystemExit(f"GenX weights: {len(w)} hours summing to {w.sum()}, demand rows {len(dem)}")
    pr = read_genx_hourly(r / "prices.csv")
    m = {("objective_musd", "system"): costs["cTotal"] / 1e6,
         ("fixed_cost_musd", "system"): costs["cFix"] / 1e6,
         ("annual_load_twh", "system"): float((dem.sum(axis=1) * w).sum()) / 1e6,
         ("peak_load_mw", "system"): float(dem.sum(axis=1).max()),
         ("unserved_mwh", "system"): float(read_genx_annual(r / "nse.csv")["Total"])}
    for rid in res["resource_id"]:
        m["build_mw", rid] = float(cap[rid])
    for rid in res["resource_id"]:
        m["energy_twh", rid] = float(e[rid]) / 1e6
    for i, (k, z) in enumerate(ZONES.items()):
        m["price_time_wtd", z] = wmean(pr[k], w)
        m["price_load_wtd", z] = wmean(pr[k], w * dem[:, i])
    return m


def genx_fleet(case: Path, res: pd.DataFrame) -> pd.DataFrame:
    names = dict(zip(res["x_genx_name"], res["resource_id"]))
    c = pd.read_csv(case / "results" / "capacity.csv")
    c = c[c["Resource"] != "Total"]
    return pd.DataFrame({"resource_id": c["Resource"].map(names), "new_mw": c["NewCap"].clip(lower=0),
                         "new_mwh": c["NewEnergyCap"].clip(lower=0)})


def samples(case: Path, ours: Path, res: pd.DataFrame) -> pd.DataFrame:
    """What each sample says about the year: weighted mean availability per VRE resource and mean gas price, next to the full year."""
    sysd, tdr = case / "system", case / "TDR_results"
    w = pd.read_csv(case / "results" / "time_weights.csv")["Weight"].to_numpy(float)
    fy = {f: pd.read_csv(sysd / f) for f in ("Generators_variability.csv", "Fuels_data.csv", "Demand_data.csv")}
    gx = {f: pd.read_csv(tdr / f) for f in fy}
    rows = []
    for _, r in res[res["tech"].isin(["wind", "solar_pv"])].iterrows():
        n = r["x_genx_name"]
        rows.append(("mean capacity factor", r["resource_id"], fy["Generators_variability.csv"][n].mean(),
                     wmean(gx["Generators_variability.csv"][n], w)))
    for hub in ("MA_NG", "CT_NG", "ME_NG"):               # row 0 of Fuels_data.csv is the CO2 content
        rows.append(("mean gas price $/MMBtu", hub.lower(), fy["Fuels_data.csv"][hub].iloc[1:].mean(),
                     wmean(gx["Fuels_data.csv"][hub].iloc[1:], w)))
    zc = [f"Demand_MW_z{i}" for i in ZONES]
    dy, dg = fy["Demand_data.csv"][zc].sum(axis=1).to_numpy(float), gx["Demand_data.csv"][zc].sum(axis=1).to_numpy(float)
    zh = pd.read_csv(ours / "zone_hourly.csv")
    zs = zh.groupby(["period", "t"]).agg(d=("demand_mw", "sum"), w=("weight_hours", "first"))
    rows.append(("mean system load MW", "system", dy.mean(), wmean(dg, w), wmean(zs["d"], zs["w"])))
    for frac in (0.95, 0.90, 0.80):
        lim = frac * dy.max()
        rows.append((f"hours with load > {frac:.0%} of peak", "system", float((dy > lim).sum()), float(w[dg > lim].sum()),
                     float(zs.loc[zs["d"] > lim, "w"].sum())))
    return pd.DataFrame([tuple(r) + (np.nan,) * (5 - len(r)) for r in rows], columns=["quantity", "location", "full_year", "genx", "ours"])


def f(x: float) -> str:
    return "" if x is None or np.isnan(x) else f"{x:,.3f}"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("genx_case", type=Path)
    ap.add_argument("report", type=Path)
    ap.add_argument("--case", default="genx_3zone")
    ap.add_argument("--run-id", default="local")
    ap.add_argument("--sha", default="")
    a = ap.parse_args(argv)
    gc, rep = a.genx_case, a.report
    rep.mkdir(parents=True, exist_ok=True)
    head = [f"# GenX native-TDR comparison (G6-7c) -- Actions run {a.run_id}, commit {a.sha}", "",
            "Reported, not judged (docs/gates/gate-6.md section 4). Same data and options as the matched run in `../n16/`; the only",
            "difference is who picks the representative periods. `diff` = ours - GenX.", ""]
    if not (gc / "results" / "status.csv").exists() or not (gc / "TDR_results" / "Period_map.csv").exists():
        (rep / "summary.md").write_text("\n".join(head + ["**GenX produced no result: time-domain reduction or the solve failed; "
                                                         "see genx_log_tail.txt.**"]) + "\n")
        return 0
    res = pd.read_csv(REPO / "cases" / a.case / "resources.csv")
    w = pd.read_csv(gc / "results" / "time_weights.csv")["Weight"].to_numpy(float)
    dem = pd.read_csv(gc / "TDR_results" / "Demand_data.csv")
    n_g, len_g = int(dem["Rep_Periods"].iloc[0]), int(dem["Timesteps_per_Rep_Period"].iloc[0])
    pm = pd.read_csv(gc / "TDR_results" / "Period_map.csv")
    n = round(n_g * len_g / 72)
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        ours = solve(a.case, "ours", {"ts.n_periods": n}, tmp)
        fleet_o = pd.read_csv(ours / "capacity.csv")
        full = {"ts.mode": "full_blocks"}
        fy_o = solve(a.case, "fy_ours", full, tmp, fleet_o)
        sh = solve(a.case, "shoulder", {"ts.n_periods": n, "ts.shoulder.k": SHOULDER_K}, tmp)
        fy_s = solve(a.case, "fy_shoulder", full, tmp, pd.read_csv(sh / "capacity.csv"))
        fy_g = solve(a.case, "fy_genx", full, tmp, genx_fleet(gc, res))
        mo, mg = ours_metrics(ours, res), genx_metrics(gc, res)
        ms = ours_metrics(sh, res)
        for m, run in ((mo, fy_o), (mg, fy_g), (ms, fy_s)):           # an existing fleet's fixed cost is not in the dispatch run (Z0 = 0 here)
            m["full_year_cost_musd", "system"] = m["fixed_cost_musd", "system"] + (cost(run, "Z_var") + cost(run, "Z_use")) / 1e6
            zh = pd.read_csv(run / "zone_hourly.csv")
            m["full_year_unserved_mwh", "system"] = float((zh["unserved_mw"] * zh["weight_hours"]).sum())
            assert abs((zh["weight_hours"].groupby(zh["zone"]).sum() - 8760).abs().max()) < 1e-6, "full-year check is not 8,760 h"
        smp = samples(gc, ours, res)
        cmp = pd.DataFrame([(k[0], k[1], mo[k], mg[k], mo[k] - mg[k]) for k in mo], columns=["metric", "location", "ours", "genx", "diff"])
        for sub in ("genx_results", "genx_tdr", "genx_inputs", "ours"):
            shutil.rmtree(rep / sub, ignore_errors=True)
            (rep / sub).mkdir()
        for name in OURS_KEEP:
            shutil.copy2(ours / name, rep / "ours" / name)
        health = {k: pd.read_csv(d / "health.csv") for k, d in (("ours", ours), ("fy_ours", fy_o), ("fy_genx", fy_g),
                                                               ("shoulder", sh), ("fy_shoulder", fy_s))}
    for name in GENX_KEEP:
        shutil.copy2(gc / "results" / name, rep / "genx_results" / name)
    for p in (gc / "TDR_results").iterdir():
        if p.is_file():
            shutil.copy2(p, rep / "genx_tdr" / p.name)
    for name in ("settings/genx_settings.yml", "settings/highs_settings.yml", "crosscheck_manifest.json", "run_info.txt"):
        shutil.copy2(gc / name, rep / "genx_inputs" / Path(name).name)
    cmp.to_csv(rep / "comparison.csv", index=False)
    smp.to_csv(rep / "samples.csv", index=False)

    wk = pm.groupby("Rep_Period").size()
    per = ", ".join(f"wk {k} x {v}" for k, v in wk.items())
    lines = head + [
        f"- **GenX sample:** {n_g} periods x {len_g} h = {n_g * len_g:,} h (k-means + extreme periods, example's own TDR settings, RNG seed 0);"
        f" weights scaled to {w.sum():,.0f} h. Representative weeks x weeks represented: {per}.",
        f"- **Our sample:** N = {n} periods x 72 h = {n * 72:,} h (`ts.mode = clustered`, k-medoids + forced periods, `ts.shoulder` off).",
        f"- **Full-year check:** both fleets dispatched over all 8,760 h by our model (fixed fleet, storage cyclic in 72 h).",
        "- **Health of our five solves:** " + "; ".join(
            f"{k} " + "/".join(f"{int((h['status'] == s).sum())} {s}" for s in ("pass", "warn", "fail")) for k, h in health.items()) + ".",
        "", "| metric | location | ours | GenX | diff | diff % of GenX |", "|---|---|---|---|---|---|"]
    for r in cmp.itertuples():
        pct = f"{100 * r.diff / r.genx:+.2f}%" if abs(r.genx) > 1e-6 else ""
        lines.append(f"| {r.metric} | {r.location} | {f(r.ours)} | {f(r.genx)} | {f(r.diff)} | {pct} |")
    lines += ["", f"## Both fleets on the full year, plus ours with `ts.shoulder` on (k = {SHOULDER_K}, same N)", "",
              "| fleet picked by | gas CC MW | wind MW | solar MW | battery MW | sample cost M$ | full-year cost M$ | full-year unserved MWh |",
              "|---|---|---|---|---|---|---|---|"]
    techs = res.set_index("resource_id")["tech"]
    for label, m in (("ours", mo), ("GenX native", mg), ("ours, shoulder on", ms)):
        mw = [sum(m["build_mw", r] for r in techs.index[techs == t]) for t in ("gas_cc", "wind", "solar_pv", "battery")]
        lines.append(f"| {label} | " + " | ".join(f(v) for v in [*mw, m["objective_musd", "system"], m["full_year_cost_musd", "system"],
                                                                m["full_year_unserved_mwh", "system"]]) + " |")
    lines += ["", "## What each sample says about the year", "", "| quantity | location | full year | GenX sample | our sample |", "|---|---|---|---|---|"]
    lines += [f"| {r.quantity} | {r.location} | {f(r.full_year)} | {f(r.genx)} | {f(r.ours)} |" for r in smp.itertuples()]
    lines += ["", "Ours is blank where the sample is rescaled to the full-year mean by construction (availability, fuel price; see ours/ts_fit.csv)."]
    (rep / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
