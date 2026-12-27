"""G9-8d verifier: warm start from a stored basis (DECISIONS 158 (2), 163; formulation 7.3.16 D.2 items 1-11).

Written from the spec text only; `src/capex/warm.py` was not read. Sections follow item 9: W1 self-start, W2 reserves on from off,
W3 +-1 MW, W4 hostile bases, W5 fit rules and mutation M47, W6 record and no-warm runs, W7 by blocks, W8 round trip, then the
other adapter, item 7 on mid-size cases, and the runner's command line.

Judges that are not the code under test: the closed forms of section 10 (`check_values`), the verifier's reference LPs
(`reference_lp`, scipy; `RefLP`, plain highspy), the KKT judge of G9-8c, and `expected_fit` below, which matches labels with a
plain dictionary and reads the source statuses from HiGHS directly, not from the StoredBasis.

The seven questions of the first version are settled by item 11 (a)-(h); the tests follow those readings. T9k has no reserves, so its
W2 test is a self-start (h). Not asserted: that `solve_time_s` includes reading, fitting and a discarded attempt (11 d).
"""
from __future__ import annotations

import dataclasses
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
import g9_toys as g9
import test_g9_4_reserves as t94
import test_g9_8c_blocks as t98c                       # also puts scripts/ and scripts/g9/ on sys.path

import blocks as bl
import capex.run as capex_run
from capex.config import Scaling
from capex.data import load_case
from capex.model import LP, Block, InterleavedBlock, RaggedBlock, build_lp
from capex.run import output_tables, run_case, solve_case
from capex.solver import HighsSolver, SolveStatus, make_solver

import capex.warm as warm

REPO, CASES = toys.REPO, toys.REPO / "cases"
Z_REL, ABS = 1e-9, 1e-6
LOWER, BASIC, UPPER, ZERO, NONBASIC = range(5)
KEYS = {"source_case_id", "cols", "cols_matched", "rows", "rows_matched", "used", "fallback", "simplex_iterations"}
rel = lambda v, r=Z_REL: pytest.approx(v, rel=r)


# ================================================================ cases
def _off(s: dict) -> dict:
    return s | {"switches": {k: v for k, v in s["switches"].items() if not k.startswith("reserves.")} | {"reserves.enabled": "off"}}


def _with_base(k0) -> dict:
    """T9e with an existing 30 $/MWh unit: a build column next to a capacity that can move by 1 MW."""
    s = g9.spec("T9e")
    s["resources"] = [g9._th("Base", 30, k0)] + s["resources"]
    s["elig"][("Base", "spin")] = 1
    s["switches"]["audit.build_range"] = True
    return s


def _t9a(k0) -> dict:
    s = g9.spec("T9a")
    s["resources"][0]["k0"] = k0
    return s


def _t9k(k0) -> dict:
    s = toys.spec("T9k")
    s["resources"][0]["k0_mw"] = k0
    return s


G9 = {**{f"{n}_off": (g9.spec(n), "off") for n in ("T9a", "T9b", "T9d")}, "T9l_off": _off(toys.spec("T9l")),
      "T9k_off": _off(toys.spec("T9k")), **{f"base{k}": (_with_base(k), "on") for k in (49, 50, 51)},
      **{f"T9a{k}": (_t9a(k), "on") for k in (99, 101)}, **{f"T9k{k}": _t9k(k) for k in (99, 101)}}


@pytest.fixture(scope="module")
def case_dir(tmp_path_factory):
    """Directory of a committed case or of a staged toy above."""
    cache = {}

    def get(name: str) -> Path:
        if name not in G9:
            return CASES / name
        if name not in cache:
            cd, s = tmp_path_factory.mktemp(name) / "case", G9[name]
            cache[name] = (g9.write(s[0], cd, case_id=name, switch=s[1]) if isinstance(s, tuple)
                           else toys.write(s, cd, case_id=name))
        return cache[name]
    return get


class Run:
    """One written run: solution, health, fingerprint, tables, run.json, files."""

    def __init__(self, cd: Path, out: Path, stored=None):
        self.sv, self.health, self.fp = run_case(cd, out) if stored is None else run_case(cd, out, warm=stored)
        self.out, self.json = out, json.loads((out / "run.json").read_text())
        self.tables = output_tables(self.sv, self.health)
        self.record = self.sv.sol.warm

    @property
    def status(self) -> dict:
        c = self.health.checks
        return dict(zip(c.check_id, c.status))


@pytest.fixture(scope="module")
def cold(case_dir, tmp_path_factory):
    cache = {}

    def get(name: str) -> Run:
        if name not in cache:
            cache[name] = Run(case_dir(name), tmp_path_factory.mktemp(f"cold_{name}") / "out")
        return cache[name]
    return get


@pytest.fixture(scope="module")
def start(case_dir, tmp_path_factory):
    def get(name: str, stored) -> Run:
        return Run(case_dir(name), tmp_path_factory.mktemp(f"warm_{name}") / "out", stored)
    return get


def basis_of(run: Run, case_id: str = "src"):
    return warm.store(run.sv.lp, run.sv.sol, case_id)


# ================================================================ judges
def assert_identical_results(a: Run, b: Run):
    """Item 7: `b` (warm) gives the results of `a` (cold)."""
    assert b.sv.sol.optimal and b.sv.sol.basis_valid and b.sv.sol.basis is not None
    assert b.sv.z_total == rel(a.sv.z_total)
    assert b.json.get("z_net_usd_yr", 0) == rel(a.json.get("z_net_usd_yr", 0))
    assert b.status == a.status
    for table in ("price_setter", "reserve_price_setter"):
        assert (table in a.tables) == (table in b.tables)
        if table not in a.tables:
            continue
        x, y = a.tables[table], b.tables[table]
        keys = [c for c in ("zone", "product", "reserve_area", "year", "period_id", "t") if c in x]
        pd.testing.assert_frame_equal(x[keys], y[keys])
        u = (t98c.unique_hours(x) & t98c.unique_hours(y)).to_numpy()
        np.testing.assert_allclose(y.price.to_numpy()[u], x.price.to_numpy()[u], rtol=1e-9, atol=ABS, err_msg=table)
        lo, hi, p = (v.astype(float).to_numpy()[~u] for v in (x.price_lo, x.price_hi, y.price))
        assert (np.isnan(lo) | ((p >= lo - 0.01) & (p <= hi + 0.01))).all(), f"{table}: price outside the cold interval"
    if "objective" in a.tables:
        value = "value_usd_yr" if "value_usd_yr" in a.tables["objective"] else "pv_usd"
        x, y = (r.tables["objective"].groupby("component")[value].sum() for r in (a, b))
        np.testing.assert_allclose(y.reindex(x.index), x, rtol=1e-8, atol=1e-6 * abs(a.sv.z_total) * 1e-3)
    assert ("build_range" in a.tables) == ("build_range" in b.tables)
    if "build_range" in a.tables:
        x, y = a.tables["build_range"], b.tables["build_range"]
        assert x.tech.tolist() == y.tech.tolist() and x.unique.tolist() == y.unique.tolist()
        point = x.unique.astype(bool).to_numpy()
        np.testing.assert_allclose(y.x_star[point], x.x_star[point], rtol=1e-3, atol=ABS)       # `unique` is width <= 1e-3


def assert_used(record, cols=None, rows=None):
    assert set(record) == KEYS
    assert record["used"] is True and record["fallback"] is None, record
    if cols is not None:
        assert (record["cols"], record["rows"]) == (cols, rows)


def codes(basis) -> tuple[np.ndarray, np.ndarray]:
    return tuple(np.array([int(s) for s in side]) for side in (basis.col_status, basis.row_status))


def members(blocks_: dict):
    """(family, dims, index tuple, position) of every element."""
    for name, b in blocks_.items():
        if b.size:
            f = b.frame()
            for ids, pos in zip(f[list(b.dims)].itertuples(index=False, name=None), b.at(b.flats())):
                yield name, tuple(b.dims), ids, int(pos)


TWINS = {"res_head": "gen_max", "gen_max": "res_head"}                    # item 2, row families only


def expected_side(src_blocks, src_codes, blocks_, lo, hi, column: bool):
    """Item 2 with a dictionary: statuses, and which positions exist in the source (own label first, then the twin)."""
    known = {(n, d, i): int(src_codes[p]) for n, d, i, p in members(src_blocks)}
    out, hit = np.full(len(lo), -9), np.zeros(len(lo), bool)
    for n, d, i, p in members(blocks_):
        default = BASIC if not column else LOWER if np.isfinite(lo[p]) else UPPER if np.isfinite(hi[p]) else ZERO
        s = known.get((n, d, i))
        if s is None and not column and n in TWINS:
            s = known.get((TWINS[n], d, i))
        hit[p] = s is not None
        bad = s is None or (s == LOWER and not np.isfinite(lo[p])) or (s == UPPER and not np.isfinite(hi[p]))
        out[p] = default if bad else s
    assert (out != -9).all(), "an LP element without a label"
    return out, hit


def expected_fit(src_lp, basis, lp):
    c, r = codes(basis)
    return (*expected_side(src_lp.cols, c, lp.cols, lp.col_lo, lp.col_hi, True),
            *expected_side(src_lp.rows, r, lp.rows, lp.row_lo, lp.row_hi, False))


def check_fit(src: Run, lp, stored=None):
    """The library's fit against the dictionary; returns the masks of matched columns and rows."""
    col, col_hit, row, row_hit = expected_fit(src.sv.lp, src.sv.sol.basis, lp)
    f = warm.fit(stored or basis_of(src), lp)
    np.testing.assert_array_equal(f.col_status, col)
    np.testing.assert_array_equal(f.row_status, row)
    assert (f.cols, f.cols_matched, f.rows, f.rows_matched) == (lp.n_cols, col_hit.sum(), lp.n_rows, row_hit.sum())
    return col_hit, row_hit


# ================================================================ W1 self-start
SELF = ["T1", "T2b", "T3b", "T4", "T5b_vres", "T7b", "T8f", "T9a", "T9b", "T9d", "T9e", "T9h", "T9k", "pjm5bus"]


@pytest.mark.parametrize("name", [pytest.param(n, marks=pytest.mark.ci) if n in ("T2b", "T3b", "T5b_vres", "T9a", "T9h") else n for n in SELF])
def test_w1_self_start_takes_no_iteration(name, cold, start):
    a = cold(name)
    b = start(name, basis_of(a, "me"))
    assert b.sv.sol.simplex_iterations == 0 and b.sv.sol.iterations == 0
    assert_used(b.record, a.sv.lp.n_cols, a.sv.lp.n_rows)
    r = b.record
    assert r["cols_matched"] == r["cols"] and r["rows_matched"] == r["rows"] and r["simplex_iterations"] == 0
    assert r["source_case_id"] == "me"
    assert b.sv.sol.options == a.sv.sol.options, "item 3: the case's solver options are not changed"
    assert_identical_results(a, b)


def test_w1_is_not_vacuous(cold):
    assert all(cold(n).sv.sol.simplex_iterations > 0 for n in ("T1", "T7b", "T8f", "T9b", "T9d", "T9e", "T9k", "pjm5bus"))


# ================================================================ W2 reserves on from the reserves-off twin
@pytest.mark.parametrize("name", ["T9a", "T9b", "T9d", "T9k", "T9l"])
def test_w2_on_from_off(name, case_dir, cold, start, monkeypatch):
    off, on = cold(f"{name}_off"), cold(name)
    assert not [n for n in (*off.sv.lp.rows, *off.sv.lp.cols) if n.startswith("res_")]
    lp, stored = on.sv.lp, basis_of(off, f"{name}_off")
    col_hit, row_hit = check_fit(off, lp)
    for blocks_, hit in ((lp.cols, col_hit), (lp.rows, row_hit)):
        for fam, _, _, pos in members(blocks_):
            assert hit[pos] == (fam == "res_head" or not fam.startswith("res_")), f"{fam}: off families and res_head match, other res_* never"
    fitted = warm.fit(stored, lp)
    res_cols = [p for n, _, _, p in members(lp.cols) if n.startswith("res_")]
    res_rows = [p for n, _, _, p in members(lp.rows) if n.startswith("res_") and n != "res_head"]
    assert bool(res_cols) == bool(res_rows) == (name != "T9k")
    assert (fitted.col_status[res_cols] == LOWER).all() and (fitted.row_status[res_rows] == BASIC).all()
    cap = {i: int(codes(off.sv.sol.basis)[1][p]) for n, _, i, p in members(off.sv.lp.rows) if n == "gen_max"}
    head = {i: int(fitted.row_status[p]) for n, _, i, p in members(lp.rows) if n == "res_head"}
    assert bool(head) == (name != "T9k") and head == {i: cap[i] for i in head}, "twin labels"
    b = start(name, stored)
    assert_used(b.record, lp.n_cols, lp.n_rows)
    assert (b.record["cols_matched"], b.record["rows_matched"]) == (lp.n_cols - len(res_cols), lp.n_rows - len(res_rows))
    assert b.record["source_case_id"] == f"{name}_off"
    assert "fail" not in b.status.values()
    assert_identical_results(on, b)
    if name in t94.EXPECT:                                                          # closed forms of section 10, on the warm solve
        original = capex_run.solve_case
        monkeypatch.setattr(capex_run, "solve_case", lambda case: original(case, warm=stored))
        r = t94.solve_dir(case_dir(name), g9.spec(name))
        assert_used(r["sv"].sol.warm)
        t94.check_values(name, r)
    elif name == "T9k":
        assert b.sv.z_total == rel(63_951_504)
    else:
        assert b.sv.z_total == rel(toys.solve(toys.spec(name)).z)


def test_w2_twin_rule_is_not_vacuous(cold):
    """T9b (load 205 of 200 MW): eligible unit-hours of the off run are at their capacity limit, the default (basic) would lose them.
    In T9a, T9d and T9l the load stays below the eligible units' limits, so there the twin status equals the default."""
    eligible = {i for n, _, i, _ in members(cold("T9b").sv.lp.rows) if n == "res_head"}
    off = cold("T9b_off").sv
    at_limit = {i for n, _, i, p in members(off.lp.rows) if n == "gen_max" and codes(off.sol.basis)[1][p] == UPPER}
    assert at_limit & eligible


@pytest.mark.parametrize("name", ["T9b", "T9d", "T9l"])
def test_w2_reverse_off_from_on(name, cold, start):
    """gen_max from res_head: the off twin started from the reserves-on run; every element of the off LP is found."""
    on, off = cold(name), cold(f"{name}_off")
    col_hit, row_hit = check_fit(on, off.sv.lp)
    assert col_hit.all() and row_hit.all()
    b = start(f"{name}_off", basis_of(on, name))
    assert_used(b.record, off.sv.lp.n_cols, off.sv.lp.n_rows)
    assert_identical_results(off, b)


# ================================================================ W3 +-1 MW
@pytest.mark.parametrize("base, target, z", [
    ("T9a", "T9a101", 8760 * (81 * 20 + 9 * 50)), ("T9a", "T9a99", 8760 * (79 * 20 + 11 * 50)),       # by hand
    ("base50", "base51", None), pytest.param("base50", "base49", None, marks=pytest.mark.ci),                                                  # build column; scipy
    ("T9k", "T9k101", "ref"), pytest.param("T9k", "T9k99", "ref", marks=pytest.mark.ci)])                                                      # the pool splits; RefLP
def test_w3_one_megawatt(base, target, z, cold, start):
    src, a = cold(base), cold(target)
    if z is None:
        r = t94.reference_lp(G9[target][0])
        z = r["z"]
        assert r["x"]["Peaker"] > 1, "vacuous: nothing built"
    elif z == "ref":
        z = toys.solve(_t9k(int(target[3:]))).z
    b = start(target, basis_of(src, base))
    assert_used(b.record, a.sv.lp.n_cols, a.sv.lp.n_rows)
    assert abs(a.sv.z_total / src.sv.z_total - 1) > 1e-6, "vacuous: the change does not move Z"
    assert a.sv.z_total == rel(z) and b.sv.z_total == rel(z)
    assert_identical_results(a, b)
    col_hit, _ = check_fit(src, a.sv.lp)
    if target.startswith("T9k"):
        assert 0 < col_hit.sum() < len(col_hit), "the pool a1__x3 splits: some ids are new"
        new = {i[0] for n, _, i, p in members(a.sv.lp.cols) if not col_hit[p]}
        assert new and all(x.startswith("a") and x != "a4" for x in new), new
    else:
        assert col_hit.all()
    if target.startswith("base"):
        x, y = (t.tables["capacity"].set_index("resource_id").new_mw["Peaker"] for t in (a, b))
        assert y == pytest.approx(x, abs=ABS) and x == pytest.approx(r["x"]["Peaker"], abs=ABS)


# ================================================================ W4 hostile bases
def _map(stored, fn):
    """Every family through fn(name, family) -> (name, family)."""
    side = lambda fams: dict(fn(n, f) for n, f in fams.items())
    return warm.StoredBasis(cols=side(stored.cols), rows=side(stored.rows), source_case_id="hostile", scaling=stored.scaling)


def _real(status):
    return np.isin(status, range(5))                   # leaves whatever marks an absent member of a ragged family


def random_statuses(stored, seed, among=range(5)):
    rng = np.random.default_rng(seed)
    draw = lambda s: np.where(_real(s), rng.choice(list(among), len(s)), s).astype(np.int8)
    return _map(stored, lambda n, f: (n, warm.Family(f.dims, f.ids, draw(f.status))))


def permuted_ids(stored, seed):
    rng = np.random.default_rng(seed)
    mix = lambda ids: tuple(ids[i] for i in rng.permutation(len(ids)))
    return _map(stored, lambda n, f: (n, warm.Family(f.dims, tuple(mix(i) for i in f.ids), f.status)))


def renamed(stored, seed):
    """Families of the same dimensions exchange their names (statuses land in the wrong family); the others get unknown names."""
    def side(fams):
        groups, out = {}, {}
        for n, f in fams.items():
            groups.setdefault(f.dims, []).append(n)
        for names in groups.values():
            for n, m in zip(names, names[1:] + names[:1]):
                out[m if len(names) > 1 else f"zz_{n}"] = fams[n]
        return out
    return warm.StoredBasis(cols=side(stored.cols), rows=side(stored.rows), source_case_id="hostile", scaling=stored.scaling)


def empty(stored, seed=0):
    return warm.StoredBasis(cols={}, rows={}, source_case_id="hostile", scaling=stored.scaling)


HOSTILE = {**{f"random{s}": (random_statuses, s) for s in range(3)},
           "all_basic": (lambda b, s: random_statuses(b, s, [BASIC]), 0), "none_basic": (lambda b, s: random_statuses(b, s, [LOWER]), 0),
           "all_upper": (lambda b, s: random_statuses(b, s, [UPPER]), 0),
           "permuted": (permuted_ids, 0), "permuted1": (permuted_ids, 1), "renamed": (renamed, 0), "empty": (empty, 0)}


QUICK = ["random0", "permuted", "renamed"]                               # the fast tier on the larger toys; the rest in CI


@pytest.mark.parametrize("name, how", [pytest.param(n, h, marks=[] if n == "T9b" or h in QUICK else pytest.mark.ci)
                                       for n in ("T9b", "T9e", "T9d", "T7b", "pjm5bus") for h in HOSTILE])
def test_w4_hostile_basis_ends_at_the_cold_answer(name, how, cold, start):
    a = cold(name)
    fn, seed = HOSTILE[how]
    b = start(name, fn(basis_of(a), seed))
    r = b.record
    assert set(r) == KEYS and r["source_case_id"] == "hostile"
    assert r["used"] is (r["fallback"] is None), r
    assert r["fallback"] is None or (isinstance(r["fallback"], str) and r["fallback"])
    assert_identical_results(a, b)
    if how == "empty":
        assert r["cols_matched"] == r["rows_matched"] == 0


@pytest.mark.parametrize("name, other", [("T9b", "T1"), ("T9e", "pjm5bus"), ("T1", "T9d"), ("T7b", "T9b"), ("T9d", "T7b")])
def test_w4_basis_of_another_toy(name, other, cold, start):
    a, src = cold(name), cold(other)
    check_fit(src, a.sv.lp)
    b = start(name, basis_of(src, other))
    assert set(b.record) == KEYS and b.record["source_case_id"] == other
    assert_identical_results(a, b)


def test_w4_warm_solve_that_does_not_end_optimal_is_repeated_cold(cold):
    """Item 5. T4 solves cold in 0 iterations (presolve), so an iteration limit stops only the warm attempt."""
    a = cold("T4")
    lp, limit = a.sv.lp, {"simplex_iteration_limit": 1}
    assert HighsSolver(limit).solve(lp).optimal, "vacuous: the cold solve needs more than the limit"
    stopped = 0
    for seed in range(5):
        sol = HighsSolver(limit, warm=random_statuses(basis_of(a), seed)).solve(lp)
        assert sol.optimal and sol.objective == rel(a.sv.sol.objective)
        assert sol.warm["used"] is (sol.warm["fallback"] is None)
        stopped += not sol.warm["used"]
        assert sol.options["simplex_iteration_limit"] == 1
        assert sol.warm["simplex_iterations"] == sol.simplex_iterations
        if not sol.warm["used"]:                                                    # 11 (d): the cold solve's, not the attempt's
            assert sol.simplex_iterations == HighsSolver(limit).solve(lp).simplex_iterations == 0
    assert stopped, "vacuous: no warm attempt was stopped"


@pytest.mark.parametrize("damage", [lambda s: np.full_like(s, 7), lambda s: np.full_like(s, -5)], ids=["unknown_code", "negative_code"])
def test_w4_damaged_family_is_no_error(damage, cold):
    """Item 5: "a warm start cannot make a run fail that would pass cold" - statuses that are
    no HiGHS code. (A family with too few statuses cannot be built at all: `Family` raises ValueError. That damage is tested through the
    file, `test_runner_falls_back_on_an_unreadable_file[short]`.)"""
    a = cold("T9b")
    st = _map(basis_of(a), lambda n, f: (n, warm.Family(f.dims, f.ids, damage(f.status))))
    sv = solve_case(a.sv.case, warm=st)
    assert sv.z_total == rel(a.sv.z_total) and set(sv.sol.warm) == KEYS
    assert sv.sol.warm["used"] is (sv.sol.warm["fallback"] is None)


def test_w4_infeasible_lp_stays_infeasible(cold):
    a = cold("T9b")
    lp = a.sv.lp
    use = lp.cols["use"]
    hi = lp.col_hi.copy()
    hi[use.at(use.flats())] = 0.0                                                  # 205 MW of load, 200 MW of plant
    bad = dataclasses.replace(lp, col_hi=hi)
    assert HighsSolver().solve(bad).status is SolveStatus.INFEASIBLE
    sol = HighsSolver(warm=basis_of(a)).solve(bad)
    assert sol.status is SolveStatus.INFEASIBLE and sol.warm["used"] is False and sol.warm["fallback"]


# ================================================================ W5 fit rules on hand-built LPs
INF = np.inf


def hand_lp(cols: dict, rows: dict, scaling=Scaling()) -> LP:
    """cols / rows: family -> (dims, ids, [(lo, hi), ...] in C order). Zero cost, zero matrix: any point in the box is optimal."""
    def side(spec_):
        blocks_, bounds, at = {}, [], 0
        for name, (dims, ids, bnd) in spec_.items():
            blocks_[name] = Block(name, dims, ids, at)
            assert blocks_[name].size == len(bnd)
            at += len(bnd)
            bounds += bnd
        lo, hi = np.array(bounds, float).reshape(-1, 2).T
        return blocks_, lo, hi
    (cb, cl, ch), (rb, rl, rh) = side(cols), side(rows)
    return LP(a=sp.csr_matrix((len(rl), len(cl))), c=np.zeros(len(cl)), row_lo=rl, row_hi=rh, col_lo=cl, col_hi=ch,
              rows=rb, cols=cb, scaling=scaling)


def with_basis(lp: LP, col, row):
    """An optimal Solution of `lp` carrying exactly these statuses."""
    import highspy
    sol = HighsSolver().solve(lp)
    kinds = {int(k): k for k in (highspy.HighsBasisStatus.kLower, highspy.HighsBasisStatus.kBasic, highspy.HighsBasisStatus.kUpper,
                                 highspy.HighsBasisStatus.kZero, highspy.HighsBasisStatus.kNonbasic)}
    b = highspy.HighsBasis()
    b.col_status, b.row_status, b.valid = [kinds[int(v)] for v in col], [kinds[int(v)] for v in row], True
    return dataclasses.replace(sol, basis=b, basis_valid=True)


BOX, GE, LE, FREE = (0, 1), (0, INF), (-INF, 5), (-INF, INF)
ROWS = {"r": (("zone",), (("A", "B"),), [(0, 0), (0, 0)])}


def stored_as(cols: dict, rows: dict, like: LP):
    """StoredBasis from family -> (dims, ids, statuses), with the scaling record `store` writes for `like`."""
    sc = warm.store(like, HighsSolver().solve(like)).scaling
    fam = lambda s: {n: warm.Family(d, i, np.array(v, np.int8)) for n, (d, i, v) in s.items()}
    return warm.StoredBasis(cols=fam(cols), rows=fam(rows), source_case_id="hand", scaling=sc)


def test_w5_defaults_by_bound_type():
    lp = hand_lp({"v": (("k",), (("box", "ge", "le", "free", "fixed", "neg"),), [BOX, GE, LE, FREE, (3, 3), (-4, -2)])},
                 {"r": (("k",), (("eq", "le", "ge", "range", "free"),), [(0, 0), (-INF, 1), (-1, INF), (-1, 1), FREE])})
    f = warm.fit(stored_as({}, {}, lp), lp)
    assert f.col_status.tolist() == [LOWER, LOWER, UPPER, ZERO, LOWER, LOWER]
    assert f.row_status.tolist() == [BASIC] * 5
    assert f.col_status.dtype == f.row_status.dtype == np.int8
    assert (f.cols, f.cols_matched, f.rows, f.rows_matched) == (6, 0, 5, 0)


def test_w5_statuses_the_bounds_do_not_allow_are_replaced():
    kinds = [BOX, GE, LE, FREE]
    ids = (("box", "ge", "le", "free"), ("lower", "basic", "upper"))
    lp = hand_lp({"v": (("k", "s"), ids, [b for b in kinds for _ in range(3)])},
                 {"r": (("k", "s"), ids, [b for b in [(-1, 1), (-1, INF), (-INF, 1), FREE] for _ in range(3)])})
    asked = [LOWER, BASIC, UPPER] * 4
    f = warm.fit(stored_as({"v": (("k", "s"), ids, asked)}, {"r": (("k", "s"), ids, asked)}, lp), lp)
    assert f.col_status.tolist() == [LOWER, BASIC, UPPER, LOWER, BASIC, LOWER, UPPER, BASIC, UPPER, ZERO, BASIC, ZERO]
    assert f.row_status.tolist() == [LOWER, BASIC, UPPER, LOWER, BASIC, BASIC, BASIC, BASIC, UPPER, BASIC, BASIC, BASIC]


# --- permuted ids, new ids, missing ids, foreign families: the judge of mutation M47
SRC_IDS = (("a", "b", "c"), (1, 2))
SRC = {"v": (("resource", "t"), SRC_IDS, [LOWER, BASIC, UPPER, UPPER, BASIC, LOWER]), "gone": (("t",), ((1, 2),), [BASIC, BASIC])}
SRC_ROWS = {"r": (("zone",), (("A", "B", "C"),), [BASIC, LOWER, UPPER])}
#                                        c2     c1     new2   new1   a2     a1
TARGET = {"v": (("resource", "t"), (("c", "new", "a"), (2, 1)), [BOX] * 6)}
TARGET_ROWS = {"r": (("zone",), (("C", "A", "D"),), [(0, 0)] * 3), "extra": (("zone",), (("A",),), [(0, 0)])}
WANT_COL, WANT_ROW = [LOWER, BASIC, LOWER, LOWER, BASIC, LOWER], [UPPER, BASIC, BASIC, BASIC]


def judge_matching(fit):
    """W5, matched by id not position; run on the library's fit and on the mutant M47."""
    lp = hand_lp(TARGET, TARGET_ROWS)
    f = fit(stored_as(SRC, SRC_ROWS, lp), lp)
    assert f.col_status.tolist() == WANT_COL
    assert f.row_status.tolist() == WANT_ROW
    assert (f.cols, f.cols_matched, f.rows, f.rows_matched) == (6, 4, 4, 2)
    same = hand_lp({"v": (("resource", "t"), (("c", "a", "b"), (2, 1)), [BOX] * 6)}, ROWS)       # a pure permutation
    f = fit(stored_as({"v": SRC["v"]}, {}, same), same)
    assert f.col_status.tolist() == [LOWER, BASIC, BASIC, LOWER, UPPER, UPPER] and f.cols_matched == 6


def fit_by_position(stored, lp):
    """Mutant M47: a family found by its label takes the stored statuses in order, ids ignored."""
    f = warm.fit(dataclasses.replace(stored, cols={}, rows={}) if dataclasses.is_dataclass(stored) else empty(stored), lp)
    out, matched = [f.col_status.copy(), f.row_status.copy()], [0, 0]
    for k, (fams, blocks_) in enumerate(((stored.cols, lp.cols), (stored.rows, lp.rows))):
        for name, b in blocks_.items():
            if name in fams and fams[name].dims == b.dims:
                n = min(b.size, len(fams[name].status))
                out[k][b.offset:b.offset + n] = fams[name].status[:n]
                matched[k] += n
    return dataclasses.make_dataclass("F", ["col_status", "row_status", "cols", "cols_matched", "rows", "rows_matched"])(
        *out, lp.n_cols, matched[0], lp.n_rows, matched[1])


def test_w5_matched_by_id_not_position():
    judge_matching(warm.fit)


def test_m47_fit_by_position_is_caught():
    lp = hand_lp(TARGET, TARGET_ROWS)
    m = fit_by_position(stored_as(SRC, SRC_ROWS, lp), lp)
    assert m.col_status.tolist() != WANT_COL, "vacuity guard: the permutation changes at least one status"
    with pytest.raises(AssertionError):
        judge_matching(fit_by_position)


def test_w5_unpermuted_lp_does_not_see_m47():
    """The mutant is right on equal ids: only the permutation tells the two apart (so W1 alone would not catch it)."""
    lp = hand_lp({"v": (SRC["v"][0], SRC_IDS, [BOX] * 6)}, ROWS)
    st = stored_as({"v": SRC["v"]}, {}, lp)
    assert fit_by_position(st, lp).col_status.tolist() == warm.fit(st, lp).col_status.tolist() == SRC["v"][2]


@pytest.mark.parametrize("dims, ids", [(("unit", "t"), SRC_IDS), (("resource", "hour"), SRC_IDS), (("resource",), (SRC_IDS[0],))])
def test_w5_other_dimension_names_do_not_match(dims, ids):
    n = int(np.prod([len(i) for i in ids]))
    lp = hand_lp({"v": (dims, ids, [BOX] * n)}, {"r": (("area",), (("A", "B", "C"),), [(0, 0)] * 3)})
    f = warm.fit(stored_as(SRC, SRC_ROWS, lp), lp)
    assert f.col_status.tolist() == [LOWER] * n and f.row_status.tolist() == [BASIC] * 3
    assert f.cols_matched == f.rows_matched == 0


def test_w5_a_row_family_never_matches_a_column_family():
    lp = hand_lp({"r": (("zone",), (("A", "B", "C"),), [BOX] * 3)}, {"v": (("resource", "t"), SRC_IDS, [(0, 0)] * 6)})
    f = warm.fit(stored_as(SRC, SRC_ROWS, lp), lp)
    assert f.cols_matched == f.rows_matched == 0 and f.col_status.tolist() == [LOWER] * 3 and f.row_status.tolist() == [BASIC] * 6


def test_w5_ragged_and_interleaved_families():
    """Absent members have no status: an element absent in the source takes the default, a present one its own status."""
    ids, dims = (("a", "b", "c"), (1, 2)), ("resource", "t")
    here = np.array([[1, 1], [0, 0], [1, 0]], bool)
    base = hand_lp({"v": (("k",), (tuple(range(3)),), [BOX] * 3), "w": (("k",), (tuple(range(2)),), [BOX] * 2)},
                   {"m": (dims, ids, [(-1, 1)] * 6)})
    src = dataclasses.replace(base, cols={"v": RaggedBlock("v", dims, ids, 0, here), "w": base.cols["w"]},
                              rows={"m": InterleavedBlock("m", dims, ids, 0, here), "h": InterleavedBlock("h", dims, ids, 0, ~here)})
    st = warm.store(src, with_basis(src, [BASIC, UPPER, UPPER, BASIC, UPPER], [UPPER, LOWER, UPPER, LOWER, LOWER, UPPER]), "x")
    assert st.cols["v"].status.tolist() == [BASIC, UPPER, -1, -1, UPPER, -1]                    # 11 (a): full grid, -1 where absent
    assert st.rows["m"].status.tolist() == [UPPER, LOWER, -1, -1, LOWER, -1]
    assert st.rows["h"].status.tolist() == [-1, -1, UPPER, LOWER, -1, UPPER]
    same = warm.fit(st, src)
    assert same.col_status.tolist() == [BASIC, UPPER, UPPER, BASIC, UPPER]
    assert same.row_status.tolist() == [UPPER, LOWER, UPPER, LOWER, LOWER, UPPER]
    assert (same.cols_matched, same.rows_matched) == (5, 6)
    full = hand_lp({"v": (dims, ids, [BOX] * 6)}, {"m": (dims, ids, [(-1, 1)] * 6), "h": (dims, ids, [(-1, 1)] * 6)})
    f = warm.fit(st, full)
    #                               a1     a2     b1     b2     c1     c2
    assert f.col_status.tolist() == [BASIC, UPPER, LOWER, LOWER, UPPER, LOWER]
    assert f.row_status.tolist() == [UPPER, LOWER, BASIC, BASIC, LOWER, BASIC, BASIC, BASIC, UPPER, LOWER, BASIC, UPPER]
    assert (f.cols_matched, f.rows_matched) == (3, 6)
    back = warm.fit(warm.store(full, with_basis(full, [UPPER, BASIC, UPPER, UPPER, BASIC, UPPER], [UPPER] * 6 + [LOWER] * 6)), src)
    assert back.col_status.tolist() == [UPPER, BASIC, BASIC, LOWER, LOWER]
    assert back.row_status.tolist() == [UPPER, UPPER, LOWER, LOWER, UPPER, LOWER]


@pytest.mark.parametrize("other", [Scaling(k_p=1e-2), Scaling(k_c=1e-5), Scaling(s_obj=2.0), Scaling.off()])
def test_w5_other_scaling_is_refused(other, cold):
    lp = hand_lp({"v": (SRC["v"][0], SRC_IDS, [BOX] * 6)}, ROWS)
    st = stored_as({"v": SRC["v"]}, {}, lp)
    warm.fit(st, lp)
    with pytest.raises(warm.WarmRefused):
        warm.fit(st, dataclasses.replace(lp, scaling=other))
    a = cold("T1")                                                                  # in a solve: cold, with the reason
    lp = build_lp(a.sv.case, other)
    want, sol = HighsSolver().solve(lp), HighsSolver(warm=basis_of(a)).solve(lp)
    assert sol.optimal and sol.objective == rel(want.objective)
    assert set(sol.warm) == KEYS and sol.warm["used"] is False and sol.warm["fallback"]
    assert sol.warm["simplex_iterations"] == sol.simplex_iterations == want.simplex_iterations        # 11 (d)


# --- twin labels (item 2, amended)
HEAD = ("resource", "t")
TWO = (-1, 1)                                                                       # a row that may sit at either limit
TW_SRC = {"gen_max": (HEAD, (("a", "b"), (1, 2)), [UPPER, BASIC, UPPER, LOWER]),
          "res_head": (HEAD, (("b", "c"), (1, 2)), [LOWER, BASIC, UPPER, LOWER])}
TW_ROWS = {"res_head": (HEAD, (("c", "b", "a", "d"), (2, 1)), [TWO] * 8), "gen_max": (HEAD, (("c", "a", "b"), (2, 1)), [TWO] * 6)}
#            c2     c1     b2     b1     a2 tw. a1 tw. d2     d1        c2 tw. c1 tw. a2     a1     b2     b1
TW_WANT = [LOWER, UPPER, BASIC, LOWER, BASIC, UPPER, BASIC, BASIC] + [LOWER, UPPER, BASIC, UPPER, LOWER, UPPER]
COL = {"v": (("k",), (("x",),), [BOX])}


def judge_twins(fit):
    lp = hand_lp(COL, TW_ROWS)
    f = fit(stored_as({}, TW_SRC, lp), lp)
    assert f.row_status.tolist() == TW_WANT
    assert (f.rows, f.rows_matched, f.cols_matched) == (14, 12, 0)


def _relabel(stored, names):
    return dataclasses.replace(stored, rows={names.get(n, n): f for n, f in stored.rows.items()})


def fit_without_twins(stored, lp):
    """Mutant: the library's fit with `res_head` under a label that has no twin, in the source and in the target."""
    rows = {("zz_head" if n == "res_head" else n): (dataclasses.replace(b, name="zz_head") if n == "res_head" else b) for n, b in lp.rows.items()}
    return warm.fit(_relabel(stored, {"res_head": "zz_head"}), dataclasses.replace(lp, rows=rows))


def fit_twin_first(stored, lp):
    """Mutant: the twin's status wins over the element's own."""
    return warm.fit(_relabel(stored, TWINS), lp)


def test_w5_twin_labels():
    judge_twins(warm.fit)


@pytest.mark.parametrize("mutant, differs", [(fit_without_twins, {5, 8, 9}), (fit_twin_first, {2, 3, 12, 13})])
def test_w5_twin_mutants_are_caught(mutant, differs):
    lp = hand_lp(COL, TW_ROWS)
    got = mutant(stored_as({}, TW_SRC, lp), lp).row_status.tolist()
    assert {k for k in range(14) if got[k] != TW_WANT[k]} >= differs, "vacuity guard: the mutant changes these statuses"
    with pytest.raises(AssertionError):
        judge_twins(mutant)


def test_mutant_without_twins_loses_the_capacity_limits(cold):
    """The mutant on a real pair: W2's judge sees it."""
    off, on = cold("T9b_off"), cold("T9b")
    want = expected_fit(off.sv.lp, off.sv.sol.basis, on.sv.lp)[2]
    st = basis_of(off)
    assert warm.fit(st, on.sv.lp).row_status.tolist() == want.tolist() != fit_without_twins(st, on.sv.lp).row_status.tolist()


@pytest.mark.parametrize("have, want", [("gen_max", "res_head"), ("res_head", "gen_max")])
def test_w5_twin_one_way(have, want):
    """Only one label in the source, only the other in the target; statuses the bounds do not allow are replaced and still count (11 b)."""
    lp = hand_lp(COL, {want: (HEAD, (("b", "a"), (1, 2)), [(-INF, 0), (-INF, 0), TWO, (0, INF)])})
    f = warm.fit(stored_as({}, {have: (HEAD, (("a", "b"), (1, 2)), [LOWER, UPPER, UPPER, LOWER])}, lp), lp)
    assert f.row_status.tolist() == [UPPER, BASIC, LOWER, BASIC] and f.rows_matched == 4


def test_w5_own_label_wins_even_when_its_status_is_replaced():
    lp = hand_lp(COL, {"res_head": (HEAD, (("a",), (1,)), [(-INF, 0)])})
    one = lambda s: (HEAD, (("a",), (1,)), [s])
    f = warm.fit(stored_as({}, {"res_head": one(LOWER), "gen_max": one(UPPER)}, lp), lp)
    assert f.row_status.tolist() == [BASIC] and f.rows_matched == 1


def test_w5_twin_for_absent_members_of_a_split_family():
    """gen_max / res_head share one span, each with holes (as the model writes them): a hole is not "found under its own label"."""
    ids, here = (("a", "b"), (1, 2)), np.array([[1, 1], [0, 0]], bool)
    base = hand_lp(COL, {"m": (HEAD, ids, [TWO] * 4)})
    split = lambda m: dataclasses.replace(base, rows={"gen_max": InterleavedBlock("gen_max", HEAD, ids, 0, m),
                                                      "res_head": InterleavedBlock("res_head", HEAD, ids, 0, ~m)})
    src = split(here)
    st = warm.store(src, with_basis(src, [LOWER], [UPPER, LOWER, LOWER, UPPER]), "x")
    assert st.rows["gen_max"].status.tolist() == [UPPER, LOWER, -1, -1] and st.rows["res_head"].status.tolist() == [-1, -1, LOWER, UPPER]
    for lp in (hand_lp(COL, {"gen_max": (HEAD, ids, [TWO] * 4)}), hand_lp(COL, {"res_head": (HEAD, ids, [TWO] * 4)}), split(~here)):
        f = warm.fit(st, lp)
        assert f.row_status.tolist() == [UPPER, LOWER, LOWER, UPPER] and f.rows_matched == 4


def test_w5_twin_needs_the_same_dimension_names():
    lp = hand_lp(COL, {"res_head": (HEAD, (("a",), (1, 2)), [TWO] * 2), "gen_max": (HEAD, (("z",), (1, 2)), [TWO] * 2)})
    st = stored_as({}, {"gen_max": (("resource", "hour"), (("a",), (1, 2)), [UPPER] * 2), "res_head": (("unit", "t"), (("z",), (1, 2)), [UPPER] * 2)}, lp)
    f = warm.fit(st, lp)
    assert f.row_status.tolist() == [BASIC] * 4 and f.rows_matched == 0


@pytest.mark.parametrize("have, want", [("st_pwr", "res_st_head"), ("res_st_head", "st_pwr"), ("st_soc", "res_st_soc"), ("res_st_soc", "st_soc"),
                                        ("gen_max", "res_st_head"), ("st_pwr", "res_head"), ("gen_max", "res_ramp"), ("res_head", "res_ramp"),
                                        ("res_ramp", "res_head"), ("gen_max", "res_req")])
def test_w5_no_other_pair_is_twinned(have, want):
    ids = (("a", "b"), (1, 2))
    lp = hand_lp(COL, {want: (HEAD, ids, [TWO] * 4)})
    f = warm.fit(stored_as({}, {have: (HEAD, ids, [UPPER] * 4)}, lp), lp)
    assert f.row_status.tolist() == [BASIC] * 4 and f.rows_matched == 0


@pytest.mark.parametrize("have, want", [("gen_max", "res_head"), ("res_head", "gen_max")])
def test_w5_twins_are_row_families_only(have, want):
    ids = (("a", "b"), (1, 2))
    lp = hand_lp({want: (HEAD, ids, [BOX] * 4)}, ROWS)
    f = warm.fit(stored_as({have: (HEAD, ids, [UPPER] * 4)}, {}, lp), lp)
    assert f.col_status.tolist() == [LOWER] * 4 and f.cols_matched == 0


# ================================================================ item 11: settled readings
def test_11b_a_replaced_status_counts_as_matched():
    lp = hand_lp({"v": (("k",), (("a", "b", "new"),), [LE, GE, BOX])}, {"r": (("k",), (("a", "new"),), [(0, INF), (0, 0)])})
    f = warm.fit(stored_as({"v": (("k",), (("a", "b"),), [LOWER, UPPER])}, {"r": (("k",), (("a",),), [UPPER])}, lp), lp)
    assert f.col_status.tolist() == [UPPER, LOWER, LOWER] and f.row_status.tolist() == [BASIC, BASIC]
    assert (f.cols_matched, f.rows_matched) == (2, 1)


@pytest.mark.parametrize("kind", [str, Path])
def test_11c_warm_may_be_a_path(kind, cold, tmp_path):
    a, p = cold("T9b"), tmp_path / "basis.npz"
    warm.save(p, basis_of(a, "me"))
    for sol in (solve_case(a.sv.case, warm=kind(p)).sol, HighsSolver(warm=kind(p)).solve(a.sv.lp),
                Run(CASES / "T9b", tmp_path / "out", kind(p)).sv.sol):
        assert_used(sol.warm, a.sv.lp.n_cols, a.sv.lp.n_rows)
        assert sol.warm["source_case_id"] == "me" and sol.simplex_iterations == 0


@pytest.mark.parametrize("fault", ["missing", "garbage"])
def test_11c_unreadable_path_is_a_fallback(fault, cold, tmp_path):
    a, p = cold("T9b"), tmp_path / "basis.npz"
    if fault == "garbage":
        p.write_bytes(b"not a basis" * 50)
    b = Run(CASES / "T9b", tmp_path / "out", p)
    assert set(b.record) == KEYS and b.record["used"] is False and b.record["fallback"]
    assert b.record["source_case_id"] is None and b.json["warm_start"] == b.record
    assert b.record["simplex_iterations"] == b.sv.sol.simplex_iterations == a.sv.sol.simplex_iterations > 0         # 11 (d)
    assert_identical_results(a, b)


@pytest.mark.parametrize("via", ["object", "file"])
def test_11c_default_case_id_is_null(via, cold, tmp_path):
    a = cold("T9b")
    w = warm.store(a.sv.lp, a.sv.sol)
    if via == "file":
        warm.save(tmp_path / "basis.npz", w)
        w = tmp_path / "basis.npz"
    r = solve_case(a.sv.case, warm=w).sol.warm
    assert r["used"] is True and r["source_case_id"] is None


def test_11c_family_that_does_not_fit_its_ids_is_an_error():
    ids = (("a", "b"), (1, 2))
    warm.Family(HEAD, ids, np.zeros(4, np.int8))
    for n in (3, 5, 0):
        with pytest.raises(Exception):
            warm.Family(HEAD, ids, np.zeros(n, np.int8))


def test_11g_solver_and_warm_together_is_an_error(cold):
    a = cold("T1")
    st = basis_of(a)
    assert solve_case(a.sv.case, solver=HighsSolver(warm=st)).sol.warm["used"] is True
    with pytest.raises((ValueError, TypeError)):
        solve_case(a.sv.case, solver=HighsSolver(), warm=st)


# ================================================================ W6 the record, and runs without a warm start
VOLATILE = {"run_id", "timestamp", "solve_time_s", "machine", "stage_s", "iterations", "stage_rss_mb", "crossover_ran"}


@pytest.mark.parametrize("name", ["T1", "T9b", "T9e", "T7b"])
def test_w6_cold_run_has_no_record_and_a_warm_run_differs_only_by_it(name, cold, start):
    a = cold(name)
    b = start(name, basis_of(a, "me"))
    assert "warm_start" not in a.json and a.sv.sol.warm is None
    assert set(b.json) - set(a.json) == {"warm_start"} and set(a.json) <= set(b.json)
    assert b.json["warm_start"] == {"source_case_id": "me", "cols": a.sv.lp.n_cols, "cols_matched": a.sv.lp.n_cols,
                                    "rows": a.sv.lp.n_rows, "rows_matched": a.sv.lp.n_rows, "used": True, "fallback": None,
                                    "simplex_iterations": 0}
    assert str(a.fp) == str(b.fp) and a.fp.sha256 == b.fp.sha256
    for k in ("fingerprint", "fingerprint_sha256", "valid", "solver", "solver_options", "status", "health", "scaling", "rows", "cols", "nnz"):
        assert a.json[k] == b.json[k], k
    files = lambda r: sorted(str(p.relative_to(r.out)) for p in r.out.rglob("*") if p.is_file())
    assert files(a) == files(b)
    assert not [f for f in files(a) if f.endswith(".npz")], "item 8: only the runner writes basis.npz"


@pytest.mark.parametrize("name", ["T1", "T9b", "T9e"])
def test_w6_tables_of_a_self_start_equal_the_cold_run(name, cold, start):
    """The self-start ends in the cold run's own vertex, so all tables agree, up to rounding of the final factorization."""
    a = cold(name)
    b = start(name, basis_of(a))
    assert sorted(a.tables) == sorted(b.tables)
    for t, x in a.tables.items():
        y = b.tables[t]
        assert list(x.columns) == list(y.columns) and len(x) == len(y), t
        for c in x.columns:
            if t == "health" and c in ("value", "detail") or c.endswith("_s"):
                continue
            if pd.api.types.is_numeric_dtype(x[c]) and not pd.api.types.is_bool_dtype(x[c]):
                v = x[c].astype(float).to_numpy()
                scale = max(1.0, np.max(np.abs(v[np.isfinite(v)]), initial=0.0))
                np.testing.assert_allclose(y[c].astype(float), x[c].astype(float), rtol=1e-7, atol=1e-7 * scale, err_msg=f"{t}.{c}")
            else:
                assert x[c].astype(str).tolist() == y[c].astype(str).tolist(), f"{t}.{c}"


def test_w6_a_cold_solve_after_the_change_carries_no_record(cold):
    lp = cold("T1").sv.lp
    assert HighsSolver().solve(lp).warm is None and make_solver({"name": "highs"}).solve(lp).warm is None
    assert make_solver({"name": "scipy"}).solve(lp).warm is None


@pytest.mark.ci
def test_foresight_chain_is_not_warm_started(cold, tmp_path):
    """Item 3: the windows of a chain solve as before; the call is no error (item 5)."""
    s = g9.spec("T9i_r")
    s["switches"]["my.foresight"] = "myopic"
    cd = g9.write(s, tmp_path / "case")
    a, b = Run(cd, tmp_path / "a"), Run(cd, tmp_path / "b", basis_of(cold("T9b")))
    assert b.json["z_total_usd_yr"] == a.json["z_total_usd_yr"] and a.json["iterations"] == b.json["iterations"]
    assert a.status == b.status and str(a.fp) == str(b.fp) and "warm_start" not in a.json
    r = b.json["warm_start"]                                                        # 11 (f)
    assert set(r) == KEYS and r["used"] is False and r["fallback"] == "foresight chain"


# ================================================================ W7 by blocks
@pytest.fixture(scope="module")
def block_case(tmp_path_factory):
    cache = {}

    def get(name):
        if name not in cache:
            c = load_case(toys.write(t98c.SPECS[name], tmp_path_factory.mktemp(name) / "case", case_id=name))
            cache[name] = c, solve_case(c)
        return cache[name]
    return get


W7 = [n for n in t98c.SEPARABLE if n != "s1_row"]


@pytest.mark.parametrize("name", W7)
def test_w7_blocks_from_a_monolithic_basis(name, block_case):
    c, mono = block_case(name)
    solver = bl.BlockSolver(c.solver_config, mode="auto", jobs=1, warm=warm.store(mono.lp, mono.sol, "mono"))
    sv = solve_case(c, solver=solver)
    assert solver.record["mode"] == "blocks"
    assert_used(sv.sol.warm, mono.lp.n_cols, mono.lp.n_rows)
    assert sv.sol.warm["cols_matched"] == mono.lp.n_cols and sv.sol.warm["rows_matched"] == mono.lp.n_rows
    assert sv.sol.warm["source_case_id"] == "mono"
    assert t98c.judge(sv.lp, sv.sol, t98c.objective(mono.lp, mono.sol)) == []
    # item 4, each block gets its own part: an optimal basis restricted to independent blocks is optimal in each of them
    assert mono.sol.simplex_iterations > 0 and sv.sol.simplex_iterations == sv.sol.warm["simplex_iterations"] == 0


@pytest.mark.parametrize("name", W7)
def test_w7_monolithic_from_a_stitched_basis(name, block_case):
    c, mono = block_case(name)
    stitched = solve_case(c, solver=bl.BlockSolver(c.solver_config, mode="auto", jobs=1))
    assert stitched.sol.warm is None
    st = warm.store(stitched.lp, stitched.sol, "stitched")
    for sv in (solve_case(c, warm=st), solve_case(c, solver=bl.BlockSolver(c.solver_config, mode="off", warm=st))):
        assert_used(sv.sol.warm, mono.lp.n_cols, mono.lp.n_rows)
        assert t98c.judge(sv.lp, sv.sol, t98c.objective(mono.lp, mono.sol)) == []
        assert sv.sol.simplex_iterations == 0


@pytest.mark.parametrize("name", ["s1", "two_areas"])
def test_w7_worker_count(name, block_case):
    """Two workers: the same record and the same bits as one; from a monolithic basis, and reserves on from off."""
    c, mono = block_case(name)
    st = warm.store(mono.lp, mono.sol, "mono")
    one, two = (solve_case(c, solver=bl.BlockSolver(c.solver_config, mode="auto", jobs=j, warm=st)) for j in (1, 2))
    assert one.sol.warm == two.sol.warm
    assert_used(two.sol.warm)
    for v in ("x", "row_dual", "col_dual", "objective"):
        np.testing.assert_array_equal(getattr(one.sol, v), getattr(two.sol, v), err_msg=v)


def test_w7_reserves_on_from_off_by_blocks(block_case):
    (c, mono), (_, off) = block_case("s1"), block_case("off")
    solver = bl.BlockSolver(c.solver_config, mode="auto", jobs=1, warm=warm.store(off.lp, off.sol, "off"))
    sv = solve_case(c, solver=solver)
    assert solver.record["mode"] == "blocks"
    assert_used(sv.sol.warm)
    _, col_hit, _, row_hit = expected_fit(off.lp, off.sol.basis, sv.lp)
    assert (sv.sol.warm["cols_matched"], sv.sol.warm["rows_matched"]) == (col_hit.sum(), row_hit.sum())
    assert 0 < col_hit.sum() < sv.lp.n_cols
    assert t98c.judge(sv.lp, sv.sol, t98c.objective(mono.lp, mono.sol)) == []


@pytest.mark.parametrize("how", ["random0", "random1", "permuted", "renamed", "empty", "all_basic"])
def test_w7_hostile_basis_by_blocks(how, block_case):
    c, mono = block_case("s1")
    fn, seed = HOSTILE[how]
    sv = solve_case(c, solver=bl.BlockSolver(c.solver_config, mode="auto", jobs=1, warm=fn(warm.store(mono.lp, mono.sol), seed)))
    assert set(sv.sol.warm) == KEYS
    assert t98c.judge(sv.lp, sv.sol, t98c.objective(mono.lp, mono.sol)) == []


def one_period(stored, k, seed):
    """Random statuses in the k-th period only; the rest of the stored basis stays optimal."""
    rng = np.random.default_rng(seed)

    def change(name, f):
        if "period" not in f.dims:
            return name, f
        grid = np.array(f.status).reshape([len(i) for i in f.ids])
        at = np.moveaxis(grid, f.dims.index("period"), 0)                           # a view
        at[k] = np.where(_real(at[k]), rng.integers(0, 3, at[k].shape), at[k])
        return name, warm.Family(f.dims, f.ids, grid.ravel())
    return _map(stored, change)


def test_11e_one_block_falls_back(block_case):
    """An iteration limit that every cold block just meets stops only the warm attempt of the one block with a bad start."""
    c, mono = block_case("thermal")                                               # random starts need about 4 x the cold iterations here

    def solve(limit, w=None):
        cfg = c.solver_config | {"options": (c.solver_config.get("options") or {}) | {"simplex_iteration_limit": limit}}
        return bl.BlockSolver(cfg, mode="auto", jobs=1, warm=w).solve(mono.lp)
    lo, hi = 0, 1 + solve(10**6).simplex_iterations                                 # lo: some cold block stops; hi: none does
    while hi - lo > 1:
        mid = (lo + hi) // 2
        lo, hi = (lo, mid) if solve(mid).optimal else (mid, hi)
    st = warm.store(mono.lp, mono.sol, "mono")
    cold_total, fell = solve(hi).simplex_iterations, 0
    whole = solve(hi, st)
    assert_used(whole.warm)
    for seed in range(8):
        sol = solve(hi, one_period(st, 0, seed))
        assert sol.optimal and t98c.judge(mono.lp, sol, t98c.objective(mono.lp, mono.sol)) == []
        assert sol.warm["used"] is (sol.warm["fallback"] is None)
        assert sol.warm["simplex_iterations"] == sol.simplex_iterations
        if not sol.warm["used"]:
            fell += 1
            assert isinstance(sol.warm["fallback"], str) and sol.warm["fallback"]
            assert 0 < sol.simplex_iterations < cold_total, "the other blocks keep their warm start (0 iterations)"
            assert sol.simplex_iterations <= hi, "the cold solve of one block, without the discarded attempt"
    assert fell, "vacuous: no block fell back"


def test_w7_refused_fit_by_blocks_is_cold(block_case):
    c, mono = block_case("s1")
    st = warm.store(mono.lp, mono.sol)
    lp = build_lp(c, Scaling(k_c=1e-5))
    plain = bl.BlockSolver(c.solver_config, mode="auto", jobs=1).solve(lp)
    sol = bl.BlockSolver(c.solver_config, mode="auto", jobs=1, warm=st).solve(lp)
    assert set(sol.warm) == KEYS and sol.warm["used"] is False and sol.warm["fallback"]
    np.testing.assert_array_equal(sol.x, plain.x)


# ================================================================ W8 store, save, load
def same_stored(a, b):
    assert a.source_case_id == b.source_case_id and dict(a.scaling) == dict(b.scaling)
    for x, y in ((a.cols, b.cols), (a.rows, b.rows)):
        assert list(x) == list(y)
        for n in x:
            assert tuple(x[n].dims) == tuple(y[n].dims), n
            assert tuple(tuple(i) for i in x[n].ids) == tuple(tuple(i) for i in y[n].ids), n       # 1 != "1"
            assert x[n].status.dtype == y[n].status.dtype == np.int8 and x[n].status.tobytes() == y[n].status.tobytes(), n


@pytest.mark.parametrize("name", ["T1", "T4", "T7b", "T9b", "T9e", "pjm5bus"])
def test_w8_round_trip(name, cold, start, tmp_path):
    a = cold(name)
    st = basis_of(a, f"{name} é")
    p = tmp_path / "basis.npz"
    warm.save(p, st)
    assert [f.name for f in tmp_path.iterdir()] == ["basis.npz"]
    back = warm.load(p)
    same_stored(st, back)
    check_fit(a, a.sv.lp, back)
    f, g = warm.fit(st, a.sv.lp), warm.fit(back, a.sv.lp)
    assert f.col_status.tobytes() == g.col_status.tobytes() and f.row_status.tobytes() == g.row_status.tobytes()
    b = start(name, back)
    assert b.sv.sol.simplex_iterations == 0 and b.record["source_case_id"] == f"{name} é"


def test_w8_round_trip_of_odd_families(tmp_path):
    lp = hand_lp(TARGET, TARGET_ROWS)
    st = stored_as({"v[2025]": (("resource", "year", "t"), (("a b", "é,;", "x" * 300), (2025, 2030), (1,)), [0, 1, 2, 3, 4, 1]),
                    "none": (("t",), ((),), [])}, SRC_ROWS, lp)
    warm.save(tmp_path / "basis.npz", st)
    same_stored(st, warm.load(tmp_path / "basis.npz"))


@pytest.mark.parametrize("name", ["T1", "T9b", "T9d", "T7b", "pjm5bus"])
def test_store_keeps_label_ids_and_highs_codes(name, cold):
    """Item 1, against the HiGHS basis read directly: every element, under its label and index tuple."""
    a = cold(name)
    st = basis_of(a, "id")
    assert st.source_case_id == "id"
    for fams, blocks_, side in zip((st.cols, st.rows), (a.sv.lp.cols, a.sv.lp.rows), codes(a.sv.sol.basis)):
        assert {n for n, b in blocks_.items() if b.size} <= set(fams) <= set(blocks_)
        for n, b in blocks_.items():
            if not b.size:
                continue
            f = fams[n]
            assert tuple(f.dims) == tuple(b.dims) and tuple(map(tuple, f.ids)) == tuple(map(tuple, b.ids)) and f.status.dtype == np.int8
            if type(b) is Block:
                np.testing.assert_array_equal(f.status, side[b.at(b.flats())], err_msg=n)
    assert (codes(a.sv.sol.basis)[0] == BASIC).any() and (codes(a.sv.sol.basis)[0] == LOWER).any()


# ================================================================ an adapter without a basis route
def test_scipy_adapter_ignores_the_basis_and_says_so(cold, tmp_path):
    a = cold("T9b")
    st = basis_of(a, "me")
    sol = make_solver({"name": "scipy"}, warm=st).solve(a.sv.lp)
    assert sol.optimal and sol.objective == rel(a.sv.sol.objective)
    assert set(sol.warm) == KEYS and sol.warm["fallback"] == "adapter" and sol.warm["used"] is False
    cd = g9.write(g9.spec("T9b"), tmp_path / "case")
    cfg = yaml.safe_load((cd / "case.yaml").read_text())
    cfg["solver"] = {"name": "scipy"}
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    plain, b = Run(cd, tmp_path / "a"), Run(cd, tmp_path / "b", st)
    assert b.json["warm_start"]["fallback"] == "adapter" and "warm_start" not in plain.json
    assert b.sv.z_total == plain.sv.z_total == rel(t94.EXPECT["T9b"]["z"]) and b.status == plain.status


# ================================================================ item 7 on larger LPs
def test_genx_3zone_self_and_hostile(cold, start):
    """22k rows, 24k columns, builds and storage: self-start, random statuses, ids permuted."""
    a = cold("genx_3zone")
    st = basis_of(a)
    b = start("genx_3zone", st)
    assert_used(b.record, a.sv.lp.n_cols, a.sv.lp.n_rows)
    assert b.sv.sol.simplex_iterations == 0 < a.sv.sol.simplex_iterations
    assert_identical_results(a, b)
    check_fit(a, a.sv.lp, st)
    c = start("genx_3zone", permuted_ids(st, 0))
    assert set(c.record) == KEYS
    assert_identical_results(a, c)


@pytest.mark.ci
def test_rts_expansion_reserves_on_from_off(tmp_path):
    """The judged use at 4 periods: rts_gmlc_x_lcstor_1z_res, S1 from its reserves-off twin (builds, pools, linked storage)."""
    import gate5b_run
    import res_run
    sw = {"ts.mode": "clustered", "ts.n_periods": 4}
    on = gate5b_run.stage_case("rts_gmlc_x_lcstor_1z_res", "case", sw | res_run.switches_for("S1", "O2", "case"), {}, tmp_path / "on", None)
    off = gate5b_run.stage_case("rts_gmlc_x_lcstor_1z_res", "case", sw | {"reserves.enabled": "off"}, {}, tmp_path / "off", None)
    res_run.switch_reserves_off(off)
    src, a = Run(off, tmp_path / "o"), Run(on, tmp_path / "a")
    col_hit, row_hit = check_fit(src, a.sv.lp)
    b = Run(on, tmp_path / "b", basis_of(src, "off"))
    assert_used(b.record, a.sv.lp.n_cols, a.sv.lp.n_rows)
    assert col_hit.mean() > 0.5 and row_hit.mean() > 0.5
    warm_it, cold_it = b.record["simplex_iterations"], a.sv.sol.simplex_iterations
    print(f"simplex iterations: warm {warm_it}, cold {cold_it}")
    assert warm_it < cold_it / 2, f"warm {warm_it}, cold {cold_it}"                 # effectiveness, in iterations, not seconds
    assert_identical_results(a, b)


# ================================================================ item 8: the runner
def cli(out: Path, case_id: str, set_: str, *flags) -> tuple[dict, str]:
    r = subprocess.run([sys.executable, str(REPO / "scripts" / "g9" / "res_run.py"), "run", case_id, set_, "na", "--out", str(out),
                        "--jobs", "1", *flags], capture_output=True, text=True, cwd=REPO, timeout=300)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return json.loads((out / "summary.json").read_text()), r.stdout


@pytest.fixture(scope="module")
def runner(tmp_path_factory):
    root = tmp_path_factory.mktemp("runner")
    return root, cli(root / "off", "T9b", "off"), cli(root / "on", "T9b", "case")


def test_runner_writes_and_reads_the_basis(runner):
    root, (off, _), (on, _) = runner
    for d, s in (("off", off), ("on", on)):
        assert warm.load(root / d / "basis.npz").cols and "warm_start" not in {k for k, v in s.items() if v}
    s, log = cli(root / "warm", "T9b", "case", "--warm-from", str(root / "off"))
    assert_used(s["warm_start"])
    assert 0 < s["warm_start"]["cols_matched"] < s["warm_start"]["cols"]
    assert s["z_total_usd_yr"] == rel(t94.EXPECT["T9b"]["z"]) == rel(on["z_total_usd_yr"])
    assert s["health_counts"] == on["health_counts"] and "warm" in log
    assert (root / "warm" / "basis.npz").exists()


@pytest.mark.parametrize("fault", [pytest.param("missing", marks=pytest.mark.ci), pytest.param("empty", marks=pytest.mark.ci), "garbage", "truncated", "foreign", "short"])
def test_runner_falls_back_on_an_unreadable_file(fault, runner):
    root, _, (on, _) = runner
    src = root / f"src_{fault}"
    src.mkdir()
    good = (root / "off" / "basis.npz").read_bytes()
    if fault == "foreign":
        np.savez(src / "basis.npz", x=np.arange(3))                                # a readable npz that is no stored basis
    elif fault == "short":                                                         # every status array loses its last element
        with np.load(root / "off" / "basis.npz") as z:
            arrays = {k: z[k] for k in z.files}
        cut = {k: v[:-1] if v.dtype == np.int8 else v for k, v in arrays.items()}
        assert any(len(cut[k]) < len(arrays[k]) for k in cut if arrays[k].ndim), "vacuous: no status array found"
        np.savez(src / "basis.npz", **cut)
    elif fault != "missing":
        (src / "basis.npz").write_bytes({"empty": b"", "garbage": b"not a basis" * 50, "truncated": good[:len(good) // 2]}[fault])
    s, _ = cli(root / f"run_{fault}", "T9b", "case", "--warm-from", str(src))
    assert set(s["warm_start"]) == KEYS and s["warm_start"]["used"] is False and s["warm_start"]["fallback"]
    assert s["warm_start"]["source_case_id"] is None
    assert s["z_total_usd_yr"] == rel(on["z_total_usd_yr"]) and s["health_counts"] == on["health_counts"]
