"""G6-8: compare the GenX three-zone reference run (reports/genx-data/n16/genx_results) with our fresh solve of cases/genx_3zone.

Usage:
  PYTHONPATH=src python scripts/genx_crosscheck/compare.py [--genx DIR] [--case DIR] [--ours-out DIR]
                                                          [--csv FILE] [--md FILE]
Solves our side (with audit.build_range = on, ~5 s) unless --ours-out already holds a run, then writes one CSV row per
metric (metric, location, ours, genx, diff, tolerance, status) and a markdown table. Judging rules: docs/gates/gate-6.md
section 4 and docs/benchmarks.md "GenX cross-check (G6)". No tolerance is editable from the command line.

Layout notes (GenX results): hourly files carry header rows (Zone / Resource / Segment / AnnualSum) before t1..tN;
GenX time index t = (rank of period in periods.csv order) * 72 + hour (manifest genx_time_index_first/last); the weights in
time_weights.csv are blocks (our weight_blocks) per hour, i.e. the same as our zone_hourly.weight_hours.
Prices: GenX prices.csv is dual/omega in $/MWh; we average with the period weights (time-weighted) and, as a second
reading, with weights x demand (load-weighted); both are judged.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
GENX_DIR = REPO / "reports" / "genx-data" / "n16"
CASE_DIR = REPO / "cases" / "genx_3zone"

# tolerances (benchmarks.md "GenX cross-check (G6)"; gate-6.md section 4) -- not parameters
TOL_OBJ_REL = 1e-3
TOL_CAP_FRAC_PEAK = 0.01
TOL_PRICE_REL = 1e-2
TOL_ENERGY_FRAC_LOAD = 0.01  # [P] provisional
UNEXPLAINED_FAIL_OBJ = 0.005
ZONE_OF = {1: "ma", 2: "ct", 3: "me"}


# ----------------------------------------------------------------------------------------------------- readers
def read_genx_hourly(path: Path) -> pd.DataFrame:
    """Hourly GenX table -> DataFrame indexed by t (int 1..N), one column per resource/zone/line; header rows dropped."""
    df = pd.read_csv(path, dtype=str)
    key = df.columns[0]
    df = df[df[key].str.match(r"^t\d+$", na=False)].copy()
    df.index = df[key].str[1:].astype(int)
    out = df.drop(columns=[key]).astype(float)
    out.index.name = "t"
    return out


def read_genx_annual(path: Path) -> pd.Series:
    """AnnualSum row of a GenX hourly table (per column)."""
    df = pd.read_csv(path, dtype=str)
    row = df[df[df.columns[0]] == "AnnualSum"].iloc[0].drop(df.columns[0])
    return row.astype(float)


def read_genx_costs(path: Path) -> pd.DataFrame:
    return pd.read_csv(path).set_index("Costs")


def genx_time_map(genx_dir: Path, periods: pd.DataFrame) -> pd.DataFrame:
    """Map GenX t -> (period_id, hour-in-period) using the manifest; checks weights equal our weight_blocks."""
    man = json.loads((genx_dir / "genx_inputs" / "crosscheck_manifest.json").read_text())
    tw = pd.read_csv(genx_dir / "genx_results" / "time_weights.csv").set_index("Time")["Weight"]
    rows = []
    for p in man["periods"]:
        for t in range(p["genx_time_index_first"], p["genx_time_index_last"] + 1):
            rows.append((t, p["period_id"], t - p["genx_time_index_first"] + 1, tw.loc[t]))
    tm = pd.DataFrame(rows, columns=["t_genx", "period", "t", "weight"]).set_index("t_genx")
    wb = periods.set_index("period_id")["weight_blocks"]
    assert np.allclose(tm["weight"].values, tm["period"].map(wb).values), "GenX time weights differ from our weight_blocks"
    assert list(dict.fromkeys(tm["period"])) == list(periods["period_id"]), "period order differs"
    assert man["n_periods"] == len(periods) and man["hours_per_period"] == 72
    return tm


# ----------------------------------------------------------------------------------------------------- our side
def solve_ours(case_dir: Path, out_dir: Path, build_range: bool = True) -> None:
    from capex import run as r
    from capex.data import load_case
    case = load_case(case_dir)
    if build_range:
        case.switches["audit.build_range"] = "on"
    sv = r.solve_case(case)
    health = r.health_report(sv)
    r.write_outputs(out_dir, sv, health)


def _row(metric, location, ours, genx, tol, status=None, note=""):
    diff = None if ours is None or genx is None else ours - genx
    if status is None:
        status = "PASS" if abs(diff) <= tol else "FAIL"
    return dict(metric=metric, location=location, ours=ours, genx=genx, diff=diff, tolerance=tol, status=status, note=note)


def compare(genx_dir: Path, case_dir: Path, ours_dir: Path) -> pd.DataFrame:
    gr = genx_dir / "genx_results"
    res = pd.read_csv(case_dir / "resources.csv")
    gname = dict(zip(res["x_genx_name"], res["resource_id"]))
    periods = pd.read_csv(ours_dir / "periods.csv")
    tm = genx_time_map(genx_dir, periods)
    rows: list[dict] = []

    zh = pd.read_csv(ours_dir / "zone_hourly.csv")
    peak = zh.groupby(["period", "t"])["demand_mw"].sum().max()
    annual_load = (zh["demand_mw"] * zh["weight_hours"]).sum()
    rows.append(_row("system_peak_load_mw", "system", peak, None, 0.0, "INFO"))
    rows.append(_row("annual_load_mwh", "system", annual_load, None, 0.0, "INFO"))

    # ---- 1. objective and components
    st = pd.read_csv(gr / "status.csv")
    obj_g = float(st["Objval"].iloc[0])  # status.csv Objval is in M$ (ParameterScale 1); judged value is costs.csv cTotal in $
    costs = read_genx_costs(gr / "costs.csv")
    tot_g = float(costs.loc["cTotal", "Total"])
    ob = pd.read_csv(ours_dir / "objective.csv")
    tot_o = float(ob.loc[ob["component"] == "total", "value_usd_yr"].iloc[0])
    rows.append(_row("objective_total_usd", "system", tot_o, tot_g, TOL_OBJ_REL * tot_g,
                     note=f"rel diff {abs(tot_o - tot_g) / tot_g:.3e}; tol rel {TOL_OBJ_REL:g}; status.csv Objval (M$) = {obj_g:.6f}"))
    # components: fix = Z_inv; var+fuel = Z_var; NSE = Z_use ; our VOM split from resources.vom_usd_mwh x weighted energy
    disp = pd.read_csv(ours_dir / "dispatch.csv")
    wmap = periods.set_index("period_id")["weight_blocks"]
    disp["w"] = disp["period"].map(wmap)
    disp["e"] = disp["g_mw"].fillna(0.0) * disp["w"]
    disp["ed"] = disp["discharge_mw"].fillna(0.0) * disp["w"]
    energy_o = disp.groupby("resource")["e"].sum()
    vom = res.set_index("resource_id")["vom_usd_mwh"].fillna(0.0)
    zv = ob[ob["component"] == "Z_var"]
    z_var = float(zv["value_usd_yr"].sum())
    # our Z_var lumps fuel + VOM per resource: resources with no fuel (VRE, storage) are all VOM; fuelled ones use resources.csv vom
    nofuel = zv["fuel"].isin(["none", "storage"]) | zv["fuel"].isna()
    our_vom = float(zv[nofuel]["value_usd_yr"].sum()) + float(
        (energy_o * vom.reindex(energy_o.index).fillna(0.0)).reindex(zv[~nofuel]["id"]).sum())
    comp_o = {"cFix": float(ob.loc[ob["component"] == "Z_inv", "value_usd_yr"].sum()), "cVar": our_vom,
              "cFuel": z_var - our_vom, "cNSE": float(ob.loc[ob["component"] == "Z_use", "value_usd_yr"].sum())}
    for k, vo in comp_o.items():
        vg = float(costs.loc[k, "Total"])
        rows.append(_row(f"cost_{k}_usd", "system", vo, vg, UNEXPLAINED_FAIL_OBJ * tot_g,
                         note="reported; tolerance column = 0.5% of GenX objective (the unexplained-difference fail line)"))
    zmap = {"Zone1": "ma", "Zone2": "ct", "Zone3": "me"}
    for zc, z in zmap.items():
        ids = res.loc[res["zone"] == z, "resource_id"]
        inv_o = float(ob[(ob["component"] == "Z_inv") & ob["id"].isin(ids)]["value_usd_yr"].sum())
        rows.append(_row("cost_cFix_usd", z, inv_o, float(costs.loc["cFix", zc]), UNEXPLAINED_FAIL_OBJ * tot_g, note="reported"))

    # ---- 2. capacity per tech-zone
    cap_g = pd.read_csv(gr / "capacity.csv")
    cap_g = cap_g[cap_g["Resource"] != "Total"].set_index("Resource")["NewCap"].rename(index=gname)
    cap_o = pd.read_csv(ours_dir / "capacity.csv").set_index("resource_id")["new_mw"]
    br_path = ours_dir / "build_range.csv"
    br = pd.read_csv(br_path) if br_path.exists() else None
    nonuniq = set(br.loc[(br["measure"] == "mw") & (~br["unique"].astype(bool)), "tech"]) if br is not None else set()
    tol_cap = TOL_CAP_FRAC_PEAK * peak
    tech_of = res.set_index("resource_id")["tech"]
    for rid in res["resource_id"]:
        o, g = float(cap_o.get(rid, np.nan)), float(cap_g.get(rid, np.nan))
        tech = tech_of[rid]
        status = None
        note = ""
        if tech in nonuniq:
            lo = float(br[(br["tech"] == tech) & (br["measure"] == "mw")]["x_min"].iloc[0])
            hi = float(br[(br["tech"] == tech) & (br["measure"] == "mw")]["x_max"].iloc[0])
            gtot = float(sum(cap_g[r] for r in res.loc[res["tech"] == tech, "resource_id"]))
            status = "PASS" if lo - tol_cap <= gtot <= hi + tol_cap else "FAIL"
            note = f"non-unique tech: GenX tech total {gtot:.3f} vs our build range [{lo:.3f}, {hi:.3f}]"
        rows.append(_row("capacity_new_mw", rid, o, g, tol_cap, status, note))
    if br is not None:
        for _, b in br[br["measure"] == "mw"].iterrows():
            gtot = float(sum(cap_g[r] for r in res.loc[res["tech"] == b["tech"], "resource_id"]))
            rows.append(_row("capacity_tech_total_in_our_build_range_mw", b["tech"], float(b["x_star"]), gtot, tol_cap,
                             "PASS" if b["x_min"] - tol_cap <= gtot <= b["x_max"] + tol_cap else "FAIL",
                             f"range [{b['x_min']:.3f}, {b['x_max']:.3f}] unique={bool(b['unique'])}"))
    rows.append(_row("capacity_new_mw", "system_total", float(cap_o.sum()), float(cap_g.sum()), tol_cap))

    # ---- 3. energy by tech-zone (weighted annual MWh)
    pw = read_genx_annual(gr / "power.csv").drop(["Total"]).rename(index=gname)
    # storage net energy: ours discharge - charge; GenX power.csv is discharge only, charge.csv is charging
    ch_g = read_genx_annual(gr / "charge.csv").drop(["Total"]).rename(index=gname)
    tol_e = TOL_ENERGY_FRAC_LOAD * annual_load
    for rid in res["resource_id"]:
        is_bat = tech_of[rid] == "battery"
        eo = float(energy_o.get(rid, 0.0))
        if is_bat:
            eo = float(disp[disp["resource"] == rid]["ed"].sum())
        rows.append(_row("energy_mwh[P]", rid, eo, float(pw[rid]), tol_e))
    rows.append(_row("energy_mwh[P]", "system_total", float(sum(energy_o.get(r, 0.0) for r in res["resource_id"])), float(pw.sum()), tol_e))
    for rid in ch_g.index:
        eo = float((disp[disp["resource"] == rid]["charge_mw"].fillna(0.0) * disp[disp["resource"] == rid]["w"]).sum())
        rows.append(_row("charge_mwh", rid, eo, float(ch_g[rid]), tol_e, note="reported (batteries not built)"))

    # ---- 4. annual mean zonal price
    pg = read_genx_hourly(gr / "prices.csv")
    pg.columns = [ZONE_OF[int(float(c))] for c in pg.columns]
    pg["period"], pg["t"], pg["w"] = tm["period"], tm["t"], tm["weight"]
    zh["w"] = zh["weight_hours"]
    hourly_cmp = []
    for z in ("ma", "ct", "me"):
        a = zh[zh["zone"] == z].set_index(["period", "t"])
        g = pg.set_index(["period", "t"])
        w = a["w"]
        po, pgz = a["lmp_usd_mwh"], g[z].reindex(a.index)
        dem = a["demand_mw"]
        for name, ww in (("time_weighted", w), ("load_weighted", w * dem)):
            mo, mg = float((po * ww).sum() / ww.sum()), float((pgz * ww).sum() / ww.sum())
            rows.append(_row(f"mean_price_{name}_usd_mwh", z, mo, mg, TOL_PRICE_REL * abs(mg),
                             note=f"rel diff {abs(mo - mg) / abs(mg):.3e}; tol rel {TOL_PRICE_REL:g}"))
        d = (po - pgz).abs()
        hourly_cmp.append((z, int((d > 1e-6 * max(1.0, abs(pgz).mean())).sum()), len(d), float(d.max())))
    for z, nbad, n, dmax in hourly_cmp:
        rows.append(_row("hourly_price_mismatch_hours", z, float(nbad), 0.0, 0.0, "INFO",
                         f"{nbad} of {n} hours with |diff| > 1e-6 relative; max |diff| = {dmax:.3e} $/MWh"))

    # ---- 5. NSE and flows (reported)
    nse = read_genx_hourly(gr / "nse.csv")
    nse = nse[[c for c in nse.columns if c != "Total"]]
    nse.columns = [ZONE_OF[int(float(c))] for c in ["1", "2", "3"]][: nse.shape[1]]
    nse["w"] = tm["weight"]
    zh["uw"] = zh["unserved_mw"] * zh["w"]
    for z in ("ma", "ct", "me"):
        gz = float((nse[z] * nse["w"]).sum())
        oz = float(zh.loc[zh["zone"] == z, "uw"].sum())
        rows.append(_row("nse_mwh", z, oz, gz, tol_e, note="tolerance = 1% of annual load [P]"))
    fl = pd.read_csv(ours_dir / "flows.csv")
    fl["w"] = fl["period"].map(wmap)
    fg = read_genx_hourly(gr / "flow.csv")
    links = pd.read_csv(case_dir / "links.csv")["link_id"].tolist()
    for i, lk in enumerate(links, start=1):
        fo = float((fl[fl["link"] == lk]["flow_mw"] * fl[fl["link"] == lk]["w"]).sum())
        fgv = float((fg[str(i)] * tm["weight"]).sum())
        rows.append(_row("net_flow_mwh", lk, fo, fgv, tol_e, note="reported, tolerance 1% annual load; sign: GenX line i = our link i"))
    return pd.DataFrame(rows)


def to_markdown(df: pd.DataFrame) -> str:
    def f(x):
        return "" if x is None or (isinstance(x, float) and np.isnan(x)) else (f"{x:.6g}" if isinstance(x, float) else str(x))
    lines = ["| metric | location | ours | genx | diff | tolerance | status | note |", "|---|---|---|---|---|---|---|---|"]
    for r in df.itertuples():
        lines.append(f"| {r.metric} | {r.location} | {f(r.ours)} | {f(r.genx)} | {f(r.diff)} | {f(r.tolerance)} | {r.status} | {r.note} |")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--genx", type=Path, default=GENX_DIR)
    ap.add_argument("--case", type=Path, default=CASE_DIR)
    ap.add_argument("--ours-out", type=Path, default=None, help="existing run dir (else solved into a temp dir)")
    ap.add_argument("--csv", type=Path, default=GENX_DIR / "comparison.csv")
    ap.add_argument("--md", type=Path, default=None)
    a = ap.parse_args()
    ours = a.ours_out
    if ours is None or not (ours / "zone_hourly.csv").exists():
        import tempfile
        ours = ours or Path(tempfile.mkdtemp(prefix="genx_ours_"))
        solve_ours(a.case, ours)
    df = compare(a.genx, a.case, ours)
    df.to_csv(a.csv, index=False)
    md = to_markdown(df)
    if a.md:
        a.md.write_text(md + "\n")
    print(md)
    n_fail = int((df["status"] == "FAIL").sum())
    print(f"\nFAIL rows: {n_fail}; PASS rows: {int((df['status'] == 'PASS').sum())}; INFO rows: {int((df['status'] == 'INFO').sum())}")
    return 1 if n_fail else 0


if __name__ == "__main__":
    raise SystemExit(main())
