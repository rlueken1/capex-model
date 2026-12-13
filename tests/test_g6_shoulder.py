"""Gate 6 verifier tests for `ts.shoulder` (G6-2). Written from the spec only: docs/formulation.md F-0.7 (header, section 0 contract
row, 7.1.3a, 7.1.8 `nl_tail_err_h`, 7.1.9, config keys, 8 hook 13 incl. M23/M24, 10 toy T6s), docs/gates/gate-6.md sections 2-3,
docs/benchmarks.md G6 row and DECISIONS 94-95. The implementation under src/capex/ts was NOT read.

Part 1 (runs now): T6s arithmetic with the verifier's OWN reference of 7.1.3a (tests/g6lib.py), greedy-rule properties, Q17r.
Part 2 (strict xfail until G6-3): everything that needs `ts.shoulder.*` accepted by the loader/runner.

HOOK ASSUMPTIONS (the formulation names the faults, not module paths; as tests/test_gate5_mutations.py): M23/M24 are emulated by
wrapping `capex.run.load_case` and editing the returned Case: `Case.periods` (list of period ids), `Case.demand`
(zone, period, t) array, and, if present, any DataFrame attribute with a `source_start_date` column (found by columns). The spec's
M23 is "code only" (the selection function itself); the emulation hands the audit a shoulder set chosen by the wrong rule.
If the G6-3 builder exposes the selection elsewhere only `_wrap_load_case`/`_mutate_*` change.
SPEC AMBIGUITY (tests are tolerant, see the final report): the key names of the `periods_meta.json` `shoulder` object are not fixed,
so the test looks for the spec'd VALUES (H, L*, k, k_eff, coverage, c_j, max NL) among the object's leaves.
"""
from __future__ import annotations

import dataclasses
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import g5lib as g
import g6lib as L

sys.path.insert(0, str(Path(__file__).resolve().parent / "gate5b"))
REPO = Path(__file__).resolve().parents[1]
XFAIL = lambda f: f                                           # G6-3 built ts.shoulder: the strict xfail markers are lifted
CLUSTERED = {"ts.mode": "clustered"}
H_Y = 8784                                                    # 2020, 366 d

X_FAMILY = ["rts_gmlc_x", "rts_gmlc_x_ret", "rts_gmlc_x_hgas", "rts_gmlc_x_green", "rts_gmlc_x_green_cp", "rts_gmlc_x_lcstor"]


# ======================================================================================== run helpers (cached per session)
_CACHE: dict = {}


def _sw(n, k=None, hours=None):
    sw = {**CLUSTERED, "ts.n_periods": n}
    if k is not None:
        sw["ts.shoulder.k"] = k
    if hours is not None:
        sw["ts.shoulder.hours"] = hours
    return sw


def _t6s(tmp_factory, n, k=None, hours=None, spikes=L.T6S_SPIKES, version="F-0.7", tag="t6s"):
    """Stage + run a T6s case; cached. Returns (Solved, HealthReport, Fingerprint, out_dir, case_dir)."""
    key = (tag, n, k, hours, id(spikes), version)
    if key not in _CACHE:
        from capex.run import run_case
        root = tmp_factory.mktemp(f"{tag}_{n}_{k}_{hours}_{version.replace('.', '')}")
        cd = L.stage_t6s(root / "a", "t6s", _sw(n, k, hours), spikes=spikes, version=version)
        sv, h, fp = run_case(cd, root / "o")
        _CACHE[key] = (sv, h, fp, root / "o", cd)
    return _CACHE[key]


def _load(tmp_path, switches, spikes=L.T6S_SPIKES, version="F-0.7", name="t6s"):
    from capex.data import load_case
    cd = L.stage_t6s(tmp_path, name, switches, spikes=spikes, version=version)
    return load_case(cd)


def _text(out: Path) -> str:
    return "".join(p.read_text(errors="ignore") for p in sorted(out.iterdir()) if p.is_file() and p.suffix in {".csv", ".json", ".md"})


def _leaves(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _leaves(v)
    elif isinstance(o, (list, tuple)):
        for v in o:
            yield from _leaves(v)
    else:
        yield o


def _has(leaves, value, tol=1e-9):
    return any(isinstance(x, (int, float)) and not isinstance(x, bool) and abs(float(x) - value) <= tol * max(1.0, abs(value)) for x in leaves)


def _periods(out: Path) -> pd.DataFrame:
    per = pd.read_csv(out / "periods.csv")
    per["blk"] = L.block_of(per)
    return per


# ====================================================================================================== PART 1: reference (runs now)
def test_t6s_reference_tstar_coverage_and_lstar():
    nl = L.t6s_nl(L.T6S_SPIKES)
    r = L.ref_select(nl, H=12, k=3, forced=[50])
    assert r["c"] == {50: 1, 80: 2, 60: 5, 70: 4}                       # 12 h: 200 x1, 190 x2, 180 x5, 175 x4
    assert r["lstar"] == 175.0
    assert 61 not in r["c"]                                             # b61 (170) is not in T*
    assert sum(r["c"].values()) == 12


@pytest.mark.parametrize("k,want,cov", [(0, [], 1 / 12), (1, [60], 6 / 12), (2, [60, 70], 10 / 12), (3, [60, 70, 80], 1.0), (4, [60, 70, 80], 1.0)])
def test_t6s_reference_greedy_and_coverage(k, want, cov):
    r = L.ref_select(L.t6s_nl(L.T6S_SPIKES), H=12, k=k, forced=[50])
    assert r["picked"] == want
    assert r["k_eff"] == min(k, 3)
    assert r["coverage"] == pytest.approx(cov, abs=1e-12)


def test_t6s_reference_k4_is_short_of_k():
    r = L.ref_select(L.t6s_nl(L.T6S_SPIKES), H=12, k=4, forced=[50])
    assert r["k_eff"] == 3 < 4                                          # triggers info ts.shoulder_short


def test_t6s_b_reference_tie_rule_picks_smaller_block():
    r = L.ref_select(L.t6s_nl(L.T6S_B_SPIKES), H=13, k=2, forced=[50])
    assert r["lstar"] == 180.0
    assert r["c"] == {50: 1, 80: 2, 60: 5, 70: 5}                       # tie on c (5, 5) and on max NL (180, 180)
    assert L.ref_select(L.t6s_nl(L.T6S_B_SPIKES), 13, 1, [50])["picked"] == [60]
    assert r["picked"] == [60, 70]


def test_m23_reference_selection_by_max_nl_picks_b80_instead_of_b60():
    """M23 (select by largest max NL instead of largest c_j) differs from the rule on T6s at k=1: the toy is sensitive to it."""
    nl = L.t6s_nl(L.T6S_SPIKES)
    r = L.ref_select(nl, 12, 1, [50])
    c = r["c"]
    wrong = sorted((j for j in c if j != 50), key=lambda j: (-nl[j - 1].max(), j))[:1]
    assert r["picked"] == [60] and wrong == [80]


def test_t6s_reference_budget_arithmetic_and_exact_weighted_year():
    """n_periods = 6, k = 3: n_F = 4 (b50 + 3 shoulder), k_c = 2 -> {117 flat blocks: medoid b1, w=117}, {b61: w=1}. Sum w = 122 = D_y/3;
    every s_q = 1, so the weighted model counts every actual hour above any level exactly (nl_tail_err_h = 0 at every rank)."""
    nl = L.t6s_nl(L.T6S_SPIKES)
    n, nf = 6, 4
    assert n - nf == 2
    rep = {50: 1.0, 60: 1.0, 70: 1.0, 80: 1.0, 1: 117.0, 61: 1.0}
    assert sum(rep.values()) == 122.0 == 366 / 3
    actual = np.sort(nl.ravel())[::-1]
    for r in (1, 12, 13, 50, 100):
        level = actual[r - 1]
        model = sum(w * (nl[j - 1] >= level).sum() for j, w in rep.items())
        assert model - (actual >= level).sum() == 0


def test_t6s_reference_n4_k3_leaves_no_cluster_budget():
    assert 4 - 4 == 0                                                   # n_periods = n_F: spec -> ts.too_many_forced (n <= n_F)


def test_reference_h_beyond_year_is_rejected():
    with pytest.raises(ValueError):
        L.ref_select(L.t6s_nl(L.T6S_SPIKES), H=122 * 72 + 1, k=1)


def _iterative_greedy(nl, H, k, forced):
    """7.1.3a step 3 taken literally: repeat k times, pick among unforced blocks with c_j > 0 the largest c_j / max NL / smaller j."""
    r = L.ref_select(nl, H, 0, forced)
    c, F, out = r["c"], set(forced), []
    for _ in range(k):
        cand = [j for j in c if j not in F]
        if not cand:
            break
        best = max(cand, key=lambda j: (c[j], nl[j - 1].max(), -j))
        out.append(best)
        F.add(best)
    return out


@pytest.mark.parametrize("seed", range(8))
def test_greedy_sorted_shortcut_equals_literal_greedy_on_tie_heavy_data(seed):
    rng = np.random.default_rng(seed)
    nl = rng.integers(50, 60, size=(122, 72)).astype(float)               # integer levels -> many ties in NL, c_j and block max
    H, k = int(rng.integers(5, 200)), int(rng.integers(0, 12))
    forced = sorted(rng.choice(np.arange(1, 123), size=int(rng.integers(0, 4)), replace=False).tolist())
    got = L.ref_select(nl, H, k, forced)
    assert got["picked"] == _iterative_greedy(nl, H, k, forced)
    assert not set(got["picked"]) & set(forced)
    assert 0.0 <= got["coverage"] <= 1.0
    assert len(got["tstar"]) == H and len(set(got["tstar"])) == H
    sel = sorted(v for _, v in [(0, nl[j - 1, h - 1]) for j, h in got["tstar"]])
    assert sel[0] == got["lstar"]


def test_tstar_ties_broken_by_block_then_hour():
    nl = np.full((122, 72), 10.0)
    r = L.ref_select(nl, 3, 1)
    assert r["tstar"] == [(1, 1), (1, 2), (1, 3)] and r["picked"] == [1]


# ----------------------------------------------------------------------------------------------------------- Q17r unit test (runs now)
def _q():
    spec = importlib.util.spec_from_file_location("g5b6b_q", REPO / "scripts" / "gate5b" / "g5b6b_q.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_q17r_hand_numbers():
    """x_pk = 1000, sum x = 3000 -> dK = max(100, 60) = 100 MW; Cfix 97 000, VOLL 10 000, MC 300 -> h* = 97 000 / 9 700 = 10 h;
    limit = 100 x 10 = 1 000 MWh. USE_FY - USE_X0 = 1 000 passes, 1 000.5 fails; a lower USE_FY passes."""
    q = _q()
    r = q.q17r(use_fy=5_000.0, use_x0=4_000.0, x_pk=1000.0, sum_x=3000.0, cfix_pk=97_000.0, mc_pk=300.0, voll=10_000.0)
    assert (r["dk"], r["h_star"], r["limit"], r["value"], r["ok"]) == (100.0, 10.0, 1000.0, 1000.0, True)
    assert not q.q17r(5_000.5, 4_000.0, 1000.0, 3000.0, 97_000.0, 300.0, 10_000.0)["ok"]
    assert q.q17r(3_000.0, 4_000.0, 1000.0, 3000.0, 97_000.0, 300.0, 10_000.0)["ok"]


def test_q17r_total_build_term_dominates_when_peaker_is_small():
    """x_pk = 100, sum x = 5000 -> dK = max(10, 100) = 100 MW (the 2%-of-total branch);
    Cfix 130 000, MC 0, VOLL 10 000 -> h* = 13 h; limit = 1 300 MWh."""
    q = _q()
    r = q.q17r(1_300.0, 0.0, 100.0, 5000.0, 130_000.0, 0.0, 10_000.0)
    assert (r["dk"], r["h_star"], r["limit"], r["ok"]) == (100.0, 13.0, 1300.0, True)
    assert not q.q17r(1_300.01, 0.0, 100.0, 5000.0, 130_000.0, 0.0, 10_000.0)["ok"]


def test_q17r_old_q17_is_still_reported():
    src = (REPO / "scripts" / "gate5b" / "g5b6b_q.py").read_text()
    assert "Q17 (old, reported)" in src and "Q17r (JUDGED)" in src


# ================================================================================================= PART 2: needs the G6-3 code (strict xfail)
@XFAIL
def test_t6s_k3_n6_selection_weights_and_exactness(tmp_path_factory):
    sv, h, fp, out, cd = _t6s(tmp_path_factory, n=6, k=3, hours=12)
    per = _periods(out)
    assert len(per) == 6                                                # shoulder periods count INSIDE ts.n_periods
    forced = per[per["rep_kind"] == "forced"].set_index("blk")
    assert set(forced.index) == {50, 60, 70, 80}
    assert forced.loc[50, "forced_reason"] == "peak_load|peak_net_load"
    for j in (60, 70, 80):
        assert forced.loc[j, "forced_reason"] == "shoulder"             # never joined with another reason
    assert (forced["weight_blocks"] == 1.0).all()                       # exactly 1
    med = per[per["rep_kind"] == "medoid"].set_index("blk")
    assert set(med.index) == {1, 61}
    assert med.loc[1, "weight_blocks"] == 117.0 and med.loc[61, "weight_blocks"] == 1.0
    assert per["weight_blocks"].sum() == pytest.approx(122.0, abs=1e-9)        # sum w identity = D_y / 3
    bm = pd.read_csv(out / "block_map.csv")
    assert len(bm) == 122
    for j in (50, 60, 70, 80):                                          # self-mapping, nothing else maps to a shoulder period
        pid = forced.loc[j, "period_id"]
        rows = bm[bm["period_id"] == pid]
        assert list(rows["block_j"]) == [j]
    assert (bm["period_id"] == med.loc[1, "period_id"]).sum() == 117
    nl = L.t6s_nl(L.T6S_SPIKES)                                         # no rescale: shoulder data == source block bit for bit
    zh = pd.read_csv(out / "zone_hourly.csv")
    for j in (60, 70, 80):
        got = zh[zh["period"] == forced.loc[j, "period_id"]].sort_values("t")["demand_mw"].to_numpy()
        assert np.array_equal(got, nl[j - 1])
    for c in ("ts.shoulder", "ts.weights", "ts.assignment", "ts.data_copy"):
        assert g.status_of(h, c) == "pass", c
    assert "fail" not in set(h.checks["status"]), g.failing(h)
    assert "ts.shoulder_short" not in _text(out)                        # k_eff = k = 3: no info
    fit = pd.read_csv(out / "ts_fit.csv")
    tail = fit[fit["metric"].astype(str).str.startswith("nl_tail_err_h@")]
    assert set(tail["series"]) == {"system_net_load"}
    assert sorted(int(m.split("@")[1]) for m in tail["metric"]) == [1, 12, 13, 50, 100]    # {1,13,50,100,H}, distinct, <= H_y
    assert np.abs(tail["value"].to_numpy()).max() <= 1e-9               # weighted year == actual year at every rank
    dc = fit[(fit["series"] == "system_load") & (fit["metric"] == "dc_w1_rel")]
    assert len(dc) == 1 and abs(float(dc["value"].iloc[0])) <= 1e-9


@XFAIL
def test_t6s_periods_meta_shoulder_object(tmp_path_factory):
    _, _, _, out, _ = _t6s(tmp_path_factory, n=6, k=3, hours=12)
    meta = json.loads((out / "periods_meta.json").read_text())
    assert isinstance(meta.get("shoulder"), dict)
    lv = list(_leaves(meta["shoulder"]))
    for v in (12, 175.0, 3, 1.0, 5, 4, 2, 180.0, 190.0):                # H, L*, k and k_eff, coverage, c_j (b60,b70,b80), max NL of b60/b70/b80
        assert _has(lv, v), f"value {v} not found in periods_meta.shoulder: {lv}"
    assert _has(lv, 175.0) and _has(lv, 60) and _has(lv, 70) and _has(lv, 80)


@XFAIL
def test_t6s_k2_n6_selection_coverage_and_exact_year(tmp_path_factory):
    sv, h, fp, out, cd = _t6s(tmp_path_factory, n=6, k=2, hours=12)
    per = _periods(out)
    shoulder = sorted(per.loc[per["forced_reason"].astype(str) == "shoulder", "blk"])
    assert shoulder == [60, 70]
    assert g.status_of(h, "ts.shoulder") == "pass"
    lv = list(_leaves(json.loads((out / "periods_meta.json").read_text())["shoulder"]))
    assert _has(lv, 10 / 12, 1e-12)                                     # coverage incl. the peak block b50
    fit = pd.read_csv(out / "ts_fit.csv")
    tail = fit[fit["metric"].astype(str).str.startswith("nl_tail_err_h@")]
    assert np.abs(tail["value"].to_numpy()).max() <= 1e-9              # flat117 / b61 / b80 are three exact clusters
    assert per["weight_blocks"].sum() == pytest.approx(122.0, abs=1e-9)


@XFAIL
def test_t6s_k4_is_short_and_emits_info(tmp_path_factory):
    sv, h, fp, out, cd = _t6s(tmp_path_factory, n=6, k=4, hours=12)
    per = _periods(out)
    assert sorted(per.loc[per["forced_reason"].astype(str) == "shoulder", "blk"]) == [60, 70, 80]
    assert "ts.shoulder_short" in _text(out) + " ".join(h.checks["check_id"].astype(str))
    assert g.status_of(h, "ts.shoulder") == "pass"
    lv = list(_leaves(json.loads((out / "periods_meta.json").read_text())["shoulder"]))
    assert _has(lv, 4) and _has(lv, 3) and _has(lv, 1.0)                # k, k_eff, coverage


@XFAIL
def test_t6s_n4_k3_is_too_many_forced(tmp_path):
    from capex.data import DataError
    _load(tmp_path / "ok", _sw(6, 3, 12))                               # control: n = 6 loads
    with pytest.raises(DataError, match=r"ts\.too_many_forced"):
        _load(tmp_path / "bad", _sw(4, 3, 12))


@XFAIL
@pytest.mark.parametrize("k,want", [(1, [60]), (2, [60, 70])])
def test_t6s_b_tie_variant(tmp_path_factory, k, want):
    sv, h, fp, out, cd = _t6s(tmp_path_factory, n=4 + k, k=k, hours=13, spikes=L.T6S_B_SPIKES, tag="t6sb")
    per = _periods(out)
    assert sorted(per.loc[per["forced_reason"].astype(str) == "shoulder", "blk"]) == want
    assert g.status_of(h, "ts.shoulder") == "pass"
    lv = list(_leaves(json.loads((out / "periods_meta.json").read_text())["shoulder"]))
    assert _has(lv, 180.0) and _has(lv, 13)                             # L* = 180, H = 13
    fit = pd.read_csv(out / "ts_fit.csv")
    ranks = sorted(int(m.split("@")[1]) for m in fit["metric"] if str(m).startswith("nl_tail_err_h@"))
    assert ranks == [1, 13, 50, 100]                                    # H = 13 coincides with rank 13: distinct


# ----------------------------------------------------------------------------------------------------------- input validation
@XFAIL
def test_validation_hours_with_k0_is_data_error(tmp_path):
    from capex.data import DataError
    _load(tmp_path / "ok", _sw(6, 2, 50))                               # control: hours with k > 0 loads
    for name, sw in (("k0", _sw(6, 0, 50)), ("kabsent", _sw(6, None, 50))):
        with pytest.raises(DataError, match=r"ts\.shoulder\.hours"):
            _load(tmp_path / name, sw)


@XFAIL
def test_validation_shoulder_keys_need_f07(tmp_path):
    from capex.data import DataError
    _load(tmp_path / "ok", _sw(6, 2, 12))                               # control: F-0.7 loads
    for ver in ("F-0.6", "F-0.5"):
        with pytest.raises(DataError, match=r"ts\.shoulder"):
            _load(tmp_path / ver.replace(".", ""), _sw(6, 2, 12), version=ver)
        with pytest.raises(DataError, match=r"ts\.shoulder\.hours"):
            _load(tmp_path / ("h" + ver.replace(".", "")), _sw(6, 2, 12), version=ver)


@XFAIL
def test_validation_hours_beyond_j_times_72(tmp_path):
    from capex.data import DataError
    _load(tmp_path / "ok", _sw(6, 1, 122 * 72))                         # control: H = J*72 is allowed
    with pytest.raises(DataError):
        _load(tmp_path / "bad", _sw(6, 1, 122 * 72 + 1))


@XFAIL
@pytest.mark.parametrize("mode", ["full_blocks", None])
def test_validation_non_clustered_mode_is_an_error(tmp_path, mode):
    from capex.data import DataError
    _load(tmp_path / "ok", _sw(6, 2, 12))
    sw = {"ts.shoulder.k": 2, "ts.shoulder.hours": 12}
    if mode:
        sw["ts.mode"] = mode
    with pytest.raises(DataError, match=r"ts\.|clustered"):
        _load(tmp_path / "bad", sw)


@XFAIL
@pytest.mark.parametrize("sw_bad", [{"ts.shoulder.k": -1}, {"ts.shoulder.hours": 0}, {"ts.shoulder.k": 1.5}])
def test_validation_k_and_hours_ranges(tmp_path, sw_bad):
    from capex.data import DataError
    _load(tmp_path / "ok", _sw(6, 2, 12))
    with pytest.raises(DataError, match=r"ts\.shoulder"):
        _load(tmp_path / "bad", {**_sw(6, 2, 12), **sw_bad})


# ----------------------------------------------------------------------------------------------------------------- k = 0 identity
_MASK = re.compile(r"version|git|dirty|timestamp|machine|python|packages|solve_time|stage_|iterations|run_id|created|fingerprint|sha256", re.I)


def _mask_json(o):
    if isinstance(o, dict):
        return {k: _mask_json(v) for k, v in o.items() if not _MASK.search(k)}
    if isinstance(o, list):
        return [_mask_json(v) for v in o]
    return o


_NEST_MASK = re.compile(r"version|git|dirty", re.I)


def _strip_nested(o):
    """Spec A10 / section 7.1.11: "version and git fields masked" and "only the fingerprint changes once (code version)": the case manifest
    kept verbatim in components['config'] carries `formulation_version` (F-0.6 vs F-0.7), so version/git keys are masked at any depth.
    Also (7.1.11 "With k = 0 (or the keys absent) an F-0.7 case is A10-identical"): a `ts.shoulder.*` switch explicitly at its off value 0
    is the same input as the key being absent, so it is dropped. Any other config difference (e.g. ts.n_periods) is kept."""
    if isinstance(o, dict):
        return {k: _strip_nested(v) for k, v in o.items()
                if not _NEST_MASK.search(str(k)) and not (str(k).startswith("ts.shoulder.") and v == 0 and not isinstance(v, bool))}
    if isinstance(o, list):
        return [_strip_nested(v) for v in o]
    return o


def _components(fp):
    return _strip_nested({k: v for k, v in fp.components.items() if not _MASK.search(str(k))})


def _same_outputs(a: Path, b: Path, fa=None, fb=None) -> list[str]:
    """Differences between two run folders, version/git fields masked: every .csv byte for byte, `periods_meta.json` as masked JSON,
    same file set (no new outputs), same LP size and objective, same fingerprint components (masked)."""
    diffs = []
    na, nb = sorted(p.name for p in a.iterdir()), sorted(p.name for p in b.iterdir())
    if na != nb:
        diffs.append(f"file sets differ: {sorted(set(na) ^ set(nb))}")
    for n in sorted(set(na) & set(nb)):
        if n.endswith(".csv") and (a / n).read_bytes() != (b / n).read_bytes():
            diffs.append(n)
        if n == "periods_meta.json" and _mask_json(json.loads((a / n).read_text())) != _mask_json(json.loads((b / n).read_text())):
            diffs.append(n)
        if n == "run.json":
            ja, jb = json.loads((a / n).read_text()), json.loads((b / n).read_text())
            for key in ("z_total_usd_yr", "z0_usd_yr", "rows", "cols", "nnz", "status"):
                if ja.get(key) != jb.get(key):
                    diffs.append(f"run.json:{key}")
    if fa is not None and _components(fa) != _components(fb):
        diffs.append("fingerprint components")
    return diffs


def test_identity_comparator_is_deterministic_on_f06_t6s(tmp_path_factory):
    """Control for the comparator itself (runs now): two F-0.6 runs of the same T6s case compare identical, and a changed case does not."""
    r1 = _t6s(tmp_path_factory, 6, version="F-0.6", tag="ctl_a")
    from capex.run import run_case
    root = tmp_path_factory.mktemp("ctl_b")
    cd = L.stage_t6s(root / "a", "t6s", _sw(6), version="F-0.6")
    _, _, fp2 = run_case(cd, root / "o")
    assert _same_outputs(r1[3], root / "o", r1[2], fp2) == []
    r3 = _t6s(tmp_path_factory, 5, version="F-0.6", tag="ctl_c")
    assert _same_outputs(r1[3], r3[3], r1[2], r3[2]) != []
    # non-vacuity: the components comparison itself (not only CSVs) sees a real LP-relevant config difference (ts.n_periods 6 vs 5)
    assert _components(r1[2]) != _components(r3[2])


@XFAIL
@pytest.mark.parametrize("variant", ["keys_absent", "k0_explicit"])
def test_k0_identity_t6s_equals_f06(tmp_path_factory, variant):
    base = _t6s(tmp_path_factory, 6, version="F-0.6", tag="ctl_a")
    sw_k = None if variant == "keys_absent" else 0
    new = _t6s(tmp_path_factory, 6, k=sw_k, version="F-0.7", tag=f"id_{variant}")
    assert _same_outputs(base[3], new[3], base[2], new[2]) == []
    assert (base[3] / "periods.csv").read_bytes() == (new[3] / "periods.csv").read_bytes()
    assert (base[3] / "block_map.csv").read_bytes() == (new[3] / "block_map.csv").read_bytes()
    ids = _text(new[3])
    assert "nl_tail_err_h" not in ids and "shoulder" not in json.loads((new[3] / "periods_meta.json").read_text())
    assert "ts.shoulder" not in set(new[1].checks["check_id"])           # health check only with k > 0


def _x_run(tmp_path_factory, case, version, n, extra=None, tag="x"):
    key = (tag, case, version, n, tuple(sorted((extra or {}).items())))
    if key not in _CACHE:
        import g5blib as b
        from capex.run import run_case
        root = tmp_path_factory.mktemp(f"{tag}_{case}_{version.replace('.', '')}")
        cd = b.stage(case, root / "a", name=case, switches={**CLUSTERED, "ts.n_periods": n, **(extra or {})}, version=version)
        sv, h, fp = run_case(cd, root / "o")
        _CACHE[key] = (sv, h, fp, root / "o")
    return _CACHE[key]


@XFAIL
@pytest.mark.ci
@pytest.mark.parametrize("case", X_FAMILY)
def test_k0_identity_x_family_x4(tmp_path_factory, case):
    """A10: with k = 0 (keys absent) an F-0.7 X(n) run equals the same case at F-0.6 (small n for speed; the X(12) value is the slow variant)."""
    a = _x_run(tmp_path_factory, case, "F-0.6", 4)
    b = _x_run(tmp_path_factory, case, "F-0.7", 4)
    assert _same_outputs(a[3], b[3], a[2], b[2]) == []


@XFAIL
@pytest.mark.ci
def test_k0_identity_x_explicit_k0_equals_keys_absent(tmp_path_factory):
    a = _x_run(tmp_path_factory, "rts_gmlc_x", "F-0.6", 4)
    b = _x_run(tmp_path_factory, "rts_gmlc_x", "F-0.7", 4, {"ts.shoulder.k": 0})
    assert _same_outputs(a[3], b[3], a[2], b[2]) == []


@XFAIL
@pytest.mark.slow
@pytest.mark.parametrize("case", X_FAMILY)
def test_k0_identity_x_family_x12_slow(tmp_path_factory, case):
    import os
    n = int(os.environ.get("CAPEX_SLOW_N", 12))
    a = _x_run(tmp_path_factory, case, "F-0.6", n, tag="xs")
    b = _x_run(tmp_path_factory, case, "F-0.7", n, tag="xs")
    assert _same_outputs(a[3], b[3], a[2], b[2]) == []


@XFAIL
@pytest.mark.ci
def test_k0_identity_gate5_cn_star_fixed_fleet(tmp_path_factory):
    """C(n*): the fixed-fleet clustered run (cases/rts_gmlc, defaults) at F-0.6 vs F-0.7 with k = 0 (n = 4 here; n* = 12 in the slow job)."""
    a = _x_run(tmp_path_factory, "rts_gmlc", "F-0.6", 4, tag="c")
    b = _x_run(tmp_path_factory, "rts_gmlc", "F-0.7", 4, tag="c")
    assert _same_outputs(a[3], b[3], a[2], b[2]) == []


# ------------------------------------------------------------------------------------------------------------------- mutations M23 / M24
def _wrap_load_case(monkeypatch, mutate):
    import capex.run as run_mod
    orig = run_mod.load_case
    monkeypatch.setattr(run_mod, "load_case", lambda *a, **k: mutate(orig(*a, **k)))


def _control_shoulder(tmp_path_factory):
    sv, h, fp, out, cd = _t6s(tmp_path_factory, n=6, k=1, hours=12, tag="mut_ctl")
    for c in ("ts.shoulder", "ts.weights", "ts.assignment", "ts.data_copy"):
        assert g.status_of(h, c) == "pass", f"control must be clean: {c}"
    assert "fail" not in set(h.checks["status"]), g.failing(h)
    return _periods(out), out, cd


@XFAIL
def test_m23_selection_by_max_nl_fails_ts_shoulder(tmp_path_factory, tmp_path, monkeypatch):
    """k = 1 on T6s: correct pick b60; M23 picks b80. Emulated by giving the shoulder period block 80's data and source date."""
    per, out, cd = _control_shoulder(tmp_path_factory)
    row = per[per["blk"] == 60].iloc[0]
    assert row["forced_reason"] == "shoulder"
    nl = L.t6s_nl(L.T6S_SPIKES)
    import datetime as dt
    date80 = (dt.date(2020, 1, 1) + dt.timedelta(days=3 * 79)).isoformat()   # block 80 starts on day 3*79 + 1
    hits = {"n": 0}

    def mutate(case):
        p = list(case.periods).index(row["period_id"])
        d = np.array(case.demand, float)
        d[:, p, :] = nl[79]
        hits["n"] += 1
        upd = {"demand": d}
        for f in dataclasses.fields(case):
            v = getattr(case, f.name)
            if isinstance(v, pd.DataFrame) and "source_start_date" in v.columns and "period_id" in v.columns:
                v = v.copy()
                v.loc[v["period_id"] == row["period_id"], "source_start_date"] = date80
                upd[f.name] = v
        return dataclasses.replace(case, **upd)
    _wrap_load_case(monkeypatch, mutate)
    from capex.run import run_case
    _sv, h, _ = run_case(cd, tmp_path / "mut")
    assert hits["n"] == 1, "vacuity guard: load_case was not wrapped"
    assert "ts.shoulder" in g.failing(h), f"M23 not caught; failing: {g.failing(h)}"


@XFAIL
def test_m24_shoulder_period_rescaled_fails_ts_data_copy(tmp_path_factory, tmp_path, monkeypatch):
    """M24: a shoulder period treated as non-forced in 7.1.6 gets a rescale factor s_q != 1. Emulated by scaling its load by 1.01."""
    per, out, cd = _control_shoulder(tmp_path_factory)
    pid = per[per["blk"] == 60].iloc[0]["period_id"]
    hits = {"n": 0}

    def mutate(case):
        d = np.array(case.demand, float)
        p = list(case.periods).index(pid)
        before = d[:, p, :].copy()
        d[:, p, :] *= 1.01
        assert not np.array_equal(before, d[:, p, :]), "vacuity guard"
        hits["n"] += 1
        return dataclasses.replace(case, demand=d)
    _wrap_load_case(monkeypatch, mutate)
    from capex.run import run_case
    _sv, h, _ = run_case(cd, tmp_path / "mut")
    assert hits["n"] == 1
    assert "ts.data_copy" in g.failing(h), f"M24 not caught; failing: {g.failing(h)}"


@XFAIL
@pytest.mark.slow
def test_m24_on_x_with_s_q_not_one_slow(tmp_path_factory, tmp_path, monkeypatch):
    """Spec-named case: rts_gmlc_x at N = 12, k = 4 (s_q != 1 there); shoulder period load scaled as a rescale would."""
    import os
    import g5blib as b
    from capex.run import run_case
    n = int(os.environ.get("CAPEX_SLOW_N", 12))
    cd = b.stage("rts_gmlc_x", tmp_path / "a", name="rts_gmlc_x", switches={**CLUSTERED, "ts.n_periods": n, "ts.shoulder.k": 4}, version="F-0.7")
    _sv, h0, _ = run_case(cd, tmp_path / "ctl")
    assert g.status_of(h0, "ts.data_copy") == "pass" and g.status_of(h0, "ts.shoulder") == "pass"
    per = pd.read_csv(tmp_path / "ctl" / "periods.csv")
    pid = per[per["forced_reason"].astype(str) == "shoulder"].iloc[0]["period_id"]

    def mutate(case):
        d = np.array(case.demand, float)
        d[:, list(case.periods).index(pid), :] *= 1.01
        return dataclasses.replace(case, demand=d)
    _wrap_load_case(monkeypatch, mutate)
    _sv, h, _ = run_case(cd, tmp_path / "mut")
    assert "ts.data_copy" in g.failing(h)
