"""Verifier tests, G8-11-fix1: formulation F-0.9 amendment 2 (7.0.16 items 1-9). Written from the spec text (with 7.0.11,
7.0.12, 7.0.15 and data-schema) only; the fix was not read. Toys and helpers are those of the G8-3 and G8-5 tests.

Interface assumptions beyond those files:
  - item 4 (fail case) and item 6 inject a health row by wrapping `capex.multiyear.foresight.evaluation_report` /
    `.health_report` (the reports the chain runner builds for the evaluation LP and for each window);
  - item 3 (`presolve`, `crossover`) sets the two fields on every `Solution` at `HighsSolver.solve`, because the toys' logs
    report neither.
Item 1 is judged at deficits 5e-4 and 1e-5 MW (both inside (eps_stop, tol_q]).
"""
from __future__ import annotations

import dataclasses
import json
import math

import numpy as np
import pandas as pd
import pytest

import test_g8_5_per_year_perpetuity as g85
from test_g8_3_foresight import MODES, Run, stage

ROW = "my.regret_runs"


# ================================================================ item 1: stop threshold
def _req_2026(deficit: float):
    """T7q, n = L = 2, nothing buildable in 2026: window 1 leaves 115 MW UCAP; Req_2026 = 115 + deficit (IRM 0.15)."""
    def edit(cd, cfg):
        def write(table, fn):
            f = cd / f"{table}.csv"
            fn(pd.read_csv(f, float_precision="round_trip")).to_csv(f, index=False)
            cfg["tables"][table]["sha256"] = g85._sha(f)

        write("resources", lambda d: d.assign(life_yr=2, tech_life_yr=2))
        write("candidate_by_vintage", lambda d: d.assign(xmax_mw=np.where(d.build_year == 2026, 0.0, d.xmax_mw.astype(float))))
        write("ra_requirement", lambda d: d.assign(peak_mw=np.where(d.year == 2026, (115.0 + deficit) / 1.15, d.peak_mw)))
    return edit


@pytest.mark.parametrize("deficit", [5e-4, 1e-5])
def test_item1_small_deficit_stops_the_chain_without_solver_error(tmp_path, deficit):
    r = Run(stage("T7q", tmp_path, edit=_req_2026(deficit), **MODES["myopic"]), tmp_path / "out", must_finish=False)
    assert r.error is None, f"a deficit of {deficit} MW stops the chain, it never raises: {r.error!r}"
    h = r.health().set_index("check_id").loc["my.window_feasible"]
    assert h["status"] == "fail"
    assert float(h["value"]) == pytest.approx(deficit, abs=2e-6)
    assert (r.out / "windows" / "w01" / "builds.csv").exists() and not (r.out / "windows" / "w02" / "builds.csv").exists()
    assert r.run_json()["status"] == "stopped: my.window_feasible, window 2"


# ================================================================ item 2: top-level periods_meta.json
def test_item2_chain_periods_meta_has_every_model_year(tmp_path):
    cd = g85.stage("T8f", tmp_path, switches={"my.ts": "per_year", "my.foresight": "myopic", "my.regret": "off"})
    r = Run(cd, tmp_path / "out")
    meta = json.loads((r.out / "periods_meta.json").read_text())
    assert "by_year" in meta, f"per_year meta has a by_year object, got keys {sorted(meta)}"
    assert sorted(meta["by_year"]) == ["2025", "2026"]
    assert sorted(pd.read_csv(r.out / "periods_by_year.csv").year.unique()) == [2025, 2026]


# ================================================================ item 3: stage_s is the sum over the decision windows
def test_item3_run_json_stage_s_sums_the_decision_windows(tmp_path, monkeypatch):
    from capex.solver import HighsSolver
    orig = HighsSolver.solve

    def solve(self, lp, *a, **kw):
        return dataclasses.replace(orig(self, lp, *a, **kw), presolve_s=1.0, crossover_s=2.0)
    monkeypatch.setattr(HighsSolver, "solve", solve)
    r = Run(stage("T7f", tmp_path, **MODES["myopic"]), tmp_path / "out")
    top = r.run_json()["stage_s"]
    wins = [json.loads((r.out / "windows" / w / "run.json").read_text())["stage_s"] for w in ("w01", "w02")]
    assert (r.out / "windows" / "pf").is_dir(), "control: PF and evaluation LPs were solved, and must not be counted"
    assert [w["presolve"] for w in wins] == [1.0, 1.0], "harness control: the injected times reach the window records"
    for key in ("build", "solve", "presolve", "crossover"):
        assert top[key] == pytest.approx(sum(w[key] for w in wins), rel=1e-9), key


# ================================================================ item 4: health row my.regret_runs
@pytest.mark.parametrize("mode, status", [("myopic", "pass"), ("myopic_noregret", "skipped")])
def test_item4_regret_runs_row(tmp_path, mode, status):
    r = Run(stage("T7f", tmp_path, **MODES[mode]), tmp_path / "out")
    assert r.status(ROW) == status
    if status == "pass":
        h = r.health().set_index("check_id")
        assert float(h.loc[ROW, "value"]) == 0
    assert r.run_json()["valid"] is True


def test_item4_perfect_run_has_no_regret_runs_row(tmp_path):
    r = Run(stage("T7f", tmp_path, **MODES["perfect"]), tmp_path / "out")
    assert ROW not in set(r.health().check_id)


def _set_row(report, check_id: str | None, status: str, value: float):
    """`report` with one row's status and value replaced (the first row when check_id is None), in checks and tables."""
    checks = report.checks.copy()
    i = checks.index[0] if check_id is None else checks.index[checks.check_id == check_id][0]
    checks.loc[i, ["status", "value"]] = [status, value]
    report.audit.tables["health"] = checks
    return dataclasses.replace(report, checks=checks)


def test_item4_failing_evaluation_row_fails_the_chain(tmp_path, monkeypatch):
    from capex.multiyear import foresight
    orig = foresight.evaluation_report
    monkeypatch.setattr(foresight, "evaluation_report", lambda sv: _set_row(orig(sv), None, "fail", 1.0))
    r = Run(stage("T7f", tmp_path, **MODES["myopic"]), tmp_path / "out")
    ev = pd.read_csv(r.out / "windows" / "eval" / "health.csv")
    assert (ev.status == "fail").sum() == 1, "harness control: one fail row in the evaluation report"
    assert r.status(ROW) == "fail"
    assert float(r.health().set_index("check_id").loc[ROW, "value"]) == 1
    rj = r.run_json()
    assert rj["valid"] is False and rj["health"] == "fail"


# ================================================================ item 5: stranded value of a storage vintage
AP, AE, P_MW, E_MWH = 10_000.0, 1_000.0, 50.0, 600.0


def _storage_toy(cd, cfg):
    """T7h made a storage build: gas 100 MW only besides a candidate battery (eta 1, n = L = 2); load 80 MW with 150 MW in
    12 of the 72 hours in 2025, scaled by 0.5 in 2026 (no scarcity: the 2025 vintage earns nothing). Myopic window 1 builds
    50 MW / 600 MWh at one annuity; the case cost is two, so the stranded value of the asset is aP*50 + aE*600 = 1.1 M$."""
    cfg["switches"].pop("storage.inter_period", None)

    def write(table, df):
        g85.set_table(cd, cfg, table, df)

    res = pd.read_csv(cd / "resources.csv")
    res = res[res.resource_id != "wind"].copy()
    res = res.astype({c: object for c in res.columns})
    sto = res.resource_id == "sto"
    for col, val in dict(status="candidate", k0_mw=0, e0_mwh="", xmax_mw="inf", xmax_mwh="inf", life_yr=2,
                         tech_life_yr=2).items():
        if col not in res:
            res[col] = pd.Series("", index=res.index, dtype=object)
        res.loc[sto, col] = val
    write("resources", res)
    prov = pd.read_csv(cd / "existing_by_year.csv")
    write("existing_by_year", prov[prov.resource_id == "gas"].pipe(
        lambda d: pd.concat([d, prov[prov.resource_id == "sto"].assign(k0_mw=0, e0_mwh=0)])))
    p = {k: prov.iloc[0][k] for k in g85.PROV}
    write("candidate_by_vintage", pd.DataFrame([dict(
        resource_id="sto", build_year=y, capex_usd_mw="", capex_usd_mwh="", fom_usd_mw_yr=0, fom_usd_mwh_yr=0,
        cfix_override_usd_mw_yr=AP, cfix_e_override_usd_mwh_yr=AE, xmax_mw="inf", xmax_mwh="inf", dollar_year=2024, **p)
        for y in (2025, 2026)]))
    load = pd.read_csv(cd / "load.csv")
    load["demand_mw"] = np.where(load.t.between(37, 48), 150.0, 80.0)
    write("load", load)
    lby = pd.read_csv(cd / "load_by_year.csv")
    write("load_by_year", lby.assign(load_factor=np.where(lby.year == 2026, 0.5, 1.0)))
    for t in ("availability", "availability_meta"):
        cfg["tables"].pop(t)


def test_item5_storage_stranded_is_one_asset_on_the_xp_row(tmp_path):
    r = Run(stage("T7h", tmp_path, edit=_storage_toy, **MODES["myopic"]), tmp_path / "out")
    s = r.csv("unrecovered")
    s = s[(s.resource_id == "sto") & (s.vintage == 2025)].set_index("column")
    assert sorted(s.index) == ["xE", "xP"]
    assert s.loc["xP", "x"] == pytest.approx(P_MW, rel=1e-6) and s.loc["xE", "x"] == pytest.approx(E_MWH, rel=1e-6)
    joint = max(0.0, -(s.loc["xP", "net_usd_per_unit"] * s.loc["xP", "x"] + s.loc["xE", "net_usd_per_unit"] * s.loc["xE", "x"]))
    assert joint == pytest.approx(AP * P_MW + AE * E_MWH, rel=1e-6), "closed form: one of the two annuities is never repaid"
    assert s.loc["xP", "unrecovered_usd"] == pytest.approx(joint, rel=1e-9)
    assert math.isnan(s.loc["xE", "unrecovered_usd"]), "the xE row's unrecovered_usd is blank"


# ================================================================ item 6: worst-window ranking
@pytest.mark.parametrize("w1, w2, want, window", [("skipped", "pass", "skipped", "w01"), ("pass", "skipped", "skipped", "w02"),
                                                  ("skipped", "warn", "warn", "w02"), ("fail", "skipped", "fail", "w01")])
def test_item6_worst_window_ranking(tmp_path, monkeypatch, w1, w2, want, window):
    from capex.multiyear import foresight
    orig = foresight.health_report
    check = "build.linear"

    def report(sv):
        out, years = orig(sv), list(sv.case.my.cfg.years)
        if len(years) != 1:                                    # the PF LP
            return out
        status = {2025: w1, 2026: w2}[years[0]]
        return _set_row(out, check, status, np.nan if status == "skipped" else 0.0)
    monkeypatch.setattr(foresight, "health_report", report)
    r = Run(stage("T7f", tmp_path, **MODES["myopic_noregret"]), tmp_path / "out")
    h = r.health().set_index("check_id")
    assert h.loc[check, "status"] == want
    assert str(h.loc[check, "detail"]).endswith(f"worst window {window}")


# ================================================================ item 7: undiscounted columns under perpetuity
def test_item7_perpetuity_regret_undiscounted_columns(tmp_path):
    cd = stage("T7f", tmp_path, switches={"my.foresight": "myopic", "my.eoh": "perpetuity", "my.discount_rate": 0.05})
    r = Run(cd, tmp_path / "out")
    t = r.csv("regret", dtype={"year": str}).set_index("year")
    for col in ("z_pf_undisc_usd", "z_chain_undisc_usd", "z_eval_undisc_usd"):
        assert np.isposinf(t.loc["2026", col]) and np.isposinf(t.loc["total", col]), f"{col}: y_N and total are inf"
        assert np.isfinite(t.loc["2025", col]), col
    assert math.isnan(t.loc["2026", "regret_undisc_usd"])
    assert math.isnan(t.loc["total", "regret_undisc_usd"]), "never a partial sum"
    assert t.loc["2025", "regret_undisc_usd"] == pytest.approx(
        t.loc["2025", "z_eval_undisc_usd"] - t.loc["2025", "z_pf_undisc_usd"], abs=1e-3)
    pv = t[["z_pf_pv_usd", "z_eval_pv_usd", "regret_pv_usd"]]
    assert np.isfinite(pv.to_numpy()).all()
    assert pv.regret_pv_usd.to_numpy() == pytest.approx((pv.z_eval_pv_usd - pv.z_pf_pv_usd).to_numpy(), abs=1e-3)


# ================================================================ item 8: load.csv is validated under per_year
def _bad_load(kind: str):
    def edit(cd, cfg):
        df = g85._load_long(g85.year_series(2025), zone="A")[["zone", "period_id", "t", "demand_mw"]]
        if kind == "missing_hour":
            df = df[~((df.period_id == "p007") & (df.t == 5))]
        else:
            df.loc[(df.period_id == "p007") & (df.t == 5), "demand_mw"] = -1.0
        g85.set_table(cd, cfg, "load", df)
    return edit


@pytest.mark.parametrize("kind", ["missing_hour", "negative"])
def test_item8_malformed_load_csv_is_a_dataerror_at_load(tmp_path, kind):
    from capex.data import load_case
    from capex.errors import DataError
    load_case(g85.stage("T8f", tmp_path / "ok"))                            # control
    cd = g85.stage("T8f", tmp_path / "bad", edit=_bad_load(kind))
    with pytest.raises(DataError):
        load_case(cd)


# ================================================================ item 9: ts.shoulder_short names the shortest year
def _shoulder(blocks_by_year: dict[int, dict[int, int]]):
    """T8f hourly table with 140 MW hours: {year: {1-based block: number of hours}}; the 150 MW peak block is T8f's."""
    def edit(cd, cfg):
        series = {}
        for y, blocks in blocks_by_year.items():
            s = g85.year_series(y)
            for j, n in blocks.items():
                s[j - 1, :n] = 140.0
            series[y] = s
        g85.set_table(cd, cfg, "load_hourly_by_year", g85.hourly_table(series), gz=True)
    return edit


@pytest.mark.parametrize("blocks, year, k_eff", [
    ({2025: {10: 6, 20: 6}, 2026: {50: 12}}, "2026", 1),            # the later year is the shortest
    ({2025: {10: 6, 20: 6}, 2026: {50: 6, 60: 6}}, "2025", 2),      # tie: the earliest
], ids=["shortest", "tie"])
def test_item9_shoulder_short_names_the_shortest_year(tmp_path, blocks, year, k_eff):
    sw = {"ts.n_periods": 5, "ts.shoulder.k": 3, "ts.shoulder.hours": 24}
    r = Run(g85.stage("T8f", tmp_path, switches=sw, edit=_shoulder(blocks)), tmp_path / "out")
    meta = json.loads((r.out / "periods_meta.json").read_text())["by_year"]
    got = {y: meta[y]["shoulder"]["k_eff"] for y in ("2025", "2026")}
    assert got == {"2025": 2, "2026": 1 if k_eff == 1 else 2}, "harness control: k_eff by year"
    row = r.health().set_index("check_id").loc["ts.shoulder_short"]
    assert float(row["value"]) == k_eff
    detail = str(row["detail"])
    other = "2025" if year == "2026" else "2026"
    assert year in detail and other not in detail, f"names year {year}: {detail!r}"
