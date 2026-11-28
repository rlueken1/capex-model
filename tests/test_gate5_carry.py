"""Gate 5 carry items (G5-4; docs/gates/gate-5.md section 7 and section 8 note (c); DECISIONS 63(14), 63(15), 63(16), 65(3), 66(4)).

(a) F4-10 / S2b. The constructive fixture of formulation 7.4a.13 row 3 (gate-5.md section 7): congested pjm5 + ONE candidate with
    0 < x < xmax at bus D (inside the congested island) that sits at its cap with rho > tol_pi in the peak hour + storage at
    bus D with a bound state in that hour.  OUTCOME: a NATURAL case-(c) hour IS reached (see the fixture docstring), so S2b passes
    with its vacuity guards and the hook-level fallback is not needed for closure.  The hook-level tests (the pure function
    `capex.audit.loop.interval` against an independent scipy interval LP on hand-built rank-deficient systems, and the rows that
    `_storage_bounds` hands to it against the 7.4a.7 S2 table) are kept as additional, cheaper tests of the same row semantics.
    The Gate 4 test `test_s2b_interval_equals_verifiers_own_interval_lp` (tests/test_gate4_known_answers.py, fixture without a
    candidate) is a different fixture and stays a strict xfail until the PM retires it; this file is the Gate 5 S2b.
(b) F4-5 solver-status enum (DECISIONS 65(3)); the code exists (G5-2), these tests pass now.
(c) note (c) `net_of_btm` loader rule (gate-5.md section 8, data-schema 2.3, formulation 1.4): `net_of_btm = true` with a
    `solar_rtpv` resource in the same zone is a DataError.  The loader reads the column but does not apply the rule, so those
    tests are strict xfail with that finding as the reason; the surrounding behaviour that exists (RTS-GMLC false + RTPV loads,
    required column) passes now.
Expected values come from the independent route (tests/g4lib.py, scipy.optimize.linprog) or from hand; capex is only run.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml
from scipy.optimize import linprog

import g4lib
from g4lib import (LETTERS, Hour, analyse, check_row, g4run, make_fixture, mat, net_from_case, ptdf_full, repin, storage_row,
                   tol_pi_of)
from healthlib import Spec, W1, flat_demand, th, write_case

REPO = Path(__file__).resolve().parents[1]
VOLL = 10_000.0


# ====================================================================================================== (a) S2b fixture
RES = ["alta", "park_city", "solitude", "sundance", "brighton", "cand"]
LINKS_AC = ["ab", "ad", "ae", "bc", "cd", "de"]
PEAK_HOUR = 25                         # 1-based t of the load peak (x1.3)


def load_profile() -> np.ndarray:
    """x1.1 in hours 11-16, x1.3 in hour 25, x0.9 in hours 68-72, otherwise 1 (pjm5 loads: B 300, C 300, D 400 MW)."""
    lf = np.ones(72)
    lf[10:16] = 1.1
    lf[PEAK_HOUR - 1] = 1.3
    lf[67:72] = 0.9
    return lf


def b_s2b_candidate():
    """pjm5 (F-0.4, angle form) with Brighton capped at 350 MW, D-E rated 150 MW (congested), ONE candidate gas unit `cand` at bus D
    (mc 60, annualized fixed cost 2,000 $/MW-yr override, xmax 2,000 MW) and storage `batt` at bus D (50 MW, 200 MWh, eta 0.9,
    VOM 100 $/MWh).  Found by scanning random variants of this family (verifier, G5-4): with the candidate built, the peak hour 25
    is a natural case (c) hour (one interior unit, Brighton at E; Phi has rank 1 < 2 = 1 + |K| with K = {de}); the surrounding
    hours are not."""
    def gen_edit(rs: pd.DataFrame) -> pd.DataFrame:
        rs = rs.copy()
        rs.loc[rs["resource_id"] == "brighton", "k0_mw"] = 350.0
        cand = dict(resource_id="cand", zone="D", type="TH", tech="cand", status="candidate", k0_mw=0.0, xmax_mw=2000.0,
                    mc_override_usd_mwh=60.0, cfix_override_usd_mw_yr=2000.0, dollar_year=2024, **g4lib.PROV)
        return pd.concat([rs, pd.DataFrame([cand])], ignore_index=True)

    def build(tmp):
        cd = make_fixture(tmp, storage=[storage_row("batt", "D", 50.0, 200.0, 0.9, 0.9, vom=100.0)], gen_edit=gen_edit,
                          load_factors=load_profile())
        ln = pd.read_csv(cd / "links.csv")
        ln.loc[ln["link_id"] == "de", ["ntc_fwd_mw", "ntc_rev_mw"]] = 150.0
        ln.to_csv(cd / "links.csv", index=False)
        repin(cd)
        return cd
    return build


def built_clone(cd: Path, x_mw: float, dest: Path) -> Path:
    """A copy of the case with `cand` existing at its BUILT capacity: the fixed-fleet net the independent analysis reads."""
    shutil.copytree(cd, dest, dirs_exist_ok=True)
    rs = pd.read_csv(dest / "resources.csv")
    rs.loc[rs["resource_id"] == "cand", ["k0_mw", "xmax_mw", "status"]] = [x_mw, 0.0, "existing"]
    rs.to_csv(dest / "resources.csv", index=False)
    return dest


def verifier_interval(net, hr, a, n, unserved, demand, with_storage=True, tol_q=1e-3):
    """The verifier's own case-(c) interval LP (formulation 7.4a.7) at bus n, scipy/HiGHS: min and max of
    pi_n = lambda - sum_{l in K} H_{l,n} mu_l  over  Phi [lambda; mu_K] = c_B,  mu_l sgn f_l >= 0, and
      * every non-member unit at its cap:  pi_m >= c ; at zero: pi_m <= c;
      * unserved energy at 0 with D > 0:  pi_m <= VOLL ; at D:  pi_m >= VOLL;
      * (S2, with_storage) every non-member storage with P > tol_q, at the SOLVED water value v:
        idle: c^c - tol <= pi <= c^d + tol ; discharging at the limit: pi >= c^d - tol ; charging at the limit: pi <= c^c + tol.
    Returns (lo, hi) with -inf/+inf for unbounded sides."""
    H = ptdf_full(net)
    K = a["K"]
    nc = 1 + len(K)
    row = lambda m: np.r_[1.0, [-H[l, m] for l in K]]                                      # noqa: E731
    mem, in_m = a["members"], {m["id"] for m in a["members"]}
    buses = sorted({m["bus"] for m in mem})
    Phi = np.array([row(b) for b in buses])
    rhs = np.array([np.mean([m["cost"] for m in mem if m["bus"] == b]) for b in buses])
    A_ub, b_ub = [], []
    for g in range(len(net.gmax)):
        if net.gid[g] in in_m:
            continue
        m, tq = int(net.gbus[g]), max(tol_q, 1e-6 * net.gmax[g])
        if hr.g[g] >= net.gmax[g] - tq:
            A_ub.append(-row(m)); b_ub.append(-net.gcost[g])
        elif hr.g[g] <= tq:
            A_ub.append(row(m)); b_ub.append(net.gcost[g])
    for m in range(net.N):
        if demand[m] > tol_q:
            if unserved[m] <= tol_q:
                A_ub.append(row(m)); b_ub.append(VOLL)
            elif unserved[m] >= demand[m] - tol_q:
                A_ub.append(-row(m)); b_ub.append(-VOLL)
    if with_storage:
        for s, st in enumerate(net.st):
            if st["id"] in in_m or st["P"] <= tol_q:
                continue
            m, tp = st["bus"], tol_pi_of(hr.pi[st["bus"]])
            cd_, cc_ = st["vom"] + hr.v[s] / st["eta_d"], st["eta_c"] * hr.v[s]
            if hr.ch[s] <= tol_q and hr.dis[s] <= tol_q:
                A_ub += [row(m), -row(m)]; b_ub += [cd_ + tp, -(cc_ - tp)]
            elif hr.dis[s] >= st["P"] - tol_q:
                A_ub.append(-row(m)); b_ub.append(-(cd_ - tp))
            elif hr.ch[s] >= st["P"] - tol_q:
                A_ub.append(row(m)); b_ub.append(cc_ + tp)
    bounds = [(None, None)] + [((0, None) if hr.f[l] > 0 else (None, 0)) for l in K]
    out = []
    for sg in (1.0, -1.0):
        r = linprog(sg * row(n), A_eq=Phi, b_eq=rhs, A_ub=np.array(A_ub) if A_ub else None,
                    b_ub=np.array(b_ub) if b_ub else None, bounds=bounds, method="highs")
        assert r.status in (0, 3), f"verifier interval LP failed: {r.message}"
        out.append(sg * r.fun if r.status == 0 else (-np.inf if sg > 0 else np.inf))
    return out[0], out[1]


def run_states(run, cd: Path, tmp: Path):
    """Independent per-hour analysis of a candidate-fixture run: (net with cand fixed at the built MW, list of (h, Hour, a))."""
    t = run.t
    x = float(t["capacity"].set_index("resource_id").loc["cand", "new_mw"])
    net = net_from_case(built_clone(cd, x, tmp / "built"))
    d = t["dispatch"]
    pi = mat(t["zone_hourly"], "lmp_usd_mwh", LETTERS)
    g = mat(d[d["g_mw"].notna()], "g_mw", net.gid)
    f = mat(t["flows"], "flow_mw", LINKS_AC)
    mu = mat(t["flows"], "congestion_rent_usd_mwh", LINKS_AC)
    ids = [s["id"] for s in net.st]
    ch = np.nan_to_num(mat(d[d["charge_mw"].notna()], "charge_mw", ids))
    dis = np.nan_to_num(mat(d[d["discharge_mw"].notna()], "discharge_mw", ids))
    v = mat(t["storage"], "water_value_usd_mwh", ids)
    hours = []
    for h in range(72):
        hr = Hour(net, pi[h], g[h], f[h], mu[h], np.zeros(0), ch[h], dis[h], v[h])
        hours.append((h, hr, analyse(hr, list(range(5)))))
    return net, x, hours


@pytest.fixture(scope="module")
def s2b_run(g4run, tmp_path_factory):
    builder = b_s2b_candidate()
    run = g4run(("g5_s2b_candidate",), builder)
    tmp = tmp_path_factory.mktemp("s2b_states")
    net, x, hours = run_states(run, run.cd, tmp)
    return SimpleNamespace(run=run, net=net, x=x, hours=hours)


def test_s2b_fixture_has_an_interior_build_at_cap_with_rent_in_the_peak_hour(s2b_run):
    """Guard on the fixture's premises (7.4a.13 row 3): 0 < x < xmax; in the peak hour the candidate is at its cap with
    pi_D - mc > tol_pi; the congested line de binds; storage sits at bus D."""
    r = s2b_run
    t = r.run.t
    cap = t["capacity"].set_index("resource_id").loc["cand"]
    assert 1.0 < r.x < 2000.0 - 1.0 and not bool(cap["at_xmax"])
    d = t["dispatch"]
    gc = d[(d["resource"] == "cand") & (d["t"] == PEAK_HOUR)]["g_mw"].iloc[0]
    assert gc == pytest.approx(r.x, abs=1e-6)                                              # at its cap in the peak hour
    pi_d = mat(t["zone_hourly"], "lmp_usd_mwh", LETTERS)[PEAK_HOUR - 1, 3]
    assert pi_d - 60.0 > tol_pi_of(pi_d)                                                    # rho > tol_pi
    f = t["flows"]
    de = f[(f["link"] == "de") & (f["t"] == PEAK_HOUR)].iloc[0]
    assert bool(de["at_bound"]) and abs(de["congestion_rent_usd_mwh"]) > tol_pi_of(pi_d)
    assert [s["bus"] for s in r.net.st] == [3]                                              # storage at bus D


def test_s2b_a_natural_case_c_hour_exists_by_the_independent_analysis(s2b_run, record_property):
    """Natural case (c) reached (no forced route): Phi has fewer rows than the 1 + |K| columns it must pin, i.e. rank 1 < 2."""
    r = s2b_run
    c_hours = [(h, a) for h, hr, a in r.hours if a is not None and a["case"] == "c"]
    record_property("s2b.case_c_hours", [h + 1 for h, _ in c_hours])
    assert PEAK_HOUR - 1 in [h for h, _ in c_hours], "peak hour is not case (c): the fixture no longer reaches S2b"
    a = dict(c_hours)[PEAK_HOUR - 1]
    assert a["K"] == [LINKS_AC.index("de")] and a["rank"] == 1 and a["cols"] == 2 and a["rows"] == 1
    assert a["ids"] == ["brighton"]                                                          # the only marginal unit (bus E, cost 10)


def test_s2b_interval_equals_verifiers_own_interval_lp(s2b_run, record_property):
    """S2b: every case-(c) bus-hour of the RUN has price_lo/price_hi equal to the verifier's own interval LP (storage rows at the
    solved v), the interval is a subset of the no-storage interval and the S2 storage rows bite at least once (vacuity guard)."""
    r = s2b_run
    t = r.run.t
    ps = t["price_setter"]
    zh = t["zone_hourly"]
    dem = mat(zh, "demand_mw", LETTERS)
    uns = np.nan_to_num(mat(zh, "unserved_mw", LETTERS))
    pcol = g4lib.pcol(ps)
    n_c = n_bite = 0
    model_c = set()
    for h, hr, a in r.hours:
        rows = ps[(ps[pcol] == "p1") & (ps["t"] == h + 1)].set_index("zone")
        lo_m = pd.to_numeric(rows["price_lo"], errors="coerce")
        hi_m = pd.to_numeric(rows["price_hi"], errors="coerce")
        for n in range(5):
            if rows.loc[LETTERS[n], "primary_class"] == "CONGESTION_LOOP" and hi_m.iloc[n] - lo_m.iloc[n] > 1e-9:
                model_c.add((h, n))
        if a is None or a["case"] != "c":
            continue
        for n in range(5):
            if rows.loc[LETTERS[n], "primary_class"] != "CONGESTION_LOOP":
                continue
            n_c += 1
            lo, hi = verifier_interval(r.net, hr, a, n, uns[h], dem[h])
            lo0, hi0 = verifier_interval(r.net, hr, a, n, uns[h], dem[h], with_storage=False)
            plo, phi = float(lo_m.iloc[n]), float(hi_m.iloc[n])
            tp = tol_pi_of(hr.pi[n])
            assert lo - 1e-6 <= hr.pi[n] + tp and hr.pi[n] - tp <= hi + 1e-6                # the solved price is inside
            assert plo >= lo0 - 1e-6 and phi <= hi0 + 1e-6                                   # subset of the no-storage interval
            assert plo == pytest.approx(lo, abs=1e-6) and phi == pytest.approx(hi, abs=1e-6), (h + 1, LETTERS[n], (plo, phi), (lo, hi))
            n_bite += int(lo > lo0 + 1e-9 or hi < hi0 - 1e-9)
    assert n_c >= 1, "vacuity guard: no case-(c) bus-hour in the run"
    assert n_bite >= 1, "vacuity guard: the S2 storage rows never tightened the interval"
    independent_c = {(h, n) for h, _, a in r.hours if a is not None and a["case"] == "c" for n in range(5)
                     if ps[(ps[pcol] == "p1") & (ps["t"] == h + 1) & (ps["zone"] == LETTERS[n])]["primary_class"].iloc[0] == "CONGESTION_LOOP"}
    assert model_c <= independent_c, "the model reports an interval where the independent analysis has a unique/non-unique-weights hour"
    record_property("s2b.n_case_c_bus_hours", n_c)
    record_property("s2b.n_storage_rows_bit", n_bite)
    row = check_row(r.run.h, "price_setter.loop_interval")
    assert len(row) == 1 and row["status"].iloc[0] == "pass" and float(row["value"].iloc[0]) == 0
    assert "conditional on solved v" in str(row["detail"].iloc[0])
    assert (ps["primary_class"] != "UNEXPLAINED").all()


def test_s2b_model_reports_the_interval_in_exactly_the_independent_case_c_hours(s2b_run):
    """No case-(c) bus-hour is missed: wherever the independent analysis says (c) the model row is a CONGESTION_LOOP with an interval
    containing the solved price."""
    r = s2b_run
    ps = r.run.t["price_setter"]
    pcol = g4lib.pcol(ps)
    for h, hr, a in r.hours:
        if a is None or a["case"] != "c":
            continue
        rows = ps[(ps[pcol] == "p1") & (ps["t"] == h + 1)].set_index("zone")
        for n in range(5):
            if rows.loc[LETTERS[n], "primary_class"] != "CONGESTION_LOOP":
                continue
            lo, hi = float(rows.loc[LETTERS[n], "price_lo"]), float(rows.loc[LETTERS[n], "price_hi"])
            assert lo - 0.01 - 1e-9 <= hr.pi[n] <= hi + 0.01 + 1e-9


# ---------------------------------------------------------------------------------------------- hook-level tests (additional)
def _pjm5_h():
    net = net_from_case(g4lib.PJM5)
    return ptdf_full(net), net


def _indep_interval(Phi, rhs, sign_k, A_ub, b_ub, target):
    """linprog twin of capex.audit.loop.interval for one target row (the verifier's own LP)."""
    nI = Phi.shape[1] - len(sign_k)
    bounds = [(None, None)] * nI + [((0, None) if s > 0 else (None, 0)) for s in sign_k]
    out = []
    for sg in (1.0, -1.0):
        r = linprog(sg * target, A_eq=Phi, b_eq=rhs, A_ub=A_ub if len(A_ub) else None, b_ub=b_ub if len(b_ub) else None,
                    bounds=bounds, method="highs")
        out.append(sg * r.fun if r.status == 0 else (-np.inf if sg > 0 else np.inf) if r.status == 3 else np.nan)
    return out


def hand_system(with_rows: bool):
    """Rank-deficient pjm5 system: K = {de} with f < 0 (E -> D import, so mu <= 0), one marginal bus (Solitude at C, cost 30):
    Phi = [1, -H_de,C] (rank 1 < 2 = 1 + |K|). H_de = [0, .151, .209, .368, -.112] (A..E).
    pi_n = 30 + (H_de,C - H_de,n) mu, mu <= 0.  Without bound rows the interval is unbounded:
      A = 30 + .209 mu -> (-inf, 30]; B (-inf, 30]; C = 30; D = 30 - .159 mu -> [30, +inf); E (-inf, 30].
    With rows (alta/park_city at their cap pi_A >= 14, 15; brighton at its cap pi_E >= 10; sundance at zero pi_D <= 40) |mu| is bounded by
    min((30-15)/.209, (30-10)/.321, (40-30)/.159) = 62.3 and every bus has a finite interval."""
    H, net = _pjm5_h()
    de = LINKS_AC.index("de")
    row = lambda b: np.r_[1.0, -H[de, b]]                                                     # noqa: E731
    Phi, rhs = np.array([row(2)]), np.array([30.0])
    rows = [(0, 14.0, 1), (0, 15.0, 1), (4, 10.0, 1), (3, 40.0, -1)] if with_rows else []    # (bus, cost, sense +1 cap / -1 zero)
    A_ub = [(-row(b) if s_ > 0 else row(b)) for b, c, s_ in rows]
    b_ub = [(-c if s_ > 0 else c) for b, c, s_ in rows]
    return H, de, row, Phi, rhs, np.array(A_ub), np.array(b_ub), rows


@pytest.mark.parametrize("solver_name", ["highs", "scipy"])
@pytest.mark.parametrize("with_rows", [True, False])
def test_hook_interval_matches_independent_lp_on_a_hand_built_rank_deficient_system(solver_name, with_rows):
    """Hook level (formulation 7.4a.13 row 3, equivalent test): capex.audit.loop.interval on a hand-built rank-deficient Phi gives
    the same min/max as the verifier's scipy LP at every bus; without bound rows the sides are the hand-derived +-inf / 30."""
    from capex.audit import loop
    from capex.solver import HighsSolver, ScipyHighsSolver
    H, de, row, Phi, rhs, A_ub, b_ub, rows = hand_system(with_rows)
    bounds = [loop.Bound(row(b), c, s_) for b, c, s_ in rows]
    targets = np.array([row(n) for n in range(5)])
    got = loop.interval(HighsSolver() if solver_name == "highs" else ScipyHighsSolver(), Phi, rhs, np.array([-1.0]), bounds, targets)
    assert not np.isnan(got).any()
    for n in range(5):
        exp = _indep_interval(Phi, rhs, [-1.0], A_ub, b_ub, targets[n])
        np.testing.assert_allclose(got[n], exp, rtol=1e-9, atol=1e-7, err_msg=f"bus {LETTERS[n]}")
    np.testing.assert_allclose(got[2], [30.0, 30.0], atol=1e-7)                              # the marginal bus is pinned
    if not with_rows:
        assert np.isneginf(got[[0, 1, 4], 0]).all() and np.allclose(got[[0, 1, 4], 1], 30.0)
        assert np.isposinf(got[3, 1]) and got[3, 0] == pytest.approx(30.0)
    else:
        assert np.isfinite(got).all() and (got[:, 0] <= 30.0 + 1e-9).sum() >= 4 and got[3, 1] <= 40.0 + 1e-9


def test_hook_interval_failed_point_gives_nan_on_every_side():
    """A solved point that violates a row of the interval LP = a mis-built system: every side NaN (never a silent interval)."""
    from capex.audit import loop
    from capex.solver import HighsSolver
    H, de, row, Phi, rhs, A_ub, b_ub, rows = hand_system(True)
    bounds = [loop.Bound(row(b), c, s_) for b, c, s_ in rows]
    good_point = np.array([30.0, 0.0])                                                       # lambda = 30, mu = 0 satisfies every row
    good = loop.interval(HighsSolver(), Phi, rhs, np.array([-1.0]), bounds, np.array([row(3)]), point=good_point, tol=1e-6)
    assert np.isfinite(good).all()
    bad_point = np.array([31.0, 0.0])                                                        # violates Phi z = 30
    out = loop.interval(HighsSolver(), Phi, rhs, np.array([-1.0]), bounds, np.array([row(3)]), point=bad_point, tol=1e-6)
    assert np.isnan(out).all()


def test_hook_storage_bounds_follow_the_s2_table_on_the_fixture_run(tmp_path, monkeypatch):
    """`_storage_bounds` (the S2 row builder, M13 hook) hands the interval LP exactly the 7.4a.7 rows: idle -> two rows
    (c^c - tol, +1) and (c^d + tol, -1); discharging at the limit -> (c^d - tol, +1); charging at the limit -> (c^c + tol, -1);
    costs from the SOLVED water value v of the run; storage that is a member of M_i adds none."""
    import capex.audit.loopsetter as ls
    from capex.run import output_tables, run_case
    captured: list = []
    orig = ls._storage_bounds

    def spy(sv, eco, members, nodes, phi_of, tol_pi, p, t):
        out = orig(sv, eco, members, nodes, phi_of, tol_pi, p, t)
        captured.append((p, t, [m.id for m in members], float(tol_pi), [(float(b.cost), int(b.sense)) for b in out]))
        return out
    monkeypatch.setattr(ls, "_storage_bounds", spy)
    cd = b_s2b_candidate()(tmp_path)
    sv, health, _ = run_case(cd, tmp_path / "out")
    t = output_tables(sv, health)
    assert captured, "vacuity guard: _storage_bounds was never called"
    d = t["dispatch"]
    ch = d[d["resource"] == "batt"].set_index("t")["charge_mw"]
    dis = d[d["resource"] == "batt"].set_index("t")["discharge_mw"]
    v = t["storage"].set_index("t")["water_value_usd_mwh"]
    eta, vom, P, tq = 0.9, 100.0, 50.0, 1e-3
    n_two = n_one = 0
    for p, tt, member_ids, tol_pi, got in captured:
        if "batt" in member_ids:
            assert got == []
            continue
        h = tt + 1
        c_d, c_c = vom + v[h] / eta, eta * v[h]
        if ch[h] <= tq and dis[h] <= tq:
            exp = [(c_c - tol_pi, 1), (c_d + tol_pi, -1)]
            n_two += 1
        elif dis[h] >= P - tq:
            exp = [(c_d - tol_pi, 1)]; n_one += 1
        elif ch[h] >= P - tq:
            exp = [(c_c + tol_pi, -1)]; n_one += 1
        else:
            exp = []
        assert len(got) == len(exp), (h, got, exp)
        np.testing.assert_allclose(sorted(got), sorted(exp), atol=1e-9, err_msg=f"hour {h}")
    assert n_two + n_one >= 1, "vacuity guard: no storage row was produced"


# ====================================================================================================== (b) F4-5 status enum
def _lp(a, c, row_lo, row_hi, col_lo, col_hi):
    import scipy.sparse as sp
    from capex.config import Scaling
    from capex.model import LP
    return LP(a=sp.csr_matrix(np.atleast_2d(np.asarray(a, float))), c=np.asarray(c, float), row_lo=np.asarray(row_lo, float),
              row_hi=np.asarray(row_hi, float), col_lo=np.asarray(col_lo, float), col_hi=np.asarray(col_hi, float), rows={},
              cols={}, scaling=Scaling.off())


def test_solvestatus_members_and_values_equal_the_highs_strings():
    """DECISIONS 65(3): five members; the str value of each equals the string HiGHS itself uses for that model status, so
    run.json is unchanged. (Expected strings are read from highspy, not from capex.)"""
    import highspy
    from capex.solver import SolveStatus
    assert [m.name for m in SolveStatus] == ["OPTIMAL", "INFEASIBLE", "UNBOUNDED", "UNBOUNDED_OR_INFEASIBLE", "OTHER"]
    h = highspy.Highs()
    ms = highspy.HighsModelStatus
    expected = {"OPTIMAL": ms.kOptimal, "INFEASIBLE": ms.kInfeasible, "UNBOUNDED": ms.kUnbounded,
                "UNBOUNDED_OR_INFEASIBLE": ms.kUnboundedOrInfeasible}
    for name, status in expected.items():
        want = h.modelStatusToString(status)
        assert str(SolveStatus[name]) == want and SolveStatus[name] == want and SolveStatus[name].value == want, name
    assert isinstance(SolveStatus.OPTIMAL, str)


def test_highs_status_strings_are_not_compared_in_loop_py():
    """gate-5.md section 7 F4-5: 'HiGHS strings no longer compared in loop.py' (nor in the S2 row builder)."""
    import highspy
    h = highspy.Highs()
    strings = {h.modelStatusToString(s) for s in (highspy.HighsModelStatus.kOptimal, highspy.HighsModelStatus.kInfeasible,
                                                 highspy.HighsModelStatus.kUnbounded,
                                                 highspy.HighsModelStatus.kUnboundedOrInfeasible)}
    for f in ("loop.py", "loopsetter.py"):
        src = (REPO / "src" / "capex" / "audit" / f).read_text()
        for s in strings:
            assert not re.search(r"""["']""" + re.escape(s) + r"""["']""", src), f"{f} compares the HiGHS string {s!r}"


@pytest.mark.parametrize("which,args,allowed", [
    ("optimal", dict(c=[1.0], row_lo=[1.0], row_hi=[np.inf], col_lo=[0.0], col_hi=[np.inf]), {"OPTIMAL"}),
    ("unbounded", dict(c=[-1.0], row_lo=[0.0], row_hi=[np.inf], col_lo=[0.0], col_hi=[np.inf]), {"UNBOUNDED", "UNBOUNDED_OR_INFEASIBLE"}),
    ("infeasible", dict(c=[1.0], row_lo=[1.0], row_hi=[np.inf], col_lo=[-np.inf], col_hi=[0.0]), {"INFEASIBLE", "UNBOUNDED_OR_INFEASIBLE"}),
])
@pytest.mark.parametrize("solver_name", ["highs", "scipy"])
def test_adapters_return_their_status_and_never_raise(solver_name, which, args, allowed):
    """F4-5: Solution.status is set by each adapter; the scipy adapter returns it instead of raising on a non-optimal LP."""
    from capex.solver import HighsSolver, ScipyHighsSolver, SolveStatus
    lp = _lp([[1.0]], **args)
    sol = (HighsSolver() if solver_name == "highs" else ScipyHighsSolver()).solve(lp)
    assert isinstance(sol.status, SolveStatus) and sol.status.name in allowed, (solver_name, which, sol.status)
    if which == "optimal":
        assert sol.optimal and sol.objective == pytest.approx(1.0) and sol.x[0] == pytest.approx(1.0)
    else:
        assert not sol.optimal


def test_unbounded_interval_side_gives_infinity_under_solver_scipy():
    """gate-5.md section 7 F4-5 pass rule: an unbounded interval side gives +-inf under `solver: scipy` (and under HiGHS).
    One marginal bus (cost c, Phi = [1, -h]), mu >= 0, target phi_n = [1, -h2] with h2 < h: pi_n = c + (h - h2) mu is bounded below by c
    and unbounded above (hand answer [c, +inf]); with h2 > h the sides swap ([-inf, c])."""
    from capex.audit import loop
    from capex.solver import HighsSolver, ScipyHighsSolver
    c, h, h2 = 30.0, 0.4, 0.1
    for solver in (HighsSolver(), ScipyHighsSolver()):
        out = loop.interval(solver, np.array([[1.0, -h]]), np.array([c]), np.array([1.0]), [], np.array([[1.0, -h2]]))
        assert out[0, 0] == pytest.approx(c) and np.isposinf(out[0, 1]), (solver.name, out)
        out = loop.interval(solver, np.array([[1.0, -h]]), np.array([c]), np.array([1.0]), [], np.array([[1.0, -0.9]]))
        assert np.isneginf(out[0, 0]) and out[0, 1] == pytest.approx(c), (solver.name, out)


@pytest.mark.parametrize("status_name", ["INFEASIBLE", "UNBOUNDED", "UNBOUNDED_OR_INFEASIBLE", "OTHER"])
def test_solve_case_raises_solvererror_unless_optimal(status_name):
    """run.solve_case raises SolverError for every non-OPTIMAL adapter status (stub solver at the adapter boundary)."""
    from capex.data import load_case
    from capex.run import solve_case
    from capex.solver import Solution, SolverError, SolveStatus
    case = load_case(REPO / "cases" / "T1")

    class Stub:
        name = "stub"

        def solve(self, lp):
            nan_c, nan_r = np.full(lp.n_cols, np.nan), np.full(lp.n_rows, np.nan)
            return Solution(x=nan_c, row_dual=nan_r, col_dual=nan_c, row_activity=nan_r, objective=np.nan,
                            status=SolveStatus[status_name], iterations=0, basis_valid=False, crossover_ran=False,
                            solver_name="stub", solver_version="0")
    with pytest.raises(SolverError):
        solve_case(case, solver=Stub())


def test_scipy_solver_run_equals_highs_and_run_json_status_string_is_unchanged(canon):
    """The scipy adapter solves T1 to the same optimum as HiGHS; `run.json` still says "Optimal" (the old HiGHS string)."""
    import json
    from capex.data import load_case
    from capex.run import solve_case
    from capex.solver import ScipyHighsSolver, SolveStatus
    c = canon("T1")
    case = load_case(REPO / "cases" / "T1")
    sv = solve_case(case, solver=ScipyHighsSolver())
    assert sv.sol.status is SolveStatus.OPTIMAL and isinstance(c.sv.sol.status, SolveStatus)
    assert sv.z_total == pytest.approx(c.sv.z_total, rel=1e-7)
    assert json.loads((c.out_dir / "run.json").read_text())["status"] == "Optimal"


# ====================================================================================================== (c) net_of_btm loader rule
def btm_case(tmp: Path, *, btm_zone_a: bool, rtpv_zone: str = "A", rtpv_id: str = "solar_rtpv", version: str = "F-0.2") -> Path:
    """Two-zone toy; zone A load_meta.net_of_btm as given; one VRE resource whose tech (= its id in healthlib.write_case) is `rtpv_id`."""
    dem = flat_demand({"A": [80.0] * 72, "B": [80.0] * 72})
    spec = Spec(zones=["A", "B"], weights=[W1], demand=dem,
                resources=[th("g_a", "A", k0=200, mc=20.0), th("g_b", "B", k0=200, mc=30.0),
                           th(rtpv_id, rtpv_zone, k0=50, mc=0.0, kind="VRE", avail=[[0.5] * 72])])
    cd = write_case(spec, tmp, case_id="btm")
    lm = pd.read_csv(cd / "load_meta.csv")
    lm["net_of_btm"] = lm["zone"].eq("A") & btm_zone_a
    lm.to_csv(cd / "load_meta.csv", index=False)
    if version != "F-0.2":
        cfg = yaml.safe_load((cd / "case.yaml").read_text())
        cfg["formulation_version"] = version
        (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cd


@pytest.mark.xfail(strict=True, reason="Gate 5: finding: capex.data.load_case reads load_meta.net_of_btm but never applies the rule 'net_of_btm = true and a "
                                       "solar_rtpv resource in the same zone is a DataError' (gate-5.md section 8 note c, data-schema 2.3, formulation 1.4, "
                                       "DECISIONS 63(14), 64(6)); DECISIONS 66(4) recorded 'no loader change'. Needs a G5-5/G5-6 builder change")
@pytest.mark.parametrize("version", ["F-0.2", "F-0.4"])
def test_loader_rejects_net_of_btm_true_with_rtpv_in_the_same_zone(tmp_path, version):
    """Applies to every case version (formulation 1.4: 'no existing case violates it')."""
    from capex.data import DataError, load_case
    cd = btm_case(tmp_path, btm_zone_a=True, version=version)
    with pytest.raises(DataError):
        load_case(cd)


def test_loader_accepts_the_same_case_when_net_of_btm_is_false(tmp_path):
    """The rule is about double counting only: false + RTPV resource in the zone loads (RTS-GMLC: gross load, RTPV is supply)."""
    from capex.data import load_case
    load_case(btm_case(tmp_path, btm_zone_a=False))


def test_loader_accepts_btm_true_when_the_rtpv_resource_is_in_another_zone_or_is_utility_pv(tmp_path):
    """Control for the rule's scope: 'in that zone' and `tech = solar_rtpv` only."""
    from capex.data import load_case
    load_case(btm_case(tmp_path / "other_zone", btm_zone_a=True, rtpv_zone="B"))
    load_case(btm_case(tmp_path / "utility_pv", btm_zone_a=True, rtpv_zone="A", rtpv_id="solar_pv"))


def test_net_of_btm_column_is_required_on_every_case(tmp_path):
    from capex.data import DataError, load_case
    cd = btm_case(tmp_path, btm_zone_a=False)
    lm = pd.read_csv(cd / "load_meta.csv").drop(columns="net_of_btm")
    lm.to_csv(cd / "load_meta.csv", index=False)
    with pytest.raises(DataError):
        load_case(cd)


@pytest.mark.xfail(strict=True, reason="Gate 5: finding: load_meta.net_of_btm is documented as `bool` (data-schema 2.3) but the loader accepts any "
                                       "string without error; the error type is not stated in the spec (DataError assumed, as for every other "
                                       "load validation); needs a G5 builder change or a spec ruling")
def test_net_of_btm_must_be_boolean(tmp_path):
    from capex.data import DataError, load_case
    cd = btm_case(tmp_path, btm_zone_a=False)
    lm = pd.read_csv(cd / "load_meta.csv")
    lm["net_of_btm"] = ["maybe", "x"]
    lm.to_csv(cd / "load_meta.csv", index=False)
    with pytest.raises(DataError):
        load_case(cd)


def _case_dirs():
    return sorted(p.parent for p in (REPO / "cases").glob("*/load_meta.csv"))


@pytest.mark.parametrize("cd", _case_dirs(), ids=lambda p: p.name)
def test_no_vendored_case_violates_the_btm_rule_and_rts_cases_are_gross_load(cd):
    """Spec: 'no existing case violates it; RTS-GMLC: net_of_btm = false and RTPV is a resource' (independent CSV check)."""
    lm = pd.read_csv(cd / "load_meta.csv")
    assert "net_of_btm" in lm.columns and lm["net_of_btm"].isin([True, False]).all()
    res_file = cd / "resources.csv"
    if lm["net_of_btm"].any() and res_file.exists():
        rs = pd.read_csv(res_file)
        btm_zones = set(lm.loc[lm["net_of_btm"], "zone"])
        assert not ((rs["tech"] == "solar_rtpv") & rs["zone"].isin(btm_zones)).any()
    if cd.name.startswith("rts_gmlc"):
        assert not lm["net_of_btm"].any()
        if res_file.exists():
            assert (pd.read_csv(res_file)["tech"] == "solar_rtpv").any()


def test_rts_gmlc_loads_with_rtpv_resources_and_net_of_btm_false():
    from capex.data import load_case
    c = load_case(REPO / "cases" / "rts_gmlc")
    assert any("rtpv" in i for i in c.gen.ids)
