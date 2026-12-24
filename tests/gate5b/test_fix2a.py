"""G5b-7-fix2a (verifier). Written from reports/gate-5b-spec-trace.md section 7 (F5b-7-1/-2/-3), docs/formulation.md section 4
"Storage at a power bound" (F-0.6 amendment 1) and DECISIONS 85 only. Fast tests; nothing here reads the builder's code beyond
public entry points (run_case, load_case, scripts/gate5_fullyear.fix_fleet)."""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import g5blib as g

TOL = 1e-9
STORE = "bat"


@pytest.fixture(scope="module")
def vres_runs(tmp_path_factory):
    """T5b_vres as declared (F-0.6) and the same data re-declared F-0.5 (identity case); out dirs kept for the CSVs."""
    # judges one degenerate vertex (store-at-bound ties F5b-1a-1, F-0.5 identity): presolve off (formulation §4, DECISIONS 103)
    with pytest.MonkeyPatch.context() as mp:
        import capex.solver
        mp.setitem(capex.solver.DEFAULT_HIGHS_OPTIONS, "presolve", "off")
        return _vres_runs(tmp_path_factory)


def _vres_runs(tmp_path_factory):
    from capex.run import run_case
    out = {}
    d06 = g.CASES / "T5b_vres"
    o06 = tmp_path_factory.mktemp("o06")
    sv, h, _ = run_case(d06, o06)
    out["06"] = (h, pd.read_csv(o06 / "price_setter.csv"), pd.read_csv(o06 / "storage.csv"), pd.read_csv(o06 / "capacity.csv"))
    d05 = g.stage("T5b_vres", tmp_path_factory.mktemp("s05"), name="T5b_vres_f05", version="F-0.5")
    o05 = tmp_path_factory.mktemp("o05")
    sv, h, _ = run_case(d05, o05)
    out["05"] = (h, pd.read_csv(o05 / "price_setter.csv"), pd.read_csv(o05 / "storage.csv"), pd.read_csv(o05 / "capacity.csv"))
    return out


# ------------------------------------------------------------------------------------------------- F5b-7-1 positive
def test_vres_f06_health_passes_and_unexplained_zero(vres_runs):
    h, ps, _, _ = vres_runs["06"]
    assert not [(r.check_id, r.detail) for r in h.checks.itertuples() if r.status == "fail"]
    assert h.status != "fail"
    assert (ps.primary_class == "UNEXPLAINED").sum() == 0


def test_vres_f06_store_at_power_bound_is_tie_or_rent(vres_runs):
    """Store at its power bound (c + d >= P - tol_q) with d > 0. (i) pi = k^dis = VOM + v/eta^d: TIE_AT_BOUND is matched, the store
    is the setter at cost k^dis, residual 0. (ii) pi > k^dis: the store is at cap with rent pi - k^dis, so CAPACITY_RENT is among
    the matched classes (never UNEXPLAINED)."""
    _, ps, st, cap = vres_runs["06"]
    P = float(cap.set_index("resource_id").loc[STORE, ["existing_mw", "new_mw"]].sum())
    m = st.merge(ps, left_on=["period", "t"], right_on=["period_id", "t"])
    at_bound = m[(m.discharge_mw + m.charge_mw >= P - 1e-3) & (m.discharge_mw > 1e-3)]
    assert len(at_bound) >= 30
    k_dis = at_bound.water_value_usd_mwh            # eta^d = 1 and VOM = 0 on T5b_vres, so k^dis = v
    tie = at_bound[(at_bound.price - k_dis).abs() <= 1e-6]
    rent = at_bound[(at_bound.price - k_dis) > 1e-6]
    assert len(tie) >= 30                           # the 30 hours of finding F5b-1a-1
    assert tie.all_classes.str.contains("TIE_AT_BOUND").all()
    assert tie.setter_ids.str.contains(STORE).all()
    assert (tie.residual.abs() <= 1e-6).all() and np.allclose(tie.setter_cost, tie.price, atol=1e-6)
    assert tie.setter_tech.eq(STORE).all() and tie.setter_fuel.eq("storage").all()
    assert not (at_bound.primary_class == "UNEXPLAINED").any()
    if len(rent):
        assert rent.all_classes.str.contains("CAPACITY_RENT").all()
    # every store-at-bound hour carries one of the two classes
    assert at_bound.all_classes.str.contains("TIE_AT_BOUND|CAPACITY_RENT").all()


def test_vres_f06_every_hour_has_a_class_and_price_unchanged(vres_runs):
    """No new class and no price change: the 72 hours' prices equal the F-0.5 re-declaration's exactly (LP unchanged)."""
    _, p6, _, _ = vres_runs["06"]
    _, p5, _, _ = vres_runs["05"]
    assert len(p6) == len(p5) == 72
    assert np.array_equal(p6.price.to_numpy(), p5.price.to_numpy())
    assert set(p6.primary_class) <= {"TIE_AT_BOUND", "CAPACITY_RENT", "MARGINAL_UNIT", "INVESTMENT_MARGIN"}


# --------------------------------------------------------------------------------------------- F-0.5 identity case
def test_vres_f05_declaration_has_no_storage_reclassification(vres_runs):
    """Amendment 1 is F-0.6 only (A10): the same case declared F-0.5 keeps the old behaviour — the 30 store-at-bound hours stay
    UNEXPLAINED and the store is never a setter."""
    h, ps, _, _ = vres_runs["05"]
    assert (ps.primary_class == "UNEXPLAINED").sum() == 30
    assert not ps.setter_ids.fillna("").str.contains(STORE).any()
    assert any(r.check_id == "price_setter.unexplained" and r.status == "fail" for r in h.checks.itertuples())


def test_vres_only_store_related_hours_change_between_versions(vres_runs):
    """Prices, weights and keys are identical. A primary class differs from F-0.5 only (a) where F-0.5 had UNEXPLAINED, or (b) where
    the store now matches TIE_AT_BOUND, which precedes CAPACITY_RENT in the section 4 class order (see FINDING note in the report:
    the spec sentence 'shares may move from UNEXPLAINED only' is narrower than its own class order)."""
    _, p6, _, _ = vres_runs["06"]
    _, p5, _, _ = vres_runs["05"]
    cols = ["zone", "period_id", "t", "price", "weight_hours"]
    pd.testing.assert_frame_equal(p6[cols], p5[cols])
    changed = p6.primary_class != p5.primary_class
    was_unexpl = p5.primary_class == "UNEXPLAINED"
    assert was_unexpl.sum() == 30 and (changed >= was_unexpl).all()
    other = changed & ~was_unexpl
    assert (p5.primary_class[other] == "CAPACITY_RENT").all()
    assert (p6.primary_class[other] == "TIE_AT_BOUND").all() and p6.setter_ids[other].str.contains(STORE).all()
    assert p6.all_classes[other].str.contains("CAPACITY_RENT").all()       # the earlier class stays recorded
    assert p6.primary_class[~changed].eq(p5.primary_class[~changed]).all()


@pytest.mark.parametrize("case", ["T2a", "T2b", "T2c"])
def test_earlier_version_storage_cases_have_no_storage_bound_class_change(case, tmp_path):
    """F-0.2 cases with storage: UNEXPLAINED stays 0 and the declared version is untouched (identity, A10)."""
    from capex.run import run_case
    sv, h, _ = run_case(g.CASES / case, tmp_path)
    ps = pd.read_csv(tmp_path / "price_setter.csv")
    assert (ps.primary_class == "UNEXPLAINED").sum() == 0
    assert not (tmp_path / "build_cert.csv").exists()          # absent for earlier versions


# --------------------------------------------------------------------------------------------------------- F5b-7-2
def _gate5_fullyear():
    spec = importlib.util.spec_from_file_location("gate5_fullyear", g.REPO / "scripts" / "gate5_fullyear.py")
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(g.REPO / "scripts"))
    spec.loader.exec_module(mod)
    return mod


def test_fix_fleet_accepts_integer_k0_columns():
    """F5b-7-2: integer k0_mw / xmax_mw (toy tables) must not raise TypeError; built candidates become existing at new_mw/new_mwh."""
    mod = _gate5_fullyear()
    res = pd.DataFrame({
        "resource_id": ["gas", "pv", "bat", "unbuilt"],
        "type": ["TH", "VRE", "ST", "VRE"],
        "status": ["existing", "candidate", "candidate", "candidate"],
        "k0_mw": [200, 0, 0, 0],
        "xmax_mw": [0, 1000, 500, 1000],
        "e0_mwh": [0, 0, 0, 0],
        "xmax_mwh": [0, 0, 5000, 0],
    })
    assert all(pd.api.types.is_integer_dtype(res[c]) for c in ("k0_mw", "xmax_mw", "e0_mwh", "xmax_mwh"))
    cap = pd.DataFrame({"resource_id": ["gas", "pv", "bat"], "new_mw": [0.0, 200.5, 100.25], "new_mwh": [0.0, 0.0, 1200.5]})
    out = mod.fix_fleet(res, cap).set_index("resource_id")
    assert list(out.index) == ["gas", "pv", "bat"]
    assert (out.status == "existing").all()
    assert out.loc["pv", "k0_mw"] == pytest.approx(200.5)
    assert out.loc["bat", "k0_mw"] == pytest.approx(100.25) and out.loc["bat", "e0_mwh"] == pytest.approx(1200.5)
    assert out.loc["gas", "k0_mw"] == 200
    assert (out[["xmax_mw", "xmax_mwh"]] == 0).all().all()


def test_fix_fleet_on_integer_k0_csv_roundtrip(tmp_path):
    """The same through a CSV of the case (pandas reads `200`, `0` as int64): the real T5b_vres resources table."""
    mod = _gate5_fullyear()
    res = pd.read_csv(g.CASES / "T5b_vres" / "resources.csv")
    res["k0_mw"] = res["k0_mw"].astype("int64")
    cap = pd.read_csv(g.CASES / "T5b_vres" / "resources.csv")[["resource_id"]].assign(new_mw=[0.0, 199.9999, 100.0], new_mwh=[0.0, 0.0, 1200.0])
    out = mod.fix_fleet(res, cap)
    assert set(out.status) == {"existing"} and len(out) == 3
    assert out.set_index("resource_id").loc["pv", "k0_mw"] == pytest.approx(199.9999)


# --------------------------------------------------------------------------------------------------------- F5b-7-3
def test_build_range_unknown_tech_is_dataerror_at_load_before_any_solve(tmp_path, monkeypatch):
    """F5b-7-3: an `audit.build_range` tech with no candidate column raises DataError at load; no solver is ever invoked."""
    from capex.data import load_case
    from capex.errors import DataError
    import capex.solver as solver
    calls = []
    monkeypatch.setattr(solver.HighsSolver, "solve", lambda self, lp: calls.append(1))
    d = g.stage("T5b_vres", tmp_path, name="br_bad", switches={"audit.build_range": ["pv", "nosuchtech"]})
    with pytest.raises(DataError, match="nosuchtech"):
        load_case(d)
    from capex.run import run_case
    with pytest.raises(DataError, match="nosuchtech"):
        run_case(d, tmp_path / "out")
    assert not calls


def test_build_range_known_tech_loads(tmp_path):
    from capex.data import load_case
    d = g.stage("T5b_vres", tmp_path, name="br_ok", switches={"audit.build_range": ["pv", "bat"]})
    load_case(d)
