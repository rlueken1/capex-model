"""G6-8 verifier tests: our fresh solve of `cases/genx_3zone` vs the committed GenX reference run (Actions run 50364175543).

Written from the spec (docs/gates/gate-6.md section 4; docs/benchmarks.md "GenX cross-check (G6)"), not from the converter or solver:
objective rel <= 1e-3; capacity per tech-zone <= 1% of system peak load (non-unique techs vs our build range); annual mean zonal
price rel <= 1e-2 (time- and load-weighted); energy by tech-zone <= 1% of annual load [P]; NSE and cost components reported.
Tolerances are constants here and are never loosened to pass.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
GENX = REPO / "reports" / "genx-data" / "n16"
GR = GENX / "genx_results"
CASE = REPO / "cases" / "genx_3zone"

OBJ_REL, CAP_FRAC, PRICE_REL, ENERGY_FRAC = 1e-3, 0.01, 1e-2, 0.01
ZONES = {"1": "ma", "2": "ct", "3": "me"}

_spec = importlib.util.spec_from_file_location("genx_compare", REPO / "scripts" / "genx_crosscheck" / "compare.py")
cmp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cmp)


@pytest.fixture(scope="module")
def ours(tmp_path_factory):
    out = tmp_path_factory.mktemp("genx_ours")
    cmp.solve_ours(CASE, out, build_range=True)
    return out


@pytest.fixture(scope="module")
def table(ours):
    return cmp.compare(GENX, CASE, ours)


@pytest.fixture(scope="module")
def res():
    return pd.read_csv(CASE / "resources.csv")


@pytest.fixture(scope="module")
def zh(ours):
    z = pd.read_csv(ours / "zone_hourly.csv")
    return z


def test_same_periods_and_weights_as_genx(ours):
    """Matched option: GenX read OUR 16 x 72 h periods; its hour weights equal our block weights, in the same order."""
    p = pd.read_csv(ours / "periods.csv")
    assert len(p) == 16
    assert p.equals(pd.read_csv(GENX / "ours" / "periods.csv"))
    tm = cmp.genx_time_map(GENX, p)  # asserts weights and period order
    assert len(tm) == 16 * 72
    assert tm["weight"].sum() == pytest.approx(8760.0, rel=1e-12)


def test_objective_rel_1e3(ours):
    ob = pd.read_csv(ours / "objective.csv")
    z_ours = ob.loc[ob["component"] == "total", "value_usd_yr"].iloc[0]
    z_genx = pd.read_csv(GR / "costs.csv").set_index("Costs").loc["cTotal", "Total"]
    assert abs(z_ours - z_genx) / z_genx <= OBJ_REL
    # GenX Objval is in M$ (ParameterScale 1): cross-reads the same number
    assert pd.read_csv(GR / "status.csv")["Objval"].iloc[0] * 1e6 == pytest.approx(z_genx, rel=1e-9)


def test_cost_components_reported_and_balance(table):
    """cFix/cVar/cFuel/cNSE: each within the 0.5% of objective unexplained-difference line (this is a fail line, not a pass band)."""
    tot = table.loc[table["metric"] == "objective_total_usd", "genx"].iloc[0]
    comp = table[(table["metric"].str.startswith("cost_c")) & (table["location"] == "system")]
    assert set(comp["metric"]) == {"cost_cFix_usd", "cost_cVar_usd", "cost_cFuel_usd", "cost_cNSE_usd"}
    assert (comp["diff"].abs() <= 0.005 * tot).all()
    # components sum to the objective on both sides
    assert comp["ours"].sum() == pytest.approx(table.loc[table["metric"] == "objective_total_usd", "ours"].iloc[0], rel=1e-9)
    assert comp["genx"].sum() == pytest.approx(tot, rel=1e-9)


def test_capacity_per_tech_zone_1pct_of_peak(ours, res, zh):
    peak = zh.groupby(["period", "t"])["demand_mw"].sum().max()
    g = pd.read_csv(GR / "capacity.csv")
    g = g[g["Resource"] != "Total"].set_index("Resource")["NewCap"]
    g.index = [res.loc[res["x_genx_name"] == n, "resource_id"].iloc[0] for n in g.index]
    o = pd.read_csv(ours / "capacity.csv").set_index("resource_id")["new_mw"]
    assert set(g.index) == set(o.index) and len(g) == 10
    d = (o - g.reindex(o.index)).abs()
    assert (d <= CAP_FRAC * peak).all(), d[d > CAP_FRAC * peak]
    # non-vacuity: the build is non-trivial (gas CC in all zones, wind in CT) so the comparison is not 0 vs 0
    assert o["ma_natural_gas_combined_cycle"] > 10000 and o["ct_onshore_wind"] > 1000


def test_capacity_non_unique_techs_vs_our_build_range(ours, res, zh):
    """GenX tech totals lie inside OUR build range (audit.build_range = on) widened by the 1%-of-peak tolerance."""
    peak = zh.groupby(["period", "t"])["demand_mw"].sum().max()
    br = pd.read_csv(ours / "build_range.csv")
    br = br[br["measure"] == "mw"].set_index("tech")
    g = pd.read_csv(GR / "capacity.csv").set_index("Resource")["NewCap"]
    tech_of = dict(zip(res["x_genx_name"], res["tech"]))
    totals = pd.Series({n: v for n, v in g.items() if n in tech_of}).groupby(lambda n: tech_of[n]).sum()
    assert set(totals.index) == set(br.index)
    for tech, v in totals.items():
        assert br.loc[tech, "x_min"] - CAP_FRAC * peak <= v <= br.loc[tech, "x_max"] + CAP_FRAC * peak, tech
    assert (br["status_min"] == "Optimal").all() and (br["status_max"] == "Optimal").all()


@pytest.mark.parametrize("weighting", ["time", "load"])
def test_annual_mean_zonal_price_rel_1e2(ours, zh, weighting):
    p = pd.read_csv(ours / "periods.csv")
    tm = cmp.genx_time_map(GENX, p)
    pg = cmp.read_genx_hourly(GR / "prices.csv")
    for gz, z in ZONES.items():
        a = zh[zh["zone"] == z].set_index(["period", "t"])
        g = pd.Series(pg[gz].values, index=pd.MultiIndex.from_arrays([tm["period"], tm["t"]])).reindex(a.index)
        w = a["weight_hours"] * (a["demand_mw"] if weighting == "load" else 1.0)
        m_o, m_g = (a["lmp_usd_mwh"] * w).sum() / w.sum(), (g * w).sum() / w.sum()
        assert m_g > 10 and abs(m_o - m_g) / m_g <= PRICE_REL, (z, m_o, m_g)


def test_hourly_prices_identical_so_no_dual_degeneracy_gap(ours, zh):
    """Reported: every zone-hour price agrees to 1e-6 relative (so degeneracy of duals is not a source of difference)."""
    p = pd.read_csv(ours / "periods.csv")
    tm = cmp.genx_time_map(GENX, p)
    pg = cmp.read_genx_hourly(GR / "prices.csv")
    for gz, z in ZONES.items():
        a = zh[zh["zone"] == z].set_index(["period", "t"])
        g = pd.Series(pg[gz].values, index=pd.MultiIndex.from_arrays([tm["period"], tm["t"]])).reindex(a.index)
        assert ((a["lmp_usd_mwh"] - g).abs() <= 1e-6 * g.abs().clip(lower=1.0)).all(), z


def test_energy_by_tech_zone_1pct_of_annual_load(ours, res, zh):
    """[P] provisional criterion."""
    annual = (zh["demand_mw"] * zh["weight_hours"]).sum()
    pw = pd.read_csv(GR / "power.csv", dtype=str)
    ann = pw[pw["Resource"] == "AnnualSum"].iloc[0].drop("Resource").astype(float)
    disp = pd.read_csv(ours / "dispatch.csv")
    w = disp["period"].map(pd.read_csv(ours / "periods.csv").set_index("period_id")["weight_blocks"])
    disp["e"] = (disp["g_mw"].fillna(0.0) + disp["discharge_mw"].fillna(0.0)) * w
    e_o = disp.groupby("resource")["e"].sum()
    for name, v in ann.items():
        if name == "Total":
            continue
        rid = res.loc[res["x_genx_name"] == name, "resource_id"].iloc[0]
        assert abs(e_o[rid] - v) <= ENERGY_FRAC * annual, (rid, e_o[rid], v)
    # GenX energy equals the demand it served (balance), and ours too
    assert ann["Total"] == pytest.approx(annual, rel=1e-6)
    assert e_o.sum() == pytest.approx(annual, rel=1e-6)


def test_nse_and_storage_reported(ours, zh):
    nse = cmp.read_genx_hourly(GR / "nse.csv")
    tm = cmp.genx_time_map(GENX, pd.read_csv(ours / "periods.csv"))
    g_me = float((nse.iloc[:, 2] * tm["weight"]).sum())  # columns are (segment 1) x zones 1,2,3, then Total
    o_me = float((zh[zh["zone"] == "me"]["unserved_mw"] * zh[zh["zone"] == "me"]["weight_hours"]).sum())
    assert g_me > 0.0  # non-vacuous: NSE exists in ME
    assert abs(o_me - g_me) <= ENERGY_FRAC * (zh["demand_mw"] * zh["weight_hours"]).sum()
    assert abs(o_me - g_me) <= 1e-6 * max(1.0, g_me)  # observed, reported
    for f in ("charge.csv", "storage.csv"):
        a = cmp.read_genx_annual(GR / f)
        assert a.abs().max() < 1e-6  # no storage built in GenX


def test_compare_table_has_no_fail_and_csv_written(table, tmp_path):
    assert not (table["status"] == "FAIL").any(), table[table["status"] == "FAIL"]
    for m in ("objective_total_usd", "capacity_new_mw", "mean_price_time_weighted_usd_mwh", "mean_price_load_weighted_usd_mwh",
              "energy_mwh[P]", "nse_mwh", "cost_cFix_usd", "cost_cVar_usd", "cost_cFuel_usd", "cost_cNSE_usd"):
        assert (table["metric"] == m).any(), m
    assert list(table.columns[:7]) == ["metric", "location", "ours", "genx", "diff", "tolerance", "status"]
    f = tmp_path / "c.csv"
    table.to_csv(f, index=False)
    assert len(pd.read_csv(f)) == len(table)


def test_comparison_detects_perturbed_genx_data(ours, tmp_path):
    """Non-vacuity: a perturbed copy of the GenX results must FAIL objective, capacity and price rows."""
    g2 = tmp_path / "g"
    shutil.copytree(GENX, g2, ignore=shutil.ignore_patterns("ours"))
    shutil.copytree(GENX / "ours", g2 / "ours")
    gr = g2 / "genx_results"
    c = pd.read_csv(gr / "costs.csv")
    c.loc[c["Costs"] == "cTotal", "Total"] *= 1.01
    c.to_csv(gr / "costs.csv", index=False)
    cap = pd.read_csv(gr / "capacity.csv")
    cap.loc[cap["Resource"] == "CT_onshore_wind", "NewCap"] += 1000.0
    cap.to_csv(gr / "capacity.csv", index=False)
    pr = pd.read_csv(gr / "prices.csv", dtype=str)
    pr.loc[pr["Zone"].str.match(r"^t\d+$"), "2"] = (pr.loc[pr["Zone"].str.match(r"^t\d+$"), "2"].astype(float) * 1.05).astype(str)
    pr.to_csv(gr / "prices.csv", index=False)
    t = cmp.compare(g2, CASE, ours)
    bad = set(t.loc[t["status"] == "FAIL", "metric"])
    assert {"objective_total_usd", "capacity_new_mw", "mean_price_time_weighted_usd_mwh"} <= bad
