"""G8-9: judge of the GenX multi-stage three-zone cross-check (docs/gates/gate-8.md section 6; docs/benchmarks.md rows G6, G8 (d)).

Usage:
  PYTHONPATH=src python scripts/g8/g89_genx_ms_judge.py --variant growth|example [--out DIR] [--genx-root DIR]

Reads the committed GenX results (reports/genx-data/multistage/[growth_]{myopic,perfect}/, written by genx-multistage.yml) and
solves our side fresh (perfect-foresight LP, myopic chain, evaluation LPs; seconds each). Writes comparison.csv (one row per
metric), verdict.md and summary.json into reports/genx-data/multistage/judge/<variant>/. Exit 1 if any judged row fails,
2 if our case does not load (the plain example needs my.ts / load_hourly_by_year of G8-6).

Judged (tolerances are constants below, not parameters):
  A  myopic, per stage: objective rel 1e-3; capacity per tech-zone <= 1 % of the stage peak load; mean zonal price rel 1e-2
     (time-weighted and load-weighted); energy by tech-zone <= 1 % of the stage load.
     Stage objective map (conventions.md row 8): Z_GenX,p = Z_ours(W_p) / omega_p + sum_{v<p} FOM x^_v  (FOM from GenX's inputs).
  B  perfect: our Z_PF inside GenX's final DDP [LB, UB] widened by rel 1e-6; GenX's gap <= 1e-4. Capacity, price and energy by
     stage are REPORTED with the myopic tolerances as the "needs an explanation" line (status ok / DIFF, never FAIL).
  C  cross-evaluation, one cost basis = our perfect-foresight case (GenX uses two cost tables, conventions.md row 8):
     C1 GenX's DDP builds fixed in our PF LP: 0 <= Z(x_DDP) - Z* <= 1e-3 Z*;
     C2 GenX's myopic builds vs our myopic builds, both fixed in the same LP: |Z(x_GenX,my) - Z(x_ours,my)| <= 1e-3 Z
        (on the PF case basis and on the myopic twin's basis);
     C3 regret: |R_ours - R_GenX| <= 1e-3 Z_PF + (UB - LB), R_ours = Z(x_ours,my) - Z*, R_GenX = Z(x_GenX,my) - Z(x_GenX,DDP);
     C4 objective effect of all build differences <= 0.5 % (the "unexplained" fail line).
  P  preconditions: GenX pin, tolerance and Can_Retire of the run; stage demand GenX = ours; omega_p = DF_p x OPEXMULT_p;
     fixed columns hold the fixed values; our health checks have no fail.
Diagnostic (reported, section D): our stage LP on GenX's own history (earlier vintages fixed at GenX's myopic builds), with our
per-vintage duration rows and with GenX's rule (bounds on total capacity); GenX's final forward pass total rebuilt from its stage
costs vs our evaluation of the same builds; where a price differs at equal capacity, the dual interval of that zone-hour in
our LP (one-sided derivatives): a GenX price inside it is another optimal dual, i.e. the price is not unique.

This file imports the model as a library; the only model function it relies on for fixing builds is
`multiyear.foresight.evaluation_case` / `window_case`, and row P checks the solved columns against the fixed values itself.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[2]
GENX_ROOT = REPO / "reports" / "genx-data" / "multistage"
VARIANTS = {"growth": ("genx_3zone_ms_growth", "growth_"), "example": ("genx_3zone_ms", "")}

# tolerances: gate-8.md section 6, benchmarks.md G8 (d) -- not parameters
TOL_OBJ_REL = 1e-3
TOL_CAP_FRAC_PEAK = 0.01
TOL_PRICE_REL = 1e-2
TOL_ENERGY_FRAC_LOAD = 0.01
TOL_BRACKET_WIDEN = 1e-6
TOL_DDP_GAP = 1e-4
TOL_XEVAL_REL = 1e-3
TOL_REGRET_REL = 1e-3
UNEXPLAINED_FAIL_OBJ = 0.005
TOL_NEG = 1e-7            # Z(x fixed) >= Z* - 1e-7 Z*  (an LP optimum cannot be beaten by a fixed point)
TOL_FIX_MW = 1e-6
TOL_DEMAND_MW = 1e-6
PRICE_DELTA_MW = 0.01      # demand step of the one-sided price derivatives (section D)
MAX_INTERVAL_HOURS = 12    # the interval diagnostic is run for at most this many zone-hours per stage
GENX_COMMIT = "c1000b9ce47d9c2bb616bf6914b7664f1bced6d0"
BLOCKS = ("x", "xP", "xE")


# ------------------------------------------------------------------------------------------------- GenX readers
def _annual(path: Path) -> pd.Series:
    df = pd.read_csv(path, dtype=str)
    return df[df[df.columns[0]] == "AnnualSum"].iloc[0].drop(df.columns[0]).astype(float)


def _meta(path: Path) -> dict:
    return {k: float(v) for k, v in (line.split() for line in path.read_text().splitlines() if line.strip())}


class GenxRun:
    """One GenX multi-stage run directory (myopic or perfect)."""

    def __init__(self, root: Path, gname: dict[str, str]):
        self.root, self.gname = root, gname
        self.man = json.loads((root / "genx_inputs" / "crosscheck_manifest.json").read_text())
        self.years = [int(y) for y in self.man["years"]]
        self.lengths = [float(x) for x in self.man["stage_lengths"]]
        self.wacc = float(self.man["wacc"])
        rows = []
        hpp = int(self.man["hours_per_period"])     # GenX t = (rank of the period in the manifest order) x hours + hour;
        for k, p in enumerate(self.man["periods"]):  # row P stage_demand_max_abs_diff_mw checks this map hour by hour
            rows += [(k * hpp + h, p["period_id"], h) for h in range(1, hpp + 1)]
        self.tmap = pd.DataFrame(rows, columns=["t_genx", "period", "t"]).set_index("t_genx")

    def multiplier(self, p: int) -> tuple[float, float]:
        """(DF_p, OPEXMULT_p) from the settings, computed here (conventions.md rows 2-3)."""
        df = (1 + self.wacc) ** -sum(self.lengths[:p - 1])
        return df, sum((1 + self.wacc) ** -(l - 1) for l in range(1, int(self.lengths[p - 1]) + 1))

    def stage(self, p: int) -> dict:
        d = self.root / "genx_results" / f"results_p{p}"
        cap = pd.read_csv(d / "capacity.csv")
        cap = cap[cap["Resource"] != "Total"].assign(rid=lambda f: f["Resource"].map(self.gname)).set_index("rid")
        cols = ["NewCap", "EndCap", "RetCap", "NewEnergyCap", "EndEnergyCap"]
        duals = pd.read_csv(d / "power_balance_duals.csv").set_index("t")
        inp = self.root / "genx_inputs" / f"inputs_p{p}"
        fom = pd.concat([pd.read_csv(inp / "resources" / f) for f in ("Thermal.csv", "Vre.csv", "Storage.csv")], ignore_index=True)
        fom = fom.assign(rid=fom["Resource"].map(self.gname)).set_index("rid")
        dem = pd.read_csv(inp / "system" / "Demand_data.csv")
        dem = dem[["Time_Index"] + [c for c in dem.columns if c.startswith("Demand_MW_z")]].dropna().set_index("Time_Index")
        return {"costs": pd.read_csv(d / "costs.csv").set_index("Costs")["Total"].astype(float),
                "cap": cap[cols].astype(float), "zone": cap["Zone"].astype(float).astype(int),
                "power": _annual(d / "power.csv").drop("Total").rename(index=self.gname),
                "charge": _annual(d / "charge.csv").drop("Total").rename(index=self.gname),
                "duals": duals, "meta": _meta(d / "power_balance_duals_meta.txt"),
                "fom_mw": fom["Fixed_OM_Cost_per_MWyr"].astype(float),
                "fom_mwh": fom.get("Fixed_OM_Cost_per_MWhyr", pd.Series(dtype=float)).astype(float).fillna(0.0),
                "demand": dem, "nse": _annual(d / "nse.csv")}

    def bounds(self) -> pd.Series:
        st = pd.read_csv(self.root / "genx_results" / "stats_multi_stage.csv")
        last = st.iloc[-1]
        return pd.Series({"lb": float(last["Lower_Bound"]) * 1e6, "ub": float(last["Upper_Bound"]) * 1e6,
                          "gap": float(last["Relative_Gap"]), "iterations": float(last["Iteration_Number"])})


# ------------------------------------------------------------------------------------------------- our side
def our_year(tables: dict[str, pd.DataFrame], year: int) -> dict:
    """Stage metrics of one model year from the multi-year output tables of one LP."""
    zh = tables["zone_hourly"]
    zh = zh[zh["year"] == year]
    w = zh.drop_duplicates(["period", "t"]).set_index(["period", "t"])["weight_hours"]
    d = tables["dispatch"]
    d = d[d["year"] == year].join(w.rename("w"), on=["period", "t"])
    energy = (d["g_mw"].fillna(0.0) * d["w"]).groupby(d["resource"]).sum()
    dis = (d["discharge_mw"].fillna(0.0) * d["w"]).groupby(d["resource"]).sum()
    is_st = d.groupby("resource")["discharge_mw"].apply(lambda s: s.notna().any())
    cby = tables["capacity_by_year"]
    cby = cby[cby["year"] == year]
    mw = cby[cby["column"].isin(["x", "xP"])].set_index("resource_id")["total"]
    return {"peak": float(zh.groupby(["period", "t"])["demand_mw"].sum().max()),
            "load": float((zh["demand_mw"] * zh["weight_hours"]).sum()),
            "energy": energy.where(~is_st, dis),
            "charge": (d["charge_mw"].fillna(0.0) * d["w"]).groupby(d["resource"]).sum(),
            "mw": mw, "mwh": cby[cby["column"] == "xE"].set_index("resource_id")["total"],
            "zh": zh.set_index(["zone", "period", "t"]), "use": float((zh["unserved_mw"] * zh["weight_hours"]).sum())}


def solve(case):
    from capex import run
    return run.solve_case(case)


def fails(health) -> int:
    return int((health.checks["status"] == "fail").sum())


def xhat_from_genx(case, gx: GenxRun) -> dict[str, np.ndarray]:
    """GenX NewCap / NewEnergyCap by stage as our build columns (resource, vintage)."""
    my = case.my
    out = {}
    for name in BLOCKS:
        b = my.builds[name]
        arr = np.zeros(b.xmax.shape)
        for j, year in enumerate(my.cfg.years):
            cap = gx.stage(gx.years.index(year) + 1)["cap"]
            col = "NewEnergyCap" if name == "xE" else "NewCap"
            arr[:, my.vintages.index(year)] = [max(float(cap.loc[r, col]), 0.0) if c else 0.0 for r, c in zip(b.ids, b.candidate)]
        out[name] = arr
    return out


def duration_clips(case, xhat: dict[str, np.ndarray]) -> tuple[list[str], float]:
    """Our LP has the duration rows per vintage (formulation 7.0.3: `st_dur_lo/hi[r,v]`), GenX on a stage's total capacity.
    A GenX build path can therefore be infeasible in our LP. Returns the vintages outside our rows and the MWh outside."""
    st = case.my.cases[0].storage
    assert tuple(st.ids) == tuple(case.my.builds["xE"].ids)
    lo, hi = np.nan_to_num(st.dur_lo, nan=0.0)[:, None] * xhat["xP"], np.nan_to_num(st.dur_hi, nan=np.inf)[:, None] * xhat["xP"]
    xe = np.clip(xhat["xE"], lo, hi)
    notes = [f"{st.ids[i]} vintage {case.my.vintages[j]}: xE {xhat['xE'][i, j]:.3f} MWh with xP {xhat['xP'][i, j]:.3f} MW"
             for i, j in zip(*np.nonzero(np.abs(xe - xhat["xE"]) > 1e-9))]
    return notes, float(np.abs(xe - xhat["xE"]).sum())


def total_duration_violation(case, xp: np.ndarray, xe: np.ndarray) -> float:
    """Largest violation (MWh) of dur_lo x P <= E <= dur_hi x P on the cumulative capacity of every model year (GenX's rule;
    no retirement in these cases, so cumulative = total)."""
    st = case.my.cases[0].storage
    p, e = np.cumsum(np.nan_to_num(xp), axis=1), np.cumsum(np.nan_to_num(xe), axis=1)
    lo, hi = np.nan_to_num(st.dur_lo, nan=0.0)[:, None] * p, np.nan_to_num(st.dur_hi, nan=np.inf)[:, None] * p
    return float(max((lo - e).max(), (e - hi).max(), 0.0)) + 0.0


def no_duration(case):
    """The same case without the per-vintage duration rows (bounds blank -> rows omitted, formulation section 2 `st_dur`)."""
    def strip(st):
        return replace(st, dur_lo=np.full(st.dur_lo.shape, np.nan), dur_hi=np.full(st.dur_hi.shape, np.nan))
    my = replace(case.my, cases=tuple(replace(c, storage=strip(c.storage)) for c in case.my.cases))
    return replace(case, storage=strip(case.storage), my=my)


def evaluate(case, xhat: dict[str, np.ndarray]):
    """Our LP of `case` with every build column fixed at xhat -> (Z, max |column - xhat|, health fails, tables)."""
    from capex.multiyear.audit import evaluation_report
    from capex.multiyear.foresight import evaluation_case
    sv = solve(evaluation_case(case, xhat))
    dev = max(float(np.abs(sv.var(n) - np.where(case.my.builds[n].candidate[:, None], xhat[n], sv.var(n))).max()) for n in BLOCKS)
    rep = evaluation_report(sv)
    return sv.z_total, dev, fails(rep), rep.audit.tables


# ------------------------------------------------------------------------------------------------- rows
class Rows:
    def __init__(self, case: str):
        self.case, self.rows = case, []

    def add(self, mode, section, metric, stage, location, ours, genx, tol, status=None, note="", judged=True, diff=None):
        if diff is None:
            diff = None if ours is None or genx is None else ours - genx
        if status is None:
            good = abs(diff) <= tol
            status = ("PASS" if good else "FAIL") if judged else ("ok" if good else "DIFF")
        self.rows.append(dict(case=self.case, mode=mode, section=section, metric=metric, stage=stage, location=location,
                              ours=ours, genx=genx, diff=diff, tolerance=tol, status=status, note=note))

    def frame(self) -> pd.DataFrame:
        return pd.DataFrame(self.rows)


def compare_stage(rows: Rows, mode: str, section: str, p: int, year: int, o: dict, g: dict, gx: GenxRun, mult: float,
                  zone_of: dict[int, str], judged: bool) -> dict:
    """Capacity, energy and price rows of one stage (Gate 6 metric code, per stage). Returns the price sums per zone (for the
    present-value mean over stages), the hours whose price differs and the largest build difference."""
    tol_cap, tol_e = TOL_CAP_FRAC_PEAK * o["peak"], TOL_ENERGY_FRAC_LOAD * o["load"]
    rows.add(mode, section, "stage_peak_load_mw", p, "system", o["peak"], float(g["demand"].sum(axis=1).max()), TOL_DEMAND_MW, note="info", status="INFO")
    for rid in g["cap"].index:
        rows.add(mode, section, "capacity_end_mw", p, rid, float(o["mw"].get(rid, 0.0)), float(g["cap"].loc[rid, "EndCap"]), tol_cap,
                 judged=judged, note="tol = 1 % of stage peak load")
    for rid in g["cap"].index[g["cap"]["EndEnergyCap"].abs() + g["cap"].index.map(lambda r: abs(o["mwh"].get(r, 0.0))) > 0]:
        rows.add(mode, section, "capacity_end_mwh", p, rid, float(o["mwh"].get(rid, 0.0)), float(g["cap"].loc[rid, "EndEnergyCap"]),
                 tol_cap, judged=False, note="reported (MWh against 1 % of peak MW x 1 h)")
    for rid in g["cap"].index:
        rows.add(mode, section, "energy_mwh", p, rid, float(o["energy"].get(rid, 0.0)), float(g["power"][rid]), tol_e, judged=judged,
                 note="tol = 1 % of stage load; storage = discharge")
    rows.add(mode, section, "energy_mwh", p, "system_total", float(o["energy"].sum()), float(g["power"].sum()), tol_e, judged=judged)
    rows.add(mode, section, "unserved_mwh", p, "system", o["use"], float(g["nse"].drop("Total", errors="ignore").sum()), tol_e, judged=False,
             note="reported")
    du = g["duals"].join(gx.tmap)
    out = {"sums": {}, "mismatch": [], "build_diff": float(max(
        max(abs(float(o["mw"].get(r, 0.0)) - float(g["cap"].loc[r, "EndCap"])) for r in g["cap"].index),
        max(abs(float(o["mwh"].get(r, 0.0)) - float(g["cap"].loc[r, "EndEnergyCap"])) for r in g["cap"].index)))}
    for zi, z in zone_of.items():
        price_g = (du[f"dual_z{zi}"] * 1000.0 / (du["omega"] * mult)).to_numpy()
        key = pd.MultiIndex.from_arrays([[z] * len(du), du["period"], du["t"]])
        a = o["zh"].reindex(key)
        w, dem, po = a["weight_hours"].to_numpy(), a["demand_mw"].to_numpy(), a["lmp_usd_mwh"].to_numpy()
        assert np.allclose(w, du["omega"].to_numpy()), "GenX hour weights differ from ours"
        for name, ww in (("time_weighted", w), ("load_weighted", w * dem)):
            mo, mg = float((po * ww).sum() / ww.sum()), float((price_g * ww).sum() / ww.sum())
            out["sums"][(name, z)] = (float((po * ww).sum()), float((price_g * ww).sum()), float(ww.sum()))
            rows.add(mode, section, f"mean_price_{name}_usd_mwh", p, z, mo, mg, TOL_PRICE_REL * abs(mg), judged=judged,
                     note=f"rel diff {abs(mo - mg) / abs(mg):.3e}; tol rel {TOL_PRICE_REL:g}")
        dd = np.abs(po - price_g)
        off = dd > 1e-6 * max(1.0, np.abs(price_g).mean())
        rows.add(mode, section, "hourly_price_mismatch_hours", p, z, float(off.sum()), 0.0, 0.0,
                 status="INFO", note=f"of {len(dd)} model hours; max |diff| {dd.max():.3e} $/MWh")
        out["mismatch"] += [(z, du["period"].iloc[i], int(du["t"].iloc[i]), float(po[i]), float(price_g[i]), float(w[i])) for i in np.flatnonzero(off)]
    return out


def price_intervals(rows: Rows, mode: str, p: int, case, z_lp: float, omega: float, k: int, mismatch: list, what: str) -> None:
    """Section D, for a stage whose price differs from GenX's in some hours although the capacities are the same: the price of a
    zone-hour is a subgradient of the LP cost in that hour's demand, so every optimal dual lies in [left, right derivative]. Both
    are measured here by two solves of `case` (model year position k = the stage) with the demand of that zone-hour moved by
    -/+ PRICE_DELTA_MW; a GenX price inside the interval is another optimal dual of the same LP (non-unique price), outside it is
    a real difference."""
    my = case.my
    for z, period, t, po, pg, weight in mismatch:
        zi, pi = case.zones.index(z), case.periods.index(period)
        v = []
        for sign in (-1.0, 1.0):
            dem = my.cases[k].demand.copy()
            dem[zi, pi, t - 1] += sign * PRICE_DELTA_MW
            cases = tuple(replace(c, demand=dem) if i == k else c for i, c in enumerate(my.cases))
            v.append(solve(replace(case, my=replace(my, cases=cases))).z_lp)
        lo, hi = (z_lp - v[0]) / (omega * PRICE_DELTA_MW * weight), (v[1] - z_lp) / (omega * PRICE_DELTA_MW * weight)
        slack = 1e-4 * max(1.0, abs(pg))
        inside = lo - slack <= pg <= hi + slack and lo - slack <= po <= hi + slack
        rows.add(mode, "D", "hourly_price_inside_our_dual_interval", p, f"{z}:{period}:{t}", po, pg, hi - lo, judged=False,
                 status="ok" if inside else "DIFF",
                 note=f"{what}: price interval of this zone-hour [{lo:.4f}, {hi:.4f}] $/MWh (one-sided derivatives, demand -/+ {PRICE_DELTA_MW} MW); "
                      + ("both prices are optimal duals: the price is not unique" if inside else "a price outside the interval is a real difference"))


def stage_dispatch_prices(rows: Rows, case_pf, gx: GenxRun, xg: dict[str, np.ndarray], zone_of: dict[int, str]) -> None:
    """Section D, perfect mode, run when a reported stage price is outside the tolerance. GenX's DDP stage-p prices are duals of
    the stage-p problem (conventions.md row 11), not of the one perfect-foresight LP. Whatever the cuts are, they must be optimal
    duals of the stage-p DISPATCH at GenX's own capacity (with capacity through stage p fixed, the stage does not see the
    future). Our counterpart: the one-year LP of stage p with every vintage up to p fixed at GenX's DDP builds. Its prices are
    compared with GenX's; hours that still differ get the dual-interval test."""
    from capex import run
    from capex.audit import report
    from capex.multiyear.audit import year_view
    from capex.multiyear.foresight import Window, window_case
    my = no_duration(case_pf).my if duration_clips(case_pf, xg)[0] else case_pf.my
    base = replace(case_pf, my=my)
    n = len(my.cfg.years)
    for p, year in enumerate(my.cfg.years, start=1):
        g = gx.stage(p)
        df, opx = gx.multiplier(p)
        carried = {b: np.where(np.arange(len(my.vintages))[None, :] < p, xg[b], np.nan) for b in BLOCKS}
        stage = window_case(base, Window(p, p - 1, p - 1, my.cfg.years[p - 1:p], p == n), carried)
        sv = solve(stage)
        view = year_view(sv, 0)
        zh = run.output_tables(view, report.HealthReport(checks=pd.DataFrame(), audit=report.run_audit(view, whole_lp=False)))["zone_hourly"]
        zh = zh.set_index(["zone", "period", "t"])
        du, mismatch = g["duals"].join(gx.tmap), []
        for zi, z in zone_of.items():
            pg = (du[f"dual_z{zi}"] * 1000.0 / (du["omega"] * df * opx)).to_numpy()
            a = zh.reindex(pd.MultiIndex.from_arrays([[z] * len(du), du["period"], du["t"]]))
            w, po = a["weight_hours"].to_numpy(), a["lmp_usd_mwh"].to_numpy()
            mo, mg = float((po * w).sum() / w.sum()), float((pg * w).sum() / w.sum())
            off = np.abs(po - pg) > 1e-6 * max(1.0, np.abs(pg).mean())
            rows.add("perfect", "D", "dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh", p, z, mo, mg, TOL_PRICE_REL * abs(mg), status="INFO",
                     note=f"rel diff {abs(mo - mg) / abs(mg):.3e}; ours = price of our one-year LP of {year} with all capacity fixed at GenX's "
                          f"DDP builds; {int(off.sum())} of {len(off)} hours differ")
            mismatch += [(z, du["period"].iloc[i], int(du["t"].iloc[i]), float(po[i]), float(pg[i]), float(w[i])) for i in np.flatnonzero(off)]
        if 0 < len(mismatch) <= 2 * MAX_INTERVAL_HOURS:
            price_intervals(rows, "perfect", p, stage, sv.z_lp, float(my.omega[p - 1]), 0, mismatch, f"our dispatch LP of {year} at GenX's capacity")


def preconditions(rows: Rows, mode: str, gx: GenxRun, my, tables: dict, zone_of: dict[int, str]) -> None:
    man = gx.man
    rows.add(mode, "P", "genx_commit_is_pin", "", "", 1.0 if man["genx_commit"] == GENX_COMMIT else 0.0, 1.0, 0.0)
    rows.add(mode, "P", "genx_can_retire", "", "", None, float(man["can_retire"]), 0.0, diff=float(man["can_retire"]),
             note="matched setting Can_Retire = 0 (conventions.md rows 6-7)")
    rows.add(mode, "P", "genx_convergence_tolerance", "", "", None, float(man["convergence_tolerance"]), 0.0,
             diff=float(man["convergence_tolerance"]) - TOL_DDP_GAP, note="gate: 1e-4")
    rows.add(mode, "P", "stage_years", "", "", None, None, 0.0, diff=float(np.abs(np.array(gx.years) - np.array(my.cfg.years)).max()))
    for p, year in enumerate(gx.years, start=1):
        g = gx.stage(p)
        df, opx = gx.multiplier(p)
        rows.add(mode, "P", "omega_vs_DF_x_OPEXMULT", p, "", float(my.omega[p - 1]), df * opx, 1e-12 * df * opx,
                 note=f"DF {df:.12g} OPEXMULT {opx:.12g}; GenX meta DF {g['meta']['DF']:.12g}")
        want = 1.0 if mode == "myopic" else df * opx
        rows.add(mode, "P", "genx_dual_multiplier", p, "", want, g["meta"]["objective_multiplier"], 1e-12 * want,
                 note="M of price = dual x 1000 / (omega x M)")
        zh = tables["zone_hourly"]
        zh = zh[zh["year"] == year].set_index(["zone", "period", "t"])["demand_mw"]
        dem = g["demand"].join(gx.tmap)
        worst = 0.0
        for zi, z in zone_of.items():
            key = pd.MultiIndex.from_arrays([[z] * len(dem), dem["period"], dem["t"]])
            worst = max(worst, float(np.abs(zh.reindex(key).to_numpy() - dem[f"Demand_MW_z{zi}"].to_numpy()).max()))
        rows.add(mode, "P", "stage_demand_max_abs_diff_mw", p, "all zones", None, None, TOL_DEMAND_MW, diff=worst,
                 note="GenX Demand_data.csv of the stage vs our demand, every model hour")


# ------------------------------------------------------------------------------------------------- the judge
def judge(variant: str, genx_root: Path, cases_root: Path) -> tuple[pd.DataFrame, dict]:
    from capex.audit.report import health_report
    from capex.data import load_case
    from capex.multiyear.chain import totals
    from capex.multiyear.chain_health import chain_checks
    from capex.multiyear.foresight import chain_fingerprint, run_chain, window_case, windows

    case_id, prefix = VARIANTS[variant]
    rows = Rows(case_id)
    case_pf = load_case(cases_root / case_id)
    case_my = load_case(cases_root / f"{case_id}_myopic")
    res = pd.read_csv(cases_root / case_id / "resources.csv")
    gname = dict(zip(res["x_genx_name"], res["resource_id"]))
    gx_my, gx_pf = GenxRun(genx_root / f"{prefix}myopic", gname), GenxRun(genx_root / f"{prefix}perfect", gname)
    zid = gx_my.stage(1)["zone"]
    zone_of = {int(zid[r]): z for r, z in zip(res["resource_id"], res["zone"])}
    assert len(zone_of) == res["zone"].nunique(), "GenX zone number -> our zone is not one to one"
    years, summary = case_pf.my.cfg.years, {"case": case_id, "variant": variant}
    for a, b in ((case_pf, case_my),):
        for n in BLOCKS:
            assert a.my.builds[n].ids == b.my.builds[n].ids and a.my.vintages == b.my.vintages

    # ---- our perfect-foresight LP
    sv_pf = solve(case_pf)
    h_pf = health_report(sv_pf)
    t_pf, z_pf = h_pf.audit.tables, sv_pf.z_total
    rows.add("perfect", "P", "ours_health_fail_count", "", "", float(fails(h_pf)), 0.0, 0.0, note=f"overall {h_pf.status}")
    preconditions(rows, "perfect", gx_pf, case_pf.my, t_pf, zone_of)

    # ---- B perfect: bracket
    b = gx_pf.bounds()
    lo, hi = b["lb"] * (1 - TOL_BRACKET_WIDEN), b["ub"] * (1 + TOL_BRACKET_WIDEN)
    rows.add("perfect", "B", "ddp_relative_gap", "", "", None, b["gap"], TOL_DDP_GAP, diff=b["gap"],
             note=f"{int(b['iterations'])} iterations; LB {b['lb']:.2f} UB {b['ub']:.2f} $")
    rows.add("perfect", "B", "z_pf_inside_ddp_bracket_usd", "", "", z_pf, b["lb"], 0.0, status="PASS" if lo <= z_pf <= hi else "FAIL",
             diff=z_pf - b["lb"], note=f"bracket [{lo:.2f}, {hi:.2f}]; position (Z-LB)/(UB-LB) = {(z_pf - b['lb']) / (b['ub'] - b['lb']):.4f}; "
                                       f"Z/LB-1 = {z_pf / b['lb'] - 1:.3e}, Z/UB-1 = {z_pf / b['ub'] - 1:.3e}")
    final, pv_sums = 0.0, {}
    for p, year in enumerate(years, start=1):
        g = gx_pf.stage(p)
        df, opx = gx_pf.multiplier(p)
        final += df * opx * float(g["costs"]["cTotal"])
        cs = compare_stage(rows, "perfect", "B", p, year, our_year(t_pf, year), g, gx_pf, df * opx, zone_of, judged=False)
        for key, (so, sg, sw) in cs["sums"].items():
            acc = pv_sums.setdefault(key, [0.0, 0.0, 0.0])
            acc[0], acc[1], acc[2] = acc[0] + df * opx * so, acc[1] + df * opx * sg, acc[2] + df * opx * sw
    for (name, z), (so, sg, sw) in pv_sums.items():
        rows.add("perfect", "B", f"pv_mean_price_{name}_usd_mwh", "all", z, so / sw, sg / sw, TOL_PRICE_REL * abs(sg / sw), judged=False,
                 note=f"rel diff {abs(so - sg) / abs(sg):.3e}; stages weighted by omega_p (conventions.md row 11, open point 3: the split of "
                      "scarcity rent between stages need not be unique, the present-value sum is)")
    rows.add("perfect", "B", "genx_final_pass_total_usd", "", "", z_pf, final, TOL_OBJ_REL * final, judged=False,
             note="GenX: sum_p DF_p x OPEXMULT_p x cTotal_p of the final forward pass (rebuilt here); reported")

    if any(r["status"] == "DIFF" and r["metric"].startswith("mean_price") for r in rows.rows):
        stage_dispatch_prices(rows, case_pf, gx_pf, xhat_from_genx(case_pf, gx_pf), zone_of)

    # ---- our myopic chain (twin case, GenX's annual cost table)
    chain = run_chain(case_my)
    assert all(len(w.window.years) == 1 for w in chain.windows), "myopic windows hold one year"
    tot = totals(chain)
    checks = chain_checks(chain, tot, chain_fingerprint(chain))
    rows.add("myopic", "P", "ours_health_fail_count", "", "", float((checks["status"] == "fail").sum()), 0.0, 0.0,
             note="chain health (windows worst, my.chain, my.regret_sign, my.fingerprint, my.window_feasible)")
    preconditions(rows, "myopic", gx_my, case_my.my, chain.windows[0].health.audit.tables | {
        "zone_hourly": pd.concat([w.health.audit.tables["zone_hourly"] for w in chain.windows])}, zone_of)
    xg_my, xg_pf = xhat_from_genx(case_my, gx_my), xhat_from_genx(case_pf, gx_pf)

    # ---- A myopic per stage; D diagnostic on GenX's own history
    my = case_my.my
    for p, (w, window) in enumerate(zip(chain.windows, windows(my.cfg)), start=1):
        year, g, omega = w.window.years[0], gx_my.stage(p), float(my.omega[p - 1])
        fom = sum(float(np.nansum(chain.xhat[n][:, :p - 1].sum(axis=1) * g["fom_mwh" if n == "xE" else "fom_mw"].reindex(my.builds[n].ids).fillna(0.0).to_numpy()
                                  * my.builds[n].candidate)) for n in BLOCKS)
        zo, zg = w.solved.z_lp / omega + fom, float(g["costs"]["cTotal"])
        rows.add("myopic", "A", "stage_objective_usd_yr", p, "system", zo, zg, TOL_OBJ_REL * zg,
                 note=f"rel diff {abs(zo - zg) / zg:.3e}; ours = Z(W_p)/omega_p {w.solved.z_lp / omega:.2f} + FOM of earlier vintages {fom:.2f}")
        cs = compare_stage(rows, "myopic", "A", p, year, our_year(w.health.audit.tables, year), g, gx_my, 1.0, zone_of, judged=True)
        if cs["mismatch"] and cs["build_diff"] <= TOL_FIX_MW and len(cs["mismatch"]) <= MAX_INTERVAL_HOURS:
            price_intervals(rows, "myopic", p, w.solved.case, w.solved.z_lp, omega, 0, cs["mismatch"], "our stage LP")
        carried = {n: np.where(np.arange(len(my.vintages))[None, :] < p - 1, xg_my[n], np.nan) for n in BLOCKS}
        svh = solve(window_case(case_my, window, carried)) if p > 1 else w.solved
        fomg = sum(float(np.nansum(xg_my[n][:, :p - 1].sum(axis=1) * g["fom_mwh" if n == "xE" else "fom_mw"].reindex(my.builds[n].ids).fillna(0.0).to_numpy()))
                   for n in BLOCKS)
        zh_ = svh.z_lp / omega + fomg
        rows.add("myopic", "D", "stage_objective_on_genx_history_usd_yr", p, "system", zh_, zg, TOL_OBJ_REL * zg, judged=False,
                 note=f"rel diff {abs(zh_ - zg) / zg:.3e}; our stage LP with earlier vintages fixed at GenX's myopic builds")
        tol_mw = TOL_CAP_FRAC_PEAK * float(g["demand"].sum(axis=1).max())
        for n in BLOCKS:
            jw = svh.case.my.vintages.index(year)
            dv = np.abs(svh.var(n)[:, jw] - xg_my[n][:, p - 1])
            rows.add("myopic", "D", f"new_build_on_genx_history_max_abs_diff[{n}]", p, my.builds[n].ids[int(dv.argmax())], None, None,
                     tol_mw, diff=float(dv.max()), judged=False, note="MW (MWh for xE)")
        if p > 1:       # the same stage LP under GenX's duration rule: per-vintage rows out, bounds checked on the total afterwards
            svr = solve(window_case(no_duration(case_my), window, carried))
            zr, jw = svr.z_lp / omega + fomg, svr.case.my.vintages.index(year)
            total = {n: np.concatenate([xg_my[n][:, :p - 1], svr.var(n)[:, [jw]]], axis=1) for n in ("xP", "xE")}
            rows.add("myopic", "D", "stage_objective_on_genx_history_duration_on_total_usd_yr", p, "system", zr, zg, TOL_OBJ_REL * zg, judged=False,
                     note=f"rel diff {abs(zr - zg) / zg:.3e}; as the row above with GenX's duration rule; total-duration violation of "
                          f"the solution {total_duration_violation(case_my, total['xP'], total['xE']):.3g} MWh (0 = a solution of GenX's stage LP)")
            for n in BLOCKS:
                dv = np.abs(svr.var(n)[:, jw] - xg_my[n][:, p - 1])
                rows.add("myopic", "D", f"new_build_on_genx_history_duration_on_total_max_abs_diff[{n}]", p, my.builds[n].ids[int(dv.argmax())],
                         None, None, tol_mw, diff=float(dv.max()), judged=False, note="MW (MWh for xE)")

    # ---- C cross-evaluation
    def ev(tag, case, xhat, mode):
        clips, mwh = duration_clips(case, xhat)
        rows.add(mode, "P", f"builds_outside_our_per_vintage_duration_rows_mwh[{tag}]", "", "", None, None, 0.0, diff=mwh, judged=False,
                 note="; ".join(clips) + " -- GenX bounds duration on a stage's total capacity, ours per vintage (formulation 7.0.3): the point "
                 "is infeasible in our LP as written; it is evaluated with the per-vintage duration rows left out (no cost effect "
                 "at fixed builds)" if clips else "feasible as is; evaluated in the unchanged LP")
        rows.add(mode, "P", f"builds_total_duration_violation_mwh[{tag}]", "", "", None, None, TOL_FIX_MW, note="GenX's rule: bounds on total E/P per stage",
                 diff=total_duration_violation(case, xhat["xP"], xhat["xE"]))
        z, dev, bad, _ = evaluate(no_duration(case) if clips else case, xhat)
        rows.add(mode, "P", f"fixed_columns_max_abs_dev[{tag}]", "", "", None, None, TOL_FIX_MW, diff=dev, note="solved build columns vs the fixed values")
        rows.add(mode, "P", f"evaluation_health_fail_count[{tag}]", "", "", float(bad), 0.0, 0.0)
        return z

    z_ddp = ev("x_GenX_DDP in PF case", case_pf, xg_pf, "perfect")
    z_gmy = ev("x_GenX_myopic in PF case", case_pf, xg_my, "myopic")
    z_omy = ev("x_ours_myopic in PF case", case_pf, chain.xhat, "myopic")
    z_gmy_tw = ev("x_GenX_myopic in myopic twin", case_my, xg_my, "myopic")
    d1 = z_ddp - z_pf
    rows.add("perfect", "C", "C1_z_ours_at_genx_ddp_builds_minus_z_star_usd", "", "", z_ddp, z_pf, TOL_XEVAL_REL * z_pf,
             status="PASS" if -TOL_NEG * z_pf <= d1 <= TOL_XEVAL_REL * z_pf else "FAIL",
             note=f"rel {d1 / z_pf:.3e}; must be >= 0 and <= {TOL_XEVAL_REL:g}")
    rows.add("perfect", "C", "C1b_z_ours_at_genx_ddp_builds_vs_genx_final_pass_usd", "", "", z_ddp, final, TOL_OBJ_REL * final, judged=False,
             note=f"rel {(z_ddp - final) / final:.3e}; the same builds costed by both models (reported; convention check)")
    rows.add("perfect", "C", "C1c_genx_ub_minus_z_ours_at_genx_builds_usd", "", "", z_ddp, b["ub"], TOL_OBJ_REL * b["ub"], judged=False,
             note="reported: GenX UB is the best forward pass, not necessarily the final one")
    rows.add("myopic", "C", "C2_pf_basis_z_at_genx_myopic_vs_ours_myopic_usd", "", "", z_omy, z_gmy, TOL_XEVAL_REL * z_gmy,
             note=f"rel {(z_omy - z_gmy) / z_gmy:.3e}; both build paths fixed in our PF-case LP")
    rows.add("myopic", "C", "C2_twin_basis_z_at_genx_myopic_vs_ours_chain_usd", "", "", tot.z_eval, z_gmy_tw, TOL_XEVAL_REL * z_gmy_tw,
             note=f"rel {(tot.z_eval - z_gmy_tw) / z_gmy_tw:.3e}; myopic twin (annual cost table) evaluation LP; ours = Z_eval = Z_chain")
    r_ours, r_genx, gap = z_omy - z_pf, z_gmy - z_ddp, b["ub"] - b["lb"]
    rows.add("myopic", "C", "C3_regret_ours_vs_genx_usd", "", "", r_ours, r_genx, TOL_REGRET_REL * z_pf + gap,
             note=f"PF-case basis; R_ours/Z_PF {r_ours / z_pf:.4%}, R_GenX/Z_PF {r_genx / z_pf:.4%}; tol = 1e-3 Z_PF + DDP gap {gap:.0f} $")
    rows.add("myopic", "C", "C3b_regret_ours_sign", "", "", r_ours, 0.0, 0.0, status="PASS" if r_ours >= -TOL_NEG * z_pf else "FAIL",
             note="regret of our myopic builds on the PF-case basis must be >= 0")
    rows.add("myopic", "C", "C3c_regret_genx_vs_z_star_usd", "", "", z_gmy - z_pf, r_genx, gap, judged=False,
             note="reported: GenX myopic regret against our exact Z* instead of Z(x_DDP)")
    rows.add("myopic", "C", "C3d_regret_twin_basis_usd", "", "", tot.regret, z_gmy_tw - tot.z_pf, TOL_REGRET_REL * tot.z_pf, judged=False,
             note=f"reported: myopic twin's own basis (regret.csv); Z_PF twin {tot.z_pf:.2f}")
    worst = max(abs(d1), abs(z_omy - z_gmy))
    rows.add("both", "C", "C4_objective_effect_of_build_differences_rel", "", "", None, None, UNEXPLAINED_FAIL_OBJ, diff=worst / z_pf,
             note="max(|Z(x_DDP) - Z*|, |Z(x_ours,my) - Z(x_GenX,my)|) / Z*: an upper bound on any unexplained objective difference")
    summary |= {"z_pf": z_pf, "ddp_lb": b["lb"], "ddp_ub": b["ub"], "ddp_gap": b["gap"], "z_at_genx_ddp": z_ddp, "z_at_genx_myopic": z_gmy,
                "z_at_ours_myopic": z_omy, "genx_final_pass_total": final, "regret_ours": r_ours, "regret_genx": r_genx,
                "twin_z_chain": tot.z_chain, "twin_z_pf": tot.z_pf, "twin_regret": tot.regret, "twin_z_at_genx_myopic": z_gmy_tw}
    return rows.frame(), summary


# ------------------------------------------------------------------------------------------------- output
def fmt(x) -> str:
    if x is None or (isinstance(x, float) and np.isnan(x)):
        return ""
    return f"{x + 0.0:.8g}" if isinstance(x, (float, np.floating)) else str(x)


def table(df: pd.DataFrame) -> list[str]:
    out = ["| mode | sec | metric | stage | location | ours | genx | diff | tolerance | status | note |", "|" + "---|" * 11]
    for r in df.itertuples():
        out.append(f"| {r.mode} | {r.section} | {r.metric} | {r.stage} | {r.location} | {fmt(r.ours)} | {fmt(r.genx)} | {fmt(r.diff)} | "
                   f"{fmt(r.tolerance)} | {r.status} | {r.note} |")
    return out


def verdict(df: pd.DataFrame, summary: dict) -> str:
    sections = {"P": "preconditions", "A": "myopic per stage", "B": "perfect (bracket judged; stage tables reported)",
                "C": "cross-evaluation", "D": "diagnostic (reported)"}
    lines = [f"# G8-9 judge: {summary['case']} ({summary['variant']})", "",
             "Rules: docs/gates/gate-8.md section 6, docs/benchmarks.md G8 (d). PASS / FAIL = judged row; ok / DIFF = reported row "
             "inside / outside the myopic tolerance (a DIFF needs an explanation, it is not a fail); INFO = listed.", "",
             "| section | mode | PASS | FAIL | ok | DIFF | INFO |", "|---|---|---|---|---|---|---|"]
    df = df.assign(stage=df["stage"].astype(str))
    for (sec, mode), part in df.groupby(["section", "mode"], sort=True):
        c = part["status"].value_counts()
        lines.append(f"| {sec} {sections[sec]} | {mode} | " + " | ".join(str(int(c.get(s, 0))) for s in ("PASS", "FAIL", "ok", "DIFF", "INFO")) + " |")
    n_fail = int((df["status"] == "FAIL").sum())
    lines += ["", f"**Verdict: {'PASS' if n_fail == 0 else 'FAIL'}** ({n_fail} failing judged rows, {int((df['status'] == 'DIFF').sum())} reported differences)", ""]
    lines += ["## Key numbers ($ present value unless noted)", "```"] + [f"{k:28s} {fmt(v)}" for k, v in summary.items()] + ["```", ""]
    for title, sel in (("Failing judged rows", df["status"] == "FAIL"), ("Reported differences (DIFF)", df["status"] == "DIFF")):
        lines += [f"## {title}", ""] + (table(df[sel]) if sel.any() else ["none"]) + [""]
    key = df["metric"].str.startswith(("stage_objective", "z_pf", "ddp_", "C", "genx_final", "mean_price_time", "pv_mean_price", "hourly_price_inside", "dispatch_at_genx", "ours_health")) | (df["section"] == "P")
    lines += ["## Objective, bracket, cross-evaluation, prices and preconditions", ""] + table(df[key]) + [""]
    lines += ["## Capacity and energy rows with a non-zero value", ""]
    cap = df["metric"].isin(["capacity_end_mw", "capacity_end_mwh", "energy_mwh"]) & ((df["ours"].abs() > 1e-6) | (df["genx"].abs() > 1e-6))
    return "\n".join(lines + table(df[cap])) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", choices=sorted(VARIANTS), required=True)
    ap.add_argument("--genx-root", type=Path, default=GENX_ROOT)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--cases-root", type=Path, default=REPO / "cases", help="for a provisional run on a scratch copy of the cases")
    a = ap.parse_args()
    out = a.out or GENX_ROOT / "judge" / a.variant
    out.mkdir(parents=True, exist_ok=True)
    from capex.errors import DataError
    try:
        df, summary = judge(a.variant, a.genx_root, a.cases_root)
    except DataError as err:
        (out / "verdict.md").write_text(f"# G8-9 judge: {VARIANTS[a.variant][0]} ({a.variant})\n\n**NOT RUN**: our case does not load: {err}\n")
        print(f"NOT RUN: {err}")
        return 2
    df.to_csv(out / "comparison.csv", index=False)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    text = verdict(df, summary)
    (out / "verdict.md").write_text(text)
    print(text)
    return 1 if (df["status"] == "FAIL").any() else 0


if __name__ == "__main__":
    sys.exit(main())
