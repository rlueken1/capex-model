"""Verifier tests, G9-2 (audit additions, no feature): M8-7 price ranges (formulation 4.1; gate-9.md 7, 10) and trace
finding F8-11-B-2 (formulation 7.0.12, 7.0.16 item 10(g) as amended; gate-8-spec-trace). Written from the spec.

Price-range toys: cases/T1 data with the two units existing (cheap 100 MW at 20 $/MWh, peaker 100 MW at 80 $/MWh, no builds),
one 72 h period, w = 365/3, VOLL 10,000. Load 80 MW has the unique price 20, 150 MW the unique price 80. At exactly 100 MW
(cheap unit full, peaker off) every price in [20, 80] is an optimal dual; at exactly 200 MW (both full, nothing unserved) every
price in [80, VOLL]. The single-year toys are declared F-0.10 (F-0.10 amendment 1: a TIE_AT_BOUND hour carries its interval
only there; earlier versions are unchanged, see test_g9_2_fix1_tie_interval.py); the multi-year toy stays F-0.9 (unique prices). Means are time-weighted (4.1: sum w_p sum_t pi / sum w_p |T|), not load-weighted.

B-2 mutants are seeded on the production side only (`capex.ts.forced`, `capex.ts.profiles`, `capex.ts.aggregate`); the audit
has its own selection (`capex.audit.ts_select`) and its own rescale factor. Each replays what the first model year computed.
  b  min_renewable block from the first year's fleet   -> `my.ts_year` must fail
  c  s_{q,y} frozen at the first year                  -> `ts.data_copy` must fail
  d  clustering features frozen at the first year      -> `my.ts_year` must fail
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from test_g8_11_fix3_per_year import NAME, SW, YEARS, _multi
from test_g8_5_per_year_perpetuity import Run, set_table, stage

W = 365 / 3
MC_CHEAP, MC_PEAK, CAP, VOLL = 20.0, 80.0, 100.0, 10_000.0
BASE = {t: (80.0 if t <= 36 else 150.0) for t in range(1, 73)}
HOUR = 5
PROV = dict(source_id="toy_spec", vintage="F-0.9", retrieved="2026-12-25", method="assumed",
            basis="G9-2 verifier toy", confidence="low")


# ================================================================ A. price ranges (4.1)
def _toy(load: dict, years: dict | None = None):
    def edit(cd, cfg):
        res = pd.read_csv(cd / "resources.csv")
        res = res.assign(status="existing", k0_mw=CAP, xmax_mw=0.0, cfix_override_usd_mw_yr=np.nan)
        set_table(cd, cfg, "resources", res)
        ld = pd.read_csv(cd / "load.csv")
        set_table(cd, cfg, "load", ld.assign(demand_mw=ld.t.map(load)))
        if years is None:
            return
        set_table(cd, cfg, "existing_by_year", pd.DataFrame(
            [dict(resource_id=r, year=y, k0_mw=CAP, e0_mwh="", **PROV) for r in ("base", "peaker") for y in years]))
        set_table(cd, cfg, "load_by_year", pd.DataFrame(
            [dict(zone="A", year=y, load_factor=f, **PROV) for y, f in years.items()]))
        set_table(cd, cfg, "fuel_by_year", pd.DataFrame(columns=["fuel_hub", "year", "price_factor", *PROV]))
        set_table(cd, cfg, "candidate_by_vintage", pd.DataFrame(columns=[
            "resource_id", "build_year", "capex_usd_mw", "capex_usd_mwh", "fom_usd_mw_yr", "fom_usd_mwh_yr",
            "cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr", "xmax_mw", "xmax_mwh", "dollar_year", *PROV]))
    return edit


def _run(tmp, load, years=None) -> Run:
    kw = dict(version="F-0.10")        # the TIE_AT_BOUND interval exists from F-0.10 (amendment 1, G9-2-fix1)
    if years:
        kw = dict(version="F-0.9", switches={"my.mode": "multi", "my.years": list(years), "my.tail_years": 1,
                                             "my.discount_rate": 0.0})
    r = Run(stage("T1", tmp, edit=_toy(load, years), **kw), tmp / "out")
    assert r.failing() == []
    return r


def _records(r: Run) -> list[dict]:
    return json.loads((r.out / "run.json").read_text())["price_range"]


def _own_mean(r: Run, year=None) -> float:
    """Time-weighted annual mean of the hourly zonal price table."""
    zh = r.csv("zone_hourly")
    if year is not None:
        zh = zh[zh.year == year]
    assert len(zh) == 72
    return float(zh.lmp_usd_mwh.mean())                      # one period: all weights equal


def test_unique_prices_give_a_zero_width_range(tmp_path):
    r = _run(tmp_path, BASE)
    (rec,) = _records(r)
    assert rec["zone"] == "A"
    mine = (36 * MC_CHEAP + 36 * MC_PEAK) / 72
    assert _own_mean(r) == pytest.approx(mine, rel=1e-9)
    for k in ("mean_lo", "mean_solver", "mean_hi"):
        assert rec[k] == pytest.approx(mine, abs=1e-9), k
    assert rec["hours_nonunique"] == 0


def test_unique_prices_multi_year_one_record_per_year_and_zone(tmp_path):
    factors = {2030: 1.0, 2031: 1.1}                  # 2031: 88 MW and 165 MW, still away from 100 and 200
    r = _run(tmp_path, BASE, years=factors)
    recs = _records(r)
    assert [(x["year"], x["zone"]) for x in recs] == [(2030, "A"), (2031, "A")]
    for rec in recs:
        mine = _own_mean(r, rec["year"])
        assert mine == pytest.approx(50.0, rel=1e-9)
        for k in ("mean_lo", "mean_solver", "mean_hi"):
            assert rec[k] == pytest.approx(mine, abs=1e-9), (rec["year"], k)
        assert rec["hours_nonunique"] == 0


@pytest.mark.parametrize("kink_load, lo, hi", [(CAP, MC_CHEAP, MC_PEAK), (2 * CAP, MC_PEAK, VOLL)],
                         ids=["between_units", "voll_end"])
def test_kinked_hour_gives_the_hand_interval(tmp_path, kink_load, lo, hi):
    r = _run(tmp_path, {**BASE, HOUR: kink_load})
    (rec,) = _records(r)
    zh = r.csv("zone_hourly")
    solver_kink = float(zh.loc[zh.t == HOUR, "lmp_usd_mwh"].iloc[0])
    assert lo - 1e-6 <= solver_kink <= hi + 1e-6
    others = sum(MC_CHEAP if v < CAP else MC_PEAK for t, v in BASE.items() if t != HOUR)
    assert rec["hours_nonunique"] == pytest.approx(W, rel=1e-9), f"solver price in the kinked hour: {solver_kink}"
    assert rec["mean_solver"] == pytest.approx(_own_mean(r), rel=1e-9)
    assert rec["mean_lo"] == pytest.approx((others + lo) / 72, rel=1e-9)
    assert rec["mean_hi"] == pytest.approx((others + hi) / 72, rel=1e-9)
    assert rec["mean_lo"] < rec["mean_hi"]
    assert rec["mean_lo"] - 1e-9 <= rec["mean_solver"] <= rec["mean_hi"] + 1e-9


def test_price_ranges_add_no_health_row_and_change_no_table(tmp_path, monkeypatch):
    """4.1: reporting only. With the range computation stubbed out, health.csv and every output table are the same."""
    a = _run(tmp_path / "a", {**BASE, HOUR: CAP})
    import capex.run as runner
    monkeypatch.setattr(runner, "price_range", lambda *args: [])
    b = _run(tmp_path / "b", {**BASE, HOUR: CAP})
    assert _records(b) == [] and _records(a) != []
    assert not a.health.checks.check_id.str.contains("price_range|nonunique").any()
    names = sorted(p.name for p in a.out.glob("*.csv"))
    assert names == sorted(p.name for p in b.out.glob("*.csv")) and "health.csv" in names
    for n in names:
        assert (a.out / n).read_bytes() == (b.out / n).read_bytes(), n


def test_genx_plain_example_me_range_contains_both_prices(tmp_path):
    """4.1 / gate-9.md 7: GenX plain example (`genx_3zone_ms`), stage 3, zone ME: ours 31.40 and GenX 34.21 $/MWh."""
    r = Run(stage("genx_3zone_ms", tmp_path, siblings=("genx_3zone",)), tmp_path / "out")
    years = sorted({x["year"] for x in _records(r)})
    rec = next(x for x in _records(r) if x["year"] == years[2] and str(x["zone"]).lower() == "me")
    assert rec["mean_lo"] <= 31.40 + 0.005 and rec["mean_hi"] >= 34.21 - 0.005, rec
    assert rec["hours_nonunique"] > 0


# ================================================================ B. per_year audit re-derivation (F8-11-B-2)
def _freeze_min_vre(mp):
    """b: the energy weights of the min_renewable rule stay those of the first year's fleet."""
    from capex.ts import forced
    orig, first, hits = forced.vre_energy_weights, [], []

    def frozen(fleet):
        w = orig(fleet)
        if not first:
            first.append(w.copy())
        hits.append(not np.array_equal(w, first[0]))
        return first[0]

    mp.setattr(forced, "vre_energy_weights", frozen)
    return hits


def _freeze_factors(mp):
    """c: s_q of load, vre and fuel stay those of the first year (three calls per transform, in that order)."""
    from capex.ts import profiles
    orig, calls, hits = profiles.factors, [], []

    def frozen(total, pre, w, forced):
        s = orig(total, pre, w, forced)
        i = len(calls)
        calls.append(s.copy())
        if i < 3:
            return s
        hits.append(not np.allclose(s, calls[i % 3], rtol=0, atol=1e-9))
        return calls[i % 3]

    mp.setattr(profiles, "factors", frozen)
    return hits


def _freeze_features(mp):
    """d: the clustering feature space stays that of the first year."""
    from capex.ts import aggregate
    orig, first, hits = aggregate.feature_space, [], []

    def frozen(src, fleet, cfg):
        sp = orig(src, fleet, cfg)
        if not first:
            first.append(sp)
        hits.append(sp.x.shape != first[0].x.shape or not np.allclose(sp.x, first[0].x))
        return first[0]

    mp.setattr(aggregate, "feature_space", frozen)
    return hits


def _per_year(tmp) -> Run:
    switches = {**SW, "my.mode": "multi", "my.years": YEARS, "my.tail_years": 1, "my.discount_rate": 0.0,
                "my.ts": "per_year"}
    return Run(stage(NAME, tmp, switches=switches, version="F-0.9", edit=_multi), tmp / "out")


@pytest.fixture(scope="module")
def clean(tmp_path_factory):
    return _per_year(tmp_path_factory.mktemp("g92_clean"))


def test_unmutated_per_year_passes_both_rows(clean):
    assert clean.failing() == []
    assert clean.status("my.ts_year") == "pass" and clean.status("ts.data_copy") == "pass"


@pytest.mark.parametrize("seed, row", [(_freeze_min_vre, "my.ts_year"), (_freeze_factors, "ts.data_copy"),
                                       (_freeze_features, "my.ts_year")],
                         ids=["b_min_renewable", "c_factor", "d_features"])
def test_frozen_first_year_mutant_is_caught(clean, tmp_path, monkeypatch, seed, row):
    hits = seed(monkeypatch)
    r = _per_year(tmp_path)
    assert any(hits), "vacuity guard: the seam never replaced a different value"
    a, b = (x.csv("periods_by_year") for x in (clean, r))
    sa, sb = (x.csv("ts_rescale") for x in (clean, r))
    assert not (a.equals(b) and sa.equals(sb)), "vacuity guard: the mutant changed neither the periods nor the factors"
    assert r.status(row) == "fail", r.failing()
