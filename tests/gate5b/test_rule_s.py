"""Gate 5b rule S (formulation F-0.6 section 10; gate-5b.md section 3): on `rts_gmlc_x_green_cp` (one node, no existing
units, only CC and CT candidates) the LP separates by hour, so the builds follow the screening curve on the run's own weighted
load-duration curve. The curve code below is the verifier's own (nothing from capex); the model is judged on X0 and on
X(n) for n in {8, 12, 16, 24}, each against its own weighted curve, builds rel 1e-6 (a level within 0.5 h of a breakeven
is flagged non-unique and compared by Z only)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import yaml

import g5blib as g
import xlp

CASE = "rts_gmlc_x_green_cp"
NS = (8, 12, 16, 24)


def screening(load: np.ndarray, w: np.ndarray, cands: list[dict], voll: float):
    """Own rule S. load (N,), w (N,) weights of each modelled hour; cands sorted here by rising MC, fixed costs falling.
    Returns builds (list), flags (list of bool, True = a breakeven duration lies within 0.5 h of a load step), z_lp."""
    order = np.argsort(-load, kind="stable")
    L, W = load[order], w[order]
    cw = np.cumsum(W)                                   # weighted hours with load >= L_k (descending sort)

    def level(tau):                                     # L(tau): load level exceeded for tau weighted hours
        k = int(np.searchsorted(cw, tau - 1e-12, side="left"))
        return float(L[min(k, len(L) - 1)])

    def near_step(tau):
        return bool(np.any(np.abs(cw - tau) <= 0.5))

    cs = sorted(cands, key=lambda c: c["mc"])
    assert all(cs[i]["c"] > cs[i + 1]["c"] for i in range(len(cs) - 1)), "screening curve needs falling fixed costs"
    taus = [(cs[i]["c"] - cs[i + 1]["c"]) / (cs[i + 1]["mc"] - cs[i]["mc"]) for i in range(len(cs) - 1)]
    taus.append(cs[-1]["c"] / (voll - cs[-1]["mc"]))
    levels = [level(t) for t in taus]
    x = [levels[0]] + [levels[i] - levels[i - 1] for i in range(1, len(levels))]
    flags = [near_step(t) for t in taus]
    # LP objective of this closed form: fixed + weighted energy at each slice's MC + VOLL above the top slice
    z = sum(c["c"] * xi for c, xi in zip(cs, x))
    lo = np.zeros_like(load)
    for c, xi in zip(cs, x):
        take = np.clip(load - lo, 0.0, xi)
        z += float((w * take).sum()) * c["mc"]
        lo = lo + xi
    z += voll * float((w * np.clip(load - lo, 0.0, None)).sum())
    return cs, x, taus, flags, z


def gas_price(case_dir) -> float:
    cfg = yaml.safe_load((case_dir / "case.yaml").read_text())
    fp = pd.read_csv((case_dir / cfg["tables"]["fuel_prices"]["file"]).resolve())
    hub = pd.read_csv((case_dir / cfg["tables"]["fuel_map"]["file"]).resolve()).set_index("fuel").loc["gas", "fuel_hub"]
    p = fp.loc[fp["fuel_hub"] == hub, "price_usd_mmbtu"]
    assert p.nunique() == 1, "rule S needs a constant gas price"
    return float(p.iloc[0])


def candidates(case_dir):
    cd = g.c_data(case_dir).set_index("resource_id")
    res = pd.read_csv(case_dir / "resources.csv").set_index("resource_id")
    price = gas_price(case_dir)
    out = []
    for rid, r in res.iterrows():
        out.append(dict(id=rid, c=float(cd.loc[rid, "c_p"]), mc=r["heat_rate_mmbtu_mwh"] * price + r["vom_usd_mwh"]))
    return out


def judge(sv, load, w, case_dir):
    cands = candidates(case_dir)
    voll = float(sv.case.voll)
    cs, x, taus, flags, z = screening(load, w, cands, voll)
    got = {rid: float(v) for rid, v in zip(sv.case.gen.ids, sv.var("x"))}
    return cs, x, taus, flags, z, got


def test_rule_s_breakeven_durations_match_the_spec():
    cs = candidates(g.CASES / CASE)
    cc = next(c for c in cs if c["id"].endswith("cc"))
    ct = next(c for c in cs if c["id"].endswith("ct"))
    assert cc["c"] == pytest.approx(158_938.0, abs=1.0) and ct["c"] == pytest.approx(129_762.0, abs=1.0)
    # The spec quotes MC 27.90 / 43.34 and tau 1,888.7 h from a rounded gas price of 3.89 $/MMBtu; the case file carries
    # 3.88722 (MC 27.8782 / 43.3173, tau 1,889.74 h). Rule S uses the case's own data, so the spec figures are checked to
    # their rounding only (reported as a spec ambiguity, not a model finding).
    assert cc["mc"] == pytest.approx(27.90, abs=0.03) and ct["mc"] == pytest.approx(43.34, abs=0.03)
    assert (cc["c"] - ct["c"]) / (ct["mc"] - cc["mc"]) == pytest.approx(1888.7, abs=1.5)
    assert ct["c"] / (10_000.0 - ct["mc"]) == pytest.approx(13.03, abs=0.01)
    assert g.crf(0.07, 30) == pytest.approx(0.080586, abs=1e-6)


def test_rule_s_screening_code_on_a_hand_case():
    """The curve code reproduces gate-5b section 3 T5b_screen (3 techs + VOLL 500): Base 80, Mid 80, Peak 40, Z = 60,589,000."""
    load = np.array([230.0] + [200.0] * 5 + [160.0] * 18 + [120.0] * 24 + [80.0] * 24)
    w = np.full(72, 365.0 / 3.0)
    cs, x, taus, flags, z = screening(load, w, [dict(id="base", c=300e3, mc=10.0), dict(id="mid", c=150e3, mc=30.0),
                                                dict(id="peak", c=80e3, mc=70.0)], 500.0)
    assert [c["id"] for c in cs] == ["base", "mid", "peak"]
    assert x == pytest.approx([80.0, 80.0, 40.0], rel=1e-12)
    assert taus == pytest.approx([7500.0, 1750.0, 80e3 / 430.0])
    assert z == pytest.approx(60_589_000.0, rel=1e-9)


def test_rule_s_x0(solved):
    sv = solved(CASE)
    d = g.CASES / CASE
    p = xlp.read_case(d)                                  # own CSV read of the full-year period set
    load, w = p.D[0].ravel(), np.repeat(p.w, xlp.H)
    assert np.allclose(sv.case.demand[0].ravel(), load) and np.allclose(np.repeat(sv.case.w, 72), w)
    cs, x, taus, flags, z, got = judge(sv, load, w, d)
    assert min(x) > 0, "non-vacuity (Q3g): CC and CT both build"
    if any(flags):
        assert sv.z_lp == pytest.approx(z, rel=1e-6)
    else:
        for c, xi in zip(cs, x):
            assert got[c["id"]] == pytest.approx(xi, rel=1e-6), (c["id"], got[c["id"]], xi)
        assert sv.z_lp == pytest.approx(z, rel=1e-9)


@pytest.mark.parametrize("n", NS)
def test_rule_s_x_n(n, staged_solve):
    sv, d = staged_solve(CASE, f"x{n}", switches=g.x_switches(n), version="F-0.5")
    case_dir = g.CASES / CASE
    load, w = sv.case.demand[0].ravel(), np.repeat(sv.case.w, 72)       # the run's own modelled hours (post-aggregation)
    cs, x, taus, flags, z, got = judge(sv, load, w, case_dir)
    assert min(x) > 0, f"non-vacuity at n={n}"
    # LP objective equals the closed-form objective whatever the flags
    assert sv.z_lp == pytest.approx(z, rel=1e-7), (sv.z_lp, z)
    if any(flags):
        return                                           # non-unique level: compared by Z only (done above)
    for c, xi in zip(cs, x):
        assert got[c["id"]] == pytest.approx(xi, rel=1e-6), (n, c["id"], got[c["id"]], xi)


def test_rule_s_x16_with_shoulder_k4(staged_solve):
    """gate-6.md section 3 rule 4 (G6-4r, DECISIONS 98): rule S stays exact on `_green_cp` with `ts.shoulder` on at the frozen
    (N, k) = (16, 4), H = 100 (formulation F-0.7 7.1.3a). The four shoulder blocks enter with w = 1, so the run's own weighted
    curve (post-aggregation hours and weights) is the reference, exactly as for X(n)."""
    sw = {**g.x_switches(16), "ts.shoulder.k": 4, "ts.shoulder.hours": 100}
    sv, d = staged_solve(CASE, "x16k4", switches=sw, version="F-0.7")
    load, w = sv.case.demand[0].ravel(), np.repeat(sv.case.w, 72)
    assert int((sv.case.w == 1.0).sum()) >= 4, "the four shoulder periods carry w = 1"
    cs, x, taus, flags, z, got = judge(sv, load, w, g.CASES / CASE)
    assert min(x) > 0, "non-vacuity at (16, 4)"
    assert sv.z_lp == pytest.approx(z, rel=1e-7), (sv.z_lp, z)
    if any(flags):
        return
    for c, xi in zip(cs, x):
        assert got[c["id"]] == pytest.approx(xi, rel=1e-6), (c["id"], got[c["id"]], xi)
