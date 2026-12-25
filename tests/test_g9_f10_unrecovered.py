"""Verifier tests, G9-F10: formulation F-0.9 amendment 3, 7.0.17 items 1-4 (unrecovered cost of new builds), with 7.0.15
items 8-9 and 7.0.16 item 5. Written from the spec only; the fix was not read. Toys and helpers are those of the G8-3, G8-5
and G8-11 tests. Every summary number is recomputed here from `unrecovered.csv`.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from test_g8_11_fix1 import AE, AP, E_MWH, P_MW, _req_2026, _storage_toy
from test_g8_3_foresight import MODES, Run, stage
from test_g8_5_per_year_perpetuity import set_table

NEW_COLS = ["net_usd", "cost_usd", "non_unique"]
ASSET_COLS = ["unrecovered_usd", *NEW_COLS]
SUM_COLS = ["vintage", "tech", "unrecovered_usd", "unrecovered_non_unique_usd", "non_unique_pct", "net_usd", "cost_usd",
            "unrecovered_pct"]


def _files(out: Path, name: str) -> list[Path]:
    return list(out.rglob(name))


def _table(r: Run) -> pd.DataFrame:
    return pd.read_csv(r.out / "unrecovered.csv", dtype=str, keep_default_na=False)


def _assets(r: Run) -> pd.DataFrame:
    """One row per asset (resource, vintage), recomputed from the per-column values of `unrecovered.csv`."""
    s = _table(r)
    rows = []
    for (rid, vintage), g in s.groupby(["resource_id", "vintage"]):
        x = g.x.astype(float)
        net = float((g.net_usd_per_unit.astype(float) * x).sum())
        rows.append(dict(vintage=str(vintage), tech=g.tech.iloc[0], resource_id=rid, net=net,
                         cost=float((g.c_case_pv_usd.astype(float) * x).sum()), usd=max(0.0, -net),
                         nu=bool((g.rent_note == "non-unique").any())))
    return pd.DataFrame(rows, columns=["vintage", "tech", "resource_id", "net", "cost", "usd", "nu"])


def check_asset_columns(r: Run) -> None:
    s = _table(r)
    assert list(s.columns)[-4:] == ["rent_note", *NEW_COLS], "new columns after the existing ones"
    assert "stranded_usd" not in s.columns and "unrecovered_usd" in s.columns
    a = _assets(r).set_index(["resource_id", "vintage"])
    for (rid, vintage), g in s.groupby(["resource_id", "vintage"]):
        lead = g[g.column == ("x" if "x" in set(g.column) else "xP")]
        assert len(lead) == 1, (rid, vintage)
        row, want = lead.iloc[0], a.loc[(rid, str(vintage))]
        tol = 1e-9 * max(1.0, want.cost)
        assert float(row.net_usd) == pytest.approx(want.net, abs=tol), (rid, vintage, "net_usd")
        assert float(row.cost_usd) == pytest.approx(want.cost, rel=1e-9), (rid, vintage, "cost_usd")
        assert float(row.unrecovered_usd) == pytest.approx(want.usd, abs=tol), (rid, vintage)
        assert float(row.unrecovered_usd) == pytest.approx(max(0.0, -float(row.net_usd)), rel=1e-9, abs=1e-9)
        assert row.non_unique.lower() == ("true" if want.nu else "false"), (rid, vintage, row.non_unique)
        for _, other in g[g.column == "xE"].iterrows():
            assert [other[c] for c in ASSET_COLS] == [""] * 4, "the four per-asset columns are blank on the xE row"


def check_summary(r: Run) -> None:
    t = pd.read_csv(r.out / "unrecovered_summary.csv", dtype={"vintage": str, "tech": str}, float_precision="round_trip")
    assert list(t.columns) == SUM_COLS
    a = _assets(r)
    keys = {("total", "total")}
    for v, tech in zip(a.vintage, a.tech):
        keys |= {(v, tech), (v, "total"), ("total", tech)}
    assert not t.duplicated(["vintage", "tech"]).any()
    assert set(zip(t.vintage, t.tech)) == keys
    for row in t.itertuples():
        g = a[((a.vintage == row.vintage) | (row.vintage == "total")) & ((a.tech == row.tech) | (row.tech == "total"))]
        usd, nu, net, cost = g.usd.sum(), g.usd[g.nu.astype(bool)].sum(), g.net.sum(), g.cost.sum()
        tol, key = 1e-9 * max(1.0, cost), (row.vintage, row.tech)
        assert row.unrecovered_usd == pytest.approx(usd, abs=tol), key
        assert row.unrecovered_non_unique_usd == pytest.approx(nu, abs=tol), key
        assert row.net_usd == pytest.approx(net, abs=tol), key
        assert row.cost_usd == pytest.approx(cost, abs=tol), key
        if row.unrecovered_usd == 0:
            assert np.isnan(row.non_unique_pct), key
        else:
            assert row.non_unique_pct == pytest.approx(100 * nu / usd, rel=1e-9, abs=1e-9), key
        if row.cost_usd == 0:
            assert np.isnan(row.unrecovered_pct), key
        else:
            assert row.unrecovered_pct == pytest.approx(100 * usd / cost, rel=1e-9, abs=1e-9), key


def _row(r: Run, vintage: str, tech: str) -> pd.Series:
    t = pd.read_csv(r.out / "unrecovered_summary.csv", dtype={"vintage": str, "tech": str})
    hit = t[(t.vintage == vintage) & (t.tech == tech)]
    assert len(hit) == 1, (vintage, tech)
    return hit.iloc[0]


@pytest.mark.parametrize("name, mode", [("T7f", "myopic"), ("T7f", "rolling2"), ("T8b", "myopic"), ("T8b", "rolling2"),
                                        ("T8b", "myopic_noregret")])
def test_chain_writes_the_new_names_and_consistent_tables(tmp_path, name, mode):
    r = Run(stage(name, tmp_path, **MODES[mode]), tmp_path / "out")
    assert (r.out / "unrecovered.csv").exists() and (r.out / "unrecovered_summary.csv").exists()
    assert _files(r.out, "stranded.csv") == []
    check_asset_columns(r)
    check_summary(r)


def test_t8b_myopic_closed_form_and_non_unique_share(tmp_path):
    r = Run(stage("T8b", tmp_path, **MODES["myopic"]), tmp_path / "out")
    s = _table(r).set_index(["resource_id", "vintage"])
    assert s.loc[("G", "2025"), "non_unique"].lower() == "false" and s.loc[("Nw", "2026"), "non_unique"].lower() == "true"
    tot = _row(r, "total", "total")
    assert tot.unrecovered_usd == pytest.approx(17e6, rel=1e-6)
    assert tot.unrecovered_non_unique_usd == pytest.approx(5e6, rel=1e-6)
    assert tot.non_unique_pct == pytest.approx(100 * 5 / 17, rel=1e-6)
    assert tot.net_usd == pytest.approx(-17e6, rel=1e-6) and tot.cost_usd == pytest.approx(28e6, rel=1e-6)
    assert tot.unrecovered_pct == pytest.approx(100 * 17 / 28, rel=1e-6)


def _mixed_signs(cd: Path, cfg: dict) -> None:
    """T8b with only T buildable (life 10), load 100 / 200 / 100 MW, annuity 80k (2025, 2027) and 200k (2026). Myopic:
    T@2025 earns 80k + 200k + 0 against a case cost of 3 x 80k (net +40k/MW); T@2026 earns 200k against 2 x 200k (-200k)."""
    def read(table):
        return pd.read_csv(cd / f"{table}.csv")

    res = read("resources")
    res.loc[res.resource_id == "T", ["life_yr", "tech_life_yr"]] = 10
    set_table(cd, cfg, "resources", res)
    byv = read("candidate_by_vintage")
    byv["xmax_mw"] = byv.xmax_mw.astype(float)
    byv.loc[byv.resource_id != "T", "xmax_mw"] = 0.0
    byv.loc[(byv.resource_id == "T") & (byv.build_year == 2026), "cfix_override_usd_mw_yr"] = 200_000
    set_table(cd, cfg, "candidate_by_vintage", byv)
    lby = read("load_by_year")
    set_table(cd, cfg, "load_by_year", lby.assign(load_factor=np.where(lby.year == 2026, 2.0, 1.0)))


def test_clip_is_per_asset_before_summing(tmp_path):
    r = Run(stage("T8b", tmp_path, edit=_mixed_signs, **MODES["myopic"]), tmp_path / "out")
    a = _assets(r).set_index("vintage")
    assert a.loc["2025", "net"] == pytest.approx(4e6, rel=1e-6), "harness control: one asset over-recovers"
    assert a.loc["2026", "net"] == pytest.approx(-20e6, rel=1e-6), "harness control: the other under-recovers"
    check_asset_columns(r)
    check_summary(r)
    for key in (("total", "T"), ("total", "total")):
        row = _row(r, *key)
        assert row.unrecovered_usd == pytest.approx(20e6, rel=1e-6), "the 4 M$ over-recovery does not offset"
        assert row.net_usd == pytest.approx(-16e6, rel=1e-6)
        assert row.cost_usd == pytest.approx(64e6, rel=1e-6)
        assert row.unrecovered_pct == pytest.approx(31.25, rel=1e-6)
        assert row.non_unique_pct == pytest.approx(0.0, abs=1e-9)
    over = _row(r, "2025", "total")
    assert over.unrecovered_usd == 0 and np.isnan(over.non_unique_pct), "blank ratio when nothing is unrecovered"
    assert over.unrecovered_pct == pytest.approx(0.0, abs=1e-9)


def test_storage_chain_nets_power_and_energy_on_the_xp_row(tmp_path):
    r = Run(stage("T7h", tmp_path, edit=_storage_toy, **MODES["myopic"]), tmp_path / "out")
    check_asset_columns(r)
    check_summary(r)
    s = _table(r).set_index(["resource_id", "vintage", "column"])
    xp = s.loc[("sto", "2025", "xP")]
    assert float(xp.cost_usd) == pytest.approx(2 * (AP * P_MW + AE * E_MWH), rel=1e-6)
    assert float(xp.net_usd) == pytest.approx(-(AP * P_MW + AE * E_MWH), rel=1e-6)
    assert [s.loc[("sto", "2025", "xE"), c] for c in ASSET_COLS] == [""] * 4


def _nothing_buildable(cd: Path, cfg: dict) -> None:
    byv = pd.read_csv(cd / "candidate_by_vintage.csv")
    set_table(cd, cfg, "candidate_by_vintage", byv.assign(xmax_mw=0))


def test_chain_without_builds_has_the_zero_total_row(tmp_path):
    r = Run(stage("T8b", tmp_path, edit=_nothing_buildable, **MODES["myopic"]), tmp_path / "out")
    assert len(_table(r)) == 0
    t = pd.read_csv(r.out / "unrecovered_summary.csv")
    assert list(t.columns) == SUM_COLS and len(t) == 1
    row = t.iloc[0]
    assert (row.vintage, row.tech) == ("total", "total")
    assert [row.unrecovered_usd, row.unrecovered_non_unique_usd, row.net_usd, row.cost_usd] == [0, 0, 0, 0]
    assert np.isnan(row.non_unique_pct) and np.isnan(row.unrecovered_pct)


@pytest.mark.parametrize("name", ["T7f", "T8b"])
def test_perfect_run_writes_neither_file(tmp_path, name):
    r = Run(stage(name, tmp_path, **MODES["perfect"]), tmp_path / "out")
    for f in ("unrecovered.csv", "unrecovered_summary.csv", "stranded.csv"):
        assert _files(r.out, f) == [], f


def test_stopped_chain_writes_neither_file(tmp_path):
    r = Run(stage("T7q", tmp_path, edit=_req_2026(5e-4), **MODES["myopic"]), tmp_path / "out", must_finish=False)
    assert json.loads((r.out / "run.json").read_text())["status"].startswith("stopped"), "harness control"
    assert (r.out / "windows" / "w01" / "builds.csv").exists() and not (r.out / "windows" / "w02" / "builds.csv").exists()
    for f in ("unrecovered.csv", "unrecovered_summary.csv", "stranded.csv"):
        assert _files(r.out, f) == [], f
