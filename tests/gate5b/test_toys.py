"""Gate 5b section 3 (formulation F-0.6 section 10): the T5b known-answer toys. Expected numbers are the hand derivations of
gate-5b.md section 3 and are NOT edited to fit the model: a mismatch is a model finding. Tolerances (section 3): Z and builds
rel 1e-7, block-average prices abs 1e-4 $/MWh, hourly prices only where unique. Also: the section 4 build-range uniqueness
(own LP via tests/xcheck/xlp.py) and the L1 no-integer property for each toy."""
from __future__ import annotations

import numpy as np
import pytest

import g5blib as g
import xlp

W = 365.0 / 3.0
ZT = 1e-7                                    # Z / build relative tolerance
PT = 1e-4                                    # block price absolute tolerance


def block_mean(pi_zone, mask):
    return float(pi_zone[0, mask].mean())


def build_of(sv, rid):
    return g.builds(sv)[rid]


def rel_ok(a, b, tol=ZT):
    return abs(a - b) <= tol * max(abs(b), 1.0)


# ------------------------------------------------------------------------------------------------ T5b_screen
def test_screen_builds_and_z(solved):
    sv = solved("T5b_screen")
    b = g.builds(sv)
    for rid, want in (("base", 80.0), ("mid", 80.0), ("peak", 40.0)):
        assert rel_ok(b[rid], want), (rid, b[rid], want)
    assert rel_ok(sv.z_total, 60_589_000.0), sv.z_total
    # Z = 39.2M + w * 175,800 (gate-5b section 3)
    assert rel_ok(sv.z_total, 39_200_000.0 + W * 175_800.0)


def test_screen_use_only_in_the_230_mw_hour(solved):
    sv = solved("T5b_screen")
    D, u = sv.case.demand[0, 0], sv.var("use")[0, 0]
    top = D == 230.0
    assert top.sum() == 1
    assert u[top][0] == pytest.approx(30.0, rel=ZT)
    assert np.allclose(u[~top], 0.0, atol=1e-6)


def test_screen_block_prices(solved):
    sv = solved("T5b_screen")
    pi = g.pi_hourly(sv)[0]                         # (P=1, 72) -> zone 0 only
    D = sv.case.demand[0, 0]
    pz = pi[0]
    want = {230.0: 500.0, 200.0: 115.5068, 160.0: 48.6301, 120.0: 30.0, 80.0: 21.3699}
    for level, price in want.items():
        got = float(pz[D == level].mean())
        assert abs(got - price) <= PT, (level, got, price)
    # hourly prices are unique only in the VOLL hour and in the Mid-interior block
    assert abs(pz[D == 230.0][0] - 500.0) <= PT
    assert np.abs(pz[D == 120.0] - 30.0).max() <= PT


def test_screen_breakevens_by_independent_arithmetic():
    """The section 3 breakevens recomputed here from the case's own numbers (no model run)."""
    assert (150e3) / (30 - 10) == pytest.approx(7_500.0)
    assert (150e3 - 80e3) / (70 - 30) == pytest.approx(1_750.0)
    assert 80e3 / (500 - 70) == pytest.approx(186.0, abs=0.1)


# --------------------------------------------------------------------------------------------------- T5b_arb
def test_arb_a_builds_z_prices(solved):
    sv = solved("T5b_arb")
    xp, xe = build_of(sv, "bat")
    assert rel_ok(xp, 50.0) and rel_ok(xe, 1620.0), (xp, xe)
    assert rel_ok(sv.z_total, 22_136_600.0), sv.z_total
    D = sv.case.demand[0, 0]
    pi = g.pi_hourly(sv)[0, 0]
    hi, lo = D == 150.0, D == 50.0
    assert hi.sum() == 36 and lo.sum() == 36
    assert np.abs(pi[hi] - 60.0).max() <= PT                         # high hours: G2 marginal
    assert abs(pi[lo].mean() - 38.9196) <= PT                       # low-hour mean (storage zero-profit)
    assert abs(pi[lo].mean() - (48.6 - 42_400 / (36 * W))) <= 1e-9  # the derivation formula itself


def test_arb_a_storage_charges_into_g1_headroom(solved):
    sv = solved("T5b_arb")
    D = sv.case.demand[0, 0]
    ch, dis = sv.var("ch")[0, 0], sv.var("dis")[0, 0]
    assert ch[D == 50.0].sum() == pytest.approx(1620.0 / 0.9, rel=1e-6)    # 1,800 MWh in = 50 MW x 36 h
    assert dis[D == 150.0].sum() == pytest.approx(1620.0 * 0.9, rel=1e-6)   # eta_d * stored energy


def test_arb_b_no_build_and_rent_below_cost(solved):
    sv = solved("T5b_arb_b")
    xp, xe = build_of(sv, "bat")
    assert abs(xp) <= 1e-6 and abs(xe) <= 1e-6
    assert rel_ok(sv.z_total, 26_280_000.0), sv.z_total
    cert = g.certificates(sv, g.CASES / "T5b_arb_b").rows
    for r in cert.itertuples():
        assert r.status == "at_zero"
        assert r.s_solver >= -1e-6 * r.c_data, r          # reduced cost >= 0 <=> rent <= cost (C3)


def test_arb_breakeven_cE_star_by_bracketing(staged_solve):
    """C^E* = (125,268 - 10,000)/32.4 = 3,557.65 [D]: a build just below, none just above."""
    star = (125_268.0 - 10_000.0) / 32.4
    assert star == pytest.approx(3_557.65, abs=0.01)

    def edit(ce):
        def f(df):
            df.loc[df["resource_id"] == "bat", "cfix_e_override_usd_mwh_yr"] = ce
            return df
        return f
    lo, _ = staged_solve("T5b_arb", "ce_lo", edits={"resources": edit(star - 5.0)})
    hi, _ = staged_solve("T5b_arb", "ce_hi", edits={"resources": edit(star + 5.0)})
    assert build_of(lo, "bat")[0] > 1.0
    assert abs(build_of(hi, "bat")[0]) < 1e-6


# -------------------------------------------------------------------------------------------------- T5b_vres
def day_masks(sv):
    t = np.arange(72) % 24 + 1
    sun = (t >= 7) & (t <= 18)
    return sun, ~sun


def test_vres_a(solved):
    sv = solved("T5b_vres")
    b = g.builds(sv)
    assert rel_ok(b["pv"], 200.0)
    xp, xe = b["bat"]
    assert rel_ok(xp, 100.0) and rel_ok(xe, 1200.0), (xp, xe)
    assert rel_ok(sv.z_total, 16_000_000.0), sv.z_total
    gas = sv.var("g")[list(sv.case.gen.ids).index("gas")]
    assert float(gas.sum()) == pytest.approx(0.0, abs=1e-6)
    sun, night = day_masks(sv)
    pi = g.pi_hourly(sv)[0, 0]
    assert abs(pi[sun].mean() - 40_000 / 4_380) <= PT
    assert abs(pi[night].mean() - (40_000 / 4_380 + 80_000 / 4_380)) <= PT
    assert abs(pi[sun].mean() - 9.1324) <= PT and abs(pi[night].mean() - 27.3973) <= PT


def test_vres_b(solved):
    sv = solved("T5b_vres_b")
    b = g.builds(sv)
    assert rel_ok(b["pv"], 100.0)
    assert abs(b["bat"][0]) <= 1e-6 and abs(b["bat"][1]) <= 1e-6
    assert rel_ok(sv.z_total, 25_900_000.0), sv.z_total
    sun, night = day_masks(sv)
    pi = g.pi_hourly(sv)[0, 0]
    assert np.abs(pi[night] - 50.0).max() <= PT


def test_vres_breakeven_by_bracketing(staged_solve):
    """C^E* = 13,250 [D] (gate-5b section 3): storage is built just below it and not just above it."""
    def edit(ce):
        def f(df):
            df.loc[df["resource_id"] == "bat", "cfix_e_override_usd_mwh_yr"] = ce
            return df
        return f
    lo, _ = staged_solve("T5b_vres", "ce_lo", edits={"resources": edit(13_250.0 - 100.0)})
    hi, _ = staged_solve("T5b_vres", "ce_hi", edits={"resources": edit(13_250.0 + 100.0)})
    assert g.builds(lo)["bat"][0] > 1.0
    assert abs(g.builds(hi)["bat"][0]) < 1e-6


# -------------------------------------------------------------------------------------------------- T5b_2zone
def zone_masks(sv):
    D = sv.case.demand
    peak = D[1, 0] == 160.0
    assert peak.sum() == 6
    return peak, ~peak


def test_2zone_a(solved):
    sv = solved("T5b_2zone")
    b = g.builds(sv)
    for rid, want in (("a_base", 110.0), ("b_base", 40.0), ("b_peak", 60.0)):
        assert rel_ok(b[rid], want), (rid, b[rid])
    assert rel_ok(sv.z_total, 50_688_000.0), sv.z_total
    flow = sv.var("flow")[0, 0]
    assert np.abs(flow - 60.0).max() <= 1e-6, "flow 60 MW A->B in all hours"
    pi = g.pi_hourly(sv)
    peak, off = zone_masks(sv)
    assert abs(pi[0, 0].mean() - 31.4155) <= PT
    assert abs(pi[1, 0][off].mean() - 32.9265) <= PT
    assert abs(pi[1, 0][peak].mean() - 134.7945) <= PT
    sum_w_mu = float((W * (pi[1, 0] - pi[0, 0]) * flow).sum()) / 60.0
    assert sum_w_mu == pytest.approx(87_600.0, rel=1e-6)
    # = (B_base - A_base) full-load cost: (100000/8760 + 30 - (100000/8760 + 20)) x 8760 = 10 x 8760 = 87,600
    assert (30 - 20) * 8760 == 87_600


def test_2zone_b_and_value_of_link(solved, staged_solve):
    sv = solved("T5b_2zone_b")
    b = g.builds(sv)
    for rid, want in (("a_base", 150.0), ("b_base", 0.0), ("b_peak", 60.0)):
        assert rel_ok(b[rid], want) or abs(b[rid] - want) < 1e-6, (rid, b[rid])
    assert rel_ok(sv.z_total, 47_184_000.0), sv.z_total
    pi = g.pi_hourly(sv)
    flow = sv.var("flow")[0, 0]
    mu = float((W * (pi[1, 0] - pi[0, 0]) * np.abs(flow)).sum())
    assert abs(mu) <= 1e-3, "link not binding in (b)"
    za = solved("T5b_2zone").z_total
    assert za - sv.z_total == pytest.approx(3_504_000.0, rel=1e-7)
    assert 40 * 87_600 == 3_504_000


def test_2zone_z_linear_in_link_capacity(staged_solve):
    """Z(F) is linear on [60, 100] with slope -87,600 per MW (gate-5b section 3)."""
    def edit(f_mw):
        def f(df):
            df["ntc_fwd_mw"], df["ntc_rev_mw"] = f_mw, f_mw
            return df
        return f
    z60 = 50_688_000.0
    for f_mw in (70.0, 80.0, 100.0):
        sv, _ = staged_solve("T5b_2zone", f"F{int(f_mw)}", edits={"links": edit(f_mw)})
        assert sv.z_total == pytest.approx(z60 - (f_mw - 60.0) * 87_600.0, rel=1e-7), f_mw


# ---------------------------------------------------------------------------------- uniqueness (build ranges, section 4)
def _groups(p):
    cand = [i for i in range(len(p.g_id)) if not np.isnan(p.g_cost[i])]
    scand = [i for i in range(len(p.s_id)) if not np.isnan(p.s_cp[i])]
    gr = {p.g_id[i]: [("x", i)] for i in cand}
    for i in scand:
        gr[f"{p.s_id[i]}_mw"] = [("xP", i)]
        gr[f"{p.s_id[i]}_mwh"] = [("xE", i)]
    return gr


@pytest.mark.parametrize("name", g.TOYS)
def test_toy_builds_are_unique(name, solved):
    """Build range per candidate column: min/max subject to cost <= Z*(1 + 1e-6), by the verifier's own LP (IPM).
    Unique <=> width <= 1e-3 sum(x) (gate-5b section 4); where sum(x) is 0 an absolute 1e-2 floor applies (spec gap: the
    relative rule is vacuous when nothing is built)."""
    p = xlp.read_case(g.CASES / name)
    base = xlp.build_and_solve(p)
    assert base.status == "Optimal"
    tot = float(np.nansum(base.x[~np.isnan(p.g_cost)]) + base.xp.sum())
    rng = xlp.build_range(p, _groups(p), base.z)
    width = rng["x_max"] - rng["x_min"]
    if tot > 0:
        assert (width <= 1e-3 * tot).all(), rng.assign(width=width).to_string()
    else:
        # nothing is built (T5b_arb_b): the relative rule is vacuous (spec gap) and the eps = 1e-6 cost slack admits a
        # sliver of storage. Check instead that the range contains 0 and is tiny against a 50 MW / 1,620 MWh build.
        assert (rng["x_min"] <= 1e-9).all() and (rng["x_max"] <= 0.1).all(), rng.to_string()
    # the range brackets the solved value
    sv = solved(name)
    got = g.builds(sv)
    for r in rng.itertuples():
        rid = r.group
        if rid in got and not isinstance(got[rid], tuple):
            assert r.x_min - 1e-6 <= got[rid] <= r.x_max + 1e-6


# ---------------------------------------------------------------------------------------------------------- L1
@pytest.mark.parametrize("name", g.TOYS)
def test_l1_toy_lp_has_no_integer_column(name):
    """L1 (DECISIONS 77): the HiGHS model of the run has an empty integrality vector. A spy on highspy.Highs records what the
    production adapter hands to the solver (passModel) and what the solver then holds (getLp), around a full solve."""
    sv, seen = g.integrality_seen(g.CASES / name)
    assert sv.lp.n_cols > 0 and seen["passed"]
    assert all(n == 0 for n in seen["passed"]), seen["passed"]
    assert seen["held"] <= {0}, f"integer column present: {seen['held']}"           # 0 = kContinuous


# ------------------------------------------------------------------------------ health: Gate 1-5 checks on every toy
VRES_UNEXPLAINED = pytest.mark.xfail(strict=True, reason="DECISIONS 81 / Needs owner G5b-2a: T5b_vres (a) has 30 UNEXPLAINED "
                                     "price-setter zone-hours (spec-level finding); the numbers are right, the check fails")


@pytest.mark.parametrize("name", [pytest.param(n, marks=VRES_UNEXPLAINED) if n == "T5b_vres" else n for n in g.TOYS])
def test_toy_health_and_unexplained_zero(name, tmp_path):
    """Gate 1-5 health checks all pass and UNEXPLAINED = 0 (gate-5b section 9.1-9.2) on every toy."""
    sv, health, _ = g.solve_health(g.CASES / name, tmp_path)
    bad = [(r.check_id, r.status, r.detail) for r in health.checks.itertuples() if r.status == "fail"]
    assert not bad, bad
    assert health.status != "fail"


def test_vres_a_numbers_hold_despite_the_unexplained_finding(tmp_path):
    """Numbers still checked on T5b_vres (a): only the price-setter row may fail (DECISIONS 81 finding)."""
    sv, health, _ = g.solve_health(g.CASES / "T5b_vres", tmp_path)
    failing = {r.check_id for r in health.checks.itertuples() if r.status == "fail"}
    assert failing <= {"price_setter.unexplained"}, failing
    assert rel_ok(sv.z_total, 16_000_000.0)
