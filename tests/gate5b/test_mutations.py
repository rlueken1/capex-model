"""Gate 5b section 9.5 / formulation F-0.6 hook 14: audit mutations M18-M22 and L1.
Each mutation is applied to the LP only (case data untouched), the mutated LP is solved by the production HiGHS adapter, and
two detectors are run:
  * the VERIFIER's detector (g5blib: own annuity, own rents from case data) - judged now;
  * capex's own `build.*` health row (needs G5b-4a: `capex.audit` does not write the `build` family yet) - strict xfail.
The unmutated run must pass the verifier's detector (control), otherwise the detection proves nothing."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import g5blib as g



def health_status(sv, check_id):
    from capex.audit.report import health_report
    h = health_report(sv)
    rows = {r.check_id: r.status for r in h.checks.itertuples()}
    return rows.get(check_id)


def c4_gap(sv, d):
    c = g.certificates(sv, d).rows
    return float(((c["c_data"] - c["c_lp"]).abs() / c["c_data"]).max())


def c2_c5_gap(sv, d):
    """max of the C2 gap over interior columns and the C5 gap, from case data."""
    c = g.certificates(sv, d)
    inter = c.rows[c.rows["status"] == "interior"]
    c2 = float(inter["rel_gap"].max()) if len(inter) else 0.0
    c5 = max((r["gap"] for r in g.revenue_identity(sv, g.c_data(d), d)), default=0.0)
    return c2, c5


# ------------------------------------------------------------------------------------------------------------ M18
def test_m18_candidate_cfix_x101_in_lp_only(solved):
    d = g.CASES / "T5b_screen"
    assert c4_gap(solved("T5b_screen"), d) <= 1e-9, "control: unmutated LP passes C4"
    sv = g.lp_with(d, g.scale_x_cost("mid", 1.01))
    gap = c4_gap(sv, d)
    assert gap == pytest.approx(0.01, rel=1e-6), gap
    assert gap > 1e-9


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (the `build` health family is not written yet)")
def test_m18_capex_health_row_cost_recompute_fails():
    sv = g.lp_with(g.CASES / "T5b_screen", g.scale_x_cost("mid", 1.01))
    assert health_status(sv, "build.cost_recompute") == "fail"


# ------------------------------------------------------------------------------------------------------------ M19
def nominal_for_real(sv, case_dir, infl=0.02):
    """The mutation: annuity of one finance class at the nominal WACC i = (1+r)(1+infl) - 1 instead of the real r. Applied to
    the capex part of every candidate's coefficient (FOM, which is not annualised, is left alone)."""
    cfg = pd.read_csv(case_dir / "resources.csv").set_index("resource_id")
    fin = pd.read_csv(case_dir.parent / "rts_gmlc_x" / "finance.csv").iloc[0]
    r = float(fin["wacc_real_frac"])
    i = (1 + r) * (1 + infl) - 1

    def mutate(lp, case):
        c = lp.c.copy()
        sc = lp.scaling.k_c * lp.scaling.s_obj
        for k, rid in enumerate(case.gen.ids):
            if case.gen.status[k] != "candidate":
                continue
            row = cfg.loc[rid]
            n = float(row["life_yr"])
            capex = float(row["capex_usd_mw"])
            delta = capex * (g.crf(i, n) - g.crf(r, n))          # $/MW-yr added by the nominal rate
            j = lp.cols["x"].offset + k
            c[j] += delta * sc / lp.col_scale[j]
        return __import__("dataclasses").replace(lp, c=c)
    return mutate


def test_m19_crf_at_nominal_not_real_wacc_in_lp_only():
    d = g.CASES / "rts_gmlc_x_green_cp"
    base = g.lp_with(d)
    assert c4_gap(base, d) <= 1e-9, "control: unmutated LP passes C4"
    sv = g.lp_with(d, nominal_for_real(base, d))
    gap = c4_gap(sv, d)
    assert gap > 1e-3, gap                         # CRF(9.14%, 30) / CRF(7%, 30) is about 1.14: a ~10% cost error


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (the `build` health family is not written yet)")
def test_m19_capex_health_row_cost_recompute_fails():
    d = g.CASES / "rts_gmlc_x_green_cp"
    sv = g.lp_with(d, nominal_for_real(None, d))
    assert health_status(sv, "build.cost_recompute") == "fail"


# ------------------------------------------------------------------------------------------------------------ M20
def test_m20_candidate_vre_availability_one_in_lp_only(solved):
    d = g.CASES / "T5b_vres"
    c2, c5 = c2_c5_gap(solved("T5b_vres"), d)
    assert max(c2, c5) <= 1e-6, "control: unmutated LP passes C2 and C5"
    sv = g.lp_with(d, g.vre_avail_to_one("pv"))
    c2, c5 = c2_c5_gap(sv, d)
    assert max(c2, c5) > 1e-6, (c2, c5)             # caught by the case-data recompute of C2 and/or C5


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (the `build` health family is not written yet)")
def test_m20_capex_health_rows_fail():
    sv = g.lp_with(g.CASES / "T5b_vres", g.vre_avail_to_one("pv"))
    assert "fail" in (health_status(sv, "build.zero_profit_data"), health_status(sv, "build.revenue_identity_data"))


# ------------------------------------------------------------------------------------------------------------ M21
@pytest.mark.parametrize("case", ["T5b_screen", "T5b_vres", "T5b_2zone"])
def test_m21_zinv_times_sum_w_over_dy_over_3_breaks_i6(case, solved):
    """With w and fixed costs doubled (I6) sum_p w_p / (D_y/3) = 2, so M21 multiplies Z^inv by 2 on top of the doubled
    costs: builds move and Z != 2 Z0. On a consistent calendar the factor is 1 (M21 is then a no-op, which is why I6 is
    the detector)."""
    sv0 = solved(case)
    k = float(sv0.case.w.sum()) / (365.0 / 3.0)
    assert k == pytest.approx(1.0)
    c2 = g.double_w_and_fixed(sv0.case)
    ok = g.solve_case_object(c2)
    assert ok.z_total == pytest.approx(2 * sv0.z_total, rel=1e-7), "control: I6 holds without the mutation"
    k2 = float(c2.w.sum()) / (365.0 / 3.0)
    assert k2 == pytest.approx(2.0)
    bad = g.solve_case_object(c2, g.scale_inv_cost(k2))
    assert abs(bad.z_total - 2 * sv0.z_total) > 1e-3 * sv0.z_total, (bad.z_total, 2 * sv0.z_total)


def test_m21_is_also_caught_by_c4(solved):
    d = g.CASES / "T5b_screen"
    sv0 = solved("T5b_screen")
    c2 = g.double_w_and_fixed(sv0.case)
    bad = g.solve_case_object(c2, g.scale_inv_cost(2.0))
    # C4 against the doubled-cost data: the LP coefficient is 2x the (already doubled) data cost
    cd = g.c_data(d).set_index("resource_id")
    c_lp = bad.lp.cols["x"].view(bad.lp.c * bad.lp.col_scale) / (bad.lp.scaling.k_c * bad.lp.scaling.s_obj)
    want = np.array([2 * cd.loc[r, "c_p"] for r in bad.case.gen.ids])
    assert np.abs(c_lp / want - 2.0).max() < 1e-9
    assert np.abs(c_lp - want).max() > 1.0


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (the `build` health family is not written yet)")
def test_m21_capex_health_row_cost_recompute_fails(solved):
    sv0 = solved("T5b_screen")
    bad = g.solve_case_object(g.double_w_and_fixed(sv0.case), g.scale_inv_cost(2.0))
    assert health_status(bad, "build.cost_recompute") == "fail"


# ------------------------------------------------------------------------------------------------------------ M22
@pytest.fixture(scope="module")
def vres_dur(tmp_path_factory):
    """T5b_vres variant with a duration bound (verifier fixture, not a case directory): dur_max_h = 6 binds at the optimum."""
    def edit(df):
        df["dur_max_h"] = df["dur_max_h"].astype(float)
        df.loc[df["resource_id"] == "bat", "dur_max_h"] = 6.0
        return df
    return g.stage("T5b_vres", tmp_path_factory.mktemp("m22"), name="T5b_vres_dur", edits={"resources": edit})


def duration_violation(sv):
    """Primal duration check from case data: xE - dur_hi xP <= 0 and xE - dur_lo xP >= 0 (formulation 2.2 st_dur_*)."""
    st = sv.case.storage
    xp, xe = sv.var("xP"), sv.var("xE")
    v = 0.0
    for i in range(len(st.ids)):
        if np.isfinite(st.dur_hi[i]):
            v = max(v, xe[i] - st.dur_hi[i] * xp[i])
        if np.isfinite(st.dur_lo[i]):
            v = max(v, st.dur_lo[i] * xp[i] - xe[i])
    return float(v)


def test_m22_drop_st_dur_rows_in_lp_only(vres_dur):
    base = g.lp_with(vres_dur)
    assert duration_violation(base) <= 1e-6, "control: with the rows the 6 h bound holds"
    assert base.var("xE")[0] == pytest.approx(6.0 * base.var("xP")[0], rel=1e-6), "bound binds (non-vacuous fixture)"
    bad = g.lp_with(vres_dur, g.relax_rows("st_dur_hi"))
    assert duration_violation(bad) > 1.0, "dropping the rows lets storage exceed its data duration bound"


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (the `build` health family is not written yet)")
def test_m22_capex_health_row_reduced_cost_fails(vres_dur):
    sv = g.lp_with(vres_dur, g.relax_rows("st_dur_hi"))
    assert health_status(sv, "build.reduced_cost") == "fail"


# -------------------------------------------------------------------------------------------------------------- L1
L1_CASES = ["T1", "T2a", "T2b", "T2c", "T3a", "T3b", "T4", "rts_gmlc_x_green_cp"] + g.TOYS


@pytest.mark.parametrize("case", L1_CASES)
def test_l1_no_integer_columns_on_every_solved_case(case):
    sv, seen = g.integrality_seen(g.CASES / case)
    assert seen["passed"] and all(n == 0 for n in seen["passed"]), seen
    assert seen["held"] <= {0}, seen


def test_l1_x12_green_cp_clustered_run_is_linear(tmp_path):
    d = g.stage("rts_gmlc_x_green_cp", tmp_path, name="x12", switches=g.x_switches(12), version="F-0.5")
    sv, seen = g.integrality_seen(d)
    assert seen["passed"] and all(n == 0 for n in seen["passed"]) and seen["held"] <= {0}


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (`build.linear` health row, F-0.6 runs)")
def test_l1_build_linear_health_row_present(tmp_path):
    d = g.stage("T5b_screen", tmp_path, name="f06", version="F-0.6")
    sv, health, _ = g.solve_health(d, tmp_path / "out")
    rows = {r.check_id: r.status for r in health.checks.itertuples()}
    assert rows.get("build.linear") == "pass"
