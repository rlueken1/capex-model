"""G13-6: tests of the Gate 13 judge (scripts/g13/judge.py), from docs/gates/gate-13.md C13-1 ... C13-4.

Synthetic fixtures at the edges of each pass/fail number; the committed case is used only for facts the criteria state.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "g13"))
import judge as J  # noqa: E402

CASE, RAW = ROOT / "cases/pjm_dom_2023", ROOT / "cases/raw/pjm_dom_2023"
P = {"source_id": "s", "vintage": "2023", "method": "observed", "basis": "b", "confidence": "high"}


def status(rows, text):
    hit = [r for r in rows if text in r.quantity]
    assert len(hit) == 1, [r.quantity for r in rows]
    return hit[0].status


# ---- verdict rule and bands
@pytest.mark.parametrize("states, want", [(["PASS", "PASS"], "PASS"), (["PASS", "NOT JUDGED"], "INCOMPLETE"),
                                          (["NOT JUDGED", "FAIL"], "FAIL"), ([], "INCOMPLETE")])
def test_verdict(states, want):
    rows = [J.Row("q", status=s) for s in states] + [J.Row("shown only", status="FAIL", judged=False)]
    assert J.verdict(rows) == want


TABLE = pd.DataFrame({"unit_type": ["Total", "Combined Cycle", "CT - Natural Gas", "Steam - Coal", "Nuclear", "Solar"],
                      "dom_mw": [1000.0, 200, 200, 200, 200, 100]})


def units(solar=100.0, other=100.0):
    return pd.DataFrame({"class": ["combined_cycle", "ct_gas", "coal", "nuclear", "solar", "ic"],
                         "mw": [200.0, 200, 200, 200, solar, other]})


@pytest.mark.parametrize("other, want", [(149.9, "PASS"), (150.1, "FAIL"), (50.1, "PASS"), (49.9, "FAIL")])
def test_c1_total_band_5pct(other, want):
    assert status(J.class_mw_rows(units(other=other), TABLE, "x", True), "zone total") == want


def test_c1_class_band_10pct():
    for solar, want in ((109.9, "PASS"), (110.1, "FAIL"), (90.1, "PASS"), (89.9, "FAIL")):
        assert status(J.class_mw_rows(units(solar=solar), TABLE, "x", True), "Solar") == want


def c1_fixture(grid=True):
    """8 plants; one 34.5 kV solar plant of 60 MW makes attempt 1 fail and attempt 2 pass; one retired coal unit."""
    pm = ["CT", "GT", "ST", "ST", "PV", "IC", "PV", "ST"]
    fuel = ["NG", "NG", "BIT", "NUC", "SUN", "DFO", "SUN", "BIT"]
    mw = [200.0, 200, 200, 200, 100, 100, 60, 500]
    fleet = pd.DataFrame({"plant_id": range(1, 9), "generator_id": "1", "prime_mover": pm, "energy_source_1": fuel})
    if grid:
        fleet["grid_voltage_kv"] = [230, 230, 500, 500, 69, 115, 34.5, 230]
    res = pd.DataFrame({"x_eia_plant_id": range(1, 9), "x_eia_gen_id": "1", "k0_mw": mw, "x_in_service": "2000-01",
                        "x_retired": [None] * 7 + ["2023-05"], "x_operable_2023_12_31": [1] * 7 + [0]})
    zone = pd.DataFrame({"plant_id": range(1, 9), "decision": "in", "reason": "why"})
    return res, fleet, zone


def test_c1_attempts_and_missing_voltage():
    rows = J.judge_c1(*c1_fixture(), TABLE)
    assert status(rows, "attempt 1 (all units): Solar") == "FAIL"
    assert status(rows, "attempt 2 (>= 69 kV): Solar") == "PASS"          # 69 kV itself is transmission; retired unit out
    assert status(rows, "attempt 2 (>= 69 kV): zone total") == "PASS"
    assert J.verdict(J.judge_c1(*c1_fixture(grid=False), TABLE)) == "INCOMPLETE"


def eia860(drop_from_case=False):
    op = pd.DataFrame({"Plant Code": [1, 2, 3], "Generator ID": [1, "GT1", "A"], "Prime Mover": ["CT", "GT", "PV"],
                       "Energy Source 1": ["NG", "NG", "SUN"], "Nameplate Capacity (MW)": [10.0, 20, 30],
                       "Summer Capacity (MW)": [9.0, 19, 25], "Operating Year": [2000, 2023, 2010],
                       "Operating Month": [1, 12, 6], "Status": "OP"})
    ret = pd.DataFrame({"Plant Code": [1, 1, 1], "Generator ID": ["R1", "R2", "R3"], "Prime Mover": "ST",
                        "Energy Source 1": "BIT", "Nameplate Capacity (MW)": 5.0, "Summer Capacity (MW)": 4.0,
                        "Operating Year": 1960, "Operating Month": 1, "Retirement Year": [2023, 2022, 2023],
                        "Retirement Month": 5, "Status": ["RE", "RE", "CN"]})
    plant = pd.DataFrame({"Plant Code": [1, 2, 3, 4], "State": ["VA", "NC", "WV", "PA"],
                          "Balancing Authority Code": "PJM", "Grid Voltage (kV)": [230, 115, 12.5, 230]})
    return {"operable": op, "retired": ret, "plant": plant}


def test_c1_completeness_from_eia860():
    u = J.eia860_units(eia860(), {1, 2, 3})
    assert sorted(u.key) == ["1/1", "1/R1", "2/GT1", "3/A"]               # retired 2022 and cancelled units are out
    assert dict(zip(u.key, u.mw)) == {"1/1": 9.0, "2/GT1": 19.0, "3/A": 30.0, "1/R1": 4.0}   # nameplate for solar
    fleet = pd.DataFrame({"plant_id": [1, 1, 2, 3], "generator_id": ["1", "R1", "GT1", "A"]})
    res = pd.DataFrame({"x_eia_plant_id": [1, 1, 2, 3], "x_eia_gen_id": ["1", "R1", "GT1", "A"], "k0_mw": [9.0, 4, 19, 30],
                        "x_in_service": ["2000-01", "1960-01", "2023-12", "2010-06"],
                        "x_retired": [None, "2023-05", None, None], "x_operable_2023_12_31": [1, 0, 1, 1]})
    assert J.verdict(J.completeness_rows(u, fleet, res)) == "PASS"
    assert status(J.completeness_rows(u, fleet, res.iloc[1:]), "missing from resources.csv") == "FAIL"
    assert status(J.completeness_rows(u, fleet, res.assign(x_retired=None)), "retirement date blank") == "FAIL"


def test_c1_unassigned_plant():
    z = pd.DataFrame({"plant_id": [1, 2, 3], "decision": ["in", "out", "in"], "reason": "why"})
    assert J.verdict(J.zone_map_rows(z, eia860())) == "PASS"
    assert status(J.zone_map_rows(z.iloc[:2], eia860()), "absent from the zone map") == "FAIL"
    assert status(J.zone_map_rows(z.assign(reason=["why", " ", "why"])), "written reason") == "FAIL"
    assert status(J.zone_map_rows(z.assign(decision=["in", None, "out"])), "written reason") == "FAIL"


# ---- C13-2
def thermal(n=1, **kw):
    d = {"resource_id": [f"r{i}" for i in range(n)], "type": "TH", "tech": "coal", "fuel": "coal", "k0_mw": 100.0,
         "heat_rate_mmbtu_mwh": 10.0, "vom_usd_mwh": 1.0, "fom_usd_mw_yr": 1.0, "x_operable_2023_12_31": 1, **P, **kw}
    return pd.DataFrame(d)


def test_c2_blank_provenance_cell():
    cell = pd.DataFrame([{"table": "resources", "row_key": "r0", "column": "fom_usd_mw_yr,vom_usd_mwh", **P}])
    assert J.provenance_blanks(thermal(), cell) == ([], 1)                # the heat rate rests on the row default
    assert len(J.provenance_blanks(thermal(), cell.assign(basis=" "))[0]) == 2
    assert len(J.provenance_blanks(thermal(heat_rate_mmbtu_mwh=np.nan), cell)[0]) == 1
    assert len(J.provenance_blanks(thermal(), cell.assign(method="guessed"))[0]) == 2
    assert len(J.provenance_blanks(thermal(source_id=None), cell)[0]) == 1


def test_c2_storage_parameters_are_needed():
    st = thermal(type="ST", heat_rate_mmbtu_mwh=np.nan, e0_mwh=4.0, eta_c_frac=0.9, eta_d_frac=np.nan, selfdis_frac_h=0.0)
    bad, _ = J.provenance_blanks(st, None)
    assert len(bad) == 1 and "eta_d_frac" in bad[0]


@pytest.mark.parametrize("observed_mw, want", [(80.0, "PASS"), (79.9, "FAIL")])
def test_c2_fossil_share_80pct(observed_mw, want):
    # third unit: retired, fourth: not fossil; neither counts
    r = thermal(4, k0_mw=[observed_mw, 100 - observed_mw, 500.0, 500.0], fuel=["coal", "gas", "coal", "wood"],
                x_operable_2023_12_31=[1, 1, 0, 1])
    share = J.fossil_share(r, pd.Series([2, 3, 3, 3]))
    assert J.at_least("share", share, 0.80).status == want


def test_c2_share_needs_plausible_and_confirmed_value():
    r = thermal(3, heat_rate_mmbtu_mwh=[10.0, 20.1, 10.0])
    lev = pd.Series([1, 2, 2])
    assert J.fossil_share(r, lev) == pytest.approx(2 / 3)
    assert J.fossil_share(r, lev, pd.Series([True, True, False])) == pytest.approx(1 / 3)


@pytest.mark.parametrize("err, want", [(0.099, "PASS"), (0.101, "FAIL")])
def test_c2_backtest_10pct(err, want):
    bt = pd.DataFrame({"observed": [10.0, 10, 10], "estimate": [10.0, 10 * (1 - err), 30], "abs_err": 0.0})
    assert J.at_most("bt", J.backtest_median(bt), 0.10).status == want    # recomputed, the file's abs_err is not trusted


def page1(rows):
    cols = {"Plant Id": 0, "Reported Prime Mover": 1, "Reported Fuel Type Code": 2, "Elec Fuel Consumption MMBtu": 3,
            "Net Generation (Megawatthours)": 4}
    d = pd.DataFrame({c: [r[i] for r in rows] for c, i in cols.items()})
    for m in J.MONTHS:
        d[f"Netgen {m}"] = [r[4] / 12 if r[4] != "." else "." for r in rows]
    return d


def test_c2_plant_heat_rate_and_disagreement():
    p1 = page1([(1, "CA", "NG", 100, 1000), (1, "CT", "NG", 13900, 1000), (2, "ST", "BIT", 10000, 1000), (3, "GT", "NG", 5, -1)])
    h = J.heat_rates_923(p1)
    assert h.hr[(1, "CC")] == pytest.approx(7.0) and h.hr[(2, "ST")] == pytest.approx(10.0) and np.isnan(h.hr[(3, "GT")])
    fleet = pd.DataFrame({"plant_id": [1, 2], "generator_id": "1", "prime_mover": ["CT", "ST"], "energy_source_1": ["NG", "BIT"]})
    lev = pd.DataFrame([{"table": "resources", "row_key": f"r{i}", "column": "heat_rate_mmbtu_mwh", "est_level": 2, **P} for i in (0, 1)])
    for hr, want in ((10.09, "PASS"), (10.11, "FAIL")):
        r = thermal(2, heat_rate_mmbtu_mwh=[7.0, hr], x_eia_plant_id=[1, 2], x_eia_gen_id="1")
        rows = J.judge_c2(r, lev, fleet, e923={"page1": p1})
        assert status(rows, "not EIA-923's within 1 %") == want
        assert status(rows, "share of year-end fossil MW") == want        # 50 % confirmed is below 80 %


def test_c2_run_outputs(tmp_path):
    """Layout of a real run (toy T1), then the same folder damaged."""
    out = tmp_path / "out"
    subprocess.run([sys.executable, "-m", "capex", "run", str(ROOT / "cases/T1"), "--out", str(out)], check=True, capture_output=True, cwd=ROOT)
    rows = J.run_rows(out, "T1")
    for q in ("run health", "UNEXPLAINED", "assumptions book", "run is of this case"):
        assert status(rows, q) == "PASS"
    assert status(rows, "weighted hours") == "PASS"                       # T1: 72 rows weighted to 8,760 hours ...
    assert status(J.run_rows(out, "T1", PERIODS), "not modelled as themselves") == "FAIL"      # ... is not a full-year run
    ps = pd.read_csv(out / "price_setter.csv")
    ps.loc[0, "primary_class"] = "UNEXPLAINED"
    ps.to_csv(out / "price_setter.csv", index=False)
    (out / "assumptions.md").unlink()
    h = pd.read_csv(out / "health.csv")
    h.loc[0, "status"] = "fail"
    h.to_csv(out / "health.csv", index=False)
    rows = J.run_rows(out, "other")
    for q in ("run health", "UNEXPLAINED", "assumptions book", "run is of this case"):
        assert status(rows, q) == "FAIL"
    assert J.verdict(J.run_rows(None, "T1")) == "INCOMPLETE"


# ---- C13-3
DAYS = pd.date_range("2023-01-01", "2023-12-31", freq="3D")
PERIODS = pd.DataFrame({"period_id": [f"p{i}" for i in range(len(DAYS))], "source_start_date": DAYS.strftime("%Y-%m-%d"),
                        "days_represented": [3.0] * 121 + [2.0]})
HOURS = J.hour_frame(PERIODS)


def load_table(mw=10000.0):
    return HOURS[["period_id", "t"]].assign(zone="dom", demand_mw=mw)


def e930(empty=0):
    mw = np.full(8760, 10000.0)
    mw[100:100 + empty] = np.nan
    return pd.DataFrame({"mw": mw, "local_end": HOURS.start + pd.Timedelta(hours=1), "utc_end": HOURS.start + pd.Timedelta(hours=6)})


def second(energy=87.6, peak=10000.0, page="12"):
    return pd.DataFrame({"quantity": ["energy_twh", "peak_mw"], "value": [energy, peak], "source_id": "x", "page": page})


@pytest.mark.parametrize("empty, want", [(24, "PASS"), (25, "FAIL")])
def test_c3_filled_hours(empty, want):
    assert status(J.load_rows(load_table(), PERIODS, None, e930(empty), second()), "filled") == want
    meta = pd.DataFrame({"basis": [f"{empty} of 8,760 hours carry no value"]})
    assert status(J.load_rows(load_table(), PERIODS, meta, None, second()), "filled") == want


def test_c3_replaced_or_missing_hours_count():
    ld = load_table()
    ld.loc[200:224, "demand_mw"] = 9000.0                                 # 25 reported hours overwritten in the case
    assert status(J.load_rows(ld, PERIODS, None, e930(), second()), "filled") == "FAIL"
    assert status(J.load_rows(load_table().iloc[1:], PERIODS), "load hours with a value") == "FAIL"


@pytest.mark.parametrize("name, tol", [("energy", 0.02), ("peak", 0.03)])
def test_c3_second_source_bands(name, tol):
    base = {"energy": 87.6, "peak": 10000.0}
    for k, want in ((1 + tol - 1e-3, "PASS"), (1 + tol + 1e-3, "FAIL"), (1 - tol + 1e-3, "PASS"), (1 - tol - 1e-3, "FAIL")):
        rows = J.load_rows(load_table(), PERIODS, None, e930(), second(**{name: base[name] / k}))
        assert status(rows, f"annual {name}") == want


def test_c3_second_source_missing_or_without_page():
    rows = J.load_rows(load_table(), PERIODS, None, e930(), second().iloc[:1])
    assert status(rows, "annual peak") == "NOT JUDGED" and J.verdict(rows) == "INCOMPLETE"
    rows = J.load_rows(load_table(), PERIODS, None, e930(), second(page=None))
    assert J.verdict(rows) == "PASS" and "page number not confirmed" in rows[-1].note


@pytest.mark.parametrize("k, want", [(1.019, "PASS"), (1.021, "FAIL"), (0.981, "PASS"), (0.979, "FAIL")])
def test_c3_monthly_energy_band(k, want):
    """100 MW at 0.5 every hour; only July is off by k. Second plant has no EIA-923 row: outside the comparison."""
    res = pd.DataFrame({"resource_id": ["a", "b"], "type": "VRE", "tech": "solar", "k0_mw": [100.0, 7.0], "x_eia_plant_id": [1, 2]})
    av = pd.concat([HOURS.assign(resource_id=r, availability_frac=np.where(HOURS.start.dt.month == 7, 0.5 * k, 0.5)) for r in "ab"])
    c = J.case_month_energy(res, av[["resource_id", "period_id", "t", "availability_frac"]], PERIODS)
    p1 = page1([(1, "PV", "SUN", 0, 12.0), (9, "PV", "SUN", 0, 1e6)])
    for i, m in enumerate(J.MONTHS, 1):
        p1.loc[0, f"Netgen {m}"] = 50.0 * 24 * pd.Period(f"2023-{i:02d}").days_in_month
    rows = J.monthly_rows(c, J.netgen_month(p1, {1, 2}), res)
    assert status(rows, "solar: worst month (Jul)") == want
    assert next(r for r in rows if "no 2023 generation" in r.quantity).value == 7.0
    # a mapped plant with generation that the case lacks counts against the case
    assert status(J.monthly_rows(c, J.netgen_month(p1, {1, 9}), res), "solar: worst month (") == "FAIL"


def test_c2_full_year_run_with_remainder(tmp_path):
    """The 2-day remainder may be carried by another block; a dropped full block or lost weight may not."""
    per = PERIODS.assign(rep_kind=["full_block"] * 121 + ["remainder"])
    z = HOURS[HOURS.period_id != "p121"].rename(columns={"period_id": "period"})
    z = z.assign(demand_mw=1.0, unserved_mw=0.0, weight_hours=np.where(z.period == "p119", 5 / 3, 1.0))

    def rows(d):
        d.to_csv(tmp_path / "zone_hourly.csv", index=False)
        return J.run_rows(tmp_path, "c", per)

    ok, q1, q2 = rows(z), "weighted hours", "not modelled as themselves"
    assert (status(ok, q1), status(ok, q2)) == ("PASS", "PASS")
    assert next(r for r in ok if "remainder hours" in r.quantity).value == 48
    assert status(rows(z.assign(weight_hours=1.0)), q1) == "FAIL"
    sampled = z[z.period != "p5"].assign(weight_hours=lambda d: d.weight_hours + 72.0 * (d.period == "p6") / 72)
    assert (status(rows(sampled), q1), status(rows(sampled), q2)) == ("PASS", "FAIL")


# ---- C13-4
def gas(mean=3.0, days=365):
    d = pd.DataFrame({"fuel_hub": "dom_gas", "date": pd.date_range("2023-01-01", periods=365).strftime("%Y-%m-%d"),
                      "price_usd_mmbtu": mean})
    return d.iloc[:days]


def c4(daily, prices=None, meta=None, fuels=("gas",), e923=None):
    prices = HOURS[["period_id", "t"]].assign(fuel_hub="dom_gas", price_usd_mmbtu=3.0) if prices is None else prices
    meta = pd.DataFrame([{"fuel_hub": "dom_gas", "dollar_year": 2023, **P}]) if meta is None else meta
    fm = pd.DataFrame({"fuel": ["gas", "coal"], "fuel_hub": ["dom_gas", "dom_coal"]})
    zone = pd.DataFrame({"plant_id": [1, 2, 3], "decision": ["in", "in", "out"]})
    return J.judge_c4(thermal(len(fuels), fuel=list(fuels)), daily, prices, fm, meta, PERIODS, zone, e923)


@pytest.mark.parametrize("days, want", [(365, "PASS"), (364, "FAIL")])
def test_c4_gas_days(days, want):
    assert status(c4(gas(days=days)), "daily gas values") == want


@pytest.mark.parametrize("mean, want", [(3.29, "PASS"), (3.31, "FAIL"), (2.71, "PASS"), (2.69, "FAIL")])
def test_c4_mean_against_receipts(mean, want):
    # in-zone receipts: 300 at 2.00 and 100 at 6.00 -> 3.00 $/MMBtu; out-of-zone, coal and withheld costs do not count
    p5 = pd.DataFrame({"Plant Id": [1, 2, 2, 3, 1], "ENERGY_SOURCE": ["NG", "NG", "NG", "NG", "BIT"],
                       "FUEL_COST": [200, 600, ".", 9000, 9000], "QUANTITY": [150, 100, 900, 900, 900],
                       "Average Heat Content": [2.0, 1.0, 1.0, 1.0, 1.0]})
    assert status(c4(gas(mean), e923={"page5": p5}), "annual mean") == want
    assert status(c4(gas(mean)), "annual mean") == "NOT JUDGED"


def test_c4_missing_fuel_price():
    q = "fuels used by a unit"
    assert status(c4(gas()), q) == "PASS"
    assert status(c4(gas(), fuels=("gas", "coal")), q) == "FAIL"
    assert status(c4(gas(), meta=pd.DataFrame([{"fuel_hub": "dom_gas", "dollar_year": 2023, **P, "basis": None}])), q) == "FAIL"


# ---- the committed case, offline: only what the criteria state
def test_committed_case_offline(capsys):
    results = J.judge(CASE, RAW)
    c = {k: {r.quantity: r for r in v} for k, v in results.items()}
    assert c["C13-3"]["load hours with a value"].value == 8760
    assert c["C13-4"]["daily gas values of 2023"].value == 365
    assert c["C13-1"]["plants without an in/out decision and a written reason"].value == 0
    assert J.verdict(results["C13-4"]) == "INCOMPLETE"                    # offline there is no receipts reference
    assert J.verdict_line(results).startswith("GATE13 JUDGE: C13-1=")
    assert J.main(["--case", str(CASE), "--raw", str(RAW), "--strict"]) == 1
    last = capsys.readouterr().out.strip().splitlines()[-1]
    assert last == J.verdict_line(results)
