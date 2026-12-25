"""Verifier tests, G9-F11: formulation F-0.9 amendment 3, 7.0.17 items 5-7 (`ts_fit_by_year.csv`, health row `ts.fit_year`),
with 7.0.12 item 4, 7.1.6 and 7.1.8. Written from the spec only; the fix was not read.

Toy: `cases/T8f` under `my.ts = shared` (the 2026 peak moves off the shared forced block: "shared misses the moved peak").
Closed form for 2026: model peak = s_2026 x 100 MW, actual 150 MW, so |peak_err| / 0.03 is far above 1 and above every other
judged statistic; 2025 is reproduced exactly.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

import test_g8_5_per_year_perpetuity as g85
from test_g8_3_foresight import MODES, Run as ChainRun, stage as chain_stage

FILE, ROW = "ts_fit_by_year", "ts.fit_year"
COLS = ["year", "series", "metric", "value"]
MODEL_PEAK_2026 = 100.0 * g85.S_2026
PEAK_ERR_2026 = (MODEL_PEAK_2026 - 150.0) / 150.0


def _table(series_by_year):
    def edit(cd: Path, cfg: dict) -> None:
        g85.set_table(cd, cfg, "load_hourly_by_year", g85.hourly_table(series_by_year), gz=True)
    return edit


def _run(tmp: Path, **kw) -> g85.Run:
    switches = {"my.ts": "shared", **kw.pop("switches", {})}
    return g85.Run(g85.stage("T8f", tmp, switches=switches, **kw), tmp / "out")


def _health(r) -> pd.DataFrame:
    return pd.read_csv(r.out / "health.csv")


def _row(r) -> pd.Series:
    h = _health(r)
    hit = h[h.check_id == ROW]
    assert len(hit) == 1, f"exactly one {ROW} row, got {len(hit)}"
    return hit.iloc[0]


def _judged(r) -> dict:
    """{(year, series, statistic): |statistic| / limit} of 7.0.17 item 6, from the run's own output files."""
    fit, rescale = r.csv(FILE), r.csv("ts_rescale")
    out = {}
    for row in fit.dropna(subset=["value"]).itertuples():
        limit = None
        if row.series == "system_net_load" and row.metric in ("dc_w1_rel", "peak_err"):
            limit = 0.03
        elif row.metric == "energy_err_pre":
            limit = 0.05
        elif row.metric == "corr_max_abs":
            limit = 0.10
        if limit:
            out[(row.year, row.series, row.metric)] = abs(row.value) / limit
    for row in rescale.itertuples():
        out[(row.year, row.series, "s-1")] = abs(row.s_q - 1) / 0.05
    return out


@pytest.fixture(scope="module")
def moved(tmp_path_factory):
    return _run(tmp_path_factory.mktemp("f11_moved"))


@pytest.fixture(scope="module")
def same(tmp_path_factory):
    return _run(tmp_path_factory.mktemp("f11_same"), edit=_table({y: g85.year_series(2025) for y in g85.YEARS}))


def test_file_has_every_series_and_metric_of_both_years(moved):
    assert moved.has(FILE)
    t, base = moved.csv(FILE), moved.csv("ts_fit")
    assert list(t.columns) == COLS
    assert sorted(t.year.unique()) == g85.YEARS
    want = sorted(zip(base.series, base.metric))
    for y in g85.YEARS:
        g = t[t.year == y]
        assert sorted(zip(g.series, g.metric)) == want, y


def test_values_of_both_years_match_closed_forms(moved):
    t = moved.csv(FILE).set_index(["year", "series", "metric"]).value
    assert t[(2026, "system_net_load", "peak_err")] == pytest.approx(PEAK_ERR_2026, rel=1e-9)
    actual = 100.0 * 8784 + 50.0 * 12
    assert t[(2026, "system_net_load", "energy_err_pre")] == pytest.approx((100.0 * 8784 - actual) / actual, rel=1e-9)
    assert t[(2025, "system_net_load", "peak_err")] == pytest.approx(0.0, abs=1e-12)
    assert t[(2025, "system_net_load", "energy_err_pre")] == pytest.approx(0.0, abs=1e-12)
    base = moved.csv("ts_fit").set_index(["series", "metric"]).value
    for key, v in base.items():                                    # 2025 source data is load.csv: the case-level report
        assert t[(2025, *key)] == pytest.approx(v, abs=1e-12, nan_ok=True), key


def test_health_row_warns_and_names_the_worst_year(moved):
    row = _row(moved)
    assert row.family == "ts" and row.tolerance == 1 and row.status == "warn"
    assert row.value > 1
    assert row.value == pytest.approx(abs(PEAK_ERR_2026) / 0.03, rel=1e-9)
    judged = _judged(moved)
    assert row.value == pytest.approx(max(judged.values()), rel=1e-9)
    assert max(judged, key=judged.get) == (2026, "system_net_load", "peak_err")
    for text in ("2026", "system_net_load", "peak_err", "0.03"):
        assert text in str(row.detail), (text, row.detail)
    assert moved.failing() == []


def test_case_level_fit_report_is_unchanged(moved, same):
    assert "year" not in moved.csv("ts_fit").columns
    h = _health(moved)
    assert (h.check_id == "ts.fit").sum() == 1
    assert h[h.check_id == "ts.fit"].status.iloc[0] == "pass", "ts.fit judges load.csv only: it does not see 2026"
    assert (moved.out / "ts_fit.csv").read_bytes() == (same.out / "ts_fit.csv").read_bytes()


def test_identical_years_pass(same):
    assert same.has(FILE)
    t = same.csv(FILE)
    a, b = (t[t.year == y].drop(columns="year").reset_index(drop=True) for y in g85.YEARS)
    pd.testing.assert_frame_equal(a, b)
    row = _row(same)
    assert row.status == "pass" and row.value <= 1
    assert row.value == pytest.approx(max(_judged(same).values()), abs=1e-12)


def test_a_very_bad_year_still_only_warns(tmp_path):
    worse = g85.year_series(2026)
    worse[g85.PEAK_BLOCK[2026] - 1, g85.PEAK_T.start - 1:g85.PEAK_T.stop - 1] = 5000.0
    r = _run(tmp_path, edit=_table({2025: g85.year_series(2025), 2026: worse}))
    row = _row(r)
    assert row.status == "warn" and row.value > 20
    assert r.failing() == []


def test_chain_writes_one_file_and_each_window_judges_its_years(tmp_path):
    cd = g85.stage("T8f", tmp_path, switches={"my.ts": "shared", "my.foresight": "myopic", "my.regret": "off"})
    r = ChainRun(cd, tmp_path / "out")
    t = r.csv(FILE)
    assert list(t.columns) == COLS and sorted(t.year.unique()) == g85.YEARS
    assert r.status(ROW, "windows/w01") == "pass" and r.status(ROW, "windows/w02") == "warn"
    assert r.status(ROW) == "warn"
    assert _row(r).value == pytest.approx(abs(PEAK_ERR_2026) / 0.03, rel=1e-9), "top level = the worst window"


def _no_table(cd: Path, cfg: dict) -> None:
    g85.set_table(cd, cfg, "load_hourly_by_year", None)
    g85.set_table(cd, cfg, "load_by_year", pd.DataFrame(
        [dict(zone="A", year=y, load_factor=1.0, **g85._prov_row()) for y in g85.YEARS]))


@pytest.mark.parametrize("variant", ["per_year", "no_table", "full_blocks"])
def test_no_file_and_no_row_outside_shared_clustered_with_the_table(tmp_path, variant):
    kw = {"per_year": dict(switches={"my.ts": "per_year"}),
          "no_table": dict(edit=_no_table),
          "full_blocks": dict(switches={"ts.mode": "full_blocks"}, drop=("ts.n_periods", "ts.shoulder.k"))}[variant]
    r = _run(tmp_path, **kw)
    assert list(r.out.rglob(f"{FILE}.csv")) == []
    assert ROW not in set(_health(r).check_id)
