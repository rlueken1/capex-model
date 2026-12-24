"""Builder's own unit tests for G8-6 (formulation 7.0.5 F-0.9 perpetuity, 7.0.12): small functions only; the judging tests
are the verifier's `tests/test_g8_5_per_year_perpetuity.py`."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from capex import econ, ts
from capex.data import load_case
from capex.multiyear.config import MyConfig
from capex.multiyear.data import YearInputs, annuity_pv
from capex.multiyear.periods import year_tables
from capex.multiyear.ts_audit import _own_factor, year_source
from capex.ts.profiles import factors

CASES = Path(__file__).resolve().parents[2] / "cases"


def test_pv_perpetuity_is_the_limit_of_pv_factor():
    assert econ.pv_perpetuity(0.05, 2025, 2025) == pytest.approx(21.0, rel=1e-14)
    assert econ.pv_perpetuity(0.05, 2035, 2025) == pytest.approx(econ.pv_factor(0.05, 2035, 2000, 2025), rel=1e-12)


def test_annuity_pv_rules():
    old = MyConfig((2025, 2030, 2035), 5, 0.05, "perpetuity")
    new = MyConfig((2025, 2030, 2035), 5, 0.05, "perpetuity", perpetual_annuity=True)
    n_years = econ.pv_factor(0.05, 2030, 20, 2025)
    assert annuity_pv(old, 2030, 20, np.inf, 2025, True) == n_years                     # F-0.8 case: n annuities (A10)
    assert annuity_pv(new, 2030, 20, np.inf, 2025, False) == n_years                    # dead before y_N
    assert annuity_pv(new, 2030, 20, np.inf, 2025, True) == econ.pv_perpetuity(0.05, 2030, 2025)
    assert annuity_pv(new, 2030, 20, 2034, 2025, True) == econ.pv_factor(0.05, 2030, 5, 2025)      # a truncated window


def test_year_tables_scale_load_fuel_and_fleet():
    tables = {"load": pd.DataFrame({"zone": ["A", "B"], "period_id": "p", "t": 1, "demand_mw": [10.0, 20.0]}),
              "fuel_prices": pd.DataFrame({"fuel_hub": ["h"], "period_id": "p", "t": 1, "price_usd_mmbtu": [3.0]}),
              "resources": pd.DataFrame({"resource_id": ["w", "g"], "k0_mw": [1.0, 2.0]})}
    inputs = YearInputs(("h",), np.array([[1.0, 2.0], [1.0, 3.0]]), None, np.array([[1.0, 1.5]]),
                        np.array([[1.0, 5.0], [2.0, 0.0]]), np.zeros((2, 2)))
    out = year_tables(tables, inputs, 1, ["A", "B"])
    assert list(out["load"]["demand_mw"]) == [20.0, 60.0] and list(out["fuel_prices"]["price_usd_mmbtu"]) == [4.5]
    assert list(out["resources"]["k0_mw"]) == [5.0, 0.0] and list(tables["resources"]["k0_mw"]) == [1.0, 2.0]


def test_audit_factor_agrees_with_the_transform_factor():
    rng = np.random.default_rng(0)
    pre, w, forced = rng.uniform(50, 150, (2, 4, 72)), np.array([60.0, 1.0, 59.67, 1.0]), np.array([False, True, False, True])
    total = (pre.sum(axis=2) * w).sum(axis=1) * np.array([1.03, 1.0])
    assert np.allclose(_own_factor(total, pre, w, forced), factors(total, pre, w, forced), rtol=1e-15, atol=0.0)
    assert _own_factor(total, pre, w, forced)[1] == 1.0


def test_t8f_year_cases_carry_their_own_periods_and_the_audit_source_matches():
    case = load_case(CASES / "T8f")
    blocks = [list(c.ts.rep_block + 1) for c in case.my.cases]
    assert blocks == [[1, 40], [1, 90]] and all(c.w.tolist() == [121.0, 1.0] for c in case.my.cases)
    assert list(ts.output_tables(case)) == ["periods_by_year", "block_map", "ts_fit", "ts_rescale"]
    load = year_source(case, 2026)["load"]
    assert set(load.loc[load["demand_mw"] == 150.0, "period_id"]) == {"p090"}
