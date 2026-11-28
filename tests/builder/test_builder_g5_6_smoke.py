"""Builder smoke tests for G5-6 (storage.inter_period rows, scoreboard). The verifier's judging tests are tests/test_gate5_*.py."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import g5lib as g                                                   # noqa: E402  (toy writer only; no expected value is taken from it)

from capex import scoreboard                                        # noqa: E402
from capex.data import load_case                                    # noqa: E402
from capex.model import build_lp                                    # noqa: E402
from capex.scoreboard.calendar import _onpeak                       # noqa: E402
from capex.storage_link import linking                              # noqa: E402

LINK_ROWS = ("st_imax", "st_imin", "st_link", "st_link_hi", "st_link_lo")


@pytest.mark.parametrize("inter, linked", [("off", False), ("flagged", True), ("all", True)])
def test_linked_rows_present_only_when_storage_is_linked(tmp_path, inter, linked) -> None:
    case = load_case(g.toy(tmp_path / "c", "T5a", inter=inter))
    lp = build_lp(case)
    assert (linking(case) is not None) is linked
    assert all((name in lp.rows) is linked for name in LINK_ROWS)
    assert ("st_emax" in lp.rows) and (lp.rows["st_emax"].size == 0) is linked
    assert all((name in lp.cols) is linked for name in ("soc_hi", "soc_lo", "soc_b"))


def test_linked_block_dimensions(tmp_path) -> None:
    case = load_case(g.toy(tmp_path / "c", "T5a"))
    lp = build_lp(case)
    assert lp.cols["soc_b"].shape == (1, g.NB) and lp.rows["st_link"].shape == (1, g.NB)
    assert lp.rows["st_imax"].shape == (1, g.NB, 72)
    assert np.isneginf(lp.col_lo[lp.cols["soc"].offset])               # e is free for linked storage


def test_on_peak_clock_rule() -> None:
    first = np.array(["2020-01-01", "2020-01-04"], dtype="datetime64[D]")          # a Wednesday and a Saturday
    month, on = _onpeak(first, np.arange(72)[None, :].repeat(2, axis=0))
    assert (month == 1).all()
    assert on[0, :72].sum() == 48 and on[1, :72].sum() == 16                       # Wed-Fri vs the Monday of Sat-Mon


def test_pdc_metrics_equal_weights_reduce_to_plain_w1() -> None:
    out = scoreboard.pdc_metrics(model_price=np.array([1.0, 3.0]), model_weight=np.array([1.0, 1.0]),
                                 ref_price=np.array([2.0, 2.0]), ref_weight=np.array([1.0, 1.0]))
    assert out["w1"] == pytest.approx(1.0) and out["w1_rel"] == pytest.approx(0.5) and out["degenerate_midpoint"] is False
