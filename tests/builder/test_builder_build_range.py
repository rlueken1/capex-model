"""Builder smoke tests for G5b-4b (`audit.build_range`). The verifier's judging tests are tests/xcheck and tests/gate5b."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "gate5b"))
import g5blib as g                                                  # noqa: E402  (case stager only)

from capex.data import DataError, build_range_mode, load_case       # noqa: E402


def test_switch_values() -> None:
    assert build_range_mode("off") is False and build_range_mode(False) is False
    assert build_range_mode("on") is True and build_range_mode(True) is True
    assert build_range_mode(["gas_ct"]) == ("gas_ct",)
    for bad in ([], "all", 3, [1]):
        with pytest.raises(DataError):
            build_range_mode(bad)


def test_on_writes_table_and_outputs_stay_in_range(tmp_path) -> None:
    d = g.stage("T5b_arb", tmp_path, version="F-0.6", switches={"audit.build_range": "on"})
    sv, health, _ = g.solve_health(d, tmp_path / "out")
    br = health.audit.build_range.table
    assert (tmp_path / "out" / "build_range.csv").exists()
    assert list(br.columns) == ["tech", "measure", "x_star", "x_min", "x_max", "width", "unique", "status_min", "status_max",
                                "z_star", "eps"]
    assert set(br["measure"]) <= {"mw", "mwh"} and {"mw", "mwh"} <= set(br["measure"])
    assert (br["x_min"] - 1e-6 <= br["x_star"]).all() and (br["x_star"] <= br["x_max"] + 1e-6).all()
    assert (health.checks["check_id"] == "build.range_solve").sum() == 1 and health.status != "fail"


def test_off_writes_nothing(tmp_path) -> None:
    d = g.stage("T5b_arb", tmp_path, version="F-0.6")
    _, health, _ = g.solve_health(d, tmp_path / "out")
    assert health.audit.build_range is None and not (tmp_path / "out" / "build_range.csv").exists()
    assert "build.range_solve" not in set(health.checks["check_id"])


def test_listed_tech_only(tmp_path) -> None:
    d = g.stage("T5b_arb", tmp_path, version="F-0.6", switches={"audit.build_range": ["no_such_tech"]})
    with pytest.raises(Exception, match="without a candidate column"):
        g.solve_health(d, tmp_path / "out")
