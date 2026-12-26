"""Verifier tests, G9-4: operating reserves `reserves.enabled` (formulation 7.3, 10 T9; data-schema 3.9, 5, 6 rule 15;
gate-9.md sections 2-4). Written from the spec only, before the block was built. T9f (`online_proxy`) is G9-12.

Passing today: case files equal the generator (tests/g9_toys.py), the verifier's own reference LP (scipy, not capex code)
against the closed forms of section 10, and the toys' reserve-free F-0.9 variants solved by the product.

Switches (flip them, never edit an assertion):
  BUILT_CORE  = True after G9-5 (loader, LP rows, objective, duals): Z, prices, awards, shortage, builds, A10, loader rules.
  BUILT_AUDIT = True after G9-6 (health checks, price setters, certificates, rents, outputs, mutations M36-M42).

Interface assumptions (spec gives names, not every layout; adjust the helpers only, and say so):
  * core tests read `solve_case` output only: LP blocks whose names start with `res_q`, `res_short`, `res_req`; columns in the
    order of formulation 7.3.4 (res_q: pair (r,k) with resources in file order, generators before storage, k in product
    order, then y,p,t; res_short: k, a, s, then y,p,t); `res_req` rows ordered (k,a), then y,p,t;
  * mutations edit the built LP through `capex.run.build_lp`, addressing only block names `res_q`, `res_short`, `res_req`,
    `res_head`, `res_ramp`, `res_st_soc`;
  * output files are CSV (as every current table): reserve_prices, reserve_awards, reserve_shortage, reserve_price_setter.
"""
from __future__ import annotations

import dataclasses
import hashlib

import numpy as np
import pandas as pd
import pytest
import scipy.sparse as sp
import yaml
from scipy.optimize import linprog

import g9_toys as g9

BUILT_CORE = True
BUILT_AUDIT = True

core = pytest.mark.xfail(not BUILT_CORE, strict=True, reason="Gate 9: G9-5/G9-6 not built")
audit = pytest.mark.xfail(not BUILT_AUDIT, strict=True, reason="Gate 9: G9-5/G9-6 not built")

CASES = g9.REPO / "cases"
Z_REL, ABS, BLOCK_ABS = 1e-9, 1e-6, 1e-4
VOLL, H = 10_000.0, 8760.0
W = 365 / 3
NAMES = list(g9.SPECS)                      # committed toys and fixtures
SPEC_W = {"sto": 0.9}


# ================================================================ closed forms of formulation 10 T9
# name -> Z, pi per load value, lam per (product, load value); None = not asserted pointwise (non-unique)
EXPECT = {
    "T9a": dict(z=18_396_000, pi={90: 50}, lam={"spin": {90: 30}}),
    "T9b": dict(z=233_782_500, pi={150: 50, 175: 350, 190: 900, 205: 10_000},
                lam={"spin": {150: 0, 175: 300, 190: 850, 205: 850}}),
    "T9c": dict(z=83_074_000, pi={80: 50, 88: 900, 95: 1750},
                lam={"sync": {80: 0, 88: 0, 95: 850}, "primary": {80: 0, 88: 850, 95: 850}}),
    "T9d": dict(z=17_476_200, pi={90: 50}, lam={"spin": {90: 30}}),
    "T9e": dict(z=42_187_500, pi={80: 50, 100: 1050, 110: 4050}, lam={"spin": {80: 0, 100: 1000, 110: 1000}}),
    "T9g": dict(z=17_520_000, pi={50: 20}, lam={"reg": {50: 500}, "spin": {50: 500}}),
    "T9h": dict(z=42_262_500, lam={"spin": {80: 0, 100: 1000, 110: 1000}}),
    "T9i": dict(z=467_565_000, pi={150: 50, 175: 350, 190: 900, 205: 10_000},
                lam={"spin": {150: 0, 175: 300, 190: 850, 205: 850}}),
    "T9a_lf": dict(z=40_155_840, pi={90: 50, 99.0: 50}, lam={"spin": {90: 30, 99.0: 30}}),
    "T9e_k": dict(z=40_417_500, pi={80: 50, 110: 1050}, lam={"spin": {80: 0, 110: 1000}}),
    "T9i_r": dict(z=233_782_500 * (1 + 1 / 1.07), pi={150: 50, 175: 350, 190: 900, 205: 10_000},
                  lam={"spin": {150: 0, 175: 300, 190: 850, 205: 850}}),
    "T9j_b": dict(z=161_512_500, pi={150: 50, 175: 50, 190: 50, 205: 10_000}, lam={}),
}
SHORT = {"T9b": {("spin",): {150: 0, 175: 5, 190: 20, 205: 30}},
         "T9c": {("sync",): {80: 0, 88: 0, 95: 5}, ("primary",): {80: 0, 88: 3, 95: 10}},
         "T9e": {("spin",): {80: 0, 100: 10, 110: 20}},
         "T9a": {("spin",): {90: 0}}, "T9d": {("spin",): {90: 0}}}
# awards where lambda > 0 only (F9-3-2): (resource, product) -> {load: MW}; `TOTAL` = sum over providers
AWARD = {"T9a": {("A", "spin"): {90: 20}}, "T9d": {("A", "spin"): {90: 16.5}, ("sto", "spin"): {90: 13.5}},
         "T9b": {("TOTAL", "spin"): {175: 25, 190: 10, 205: 0}},
         "T9c": {("B", "*"): {88: 12, 95: 5}},      # split between the products not unique
         "T9e": {("Peaker", "spin"): {100: 10, 110: 0}}}
GEN = {"T9a": {"A": {90: 80}, "B": {90: 10}}, "T9d": {"A": {90: 83.5}, "B": {90: 6.5}},
       "T9a_lf": {"B": {90: 8, 99.0: 18.8}}, "T9g": {"A": {50: 50}}}
BUILD = {"T9e": 110.0, "T9e_k": 120.0, "T9h": 115.0}


def at(arr, load, value):
    sel = np.isclose(load, value)
    assert sel.any(), value
    return arr[sel]


def check_values(name: str, r: dict, prices: bool = True):
    """The closed forms of section 10 on a result dict (reference LP or product): Z, x, pi, lambda, awards, shortfall, g."""
    exp, load = EXPECT[name], r["load"]
    assert r["z"] == pytest.approx(exp["z"], rel=Z_REL), "Z"
    if name in BUILD:
        assert sum(r["x"].values()) == pytest.approx(BUILD[name], rel=Z_REL), "build"
    for d, p in exp.get("pi", {}).items():
        got, want_abs = at(r["pi"], load, d), ABS
        if name == "T9e":                               # block averages (section 10)
            got, want_abs = got.mean(), BLOCK_ABS
        elif name == "T9e_k":
            want_abs = BLOCK_ABS
        assert got == pytest.approx(p, abs=want_abs), f"pi at load {d}"
    for k, by_load in exp.get("lam", {}).items():
        for d, v in by_load.items():
            assert at(r["lam"][k], load, d) == pytest.approx(v, abs=ABS), f"lambda {k} at load {d}"
    if name == "T9c":                                   # clearing price of sync = lambda_sync + lambda_primary
        for d, v in {80: 0, 88: 850, 95: 1700}.items():
            assert at(r["lam"]["sync"] + r["lam"]["primary"], load, d) == pytest.approx(v, abs=ABS)
    for (k,), by_load in SHORT.get(name, {}).items():
        for d, v in by_load.items():
            assert at(r["short"][k].sum(axis=0), load, d) == pytest.approx(v, abs=ABS), f"shortfall {k} at {d}"
    for (res, k), by_load in AWARD.get(name, {}).items():
        q = sum(v for (rr, kk), v in r["q"].items() if k in (kk, "*") and (res == "TOTAL" or rr == res))
        for d, v in by_load.items():
            assert at(q, load, d) == pytest.approx(v, abs=ABS), f"award {res} {k} at {d}"
    for res, by_load in GEN.get(name, {}).items():
        for d, v in by_load.items():
            assert at(r["g"][res], load, d) == pytest.approx(v, abs=ABS), f"g {res} at {d}"
    if name == "T9g":
        total = r["short"]["reg"].sum(axis=0) + r["short"]["spin"].sum(axis=0)
        assert total == pytest.approx(2, abs=ABS)       # split not unique
    if name == "T9d":
        assert r["soc"] == pytest.approx(15, abs=ABS) and r["ch"] == pytest.approx(0, abs=ABS)
        assert r["dis"] == pytest.approx(0, abs=ABS)
    if name == "T9e_k":
        assert at(r["lam"]["spin"], load, 100).mean() == pytest.approx(975, abs=BLOCK_ABS)
        assert at(r["pi"], load, 100).mean() == pytest.approx(1025, abs=BLOCK_ABS)


# ================================================================ reference LP (verifier's own, from the spec tables)
def reference_lp(s: dict, mutate: str | None = None, reserves: bool = True) -> dict:
    """One sparse LP over all years and periods of a toy spec, written from formulation 7.3.5-7.3.6. `mutate` seeds the
    spec's mutations M38-M42, M36, M41 in this LP so their stated wrong values can be checked today."""
    years, factors = s.get("years", [2025]), s.get("load_factor", [1.0])
    omega = [(1 + s.get("rho", 0.0)) ** -i for i in range(len(years))]
    hours = [(iy, ip, t) for iy in range(len(years)) for ip, (_, _, loads) in enumerate(s["periods"]) for t in range(len(loads))]
    n = len(hours)
    load = np.array([s["periods"][ip][2][t] * factors[iy] for iy, ip, t in hours], float)
    w = np.array([s["periods"][ip][1] for _, ip, _ in hours])
    om = np.array([omega[iy] for iy, _, _ in hours])
    res = s["resources"]
    gens, stos = [r for r in res if r["type"] != "ST"], [r for r in res if r["type"] == "ST"]
    cands = [r for r in gens if r["status"] == "candidate"]
    prods = s["products"] if reserves else []
    pairs = [(r["id"], k) for r in gens + stos for k, *_ in prods if (r["id"], k) in s["elig"]]
    keys = [(k, i) for k, *_ in prods for i in range(len(s["req"][k][2]))]
    nest = {k: set(nests.split(";")) - {""} | {k} for k, _, _, nests in prods}
    cost, lo, hi = [], [], []

    def col(c=0.0, low=0.0, up=np.inf, size=n):
        start = len(cost)
        cost.extend(np.broadcast_to(c, size))
        lo.extend(np.broadcast_to(low, size))
        hi.extend(np.broadcast_to(up, size))
        return np.arange(start, start + size)

    x = {r["id"]: col(r["cfix"], size=1)[0] for r in cands}
    gv = {r["id"]: col(om * w * r["mc"]) for r in gens}
    c_, d_, e_ = ({r["id"]: col(up=r["k0"]) for r in stos}, {r["id"]: col(up=r["k0"]) for r in stos},
                  {r["id"]: col(up=r["e0"]) for r in stos})
    u = col(om * w * VOLL, up=load)
    q = {p: col() for p in pairs}
    req = {}
    for k, i in keys:
        frac, mw, steps = s["req"][k]
        base = np.array([s["periods"][ip][2][t] for _, ip, t in hours], float) if mutate == "M42" else load
        r_ = frac * base + mw
        width, pen = steps[i]
        last = i == len(steps) - 1
        coeff = om * pen * (1.0 if mutate == "M38" else w)
        req[k] = r_
        cost_up = width * r_ if (not last or mutate == "M37") else np.inf
        q[("short", k, i)] = col(coeff, up=cost_up)
    rows_i, cols_j, vals, rhs, eq_rows = [], [], [], [], []
    nrow = 0

    def add(terms, b):
        nonlocal nrow
        for j, v in terms:
            jj = np.broadcast_to(j, n)
            rows_i.extend(range(nrow, nrow + n))
            cols_j.extend(jj)
            vals.extend(np.broadcast_to(v, n))
        rhs.extend(np.broadcast_to(b, n))
        nrow += n
        return np.arange(nrow - n, nrow)

    lam_rows = {}
    for k, *_ in prods:
        frac, _, steps = s["req"][k]
        rbar = sum(a for a, _ in steps) * req[k]
        if mutate == "M39":
            inside = [kk for kk, *_ in prods if kk in nest[k]]
        else:
            inside = [kk for kk, *_ in prods if k in nest[kk]]
        terms = [(q[p], -1.0) for p in pairs if p[1] in inside]
        terms += [(q[("short", k, i)], -1.0) for i in range(len(steps))]
        lam_rows[k] = add(terms, -rbar)
    for r in gens:
        rid = r["id"]
        mine = [k for k, *_ in prods if (rid, k) in pairs]
        head = [(gv[rid], 1.0)] + ([] if mutate == "M36" else [(q[(rid, k)], 1.0) for k in mine])
        cap = []
        if rid in x:
            cap = [(np.full(n, x[rid]), -1.0)]
        add(head + cap, r["k0"])
        taus = {k: t for k, t, *_ in prods}
        for tau in sorted({taus[k] for k in mine}):
            rr = s["elig"][(rid, mine[0])]
            if rr * tau >= 1:
                continue
            members = [k for k in mine if (taus[k] == tau if mutate == "M40" else taus[k] <= tau)]
            add([(q[(rid, k)], 1.0) for k in members] + ([(np.full(n, x[rid]), -rr * tau)] if rid in x else []),
                rr * tau * r["k0"])
    for r in stos:
        rid = r["id"]
        mine = [k for k, *_ in prods if (rid, k) in pairs]
        add([(c_[rid], 1.0), (d_[rid], 1.0)], r["k0"])
        if mine:
            add([(d_[rid], 1.0), (c_[rid], -1.0)] + [(q[(rid, k)], 1.0) for k in mine], r["k0"])
            eta = 1.0 if mutate == "M41" else 0.9
            add([(q[(rid, k)], 1.0 / eta) for k in mine] + [(e_[rid], -1.0)], 0.0)
    if "prm" in s:
        row = np.full(n, 0)
        for r in cands:
            rows_i.append(nrow)
            cols_j.append(x[r["id"]])
            vals.append(-1.0)
        rhs.append(-(s["prm"] - sum(r["k0"] for r in res)))
        prm_row, nrow = nrow, nrow + 1
    n_ub = nrow
    a_ub = sp.csr_matrix((vals, (rows_i, cols_j)), shape=(n_ub, len(cost)))
    er, ec, ev, beq = [], [], [], []

    def eq(i, j, v):
        er.append(i)
        ec.append(j)
        ev.append(v)

    for h in range(n):
        for r in gens:
            eq(h, gv[r["id"]][h], 1.0)
        for r in stos:
            eq(h, d_[r["id"]][h], 1.0)
            eq(h, c_[r["id"]][h], -1.0)
        eq(h, u[h], 1.0)
    beq.extend(load)
    row = n
    for r in stos:                                                  # cyclic SOC in every period
        rid, start = r["id"], 0
        for iy in range(len(years)):
            for _, _, loads in s["periods"]:
                m = len(loads)
                for t in range(m):
                    h, prev = start + t, start + (t - 1) % m
                    eq(row, e_[rid][h], 1.0)
                    eq(row, e_[rid][prev], -1.0)
                    eq(row, c_[rid][h], -0.9)
                    eq(row, d_[rid][h], 1 / 0.9)
                    beq.append(0.0)
                    row += 1
                start += m
    a_eq = sp.csr_matrix((ev, (er, ec)), shape=(row, len(cost)))
    sol = linprog(cost, A_ub=a_ub, b_ub=rhs, A_eq=a_eq, b_eq=beq,
                  bounds=list(zip(lo, [None if np.isinf(v) else v for v in hi])), method="highs-ds")
    assert sol.status == 0, sol.message
    y = sol.ineqlin.marginals
    out = dict(z=float(sol.fun), load=load, year=np.array([years[iy] for iy, _, _ in hours]), w=w * om,
               pi=sol.eqlin.marginals[:n] / (w * om), lam={k: -y[rows] / (w * om) for k, rows in lam_rows.items()},
               q={p: sol.x[q[p]] for p in pairs},
               short={k: np.array([sol.x[q[("short", k, i)]] for i in range(len(s["req"][k][2]))]) for k, *_ in prods},
               g={r["id"]: sol.x[gv[r["id"]]] for r in gens}, x={k: float(sol.x[j]) for k, j in x.items()},
               rbar={k: sum(a for a, _ in s["req"][k][2]) * req[k] for k, *_ in prods})
    if stos:
        rid = stos[0]["id"]
        out |= dict(soc=sol.x[e_[rid]], ch=sol.x[c_[rid]], dis=sol.x[d_[rid]])
    if "prm" in s:
        out["kappa"] = float(-y[prm_row])
    return out


# ================================================================ passing today: files and the verifier's own numbers
@pytest.mark.parametrize("name", g9.COMMITTED)
def test_committed_case_equals_generator(name):
    want = g9.render(name)
    assert sorted(p.name for p in (CASES / name).iterdir()) == sorted(want)
    for f, b in want.items():
        assert (CASES / name / f).read_bytes() == b, f
    cfg = yaml.safe_load((CASES / name / "case.yaml").read_text())
    assert cfg["formulation_version"] == "F-0.10" and cfg["switches"]["reserves.enabled"] == "on"
    for t, spec_ in cfg["tables"].items():
        assert hashlib.sha256((CASES / name / spec_["file"]).read_bytes()).hexdigest() == spec_["sha256"], t
        if t in ("deflator", "sources", "load", "periods", "finance", "reserve_requirements"):
            continue
        df = pd.read_csv(CASES / name / spec_["file"])
        assert set(g9.PROV_COLS.split(",")) <= set(df.columns), t
        if len(df):
            assert (df.method == "assumed").all() and (df.confidence == "low").all() and (df.source_id == "toy_spec").all()


@pytest.mark.parametrize("name", NAMES)
def test_reference_lp_closed_forms(name):
    r = reference_lp(g9.spec(name))
    check_values(name, r)
    if name == "T9h":
        assert r["kappa"] == pytest.approx(15_000, rel=Z_REL)


# off-switch values of section 10
OFF = {"T9a": (15_768_000, {90: 20}), "T9b": (161_512_500, {150: 50, 175: 50, 190: 50, 205: 10_000}),
       "T9d": (15_768_000, {90: 20}), "T9e": (41_585_000, {80: 50, 100: 306.25}), "T9h": (41_987_500, {}),
       "T9g": (8_760_000, {50: 20}), "T9c": (38_398_000, {80: 50, 88: 50, 95: 50}), "T9i": (323_025_000, {}),
       "T9i_r": (161_512_500 * (1 + 1 / 1.07), {}), "T9a_lf": (33_112_800, {}), "T9j_b": (161_512_500, {}),
       "T9e_k": (39_927_500, {})}


@pytest.mark.parametrize("name", NAMES)
def test_reference_lp_reserves_off(name):
    r = reference_lp(g9.spec(name), reserves=False)
    z, prices = OFF[name]
    assert r["z"] == pytest.approx(z, rel=Z_REL)
    for d, p in prices.items():
        got = at(r["pi"], r["load"], d)
        assert (got.mean() if name == "T9e" else got) == pytest.approx(p, abs=BLOCK_ABS)
    if name == "T9h":
        assert r["kappa"] == pytest.approx(60_000, rel=Z_REL)


def test_reference_lp_side_values():
    """T9d without storage, 1 MWh less; T9g per-product ramp; section 10's stated mutant values."""
    s = g9.spec("T9d")
    s["resources"], s["elig"] = s["resources"][:2], {("A", "spin"): 1}
    assert reference_lp(s)["z"] == pytest.approx(21_024_000, rel=Z_REL)
    s = g9.spec("T9d")
    s["resources"][2]["e0"] = 14
    assert reference_lp(s)["z"] - 17_476_200 == pytest.approx(236_520, rel=1e-6)
    assert reference_lp(g9.spec("T9g"), mutate="M40")["z"] == pytest.approx(8_760_000, rel=Z_REL)
    assert reference_lp(g9.spec("T9d"), mutate="M41")["z"] == pytest.approx(17_082_000, rel=Z_REL)
    assert reference_lp(g9.spec("T9a_lf"), mutate="M42")["z"] == pytest.approx(39_682_800, rel=Z_REL)
    m38 = reference_lp(g9.spec("T9b"), mutate="M38")
    assert m38["z"] == pytest.approx(162_106_500, rel=Z_REL)
    assert at(m38["lam"]["spin"], m38["load"], 175) == pytest.approx(300 / W, abs=ABS)      # "lambda = 2.47"
    m39 = reference_lp(g9.spec("T9c"), mutate="M39")
    assert m39["z"] == pytest.approx(83_074_000, rel=Z_REL)                                 # Z does not see M39
    viol = 10 - at(m39["q"][("B", "sync")] + m39["short"]["sync"].sum(axis=0), m39["load"], 95)
    assert (viol > 1).all()
    m36 = reference_lp(g9.spec("T9a"), mutate="M36")
    assert (m36["g"]["A"] + m36["q"][("A", "spin")] >= 110 - ABS).all()


def test_reference_money_closure():
    """C6 on the candidates-only toy (no existing rents, no at-max, CR=BR=SR=0); SR and reserve_shortage of T9b."""
    r = reference_lp(g9.spec("T9e"))
    lhs = float(np.sum(r["w"] * r["pi"] * r["load"]) + np.sum(r["w"] * r["lam"]["spin"] * r["rbar"]["spin"]))
    assert lhs == pytest.approx(r["z"], rel=Z_REL)
    b = reference_lp(g9.spec("T9b"))
    sr = np.sum(b["w"] * np.maximum(0, b["lam"]["spin"] - 300) * b["short"]["spin"][0])
    assert sr == pytest.approx(24_090_000, rel=Z_REL)
    assert np.sum(b["w"] * (300 * b["short"]["spin"][0] + 850 * b["short"]["spin"][1])) == pytest.approx(72_270_000, rel=Z_REL)


@pytest.mark.parametrize("name", NAMES)
def test_product_base_case_without_reserves(name, tmp_path):
    """Today's product on the F-0.9 reserve-free variant gives the reference's off values: the toy data are sound."""
    from capex.data import load_case
    from capex.run import solve_case
    cd = g9.write(g9.spec(name), tmp_path / "c", version="F-0.9", switch=None, reserves=False)
    assert solve_case(load_case(cd)).z_total == pytest.approx(OFF[name][0], rel=Z_REL)


def test_reserves_key_in_older_version_is_rejected_by_name(tmp_path):
    """7.3.1: any reserves.* key with formulation_version below F-0.10 is a DataError naming the key, also explicit off."""
    from capex.data import load_case
    from capex.errors import DataError
    for i, value in enumerate(("off", "on")):
        cd = g9.write(g9.spec("T9a"), tmp_path / str(i), version="F-0.9", switch=value)
        with pytest.raises(DataError, match=r"reserves\.enabled"):
            load_case(cd)


# ================================================================ product helpers (core: G9-5)
def block_positions(blocks: dict, prefix: str) -> np.ndarray:
    hit = sorted((b for n, b in blocks.items() if n == prefix or n.startswith(prefix + "[")), key=lambda b: b.offset)
    assert hit, f"LP has no block {prefix}"
    return np.concatenate([np.arange(b.offset, b.offset + b.size) for b in hit])


def labelled(block, values: np.ndarray) -> pd.DataFrame:
    return block.frame().assign(v=values[block.offset:block.offset + block.size])


def solve_dir(cd, s: dict) -> dict:
    """Result dict (as reference_lp) from the product's LP solve; reserve blocks read in the order of formulation 7.3.4."""
    from capex.data import load_case
    from capex.run import solve_case
    sv = solve_case(load_case(cd))
    ref_hours = reference_lp(s, reserves=False)                 # same hour order (year, period, t)
    load, w, year = ref_hours["load"], ref_hours["w"], ref_hours["year"]
    n = len(load)
    res = s["resources"]
    order = [r["id"] for r in res if r["type"] != "ST"] + [r["id"] for r in res if r["type"] == "ST"]
    pairs = [(r, k) for r in order for k, *_ in s["products"] if (r, k) in s["elig"]]
    keys = [(k, i) for k, *_ in s["products"] for i in range(len(s["req"][k][2]))]
    qv = sv.x[block_positions(sv.lp.cols, "res_q")].reshape(len(pairs), n)
    dv = sv.x[block_positions(sv.lp.cols, "res_short")].reshape(len(keys), n)
    lam = np.abs(sv.y[block_positions(sv.lp.rows, "res_req")]).reshape(len(s["products"]), n) / w
    bal = sv.lp.rows["bal"]
    bal_frame = bal.frame()
    keycols = [c for c in ("year", "period", "t") if c in bal_frame]
    pf = labelled(bal, sv.y).sort_values(keycols, kind="stable")        # toy periods sort as listed (p1, p2)
    hourly = {}
    for name in ("g", "ch", "dis", "soc"):
        f = labelled(sv.lp.cols[name], sv.x)
        for rid, grp in f.groupby("resource", sort=False):
            hourly[(name, rid)] = grp.sort_values(keycols, kind="stable").v.to_numpy()
    x = {}
    if any(r["status"] == "candidate" for r in res) and "years" not in s:
        fx = labelled(sv.lp.cols["x"], sv.x).set_index("resource").v
        x = {r["id"]: float(fx[r["id"]]) for r in res if r["status"] == "candidate"}
    out = dict(z=sv.z_total, load=load, w=w, year=year, pi=pf.v.to_numpy() / w,
               lam={k: lam[i] for i, (k, *_) in enumerate(s["products"])},
               q={p: qv[i] for i, p in enumerate(pairs)},
               short={k: dv[[j for j, key in enumerate(keys) if key[0] == k]] for k, *_ in s["products"]},
               g={rid: v for (name, rid), v in hourly.items() if name == "g"}, x=x, sv=sv)
    for r in res:
        if r["type"] == "ST":
            out |= {name: hourly[(name, r["id"])] for name in ("soc", "ch", "dis")}
    return out


def solve_toy(name: str, tmp_path, s: dict | None = None, **kw) -> dict:
    s = s or g9.spec(name)
    cd = CASES / name if name in g9.COMMITTED and s == g9.spec(name) and not kw else g9.write(s, tmp_path / "case", **kw)
    return solve_dir(cd, s)


# ---------------------------------------------------------------- core: G9-5 alone turns these green
@core
@pytest.mark.parametrize("name", NAMES)
def test_core_closed_forms(name, tmp_path):
    r = solve_toy(name, tmp_path)
    if name == "T9j_b":                                         # lambda not tested (7.3.12); pi block average, payments 0
        assert r["z"] == pytest.approx(EXPECT[name]["z"], rel=Z_REL)
        for d, p in EXPECT[name]["pi"].items():
            assert at(r["pi"], r["load"], d).mean() == pytest.approx(p, abs=0.01)
        pay = sum(float(np.sum(r["w"] * r["lam"]["spin"] * q)) for q in r["q"].values())
        assert pay == pytest.approx(0, abs=1)
        return
    check_values(name, r)


@core
def test_core_t9h_capacity_price(tmp_path):
    sv = solve_toy("T9h", tmp_path)["sv"]
    assert abs(sv.row_dual("prm")).ravel() == pytest.approx([15_000], rel=Z_REL)     # 60,000 with reserves off


@core
@pytest.mark.parametrize("name", ["T9a", "T9e", "T9h", "T9c"])
def test_core_off_copy(name, tmp_path):
    from capex.data import load_case
    from capex.run import solve_case
    cd = g9.write(g9.spec(name), tmp_path / "c", switch="off")
    sv = solve_case(load_case(cd))
    assert sv.z_total == pytest.approx(OFF[name][0], rel=Z_REL)
    assert not [n for n in (*sv.lp.rows, *sv.lp.cols) if n.startswith("res_")]
    if name == "T9h":
        assert abs(sv.row_dual("prm")).ravel() == pytest.approx([60_000], rel=Z_REL)


def in_form(name: str, form: str) -> dict:
    """The toy with `reserves.ramp_form` written explicitly (7.3.16 C; default `bound`): a staged copy, not the committed case."""
    s = g9.spec(name)
    s["switches"]["reserves.ramp_form"] = form
    return s


@core
@pytest.mark.parametrize("form", ["row", "bound"])
def test_core_column_and_row_layout(form, tmp_path):
    """7.3.4/7.3.5: res_head replaces gen_max for eligible resources (not written twice); deepest step unbounded; awards
    only for eligible pairs; ramp rows omitted when they cannot bind. 7.3.16 C and the T9g note of section 10: `row` writes both
    ramp limits of T9g as rows; `bound` writes the 5-minute limit (one award) as the upper bound 0.01 x 5 x 100 = 5 MW of `reg`
    and keeps the cumulative 10-minute limit (two awards) as a row."""
    sv = solve_toy("T9b", tmp_path, in_form("T9b", form))["sv"]
    lp = sv.lp
    assert len(block_positions(lp.cols, "res_q")) == 2 * 72 and len(block_positions(lp.cols, "res_short")) == 2 * 72
    hi = lp.col_hi[block_positions(lp.cols, "res_short")].reshape(2, 72)
    assert np.isfinite(hi[0]).all() and np.isposinf(hi[1]).all()
    assert len(block_positions(lp.rows, "res_head")) == 2 * 72
    assert lp.rows.get("gen_max") is None or lp.rows["gen_max"].size == 0
    assert not [n for n, b in lp.rows.items() if n.startswith("res_ramp") and b.size]
    assert np.isposinf(lp.col_hi[block_positions(lp.cols, "res_q")]).all()                 # an omitted limit is no bound either
    one = solve_toy("T9a", tmp_path / "a", in_form("T9a", form))["sv"].lp                        # B not eligible: keeps gen_max
    assert one.rows["gen_max"].size == 72 and len(block_positions(one.rows, "res_head")) == 72
    ramp = solve_toy("T9g", tmp_path / "g", in_form("T9g", form))["sv"].lp
    rows, q = block_positions(ramp.rows, "res_ramp"), block_positions(ramp.cols, "res_q")
    awards_per_row = np.diff(ramp.a.tocsr()[rows][:, q].tocsr().indptr)
    hi = (ramp.col_hi[q] / ramp.col_scale[q]).reshape(2, 72)                                 # reg, spin
    assert np.isposinf(hi[1]).all()                                                          # spin sits in the cumulative limit only
    if form == "row":
        assert len(rows) == 2 * 72 and sorted(awards_per_row) == [1] * 72 + [2] * 72 and np.isposinf(hi[0]).all()
    else:
        assert len(rows) == 72 and (awards_per_row == 2).all() and hi[0] == pytest.approx(5, abs=ABS)


# ---------------------------------------------------------------- core: A10 identity, selectors
def _lp(cd):
    from capex.data import load_case
    from capex.model import build_lp
    return build_lp(load_case(cd))


def assert_same_lp(a, b):
    assert a.a.shape == b.a.shape
    assert (a.a != b.a).nnz == 0
    for f in ("c", "row_lo", "row_hi", "col_lo", "col_hi"):
        assert np.array_equal(getattr(a, f), getattr(b, f)), f
    assert list(a.rows) == list(b.rows) and list(a.cols) == list(b.cols)


@core
@pytest.mark.parametrize("name", ["T9a", "T9d", "T9g", "T9h", "T9i"])
@pytest.mark.parametrize("switch", [None, "off", False])
def test_a10_off_is_f09_lp(name, switch, tmp_path):
    old = g9.write(g9.spec(name), tmp_path / "old", version="F-0.9", switch=None, reserves=False)
    new = g9.write(g9.spec(name), tmp_path / "new", switch=switch)
    (new / "ordc_curve.csv").write_text("not,a,table\n")                  # A2: off => never read, validated or hashed
    assert_same_lp(_lp(old), _lp(new))


@core
def test_a10_canonical_outputs_identical_and_ignored_tables_named(tmp_path):
    from capex.run import run_case
    out = {}
    for tag, version, switch, reserves in (("old", "F-0.9", None, False), ("off", "F-0.10", "off", True)):
        cd = g9.write(g9.spec("T9d"), tmp_path / tag, version=version, switch=switch, reserves=reserves)
        run_case(cd, tmp_path / f"out_{tag}")
        out[tag] = tmp_path / f"out_{tag}"
    files = sorted(p.name for p in out["old"].glob("*.csv"))
    assert files == sorted(p.name for p in out["off"].glob("*.csv"))
    assert not list(out["off"].glob("reserve*"))
    for f in files:
        assert (out["old"] / f).read_bytes() == (out["off"] / f).read_bytes(), f
    assert "reserve_products" in (out["off"] / "run.json").read_text()      # ignored tables are named there


@core
def test_boolean_switch_accepted(tmp_path):
    r = solve_toy("T9a", tmp_path, switch=True)
    check_values("T9a", r)


@core
def test_products_selector(tmp_path):
    """S-set selection: T9g with [spin] only: 8 MW within the 10 MW ramp, no shortfall, Z = 1000 x 8760."""
    s = g9.spec("T9g")
    cd = g9.write(s, tmp_path / "c")
    _edit_yaml(cd, lambda c: c["switches"].update({"reserves.products": ["spin"]}))
    s["products"] = [p for p in s["products"] if p[0] == "spin"]
    s["elig"] = {("A", "spin"): 0.01}
    r = solve_dir(cd, s)
    assert r["z"] == pytest.approx(8_760_000, rel=Z_REL) and r["lam"]["spin"] == pytest.approx(0, abs=ABS)
    assert len(r["q"]) == 1


def _second_curve(cd, curve="HI", penalty=25):
    df = pd.read_csv(cd / "ordc_curve.csv")
    pd.concat([df, df.assign(curve_id=curve, penalty_usd_mwh=penalty)]).to_csv(cd / "ordc_curve.csv", index=False)
    _edit_yaml(cd, lambda c: None)                       # re-pin, so the only possible error is the content


@core
def test_curve_selector(tmp_path):
    """Two curves. Penalty 25 < the opportunity cost 30: A's 10 MW of free headroom is still awarded, the other 10 MW stay
    short and B is off: lambda 25, pi = MC_A + lambda = 45 (one more MW of load takes 1 MW of reserve), Z = 2050 x 8760."""
    for curve, z, lam, pi in (("toy", 18_396_000, 30, 50), ("HI", 17_958_000, 25, 45)):
        cd = g9.write(g9.spec("T9a"), tmp_path / curve)
        _second_curve(cd)
        _edit_yaml(cd, lambda c, v=curve: c["switches"].update({"reserves.curve": v}))
        r = solve_dir(cd, g9.spec("T9a"))
        assert r["z"] == pytest.approx(z, rel=Z_REL)
        assert r["lam"]["spin"] == pytest.approx(lam, abs=ABS) and r["pi"] == pytest.approx(pi, abs=ABS)


# ---------------------------------------------------------------- core: loader rules (7.3.1, data-schema rule 15)
def _pin(cd, cfg):
    for t, spec_ in cfg["tables"].items():
        f = cd / spec_["file"]
        if f.exists():
            spec_["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


def _edit_yaml(cd, fn):
    cfg = yaml.safe_load((cd / "case.yaml").read_text())
    fn(cfg)
    _pin(cd, cfg)


def _csv(table, fn):
    def edit(cd):
        f = cd / f"{table}.csv"
        fn(pd.read_csv(f)).to_csv(f, index=False)
        _edit_yaml(cd, lambda c: None)
    return edit


def _cfg(fn):
    return lambda cd: _edit_yaml(cd, fn)


def _sw(**kw):
    return _cfg(lambda c: c["switches"].update({k.replace("__", "."): v for k, v in kw.items()}))


def _set(df, col, value, where=None):
    df = df.copy()
    df[col] = df[col].astype(object)
    df.loc[df.index if where is None else where(df), col] = value
    return df


def _penalty(value):
    return _csv("ordc_curve", lambda d: _set(d, "penalty_usd_mwh", value))


def _row(table, **change):
    """Append a copy of the first row with some columns changed."""
    return _csv(table, lambda d: pd.concat([d, pd.DataFrame([{**d.iloc[0].to_dict(), **change}])], ignore_index=True))


def _overlap(cd):
    """A second spin area over zone A with its own requirement and curve rows."""
    _row("reserve_areas", reserve_area="ar2")(cd)
    for t in ("reserve_requirements", "reserve_requirements_meta", "ordc_curve"):
        _csv(t, lambda d: pd.concat([d, d.assign(reserve_area="ar2")], ignore_index=True))(cd)


def _straddle(cd):
    """Zone B (zero load): sync area {A,B} (nests into primary) is neither inside nor apart from primary's area {A}."""
    _row("zones", zone_id="B", name="toy zone B")(cd)
    _csv("load", lambda d: pd.concat([d, d.assign(zone="B", demand_mw=0.0)], ignore_index=True))(cd)
    _row("load_meta", zone="B")(cd)
    _csv("reserve_areas", lambda d: pd.concat([d, d.assign(reserve_area="ab"),
                                               d.assign(reserve_area="ab", zone="B")], ignore_index=True))(cd)
    for t in ("reserve_requirements", "reserve_requirements_meta", "ordc_curve"):
        _csv(t, lambda d: _set(d, "reserve_area", "ab", lambda x: x.product_id == "sync"))(cd)


def _missing_table(t):
    return _cfg(lambda c: c["tables"].pop(t))


# name -> (toy, edit, regex that the DataError must match)
FAULTS = {
    **{f"missing_{t}": ("T9a", _missing_table(t), t) for t in g9.RESERVE_TABLES},
    "missing_requirement_hour": ("T9a", _csv("reserve_requirements", lambda d: d.iloc[1:]), r"(?i)requirement"),
    "missing_requirement_meta": ("T9a", _csv("reserve_requirements_meta", lambda d: d.iloc[0:0]), r"(?i)requirement"),
    "missing_eligibility_row": ("T9a", _csv("reserve_eligibility", lambda d: d[d.resource_id != "B"]), r"\bB\b"),
    "direction_down": ("T9a", _csv("reserve_products", lambda d: _set(d, "direction", "down")), r"(?i)direction|spin"),
    "unknown_product": ("T9a", _row("reserve_requirements_meta", product_id="ghost"), r"ghost"),
    "unknown_zone": ("T9a", _row("reserve_areas", zone="Q"), r"\bQ\b"),
    "unknown_resource": ("T9a", _row("reserve_eligibility", resource_id="ghost"), r"ghost"),
    "overlapping_areas": ("T9a", _overlap, r"(?i)area"),
    "straddling_area": ("T9c", _straddle, r"(?i)area|nest|straddl"),
    "nests_unknown": ("T9c", _csv("reserve_products", lambda d: _set(d, "nests_into", "ghost", lambda x: x.product_id == "sync")),
                      r"ghost"),
    "nests_cycle": ("T9c", _csv("reserve_products", lambda d: _set(d, "nests_into", "sync", lambda x: x.product_id == "primary")),
                    r"(?i)nest|cycl"),
    "steps_gap": ("T9b", _csv("ordc_curve", lambda d: _set(d, "step_s", 3, lambda x: x.step_s == 2)), r"(?i)step"),
    "penalty_equal": ("T9b", _csv("ordc_curve", lambda d: _set(d, "penalty_usd_mwh", 850, lambda x: x.step_s == 1)),
                      r"(?i)penalt|increas"),
    "penalty_decreasing": ("T9b", _csv("ordc_curve", lambda d: _set(d, "penalty_usd_mwh", 900, lambda x: x.step_s == 1)),
                           r"(?i)penalt|increas"),
    "negative_width": ("T9b", _csv("ordc_curve", lambda d: _set(d, "width_req_frac", -0.1, lambda x: x.step_s == 1)),
                       r"(?i)width"),
    "unbounded_shallow": ("T9b", _csv("ordc_curve", lambda d: _set(d, "unbounded", 1)), r"(?i)unbounded"),
    "unbounded_nowhere": ("T9b", _csv("ordc_curve", lambda d: _set(d, "unbounded", 0)), r"(?i)unbounded"),
    "voll_order": ("T9a", _penalty(9950), r"(?i)voll"),                                  # 10,000 - max MC 50, strict
    "voll_order_nested_sum": ("T9c", _penalty(5000), r"(?i)voll"),                       # an award of sync counts twice
    "eligible_without_ramp": ("T9a", _csv("reserve_eligibility", lambda d: _set(d, "ramp_frac_min", np.nan)), r"(?i)ramp"),
    "ramp_zero": ("T9a", _csv("reserve_eligibility", lambda d: _set(d, "ramp_frac_min", 0, lambda x: x.eligible == 1)),
                  r"(?i)ramp"),
    "ramp_differs": ("T9g", _csv("reserve_eligibility", lambda d: _set(d, "ramp_frac_min", 0.02, lambda x: x.product_id == "spin")),
                     r"(?i)ramp"),
    "linked_storage": ("T9d", _csv("resources", lambda d: _set(d, "long_duration", True, lambda x: x.resource_id == "sto")),
                       r"sto|(?i:link)"),
    "dcpf": ("T9a", _sw(tx__model="dcpf"), r"(?i)dcpf"),
    "unknown_selected_product": ("T9a", _sw(reserves__products=["spin", "ghost"]), r"ghost"),
    "empty_product_list": ("T9a", _sw(reserves__products=[]), r"reserves\.products"),
    "unknown_curve": ("T9a", _sw(reserves__curve="ghost"), r"ghost|reserves\.curve"),
    "two_curves_no_selector": ("T9a", _second_curve, r"(?i)curve"),
    "bad_switch_value": ("T9a", _sw(reserves__enabled="maybe"), r"reserves\.enabled"),
    "selector_with_off_products": ("T9a", _sw(reserves__enabled="off", reserves__products=["spin"]), r"reserves\.products"),
    "selector_with_off_curve": ("T9a", _sw(reserves__enabled="off", reserves__curve="toy"), r"reserves\.curve"),
    "proxy_with_off": ("T9a", _sw(reserves__enabled="off", reserves__online_proxy="on"), r"reserves\.online_proxy"),
    "proxy_not_built": ("T9a", _sw(reserves__online_proxy="on"), r"reserves\.online_proxy"),     # G9-13 removes this row
    "reserves_ordc_key": ("T9a", _sw(reserves__ordc="hard"), r"reserves\.ordc"),
}


@core
@pytest.mark.parametrize("fault", sorted(FAULTS))
def test_loader_rejects(fault, tmp_path):
    from capex.data import load_case
    from capex.errors import DataError
    toy, edit, match = FAULTS[fault]
    load_case(g9.write(g9.spec(toy), tmp_path / "control"))                  # control: the unfaulted case loads
    cd = g9.write(g9.spec(toy), tmp_path / "bad")
    edit(cd)
    with pytest.raises(DataError, match=match):
        load_case(cd)


@core
def test_loader_accepts_boundaries(tmp_path):
    """VOLL rule just inside (9,949 < 9,950); unlinked long-duration storage under storage.inter_period off; rows of an
    unselected product are ignored in every table."""
    from capex.data import load_case
    cd = g9.write(g9.spec("T9a"), tmp_path / "v")
    _penalty(9949)(cd)
    load_case(cd)
    cd = g9.write(g9.spec("T9d"), tmp_path / "s")
    FAULTS["linked_storage"][1](cd)
    _sw(storage__inter_period="off")(cd)
    load_case(cd)
    cd = g9.write(g9.spec("T9g"), tmp_path / "p")
    _sw(reserves__products=["spin"])(cd)
    _csv("ordc_curve", lambda d: _set(d, "penalty_usd_mwh", 99_999, lambda x: x.product_id == "reg"))(cd)
    load_case(cd)


# ================================================================ audit level (G9-6)
CHECKS = ["balance", "headroom", "ramp", "storage_soc", "eligibility", "ordc_order", "duals", "money", "voll_order",
          "price_setter", "nonvacuous"]


class Run:
    def __init__(self, cd, out):
        from capex.run import run_case
        self.sv, self.health, _ = run_case(cd, out)
        self.out = out

    def csv(self, name):
        assert (self.out / f"{name}.csv").exists(), f"output {name}.csv missing"
        return pd.read_csv(self.out / f"{name}.csv")

    def check(self, check_id):
        h = self.csv("health")
        s = h[h.check_id == check_id]
        assert len(s) == 1, f"health row {check_id}: {len(s)}"
        return s.iloc[0]

    def status(self, check_id):
        return self.check(check_id).status

    def failing(self):
        h = self.csv("health")
        return sorted(h.loc[h.status == "fail", "check_id"])


def run_toy(name, tmp_path, s=None, **kw) -> Run:
    s = s or g9.spec(name)
    cd = CASES / name if name in g9.COMMITTED and s == g9.spec(name) and not kw else g9.write(s, tmp_path / "case", **kw)
    return Run(cd, tmp_path / "out")


def with_load(df: pd.DataFrame, run: Run, period_col: str) -> pd.DataFrame:
    """Join an hourly output table to the hour's demand (zone_hourly)."""
    z = run.csv("zone_hourly")
    keys = ["period", "t"] + (["year"] if "year" in z else [])
    out = df.rename(columns={period_col: "period"}).merge(z[keys + ["demand_mw"]], on=keys, how="left")
    assert len(out) == len(df) and out.demand_mw.notna().all()
    return out


@audit
@pytest.mark.parametrize("name", NAMES)
def test_health_all_checks_pass(name, tmp_path):
    r = run_toy(name, tmp_path)
    for c in CHECKS:
        row = r.check(f"reserves.{c}")
        assert row.status == "pass" and row.family == "reserves", c
    assert r.failing() == []
    if "res_ramp" not in "".join(r.sv.lp.rows):                              # ramp check covers omitted rows too
        assert r.check("reserves.ramp").value == pytest.approx(0, abs=ABS)
    assert (r.csv("price_setter").primary_class != "UNEXPLAINED").all()
    assert (r.csv("reserve_price_setter")["class"] != "UNEXPLAINED").all()


@audit
def test_nonvacuous_and_vacuous(tmp_path):
    a = run_toy("T9a", tmp_path / "a").check("reserves.nonvacuous")
    assert a.value == pytest.approx(H, rel=1e-9) and not str(a.detail).startswith("vacuous")
    s = g9.spec("T9a")
    s["req"]["spin"] = (0, 0, [(1, 1000)])
    v = run_toy("T9a", tmp_path / "v", s).check("reserves.nonvacuous")
    assert v.status == "pass" and v.value == pytest.approx(0, abs=ABS) and str(v.detail).startswith("vacuous")


# (toy, load) -> set of allowed classes per reserve product
RES_CLASSES = {
    "T9a": {"spin": {90: {"OPP_COST"}}},
    "T9b": {"spin": {150: {"ZERO"}, 175: {"ORDC_STEP"}, 190: {"ORDC_STEP"}, 205: {"ORDC_STEP"}}},
    "T9c": {"sync": {80: {"ZERO"}, 88: {"ZERO"}, 95: {"ORDC_STEP"}},
            "primary": {80: {"ZERO"}, 88: {"ORDC_STEP"}, 95: {"ORDC_STEP"}}},
    "T9d": {"spin": {90: {"OPP_COST"}}},
    "T9e": {"spin": {80: {"ZERO"}, 100: {"ORDC_STEP"}, 110: {"ORDC_STEP"}}},
    "T9g": {"reg": {50: {"ORDC_STEP", "OPP_COST"}}, "spin": {50: {"ORDC_STEP", "OPP_COST"}}},
}


@audit
@pytest.mark.parametrize("name", sorted(RES_CLASSES))
def test_reserve_price_setter(name, tmp_path):
    r = run_toy(name, tmp_path)
    t = r.csv("reserve_price_setter")
    assert {"product", "reserve_area", "period_id", "t", "class", "basis", "step_s", "setter_ids", "price", "setter_cost",
            "residual", "price_lo", "price_hi"} <= set(t.columns)
    assert len(t) == 72 * len(RES_CLASSES[name]) * len(g9.spec(name)["periods"])
    t = with_load(t, r, "period_id")
    for k, by_load in RES_CLASSES[name].items():
        for d, allowed in by_load.items():
            rows = t[(t["product"] == k) & np.isclose(t.demand_mw, d)]
            assert len(rows) and set(rows["class"]) <= allowed, (k, d, set(rows["class"]))
            want = EXPECT[name]["lam"][k][d]
            assert rows.price.to_numpy() == pytest.approx(want, abs=ABS)
            assert rows.setter_cost.to_numpy() == pytest.approx(want, abs=0.01)
    if name in ("T9a", "T9d"):
        assert (t.basis == "energy").all() and t.setter_ids.str.contains("A").all()
    if name == "T9b":
        steps = {d: set(g.step_s.dropna()) for d, g in t.groupby("demand_mw")}
        assert steps[175] == {1} and steps[190] == {2} and steps[205] == {2}
    if name == "T9g":
        per_hour = t.groupby(["period", "t"])["class"].apply(lambda c: "ORDC_STEP" in set(c))
        assert per_hour.all()


# energy price setter: (class, flag that must appear, setter id)
EN_CLASSES = {
    "T9a": {90: ("MARGINAL_UNIT", None, "B")},
    "T9b": {150: ("MARGINAL_UNIT", None, "B"), 175: ("RESERVE_ORDC", "SHORTAGE", "B"),
            190: ("RESERVE_ORDC", "SHORTAGE", "B"), 205: ("VOLL", None, None)},
    "T9e": {80: ("MARGINAL_UNIT", None, "Peaker"), 100: ("RESERVE_ORDC", "SHORTAGE", "Peaker"),
            110: ("CAPACITY_RENT", "INVESTMENT_MARGIN", None)},
    "T9g": {50: ("MARGINAL_UNIT", None, "A")},
}


@audit
@pytest.mark.parametrize("name", sorted(EN_CLASSES))
def test_energy_price_setter(name, tmp_path):
    r = run_toy(name, tmp_path)
    t = with_load(r.csv("price_setter"), r, "period_id")
    assert "reserve_steps" in t.columns
    for d, (cls, flag, setter) in EN_CLASSES[name].items():
        rows = t[np.isclose(t.demand_mw, d)]
        assert set(rows.primary_class) == {cls}, (d, set(rows.primary_class))
        if flag:
            assert rows["flags"].fillna("").str.contains(flag).all()
        if setter:
            assert rows.setter_ids.str.split(",").apply(lambda ids: setter in ids).all()
        if cls == "RESERVE_ORDC":
            assert rows.reserve_steps.str.startswith("spin@ar:").all()
            assert rows.price.to_numpy() == pytest.approx(rows.setter_cost.to_numpy(), abs=0.01)


@audit
def test_step_edge_is_kink_and_capacity_rent(tmp_path):
    r = run_toy("T9e_k", tmp_path)
    res = with_load(r.csv("reserve_price_setter"), r, "period_id")
    en = with_load(r.csv("price_setter"), r, "period_id")
    priced = res[np.isclose(res.demand_mw, 100) & (res.price > 0.01)]
    assert len(priced) and set(priced["class"]) == {"KINK"}
    assert (priced.price_lo - 0.01 <= priced.price).all() and (priced.price <= priced.price_hi + 0.01).all()
    rent = en[np.isclose(en.demand_mw, 100) & (en.price > 50.01)]
    assert len(rent) and set(rent.primary_class) == {"CAPACITY_RENT"}
    assert rent["flags"].str.contains("INVESTMENT_MARGIN").all()


@audit
@pytest.mark.parametrize("name", ["T9b", "T9c", "T9i"])
def test_outputs_columns_and_values(name, tmp_path):
    r = run_toy(name, tmp_path)
    ref = reference_lp(g9.spec(name))
    year = ["year"] if name == "T9i" else []
    p, a, sh = r.csv("reserve_prices"), r.csv("reserve_awards"), r.csv("reserve_shortage")
    assert {"product", "reserve_area", "period", "t", "requirement_mw", "curve_top_mw", "award_mw", "shortfall_mw",
            "price_usd_mwh", "clearing_price_usd_mwh", "weight_hours", *year} <= set(p.columns)
    assert {"resource_id", "product", "period", "t", "reserve_area", "award_mw", "clearing_price_usd_mwh", *year} <= set(a.columns)
    assert {"product", "reserve_area", "step_s", "penalty_usd_mwh", "shortfall_mwh", "hours", "cost_usd_yr"} <= set(sh.columns)
    assert (a.award_mw > 1e-6).all()
    n_y = 2 if year else 1
    assert len(p) == 72 * n_y * len(g9.spec(name)["products"])
    for k in ref["rbar"]:
        mine = p[p["product"] == k].sort_values([*year, "period", "t"])
        assert mine.curve_top_mw.to_numpy() == pytest.approx(ref["rbar"][k], abs=ABS)
        assert mine.price_usd_mwh.to_numpy() == pytest.approx(ref["lam"][k], abs=ABS)
        assert mine.shortfall_mw.to_numpy() == pytest.approx(ref["short"][k].sum(axis=0), abs=ABS)
        assert (mine.award_mw + mine.shortfall_mw >= mine.curve_top_mw - ABS).all()
    if name == "T9c":
        sync = p[p["product"] == "sync"].merge(p[p["product"] == "primary"], on=["period", "t"], suffixes=("", "_p"))
        assert sync.clearing_price_usd_mwh.to_numpy() == pytest.approx(
            (sync.price_usd_mwh + sync.price_usd_mwh_p).to_numpy(), abs=ABS)
        assert p[p["product"] == "primary"].clearing_price_usd_mwh.to_numpy() == pytest.approx(
            p[p["product"] == "primary"].price_usd_mwh.to_numpy(), abs=ABS)
    if name == "T9b":
        assert p.requirement_mw.to_numpy() == pytest.approx(20, abs=ABS)
        s = sh.set_index("step_s").sort_index()
        assert s.shortfall_mwh.to_list() == pytest.approx([54_750, 65_700], rel=1e-9)
        assert s.hours.to_list() == pytest.approx([6570, 4380], rel=1e-9)
        assert s.cost_usd_yr.to_list() == pytest.approx([16_425_000, 55_845_000], rel=1e-9)
        o = r.csv("objective")
        line = o[o.component == "reserve_shortage"]
        assert list(line.id) == ["spin@ar"] and line.value_usd_yr.sum() == pytest.approx(72_270_000, rel=1e-9)
        assert o[o.component == "total"].value_usd_yr.sum() == pytest.approx(233_782_500, rel=1e-9)


@audit
def test_multiyear_res_cost_component(tmp_path):
    r = run_toy("T9i_r", tmp_path)
    t = r.csv("pv_cost_by_year")
    res = t[t.component == "res"].set_index("year").sort_index()
    assert res.undiscounted_usd.to_list() == pytest.approx([72_270_000] * 2, rel=1e-9)
    assert res.pv_usd.to_list() == pytest.approx([72_270_000, 72_270_000 / 1.07], rel=1e-9)


MONEY = ["T9a", "T9b", "T9c", "T9d", "T9e", "T9g", "T9h"]


@audit
@pytest.mark.parametrize("name", MONEY)
def test_money_closure_with_reserve_revenue(name, tmp_path):
    r = run_toy(name, tmp_path)
    ref = reference_lp(g9.spec(name))
    p, a, rents = r.csv("reserve_prices"), r.csv("reserve_awards"), r.csv("rents")
    assert {"reserve_rev", "rent_ramp_usd_mw_yr"} <= set(rents.columns)
    pay = a.merge(p[["product", "reserve_area", "period", "t", "weight_hours"]], on=["product", "reserve_area", "period", "t"])
    by_res = (pay.award_mw * pay.clearing_price_usd_mwh * pay.weight_hours).groupby(pay.resource_id).sum()
    got = rents.set_index("resource_id").reserve_rev
    for rid in got.index:
        assert got[rid] == pytest.approx(by_res.get(rid, 0.0), rel=1e-9, abs=1e-3), rid
    award = (p.price_usd_mwh * p.award_mw * p.weight_hours).sum()
    assert got.sum() == pytest.approx(award, rel=1e-9, abs=1e-3)
    # profit includes reserve revenue; revenue identity (check 6) with reserve rent
    assert rents.profit.to_numpy() == pytest.approx(
        (rents.energy_revenue + rents.reserve_rev + (rents.cap_rev if "cap_rev" in rents else 0)     # 7.9.4: ra.prm
         - rents.variable_cost - rents.fixed_cost).to_numpy(), rel=1e-9, abs=1e-2)
    assert rents.revenue_identity_residual.abs().max() <= 1e-2
    c6 = r.csv("build_cert_summary").set_index("term").value
    assert c6["c6_reserve_value"] == pytest.approx((p.price_usd_mwh * p.curve_top_mw * p.weight_hours).sum(), rel=1e-9)
    assert c6["c6_ordc_step_rent"] == pytest.approx(24_090_000 if name == "T9b" else 0, rel=1e-9, abs=1e-2)
    if name in ("T9e", "T9h"):                                   # candidates only: load payment + reserve value = Z (+ kappa)
        z = r.csv("zone_hourly")
        lhs = (z.lmp_usd_mwh * z.demand_mw * z.weight_hours).sum() + c6["c6_reserve_value"]
        cap = 0.0 if name == "T9e" else 15_000 * 115
        assert lhs + cap == pytest.approx(ref["z"], rel=1e-9)


@audit
def test_rent_values_storage_and_ramp(tmp_path):
    d = run_toy("T9d", tmp_path / "d").csv("rents").set_index("resource_id")
    assert d.loc["sto"].rent_pwr == pytest.approx(0, abs=ABS)
    assert d.loc["sto"].rent_en == pytest.approx(236_520, rel=1e-9)
    assert [d.loc["sto"].reserve_rev, d.loc["A"].reserve_rev] == pytest.approx([3_547_800, 4_336_200], rel=1e-9)
    g = run_toy("T9g", tmp_path / "g").csv("rents").set_index("resource_id").loc["A"]
    assert g.rent_ramp_usd_mw_yr == pytest.approx(438_000, rel=1e-9)             # 8760 x 0.1 x 500
    assert g.rent_cap_usd_mw_yr == pytest.approx(438_000, rel=1e-9)              # ramp part is inside rent_cap
    assert g.reserve_rev == pytest.approx(43_800_000, rel=1e-9)


@audit
@pytest.mark.parametrize("name,cfix", [("T9e", 60_000), ("T9e_k", 44_000), ("T9h", 60_000)])
def test_build_certificate_zero_profit_with_reserve_rent(name, cfix, tmp_path):
    r = run_toy(name, tmp_path)
    b = r.csv("build_cert").set_index("resource_id").loc["Peaker"]
    assert b.status == "interior" and bool(b["pass"]) and b.rel_gap <= 1e-9
    assert b.x == pytest.approx(BUILD[name], rel=1e-9)
    rents = r.csv("rents").set_index("resource_id").loc["Peaker"]
    assert bool(rents.zero_profit_ok)
    if name != "T9h":
        assert rents.rent_cap_usd_mw_yr == pytest.approx(cfix, rel=1e-9)
        assert rents.profit == pytest.approx(0, abs=1)
    for c in ("zero_profit", "strong_duality", "comp_slack", "dual_sign", "revenue_identity", "decomposition"):
        h = r.csv("health")
        rows = h[h.family == c] if c in set(h.family) else h[h.check_id.str.contains(c)]
        assert len(rows) and (rows.status != "fail").all(), c
    if name == "T9e":
        assert rents.reserve_rev == pytest.approx(400_000, rel=1e-6)
    if name == "T9h":
        assert r.csv("capacity_price").kappa_mw_yr.to_list() == pytest.approx([15_000], rel=1e-9)


@audit
def test_assumptions_book_names_reserve_inputs(tmp_path):
    run_toy("T9c", tmp_path)
    text = (tmp_path / "out" / "assumptions.md").read_text()
    for word in ("sync", "primary", "toy", "VOLL"):
        assert word in text, word


# ---------------------------------------------------------------- mutations M36-M42 (7.3.11): LP only, data untouched
def _mutate(toy: str, tmp_path, monkeypatch, edit, s=None) -> tuple[Run, Run]:
    """Clean run (must pass), then the same case with `edit(lp) -> dict of replaced LP fields` (must change the LP)."""
    clean = run_toy(toy, tmp_path / "clean", s)
    assert clean.failing() == []
    import capex.run as run_mod
    orig, hits = run_mod.build_lp, []

    def mutated(case, *a, **k):
        lp = orig(case, *a, **k)
        new = edit(lp)
        changed = any((new[f] != getattr(lp, f)).nnz if f == "a" else not np.array_equal(new[f], getattr(lp, f))
                      for f in new)
        assert changed, "mutation hook is vacuous: the LP did not change"
        hits.append(1)
        return dataclasses.replace(lp, **new)
    monkeypatch.setattr(run_mod, "build_lp", mutated)
    bad = run_toy(toy, tmp_path / "bad", s)
    assert hits
    return clean, bad


def _entries(lp, row_prefix):
    """COO copy of the matrix and the mask of entries in `row_prefix` rows on `res_q` columns."""
    m = lp.a.tocoo(copy=True)
    mask = np.isin(m.row, block_positions(lp.rows, row_prefix)) & np.isin(m.col, block_positions(lp.cols, "res_q"))
    return m, mask


def _rebuild(m, keep=None, data=None, extra=()):
    keep = np.ones(m.nnz, bool) if keep is None else keep
    data = m.data if data is None else data
    row, col, val = list(m.row[keep]), list(m.col[keep]), list(data[keep])
    for i, j, v in extra:
        row.append(i)
        col.append(j)
        val.append(v)
    return sp.csr_matrix((val, (row, col)), shape=m.shape)


def m36(lp):
    m, mask = _entries(lp, "res_head")
    return {"a": _rebuild(m, keep=~mask)}


def m37(lp):
    short = block_positions(lp.cols, "res_short")
    deepest = short[np.isposinf(lp.col_hi[short])]
    hi = lp.col_hi.copy()
    hi[deepest] = 20.0 * lp.col_scale[deepest]                  # T9b: Delta_S = 1.0 x 20 MW
    return {"col_hi": hi}


def m38(lp):
    c = lp.c.copy()
    c[block_positions(lp.cols, "res_short")] /= W
    return {"c": c}


def m39(lp):
    """Transpose N on T9c: move the primary award out of the `primary` row into the `sync` row (hour by hour)."""
    m, mask = _entries(lp, "res_req")
    by_row: dict[int, list[int]] = {}
    for n in np.flatnonzero(mask):
        by_row.setdefault(m.row[n], []).append(n)
    ones = {m.col[ix[0]]: row for row, ix in by_row.items() if len(ix) == 1}
    keep, extra = np.ones(m.nnz, bool), []
    for ix in (ix for ix in by_row.values() if len(ix) == 2):
        shared = next(n for n in ix if m.col[n] in ones)
        other = next(n for n in ix if n != shared)
        keep[shared] = False                                            # sync award leaves primary
        extra.append((ones[m.col[shared]], m.col[other], m.data[other]))  # primary award enters sync
    assert extra
    return {"a": _rebuild(m, keep=keep, extra=extra)}


def m40(lp):
    """Per-product ramp on T9g: the 10-minute row keeps the 10-minute product only. The 5-minute product is the one with a
    limit of its own: a one-award row (`ramp_form: row`) or a column bound (`bound`)."""
    m, mask = _entries(lp, "res_ramp")
    by_row: dict[int, list[int]] = {}
    for n in np.flatnonzero(mask):
        by_row.setdefault(m.row[n], []).append(n)
    q = block_positions(lp.cols, "res_q")
    single = {m.col[ix[0]] for ix in by_row.values() if len(ix) == 1} | set(q[np.isfinite(lp.col_hi[q])])
    assert len(single) == 72, "mutation hook is vacuous: no separate 5-minute limit"
    keep = np.ones(m.nnz, bool)
    for ix in (ix for ix in by_row.values() if len(ix) == 2):
        keep[[n for n in ix if m.col[n] in single]] = False
    return {"a": _rebuild(m, keep=keep)}


def m41(lp):
    m, mask = _entries(lp, "res_st_soc")
    return {"a": _rebuild(m, data=np.where(mask, m.data * 0.9, m.data))}


def m42(lp):
    """T9a_lf: the 2026 requirement computed on unscaled load (18 MW instead of 19.8)."""
    rows = block_positions(lp.rows, "res_req")
    lo, scale = lp.row_lo.copy(), lp.row_scale
    hit = rows[np.isclose(lo[rows] / scale[rows], 19.8)]
    assert len(hit) == 72
    lo[hit] = 18.0 * scale[hit]
    return {"row_lo": lo}


@audit
def test_m36_award_missing_from_headroom(tmp_path, monkeypatch):
    _, bad = _mutate("T9a", tmp_path, monkeypatch, m36)
    assert bad.status("reserves.headroom") == "fail", bad.failing()
    assert bad.check("reserves.headroom").value >= 10 - 1e-6     # A's award is free here, so its size is at least 110 - 100


@audit
def test_m37_deepest_step_bounded(tmp_path, monkeypatch):
    clean, bad = _mutate("T9b", tmp_path, monkeypatch, m37)
    assert bad.sv.z_total == pytest.approx(clean.sv.z_total, rel=Z_REL)       # Z does not change
    assert bad.status("reserves.ordc_order") == "fail", bad.failing()


@audit
def test_m38_shortage_cost_without_weight(tmp_path, monkeypatch):
    _, bad = _mutate("T9b", tmp_path, monkeypatch, m38)
    assert bad.sv.z_total == pytest.approx(162_106_500, rel=Z_REL)
    assert bad.status("reserves.ordc_order") == "fail", bad.failing()
    h = bad.csv("health")
    dec = h[(h.family == "decomposition") | h.check_id.str.startswith("decomposition")]
    assert (dec.status == "fail").any(), bad.failing()


@audit
def test_m39_nesting_transposed(tmp_path, monkeypatch):
    clean, bad = _mutate("T9c", tmp_path, monkeypatch, m39)
    assert bad.sv.z_total == pytest.approx(clean.sv.z_total, rel=Z_REL)       # no toy value sees it
    assert bad.status("reserves.balance") == "fail", bad.failing()


@audit
@pytest.mark.parametrize("form", ["row", "bound"])
def test_m40_ramp_per_product(form, tmp_path, monkeypatch):
    _, bad = _mutate("T9g", tmp_path, monkeypatch, m40, in_form("T9g", form))
    assert bad.sv.z_total == pytest.approx(8_760_000, rel=Z_REL)
    assert bad.status("reserves.ramp") == "fail", bad.failing()
    assert bad.check("reserves.ramp").value >= 2 - 1e-6                       # at least 12 MW > 10 MW (awards are free)


@audit
def test_m41_eta_missing_in_soc_row(tmp_path, monkeypatch):
    _, bad = _mutate("T9d", tmp_path, monkeypatch, m41)
    assert bad.sv.z_total == pytest.approx(17_082_000, rel=Z_REL)
    assert bad.status("reserves.storage_soc") == "fail", bad.failing()
    assert bad.check("reserves.storage_soc").value == pytest.approx(15 / 0.9 - 15, abs=1e-6)


@audit
def test_m42_requirement_on_unscaled_load(tmp_path, monkeypatch):
    _, bad = _mutate("T9a_lf", tmp_path, monkeypatch, m42)
    assert bad.sv.z_total == pytest.approx(39_682_800, rel=Z_REL)
    assert bad.status("reserves.balance") == "fail", bad.failing()
