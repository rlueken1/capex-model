"""G7-1 (verifier): presolve-on solver default, boolean on/off options, rejected option values.

Written from docs/formulation.md section 4 ("Price-setter algorithm" first paragraph, "Solver options (F-0.6 ...)"),
docs/gates/gate-7.md row D7-1 and DECISIONS 101(6), 102(2), 103. Only public names of capex.solver are used.
"""
from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

from capex.errors import DataError
from capex.run import output_tables, run_case
from capex.solver import DEFAULT_HIGHS_OPTIONS, HighsSolver, SolverError

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "cases"
TOYS = ["T1", "T2a", "T2b", "T2c", "T3a", "T3b", "T4"]


def _stage(case: str, dst: Path, options_yaml: str | None = None) -> Path:
    """Copy cases/<case> (same case_id) and write `solver.options` as literal YAML text, e.g. "{presolve: off}"."""
    d = dst / case
    shutil.copytree(CASES / case, d)
    cfg = yaml.safe_load((d / "case.yaml").read_text())
    for spec in cfg["tables"].values():
        spec["file"] = str((CASES / case / spec["file"]).resolve())
    cfg.pop("solver", None)
    text = yaml.safe_dump(cfg, sort_keys=False) + "solver:\n  name: highs\n"
    if options_yaml is not None:
        text += f"  options: {options_yaml}\n"
    (d / "case.yaml").write_text(text)
    return d


def _run(case: str, dst: Path, options_yaml: str | None = None):
    sv, health, _ = run_case(_stage(case, dst, options_yaml), dst / "out")
    return sv, health, output_tables(sv, health)


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """runs(case, options_yaml) -> (Solved, HealthReport, tables), cached per module."""
    cache: dict = {}

    def get(case, options_yaml=None):
        key = (case, options_yaml)
        if key not in cache:
            cache[key] = _run(case, tmp_path_factory.mktemp("g71"), options_yaml)
        return cache[key]
    return get


def _peaker(tables):
    return tables["capacity"].set_index("resource_id").loc["peaker"]


def test_default_options():
    d = DEFAULT_HIGHS_OPTIONS
    assert (d["solver"], d["simplex_strategy"], d["presolve"], d["run_crossover"], d["parallel"], d["threads"]) == \
           ("simplex", 1, "on", "on", "off", 1)
    assert HighsSolver().options == d


@pytest.mark.parametrize("case", TOYS)
def test_presolve_on_and_off_agree(runs, case):
    sv_on, h_on, t_on = runs(case)
    sv_off, h_off, t_off = runs(case, '{presolve: "off"}')
    assert sv_on.z_total == pytest.approx(sv_off.z_total, rel=1e-9, abs=1e-6)
    st = lambda h: dict(zip(h.checks["check_id"], h.checks["status"]))
    assert st(h_on) == st(h_off)
    assert "fail" not in st(h_on).values() and h_on.status != "fail"
    un = lambda t: int((t["price_setter"]["primary_class"] == "UNEXPLAINED").sum())
    assert un(t_off) == 0 and un(t_on) == 0


@pytest.mark.parametrize("case", ["T5b_screen", "T5b_arb", "T5b_vres", "T5b_2zone"])
def test_default_health_on_storage_and_network_toys(runs, case):
    """The T5b_vres tests that judge one vertex pin presolve off, so the default is checked here."""
    sv_on, h_on, t_on = runs(case)
    sv_off, _, _ = runs(case, '{presolve: "off"}')
    assert sv_on.z_total == pytest.approx(sv_off.z_total, rel=1e-9, abs=1e-6)
    assert not h_on.checks.loc[h_on.checks["status"] == "fail", "check_id"].tolist()
    assert (t_on["price_setter"]["primary_class"] != "UNEXPLAINED").all()


def test_t3a_off_gives_known_reduced_cost(runs):
    _, _, t = runs("T3a", '{presolve: "off"}')
    assert _peaker(t)["new_mw"] == pytest.approx(0.0, abs=1e-6)
    assert _peaker(t)["x_reduced_cost_usd_mw_yr"] == pytest.approx(40_500.0, rel=1e-6)


def test_t3a_default_peaker_unbuilt_rent_le_cost(runs):
    sv_on, h, t = runs("T3a")
    sv_off, _, _ = runs("T3a", '{presolve: "off"}')
    p = _peaker(t)
    assert p["new_mw"] == pytest.approx(0.0, abs=1e-6)
    assert p["x_reduced_cost_usd_mw_yr"] >= -1e-6
    # independent rent <= cost: weighted margin of 1 MW of peaker (mc 100, cfix 150,000) at the reported prices
    zh = t["zone_hourly"]
    rent = float((zh["weight_hours"] * (zh["lmp_usd_mwh"] - 100.0).clip(lower=0.0)).sum())
    assert rent <= 150_000.0 * (1 + 1e-6)
    assert sv_on.z_total == pytest.approx(sv_off.z_total, rel=1e-9)


@pytest.mark.parametrize("unquoted", ["off", "false", "no"])
def test_yaml_boolean_presolve_off_is_honoured(runs, unquoted):
    text = "{presolve: %s}" % unquoted
    assert yaml.safe_load(text)["presolve"] is False
    _, _, t_bool = runs("T3a", text)
    _, _, t_str = runs("T3a", '{presolve: "off"}')
    _, _, t_on = runs("T3a")
    assert _peaker(t_bool)["x_reduced_cost_usd_mw_yr"] == pytest.approx(40_500.0, rel=1e-6)
    for name in ("capacity", "dispatch", "zone_hourly", "price_setter"):
        pd.testing.assert_frame_equal(t_bool[name], t_str[name])
    assert abs(_peaker(t_bool)["x_reduced_cost_usd_mw_yr"] - _peaker(t_on)["x_reduced_cost_usd_mw_yr"]) > 1.0


def test_yaml_boolean_true_is_on(runs):
    _, _, t_bool = runs("T3a", "{presolve: on, run_crossover: on, parallel: off}")
    _, _, t_on = runs("T3a")
    for name in ("capacity", "dispatch", "zone_hourly"):
        pd.testing.assert_frame_equal(t_bool[name], t_on[name])


@pytest.mark.parametrize("key", ["presolve", "run_crossover", "parallel"])
@pytest.mark.parametrize("value,expected", [(False, "off"), (True, "on")])
def test_boolean_options_mapped(key, value, expected):
    assert HighsSolver({key: value}).options[key] == expected


@pytest.mark.parametrize("options", ['{presolve: "maybe"}', '{run_crossover: "maybe"}', '{parallel: "maybe"}',
                                     '{solver: "nosuchsolver"}', "{simplex_strategy: 99}", "{threads: -1}"])
def test_rejected_option_value_raises(tmp_path, options):
    """The spec does not name the error class for a bad value; either the adapter's SolverError or a loader DataError."""
    with pytest.raises((SolverError, DataError)):
        _run("T3a", tmp_path, options)


@pytest.mark.parametrize("golden", ["gate2", "gate3/pjm5bus"])
def test_golden_source_records_refresh(golden):
    text = (REPO / "tests" / "golden" / golden / "SOURCE.txt").read_text()
    for needle in ("G7-1", "presolve", "g7-1-presolve-rerun"):
        assert needle in text, needle
