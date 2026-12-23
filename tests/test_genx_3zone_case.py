"""Smoke tests for `cases/genx_3zone` (G6-7a): the GenX `1_three_zones` example converted by `scripts/convert_genx.py`.

Checks only that the converted case loads, is fully provenanced, records its source (tag + commit + licence), encodes the matched
options of docs/gates/gate-6.md section 4, and solves to a healthy optimum in the fast tier (about 2 s). It does NOT compare against
GenX (that is G6-7b / G6-8) and pins no result values beyond sanity bands and the annualisation-override identity.
"""
from __future__ import annotations

import filecmp
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
CASE = REPO / "cases" / "genx_3zone"
GENX_SRC = Path("/tmp/genx_src/g/example_systems/1_three_zones")
PIN_TAG = "v0.4.5"
PIN_COMMIT = "c1000b9ce47d9c2bb616bf6914b7664f1bced6d0"
P_FIELDS = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]


@pytest.fixture(scope="module")
def manifest():
    return yaml.safe_load((CASE / "case.yaml").read_text())


@pytest.fixture(scope="module")
def case():
    from capex.data import load_case
    return load_case(CASE)


@pytest.fixture(scope="module")
def solved(tmp_path_factory):
    from capex.run import run_case
    out = tmp_path_factory.mktemp("genx_3zone_out")
    sv, health, _ = run_case(CASE, out)
    return sv, health, out


# ------------------------------------------------------------------------------------------------ source and options
def test_case_records_tag_commit_and_licence(manifest):
    src = manifest["source"]
    assert src["tag"] == PIN_TAG and src["commit"] == PIN_COMMIT
    assert src["example"] == "example_systems/1_three_zones"
    assert "GPL" in src["license"] and len(src["license_sha256"]) == 64
    assert "no GenX code copied" in src["data_use"]
    readme = (CASE / "README.md").read_text()
    assert PIN_TAG in readme and PIN_COMMIT in readme and "ANNUALISATION OVERRIDE" in readme
    notes = pd.read_csv(CASE / "assumptions.csv")
    g1 = notes[notes["id"] == "G1"]["value"].iloc[0]
    assert PIN_TAG in g1 and PIN_COMMIT in g1
    files = pd.read_csv(CASE / "source_files.csv")
    assert files["sha256"].str.len().eq(64).all() and len(files) >= 8
    spec = importlib.util.spec_from_file_location("convert_genx", REPO / "scripts" / "convert_genx.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["convert_genx"] = mod
    spec.loader.exec_module(mod)
    assert (mod.PIN_TAG, mod.PIN_COMMIT) == (PIN_TAG, PIN_COMMIT)


def test_matched_options_in_manifest(manifest, case):
    sw = manifest["switches"]
    assert sw["ts.mode"] == "clustered" and sw["ts.n_periods"] == 16          # frozen N, DECISIONS 98
    assert not any(k.startswith("ts.shoulder") for k in sw)                   # k = 0
    assert str(sw["storage.inter_period"]) == "off"
    assert not any(k.startswith(("tx.", "uc.", "policy.", "reserves.", "retire.")) for k in sw)
    assert case.voll == pytest.approx(50000.0)                                # GenX first-segment Voll x cost fraction, one segment
    assert len(case.periods) == 16 and len(case.zones) == 3
    assert len(pd.read_csv(CASE / "links.csv")) == 2


def test_annualisation_override_is_flagged_and_exact(case):
    res = pd.read_csv(CASE / "resources.csv").set_index("resource_id")
    ann = case.annualization
    assert set(ann["basis"]) == {"cfix_override"}                              # annualisation bypassed for every candidate
    assert "capex_usd_mw" not in res.columns and "life_yr" not in res.columns   # no capex x CRF path left on any candidate
    for rid_, r in res.iterrows():
        power = ann[(ann["resource_id"] == rid_) & (ann["component"].isin(["cap", "P"]))]["cfix"].iloc[0]
        assert power == pytest.approx(r["x_genx_inv_usd_mw_yr"] + r["x_genx_fom_usd_mw_yr"])
        if r["type"] == "ST":
            e = ann[(ann["resource_id"] == rid_) & (ann["component"] == "E")]["cfix"].iloc[0]
            assert e == pytest.approx(r["x_genx_inv_usd_mwh_yr"] + r["x_genx_fom_usd_mwh_yr"])
    assert (res["cfix_override_usd_mw_yr"] > 0).all()
    notes = pd.read_csv(CASE / "assumptions.csv")
    assert "annualisation_override" in set(notes["parameter"])


def test_fuel_prices_are_daily(case):
    fp = pd.read_csv(CASE / "fuel_prices.csv")
    full = fp[fp["period_id"] != "p122"]
    daily = full.assign(day=(full["t"] - 1) // 24).groupby(["fuel_hub", "period_id", "day"])["price_usd_mmbtu"].nunique()
    assert (daily == 1).all()                                                  # one value per 24-h day
    assert len(pd.read_csv(CASE / "fuel_prices_daily.csv")) == 3 * 365


# ------------------------------------------------------------------------------------------------ provenance
def test_every_resource_has_provenance(case, manifest):
    res = pd.read_csv(CASE / "resources.csv")
    assert len(res) == 10 and set(res["status"]) == {"candidate"}
    assert res[P_FIELDS].notna().all().all()
    assert set(res["method"]) <= {"observed", "derived"}
    rp = case.resolved_provenance
    rr = rp[rp["table"] == "resources"]
    assert set(rr["row_key"]) == set(res["resource_id"])
    assert rr[P_FIELDS].notna().all().all()
    assert set(rr["source_id"]) == {"genx_examples"} and set(rr["method"]) <= {"observed", "derived"}
    d = rr[rr["method"] == "derived"]
    assert d["est_level"].notna().all() and d["basis"].str.len().gt(20).all()
    for table in ("load_meta", "links", "availability_meta", "fuel_prices_meta"):
        t = rp[rp["table"] == table]
        assert len(t) > 0 and t[P_FIELDS].notna().all().all()
    # every VRE has an availability series, every hub a price series, every zone a load series
    assert set(pd.read_csv(CASE / "availability_meta.csv")["resource_id"]) == set(res[res["type"] == "VRE"]["resource_id"])
    assert set(pd.read_csv(CASE / "fuel_prices_meta.csv")["fuel_hub"]) == set(res["fuel"].dropna())
    assert set(pd.read_csv(CASE / "load_meta.csv")["zone"]) == set(case.zones)
    # the assumed items are the documented ones only
    notes = pd.read_csv(CASE / "assumptions.csv")
    assert notes[["id", "parameter", "method", "confidence", "basis"]].notna().all().all()
    assert not ((notes["method"] == "assumed") & (notes["confidence"] == "high") & notes["id"].isin(["G2", "G3"])).any()


def test_converter_reproduces_the_case(tmp_path):
    if not GENX_SRC.exists():
        pytest.skip("Gate 6 G6-7a: GenX clone not available (/tmp/genx_src/g); the reproduction runs in the G6-7b workflow")
    spec = importlib.util.spec_from_file_location("convert_genx_run", REPO / "scripts" / "convert_genx.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main([str(GENX_SRC), "--out", str(tmp_path / "c")]) == 0
    names = sorted(p.name for p in (tmp_path / "c").iterdir())
    assert names == sorted(p.name for p in CASE.iterdir())
    for n in names:
        assert filecmp.cmp(tmp_path / "c" / n, CASE / n, shallow=False), n


# ------------------------------------------------------------------------------------------------ load and solve
def test_case_loads_with_expected_shape(case):
    assert case.zones == ("ma", "ct", "me")
    assert len(case.periods) == 16
    assert float(np.sum(case.w)) * 72 == pytest.approx(8760.0)
    assert len(case.gen.ids) == 7 and len(case.storage.ids) == 3
    assert set(case.gen.kind) == {"TH", "VRE"}
    assert (case.gen.k0 == 0).all()                                            # greenfield: no existing capacity
    assert np.isinf(case.gen.xmax).all()


def test_solves_optimal_and_healthy(solved):
    sv, health, out = solved
    assert str(sv.sol.status.value).lower() == "optimal"
    fails = health.checks[health.checks["status"] == "fail"]
    assert fails.empty, fails[["check_id", "detail"]].to_string()
    warns = health.checks[health.checks["status"] == "warn"]
    assert set(warns["check_id"]) <= {"ts.fit"}                                # clustering-fit warning only (reported, not a defect)
    assert "UNEXPLAINED" not in " ".join(pd.read_csv(out / "price_setter.csv")["flags"].fillna(""))
    run = pd.read_json(out / "run.json", typ="series")
    assert bool(run["valid"]) and run["status"] == "Optimal"


def test_solution_sanity_and_override_identity(solved):
    sv, _, out = solved
    cap = pd.read_csv(out / "capacity.csv").set_index("resource_id")
    obj = pd.read_csv(out / "objective.csv")
    total = float(obj[obj["component"] == "total"]["value_usd_yr"].iloc[0])
    assert 1e9 < total < 1e10
    res = pd.read_csv(CASE / "resources.csv").set_index("resource_id")
    inv = float(obj[obj["component"] == "Z_inv"]["value_usd_yr"].sum())
    expect = sum(cap.loc[i, "new_mw"] * (res.loc[i, "x_genx_inv_usd_mw_yr"] + res.loc[i, "x_genx_fom_usd_mw_yr"]) for i in res.index)
    for i in res.index[res["type"] == "ST"]:
        expect += cap.loc[i, "new_mwh"] * (res.loc[i, "x_genx_inv_usd_mwh_yr"] + res.loc[i, "x_genx_fom_usd_mwh_yr"])
    assert inv == pytest.approx(expect, rel=1e-9, abs=1.0)                     # GenX $/MW-yr used as-is
    built = cap[cap["new_mw"] > 1.0]
    assert len(built) >= 2 and (cap["new_mw"] > 1.0).any()
    unserved = pd.read_csv(out / "zone_hourly.csv")
    assert (unserved["unserved_mw"] * unserved["weight_hours"]).sum() < 0.001 * (unserved["demand_mw"] * unserved["weight_hours"]).sum()
