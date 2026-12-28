"""G14-4: tests of the C14-4 judge (scripts/g14/judge_c4.py), from docs/gates/gate-14.md C14-4. Synthetic inputs only, no solve."""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
_s = importlib.util.spec_from_file_location("g14_judge_c4", ROOT / "scripts/g14/judge_c4.py")
C = importlib.util.module_from_spec(_s)
_s.loader.exec_module(C)


def failed(rows):
    return [r.quantity for r in rows if r.status == "FAIL"]


# ---- the six runs
def write_run(d, label, health="pass", check="pass", setter="MARGINAL_UNIT"):
    d.mkdir()
    (d / "health_report.md").write_text(f"# Health report: x\nOverall: **{health}**\n")
    pd.DataFrame({"check_id": ["balance", "price_setter.unexplained"], "status": [check, "pass"],
                  "value": [0.0, float(setter == "UNEXPLAINED")]}).to_csv(d / "health.csv", index=False)
    pd.DataFrame({"primary_class": ["MARGINAL_UNIT", setter], "all_classes": ["MARGINAL_UNIT", setter]}).to_csv(d / "price_setter.csv", index=False)
    (d / "run.json").write_text(json.dumps({"health": health, "fingerprint": f"f_{label}"}))
    return d


def six(tmp_path, **bad):
    runs = {x: write_run(tmp_path / x, x, **(bad if x == "c" else {})) for x in C.LABELS}
    return runs, [{"label": x, "health": "pass", "unexplained_hours": 0, "fingerprint": f"f_{x}"} for x in C.LABELS]


def test_six_clean_runs_pass(tmp_path):
    assert failed(C.judge_health(*six(tmp_path))) == []


@pytest.mark.parametrize("bad, want", [({"health": "fail"}, "health"), ({"check": "warn"}, "health"), ({"setter": "UNEXPLAINED"}, "UNEXPLAINED")])
def test_the_runs_own_outputs_decide_not_runs_json(tmp_path, bad, want):
    f = failed(C.judge_health(*six(tmp_path, **bad)))
    assert any(want in q for q in f)


def test_missing_run_fails(tmp_path):
    runs, listed = six(tmp_path)
    del runs["d"]
    assert "runs missing (of 6)" in failed(C.judge_health(runs, listed))


# ---- the input changes
@pytest.fixture()
def world():
    """Two days in March and one in November; plants: 1 VA, 2 WV, 3 VA distribution solar, 4 outside the zone."""
    periods = pd.DataFrame({"period_id": ["p1", "p2"], "source_start_date": ["2023-03-01", "2023-11-06"], "weight_blocks": 1.0})
    load = pd.DataFrame([("dom", p, t, 1000.0) for p, n in (("p1", 48), ("p2", 24)) for t in range(1, n + 1)],
                        columns=["zone", "period_id", "t", "demand_mw"])
    res = pd.DataFrame([("va_coal", "TH", "coal", "coal", 100.0, 100.0, 10.0, 1), ("va_small", "TH", "ct_oil", "distillate", 20.0, 24.9, 12.0, 1),
                        ("va_wood", "TH", "steam_other", "wood", 50.0, 50.0, 14.0, 1), ("va_nuc", "TH", "nuclear", "nuclear", 900.0, 950.0, 10.0, 1),
                        ("wv_coal", "TH", "coal", "coal", 200.0, 200.0, 10.0, 2), ("hyd", "VRE", "hydro", None, 30.0, 30.0, np.nan, 1),
                        ("sun_d", "VRE", "solar", None, 5.0, 5.0, np.nan, 3), ("sun_t", "VRE", "solar", None, 80.0, 80.0, np.nan, 1)],
                       columns=["resource_id", "type", "tech", "fuel", "k0_mw", "x_nameplate_mw", "heat_rate_mmbtu_mwh", "x_eia_plant_id"])
    res = res.assign(vom_usd_mwh=np.where(res.type == "TH", 2.0, np.nan), dollar_year=2023, x_eia_gen_id=res.resource_id)
    av = pd.DataFrame({"resource_id": ["sun_d", "sun_t"], "period_id": "p1", "t": 12, "availability_frac": 0.5})
    base = {"load": load, "resources": res, "availability": av, "availability_meta": av[["resource_id"]].assign(basis="x"), "periods": periods}
    page1 = pd.DataFrame({"Plant Id": [1, 3, 4], "Reported Fuel Type Code": ["NG", "SUN", "NG"], "Netgen March": ["10,000", "743", "9,999"],
                          "Netgen November": [9790, 0, 9999]})
    zone = pd.DataFrame({"plant_id": [1, 2, 3, 4], "state": ["VA", "WV", "VA", "VA"], "decision": ["in", "in", "in", "out"]})
    fleet = pd.DataFrame({"plant_id": [3, 1], "generator_id": ["sun_d", "sun_t"], "class": "solar", "transmission_connected": [0, 1]})
    return base, dict(page1=page1, zone=zone, fleet=fleet, derate=pd.Series({"coal": 0.285, "ct_oil": 0.111, "steam_other": 0.205, "hydro": 0.216}))


def by_id(t, col):
    return t["resources"].set_index("resource_id")[col]


def test_a_takes_the_monthly_net_import_off_load_flat_over_the_local_hours(world):
    base, ctx = world
    d = C.expected_inputs("a", base, **ctx)["load"].demand_mw
    assert d[:48].values == pytest.approx(1000 - (48000 - 10743) / 743) and d[48:].values == pytest.approx(1000 - (24000 - 9790) / 721)
    assert C.expected_inputs("e", base, **ctx)["load"].demand_mw[0] == pytest.approx(1000 - (48000 - 10000) / 743)    # plant 3 left out


def test_b_charges_virginia_fossil_units_of_25_mw_only(world):
    base, ctx = world
    up = by_id(C.expected_inputs("b", base, **ctx), "vom_usd_mwh") - by_id(base, "vom_usd_mwh")
    assert up["va_coal"] == pytest.approx(10 * 93.28 / 907.18474 * 13.49)
    assert (up.drop("va_coal").fillna(0) == 0).all()


def test_c_derates_fossil_and_hydro_not_nuclear_not_wood(world):
    base, ctx = world
    r = by_id(C.expected_inputs("c", base, **ctx), "k0_mw") / by_id(base, "k0_mw")
    assert r.to_dict() == pytest.approx({"va_coal": 0.715, "wv_coal": 0.715, "va_small": 0.889, "hyd": 0.784, "va_nuc": 1, "va_wood": 1, "sun_d": 1, "sun_t": 1})


def test_d_removes_distribution_solar_and_e_does_all_four(world):
    base, ctx = world
    d, e = (C.expected_inputs(x, base, **ctx) for x in "de")
    assert set(base["resources"].resource_id) - set(d["resources"].resource_id) == {"sun_d"}
    assert list(d["availability"].resource_id) == ["sun_t"] == list(d["availability_meta"].resource_id)
    assert d["load"].equals(base["load"]) and by_id(d, "k0_mw").equals(by_id(base, "k0_mw").drop("sun_d"))
    assert "sun_d" not in set(e["resources"].resource_id) and by_id(e, "vom_usd_mwh")["va_coal"] > 2 and by_id(e, "k0_mw")["va_coal"] == pytest.approx(71.5)


def test_differences_catch_a_changed_cell_a_lost_row_and_accept_rounding(world):
    t = world[0]["resources"]
    changed = t.assign(k0_mw=t.k0_mw + ([1.0] + [0.0] * 7))
    assert C.differences(t.assign(k0_mw=t.k0_mw + 4e-4), t, ["resource_id"]) == []
    assert C.differences(changed, t, ["resource_id"]) == ["k0_mw va_coal"]
    assert C.differences(t[1:], t, ["resource_id"]) != [] and C.differences(t.assign(tech="x"), t, ["resource_id"]) != []


def test_a_change_outside_the_input_tables_is_seen(tmp_path):
    for n in ("base", "case"):
        d = tmp_path / n
        d.mkdir()
        (d / "case.yaml").write_text(f"case_id: {n}\nswitches: {{}}\ntables: {{load: {{file: load.csv, sha256: {n}}}}}\n")
        (d / "load_meta.csv").write_text(f"zone,net_of_btm,year,basis\ndom,True,2023,{n}\n")
        (d / "fuel_prices.csv").write_text("x\n1\n")
    base, case = tmp_path / "base", tmp_path / "case"
    assert C.beyond_tables(case, base) == []
    (case / "fuel_prices.csv").write_text("x\n2\n")
    (case / "case.yaml").write_text((case / "case.yaml").read_text().replace("{}", "{pool: off}"))
    assert C.beyond_tables(case, base) == ["fuel_prices.csv", "case.yaml settings"]


# ---- provenance
@pytest.mark.parametrize("change, ok", [({}, True), ({"basis": ["b", " "]}, False), ({"confidence": ["low", None]}, False), ({"source_id": "nobody"}, False)])
def test_provenance_cells(change, ok):
    d = pd.DataFrame({"x": [1, 2], "source_id": "imm", "vintage": "2023", "method": "observed", "basis": "p. 1", "confidence": "high"}).assign(**change)
    rows = C.judge_provenance({"sens_c.csv": d, "sources": pd.DataFrame({"source_id": ["imm"]})})
    assert (failed(rows) == []) == ok
    assert failed(C.judge_provenance({"sens_c.csv": d.drop(columns="basis"), "sources": pd.DataFrame({"source_id": ["imm"]})}))


# ---- the table
def one(mae, cc):
    cf = dict.fromkeys(C.J.CLASSES, 0.0) | {"gas_cc": cc, "gas_ct_steam": -3.22, "coal": -11.37}
    return {"mae": mae, "bias": [2.27, -3.39, 7.52], "spread": -81.3, "r": 0.09, "arb": -94.2, "cf": cf, "abs_cf": sum(map(abs, cf.values())) / 7,
            "low": 0, "basis": 2.748, "congestion": 4.925, "twh": {f: (1.171, 4.281) for f in C.J.FUELS}, "m63": -18.874, "hours": 7487, "days": 311}


V = {x: one(m, c) for x, m, c in (("baseline", 9.314, 28.9), ("a", 7.996, 9.7), ("b", 11.372, 27.2), ("c", 11.8, 20.8), ("d", 9.34, 30.8), ("e", 10.904, 6.0))}


def table():
    row = lambda x, n: (f"| {x} | changed | pass | 0 | {n['mae']:.2f} | +2.27 / -3.39 / +7.52 | -81% | -94% | {n['cf']['gas_cc']:+.1f} / -3.2 / -11.4 | "
                        f"{n['abs_cf']:.1f} | 0 |")
    m = {x: n["abs_cf"] for x, n in V.items()}
    return "\n".join([
        "# T", "7,487 scored hours, 311 complete days.", "## 1. The six runs", "| Run | " + "h | " * 10, "|---|", *(row(x, n) for x, n in V.items()),
        "## 2. By candidate gate", "| Gate | usd | pp | basis | diagnostics |", "|---|---|---|---|---|",
        f"| 10 transmission | **+1.32** (baseline 9.31 → run a 8.00) | {m['baseline'] - m['a']:+.1f} (mean abs M6.2 {m['baseline']:.1f} → {m['a']:.1f}) | reduction | basis +2.75 $/MWh; congestion +4.92 $/MWh |",
        f"| 12 policy | **−2.06** (→ run b 11.37) | {m['baseline'] - m['b']:+.1f} (→ {m['b']:.1f}) | reduction | bias +2.27 → +2.27 $/MWh |",
        "| 11 unit commitment | **10.90** residual, upper bound | CT -3.2 | residual, shared with 12a | spread -81% (r 0.09); arbitrage -94% |",
        "| 12a must-run | **10.90** residual, upper bound | coal -11.4, combined cycle +6.0 | residual | off-peak +7.52 $/MWh; hours ≤ 0.01 $/MWh: 0 |",
        "## 3. What this table cannot separate", "- Gate 11 from Gate 12a.",
        "## 4. Generation by fuel, TWh", "| Fuel | Baseline | Run (e) |", "|---|---|---|", *(f"| {f} | 1.17 / 4.28 | 1.17 / 4.28 |" for f in C.J.FUELS),
        "", "Net generation minus load (M6.3, reported): -18.87 TWh."])


def test_a_table_that_prints_the_judges_numbers_passes():
    assert [(r.quantity, r.note) for r in C.judge_table(table(), V) if r.status == "FAIL"] == []


@pytest.mark.parametrize("old, new, want", [
    ("**10.90** residual, upper bound | CT", "residual, upper bound | CT", "$/MWh"),         # Gate 11 without its $/MWh number
    ("coal -11.4, combined cycle +6.0", "see text", "percentage points"),                    # Gate 12a without its M6 number
    ("| 12a must-run", "| 13 must-run", "$/MWh"),                                            # a gate missing
    ("**+1.32**", "**+1.34**", "printed numbers"), ("**−2.06**", "**+2.06**", "printed numbers"),
    ("| CT -3.2", "| CT -3.4", "printed numbers"), ("congestion +4.92 $/MWh", "congestion", "printed numbers"),
    ("off-peak +7.52", "off-peak +7.62", "printed numbers"), ("$/MWh: 0 |", "$/MWh: 3 |", "printed numbers"),
    ("gas | 1.17 / 4.28", "gas | 1.17 / 4.38", "printed numbers"), ("-18.87 TWh", "-19.87 TWh", "printed numbers"),
    ("7,487 scored", "7,488 scored", "printed numbers"), ("**10.90** residual, upper bound | coal", "**10.90** residual | coal", "upper bound"),
    ("- Gate 11 from Gate 12a.", "- Summer.", "cannot separate"), ("## 3. What this table cannot separate", "## 3. Notes", "cannot separate")])
def test_a_wrong_or_missing_entry_fails(old, new, want):
    assert table().count(old) >= 1
    assert any(want in q for q in failed(C.judge_table(table().replace(old, new), V)))


def test_printed_numbers_agree_to_the_printed_rounding():
    assert C.numbers("**−2.06** (M6.2 1,234 → +5.8), hours ≤ 0.01 $/MWh: 0") == [(-2.06, 2), (1234.0, 0), (5.8, 1), (0.0, 0)]
    assert C.disagree("x", "9.31", [9.3149]) == [] and C.disagree("x", "9.31", [9.3151]) != [] and C.disagree("x", "", [1.0]) != []
