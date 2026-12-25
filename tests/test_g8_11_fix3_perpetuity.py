"""Verifier tests, G8-11-fix3 part C (finding F8-11-C-6): `my.eoh: perpetuity` (F-0.9 rule) combined with `ra.prm`, a storage
build, FOM > 0 and annuity life n != technical life L. Written from formulation 7.0.2, 7.0.5, 7.0.6 and toys section 10.

Expected coefficient (own arithmetic, no capex code): c_{r,v} = a_{r,v} PVA_{r,v} + FOM_{r,v} Omega_{r,v};
PVA = DF(v)(1+rho)/rho if the vintage is alive at the start of y_N, else its n annuities; Omega = sum_k omega_k s_{r,v,y_k}
with omega_N = DF(y_N)(1+rho)/rho; a cfix_override is the whole annuity (FOM term 0).
"""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path

import pandas as pd
import pytest
import yaml

HERE = Path(__file__).resolve().parent


def _load(alias: str, file: str):
    spec = importlib.util.spec_from_file_location(alias, HERE / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g = _load("_g8fix3_g73", "test_g7_3_multiyear.py")
s = _load("_g8fix3_g74b", "test_g7_4b_my_outputs.py")

RHO, REL = 0.05, 1e-9
HEALTH = ["my.weights", "my.omega", "my.capacity", "my.zero_profit", "my.decomposition", "storage.no_interyear"]


def df(v: int, base: int) -> float:
    return (1.0 + RHO) ** -(v - base)


def annuities(v: int, n: int, base: int) -> float:
    return sum(df(t, base) for t in range(v, v + n))


def perp(v: int, base: int) -> float:
    return df(v, base) * (1.0 + RHO) / RHO


def omegas(years: list[int]) -> list[float]:
    return [annuities(y, nxt - y, years[0]) for y, nxt in zip(years, years[1:])] + [perp(years[-1], years[0])]


def coefficient(v: int, n: int, life: int, a: float, fom: float, years: list[int]) -> tuple[float, float, float]:
    """(PVA, Omega, c_{r,v}) under the F-0.9 perpetuity rule."""
    pva = perp(v, years[0]) if v <= years[-1] < v + life else annuities(v, n, years[0])
    om = sum(w for y, w in zip(years, omegas(years)) if v <= y < v + life)
    return pva, om, a * pva + fom * om


def edit_case(cd: Path, switches: dict, tables: dict | None = None) -> Path:
    cfg = yaml.safe_load((cd / "case.yaml").read_text())
    cfg["formulation_version"] = "F-0.9"
    cfg["switches"].update(switches)
    for name, table in (tables or {}).items():
        f = cd / f"{name}.csv"
        table.to_csv(f, index=False)
        cfg["tables"][name]["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cd


def assert_health(r) -> None:
    assert r.failing() == []
    for c in HEALTH:
        assert r.status(c) == "pass", c


def pv_component(r, component: str) -> float:
    t = r.csv("pv_cost_by_year")
    return float(t.loc[(t["component"] == component) & (t["year"].astype(str) != "total"), "pv_usd"].sum())


# ================================================================ (1) ra.prm: T7q
def test_perpetuity_with_ra_prm_t7q(tmp_path):
    """T7q (PRM, life = n = 1, 2025/2026): 2025 is dead before y_N (one annuity), 2026 is paid for ever. Each year is a
    separate problem whose costs are all multiplied by omega_y, so builds equal the undiscounted (truncate, rho = 0) run
    and Z = sum_y omega_y Z_y."""
    years, ann = [2025, 2026], {"base": 100_050.0, "peaker": 50_000.0}
    ref = g.Run(g.copy_case("T7q", tmp_path / "ref"), tmp_path / "ref" / "out")
    r = g.Run(edit_case(g.copy_case("T7q", tmp_path / "p"), {"my.eoh": "perpetuity", "my.discount_rate": RHO}), tmp_path / "p" / "out")
    assert_health(r)
    b, b0 = r.builds(), ref.builds()
    assert len(b) == 4
    for (rid, v), row in b.iterrows():
        pva, om, c = coefficient(v, 1, 1, ann[rid], 0.0, years)
        assert row["pva"] == pytest.approx(pva, rel=REL), (rid, v)
        assert row["omega_life"] == pytest.approx(om, rel=REL), (rid, v)
        assert row["c_pv_usd"] == pytest.approx(c, rel=REL), (rid, v)
        assert row["x"] == pytest.approx(b0.loc[(rid, v), "x"], abs=1e-6), (rid, v)
    assert omegas(years)[1] == pytest.approx(20.0, rel=1e-12)
    for v, peak in zip(years, [100.0, 110.0]):                  # PRM binds: 0.9 base + 0.8 peaker = 1.15 peak
        assert 0.9 * b.loc[("base", v), "x"] + 0.8 * b.loc[("peaker", v), "x"] == pytest.approx(1.15 * peak, abs=1e-6)
    pvc = ref.csv("pv_cost_by_year")
    pvc = pvc[(pvc["component"] != "total") & pvc["year"].notna()]
    assert pvc["pv_usd"].sum() == pytest.approx(ref.z, rel=REL)
    z_year = pvc.groupby(pvc["year"].astype(int))["pv_usd"].sum()
    assert r.z == pytest.approx(sum(w * z_year[y] for y, w in zip(years, omegas(years))), rel=REL)


# ================================================================ (2) storage build: T2b restated
def test_perpetuity_with_storage_build(tmp_path):
    """T2b as two identical model years, life 1: Z = (omega_1 + omega_2) Z_T2b with omega_2 = perpetual (= 1 + 20)."""
    years = [2025, 2026]
    cd = edit_case(s.storage_case(tmp_path, "T2b"), {"my.eoh": "perpetuity", "my.discount_rate": RHO})
    r = g.Run(cd, tmp_path / "out")
    assert_health(r)
    assert r.z == pytest.approx(sum(omegas(years)) * s.Z_T2B, rel=REL)
    b = r.builds().reset_index().set_index(["resource_id", "vintage", "column"])
    res = pd.read_csv(cd / "candidate_by_vintage.csv", float_precision="round_trip").set_index(["resource_id", "build_year"])
    for k, v in enumerate(years):
        p, e = b.loc[("bat", v, "xP")], b.loc[("bat", v, "xE")]
        assert p["x"] == pytest.approx(10, abs=1e-6)
        assert e["x"] == pytest.approx(40, abs=1e-6)
        pva = coefficient(v, 1, 1, 0.0, 0.0, years)[0]
        assert p["pva"] == pytest.approx(pva, rel=REL)
        assert e["pva"] == pytest.approx(pva, rel=REL)
        # T2b fixed cost: combined P + 4 E annuity 12,000 $/MW-yr (formulation 10)
        assert p["c_pv_usd"] + 4 * e["c_pv_usd"] == pytest.approx(12_000.0 * omegas(years)[k], rel=REL), v
        assert p["pv_rent_usd"] + 4 * e["pv_rent_usd"] >= (p["c_pv_usd"] + 4 * e["c_pv_usd"]) * (1 - 1e-6)
    assert len(res) == 2


# ================================================================ (3) FOM > 0 and (4) n != L: T7c with capex + FOM
CAPEX = {2025: 400_000.0, 2030: 350_000.0, 2035: 300_000.0}
FOM = {2025: 10_000.0, 2030: 11_000.0, 2035: 12_000.0}
WACC = 0.07                      # finance.csv toy_simple: simple_crf, pff 1


@pytest.mark.parametrize("n,life", [(5, 5), (10, 5), (3, 15)], ids=["n5_L5", "n10_L5", "n3_L15"])
def test_perpetuity_with_fom_and_life_mismatch(tmp_path, n, life):
    """T7c (2025/2030/2035, D = 100, MC 30) with overnight capex and FOM by vintage instead of the override.
    L = 5: every vintage serves one span, the two before y_N pay their n annuities. L = 15: the 2025 unit is alive at y_N,
    serves all years and is paid for ever."""
    years = [2025, 2030, 2035]
    cd = g.copy_case("T7c", tmp_path)
    cand = pd.read_csv(cd / "candidate_by_vintage.csv", float_precision="round_trip")
    cand["cfix_override_usd_mw_yr"] = float("nan")
    cand["capex_usd_mw"] = cand["build_year"].map(CAPEX)
    cand["fom_usd_mw_yr"] = cand["build_year"].map(FOM)
    res = pd.read_csv(cd / "resources.csv", float_precision="round_trip")
    res["cfix_override_usd_mw_yr"] = float("nan")
    res["capex_usd_mw"] = CAPEX[2025]
    res["fom_usd_mw_yr"] = FOM[2025]
    res["life_yr"], res["tech_life_yr"] = n, life
    res["finance_class"] = "toy_simple"
    edit_case(cd, {"my.eoh": "perpetuity", "my.discount_rate": RHO}, {"candidate_by_vintage": cand, "resources": res})
    r = g.Run(cd, tmp_path / "out")
    assert_health(r)
    b = r.builds()
    x = {2025: 100.0, 2030: 100.0, 2035: 100.0} if life == 5 else {2025: 100.0, 2030: 0.0, 2035: 0.0}
    inv = fom = 0.0
    for v in years:
        a = CAPEX[v] * WACC / (1.0 - (1.0 + WACC) ** -n)
        pva, om, c = coefficient(v, n, life, a, FOM[v], years)
        row = b.loc[("peaker", v)]
        assert row["ann_usd"] == pytest.approx(a, rel=REL), v
        assert row["pva"] == pytest.approx(pva, rel=REL), v
        assert row["omega_life"] == pytest.approx(om, rel=REL), v
        assert row["c_pv_usd"] == pytest.approx(c, rel=REL), v
        assert row["x"] == pytest.approx(x[v], abs=1e-6), v
        inv += a * pva * x[v]
        fom += FOM[v] * om * x[v]
    var = sum(omegas(years)) * 100.0 * 30.0 * g.H
    assert pv_component(r, "inv") == pytest.approx(inv, rel=REL)
    assert pv_component(r, "fom") == pytest.approx(fom, rel=REL)
    assert r.z == pytest.approx(inv + fom + var, rel=REL)
