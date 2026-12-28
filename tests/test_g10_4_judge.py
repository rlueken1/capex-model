"""G10-4: tests of the Gate 10 judge (scripts/g10/judge.py), from docs/gates/gate-10.md sections 2 and 3.

Hand examples and synthetic frames only: no actual price, no network, no builder file.
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("g10_judge", ROOT / "scripts/g10/judge.py")
Q = sys.modules["g10_judge"] = importlib.util.module_from_spec(_s)
_s.loader.exec_module(Q)
J, G = Q.J, Q.G
DEFL = 0.97503
NINE_H = 24 * (31 + 28 + 31 + 30 + 31 + 30 + 31 + 30 + 31)


def verdict(rows):
    return Q.verdict(rows)


def periods(starts, weights=None):
    return pd.DataFrame({"period_id": [f"p{i}" for i in range(len(starts))], "source_start_date": starts, "weight_blocks": weights or [1.0] * len(starts)})


# ---- tolerance rule and row comparison
def test_tolerance_is_a_tenth_of_a_percent_or_one_hundredth():
    for x, ref, ok in ((100.1, 100.0, True), (100.11, 100.0, False), (0.01, 0.0, True), (0.0101, 0.0, False),
                       (-50.05, -50.0, True), (-50.06, -50.0, False), (np.nan, 1.0, False), (1.0, np.nan, False), (np.nan, np.nan, True)):
        assert Q.close(x, ref) is ok, (x, ref)


BASE = {("M6.2", "coal", "annual"): 5.0, ("M1.1", "all", "annual"): 0.2, ("M1.1.model", "onpeak", "2023-01"): 40.0}


def test_link_limit_zero_with_the_same_rows_passes():
    assert verdict(Q.compare(dict(BASE), BASE, "Z")) == "PASS"


def test_mutant_one_generation_row_of_the_zero_link_run_moves():
    out = Q.compare(BASE | {("M6.2", "coal", "annual"): 5.14}, BASE, "Z")
    assert verdict(out) == "FAIL" and out[1].value == 1 and "M6.2/coal" in out[1].note


def test_mutant_a_row_is_missing():
    assert verdict(Q.compare({k: v for k, v in BASE.items() if k[0] != "M1.1"}, BASE, "Z")) == "FAIL"


def test_nothing_to_compare_is_not_a_pass():
    assert verdict(Q.compare({}, {}, "Z")) == "FAIL"


def test_values_reads_zone_dom_only_and_refuses_duplicates():
    r = pd.DataFrame({"location": ["dom", "pjm_rest"], "metric_id": "M1.1", "block": "all", "period": "annual", "value": [1.0, 2.0]})
    assert Q.values(r) == {("M1.1", "all", "annual"): 1.0}
    with pytest.raises(AssertionError):
        Q.values(r.assign(location="dom"))


# ---- nine-month capacity factors
def run_folder(tmp_path, starts, weights, dispatch, pool=None):
    """`dispatch` = {resource: MW per period}; 72 hours a block."""
    p = periods(starts, weights)
    p.to_csv(tmp_path / "periods.csv", index=False)
    pd.DataFrame([(r, f"p{i}", t, g) for r, gs in dispatch.items() for i, g in enumerate(gs) for t in range(1, 73)],
                 columns=["resource", "period", "t", "g_mw"]).to_csv(tmp_path / "dispatch.csv", index=False)
    if pool:
        pd.DataFrame(pool, columns=["pool_id", "resource_id", "share"]).to_csv(tmp_path / "pool_members.csv", index=False)
    return tmp_path


def test_hours_go_to_the_month_of_their_own_date(tmp_path):
    e = Q.monthly_energy(run_folder(tmp_path, ["2023-01-31", "2023-06-29"], None, {"u": [10.0, 20.0]}))
    assert e.loc["u"].to_dict() == {1: 240.0, 2: 480.0, 6: 960.0, 7: 480.0, 12: 0.0}


def test_pools_split_by_share(tmp_path):
    e = Q.monthly_energy(run_folder(tmp_path, ["2023-01-01"], None, {"pool": [10.0], "own": [1.0]}, [("pool", "a", 0.25), ("pool", "b", 0.75)]))
    assert e[1].to_dict() == pytest.approx({"a": 180.0, "b": 540.0, "own": 72.0})


@pytest.mark.parametrize("start, by_month", [("2023-12-24", {12: 1200.0}), ("2023-08-01", {8: 720.0, 12: 480.0})])
def test_last_two_december_days_come_from_the_block_that_carries_them(tmp_path, start, by_month):
    e = Q.monthly_energy(run_folder(tmp_path, [start], [5 / 3], {"u": [10.0]}))
    assert e.loc["u"].to_dict() == pytest.approx(by_month)


def test_potential_counts_the_nine_months_in_service():
    for start, end, h in ((None, None, NINE_H), ("2023-06-01", None, 24 * (30 + 31 + 30 + 31)), (None, "2023-02-15", 24 * 59),
                          ("2023-07-01", "2023-09-30", 0), ("2010-05", "2031-01", NINE_H)):
        assert Q.service_hours(start, end) == h, (start, end)


CLS = {"gas_cc": ("combined_cycle", "gas", "NG", "CT"), "gas_ct_steam": ("ct_gas", "gas", "NG", "GT"), "coal": ("coal", "coal", "BIT", "ST"),
       "nuclear": ("nuclear", "nuclear", "NUC", "ST"), "hydro": ("hydro", None, "WAT", "HY"), "wind": ("wind", None, "WND", "WT"), "solar": ("solar", None, "SUN", "PV")}


def fleet():
    """One 100 MW plant per class; the model runs at 60 %, the plants ran at 40 % in the counted months and at 100 % in July-September."""
    res = pd.DataFrame([dict(resource_id=c, type="TH" if f else "VRE", tech=t, fuel=f, k0_mw=100.0, x_eia_plant_id=i, x_in_service=None, x_retired=None)
                        for i, (c, (t, f, _, _)) in enumerate(CLS.items(), 1)])
    page1 = pd.DataFrame([{"Plant Id": i, "Reported Fuel Type Code": code, "Reported Prime Mover": pm} for i, (_, _, code, pm) in enumerate(CLS.values(), 1)])
    days = {m: pd.Period(f"2023-{m:02d}").days_in_month for m in range(1, 13)}
    for m, d in days.items():
        page1[f"Netgen {G.MONTHS[m - 1]}"] = 100 * 24 * d * (0.4 if m in Q.COUNTED else 1.0)
    page1["Net Generation (Megawatthours)"] = page1[[f"Netgen {m}" for m in G.MONTHS]].sum(axis=1)
    energy = pd.DataFrame({m: 100 * 24 * d * (0.6 if m in Q.COUNTED else 0.0) for m, d in days.items()}, index=res.resource_id)
    return res, page1, energy


def test_nine_month_capacity_factors_by_hand():
    res, page1, energy = fleet()
    cf = Q.capacity_factors(res, energy, page1, set(range(1, 8)), [])
    assert list(cf.index) == list(J.CLASSES)
    assert np.allclose(cf.model, 0.6) and np.allclose(cf.actual, 0.4) and np.allclose(cf.error, 20.0)
    assert Q.mean_abs(cf.error) == pytest.approx(20.0)


def test_twelve_months_give_the_gate_14_rows():
    res, page1, energy = fleet()
    page1.loc[len(page1)] = page1.loc[0].replace({"CT": "PS"})             # pumped storage is left out by both
    cf = Q.capacity_factors(res, energy, page1, set(range(1, 8)), [], months=range(1, 13))
    rows, _ = J.generation_rows(res, energy.sum(axis=1), page1, set(range(1, 8)), 1.0)
    assert all(cf.error[c] == pytest.approx(rows["M6.2", c, "annual"][0]) for c in J.CLASSES)


def test_solar_plant_left_out_leaves_both_sides_and_other_plants_do_not_count():
    res, page1, energy = fleet()
    res = pd.concat([res, res[res.tech == "solar"].assign(resource_id="s2", x_eia_plant_id=99)])
    page1 = pd.concat([page1, page1.iloc[:1].assign(**{"Plant Id": 500})])
    cf = Q.capacity_factors(res, energy, page1, set(range(1, 8)) | {99}, [99])
    assert np.allclose(cf.error, 20.0)


def test_mean_abs_of_seven_classes_uses_absolute_values_and_misses_none():
    e = pd.Series([7.0, -7.0, 14.0, 0.0, 0.0, 0.0, -7.0], index=J.CLASSES)
    assert Q.mean_abs(e) == pytest.approx(5.0)
    assert np.isnan(Q.mean_abs(e.drop("coal")))


# ---- C10-3 bars, C10-4 guard
def errors(cc, rest):
    return pd.Series([cc] + [rest] * 6, index=J.CLASSES)


def test_half_of_the_island_error_and_a_lower_mean():
    """Island: 28 and six times 3, sum 46."""
    for cc, rest, ok in ((14.0, 2.0, True), (-14.0, 2.0, True), (14.01, 2.0, False), (-14.01, 2.0, False), (10.0, 5.9, True), (10.0, 6.1, False), (0.0, 7.7, False)):
        assert (verdict(Q.who_runs(errors(28.0, 3.0), errors(cc, rest), "R")) == "PASS") is ok, (cc, rest)


def test_equal_mean_or_missing_class_fails():
    i = errors(28.0, 3.0)
    assert verdict(Q.who_runs(i, errors(14.0, 3.0 + 14.0 / 6), "R")) == "FAIL"
    assert verdict(Q.who_runs(i, errors(1.0, 1.0).drop("wind"), "R")) == "FAIL"


def test_one_gas_level_failing_fails_the_criterion_but_a_reported_run_does_not():
    i, good, bad = errors(28.0, 3.0), errors(5.0, 2.0), errors(20.0, 2.0)
    assert verdict(Q.who_runs(i, good, "R") + Q.who_runs(i, bad, "V")) == "FAIL"
    assert verdict(Q.who_runs(i, good, "R") + Q.who_runs(i, good, "V") + Q.who_runs(i, bad, "F/2", judged=False)) == "PASS"


def test_guard_is_the_hub_predictor_plus_half_a_dollar():
    for m, ok in ((8.0, True), (8.5, True), (8.51, False), (np.nan, False)):
        assert (Q.guard_row(m, 8.0, "R").status == "PASS") is ok, m


# ---- boundary price, fill rule, flows, provenance
def synthetic_hub(drop=()):
    d = pd.date_range("2023-01-01", "2023-12-31")
    h = pd.DataFrame({"date": np.repeat(d, 24), "he": np.tile(np.arange(1, 25), 365)})
    h["lmp"] = h.date.dt.month * 100.0 + h.he + 50.0 * (h.date.dt.dayofweek >= 5)
    return h[~h.date.isin(pd.to_datetime(list(drop)))].reset_index(drop=True)


def test_fill_rule_same_month_same_class_else_july_and_september():
    f = Q.fill_hub(synthetic_hub(["2023-12-01", *pd.date_range("2023-08-01", "2023-08-31").astype(str)])).set_index(["date", "he"])
    at = lambda day, he: f.price[pd.Timestamp(day), he]
    assert f.filled.sum() == 32 * 24 and len(f) == 8760
    assert at("2023-12-01", 5) == pytest.approx(1205.0)                    # a Friday: December weekdays
    assert at("2023-08-01", 5) == pytest.approx((705 + 905) / 2)
    assert at("2023-08-05", 5) == pytest.approx((755 + 955) / 2)           # a Saturday
    pooled = Q.fill_hub(synthetic_hub(pd.date_range("2023-08-01", "2023-08-31").astype(str)), pooled=True).set_index(["date", "he"]).price
    assert pooled[pd.Timestamp("2023-08-05"), 5] == pytest.approx((10 * 755 + 9 * 955) / 19)


def boundary_run(tmp_path, change=lambda z: z):
    """Three days with a negative hub price; the price of pjm_rest follows the rule unless `change`d."""
    h = synthetic_hub()
    h = h[h.date < "2023-01-04"].reset_index(drop=True)
    h.loc[4, "lmp"] = -20.0
    periods(["2023-01-01"]).to_csv(tmp_path / "periods.csv", index=False)
    z = pd.DataFrame({"zone": "pjm_rest", "period": "p0", "t": range(1, 73), "lmp_usd_mwh": h.lmp.clip(lower=0) / DEFL})
    change(z)
    pd.concat([z.assign(zone="dom", lmp_usd_mwh=1.0), z]).to_csv(tmp_path / "zone_hourly.csv", index=False)
    return tmp_path, h


def test_boundary_price_is_the_hub_price_floored_at_zero_and_deflated(tmp_path):
    gap, n, lost = Q.rest_price(*boundary_run(tmp_path), DEFL)
    assert gap < 1e-9 and (n, lost) == (72, 0)


@pytest.mark.parametrize("mutant", ["nominal", "negative kept", "hour shift"])
def test_mutant_boundary_prices_are_found(tmp_path, mutant):
    def change(z):
        if mutant == "nominal":
            z["lmp_usd_mwh"] *= DEFL
        elif mutant == "negative kept":
            z.loc[4, "lmp_usd_mwh"] = -20.0 / DEFL
        else:
            z["lmp_usd_mwh"] = np.roll(z.lmp_usd_mwh, 1)
    assert Q.rest_price(*boundary_run(tmp_path, change), DEFL)[0] > Q.PRICE_TOL


def test_link_flow_within_the_limit_in_every_hour():
    for flow, limit, ok in (([5164.001, -5164.001], 5164.0, True), ([0.0, -5164.002], 5164.0, False), ([0.002, 0.0], 0.0, False),
                            ([0.0], 0.0, False), ([np.nan, 0.0], 1.0, False)):
        assert (Q.flow_row(pd.Series(flow), limit, 2, "B").status == "PASS") is ok, flow


def test_blank_provenance_cells_are_counted():
    t = pd.DataFrame([dict.fromkeys(G.P5, "x")] * 2)
    assert Q.blanks(t) == 0
    t.loc[0, "basis"], t.loc[1, "confidence"] = " ", np.nan
    assert Q.blanks(t) == 2 and Q.blanks(t.drop(columns="method")) == 4 and Q.blanks(t[:0]) > 0


def test_source_diff_empty_changed_or_missing(tmp_path):
    f = tmp_path / "d.txt"
    assert Q.src_row(f).status == "FAIL"
    f.write_text("\n")
    assert Q.src_row(f).status == "PASS"
    f.write_text(" src/capex/x.py | 2 +-\n 1 file changed\n")
    assert Q.src_row(f).status == "FAIL"


# ---- gas level and health
def gas_case(tmp_path, level=3.2616, basis="b", hourly=1.0):
    d = pd.DataFrame({"fuel_hub": "dom_gas", "date": pd.date_range("2023-01-01", periods=365), "price_usd_mmbtu": level})
    d.to_csv(tmp_path / "fuel_prices_daily.csv", index=False)
    periods(["2023-01-01"]).to_csv(tmp_path / "periods.csv", index=False)
    pd.DataFrame({"fuel_hub": "dom_gas", "period_id": "p0", "t": range(1, 73), "price_usd_mmbtu": level * hourly}).to_csv(tmp_path / "fuel_prices.csv", index=False)
    pd.DataFrame([dict.fromkeys(G.P5, "x") | {"fuel_hub": "dom_gas", "basis": basis}]).to_csv(tmp_path / "fuel_prices_meta.csv", index=False)
    return tmp_path


@pytest.mark.parametrize("change, ok", [({}, True), ({"level": 3.2616 * 1.0049}, True), ({"level": 3.2616 * 0.9949}, False),
                                        ({"basis": ""}, False), ({"hourly": 1.17}, False)])
def test_gas_v_mean_provenance_and_hourly_table(tmp_path, change, ok):
    assert (verdict(Q.gas_rows(gas_case(tmp_path, **change))) == "PASS") is ok


@pytest.mark.parametrize("cls, status, case, ok", [("GEN", "pass", "c", True), ("UNEXPLAINED", "pass", "c", False), ("GEN", "warn", "c", False), ("GEN", "pass", "d", False)])
def test_health_needs_every_check_unexplained_zero_and_the_right_case(tmp_path, cls, status, case, ok):
    pd.DataFrame({"check_id": ["balance", "price_setter.unexplained"], "status": [status, "pass"], "value": [0, int(cls == "UNEXPLAINED")]}).to_csv(tmp_path / "health.csv", index=False)
    (tmp_path / "run.json").write_text(json.dumps({"health": "pass", "case_id": case}))
    pd.DataFrame({"primary_class": [cls], "all_classes": [cls]}).to_csv(tmp_path / "price_setter.csv", index=False)
    (tmp_path / "health_report.md").write_text("Overall: **pass**\n")
    bad, n = Q.health(tmp_path, "c")
    assert (not bad and n == 0) is ok
