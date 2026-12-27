#!/usr/bin/env python3
"""G8-7: collect a GenX multi-stage run into reports/genx-data/multistage/<mode>/ (sessions cannot read Actions artifacts).

Usage:  python scripts/genx_multistage/summarize_ms.py GENX_CASE_DIR REPORT_DIR --mode myopic|perfect [--ours OURS_OUT_DIR]
            [--run-id ID] [--sha SHA]

Copies, per stage, GenX's small result tables (results/results_p<k>/: status, costs, capacity, prices, nse, power, charge,
curtailment, flow, storage), the multi-stage tables of results/ (capacities_multi_stage.csv, costs_multi_stage.csv,
stats_multi_stage.csv = DDP bounds per iteration, ...), the generated settings and the manifest, and our side's small outputs
when given. Writes four listed-number tables and summary.md:
  objective_by_stage.csv   GenX cTotal and cost parts per stage (as GenX writes them, $)
  capacity_by_stage.csv    end capacity MW / MWh per resource, zone and stage
  prices_by_stage.csv      time-weighted mean price per zone and stage, $/MWh, from the power-balance duals that
                           run_genx_ms.jl saves (GenX writes no prices.csv in multi-stage mode; conventions.md row 11);
                           hourly values in genx_results/results_p<k>/prices_from_duals.csv
  ddp_bounds.csv           perfect only: iteration, upper and lower bound, relative gap (GenX objective units) and the same in $
Numbers are listed only; the judgement against gate-8.md section 6 is G8-9 (verifier).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

STAGE_FILES = ["status.csv", "costs.csv", "capacity.csv", "prices.csv", "nse.csv", "power.csv", "charge.csv", "curtailment.csv",
               "flow.csv", "storage.csv", "time_weights.csv"]
OURS = ["objective.csv", "capacity.csv", "capacity_by_year.csv", "builds.csv", "pv_cost_by_year.csv", "periods.csv", "health.csv",
        "unserved.csv", "run.json", "periods_meta.json", "foresight_chain.csv", "regret.csv", "unrecovered.csv",
        "unrecovered_summary.csv", "stranded.csv"]
OBJ_SCALE = 1.0e6      # ParameterScale 1: GenX's objective is in million $ (ModelScalingFactor 1e3 squared); outputs are rescaled to $


def results_dir(case: Path) -> Path | None:
    c = sorted((d for d in case.glob("results*") if d.is_dir()), key=lambda d: d.stat().st_mtime)
    return c[-1] if c else None


def md(df: pd.DataFrame, n: int = 60) -> str:
    return "```\n" + df.head(n).to_string(index=False) + "\n```"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("genx_case", type=Path)
    ap.add_argument("report", type=Path)
    ap.add_argument("--mode", required=True)
    ap.add_argument("--ours", type=Path, default=None)
    ap.add_argument("--run-id", default="local")
    ap.add_argument("--sha", default="")
    a = ap.parse_args(argv)
    case, rep = a.genx_case, a.report
    if rep.exists():
        shutil.rmtree(rep)
    (rep / "genx_inputs").mkdir(parents=True)
    lines = [f"# GenX multi-stage run, {a.mode} (G8-7) -- Actions run {a.run_id}, commit {a.sha}", "",
             "Matched settings per docs/gates/gate-8.md section 6 and cases/genx_3zone_ms/genx_matched_options.csv; GenX reads OUR shared",
             "periods in every stage (genx_inputs/crosscheck_manifest.json). Numbers listed only; judged in G8-9.", ""]
    for f in ("settings/genx_settings.yml", "settings/multi_stage_settings.yml", "settings/highs_settings.yml",
              "crosscheck_manifest.json", "run_info.txt"):
        if (case / f).exists():
            shutil.copy2(case / f, rep / "genx_inputs" / Path(f).name)
    for d in sorted((case / "inputs").glob("inputs_p*")):
        shutil.copytree(d, rep / "genx_inputs" / d.name)
    man = json.loads((case / "crosscheck_manifest.json").read_text()) if (case / "crosscheck_manifest.json").exists() else {}
    years = man.get("years", [])
    info = case / "run_info.txt"
    lines += ["## GenX run info", "```", info.read_text().strip() if info.exists() else "run_info.txt missing (GenX run failed?)", "```",
              f"stage demand rule: {man.get('stage_demand_rule', '?')}", ""]
    res = results_dir(case)
    if res is None:
        lines += ["**No GenX results folder** -- see genx_log_tail.txt and the workflow log."]
    else:
        (rep / "genx_results").mkdir()
        for f in sorted(res.glob("*.csv")):
            shutil.copy2(f, rep / "genx_results" / f.name)
        obj, cap, price = [], [], []
        stages = sorted((d for d in res.glob("results_p*") if d.is_dir()), key=lambda d: int(d.name.split("_p")[1]))
        for d in stages:
            k = int(d.name.split("_p")[1])
            year = years[k - 1] if len(years) >= k else None
            (rep / "genx_results" / d.name).mkdir()
            for f in STAGE_FILES:
                if (d / f).exists():
                    shutil.copy2(d / f, rep / "genx_results" / d.name / f)
            try:
                c = pd.read_csv(d / "costs.csv")
                obj += [dict(stage=k, year=year, cost=r["Costs"], total_usd=r["Total"]) for _, r in c.iterrows()]
                cp = pd.read_csv(d / "capacity.csv")
                keep = [x for x in ("Resource", "Zone", "StartCap", "RetCap", "NewCap", "EndCap", "StartEnergyCap", "RetEnergyCap",
                                    "NewEnergyCap", "EndEnergyCap") if x in cp.columns]
                cap += [dict(stage=k, year=year, **{x: r[x] for x in keep}) for _, r in cp.iterrows() if str(r["Resource"]) != "Total"]
                # GenX v0.4.5 writes no prices.csv in multi-stage mode: prices come from the power-balance duals saved by
                # run_genx_ms.jl. $/MWh = dual x S / (omega x M); S = 1000 under ParameterScale 1, M = objective multiplier.
                du = pd.read_csv(d / "power_balance_duals.csv")
                meta = dict(line.split(" ", 1) for line in (d / "power_balance_duals_meta.txt").read_text().splitlines() if " " in line)
                scale = 1000.0 if float(meta.get("ParameterScale", 0)) == 1 else 1.0
                mult = float(meta["objective_multiplier"])
                om = du["omega"].to_numpy(float)
                pt = pd.DataFrame({"t": du["t"], "omega_h": om})
                for z in [c for c in du.columns if c.startswith("dual_z")]:
                    v = du[z].to_numpy(float) * scale / (om * mult)
                    pt[z.replace("dual_", "price_")] = v
                    price.append(dict(stage=k, year=year, zone=z.replace("dual_", ""), mean_price_usd_mwh=float((v * om).sum() / om.sum()),
                                      max_price_usd_mwh=float(v.max()), hours=float(om.sum()), objective_multiplier=mult, dual_scale=scale))
                pt.to_csv(rep / "genx_results" / d.name / "prices_from_duals.csv", index=False, lineterminator="\n")
                for f in ("power_balance_duals.csv", "power_balance_duals_meta.txt"):
                    shutil.copy2(d / f, rep / "genx_results" / d.name / f)
            except Exception as e:  # noqa: BLE001 -- report, never fail the summary
                lines += [f"(stage {k}: could not read a result table: {e})"]
        tables = {"objective_by_stage.csv": pd.DataFrame(obj), "capacity_by_stage.csv": pd.DataFrame(cap),
                  "prices_by_stage.csv": pd.DataFrame(price)}
        stats = res / "stats_multi_stage.csv"
        if stats.exists():
            s = pd.read_csv(stats)
            if len(s):
                s["upper_bound_usd"] = s["Upper_Bound"] * OBJ_SCALE
                s["lower_bound_usd"] = s["Lower_Bound"] * OBJ_SCALE
            tables["ddp_bounds.csv"] = s
        for name, df in tables.items():
            df.to_csv(rep / name, index=False, lineterminator="\n")
        if obj:
            o = tables["objective_by_stage.csv"]
            lines += ["## GenX objective by stage (costs.csv, $; cTotal first)",
                      md(o[o["cost"].isin(["cTotal", "cFix", "cVar", "cFuel", "cNSE", "cStart", "cNetworkExp"])].pivot_table(
                          index="cost", columns="stage", values="total_usd", sort=False).reset_index()), ""]
        if cap:
            c = tables["capacity_by_stage.csv"]
            lines += ["## GenX end capacity by stage (MW)", md(c.pivot_table(index=["Resource", "Zone"], columns="stage", values="EndCap",
                                                                           sort=False).reset_index()), ""]
            if "EndEnergyCap" in c.columns:
                e = c[c["EndEnergyCap"] > 0]
                if len(e):
                    lines += ["## GenX end energy capacity by stage (MWh)",
                              md(e.pivot_table(index=["Resource", "Zone"], columns="stage", values="EndEnergyCap", sort=False).reset_index()), ""]
        if price:
            lines += ["## GenX time-weighted mean price by stage and zone ($/MWh; from the power-balance duals saved by run_genx_ms.jl, "
                      "divided by the stage's objective multiplier: 1 myopic, DF x OPEXMULT in DDP; conventions.md row 11)",
                      md(tables["prices_by_stage.csv"]), ""]
        if "ddp_bounds.csv" in tables and len(tables["ddp_bounds.csv"]):
            s = tables["ddp_bounds.csv"]
            last = s.iloc[-1]
            lines += [f"## DDP bounds ({len(s)} iterations; GenX objective units, and x {OBJ_SCALE:g} = $)", md(s.tail(15)), "",
                      f"final: lower {last['lower_bound_usd']:.6f} $, upper {last['upper_bound_usd']:.6f} $, relative gap {last['Relative_Gap']:.3e}", ""]
        for f in ("costs_multi_stage.csv", "capacities_multi_stage.csv"):
            if (res / f).exists():
                lines += [f"### {f}", md(pd.read_csv(res / f)), ""]
        lines += ["Files: " + ", ".join(sorted(p.name for p in res.glob('*.csv'))), ""]
    if a.ours is not None and a.ours.exists():
        (rep / "ours").mkdir()
        for f in OURS:
            if (a.ours / f).exists():
                shutil.copy2(a.ours / f, rep / "ours" / f)
        lines += ["## Ours (same case; listed only)", ""]
        for f in ("pv_cost_by_year.csv", "capacity_by_year.csv"):
            if (a.ours / f).exists():
                lines += [f"### {f}", md(pd.read_csv(a.ours / f), 80), ""]
        try:
            pv = pd.read_csv(a.ours / "pv_cost_by_year.csv")
            lines += [f"our Z (pv_cost_by_year.csv, row total) = {float(pv.loc[pv['component'] == 'total', 'pv_usd'].iloc[0]):.6f} $", ""]
        except Exception:  # noqa: BLE001
            pass
    else:
        lines += ["## Ours", "not run here (the case does not load with the code on this commit, or no --ours given)", ""]
    (rep / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
