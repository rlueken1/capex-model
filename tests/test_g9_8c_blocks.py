"""G9-8c verifier: block-by-block solve of fixed-fleet runs (DECISIONS 156, 158 (1); formulation 7.2, 7.3.16 D).

Written from the requirement, not from the code. Entry points used: `scripts/g9/blocks.py` (`partition`, `solve_blocks`,
`BlockSolver`, `certificate`) and the command line of `scripts/g9/res_run.py`. The judge never compares vertices: a stitched
solution must be a primal and dual optimal point of the MONOLITHIC LP. Two judges, neither from the runner:
  * `judge`: every KKT quantity recomputed from the arrays of the monolithic LP (`capex.model.build_lp`);
  * `toys.RefLP`: this verifier's own LP written from the spec (tests/g9_8b_toys.py), where the toy has no linked storage.
Prices, health and the outputs that are unique at the optimum are compared on top. Section "guards" shows that wrongly stitched
solutions are rejected.

SPEC-GAP list (points the requirement left open; all three ruled by the formulation lead, DECISIONS 162, formulation 7.3.16 D):
  1 linked storage with zero capacity: separability is decided from the LP alone, so "no linked storage has capacity" means "no
    linked-storage row is in the LP". Present with zero capacity, it keeps its st_link* rows: monolithic, with the reason, exact;
  2 rows with only fixed columns (an annual PRM row of a fixed fleet) do not force a fallback, but their feasibility is checked;
  3 "outputs equal" = outputs that are unique at the optimum, plus an optimality certificate of the stitched solution in the full LP.
"""
from __future__ import annotations

import dataclasses
import gzip
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import scipy.sparse as sp
import yaml

import g9_8b_toys as toys

REPO = Path(__file__).resolve().parents[1]
for p in ("scripts", "scripts/g9"):
    sys.path.insert(0, str(REPO / p))
import blocks as bl              # noqa: E402

from capex.audit.report import health_report          # noqa: E402
from capex.data import load_case                      # noqa: E402
from capex.model import Block, build_lp               # noqa: E402
from capex.run import output_tables, solve_case       # noqa: E402
from capex.solver import SolverError, SolveStatus     # noqa: E402

Z_REL, KKT, TOL_PI = 1e-9, 1e-8, 0.01      # solver feasibility tolerance is 1e-9 per row; 1e-8 leaves room for one sum per row
EPS0 = {"reserves.enabled": "on", "reserves.tiebreak_eps": 0}
VOLL = toys.VOLL


# ================================================================ toys: five 3-day blocks with unequal weights
def day3(a, b, c):
    return ([a] * 8 + [b] * 8 + [c] * 8) * 3


W = [30.0, 50.0, 1 + 1 / 3, 20.0, 365 / 3 - 101 - 1 / 3]
# thermal capacity 210 MW: only p3 (260, 235) is short of energy; p4 (205) is short of reserves only
LOADS = [day3(60, 95, 130), day3(40, 150, 110), day3(150, 260, 235), day3(90, 90, 205), day3(20, 45, 75)]    # block 3: scarce
PERIODS = [(f"p{i}", w, d) for i, (w, d) in enumerate(zip(W, LOADS), 1)]
THERMAL = [toys.th("a", 20, 80), toys.th("b", 50, 60), toys.th("c", 90, 70)]
BATTERY = toys.sto("s", 10, 30)
LDES = dict(toys.sto("ld", 15, 600), long_duration="True")
CAND = toys.cand("k", 30, 60_000, 30)
LDES_CAND = dict(LDES, status="candidate", k0_mw=0, e0_mwh=0, xmax_mw=8, xmax_mwh=80, cfix_override_usd_mw_yr=1000,
                 cfix_e_override_usd_mwh_yr=100)


def toy(**kw) -> dict:
    s = dict(desc="blocks", periods=PERIODS, resources=THERMAL + [BATTERY], products=toys.SPIN,
             req={("spin", "ar"): (0.1, 5, [(0.5, 300), (1, 850)])},
             elig={("a", "spin"): 0.02, ("b", "spin"): 1, ("c", "spin"): 1, ("s", "spin"): 0.05},
             switches={"reserves.enabled": "on"})
    return s | kw


def variant(**switches) -> dict:
    return {k.replace("__", "."): v for k, v in switches.items()}


SEPARABLE = {
    "s1": toy(),                                                           # G9-8b defaults: graded eps, ramp limits as bounds
    "s1_eps0": toy(switches=EPS0),
    "s1_row": toy(switches=EPS0 | {"reserves.ramp_form": "row"}),
    "off": toy(switches={}),                                               # battery, no reserves
    "thermal": toy(switches={}, resources=THERMAL, products=None),         # closed form below
    "two_areas": dict(toys.spec("multi"), periods=PERIODS),                # two zones, two products, storage first
    "ldes_off": toy(resources=THERMAL + [BATTERY, LDES], switches={"reserves.enabled": "on", "storage.inter_period": "off"}),
    "years": toy(resources=THERMAL, years=[2025, 2026], rho=0.07, load_factor=[1.0, 1.05], products=None, switches={},
                 k0_by_year={"a": [80, 70], "b": [60, 60], "c": [70, 80]}),
}
COUPLED = {                                                                # what links the blocks
    "inter_period_all": toy(switches={"storage.inter_period": "all"}),     # the battery itself is linked
    "ldes": toy(resources=THERMAL + [BATTERY, LDES], switches={}),
    "ldes_s1": toy(resources=THERMAL + [BATTERY, LDES]),
    "candidate": toy(resources=THERMAL + [BATTERY, CAND]),                 # a build column: the fleet is not fixed
}
SPECS = SEPARABLE | COUPLED
WITH_RES = [n for n in SEPARABLE if toys.reserves_on(SEPARABLE[n])]


@dataclasses.dataclass
class Got:
    sv: object
    health: object
    tables: dict
    record: dict


@pytest.fixture(scope="module")
def case(tmp_path_factory):
    cache = {}

    def get(name):
        if name not in cache:
            cache[name] = load_case(toys.write(SPECS[name], tmp_path_factory.mktemp(name) / "case", case_id=name))
        return cache[name]
    return get


@pytest.fixture(scope="module")
def got(case):
    """got(name, mode, jobs): one audited solve. mode None = the product without the runner's solver at all."""
    cache = {}

    def get(name, mode="auto", jobs=1) -> Got:
        key = (name, mode, jobs if mode == "auto" else 0)
        if key not in cache:
            c = case(name)
            solver = None if mode is None else bl.BlockSolver(c.solver_config, mode=mode, jobs=jobs)
            sv = solve_case(c, solver=solver)
            h = health_report(sv)
            cache[key] = Got(sv, h, output_tables(sv, h), getattr(solver, "record", {}))
        return cache[key]
    return get


# ================================================================ the judge
def kkt(lp, x, y) -> dict:
    """Primal and dual infeasibility and the primal-dual gap of (x, y) in the full LP, from its arrays only."""
    act, d = lp.a @ x, lp.c - lp.a.T @ y
    primal = dual = zd = 0.0
    for v, lo, hi in ((x, lp.col_lo, lp.col_hi), (act, lp.row_lo, lp.row_hi)):
        for b, sign in ((lo, 1), (hi, -1)):
            f = np.isfinite(b)
            primal = max(primal, np.max(sign * (b[f] - v[f]) / np.maximum(1, np.abs(b[f])), initial=0.0))
    for v, lo, hi in ((d, lp.col_lo, lp.col_hi), (y, lp.row_lo, lp.row_hi)):
        for b, part in ((lo, np.maximum(v, 0)), (hi, np.minimum(v, 0))):
            f = np.isfinite(b)
            zd += float(part[f] @ b[f])
            dual = max(dual, np.max(np.abs(part[~f]), initial=0.0))
    zp = float(lp.c @ x)
    return dict(primal=float(primal), dual=float(dual), gap=abs(zp - zd) / max(1.0, abs(zp)), z=zp)


def judge(lp, sol, z_mono: float) -> list[str]:
    """Everything the requirement asks of a stitched solution, as a list of violations (empty = accepted)."""
    k, bad = kkt(lp, sol.x, sol.row_dual), []
    d_scale = max(1.0, float(np.max(np.abs(lp.c))))
    if k["primal"] > KKT:
        bad.append(f"primal {k['primal']:.2e}")
    if k["dual"] > KKT * d_scale:
        bad.append(f"dual {k['dual']:.2e}")
    if k["gap"] > Z_REL:
        bad.append(f"gap {k['gap']:.2e}")
    if abs(k["z"] - z_mono) > Z_REL * max(1.0, abs(z_mono)):
        bad.append(f"Z {k['z']!r} against {z_mono!r}")
    if abs(sol.objective - k["z"]) > Z_REL * max(1.0, abs(k["z"])):
        bad.append(f"reported objective {sol.objective!r} is not c'x = {k['z']!r}")
    if np.max(np.abs(sol.row_activity - lp.a @ sol.x), initial=0) > KKT * max(1.0, np.max(np.abs(lp.a @ sol.x), initial=0)):
        bad.append("row_activity is not Ax")
    if np.max(np.abs(sol.col_dual - (lp.c - lp.a.T @ sol.row_dual)), initial=0) > KKT * d_scale:
        bad.append("col_dual is not c - A'y")                      # fixed columns included
    return bad


def objective(lp, sol) -> float:
    return float(lp.c @ sol.x)


def named(sv, rows: bool) -> dict:
    """Unscaled primal (columns) or duals (rows) under the names of RefLP."""
    out = {}
    blocks_, values = (sv.lp.rows, sv.y) if rows else (sv.lp.cols, sv.x)
    for b in blocks_.values():
        if not b.size:
            continue
        for rec, val in zip(b.frame().to_dict("records"), values[b.at(b.flats())]):
            hour = (rec.get("year"), rec["period"], int(rec["t"])) if "t" in rec else None
            if "step_s" in rec:
                i = (rec["product"], rec["reserve_area"], int(rec["step_s"]))
            elif "reserve_area" in rec:
                i = (rec["product"], rec["reserve_area"])
            elif "product" in rec:
                i = (rec["resource"], rec["product"])
            else:
                i = rec.get("resource", rec.get("zone"))
            out[(rec["label"], i, hour)] = float(val)
    return out


def period_of(blocks_: dict, n: int) -> tuple[np.ndarray, list]:
    """Period of every LP position (None = annual) and its name without the period, from the block labels."""
    per, name = np.full(n, None, dtype=object), [None] * n
    for b in blocks_.values():
        if not b.size:
            continue
        f = b.frame()
        rest = [c for c in f.columns if c != "period"]
        for pos, rec in zip(b.at(b.flats()), f.to_dict("records")):
            per[pos] = (rec.get("year"), rec["period"]) if "period" in rec else None
            name[pos] = tuple(rec[c] for c in rest if c != "year")
    return per, name


def unique_hours(t: pd.DataFrame) -> pd.Series:
    return t.price_lo.isna() | ((t.price_hi - t.price_lo).abs() <= 1e-9)


# ================================================================ 1. exactness
@pytest.mark.parametrize("name", SEPARABLE)
def test_block_solve_is_used_and_is_optimal_in_the_monolithic_lp(name, got):
    a, mono = got(name), got(name, "off")
    assert a.record["mode"] == "blocks" and not a.record["reason"], a.record
    assert a.record["blocks"] >= len(PERIODS), "fewer solves than 3-day blocks"
    assert mono.record["mode"] == "monolithic"
    assert (a.sv.lp.a != mono.sv.lp.a).nnz == 0
    assert judge(a.sv.lp, a.sv.sol, objective(mono.sv.lp, mono.sv.sol)) == []
    assert a.sv.z_total == pytest.approx(mono.sv.z_total, rel=Z_REL)


@pytest.mark.parametrize("name", SEPARABLE)
def test_block_solution_is_optimal_in_the_verifiers_own_lp(name, got):
    ref, a = toys.solve(SPECS[name]), got(name)
    assert a.sv.z_total == pytest.approx(ref.z, rel=Z_REL)
    c = ref.certificate(named(a.sv, False), named(a.sv, True))
    assert c["primal"] <= KKT and c["dual"] <= KKT, c
    assert c["z_primal"] == pytest.approx(ref.z, rel=Z_REL) and c["z_dual"] == pytest.approx(ref.z, rel=Z_REL), c


@pytest.mark.parametrize("name", SEPARABLE)
def test_prices_equal_where_unique(name, got):
    a, mono = got(name), got(name, "off")
    for table in ("price_setter",) + (("reserve_price_setter",) if name in WITH_RES else ()):
        x, y = a.tables[table], mono.tables[table]
        keys = [c for c in ("zone", "product", "reserve_area", "year", "period_id", "t") if c in x]
        pd.testing.assert_frame_equal(x[keys], y[keys])
        both = (unique_hours(x) & unique_hours(y)).to_numpy()
        assert both.mean() > 0.3, f"vacuous: {both.sum()} of {len(both)} prices are unique"
        np.testing.assert_allclose(x.price.to_numpy()[both], y.price.to_numpy()[both], rtol=1e-9, atol=1e-6, err_msg=table)
        # a price outside uniqueness must still lie in the interval that the monolithic run reports
        lo, hi = (y[c].astype(float).to_numpy()[~both] for c in ("price_lo", "price_hi"))
        p = x.price.to_numpy()[~both]
        ok = np.isnan(lo) | ((p >= lo - TOL_PI) & (p <= hi + TOL_PI))
        assert ok.all(), table


@pytest.mark.parametrize("name", SEPARABLE)
def test_health_passes_and_nothing_is_unexplained(name, got):
    for g in (got(name), got(name, "off")):
        h = g.health.checks
        assert len(h) > 20 and h.loc[h.status == "fail", "check_id"].tolist() == []
        assert not (g.tables["price_setter"].primary_class == "UNEXPLAINED").any()
        if name in WITH_RES:
            assert not (g.tables["reserve_price_setter"]["class"] == "UNEXPLAINED").any()
    assert set(got(name).health.checks.check_id) == set(got(name, "off").health.checks.check_id)


INPUT_TABLES = ("capacity", "annualization", "periods", "block_map", "capacity_by_year", "existing_by_year")


@pytest.mark.parametrize("name", SEPARABLE)
def test_outputs_unique_at_the_optimum_are_identical(name, got):
    """Compared: the set of tables, their shapes (except lists of binding or positive members, which are vertex dependent), the
    tables fixed by the inputs, balance residuals, and the objective total."""
    a, mono = got(name).tables, got(name, "off").tables
    assert set(a) == set(mono)
    for t in ("dispatch", "zone_hourly", "duals_raw", "reduced_costs", "storage", "price_setter", "health"):
        if t in a:
            assert a[t].shape == mono[t].shape, t
    for t in INPUT_TABLES:
        if t in a:
            drop = [c for c in a[t].columns if "reduced_cost" in c]                 # a dual, judged by the certificate
            pd.testing.assert_frame_equal(a[t].drop(columns=drop), mono[t].drop(columns=drop), check_exact=False, rtol=1e-9)
    if "zone_hourly" in a:
        assert a["zone_hourly"].bal_residual_mw.abs().max() < 1e-6
    val = "pv_usd" if "pv_usd" in a["objective"] else "value_usd_yr"
    total = lambda o: o.loc[o.component == "total", val].sum()
    assert total(a["objective"]) == pytest.approx(total(mono["objective"]), rel=Z_REL)


@pytest.mark.parametrize("name", ["s1", "s1_eps0", "off"])
def test_annual_aggregates_with_a_proven_unique_value_are_equal(name, got):
    """The optimal face is probed with RefLP (min and max of each annual aggregate): an aggregate with a zero-width range is
    unique at the optimum and must be equal; any other must lie inside the range."""
    ref, x, y = toys.RefLP(SPECS[name]), named(got(name).sv, False), named(got(name, "off").sv, False)
    n_unique = 0
    for label, i in [("g", "a"), ("g", "b"), ("g", "c"), ("use", "A")]:
        keys = [k for k in ref.cols if k[0] == label and k[1] == i]
        lo, hi = ref.face_range([(ref.cols[k], ref.w[k[2]]) for k in keys])
        va, vb = (sum(ref.w[k[2]] * v[k] for k in keys) for v in (x, y))
        slack = 1e-6 * max(1.0, abs(hi))
        assert lo - slack <= va <= hi + slack, (label, i, lo, va, hi)
        if hi - lo <= slack:
            n_unique += 1
            assert va == pytest.approx(vb, rel=1e-7, abs=1e-4)
    assert n_unique >= 2, "vacuous: no aggregate is unique"


# ---------------------------------------------------------------- known answers
def merit(load: float) -> tuple[float, float]:
    """(cost per hour, price) of a load on a (80 MW, 20), b (60, 50), c (70, 90), then VOLL."""
    left, cost, price = load, 0.0, None
    for mc, k in ((20, 80), (50, 60), (90, 70), (VOLL, np.inf)):
        q = min(left, k)
        cost, left = cost + q * mc, left - q
        if q > 0:
            price = mc
    return cost, price


def test_merit_order_closed_form(got):
    """No storage, no reserves: cost and price of every hour by hand. A dual off by a block weight (30, 50, 1.33, ...) or a block
    in the wrong place cannot pass. The scarce block has 1.33 of 121.67 weights and the VOLL price."""
    a = got("thermal")
    z = sum(w * sum(merit(d)[0] for d in loads) for _, w, loads in PERIODS)
    assert a.sv.z_total == pytest.approx(z, rel=Z_REL)
    zh = a.tables["zone_hourly"].set_index(["period", "t"])
    for p, _, loads in PERIODS:
        np.testing.assert_allclose(zh.loc[p].lmp_usd_mwh, [merit(d)[1] for d in loads], atol=1e-6, err_msg=p)
        np.testing.assert_allclose(zh.loc[p].unserved_mw, [max(0.0, d - 210) for d in loads], atol=1e-6)
    assert zh.lmp_usd_mwh.max() == pytest.approx(VOLL)


@pytest.mark.parametrize("name", ["s1", "s1_eps0", "off"])
def test_scarce_block_is_stitched_in_its_place(name, got):
    for g in (got(name), got(name, "off")):
        zh = g.tables["zone_hourly"]
        assert set(zh.loc[zh.unserved_mw > 1e-6, "period"]) == {"p3"}
        hot = zh[(zh.period == "p3") & (zh.unserved_mw > 1e-6)]
        np.testing.assert_allclose(hot.lmp_usd_mwh, VOLL, rtol=1e-9)
        assert (zh.loc[zh.period.isin(["p1", "p2", "p5"]), "lmp_usd_mwh"] < 1000).all()


def test_the_battery_provides_reserves_so_the_reserve_cases_are_not_vacuous(got):
    for name in ("s1", "s1_eps0"):
        aw = got(name).tables["reserve_awards"]
        assert aw.loc[aw.resource_id == "s", "award_mw"].sum() > 1, name
        assert got(name).tables["storage"].discharge_mw.sum() > 1, name
        rp = got(name).tables["reserve_prices"]
        assert (rp.price_usd_mwh > 1).any() and (rp.shortfall_mw > 1e-6).any(), name


@pytest.mark.parametrize("name", [n for n in SEPARABLE if any(r["type"] == "ST" for r in SEPARABLE[n]["resources"])])
def test_cyclic_batteries_close_inside_each_block(name, got):
    t = got(name).tables
    assert len(t["storage_closure"]) >= len(PERIODS) and t["storage_closure"].closure_residual_mwh.abs().max() < 1e-6


# ---------------------------------------------------------------- random fleets
@pytest.mark.parametrize("seed", range(12))
def test_random_fixed_fleets(seed, tmp_path):
    rng = np.random.default_rng(980 + seed)
    n = int(rng.integers(2, 7))
    w = rng.dirichlet(np.ones(n)) * (365 / 3 - n) + 1
    w[-1] = 365 / 3 - w[:-1].sum()
    periods = [(f"q{i}", float(w[i]), [float(v) for v in np.repeat(rng.integers(20, 260, 12), 6)]) for i in range(n)]
    mc = rng.permutation(np.arange(15, 95, 5))
    th = [toys.th(f"g{i}", int(mc[i]), int(rng.integers(25, 90))) for i in range(int(rng.integers(2, 6)))]
    st = [toys.sto(f"s{i}", int(rng.integers(5, 25)) + i, int(rng.integers(30, 90))) for i in range(int(rng.integers(0, 3)))]
    pick = [{"reserves.enabled": "on"}, EPS0, {}][seed % 3]
    s = toy(periods=periods, resources=th + st, switches=pick,
            elig={(r["resource_id"], "spin"): float(rng.choice([0.01, 0.03, 1])) for r in th[1:] + st})
    c = load_case(toys.write(s, tmp_path / "case"))
    solver = bl.BlockSolver(c.solver_config, jobs=1)
    sv = solve_case(c, solver=solver)
    ref = toys.solve(s)
    assert solver.record["mode"] == "blocks" and sv.z_total == pytest.approx(ref.z, rel=Z_REL)
    assert judge(sv.lp, sv.sol, (mono := objective(sv.lp, solve_case(c).sol))) == [], mono
    cert = ref.certificate(named(sv, False), named(sv, True))
    assert max(cert["primal"], cert["dual"]) <= KKT and cert["z_dual"] == pytest.approx(ref.z, rel=Z_REL)
    assert health_report(sv).checks.status.ne("fail").all()


# ================================================================ the partition itself
def check_partition(lp, part):
    """Blocks are disjoint, cover every free column and every row with one, and no matrix entry crosses two blocks."""
    assert part.separable and part.reason is None
    row_b, col_b = np.full(lp.n_rows, -1), np.full(lp.n_cols, -1)
    for n, b in enumerate(part.blocks):
        assert (row_b[b.rows] == -1).all() and (col_b[b.cols] == -1).all(), "overlap"
        row_b[b.rows], col_b[b.cols] = n, n
    fixed = np.asarray(part.fixed_cols, dtype=int)
    assert (lp.col_lo[fixed] == lp.col_hi[fixed]).all()
    assert set(np.flatnonzero(col_b == -1)) == set(fixed), "a free column is in no block"
    assert set(np.flatnonzero(row_b == -1)) == set(np.asarray(part.loose_rows, dtype=int))
    a = lp.a.tocoo()
    live = (a.data != 0) & (col_b[a.col] >= 0)
    assert (row_b[a.row[live]] == col_b[a.col[live]]).all(), "an entry crosses blocks"
    return row_b, col_b


@pytest.mark.parametrize("name", SEPARABLE)
def test_partition_covers_the_lp_and_no_entry_crosses(name, case):
    lp = build_lp(case(name))
    row_b, _ = check_partition(lp, bl.partition(lp))
    per, _ = period_of(lp.rows, lp.n_rows)
    for b in set(row_b) - {-1}:
        assert len(set(per[row_b == b])) == 1, "one block holds rows of several periods"


# ================================================================ 2. fallback
@pytest.mark.parametrize("name", COUPLED)
def test_coupled_runs_are_solved_monolithically_with_a_reason(name, got):
    a, plain = got(name, jobs=2), got(name, None)
    assert a.record["mode"] == "monolithic"
    assert isinstance(a.record["reason"], str) and a.record["reason"].strip()
    for v in ("x", "row_dual", "col_dual", "row_activity"):
        np.testing.assert_array_equal(getattr(a.sv.sol, v), getattr(plain.sv.sol, v), err_msg=v)
    assert a.sv.z_total == plain.sv.z_total
    for t in plain.tables:
        pd.testing.assert_frame_equal(a.tables[t], plain.tables[t], check_exact=True)
    assert a.health.checks.status.ne("fail").all()
    part = bl.partition(a.sv.lp)
    assert not part.separable and part.reason


@pytest.mark.parametrize("name, words", [("inter_period_all", ("st_link", "soc_b", "link")), ("ldes", ("st_link", "soc_b", "link")),
                                         ("candidate", ("x", "build", "capacity"))])
def test_the_reason_names_what_couples_the_blocks(name, words, got):
    assert any(w in got(name, jobs=2).record["reason"].lower() for w in words), got(name, jobs=2).record["reason"]


@pytest.mark.parametrize("name", COUPLED)
def test_the_coupled_toys_really_are_coupled(name, got):
    """Vacuity: dropping the coupling (cyclic storage, no build) changes Z, so a block-wise solve there would be wrong."""
    s = SPECS[name]
    cut = s | {"resources": [r for r in s["resources"] if r["status"] == "existing"]}
    assert toys.solve(cut).z > got(name, None).sv.z_total * (1 + 1e-5)


def test_mode_off_is_the_plain_product(got):
    a, plain = got("s1", "off"), got("s1", None)
    np.testing.assert_array_equal(a.sv.sol.x, plain.sv.sol.x)
    np.testing.assert_array_equal(a.sv.sol.row_dual, plain.sv.sol.row_dual)


def fix(lp, labels, value=0.0):
    """The LP with the build columns `labels` fixed at `value` MW or MWh (a fixed fleet written as a pinned candidate)."""
    lo, hi = lp.col_lo.copy(), lp.col_hi.copy()
    for lab in labels:
        b = lp.cols[lab]
        ix = b.at(b.flats())
        free = ix[lp.col_hi[ix] > lp.col_lo[ix]]
        assert len(free), f"{lab}: no free build column"
        lo[free] = hi[free] = value * lp.col_scale[free]
    return dataclasses.replace(lp, col_lo=lo, col_hi=hi)


def both(lp, jobs=1):
    mono = bl.BlockSolver(None, mode="off").solve(lp)
    s = bl.BlockSolver(None, mode="auto", jobs=jobs)
    return mono, s.solve(lp), s.record


@pytest.mark.parametrize("mw", [0.0, 12.5, 30.0])
def test_a_pinned_build_does_not_couple_blocks(mw, case):
    """Fleet fixed by col_lo == col_hi: a constant in every block. Its cost, its capacity on every right-hand side and its reduced
    cost (the capacity rent of all blocks together) must be right in the stitched solution."""
    lp = fix(build_lp(case("candidate")), ["x"], mw)
    mono, sol, rec = both(lp)
    assert rec["mode"] == "blocks", rec
    check_partition(lp, bl.partition(lp))
    assert judge(lp, sol, objective(lp, mono)) == []


@pytest.fixture
def empty_ldes(tmp_path):
    """A long_duration candidate pinned at 0 MW and 0 MWh (nothing was built). A single-year case cannot hold this state as an
    existing unit (the loader refuses 0 MW, and the runner's staging drops unbuilt candidates); a multi-year case can, with
    k0_mw = e0_mwh = 0 in every year of existing_by_year."""
    s = toy(resources=THERMAL + [BATTERY, LDES_CAND], switches={})
    lp = fix(build_lp(load_case(toys.write(s, tmp_path / "case"))), ["xP", "xE"], 0.0)
    return lp, *both(lp)


def test_linked_storage_without_capacity_gives_the_monolithic_answer(empty_ldes):
    lp, mono, sol, _ = empty_ldes
    assert judge(lp, sol, objective(lp, mono)) == []


def test_linked_storage_without_capacity_falls_back_and_names_the_link_rows(empty_ldes):
    """SPEC-GAP 1, ruled in DECISIONS 162: the st_link* rows are in the LP and couple the blocks through free columns, whatever the
    capacity. Monolithic, the reason names those rows, and the result is the monolithic one bit for bit."""
    lp, mono, sol, rec = empty_ldes
    part = bl.partition(lp)
    assert not part.separable and "st_link" in part.reason
    assert rec["mode"] == "monolithic" and "st_link" in rec["reason"], rec
    for v in ("x", "row_dual", "col_dual", "row_activity"):
        np.testing.assert_array_equal(getattr(sol, v), getattr(mono, v), err_msg=v)
    assert judge(lp, sol, objective(lp, mono)) == []


def test_linked_storage_pinned_at_a_positive_capacity_is_monolithic(tmp_path):
    s = toy(resources=THERMAL + [BATTERY, LDES_CAND], switches={})
    lp = build_lp(load_case(toys.write(s, tmp_path / "case")))
    lp = fix(fix(lp, ["xP"], 5.0), ["xE"], 60.0)
    mono, sol, rec = both(lp)
    assert rec["mode"] == "monolithic" and rec["reason"]
    assert judge(lp, sol, objective(lp, mono)) == []


def add_row(lp, cols, coef, lo, hi):
    row = sp.csr_matrix((coef, (np.zeros(len(cols), int), cols)), shape=(1, lp.n_cols))
    return dataclasses.replace(lp, a=sp.vstack([lp.a, row]).tocsr(), row_lo=np.append(lp.row_lo, lo), row_hi=np.append(lp.row_hi, hi),
                               rows=lp.rows | {"annual_limit": Block("annual_limit", ("resource",), (("a",),), lp.n_rows)})


def annual_energy(lp, rid="a"):
    """Columns of g[rid] with the block weights: the coefficients of an annual energy (or emission) limit."""
    b = lp.cols["g"]
    f = b.frame()
    pos = b.at(b.flats())
    keep = (f.resource == rid).to_numpy()
    return pos[keep], f.period[keep].map({p: w for p, w, _ in PERIODS}).to_numpy(float)


@pytest.mark.parametrize("share, binds", [(0.6, True), (1.5, False)])
def test_an_annual_limit_row_forces_the_monolithic_solve(share, binds, case):
    """The model has no annual budget row on dispatch today, so one is added to the LP. The runner cannot know before the solve
    whether it binds, so it falls back in both states."""
    lp = build_lp(case("off"))
    free = bl.BlockSolver(None, mode="off").solve(lp)
    cols, coef = annual_energy(lp)
    lim = add_row(lp, cols, coef, -np.inf, share * float(coef @ free.x[cols]))
    mono, sol, rec = both(lim, jobs=2)
    assert rec["mode"] == "monolithic" and rec["reason"]
    np.testing.assert_array_equal(sol.x, mono.x)
    assert judge(lim, sol, objective(lim, mono)) == []
    assert (objective(lim, mono) > objective(lp, free) * (1 + 1e-6)) == binds


def test_a_row_between_two_neighbouring_blocks_forces_the_monolithic_solve(case):
    """The weakest coupling there is: one hour of p1 tied to one hour of p5 (state of charge carried over a boundary)."""
    lp = build_lp(case("off"))
    f, b = lp.cols["g"].frame(), lp.cols["g"]
    pos = b.at(b.flats())
    pick = [pos[((f.resource == "a") & (f.period == p) & (f.t == 1)).to_numpy()][0] for p in ("p1", "p5")]
    lim = add_row(lp, np.array(pick), np.array([1.0, -1.0]), 0.0, 0.0)
    mono, sol, rec = both(lim)
    assert rec["mode"] == "monolithic" and rec["reason"] and judge(lim, sol, objective(lim, mono)) == []


def test_annual_row_on_fixed_columns_only(case):
    """SPEC-GAP 2, ruled in DECISIONS 162: a PRM row of a fixed fleet holds only pinned build columns, so it forces no fallback. The
    answer must be the monolithic one; the violated row is judged in the infeasibility tests below."""
    lp = fix(build_lp(case("candidate")), ["x"], 12.5)
    b = lp.cols["x"]
    k = np.array([p for p, r in zip(b.at(b.flats()), b.frame().resource) if r == "k"])
    slack = add_row(lp, k, np.ones(1), 0.5 * lp.col_lo[k][0], np.inf)
    mono, sol, rec = both(slack)
    assert rec["mode"] == "blocks", rec["reason"]
    assert judge(slack, sol, objective(slack, mono)) == []


# ---------------------------------------------------------------- infeasible input must not become an "optimal" stitched run
def test_a_violated_row_of_fixed_columns_is_not_reported_optimal(case):
    lp = fix(build_lp(case("candidate")), ["x"], 12.5)
    b = lp.cols["x"]
    k = np.array([p for p, r in zip(b.at(b.flats()), b.frame().resource) if r == "k"])
    short = add_row(lp, k, np.ones(1), 2.0 * lp.col_lo[k][0], np.inf)              # the PRM of a fleet that is too small
    assert not bl.BlockSolver(None, mode="off").solve(short).optimal
    assert not_optimal(short)


@pytest.mark.parametrize("jobs", [1, 2])
def test_one_infeasible_block_makes_the_run_infeasible(jobs, case):
    lp = build_lp(case("off"))
    f, b = lp.cols["use"].frame(), lp.cols["use"]
    hi = lp.col_hi.copy()
    hi[b.at(b.flats())[(f.period == "p3").to_numpy()]] = 0.0                       # no unserved energy in the scarce block
    bad = dataclasses.replace(lp, col_hi=hi)
    assert bl.BlockSolver(None, mode="off").solve(bad).status is SolveStatus.INFEASIBLE
    assert not_optimal(bad, jobs)


def not_optimal(lp, jobs=1) -> bool:
    """True when the runner's solve ends without an optimal solution: a non-optimal status or a SolverError."""
    try:
        return not bl.BlockSolver(None, mode="auto", jobs=jobs).solve(lp).optimal
    except SolverError:
        return True


# ================================================================ 3. worker count and order
@pytest.mark.parametrize("name", ["s1", "s1_eps0", "two_areas"])
@pytest.mark.parametrize("jobs", [2, 3])
def test_worker_count_does_not_change_a_single_bit(name, jobs, got):
    one, many = got(name, jobs=1), got(name, jobs=jobs)
    assert many.record["mode"] == "blocks" and one.record["workers"] == 1 and many.record["workers"] == jobs
    for v in ("x", "row_dual", "col_dual", "row_activity", "objective"):
        np.testing.assert_array_equal(getattr(one.sv.sol, v), getattr(many.sv.sol, v), err_msg=v)
    assert one.sv.z_total == many.sv.z_total
    for t in one.tables:
        pd.testing.assert_frame_equal(one.tables[t], many.tables[t], check_exact=True)


def test_order_of_the_blocks_does_not_matter(case):
    c = case("s1_eps0")
    lp = build_lp(c)
    part = bl.partition(lp)
    back = dataclasses.replace(part, blocks=tuple(reversed(part.blocks)))
    a, b = (bl.solve_blocks(lp, q, c.solver_config, jobs=1) for q in (part, back))
    np.testing.assert_array_equal(a.x, b.x)
    np.testing.assert_array_equal(a.row_dual, b.row_dual)
    assert a.objective == pytest.approx(b.objective, rel=1e-14)


# ================================================================ 5. guards: a wrongly stitched solution must be rejected
def restitch(lp, sol, source: dict):
    """The solution with every period p filled from the values of source[p], names matched label by label."""
    out = {}
    for blocks_, n, vecs in ((lp.cols, lp.n_cols, ("x", "col_dual")), (lp.rows, lp.n_rows, ("row_dual", "row_activity"))):
        per, name = period_of(blocks_, n)
        at = {(p, k): i for i, (p, k) in enumerate(zip(per, name))}
        take = np.array([i if p is None else at[((p[0], source.get(p[1], p[1])), k)] for i, (p, k) in enumerate(zip(per, name))])
        out |= {v: getattr(sol, v)[take] for v in vecs}
    x = out["x"]
    return dataclasses.replace(sol, objective=float(lp.c @ x), **out)


MIX = {"swap": {"p1": "p2", "p2": "p1"}, "rotate": {"p1": "p2", "p2": "p3", "p3": "p4", "p4": "p5", "p5": "p1"},
       "replace": {"p4": "p1"}, "replace_scarce": {"p3": "p1"}}


@pytest.mark.parametrize("mix", MIX)
@pytest.mark.parametrize("name", ["s1", "thermal"])
def test_guard_wrong_order_or_replaced_block_is_rejected(name, mix, got):
    g = got(name)
    lp, sol, z = g.sv.lp, g.sv.sol, objective(got(name, "off").sv.lp, got(name, "off").sv.sol)
    same = restitch(lp, sol, {})
    np.testing.assert_array_equal(same.x, sol.x)
    assert judge(lp, same, z) == [], "the guard's own restitching must be neutral"
    bad = restitch(lp, sol, MIX[mix])
    found = judge(lp, bad, z)
    assert any(f.startswith("primal") for f in found), found
    c = bl.certificate(lp, bad)                                  # the runner's own certificate, printed on Actions, must see it too
    assert max(c["primal_infeasibility"], c["dual_infeasibility"], abs(c["objective_gap"])) > 1e-6, c


@pytest.mark.parametrize("wrong", ["swap", "weight"])
def test_guard_duals_of_the_wrong_block_weight_are_rejected(wrong, tmp_path):
    """Two blocks with the same load and weights 30 and 91.67: swapping them leaves the primal optimal, so only the dual side can
    notice. `weight` divides the duals of one block by its weight (prices off by a block weight)."""
    s = toy(periods=[("p1", 30.0, LOADS[0]), ("p2", 365 / 3 - 30, LOADS[0])], switches=EPS0)
    c = load_case(toys.write(s, tmp_path / "case"))
    solver = bl.BlockSolver(c.solver_config, jobs=1)
    sv = solve_case(c, solver=solver)
    z = objective(sv.lp, sv.sol)
    assert solver.record["mode"] == "blocks" and judge(sv.lp, sv.sol, z) == []
    if wrong == "swap":
        bad = restitch(sv.lp, sv.sol, {"p1": "p2", "p2": "p1"})
    else:
        y = sv.sol.row_dual.copy()
        per, _ = period_of(sv.lp.rows, sv.lp.n_rows)
        y[[p == (None, "p1") for p in per]] /= 30.0
        bad = dataclasses.replace(sv.sol, row_dual=y, col_dual=sv.lp.c - sv.lp.a.T @ y)
    found = judge(sv.lp, bad, z)
    assert found and not any(f.startswith("primal") for f in found), found
    cert = bl.certificate(sv.lp, bad)
    assert max(cert["dual_infeasibility"], abs(cert["objective_gap"])) > 1e-6, cert


def test_the_runners_certificate_agrees_with_the_judge(got):
    for name in SEPARABLE:
        g = got(name)
        c = bl.certificate(g.sv.lp, g.sv.sol)
        assert max(c["primal_infeasibility"], c["dual_infeasibility"], abs(c["objective_gap"])) <= KKT, (name, c)


# ================================================================ RTS size
@pytest.mark.ci
@pytest.mark.parametrize("pset", ["S1", "S1_eps0", "off"])
def test_rts_gmlc_res_on_a_few_periods(pset, tmp_path):
    """rts_gmlc_res (three zones with links, pools, fuel series), 4 representative periods with unequal weights."""
    import gate5b_run
    import res_run
    sw = {"ts.mode": "clustered", "ts.n_periods": 4}
    if pset == "off":
        sw |= {"reserves.enabled": "off"}
    else:
        sw |= res_run.switches_for("S1", "O2", "case") | ({"reserves.tiebreak_eps": 0} if pset == "S1_eps0" else {})
    cd = gate5b_run.stage_case("rts_gmlc_res", "case", sw, {}, tmp_path, None)
    if pset == "off":
        res_run.switch_reserves_off(cd)
    c = load_case(cd)
    assert len(set(np.round(c.w, 9))) > 1, "vacuous: equal weights"
    solver = bl.BlockSolver(c.solver_config, jobs=2)
    sv, mono = solve_case(c, solver=solver), solve_case(c)
    assert solver.record["mode"] == "blocks", solver.record["reason"]
    check_partition(sv.lp, bl.partition(sv.lp))
    assert judge(sv.lp, sv.sol, objective(mono.lp, mono.sol)) == []
    ha, hb = health_report(sv), health_report(mono)
    for h in (ha, hb):
        assert h.checks.loc[h.checks.status == "fail", "check_id"].tolist() == []
        assert not (h.audit.price_setter.table.primary_class == "UNEXPLAINED").any()
    a, b = ha.audit.price_setter.table, hb.audit.price_setter.table
    u = (unique_hours(a) & unique_hours(b)).to_numpy()
    assert u.mean() > 0.3
    np.testing.assert_allclose(a.price.to_numpy()[u], b.price.to_numpy()[u], atol=TOL_PI)


# ================================================================ the staged fixed fleet of the acceptance case
@pytest.mark.ci
@pytest.mark.parametrize("ldes_mw, separable", [(0.0, True), (50.0, False)])
def test_lcstor_1z_fixed_fleet_is_separable_only_without_built_long_duration_storage(ldes_mw, separable, tmp_path):
    """rts_gmlc_x_lcstor_1z, the case named in PLAN G9-8c, staged as an FY run on a made-up fleet (batteries built; the 100 h
    storage at 0 or 50 MW). Full chronology, 122 blocks: built and partitioned here, solved only on Actions."""
    import res_run
    res = pd.read_csv(REPO / "cases" / "rts_gmlc_x_lcstor_1z" / "resources.csv")
    new = pd.Series(0.0, res.index)
    st = (res.type == "ST") & (res.status == "candidate")
    ld = st & res.long_duration.astype(str).str.lower().eq("true")
    assert ld.any() and (st & ~ld).any()
    new[st & ~ld], new[ld] = 100.0, ldes_mw
    new[(res.status == "candidate") & ~st] = 200.0
    (tmp_path / "x" / "run").mkdir(parents=True)
    pd.DataFrame(dict(resource_id=res.resource_id, existing_mw=res.k0_mw.fillna(0.0), new_mw=new, existing_mwh=res.e0_mwh.fillna(0.0),
                      new_mwh=np.where(ld, 100 * new, np.where(st, 4 * new, 0.0)))).to_csv(tmp_path / "x" / "run" / "capacity.csv", index=False)
    args = res_run.parser().parse_args(["run", "rts_gmlc_x_lcstor_1z", "off", "na", "--mode", "x0", "--fixed-fleet", str(tmp_path / "x"),
                                        "--out", str(tmp_path / "o")])
    c = load_case(res_run.stage(args, tmp_path / "staged"))
    assert len(c.periods) >= 121
    part = bl.partition(lp := build_lp(c))
    assert part.separable is separable, part.reason
    if separable:
        assert len(part.blocks) >= len(c.periods)
        check_partition(lp, part)
    else:
        assert "st_link" in part.reason or "soc_b" in part.reason


# ================================================================ command line, full year (T6: 365 days, remainder block)
@pytest.fixture(scope="module")
def cli(tmp_path_factory):
    cache = {}

    def get(case_id, *flags):
        if (case_id, flags) not in cache:
            out = tmp_path_factory.mktemp("cli") / "run_out"
            r = subprocess.run([sys.executable, str(REPO / "scripts" / "g9" / "res_run.py"), "run", case_id, "case", "na", "--out", str(out),
                                *flags], capture_output=True, text=True, cwd=REPO, timeout=300)
            assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
            cache[(case_id, flags)] = (out, json.loads((out / "summary.json").read_text()), r.stdout)
        return cache[(case_id, flags)]
    return get


AUTO1, AUTO2, OFF = ("--blocks", "auto", "--jobs", "1"), ("--blocks", "auto", "--jobs", "2"), ("--blocks", "off")


def kept(out: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(out / "run" / f"{name}.csv.gz")


@pytest.mark.ci
def test_cli_full_year_blocks_equal_monolithic(cli):
    (a, sa, log), (b, sb, _) = cli("T6_365day", *AUTO2), cli("T6_365day", *OFF)
    assert sa["blocks"]["mode"] == "blocks" and sa["blocks"]["blocks"] >= 121 and sa["blocks"]["workers"] == 2
    assert sb["blocks"]["mode"] == "monolithic"
    assert sa["z_total_usd_yr"] == pytest.approx(sb["z_total_usd_yr"], rel=Z_REL)
    for s in (sa, sb):
        assert s["health_counts"].get("fail", 0) == 0 and s["unexplained_energy_hours"] == 0
    x, y = kept(a, "price_setter"), kept(b, "price_setter")
    u = (unique_hours(x) & unique_hours(y)).to_numpy()
    assert u.mean() > 0.9
    np.testing.assert_allclose(x.price.to_numpy()[u], y.price.to_numpy()[u], atol=1e-6)
    assert sa["blocks"]["wall_s"] > 0 and "solve_s" in log and "blocks" in log, "timing recorded"
    assert {p.name for p in (a / "run").iterdir()} == {p.name for p in (b / "run").iterdir()}


@pytest.mark.ci
def test_cli_worker_count_gives_identical_tables(cli):
    (a, sa, _), (b, sb, _) = cli("T6_365day", *AUTO1), cli("T6_365day", *AUTO2)
    assert sa["blocks"]["workers"] == 1 and sb["blocks"]["workers"] == 2
    assert sa["z_total_usd_yr"] == sb["z_total_usd_yr"]
    names = sorted(p.name for p in (a / "run").glob("*.csv.gz"))
    assert len(names) > 10
    for n in names:
        assert gzip.decompress((a / "run" / n).read_bytes()) == gzip.decompress((b / "run" / n).read_bytes()), n


@pytest.mark.ci
def test_cli_linked_storage_falls_back_and_says_why(cli):
    (a, sa, log), (b, sb, _) = cli("T6_365day_ld", *AUTO2), cli("T6_365day_ld", *OFF)
    assert sa["blocks"]["mode"] == "monolithic" and sa["blocks"]["reason"]
    assert sa["blocks"]["reason"] in log, "the job log is what a session reads"
    assert sa["z_total_usd_yr"] == sb["z_total_usd_yr"]
    pd.testing.assert_frame_equal(kept(a, "dispatch"), kept(b, "dispatch"), check_exact=True)


@pytest.mark.ci
def test_compare_tool_prints_both_z_and_fails_on_a_difference(cli):
    """The Actions evidence of the acceptance case is this tool's log: it must show Z of both runs and exit 1 when they differ."""
    mono, blocks_, other = cli("T6_365day", *OFF), cli("T6_365day", *AUTO2), cli("T6_365day_ld", *OFF)

    def compare(a, b):
        return subprocess.run([sys.executable, str(REPO / "scripts" / "g9" / "block_compare.py"), str(a[0]), str(b[0])],
                              capture_output=True, text=True, cwd=REPO, timeout=300)
    good, bad = compare(mono, blocks_), compare(mono, other)
    assert good.returncode == 0, good.stdout + good.stderr
    digits = good.stdout.replace(",", "")
    for run in (mono, blocks_):
        assert digits.count(f"{run[1]['z_total_usd_yr']:.2f}"[:-1]) >= 2, good.stdout
    assert bad.returncode == 1, bad.stdout + bad.stderr
