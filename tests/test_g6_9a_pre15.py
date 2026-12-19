"""G6-9a verifier tests (C6-9, gate-6.md section 5; gate-5b.md section 2 "Negative control"): the pre-P15 case
`cases/rts_gmlc_x_pre15` (rts_gmlc_x as of git c1ccc5b, G5-3) must build nothing: Z_inv = 0 and every candidate's rent <= cost
(reduced cost >= 0, formulation certificate C3 / `build.bound_rent`), with every health check passing (C1-C9, L1, UNEXPLAINED).

Written from the spec only. Fast tier: the case is the faithful restore (inputs differ from today's `rts_gmlc_x` exactly by the
P15 changes X7 flat block and X8 retirements, nothing else). `ci` tier: the X(12) solve (~20 s) and its negative-control
criteria. X0 (full chronology) of the case runs on Actions (gate5b-expansion part=cert); G6-9b reads it.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
PRE = REPO / "cases" / "rts_gmlc_x_pre15"
NOW = REPO / "cases" / "rts_gmlc_x"
FLAT_MW = 2500.0                                   # P15 X7: flat block split over zones by mean load
X8_IDS = {"101_steam_3", "101_steam_4", "102_steam_3", "102_steam_4", "115_steam_1", "115_steam_2", "115_steam_3",
          "116_steam_1", "123_steam_2", "201_steam_3", "202_steam_3", "202_steam_4", "216_steam_1", "223_steam_1",
          "223_steam_2", "315_steam_1", "315_steam_2", "315_steam_3", "315_steam_4", "315_steam_5", "316_steam_1"}


# ------------------------------------------------------------------------------------------------ fast: faithful restore
def test_case_loads_and_is_pinned():
    from capex.data import load_case
    cfg = yaml.safe_load((PRE / "case.yaml").read_text())
    assert cfg["case_id"] == "rts_gmlc_x_pre15"
    assert (cfg.get("switches") or {}) == (yaml.safe_load((NOW / "case.yaml").read_text()).get("switches") or {})
    load_case(PRE)                                     # hash pins and schema checks are the loader's


def test_resources_are_today_plus_the_21_x8_units():
    pre = pd.read_csv(PRE / "resources.csv").set_index("resource_id")
    now = pd.read_csv(NOW / "resources.csv").set_index("resource_id")
    assert set(pre.index) - set(now.index) == X8_IDS
    assert set(now.index) <= set(pre.index)
    pd.testing.assert_frame_equal(pre.loc[now.index], now, check_dtype=False)
    assert pre.loc[sorted(X8_IDS), "status"].eq("existing").all()
    assert pre.loc[sorted(X8_IDS), "fuel"].isin({"oil", "coal"}).all()
    assert abs(pre.loc[sorted(X8_IDS), "k0_mw"].sum() - 1701.0) < 1.0          # X8: 1701 MW


def test_load_is_today_minus_the_flat_block():
    pre, now = pd.read_csv(PRE / "load.csv"), pd.read_csv(NOW / "load.csv")
    keys = [c for c in pre.columns if c not in ("demand_mw",)]
    assert list(pre.columns) == list(now.columns) and "demand_mw" in pre.columns
    m = pre.merge(now, on=keys, suffixes=("_pre", "_now"))
    assert len(m) == len(pre) == len(now)
    d = m["demand_mw_now"] - m["demand_mw_pre"]
    per_zone = d.groupby(m["zone"]).agg(["min", "max"])
    assert (per_zone["max"] - per_zone["min"]).max() < 0.01                       # flat per zone
    assert abs(per_zone["min"].sum() - FLAT_MW) < 0.1                             # sums to 2500 MW


def test_shared_tables_and_candidates_unchanged():
    cpre = yaml.safe_load((PRE / "case.yaml").read_text())["tables"]
    cnow = yaml.safe_load((NOW / "case.yaml").read_text())["tables"]
    for key in ("periods", "zones", "links", "finance", "availability", "availability_meta", "fuel_map", "fuel_prices"):
        assert (PRE / cpre[key]["file"]).resolve() == (NOW / cnow[key]["file"]).resolve(), key
    pre = pd.read_csv(PRE / "resources.csv")
    assert (pre["status"] == "candidate").sum() == 17


def test_provenance_complete():
    pre = pd.read_csv(PRE / "resources.csv")
    for c in ("source_id", "vintage", "method", "confidence", "basis"):
        assert pre[c].notna().all(), c
    lm = pd.read_csv(PRE / "load_meta.csv")
    assert lm["method"].eq("assumed").all() and lm["source_id"].notna().all()
    notes = pd.read_csv(PRE / "assumptions.csv")
    assert "N1" in set(notes["id"])                                               # restore recorded


# ------------------------------------------------------------------------------------------------ ci: the X(12) solve
@pytest.fixture(scope="module")
def x12(tmp_path_factory):
    sys.path.insert(0, str(REPO / "scripts"))
    from gate5_fullyear import stage_variant
    from capex.run import run_case
    base = tmp_path_factory.mktemp("pre15")
    case_dir = stage_variant("rts_gmlc_x_pre15", "X12", {"ts.mode": "clustered", "ts.n_periods": 12}, base)
    out = base / "out"
    run_case(case_dir, out)
    return out


@pytest.mark.ci
def test_negative_control_builds_nothing(x12):
    obj = pd.read_csv(x12 / "objective.csv")
    z_inv = obj.loc[obj["component"] == "Z_inv", "value_usd_yr"].sum()
    z = obj.loc[obj["component"] == "total", "value_usd_yr"].sum()
    assert abs(z_inv) <= 1e-6 * abs(z)
    cap = pd.read_csv(x12 / "capacity.csv")
    assert cap["new_mw"].fillna(0).abs().max() <= 1e-6
    assert cap["new_mwh"].fillna(0).abs().max() <= 1e-6


@pytest.mark.ci
def test_negative_control_rent_le_cost(x12):
    cert = pd.read_csv(x12 / "build_cert.csv")
    assert len(cert) == 17
    assert (cert["status"] == "at_zero").all()
    assert (cert["rent"] <= cert["c_lp"] * (1 + 1e-6) + 1e-6).all()               # reduced cost >= 0 (C3)
    assert np.allclose(cert["c_lp"], cert["c_data"], rtol=1e-9)


@pytest.mark.ci
def test_negative_control_health(x12):
    h = pd.read_csv(x12 / "health.csv")
    assert not (h["status"] == "fail").any(), h[h["status"] == "fail"]
    st = h.set_index("check_id")["status"]
    assert st["build.linear"] == "pass" and st["price_setter.unexplained"] == "pass"
    assert st["strong_duality"] == "pass" and st["build.bound_rent"] == "pass"
