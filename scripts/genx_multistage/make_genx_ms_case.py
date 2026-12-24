#!/usr/bin/env python3
"""Build the GenX multi-stage input folder for the Gate 8 matched cross-check (G8-7; docs/gates/gate-8.md section 6).

Usage:  python scripts/genx_multistage/make_genx_ms_case.py GENX_CLONE OUT_DIR --mode myopic|perfect
            [--case cases/genx_3zone_ms] [--tolerance 1e-4] [--can-retire 0] [--ours-demand CSV]

GENX_CLONE is a GenX.jl clone at the pinned tag (v0.4.5, commit c1000b9). OUT_DIR becomes a complete GenX multi-stage case from
`example_systems/6_three_zones_w_multistage`:
  * settings/genx_settings.yml         the Gate 6 matched settings (scripts/genx_crosscheck/make_genx_case.py) + MultiStage 1;
  * settings/multi_stage_settings.yml  NumStages / StageLengths / WACC of the example, Myopic 1 (myopic) or 0 (perfect = dual
                                       dynamic programming) and ConvergenceTolerance (1e-4, gate-8.md section 6);
  * settings/highs_settings.yml        HiGHS IPM + crossover, feasibility 1e-7 (as Gate 6);
  * inputs/inputs_p<k>/system          OUR shared representative periods in every stage (my.ts = shared): the N x 72 h periods and
                                       weights of the case (the ts transform of cases/genx_3zone, whose tables the multi-stage case
                                       references), availability and gas prices as our LP sees them, one NSE segment, zero losses;
                                       stage demand = our D_{z,y,p,t} (see `stage_demand`);
  * inputs/inputs_p<k>/resources       (growth variant only: Inv_Cost x the case's stage_cost_multipliers.csv, ASSUMED;)
                                       the example's files with Can_Retire = --can-retire (0: no endogenous retirement, which in
                                       GenX also removes lifetime retirement), Min_Power 0, ramps 1; Resource_multistage_data.csv
                                       (WACC, Capital_Recovery_Period, Lifetime) unchanged.
Stage demand on our periods: load_by_year factor x the period demand when the case has no load_hourly_by_year table. With the
table: formulation F-0.9 section 7.0.12 item 4 (`my.ts = shared`), computed here from the case files -- the stage's hours at the
shared representative blocks, non-forced periods rescaled with the per-year factor s_{z,y} (capex.ts.profiles.factors, the
model's own 7.1.6 function), forced periods as they are. --ours-demand CSV (year, zone, period_id, t, demand_mw exported from our
run) overrides it. The rule used is recorded in the manifest (`stage_demand_rule`); G8-9 confirms it against the G8-6 loader.
A manifest (`crosscheck_manifest.json`) records periods, weights, every change and the sha256 of every written file.
Deterministic; no network. GenX files are used as data only (DECISIONS 1).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "scripts" / "genx_crosscheck"))
from capex.data import load_case  # noqa: E402
from capex.ts.profiles import factors  # noqa: E402
from make_genx_case import GENX_SETTINGS, HIGHS_SETTINGS, ZONE_NUM, fmt, neutralise, pinned_head, sha256, write_csv_text  # noqa: E402

EX = "example_systems/6_three_zones_w_multistage"
HOURS = 72


def stage_demand(case, ms_dir: Path, man: dict, years: list[int], ours_demand: Path | None) -> tuple[np.ndarray, str]:
    """(Y, Z, P, T) MW on the shared periods, and the rule used."""
    zones, P, T = list(case.zones), len(case.periods), HOURS
    if "load_hourly_by_year" not in man["tables"]:
        lam = pd.read_csv(ms_dir / man["tables"]["load_by_year"]["file"]).set_index(["zone", "year"])["load_factor"]
        out = np.stack([np.stack([float(lam[(z, y)]) * case.demand[i] for i, z in enumerate(zones)]) for y in years])
        return out, "load_by_year factor x shared-period demand (formulation 7.0.4)"
    if ours_demand is not None:
        df = pd.read_csv(ours_demand)
        pid = {p: k for k, p in enumerate(case.periods)}
        out = np.full((len(years), len(zones), P, T), np.nan)
        out[df["year"].map({y: k for k, y in enumerate(years)}).to_numpy(), df["zone"].map({z: k for k, z in enumerate(zones)}).to_numpy(),
            df["period_id"].map(pid).to_numpy(), df["t"].to_numpy(int) - 1] = df["demand_mw"].to_numpy(float)
        if np.isnan(out).any():
            raise SystemExit(f"{ours_demand}: does not cover every year x zone x period x t")
        return out, f"our run's per-year period demand, read from {ours_demand.name}"
    hourly = pd.read_csv(ms_dir / man["tables"]["load_hourly_by_year"]["file"])
    if "hour" not in hourly.columns:                       # F-0.9 key (zone, year, period_id, t) -> hour of the source year
        hourly = hourly.assign(hour=(hourly["period_id"].str[1:].astype(int) - 1) * T + hourly["t"], load_mw=hourly["demand_mw"])
    rep = np.asarray(case.ts.rep_block, int)
    forced = case.ts.periods["rep_kind"].eq("forced").to_numpy()
    w = np.asarray(case.w, float)
    out = np.empty((len(years), len(zones), P, T))
    for k, y in enumerate(years):
        for i, z in enumerate(zones):
            s = hourly[(hourly["year"] == y) & (hourly["zone"] == z)].sort_values("hour")["load_mw"].to_numpy(float)
            n_full = len(s) // T
            if rep.max() >= n_full:
                raise SystemExit("a representative block is the remainder block: not handled here")
            out[k, i] = s[: n_full * T].reshape(n_full, T)[rep]
        f = factors(np.array([hourly[(hourly["year"] == y) & (hourly["zone"] == z)]["load_mw"].sum() for z in zones]), out[k], w, forced)
        out[k][:, ~forced] *= f[:, None, None]
    return out, ("formulation F-0.9 7.0.12 item 4 (my.ts = shared), computed in make_genx_ms_case.py: stage hours of load_hourly_by_year "
                 "at the shared representative blocks, non-forced periods x s_{z,y} (capex.ts.profiles.factors), forced periods as they are")


def build(clone: Path, out: Path, ms_dir: Path, mode: str, tol: float, can_retire: int, ours_demand: Path | None) -> dict:
    ex = clone / EX
    head = pinned_head(ex)
    man = yaml.safe_load((ms_dir / "case.yaml").read_text())
    base_dir = REPO / "cases" / "genx_3zone"
    base_man = yaml.safe_load((base_dir / "case.yaml").read_text())
    for t in ("periods", "load", "availability", "fuel_prices", "links", "zones"):       # the shared ts transform is genx_3zone's
        if man["tables"][t]["sha256"] != base_man["tables"][t]["sha256"]:
            raise SystemExit(f"table {t} of {ms_dir.name} is not the genx_3zone table: shared periods cannot be taken from genx_3zone")
    for k, v in base_man["switches"].items():
        if man["switches"].get(k) != v:
            raise SystemExit(f"switch {k} differs from genx_3zone")
    years = [int(y) for y in man["switches"]["my.years"]]
    ms0 = yaml.safe_load((ex / "settings" / "multi_stage_settings.yml").read_text())
    lens = [int(x) for x in ms0["StageLengths"]]
    if len(years) != int(ms0["NumStages"]) or [b - a for a, b in zip(years, years[1:])] != lens[:-1] \
            or int(man["switches"]["my.tail_years"]) != lens[-1] or float(man["switches"]["my.discount_rate"]) != float(ms0["WACC"]):
        raise SystemExit("case years / spans / discount rate do not match the example's multi_stage_settings.yml")

    case = load_case(base_dir)
    if tuple(case.zones) != tuple(ZONE_NUM):
        raise SystemExit(f"unexpected zone order {case.zones}")
    P, T = len(case.periods), case.demand.shape[2]
    w = np.asarray(case.w, float)
    sub_w = w * HOURS
    if T != HOURS or abs(sub_w.sum() - 8760.0) > 1e-6:
        raise SystemExit("periods are not 72 h or weights do not sum to 8,760 h")
    demand, rule = stage_demand(case, ms_dir, man, years, ours_demand)
    n_t = P * T

    if out.exists():
        shutil.rmtree(out)
    (out / "settings").mkdir(parents=True)
    settings = {**GENX_SETTINGS, "MultiStage": 1}
    ms = {"NumStages": len(years), "StageLengths": lens, "WACC": float(ms0["WACC"]), "ConvergenceTolerance": tol,
          "Myopic": 1 if mode == "myopic" else 0, "WriteIntermittentOutputs": 0}
    (out / "settings" / "genx_settings.yml").write_text(yaml.safe_dump(settings, sort_keys=False))
    (out / "settings" / "multi_stage_settings.yml").write_text(yaml.safe_dump(ms, sort_keys=False, default_flow_style=None))
    (out / "settings" / "highs_settings.yml").write_text(yaml.safe_dump(HIGHS_SETTINGS, sort_keys=False))
    changes = ["settings/genx_settings.yml rewritten: " + json.dumps(settings),
               "settings/multi_stage_settings.yml rewritten: " + json.dumps(ms) + " (example: " + json.dumps(ms0) + ")",
               "settings/highs_settings.yml rewritten: " + json.dumps(HIGHS_SETTINGS)]

    res = case.tables["resources"].set_index("resource_id")
    by_name = {res.loc[r, "x_genx_name"]: r for r in res.index}
    gix = {r: k for k, r in enumerate(case.gen.ids)}
    avail = np.asarray(case.gen.avail, float)
    phi = {k: np.asarray(v, float).ravel() for k, v in case.phi.items()}
    mult_path = ms_dir / "stage_cost_multipliers.csv"
    inv_mult = pd.read_csv(mult_path) if mult_path.exists() else None
    if inv_mult is not None:
        changes.append("inputs_p*/resources: Inv_Cost_per_MWyr / MWhyr x stage multiplier of the case's stage_cost_multipliers.csv "
                       "(ASSUMED growth variant): " + json.dumps({str(y): inv_mult[inv_mult["build_year"] == y].groupby(
                           inv_mult["x_genx_name"].str.split("_", n=1).str[1])["inv_multiplier"].first().to_dict() for y in years}))
    for k, y in enumerate(years):
        src, dst = ex / "inputs" / f"inputs_p{k + 1}", out / "inputs" / f"inputs_p{k + 1}"
        shutil.copytree(src, dst)
        dem0 = pd.read_csv(src / "system" / "Demand_data.csv")
        voll = float(dem0["Voll"].iloc[0])
        if voll != case.voll:
            raise SystemExit(f"Voll {voll} != our VOLL {case.voll}")
        rows = []
        for i in range(n_t):
            p, t = divmod(i, T)
            rows.append(([fmt(voll), 1, 1, 1] if i == 0 else [""] * 4) + ([P, T] if i == 0 else ["", ""])
                        + ([fmt(sub_w[i])] if i < P else [""]) + [i + 1] + [fmt(demand[k, z, p, t]) for z in range(3)])
        write_csv_text(dst / "system" / "Demand_data.csv",
                       ["Voll", "Demand_Segment", "Cost_of_Demand_Curtailment_per_MW", "Max_Demand_Curtailment", "Rep_Periods",
                        "Timesteps_per_Rep_Period", "Sub_Weights", "Time_Index", "Demand_MW_z1", "Demand_MW_z2", "Demand_MW_z3"], rows)
        var0 = pd.read_csv(src / "system" / "Generators_variability.csv", nrows=1)
        names = [c for c in var0.columns if c != "Time_Index"]
        cols = []
        for nm in names:
            r = by_name[nm]
            cols.append(avail[gix[r]].ravel() if r in gix and res.loc[r, "tech"] in ("wind", "solar_pv") else np.ones(n_t))
        write_csv_text(dst / "system" / "Generators_variability.csv", ["Time_Index"] + names,
                       [[i + 1] + [fmt(c[i]) for c in cols] for i in range(n_t)])
        fu0 = pd.read_csv(src / "system" / "Fuels_data.csv")
        fcols = [c for c in fu0.columns if c != "Time_Index"]
        missing = [c for c in fcols if c.lower() not in phi and c != "None"]
        if missing:
            raise SystemExit(f"fuel hubs without our prices: {missing}")
        frows = [[0] + [fmt(fu0.loc[0, c]) for c in fcols]]
        frows += [[i + 1] + [fmt(phi[c.lower()][i]) if c.lower() in phi else fmt(0.0) for c in fcols] for i in range(n_t)]
        write_csv_text(dst / "system" / "Fuels_data.csv", ["Time_Index"] + fcols, frows)
        stage_changes: list[str] = []
        neutralise(dst, stage_changes)
        for f in ("Thermal.csv", "Vre.csv", "Storage.csv"):
            df = pd.read_csv(dst / "resources" / f)
            df["Can_Retire"] = can_retire
            if inv_mult is not None:                       # assumed growth variant: Inv_Cost by stage, FOM unchanged
                m = df["Resource"].map(inv_mult[inv_mult["build_year"] == y].set_index("x_genx_name")["inv_multiplier"])
                if m.isna().any():
                    raise SystemExit(f"stage_cost_multipliers.csv has no row for {list(df.loc[m.isna(), 'Resource'])} in {y}")
                for c in ("Inv_Cost_per_MWyr", "Inv_Cost_per_MWhyr"):
                    if c in df.columns:
                        df[c] = df[c] * m
            df.to_csv(dst / "resources" / f, index=False, lineterminator="\n")
        if k == 0:
            changes += [f"inputs_p*/system/Demand_data.csv: {P} rep periods x {T} h (our shared periods), 1 NSE segment (Voll {voll:g}); "
                        f"stage demand rule: {rule}",
                        "inputs_p*/system/Generators_variability.csv: VRE = our availability grid; others 1 (same every stage)",
                        "inputs_p*/system/Fuels_data.csv: CO2 row kept; prices = our period grid (same every stage)",
                        f"inputs_p*/resources/{{Thermal,Vre,Storage}}.csv: Can_Retire {can_retire}"] + [f"inputs_p*/{c}" for c in stage_changes]
    pmap = [{"period_id": pid, "weight_blocks": float(w[p]), "sub_weight_h": float(sub_w[p])} for p, pid in enumerate(case.periods)]
    files = sorted(str(f.relative_to(out)) for f in out.rglob("*") if f.is_file())
    manifest = {"item": "G8-7", "case": ms_dir.name, "mode": mode, "years": years, "stage_lengths": lens, "wacc": float(ms0["WACC"]),
                "convergence_tolerance": tol, "can_retire": can_retire, "n_periods": P, "hours_per_period": T, "genx_example": EX,
                "genx_commit": head or "not checked (no git metadata)", "stage_demand_rule": rule, "changes": changes, "periods": pmap,
                "stage_annual_load_mwh": {str(y): float(np.einsum("zpt,p->", demand[k], w)) for k, y in enumerate(years)},
                "stage_peak_mw": {str(y): float(demand[k].sum(axis=0).max()) for k, y in enumerate(years)},
                "files_sha256": {f: sha256(out / f) for f in files}}
    (out / "crosscheck_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("clone", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--mode", choices=("myopic", "perfect"), required=True)
    ap.add_argument("--case", type=Path, default=REPO / "cases" / "genx_3zone_ms")
    ap.add_argument("--tolerance", type=float, default=1e-4)
    ap.add_argument("--can-retire", type=int, choices=(0, 1), default=0)
    ap.add_argument("--ours-demand", type=Path, default=None)
    a = ap.parse_args(argv)
    m = build(a.clone, a.out, a.case, a.mode, a.tolerance, a.can_retire, a.ours_demand)
    print(f"GenX multi-stage case ({a.mode}) written to {a.out}: {len(m['years'])} stages, {m['n_periods']} x {m['hours_per_period']} h")
    for c in m["changes"]:
        print("  -", c)
    print("  stage annual load MWh:", m["stage_annual_load_mwh"], "peak MW:", m["stage_peak_mw"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
