"""G9-11 verifier: F7-R-2 re-judge (docs/gates/gate-9.md section 7, docs/benchmarks.md section 6.1): Q20i with its (a) / (b)
verdicts, the pooled pk terms, the job matrix, the hours that carry the width, and the restriction rule."""
from __future__ import annotations

import itertools
import json
import sys
from pathlib import Path

import pandas as pd
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "g9"))
import f7r2                      # noqa: E402
import pool_tables               # noqa: E402
import res_run                   # noqa: E402

P, F, N = "PASS", "FAIL", "NOT RUN"


def objective(z_var, use=0.0, shortage=0.0, tie=0.0):
    parts = {"Z0": 7e6, "Z_var": z_var, "Z_use": use, "reserve_shortage": shortage, "reserve_tiebreak": tie}
    return pd.DataFrame([*parts.items(), ("total", sum(parts.values()))], columns=["component", "value_usd_yr"])


def rng(r_minus, r_plus, cfix, **kw):
    return f7r2.measure({"minus": objective(1e6 + r_minus), "fy": objective(1e6), "plus": objective(1e6 - r_plus)}, cfix, **kw)


# ------------------------------------------------------------------------------------------------------- (a) and (b)
def test_gate8_lcstor_range_passes_a_and_fails_b():
    o = rng(141_638, 102_041, 129_762)
    assert o["distance"] == 0.0 and o["width"] == pytest.approx(0.305, abs=5e-4)
    assert f7r2.verdicts(o) == (P, F)


@pytest.mark.parametrize("r_minus, r_plus, want", [
    (120, 95, (P, P)), (114, 80, (P, F)), (131, 116, (F, P)), (84, 60, (F, P)), (160, 120, (F, F))])
def test_verdicts_against_cfix_100(r_minus, r_plus, want):
    assert f7r2.verdicts(rng(r_minus, r_plus, 100)) == want


def test_operating_cost_counts_unserved_and_shortage_but_not_the_tie_break():
    runs = {"minus": objective(100, use=60, shortage=50, tie=9), "fy": objective(100, tie=5), "plus": objective(90, tie=1)}
    o = f7r2.measure(runs, 100)
    assert (o["r_minus"], o["r_plus"]) == (110, 10)


def test_a_range_that_is_not_convex_never_passes():
    o = rng(100, 110, 100)
    assert not o["convex"] and f7r2.verdicts(o) == (F, F)


def test_convexity_allows_only_what_the_tie_break_cost_explains():
    # LP objective (with the tie-break cost) convex: second difference of Z_op -3, of the tie-break cost +4
    ok = {"minus": objective(1100, tie=4), "fy": objective(1000), "plus": objective(897)}
    assert f7r2.measure(ok, 100)["convex"]
    bad = {"minus": objective(1100, tie=2), "fy": objective(1000), "plus": objective(897)}
    assert not f7r2.measure(bad, 100)["convex"]


def test_narrower():
    off = rng(140, 100, 100)
    assert f7r2.narrower(off, rng(125, 100, 100)) == "yes"
    assert f7r2.narrower(off, rng(150, 100, 100)) == "no"
    assert f7r2.narrower(off, rng(130, 90, 100)) == "same"


# --------------------------------------------------------------------------------------------------- restriction rule
@pytest.mark.parametrize("a, b, crit8, q21, want", [
    ([P, P, P], [P, P, P], P, P, "LIFTED"),
    ([P, P, P], [P, F, P], P, P, "RANGE ONLY"),
    ([P, P, P], [F, F, F], P, F, "RANGE ONLY"),
    ([P, P, F], [P, P, P], P, P, "STAYS RESTRICTED"),
    ([P, P, F], [F, P, P], P, P, "STAYS RESTRICTED"),
    ([P, P, P], [P, P, P], P, F, "STAYS RESTRICTED"),
    ([P, P, P], [P, P, P], F, P, "STAYS RESTRICTED")])
def test_restriction_rule(a, b, crit8, q21, want):
    assert f7r2.restriction(a, b, crit8, q21) == want


@pytest.mark.parametrize("a, b, crit8, q21", [
    ([P, P, N], [P, P, N], P, P), ([P, P, P], [P, P, P], N, P), ([P, P, P], [P, P, P], P, N), ([], [], P, P)])
def test_a_missing_run_never_decides(a, b, crit8, q21):
    assert f7r2.restriction(a, b, crit8, q21).startswith("NOT DECIDED")


def test_judge_without_runs_decides_nothing_and_carries_the_storage_restriction(tmp_path):
    text, code = f7r2.judge(tmp_path)
    assert code == 2 and "scarcity revenue: NOT DECIDED" in text and "LIFTED" not in text
    assert "storage value/MW: not lifted (battery ±1 MW test not run; carried)" in text


# ----------------------------------------------------------------------------------------------- hours behind the width
def test_width_by_class_on_hand_made_intervals():
    setter = pd.DataFrame([("r1", "p1", 1, "TIE_AT_BOUND", 100.0, 10_000.0, 1.0),       # 0.75 x (9,950 - 50)
                           ("r1", "p1", 2, "MARGINAL_UNIT", 60.0, 60.0, 1.0),           # a point: no width
                           ("r1", "p1", 3, "TIE_AT_BOUND", 20.0, 40.0, 1.0),            # below MC 50: no rent at either end
                           ("r2", "p2", 1, "CAPACITY_RENT", 30.0, 90.0, 2.0),           # 0.25 x 2 x (40 - 0)
                           ("r3", "p2", 2, "TIE_AT_BOUND", 0.0, 10_000.0, 1.0)],        # no pk in r3
                          columns=["zone", "period_id", "t", "primary_class", "price_lo", "price_hi", "weight_hours"])
    by = lambda *v: pd.Series(v, index=["a", "b"])
    t = f7r2.width_by_class(setter, by("r1", "r2"), by(0.75, 0.25), by(50.0, 50.0), set(), {("p2", 1)}).set_index("primary_class")
    assert t["usd_mw_yr"].to_dict() == pytest.approx({"TIE_AT_BOUND": 0.75 * 9_900, "CAPACITY_RENT": 20.0})
    assert t["kind"].to_dict() == {"TIE_AT_BOUND": "other", "CAPACITY_RENT": "reserve priced"}
    assert t.loc["TIE_AT_BOUND", "hours"] == 1


# ------------------------------------------------------------------------------------------------------ pooled pk terms
MEMBERS = pd.DataFrame([("pool_ct", "ct", 0.25), ("pool_ct", "ct_old", 0.75), ("pool_cc", "cc", 0.5), ("pool_cc", "cc_old", 0.5)],
                       columns=["pool_id", "resource_id", "share"])


def pooled_x0(path: Path) -> Path:
    """An X0 run whose dispatch and objective rows are pools: CT 45 $/MWh, CC 28 $/MWh, C^fix 130,000 and 200,000 $/MW-yr."""
    run = path / "x0" / "run"
    run.mkdir(parents=True)
    write = lambda name, rows, cols: pd.DataFrame(rows, columns=cols).to_csv(run / f"{name}.csv.gz", index=False)
    MEMBERS.to_csv(run / "pool_members.csv.gz", index=False)
    write("capacity", [("pool_ct", 0.0, 40.0), ("pool_cc", 0.0, 20.0)], ["resource_id", "existing_mw", "new_mw"])
    write("dispatch", [("pool_ct", "p1", 1, 100.0), ("pool_cc", "p1", 1, 1000.0)], ["resource", "period", "t", "g_mw"])
    write("periods", [("p1", 1.0)], ["period_id", "weight_blocks"])
    write("objective", [("Z_var", "pool_ct", 4500.0), ("Z_var", "pool_cc", 28_000.0), ("Z_inv", "pool_ct", 40 * 130_000.0),
                        ("Z_inv", "pool_cc", 20 * 200_000.0), ("total", "", 9_232_500.0)], ["component", "id", "value_usd_yr"])
    return path / "x0"


def test_pk_is_the_gas_ct_on_a_pooled_run(tmp_path):
    case = tmp_path / "case"
    case.mkdir()
    pd.DataFrame([(r, "r1", "TH", tech) for r, tech in (("ct", "gas_ct"), ("ct_old", "gas_ct"), ("cc", "gas_cc"), ("cc_old", "gas_cc"))],
                 columns=["resource_id", "zone", "type", "tech"]).to_csv(case / "resources.csv", index=False)
    (case / "case.yaml").write_text(yaml.safe_dump({"voll_usd_mwh": 10_000, "tables": {"resources": {"file": "resources.csv"}}}))
    terms = res_run.pk_terms(pooled_x0(tmp_path), case)
    assert terms["pk"] == "gas_ct" and terms["mc_pk"] == pytest.approx(45.0) and terms["cfix_pk"] == pytest.approx(130_000)


def test_splitting_the_objective_keeps_every_component_total(tmp_path):
    x0 = pooled_x0(tmp_path)
    split = res_run.read_table(x0, "objective")
    raw = pd.read_csv(x0 / "run" / "objective.csv.gz")
    assert not set(split["id"].dropna()) & set(MEMBERS["pool_id"])
    total = lambda t: t.groupby("component")["value_usd_yr"].sum().to_dict()
    assert total(split) == pytest.approx(total(raw))
    assert pool_tables.objective_by_member(raw, MEMBERS).equals(split)


# --------------------------------------------------------------------------------------------------------------- matrix
JOBS = res_run.PARTS["f7r2"]()


def test_matrix_names_are_unique_and_new():
    names = [j["name"] for j in JOBS]
    assert len(set(names)) == len(names) == 25
    assert not set(names) & {j["name"] for j in res_run.all_jobs()}
    assert json.loads(json.dumps(JOBS)) == JOBS


def test_matrix_holds_the_nine_base_runs_on_finished_artifacts():
    base = {(j["case"], j["set"], j["curve"]) for j in JOBS if j["base_job"]}
    cases = ("rts_gmlc_x_lcstor_res", "rts_gmlc_x_lcstor_1z_res", res_run.ALT_CASE)
    assert base == {(c, *s) for c, s in itertools.product(cases, (("off", "na"), ("S1", "O2"), ("S1", "O8")))}
    done = {j["name"]: j for j in res_run.all_jobs()}
    for j in JOBS:
        if j["base_job"]:
            b = done[j["base_job"]]
            assert (b["case"], b["set"], b["curve"], b["mode"], b["fy"], b["args"]) == (j["case"], j["set"], j["curve"], "rep16", True, "")


def test_matrix_holds_every_shoulder_setting_off_and_o2():
    seen = set()
    for j in JOBS:
        if not j["base_job"]:
            assert j["case"] == res_run.ALT_CASE and j["prepare"]
            sw = dict(a.split("=") for a in j["args"].split() if "=" in a)
            seen.add((int(sw["ts.n_periods"]), int(sw["ts.shoulder.k"]), int(sw["ts.shoulder.hours"]), j["set"], j["curve"]))
    assert seen == {(*g, *s) for g in itertools.product((16, 20), (6, 8), (150, 200)) for s in (("off", "na"), ("S1", "O2"))}


def test_pk_comes_from_the_x0_run_of_the_same_case_and_set_and_o8_uses_o2():
    done = {j["name"]: j for j in res_run.all_jobs()}
    for j in JOBS:
        x0 = done[j["x0_job"]]
        assert (x0["case"], x0["set"], x0["mode"]) == (j["case"], j["set"], "x0")
        assert x0["curve"] == ("na" if j["set"] == "off" else "O2")
