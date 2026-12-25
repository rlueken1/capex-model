"""G8-7 data tests: `rts_gmlc_x_my_shift` and `rts_gmlc_x_my_shift_1z` (gate-8.md section 5 C8-2, owner q8, q9).

File consistency only (keys, coverage, provenance, pins, the two assumed shifts). The loader accepts the cases after G8-6
(`load_hourly_by_year`, formulation F-0.9 section 7.0.12 item 4), so nothing here calls `load_case`.
"""
from __future__ import annotations

import datetime as dt
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

CASES = Path(__file__).resolve().parents[1] / "cases"
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
YEARS = [2025, 2030, 2035, 2040]
VRE_FACTOR = {2025: 1.0, 2030: 1.5, 2035: 2.0, 2040: 2.0}
IDS = ["rts_gmlc_x_my_shift", "rts_gmlc_x_my_shift_1z"]


def manifest(case: str) -> dict:
    return yaml.safe_load((CASES / case / "case.yaml").read_text())


def table(case: str, name: str) -> pd.DataFrame:
    return pd.read_csv(CASES / case / manifest(case)["tables"][name]["file"])


@pytest.mark.parametrize("case", IDS)
def test_manifest_pins_and_table_choice(case):
    man = manifest(case)
    assert man["formulation_version"] == "F-0.9"
    base = manifest("rts_gmlc_x_my")
    assert man["switches"] == base["switches"]                      # same years, rho, tail, ts setting
    assert "load_hourly_by_year" in man["tables"] and "load_by_year" not in man["tables"]      # exactly one of the two (7.0.12 item 4)
    for name, entry in man["tables"].items():
        path = CASES / case / entry["file"]
        assert path.exists(), name
        if "sha256" in entry:
            assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], name
    if case.endswith("_1z"):
        assert "links" not in man["tables"]
    else:                                                           # costs by vintage and fuel are the rts_gmlc_x_my tables themselves
        for name in ("candidate_by_vintage", "fuel_by_year", "resources", "load", "availability"):
            assert man["tables"][name]["sha256"] == base["tables"][name]["sha256"]


@pytest.mark.parametrize("case", IDS)
def test_hourly_load_coverage_and_provenance(case):
    hourly, load, periods = table(case, "load_hourly_by_year"), table(case, "load"), table(case, "periods")
    zones = sorted(table(case, "zones")["zone_id"])
    assert list(hourly.columns) == ["zone", "year", "period_id", "t", "demand_mw"] + PROV
    assert not hourly.duplicated(["zone", "year", "period_id", "t"]).any()
    assert sorted(hourly["zone"].unique()) == zones and sorted(hourly["year"].unique()) == YEARS
    assert len(hourly) == len(zones) * len(YEARS) * len(periods) * 72 == len(YEARS) * len(load)
    for _, g in hourly.groupby(["zone", "year"]):                   # every source period x t exactly once
        assert set(zip(g["period_id"], g["t"])) == {(p, t) for p in periods["period_id"] for t in range(1, 73)}
    assert (hourly["demand_mw"] >= 0).all() and np.isfinite(hourly["demand_mw"]).all()
    assert not hourly[PROV].isna().any().any() and not (hourly[PROV].astype(str).apply(lambda c: c.str.strip()) == "").any().any()
    assert set(hourly["method"]) == {"assumed"} and set(hourly["confidence"]) == {"low"}
    assert hourly["basis"].str.contains("ASSUMED BANNER").all()
    sources = set(pd.read_csv(CASES / case / manifest(case)["tables"]["sources"]["file"])["source_id"])
    assert set(hourly["source_id"]) <= sources


@pytest.mark.parametrize("case", IDS)
def test_winter_weighted_growth(case):
    hourly, load, periods = table(case, "load_hourly_by_year"), table(case, "load"), table(case, "periods")
    start = periods.set_index("period_id")["source_start_date"].map(dt.date.fromisoformat)
    key = ["zone", "period_id", "t"]
    m = hourly.merge(load, on=key, suffixes=("", "_base"), validate="many_to_one")
    month = np.array([(start[p] + dt.timedelta(days=int((t - 1) // 24))).month for p, t in zip(m["period_id"], m["t"])])
    heat = np.isin(month, (12, 1, 2))
    n = m["year"].to_numpy() - 2025
    want = m["demand_mw_base"].to_numpy() * np.where(heat, 1.03 ** n, 1.01 ** n)
    assert np.abs(m["demand_mw"].to_numpy() - want).max() <= (2e-4 if case.endswith("_1z") else 6e-5)     # 4-decimal rounding (1z: sum of three)
    base_year = m[m["year"] == 2025]
    assert (base_year["demand_mw"] == base_year["demand_mw_base"]).all()
    assert heat[m["year"].to_numpy() == 2025].sum() == 91 * 24 * m["zone"].nunique()       # Dec + Jan + Feb of 2020 = 91 days


@pytest.mark.parametrize("case", IDS)
def test_existing_by_year(case):
    ex, res = table(case, "existing_by_year"), table(case, "resources")
    assert not ex.duplicated(["resource_id", "year"]).any()
    assert set(ex["resource_id"]) == set(res["resource_id"]) and sorted(ex["year"].unique()) == YEARS
    assert len(ex) == len(res) * len(YEARS)
    assert not ex[PROV].isna().any().any()
    assert set(ex["method"]) == {"assumed"} and set(ex["confidence"]) == {"low"}
    m = ex.merge(res[["resource_id", "status", "tech", "k0_mw"]], on="resource_id", suffixes=("", "_base"))
    cand = m["status"] == "candidate"
    assert (m.loc[cand, "k0_mw"] == 0).all()                         # DECISIONS 118: candidates never carry K0
    scaled = (m["status"] == "existing") & m["tech"].isin(["wind", "solar_pv", "solar_rtpv"])
    assert scaled.sum() == 60 * len(YEARS)                           # 4 wind + 25 PV + 31 rooftop PV units
    assert m.loc[scaled, "k0_mw"].to_numpy() == pytest.approx((m.loc[scaled, "k0_mw_base"] * m.loc[scaled, "year"].map(VRE_FACTOR)).to_numpy())
    assert (m.loc[~scaled, "k0_mw"] == m.loc[~scaled, "k0_mw_base"]).all()
    assert m.loc[scaled, "basis"].str.contains("ASSUMED BANNER").all()


def test_one_zone_conserves_the_three_zone_case():
    full, one = (table(c, "load_hourly_by_year") for c in IDS)
    assert set(one["zone"]) == {"rts"} and set(table(IDS[1], "resources")["zone"]) == {"rts"}
    a = full.groupby(["year", "period_id", "t"])["demand_mw"].sum()
    b = one.set_index(["year", "period_id", "t"])["demand_mw"]
    assert np.abs(a - b.reindex(a.index)).max() <= 1e-4
    ex = [table(c, "existing_by_year").groupby("year")["k0_mw"].sum() for c in IDS]
    assert ex[0].to_dict() == pytest.approx(ex[1].to_dict())
    cbv, res1 = table(IDS[1], "candidate_by_vintage"), table(IDS[1], "resources")
    assert set(cbv["resource_id"]) == set(res1.loc[res1["status"] == "candidate", "resource_id"])
    assert not cbv.duplicated(["resource_id", "build_year"]).any() and sorted(cbv["build_year"].unique()) == YEARS
    cost = ["capex_usd_mw", "capex_usd_mwh", "fom_usd_mw_yr", "fom_usd_mwh_yr"]
    tech = lambda c: table(c, "candidate_by_vintage").merge(table(c, "resources")[["resource_id", "tech"]])   # noqa: E731
    f3, f1 = (tech(c).groupby(["tech", "build_year"])[cost].first() for c in IDS)
    pd.testing.assert_frame_equal(f3, f1)                            # same cost by tech and vintage after the merge


def test_generator_is_documented_in_readme_and_assumptions():
    for case in IDS:
        text = (CASES / case / "README.md").read_text()
        assert "December" in text and "F-0.9" in text and "G8-6" in text
        ass = pd.read_csv(CASES / case / "assumptions.csv")
        assert {"S1", "S2", "S3"} <= set(ass["id"]) and "M4" not in set(ass["id"])
