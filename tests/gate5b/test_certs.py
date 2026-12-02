"""Gate 5b section 4: optimality certificates C1-C9, recomputed by the verifier from case CSVs (own annuity function,
`g5blib.c_data`) and unscaled duals times availability read from the case (`g5blib.certificates`), never from matrix
coefficients. C1 and C7 as health rows and every `build_cert.csv` / `build_cert_summary.csv` check need G5b-4a (the code does
not write them yet): strict xfail citing Gate 5b. Everything else is judged now."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

import g5blib as g

EXACT, STANDARD = 1e-6, 1e-5
RUNS = [(n, "toy") for n in g.TOYS] + [("rts_gmlc_x_green_cp", "x0"), ("rts_gmlc_x_green_cp", "x12"),
                                       pytest.param(("rts_gmlc_x", "x12"), marks=pytest.mark.slow, id="rts_gmlc_x-x12"),
                                       pytest.param(("rts_gmlc_x_hgas", "x12"), marks=pytest.mark.slow, id="rts_gmlc_x_hgas-x12")]


@pytest.fixture(scope="module")
def run_of(solved, staged_solve):
    def get(case, kind):
        if kind in ("toy", "x0"):
            return solved(case), g.CASES / case
        return staged_solve(case, "x12", switches=g.x_switches(12), version="F-0.5")
    return get


def tol_of(sv):
    return EXACT if sv.case.audit_profile == "exact" else STANDARD


@pytest.fixture(params=RUNS, ids=lambda r: "-".join(r) if isinstance(r, tuple) else None)
def cert(request, run_of):
    case, kind = request.param
    sv, d = run_of(case, kind)
    return sv, d, g.certificates(sv, d)


def test_c2_zero_profit_interior(cert):
    sv, d, c = cert
    inter = c.rows[c.rows["status"] == "interior"]
    if not len(inter):                       # T5b_arb_b builds nothing by design: every column must then be at zero
        assert (c.rows["status"] == "at_zero").all()
    assert (inter["rel_gap"] <= tol_of(sv)).all(), inter[["resource_id", "column", "c_data", "rent", "rel_gap"]]


def test_c3_rent_vs_cost_at_bounds(cert):
    sv, d, c = cert
    z = c.rows[c.rows["status"] == "at_zero"]
    assert (z["rent"] <= z["c_data"] * (1 + 1e-6)).all(), z[["resource_id", "column", "c_data", "rent"]]
    m = c.rows[c.rows["status"] == "at_max"]
    assert (m["rent"] >= m["c_data"] * (1 - 1e-6)).all()
    # reduced costs have the matching sign (interval test for storage at P=E=0: each column separately)
    assert (z["s_solver"] >= -1e-6 * z["c_data"]).all()
    assert (m["s_solver"] <= 1e-6 * m["c_data"]).all()


def test_c4_cost_recompute(cert):
    sv, d, c = cert
    assert len(c.rows) > 0
    gap = (c.rows["c_data"] - c.rows["c_lp"]).abs() / c.rows["c_data"]
    assert (gap <= 1e-9).all(), c.rows.assign(gap=gap)[["resource_id", "column", "c_data", "c_lp", "gap"]]


def test_c5_revenue_identity(cert):
    sv, d, c = cert
    cd = g.c_data(d)
    rows = g.revenue_identity(sv, cd, d)
    assert rows or len(sv.case.storage.ids)
    for r in rows:
        assert r["gap"] <= 1e-6, r
    # storage: sum w [pi (d - c) - VOM d] = R^P P + R^E E, P = P0 + xP, E = E0 + xE
    st = sv.case.storage
    if len(st.ids):
        pi = g.pi_hourly(sv)
        sr = g.storage_rents(sv).set_index("resource_id")
        ch, dis = sv.var("ch"), sv.var("dis")
        xp, xe = sv.var("xP"), sv.var("xE")
        for i, rid in enumerate(st.ids):
            if rid not in set(cd["resource_id"]):
                continue
            z = int(st.zone[i])
            lhs = float((sv.case.w[:, None] * (pi[z] * (dis[i] - ch[i]) - st.vom[i] * dis[i])).sum())
            rhs = sr.loc[rid, "rp"] * (st.p0[i] + xp[i]) + sr.loc[rid, "re"] * (st.e0[i] + xe[i])
            assert abs(lhs - rhs) <= 1e-6 * max(1.0, abs(rhs)), (rid, lhs, rhs)


def test_c6_money_closure(cert):
    """sum w pi D = Z^LP + sum_exist R K0 + sum_at_max (R-C) Xmax + CR + BR; terms reported in the failure message."""
    sv, d, c = cert
    s = c.summary
    cr, br = g.congestion_rent(sv), g.blackout_rent(sv)
    rhs = s["z_lp"] + s["existing_rent"] + s["at_max_rent"] + cr + br
    assert abs(s["money"] - rhs) <= 1e-7 * abs(s["money"]), dict(**s, cr=cr, br=br, rhs=rhs)


def test_c9_reduced_cost_recompute(cert):
    sv, d, c = cert
    gap = (c.rows["s_recomp"] - c.rows["s_solver"]).abs()
    assert (gap <= 1e-6 * c.rows["c_data"]).all(), c.rows.assign(gap=gap)[["resource_id", "column", "s_solver", "s_recomp", "gap"]]


def dual_objective(sv) -> float:
    """C1 by own arithmetic: sum_i b_i y_i + sum_j bound_j s_j over active bounds, all unscaled (formulation 3 check 2)."""
    y, s = sv.y, sv.s
    lo, hi, clo, chi = sv.row_lo, sv.row_hi, sv.col_lo, sv.col_hi
    tot = 0.0
    for i in np.flatnonzero(y != 0.0):
        b = lo[i] if y[i] > 0 else hi[i]
        if not np.isfinite(b):
            assert abs(y[i]) <= 1e-6, ("dual on an infinite row bound", i, y[i])      # sign noise on an inactive row
            continue
        tot += b * y[i]
    for j in np.flatnonzero(s != 0.0):
        b = clo[j] if s[j] > 0 else chi[j]
        if not np.isfinite(b):
            assert abs(s[j]) <= 1e-6, ("reduced cost on an infinite column bound", j, s[j])
            continue
        tot += b * s[j]
    return float(tot)


def test_c1_strong_duality_recomputed(cert):
    """C1 (own arithmetic, no `build_cert_summary.csv`): |Z_dual - Z_primal| / |Z| <= 1e-7 on the LP objective."""
    sv, d, c = cert
    zd = dual_objective(sv)
    assert abs(zd - sv.z_lp) <= 1e-7 * abs(sv.z_lp), (zd, sv.z_lp)


def test_c7_solver_status_optimal(cert):
    sv, d, c = cert
    assert sv.sol.optimal and str(sv.sol.status) == "Optimal"


# ------------------------------------------------------------------------ C1/C7 and build_cert.csv: need G5b-4a


@pytest.fixture(scope="module")
def f06_run(tmp_path_factory):
    cache = {}

    def get(case):
        if case not in cache:
            d = g.stage(case, tmp_path_factory.mktemp(f"f06_{case}"), name=f"{case}_f06", version="F-0.6")
            out = tmp_path_factory.mktemp(f"f06_out_{case}")
            sv, health, _ = g.solve_health(d, out)
            cache[case] = (sv, health, d, out)
        return cache[case]
    return get


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (build_cert.csv, build_cert_summary.csv and the `build` health family are not written yet)")
@pytest.mark.parametrize("case", g.TOYS)
def test_build_cert_csv_matches_verifier_recompute(case, f06_run):
    sv, health, d, out = f06_run(case)
    bc = pd.read_csv(out / "build_cert.csv")
    for col in ("resource_id", "zone", "tech", "column", "x", "x_max", "status", "c_data", "c_lp", "rent", "s_solver",
                "s_recomp", "rel_gap", "pass"):
        assert col in bc.columns, col
    mine = g.certificates(sv, d).rows.set_index(["resource_id", "column"])
    for r in bc.itertuples():
        key = (r.resource_id, r.column if r.column != "xP+dxE" else "xP")
        if key not in mine.index:
            continue
        m = mine.loc[key]
        assert r.c_data == pytest.approx(m["c_data"], rel=1e-9)
        assert r.rent == pytest.approx(m["rent"], rel=1e-6, abs=1e-3)
        assert r.status == m["status"]
    assert bc["pass"].astype(bool).all()


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (build_cert.csv, build_cert_summary.csv and the `build` health family are not written yet)")
@pytest.mark.parametrize("case", g.TOYS)
def test_build_health_rows_and_c1_c6_c7_terms(case, f06_run):
    sv, health, d, out = f06_run(case)
    ids = {r.check_id: r.status for r in health.checks.itertuples()}
    for cid in ("build.dual_objective", "build.zero_profit_data", "build.bound_rent", "build.cost_recompute",
                "build.revenue_identity_data", "build.money_closure", "build.solver_infeas", "build.reduced_cost",
                "build.linear"):
        assert ids.get(cid) == "pass", (cid, ids.get(cid))
    summ = pd.read_csv(out / "build_cert_summary.csv")
    assert {"term", "value", "unit"} <= set(summ.columns)
    assert len(summ), "C1, C6, C7 run-level terms"


@pytest.mark.xfail(strict=True, reason="Gate 5b: needs G5b-4a (build_cert.csv, build_cert_summary.csv and the `build` health family are not written yet)")
def test_c7_infeasibility_recorded_and_small(f06_run):
    sv, health, d, out = f06_run("T5b_screen")
    summ = pd.read_csv(out / "build_cert_summary.csv").set_index("term")["value"]
    pr = [t for t in summ.index if "primal" in t and "infeas" in t]
    du = [t for t in summ.index if "dual" in t and "infeas" in t]
    assert pr and du
    assert summ[pr[0]] <= 1e-7 and summ[du[0]] <= 1e-7


# ----------------------------------------------------------------------------------------------------------- C8
def test_c8_full_chronology_dominance_on_green_cp(staged_solve, tmp_path):
    """C8 / Q16 / Q17 on the copper-plate greenfield case (cheap): the X(12) fleet dispatched over the full 122-block year
    costs at least the X0 optimum (1 - 1e-7) and the regret stays within the Q16 bound of 1%. Q17 (USE) is only reported."""
    case = "rts_gmlc_x_green_cp"
    x0 = g.solve(g.CASES / case)
    x12, d12 = staged_solve(case, "x12", switches=g.x_switches(12), version="F-0.5")
    cd = g.c_data(g.CASES / case).set_index("resource_id")
    fleet = dict(zip(x12.case.gen.ids, x12.var("x")))

    def fix(df):
        for rid, v in fleet.items():
            m = df["resource_id"] == rid
            df.loc[m, "k0_mw"] = v
            df.loc[m, "xmax_mw"] = 0.0
            df.loc[m, "status"] = "existing"
        return df
    dfy = g.stage(case, tmp_path, name="fy", edits={"resources": fix})
    fy = g.solve(dfy)
    z_fy = fy.z_lp + sum(cd.loc[r, "c_p"] * v for r, v in fleet.items())
    z_x0 = x0.z_lp
    assert z_fy >= z_x0 * (1 - 1e-7), (z_fy, z_x0)
    assert (z_fy - z_x0) / z_x0 <= 0.01, "Q16 regret"
    # Q17 is the G5b-6 harness item (not judged here); the number is reported so the finding is not lost.
    use_fy = float((fy.case.w[:, None] * fy.var("use")[0]).sum())
    use_x0 = float((x0.case.w[:, None] * x0.var("use")[0]).sum())
    e_annual = float((x0.case.w[None, :, None] * x0.case.demand).sum())
    if use_fy > 1.25 * use_x0 + 1e-6 * e_annual:
        import warnings
        warnings.warn(f"Q17 would fail on {case}: USE_FY(12) = {use_fy:.1f} MWh vs USE_X0 = {use_x0:.1f} MWh "
                      f"(limit {1.25 * use_x0 + 1e-6 * e_annual:.1f}); G5b-6 judges Q17", stacklevel=1)
