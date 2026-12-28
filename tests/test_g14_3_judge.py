"""G14-3: tests of the Gate 14 judge (scripts/g14/judge.py), from docs/gates/gate-14.md C14-1..C14-3 and docs/benchmarks.md 8.1.

Hand examples and synthetic frames only: no actual price, no network, no builder file.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("g14_judge", ROOT / "scripts/g14/judge.py")
J = sys.modules["g14_judge"] = importlib.util.module_from_spec(_s)
_s.loader.exec_module(J)
E, YEAR = J.ETA, "annual"


def status(rows, text):
    hit = [r for r in rows if text in r.quantity]
    assert len(hit) == 1, [r.quantity for r in rows]
    return hit[0].status


def hours(start, days):
    d = pd.date_range(start, periods=days)
    return pd.DataFrame({"date": np.repeat(d, 24), "he": np.tile(np.arange(1, 25), days)})


def model_actual(start, days, m=None, a=None):
    """Model frame and actual files; m, a are numbers or arrays over the hours (default: a price that rises over the day)."""
    h = hours(start, days)
    m = 30.0 + h.he + h.date.dt.month if m is None else m
    a = 40.0 + 2 * h.he + 3 * h.date.dt.month if a is None else a
    model = h.assign(price=m, demand_mw=100.0, unserved_mw=0.0, weight=1.0)
    x = h.assign(lmp=a, energy=np.asarray(a) - 3.0, congestion=2.0, loss=1.0)
    return model, {"dom": x, "hub": x.copy(), "load": h.assign(mw=100.0)}


@pytest.fixture(scope="module")
def scored():
    """January (744 h), February (672 h) and 1-10 March (240 h, below 600), prices that vary by hour and day."""
    h = hours("2023-01-01", 69)
    rng = np.random.default_rng(1)
    model, act = model_actual("2023-01-01", 69, 30 + h.he % 7 + rng.normal(0, 2, len(h)), 40 + 2.0 * (h.he % 9) + rng.normal(0, 5, len(h)))
    return J.scored_hours(model, act, 0.97503)


@pytest.fixture(scope="module")
def mine(scored):
    return J.price_rows(scored)


def as_rows(mine, **over):
    r = pd.DataFrame([(*k, v, 1.0 if n is None else n, u) for k, (v, n, u) in mine.items()], columns=[*J.KEY, "value", "n_obs", "unit"])
    return r.assign(status="baseline", notes="route B; x", fingerprint="f", run_id="r", **over)


# ---- hours and mask
def test_scored_hours_leave_out_clock_days_filled_hour_and_last_two_days():
    d = J.scored_hours(*model_actual("2023-01-01", 365), 1.0)
    assert len(d) == 8760 - 24 - 24 - 1 - 48
    assert not d.date.isin(pd.to_datetime(["2023-03-12", "2023-11-05", "2023-12-30", "2023-12-31"])).any()
    assert list(d[d.date == "2023-11-04"].he) == list(range(2, 25))


def test_hour_without_actual_price_is_not_scored():
    model, act = model_actual("2023-01-01", 2)
    act["dom"].loc[5, "lmp"] = np.nan
    assert len(J.scored_hours(model, act, 1.0)) == 47


def test_actuals_are_divided_by_the_deflator():
    d = J.scored_hours(*model_actual("2023-01-01", 1, 30.0, 40.0), 0.8)
    assert d.a.iloc[0] == pytest.approx(50.0) and d.loss.iloc[0] == pytest.approx(1.25) and d.m.iloc[0] == 30.0


@pytest.mark.parametrize("day, he, want", [("2023-01-02", 7, False), ("2023-01-02", 8, True), ("2023-01-02", 23, True),
                                           ("2023-01-02", 24, False), ("2023-01-07", 12, False), ("2023-07-04", 12, True)])
def test_on_peak_is_weekday_he8_to_he23_without_holidays(day, he, want):
    assert J.on_peak(pd.Series([pd.Timestamp(day)]), pd.Series([he])).iloc[0] == want


def test_model_hours_join_and_midpoint(tmp_path):
    pd.DataFrame({"zone": "dom", "period": "p1", "t": [1, 24, 25, 72], "demand_mw": 1.0, "unserved_mw": 0.0,
                  "lmp_usd_mwh": [10.0, 20.0, 30.0, 40.0]}).to_csv(tmp_path / "zone_hourly.csv")
    pd.DataFrame({"period_id": ["p1"], "source_start_date": ["2023-12-24"], "weight_blocks": [5 / 3]}).to_csv(tmp_path / "periods.csv")
    pd.DataFrame({"zone": "dom", "period_id": "p1", "t": [1, 24, 25, 72], "flags": [None, "DEGENERATE", None, "DEGENERATE"],
                  "price_lo": [0, 10, 0, np.nan], "price_hi": [99, 50, 99, np.nan]}).to_csv(tmp_path / "price_setter.csv")
    m = J.model_hours(tmp_path)
    assert list(m.date.dt.day) == [24, 24, 25, 26] and list(m.he) == [1, 24, 1, 24]
    assert list(m.price) == [10.0, 30.0, 30.0, 40.0]


# ---- price metrics by hand
def test_m11_m12_by_hand():
    """Two-hour days repeated over January: Monday-Friday on-peak error +10, off-peak error -5."""
    h = hours("2023-01-01", 31)
    on = J.on_peak(h.date, h.he).to_numpy()
    r = J.price_rows(J.scored_hours(*model_actual("2023-01-01", 31, np.where(on, 60.0, 15.0), np.where(on, 50.0, 20.0)), 1.0))
    n_on, n_off = 22 * 16, 744 - 22 * 16
    assert r["M1.1.usd_mwh", "all", YEAR][:2] == (pytest.approx(7.5), 2)
    assert r["M1.1", "all", YEAR][0] == pytest.approx(7.5 / 35)
    assert r["M1.2", "onpeak", YEAR][:2] == (pytest.approx(0.2), n_on)
    assert r["M1.2.usd_mwh", "offpeak", YEAR][:2] == (pytest.approx(-5.0), n_off)
    assert r["M1.2.usd_mwh", "all", YEAR][0] == pytest.approx((10 * n_on - 5 * n_off) / 744)
    assert r["M3.1.model", "all", "2023-01"][0] == pytest.approx(45) and r["M3.1", "all", YEAR][0] == pytest.approx(0.5)


def test_month_below_600_hours_is_reported_not_counted(mine):
    assert ("M1.1.model", "onpeak", "2023-03") in mine
    assert ("M1.5.model", "all", "2023-03") not in mine and ("M3.1.model", "all", "2023-03") not in mine
    assert mine["M1.1", "all", YEAR][1] == 4 and mine["M1.5", "all", YEAR][1] == 2


@pytest.mark.parametrize("gone, counted", [(144, True), (145, False)])
def test_counted_month_edge_is_600(gone, counted):
    model, act = model_actual("2023-01-01", 31 + 28)
    act["dom"].loc[:gone - 1, "lmp"] = np.nan
    assert (("M3.1.model", "all", "2023-01") in J.price_rows(J.scored_hours(model, act, 1.0))) is counted


def test_incomplete_day_is_left_out_of_spread_and_storage():
    model, act = model_actual("2023-01-01", 31)
    act["dom"].loc[3, "lmp"] = np.nan
    act["dom"].loc[4, "lmp"] = 9999.0
    r = J.price_rows(J.scored_hours(model, act, 1.0))
    assert r["M1.5.actual", "all", "2023-01"][:2] == (pytest.approx(46.0), 30) and r["M8.1.actual", "all", YEAR][1] == 30


def test_storage_counts_complete_days_of_uncounted_months(mine):
    assert mine["M8.1.model", "all", YEAR][1] == 69


def test_w1_and_trimmed_w1_by_hand():
    a = np.arange(1.0, 11.0)
    m = a.copy()
    m[-1] = 30.0                                                    # only the top step differs, by 20 over [0.9, 1]
    assert J.w1(m[::-1], a) == pytest.approx(2.0)
    assert J.w1(m, a, 0.95) == pytest.approx(1.0)                   # half of the top step is inside [0, 0.95]


@pytest.mark.parametrize("u, want", [(0.05, 1), (0.50, 10), (0.95, 19), (0.99, 20)])
def test_quantile_is_the_left_continuous_step(u, want):
    assert J.quantile(np.arange(20, 0, -1), u) == want


def test_arbitrage_by_hand():
    p = np.r_[np.full(8, 20.0), np.full(8, 30.0), np.full(8, 60.0)]
    want = 400 * E * 60 - 400 / E * 20
    assert J.arbitrage(p) == pytest.approx(want)
    assert J.arbitrage(np.vstack([p, np.full(24, 50.0), p])) == pytest.approx(2 * want)      # days alone; flat day earns 0


def test_arbitrage_power_limit_and_no_start_energy():
    p = np.full(24, 50.0)
    p[0], p[1], p[2] = 90.0, 10.0, 100.0                            # hour 1 cannot sell (empty); one hour of charge at 100 MW
    assert J.arbitrage(p) == pytest.approx(100 * 0.85 * 100 - 100 * 10)


# ---- comparison rules
@pytest.mark.parametrize("theirs, mine_, unit, want", [
    (1000.9, 1000.0, "usd_mwh", True), (1001.1, 1000.0, "usd_mwh", False), (0.109, 0.1, "usd_mwh", True), (0.111, 0.1, "usd_mwh", False),
    (0.109, 0.1, "rel", False), (0.10009, 0.1, "rel", True), (np.nan, 1.0, "rel", False)])
def test_tolerance_rule(theirs, mine_, unit, want):
    assert J.agrees(theirs, mine_, unit) is want


def test_c2_passes_on_its_own_rows_and_leaves_missing_runs_unjudged(mine):
    rows = as_rows(mine)
    self_rows = rows.copy()
    actual = {tuple(k): v for *k, v in rows[[*J.KEY, "value"]].to_numpy()}
    self_rows["value"] = [actual.get((m.replace("model", "actual"), b, p), v) if m.endswith(".model") else 0.0 if m in J.SELF_ZERO
                          else 1.0 if m == "M1.5.r" else v for m, b, p, v in rows[[*J.KEY, "value"]].to_numpy()]
    ok = J.judge_c2(rows, self_rows, mine, rows.copy(), {"fingerprint": "f"})
    assert J.verdict(ok) == "PASS", [r for r in ok if r.status != "PASS"]
    assert J.verdict(J.judge_c2(rows, self_rows, mine)) == "INCOMPLETE"
    bad = self_rows.copy()
    bad.loc[bad.metric_id == "M1.4", "value"] = 1e-6
    assert status(J.judge_c2(rows, bad, mine), "error rows not 0") == "FAIL"
    bad = self_rows.copy()
    bad.loc[bad.metric_id == "M1.1.model", "value"] += 1
    assert status(J.judge_c2(rows, bad, mine), "not the actual series") == "FAIL"
    twin = rows.copy()
    twin.loc[0, "value"] = np.nextafter(twin.loc[0, "value"], np.inf)
    assert status(J.judge_c2(rows, self_rows, mine, twin), "values that differ") == "FAIL"


def test_missing_and_double_rows_fail(mine):
    rows = as_rows(mine)
    assert status(J.compare(rows.iloc[1:], mine, "p"), "rows missing") == "FAIL"
    assert status(J.compare(pd.concat([rows, rows.iloc[:1]]), mine, "p"), "written twice") == "FAIL"


@pytest.mark.parametrize("metric", ["M1.1", "M1.1.model", "M1.4"])
def test_mutant_off_by_two_per_mille_fails(mine, metric):
    rows = as_rows(mine)
    assert status(J.compare(rows, mine, "p"), "disagree") == "PASS"
    rows.loc[rows.index[rows.metric_id == metric][0], "value"] *= 1.002
    assert status(J.compare(rows, mine, "p"), "disagree") == "FAIL"


def test_blank_n_obs_wrong_status_and_missing_route_fail(mine):
    rows = as_rows(mine)
    i = rows.index[rows.metric_id == "M3.1.model"][0]
    rows.loc[i, ["n_obs", "status", "notes"]] = [np.nan, "info", "x"]
    out = J.judge_c2(rows, None, mine)
    assert {status(out, t) for t in ("n_obs blank", "status is not", "start with the route")} == {"FAIL"}


# ---- C14-1
def test_c1_components_mean_and_mask():
    refs = pd.Series({"dom_da_lmp_load_weighted_jan_sep_2023": 40.0, "dom_da_lmp_simple_jan_sep_2023": 40.0})
    model, act = model_actual("2023-01-01", 363, 30.0, 40.0)
    s = J.scored_hours(model, act, 1.0)
    mask = pd.DataFrame({"day": s.date.dt.strftime("%Y-%m-%d"), "he": s.he, "scored": True})
    assert J.verdict(J.judge_c1(act, model, refs, mask)) == "PASS"
    mask.loc[7, "scored"] = False
    act["dom"].loc[9, "loss"] += 0.01
    act["load"]["mw"] = 97.9
    out = J.judge_c1(act, model, refs * 1.04, mask)
    for t in ("mask", "Dominion zone: hours where", "load-weighted mean", "load, energy"):
        assert status(out, t) == "FAIL", t
    assert status(out, "load, peak") == "PASS"


# ---- C14-3
def fleet_and_923():
    res = pd.DataFrame([("cc", "TH", "combined_cycle", "gas", 100, 1, None), ("ct", "TH", "ct_gas", "gas", 100, 1, "2023-05"),
                        ("oil", "TH", "combined_cycle", "distillate", 10, 1, None), ("s1", "VRE", "solar", None, 10, 2, None),
                        ("s2", "VRE", "solar", None, 10, 3, None), ("ps", "ST", "pumped_storage", None, 10, 4, None)],
                       columns=["resource_id", "type", "tech", "fuel", "k0_mw", "x_eia_plant_id", "x_retired"]).assign(x_in_service="2000-01")
    page = pd.DataFrame([(1, "NG", "CA", "1,000"), (1, "NG", "GT", "500"), (2, "SUN", "PV", "100"), (4, "WAT", "PS", "-50"),
                         (1, "DFO", "CT", "20"), (9, "NG", "CT", "7777")],
                        columns=["Plant Id", "Reported Fuel Type Code", "Reported Prime Mover", "Net Generation (Megawatthours)"])
    gen = pd.Series({"cc": 2000.0, "ct": 400.0, "oil": 40.0, "s1": 90.0, "s2": 70.0, "ps": 0.0})
    return res, gen, page


def test_m6_mapping_by_hand():
    r, out = J.generation_rows(*fleet_and_923(), {1, 2, 3, 4}, 5000.0)
    v = {k[:2]: x[0] for k, x in r.items()}
    assert out == [3] and len(r) == 50
    assert v["M6.1.model", "solar"] == pytest.approx(90e-6)                              # plant 3 out of the model side too
    assert v["M6.1.actual", "gas"] == pytest.approx(1500e-6) and v["M6.1.actual", "hydro"] == 0
    assert v["M6.1.model", "other"] == pytest.approx(40e-6) and v["M6.1.actual", "other"] == pytest.approx(20e-6)
    assert v["M6.1", "gas"] == pytest.approx(100 * (2400 / 2530 - 1500 / 1620))
    assert v["M6.2.model", "gas_cc"] == pytest.approx(2000 / 876000)
    assert v["M6.2.actual", "gas_ct_steam"] == pytest.approx(500 / (100 * 151 * 24))     # January to May
    assert v["M6.2.model", "solar"] == pytest.approx(90 / 87600)
    assert v["M6.3", "all"] == pytest.approx((1570 - 5000) / 1e6)


def test_pool_split_weights_and_energy_balance(tmp_path):
    pd.DataFrame({"period_id": ["p1", "p2"], "weight_blocks": [1.0, 2.0]}).to_csv(tmp_path / "periods.csv")
    pd.DataFrame({"resource": ["pool", "pool", "own", "st"], "period": ["p1", "p2", "p2", "p1"], "g_mw": [10.0, 20.0, 5.0, np.nan],
                  "charge_mw": [np.nan] * 3 + [4.0], "discharge_mw": [np.nan] * 3 + [3.0]}).to_csv(tmp_path / "dispatch.csv")
    pd.DataFrame({"pool_id": "pool", "resource_id": ["a", "b"], "share": [0.25, 0.75]}).to_csv(tmp_path / "pool_members.csv")
    e, split = J.model_energy(tmp_path)
    assert split.g_mw.to_dict() == pytest.approx({"a": 12.5, "b": 37.5, "own": 10.0, "st": 0.0})
    mine = {("M6.3", "all", YEAR): (0.0, None, "twh")}
    rows = as_rows(mine)
    bal = lambda load: status(J.judge_c3(rows, mine, [], e, pd.DataFrame({"demand_mw": [load], "unserved_mw": 0.0, "weight": 1.0})), "balance")
    assert bal(59.0) == "PASS" and bal(59.0 * 1.0002) == "FAIL"
