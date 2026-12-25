"""Verifier tests, G8-11-fix3 part B (trace finding F8-11-B-1): `my.ts = per_year` with VRE and an existing fleet K0_{r,y} that
changes by model year (formulation 7.0.12 items 1-8, 7.1.2, 7.1.3, 7.1.3a). Written from the spec.

Toy (tmp_path only): `cases/T6_365day_ld` (existing coal, gas, wind, solar, linked long-duration storage, 121 full blocks plus a
remainder) staged as two model years with identical load (factor 1.0) and fuel; only the VRE fleet differs:
2030 wind 500 / solar 400 MW (the resources.csv values), 2031 wind 5750 / solar 250 MW. n_periods 9, shoulder k 1.

The expected forced blocks are recomputed here from load.csv and availability.csv (no capex code). The medoids, which no health
check judges against the fleet (finding B-2, mutant d), are compared with two single-year clustered runs whose resources.csv
fleet is the year's fleet (7.0.12 item 2: the §7.1 transform once per year on that year's source data).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from test_g8_5_per_year_perpetuity import CASES, Run, set_table, stage

NAME, N_FULL = "T6_365day_ld", 121
YEARS = [2030, 2031]
FLEET = {2030: {"wind_1": 500.0, "solar_1": 400.0}, 2031: {"wind_1": 5750.0, "solar_1": 250.0}}
SW = {"ts.mode": "clustered", "ts.n_periods": 9, "ts.shoulder.k": 1}
PROV = dict(source_id="synthetic_t6", vintage="F-0.9", retrieved="2026-12-24", method="assumed",
            basis="G8-11-fix3 verifier toy", confidence="low")


def _res() -> pd.DataFrame:
    return pd.read_csv(CASES / NAME / "resources.csv")


def _multi(cd: Path, cfg: dict) -> None:
    res = _res()
    ex = [dict(resource_id=r.resource_id, year=y, k0_mw=FLEET[y].get(r.resource_id, r.k0_mw), e0_mwh=r.e0_mwh, **PROV)
          for r in res.itertuples() for y in YEARS]
    set_table(cd, cfg, "existing_by_year", pd.DataFrame(ex))
    set_table(cd, cfg, "load_by_year", pd.DataFrame([dict(zone="A", year=y, load_factor=1.0, **PROV) for y in YEARS]))
    set_table(cd, cfg, "fuel_by_year", pd.DataFrame(
        [dict(fuel_hub=h, year=y, price_factor=1.0, **PROV) for h in ("coal_hub", "gas_hub") for y in YEARS]))
    set_table(cd, cfg, "candidate_by_vintage", pd.DataFrame(columns=[
        "resource_id", "build_year", "capex_usd_mw", "capex_usd_mwh", "fom_usd_mw_yr", "fom_usd_mwh_yr",
        "cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr", "xmax_mw", "xmax_mwh", "dollar_year", *PROV]))


def _single(year: int):
    def edit(cd: Path, cfg: dict) -> None:
        res = _res()
        for r, k in FLEET[year].items():
            res.loc[res.resource_id == r, "k0_mw"] = k
        set_table(cd, cfg, "resources", res)
    return edit


def own_net_load_peak_block(fleet: dict) -> tuple[int, np.ndarray]:
    """(1-based full block of the maximum hourly D - sum A K0 over wind and solar, per-block maxima)."""
    load = pd.read_csv(CASES / NAME / "load.csv").set_index(["period_id", "t"]).demand_mw
    nl = load.copy()
    for r, g in pd.read_csv(CASES / NAME / "availability.csv").groupby("resource_id"):
        nl = nl - fleet[r] * g.set_index(["period_id", "t"]).availability_frac.reindex(load.index)
    top = nl.unstack().sort_index().to_numpy()[:N_FULL].max(axis=1)
    return int(np.argmax(top)) + 1, top


def block_of(start_date) -> int:
    per = pd.read_csv(CASES / NAME / "periods.csv")
    return int(np.flatnonzero(per.source_start_date == start_date)[0]) + 1


def forced_block(periods: pd.DataFrame, reason: str) -> int:
    hit = periods[periods.forced_reason.fillna("").str.split("|").apply(lambda s: reason in s)]
    assert len(hit) == 1, (reason, hit)
    return block_of(hit.source_start_date.iloc[0])


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    out = {}
    for key, sw, edit, version in [("per_year", {**SW, "my.mode": "multi", "my.years": YEARS, "my.tail_years": 1,
                                                 "my.discount_rate": 0.0, "my.ts": "per_year"}, _multi, "F-0.9"),
                                   (2030, SW, _single(2030), "F-0.9"), (2031, SW, _single(2031), "F-0.9")]:
        tmp = tmp_path_factory.mktemp(f"fix3_{key}")
        cd = stage(NAME, tmp, switches=sw, version=version, edit=edit)
        out[key] = Run(cd, tmp / "out")
    return out


def test_toy_premise_fleets_give_different_net_load_peak_blocks():
    b30, top30 = own_net_load_peak_block(FLEET[2030])
    b31, top31 = own_net_load_peak_block(FLEET[2031])
    assert b30 != b31
    assert top30[b30 - 1] - top30[b31 - 1] > 1.0 and top31[b31 - 1] - top31[b30 - 1] > 1.0      # not a tie


def test_per_year_vre_changing_fleet_solves_and_is_healthy(runs):
    r = runs["per_year"]
    assert r.failing() == []
    assert r.status("my.ts_year") == "pass"
    for cid in ("ts.weights", "ts.assignment", "ts.data_copy", "ts.shoulder", "my.weights"):
        assert r.status(cid) == "pass", cid
    per = r.csv("periods_by_year")
    w = per.groupby("year").weight_blocks.sum()
    assert list(w.index) == YEARS and np.allclose(w.to_numpy(), 365 / 3, rtol=0, atol=1e-9)
    assert (per.groupby("year").size() == SW["ts.n_periods"]).all()


@pytest.mark.parametrize("year", YEARS)
def test_net_load_peak_period_follows_that_years_fleet(runs, year):
    per = runs["per_year"].csv("periods_by_year")
    got = forced_block(per[per.year == year], "peak_net_load")
    mine = own_net_load_peak_block(FLEET[year])[0]
    other = own_net_load_peak_block(FLEET[YEARS[1 - YEARS.index(year)]])[0]
    assert got == mine and got != other


def test_every_period_and_block_map_follow_that_years_fleet(runs):
    """Medoids too: each year equals the single-year transform on its own fleet, and the two differ."""
    per, bm = runs["per_year"].csv("periods_by_year"), runs["per_year"].csv("block_map")
    cols = ["source_start_date", "rep_kind", "forced_reason", "weight_blocks", "cluster_size_blocks"]

    def norm(df):
        return df[cols].fillna({"forced_reason": ""}).reset_index(drop=True)

    single = {y: norm(runs[y].csv("periods")) for y in YEARS}
    assert not single[2030].equals(single[2031])
    medoids = {y: set(s.loc[s.rep_kind == "medoid", "source_start_date"]) for y, s in single.items()}
    assert medoids[2030] != medoids[2031]                    # features (not only forced rules) depend on the fleet here
    for y in YEARS:
        pd.testing.assert_frame_equal(norm(per[per.year == y]), single[y], check_exact=False, rtol=1e-12)
        mine = bm[bm.year == y].drop(columns="year").reset_index(drop=True)
        pd.testing.assert_frame_equal(mine, runs[y].csv("block_map"), check_exact=False, rtol=1e-12)
