"""G9-10 verifier: the C9-3 / C9-4 part of scripts/g9/res_judge.py, from docs/gates/gate-9.md section 6 items 6-11 (amendments 1
and 2) and docs/benchmarks.md sections 6 and 6.1. Synthetic runs with hand numbers; one real solve (`ci`)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "g9"))
import res_judge as j            # noqa: E402
import res_run                   # noqa: E402

ONE = "rts_gmlc_x_lcstor_1z"
W = 100.0                        # weight of the one synthetic period, 72 h


# ------------------------------------------------------------------------------------------------- Q21 (benchmarks 6.1)
@pytest.mark.parametrize("v_fy, v_x0, z_x0, ok", [
    (115.0, 100.0, 1_000.0, True), (85.0, 100.0, 1_000.0, True),        # exactly 15 %, both sides
    (115.01, 100.0, 1_000.0, False), (84.99, 100.0, 1_000.0, False),
    (150.0, 100.0, 50_000.0, True), (150.01, 100.0, 50_000.0, False),   # 0.1 % of Z_X0 = 50 is the larger limit
    (0.0, 100.0, 1_000.0, False), (1.0, 0.0, 1_000.0, True)])           # V_X0 = 0: only the cost share is left
def test_q21_two_way_limit(v_fy, v_x0, z_x0, ok):
    assert j.q21(v_fy, v_x0, z_x0)["ok"] is ok


def test_q21_sums_priced_hours_only_at_the_spec_threshold():
    assert j.THETA == 0.025 == res_run.TOL_PI + 1.5 * res_run.TIEBREAK_DEFAULT
    p = pd.DataFrame({"price_usd_mwh": [0.015, 0.025, 0.0251, 300.0], "curve_top_mw": 10.0, "weight_hours": 2.0})
    assert res_run.q21_value(p, j.THETA) == pytest.approx((0.0251 + 300.0) * 20.0)       # 0.025 itself is not priced


def art(name="a", z=1_000.0, tb=0.0, folder=Path("."), pset="S1", **summary):
    s = dict(set=pset, status="ok", health_counts={"pass": 1}, unexplained_energy_hours=0.0, unexplained_reserve_hours=0.0,
             priced_threshold_usd_mwh=0.025, priced_hours_per_year=20.0, q21_value_usd_yr=100.0,
             shortage_by_step=[dict(product="spin_up", reserve_area="a", step_s=1, hours=5.0, shortfall_mwh=7.0)]) | summary
    return j.Artifact(name, "1", s, {"z_total_usd_yr": z + tb, "z_net_usd_yr": z}, folder)


def test_judge_q21_missing_run_field_or_other_threshold_is_not_run():
    assert j.judge_q21(art(q21_value_usd_yr=110.0), art())[2] == "PASS"
    assert j.judge_q21(art(q21_value_usd_yr=120.0), art())[2] == "FAIL"
    assert j.judge_q21(art(), "run 7: status 'time_limit'")[2] == "NOT RUN"
    assert j.judge_q21(art(q21_value_usd_yr=None), art())[2] == "NOT RUN"
    assert j.judge_q21(art(priced_threshold_usd_mwh=0.01), art())[2] == "NOT RUN"


# ------------------------------------------------------------------------------------------------- non-vacuity (item 8)
@pytest.mark.parametrize("change, verdict", [
    ({"priced_hours_per_year": 10.0}, "PASS"), ({"priced_hours_per_year": 9.99}, "FAIL"),
    ({"shortage_by_step": []}, "FAIL"),
    ({"shortage_by_step": [dict(product="p", reserve_area="a", step_s=1, hours=0.0, shortfall_mwh=0.0)]}, "FAIL"),
    ({"priced_threshold_usd_mwh": 0.01}, "NOT RUN"), ({"priced_hours_per_year": None}, "NOT RUN")])
def test_nonvacuity_edges(change, verdict):
    assert j.nonvacuous(art(**change).summary)[0] == verdict


# ------------------------------------------------------------------------------------------------- item 6 on hand-made runs
def write_run(folder: Path, name: str, *, z=1e9, tb=0.0, ct=1000.0, cc=1000.0, z0=0.0, zinv=2e8, use_mw=0.0, battery=None, **summary):
    """One zone, one period of 72 h at weight 100: gas_ct (MC 30) runs at 10 MW, `use_mw` is shed in hour 1."""
    folder.mkdir(parents=True)
    ids = {"x_rts_gas_ct": ct, "x_rts_gas_cc": cc}
    energy = 10.0 * 72 * W
    hours = pd.DataFrame({"period": "p1", "t": range(1, 73)})
    bat_mw, cycles = battery or (0.0, 0.0)
    cap = pd.DataFrame([(r, 0.0, mw, None, None) for r, mw in ids.items()] + [("x_rts_battery_4h", 0.0, bat_mw, 0.0, 4 * bat_mw)],
                       columns=["resource_id", "existing_mw", "new_mw", "existing_mwh", "new_mwh"])
    obj = [("Z_inv", "x_rts_gas_ct", ct * 80_000.0), ("Z_inv", "x_rts_gas_cc", zinv - ct * 80_000.0), ("Z0", "x_rts_gas_ct", z0), ("Z0", "101_ct_1", 5.0),
           ("Z_var", "x_rts_gas_ct", 30.0 * energy), ("reserve_tiebreak", "spin_up@rts", tb), ("total", "", z + tb)]
    gen = pd.concat([hours.assign(resource=r, g_mw=10.0 if r.endswith("ct") else 0.0) for r in ids])
    bat = hours.assign(resource="x_rts_battery_4h", discharge_mw=cycles * 4 * bat_mw / 72 / W, charge_mw=0.0)
    tables = {"capacity": cap, "objective": pd.DataFrame(obj, columns=["component", "id", "value_usd_yr"]), "dispatch": pd.concat([gen, bat]),
              "zone_hourly": hours.assign(zone="rts", lmp_usd_mwh=30.0, demand_mw=100.0, weight_hours=W, unserved_mw=[use_mw] + [0.0] * 71),
              "periods": pd.DataFrame({"period_id": ["p1"], "weight_blocks": [W]})}
    for table, frame in tables.items():
        frame.to_csv(folder / f"{table}.csv", index=False)
    a = art(name, z, tb, folder, **summary)
    (folder / "run.json").write_text(json.dumps(a.run))
    return a


def metrics(tmp_path, x=None, fy=None, x0=None):
    runs = {k: v if isinstance(v, str) else write_run(tmp_path / k, k, **(v or {})) for k, v in (("x", x), ("fy", fy), ("x0", x0))}
    return {name.split()[0]: (value, verdict) for name, value, _, verdict in j.expansion_metrics(ONE, **runs)}


FY0 = dict(z=8e8, z0=0.0)                                           # 8e8 + the fleet's capex 2e8 = Z_X0


def test_identical_runs_pass_every_metric(tmp_path):
    got = metrics(tmp_path, dict(battery=(100.0, 50.0)), FY0, dict(battery=(100.0, 50.0)))
    assert {k: v for k, (_, v) in got.items()} == dict.fromkeys(("Q2", "Q3", "Q16", "Q17r", "Q18", "Q19"), "PASS")


def test_q2_uses_z_net(tmp_path):
    assert metrics(tmp_path / "a", dict(z=1.0199e9, tb=1e8), FY0, {})["Q2"][1] == "PASS"      # the total would be 12 % off
    assert metrics(tmp_path / "b", dict(z=1.0201e9), FY0, {})["Q2"][1] == "FAIL"


def test_q3_limit_and_two_technologies(tmp_path):
    assert metrics(tmp_path / "a", dict(ct=1099.0), FY0, {})["Q3"][1] == "PASS"
    assert metrics(tmp_path / "b", dict(ct=1101.0), FY0, {})["Q3"][1] == "FAIL"
    assert metrics(tmp_path / "c", dict(cc=0.0), FY0, dict(cc=0.0))["Q3"][1] == "FAIL"        # one technology: vacuous


@pytest.mark.parametrize("z_fy, tb, verdict", [(8.0999e8, 0.0, "PASS"), (8.1001e8, 0.0, "FAIL"), (7.99e8, 0.0, "FAIL"),
                                               (8.0e8, 1e8, "PASS")])
def test_q16_basis_and_edges(tmp_path, z_fy, tb, verdict):
    """X0 basis: the FY run's fixed cost of the candidates (z0) out, the capex of X(16) in, no tie-break cost."""
    assert metrics(tmp_path, {}, dict(z=z_fy + 7e6, z0=7e6, tb=tb), {})["Q16"][1] == verdict


def test_q17r_hand_value(tmp_path):
    """dK = max(0.10 x 1000, 0.02 x 2000) = 100 MW, h* = 80,000 / (10,000 - 30) = 8.024 h: limit 802.4 MWh = 8.024 MW x 100 h."""
    assert metrics(tmp_path / "a", {}, FY0 | dict(use_mw=8.02), {})["Q17r"][1] == "PASS"
    assert metrics(tmp_path / "b", {}, FY0 | dict(use_mw=8.03), {})["Q17r"][1] == "FAIL"


def test_q19_by_tech_edge(tmp_path):
    assert metrics(tmp_path / "a", dict(battery=(100.0, 54.9)), FY0, dict(battery=(100.0, 50.0)))["Q19"][1] == "PASS"
    assert metrics(tmp_path / "b", dict(battery=(100.0, 55.1)), FY0, dict(battery=(100.0, 50.0)))["Q19"][1] == "FAIL"


def test_missing_runs_are_never_a_pass(tmp_path):
    assert {v for _, v in metrics(tmp_path / "a", {}, FY0, "run 7: status 'time_limit'").values()} == {"NOT RUN"}
    got = metrics(tmp_path / "b", {}, "no artifact", {})
    assert got["Q16"][1] == got["Q17r"][1] == "NOT RUN" and got["Q2"][1] == "PASS"


def test_pooled_objective_rows_count_for_their_technology():
    members = pd.DataFrame({"pool_id": "a__x2", "resource_id": ["a1", "a2"], "share": [0.25, 0.75]})
    obj = pd.DataFrame({"component": ["Z_var", "Z_var", "total"], "id": ["a__x2", "b", None], "value_usd_yr": [8.0, 1.0, 9.0]})
    out = j.objective_by_member(obj, members)
    assert out.dropna().set_index("id")["value_usd_yr"].to_dict() == {"a1": 2.0, "a2": 6.0, "b": 1.0}
    assert out.loc[out["component"] == "total", "value_usd_yr"].tolist() == [9.0]


# ------------------------------------------------------------------------------------------------- items 8, 9 and the X0 fallback
def c93(runs):
    rep = j.Report()
    j.judge_c93(rep, runs)
    return rep, "\n".join(rep.lines)


def one_zone_runs(tmp_path, z_on_x0=1.001e9, z_on_x=1.001e9, z_on_fy=8.01e8):
    out = {}
    for pset, zs in (("off", (1e9, 8e8, 1e9)), ("S1", (z_on_x, z_on_fy, z_on_x0))):
        x = j.job_name(ONE, pset, "rep16")
        for name, z in zip((x, f"{x}/fy", j.job_name(ONE, pset, "x0")), zs):
            out[name] = write_run(tmp_path / name, name, z=z)
    return out


def test_z_net_on_not_below_off_is_judged_on_x16_fy_and_x0(tmp_path):
    rep, text = c93(one_zone_runs(tmp_path))
    assert rep.verdicts["C9-3.9"].count("PASS") == 3 and "FAIL" not in rep.verdicts["C9-3.9"]
    assert rep.verdicts["C9-3.9"].count("NOT RUN") == 9                       # the three cases without artifacts


@pytest.mark.parametrize("change", [dict(z_on_x=0.999e9), dict(z_on_fy=7.99e8), dict(z_on_x0=1e9 * (1 - 3e-7))])
def test_z_net_on_below_off_fails(tmp_path, change):
    assert c93(one_zone_runs(tmp_path, **change))[0].verdicts["C9-3.9"].count("FAIL") == 1


def test_one_zone_case_is_the_fallback_when_a_full_size_x0_is_missing(tmp_path):
    runs = one_zone_runs(tmp_path)
    rep, text = c93(runs)
    assert "the 1-zone case `rts_gmlc_x_lcstor_1z_res` is the judged one" in text
    assert "judged in place of rts_gmlc_x, rts_gmlc_x_lcstor (no X0)" in text
    assert rep.verdicts["C9-3.8"].count("PASS") == 1 and rep.verdicts["C9-3.8"].count("NOT RUN") == 2
    for case in j.FULL_SIZE:                                                   # both X0 there: the 1-zone line is only reported
        runs[j.job_name(case, "S1", "x0")] = art()
    rep, text = c93(runs)
    assert "is the judged one" not in text and "judged in place of" not in text
    assert rep.verdicts["C9-3.8"].count("PASS") == 2 and "NOT RUN" not in rep.verdicts["C9-3.8"]


# ------------------------------------------------------------------------------------------------- C9-4
def test_rows_of_the_gate8_judge_go_to_their_criterion():
    assert [j.my_criterion(c) for c in ("J4 g1 my.chain", "J5 g2 regret >= 0", "J6 g3 fingerprints", "J8 window zero profit")] == [
        "C9-4.g", "C9-4.g", "C9-4.g", "C9-4.zp"]
    assert j.my_criterion("J1 finished, health") == j.my_criterion("J2 UNEXPLAINED = 0") == j.my_criterion("judge error") == "C9-4.y"
    assert j.my_criterion("J10 memory") is None


def money_tables(folder, reserve_rev):
    """x = 10 MW at 100 $/MW PV over two years, omega 2 and 1: earns 2 (300 + r) + 1 x 200 = 800 + 2 r against 1000."""
    folder.mkdir()
    pd.DataFrame({"resource_id": ["a", "b"], "x": [10.0, 5.0], "x_max": [50.0, 5.0], "status": ["interior", "at_max"], "c_pv_usd": 100.0}
                 ).to_csv(folder / "builds.csv", index=False)
    pd.DataFrame({"resource_id": ["a", "a", "b"], "year": [2025, 2030, 2025], "energy_revenue": [400.0, 200.0, 9e9], "variable_cost": [100.0, 0.0, 0.0],
                  "reserve_rev": [reserve_rev, 0.0, 0.0]}).to_csv(folder / "rents.csv", index=False)
    pd.DataFrame({"year": [2025, 2030, None], "component": ["inv", "inv", "total"], "omega": [2.0, 1.0, None]}).to_csv(folder / "pv_cost_by_year.csv", index=False)
    return folder


def test_zero_profit_needs_the_reserve_rent(tmp_path):
    assert j.money_zero_profit(money_tables(tmp_path / "a", 100.0)) == (0.0, "a", 1)      # b sits at its bound: not judged
    assert j.money_zero_profit(money_tables(tmp_path / "b", 0.0))[0] == pytest.approx(0.2)


def test_gate8_cost_sum_includes_the_reserve_components(tmp_path):
    pd.DataFrame({"year": 2025, "component": ["inv", "var", "res", "res_tb", "z0", "total"], "pv_usd": [1.0, 2.0, 4.0, 8.0, 16.0, 31.0]}
                 ).to_csv(tmp_path / "pv_cost_by_year.csv", index=False)
    assert j.c81.z_of(tmp_path) == 15.0


# ------------------------------------------------------------------------------------------------- the whole judge
def test_full_year_folder_is_its_own_run(tmp_path):
    for mode in ("rep16", "fy"):
        (tmp_path / "9" / "g9-res-J" / mode).mkdir(parents=True)
        (tmp_path / "9" / "g9-res-J" / mode / "summary.json").write_text("{}")
    assert {k: v[1].name for k, v in j.find(tmp_path).items()} == {"J": "rep16", "J/fy": "fy"}


def test_empty_tree_exit_code_and_no_pass(tmp_path):
    text, code = j.judge(tmp_path)
    assert code == 2 and "**PASS**" not in text and "**FAIL**" not in text
    for item in ("C9-3 item 6", "C9-3 item 7", "C9-3 item 8", "C9-3 item 9", "C9-4 item 11 per-year", "C9-4 item 11 myopic"):
        assert any(line.startswith(f"| {item}") and "**NOT RUN**" in line for line in text.splitlines()), item


@pytest.mark.ci
def test_judge_on_real_runs_of_the_one_zone_case(tmp_path):
    """The code path on real tables: X(6) with its FY, and X(6) again in the place of X0, so Q2, Q3, Q18, Q19 are identities."""
    folder = tmp_path / "1" / f"g9-res-{j.job_name(ONE, 'S1', 'rep16')}"
    run = lambda *a: res_run.main(["run", f"{ONE}_res", "S1", "O2", *a])
    small = ("--mode", "rep12", "--switch", "ts.n_periods=6")
    assert run(*small, "--out", str(folder / "rep16")) == 0
    assert run("--fixed-fleet", str(folder / "rep16"), "--out", str(folder / "fy")) == 0
    assert run(*small, "--out", str(tmp_path / "1" / f"g9-res-{j.job_name(ONE, 'S1', 'x0')}" / "x0")) == 0
    text, code = j.judge(tmp_path)
    table = text.partition(f"### {ONE}_res")[2].partition("\n###")[0]
    verdict = {line.split("|")[1].split()[1]: line.split("|")[4].strip() for line in table.splitlines() if line.startswith("| 6 ")}
    assert verdict["Q2"] == verdict["Q3"] == verdict["Q18"] == verdict["Q19"] == "**PASS**"
    assert verdict["Q16"] in ("**PASS**", "**FAIL**") and verdict["Q17r"] in ("**PASS**", "**FAIL**")
    assert "judge error" not in text and "gas_ct $/MW-yr: energy at MC" in text and code in (1, 2)
