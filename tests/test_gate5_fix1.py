"""G5-9-fix1 verifier tests (reports/gate-5-spec-trace.md sections 2-3: F5-1, F5-2, F5-3, S-d; docs/formulation.md 7.1.3, 7.1.10, 7.2).
Written from the spec only; expected values are derived from run outputs by independent arithmetic, never from model code.

F5-1  soc_chron.csv has exactly 8,760 rows per linked storage on a 365-day year (remainder block stops at h_r = 48; chronological
      hour index (j-1)*72 + t covers 1..8760 once); storage.link_bounds passes and the table stays inside the 0..E envelope.
F5-2  ts.forced.fuel_hub: unknown id / hub without a mapped thermal unit -> DataError; real hubs (also a constant, dropped series) work.
F5-3  must-run watch uses the case's `tolerances` (tol_q_abs_mw) -> counts equal the independent recount under the CASE tolerance.
Written plain (no xfail): they fail until the builder's G5-9-fix1 code is in.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
import yaml

import g5lib as g

CASE_LD = g.CASES / "T6_365day_ld"
STO_E0, STO_MW = 2000.0, 100.0
SW_LINKED = {"ts.mode": "clustered", "ts.n_periods": 12, "storage.inter_period": "all"}


def run(cd, out):
    from capex.run import run_case
    return run_case(cd, out)


def _add_storage(cd):
    r = pd.read_csv(cd / "resources.csv")
    row = dict(resource_id="sto", zone="A", type="ST", tech="battery", status="existing", k0_mw=STO_MW, xmax_mw=0.0,
               dollar_year=2024, e0_mwh=STO_E0, xmax_mwh=0.0, vom_usd_mwh=0.0, eta_c_frac=0.9, eta_d_frac=0.9,
               selfdis_frac_h=1e-3, long_duration=True, source_id="synthetic_t6", vintage="G5-9-fix1", retrieved="2026-12-01",
               method="assumed", confidence="low", basis="G5-9-fix1 verifier copy: linked storage on a 365-day year")
    pd.concat([r, pd.DataFrame([row])], ignore_index=True).to_csv(cd / "resources.csv", index=False)


def _selfmade_ld(tmp_path):
    return g.stage_t6(tmp_path / "src", "T6_365day", "ld_self", dict(SW_LINKED), edit=_add_storage)


# ============================================================================================================= F5-1
def _check_soc_chron(out, storages, e_max):
    sc = pd.read_csv(out / "soc_chron.csv")
    assert set(sc["resource_id"]) == set(storages)
    bm = pd.read_csv(out / "block_map.csv").sort_values("block_j")
    hours = dict(zip(bm["block_j"], bm["hours"]))
    assert sum(hours.values()) == 8760 and hours[max(hours)] == 48            # 365-day year, remainder h_r = 48
    for rid, d in sc.groupby("resource_id"):
        assert len(d) == 8760, f"{rid}: {len(d)} rows (8784 = remainder block not truncated, F5-1)"
        assert not d.duplicated(["block_j", "t"]).any()
        per_block = d.groupby("block_j")["t"].agg(["min", "max", "count"])
        assert set(per_block.index) == set(hours)
        for j, hj in hours.items():
            assert (per_block.loc[j, "min"], per_block.loc[j, "max"], per_block.loc[j, "count"]) == (1, hj, hj), (rid, j)
        chron = (d["block_j"] - 1) * 72 + d["t"]                              # chronological hour index
        assert sorted(chron) == list(range(1, 8761)), rid
        for col in d.columns:                                                  # any explicit hour/timestamp column, too
            if col.lower() in ("hour", "hour_of_year", "chron_hour", "h", "hoy"):
                assert sorted(d[col]) == list(range(1, 8761)), col
        # S-d: link_bounds covers exactly the real hours, so the table lies in the 0..E envelope (sigma > 0 is conservative)
        assert d["soc_mwh"].min() >= -1e-4 and d["soc_mwh"].max() <= e_max[rid] + 1e-4, rid


def _health_status(out, check_id):
    h = pd.read_csv(out / "health.csv")
    s = h.loc[h["check_id"] == check_id, "status"]
    assert len(s) >= 1, f"{check_id} missing from health.csv"
    return set(s)


def test_f51_soc_chron_8760_rows_selfmade_case(tmp_path):
    cd = _selfmade_ld(tmp_path)
    out = tmp_path / "o"
    run(cd, out)
    _check_soc_chron(out, ["sto"], {"sto": STO_E0})
    assert _health_status(out, "storage.link_bounds") == {"pass"}
    assert _health_status(out, "storage.link_recompute") == {"pass"}


@pytest.mark.ci
def test_f51_soc_chron_8760_rows_builder_case_T6_365day_ld(tmp_path):
    assert CASE_LD.is_dir(), "cases/T6_365day_ld missing (builder deliverable)"
    cfg = yaml.safe_load((CASE_LD / "case.yaml").read_text())
    assert cfg["switches"].get("storage.inter_period") == "all"
    res = pd.read_csv(CASE_LD / "resources.csv")
    sto = res[res["type"] == "ST"]
    assert len(sto) >= 1 and sto["long_duration"].astype(str).str.lower().isin(["true", "1"]).any()
    base = pd.read_csv(g.CASES / "T6_365day" / "resources.csv")
    assert set(base["resource_id"]) <= set(res["resource_id"])                # copy of T6_365day + storage
    out = tmp_path / "o"
    run(CASE_LD, out)
    emax = {r.resource_id: float(r.e0_mwh) + float(r.xmax_mwh if pd.notna(r.xmax_mwh) else 0.0) for r in sto.itertuples()}
    _check_soc_chron(out, list(sto["resource_id"]), emax)
    assert _health_status(out, "storage.link_bounds") == {"pass"}


# ============================================================================================================= F5-2
def _hub_case(tmp_path, name, hub, edit=None):
    sw = {"ts.mode": "clustered", "ts.n_periods": 12}
    if hub is not None:
        sw["ts.forced.fuel_hub"] = hub
    return g.stage_t6(tmp_path, "T6_365day", name, sw, edit=edit)


def test_f52_unknown_fuel_hub_is_dataerror(tmp_path):
    from capex.errors import DataError
    cd = _hub_case(tmp_path, "nohub", "no_such_hub")
    with pytest.raises(DataError) as ei:
        run(cd, tmp_path / "o")
    assert "no_such_hub" in str(ei.value)


def test_f52_hub_with_prices_but_no_mapped_thermal_unit_is_dataerror(tmp_path):
    from capex.errors import DataError

    def edit(cd):
        fp = pd.read_csv(cd / "fuel_prices.csv")
        orphan = fp[fp["fuel_hub"] == "gas_hub"].copy()
        orphan["fuel_hub"] = "orphan_hub"
        pd.concat([fp, orphan], ignore_index=True).to_csv(cd / "fuel_prices.csv", index=False)
        m = pd.read_csv(cd / "fuel_prices_meta.csv")
        mo = m[m["fuel_hub"] == "gas_hub"].copy()
        mo["fuel_hub"] = "orphan_hub"
        pd.concat([m, mo], ignore_index=True).to_csv(cd / "fuel_prices_meta.csv", index=False)
    cd = _hub_case(tmp_path, "orphan", "orphan_hub", edit=edit)
    fm = pd.read_csv(cd / "fuel_map.csv")
    assert "orphan_hub" not in set(fm["fuel_hub"])                             # no thermal unit can map to it
    with pytest.raises(DataError):
        run(cd, tmp_path / "o")


def test_f52_real_hub_still_works(tmp_path):
    cd = _hub_case(tmp_path, "gashub", "gas_hub")
    out = tmp_path / "o"
    run(cd, out)
    per = pd.read_csv(out / "periods.csv")
    assert (per["rep_kind"] == "forced").sum() >= 1
    assert per["forced_reason"].fillna("").str.contains("max_fuel_price").any()   # gas_hub series varies daily -> rule fires


def test_f52_real_hub_with_dropped_constant_series_is_not_an_error(tmp_path):
    cd = _hub_case(tmp_path, "coalhub", "coal_hub")                            # constant 2.2 series: dropped from features
    out = tmp_path / "o"
    run(cd, out)                                                               # amendment 1: info ts.forced_skipped, no error
    per = pd.read_csv(out / "periods.csv")
    assert not per["forced_reason"].fillna("").str.contains("max_fuel_price").any()


# ============================================================================================================= F5-3
PMIN = {"coal_1": 450.0, "gas_cc_1": 550.0}                                    # K0 = 500 / 600 MW
TECH = {"coal_1": "coal", "gas_cc_1": "gas_cc"}
K0 = {"coal_1": 500.0, "gas_cc_1": 600.0}
TOL_CASE = 40.0                                                                # >> default 1e-3 MW


def _mustrun_case(tmp_path, name, tol):
    def edit(cd):
        r = pd.read_csv(cd / "resources.csv")
        r["x_pmin_mw"] = np.nan
        for k, v in PMIN.items():
            r.loc[r["resource_id"] == k, "x_pmin_mw"] = v
        r.to_csv(cd / "resources.csv", index=False)
        if tol is not None:
            cfg = yaml.safe_load((cd / "case.yaml").read_text())
            cfg["tolerances"] = {"tol_q_abs_mw": tol}
            (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return g.stage_t6(tmp_path, "T6_365day", name, {"ts.mode": "clustered", "ts.n_periods": 6}, edit=edit)


def _recount(out, tol_abs):
    """Independent: weighted hours / share / energy below Pmin - tol_q, tol_q = max(tol_abs, 1e-6 K_r), weights w_p per hour."""
    disp = pd.read_csv(out / "dispatch.csv")
    w = pd.read_csv(out / "periods.csv").set_index("period_id")["weight_blocks"]
    res = {}
    for rid, pm in PMIN.items():
        d = disp[disp["resource"] == rid]
        wt = d["period"].map(w).to_numpy()
        tq = max(tol_abs, 1e-6 * K0[rid])
        below = d["g_mw"].to_numpy() < pm - tq
        res[rid] = dict(hours=float((wt * below).sum()), share=float((wt * below).sum() / wt.sum()),
                        energy=float((wt * np.clip(pm - d["g_mw"].to_numpy(), 0, None)).sum()) if below.any() else 0.0,
                        energy_all=float((wt * below * (pm - d["g_mw"].to_numpy())).sum()))
    return res


def _watch(cd, out, tmp_path):
    from capex import scoreboard
    scoreboard.run(out, tmp_path / "sb", case_dir=cd)
    return pd.read_csv(tmp_path / "sb" / "must_run_watch.csv").set_index("resource_id")


def test_f53_mustrun_watch_uses_case_tolerance(tmp_path):
    cd0 = _mustrun_case(tmp_path / "a", "mr_default", None)
    cd1 = _mustrun_case(tmp_path / "b", "mr_tol", TOL_CASE)
    o0, o1 = tmp_path / "o0", tmp_path / "o1"
    run(cd0, o0)
    run(cd1, o1)
    exp_def, exp_case = _recount(o1, 1e-3), _recount(o1, TOL_CASE)
    # vacuity guard: the override must change the count, otherwise the test could not tell the tolerances apart
    assert any(exp_def[k]["hours"] != exp_case[k]["hours"] for k in PMIN), exp_def
    assert any(exp_case[k]["hours"] > 0 for k in PMIN)
    w1 = _watch(cd1, o1, tmp_path / "w1")
    for k in PMIN:
        assert w1.loc[k, "weighted_hours_below_pmin"] == pytest.approx(exp_case[k]["hours"], abs=1e-6), k
        assert w1.loc[k, "share_below_pmin"] == pytest.approx(exp_case[k]["share"], abs=1e-9), k
        assert w1.loc[k, "energy_below_pmin_mwh"] == pytest.approx(exp_case[k]["energy"], rel=1e-9, abs=1e-6), k
    # a case without an override keeps the default tolerance
    e0 = _recount(o0, 1e-3)
    w0 = _watch(cd0, o0, tmp_path / "w0")
    for k in PMIN:
        assert w0.loc[k, "weighted_hours_below_pmin"] == pytest.approx(e0[k]["hours"], abs=1e-6), k
