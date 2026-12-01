"""Builder smoke tests for G5-5 (capex.ts): runs complete, outputs exist, key/version gating. Not judging tests."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest
import yaml

from capex.data import DataError, load_case
from capex.run import run_case

CASES = Path(__file__).resolve().parents[2] / "cases"


def _stage(tmp_path: Path, version: str, switches: dict) -> Path:
    cd = tmp_path / "cases" / "T6_forced"
    cd.parent.mkdir(parents=True)
    (tmp_path / "data").symlink_to(CASES.parent / "data")
    shutil.copytree(CASES / "T6_forced", cd)
    cfg = yaml.safe_load((cd / "case.yaml").read_text())
    cfg["formulation_version"], cfg["switches"] = version, switches
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cd


def test_clustered_run_writes_the_hook_13_files(tmp_path):
    cd = _stage(tmp_path, "F-0.5", {"ts.mode": "clustered", "ts.n_periods": 12})
    _sv, health, _fp = run_case(cd, tmp_path / "o")
    for name in ("periods.csv", "block_map.csv", "ts_fit.csv", "ts_rescale.csv", "periods_meta.json"):
        assert (tmp_path / "o" / name).exists(), name
    assert {"ts.weights", "ts.assignment", "ts.data_copy", "ts.fit"} <= set(health.checks["check_id"])


def test_full_blocks_f05_case_gets_trivial_map_and_no_fit_files(tmp_path):
    cd = _stage(tmp_path, "F-0.5", {})
    run_case(cd, tmp_path / "o")
    assert (tmp_path / "o" / "block_map.csv").exists() and not (tmp_path / "o" / "ts_fit.csv").exists()


def test_earlier_version_case_writes_no_ts_files(tmp_path):
    cd = _stage(tmp_path, "F-0.4", {})
    run_case(cd, tmp_path / "o")
    assert not (tmp_path / "o" / "periods.csv").exists()


@pytest.mark.parametrize("switches", [{"ts.mode": "clustered", "ts.n_periods": 0}, {"ts.n_periods": 12}, {"ts.bogus": 1},
                                      {"ts.mode": "clustered", "ts.n_periods": 12, "ts.zone_weighting": "x"}])
def test_bad_ts_switches_are_data_errors(tmp_path, switches):
    with pytest.raises(DataError):
        load_case(_stage(tmp_path, "F-0.5", switches))


def test_ts_switch_needs_f05(tmp_path):
    with pytest.raises(DataError, match="ts.mode"):
        load_case(_stage(tmp_path, "F-0.4", {"ts.mode": "full_blocks"}))
