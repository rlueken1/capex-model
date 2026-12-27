"""G9-9 verifier: the judge of C9-1 / C9-2 (scripts/g9/res_judge.py) and the Q20i code (scripts/g9/q20i.py, res_run
--delta-mw), from docs/gates/gate-9.md sections 6-7 and docs/benchmarks.md section 6.1."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "g9"))
import q20i                      # noqa: E402
import res_judge as j            # noqa: E402
import res_run                   # noqa: E402
import rts_compare as rc         # noqa: E402


# ------------------------------------------------------------------------------------------------- Q20i (benchmarks 6.1)
def q(r_minus, r_plus, cfix):
    """Z^op(-1), Z^op(0), Z^op(+1) with Z^op(0) = 0 give exactly the two ranges."""
    return q20i.q20i(r_minus, 0.0, -r_plus, cfix, convex_tol=1e-6)


def test_q20i_gate8_lcstor_passes_distance_and_fails_width():
    o = q(141_638, 102_041, 129_762)
    assert o["r_minus"] == 141_638 and o["r_plus"] == 102_041 and o["distance"] == 0.0
    assert o["width"] == pytest.approx(0.305, abs=5e-4)
    assert o["pass_a"] and not o["pass_b"] and not o["ok"] and o["convex"]


@pytest.mark.parametrize("r_minus, r_plus, distance, width, ok", [
    (130, 100, 0.0, 0.30, True),                 # width exactly 0.30 passes, C^fix at the low end
    (85, 80, 0.15, 0.05, True),                  # C^fix above R^-: distance exactly 0.15
    (84, 80, 0.16, 0.04, False),
    (125, 115, 0.15, 0.10, True),                # C^fix below R^+
    (126, 116, 0.16, 0.10, False)])
def test_q20i_thresholds(r_minus, r_plus, distance, width, ok):
    o = q(r_minus, r_plus, 100)
    assert o["distance"] == pytest.approx(distance) and o["width"] == pytest.approx(width) and o["ok"] is ok


def test_q20i_convexity_violation_is_flagged_and_never_passes():
    o = q(100, 110, 100)                         # R^- < R^+
    assert not o["convex"] and not o["ok"]
    assert q20i.q20i(4e8 + 100, 4e8, 4e8 - 100 - 1e-3, 100)["convex"]     # inside solver noise on a 4e8 $ objective


def test_q20i_is_per_mw():
    o = q20i.q20i(1_000.0, 800.0, 700.0, 80.0, delta_mw=2.0)
    assert (o["r_minus"], o["r_plus"]) == (100.0, 50.0)


def objective(**parts):
    rows = [(k, v) for k, v in parts.items()]
    rows.append(("total", sum(parts.values())))
    return pd.DataFrame(rows, columns=["component", "value_usd_yr"])


def test_z_op_is_variable_plus_unserved_plus_shortage():
    assert q20i.z_op(objective(Z0=7.0, Z_inv=5.0, Z_var=3.0, Z_use=2.0, reserve_shortage=1.0)) == 6.0
    with pytest.raises(ValueError, match="unknown"):
        q20i.z_op(objective(Z_var=1.0, Z_new_thing=1.0))
    bad = objective(Z_var=1.0, Z_use=1.0)
    bad.loc[bad["component"] == "total", "value_usd_yr"] = 9.0
    with pytest.raises(ValueError, match="total"):
        q20i.z_op(bad)


def fleet(rows):
    return pd.DataFrame(rows, columns=["resource_id", "zone", "tech", "k0_mw"])


def cap(**new):
    return pd.DataFrame({"resource_id": list(new), "new_mw": list(new.values())})


def test_pk_delta_split():
    res = fleet([("a", "r1", "gas_ct", 30.0), ("b", "r2", "gas_ct", 10.0), ("old", "r1", "gas_ct", 100.0),
                 ("cc", "r1", "gas_cc", 50.0)])
    assert q20i.pk_deltas(cap(a=30.0, b=10.0, cc=50.0), res, "gas_ct", -1.0) == {"a": -0.75, "b": -0.25}
    # none built: equal over the zones that hold the tech, on the largest resource of each
    assert q20i.pk_deltas(cap(cc=50.0), res, "gas_ct", 1.0) == {"old": 0.5, "b": 0.5}
    with pytest.raises(ValueError, match="negative"):
        q20i.pk_deltas(cap(a=0.2), fleet([("a", "r1", "gas_ct", 0.2)]), "gas_ct", -1.0)
    with pytest.raises(ValueError, match="no resource"):
        q20i.pk_deltas(cap(), res, "coal", 1.0)


def test_q20i_resolves_on_the_screening_toy_match_the_closed_form(tmp_path, monkeypatch):
    """T5b_screen: at the built total K, removing (adding) 1 MW of the peaker changes the operating cost by
    (VOLL - MC_pk) x the weighted hours with load >= K (> K); C^fix lies between (LP optimality)."""
    monkeypatch.setitem(res_run.MODES, "full", {}); monkeypatch.setitem(res_run.MODES, "x0", {})    # the toy is one representative period, not a chronology
    run = lambda *a: res_run.main(["run", "T5b_screen", "case", "na", *a])
    assert run("--out", str(tmp_path / "x")) == 0
    z = {}
    for d in (-1, 0, 1):
        out = tmp_path / f"fy{d}"
        extra = ["--delta-mw", str(d), "--pk-from", str(tmp_path / "x")] if d else []
        assert run("--fixed-fleet", str(tmp_path / "x"), "--out", str(out), *extra) == 0
        z[d] = q20i.z_op(res_run.read_table(out, "objective"))
        if d:
            info = json.loads((out / "summary.json").read_text())["q20i"]
            assert info["pk"] == "peak" and info["cfix_usd_mw_yr"] == pytest.approx(80_000) and info["deltas_mw"] == {"peak": d}
    built = res_run.read_table(tmp_path / "x", "capacity")["new_mw"].sum()
    case = REPO / "cases" / "T5b_screen"
    load = pd.read_csv(case / "load.csv")["demand_mw"]
    weight = float(pd.read_csv(case / "periods.csv")["weight_blocks"].iloc[0])
    o = q20i.q20i(z[-1], z[0], z[1], 80_000.0)
    assert o["r_minus"] == pytest.approx((500 - 70) * weight * (load >= built - 1e-6).sum(), rel=1e-7)
    assert o["r_plus"] == pytest.approx((500 - 70) * weight * (load > built + 1e-6).sum(), rel=1e-7)
    assert o["r_plus"] <= 80_000 <= o["r_minus"] and o["distance"] == 0.0 and o["convex"] and not o["pass_b"]


def test_delta_mw_needs_a_fixed_fleet_and_an_x0(tmp_path):
    with pytest.raises(SystemExit, match="--delta-mw"):
        res_run.main(["run", "T5b_screen", "case", "na", "--out", str(tmp_path), "--delta-mw", "1"])


# ------------------------------------------------------------------------------------------------- judge rules
def test_monotone_z_rule_and_violation():
    verdicts = lambda z: [v for _, v, _ in j.monotone(z)]
    assert verdicts([("off", 100.0), ("S1", 100.0), ("S3", 101.0)]) == ["PASS", "PASS"]
    assert verdicts([("off", 100.0 * (1 + 5e-8)), ("S1", 100.0)]) == ["PASS"]      # inside rel 1e-7
    assert verdicts([("off", 100.0 * (1 + 2e-7)), ("S1", 100.0)]) == ["FAIL"]
    assert verdicts([("off", 100.0), ("S1", None), ("S3", 101.0)]) == ["NOT RUN", "NOT RUN"]


def prices(priced_weight, total=1000.0):
    rows = [(p, "a", "p1", 1, v, priced_weight) for p, v in (("spin_up", 5.0), ("reg_up", 7.0))]   # one hour, two products
    rows.append(("spin_up", "a", "p2", 1, 0.0, total - priced_weight))
    return pd.DataFrame(rows, columns=["product", "reserve_area", "period", "t", "price_usd_mwh", "weight_hours"])


def test_vacuity_threshold():
    assert j.priced_share(prices(1.0)) == (1.0, 0.001)                  # counted once, not once per product
    assert not j.vacuous([j.priced_share(prices(1.0))[1]])              # 0.1 % is not "< 0.1 %"
    assert j.vacuous([j.priced_share(prices(0.5))[1], 0.0])
    assert not j.vacuous([0.0, 0.01])
    assert not j.vacuous([])                                            # nothing read is not "vacuous"


def test_combine_never_turns_missing_into_pass():
    assert j.combine(["PASS", "NOT RUN"]) == "NOT RUN" and j.combine([]) == "NOT RUN"
    assert j.combine(["NOT RUN", "FAIL"]) == "FAIL" and j.combine(["PASS", "REPORTED"]) == "PASS"


def test_health_line():
    def art(**kw):
        s = dict(set="S1", status="ok", health_counts={"pass": 3}, unexplained_energy_hours=0.0,
                 unexplained_reserve_hours=0.0) | kw
        return j.Artifact("x", "1", s, {}, Path("."))
    assert j.health_line(art())[0] == "PASS"
    assert j.health_line(art(unexplained_reserve_hours=2.0))[0] == "FAIL"
    assert j.health_line(art(unexplained_reserve_hours=None))[0] == "FAIL"      # reserves on, not reported
    assert j.health_line(art(set="off", unexplained_reserve_hours=None))[0] == "PASS"
    assert j.health_line(art(health_counts={"fail": 1}))[0] == "FAIL"
    assert j.health_line(art(status="health_fail"))[0] == "FAIL"
    assert j.health_line("no artifact") == ("NOT RUN", "no artifact")


def test_c912_is_the_c91_and_c92_part_of_all():
    """gate-9.md section 6 with amendment 2 (a) (DECISIONS 157: spin only, no S3 run in any criterion). C9-1: the two window
    cases, off and S1. C9-2: `rts_gmlc` full chronology (r0) and C(n* = 12), off (item 5, on vs off) and S1. S1 + proxy joins
    C9-1 when `reserves.online_proxy` is built (G9-12/G9-13). Names written out, so the code's own set list is judged too."""
    jobs = res_run.c912_jobs()
    want = {"rts_gmlc_px_res-off-na", "rts_gmlc_px_res-S1-O2", "rts_gmlc_px_cp_res-off-na", "rts_gmlc_px_cp_res-S1-O2",
            "rts_gmlc_res-off-na-r0", "rts_gmlc_res-S1-O2-r0", "rts_gmlc_res-off-na-c12", "rts_gmlc_res-S1-O2-c12"}
    assert len(jobs) == 8 and {x["name"] for x in jobs} == want
    assert all(x in res_run.all_jobs() for x in jobs) and not any(x["fy"] for x in jobs)
    assert {x["set"] for x in res_run.all_jobs()} == {"off", "S1"}                      # no judged S3 run anywhere


def test_stored_gate4_values_are_the_evidence_values():
    text = (REPO / "reports" / "gate-4-evidence.md").read_text()
    for value in j.STORED_C1_PCT.values():
        assert f"{value:.2f}%" in text
    assert "| coal | 40.23 | 31.79 | 8.44 |" in text and "| gas_cc | 14.32 | 24.61 | 10.29 |" in text


# ------------------------------------------------------------------------------------------------- judge runs
def test_judge_on_an_empty_tree_is_not_run(tmp_path):
    text, code = j.judge(tmp_path)
    assert code == 2 and "**PASS**" not in text and "| C9-2 crit. 4 Q-metrics | **NOT RUN**" in text


def write_artifact(root, run_id, job, pset, z, unserved=0.0, status="ok"):
    """A px window run whose dispatch is the PLEXOS dispatch itself (C1 = 0, G1 = 0 by construction)."""
    folder = root / run_id / f"g9-res-{job}" / "case"
    (folder / "run").mkdir(parents=True)
    (folder / "summary.json").write_text(json.dumps(dict(
        set=pset, status=status, health_counts={"pass": 1}, unexplained_energy_hours=0.0, unexplained_reserve_hours=0.0)))
    if status != "ok":
        return
    (folder / "run" / "run.json").write_text(json.dumps({"z_total_usd_yr": z, "price_range": [
        {"zone": "r1", "mean_lo": 19.0, "mean_solver": 20.0, "mean_hi": 21.0, "hours_nonunique": 1.0}]}))
    idx = rc.window_index()
    gen = rc.ref_wide("alltx", "generation")
    dispatch = gen.stack().rename("g_mw").reset_index()
    dispatch.columns = ["period", "t", "resource", "g_mw"]
    load = rc.case_data("rts_gmlc_px").load.stack().rename("demand_mw").reset_index()
    load.columns = ["period", "t", "zone", "demand_mw"]
    zh = load.assign(unserved_mw=0.0, lmp_usd_mwh=20.0, weight_hours=1.0)
    zh.loc[0, "unserved_mw"] = unserved
    setter = zh[["zone", "period", "t"]].rename(columns={"period": "period_id"}).assign(price_lo=float("nan"),
                                                                                         price_hi=float("nan"))
    setter.loc[0, ["price_lo", "price_hi"]] = [10.0, 30.0]
    hours = idx.to_frame(index=False).rename(columns={"period_id": "period"})
    tables = {"objective": pd.DataFrame({"component": ["total"], "value_usd_yr": [z]}), "zone_hourly": zh,
              "dispatch": dispatch, "periods": pd.DataFrame({"period_id": rc.RUN_PERIODS}), "price_setter": setter,
              "price_setter_summary": pd.DataFrame({"zone": ["r1"], "class": ["MARGINAL_UNIT"], "weighted_hours": [1.0]}),
              "block_map": pd.DataFrame({"block_j": [1]})}
    if pset != "off":
        tables["reserve_prices"] = hours.assign(product="spin_up", price_usd_mwh=0.0, weight_hours=1.0)
        tables["reserve_awards"] = hours.assign(product="spin_up", resource_id=gen.columns[0], award_mw=5.0)
    for name, frame in tables.items():
        frame.to_csv(folder / "run" / f"{name}.csv.gz", index=False)


def test_judge_on_a_synthetic_artifact_tree(tmp_path):
    case = "rts_gmlc_px"
    write_artifact(tmp_path, "7", j.job_name(case, "off"), "off", 100.0)
    write_artifact(tmp_path, "7", j.job_name(case, "S1"), "S1", 90.0, status="time_limit")   # superseded by run 10
    write_artifact(tmp_path, "10", j.job_name(case, "S1"), "S1", 99.0)                        # below Z_off: a bug
    write_artifact(tmp_path, "7", j.job_name(case, "S3"), "S3", 101.0, unserved=5.0)
    write_artifact(tmp_path, "7", j.job_name("rts_gmlc_px_cp", "S1"), "S1", 1.0, status="time_limit")
    text, code = j.judge(tmp_path)
    assert code == 1
    assert "- **FAIL** rts_gmlc_px: Z_off <= Z_S1" in text and "- **PASS** rts_gmlc_px: Z_S1 <= Z_S3" in text
    assert "- **PASS** rts_gmlc_px S1: C1 = 0.0000 %" in text and "- **PASS** rts_gmlc_px S1: G1" in text
    assert "- **PASS** rts_gmlc_px S1: unserved 0 MWh" in text and "- **FAIL** rts_gmlc_px S3: unserved 5 MWh" in text
    assert "- **NOT RUN** rts_gmlc_px_cp S1: run 7: status 'time_limit'" in text
    assert "mean_lo 19.0" not in text and "| 19.0000 | 20.0000 | 21.0000 |" in text           # run.json price_range rows
    assert "(mean_lo " in text and "expected gap: UC" in text
    assert "| C9-1 crit. 1 monotone Z (off, S1, S3) | **FAIL**" in text
    assert "| C9-2 crit. 4 Q-metrics | **NOT RUN**" in text


def test_judge_main_writes_the_verdict(tmp_path):
    out = tmp_path / "v.md"
    assert j.main([str(tmp_path / "none"), "--out", str(out)]) == 2 and out.read_text().startswith("# G9-9 judge")


# ---------------------------------------------------------------- G9-14: S1 + online_proxy in the judge (gate-9.md C9-1 item 1, amendment 2)
def test_proxy_set_is_last_in_the_cost_order_and_only_where_it_ran():
    runs = {j.job_name("rts_gmlc_px", "S1p"): object()}
    assert j.sets_of(runs, "rts_gmlc_px") == ["off", "S1", "S1p"]
    assert j.sets_of(runs, "rts_gmlc_px_cp") == ["off", "S1"]
    runs[j.job_name("rts_gmlc_px", "S3")] = object()
    assert j.sets_of(runs, "rts_gmlc_px") == ["off", "S1", "S3", "S1p"]


def test_proxy_cost_order_is_judged_and_a_missing_proxy_run_is_never_a_pass():
    order = j.monotone([("off", 100.0), ("S1", 100.0), ("S1p", 100.4)])
    assert [v for _, v, _ in order] == ["PASS", "PASS"] and order[1][0] == "Z_S1 <= Z_S1p"
    assert j.monotone([("S1", 100.0), ("S1p", 99.0)])[0][1] == "FAIL"
    assert j.monotone([("S1", 100.0), ("S1p", None)])[0][1] == "NOT RUN"
