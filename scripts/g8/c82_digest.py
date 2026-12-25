"""G8-8 part B digest: the small numbers the C8-2 judge needs from one `capex run` output folder of a multi-year case.

  python scripts/g8/c82_digest.py RUN_DIR --case CASE --out FILE.json

Read-only on the run folder and on cases/CASE (resource types, VOLL). Written in the Actions job that solved the run, before
the bulk tables (dispatch, duals) are dropped. Nothing is filled in: a table that is missing is recorded as missing.
Contents: run.json fields, `pv_cost_by_year` rows, every build row, new capacity alive per year by tech, unserved energy per
year [MWh/yr], energy and variable cost per year by tech (so MC = Z_var / energy), health rows that are not `pass`, the period table.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
RUN_KEYS = ("run_id", "case_id", "formulation_version", "solver_version", "solver_options", "status", "valid", "rows", "cols", "nnz",
            "solve_time_s", "stage_s", "stage_rss_mb", "iterations", "crossover_ran", "z_total_usd_yr", "z0_usd_yr", "health",
            "git_commit", "machine", "packages")


def read(run: Path, name: str) -> pd.DataFrame | None:
    path = run / f"{name}.csv"
    return pd.read_csv(path) if path.exists() else None


def digest(run: Path, case: str) -> dict:
    cfg = yaml.safe_load((REPO / "cases" / case / "case.yaml").read_text())
    res_file = (REPO / "cases" / case / cfg["tables"]["resources"]["file"]).resolve()
    res = pd.read_csv(res_file).set_index("resource_id")
    out: dict = {"case": case, "voll_usd_mwh": float(cfg["voll_usd_mwh"]), "years": cfg["switches"]["my.years"],
                 "tail_years": cfg["switches"]["my.tail_years"], "missing": []}
    rj = json.loads((run / "run.json").read_text())
    out["run"] = {k: rj.get(k) for k in RUN_KEYS}
    record = run.parent / f"{run.name}.record.json"
    if record.exists():
        rec = json.loads(record.read_text())
        out["record"] = {k: rec.get(k) for k in ("median_wall_s", "median_solve_s", "peak_rss_mb", "returncode", "switches", "options")}

    pv = read(run, "pv_cost_by_year")
    out["pv_cost_by_year"] = pv.to_dict("records") if pv is not None else out["missing"].append("pv_cost_by_year")

    builds = read(run, "builds")
    if builds is None:
        out["missing"].append("builds")
    else:
        builds["type"] = builds["resource_id"].map(res["type"])
        cols = ["resource_id", "vintage", "column", "zone", "tech", "type", "x", "x_max", "status", "ann_usd", "fom_usd", "c_pv_usd",
                "pv_rent_usd", "zero_profit_gap_rel"]
        out["builds"] = builds[cols].to_dict("records")

    cap = read(run, "capacity_by_year")
    if cap is None:
        out["missing"].append("capacity_by_year")
    else:
        cap = cap.assign(tech=cap["resource_id"].map(res["tech"]), type=cap["resource_id"].map(res["type"]),
                         status=cap["resource_id"].map(res["status"]))
        new = cap[cap["status"] == "candidate"].groupby(["year", "column", "tech", "type"], as_index=False)[["new", "total"]].sum()
        out["new_alive"] = new.to_dict("records")

    zh = read(run, "zone_hourly")
    if zh is None:
        out["missing"].append("zone_hourly")
    else:
        zh = zh.assign(use=zh["unserved_mw"] * zh["weight_hours"], dem=zh["demand_mw"] * zh["weight_hours"],
                       hrs=(zh["unserved_mw"] > 1e-6) * zh["weight_hours"])
        g = zh.groupby("year")[["use", "dem", "hrs", "weight_hours"]].sum()
        out["use_by_year"] = [{"year": int(y), "use_mwh": float(r.use), "demand_mwh": float(r.dem), "use_zone_hours": float(r.hrs),
                               "weight_hours": float(r.weight_hours)} for y, r in g.iterrows()]
        peak = zh.groupby(["year", "period", "t"])["demand_mw"].sum().groupby("year").max()
        out["peak_load_mw"] = {int(y): float(v) for y, v in peak.items()}

    disp, obj = read(run, "dispatch"), read(run, "objective")
    if disp is None or obj is None or zh is None:
        out["missing"].append("dispatch/objective")
    else:
        w = zh.drop_duplicates(["year", "period", "t"]).set_index(["year", "period", "t"])["weight_hours"]
        d = disp[disp["g_mw"].notna()]
        keys = pd.MultiIndex.from_frame(d[["year", "period", "t"]])
        e = (d["g_mw"].to_numpy() * w.reindex(keys).to_numpy())
        energy = pd.Series(e, index=pd.MultiIndex.from_arrays([d["year"].to_numpy(), d["resource"].map(res["tech"]).to_numpy()],
                                                               names=["year", "tech"])).groupby(level=[0, 1]).sum()
        zvar = obj[obj["component"] == "Z_var"].assign(tech=lambda t: t["id"].map(res["tech"]))
        zvar = zvar[zvar["tech"].notna()].groupby(["year", "tech"])["value_usd_yr"].sum()
        # candidates only, so MC of a tech is not mixed with existing units of the same tech name
        cand = set(res.index[res["status"] == "candidate"])
        dc = d[d["resource"].isin(cand)]
        kc = pd.MultiIndex.from_frame(dc[["year", "period", "t"]])
        ec = pd.Series(dc["g_mw"].to_numpy() * w.reindex(kc).to_numpy(),
                       index=pd.MultiIndex.from_arrays([dc["year"].to_numpy(), dc["resource"].map(res["tech"]).to_numpy()],
                                                       names=["year", "tech"])).groupby(level=[0, 1]).sum()
        zc = obj[(obj["component"] == "Z_var") & obj["id"].isin(cand)].assign(tech=lambda t: t["id"].map(res["tech"]))
        zc = zc.groupby(["year", "tech"])["value_usd_yr"].sum()
        rows = []
        for (y, tech), en in energy.items():
            rows.append({"year": int(y), "tech": tech, "energy_mwh": float(en), "zvar_usd_yr": float(zvar.get((y, tech), 0.0)),
                         "cand_energy_mwh": float(ec.get((y, tech), 0.0)), "cand_zvar_usd_yr": float(zc.get((y, tech), 0.0))})
        out["energy_by_tech"] = rows

    health = read(run, "health")
    if health is None:
        out["missing"].append("health")
    else:
        out["health_counts"] = {str(k): int(v) for k, v in health["status"].value_counts().items()}
        out["health_not_pass"] = health[~health["status"].isin(["pass", "skipped"])].to_dict("records")
        out["health_unexplained"] = health[health["check_id"].astype(str).str.contains("unexplained|price_setter", case=False)].to_dict("records")
    for name in ("periods", "periods_by_year", "build_cert_summary", "ts_fit"):
        t = read(run, name)
        if t is not None and len(t) <= 400:
            out[name] = json.loads(t.to_json(orient="records"))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("run", type=Path)
    ap.add_argument("--case", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    d = digest(a.run, a.case)
    a.out.write_text(json.dumps(d, indent=1, default=str))
    print(f"digest {a.out}: {a.out.stat().st_size / 1024:.0f} KiB; missing {d['missing']}; Z {d['run'].get('z_total_usd_yr')}; "
          f"health {d['run'].get('health')}; use {d.get('use_by_year')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
