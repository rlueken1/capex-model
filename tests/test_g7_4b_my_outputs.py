"""Verifier tests, G7-4b: `my.*` health, certificates, outputs and warnings (formulation 7.0.6-7.0.11, 3.1; data-schema 5,
6 rule 13). Written from the spec only. Complements tests/test_g7_3_multiyear.py (same interface conventions, see its header;
its closed forms and case helpers are reused here).

Added interface assumptions (the spec names the items, not every layout; adjust only these if the builder differs, and say so):
  - builds.csv is keyed (resource_id, vintage, column) with column x | xP | xE; rents.csv rent_pwr / rent_en are R^P / R^E;
  - build_cert.csv: resource_id, vintage, column, x, status, c_data, c_lp, rent, pass (data-schema 5, formulation 3.1);
  - build_range.csv: per tech and measure; if the builder adds a vintage/year key, rows are summed over it (the spec does
    not say whether a multi-year range is per tech over all vintages or per vintage);
  - a rule-13 warning is a health row with status `warn` whose check_id or detail names it;
  - the assumptions book names each year table (table or file name);
  - LP column blocks x, xP, xE (lp.cols) for the zero-profit mutation.
"""
from __future__ import annotations

import dataclasses
import importlib.util
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]


def _load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "tests" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


g = _load("_g74b_g73", "test_g7_3_multiyear.py")

YEAR_TABLES = ["existing_by_year", "load_by_year", "fuel_by_year", "candidate_by_vintage"]
ARB_RENT = 4 * 3_866.30          # T2b/T2c: combined rent R^P + 4 R^E of the arbitrage value ($/MW-yr, formulation 10)
Z_T2B = 26_245_348.15            # formulation 10, T2b
S_YEARS, S_RHO = [2025, 2026], 0.05
S_OM = g.omegas(S_YEARS, 1, S_RHO)


def storage_case(tmp: Path, name: str, *, xmax=None) -> Path:
    """T2b / T2c restated as `multi` over two identical years with life 1, so each vintage is the single-year toy."""
    cd = g.stage_golden(name, tmp)
    if xmax:
        f = cd / "resources.csv"
        res = pd.read_csv(f, float_precision="round_trip")
        res[["xmax_mw", "xmax_mwh"]] = res[["xmax_mw", "xmax_mwh"]].astype(float)
        res.loc[res.status == "candidate", ["xmax_mw", "xmax_mwh"]] = xmax
        res.to_csv(f, index=False)
    g.restate_years(cd, S_RHO, years=S_YEARS, life=1)
    return cd


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    cache: dict = {}

    def get(name, **edits):
        key = (name, repr(sorted(edits.items())))
        if key not in cache:
            tmp = tmp_path_factory.mktemp("g74b_" + name)
            if name in ("T2b_multi", "T2c_multi"):
                cd = storage_case(tmp, name.split("_")[0], **edits)
            else:
                cd = g.copy_case(name, tmp, **edits)
            cache[key] = g.Run(cd, tmp / "out")
        return cache[key]
    return get


def rows(r, check_id):
    c = r.health.checks
    return c[c["check_id"] == check_id]


# ================================================================ check (d): PV zero profit, storage
def _storage_pv(r):
    """{vintage: (combined pv_rent_usd P + 4 E, combined c_pv P + 4 E, x^P, x^E)} and own PV rent from rents.csv."""
    b = r.builds().reset_index().set_index(["resource_id", "vintage", "column"])
    rents = r.csv("rents")
    rents = rents[rents.resource_id == "bat"].set_index("year")
    out = {}
    for k, v in enumerate(S_YEARS):
        p, e = b.loc[("bat", v, "xP")], b.loc[("bat", v, "xE")]
        own_p, own_e = S_OM[k] * rents.loc[v, "rent_pwr"], S_OM[k] * rents.loc[v, "rent_en"]     # life 1: one year each
        out[v] = dict(pv=p.pv_rent_usd + 4 * e.pv_rent_usd, own=(own_p, own_e), col=(p.pv_rent_usd, e.pv_rent_usd),
                      c=p.c_pv_usd + 4 * e.c_pv_usd, xP=p.x, xE=e.x, gap=(p.zero_profit_gap_rel, e.zero_profit_gap_rel))
    return out


def test_storage_toy_restated_two_years_objective_and_builds(run):
    r = run("T2b_multi")
    assert r.z == pytest.approx(sum(S_OM) * Z_T2B, rel=1e-9)
    b = r.builds().reset_index().set_index(["resource_id", "vintage", "column"])
    for v in S_YEARS:
        assert b.loc[("bat", v, "xP"), "x"] == pytest.approx(10, abs=1e-6)
        assert b.loc[("bat", v, "xE"), "x"] == pytest.approx(40, abs=1e-6)


def test_storage_pv_rent_at_max_matches_spec_t2b(run):
    for k, v in enumerate(S_YEARS):
        s = _storage_pv(run("T2b_multi"))[v]
        assert s["col"] == pytest.approx(s["own"], rel=1e-6, abs=1e-3), v          # per MW / per MWh (amendment 4)
        assert s["pv"] == pytest.approx(S_OM[k] * ARB_RENT, rel=1e-5), v
        assert s["c"] == pytest.approx(S_OM[k] * 12_000.0, rel=1e-12), v
        assert s["pv"] >= s["c"] * (1 - 1e-6)                                      # at X^max: rent >= cost


def test_storage_pv_zero_profit_interior(run):
    s = _storage_pv(run("T2b_multi", xmax=[1000.0, 4000.0]))
    for k, v in enumerate(S_YEARS):
        assert 1e-3 < s[v]["xP"] < 1000 - 1e-3, "vacuity: the build must be interior"
        assert s[v]["pv"] == pytest.approx(s[v]["c"], rel=1e-6), v
        assert s[v]["c"] == pytest.approx(S_OM[k] * 12_000.0, rel=1e-12), v


def test_storage_zero_profit_gap_is_written_for_interior_builds(run):
    """Interior storage: the gap is finite and within 1e-6 (the combined or effective-rent gap, formulation 3.1
    amendment 1; a raw per-column gap would not vanish when the duration duals carry rent between P and E)."""
    s = _storage_pv(run("T2b_multi", xmax=[1000.0, 4000.0]))
    for v in S_YEARS:
        finite = [abs(x) for x in s[v]["gap"] if pd.notna(x)]
        assert finite, (v, "zero_profit_gap_rel is NaN for both storage columns")
        assert max(finite) <= 1e-6, v


def test_storage_pv_rent_at_zero_is_in_the_t2c_interval(run):
    s = _storage_pv(run("T2c_multi"))
    for k, v in enumerate(S_YEARS):
        assert s[v]["xP"] == pytest.approx(0, abs=1e-6)
        assert S_OM[k] * ARB_RENT * (1 - 1e-5) <= s[v]["pv"] <= s[v]["c"] * (1 + 1e-6), v
        assert s[v]["c"] == pytest.approx(S_OM[k] * 20_000.0, rel=1e-12), v


@pytest.mark.parametrize("name,edits", [("T2b_multi", {}), ("T2b_multi", {"xmax": [1000.0, 4000.0]}), ("T2c_multi", {})],
                         ids=["at_max", "interior", "at_zero"])
def test_storage_multi_health(run, name, edits):
    r = run(name, **edits)
    for c in g.HEALTH_IDS:
        assert r.status(c) == "pass", (name, c)
    assert r.failing() == []


def test_my_health_one_row_per_check_id_family_my(run):
    r = run("T7i")
    for c in g.HEALTH_IDS:
        t = rows(r, c)
        assert len(t) == 1, (c, len(t))
        if c.startswith("my."):
            assert t["family"].iloc[0] == "my", c


@pytest.mark.parametrize("name,block,edits", [("T7b", "x", {}), ("T2b_multi", "xE", {"xmax": [1000.0, 4000.0]})],
                         ids=["thermal", "storage"])
def test_perturbed_build_cost_fails_my_zero_profit(run, tmp_path, monkeypatch, name, block, edits):
    """The LP's build cost is 1 % above the case data: rent equals the LP cost, not c_{r,v} recomputed from the case."""
    assert run(name, **edits).status("my.zero_profit") == "pass", "control must be clean"
    cd = storage_case(tmp_path, "T2b", **edits) if name == "T2b_multi" else g.copy_case(name, tmp_path)
    hits = {"n": 0}

    def mutate(lp):
        b = lp.cols[block]
        c = np.array(lp.c, dtype=float)
        c[b.offset:b.offset + b.size] *= 1.01
        hits["n"] += b.size
        return dataclasses.replace(lp, c=c)
    g._wrap_build_lp(monkeypatch, mutate)
    m = g.Run(cd, tmp_path / "mut")
    assert hits["n"] >= 2, f"vacuity guard: {hits}"
    assert m.status("my.zero_profit") == "fail", m.failing()


def test_omega_ratio_warns_above_100_and_never_fails(run):
    assert run("T7b").status("my.omega_ratio") == "pass"
    r = run("T7e", rho=0.5)
    om = g.omegas([2025, 2035, 2045], 10, 0.5)
    assert max(om) / min(om) > 100, "vacuity guard"
    assert r.status("my.omega_ratio") == "warn"
    assert float(rows(r, "my.omega_ratio")["value"].iloc[0]) == pytest.approx(max(om) / min(om), rel=1e-9)
    assert "omega" in (r.out / "conditioning.json").read_text()


# ================================================================ build certificates and ranges under multi (7.0.6, 3.1)
BUILD_HARD = ["build.zero_profit_data", "build.bound_rent", "build.cost_recompute", "build.revenue_identity_data",
              "build.money_closure", "build.solver_infeas", "build.reduced_cost", "build.linear", "build.dual_objective"]


def _closed_c_rent_t7b(rho=0.05):
    om = g.omegas(g.Y3, g.TAIL, rho)
    c = {v: 60_000.0 * g.pva(rho, v, 20, g.T_END, 2025) for v in g.Y3}
    return om, c


def test_build_cert_has_one_row_per_vintage_with_pv_cost_and_rent(run):
    r = run("T7b")
    t = r.csv("build_cert")
    assert {"resource_id", "vintage", "column", "x", "status", "c_data", "c_lp", "rent", "pass"} <= set(t.columns)
    t = t.set_index("vintage")
    assert sorted(t.index) == g.Y3 and (t.resource_id == "peaker").all()
    om, c = _closed_c_rent_t7b()
    for v in g.Y3:
        assert t.loc[v, "c_data"] == pytest.approx(c[v], rel=1e-9), v
        assert t.loc[v, "c_lp"] == pytest.approx(c[v], rel=1e-9), v
        assert bool(t.loc[v, "pass"])
    assert t.loc[2025, "status"] == "at_zero" and t.loc[2025, "rent"] <= c[2025] * (1 + 1e-6)
    for v in (2030, 2035):
        assert t.loc[v, "status"] == "interior" and t.loc[v, "rent"] == pytest.approx(c[v], rel=1e-6), v
    assert (r.out / "build_cert_summary.csv").exists()


@pytest.mark.parametrize("name", ["T7b", "T7c", "T7d", "T7e", "T7g", "T7h", "T7i"])
def test_build_health_rows_present_and_pass(run, name):
    r = run(name)
    for c in BUILD_HARD:
        assert r.status(c) == "pass", (name, c)


def test_build_cert_storage_combined_column_per_vintage(run):
    t = run("T2b_multi").csv("build_cert")
    t = t[t.column == "xP+dxE"].set_index("vintage")       # dur_min = dur_max = 4: combined column (formulation 3.1)
    assert sorted(t.index) == S_YEARS
    for k, v in enumerate(S_YEARS):
        assert t.loc[v, "c_data"] == pytest.approx(S_OM[k] * 12_000.0, rel=1e-9), v
        assert t.loc[v, "rent"] == pytest.approx(S_OM[k] * ARB_RENT, rel=1e-5), v
        assert bool(t.loc[v, "pass"])


@pytest.mark.parametrize("name,total", [("T7b", 40.0), ("T7c", 300.0)])
def test_build_range_under_multi(run, name, total):
    r = run(name, switches={"audit.build_range": "on"})
    assert r.z == pytest.approx(g._expected_z(name), rel=1e-9), "audit-only switch must not change Z"
    t = r.csv("build_range")
    assert {"tech", "measure", "vintage", "x_star", "x_min", "x_max", "status_min", "status_max"} <= set(t.columns)
    assert (t.status_min == "Optimal").all() and (t.status_max == "Optimal").all()
    assert (t.x_min <= t.x_star + 1e-2).all() and (t.x_star <= t.x_max + 1e-2).all()
    sums = t.groupby("tech")[["x_star", "x_min", "x_max"]].sum()
    assert sorted(sums.index) == ["peaker"]
    for col in ("x_star", "x_min", "x_max"):                 # unique optimum: range collapses on the closed form
        assert sums.loc["peaker", col] == pytest.approx(total, abs=1e-2), col


def test_build_range_t7i_per_vintage_closed_form(run):
    """Formulation 3.1 cap c'x <= Z* + 1e-6 |Z*| with groups (tech, measure, vintage) (7.0.12 item 4): each group spends
    the whole slack s on its own. T7i (vintages independent) swap costs per MW, hours from the T1 load-duration curve:
    less peaker = more base: 150,000 - 60,000 - 60 x 1,460 = 2,400 (also the base x_max);
    less base = more peaker: 60,000 + 60 x 4,380 - 150,000 = 172,800; extra idle peaker: 60,000."""
    r = run("T7i", switches={"audit.build_range": "on"})
    assert r.z == pytest.approx(g.Z_T7I, rel=1e-9)
    t = r.csv("build_range").set_index(["tech", "vintage"])
    assert sorted(t.index) == sorted((k, v) for k in ("base", "peaker") for v in (2025, 2026, 2027))
    assert (t.status_min == "Optimal").all() and (t.status_max == "Optimal").all()
    s = 1e-6 * g.Z_T7I
    want = {"peaker": (30.0, 30.0 - s / 2_400, 30.0 + s / 60_000),
            "base": (120.0, 120.0 - s / 172_800, 120.0 + s / 2_400)}
    for (tech, v), row in t.iterrows():
        assert (row.x_star, row.x_min, row.x_max) == pytest.approx(want[tech], abs=1e-4), (tech, v)


# ================================================================ objective.csv and data-schema 5 outputs under multi
@pytest.mark.parametrize("name", ["T7b", "T7c", "T7i"])
def test_objective_z_inv_by_year_and_pv_sums_to_z(run, name):
    r = run(name)
    cd = g.CASES / name
    sw = g._cfg(cd)["switches"]
    years, rho = sw["my.years"], sw["my.discount_rate"]
    om = g.omegas(years, sw["my.tail_years"], rho)
    life = pd.read_csv(cd / "resources.csv").set_index("resource_id").tech_life_yr
    a = pd.read_csv(cd / "candidate_by_vintage.csv").set_index(["resource_id", "build_year"]).cfix_override_usd_mw_yr
    x = g._expected_builds(name)
    t = r.csv("objective")
    assert {"component", "id", "value_usd_yr", "year", "pv_usd"} <= set(t.columns)
    parts = t[t.component != "total"]
    assert parts.pv_usd.sum() == pytest.approx(r.z, rel=1e-9)             # no existing FOM in these toys: PV Z0 = 0
    inv = parts[parts.component == "Z_inv"].set_index(["id", "year"])
    for rid in {rid for rid, _ in x}:
        for k, y in enumerate(years):                                     # every annuity here covers its whole span
            annual = sum(a[(rid, v)] * q for (i, v), q in x.items() if i == rid and g.survives(v, y, life[rid]))
            assert inv.loc[(rid, y), "value_usd_yr"] == pytest.approx(annual, rel=1e-9, abs=1e-3), (rid, y)
            assert inv.loc[(rid, y), "pv_usd"] == pytest.approx(om[k] * annual, rel=1e-9, abs=1e-3), (rid, y)
    pvc = r.csv("pv_cost_by_year")
    assert parts[parts.component == "Z_inv"].pv_usd.sum() == pytest.approx(
        pvc[pvc.component.isin(["inv", "fom"])].pv_usd.sum(), rel=1e-9)


def test_builds_and_capacity_by_year_columns(run):
    r = run("T7b")
    assert {"resource_id", "vintage", "column", "zone", "tech", "x", "x_max", "status", "ann_usd", "pva", "fom_usd",
            "omega_life", "c_pv_usd", "life_econ_yr", "life_tech_yr", "pv_rent_usd",
            "zero_profit_gap_rel"} <= set(r.csv("builds").columns)
    b = r.builds()
    assert b.loc[("peaker", 2025), "status"] == "at_zero" and b.loc[("peaker", 2030), "status"] == "interior"
    om, c = _closed_c_rent_t7b()
    for v in (2030, 2035):                                   # pv_rent_usd is per MW (amendment 4)
        assert b.loc[("peaker", v), "pv_rent_usd"] == pytest.approx(c[v], rel=1e-6), v
        assert b.loc[("peaker", v), "zero_profit_gap_rel"] <= 1e-6
        assert (b.loc[("peaker", v), "life_econ_yr"], b.loc[("peaker", v), "life_tech_yr"]) == (20, 20)
    cap = r.csv("capacity_by_year")
    assert {"resource_id", "year", "column", "existing", "new", "total", "alive_vintages"} <= set(cap.columns)
    alive = cap.set_index(["resource_id", "year"]).loc[("peaker", 2035), "alive_vintages"]
    assert "2030" in str(alive) and "2035" in str(alive)


def test_existing_by_year_is_the_input_echoed(run):
    out = run("T7h").csv("existing_by_year").sort_values(["resource_id", "year"]).reset_index(drop=True)
    src = pd.read_csv(g.CASES / "T7h" / "existing_by_year.csv").sort_values(["resource_id", "year"]).reset_index(drop=True)
    for c in ("resource_id", "year"):
        assert out[c].tolist() == src[c].tolist()
    assert np.allclose(out.k0_mw, src.k0_mw)
    assert np.allclose(out.e0_mwh.astype(float), src.e0_mwh.astype(float), equal_nan=True)


def test_pv_cost_by_year_columns_undiscounted_and_omega(run):
    t = run("T7b").csv("pv_cost_by_year")
    assert {"year", "component", "undiscounted_usd", "pv_usd", "omega"} <= set(t.columns)
    parts = t[t.component != "total"].set_index(["year", "component"])
    om = dict(zip(g.Y3, g.omegas(g.Y3, g.TAIL, 0.05)))
    for y in g.Y3:
        assert parts.loc[(y, "var"), "omega"] == pytest.approx(om[y], rel=1e-12)
    # annuities paid over the 5 calendar years of each span: 20 MW x 60,000 in 2030-2034, 40 MW in 2035-2039
    for y, u in ((2025, 0.0), (2030, 6.0e6), (2035, 12.0e6)):
        assert parts.loc[(y, "inv"), "undiscounted_usd"] == pytest.approx(u, rel=1e-9, abs=1e-3), y
    for y, d in zip(g.Y3, (100, 120, 140)):
        assert parts.loc[(y, "var"), "undiscounted_usd"] == pytest.approx(5 * g.MC * g.H * d, rel=1e-9), y


@pytest.mark.parametrize("name,tables", [
    ("T7h", ["dispatch", "zone_hourly", "storage", "price_setter", "curtailment", "unserved", "rents", "capacity"]),
    ("T7b", ["dispatch", "zone_hourly", "flows", "price_setter", "unserved", "rents", "capacity"])])
def test_per_year_outputs_carry_a_year_key(run, name, tables):
    r = run(name)
    years = g._cfg(g.CASES / name)["switches"]["my.years"]
    for f in tables:
        t = r.csv(f)
        assert "year" in t.columns, f
        if len(t):
            assert set(t.year.astype(int)) <= set(years), f
    for f in ("dispatch", "zone_hourly", "price_setter", "rents", "capacity"):
        assert set(r.csv(f).year.astype(int)) == set(years), f


@pytest.mark.parametrize("table", ["rents"])
def test_multi_rents_keeps_every_single_year_column(run, table):
    single = pd.read_csv(REPO / "tests" / "golden" / "gate2" / "T1" / f"{table}.csv")
    assert set(single.columns) | {"year"} <= set(run("T7i").csv(table).columns)


def test_multi_capacity_keeps_every_single_year_column(run):
    single = pd.read_csv(REPO / "tests" / "golden" / "gate2" / "T1" / "capacity.csv")
    assert set(single.columns) | {"year"} <= set(run("T7i").csv("capacity").columns)


def test_multi_capacity_and_rents_values_by_year(run):
    r = run("T7b")
    cap = r.csv("capacity").set_index(["resource_id", "year"])
    for y, (old, new) in {2025: (0, 0), 2030: (0, 20), 2035: (0, 40)}.items():
        assert cap.loc[("peaker", y), "existing_mw"] == pytest.approx(old, abs=1e-6)
        assert cap.loc[("peaker", y), "new_mw"] == pytest.approx(new, abs=1e-6)
        assert cap.loc[("gas", y), "existing_mw"] == pytest.approx(100, abs=1e-6)
    rents = r.csv("rents")
    scale = rents.energy_revenue.abs().clip(lower=1.0)
    assert (rents.revenue_identity_residual.abs() / scale <= 1e-6).all()


# ================================================================ rule-13 warnings and assumptions book
def _tech_life_warnings(r):
    c = r.health.checks
    text = (c["check_id"].astype(str) + " " + c["detail"].astype(str)).str.lower()
    return c[(c.status == "warn") & text.str.contains("tech_life|multiple of|start-of-span|span rule")]


def test_tech_life_not_multiple_of_spans_warns(tmp_path, run):
    assert len(_tech_life_warnings(run("T7c"))) == 0, "control: L = 5 with 5-year spans"
    cd = g.copy_case("T7c", tmp_path)
    f = cd / "resources.csv"
    res = pd.read_csv(f, float_precision="round_trip")
    res.loc[res.status == "candidate", "tech_life_yr"] = 7
    res.to_csv(f, index=False)
    cfg = g._cfg(cd)
    cfg["tables"]["resources"]["sha256"] = g.hashlib.sha256(f.read_bytes()).hexdigest()
    (cd / "case.yaml").write_text(g.yaml.safe_dump(cfg, sort_keys=False))
    r = g.Run(cd, tmp_path / "out")
    w = _tech_life_warnings(r)
    assert len(w) >= 1
    assert "peaker" in " ".join(w["detail"].astype(str))
    assert r.failing() == []


def test_assumptions_book_lists_year_tables(run):
    text = (run("T7b").out / "assumptions.md").read_text()
    for t in YEAR_TABLES:
        assert t in text, t


def test_assumptions_book_annualization_has_each_vintage(run):
    t = run("T7i").csv("annualization")
    assert sorted(zip(t.resource_id, t.vintage)) == sorted((r, v) for r in ("base", "peaker") for v in (2025, 2026, 2027))
    assert "Annualization" in (run("T7i").out / "assumptions.md").read_text()
    assert json.loads((run("T7i").out / "run.json").read_text())["status"] == "Optimal"
