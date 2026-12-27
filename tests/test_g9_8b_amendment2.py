"""Verifier tests, G9-8b: F-0.10 amendment 2 (formulation 7.3.16, 10 T9k-T9n; data-schema 1.1, 3.3, 5, 6 rule 16; benchmarks 6.1).
Written from the spec only. Case files, own partition and own reference LP (plain highspy): tests/g9_8b_toys.py.

  A  pooling of identical resources        B  graded tie-break cost        C  ramp limits as column bounds
  E  mutations M43-M46                     G  golden cases with pooling on and off, and with every resource split in twins
Product interface used: `capex.data.load_case`, `capex.run.{solve_case, run_case}`, LP block names and frames, output files.
`SPEC-GAP` marks a place where the text leaves a choice; the test takes the most literal reading.
"""
from __future__ import annotations

import dataclasses
import hashlib
import json
import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

import g9_8b_toys as toys
import g9_toys as g9

REPO, CASES = toys.REPO, toys.REPO / "cases"
Z_REL, ABS, TOL_PI = 1e-9, 1e-6, 0.01
H, HB = 8760.0, 2920.0                                       # h/yr of the whole toy period and of one of its three blocks
ALL = list(toys.SPECS)
WITH_POOL = [n for n in ALL if any("__x" in p for p in toys.partition(toys.spec(n)))]
WITH_RES = [n for n in ALL if toys.reserves_on(toys.spec(n))]
EPS = {"reserves__tiebreak_eps": 0.01}
rel = lambda v, r=Z_REL, a=None: pytest.approx(v, rel=r, abs=a)
near = lambda v, a=ABS: pytest.approx(v, abs=a)


# ================================================================ harness
class Run:
    def __init__(self, cd: Path, out: Path):
        from capex.run import run_case
        self.sv, self.report, _ = run_case(cd, out)
        self.out, self.cd = out, cd

    def csv(self, name):
        return pd.read_csv(self.out / f"{name}.csv")

    def has(self, name):
        return (self.out / name).exists()

    def check(self, check_id):
        h = self.csv("health")
        s = h[h.check_id == check_id]
        assert len(s) == 1, f"health row {check_id}: {len(s)}"
        return s.iloc[0]

    def checks(self):
        return set(self.csv("health").check_id)

    def failing(self):
        h = self.csv("health")
        return sorted(h.loc[h.status == "fail", "check_id"])

    def total(self, component="total"):
        o = self.csv("objective")
        return float(o.loc[o.component == component, "pv_usd" if "pv_usd" in o else "value_usd_yr"].sum())     # PV under `multi`

    def rents(self):
        return self.csv("rents").set_index("resource_id")

    def by_load(self, table, period="period_id"):
        z = self.csv("zone_hourly")
        t = self.csv(table).rename(columns={period: "period"})
        return t.merge(z[z.zone == "A"][["period", "t", "demand_mw"]], on=["period", "t"], how="left")


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    """run(name, switch=value, ...): outputs of a toy with some switches changed; solved once per module."""
    cache = {}

    def get(name, **switches):
        key = (name, tuple(sorted(switches.items())))
        if key not in cache:
            root = tmp_path_factory.mktemp(name)
            s = toys.spec(name, **switches)
            cd = CASES / name if name in toys.COMMITTED and not switches else toys.write(s, root / "case", case_id=name)
            cache[key] = Run(cd, root / "out")
        return cache[key]
    return get


def solve(cd: Path):
    from capex.data import load_case
    from capex.run import solve_case
    return solve_case(load_case(cd))


def lp_ids(sv) -> list[str]:
    """Resource ids of the LP: thermal/VRE of `x`, storage of `xP`, one entry per resource."""
    return [r for b in ("x", "xP") if sv.lp.cols[b].size for r in dict.fromkeys(sv.lp.cols[b].frame().resource)]


def named(sv, rows: bool) -> dict:
    """Unscaled primal (columns) or duals (rows) of the product, under the names of the reference LP."""
    blocks_, values = (sv.lp.rows, sv.y) if rows else (sv.lp.cols, sv.x)
    out = {}
    for label, b in blocks_.items():
        if not b.size:
            continue
        v = values[b.at(b.flats())]                            # `res_head` shares the row positions of `gen_max` (7.3.5)
        for rec, val in zip(b.frame().to_dict("records"), v):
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


def positions(blocks_: dict, prefix: str) -> np.ndarray:
    hit = sorted((b for n, b in blocks_.items() if n == prefix or n.startswith(prefix + "[")), key=lambda b: b.offset)
    return np.concatenate([np.arange(b.offset, b.offset + b.size) for b in hit]) if hit else np.arange(0)


def n_rows(sv, label) -> int:
    return len(positions(sv.lp.rows, label))


def dispatch(r: Run, rid: str, load: float, col="g_mw") -> np.ndarray:
    d = r.by_load("dispatch", "period")
    v = d[(d.resource == rid) & np.isclose(d.demand_mw, load)][col].to_numpy()
    assert len(v), (rid, load)
    return v


def hourly(r: Run, load: float, table="zone_hourly", col="lmp_usd_mwh", **where) -> np.ndarray:
    t = r.csv(table) if table == "zone_hourly" else r.by_load(table, "period")
    for c, v in where.items():
        t = t[t[c] == v]
    v = t[np.isclose(t.demand_mw, load)][col].to_numpy()
    assert len(v), (table, load)
    return v


def award(r: Run, rid: str, load: float) -> np.ndarray:
    """Awards of a resource in the hours of a load level (rows below 1e-6 are not written: count them as 0)."""
    z = r.csv("zone_hourly")
    a = r.csv("reserve_awards")
    a = a[a.resource_id == rid]
    m = z[np.isclose(z.demand_mw, load)].merge(a, on=["period", "t"], how="left")
    return m.award_mw.fillna(0).to_numpy()


def unique_hours(t: pd.DataFrame) -> pd.Series:
    """No interval in the price-setter table (blank bounds, or both equal to the price)."""
    return t.price_lo.isna() | ((t.price_hi - t.price_lo).abs() <= 1e-9)


VERSION_LINE = re.compile(r"(?i)run_id|run id|fingerprint|formulation|pool\.identical|git")


def same_outputs(a: Path, b: Path, skip=()):
    """Canonical outputs equal byte for byte (run.json is not canonical; id, fingerprint and version lines masked)."""
    fa, fb = (sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file() and p.name not in ("run.json", "components.json"))
              for d in (a, b))
    assert fa == fb
    for f in fa:
        if f in skip:
            continue
        x, y = ((d / f).read_text() for d in (a, b))
        if f.endswith(".md"):
            x, y = ("\n".join(l for l in t.splitlines() if not VERSION_LINE.search(l)) for t in (x, y))
        assert x == y, f


def lp_hash(lp) -> str:
    """Hash of matrix, costs and bounds, mantissas rounded to 11 decimals."""
    h, a = hashlib.sha256(), lp.a.tocsr().copy()
    a.sum_duplicates()
    a.sort_indices()
    h.update(np.asarray(a.shape, "<i8").tobytes() + a.indptr.astype("<i8").tobytes() + a.indices.astype("<i8").tobytes())
    for v in (a.data, lp.c, lp.row_lo, lp.row_hi, lp.col_lo, lp.col_hi):
        m, e = np.frexp(np.asarray(v, float))
        h.update((np.round(m, 11) + 0.0).astype("<f8").tobytes() + np.asarray(e, "<i8").tobytes())
    return h.hexdigest()[:20]


def assert_same_lp(a, b):
    assert a.a.shape == b.a.shape and (a.a != b.a).nnz == 0
    for f in ("c", "row_lo", "row_hi", "col_lo", "col_hi"):
        assert np.array_equal(getattr(a, f), getattr(b, f)), f
    assert list(a.rows) == list(b.rows) and list(a.cols) == list(b.cols)


def edit_yaml(cd: Path, fn) -> Path:
    cfg = yaml.safe_load((cd / "case.yaml").read_text())
    cfg["switches"] = cfg.get("switches") or {}
    fn(cfg)
    for spec_ in cfg["tables"].values():
        spec_["sha256"] = hashlib.sha256((cd / spec_["file"]).read_bytes()).hexdigest()
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cd


def old_toy(name: str, cd: Path, **switches) -> Path:
    """A T9a-T9j toy (tests/g9_toys.py) with the given switches written explicitly."""
    g9.write(g9.spec(name), cd)
    return edit_yaml(cd, lambda c: c["switches"].update({k.replace("__", "."): v for k, v in switches.items()}))


# ================================================================ files and the verifier's own numbers (no product code)
@pytest.mark.parametrize("name", toys.COMMITTED)
def test_committed_case_equals_generator(name):
    want = toys.render(name)
    assert sorted(p.name for p in (CASES / name).iterdir()) == sorted(want)
    for f, b in want.items():
        assert (CASES / name / f).read_bytes() == b, f
    for f in ("resources.csv", "zones.csv", "finance.csv", "load_meta.csv"):
        df = pd.read_csv(CASES / name / f)
        assert set(toys.PROV_COLS.split(",")) <= set(df.columns) and (df.method == "assumed").all() and (df.confidence == "low").all()
    sw = yaml.safe_load((CASES / name / "case.yaml").read_text())["switches"]
    assert "pool.identical" not in sw and "reserves.ramp_form" not in sw                     # defaults
    assert sw.get("reserves.tiebreak_eps") == {"T9l": 0, "T9n": 0}.get(name)


def by_block(v, n=24):
    v = np.asarray(v).reshape(-1, n)
    assert np.ptp(v, axis=1) == near(0)
    return v[:, 0].tolist()


def test_reference_t9k():
    s = toys.spec("T9k")
    assert toys.partition(s) == {"a1__x3": ["a1", "a2", "a3"], "a4": ["a4"], "b": ["b"]}
    for r in (toys.solve(s), toys.solve(toys.pooled(s))):
        assert r.z == rel(63_951_504) and by_block(r.price()) == near([20, 20.01, 50])
    assert by_block(r.prim("g", "a1__x3")) == near([250, 300, 300])
    assert by_block(r.prim("g", "a4")) == near([0, 20, 100]) and by_block(r.prim("g", "b")) == near([0, 0, 50])


def test_reference_t9l():
    s = toys.spec("T9l")
    for case, eps0, z, lam in ((s, 0, 34_164_000, 30), (toys.pooled(s), 0, 34_164_000, 30),
                               (toys.pooled(s), 0.01, 34_166_628, 30.01), (s, 0.01, 34_166_628, 30.01)):
        r = toys.solve(case, eps0=eps0)
        assert r.z == rel(z) and r.price() == near(50) and r.lam() == near(lam) and r.ztb() == rel(z - 34_164_000, a=1e-6)
    assert r.eps == {("a1", "spin"): near(0.01), ("a2", "spin"): near(0.0125)}
    assert r.prim("res_q", ("a1", "spin")) == near(30)


def test_reference_t9m():
    s = toys.spec("T9m")
    r = toys.solve(s)
    assert list(r.eps.values()) == near([0.01, 0.035 / 3, 0.04 / 3], 1e-12)
    assert r.z == rel(76_971_200 + 2579 + 1 / 3) and r.ztb() == rel(2579 + 1 / 3) and r.btb() == rel(1362 + 2 / 3)
    assert by_block(r.price()) == near([22, 24, 874 - 0.04 / 3]) and by_block(r.lam()) == near([0.035 / 3, 0.04 / 3, 850])
    zero = toys.solve(s, eps0=0)
    assert zero.z == rel(76_971_200) and by_block(zero.price()) == near([22, 24, 874]) and by_block(zero.lam()) == near([0, 0, 850])
    assert toys.solve(s, uniform=True).z == rel(76_973_244)                                   # M45


def three_hour(name):
    """The toy with one hour per load block (same h/yr): small enough for optimal-face probes."""
    s = toys.spec(name)
    p, w, loads = s["periods"][0]
    s["periods"] = [(p, w * 24, loads[::24])]
    return s


def test_reference_t9m_awards_non_unique_at_zero_and_unique_with_grades():
    q = lambda r, c, i: r.cols[("res_q", (c, "spin"), r.hours()[i])]
    want = {("c2", 0): {"zero": (0, 50), "uniform": (0, 30), "graded": (30, 30)},
            ("c3", 0): {"zero": (0, 100), "uniform": (0, 30), "graded": (0, 0)},
            ("c3", 1): {"zero": (30, 50), "uniform": (30, 30), "graded": (30, 30)},
            ("c3", 2): {"zero": (10, 10), "uniform": (10, 10), "graded": (10, 10)}}
    for mode, kw in (("zero", dict(eps0=0)), ("uniform", dict(uniform=True)), ("graded", {})):
        r = toys.RefLP(three_hour("T9m"), **kw)
        for (c, i), exp in want.items():
            assert r.face_range([(q(r, c, i), 1.0)]) == near(exp[mode], 1e-4), (mode, c, i)
        total = r.face_range([(q(r, c, 0), 1.0) for c in ("c1", "c2", "c3")])
        assert total[0] == near(30, 1e-4) and (total[1] > 30 + 1) == (mode == "zero")


def test_reference_t9n():
    s = toys.spec("T9n")
    for case, form in ((s, "bound"), (s, "row"), (toys.pooled(s), "bound"), (toys.pooled(s), "row")):
        r = toys.solve(case, ramp_form=form)
        assert r.z == rel(113_880_000) and r.price() == near(20) and r.lam() == near(1000)
        assert sum(r.prim("res_q", p) for p in r.eps) == near(20)
        for i, k in r.eps:
            assert r.ramp_rent(i, k) == near(1000)
        assert (("res_ramp", (i, "spin"), r.hours()[0]) in r.rows) == (form == "row")


def test_reference_mutant_values():
    k = toys.spec("T9k")
    p = toys.pooled(k)
    p["resources"][0]["k0_mw"] = 100
    assert toys.solve(p).z == rel(5_035_548_760)                                              # M44
    k["resources"][3]["mc_override_usd_mwh"] = 20
    m43 = toys.solve(k)
    assert m43.z == rel(63_948_000) and by_block(m43.price()) == near([20, 20, 50])           # M43
    m46 = toys.solve(toys.pooled(toys.spec("T9n")), ramp_k0={"a1__x2": 100})
    assert m46.z == rel(201_480_000) and m46.prim("res_q", ("a1__x2", "spin")) == near(10)    # M46


@pytest.mark.parametrize("name", ALL)
def test_reference_pooling_and_ramp_form_do_not_move_the_optimum(name):
    s = toys.spec(name)
    base = toys.solve(s, eps0=0)
    assert toys.solve(toys.pooled(s), eps0=0).z == rel(base.z)
    assert toys.solve(s, eps0=0, ramp_form="row").z == rel(base.z)


# ================================================================ A. pooling
@pytest.mark.parametrize("name", ALL)
def test_pool_ids_and_z(name, run):
    """Classes, ids, order (A.2, A.6) and Z against the reference LP of the same resource list."""
    s, r = toys.spec(name), run(name)
    part = toys.partition(s)
    assert sorted(lp_ids(r.sv)) == sorted(part)
    kinds = {r_["resource_id"]: r_["type"] for r_ in toys.pooled(s)["resources"]}
    gens = [p for p in part if kinds[p] != "ST"]
    assert [i for i in lp_ids(r.sv) if i in gens] == gens                                     # first member's position
    ref = toys.solve(toys.pooled(s))
    assert r.sv.z_total == rel(ref.z)
    assert r.total() == rel(ref.z)
    assert r.failing() == []


@pytest.mark.parametrize("name", ALL)
def test_pool_traces_only_with_a_pool(name, run):
    s, r = toys.spec(name), run(name)
    part = toys.partition(s)
    pools = {p: m for p, m in part.items() if len(m) > 1}
    info = json.loads((r.out / "run.json").read_text())["pool"]                               # every F-0.10 run
    assert info["switch"] == "on"
    assert (info["resources_in"], info["resources_lp"]) == (len(s["resources"]), len(part))
    if toys.reserves_on(s):
        elig = {i for i, _ in toys.pairs(s)}
        assert (info["providers_in"], info["providers_lp"]) == (len(elig), sum(m[0] in elig for m in part.values()))
    text = (r.out / "assumptions.md").read_text()
    assert bool(re.search(r"(?m)^#+ .*Pools", text)) == bool(pools)
    assert ("pool.identity" in r.checks()) == bool(pools) == r.has("pool_members.csv")
    if not pools:
        return
    row = r.check("pool.identity")
    assert row.status == "pass" and row.family == "pool" and row.value == 0
    t = r.csv("pool_members")
    assert list(zip(t.pool_id, t.resource_id)) == [(p, m) for p, ms in pools.items() for m in ms]
    by = {x["resource_id"]: x for x in s["resources"]}
    for rec in t.to_dict("records"):
        x, n = by[rec["resource_id"]], len(pools[rec["pool_id"]])
        assert re.fullmatch(rf"{pools[rec['pool_id']][0]}__x{n}", rec["pool_id"]) and rec["pool_id"] in text
        assert rec["n_members"] == n and rec["share"] == rel(1 / n)
        assert (rec["zone"], rec["tech"], rec["status"]) == (x["zone"], x["tech"], x["status"])
        for c in toys.SUMMED:
            if x.get(c) not in (None, ""):
                assert float(rec[c]) == float(x[c]), c
    assert all(m in text for ms in pools.values() for m in ms)


@pytest.mark.parametrize("name", WITH_POOL)
def test_outputs_carry_pool_ids_and_summed_capacity(name, run):
    s, r = toys.spec(name), run(name)
    pools = {p: m for p, m in toys.partition(s).items() if len(m) > 1}
    members = {m for ms in pools.values() for m in ms}
    for f in sorted(r.out.glob("*.csv")):
        if f.name == "pool_members.csv":
            continue
        t = pd.read_csv(f, dtype=str, keep_default_na=False) if f.stat().st_size > 1 else pd.DataFrame()
        for c in t:
            if c == "setter_tech" or c == "tech":
                continue
            cells = {x.split(":")[0] for v in set(t[c]) for x in v.split(",")}
            assert not cells & members, f"{f.name}.{c}: member ids {cells & members}"
    pooled_ = {x["resource_id"]: x for x in toys.pooled(s)["resources"]}
    cap = r.csv("capacity_by_year" if "years" in s else "capacity")
    for p in pools:
        assert p in set(r.csv("dispatch").resource) and p in set(r.csv("rents").resource_id)
        if "years" in s:
            mine = cap[cap.resource_id == p].sort_values("year")
            assert mine.existing.tolist() == toys.pooled(s)["k0_by_year"][p]
            echo = r.csv("existing_by_year")
            assert echo[echo.resource_id == p].sort_values("year").k0_mw.tolist() == toys.pooled(s)["k0_by_year"][p]
        else:
            row = cap[cap.resource_id == p].iloc[0]
            assert row.existing_mw == rel(float(pooled_[p]["k0_mw"]), a=0)
            if pooled_[p]["type"] == "ST":
                assert row.existing_mwh == rel(float(pooled_[p]["e0_mwh"]), a=0)


@pytest.mark.parametrize("name", WITH_POOL)
def test_pool_on_equals_off(name, run):
    """A.7: Z rel 1e-9; energy and reserve prices equal within tol_pi wherever unique in both runs (eps0 = 0)."""
    on, off = run(name), run(name, pool__identical="off")
    assert sorted(lp_ids(off.sv)) == sorted(x["resource_id"] for x in toys.spec(name)["resources"])
    assert on.sv.z_total == rel(off.sv.z_total) and off.failing() == []
    assert not off.has("pool_members.csv") and "pool.identity" not in off.checks()
    assert json.loads((off.out / "run.json").read_text())["pool"]["switch"] == "off"
    for table in ("price_setter", "reserve_price_setter"):
        if table == "reserve_price_setter" and name not in WITH_RES:
            continue
        a, b = on.csv(table), off.csv(table)
        assert len(a) == len(b)
        both = (unique_hours(a) & unique_hours(b)).to_numpy()
        assert both.any(), "vacuous: no hour with a unique price"
        assert a.price.to_numpy()[both] == near(b.price.to_numpy()[both], TOL_PI), table


@pytest.mark.parametrize("name,form", [(n, f) for n in WITH_POOL for f in (("bound", "row") if n in WITH_RES else (None,))])
def test_pro_rata_certificate_in_the_unpooled_lp(name, form, run):
    """A.4, A.7 (c): pooled primal expanded pro rata and pooled duals copied to the members, checked in the reference LP of
    the UNPOOLED case: feasible, dual feasible, both objectives equal to Z. No vertex is compared."""
    s = toys.spec(name)
    if form is None:                                           # reserves off: the switch does not exist
        r = run(name)
    else:
        s["switches"]["reserves.ramp_form"] = form
        r = run(name, reserves__ramp_form=form)
    part = toys.partition(s)

    def expand(values, share):
        out = {}
        for (label, i, h), v in values.items():
            rid = i[0] if label in ("res_q", "res_ramp") else i
            if label in ("bal", "use", "res_req", "res_short") or rid not in part:
                out[(label, i, h)] = v
                continue
            for m in part[rid]:
                out[(label, (m, i[1]) if isinstance(i, tuple) else m, h)] = v / len(part[rid]) if share else v
        return out
    cert = toys.RefLP(s).certificate(expand(named(r.sv, False), True), expand(named(r.sv, True), False))
    assert cert["primal"] <= 1e-9 and cert["dual"] <= 1e-9, cert
    assert cert["z_primal"] == rel(r.sv.z_total) and cert["z_dual"] == rel(r.sv.z_total), cert


NO_POOL = ["T9m", "multi"]


@pytest.mark.parametrize("name", NO_POOL + ["T9a", "T9c", "T9d", "T9e", "T9i"])
def test_no_pool_means_byte_identity(name, run, tmp_path):
    """A.7, first bullet: no identical pair => LP and canonical outputs of `on`, `off` and absent are the same bytes."""
    if name in NO_POOL:
        a, b = run(name, pool__identical="on"), run(name, pool__identical="off")
        same_outputs(run(name).out, a.out)
    else:
        a, b = (Run(old_toy(name, tmp_path / v / "c", reserves__tiebreak_eps=0, pool__identical=v), tmp_path / v / "o")
                for v in ("on", "off"))
    assert_same_lp(a.sv.lp, b.sv.lp)
    same_outputs(a.out, b.out)


@pytest.mark.parametrize("value,pooled_", [("on", True), (True, True), ("off", False), (False, False)])
def test_pool_switch_values(value, pooled_, tmp_path):
    ids = lp_ids(solve(toys.write(toys.spec("T9k", pool__identical=value), tmp_path / "c")))
    assert ("a1__x3" in ids) == pooled_ and len(ids) == (3 if pooled_ else 5)


# ---------------------------------------------------------------- closed forms of section 10
def test_t9k_values(run):
    r = run("T9k")
    assert r.sv.z_total == rel(63_951_504)
    for d, (pi, g, setter) in {250: (20, (250, 0, 0), "a1__x3"), 320: (20.01, (300, 20, 0), "a4"), 450: (50, (300, 100, 50), "b")}.items():
        assert hourly(r, d) == near(pi)
        for rid, v in zip(("a1__x3", "a4", "b"), g):
            assert dispatch(r, rid, d) == near(v)
        ps = r.by_load("price_setter")
        ps = ps[np.isclose(ps.demand_mw, d)]
        assert set(ps.primary_class) == {"MARGINAL_UNIT"} and set(ps.setter_ids) == {setter}
        assert set(ps.setter_tech) == {"b" if setter == "b" else "a"}
    t = r.rents()
    assert t.loc["a1__x3"].rent_cap_usd_mw_yr == rel(87_629.2) and t.loc["a4"].rent_cap_usd_mw_yr == rel(87_570.8)
    assert t.loc["a1__x3"].profit == rel(26_288_760)
    m = r.csv("pool_members")
    assert m.share.to_numpy() * t.loc["a1__x3"].profit == pytest.approx([8_762_920] * 3, rel=1e-9)


def test_t9l_values(run):
    r = run("T9l")
    assert r.sv.z_total == rel(34_164_000)
    assert dispatch(r, "a1__x2", 180) == near(170) and dispatch(r, "b", 180) == near(10) and award(r, "a1__x2", 180) == near(30)
    assert hourly(r, 180) == near(50)
    ps = r.csv("reserve_price_setter")
    assert ps.price.to_numpy() == near(30) and set(ps["class"]) == {"OPP_COST"} and set(ps.basis) == {"energy"}
    assert set(ps.setter_ids) == {"a1__x2"}
    t = r.rents().loc["a1__x2"]
    assert t.rent_cap_usd_mw_yr == rel(262_800) and t.reserve_rev == rel(7_884_000)


@pytest.mark.parametrize("pool", ["on", "off"])
def test_t9l_default_eps(pool, run):
    r = run("T9l", pool__identical=pool, **EPS)
    assert r.failing() == []
    assert r.total() == rel(34_166_628) and r.total("reserve_tiebreak") == rel(2628)
    assert hourly(r, 180) == near(50) and hourly(r, 180, "reserve_prices", "price_usd_mwh") == near(30.01)
    if pool == "on":
        assert award(r, "a1__x2", 180) == near(30)
        t = r.rents().loc["a1__x2"]
        assert t.reserve_tiebreak_cost == rel(2628) and t.reserve_rev == rel(30.01 * 30 * H)   # the payment, not net
        assert t.rent_cap_usd_mw_yr == rel(262_800)
        ps = r.csv("reserve_price_setter")
        assert set(ps["class"]) == {"OPP_COST"} and set(ps.setter_ids) == {"a1__x2"}
        assert ps.setter_cost.to_numpy() == near(30.01)                                        # eps moved to the right side
    else:
        assert award(r, "a1", 180) == near(30) and award(r, "a2", 180) == near(0)


# ---------------------------------------------------------------- identity key (A.2)
def two(kind="th", **diff):
    """Two resources equal in everything, the second with some columns changed, plus a dear unit; load 90 flat."""
    base = {"th": lambda i: toys.th(i, 20, tech="u"), "cand": lambda i: toys.cand(i, 20, 50_000, 80, "u"),
            "sto": lambda i: toys.sto(i, 10, 30, "u"),
            "stoc": lambda i: dict(toys.sto(i, 0, 0, "u"), status="candidate", xmax_mw=8, xmax_mwh=40,
                                   cfix_override_usd_mw_yr=10_000, cfix_e_override_usd_mwh_yr=1000)}[kind]
    a, b = base("u1"), base("u2")
    for c, v in diff.items():
        va, vb = v if isinstance(v, tuple) else (None, v)
        if va is not None:
            a[c] = va
        elif c not in a:
            a[c] = None
        b[c] = vb
    return dict(desc="identity key", periods=toys.blocks([90, 60, 120], 24), resources=[a, b, toys.th("z", 70, 300)], switches={})


def ids_of(s, tmp_path, version="F-0.10", post=None):
    cd = toys.write(s, tmp_path / "c", version)
    if post:
        post(cd)
    return lp_ids(solve(cd))


DIFFERS = {
    "tech": ("th", dict(tech="other")), "k0_mw": ("th", dict(k0_mw=100.000001)), "mc": ("th", dict(mc_override_usd_mwh=20.000001)),
    "vom": ("th", dict(vom_usd_mwh=(1.0, 2.0))), "heat_rate": ("th", dict(heat_rate_mmbtu_mwh=(9.0, 9.5))),
    "fom": ("th", dict(fom_usd_mw_yr=(100.0, 101.0))), 
    "elcc_class": ("th", dict(elcc_class=("p", "q"))), "fuel": ("th", dict(fuel=("gas", "coal"))),
    "xmax_mw": ("cand", dict(xmax_mw=81)), "cfix": ("cand", dict(cfix_override_usd_mw_yr=50_001)),
    "capex": ("cand", dict(capex_usd_mw=(1.0, 2.0))), "life_yr": ("cand", dict(life_yr=(20, 21))),
    "tech_life_yr": ("cand", dict(tech_life_yr=(20, 21))), "finance_class": ("cand", dict(finance_class=("toy_simple", "toy_other"))),
    "status": ("th", dict(status="candidate", k0_mw=0, xmax_mw=100, cfix_override_usd_mw_yr=50_000)),
    "e0_mwh": ("sto", dict(e0_mwh=31)), "eta_c": ("sto", dict(eta_c_frac=0.91)), "eta_d": ("sto", dict(eta_d_frac=0.91)),
    "selfdis": ("sto", dict(selfdis_frac_h=0.001)), "sto_vom": ("sto", dict(vom_usd_mwh=0.5)),
    "fom_e": ("sto", dict(fom_usd_mwh_yr=(1.0, 2.0))),
    "xmax_mwh": ("stoc", dict(xmax_mwh=41)), "cfix_e": ("stoc", dict(cfix_e_override_usd_mwh_yr=1001)),
    "dur_min": ("stoc", dict(dur_min_h=(1.0, 2.0))), "dur_max": ("stoc", dict(dur_max_h=(9.0, 10.0))),
}


@pytest.mark.parametrize("kind", ["th", "cand", "sto", "stoc"])
def test_identity_control_pools(kind, tmp_path):
    assert "u1__x2" in ids_of(two(kind), tmp_path)


@pytest.mark.parametrize("col", sorted(DIFFERS))
def test_static_column_difference_blocks_pooling(col, tmp_path):
    kind, diff = DIFFERS[col]
    ids = ids_of(two(kind, **diff), tmp_path)
    assert {"u1", "u2"} <= set(ids) and not any("__x" in i for i in ids)


def test_dollar_year_is_in_the_key(tmp_path):
    """Two years with the same index: the costs are equal, the key values are not (every column of resources.csv)."""
    def deflator(cd):
        d = pd.read_csv(REPO / "data" / "common" / "deflator.csv")
        pd.concat([d, d.assign(year=2023)]).sort_values("year").to_csv(cd / "deflator.csv", index=False)
        edit_yaml(cd, lambda c: c["tables"]["deflator"].update(file="deflator.csv"))
    assert "u1__x2" in ids_of(two("th"), tmp_path / "same", post=deflator)
    assert {"u1", "u2"} <= set(ids_of(two("th", dollar_year=2023), tmp_path / "differs", post=deflator))


SAME = {"number_format": dict(k0_mw="100.0"), "provenance": dict(_prov=(toys.PROV, toys.PROV.replace(",low", ",medium").replace("2026-12-26", "2026-12-20"))),
        "x_column": dict(x_note=("left", "right")), "both_blank": dict(vom_usd_mwh=None)}


@pytest.mark.parametrize("what", sorted(SAME))
def test_differences_outside_the_key_do_not_block_pooling(what, tmp_path):
    assert "u1__x2" in ids_of(two("th", **SAME[what]), tmp_path)


@pytest.mark.parametrize("change", [None, "zone"])
def test_zone_is_in_the_key(change, tmp_path):
    s = two("th", **({"zone": "B"} if change else {}))
    s["zones"] = {"A": 1.0, "B": 0.5}
    s["resources"].append(dict(toys.th("zb", 70, 300), zone="B"))
    assert ("u1__x2" in ids_of(s, tmp_path)) == (change is None)


@pytest.mark.parametrize("at", [None, 0, 71])
def test_availability_series_is_in_the_key(at, tmp_path):
    s = toys.spec("vre_res")
    if at is not None:
        s["avail"]["v2"][at] += 1e-6
    ids = ids_of(s, tmp_path)
    assert ("v1__x2" in ids) == (at is None)


@pytest.mark.parametrize("reserves", ["on", "off"])
@pytest.mark.parametrize("change", ["ramp", "eligible"])
def test_reserve_data_is_in_the_key_only_with_reserves_on(change, reserves, tmp_path):
    """A.2 item 4 and `A table of a block that is off is not read and is not in the key`."""
    s = toys.spec("T9l")
    if change == "ramp":
        s["elig"][("a2", "spin")] = 0.5
    else:
        del s["elig"][("a2", "spin")]
    if reserves == "off":
        s["switches"] = {"reserves.enabled": "off"}
    assert ("a1__x2" in ids_of(s, tmp_path)) == (reserves == "off")


def test_unselected_product_is_not_in_the_key(tmp_path):
    """A.2 item 4 says `for every selected product`: a difference in another product's row does not block pooling."""
    s = toys.spec("T9l")
    s["products"] = [("spin", 10, 1, ""), ("flex", 20, 1, "")]
    s["req"][("flex", "ar")] = (0, 5, [(1, 500)])
    s["elig"][("a1", "flex")] = 1
    s["switches"]["reserves.products"] = ["spin"]
    assert "a1__x2" in ids_of(s, tmp_path / "one")
    s["switches"]["reserves.products"] = ["spin", "flex"]
    assert "a1__x2" not in ids_of(s, tmp_path / "both")


def test_existing_by_year_is_in_the_key(tmp_path):
    s = toys.spec("years")
    s["k0_by_year"]["a2"] = [100, 79]
    assert {"a1", "a2"} <= set(ids_of(s, tmp_path))


def _vintages(change=None):
    s = toys.spec("years")
    s["resources"] = [toys.cand("n1", 30, 40_000, 60, "n", life_yr=20, tech_life_yr=20), toys.cand("n2", 30, 40_000, 60, "n", life_yr=20, tech_life_yr=20),
                      toys.th("b", 50, 200)]
    row = lambda r, y: dict(resource_id=r, build_year=y, fom_usd_mw_yr=0, cfix_override_usd_mw_yr=40_000, xmax_mw=60, dollar_year=2024)
    s["by_vintage"] = [row(r, y) for r in ("n1", "n2") for y in (2025, 2026)]
    s["by_vintage"][-1].update(change or {})
    s["k0_by_year"] = {"b": [200, 200]}
    return s


@pytest.mark.parametrize("change", [{"cfix_override_usd_mw_yr": 40_001}, {"xmax_mw": 61}])
def test_candidate_by_vintage_is_in_the_key(change, tmp_path):
    assert {"n1", "n2"} <= set(ids_of(_vintages(change), tmp_path))


def test_candidate_pool_multi_year(tmp_path):
    """Per-vintage limits sum: 120 MW per vintage; loads 150 / 250 / 390 use them. Z equal with pooling off."""
    on, off = (Run(toys.write(dict(_vintages(), switches={"pool.identical": v}), tmp_path / v / "c"), tmp_path / v / "o") for v in ("on", "off"))
    assert "n1__x2" in lp_ids(on.sv) and on.failing() == [] and off.failing() == []
    assert on.sv.z_total == rel(off.sv.z_total)
    b = on.csv("builds")
    b = b[b.resource_id == "n1__x2"]
    assert b.x_max.to_numpy() == near(120) and b.x.max() > 60 + 1


def test_fixed_cost_constant_is_summed(tmp_path):
    """A.3: Z0 = FOM K0 of all members."""
    s = toys.spec("T9k")
    for r in s["resources"]:
        r["fom_usd_mw_yr"] = 1000
    r = Run(toys.write(s, tmp_path / "c"), tmp_path / "o")
    assert "a1__x3" in lp_ids(r.sv) and r.sv.z_total == rel(63_951_504 + 500_000) and r.failing() == []


def test_candidate_pool_builds(run):
    r = run("cand_in")
    assert r.sv.z_total == rel(3_000_000 + HB * 3500 + 2 * HB * 1500)
    b = r.csv("build_cert").set_index("resource_id").loc["k1__x2"]
    assert (b.x, b.x_max, b.status) == (rel(50), 60, "interior") and bool(b["pass"])
    r = run("cand_max")
    b = r.csv("build_cert").set_index("resource_id").loc["k1__x2"]
    assert (b.x, b.x_max, b.status) == (rel(60), 60, "at_max") and bool(b["pass"])
    assert r.sv.z_total == rel(3_600_000 + HB * (1000 + 3000 + 300_000) + 2 * HB * 1500)
    b = run("cand_res").csv("build_cert").set_index("resource_id").loc["k1__x2"]
    assert b.x == rel(110) and np.isinf(b.x_max) and b.status == "interior"
    assert run("cand_res").sv.z_total == rel(42_187_500)                                      # T9e of section 10


# ---------------------------------------------------------------- version gate
@pytest.mark.parametrize("version", ["F-0.6", "F-0.9"])
def test_below_f010_is_not_pooled(version, tmp_path, run):
    """Outputs equal those of the F-0.10 case with pooling off, except the interval cells of tie hours (amendment 1, 7.3.12)."""
    r = Run(toys.write(toys.spec("T9k"), tmp_path / "c", version, case_id="T9k"), tmp_path / "o")
    assert lp_ids(r.sv) == ["a1", "a2", "a3", "a4", "b"] and not r.has("pool_members.csv") and "pool.identity" not in r.checks()
    off = run("T9k", pool__identical="off")
    assert_same_lp(r.sv.lp, off.sv.lp)
    same_outputs(r.out, off.out, skip=("price_setter.csv",))
    a, b = r.csv("price_setter"), off.csv("price_setter")
    drop = ["price_lo", "price_hi"]
    pd.testing.assert_frame_equal(a.drop(columns=drop), b.drop(columns=drop))


# LP hashes taken on 2026-12-26 from the code at d1885ed (before any G9-8b change; no amendment 2 key existed)
LP_AS_BUILT = {
    "T9a": "01a5d6de34c9572d4f39", "T9b": "42a95bf9bc7d1958072e", "T9c": "2519361f57a0cfb1b0d9", "T9d": "d703fcc2b4704de64fb1",
    "T9e": "ed795a31edf6634b1a60", "T9g": "6bd2593464cd91898f9f", "T9h": "d5ee34731c467929e9bc", "T9i": "448922393004aeb1da3b",
    "T9a_lf": "2d519e65e9154baf8628", "T9e_k": "e510393765f7d8989028", "T9i_r": "690009f8c1cf09fa1e84", "T9j_b": "d909c61fd1a4d23eb55e"}


@pytest.mark.parametrize("name", sorted(LP_AS_BUILT))
def test_all_three_off_is_f010_as_built(name, tmp_path):
    cd = old_toy(name, tmp_path / "c", reserves__tiebreak_eps=0, reserves__ramp_form="row", pool__identical="off")
    assert lp_hash(solve(cd).lp) == LP_AS_BUILT[name]


def test_f09_lp_with_identical_units_is_unchanged(tmp_path):
    assert lp_hash(solve(toys.write(toys.spec("T9k"), tmp_path / "c", "F-0.9")).lp) == "7b47574a5071fb322fc3"


# ================================================================ loader (data-schema 6 rule 16)
def _unit_id(rid):
    def edit(s):
        s["resources"][-1]["resource_id"] = rid
    return edit


def _sw(**kw):
    return lambda s: s["switches"].update({k.replace("__", "."): v for k, v in kw.items()})


def _pen(p, **kw):
    def edit(s):
        s["req"][("spin", "ar")] = (0, 30, [(1, p)])
        _sw(**kw)(s)
    return edit


def _tol(tol, eps):
    def edit(s):
        # SPEC-GAP: data-schema 1.1 and rule 16 call the key `tol_pi_usd_mwh`; the loader has accepted only `tol_pi_abs` since Gate 1
        s["tolerances"] = {"tol_pi_abs": tol}
        s["switches"]["reserves.tiebreak_eps"] = eps
    return edit


REJECT = {                                                     # (toy, version, edit, text the error must name)
    "pool_on_below_f010": ("T9k", "F-0.9", _sw(pool__identical="on"), r"pool\.identical"),
    "pool_off_below_f010": ("T9k", "F-0.9", _sw(pool__identical="off"), r"pool\.identical"),
    "pool_bad_value": ("T9k", "F-0.10", _sw(pool__identical="maybe"), r"pool\.identical"),
    "reserved_id": ("T9k", "F-0.10", _unit_id("b__x12"), r"b__x12"),
    "eps_without_reserves": ("T9k", "F-0.10", _sw(reserves__tiebreak_eps=0.01), r"reserves\.tiebreak_eps"),
    "zero_eps_without_reserves": ("T9k", "F-0.10", _sw(reserves__tiebreak_eps=0), r"reserves\.tiebreak_eps"),
    "ramp_form_without_reserves": ("T9k", "F-0.10", _sw(reserves__ramp_form="row"), r"reserves\.ramp_form"),
    "eps_with_reserves_off": ("T9l", "F-0.10", _sw(reserves__enabled="off", reserves__tiebreak_eps=0.01), r"reserves\.tiebreak_eps"),
    "ramp_form_bad": ("T9l", "F-0.10", _sw(reserves__ramp_form="column"), r"reserves\.ramp_form"),
    "eps_negative": ("T9l", "F-0.10", _sw(reserves__tiebreak_eps=-0.001), r"reserves\.tiebreak_eps"),
    "eps_text": ("T9l", "F-0.10", _sw(reserves__tiebreak_eps="small"), r"reserves\.tiebreak_eps"),
    "eps_nan": ("T9l", "F-0.10", _sw(reserves__tiebreak_eps=float("nan")), r"reserves\.tiebreak_eps"),
    "eps_inf": ("T9l", "F-0.10", _sw(reserves__tiebreak_eps=float("inf")), r"reserves\.tiebreak_eps"),
    "eps_above_tol": ("T9l", "F-0.10", _sw(reserves__tiebreak_eps=0.0101), r"reserves\.tiebreak_eps"),
    "eps_above_case_tol": ("T9l", "F-0.10", _tol(0.004, 0.005), r"reserves\.tiebreak_eps"),
    "eps_above_penalty_share": ("T9l", "F-0.10", _pen(14.9, reserves__tiebreak_eps=0.01), r"reserves\.tiebreak_eps"),
}


@pytest.mark.parametrize("fault", sorted(REJECT))
def test_loader_rejects(fault, tmp_path):
    from capex.data import load_case
    from capex.errors import DataError
    toy, version, edit, match = REJECT[fault]
    load_case(toys.write(toys.spec(toy), tmp_path / "control", version))
    s = toys.spec(toy)
    edit(s)
    with pytest.raises(DataError, match=match):
        load_case(toys.write(s, tmp_path / "bad", version))


@pytest.mark.parametrize("what", ["eps_at_tol", "penalty_just_inside", "larger_case_tol", "reserved_id_pool_off", "id_like_pool", "int_zero"])
def test_loader_accepts(what, tmp_path):
    from capex.data import load_case
    toy, edit = {"eps_at_tol": ("T9l", _sw(reserves__tiebreak_eps=0.01)), "penalty_just_inside": ("T9l", _pen(15.1, reserves__tiebreak_eps=0.01)),
                 "larger_case_tol": ("T9l", _tol(0.05, 0.04)), "int_zero": ("T9l", _sw(reserves__tiebreak_eps=0)),
                 "reserved_id_pool_off": ("T9k", lambda s: (_unit_id("b__x12")(s), _sw(pool__identical="off")(s))),
                 "id_like_pool": ("T9k", _unit_id("b__x12a"))}[what]
    s = toys.spec(toy)
    edit(s)
    load_case(toys.write(s, tmp_path / "c"))


# ================================================================ B. tie-break cost
def lp_eps(sv, s) -> dict:
    """eps per award from the LP cost, free of the scaling constants: cost(q) / cost(shortfall step) x penalty, same hour."""
    c, out = {}, {}
    for label in ("res_q", "res_short"):
        b = sv.lp.cols[label]
        for rec, v in zip(b.frame().to_dict("records"), sv.lp.c[b.offset:b.offset + b.size]):
            i = (rec["resource"], rec["product"]) if label == "res_q" else (rec["product"], rec["reserve_area"], int(rec["step_s"]))
            c[(label, i, rec["period"], int(rec["t"]))] = v
    (k, a), (_, _, steps) = next(iter(s["req"].items()))
    for (label, i, p, t), v in c.items():
        if label == "res_q":
            out.setdefault(i, []).append(v / c[("res_short", (k, a, 1), p, t)] * steps[0][1])
    return out


@pytest.mark.parametrize("name,switches", [("T9m", {}), ("multi", {}), ("T9l", EPS), ("sto_res", EPS), ("vre_res", EPS), ("cand_res", EPS),
                                           ("T9m", {"reserves__tiebreak_eps": 0.004})])
def test_grades(name, switches, run):
    """B.2: eps_rk = eps0 (1 + (n + kappa/|K|) / (2 N)), per product and area, generators before storage, same in every hour."""
    s = toys.pooled(toys.spec(name, **switches))
    eps0 = switches.get("reserves__tiebreak_eps", 0.01)
    want, got = toys.grades(s, eps0), lp_eps(run(name, **switches).sv, s)
    assert set(got) == set(want) == set(toys.pairs(s))
    for p, v in want.items():
        assert got[p] == pytest.approx([v] * len(got[p]), rel=1e-12), p
        assert eps0 * (1 - 1e-12) <= v < 1.5 * eps0
    if name == "multi":                                        # hand-computed anchors: N = 3, 3, 2; kappa/|K| = 0 or 1/2
        exp = {("a", "reg"): 1.0, ("b", "reg"): 7 / 6, ("s", "reg"): 4 / 3, ("a", "spin"): 13 / 12, ("b", "spin"): 1.25,
               ("s", "spin"): 17 / 12, ("d", "spin"): 1.125, ("e", "spin"): 1.375}
        assert {k: v / eps0 for k, v in want.items()} == pytest.approx(exp, rel=1e-12)


@pytest.mark.parametrize("name", WITH_RES)
def test_tiebreak_cost_reported_apart_and_bounded(name, run):
    """B.3: component `reserve_tiebreak`, id <product>@<area>, inside the total; Z*0 <= Z_net <= Z*0 + B_tb; B.8 health row."""
    r, s = run(name, **EPS), toys.pooled(toys.spec(name))
    ref, z0 = toys.solve(s, eps0=0.01), toys.solve(s, eps0=0).z
    assert r.failing() == []
    ztb, znet = r.total("reserve_tiebreak"), r.total() - r.total("reserve_tiebreak")
    o = r.csv("objective")
    assert set(o[o.component == "reserve_tiebreak"].id) <= {f"{k}@{a}" for k, a in s["req"]}
    assert r.total() == rel(ref.z) == rel(r.sv.z_total)
    assert o[o.component != "total"].value_usd_yr.sum() == rel(r.total())
    aw = r.csv("reserve_awards").merge(r.csv("reserve_prices")[["product", "reserve_area", "period", "t", "weight_hours"]],
                                       on=["product", "reserve_area", "period", "t"])
    g = toys.grades(s, 0.01)
    cost = aw.assign(c=[w * q * g[(i, k)] for w, q, i, k in zip(aw.weight_hours, aw.award_mw, aw.resource_id, aw["product"])])
    assert ztb == rel(cost.c.sum()) and ztb > 0
    for (k, a), v in cost.groupby(["product", "reserve_area"]).c.sum().items():
        assert o[(o.component == "reserve_tiebreak") & (o.id == f"{k}@{a}")].value_usd_yr.sum() == rel(v)
    by = r.rents().reserve_tiebreak_cost
    for i, v in cost.groupby("resource_id").c.sum().items():
        assert by[i] == rel(v)
    assert by.sum() == rel(ztb)
    top = (r.csv("reserve_prices").eval("curve_top_mw * weight_hours")).sum()
    btb = 0.015 * top - ztb
    assert btb >= -1e-9 * z0 and z0 * (1 - Z_REL) <= znet <= (z0 + btb) * (1 + Z_REL)
    row = r.check("reserves.tiebreak")
    assert row.status == "pass" and row.family == "reserves" and row.value <= 1e-9
    nums = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*(?:[eE][+-]?\d+)?", str(row.detail))]
    for v in (ztb, btb):                                       # `detail: Z^tb, B^tb and both as shares of Z`; layout is free
        assert v < 1 or any(abs(x - v) <= 1e-3 * v for x in nums), (v, row.detail)


@pytest.mark.parametrize("name", WITH_RES)
def test_net_price_identities(name, run):
    """B.4: sum w[(pi - MC) g + (lambda_eff - eps) q] = R K; reserve_rev is the payment; profit subtracts the new column."""
    r, s = run(name, **EPS), toys.pooled(toys.spec(name))
    t, cap = r.rents(), r.csv("capacity").set_index("resource_id")
    kinds = {x["resource_id"]: x["type"] for x in s["resources"]}
    aw = r.csv("reserve_awards").merge(r.csv("reserve_prices")[["product", "reserve_area", "period", "t", "weight_hours"]],
                                       on=["product", "reserve_area", "period", "t"])
    pay = aw.eval("award_mw * clearing_price_usd_mwh * weight_hours").groupby(aw.resource_id).sum()
    for i, row in t.iterrows():
        assert row.reserve_rev == rel(pay.get(i, 0.0), a=1e-3)
        margin = row.energy_revenue - row.variable_cost + row.reserve_rev - row.reserve_tiebreak_cost
        k = cap.loc[i].existing_mw + cap.loc[i].new_mw
        rent = row.rent_cap_usd_mw_yr * k if kinds[i] != "ST" else row.rent_pwr * k + row.rent_en * (cap.loc[i].existing_mwh + cap.loc[i].new_mwh)
        assert margin == rel(rent, 1e-9, 1e-2), i
        assert row.profit == rel(margin - row.fixed_cost, 1e-9, 1e-2)
    assert t.revenue_identity_residual.abs().max() <= 1e-2
    for c in ("reserves.duals", "reserves.money", "strong_duality", "decomposition", "build.money_closure"):
        assert r.check(c).status == "pass", c


def test_zero_profit_with_tiebreak_cost(run):
    """B.4: C^fix = R holds with the tie-break cost; T9e with a candidate pool."""
    r = run("cand_res", **EPS)
    b, t = r.csv("build_cert").set_index("resource_id").loc["k1__x2"], r.rents().loc["k1__x2"]
    assert b.status == "interior" and bool(b["pass"]) and b.rel_gap <= 1e-9
    assert t.rent_cap_usd_mw_yr == rel(60_000) and t.profit == near(0, 1) and t.reserve_tiebreak_cost > 1000


def test_t9m_values(run):
    r = run("T9m")
    assert r.failing() == []
    assert r.total() == rel(76_973_779 + 1 / 3) and r.total("reserve_tiebreak") == rel(2579 + 1 / 3)
    assert r.total() - r.total("reserve_tiebreak") == rel(76_971_200)
    for d, (pi, lam, q) in {150: (22, 0.035 / 3, (0, 30, 0)), 250: (24, 0.04 / 3, (0, 0, 30)), 290: (874 - 0.04 / 3, 850, (0, 0, 10))}.items():
        assert hourly(r, d) == near(pi) and hourly(r, d, "reserve_prices", "price_usd_mwh") == near(lam)
        for c, v in zip(("c1", "c2", "c3"), q):
            assert award(r, c, d) == near(v), (c, d)                                          # unique: the grade decides
    assert hourly(r, 290, "reserve_prices", "shortfall_mw") == near(20)
    sh = r.csv("reserve_shortage").set_index("step_s").shortfall_mwh
    assert sh.to_dict() == {1: rel(10 * HB), 2: rel(10 * HB)}


def test_t9m_price_setter_classes(run):
    r = run("T9m")
    ps, en = r.by_load("reserve_price_setter"), r.by_load("price_setter")
    for d, cls, setter, cost in ((150, "TIEBREAK", "c2", 0.035 / 3), (250, "TIEBREAK", "c3", 0.04 / 3), (290, "ORDC_STEP", None, 850)):
        t = ps[np.isclose(ps.demand_mw, d)]
        assert set(t["class"]) == {cls}, d
        assert t.setter_cost.to_numpy() == near(cost)
        if setter:
            assert {x.split(":")[0] for x in t.setter_ids} == {setter}
            assert t.price_lo.to_numpy() == near(t.price.to_numpy(), 1e-12) and t.price_hi.to_numpy() == near(t.price.to_numpy(), 1e-12)
        else:
            assert set(t.step_s) == {2}
    for d, setter in ((150, "c2"), (250, "c3")):
        t = en[np.isclose(en.demand_mw, d)]
        assert set(t.primary_class) == {"MARGINAL_UNIT"} and set(t.setter_ids) == {setter}
    t = en[np.isclose(en.demand_mw, 290)]
    assert set(t.primary_class) == {"RESERVE_ORDC"} and t["flags"].str.contains("SHORTAGE").all() and set(t.setter_ids) == {"c3"}
    assert t.setter_cost.to_numpy() == near(874 - 0.04 / 3)


def test_t9m_at_zero_eps(run):
    """F-0.10 as built: no tie-break trace in any output, classes ZERO, total awards at least the requirement."""
    r = run("T9m", reserves__tiebreak_eps=0)
    assert r.total() == rel(76_971_200) and r.failing() == []
    ps = r.by_load("reserve_price_setter")
    assert set(ps[ps.demand_mw < 280]["class"]) == {"ZERO"} and set(ps[ps.demand_mw > 280]["class"]) == {"ORDC_STEP"}
    assert hourly(r, 290) == near(874)
    assert "reserves.tiebreak" not in r.checks() and "reserve_tiebreak_cost" not in r.csv("rents")
    assert "reserve_tiebreak" not in set(r.csv("objective").component)


def test_priced_hours_use_the_raised_threshold(run, tmp_path):
    """B.5: theta = tol_pi + 1.5 eps0 = 0.025. T9m: 2,920 h/yr; with block 1 only, lambda = 0.0117 > tol_pi is not a priced hour."""
    assert run("T9m").check("reserves.nonvacuous").value == rel(HB)
    assert run("T9m", reserves__tiebreak_eps=0).check("reserves.nonvacuous").value == rel(HB)
    s = toys.spec("T9m")
    s["periods"] = toys.blocks([150], 72)
    r = Run(toys.write(s, tmp_path / "c"), tmp_path / "o")
    assert r.csv("reserve_prices").price_usd_mwh.to_numpy() == near(0.035 / 3)
    row = r.check("reserves.nonvacuous")
    assert row.status == "pass" and row.value == near(0) and str(row.detail).startswith("vacuous")


def test_priced_hour_just_above_the_threshold(tmp_path):
    """Opportunity cost 0.05 on top of the tie-break cost: every hour is priced, and the class is OPP_COST."""
    s = toys.spec("T9l", **EPS)
    s["resources"][2]["mc_override_usd_mwh"] = 20.05
    r = Run(toys.write(s, tmp_path / "c"), tmp_path / "o")
    assert r.csv("reserve_prices").price_usd_mwh.to_numpy() == near(0.06) and r.failing() == []
    assert r.check("reserves.nonvacuous").value == rel(H)
    assert set(r.csv("reserve_price_setter")["class"]) == {"OPP_COST"}


@pytest.mark.parametrize("name,z,lam", [("T9a", 18_396_000, 30), ("T9g", 17_520_000, 500), ("T9e", 42_187_500, None), ("T9d", 17_476_200, 30)])
def test_zero_eps_keeps_the_t9_values(name, z, lam, tmp_path):
    """Pooling and bound form at their defaults, eps0 = 0: the values of section 10 T9a-T9i."""
    r = Run(old_toy(name, tmp_path / "c", reserves__tiebreak_eps=0), tmp_path / "o")
    assert r.sv.z_total == rel(z) and r.failing() == []
    if lam:
        assert r.csv("reserve_prices").price_usd_mwh.to_numpy() == near(lam)


def test_default_eps_is_one_cent(tmp_path, run):
    a = solve(toys.write(toys.spec("T9m"), tmp_path / "c"))
    assert_same_lp(a.lp, run("T9m", **EPS).sv.lp)


def test_multi_year_tiebreak_component(tmp_path):
    """B.3: component `res_tb` of pv_cost_by_year; grades the same in every year. T9i discounted at 7 %, default eps0."""
    r = Run(old_toy("T9i_r", tmp_path / "c", reserves__tiebreak_eps=0.01), tmp_path / "o")
    assert r.failing() == []
    t = r.csv("pv_cost_by_year")
    tb = t[t.component == "res_tb"].set_index("year").sort_index()
    # per year: load 150: 30 MW on A or B (A full at MC 20, so B, eps 0.0125); 175: 25; 190: 10; 205: 0 MW; 2,190 h each
    want = 2190 * 0.0125 * (30 + 25 + 10)
    assert tb.undiscounted_usd.tolist() == pytest.approx([want] * 2, rel=1e-9)
    assert tb.pv_usd.tolist() == pytest.approx([want, want / 1.07], rel=1e-9)
    assert r.total("reserve_tiebreak") == rel(want * (1 + 1 / 1.07))


def test_foresight_chain_carries_the_tiebreak_cost(tmp_path):
    """B.3: Z^tb_y travels with Z^res_y. The years of T9i are separable, so the myopic chain costs what perfect foresight does."""
    r = {m: Run(old_toy("T9i_r", tmp_path / m / "c", reserves__tiebreak_eps=0.01, my__foresight=m), tmp_path / m / "o")
         for m in ("perfect", "myopic")}
    for x in r.values():
        assert x.failing() == []
    for c in ("total", "reserve_tiebreak"):
        assert r["myopic"].total(c) == rel(r["perfect"].total(c)) and r["myopic"].total(c) > 0
    tb = [x.csv("pv_cost_by_year").query("component == 'res_tb'").pv_usd.sum() for x in r.values()]
    assert tb == pytest.approx([2190 * 0.0125 * 65 * (1 + 1 / 1.07)] * 2, rel=1e-9)


# ================================================================ C. ramp limits as bounds
@pytest.mark.parametrize("name", WITH_RES)
@pytest.mark.parametrize("eps0", [0, 0.01])
def test_bound_and_row_form_agree(name, eps0, run):
    """Same Z, prices where unique, capacity rents where the case has no price interval; no failing check in either form."""
    a, b = (run(name, reserves__ramp_form=f, reserves__tiebreak_eps=eps0) for f in ("bound", "row"))
    assert a.sv.z_total == rel(b.sv.z_total) and a.failing() == [] and b.failing() == []
    all_unique = True
    for table in ("price_setter", "reserve_price_setter"):
        x, y = a.csv(table), b.csv(table)
        both = (unique_hours(x) & unique_hours(y)).to_numpy()
        all_unique &= bool(both.all())
        assert x.price.to_numpy()[both] == near(y.price.to_numpy()[both], 1e-5), table
    if all_unique and name in ("T9l", "T9m", "T9n"):
        for c in ("rent_cap_usd_mw_yr", "rent_ramp_usd_mw_yr"):
            assert a.rents()[c].to_numpy(float) == pytest.approx(b.rents()[c].to_numpy(float), rel=1e-9, abs=1e-6), c


@pytest.mark.parametrize("form", ["bound", "row"])
@pytest.mark.parametrize("pool", ["on", "off"])
def test_t9n_values(form, pool, run):
    r = run("T9n", reserves__ramp_form=form, pool__identical=pool)
    ids, n = (["a1__x2"], 1) if pool == "on" else (["a1", "a2"], 2)
    assert r.failing() == [] and r.sv.z_total == rel(113_880_000)
    assert hourly(r, 150) == near(20) and hourly(r, 150, "reserve_prices", "price_usd_mwh") == near(1000)
    assert hourly(r, 150, "reserve_prices", "shortfall_mw") == near(10)
    ps = r.csv("reserve_price_setter")
    assert set(ps["class"]) == {"ORDC_STEP"} and set(r.csv("price_setter").primary_class) == {"MARGINAL_UNIT"}
    q = positions(r.sv.lp.cols, "res_q")
    hi = np.asarray(r.sv.col_hi)[q]
    assert n_rows(r.sv, "res_ramp") == (0 if form == "bound" else 72 * n)
    assert (hi == near(20 / n)) if form == "bound" else np.isposinf(hi).all()
    d = r.csv("duals_raw")
    d = d[d.label == "res_ramp"]
    assert len(d) == 72 * n and set(d.resource) == set(ids) and set(d["product"]) == {"spin"} and set(d.period) == {"p1"}
    assert -d.dual.to_numpy() / d.weight.to_numpy() == near(1000) and d.slack.to_numpy() == near(0)
    for i in ids:
        t = r.rents().loc[i]
        assert award(r, i, 150) == near(20 / n)
        assert t.rent_ramp_usd_mw_yr == rel(876_000) and t.rent_cap_usd_mw_yr == rel(876_000)
        assert t.reserve_rev == rel(876_000 * 200 / n)
    if pool == "on":
        assert dispatch(r, "a1__x2", 150) == near(150)


def test_ramp_dual_and_slack_when_the_bound_is_slack(run):
    """T9n with penalty kept but 30 MW wanted from a 0.02 / min ramp: 40 MW of room, bound slack by 10, dual 0."""
    s = toys.spec("T9n")
    s["elig"] = {k: 0.02 for k in s["elig"]}
    for form in ("bound", "row"):
        s["switches"]["reserves.ramp_form"] = form
        toys.SPECS["_slack_" + form] = s
        r = run("_slack_" + form, reserves__tiebreak_eps=0.01)
        d = r.csv("duals_raw")
        d = d[d.label == "res_ramp"]
        assert len(d) == 72 and d.dual.to_numpy() == near(0) and d.slack.to_numpy() == near(10)
        assert r.failing() == []


def test_cumulative_limit_stays_a_row(tmp_path):
    """T9g: the 5-minute limit holds one award (bound); the 10-minute limit holds two (row). Same Z, prices, shortfall."""
    r = {f: Run(old_toy("T9g", tmp_path / f / "c", reserves__tiebreak_eps=0, reserves__ramp_form=f), tmp_path / f / "o") for f in ("bound", "row")}
    assert [n_rows(r[f].sv, "res_ramp") for f in ("bound", "row")] == [72, 144]
    for f, x in r.items():
        assert x.sv.z_total == rel(17_520_000) and x.failing() == []
        p = x.csv("reserve_prices")
        assert p.price_usd_mwh.to_numpy() == near(500) and p.shortfall_mw.sum() == near(2 * 72)
        assert x.rents().loc["A"].rent_ramp_usd_mw_yr == rel(438_000)
        d = x.csv("duals_raw")
        d = d[d.label == "res_ramp"]
        assert d["product"].value_counts().to_dict() == {"reg": 72, "spin": 72}, f
    f = r["bound"].sv.lp.cols["res_q"].frame()
    hi = np.asarray(r["bound"].sv.col_hi)[positions(r["bound"].sv.lp.cols, "res_q")]
    assert hi[(f["product"] == "reg").to_numpy()] == near(5) and np.isposinf(hi[(f["product"] == "spin").to_numpy()]).all()


def test_candidate_ramp_limit_stays_a_row(tmp_path):
    """C (b): a resource with a build column keeps its rows in both forms; an existing one beside it becomes a bound."""
    s = toys.spec("cand_res")
    s["resources"].insert(0, toys.th("old", 45, 40))
    s["elig"] = {(i, "spin"): 0.01 for i in ("old", "k1", "k2")}
    out = {}
    for form in ("bound", "row"):
        s["switches"]["reserves.ramp_form"] = form
        out[form] = Run(toys.write(s, tmp_path / form / "c"), tmp_path / form / "o")
        ref = toys.solve(toys.pooled(s))
        assert out[form].sv.z_total == rel(ref.z) and out[form].failing() == []
        assert n_rows(out[form].sv, "res_ramp") == sum(n[0] == "res_ramp" for n in ref.rows) == (144 if form == "bound" else 288)
    f = out["bound"].sv.lp.cols["res_q"].frame()
    hi = np.asarray(out["bound"].sv.col_hi)[positions(out["bound"].sv.lp.cols, "res_q")]
    assert hi[(f.resource == "old").to_numpy()] == near(4) and np.isposinf(hi[(f.resource != "old").to_numpy()]).all()


def test_storage_bound_uses_power(run):
    """Storage limit rr tau P0 of the pool: 0.05 x 10 x 30 = 15 MW; thermal 0.02 x 10 x 100 = 20 MW."""
    sv = run("sto_res").sv
    f, hi = sv.lp.cols["res_q"].frame(), np.asarray(sv.col_hi)[positions(sv.lp.cols, "res_q")]
    assert n_rows(sv, "res_ramp") == 0
    assert hi[(f.resource == "s1__x3").to_numpy()] == near(15) and hi[(f.resource == "a").to_numpy()] == near(20)


def test_bound_with_zero_capacity_in_a_year(tmp_path):
    """C: the bound follows K0 of the year; a column fixed at 0 may have a reduced cost of either sign, rho^rr = max(0, .)."""
    s = toys.spec("T9n", **EPS)
    s |= dict(years=[2025, 2026], rho=0.0, load_factor=[1.0, 1.0], k0_by_year={"a1": [100, 0], "a2": [100, 0], "b": [100, 200]})
    s["resources"][2]["k0_mw"] = 100
    z = {}
    for form in ("bound", "row"):
        s["switches"]["reserves.ramp_form"] = form
        r = Run(toys.write(s, tmp_path / form / "c"), tmp_path / form / "o")
        assert r.failing() == [], form
        z[form] = r.sv.z_total
        if form == "bound":
            f = r.sv.lp.cols["res_q"].frame()
            hi = np.asarray(r.sv.col_hi)[positions(r.sv.lp.cols, "res_q")]
            assert hi[(f.year == 2025).to_numpy()] == near(20) and hi[(f.year == 2026).to_numpy()] == near(0)
    ref = toys.solve(toys.pooled(s))
    assert z["bound"] == rel(ref.z) and z["row"] == rel(ref.z)


# ================================================================ G. golden cases, pooling on and off
# "small goldens" of tests/test_g7_3_multiyear.py (GOLD2 + pjm5bus) and the later toys the Gate 5b-8 tests pin by value
GOLD = ["T1", "T2a", "T2b", "T2c", "T3a", "T3b", "T4", "pjm5bus@angle", "pjm5bus@ptdf"]
LATER = ["T5b_2zone", "T5b_arb", "T5b_screen", "T5b_vres", "T7b", "T7c", "T7d", "T7e", "T7f", "T7g", "T7h", "T7i", "T7p_a", "T7p_b",
         "T7q", "T8b", "T8f"]


# the fast tier keeps one toy per kind (candidates, storage, VRE, multi-year, PRM, foresight chain); the others run in CI
FAST = GOLD + ["T5b_2zone", "T5b_vres", "T7b", "T7p_a", "T8f"]
GOLDEN = [k if k in FAST else pytest.param(k, marks=pytest.mark.ci) for k in GOLD + LATER]


def stage(key: str, root: Path, edit=None, version="F-0.10", **switches) -> Path:
    name, _, form = key.partition("@")
    cd = root / "cases" / name
    shutil.copytree(CASES / name, cd)
    (root / "data").symlink_to(REPO / "data")
    if edit:
        edit(cd)

    def fn(cfg):
        if form:
            cfg["switches"] = {"tx.model": "dcpf", "tx.dcpf_form": form, "tx.ref_bus": "A"}
        if version:
            cfg["formulation_version"] = version
        cfg["switches"].update({k.replace("__", "."): v for k, v in switches.items()})
    return edit_yaml(cd, fn)


@pytest.mark.parametrize("key", GOLDEN)
def test_golden_without_pools_is_identical(key, tmp_path):
    """F9-8a-3: no pool in any small golden, so `on` = `off` in Z and in every canonical byte.
    SPEC-GAP: the spec defines no way to force the transform on a case declared below F-0.10; F-0.10 copies are tested."""
    a, b = (Run(stage(key, tmp_path / v, pool__identical=v), tmp_path / v / "out") for v in ("on", "off"))
    assert a.sv.z_total == rel(b.sv.z_total) and not a.has("pool_members.csv")
    assert not [i for i in lp_ids(a.sv) if "__x" in i]
    assert_same_lp(a.sv.lp, b.sv.lp)
    same_outputs(a.out, b.out)


def twins(cd: Path):
    """Split every resource in two identical halves (all capacities and limits / 2) in every table keyed by a resource."""
    for f in cd.glob("*.csv"):
        t = pd.read_csv(f, dtype=str, keep_default_na=False)
        if "resource_id" not in t:
            continue
        for c in toys.SUMMED:
            if c in t:
                t[c] = [v if v in ("", "inf") else repr(float(v) / 2) for v in t[c]]
        pd.concat([t, t.assign(resource_id=t.resource_id + "_tw")]).to_csv(f, index=False)


@pytest.mark.parametrize("key", GOLDEN)
def test_golden_split_in_twins(key, tmp_path):
    """The same goldens with every resource split in two halves: pooled Z = split Z = Z of the original (A.3, A.4)."""
    whole = Run(stage(key, tmp_path / "w", pool__identical="off"), tmp_path / "w" / "out")
    on = Run(stage(key, tmp_path / "on", edit=twins), tmp_path / "on" / "out")
    off = Run(stage(key, tmp_path / "off", edit=twins, pool__identical="off"), tmp_path / "off" / "out")
    n = len(lp_ids(whole.sv))
    assert len(lp_ids(off.sv)) == 2 * n and [i.removesuffix("__x2") for i in lp_ids(on.sv)] == lp_ids(whole.sv)
    for r in (on, off):
        assert r.sv.z_total == rel(whole.sv.z_total) and r.total() == rel(whole.total())          # total: whole chain (T7f, T8b)
        assert r.failing() == whole.failing()
    assert on.check("pool.identity").status == "pass"


def _table(cfg, cd, name, **kw):
    return pd.read_csv(cd / cfg["tables"][name]["file"], dtype=str, keep_default_na=False, **kw)


@pytest.mark.parametrize("case,n,providers", [("rts_gmlc_res", (155, 105), (72, 39)), ("rts_gmlc_x_lcstor_1z_res", (146, 104), (57, 32))])
def test_rts_class_counts_from_the_tables(case, n, providers):
    """F9-8a-2 counts, from the verifier's own reading of the case tables (no product code)."""
    cd = CASES / case
    cfg = yaml.safe_load((cd / "case.yaml").read_text())
    res = _table(cfg, cd, "resources")
    cols = [c for c in res if c not in ("resource_id", *toys.PROV_COLS.split(",")) and not c.startswith("x_") and c not in ("est_level", "rationale")]
    av = {r: hashlib.sha256(g.sort_values(["period_id", "t"]).availability_frac.astype(float).to_numpy().tobytes()).hexdigest()
          for r, g in _table(cfg, cd, "availability").astype({"t": int}).groupby("resource_id")}
    el = _table(cfg, cd, "reserve_eligibility")
    el = el[el.product_id == "spin_up"].set_index("resource_id")
    classes: dict = {}
    for rec in res.to_dict("records"):
        i = rec["resource_id"]
        key = (*(toys._val(rec[c]) for c in cols), av.get(i), toys._val(el.eligible[i]), toys._val(el.ramp_frac_min[i]))
        classes.setdefault(key, []).append(i)
    assert (len(res), len(classes)) == n
    ok = [m for m in classes.values() if float(el.eligible[m[0]]) == 1]
    assert (sum(len(m) for m in ok), len(ok)) == providers


@pytest.mark.ci
@pytest.mark.parametrize("case", ["rts_gmlc_x", "rts_gmlc_res"])
def test_rts_pooling_on_equals_off(case, tmp_path):
    """RTS cases (they hold identical units) at 4 clustered periods, declared F-0.10, eps0 = 0: Z and unique prices. The full-year
    and X(16) cases are left to the Actions timing runs of G9-8b."""
    out = {}
    for v in ("on", "off"):
        def fn(cfg, v=v):
            cfg["formulation_version"] = "F-0.10"
            cfg["switches"].update({"ts.mode": "clustered", "ts.n_periods": 4, "pool.identical": v})
            if "reserves.enabled" in cfg["switches"]:
                cfg["switches"]["reserves.tiebreak_eps"] = 0
            for t in cfg["tables"].values():
                t["file"] = str((CASES / case / t["file"]).resolve())
        cd = tmp_path / v
        shutil.copytree(CASES / case, cd)
        cfg = yaml.safe_load((cd / "case.yaml").read_text())
        cfg["switches"] = cfg.get("switches") or {}
        fn(cfg)
        (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
        out[v] = Run(cd, tmp_path / f"o_{v}")
    on, off = out["on"], out["off"]
    assert on.sv.z_total == rel(off.sv.z_total) and on.failing() == off.failing() == []
    if case == "rts_gmlc_res":
        info = json.loads((on.out / "run.json").read_text())["pool"]
        assert [info[k] for k in ("resources_in", "resources_lp", "providers_in", "providers_lp")] == [155, 105, 72, 39]
    a, b = on.csv("price_setter"), off.csv("price_setter")
    both = (unique_hours(a) & unique_hours(b)).to_numpy()
    assert both.mean() > 0.5 and a.price.to_numpy()[both] == near(b.price.to_numpy()[both], TOL_PI)


# ================================================================ E. mutations
def mutate_lp(monkeypatch, edit):
    import capex.run as run_mod
    orig, hits = run_mod.build_lp, []

    def mutated(case, *a, **k):
        lp = orig(case, *a, **k)
        new = edit(lp)
        assert any(not np.array_equal(new[f], getattr(lp, f)) for f in new), "mutation hook is vacuous: the LP did not change"
        hits.append(1)
        return dataclasses.replace(lp, **new)
    monkeypatch.setattr(run_mod, "build_lp", mutated)
    return hits


def test_m45_uniform_eps(run, tmp_path, monkeypatch):
    assert run("T9m").failing() == []

    def edit(lp):
        q = positions(lp.cols, "res_q")
        c = lp.c.copy()
        c[q] = c[q[0]]                                          # first provider: grade eps0
        return {"c": c}
    hits = mutate_lp(monkeypatch, edit)
    bad = Run(CASES / "T9m", tmp_path / "o")
    assert hits and bad.sv.z_total == rel(76_973_244)
    assert bad.check("reserves.tiebreak").status == "fail", bad.failing()


def test_m46_member_ramp_bound_on_a_pool(run, tmp_path, monkeypatch):
    assert run("T9n").failing() == []

    def edit(lp):
        q = positions(lp.cols, "res_q")
        hi = lp.col_hi.copy()
        hi[q] = hi[q] / 2
        return {"col_hi": hi}
    hits = mutate_lp(monkeypatch, edit)
    bad = Run(CASES / "T9n", tmp_path / "o")
    assert hits and bad.sv.z_total == rel(201_480_000) and award(bad, "a1__x2", 150) == near(10)
    assert bad.check("reserves.ramp").status == "fail", bad.failing()


def _hook(monkeypatch, name, make):
    """Replace one function of the product's pooling transform; returns the list of hits (vacuity guard)."""
    import capex.pool as pool_mod
    orig, hits = getattr(pool_mod, name), []

    def patched(*a, **k):
        out, changed = make(orig, *a, **k)
        if changed:
            hits.append(1)
        return out
    monkeypatch.setattr(pool_mod, name, patched)
    return hits


def test_m43_near_identical_unit_pooled(run, tmp_path, monkeypatch):
    assert run("T9k").failing() == []

    def make(orig, case):
        got = [tuple(c) for c in orig(case)]
        merged = [("a1", "a2", "a3", "a4") if "a1" in c else c for c in got if c != ("a4",)]
        return merged, merged != got
    hits = _hook(monkeypatch, "classes", make)
    bad = Run(CASES / "T9k", tmp_path / "o")
    assert hits and "a1__x4" in lp_ids(bad.sv)
    assert bad.sv.z_total == rel(63_948_000) and hourly(bad, 320) == near(20)                  # instead of 20.01
    assert bad.check("pool.identity").status == "fail" and bad.check("pool.identity").value >= 1, bad.failing()


def test_m44_capacity_not_summed(run, tmp_path, monkeypatch):
    assert run("T9k").failing() == []

    def make(orig, values, group):
        good, bad_ = orig(values, group), np.asarray(values)[np.asarray(group.first)]
        return bad_, not np.array_equal(good, bad_)
    hits = _hook(monkeypatch, "summed", make)
    bad = Run(CASES / "T9k", tmp_path / "o")
    assert hits and bad.sv.z_total == rel(5_035_548_760)
    assert bad.check("pool.identity").status == "fail", bad.failing()


@pytest.mark.parametrize("parts", [(("a1", "a2"), ("a3",), ("a4",), ("b",)), (("a1", "a3"), ("a2",), ("a4",), ("b",)),
                                   (("a1",), ("a2",), ("a3",), ("a4",), ("b",))])
def test_any_refinement_of_the_classes_is_exact(parts):
    """A.8: the transform accepts, as an internal argument, any partition that refines the classes."""
    from capex import pool
    from capex.data import load_case
    from capex.run import solve_case
    sv = solve_case(pool.transform(load_case(CASES / "T9k").pool.source, partition=parts))
    assert len(lp_ids(sv)) == len(parts) and sv.z_total == rel(63_951_504)
