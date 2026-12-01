"""G4-9 (DECISIONS 61(1)): fixed-commitment diagnostic on R4-C (rts_gmlc_px_cp vs PLEXOS noTX), independent scipy route
(tests/rts_compare.py, no capex import). With the PLEXOS commitment fixed (Pmin u^PX <= g <= cap u^PX), the LP-vs-PLEXOS
cost and mix gaps must close to C1 <= 2% and coal / gas CC <= 3 pp for the UC explanation of the Gate 4 C1/G1 fails to hold.
Diagnostic only: no model feature, no threshold of gate-4.md changes."""
import pytest

import rts_compare as rc

CASE, VAR = "rts_gmlc_px_cp", "notx"


@pytest.fixture(scope="module")
def diag():
    fx = rc.fixed_commitment_lp(CASE, VAR)
    cpx = rc.px_dispatch_cost(VAR, CASE)
    cd = rc.case_data(CASE)
    pxg = rc.ref_wide(VAR, "generation")[cd.res["resource_id"].tolist()]
    g1 = rc.g1_check(rc.tech_shares(fx["gen"], CASE), rc.tech_shares(pxg, CASE))
    return dict(fx=fx, cpx=cpx, c1=(cpx - fx["Z"]) / cpx, g1=g1)


def test_fixed_commitment_lp_is_a_lower_bound_and_serves_all_load(diag):
    # PLEXOS dispatch is feasible in the fixed-commitment LP (F0 + its own commitment), so Z_fix <= C^PX_our
    assert diag["fx"]["unserved_mwh"] == 0.0
    assert diag["fx"]["Z"] <= diag["cpx"] * (1 + 1e-6)


def test_fixed_commitment_closes_c1_below_2pct(diag):
    assert diag["c1"] <= 0.02, f"C1 with PLEXOS commitment fixed = {diag['c1']:.4%}"


@pytest.mark.parametrize("tech", ["coal", "gas_cc"])
def test_fixed_commitment_closes_g1_coal_gascc(diag, tech):
    assert diag["g1"].loc[tech, "abs_pp"] <= 3.0, diag["g1"].round(2).to_string()


def test_fixed_commitment_free_lp_gap_is_the_known_one(diag):
    # control: without fixed commitment the same harness gives the measured UC gap (evidence section 3: 7.14%)
    lp = rc.zonal_lp(CASE)
    cd = rc.case_data(CASE)
    z = float((lp["gen"] * cd.mc[lp["gen"].columns]).to_numpy().sum())
    assert abs((diag["cpx"] - z) / diag["cpx"] - 0.0714) <= 0.005
