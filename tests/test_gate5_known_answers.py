"""Gate 5 known-answer tests T5a-T5g and T6a-T6i (docs/gates/gate-5.md section 3; formulation F-0.5 sections 7.1, 7.2, 8 hook 13).

Every expected value comes from (a) the independent 8784-h chronological LP in g5lib (scipy linprog/highs), (b) hand values
re-derived in the test body, or (c) scipy.cluster.hierarchy; never from capex model code. Two kinds of test:
  * "reference" tests exercise only this file's independent code and PASS now (they prove the expected values the Gate 5
    code will be held to: the table numbers are reproduced, the hand values are consistent, the fixtures have the properties
    the table claims);
  * "capex" tests need Gate 5 code (capex.ts, storage.inter_period, ts.* health checks, capex.scoreboard) and are
    `xfail(strict=True)` until G5-5/G5-6; each fails today for the reason given (F-0.5 not accepted, unknown switch, missing
    module). When the code exists the xfail marker must be removed, never the assertion weakened.

SPEC GAPS hit while writing (also listed in the G5-4 report): SPEC-GAP-1 no `capex.scoreboard` signature (adapters in g5lib);
SPEC-GAP-2 where `ts.feature_dropped` / `ts.forced_skipped` infos are emitted; SPEC-GAP-3 `ts_rescale.csv` column names;
SPEC-GAP-4 "equivalent full cycles" is not unique in T5 (zero-price hours allow free simultaneous charge+discharge), so cycles are
counted on NET discharge (d - c) in type-B hours; SPEC-GAP-5 loader rule `tx.model: dcpf requires F-0.3 or F-0.4` (data-schema 1) omits F-0.5, which
T5g needs.
"""
from __future__ import annotations

import math
from itertools import combinations

import numpy as np
import pandas as pd
import pytest
from scipy.cluster.hierarchy import fcluster, linkage

import g5lib as g

G56 = "G5-6"
CODE = pytest.mark.xfail(strict=True, reason=f"Gate 5 {G56}: needs storage.inter_period LP rows, link checks or capex.scoreboard")


def run(cd, out):
    from capex.run import run_case
    return run_case(cd, out)


# =================================================================================== T5 reference (independent LP, runs now)
@pytest.mark.parametrize("name", ["T5a", "T5b", "T5c", "T5f"])
def test_t5_independent_lp_reproduces_table(name):
    s = g.TABLE[name]
    r = g.chrono_layout(s["layout"], s["e0"], s["sigma"])
    assert r["z"] == pytest.approx(s["z"], rel=1e-7 if name != "T5f" else 1e-9, abs=0.01 if name == "T5f" else 0)
    if "gas" in s:
        assert r["gas"] == pytest.approx(s["gas"], abs=1e-3)
    if "re" in s:
        assert g.energy_rent(s["layout"], s["e0"]) == pytest.approx(s["re"], rel=1e-6)


@pytest.mark.parametrize("name", ["T5a", "T5b", "T5c"])
def test_t5d_independent_lp_no_transfer_across_periods(name):
    s = g.TABLE[name]
    r = g.chrono_layout(s["layout"], s["e0"], 0.0, cyclic="block")
    assert r["z"] == pytest.approx(g.T5D_Z, rel=1e-7)
    assert r["gas"] == pytest.approx(g.T5D_GAS, abs=1e-3)


def test_t5a_independent_prices_and_cycles():
    """pi = 0 in every A hour, 50 in every B hour with gas running; net discharge in B hours = E0 (one cycle). Equivalent full
    cycles sum(d)/E is NOT unique (SPEC-GAP-4): with eta = 1 and zero-price hours simultaneous charge+discharge is free (the
    independent LP vertex shows 1.44 on sum(d)/E); net discharge (d - c) in B hours is unique."""
    r = g.chrono_layout("blocked", 109_800.0)
    ty = np.repeat(g.block_types("blocked"), g.HB)
    assert np.allclose(r["pi"][ty == 0], 0.0, atol=1e-9)
    assert np.allclose(r["pi"][(ty == 1) & (r["g"] > 1e-9)], 50.0, atol=1e-9)
    assert (r["d"] - r["c"])[ty == 1].sum() / 109_800.0 == pytest.approx(1.0, abs=1e-9)
    c = g.chrono_layout("alt", 1_800.0)
    assert (c["d"] - c["c"])[np.repeat(g.block_types("alt"), g.HB) == 1].sum() / 1_800.0 == pytest.approx(61.0, abs=1e-9)


def test_t5f_conservatism_bound_is_meaningful():
    """sigma > 0 costs money: the chronological Z exceeds the sigma = 0 value (so 'within 1%' is a real window)."""
    z0, z1 = g.chrono_layout("blocked", 109_800.0)["z"], g.chrono_layout("blocked", 109_800.0, 1e-4)["z"]
    assert z1 > z0 * 1.05


def _as_f04(cd):
    import yaml
    c = yaml.safe_load((cd / "case.yaml").read_text())
    c["formulation_version"], c["switches"] = "F-0.4", ({"tx.model": "dcpf"} if "tx.model" in c["switches"] else {})
    (cd / "case.yaml").write_text(yaml.safe_dump(c, sort_keys=False))
    return cd


@pytest.mark.parametrize("name,dcpf", [("T5a", False), ("T5b", False), ("T5c", False), ("T5a", True)])
def test_t5d_existing_gate1_storage_gives_the_no_transfer_value(tmp_path, name, dcpf):
    """Runs now: the toy fixtures declared F-0.4 (Gate 1 cyclic-per-period storage, the meaning of inter_period = off) must give
    T5d (Z = 10,980,000; gas 219,600 MWh) on the real code, transport and 2-bus dcpf. Validates the fixture writer and T5d."""
    sv, h, _ = run(_as_f04(g.toy(tmp_path / "c", name, inter="off", dcpf=dcpf)), tmp_path / "o")
    assert sv.z_total == pytest.approx(g.T5D_Z, rel=1e-7)
    assert g.annual(pd.read_csv(tmp_path / "o" / "dispatch.csv"), "gas", "g_mw", g.weights_of(sv)) == pytest.approx(g.T5D_GAS, abs=1e-3)
    assert h.status != "fail"


# =================================================================================== T5 capex tests
def t5_checks_pass(h):
    ids = [c for c in h.checks["check_id"] if c.startswith(("ts.", "storage.link", "storage.soc", "price_setter.unexplained"))]
    assert "storage.link_recompute" in ids and "storage.link_bounds" in ids and "storage.link_duals" in ids, ids
    bad = h.checks[h.checks["check_id"].isin(ids) & (h.checks["status"] != "pass")]
    assert bad.empty, bad[["check_id", "status", "detail"]].to_string()
    assert "fail" not in set(h.checks["status"])


def t5_numbers(sv, out):
    """Annual gas energy, type-B discharge, hourly frame with price and dispatch (weights from the case)."""
    w = g.weights_of(sv)
    d = pd.read_csv(out / "dispatch.csv")
    zh = pd.read_csv(out / "zone_hourly.csv")
    gas = g.annual(d, "gas", "g_mw", w)
    wind_av = dict(zip(sv.case.periods, sv.case.gen.avail[list(sv.case.gen.ids).index("wind"), :, 0]))
    isb = d["period"].map(wind_av) < 0.5
    sb = d[(d["resource"] == "sto") & isb]
    dis_b = float(((sb["discharge_mw"].fillna(0) - sb["charge_mw"].fillna(0)) * sb["period"].map(w)).sum())    # net (SPEC-GAP-4)
    return gas, dis_b, d, zh, w


@pytest.mark.parametrize("name", ["T5a", "T5b", "T5c"])
def test_t5abc_linked_full_blocks(tmp_path, name):
    s = g.TABLE[name]
    sv, h, _ = run(g.toy(tmp_path / "c", name), tmp_path / "o")
    gas, dis_b, d, zh, w = t5_numbers(sv, tmp_path / "o")
    assert sv.z_total == pytest.approx(s["z"], rel=1e-7)
    assert gas == pytest.approx(s["gas"], abs=1e-3)
    ref = g.chrono_layout(s["layout"], s["e0"])
    assert sv.z_total == pytest.approx(ref["z"], rel=1e-7)
    t5_checks_pass(h)
    if "re" not in s:
        return
    cycles = dis_b / s["e0"]
    assert cycles == pytest.approx(61.0 if name == "T5c" else 1.0, abs=1e-6)
    rents = pd.read_csv(tmp_path / "o" / "rents.csv").set_index("resource_id")
    assert rents.loc["sto", "rent_en"] == pytest.approx(s["re"], rel=1e-6)
    # revenue identity from outputs (independent): sum w pi (d - c) = R^E * E0 (R^P = 0: power never binds)
    m = d[d["resource"] == "sto"].merge(zh[["period", "t", "lmp_usd_mwh"]], on=["period", "t"])
    net = float((m["lmp_usd_mwh"] * (m["discharge_mw"].fillna(0) - m["charge_mw"].fillna(0)) * m["period"].map(w)).sum())
    assert net == pytest.approx(s["re"] * s["e0"], rel=1e-6)
    assert abs(rents.loc["sto", "revenue_identity_residual"]) <= 1e-6 * max(1.0, net)


def test_t5a_prices_zero_in_A_fifty_in_B_with_gas(tmp_path):
    sv, h, _ = run(g.toy(tmp_path / "c", "T5a"), tmp_path / "o")
    gas, _, d, zh, w = t5_numbers(sv, tmp_path / "o")
    ty = {p: ("A" if i < 61 else "B") for i, p in enumerate(sv.case.periods)}
    m = zh.merge(d[d["resource"] == "gas"][["period", "t", "g_mw"]], on=["period", "t"])
    m["ty"] = m["period"].map(ty)
    assert np.allclose(m[m["ty"] == "A"]["lmp_usd_mwh"], 0.0, atol=1e-6)
    b = m[(m["ty"] == "B") & (m["g_mw"] > 1e-6)]
    assert len(b) > 0 and np.allclose(b["lmp_usd_mwh"], 50.0, atol=1e-6)


@pytest.mark.parametrize("name", ["T5a", "T5b", "T5c"])
def test_t5d_inter_period_off(tmp_path, name):
    sv, h, _ = run(g.toy(tmp_path / "c", name, inter="off"), tmp_path / "o")
    gas, *_ = t5_numbers(sv, tmp_path / "o")
    assert sv.z_total == pytest.approx(g.T5D_Z, rel=1e-7)
    assert gas == pytest.approx(g.T5D_GAS, abs=1e-3)


@pytest.mark.parametrize("name", ["T5a", "T5b", "T5c"])
def test_t5e_clustered_two_periods_equals_full_blocks(tmp_path, name):
    s = g.TABLE[name]
    sv_f, _, _ = run(g.toy(tmp_path / "cf", name), tmp_path / "of")
    sv_c, h, _ = run(g.toy(tmp_path / "cc", name, mode="clustered", n=2), tmp_path / "oc")
    bm = pd.read_csv(tmp_path / "oc" / "block_map.csv").sort_values("block_j")
    per = pd.read_csv(tmp_path / "oc" / "periods.csv")
    types = g.block_types(s["layout"])
    assert len(per) == 2 and bm["block_j"].tolist() == list(range(1, g.NB + 1))
    parts = {frozenset(bm.loc[bm["period_id"] == p, "block_j"] - 1) for p in per["period_id"]}
    assert parts == {frozenset(np.flatnonzero(types == 0)), frozenset(np.flatnonzero(types == 1))}
    first = {k: int(np.flatnonzero(types == k)[0]) + 1 for k in (0, 1)}
    got = sorted(g.block_of_date(d, 2020) for d in per["source_start_date"].astype(str))
    assert got == sorted(first.values())                                  # medoid = earliest block of each type
    assert per["weight_blocks"].tolist() == [61.0, 61.0]
    assert (bm["weight_fraction"] == 1.0).all()
    assert sv_c.z_total == pytest.approx(sv_f.z_total, rel=1e-9)
    assert sv_c.z_total == pytest.approx(s["z"], rel=1e-9)
    t5_checks_pass(h)


def test_t5f_self_discharge_superposition_is_conservative(tmp_path):
    ref = g.TABLE["T5f"]["z"]
    assert g.chrono_layout("blocked", 109_800.0, 1e-4)["z"] == pytest.approx(ref, abs=0.01)
    sv, h, _ = run(g.toy(tmp_path / "c", "T5f"), tmp_path / "o")
    assert ref * (1 - 1e-9) <= sv.z_total <= ref * 1.01, (sv.z_total, ref)
    assert g.status_of(h, "storage.link_recompute") == "pass"
    t5_checks_pass(h)


@pytest.mark.ci
def test_t5g_dcpf_two_bus_linking_adds_no_network_term(tmp_path):
    sv0, _, _ = run(g.toy(tmp_path / "c0", "T5a"), tmp_path / "o0")
    sv, h, _ = run(g.toy(tmp_path / "c1", "T5a", dcpf=True), tmp_path / "o1")
    assert sv.z_total == pytest.approx(sv0.z_total, rel=1e-9)
    assert sv.z_total == pytest.approx(g.TABLE["T5a"]["z"], rel=1e-7)
    gas0, dis0, *_ = t5_numbers(sv0, tmp_path / "o0")
    gas1, dis1, d1, zh1, _ = t5_numbers(sv, tmp_path / "o1")
    assert gas1 == pytest.approx(gas0, abs=1e-3) and dis1 == pytest.approx(dis0, abs=1e-3)
    ids = set(h.checks["check_id"])
    assert "kvl.recompute" in ids and any(i.startswith("price_setter.loop_") for i in ids)
    for i in ids:
        if i == "kvl.recompute" or i.startswith("price_setter.loop_"):
            assert g.status_of(h, i) == "pass", i
    t5_checks_pass(h)


# =================================================================================== T6a identity
def _t6a_pair(tmp_path, which):
    if which == "forced":
        mk = lambda sw, n: g.stage_t6(tmp_path / n, "T6_forced", "t6a_" + n, sw)               # noqa: E731
        ncl = 122
    else:
        mk = lambda sw, n: g.toy(tmp_path / n, "T5c", **sw)                                      # noqa: E731
        ncl = 122
    if which == "forced":
        full = mk({"ts.mode": "full_blocks"}, "full")
        clu = mk({"ts.mode": "clustered", "ts.n_periods": ncl, **g.forced_off()}, "clu")
    else:
        full = mk({"mode": "full_blocks"}, "full")
        clu = mk({"mode": "clustered", "n": ncl}, "clu")
    return full, clu


@pytest.mark.parametrize("which", ["forced", "toy_c"])
def test_t6a_identity_clustered_J_periods_equals_full_blocks(tmp_path, which):
    full, clu = _t6a_pair(tmp_path, which)
    sv_f, _, fp_f = run(full, tmp_path / "of")
    sv_c, _, fp_c = run(clu, tmp_path / "oc")
    assert (tmp_path / "of" / "block_map.csv").read_bytes() == (tmp_path / "oc" / "block_map.csv").read_bytes()
    pf, pc = (pd.read_csv(tmp_path / o / "periods.csv") for o in ("of", "oc"))
    drop = ["rep_kind", "cluster_size_blocks"]
    pd.testing.assert_frame_equal(pf.drop(columns=drop, errors="ignore"), pc.drop(columns=drop, errors="ignore"))
    assert set(pc["rep_kind"]) == {"medoid"}
    for f in ("dispatch.csv", "zone_hourly.csv", "capacity.csv", "objective.csv"):
        assert (tmp_path / "of" / f).read_bytes() == (tmp_path / "oc" / f).read_bytes(), f
    a, b = sv_f.lp, sv_c.lp
    assert (a.a != b.a).nnz == 0
    for k in ("c", "row_lo", "row_hi", "col_lo", "col_hi"):
        assert np.array_equal(getattr(a, k), getattr(b, k)), k
    skip = lambda k: k == "config" or "ts" in k.split("_") or "periods" in k or "block_map" in k          # noqa: E731
    assert {k: v for k, v in fp_f.components.items() if not skip(k)} == {k: v for k, v in fp_c.components.items() if not skip(k)}


# =================================================================================== T6b remainder
def _t6b_case(tmp_path, name="t6b"):
    def edit(cd):
        r = pd.read_csv(cd / "resources.csv")
        row = dict(resource_id="sto", zone="A", type="ST", tech="battery", status="existing", k0_mw=100.0, xmax_mw=0.0,
                   dollar_year=2024, e0_mwh=2000.0, xmax_mwh=0.0, vom_usd_mwh=0.0, eta_c_frac=0.9, eta_d_frac=0.9,
                   selfdis_frac_h=1e-3, long_duration=True, source_id="synthetic_t6", vintage="G5-4", retrieved="2026-11-28",
                   method="assumed", confidence="low", basis="G5-4 verifier copy: storage added to exercise h_r in st_link")
        pd.concat([r, pd.DataFrame([row])], ignore_index=True).to_csv(cd / "resources.csv", index=False)
    return g.stage_t6(tmp_path, "T6_365day", name, {"ts.mode": "clustered", "ts.n_periods": 12, "storage.inter_period": "all"},
                      edit=edit)


def test_t6b_remainder_weight_assignment_and_link(tmp_path):
    cd = _t6b_case(tmp_path)
    sv, h, _ = run(cd, tmp_path / "o")
    o = tmp_path / "o"
    per, bm = pd.read_csv(o / "periods.csv"), pd.read_csv(o / "block_map.csv").sort_values("block_j")
    assert per["weight_blocks"].sum() == pytest.approx(365 / 3, abs=1e-9)
    assert len(bm) == 122 and bm["hours"].tolist() == [72] * 121 + [48]
    assert bm["weight_fraction"].iloc[-1] == pytest.approx(2 / 3, abs=1e-12)
    rp = bm["period_id"].iloc[-1]
    forced = set(per.loc[per["rep_kind"] == "forced", "period_id"])
    assert rp not in forced and "remainder" not in set(per["rep_kind"])
    full = bm.iloc[:-1].groupby("period_id").size()
    w = per.set_index("period_id")["weight_blocks"]
    for p in per["period_id"]:
        assert w[p] == pytest.approx(full.get(p, 0) + (2 / 3 if p == rp else 0.0), abs=1e-12)
    # remainder goes to the nearest NON-forced period in the scaled feature space of its truncated hours (independent features)
    s = g.read_series(cd)
    X, meta = g.feature_matrix(s)
    Xt, xr = g.truncated_rows(X, meta, s), g.remainder_coords(s, meta)
    blocks = {p: g.block_of_date(d, 2021) for p, d in zip(per["period_id"], per["source_start_date"].astype(str))}
    cand = sorted((float(((Xt[blocks[p] - 1] - xr) ** 2).sum()), blocks[p], p) for p in per["period_id"] if p not in forced)
    assert rp == cand[0][2], cand[:3]
    # st_link uses h_r = 48 for the last block: B_1 = (1-s)^48 B_J + e_rep(48); other blocks use 72
    sl = pd.read_csv(o / "storage_link.csv").sort_values("block_j")
    B = sl["soc_start_mwh"].to_numpy()
    d = pd.read_csv(o / "dispatch.csv")
    d = d[d["resource"] == "sto"].set_index(["period", "t"])["soc_mwh"]
    sig = 1e-3
    for j in range(1, 123):
        hj = 72 if j < 122 else 48
        nxt = B[j % 122]
        want = (1 - sig) ** hj * B[j - 1] + d[(bm["period_id"].iloc[j - 1], hj)]
        assert nxt == pytest.approx(want, abs=1e-3), j
    assert g.status_of(h, "storage.link_recompute") == "pass"
    # daily spreads: sum n_{p,k} = 365 (C4), from the scoreboard outputs
    sb = g.capex_scoreboard(o, tmp_path / "sb")
    ds = pd.read_csv(tmp_path / "sb" / "daily_spread.csv")
    assert ds.groupby(["period_id", "day_k"])["n_days"].first().sum() == 365


def test_t6b_reference_daily_counts_hand_block_map():
    """Hand block_map: 4 full blocks onto p1,p2,p1,p2 plus a 2-day remainder on p2 -> n(p1,k)=2 each; n(p2,1..2)=3, n(p2,3)=2; sum 11."""
    bm = pd.DataFrame({"block_j": [1, 2, 3, 4, 5], "period_id": ["p1", "p2", "p1", "p2", "p2"], "hours": [72] * 4 + [48]})
    c = g.daily_counts(bm).set_index(["period_id", "day_k"])["n_days"]
    assert c.to_dict() == {("p1", 1): 2, ("p1", 2): 2, ("p1", 3): 2, ("p2", 1): 3, ("p2", 2): 3, ("p2", 3): 2}
    assert c.sum() == 4 * 3 + 2


def test_t6b_reference_remainder_fixture_properties():
    """Fixture check: T6_365day has J = 121, r_y = 2 (h_r = 48), forced picks that leave non-forced candidates for the remainder."""
    s = g.read_series(g.CASES / "T6_365day")
    J, r, sl = g.block_slices(s["n_days"])
    assert (J, r, len(s["load"])) == (121, 2, 8760)
    assert len(g.forced_rules(s)) == 4


# =================================================================================== T6c Ward unit test
def ward_ref(X, k):
    """Independent reference of formulation 7.1.4: agglomerative Ward, ties -> smallest (min A, min B), id = min(A u B), medoid
    = argmin sum of squared distances inside the cluster (ties -> earliest row). Returns (labels = min member row id, medoids
    {label: row}, merge list of (min A, min B))."""
    X = np.asarray(X, float)
    cl = {i: [i] for i in range(len(X))}
    merges = []
    while len(cl) > k:
        best = None
        for a, b in combinations(sorted(cl), 2):
            ca, cb = X[cl[a]].mean(0), X[cl[b]].mean(0)
            cost = len(cl[a]) * len(cl[b]) / (len(cl[a]) + len(cl[b])) * float(((ca - cb) ** 2).sum())
            if best is None or cost < best[0] - 1e-12 * max(1.0, abs(best[0])):
                best = (cost, a, b)
        _, a, b = best
        merges.append((a, b))
        cl[min(a, b)] = sorted(cl[a] + cl[b])
        del cl[max(a, b)]
    lab = np.empty(len(X), int)
    med = {}
    for c, mem in cl.items():
        lab[mem] = c
        sums = [(float(((X[mem] - X[i]) ** 2).sum()), i) for i in mem]
        med[c] = min(sums)[1]
    return lab, med, merges


HAND_X = np.array([[0.0], [1.0], [10.0], [11.0], [30.0]])


def _partition(labels):
    out = {}
    for i, l in enumerate(labels):
        out.setdefault(l, set()).add(i)
    return {frozenset(v) for v in out.values()}


def test_t6c_reference_hand_values_and_scipy_consistency():
    lab, med, merges = ward_ref(HAND_X, 3)
    assert _partition(lab) == {frozenset({0, 1}), frozenset({2, 3}), frozenset({4})}
    assert sorted(med.values()) == [0, 2, 4]                               # medoids 1,3,5 (1-based), ties -> earliest
    assert merges[0] == (0, 1) and merges[1] == (2, 3)                     # (1,2) before (3,4) by tie-break
    lab2, med2, _ = ward_ref(HAND_X, 2)
    assert _partition(lab2) == {frozenset({0, 1, 2, 3}), frozenset({4})}
    assert sorted(med2.values()) == [1, 4]                                 # medoid 2 (tie 2 vs 3 -> earliest), 5
    lab4, _, _ = ward_ref(HAND_X, 4)
    assert _partition(lab4) == {frozenset({0, 1}), frozenset({2}), frozenset({3}), frozenset({4})}
    z = linkage(HAND_X, "ward")                                            # scipy agrees on the partitions (tie order aside)
    assert _partition(fcluster(z, 3, "maxclust")) == _partition(lab)
    assert _partition(fcluster(z, 2, "maxclust")) == _partition(lab2)


def test_t6c_reference_equals_scipy_on_20_random_tie_free_matrices():
    rng = np.random.default_rng(20261128)
    for i in range(20):
        X = rng.normal(size=(int(rng.integers(8, 15)), int(rng.integers(2, 6))))
        z = linkage(X, "ward")
        for k in (2, 3, 5):
            assert _partition(ward_ref(X, k)[0]) == _partition(fcluster(z, k, "maxclust")), (i, k)


def _as_rows(med, labels):
    """Normalise capex medoids (array of rows, or {label: row}) to sorted 0-based rows. The index base of ward_medoid is not
    stated in 7.1.4 (SPEC-GAP-6): row 0 always lies in the cluster whose id is min(member) = row 0, so min(labels) is the base."""
    v = sorted(med.values()) if isinstance(med, dict) else sorted(int(x) for x in np.asarray(med).ravel())
    base = int(min(labels))
    assert base in (0, 1)
    return [x - base for x in v]


def test_t6c_capex_ward_medoid_hand_example():
    from capex.ts import ward_medoid
    lab, med = ward_medoid(HAND_X.copy(), 3)
    assert _partition(list(lab)) == {frozenset({0, 1}), frozenset({2, 3}), frozenset({4})}
    assert _as_rows(med, list(lab)) == [0, 2, 4]
    lab, med = ward_medoid(HAND_X.copy(), 2)
    assert _partition(list(lab)) == {frozenset({0, 1, 2, 3}), frozenset({4})}
    assert _as_rows(med, list(lab)) == [1, 4]
    lab, _ = ward_medoid(HAND_X.copy(), 4)                                 # merge order: (1,2) joins before (3,4)
    assert _partition(list(lab)) == {frozenset({0, 1}), frozenset({2}), frozenset({3}), frozenset({4})}


def test_t6c_capex_ward_partitions_equal_scipy_on_20_random_matrices():
    from capex.ts import ward_medoid
    rng = np.random.default_rng(20261128)
    for i in range(20):
        X = rng.normal(size=(int(rng.integers(8, 15)), int(rng.integers(2, 6))))
        z = linkage(X, "ward")
        for k in (2, 3, 5):
            lab, _ = ward_medoid(X.copy(), k)
            assert _partition(list(lab)) == _partition(fcluster(z, k, "maxclust")), (i, k)


# =================================================================================== T6d forced periods
def _coincide(cd):
    """Test copy: raise block 77's load peak above block 40's so one block holds both peak_load and peak_net_load."""
    ld = pd.read_csv(cd / "load.csv")
    m = (ld["period_id"] == "p077") & (ld["t"].between(42, 50))
    ld.loc[m, "demand_mw"] = ld.loc[m, "demand_mw"] * 1.6
    ld.to_csv(cd / "load.csv", index=False)


def test_t6d_reference_fixture_forced_set():
    got = g.forced_rules(g.read_series(g.CASES / "T6_forced"))
    assert got == {12: "max_fuel_price", 40: "peak_load", 77: "peak_net_load", 95: "min_renewable"}


def test_t6d_reference_coinciding_peaks_join_reasons(tmp_path):
    cd = g.stage_t6(tmp_path, "T6_forced", "t6d_co", {}, edit=_coincide)
    got = g.forced_rules(g.read_series(cd))
    assert got == {12: "max_fuel_price", 77: "peak_load|peak_net_load", 95: "min_renewable"}


def test_t6d_forced_periods_weights_and_reasons(tmp_path):
    cd = g.stage_t6(tmp_path / "a", "T6_forced", "t6d", {"ts.mode": "clustered", "ts.n_periods": 12})
    sv, h, _ = run(cd, tmp_path / "o")
    per = pd.read_csv(tmp_path / "o" / "periods.csv")
    bm = pd.read_csv(tmp_path / "o" / "block_map.csv")
    f = per[per["rep_kind"] == "forced"].copy()
    f["blk"] = [g.block_of_date(d, 2020) for d in f["source_start_date"].astype(str)]
    assert dict(zip(f["blk"], f["forced_reason"])) == {12: "max_fuel_price", 40: "peak_load", 77: "peak_net_load", 95: "min_renewable"}
    assert (f["weight_blocks"] == 1.0).all()                                # exactly 1, not merely close
    assert (bm["period_id"].value_counts()[f["period_id"]] == 1).all()      # excluded from clustering: represents only itself
    ld = pd.read_csv(g.CASES / "T6_forced" / "load.csv")
    zh = pd.read_csv(tmp_path / "o" / "zone_hourly.csv")
    for r in f.itertuples():                                                # not rescaled: period data = source block bit-for-bit
        src = ld[ld["period_id"] == f"p{r.blk:03d}"].sort_values("t")["demand_mw"].to_numpy()
        got = zh[zh["period"] == r.period_id].sort_values("t")["demand_mw"].to_numpy()
        assert np.array_equal(got, src)
    for c in ("ts.weights", "ts.assignment", "ts.data_copy"):
        assert g.status_of(h, c) == "pass"


def test_t6d_coinciding_peaks_one_forced_period(tmp_path):
    cd = g.stage_t6(tmp_path / "a", "T6_forced", "t6d_co", {"ts.mode": "clustered", "ts.n_periods": 12}, edit=_coincide)
    run(cd, tmp_path / "o")
    per = pd.read_csv(tmp_path / "o" / "periods.csv")
    f = per[per["rep_kind"] == "forced"]
    assert sorted(f["forced_reason"]) == ["max_fuel_price", "min_renewable", "peak_load|peak_net_load"]


@pytest.mark.parametrize("n", [4, 3, 1])
def test_t6d_n_periods_not_above_forced_count_is_an_error(tmp_path, n):
    from capex.data import DataError, load_case
    cd = g.stage_t6(tmp_path, "T6_forced", "t6d_err", {"ts.mode": "clustered", "ts.n_periods": n})
    with pytest.raises(DataError, match=r"ts\.too_many_forced"):
        load_case(cd)


# =================================================================================== T6e rescale
def _periods_with_blocks(per, year):
    per = per.copy()
    per["blk"] = [g.block_of_date(d, year) for d in per["source_start_date"].astype(str)]
    return per


def _pick(df, *needles):
    """First column whose lower-cased name equals/contains one of the needles (SPEC-GAP-3: ts_rescale.csv column names)."""
    for n in needles:
        for c in df.columns:
            if c.lower() == n:
                return c
    for n in needles:
        for c in df.columns:
            if n in c.lower():
                return c
    raise AssertionError(f"none of {needles} in {list(df.columns)}")


def _hand_factor(series_blk: np.ndarray, T: float, per) -> float:
    """s_q = (T_q - F_q)/C_q (7.1.6): F = forced w*sum_t q, C = non-forced w*sum_t q over the representative blocks' 72 h."""
    F = sum(r.weight_blocks * series_blk[r.blk - 1].sum() for r in per.itertuples() if r.rep_kind == "forced")
    C = sum(r.weight_blocks * series_blk[r.blk - 1].sum() for r in per.itertuples() if r.rep_kind != "forced")
    s = (T - F) / C
    return 1.0 if abs(s - 1) <= 1e-12 else s


def test_t6e_rescale_on_matches_hand_formula_and_conserves_annual_totals(tmp_path):
    cd = g.stage_t6(tmp_path / "a", "T6_365day", "t6e", {"ts.mode": "clustered", "ts.n_periods": 12})
    sv, h, _ = run(cd, tmp_path / "o")
    o = tmp_path / "o"
    s = g.read_series(cd)
    per = _periods_with_blocks(pd.read_csv(o / "periods.csv"), 2021)
    J = 121
    blk = {k: s[k][:72 * J].reshape(J, 72) for k in ("load", "wind", "solar")}
    rs = pd.read_csv(o / "ts_rescale.csv")
    scol, rcol = _pick(rs, "s_q", "s", "factor", "scale"), None
    row = lambda needle: rs[rs["series"].astype(str).str.contains(needle)].iloc[0]                  # noqa: E731
    exp = {"load": _hand_factor(blk["load"], s["load"].sum(), per), "wind": _hand_factor(blk["wind"], s["wind"].sum(), per),
           "solar": _hand_factor(blk["solar"], s["solar"].sum(), per)}
    day = s["gas_daily"][:3 * J].reshape(J, 3).repeat(24, axis=1)
    exp["gas_hub"] = _hand_factor(day, s["gas"].sum(), per)
    for k, v in exp.items():
        needle = {"load": "load", "wind": "wind", "solar": "solar", "gas_hub": "gas_hub"}[k]
        assert float(row(needle)[scol]) == pytest.approx(v, rel=1e-12), k
    # post-rescale data: demand = s * pre (non-forced), forced untouched; weighted annual load energy = actual (rel 1e-12)
    zh = pd.read_csv(o / "zone_hourly.csv")
    w = per.set_index("period_id")["weight_blocks"]
    tot = 0.0
    for r in per.itertuples():
        got = zh[zh["period"] == r.period_id].sort_values("t")["demand_mw"].to_numpy()
        pre = blk["load"][r.blk - 1]
        want = pre if r.rep_kind == "forced" else exp["load"] * pre
        assert np.allclose(got, want, rtol=1e-12, atol=0)
        tot += w[r.period_id] * got.sum()
    assert tot == pytest.approx(s["load"].sum(), rel=1e-12)
    # VRE: A_post = min(1, s A_pre) on non-forced periods; clipping reported when A hits 1 (wind storms, A = 1)
    gi = list(sv.case.gen.ids).index("wind_1")
    pidx = {p: i for i, p in enumerate(sv.case.periods)}
    clipped = 0.0
    for r in per.itertuples():
        a = sv.case.gen.avail[gi, pidx[r.period_id]]
        pre = blk["wind"][r.blk - 1]
        want = pre if r.rep_kind == "forced" else np.minimum(1.0, exp["wind"] * pre)
        assert np.allclose(a, want, rtol=1e-12, atol=1e-15)
        if r.rep_kind != "forced":
            clipped += w[r.period_id] * np.maximum(exp["wind"] * pre - 1.0, 0.0).sum()
    rcol = [c for c in rs.columns if "resid" in c.lower() or "clip" in c.lower()]
    assert rcol, f"no clipping-residual column in {list(rs.columns)}"
    if clipped > 0:
        assert float(row("wind")[rcol[0]]) > 0.0
    assert g.status_of(h, "ts.data_copy") == "pass"


def test_t6e_rescale_off_keeps_medoid_data_and_annual_load_differs(tmp_path):
    sw = {"ts.mode": "clustered", "ts.n_periods": 12, "ts.rescale.load": False, "ts.rescale.vre": False, "ts.rescale.fuel": False}
    cd = g.stage_t6(tmp_path / "a", "T6_365day", "t6e_off", sw)
    sv, h, _ = run(cd, tmp_path / "o")
    s = g.read_series(cd)
    per = _periods_with_blocks(pd.read_csv(tmp_path / "o" / "periods.csv"), 2021)
    blk = s["load"][:72 * 121].reshape(121, 72)
    zh = pd.read_csv(tmp_path / "o" / "zone_hourly.csv")
    w = per.set_index("period_id")["weight_blocks"]
    tot = 0.0
    for r in per.itertuples():
        got = zh[zh["period"] == r.period_id].sort_values("t")["demand_mw"].to_numpy()
        assert np.array_equal(got, blk[r.blk - 1])
        tot += w[r.period_id] * got.sum()
    assert abs(tot / s["load"].sum() - 1) > 1e-6                              # vacuity guard: the medoids do not preserve energy


def test_t6e_reference_hand_formula_small():
    """Hand case: 5 blocks, actual sums (72 h) 10,20,30,40,50 -> T=150; periods: forced block 5 (w=1), medoid block 2 (w=3), medoid
    block 4 (w=1). F=50; C = 3*20 + 1*40 = 100; s = (150-50)/100 = 1.0 -> snaps to exactly 1. With medoid block 1 instead of 2:
    C = 3*10 + 40 = 70, s = 100/70."""
    sums = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
    per = pd.DataFrame({"weight_blocks": [3.0, 1.0, 1.0], "rep_kind": ["medoid", "medoid", "forced"], "blk": [2, 4, 5]})
    assert _hand_factor(sums[:, None], 150.0, per) == 1.0
    per2 = per.assign(blk=[1, 4, 5])
    assert _hand_factor(sums[:, None], 150.0, per2) == pytest.approx(100 / 70, rel=1e-15)


# =================================================================================== T6f fuel mapping
def _gas_phi(sv):
    """phi_{gas_hub,p,t} recovered from the case's variable cost of gas_cc_1: mc = HR * phi + VOM (HR 7, VOM 2, dollar year = base)."""
    gi = list(sv.case.gen.ids).index("gas_cc_1")
    return (sv.case.gen.mc[gi] - 2.0) / 7.0


def test_t6f_fuel_mapping_daily_price_of_representative_block(tmp_path):
    sw = {"ts.mode": "clustered", "ts.n_periods": 12}
    cd = g.stage_t6(tmp_path / "a", "T6_forced", "t6f", {**sw, "ts.rescale.fuel": False})
    sv, h, _ = run(cd, tmp_path / "o")
    s = g.read_series(cd)
    per = _periods_with_blocks(pd.read_csv(tmp_path / "o" / "periods.csv"), 2020)
    phi = _gas_phi(sv)
    for i, r in enumerate(per.itertuples()):
        want = np.repeat(s["gas_daily"][3 * (r.blk - 1):3 * r.blk], 24)       # day ceil(t/24) of the representative block
        assert np.allclose(phi[sv.case.periods.index(r.period_id)], want, rtol=1e-12, atol=0)
    # with rescale on: phi = s_f * the daily price on non-forced periods (hand s_f), forced periods untouched
    cd2 = g.stage_t6(tmp_path / "b", "T6_forced", "t6f2", sw)
    sv2, _, _ = run(cd2, tmp_path / "o2")
    per2 = _periods_with_blocks(pd.read_csv(tmp_path / "o2" / "periods.csv"), 2020)
    day = s["gas_daily"][:366].reshape(122, 3).repeat(24, axis=1)
    sf = _hand_factor(day, s["gas"].sum(), per2)
    phi2 = _gas_phi(sv2)
    for r in per2.itertuples():
        want = day[r.blk - 1] * (1.0 if r.rep_kind == "forced" else sf)
        assert np.allclose(phi2[sv2.case.periods.index(r.period_id)], want, rtol=1e-12, atol=0)


def test_t6f_constant_fuel_series_dropped_and_max_fuel_price_skipped(tmp_path):
    cd = g.stage_t6(tmp_path / "a", "T6_fuelconst", "t6f_const", {"ts.mode": "clustered", "ts.n_periods": 12})
    sv, h, _ = run(cd, tmp_path / "o")
    per = pd.read_csv(tmp_path / "o" / "periods.csv")
    reasons = "|".join(per["forced_reason"].dropna().astype(str))
    assert "max_fuel_price" not in reasons and "peak_load" in reasons
    assert (per["rep_kind"] == "forced").sum() == 3                          # blocks 40, 77, 95 only
    text = "".join(p.read_text(errors="ignore") for p in (tmp_path / "o").iterdir() if p.is_file())
    assert "ts.feature_dropped" in text and "ts.forced_skipped" in text      # SPEC-GAP-2: location of the two infos is not stated


def test_t6f_reference_fuelconst_fixture_has_constant_gas():
    s = g.read_series(g.CASES / "T6_fuelconst")
    assert np.ptp(s["gas_daily"]) == 0.0
    assert set(g.forced_rules(s)) == {40, 77, 95}


# =================================================================================== T6g determinism
def _shuffle_rows(cd):
    for f in ("load.csv", "availability.csv", "fuel_prices.csv", "resources.csv"):
        df = pd.read_csv(cd / f)
        df.sample(frac=1.0, random_state=11).to_csv(cd / f, index=False)


def test_t6g_determinism_run_twice_and_shuffled_source_rows(tmp_path):
    sw = {"ts.mode": "clustered", "ts.n_periods": 16}
    outs, zs = [], []
    for name, edit in (("a", None), ("b", None), ("c", _shuffle_rows)):
        cd = g.stage_t6(tmp_path / name, "T6_forced", "t6g_" + name, sw, edit=edit)
        sv, _, _ = run(cd, tmp_path / ("o" + name))
        outs.append(tmp_path / ("o" + name))
        zs.append(sv.z_total)
    for f in ("periods.csv", "block_map.csv"):
        ref = (outs[0] / f).read_bytes()
        assert all((o / f).read_bytes() == ref for o in outs[1:]), f
    assert zs[0] == zs[1] == zs[2]                                          # bit-identical, no tolerance


# =================================================================================== T6h PDC function
def test_t6h_reference_matches_hand_values():
    """Hand derivation. Model sample: 100 w.1, 40 w.5, 20 w.116 (x72 h each) -> Qhat = 20 on (0,116/122], 40 on (116/122,121/122],
    100 above. Reference: 4392 h @20, 2196 @30, 2196 @100 -> Q = 20 on (0,.5], 30 on (.5,.75], 100 above. |Qhat-Q| = 0, 10, 80, 60,
    0 on (0,.5], (.5,.75], (.75,116/122], (116/122,121/122], (121/122,1]. Lo/hi envelope: period 2 at 30/50 -> 70 / 50 on the 4th
    segment. Trimmed to u <= 0.95: 10*.25 + 80*.2 = 18.5. Normaliser = reference mean 42.5."""
    hnd = g.t6h_hand()
    q = 116 / 122
    assert hnd["w1"] == pytest.approx(2.5 + 80 * (q - 0.75) + 60 * 5 / 122, rel=1e-14)
    assert hnd["w1_trim"] == pytest.approx(18.5, rel=1e-14)
    assert hnd["norm"] == 42.5
    x = g.t6h_inputs()
    got = g.pdc_ref(x["lo"], x["mid"], x["hi"], x["w"], x["ref"], x["wref"], x["deg"])
    for k in ("w1", "w1_trim", "w1_lo", "w1_hi", "w1_rel", "w1_trim_rel"):
        assert got[k] == pytest.approx(hnd[k], rel=1e-12), k
    assert got["degenerate_midpoint"] is True
    clean = g.pdc_ref(x["mid"], x["mid"], x["mid"], x["w"], x["ref"], x["wref"], np.zeros(x["w"].size, bool))
    assert clean["degenerate_midpoint"] is False and clean["w1"] == pytest.approx(hnd["w1"], rel=1e-12)


def test_t6h_reference_quantiles_are_left_continuous():
    x = g.t6h_inputs()
    f = lambda u: g.wquantile(x["mid"], x["w"], u)                                      # noqa: E731
    assert f(116 * 72 / (122 * 72)) == 20.0                                             # F(20) = 116/122 >= u exactly: the lower value
    assert f(math.nextafter(116 / 122, 1.0)) == 40.0
    assert f(121 / 122) == 40.0 and f(math.nextafter(121 / 122, 1.0)) == 100.0
    assert f(0.95) == 20.0 and f(0.96) == 40.0 and f(0.99) == 40.0 and f(0.995) == 100.0 and f(1.0) == 100.0 and f(1e-12) == 20.0


def test_t6h_reference_unweighted_hours_would_fail():
    """M17's premise: ignoring w_p moves the distance far from the hand value (so the hand value really tests the weights)."""
    x = g.t6h_inputs()
    bad = g.pdc_ref(x["lo"], x["mid"], x["hi"], np.ones(x["w"].size), x["ref"], x["wref"], x["deg"])
    assert abs(bad["w1"] - g.t6h_hand()["w1"]) > 1.0


def _t6h_failures(metric_fn) -> list[str]:
    """Run the T6h comparison against `metric_fn(x) -> dict`; return the names of failed comparisons (empty = pass)."""
    hnd, x = g.t6h_hand(), g.t6h_inputs()
    got = metric_fn(x)
    bad = [k for k in ("w1", "w1_trim", "w1_lo", "w1_hi", "w1_rel", "w1_trim_rel") if not math.isclose(got[k], hnd[k], rel_tol=1e-12)]
    if got.get("degenerate_midpoint") is not True:
        bad.append("degenerate_midpoint")
    return bad


def test_t6h_comparison_accepts_the_reference_and_rejects_an_unweighted_one():
    ref = lambda x: g.pdc_ref(x["lo"], x["mid"], x["hi"], x["w"], x["ref"], x["wref"], x["deg"])             # noqa: E731
    unw = lambda x: g.pdc_ref(x["lo"], x["mid"], x["hi"], np.ones(x["w"].size), x["ref"], x["wref"], x["deg"])   # noqa: E731
    assert _t6h_failures(ref) == []
    assert "w1" in _t6h_failures(unw) and "w1_trim" in _t6h_failures(unw)


def test_t6h_capex_pdc_function_matches_hand_values():
    cap = lambda x: g.capex_pdc(x["mid"], x["w"], x["ref"], x["wref"], model_lo=x["lo"], model_hi=x["hi"],        # noqa: E731
                                degenerate=x["deg"], trim=0.95)
    assert _t6h_failures(cap) == []
    x = g.t6h_inputs()
    clean = g.capex_pdc(x["mid"], x["w"], x["ref"], x["wref"], degenerate=np.zeros(x["w"].size, bool))
    assert clean["degenerate_midpoint"] is False


# =================================================================================== T6i calendar mapping
def test_t6i_reference_hand_toy():
    """Hand toy: 2020-01-01 is a Wednesday. Block 1 = Wed-Fri, block 2 = Sat-Mon (start 2020-01-04); both map to period pA whose
    representative is block 1 (price 100 in HE08-HE23, 10 otherwise). Real on-peak hours: 3 weekdays x 16 (block 1) + Monday's 16
    (block 2) = 64, each carrying a representative on-peak hour (Wed..Fri) -> mismatch share 0, on-peak mean 100. Real off-peak
    hours: 144 - 64 = 80. Weekend hours (Sat, Sun: 48 h) take the rep's Wed/Thu clock hours: 32 at 100 and 16 at 10; the weekday
    off-peak hours (3 x 8 + Monday 8 = 32 h) are at 10. Off-peak mean = (32*100 + 48*10)/80 = 46."""
    per = pd.DataFrame({"period_id": ["pA"], "source_start_date": ["2020-01-01"]})
    bm = pd.DataFrame({"block_j": [1, 2], "block_start_date": ["2020-01-01", "2020-01-04"], "period_id": ["pA", "pA"],
                       "hours": [72, 72]})
    price = {"pA": np.array([100.0 if 8 <= (t % 24) + 1 <= 23 else 10.0 for t in range(72)])}
    mon, share = g.reconstruct(bm, per, price)
    assert share == 0.0
    j = mon.set_index(["month", "block"])
    assert j.loc[(1, "onpeak"), "n"] == 64 and j.loc[(1, "onpeak"), "mean"] == pytest.approx(100.0)
    assert j.loc[(1, "offpeak"), "n"] == 80 and j.loc[(1, "offpeak"), "mean"] == pytest.approx(46.0)
    # a weekday-shaped representative for a weekend block: rep = block 1 (Wed-Fri); real block 2' = Mon-Wed would be all on-peak,
    # but real block 3 = Sat,Sun,Mon (start 2020-01-04) maps to period pB whose rep is Sat-Mon itself: only Monday is on-peak.
    # Here instead let block 2 start on Sat but map to a rep that starts on a Monday (2020-01-06): rep hours 1-24 Mon (on-peak),
    # real Saturday hours HE08-23 are off-peak -> 16 mismatches in the rep's... counted on REAL on-peak hours only: Monday (real) -> rep Wed
    per2 = pd.DataFrame({"period_id": ["pM"], "source_start_date": ["2020-01-06"]})
    bm2 = pd.DataFrame({"block_j": [1], "block_start_date": ["2020-01-04"], "period_id": ["pM"], "hours": [72]})
    _, share2 = g.reconstruct(bm2, per2, {"pM": price["pA"]})
    # real Sat Jan 4, Sun Jan 5, Mon Jan 6: real on-peak = Monday t=49..72 (16 h); rep day 3 = Wed Jan 8 -> on-peak: 0 mismatches
    assert share2 == 0.0
    # real block starting Wed Jan 1 with rep starting Sat Jan 4 (Sat, Sun, Mon): real on-peak = Wed, Thu, Fri = 48 h; rep hours of
    # day 1-2 are Sat/Sun (off-peak) -> 32 mismatches, day 3 Mon on-peak -> 0: share = 32/48
    per3 = pd.DataFrame({"period_id": ["pS"], "source_start_date": ["2020-01-04"]})
    bm3 = pd.DataFrame({"block_j": [1], "block_start_date": ["2020-01-01"], "period_id": ["pS"], "hours": [72]})
    _, share3 = g.reconstruct(bm3, per3, {"pS": price["pA"]})
    assert share3 == pytest.approx(32 / 48)


def test_t6i_reference_fixture_blocks_differ_by_weekend_days():
    """T6_calendar fixture property used by the hand count: weekend days sit on Sat/Sun of the real 2020 calendar."""
    import datetime as dt
    assert dt.date(2020, 1, 1).weekday() == 2
    s = g.read_series(g.CASES / "T6_calendar")
    wk = np.array([(dt.date(2020, 1, 1) + dt.timedelta(days=i)).weekday() >= 5 for i in range(366)])
    ld = s["load"].reshape(366, 24)
    assert ld[wk].max() < 800 < ld[~wk].max() and ld[wk].min() == pytest.approx(ld[wk].min())


def test_t6i_calendar_mapping_monthly_means_and_onpeak_mismatch(tmp_path):
    """Hand count (G5-8b fixture: no trend, so same-start-weekday blocks are identical and the medoid tie rule 'earliest block'
    (formulation 7.1.4(3)) applies). n = 2 splits the 122 blocks (start 2020-01-01 + 3k, weekday (2 + 3k) mod 7, Mon = 0) into starts
    Mon-Fri (rep Wed 2020-01-01) and Sat/Sun (rep Sat 2020-01-04). Sun-start blocks (3k = 4 mod 7: k = 6, 13, ..., 118 -> 17 blocks) are
    Sun, Mon, Tue; their real Monday (day 2) on-peak hours (16 each) sit on the rep's Sunday -> 17 x 16 = 272 mismatches out of
    262 weekdays x 16 = 4192 real on-peak hours: share 17/262. Every other block has its real weekdays on rep weekdays."""
    cd = g.stage_t6(tmp_path / "a", "T6_calendar", "t6i", {"ts.mode": "clustered", "ts.n_periods": 2, **g.forced_off()})
    sv, h, _ = run(cd, tmp_path / "o")
    o = tmp_path / "o"
    per, bm = pd.read_csv(o / "periods.csv"), pd.read_csv(o / "block_map.csv").sort_values("block_j")
    zh = pd.read_csv(o / "zone_hourly.csv")
    price = {p: zh[zh["period"] == p].sort_values("t")["lmp_usd_mwh"].to_numpy() for p in per["period_id"]}
    mon, share = g.reconstruct(bm, per, price)                               # the hand value, from block_map + the run's prices
    assert 0.0 < share < 1.0                                                 # vacuity guard: weekday medoid represents weekend blocks
    assert list(per["source_start_date"]) == ["2020-01-01", "2020-01-04"]       # hand: earliest block of each start-weekday cluster
    assert share == pytest.approx(17 / 262, abs=1e-12)                       # hand count, independent of the model's prices
    rows = g.capex_scoreboard(o, tmp_path / "sb")
    assert rows["onpeak_mismatch_share"] == pytest.approx(share, abs=1e-12)
    got = pd.DataFrame(rows["monthly"]).set_index(["month", "block"])["value"]
    for r in mon.itertuples():
        assert got[(r.month, r.block)] == pytest.approx(r.mean, rel=1e-12)
