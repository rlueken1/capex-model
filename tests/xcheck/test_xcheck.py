"""Gate 5b section 6: independent build cross-check. The LP in `xlp.py` (written from formulation 2 and 7.2, assembled in highspy,
IPM + crossover, no capex import) is compared with the capex solution on T1-T4, every T5b toy, `rts_gmlc_x_green_cp` and (slow)
X(12) of rts_gmlc_x, _hgas, _ret, _lcstor. Pass: Z rel <= 1e-6; per tech-zone build inside the independent build range
+- 1e-3 MW (toys: equal to the section 3 value); toy block-average prices abs <= 1e-4.
Inputs: the case CSVs. For X(n) runs `capex.ts` writes only periods.csv/block_map.csv/ts_fit/ts_rescale (not the per-period load,
availability and fuel tables), so the period arrays are taken from the loaded clustered Case and handed to xlp as plain
numpy arrays: the assembly and the solve are independent, the aggregation is not under test (Gate 5 T6 covered it)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import g5blib as g
import xlp

PRICE_TOL, Z_TOL, B_TOL = 1e-4, 1e-6, 1e-3
SMALL = ["T1", "T2a", "T2b", "T2c", "T3a", "T3b", "T4"]
EXPECT = {                                    # gate-5b section 3 builds (MW; storage: (MW, MWh)); Z in $/yr
    "T5b_screen": ({"base": 80.0, "mid": 80.0, "peak": 40.0}, 60_589_000.0),
    "T5b_arb": ({"bat": (50.0, 1620.0)}, 22_136_600.0),
    "T5b_arb_b": ({"bat": (0.0, 0.0)}, 26_280_000.0),
    "T5b_vres": ({"pv": 200.0, "bat": (100.0, 1200.0)}, 16_000_000.0),
    "T5b_vres_b": ({"pv": 100.0, "bat": (0.0, 0.0)}, 25_900_000.0),
    "T5b_2zone": ({"a_base": 110.0, "b_base": 40.0, "b_peak": 60.0}, 50_688_000.0),
    "T5b_2zone_b": ({"a_base": 150.0, "b_base": 0.0, "b_peak": 60.0}, 47_184_000.0),
}


def prob_for(case_dir, switches=None, tmp=None, name="x"):
    """xlp.Prob from case CSVs; with `switches` (X(n)) the period arrays come from the clustered capex Case."""
    if not switches:
        return xlp.read_case(case_dir), None
    from capex.data import load_case
    d = g.stage(case_dir.name, tmp, name=name, switches=switches, version="F-0.5")
    p = xlp.read_case(d)
    c = load_case(d)
    assert list(c.gen.ids) == p.g_id and list(c.storage.ids) == p.s_id
    bm = c.block_map[["period_id", "hours"]] if p.s_linked.any() else None
    return p.replace_periods(w=c.w, D=c.demand, g_mc=c.gen.mc, g_av=c.gen.avail, period_ids=list(c.periods), block_map=bm), d


def capex_builds(sv, p):
    """(gen x per resource, xP, xE) in xlp's resource order."""
    return np.asarray(sv.var("x"), float), np.asarray(sv.var("xP"), float), np.asarray(sv.var("xE"), float)


def groups_by_tech_zone(p):
    gr = {}
    for i, rid in enumerate(p.g_id):
        if not np.isnan(p.g_cost[i]):
            gr.setdefault((p.g_tech[i], p.zones[p.g_zone[i]], "mw"), []).append(("x", i))
    for i, rid in enumerate(p.s_id):
        if not np.isnan(p.s_cp[i]):
            gr.setdefault((p.s_tech[i], p.zones[p.s_zone[i]], "mw"), []).append(("xP", i))
            gr.setdefault((p.s_tech[i], p.zones[p.s_zone[i]], "mwh"), []).append(("xE", i))
    return {f"{a}|{b}|{c}": v for (a, b, c), v in gr.items()}


def check_builds_in_range(sv, p, ref, only_built: bool = False):
    """Every tech-zone group's capex build lies in the independent range +- 1e-3. `only_built`: ranges only for groups that
    capex builds (> 1e-3), to keep the X(12) family runs affordable (2 IPM solves per group); zero builds are still
    checked against the range lower bound 0 by the Z agreement."""
    gx, gp, ge = capex_builds(sv, p)
    if not groups_by_tech_zone(p):
        return None                                      # no candidate columns (T2a, T4): nothing to range
    gr = groups_by_tech_zone(p)
    vals = {n: sum({"x": gx, "xP": gp, "xE": ge}[k][i] for k, i in m) for n, m in gr.items()}
    if only_built:
        gr = {n: m for n, m in gr.items() if vals[n] > 1e-3}
    rng = xlp.build_range(p, gr, ref.z).set_index("group")
    for name, members in gr.items():
        val = vals[name]
        lo, hi = rng.loc[name, "x_min"], rng.loc[name, "x_max"]
        assert lo - B_TOL <= val <= hi + B_TOL, (name, val, lo, hi)
    return rng


def block_means(p, pi):
    """Block-average price per zone over hours with the same own-zone demand and own-zone availability pattern (the unit in
    which the toys are stated: hourly prices of a zone are degenerate across hours whose own data coincide)."""
    out = {}
    P, T = p.D.shape[1], p.D.shape[2]
    for z in range(len(p.zones)):
        mine = [i for i in range(len(p.g_id)) if p.g_zone[i] == z]
        groups = {}
        for q in range(P):
            for t in range(T):
                key = (round(float(p.D[z, q, t]), 6), tuple(np.round(p.g_av[mine, q, t], 6)))
                groups.setdefault(key, []).append((q, t))
        for k, hrs in groups.items():
            out[(z, k)] = float(np.mean([pi[z, q, t] for q, t in hrs]))
    return out


@pytest.mark.parametrize("case", SMALL + g.TOYS + [pytest.param("rts_gmlc_x_green_cp", marks=pytest.mark.ci)])
def test_z_and_builds_agree(case, solved):
    sv = solved(case)
    p, _ = prob_for(g.CASES / case)
    ref = xlp.build_and_solve(p)
    assert ref.status == "Optimal"
    assert ref.z == pytest.approx(sv.z_lp, rel=Z_TOL), (ref.z, sv.z_lp)
    check_builds_in_range(sv, p, ref)
    if case in EXPECT:                                   # toys: the independent LP and capex both equal the section 3 value
        want, z = EXPECT[case]
        assert ref.z == pytest.approx(z, rel=1e-7)
        for rid, v in want.items():
            if rid in p.g_id:
                got = ref.x[p.g_id.index(rid)]
                assert abs(got - v) <= B_TOL, (rid, got, v)
            else:
                i = p.s_id.index(rid)
                assert abs(ref.xp[i] - v[0]) <= B_TOL and abs(ref.xe[i] - v[1]) <= 10 * B_TOL, (rid, ref.xp[i], ref.xe[i], v)


@pytest.mark.parametrize("case", g.TOYS)
def test_toy_block_average_prices_agree(case, solved):
    sv = solved(case)
    p, _ = prob_for(g.CASES / case)
    ref = xlp.build_and_solve(p)
    a = block_means(p, ref.pi)
    b = block_means(p, g.pi_hourly(sv))
    assert set(a) == set(b)
    worst = max(abs(a[k] - b[k]) for k in a)
    assert worst <= PRICE_TOL, sorted(((abs(a[k] - b[k]), k) for k in a), reverse=True)[:3]


def test_green_cp_x12_from_period_arrays(tmp_path, solved):
    p, d = prob_for(g.CASES / "rts_gmlc_x_green_cp", switches=g.x_switches(12), tmp=tmp_path)
    sv = g.solve(d)
    ref = xlp.build_and_solve(p)
    assert ref.z == pytest.approx(sv.z_lp, rel=Z_TOL)
    check_builds_in_range(sv, p, ref)


def test_independent_lp_matches_capex_z_when_a_unit_is_fixed(tmp_path):
    """Sanity of the harness itself: a perturbed case (T5b_2zone, link 80 MW) moves xlp and capex Z together."""
    d = g.stage("T5b_2zone", tmp_path, name="l80", edits={"links": lambda df: df.assign(ntc_fwd_mw=80.0, ntc_rev_mw=80.0)})
    sv = g.solve(d)
    ref = xlp.build_and_solve(xlp.read_case(d))
    assert ref.z == pytest.approx(sv.z_lp, rel=Z_TOL)
    assert ref.z == pytest.approx(50_688_000.0 - 20 * 87_600.0, rel=1e-7)


@pytest.mark.slow
@pytest.mark.parametrize("case", ["rts_gmlc_x", "rts_gmlc_x_hgas", "rts_gmlc_x_ret", "rts_gmlc_x_lcstor"])
def test_x12_family_z_and_builds_agree(case, staged_solve, tmp_path):
    sv, d = staged_solve(case, "x12", switches=g.x_switches(12), version="F-0.5")
    p, _ = prob_for(g.CASES / case, switches=g.x_switches(12), tmp=tmp_path)
    ref = xlp.build_and_solve(p, presolve="on")
    assert ref.status == "Optimal"
    assert ref.z == pytest.approx(sv.z_lp, rel=Z_TOL), (ref.z, sv.z_lp)
    check_builds_in_range(sv, p, ref, only_built=True)




def groups_by_tech(p):
    """Spec grouping (formulation 3.1): per resources.tech over candidate columns; storage gets a mw (xP) and a mwh (xE) group."""
    gr = {}
    for i in range(len(p.g_id)):
        if not np.isnan(p.g_cost[i]):
            gr.setdefault((p.g_tech[i], "mw"), []).append(("x", i))
    for i in range(len(p.s_id)):
        if not np.isnan(p.s_cp[i]):
            gr.setdefault((p.s_tech[i], "mw"), []).append(("xP", i))
            gr.setdefault((p.s_tech[i], "mwh"), []).append(("xE", i))
    return gr


BR_COLS = ["tech", "measure", "x_star", "x_min", "x_max", "width", "unique", "status_min", "status_max", "z_star", "eps"]


@pytest.mark.parametrize("case", g.TOYS)
def test_capex_build_range_csv_agrees_with_independent_range(case, tmp_path):
    d = g.stage(case, tmp_path, name="br", version="F-0.6", switches={"audit.build_range": "on"})
    sv, health, _ = g.solve_health(d, tmp_path / "out")
    br = pd.read_csv(tmp_path / "out" / "build_range.csv")
    p, _ = prob_for(g.CASES / case)
    ref = xlp.build_and_solve(p)
    gr = groups_by_tech(p)
    # spec columns, one row per (tech, measure) group, nothing else
    assert list(br.columns) == BR_COLS
    assert set(zip(br["tech"], br["measure"])) == set(gr), (set(zip(br["tech"], br["measure"])), set(gr))
    assert br["status_min"].str.lower().eq("optimal").all() and br["status_max"].str.lower().eq("optimal").all(), br[["status_min", "status_max"]]
    assert (br["eps"] == 1e-6).all()
    assert (br["x_min"] - B_TOL <= br["x_star"]).all() and (br["x_star"] <= br["x_max"] + B_TOL).all()
    assert np.allclose(br["width"], br["x_max"] - br["x_min"], atol=1e-9)
    total_mw = br.loc[br["measure"] == "mw", "x_star"].sum()
    assert list(br["unique"].astype(bool)) == list(br["width"] <= 1e-3 * total_mw), br[["tech", "measure", "width", "unique"]]
    # independent range, named by (tech, measure)
    mine = xlp.build_range(p, {f"{t}|{m}": v for (t, m), v in gr.items()}, ref.z).set_index("group")
    for r in br.itertuples():
        row = mine.loc[f"{r.tech}|{r.measure}"]
        assert abs(r.x_min - row["x_min"]) <= B_TOL and abs(r.x_max - row["x_max"]) <= B_TOL, (r.tech, r.measure, r, row)


@pytest.mark.parametrize("case", ["T1", "T5b_screen"])
def test_build_range_key_absent_writes_nothing(case, tmp_path):
    d = g.stage(case, tmp_path, name="off", version="F-0.6")
    _, health, _ = g.solve_health(d, tmp_path / "out")
    assert not (tmp_path / "out" / "build_range.csv").exists()
    assert "build.range_solve" not in set(health.checks["check_id"])


def test_build_range_listed_tech_only(tmp_path):
    d = g.stage("T5b_screen", tmp_path, name="one", version="F-0.6", switches={"audit.build_range": ["peak"]})
    _, health, _ = g.solve_health(d, tmp_path / "out")
    br = pd.read_csv(tmp_path / "out" / "build_range.csv")
    assert set(br["tech"]) == {"peak"} and list(br["measure"]) == ["mw"]
    assert (health.checks["check_id"] == "build.range_solve").sum() == 1
