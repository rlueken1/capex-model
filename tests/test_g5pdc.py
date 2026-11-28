"""Unit tests of the Gate 5 verifier reference code tests/g5pdc.py against HAND values (G5-4; gate-5.md T6h, T6i;
formulation 7.1.10 C1-C4). No capex import: these pass now and pin the reference before it judges any run.

Hand sample for T6h (derived on paper, every number below is an exact rational):
  model = 3 periods of 72 hours, w = {1, 5, 116}  (total mass 122 * 72 = 8784 real hours)
    p1 (w=1)   : all 72 hours at 120
    p2 (w=5)   : all 72 hours at 0
    p3 (w=116) : 36 hours at 10 and 36 hours at 30
  masses: 0 -> 360, 10 -> 4176, 30 -> 4176, 120 -> 72;  F: 5/122, 63/122, 121/122, 1
  reference = 8784-hour series, 4392 hours at 15 and 4392 hours at 25  (Q = 15 on (0, 1/2], 25 on (1/2, 1]; mean 20)
  W1 = 15 d + 5 (1/2 - d) + 15 (b - 1/2) + 5 (c - b) + 95 (1 - c) with d = 5/122, b = 63/122, c = 121/122
     = (75 + 280 + 30 + 290 + 95) / 122 = 770/122
  trimmed (u <= 0.95 = 115.9/122): last term gone and 5 (c - b) cut to 5 (0.95 - b) -> (75 + 280 + 30 + 264.5)/122 = 649.5/122
"""
from __future__ import annotations

from datetime import date
from fractions import Fraction

import numpy as np
import pytest

import g5pdc as g

W = [1.0, 5.0, 116.0]


def model_prices():
    p = np.zeros((3, 72))
    p[0, :] = 120.0
    p[1, :] = 0.0
    p[2, :36], p[2, 36:] = 10.0, 30.0
    return p


REF = (np.r_[np.full(4392, 15.0), np.full(4392, 25.0)], np.ones(8784))
W1_HAND = 770 / 122
W1_TRIM_HAND = 649.5 / 122


# ------------------------------------------------------------------------------------------------ quantiles (T6h)
def test_quantile_is_left_continuous_and_has_no_interpolation():
    v, w = [10.0, 20.0, 30.0], [1.0, 5.0, 116.0]            # F = 1/122, 6/122, 1
    assert g.quantile(v, w, 1 / 122) == 10.0                  # F(10) >= u exactly: the left-continuous inverse stays at 10
    assert g.quantile(v, w, 1 / 122 + 1e-9) == 20.0
    assert g.quantile(v, w, 6 / 122) == 20.0
    assert g.quantile(v, w, 6 / 122 + 1e-9) == 30.0
    assert g.quantile(v, w, 1.0) == 30.0 and g.quantile(v, w, 0.0) == 10.0
    assert g.quantile([0.0, 1.0], [1.0, 1.0], 0.5) == 0.0     # half-mass breakpoint belongs to the lower value
    assert g.quantile([0.0, 1.0], [1.0, 1.0], 0.5000001) == 1.0


def test_quantile_ties_and_order_independent():
    a = g.quantile([3.0, 1.0, 2.0, 2.0], [1.0, 1.0, 1.0, 1.0], 0.5)
    b = g.quantile([2.0, 2.0, 1.0, 3.0], [1.0, 1.0, 1.0, 1.0], 0.5)
    assert a == b == 2.0                                        # F(1) = 1/4, F(2) = 3/4


def test_weighted_quantile_differs_from_unweighted_hand_case():
    m = g.make_sample(model_prices(), W)
    uw = g.make_sample(model_prices(), [1, 1, 1])
    assert g.quantile(*m.mid, 0.50) == 10.0 and g.quantile(*m.mid, 0.75) == 30.0
    assert g.quantile(*uw.mid, 0.25) == 0.0                   # unweighted: F(0) = 1/3
    assert g.quantile(*m.mid, 0.99) == 30.0 and g.quantile(*uw.mid, 0.99) == 120.0       # the M17 signature: upper tail


# ------------------------------------------------------------------------------------------------ W1 (T6h)
def test_w1_point_masses():
    assert g.w1(([0.0], [1.0]), ([1.0], [7.0])) == pytest.approx(1.0, abs=1e-15)
    assert g.w1(([0.0], [1.0]), ([1.0], [7.0]), 0.95) == pytest.approx(0.95, abs=1e-15)
    a = ([1.0, 2.0, 5.0], [3.0, 1.0, 2.0])
    assert g.w1(a, a) == 0.0 and g.w1(a, a, 0.95) == 0.0


def test_w1_exact_hand_value_3_period_weighted_sample():
    m = g.make_sample(model_prices(), W)
    assert m.w.sum() == 8784.0
    assert g.w1(m.mid, REF) == pytest.approx(W1_HAND, abs=1e-12)
    assert g.w1(REF, m.mid) == pytest.approx(W1_HAND, abs=1e-12)          # symmetric
    assert g.w1_cdf(m.mid, REF) == pytest.approx(W1_HAND, abs=1e-12)      # independent CDF identity gives the same area


def test_trimmed_w1_hand_value():
    m = g.make_sample(model_prices(), W)
    assert g.w1(m.mid, REF, 0.95) == pytest.approx(W1_TRIM_HAND, abs=1e-12)


def test_metric_set_hand_values():
    m = g.make_sample(model_prices(), W)
    r = g.make_sample(np.tile(np.r_[np.full(36, 15.0), np.full(36, 25.0)], (122, 1)), np.ones(122))
    # r: 122 periods x 72 h, w = 1 -> 4392 hours at 15 and 4392 at 25 (a different shape, the same distribution as REF)
    assert g.mean(r.mid) == 20.0
    out = g.pdc_metrics(m, r)
    assert out["norm"] == 20.0
    assert out["w1_rel"] == pytest.approx(W1_HAND / 20, abs=1e-12)
    assert out["w1_rel_trim"] == pytest.approx(W1_TRIM_HAND / 20, abs=1e-12)
    assert out["q_err"] == {0.05: -5.0, 0.25: -5.0, 0.50: -5.0, 0.75: 5.0, 0.95: 5.0, 0.99: 5.0}
    assert out["share_gt100"] == (pytest.approx(1 / 122, abs=1e-15), 0.0)
    assert out["share_le0"] == (pytest.approx(5 / 122, abs=1e-15), 0.0)
    assert out["degenerate_midpoint"] is False and out["degenerate_midpoint_trim"] is False


def test_unweighted_hours_give_a_different_w1_so_M17_is_detectable():
    uw = g.make_sample(model_prices(), [1.0, 1.0, 1.0])
    assert abs(g.w1(uw.mid, REF) - W1_HAND) > 1.0


def test_w1_matches_cdf_identity_on_random_weighted_samples():
    rng = np.random.default_rng(5)
    for _ in range(25):
        a = (rng.normal(30, 20, 40).round(1), rng.integers(1, 9, 40).astype(float))
        b = (rng.normal(35, 25, 55).round(1), rng.integers(1, 5, 55).astype(float))
        assert g.w1(a, b) == pytest.approx(g.w1_cdf(a, b), rel=1e-12, abs=1e-12)
        assert g.w1(a, b, 0.95) <= g.w1(a, b) + 1e-12


def test_w1_is_invariant_to_weight_scale_and_hour_order():
    rng = np.random.default_rng(1)
    v, w = rng.normal(0, 1, 30), rng.integers(1, 5, 30).astype(float)
    ref = (rng.normal(0.2, 1, 20), np.ones(20))
    p = rng.permutation(30)
    assert g.w1((v, w), ref) == pytest.approx(g.w1((v[p], 7.0 * w[p]), ref), rel=1e-13)


# ------------------------------------------------------------------------------------------------ degenerate envelopes (T6h)
def test_envelopes_and_degenerate_flags_hand_values():
    """p3's 36 hours priced 30 become a [20, 40] interval (midpoint 30): the midpoint curve is unchanged, W1_lo equals the
    midpoint value (|20 - 25| = |30 - 25| = 5), W1_hi = 770/122 - 290/122 + 15*58/122 = 1350/122."""
    price = model_prices()
    lo, hi = price.copy(), price.copy()
    lo[2, 36:], hi[2, 36:] = 20.0, 40.0
    m = g.make_sample(price, W, lo, hi)
    assert m.degen.sum() == 36 and set(m.price[m.degen]) == {30.0}
    assert g.w1(m.mid, REF) == pytest.approx(W1_HAND, abs=1e-12)
    assert g.w1(m.env_lo, REF) == pytest.approx(770 / 122, abs=1e-12)
    assert g.w1(m.env_hi, REF) == pytest.approx(1350 / 122, abs=1e-12)
    r = g.make_sample(np.tile(np.r_[np.full(36, 15.0), np.full(36, 25.0)], (122, 1)), np.ones(122))
    out = g.pdc_metrics(m, r)
    assert out["degenerate_midpoint"] is True and out["degenerate_midpoint_trim"] is True
    assert out["w1_rel_hi"] == pytest.approx(1350 / 122 / 20, abs=1e-12) and out["w1_rel_lo"] == pytest.approx(770 / 122 / 20, abs=1e-12)


def test_degenerate_hour_in_the_trimmed_tail_flags_full_but_not_trimmed():
    """Only the 72 hours of p1 (mass 72/8784 = 1/122, the top of the curve, u > 121/122 > 0.95) are degenerate."""
    price = model_prices()
    lo, hi = price.copy(), price.copy()
    lo[0, :], hi[0, :] = 100.0, 140.0
    m = g.make_sample(price, W, lo, hi)
    assert set(m.price[m.degen]) == {120.0}
    assert m.degen.any() and not m.trimmed_includes_degenerate()
    r = g.make_sample(np.tile(np.r_[np.full(36, 15.0), np.full(36, 25.0)], (122, 1)), np.ones(122))
    out = g.pdc_metrics(m, r)
    assert out["degenerate_midpoint"] is True and out["degenerate_midpoint_trim"] is False
    assert out["w1_rel_trim"] == pytest.approx(W1_TRIM_HAND / 20, abs=1e-12)           # trimmed value unaffected by the tail


def test_system_price_is_load_weighted():
    d = np.array([[[100.0, 300.0]], [[300.0, 100.0]]])         # (Z=2, P=1, T=2)
    p = np.array([[[10.0, 10.0]], [[50.0, 90.0]]])
    np.testing.assert_allclose(g.system_price(d, p), [[(1000 + 15000) / 400, (3000 + 9000) / 400]])


# ------------------------------------------------------------------------------------------------ calendar (T6i)
D = date
REP = np.arange(1, 73, dtype=float)[None, :]                    # one period, pi[t] = t


def two_blocks():
    """Block 1: Thu 2020-01-30 (Thu, Fri, Sat). Block 2: Mon 2020-02-03 (Mon, Tue, Wed). The ONE representative block starts
    on Sat 2020-01-04 (Sat, Sun, Mon)."""
    return g.Blocks(start=(D(2020, 1, 30), D(2020, 2, 3)), rep=np.array([0, 0]), hours=np.array([72, 72]),
                    rep_start=(D(2020, 1, 4),))


def test_on_peak_clock_rule():
    mon = D(2020, 2, 3)
    assert not g.is_on_peak(mon, 7) and g.is_on_peak(mon, 8) and g.is_on_peak(mon, 23) and not g.is_on_peak(mon, 24)
    assert g.is_on_peak(mon, 24 + 8)                              # Tuesday HE08
    assert not g.is_on_peak(D(2020, 2, 1), 12) and not g.is_on_peak(D(2020, 2, 2), 12)       # Sat, Sun
    assert g.is_on_peak(D(2020, 1, 31), 12)                       # Friday
    assert not g.is_on_peak(D(2020, 1, 31), 24 + 12)              # Saturday (second day of a Friday-start block)


def test_monthly_on_off_peak_hand_values_and_mismatch_share():
    """Hand values (pi[t] = t):
    Jan on-peak : Jan 30 t=8..23 (mean 15.5), Jan 31 t=32..47 (mean 39.5)            -> 27.5
    Jan off-peak: Jan 30 t=1..7,24 (52) + Jan 31 t=25..31,48 (244) = 296 over 16 h   -> 18.5
    Feb on-peak : block 2 t=8..23, 32..47, 56..71 (means 15.5, 39.5, 63.5)           -> 39.5 (block 1's Feb 1 is a Saturday)
    Feb off-peak: block 1 t=49..72 (1452) + block 2 off-peak t=1..7,24..31,48..55,72 (732) over 48 h -> 45.5
    mismatch: real on-peak hours 32 (block 1) + 48 (block 2) = 80; the representative block is Sat, Sun, Mon, so only its
    day 3 (t=56..71) is on-peak: the 16 real on-peak hours at t=56..71 of block 2 (a Wednesday) match, the other 64 do not
    -> 64/80 = 0.8"""
    mm, share = g.monthly_onoff(REP, two_blocks())
    got = mm.set_index(["month", "block"])
    assert got.loc[(1, "onpeak"), "mean"] == pytest.approx(27.5, abs=1e-12) and got.loc[(1, "onpeak"), "n_hours"] == 32
    assert got.loc[(1, "offpeak"), "mean"] == pytest.approx(18.5, abs=1e-12) and got.loc[(1, "offpeak"), "n_hours"] == 16
    assert got.loc[(2, "onpeak"), "mean"] == pytest.approx(39.5, abs=1e-12) and got.loc[(2, "onpeak"), "n_hours"] == 48
    assert got.loc[(2, "offpeak"), "mean"] == pytest.approx(45.5, abs=1e-12) and got.loc[(2, "offpeak"), "n_hours"] == 48
    assert share == pytest.approx(0.8, abs=1e-15)
    assert len(mm) == 4


def test_mismatch_zero_when_representative_has_the_same_weekday_pattern():
    b = g.Blocks(start=(D(2020, 2, 3),), rep=np.array([0]), hours=np.array([72]), rep_start=(D(2020, 3, 2),))   # both Mondays
    _, share = g.monthly_onoff(REP, b)
    assert share == 0.0


def test_daily_spread_hand_values_with_remainder():
    """Representative day spreads [23, 46, 0] (pi = t on day 1, 2t on day 2, 5 on day 3). Blocks: two full (Thu Jan 30 and
    Mon Feb 3) and a one-day remainder block (24 h, Thu Feb 6, r_y = 1).
    n_{p,k} = 2 + 1 = 3, 2, 2 (sum 7 = D_y).
    Monthly means: Jan = (23 + 46)/2 = 34.5 (Jan 30, 31); Feb = (0 + 23 + 46 + 0 + 23)/5 = 18.4."""
    pi = np.r_[np.arange(1, 25.0), 2 * np.arange(25, 49.0), np.full(24, 5.0)][None, :]
    b = g.Blocks(start=(D(2020, 1, 30), D(2020, 2, 3), D(2020, 2, 6)), rep=np.array([0, 0, 0]),
                 hours=np.array([72, 72, 24]), rep_start=(D(2020, 1, 4),))
    ds = g.daily_spreads(pi, b)
    assert ds["spread"].tolist() == [23.0, 46.0, 0.0] and ds["n_days"].tolist() == [3.0, 2.0, 2.0]
    assert ds["n_days"].sum() == 7.0
    assert g.block_weights(b, 1)[0] == pytest.approx(2 + 24 / 72)
    ms = g.monthly_daily_spread(pi, b)
    assert ms[1] == pytest.approx(34.5, abs=1e-12) and ms[2] == pytest.approx(18.4, abs=1e-12)


def test_daily_spread_flags_degenerate_days():
    pi = np.arange(72.0)[None, :]
    deg = np.zeros((1, 72), bool)
    deg[0, 30] = True                                              # day 2
    b = g.Blocks(start=(D(2020, 1, 6),), rep=np.array([0]), hours=np.array([72]), rep_start=(D(2020, 1, 6),))
    assert g.daily_spreads(pi, b, deg)["degenerate_midpoint"].tolist() == [False, True, False]


def test_weights_sum_identity():
    b = g.Blocks(start=(D(2021, 1, 1),) * 4, rep=np.array([0, 1, 1, 1]), hours=np.array([72, 72, 72, 48]),
                 rep_start=(D(2021, 1, 1), D(2021, 1, 4)))
    w = g.block_weights(b, 2)
    assert w[0] == 1.0 and w[1] == pytest.approx(2 + 48 / 72)
    assert Fraction(float(w.sum())).limit_denominator(1000) == Fraction(11, 3)


# ------------------------------------------------------------------------------------------------ statistics
def test_rel_bias_mae_pearson_hand():
    ref, mod = np.array([10.0, 20.0, 30.0]), np.array([12.0, 18.0, 33.0])
    assert g.rel_bias(mod, ref) == pytest.approx(3.0 / 60.0)
    assert g.mae_rel(mod, ref) == pytest.approx((2 + 2 + 3) / 3 / 20)
    assert g.pearson([1, 2, 3], [2, 4, 6]) == pytest.approx(1.0) and g.pearson([1, 2, 3], [3, 2, 1]) == pytest.approx(-1.0)


# ------------------------------------------------------------------------------------------------ cross-check with part A
def test_g5pdc_agrees_with_the_independent_pdc_code_of_tests_g5lib():
    """Two independently written implementations of the same spec (this file's g5pdc, and the part-A verifier's tests/g5lib.py:
    quantile-step merge on the union of breakpoints) agree to 1e-12 on random weighted samples, full and trimmed, and on the
    left-continuous quantile."""
    import g5lib as other
    if not (hasattr(other, "w1") and hasattr(other, "wquantile")):
        pytest.skip("Gate 5: tests/g5lib.py has no w1/wquantile (part A API changed); cross-check not possible")
    rng = np.random.default_rng(11)
    for _ in range(30):
        va, wa = rng.normal(30, 20, 60).round(1), rng.integers(1, 9, 60).astype(float)
        vb, wb = rng.normal(35, 25, 45).round(1), rng.integers(1, 5, 45).astype(float)
        assert g.w1((va, wa), (vb, wb)) == pytest.approx(other.w1(va, wa, vb, wb), rel=1e-12, abs=1e-12)
        assert g.w1((va, wa), (vb, wb), 0.95) == pytest.approx(other.w1(va, wa, vb, wb, 0.0, 0.95), rel=1e-12, abs=1e-12)
        for u in (0.05, 0.25, 0.5, 0.75, 0.95, 0.99):
            assert g.quantile(va, wa, u) == other.wquantile(va, wa, u)
