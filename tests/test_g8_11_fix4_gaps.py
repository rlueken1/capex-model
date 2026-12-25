"""Verifier tests, G8-11-fix4: remaining test gaps of reports/gate-8-spec-trace.md (F8-11-A-9, F8-11-B-1, B-2). Written from
formulation 7.0.11 item 8 (g1-g3), 7.0.12, 7.0.15 item 9 and 7.0.16 item 5. Tests only; toys and helpers are those of the
G8-3, G8-5, G8-11-fix1 and G8-11-fix3 tests.

Fault seams (test-only monkeypatches):
  - per_year wrong fleet: `capex.multiyear.periods.year_tables` (the year's source data of the transform) is handed the first
    year's K0 for every year; the audit (`ts_audit`) does not go through it.
  - g1 (iv), g2: `chain_io.totals` returns a scaled Z^eval or Z^PF.
  - g3: `foresight.window_fingerprint` (windows no longer pairwise different); `chain_io.chain_fingerprint` (the chain
    fingerprint no longer equals its recompute).
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from test_g8_11_fix1 import AE, AP, E_MWH, P_MW, _storage_toy
from test_g8_11_fix3_per_year import NAME, SW, YEARS, _multi
from test_g8_3_foresight import MODES, Run, stage
from test_g8_5_per_year_perpetuity import Run as PerYearRun, stage as per_year_stage


# ================================================================ per_year wrong-fleet mutant (7.0.12; F8-11-B-2)
def test_per_year_first_year_fleet_mutant_fails_ts_year(tmp_path, monkeypatch):
    from capex.multiyear import periods
    orig, hits = periods.year_tables, []

    def first_year_fleet(tables, inputs, k, zones):
        wrong = np.repeat(inputs.k0[:, :1], inputs.k0.shape[1], axis=1)
        hits.append(not np.array_equal(wrong[:, k], inputs.k0[:, k]))
        return orig(tables, dataclasses.replace(inputs, k0=wrong), k, zones)

    monkeypatch.setattr(periods, "year_tables", first_year_fleet)
    switches = {**SW, "my.mode": "multi", "my.years": YEARS, "my.tail_years": 1, "my.discount_rate": 0.0,
                "my.ts": "per_year"}
    cd = per_year_stage(NAME, tmp_path, switches=switches, version="F-0.9", edit=_multi)
    r = PerYearRun(cd, tmp_path / "out")
    assert any(hits), "vacuity guard: at least one year was fed a fleet that is not its own"
    assert r.status("my.ts_year") == "fail", r.failing()


# ================================================================ fail sides of the chain checks (7.0.11 item 8)
def _row(r: Run, check_id: str):
    return r.health().set_index("check_id").loc[check_id]


def _scaled_total(monkeypatch, field: str, factor: float) -> None:
    """One chain total (`z_eval` or `z_pf`) scaled where the chain runner reads it; every LP and its own checks are untouched."""
    from capex.multiyear import chain_io
    orig = chain_io.totals

    def totals(chain):
        t = orig(chain)
        return dataclasses.replace(t, **{field: getattr(t, field) * factor})

    monkeypatch.setattr(chain_io, "totals", totals)


def _seed(monkeypatch, fault: str) -> str:
    """Seed one fault; returns the check_id that must fail."""
    from capex.multiyear import chain_io, foresight
    if fault == "g1_iv":
        _scaled_total(monkeypatch, "z_eval", 1.001)
        return "my.chain"
    if fault == "g2":
        _scaled_total(monkeypatch, "z_pf", 1.5)              # Z_PF x 1.5 exceeds the myopic Z_eval in both toys
        return "my.regret_sign"
    if fault == "g3_same_windows":
        monkeypatch.setattr(foresight, "window_fingerprint", lambda *a: "0" * 64)
    else:
        monkeypatch.setattr(chain_io, "chain_fingerprint", lambda chain: "0" * 64)
    return "my.fingerprint"


FAULTS = ["g1_iv", "g2", "g3_same_windows", "g3_chain_sha"]
CHAIN_ROWS = ("my.chain", "my.regret_sign", "my.fingerprint")


@pytest.mark.parametrize("name", ["T7f", "T8b"])
def test_control_myopic_chain_checks_pass(tmp_path, name):
    r = Run(stage(name, tmp_path, **MODES["myopic"]), tmp_path / "out")
    assert {c: r.status(c) for c in CHAIN_ROWS} == {c: "pass" for c in CHAIN_ROWS}
    assert r.run_json()["valid"] is True


@pytest.fixture(scope="module", params=[(n, f) for n in ("T7f", "T8b") for f in FAULTS], ids=lambda p: "-".join(p))
def faulty(request, tmp_path_factory):
    name, fault = request.param
    tmp = tmp_path_factory.mktemp(f"fix4_{name}_{fault}")
    with pytest.MonkeyPatch.context() as mp:
        check = _seed(mp, fault)
        r = Run(stage(name, tmp, **MODES["myopic"]), tmp / "out")
    return fault, check, r


def test_seeded_fault_fails_exactly_its_chain_row(faulty):
    fault, check, r = faulty
    row = _row(r, check)
    assert r.status(check) == "fail", r.failing()
    assert r.failing() == [check], "the seam touches one chain quantity only"
    assert r.run_json()["health"] == "fail"
    assert {c: r.status(c) for c in CHAIN_ROWS if c != check} == {c: "pass" for c in CHAIN_ROWS if c != check}
    if fault == "g1_iv":
        assert str(row["detail"]).endswith("failed legs: iv") and float(row["value"]) == 1.0, row["detail"]
    if fault == "g2":
        assert float(row["value"]) > 1e-7, row["detail"]


def test_seeded_fault_makes_run_health_fail_and_cli_nonzero(faulty, tmp_path, monkeypatch):
    """7.0.16 item 4 (corrected): a failing chain row other than `my.regret_runs` gives run.json `health` = "fail" and a
    nonzero CLI exit code; `valid` is the 8.10 fingerprint flag, not a health summary."""
    from capex.cli import main
    fault, check, r = faulty
    assert r.status(check) == "fail", "harness control"
    assert r.run_json()["health"] == "fail"
    assert _seed(monkeypatch, fault) == check
    assert main(["run", str(r.cd), "--out", str(tmp_path / "cli")]) != 0


# ================================================================ stranded value of a storage chain (7.0.15.9, 7.0.16.5)
def test_storage_chain_stranded_from_own_arithmetic_on_output_tables(tmp_path):
    """stranded = sum over columns of c_case x^ minus the PV rent of the chain duals, netted over xP and xE. c_case from
    `annualization.cfix` (rho = 0: one annuity per year alive, 2025 and 2026), rents from `rents.csv` (rent_pwr per MW,
    rent_en per MWh, each year from its decision window), omega from `pv_cost_by_year`."""
    r = Run(stage("T7h", tmp_path, edit=_storage_toy, **MODES["myopic"]), tmp_path / "out")
    ann = r.csv("annualization")
    ann = ann[(ann.resource_id == "sto") & (ann.vintage == 2025)].set_index("component").cfix
    builds = r.csv("builds")
    builds = builds[(builds.resource_id == "sto") & (builds.vintage == 2025)].set_index("column").x
    rents = r.csv("rents")
    rents = rents[rents.resource_id == "sto"].set_index("year")
    omega = r.csv("pv_cost_by_year")
    omega = omega[omega.component != "total"].dropna(subset=["omega"]).astype({"year": int}).groupby("year").omega.first()
    years = [2025, 2026]                                              # n = L = 2: the 2025 vintage is alive in both
    cost = sum(omega[y] * (ann["P"] * builds["xP"] + ann["E"] * builds["xE"]) for y in years)
    rent = sum(omega[y] * (rents.rent_pwr[y] * builds["xP"] + rents.rent_en[y] * builds["xE"]) for y in years)
    assert cost == pytest.approx(2 * (AP * P_MW + AE * E_MWH), rel=1e-6), "closed form of the case cost"
    assert rent == pytest.approx(AP * P_MW + AE * E_MWH, rel=1e-6), "closed form: one annuity of two is repaid"
    s = r.csv("unrecovered")
    s = s[(s.resource_id == "sto") & (s.vintage == 2025)].set_index("column")
    assert s.loc["xP", "unrecovered_usd"] == pytest.approx(max(0.0, cost - rent), rel=1e-9)
    assert np.isnan(s.loc["xE", "unrecovered_usd"]), "the xE row's unrecovered_usd is blank"
