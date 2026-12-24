"""G8-7 data tests: `cases/genx_3zone_ms` and `cases/genx_3zone_ms_myopic` (gate-8.md section 6), written in Actions by
`scripts/convert_genx_multistage.py` from the pinned GenX multi-stage example.

File consistency only: pins, keys, provenance, stage structure against the recorded GenX settings, and the cost-by-vintage
identity of `reports/genx-data/multistage/conventions.md` rows 4-5 recomputed with the model's own `pv_factor`. No solve; no
`load_case` (the cases may declare F-0.9 before the F-0.9 loader exists).
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import pytest
import yaml

from capex.econ import pv_factor

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "cases"
MS, MYOPIC = CASES / "genx_3zone_ms", CASES / "genx_3zone_ms_myopic"
GROWTH, GROWTH_MYOPIC = CASES / "genx_3zone_ms_growth", CASES / "genx_3zone_ms_growth_myopic"      # assumed stage paths (reported)
ALL = [MS, MYOPIC, GROWTH, GROWTH_MYOPIC]
IDS = ["perfect", "myopic", "growth_perfect", "growth_myopic"]
SETTINGS = REPO / "reports/genx-data/multistage/source/6_three_zones_w_multistage/settings/multi_stage_settings.yml"
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]

pytestmark = pytest.mark.skipif(not (MS / "case.yaml").exists(), reason="Gate 8 (G8-7): cases/genx_3zone_ms not converted yet (genx-multistage.yml)")


def man(case: Path) -> dict:
    if not (case / "case.yaml").exists():
        pytest.skip(f"Gate 8 (G8-7): cases/{case.name} not converted yet (genx-multistage.yml)")
    return yaml.safe_load((case / "case.yaml").read_text())


def table(case: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(case / man(case)["tables"][name]["file"])


@pytest.mark.parametrize("case", ALL, ids=IDS)
def test_pins_and_stage_structure(case):
    m, gx = man(case), yaml.safe_load(SETTINGS.read_text())
    for name, entry in m["tables"].items():
        path = case / entry["file"]
        assert path.exists(), name
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"], name
    years, lens = m["switches"]["my.years"], gx["StageLengths"]
    assert len(years) == gx["NumStages"] and [b - a for a, b in zip(years, years[1:])] == lens[:-1]
    assert m["switches"]["my.tail_years"] == lens[-1] and m["switches"]["my.discount_rate"] == gx["WACC"]
    assert m["switches"]["my.mode"] == "multi" and m["switches"].get("my.eoh", "truncate") == "truncate"
    assert ("load_by_year" in m["tables"]) != ("load_hourly_by_year" in m["tables"])       # exactly one (F-0.9 7.0.12 item 4)
    if "load_hourly_by_year" in m["tables"] or "my.foresight" in m["switches"]:
        assert m["formulation_version"] == "F-0.9"
    base = man(CASES / "genx_3zone")
    for name in ("periods", "zones", "links", "load", "availability", "fuel_prices"):       # shared periods = genx_3zone's
        assert m["tables"][name]["sha256"] == base["tables"][name]["sha256"]
    assert {k: m["switches"][k] for k in base["switches"]} == base["switches"]
    assert case.name.endswith("_myopic") == (m["switches"].get("my.foresight") == "myopic")
    if "growth" in case.name:                                        # the perfect growth case needs no F-0.9 input
        assert "load_by_year" in m["tables"] and (m["formulation_version"] == "F-0.8") == (not case.name.endswith("_myopic"))


@pytest.mark.parametrize("case", ALL, ids=IDS)
def test_tables_cover_keys_with_provenance(case):
    m = man(case)
    years, res = m["switches"]["my.years"], table(case, "resources")
    sources = set(table(case, "sources")["source_id"])
    cand = set(res.loc[res["status"] == "candidate", "resource_id"])
    assert cand == set(res["resource_id"]) and res["life_yr"].notna().all() and (res["tech_life_yr"] >= res["life_yr"]).all()
    keys = {"existing_by_year": ("resource_id", "year"), "fuel_by_year": ("fuel_hub", "year"),
            "candidate_by_vintage": ("resource_id", "build_year")}
    keys["load_by_year" if "load_by_year" in m["tables"] else "load_hourly_by_year"] = ("zone", "year")
    for name, (key, ycol) in keys.items():
        df = table(case, name)
        assert sorted(df[ycol].unique()) == years, name
        assert not df[PROV].isna().any().any(), name
        assert set(df["source_id"]) <= sources, name
        assert not ((df["method"] == "assumed") & (df["confidence"] == "high")).any(), name
        if "est_level" in df.columns:
            assert df.loc[df["method"].isin(["derived", "estimated"]), "est_level"].notna().all(), name
    ex, cbv = table(case, "existing_by_year"), table(case, "candidate_by_vintage")
    assert (ex["k0_mw"] == 0).all() and not ex.duplicated(["resource_id", "year"]).any() and len(ex) == len(res) * len(years)
    assert not cbv.duplicated(["resource_id", "build_year"]).any() and len(cbv) == len(res) * len(years)
    growth = "growth" in case.name
    assert cbv["cfix_override_usd_mw_yr"].gt(0).all() and set(cbv["method"]) == ({"assumed"} if growth else {"derived"})
    if growth:                                                       # assumed stage paths carry the banner and low confidence
        lam = table(case, "load_by_year")
        for df in (cbv, lam):
            assert set(df["confidence"]) == {"low"} and df["basis"].str.contains("ASSUMED BANNER").all()
        assert lam.groupby("year")["load_factor"].nunique().eq(1).all() and lam["load_factor"].min() == 1.0
    if "load_hourly_by_year" in m["tables"]:
        hourly, load = table(case, "load_hourly_by_year"), table(case, "load")
        assert list(hourly.columns)[:5] == ["zone", "year", "period_id", "t", "demand_mw"]
        assert not hourly.duplicated(["zone", "year", "period_id", "t"]).any() and len(hourly) == len(years) * len(load)
        first = hourly[hourly["year"] == years[0]].merge(load, on=["zone", "period_id", "t"], suffixes=("", "_base"))
        assert len(first) == len(load) and (first["demand_mw"] == first["demand_mw_base"]).all()     # stage 1 = the base load


@pytest.mark.parametrize("ms, my", [(MS, MYOPIC), (GROWTH, GROWTH_MYOPIC)], ids=["example", "growth"])
def test_cost_by_vintage_matches_the_genx_conventions(ms, my):
    """override_v x PVA_v = DF_v x AIC_v x sum_{i<=m} (1+WACC_tech)^-i + FOM x Omega_v (perfect); AIC_v + FOM as-is (myopic);
    AIC_v = GenX Inv_Cost x the stage multiplier of stage_cost_multipliers.csv (growth variant; 1 otherwise)."""
    m = man(ms)
    mult = pd.read_csv(ms / "stage_cost_multipliers.csv").set_index(["resource_id", "build_year"])["inv_multiplier"] \
        if (ms / "stage_cost_multipliers.csv").exists() else None
    assert (mult is not None) == ("growth" in ms.name)
    years, rho, tail = m["switches"]["my.years"], m["switches"]["my.discount_rate"], m["switches"]["my.tail_years"]
    spans = [b - a for a, b in zip(years, years[1:])] + [tail]
    t_end = years[-1] + tail - 1
    omega = [pv_factor(rho, y, d, years[0]) for y, d in zip(years, spans)]
    res = table(ms, "resources").set_index("resource_id")
    perfect, myopic = (table(c, "candidate_by_vintage").set_index(["resource_id", "build_year"]) for c in (ms, my))
    for r, row in res.iterrows():
        parts = [("cfix_override_usd_mw_yr", row["x_genx_inv_usd_mw_yr"], row["x_genx_fom_usd_mw_yr"])]
        if row["type"] == "ST":
            parts.append(("cfix_e_override_usd_mwh_yr", row["x_genx_inv_usd_mwh_yr"], row["x_genx_fom_usd_mwh_yr"]))
        for k, v in enumerate(years):
            n_pay = min(int(row["life_yr"]), t_end - v + 1)
            occ = sum(aic_unit for aic_unit in ((1.0 + row["x_genx_wacc_frac"]) ** -i for i in range(1, n_pay + 1)))
            for col, aic0, fom in parts:
                aic = aic0 * (1.0 if mult is None else float(mult[(r, v)]))
                genx_pv = pv_factor(rho, v, 1, years[0]) * aic * occ + fom * sum(omega[k:])
                ours_pv = perfect.loc[(r, v), col] * pv_factor(rho, v, n_pay, years[0])
                assert ours_pv == pytest.approx(genx_pv, rel=1e-12), (r, v, col)
                assert myopic.loc[(r, v), col] == pytest.approx(aic + fom, rel=1e-12), (r, v, col)
