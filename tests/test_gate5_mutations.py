"""Gate 5 audit-mutation tests M11, M12, M13', M14, M15, M17 (docs/gates/gate-5.md section 5; formulation 8 hook 13 "Mutation hooks").
Each mutant injects one fault and must make at least one NAMED check fail (not raise); each test has a clean control run and a
vacuity guard (the mutated path was hit and the fault changed something), as for M7-M16.

| id   | hook used here                                                                  | fault                                              | must fail                                 |
| M11  | wrap capex.run.build_lp (LP only): scale B_j in st_link rows                    | (1-s)^72 -> (1-s)                                  | storage.link_recompute                    |
| M12  | wrap capex.run.health_report: swap two rows of the case's block_map after solve | blocks 3, 4 exchange periods                       | ts.assignment / ts.weights / link_recompute |
| M13' | wrap capex.run.load_case: forced period w = 2, another period w - 1             | sum w unchanged                                    | ts.weights                                |
| M14  | wrap capex.run.build_lp: relax one st_link_hi row to +inf                       | row dropped (shape toy where the row is the limiter) | storage.link_bounds                       |
| M15  | wrap capex.run.load_case: period p's demand copied from period q's block        | LP is consistent with the wrong data               | ts.data_copy                              |
| M17  | (a) T6h comparison on an unweighted reference (runs now); (b) capex.scoreboard  | w_p ignored in the PDC                             | T6h comparison                            |

HOOK ASSUMPTIONS (the formulation names the faults, not module paths; SPEC-GAP-7): LP rows/cols are looked up as `lp.rows["st_link"]`,
`lp.rows["st_link_hi"]`, `lp.cols["soc_b"]` with dims (resource, block), the labels of formulation 7.2; the case carries a DataFrame
with columns {block_j, period_id} (found by columns, any attribute or `tables` entry; data-schema 2.2); period data are
`Case.w` / `Case.demand` (existing names). If the G5-5 builder stores them elsewhere, only the small `_wrap_*` helpers below change.
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd
import pytest

import g5lib as g
from test_gate5_known_answers import _t6h_failures, run

CODE = pytest.mark.xfail(strict=True, reason="Gate 5 G5-5/G5-6: needs Gate 5 code (F-0.5 loader, capex.ts, storage.inter_period, ts.* checks)")
GATE5_CHECKS = ("ts.weights", "ts.assignment", "ts.data_copy", "storage.link_recompute", "storage.link_bounds", "storage.link_duals")


def _control(cd, out, must_pass=GATE5_CHECKS):
    sv, h, _ = run(cd, out / "control")
    ids = set(h.checks["check_id"])
    for c in must_pass:
        assert c in ids and g.status_of(h, c) == "pass", f"control run must be clean: {c}"
    assert "fail" not in set(h.checks["status"]), g.failing(h)
    return sv


def _wrap(monkeypatch, name, fn):
    import capex.run as run_mod
    orig = getattr(run_mod, name)
    monkeypatch.setattr(run_mod, name, lambda *a, **k: fn(orig, *a, **k))


def _wrap_build_lp(monkeypatch, mutate):
    def fn(orig, case, *a, **k):
        return mutate(orig(case, *a, **k), case)
    _wrap(monkeypatch, "build_lp", fn)


def _wrap_load_case(monkeypatch, mutate):
    def fn(orig, *a, **k):
        return mutate(orig(*a, **k))
    _wrap(monkeypatch, "load_case", fn)


# ------------------------------------------------------------------------------------------------ M11
@CODE
def test_m11_st_link_uses_one_minus_sigma_instead_of_the_72nd_power(tmp_path, monkeypatch):
    cd = g.toy(tmp_path / "c", "T5f")
    _control(cd, tmp_path / "ctl")
    sigma, hits = 1e-4, {"n": 0}

    def mutate(lp, case):
        a = lp.a.tolil()
        rb, cb = lp.rows["st_link"], lp.cols["soc_b"]
        fac = (1.0 - sigma) ** -(g.HB - 1)                           # (1-s)^72 -> (1-s)^1
        for r in range(rb.offset, rb.offset + rb.size):
            for i, (c, v) in enumerate(zip(a.rows[r], a.data[r])):
                if cb.offset <= c < cb.offset + cb.size and v < 0:   # the -(1-s)^h B_j entry (B_{j+} is +1)
                    a.data[r][i] = v * fac
                    hits["n"] += 1
        return dataclasses.replace(lp, a=a.tocsr())
    _wrap_build_lp(monkeypatch, mutate)
    _sv, h, _ = run(cd, tmp_path / "mut")
    assert hits["n"] >= g.NB, f"vacuity guard: B_j entries of st_link rows not found ({hits})"
    assert "storage.link_recompute" in g.failing(h), f"M11 not caught; failing: {g.failing(h)}"


# ------------------------------------------------------------------------------------------------ M12
@CODE
def test_m12_block_map_rows_swapped_after_the_solve(tmp_path, monkeypatch):
    cd = g.toy(tmp_path / "c", "T5c", mode="clustered", n=2)
    _control(cd, tmp_path / "ctl")
    hits = {"n": 0}

    def fn(orig, sv, *a, **k):
        bm = g.find_df(sv.case, {"block_j", "period_id"})
        assert bm is not None, "hook contract: the case must hold the block_map table (columns block_j, period_id)"
        i, j = bm.index[bm["block_j"] == 3][0], bm.index[bm["block_j"] == 4][0]       # an A block and a B block, neither a medoid
        assert bm.loc[i, "period_id"] != bm.loc[j, "period_id"]
        bm.loc[i, "period_id"], bm.loc[j, "period_id"] = bm.loc[j, "period_id"], bm.loc[i, "period_id"]
        hits["n"] += 1
        return orig(sv, *a, **k)
    _wrap(monkeypatch, "health_report", fn)
    _sv, h, _ = run(cd, tmp_path / "mut")
    assert hits["n"] == 1
    caught = set(g.failing(h)) & {"ts.assignment", "ts.weights", "storage.link_recompute", "storage.link_bounds"}
    assert caught, f"M12 not caught; failing: {g.failing(h)}"


# ------------------------------------------------------------------------------------------------ M13'
@CODE
def test_m13_prime_forced_period_with_weight_two(tmp_path, monkeypatch):
    sw = {"ts.mode": "clustered", "ts.n_periods": 16}
    cd = g.stage_t6(tmp_path / "a", "T6_forced", "m13", sw)
    sv = _control(cd, tmp_path / "ctl", must_pass=("ts.weights", "ts.assignment", "ts.data_copy"))
    per = pd.read_csv(tmp_path / "ctl" / "control" / "periods.csv")
    f = per.loc[per["rep_kind"] == "forced", "period_id"].iloc[0]
    o = per.loc[per["rep_kind"] != "forced"].sort_values("weight_blocks").iloc[-1]["period_id"]
    hits = {"n": 0}

    def mutate(case):
        w = np.array(case.w, float)
        pf, po = list(case.periods).index(f), list(case.periods).index(o)
        assert w[pf] == 1.0 and w[po] >= 2.0
        w[pf] += 1.0
        w[po] -= 1.0                                                 # identity sum w = D_y/3 still holds
        hits["n"] += 1
        assert abs(w.sum() - np.sum(case.w)) < 1e-12
        return dataclasses.replace(case, w=w)
    _wrap_load_case(monkeypatch, mutate)
    _sv, h, _ = run(cd, tmp_path / "mut")
    assert hits["n"] == 1
    assert "ts.weights" in g.failing(h), f"M13' not caught; failing: {g.failing(h)}"


# ------------------------------------------------------------------------------------------------ M14
@CODE
def test_m14_one_st_link_hi_row_dropped(tmp_path, monkeypatch):
    cd = g.write_toy(tmp_path / "c", g.shape_avail(), 1_800.0, 0.0, g.t5_switches("full_blocks", "all"), k_wind=300.0, case_id="shape")
    sv0 = _control(cd, tmp_path / "ctl")
    hits = {"n": 0}

    def mutate(lp, case):
        rb = lp.rows["st_link_hi"]
        row = int(rb.idx(0, 0))                                      # first storage resource, first block
        hi = np.array(lp.row_hi, float)
        assert np.isfinite(hi[row])
        hi[row] = np.inf                                             # the row is "dropped": no longer limits B_1 + e_hi - x^E
        hits["n"] += 1
        return dataclasses.replace(lp, row_hi=hi)
    _wrap_build_lp(monkeypatch, mutate)
    sv, h, _ = run(cd, tmp_path / "mut")
    assert hits["n"] == 1
    assert sv.z_total < sv0.z_total - 1_000.0, "vacuity guard: dropping the row must let block 1 cycle more energy than E0 allows"
    assert "storage.link_bounds" in g.failing(h), f"M14 not caught; failing: {g.failing(h)}"


# ------------------------------------------------------------------------------------------------ M15
@CODE
def test_m15_period_data_taken_from_the_wrong_block(tmp_path, monkeypatch):
    sw = {"ts.mode": "clustered", "ts.n_periods": 16}
    cd = g.stage_t6(tmp_path / "a", "T6_forced", "m15", sw)
    _control(cd, tmp_path / "ctl", must_pass=("ts.weights", "ts.assignment", "ts.data_copy"))
    per = pd.read_csv(tmp_path / "ctl" / "control" / "periods.csv")
    med = per.loc[per["rep_kind"] == "medoid", "period_id"].tolist()
    hits = {"n": 0}

    def mutate(case):
        d = np.array(case.demand, float)
        p, q = list(case.periods).index(med[0]), list(case.periods).index(med[1])
        assert not np.array_equal(d[:, p, :], d[:, q, :]), "vacuity guard: the two blocks must differ"
        d[:, p, :] = d[:, q, :]                                      # period p carries another block's load
        hits["n"] += 1
        return dataclasses.replace(case, demand=d)
    _wrap_load_case(monkeypatch, mutate)
    _sv, h, _ = run(cd, tmp_path / "mut")
    assert hits["n"] == 1
    assert "ts.data_copy" in g.failing(h), f"M15 not caught; failing: {g.failing(h)}"


# ------------------------------------------------------------------------------------------------ M17
def test_m17_reference_unweighted_pdc_fails_t6h():
    """Runs now: the T6h comparison itself is sensitive to M17 (an unweighted reference PDC fails it; the weighted one passes)."""
    ref = lambda x: g.pdc_ref(x["lo"], x["mid"], x["hi"], x["w"], x["ref"], x["wref"], x["deg"])               # noqa: E731
    unw = lambda x: g.pdc_ref(x["lo"], x["mid"], x["hi"], np.ones(x["w"].size), x["ref"], x["wref"], x["deg"])  # noqa: E731
    assert _t6h_failures(ref) == []
    bad = _t6h_failures(unw)
    assert {"w1", "w1_trim"} <= set(bad), bad


@pytest.mark.xfail(strict=True, reason="Gate 5 G5-6: capex.scoreboard not written (M17 mutates its PDC weights)")
def test_m17_capex_pdc_with_unweighted_hours_fails_t6h(monkeypatch):
    from capex import scoreboard
    orig = scoreboard.pdc_metrics
    hits = {"n": 0}

    def unweighted(*a, **k):
        k = dict(k)
        k["model_weight"] = np.ones(len(k["model_price"]))           # the mutant: w_p ignored
        hits["n"] += 1
        return orig(*a, **k)
    monkeypatch.setattr(scoreboard, "pdc_metrics", unweighted)
    cap = lambda x: g.capex_pdc(x["mid"], x["w"], x["ref"], x["wref"], model_lo=x["lo"], model_hi=x["hi"],      # noqa: E731
                                degenerate=x["deg"], trim=0.95)
    bad = _t6h_failures(cap)
    assert hits["n"] == 1 and {"w1", "w1_trim"} <= set(bad), (hits, bad)
