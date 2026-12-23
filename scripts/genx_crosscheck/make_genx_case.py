#!/usr/bin/env python3
"""Build the GenX input folder for the Gate 6 part B matched cross-check (G6-7b; docs/gates/gate-6.md section 4).

Usage:  python scripts/genx_crosscheck/make_genx_case.py GENX_EXAMPLE_DIR OUT_DIR [--case cases/genx_3zone] [--n 16] [--tdr matched|native]

GENX_EXAMPLE_DIR is `example_systems/1_three_zones` of a GenX.jl clone at the pinned tag (v0.4.5, commit c1000b9; asserted when
the clone has git metadata). OUT_DIR becomes a complete GenX case: the example's resources and policies, plus
  * settings/genx_settings.yml  -- written from scratch with every row of cases/genx_3zone/genx_matched_options.csv
                                   (UCommit 0, NetworkExpansion 0, no losses, no CO2/min-cap/ESR/CRM, no reserves, TDR off);
  * settings/highs_settings.yml -- HiGHS IPM + crossover, primal/dual feasibility 1e-7 (example: 1e-5) so the comparison
                                   is not limited by solver tolerance;
  * system/Demand_data.csv, Generators_variability.csv, Fuels_data.csv -- OUR representative periods exactly as our LP sees them
                                   (`capex.data.load_case`: clustered medoids, rescaled, VRE < 1e-3 zeroed), N x 72 h, with
                                   Rep_Periods = N, Timesteps_per_Rep_Period = 72, Sub_Weights = our period weight x 72 h (sum 8,760);
                                   ONE non-served-energy segment (cost fraction 1, max share 1) at the example's Voll;
  * system/Network.csv          -- Line_Loss_Percentage 0 (limits unchanged, no expansion);
  * resources/Thermal.csv       -- Min_Power 0, Ramp_Up/Dn_Percentage 1 (our LP has neither without UC; G7 of the case).
GenX then solves the same periods, weights and data as ours (cyclic storage within each 72-h period is GenX's default with
Rep_Periods > 1 and no LDS). A manifest (`crosscheck_manifest.json`) records the period map, every change and sha256 of every
written file. If --n differs from the case's ts.n_periods, a temporary copy of the case with that N is used (case files unchanged).
--tdr native (G6-7c; gate-6.md section 4 "reported, not judged"): same options, but GenX reads the example's full 8,760-h year and
reduces it itself (TimeDomainReduction 1, the example's own time_domain_reduction_settings.yml untouched: 168-h k-means periods,
8 to 11 of them, with extreme periods). Demand segments, losses, Min_Power and ramps are matched as above.
Deterministic; no network. GenX files are used as data only (DECISIONS 1).
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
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
sys.path.insert(0, str(REPO / "src"))
from capex.data import load_case  # noqa: E402

PIN_COMMIT = "c1000b9ce47d9c2bb616bf6914b7664f1bced6d0"
HOURS = 72
ZONE_NUM = {"ma": 1, "ct": 2, "me": 3}   # GenX Network.csv rows z1..z3 = MA, CT, ME (case zones.csv)

GENX_SETTINGS = {                       # every key explicit (GenX v0.4.5 defaults in configure_settings.jl)
    "NetworkExpansion": 0,              # no transmission expansion
    "Trans_Loss_Segments": 1,           # linear losses ...
    "EnergyShareRequirement": 0,
    "CapacityReserveMargin": 0,
    "CO2Cap": 0,
    "StorageLosses": 1,                 # only used by ESR/CO2 policies (both off)
    "MinCapReq": 0,
    "MaxCapReq": 0,
    "OperationalReserves": 0,
    "ParameterScale": 1,                # internal GW scaling only; outputs are written in MW / $ (as the example)
    "WriteShadowPrices": 1,
    "UCommit": 0,                       # no unit commitment
    "TimeDomainReduction": 0,           # GenX reads OUR periods (Rep_Periods = N in Demand_data.csv)
    "OutputFullTimeSeries": 0,
    "WriteOutputs": "full",
}
HIGHS_SETTINGS = {"Feasib_Tol": 1.0e-7, "Optimal_Tol": 1.0e-7, "TimeLimit": 1.0e23, "Pre_Solve": "choose",
                  "Method": "ipm", "run_crossover": "on"}


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def case_with_n(case_dir: Path, n: int | None, tmp: Path) -> Path:
    man = yaml.safe_load((case_dir / "case.yaml").read_text())
    if n is None or int(man["switches"]["ts.n_periods"]) == n:
        return case_dir
    dst = tmp / case_dir.parent.name / case_dir.name      # same depth as cases/<id>, so ../../data/common resolves
    shutil.copytree(case_dir, dst)
    (tmp / "data").symlink_to(case_dir.resolve().parents[1] / "data")
    man["switches"]["ts.n_periods"] = int(n)
    (dst / "case.yaml").write_text(yaml.safe_dump(man, sort_keys=False))
    return dst


def write_csv_text(path: Path, header: list[str], rows: list[list]) -> None:
    buf = io.StringIO()
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(header)
    w.writerows(rows)
    path.write_text(buf.getvalue())


def fmt(x: float) -> str:
    return repr(float(x)) if x != int(x) else str(int(x))


def pinned_head(genx_dir: Path) -> str | None:
    head = None
    if (genx_dir / ".." / ".." / ".git").exists():
        head = subprocess.run(["git", "-C", str(genx_dir), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        if head != PIN_COMMIT:
            raise SystemExit(f"GenX clone at {head}, expected pinned commit {PIN_COMMIT}")
    return head


def start_case(genx_dir: Path, out: Path, settings: dict) -> list[str]:
    """Copy the example to `out` and write the matched settings files."""
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(genx_dir, out, ignore=shutil.ignore_patterns("results*", "TDR_results", "Run.jl"))
    (out / "settings" / "genx_settings.yml").write_text(yaml.safe_dump(settings, sort_keys=False))
    (out / "settings" / "highs_settings.yml").write_text(yaml.safe_dump(HIGHS_SETTINGS, sort_keys=False))
    return ["settings/genx_settings.yml rewritten: " + json.dumps(settings),
            "settings/highs_settings.yml rewritten: " + json.dumps(HIGHS_SETTINGS)]


def neutralise(out: Path, changes: list[str]) -> None:
    """Physical options our LP does not have: zero losses, no Pmin, no ramp limits."""
    # Network.csv: zero losses (BOM and unnamed first column preserved as read)
    net_p = out / "system" / "Network.csv"
    lines = list(csv.reader(io.StringIO(net_p.read_text(encoding="utf-8-sig"))))
    k = lines[0].index("Line_Loss_Percentage")
    for row in lines[1:]:
        if len(row) > k and row[k] != "":
            row[k] = "0"
    write_csv_text(net_p, lines[0], lines[1:])
    changes.append("system/Network.csv: Line_Loss_Percentage 0 (limits unchanged; NetworkExpansion 0)")

    # Thermal.csv: no Pmin, no ramp limits
    th_p = out / "resources" / "Thermal.csv"
    th = pd.read_csv(th_p)
    th["Min_Power"] = 0
    th["Ramp_Up_Percentage"] = 1
    th["Ramp_Dn_Percentage"] = 1
    th.to_csv(th_p, index=False, lineterminator="\n")
    changes.append("resources/Thermal.csv: Min_Power 0, Ramp_Up/Dn_Percentage 1 (our LP has neither without UC)")


def build_native(genx_dir: Path, out: Path, case_dir: Path) -> dict:
    """GenX's own time-domain reduction of the example's full year (G6-7c); every other option as in the matched case."""
    head = pinned_head(genx_dir)
    voll_ours = float(yaml.safe_load((case_dir / "case.yaml").read_text())["voll_usd_mwh"])
    changes = start_case(genx_dir, out, {**GENX_SETTINGS, "TimeDomainReduction": 1})
    dem = pd.read_csv(genx_dir / "system" / "Demand_data.csv")
    voll = float(dem["Voll"].iloc[0])
    if voll != voll_ours:
        raise SystemExit(f"Voll {voll} != our VOLL {voll_ours}")
    if len(dem) != 8760 or int(dem["Rep_Periods"].iloc[0]) != 1 or int(dem["Timesteps_per_Rep_Period"].iloc[0]) != 8760:
        raise SystemExit("the example's Demand_data.csv is not one 8,760-h period")
    zcols = ["Demand_MW_z1", "Demand_MW_z2", "Demand_MW_z3"]
    rows = [([fmt(voll), 1, 1, 1, 1, 8760, 8760] if i == 0 else [""] * 7) + [i + 1] + [fmt(v) for v in r]
            for i, r in enumerate(dem[zcols].to_numpy(float))]
    write_csv_text(out / "system" / "Demand_data.csv",
                   ["Voll", "Demand_Segment", "Cost_of_Demand_Curtailment_per_MW", "Max_Demand_Curtailment",
                    "Rep_Periods", "Timesteps_per_Rep_Period", "Sub_Weights", "Time_Index"] + zcols, rows)
    changes.append(f"system/Demand_data.csv: example's 8,760 h unchanged; 1 NSE segment (Voll {voll:g}, fraction 1, max 1)")
    changes.append("settings/time_domain_reduction_settings.yml, system/Generators_variability.csv, system/Fuels_data.csv: example's, unchanged")
    neutralise(out, changes)
    files = sorted(str(f.relative_to(out)) for f in out.rglob("*") if f.is_file())
    manifest = {"item": "G6-7c", "case": str(case_dir), "tdr": "native", "genx_example": str(genx_dir),
                "genx_commit": head or "not checked (no git metadata)", "changes": changes,
                "tdr_settings": yaml.safe_load((out / "settings" / "time_domain_reduction_settings.yml").read_text()),
                "annual_load_mwh": float(dem[zcols].to_numpy(float).sum()), "files_sha256": {f: sha256(out / f) for f in files}}
    (out / "crosscheck_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def build(genx_dir: Path, out: Path, case_dir: Path, n: int | None) -> dict:
    head = pinned_head(genx_dir)
    with tempfile.TemporaryDirectory() as td:
        case = load_case(case_with_n(case_dir, n, Path(td)))
    if tuple(case.zones) != tuple(ZONE_NUM):
        raise SystemExit(f"unexpected zone order {case.zones}")
    P, T = len(case.periods), case.demand.shape[2]
    if T != HOURS:
        raise SystemExit(f"periods are {T} h, expected {HOURS}")
    w = np.asarray(case.w, float)                       # weight in 72-h blocks; omega per hour = w
    sub_w = w * HOURS
    if abs(sub_w.sum() - 8760.0) > 1e-6:
        raise SystemExit(f"Sub_Weights sum {sub_w.sum()} != 8760")

    changes = start_case(genx_dir, out, GENX_SETTINGS)

    # Demand_data.csv: one NSE segment, our periods
    dem0 = pd.read_csv(genx_dir / "system" / "Demand_data.csv")
    voll = float(dem0["Voll"].iloc[0])
    if voll != case.voll:
        raise SystemExit(f"Voll {voll} != our VOLL {case.voll}")
    n_t = P * T
    rows = []
    for i in range(n_t):
        p, t = divmod(i, T)
        first = [fmt(voll), 1, 1, 1] if i == 0 else ["", "", "", ""]
        rp = [P, T] if i == 0 else ["", ""]
        sw = [fmt(sub_w[i])] if i < P else [""]
        rows.append(first + rp + sw + [i + 1] + [fmt(case.demand[z, p, t]) for z in range(3)])
    write_csv_text(out / "system" / "Demand_data.csv",
                   ["Voll", "Demand_Segment", "Cost_of_Demand_Curtailment_per_MW", "Max_Demand_Curtailment",
                    "Rep_Periods", "Timesteps_per_Rep_Period", "Sub_Weights", "Time_Index",
                    "Demand_MW_z1", "Demand_MW_z2", "Demand_MW_z3"], rows)
    changes.append(f"system/Demand_data.csv: {P} rep periods x {T} h from our clustered case; 1 NSE segment (Voll {voll:g}, fraction 1, max 1)")

    # Generators_variability.csv: VRE from our avail grid, the rest 1
    res = case.tables["resources"].set_index("resource_id")
    var0 = pd.read_csv(genx_dir / "system" / "Generators_variability.csv", nrows=1)
    names = [c for c in var0.columns if c != "Time_Index"]
    by_name = {res.loc[r, "x_genx_name"]: r for r in res.index}
    gix = {r: k for k, r in enumerate(case.gen.ids)}
    avail = np.asarray(case.gen.avail, float)           # (gen, P, T)
    cols = []
    for nm in names:
        r = by_name[nm]
        cols.append(avail[gix[r]].ravel() if r in gix and res.loc[r, "tech"] in ("wind", "solar_pv") else np.ones(n_t))
    write_csv_text(out / "system" / "Generators_variability.csv", ["Time_Index"] + names,
                   [[i + 1] + [fmt(c[i]) for c in cols] for i in range(n_t)])
    changes.append("system/Generators_variability.csv: VRE columns = our availability grid (rescaled, < 1e-3 zeroed); others 1")

    # Fuels_data.csv: row 0 (CO2 content) kept, prices = our phi grid
    fu0 = pd.read_csv(genx_dir / "system" / "Fuels_data.csv")
    fcols = [c for c in fu0.columns if c != "Time_Index"]
    frows = [[0] + [fmt(fu0.loc[0, c]) for c in fcols]]
    phi = {k: np.asarray(v, float).ravel() for k, v in case.phi.items()}
    for i in range(n_t):
        frows.append([i + 1] + [fmt(phi[c.lower()][i]) if c.lower() in phi else fmt(0.0) for c in fcols])
    missing = [c for c in fcols if c.lower() not in phi and c != "None"]
    if missing:
        raise SystemExit(f"fuel hubs without our prices: {missing}")
    write_csv_text(out / "system" / "Fuels_data.csv", ["Time_Index"] + fcols, frows)
    changes.append("system/Fuels_data.csv: CO2 row kept; prices = our period grid (daily values, rescaled as our LP)")

    neutralise(out, changes)

    pmap = [{"period_id": pid, "weight_blocks": float(w[p]), "sub_weight_h": float(sub_w[p]),
             "genx_time_index_first": p * T + 1, "genx_time_index_last": (p + 1) * T} for p, pid in enumerate(case.periods)]
    files = sorted(str(f.relative_to(out)) for f in out.rglob("*") if f.is_file())
    manifest = {"item": "G6-7b", "case": str(case_dir), "n_periods": P, "hours_per_period": T, "genx_example": str(genx_dir),
                "genx_commit": head or "not checked (no git metadata)", "changes": changes, "periods": pmap,
                "our_annual_load_mwh": float(np.einsum("zpt,p->", case.demand, w)),
                "files_sha256": {f: sha256(out / f) for f in files}}
    (out / "crosscheck_manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("genx_dir")
    ap.add_argument("out")
    ap.add_argument("--case", default=str(REPO / "cases" / "genx_3zone"))
    ap.add_argument("--n", type=int, default=None, help="ts.n_periods (default: the case's own, frozen N = 16)")
    ap.add_argument("--tdr", choices=("matched", "native"), default="matched",
                    help="matched: GenX reads our periods; native: GenX reduces the full year itself")
    a = ap.parse_args(argv)
    if a.tdr == "native":
        m = build_native(Path(a.genx_dir), Path(a.out), Path(a.case))
        print(f"GenX native-TDR case written to {a.out}: 8,760 h, annual load {m['annual_load_mwh']:,.0f} MWh")
        for c in m["changes"]:
            print("  -", c)
        return 0
    m = build(Path(a.genx_dir), Path(a.out), Path(a.case), a.n)
    print(f"GenX case written to {a.out}: {m['n_periods']} x {m['hours_per_period']} h, annual load {m['our_annual_load_mwh']:,.0f} MWh")
    for c in m["changes"]:
        print("  -", c)
    return 0


if __name__ == "__main__":
    sys.exit(main())
