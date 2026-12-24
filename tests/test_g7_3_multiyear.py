"""Verifier tests, G7-3: multi-year expansion `my.*` (formulation 7.0, 10 T7; data-schema 3.7, 5, 6 rule 13; gate-7.md 2).

Written from the spec only, before any `my.*` code existed (the strict xfail markers were removed as G7-4a/4b built it).
Besides the product tests there are the
verifier's own arithmetic: closed forms (not `capex` code), agreement with the spec's numbers, a reference mini-LP built
from the toy case files with scipy (checks that the files really describe the toys), and harness controls.

Interface assumptions (the spec gives names, not all layouts; adjust only these helpers if the builder differs, and say so):
  - outputs builds.csv / capacity_by_year.csv / pv_cost_by_year.csv; builds columns resource_id, vintage, x, c_pv_usd,
    pva, omega_life; capacity_by_year columns resource_id, year, existing, new, total; rents.csv and zone_hourly.csv
    gain `year`; rents.rent_cap_usd_mw_yr is R_{r,y} ($/MW-yr, undiscounted);
  - health rows my.weights, my.omega, my.capacity, my.zero_profit, my.decomposition, storage.no_interyear, my.omega_ratio;
  - LP labels of 7.0.3: column blocks x, K; row block cap_acc (lp.cols / lp.rows, `Block.frame()` with a `year` column).

T7a has no case directory: here it runs over the small goldens (gate2 T1-T4, gate3 pjm5bus). The X-family / RTS-GMLC
(16, 4) part of T7a is NOT run here (solves of minutes); it belongs to the Actions runs (G7-4 / G7-8).
T7p_*/T7q (`ra.prm`) are G7-5.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from scipy.optimize import linprog

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "cases"
TOYS = ["T7b", "T7c", "T7d", "T7e", "T7g", "T7h", "T7i"]
HEALTH_IDS = ["my.weights", "my.omega", "my.capacity", "my.zero_profit", "my.decomposition", "storage.no_interyear",
              "my.omega_ratio"]
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
Z_REL, RENT_REL, COEF_REL, CAP_ABS = 1e-9, 1e-6, 1e-12, 1e-6


def _load_module(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "tests" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ================================================================ verifier's own closed forms (no capex code)
def pv(rho: float, start: int, span: int, base: int) -> float:
    """sum_{tau=start}^{start+span-1} (1+rho)^-(tau-base), geometric closed form (formulation 7.0.2)."""
    df0 = (1.0 + rho) ** -(start - base)
    if rho == 0.0:
        return df0 * span
    return df0 * (1.0 - (1.0 + rho) ** -span) / (1.0 - 1.0 / (1.0 + rho))


def omegas(years, tail, rho):
    spans = [b - a for a, b in zip(years, years[1:])] + [tail]
    return [pv(rho, y, d, years[0]) for y, d in zip(years, spans)]


def survives(v, y, life):
    return v <= y < v + life


def pva(rho, v, n, t_end, base):
    return pv(rho, v, min(n, t_end - v + 1), base)


H = 8760.0                       # 72 h x w = 365/3
MC = 30.0
Y3, TAIL = [2025, 2030, 2035], 5
T_END = 2039


def z_t7b(rho, loads=(100.0, 120.0, 140.0)):
    om = omegas(Y3, TAIL, rho)
    a = 60_000.0
    return (sum(o * MC * H * d for o, d in zip(om, loads))
            + 20 * a * pva(rho, 2030, 20, T_END, 2025) + 20 * a * pva(rho, 2035, 20, T_END, 2025))


def z_t7c(rho=0.05):
    om = omegas(Y3, TAIL, rho)
    return sum(o * (MC * H * 100 + 60_000.0 * 100) for o in om)     # one build per vintage, PVA = omega_v (L = n = 5)


def a2_t7d():
    om = omegas(Y3, TAIL, 0.05)
    return 100_000.0 * (1.0 + om[0] / (om[1] + om[2]))


def z_t7d(rho, late: bool):
    om = omegas(Y3, TAIL, rho)
    fuel = sum(o * MC * H * d for o, d in zip(om, (100.0, 120.0, 120.0)))
    build = 20 * (a2_t7d() * pva(rho, 2030, 20, T_END, 2025) if late else 100_000.0 * pva(rho, 2025, 20, T_END, 2025))
    return fuel + build


def t7e_coef(v):
    """(1+rho) I DF(v) - PV(annuities of years after T_end): rho = r = 7 %, n = 20, years 2025/2035/2045, T_end 2054."""
    r, n, inv, t_end = 0.07, 20, 1e6, 2054
    crf = r / (1.0 - (1.0 + r) ** -n)
    untruncated = (1.0 + r) * inv * (1.0 + r) ** -(v - 2025)
    after = sum(inv * crf * (1.0 + r) ** -(t - 2025) for t in range(t_end + 1, v + n))
    return untruncated - after


Z_T7H = 0.0 + 50.0 * 50.0 * 72 * 122.0            # 2025: wind 150 > load; 2026: gas 50 MW at MC 50


def z_t1_single():
    """T1 screening curve: base 120 MW, peaker 30 MW; durations 8760 / 4380 / 1460 h above 0 / 80 / 120 MW."""
    w = 365.0 / 3.0
    energy = w * (36 * 80 * 20 + 24 * 120 * 20 + 12 * (120 * 20 + 30 * 80))
    return 150_000.0 * 120 + 60_000.0 * 30 + energy


Z_T7I = 3 * z_t1_single()


def test_closed_forms_match_spec_numbers():
    om = omegas(Y3, TAIL, 0.05)
    for got, spec in zip(om, (4.5459505, 3.5618712, 2.7908193)):
        assert abs(got - spec) < 5e-8
    assert z_t7b(0.05) == pytest.approx(345_446_782.53, rel=Z_REL)
    assert z_t7c() == pytest.approx(351_808_129.55, rel=Z_REL)
    assert a2_t7d() == pytest.approx(171_559.4526, abs=5e-5)
    assert z_t7b(0.07) == pytest.approx(305_102_206.02, rel=Z_REL)
    assert MC + 60_000.0 / H == pytest.approx(36.8493, abs=5e-5)
    assert t7e_coef(2025) == pytest.approx(1_070_000.0, rel=COEF_REL)
    assert t7e_coef(2035) == pytest.approx(543_933.7426, abs=5e-5)
    assert t7e_coef(2045) == pytest.approx(183_318.5022, abs=5e-5)
    assert 1.07 * 1e6 * 1.07 ** -20 == pytest.approx(276_508.3330, abs=5e-5)
    assert Z_T7H == 21_960_000.0
    assert z_t1_single() == pytest.approx(40_824_000.0, rel=1e-12)
    assert Z_T7I == pytest.approx(122_472_000.0, rel=1e-12)


def test_t7d_tie_and_direction_closed_form():
    assert z_t7d(0.05, late=True) == pytest.approx(z_t7d(0.05, late=False), rel=1e-12)
    assert z_t7d(0.055, late=True) < z_t7d(0.055, late=False) * (1 - 1e-6)
    assert z_t7d(0.045, late=False) < z_t7d(0.045, late=True) * (1 - 1e-6)


# ================================================================ case files: presence, provenance, sha256
def _cfg(cd: Path) -> dict:
    return yaml.safe_load((cd / "case.yaml").read_text())


@pytest.mark.parametrize("name", TOYS)
def test_toy_case_files_pins_switches_provenance(name):
    cd = CASES / name
    cfg = _cfg(cd)
    assert cfg["case_id"] == name and cfg["formulation_version"] == "F-0.8" and cfg["audit_profile"] == "exact"
    sw = cfg["switches"]
    assert sw["my.mode"] == "multi" and {"my.years", "my.tail_years", "my.discount_rate"} <= set(sw)
    for t in ("existing_by_year", "load_by_year", "candidate_by_vintage", "fuel_by_year"):
        assert t in cfg["tables"], t
    for t, spec in cfg["tables"].items():
        f = cd / spec["file"]
        assert f.exists(), (t, f)
        if "sha256" in spec:
            assert hashlib.sha256(f.read_bytes()).hexdigest() == spec["sha256"], f"stale pin {name}/{t}"
        if t in ("resources", "zones", "finance", "load_meta", "existing_by_year", "load_by_year", "fuel_by_year",
                 "availability_meta", "candidate_by_vintage"):
            df = pd.read_csv(f)
            cols = set(PROV) | ({"build_year"} if t == "candidate_by_vintage" else set())   # key `build_year` (F-0.8 amendment 1)
            assert cols <= set(df.columns), (t, set(PROV) - set(df.columns))
            if len(df):
                assert (df["method"] == "assumed").all() and (df["confidence"] == "low").all()
                assert (df["source_id"] == "toy_spec").all() and df["basis"].str.contains("T7").all()


@pytest.mark.parametrize("name", TOYS)
def test_toy_case_year_tables_are_complete(name):
    cd = CASES / name
    years = _cfg(cd)["switches"]["my.years"]
    res = pd.read_csv(cd / "resources.csv")
    ex = pd.read_csv(cd / "existing_by_year.csv")
    assert sorted(zip(ex.resource_id, ex.year)) == sorted((r, y) for r in res.resource_id for y in years)
    ld = pd.read_csv(cd / "load_by_year.csv")
    assert sorted(ld.year) == years and (ld.load_factor > 0).all()
    cand = res[res.status == "candidate"]
    byv = pd.read_csv(cd / "candidate_by_vintage.csv")
    assert sorted(zip(byv.resource_id, byv.build_year)) == sorted((r, y) for r in cand.resource_id for y in years)
    if len(cand):
        assert cand.life_yr.notna().all() and (cand.tech_life_yr == cand.life_yr).all()
    assert (ex[ex.year == years[0]].set_index("resource_id").k0_mw == res.set_index("resource_id").k0_mw).all()


def test_t7d_stored_a2_is_full_precision_and_bounds():
    byv = pd.read_csv(CASES / "T7d" / "candidate_by_vintage.csv", float_precision="round_trip").set_index("build_year")
    assert byv.loc[2025, "cfix_override_usd_mw_yr"] == 100_000
    for v in (2030, 2035):
        assert byv.loc[v, "cfix_override_usd_mw_yr"] == pytest.approx(a2_t7d(), rel=1e-14)
    assert byv.loc[2035, "xmax_mw"] == 0 and np.isinf(byv.loc[2030, "xmax_mw"])


def test_t7g_is_t7b_at_7pct():
    a, b = CASES / "T7b", CASES / "T7g"
    for f in a.glob("*.csv"):
        assert f.read_bytes() == (b / f.name).read_bytes(), f.name
    sa, sb = _cfg(a)["switches"], _cfg(b)["switches"]
    assert sa.pop("my.discount_rate") == 0.05 and sb.pop("my.discount_rate") == 0.07 and sa == sb


def test_t7i_reuses_t1_data():
    assert (CASES / "T7i" / "load.csv").read_text() == (CASES / "T1" / "load.csv").read_text()
    t1 = pd.read_csv(CASES / "T1" / "resources.csv").set_index("resource_id")
    t7 = pd.read_csv(CASES / "T7i" / "resources.csv").set_index("resource_id")
    for c in ("mc_override_usd_mwh", "cfix_override_usd_mw_yr"):
        assert (t1[c] == t7[c]).all()


# ================================================================ reference mini-LP from the case files (verifier's)
def reference_lp(cd: Path, edit_xmax: dict | None = None, rho: float | None = None):
    """Own multi-year LP on a toy directory: columns x[r,v], g[r,y,d], u[y,d] over the unique load levels d; storage left out
    (lossless storage under flat load cannot change Z in T7h). Returns (Z, {(r, v): x})."""
    cfg = _cfg(cd)
    sw = cfg["switches"]
    years, tail = sw["my.years"], sw["my.tail_years"]
    rho = sw["my.discount_rate"] if rho is None else rho
    om, t_end = omegas(years, tail, rho), years[-1] + tail - 1
    res = pd.read_csv(cd / "resources.csv")
    res = res[res.type != "ST"].set_index("resource_id")
    ex = pd.read_csv(cd / "existing_by_year.csv").set_index(["resource_id", "year"])
    lf = pd.read_csv(cd / "load_by_year.csv").set_index("year").load_factor
    byv = pd.read_csv(cd / "candidate_by_vintage.csv", float_precision="round_trip").set_index(["resource_id", "build_year"])
    w = float(pd.read_csv(cd / "periods.csv").weight_blocks.iloc[0])
    levels = pd.read_csv(cd / "load.csv").demand_mw.value_counts().sort_index()
    fin = pd.read_csv(cd / "finance.csv").set_index("finance_class")
    cands = [r for r in res.index if res.loc[r, "status"] == "candidate"]

    cost, bounds, xi = [], [], {}
    for r in cands:
        n = int(res.loc[r, "life_yr"])
        for v in years:
            row = byv.loc[(r, v)]
            a = row.cfix_override_usd_mw_yr
            if pd.isna(a):
                f = fin.loc[res.loc[r, "finance_class"]]
                a = row.capex_usd_mw * f.wacc_real_frac / (1 - (1 + f.wacc_real_frac) ** -n)
            xi[(r, v)] = len(cost)
            cost.append(a * pva(rho, v, n, t_end, years[0]))
            xmax = (edit_xmax or {}).get((r, v), row.xmax_mw)
            bounds.append((0.0, None if np.isinf(xmax) else float(xmax)))
    a_ub, b_ub, a_eq, b_eq = [], [], [], []
    for k, y in enumerate(years):
        for level, count in levels.items():
            bal = {}
            for r in res.index:
                gi = len(cost)
                cost.append(om[k] * count * w * res.loc[r, "mc_override_usd_mwh"])
                bounds.append((0.0, None))
                bal[gi] = 1.0
                row = {gi: 1.0}
                if r in cands:
                    life = int(res.loc[r, "tech_life_yr"])
                    for v in years:
                        if survives(v, y, life):
                            row[xi[(r, v)]] = -1.0
                a_ub.append(row)
                b_ub.append(float(ex.loc[(r, y), "k0_mw"]))
            ui = len(cost)
            cost.append(om[k] * count * w * cfg["voll_usd_mwh"])
            bounds.append((0.0, None))
            bal[ui] = 1.0
            a_eq.append(bal)
            b_eq.append(level * float(lf.loc[y]))

    def dense(rows):
        m = np.zeros((len(rows), len(cost)))
        for i, r in enumerate(rows):
            for j, val in r.items():
                m[i, j] = val
        return m

    sol = linprog(cost, A_ub=dense(a_ub), b_ub=b_ub, A_eq=dense(a_eq), b_eq=b_eq, bounds=bounds, method="highs")
    assert sol.status == 0, sol.message
    return sol.fun, {k: sol.x[i] for k, i in xi.items()}


def _expected_builds(name):
    if name in ("T7b", "T7g"):
        return {("peaker", 2025): 0, ("peaker", 2030): 20, ("peaker", 2035): 20}
    if name == "T7c":
        return {("peaker", v): 100 for v in Y3}
    if name == "T7e":
        return {("peaker", v): 0 for v in (2025, 2035, 2045)}
    if name == "T7h":
        return {}
    if name == "T7i":
        return {(r, v): q for v in (2025, 2026, 2027) for r, q in (("base", 120), ("peaker", 30))}
    raise KeyError(name)


def _expected_z(name):
    return {"T7b": z_t7b(0.05), "T7c": z_t7c(), "T7d": z_t7d(0.05, False), "T7g": z_t7b(0.07),
            "T7e": sum(o * MC * H * 100 for o in omegas([2025, 2035, 2045], 10, 0.07)), "T7h": Z_T7H, "T7i": Z_T7I}[name]


@pytest.mark.parametrize("name", TOYS)
def test_reference_lp_on_case_files_reproduces_closed_form(name):
    z, x = reference_lp(CASES / name)
    assert z == pytest.approx(_expected_z(name), rel=Z_REL, abs=1e-6)
    if name != "T7d":                                   # T7d is a tie at 5 %: builds not unique
        for k, q in _expected_builds(name).items():
            assert x[k] == pytest.approx(q, abs=CAP_ABS), (name, k)


@pytest.mark.parametrize("rho,late", [(0.055, True), (0.045, False)])
def test_reference_lp_t7d_unique_side(rho, late):
    z, x = reference_lp(CASES / "T7d", rho=rho)
    assert z == pytest.approx(z_t7d(rho, late), rel=Z_REL)
    assert x[("peaker", 2030)] == pytest.approx(20 if late else 0, abs=CAP_ABS)
    assert x[("peaker", 2025)] == pytest.approx(0 if late else 20, abs=CAP_ABS)


# ================================================================ running the product
class Run:
    def __init__(self, cd: Path, out: Path):
        from capex.run import run_case
        self.sv, self.health, self.fp = run_case(cd, out)
        self.out, self.z = out, float(self.sv.z_total)

    def csv(self, name):
        return pd.read_csv(self.out / f"{name}.csv", float_precision="round_trip")

    def builds(self):
        return self.csv("builds").set_index(["resource_id", "vintage"])

    def status(self, check_id):
        s = self.health.checks.loc[self.health.checks["check_id"] == check_id, "status"].tolist()
        assert s, f"health check {check_id!r} missing"
        return "fail" if "fail" in s else ("warn" if "warn" in s else "pass")

    def failing(self):
        return self.health.checks.loc[self.health.checks["status"] == "fail", "check_id"].tolist()


def copy_case(name: str, tmp: Path, *, rho=None, xmax=None, switches=None) -> Path:
    """Fixture copy of a toy under tmp/cases/<name> (tmp/data -> repo data) with rho / bounds / switches edited, pins redone."""
    cd = tmp / "cases" / name
    shutil.copytree(CASES / name, cd)
    if not (tmp / "data").exists():
        (tmp / "data").symlink_to(REPO / "data")
    cfg = _cfg(cd)
    if rho is not None:
        cfg["switches"]["my.discount_rate"] = rho
    cfg["switches"].update(switches or {})
    if xmax:
        f = cd / "candidate_by_vintage.csv"
        df = pd.read_csv(f, float_precision="round_trip")
        df["xmax_mw"] = df["xmax_mw"].astype(float)
        for (r, v), val in xmax.items():
            df.loc[(df.resource_id == r) & (df.build_year == v), "xmax_mw"] = val
        df.to_csv(f, index=False)
        cfg["tables"]["candidate_by_vintage"]["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cd


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    cache: dict = {}

    def get(name, **edits):
        key = (name, repr(sorted(edits.items())))
        if key not in cache:
            tmp = tmp_path_factory.mktemp("t7_" + name)
            cache[key] = Run(copy_case(name, tmp, **edits), tmp / "out")
        return cache[key]
    return get


@pytest.mark.parametrize("name", TOYS)
def test_toy_objective(run, name):
    assert run(name).z == pytest.approx(_expected_z(name), rel=Z_REL, abs=1e-6)


@pytest.mark.parametrize("name", TOYS)
def test_toy_health_a_to_f_and_every_check_passes(run, name):
    r = run(name)
    for c in HEALTH_IDS:
        assert r.status(c) == "pass", (name, c)
    assert r.failing() == []
    assert r.status("price_setter.unexplained") == "pass"


@pytest.mark.parametrize("name", ["T7b", "T7c", "T7e", "T7g", "T7i"])
def test_toy_builds_by_vintage(run, name):
    b = run(name).builds()
    exp = _expected_builds(name)
    assert sorted(b.index) == sorted(exp)
    for k, q in exp.items():
        assert b.loc[k, "x"] == pytest.approx(q, abs=CAP_ABS), (name, k)


@pytest.mark.parametrize("name", ["T7b", "T7c", "T7d", "T7e", "T7g", "T7i"])
def test_toy_build_coefficients_omega_pva_and_capacity_table(run, name):
    """builds.csv c_pv_usd / pva / omega_life and capacity_by_year.csv against own closed forms and own survival code."""
    cd = CASES / name
    sw = _cfg(cd)["switches"]
    years, tail, rho = sw["my.years"], sw["my.tail_years"], sw["my.discount_rate"]
    om, t_end = omegas(years, tail, rho), years[-1] + tail - 1
    res = pd.read_csv(cd / "resources.csv").set_index("resource_id")
    byv = pd.read_csv(cd / "candidate_by_vintage.csv", float_precision="round_trip").set_index(["resource_id", "build_year"])
    r = run(name)
    b = r.builds()
    for (rid, v), row in b.iterrows():
        n = life = int(res.loc[rid, "life_yr"])
        a = byv.loc[(rid, v), "cfix_override_usd_mw_yr"]
        if pd.isna(a):
            a = byv.loc[(rid, v), "capex_usd_mw"] * 0.07 / (1 - 1.07 ** -n)
        p = pva(rho, v, n, t_end, years[0])
        assert row["pva"] == pytest.approx(p, rel=COEF_REL)
        assert row["c_pv_usd"] == pytest.approx(a * p, rel=COEF_REL)
        assert row["omega_life"] == pytest.approx(sum(o for o, y in zip(om, years) if survives(v, y, life)), rel=COEF_REL)
    cap = r.csv("capacity_by_year").set_index(["resource_id", "year"])
    ex = pd.read_csv(cd / "existing_by_year.csv").set_index(["resource_id", "year"])
    for rid in res.index[res.status == "candidate"]:
        for y in years:
            new = sum(b.loc[(rid, v), "x"] for v in years if survives(v, y, int(res.loc[rid, "tech_life_yr"])))
            assert cap.loc[(rid, y), "existing"] == pytest.approx(ex.loc[(rid, y), "k0_mw"], abs=CAP_ABS)
            assert cap.loc[(rid, y), "new"] == pytest.approx(new, abs=CAP_ABS)
            assert cap.loc[(rid, y), "total"] == pytest.approx(new + ex.loc[(rid, y), "k0_mw"], abs=CAP_ABS)


def test_t7e_coefficients_rel_1e12(run):
    b = run("T7e").builds()
    for v in (2025, 2035, 2045):
        assert b.loc[("peaker", v), "c_pv_usd"] == pytest.approx(t7e_coef(v), rel=COEF_REL), v


def test_t7c_capacity_is_100_every_year(run):
    cap = run("T7c").csv("capacity_by_year").set_index(["resource_id", "year"])
    for y in Y3:
        assert cap.loc[("peaker", y), "total"] == pytest.approx(100, abs=CAP_ABS)


def _rent(r: Run, rid: str) -> dict:
    t = r.csv("rents")
    t = t[t.resource_id == rid]
    return {int(y): float(v) for y, v in zip(t.year, t.rent_cap_usd_mw_yr)}


def _block_price(r: Run, year: int) -> float:
    z = r.csv("zone_hourly")
    z = z[z.year == year]
    return float(np.average(z.lmp_usd_mwh, weights=z.weight_hours))


@pytest.mark.parametrize("name,rho", [("T7b", 0.05), ("T7g", 0.07)])
def test_t7b_t7g_rents_block_prices_and_pv_zero_profit_per_vintage(run, name, rho):
    a = 60_000.0
    r = run(name)
    R = _rent(r, "peaker")
    for y in (2030, 2035):
        assert R[y] == pytest.approx(a, rel=RENT_REL), y
        assert _block_price(r, y) == pytest.approx(MC + a / H, abs=1e-4), y
    assert -a * RENT_REL <= R[2025] <= a * (1 + RENT_REL)
    om = omegas(Y3, TAIL, rho)
    for v in Y3:
        pv_rent = sum(o * R[y] for o, y in zip(om, Y3) if survives(v, y, 20))
        c = a * pva(rho, v, 20, T_END, 2025)
        if v == 2025:
            assert pv_rent <= c * (1 + RENT_REL)           # unbuilt: rent <= cost
        else:
            assert pv_rent == pytest.approx(c, rel=RENT_REL), v


@pytest.mark.parametrize("scaling", [True, False], ids=["scaled", "unscaled"])
def test_t7g_checks_pass_scaled_and_unscaled(run, scaling):
    r = run("T7g", switches={"scaling": scaling})
    assert r.z == pytest.approx(z_t7b(0.07), rel=Z_REL)
    for c in HEALTH_IDS:
        assert r.status(c) == "pass", c
    assert r.failing() == []
    for y in (2030, 2035):
        assert _block_price(r, y) == pytest.approx(MC + 60_000.0 / H, abs=1e-4)


def test_t7d_tie_early_and_late_equal(run):
    early = run("T7d", xmax={("peaker", 2030): 0.0})
    late = run("T7d", xmax={("peaker", 2025): 0.0})
    assert early.z == pytest.approx(late.z, rel=Z_REL)
    assert early.z == pytest.approx(z_t7d(0.05, False), rel=Z_REL)
    assert early.builds().loc[("peaker", 2025), "x"] == pytest.approx(20, abs=CAP_ABS)
    assert late.builds().loc[("peaker", 2030), "x"] == pytest.approx(20, abs=CAP_ABS)


@pytest.mark.parametrize("rho,late", [(0.055, True), (0.045, False)])
def test_t7d_unique_side_of_the_tie(run, rho, late):
    r = run("T7d", rho=rho)
    assert r.z == pytest.approx(z_t7d(rho, late), rel=Z_REL)
    b = r.builds()
    assert b.loc[("peaker", 2030), "x"] == pytest.approx(20 if late else 0, abs=CAP_ABS)
    assert b.loc[("peaker", 2025), "x"] == pytest.approx(0 if late else 20, abs=CAP_ABS)
    assert b.loc[("peaker", 2035), "x"] == pytest.approx(0, abs=CAP_ABS)


def test_t7h_prices_per_year(run):
    r = run("T7h")
    z = r.csv("zone_hourly")
    for y, p in ((2025, 0.0), (2026, 50.0)):
        assert np.allclose(z[z.year == y].lmp_usd_mwh, p, atol=1e-4), y
    assert r.status("storage.no_interyear") == "pass"


def test_t7i_per_year_prices_are_t1_prices(run):
    r = run("T7i")
    z = r.csv("zone_hourly")
    for y in (2025, 2026, 2027):
        d = z[z.year == y].sort_values("t")
        p = d.lmp_usd_mwh.to_numpy()
        assert p[:36].mean() == pytest.approx(20.0, rel=1e-5)
        assert p[36:60].mean() == pytest.approx(20.0 + 2400.0 / 2920.0, rel=1e-5)
        assert p[60:].mean() == pytest.approx(80.0 + 60_000.0 / 1460.0, rel=1e-5)


@pytest.mark.parametrize("name", ["T7b", "T7h", "T7i"])
def test_decomposition_and_outputs_by_year(run, name):
    r = run(name)
    t = r.csv("pv_cost_by_year")
    years = _cfg(CASES / name)["switches"]["my.years"]
    parts = t[t.component != "total"]
    assert set(parts.component) <= {"inv", "fom", "var", "use", "z0"}
    assert set(parts.year.astype(int)) == set(years)
    assert parts.pv_usd.sum() == pytest.approx(r.z, rel=Z_REL)
    assert float(t[t.component == "total"].pv_usd.sum()) == pytest.approx(r.z, rel=Z_REL)
    for f in ("dispatch", "zone_hourly", "price_setter", "rents", "capacity"):
        assert "year" in r.csv(f).columns, f
    assert set(r.csv("existing_by_year").year) == set(years)


def test_pv_factor_direct():
    from capex.econ import pv_factor
    for rho in (0.0, 0.05, 0.07, -0.02, 0.5):
        for y1, span in ((2025, 1), (2025, 5), (2035, 20), (2045, 10)):
            assert pv_factor(rho, y1, span, 2025) == pytest.approx(pv(rho, y1, span, 2025), rel=1e-12), (rho, y1, span)
        assert pv_factor(rho, 2025, 1, 2025) == 1.0


# ================================================================ loader rules (data-schema 6 rule 13; 7.0.1)
def _bad_switch(sw):
    def edit(cfg, cd):
        cfg["switches"].update(sw)
    return edit


def _drop_row(table, mask):
    def edit(cfg, cd):
        f = cd / f"{table}.csv"
        df = pd.read_csv(f, float_precision="round_trip")
        df[~mask(df)].to_csv(f, index=False)
        cfg["tables"][table]["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
    return edit


def _old_version(cfg, cd):
    cfg["formulation_version"] = "F-0.7"


BAD = {
    "old_version": _old_version,
    "years_not_increasing": _bad_switch({"my.years": [2030, 2025, 2035]}),
    "tail_zero": _bad_switch({"my.tail_years": 0}),
    "rho_out_of_range": _bad_switch({"my.discount_rate": 1.0}),
    "perpetuity_rho_zero": _bad_switch({"my.eoh": "perpetuity", "my.discount_rate": 0.0}),
    "foresight": _bad_switch({"my.foresight": "myopic"}),
    "ts_per_year": _bad_switch({"my.ts": "per_year"}),
    "subkey_without_multi": _bad_switch({"my.mode": "single"}),
    "missing_load_year": _drop_row("load_by_year", lambda d: d.year == 2030),
    "missing_existing_row": _drop_row("existing_by_year", lambda d: (d.year == 2030) & (d.resource_id == "gas")),
    "missing_vintage_row": _drop_row("candidate_by_vintage", lambda d: d.build_year == 2035),
}


@pytest.mark.parametrize("fault", sorted(BAD))
def test_loader_rejects_with_dataerror_and_control_loads(tmp_path, fault):
    from capex.data import load_case
    from capex.errors import DataError
    load_case(copy_case("T7b", tmp_path / "ok"))                        # control: the unedited toy must load
    cd = copy_case("T7b", tmp_path / "bad")
    cfg = _cfg(cd)
    BAD[fault](cfg, cd)
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    with pytest.raises(DataError):
        load_case(cd)


# ================================================================ mutation hooks M25-M27 (formulation 7.0.9)
def _wrap_build_lp(monkeypatch, mutate):
    import capex.run as run_mod
    orig = run_mod.build_lp
    monkeypatch.setattr(run_mod, "build_lp", lambda case, *a, **k: mutate(orig(case, *a, **k)))


def _cap_acc_rows(lp):
    """[(row index, year)] of cap_acc, and (lo, hi) column ranges of the x and K blocks."""
    rb = lp.rows["cap_acc"]
    years = [int(y) for y in rb.frame()["year"]]
    xb, kb = lp.cols["x"], lp.cols["K"]
    return ([(rb.offset + i, y) for i, y in enumerate(years)],
            (xb.offset, xb.offset + xb.size), (kb.offset, kb.offset + kb.size))


def _control_clean(run, name):
    r = run(name)
    for c in ("my.capacity", "my.omega", "my.zero_profit"):
        assert r.status(c) == "pass", f"control run must be clean: {c}"
    assert r.failing() == []


def test_m25_survival_off_by_one_year_fails_capacity(run, tmp_path, monkeypatch):
    """s = 1 for y <= v + L: in T7c (L = 5, 5-year steps) each cap_acc[y] row also picks up the vintage y - 5."""
    _control_clean(run, "T7c")
    cd = copy_case("T7c", tmp_path)
    hits = {"n": 0}

    def mutate(lp):
        rows, (x0, x1), _ = _cap_acc_rows(lp)
        a = lp.a.tolil()
        own = {}                                                     # year -> (x column of vintage = year, coefficient)
        for r, y in rows:
            cols = [(c, v) for c, v in zip(a.rows[r], a.data[r]) if x0 <= c < x1 and v != 0]
            assert len(cols) == 1, "T7c: L = 5 leaves exactly one live vintage per year"
            own[y] = cols[0]
        for r, y in rows:
            if y - 5 in own:
                c, v = own[y - 5]
                a[r, c] = v
                hits["n"] += 1
        import dataclasses
        return dataclasses.replace(lp, a=a.tocsr())
    _wrap_build_lp(monkeypatch, mutate)
    m = Run(cd, tmp_path / "mut")
    assert hits["n"] == 2, f"vacuity guard: {hits}"
    assert m.status("my.capacity") == "fail", m.failing()


def test_m26_omega_on_cap_acc_build_terms_fails_capacity(run, tmp_path, monkeypatch):
    """K - omega_y sum s x = K0 (T7b, rho = 5 %)."""
    _control_clean(run, "T7b")
    cd = copy_case("T7b", tmp_path)
    om = dict(zip(Y3, omegas(Y3, TAIL, 0.05)))
    hits = {"n": 0}

    def mutate(lp):
        rows, (x0, x1), _ = _cap_acc_rows(lp)
        a = lp.a.tolil()
        for r, y in rows:
            for i, c in enumerate(a.rows[r]):
                if x0 <= c < x1:
                    a.data[r][i] *= om[y]
                    hits["n"] += 1
        import dataclasses
        return dataclasses.replace(lp, a=a.tocsr())
    _wrap_build_lp(monkeypatch, mutate)
    m = Run(cd, tmp_path / "mut")
    assert hits["n"] >= 3, f"vacuity guard: {hits}"
    assert m.status("my.capacity") == "fail", m.failing()
    assert m.builds().loc[("peaker", 2030), "x"] != pytest.approx(20, abs=1e-3), "mutation did not change the solution"


def test_m27_pva_without_vintage_offset_fails_omega_and_zero_profit(run, tmp_path, monkeypatch):
    """Vintage annuities discounted from y1: PVA(2030) = pv_factor(rho, y1, 10, y1). Patched at capex.econ.pv_factor and
    every capex module that imported the name. T7b: omega calls have span 5, so only the PVA calls with span > 5 and
    start > base are changed (PVA(2030), span 10)."""
    _control_clean(run, "T7b")
    cd = copy_case("T7b", tmp_path)
    import capex.econ as econ
    orig = econ.pv_factor
    hits = {"n": 0}

    def bad(rho, start, span, base):
        if start > base and span > 5:
            hits["n"] += 1
            return orig(rho, base, span, base)
        return orig(rho, start, span, base)
    for name, mod in list(sys.modules.items()):
        if (name == "capex" or name.startswith("capex.")) and getattr(mod, "pv_factor", None) is orig:
            monkeypatch.setattr(mod, "pv_factor", bad)
    m = Run(cd, tmp_path / "mut")
    assert hits["n"] >= 1, f"vacuity guard: {hits}"
    assert m.status("my.omega") == "fail", m.failing()
    assert m.status("my.zero_profit") == "fail", m.failing()


# ================================================================ T7a identity over the small goldens (formulation 7.0.10)
_pj5 = _load_module("_g73_pj5", "test_pjm5bus.py")
_g4 = _load_module("_g73_g4", "test_g4_pjm5_golden.py")
GOLD2 = ["T1", "T2a", "T2b", "T2c", "T3a", "T3b", "T4"]
T7A = GOLD2 + ["pjm5bus_angle", "pjm5bus_ptdf"]


def stage_golden(key: str, tmp: Path, switches: dict | None = None, version: str | None = None) -> Path:
    name, _, form = key.partition("_")
    cd = tmp / "cases" / name
    shutil.copytree(CASES / name, cd)
    (tmp / "data").symlink_to(REPO / "data")
    cfg = _cfg(cd)
    if form:
        cfg["switches"] = {"tx.model": "dcpf", "tx.dcpf_form": form, "tx.ref_bus": "A"}   # golden SOURCE.txt
    cfg["switches"] = {**(cfg.get("switches") or {}), **(switches or {})}
    if version:
        cfg["formulation_version"] = version
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cd


def compare_with_golden(key: str, out: Path) -> None:
    name, _, form = key.partition("_")
    gold = REPO / "tests" / "golden" / (f"gate3/{name}/{form}" if form else f"gate2/{name}")
    gold_files = sorted(p.name for p in gold.iterdir() if p.name != "components.json")
    assert sorted(p.name for p in out.iterdir() if p.name != "run.json") == gold_files
    for f in gold_files:
        a, b = (gold / f).read_bytes(), (out / f).read_bytes()
        if f == "assumptions.md":
            a, b = (_pj5._mask_assumptions(x.decode()).encode() for x in (a, b))
        elif form and f in ("health.csv", "health_report.md"):
            b, _ = _g4.drop_loop_row(f, b)
        why = _g4.value_diff(f, a, b) if form and f in _g4.VALUE_FILES else _pj5._canonical_diff(f, a, b)
        assert why is None, f"{key}/{f}: {why}"


def _masked_components(comp: dict, golden: dict, same_env: bool) -> dict:
    c = _pj5._mask_components(comp, golden, same_env=same_env)
    cfg = c.get("config", {})
    cfg.pop("formulation_version", None)
    for k in [k for k in cfg.get("switches", {}) if k.startswith("my.")]:
        cfg["switches"].pop(k)
    return c


@pytest.mark.parametrize("key", T7A)
def test_t7a_harness_control_unswitched_copy_equals_golden(tmp_path, key):
    """Harness self-check (no my.* key): the staging and comparison used below accept the current code."""
    from capex.run import run_case
    run_case(stage_golden(key, tmp_path), tmp_path / "out")
    compare_with_golden(key, tmp_path / "out")


def _run_staged(key: str, root: Path, switches: dict | None, version: str):
    from capex.run import run_case
    root.mkdir()
    out = root / "out"
    sv, _h, fp = run_case(stage_golden(key, root, switches=switches, version=version), out)
    return sv, fp, out


@pytest.mark.parametrize("key", T7A)
def test_t7a_single_is_byte_identical_to_the_same_case_at_f07(tmp_path, key):
    """Formulation 7.0.10: with `my.mode: single` the LP, the fingerprint (masking my.* keys and version fields) and every
    canonical output equal the same case at F-0.7. (The goldens themselves are declared F-0.2/F-0.3 and lack the outputs
    later versions add; the unswitched-golden control above ties the code to them.)"""
    s7, fp7, a = _run_staged(key, tmp_path / "f07", None, "F-0.7")
    s8, fp8, b = _run_staged(key, tmp_path / "f08", {"my.mode": "single"}, "F-0.8")
    assert np.array_equal(s7.lp.a.toarray(), s8.lp.a.toarray())
    for f in ("c", "row_lo", "row_hi", "col_lo", "col_hi"):
        assert np.array_equal(getattr(s7.lp, f), getattr(s8.lp, f)), f
    assert s7.z_total == s8.z_total
    files = sorted(p.name for p in a.iterdir() if p.name != "run.json")
    assert files == sorted(p.name for p in b.iterdir() if p.name != "run.json")
    assert not {"builds.csv", "capacity_by_year.csv", "existing_by_year.csv", "pv_cost_by_year.csv"} & set(files)
    for f in files:
        x, y = (a / f).read_bytes(), (b / f).read_bytes()
        if f in ("assumptions.md", "health_report.md"):                  # run id, fingerprint and version lines
            x, y = (_mask_version_lines(t.decode()) for t in (x, y))
        assert x == y, f"{key}/{f}"
    assert _masked_components(fp7.components, fp7.components, True) == _masked_components(fp8.components, fp7.components, True)


def _mask_version_lines(text: str) -> str:
    skip = ("- run_id:", "- fingerprint", "- formulation")
    return "\n".join(l for l in text.splitlines() if not l.lower().startswith(skip)).replace("F-0.8", "F-0.7")


def restate_years(cd: Path, rho: float, years: list | None = None, life: int = 20) -> None:
    """Turn a single-year case into `multi` (default N = 1, tail 1) with year tables that restate the case data (7.0.10).
    The provenance source_id must be in the case's own sources registry (data-schema 6 rule 7)."""
    cfg = _cfg(cd)
    years = years or [cfg["model_year"]]
    registry = pd.read_csv(cd / cfg["tables"]["sources"]["file"])["source_id"].tolist()
    prov = dict(source_id="toy_spec" if "toy_spec" in registry else registry[0], vintage="F-0.8", retrieved="2026-12-23", method="assumed",
                basis="docs/formulation.md section 7.0.10 T7a restatement", confidence="low")
    res = pd.read_csv(cd / "resources.csv", float_precision="round_trip")
    cand = res["status"] == "candidate"
    if cand.any():
        res["life_yr"] = res.get("life_yr", pd.Series(np.nan, index=res.index)).astype("float")
        res.loc[cand & res["life_yr"].isna(), "life_yr"] = life
        res["life_yr"] = res["life_yr"].astype("Int64")
        res.to_csv(cd / "resources.csv", index=False)

    def col(r, c, default=""):
        return r[c] if c in r and pd.notna(r[c]) else default
    tables = {
        "existing_by_year": pd.DataFrame(
            [dict(resource_id=r.resource_id, year=year, k0_mw=r.k0_mw, e0_mwh=col(r, "e0_mwh"), **prov)
             for _, r in res.iterrows() for year in years]),
        "load_by_year": pd.DataFrame([dict(zone=z, year=year, load_factor=1.0, **prov)
                                      for z in pd.read_csv(cd / "zones.csv")["zone_id"] for year in years]),
    }
    hubs = (sorted(pd.read_csv(cd / "fuel_prices.csv")["fuel_hub"].unique()) if "fuel_prices" in cfg["tables"] else [])
    tables["fuel_by_year"] = pd.DataFrame([dict(fuel_hub=h, year=year, price_factor=1.0, **prov) for h in hubs for year in years],
                                          columns=["fuel_hub", "year", "price_factor", *prov])
    names = ["capex_usd_mw", "capex_usd_mwh", "fom_usd_mw_yr", "fom_usd_mwh_yr", "cfix_override_usd_mw_yr",
             "cfix_e_override_usd_mwh_yr", "xmax_mw", "xmax_mwh", "dollar_year"]
    pv_cols = list(prov)
    tables["candidate_by_vintage"] = pd.DataFrame(
        [dict(resource_id=r.resource_id, build_year=year, **{c: col(r, c) for c in names}, **{c: prov[c] for c in pv_cols})
         for _, r in res[cand].iterrows() for year in years], columns=["resource_id", "build_year", *names, *pv_cols])
    for t, df in tables.items():
        df.to_csv(cd / f"{t}.csv", index=False)
        cfg["tables"][t] = {"file": f"{t}.csv", "sha256": hashlib.sha256((cd / f"{t}.csv").read_bytes()).hexdigest()}
    if cand.any():
        cfg["tables"]["resources"]["sha256"] = hashlib.sha256((cd / "resources.csv").read_bytes()).hexdigest()
    cfg["formulation_version"] = "F-0.8"
    cfg["switches"] = {**(cfg.get("switches") or {}), "my.mode": "multi", "my.years": years, "my.tail_years": 1,
                       "my.discount_rate": rho}
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


@pytest.mark.parametrize("key", T7A)
def test_t7a_restatement_tables_are_written_and_pinned(tmp_path, key):
    cd = stage_golden(key, tmp_path)
    restate_years(cd, 0.07)
    cfg = _cfg(cd)
    for t in ("existing_by_year", "load_by_year", "fuel_by_year", "candidate_by_vintage"):
        assert hashlib.sha256((cd / f"{t}.csv").read_bytes()).hexdigest() == cfg["tables"][t]["sha256"]
    res = pd.read_csv(cd / "resources.csv")
    assert len(pd.read_csv(cd / "existing_by_year.csv")) == len(res)
    assert len(pd.read_csv(cd / "candidate_by_vintage.csv")) == int((res.status == "candidate").sum())


@lru_cache(maxsize=None)
def _single_solution(key: str, tmp_root: str):
    from capex.data import load_case
    from capex.run import solve_case
    tmp = Path(tmp_root) / f"single_{key}"
    tmp.mkdir()
    return solve_case(load_case(stage_golden(key, tmp)))


@pytest.fixture(scope="module")
def single_root(tmp_path_factory):
    return str(tmp_path_factory.mktemp("t7a_single"))


@pytest.mark.parametrize("rho", [0.0, 0.07])
@pytest.mark.parametrize("key", T7A)
def test_t7a_multi_n1_same_lp_and_bit_identical_z(tmp_path, single_root, key, rho):
    from capex.data import load_case
    from capex.run import solve_case
    s = _single_solution(key, single_root)
    cd = stage_golden(key, tmp_path)
    restate_years(cd, rho)
    m = solve_case(load_case(cd))
    assert m.lp.a.shape == s.lp.a.shape
    a, b = m.lp.a.tocsr().copy(), s.lp.a.tocsr().copy()
    a.sum_duplicates(), b.sum_duplicates(), a.sort_indices(), b.sort_indices()
    for f in ("indptr", "indices", "data"):
        assert np.array_equal(getattr(a, f), getattr(b, f)), f
    for f in ("c", "row_lo", "row_hi", "col_lo", "col_hi"):
        assert np.array_equal(getattr(m.lp, f), getattr(s.lp, f)), f
    assert m.z_total == s.z_total
