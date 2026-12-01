"""G5-8b verifier test for the `_wcorr` constant-series fix (DECISIONS 73(4)). Written from formulation 7.1.8 (`corr_max_abs`: max over
series pairs of |rho_model - rho_actual|, Pearson, model w_p-weighted) and the intent of Pearson's coefficient: a constant (or numerically
constant) series has no defined correlation, so it must be skipped, never reported; and every reported |rho| <= 1, so
corr_max_abs <= 2 always and a value of exactly 2.0 can only come from a spurious +1 vs -1 pair. The spec states no variance threshold;
these tests use series whose relative standard deviation is <= 1e-12, far below any sane threshold."""
from __future__ import annotations

import math

import numpy as np
import pytest

from capex.ts.fit import _wcorr, corr_max_abs

RNG = np.random.default_rng(7)
W = RNG.uniform(0.5, 3.0, 40)                                       # arbitrary positive weights
X = RNG.normal(size=40)
NEAR_CONSTANT = {
    "exact_1e6": np.full(40, 1.0e6),
    "exact_7.77": np.full(40, 7.77),                                # with W: mean subtraction leaves float-noise variance ~8e-31 > 0
    "exact_123.456": np.full(40, 123.456),                          # with W: float-noise variance ~2e-28 > 0
    "1e6_plus_1e-7_noise": 1.0e6 + 1e-7 * RNG.normal(size=40),
    "tiny_scale_exact": np.full(40, 1e-9),
}


@pytest.mark.parametrize("name", list(NEAR_CONSTANT))
def test_wcorr_near_constant_series_is_not_reported(name):
    c = NEAR_CONSTANT[name]
    assert math.isnan(_wcorr(c, X, W)) and math.isnan(_wcorr(X, c, W)) and math.isnan(_wcorr(c, c, W))


def test_wcorr_never_exceeds_one_and_matches_numpy_on_normal_series():
    for scale in (1.0, 1e6, 1e-6):
        y = 0.3 * X + RNG.normal(size=40)
        r = _wcorr(scale * X, y + 5 * scale, W)
        assert abs(r) <= 1.0 + 1e-12
        ru = _wcorr(scale * X, y, np.ones(40))
        assert ru == pytest.approx(np.corrcoef(X, y)[0, 1], abs=1e-9)
    assert _wcorr(X, X, W) == pytest.approx(1.0, abs=1e-12) and _wcorr(X, -X, W) == pytest.approx(-1.0, abs=1e-12)


@pytest.mark.parametrize("name", list(NEAR_CONSTANT))
def test_corr_max_abs_with_near_constant_series_is_not_2(name):
    """Actual and model both carry a near-constant series c next to two varying ones; the pairs involving c are skipped, so
    corr_max_abs equals the (a, b) pair's |rho_model - rho_actual| alone and is <= 2 (the old defect returned exactly 2.0)."""
    P, m = 5, 8
    w = np.array([3.0, 1.0, 2.0, 1.0, 0.5])
    a = RNG.normal(size=P * m); b = 0.6 * a + RNG.normal(size=P * m)
    ma = RNG.normal(size=(P, m)); mb = -0.5 * ma + RNG.normal(size=(P, m))
    c_act = np.resize(NEAR_CONSTANT[name], P * m)
    c_mod = np.resize(NEAR_CONSTANT[name], P * m).reshape(P, m)
    with_c = corr_max_abs({"a": a, "b": b, "c": c_act}, {"a": ma, "b": mb, "c": c_mod}, w)
    without = corr_max_abs({"a": a, "b": b}, {"a": ma, "b": mb}, w)
    expect = abs(_wcorr(ma.ravel(), mb.ravel(), np.repeat(w, m)) - _wcorr(a, b, np.ones(P * m)))
    assert with_c == pytest.approx(without, abs=1e-15) and without == pytest.approx(expect, abs=1e-12)
    assert 0.0 <= with_c <= 2.0 and with_c != 2.0
