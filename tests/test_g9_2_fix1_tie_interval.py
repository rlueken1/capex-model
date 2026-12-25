"""Verifier tests, G9-2-fix1 (finding F9-2-1): the `TIE_AT_BOUND` price interval (formulation 4, F-0.10 amendment 1; 4.1;
7.3.12). Written from the spec, not from the audit code. Audit only: the LP is unchanged.

Toys: those of test_g9_2_price_range_b2.py (T1: cheap 100 MW at 20, peaker 100 MW at 80, VOLL 10,000, one 72 h period).
dcpf (rule 3): pjm5 (g4lib fixture). Uncongested: line limits removed and every hour's load scaled to 600 MW = `brighton`
(10 $/MWh, 600 MW) exactly full, next unit `alta` (14 $/MWh) off, so every price in [10, 14] is optimal at all five buses.
Congested: the G4-7-fix1b construction (`sundance` off at bus D, mc = pi_D + 0.005: a bus-local tie behind line `de`).
"""
from __future__ import annotations

import pandas as pd
import pytest
import yaml

import g4lib
from capex.scoreboard.sample import read_sample
from test_g8_5_per_year_perpetuity import Run, stage
from test_g9_2_price_range_b2 import BASE, CAP, HOUR, MC_CHEAP, MC_PEAK, VOLL, W, _records, _toy

TIE, TOL = "TIE_AT_BOUND", 0.01


def _solve(tmp, load_at_hour: float, version: str | None) -> Run:
    r = Run(stage("T1", tmp, edit=_toy({**BASE, HOUR: load_at_hour}), version=version), tmp / "out")
    assert r.failing() == []
    return r


def _ps(r: Run) -> pd.DataFrame:
    ps = r.csv("price_setter")
    assert len(ps) == 72
    return ps


def _hour(ps: pd.DataFrame):
    return ps[ps.t == HOUR].iloc[0]


def _flags(v) -> list[str]:
    return [] if pd.isna(v) else str(v).split(",")


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    cache: dict = {}

    def get(load: float, version: str | None = "F-0.10") -> Run:
        if (load, version) not in cache:
            cache[load, version] = _solve(tmp_path_factory.mktemp("g92fix1"), load, version)
        return cache[load, version]
    return get


# (a)
def test_f010_tie_hour_carries_the_hand_interval(runs):
    row = _hour(_ps(runs(CAP)))
    assert row.primary_class == TIE
    assert row.price_lo == pytest.approx(MC_CHEAP, abs=1e-9) and row.price_hi == pytest.approx(MC_PEAK, abs=1e-9)
    assert MC_CHEAP - TOL <= row.price <= MC_PEAK + TOL
    assert min(abs(row.setter_cost - MC_CHEAP), abs(row.setter_cost - MC_PEAK)) <= 1e-9
    assert abs(row.setter_cost - row.price) <= TOL and abs(row.residual) <= TOL          # rule 2
    assert "DEGENERATE" not in _flags(row["flags"]) and _flags(row["flags"]) == []


# (b)
@pytest.mark.parametrize("version", [None, "F-0.9"], ids=["F-0.2", "F-0.9"])
def test_earlier_versions_leave_the_tie_cells_empty(runs, version):
    old, new = runs(CAP, version), runs(CAP)
    row = _hour(_ps(old))
    assert row.primary_class == TIE
    assert pd.isna(row.price_lo) and pd.isna(row.price_hi)
    a, b = _ps(old), _ps(new)
    mask = a.primary_class == TIE
    b.loc[mask, ["price_lo", "price_hi"]] = a.loc[mask, ["price_lo", "price_hi"]]
    pd.testing.assert_frame_equal(a, b, check_exact=True)                                  # nothing else differs
    (rec,) = _records(old)
    assert rec["hours_nonunique"] == 0 and rec["mean_lo"] == rec["mean_hi"] == pytest.approx(rec["mean_solver"])


# (c)
def test_other_classes_unchanged(runs):
    ps = _ps(runs(CAP))
    other = ps[ps.primary_class == "MARGINAL_UNIT"]
    assert len(other) == 71
    assert other.price_lo.isna().all() and other.price_hi.isna().all()
    new, old = _ps(runs(2 * CAP)), _ps(runs(2 * CAP, "F-0.9"))
    assert (new.primary_class == "CAPACITY_RENT").any(), "vacuity guard"
    rent = new.primary_class != TIE
    pd.testing.assert_frame_equal(new[rent], old[rent], check_exact=True)


# (d)
def test_both_units_full_counts_the_voll_end(runs):
    r = runs(2 * CAP)
    row = _hour(_ps(r))
    assert row.primary_class in (TIE, "CAPACITY_RENT")
    assert row.price_lo == pytest.approx(MC_PEAK, abs=1e-9) and row.price_hi == pytest.approx(VOLL, abs=1e-9)
    (rec,) = _records(r)
    others = sum(MC_CHEAP if v < CAP else MC_PEAK for t, v in BASE.items() if t != HOUR)
    assert rec["hours_nonunique"] == pytest.approx(W, rel=1e-9)
    assert rec["mean_lo"] == pytest.approx((others + MC_PEAK) / 72, rel=1e-9)
    assert rec["mean_hi"] == pytest.approx((others + VOLL) / 72, rel=1e-9)


# (e) rule 1, the fail side: zero load, no unit at cap, so lo is -inf
def test_tie_without_a_finite_end_stays_empty_and_unique(runs):
    r = runs(0.0)
    row = _hour(_ps(r))
    assert row.primary_class == TIE, "vacuity guard: the zero-load hour is a tie (cheap unit at zero, price = its MC)"
    assert row.price == pytest.approx(MC_CHEAP, abs=TOL)
    assert pd.isna(row.price_lo) and pd.isna(row.price_hi)
    (rec,) = _records(r)
    assert rec["hours_nonunique"] == 0
    assert rec["mean_lo"] == rec["mean_hi"] == pytest.approx(rec["mean_solver"])


# (f)
def test_scoreboard_midpoint_ignores_the_tie_interval(runs):
    r = runs(CAP)
    row = _hour(_ps(r))
    assert row.primary_class == TIE and row.price_lo < row.price_hi, "vacuity guard"
    p = read_sample(r.out).prices["A"]
    assert not p.degenerate[0, HOUR - 1]
    assert p.mid[0, HOUR - 1] == p.lo[0, HOUR - 1] == p.hi[0, HOUR - 1] == pytest.approx(row.price, abs=1e-12)


# (g) rule 3, dcpf
def _pjm5(tmp, *, load_mw=None, unlimited=False, gen_edit=None) -> Run:
    cd = g4lib.make_fixture(tmp, formulation="F-0.10", gen_edit=gen_edit)
    if load_mw is not None:
        ld = pd.read_csv(cd / "load.csv")
        ld["demand_mw"] *= load_mw / ld.groupby(["period_id", "t"]).demand_mw.transform("sum")
        ld.to_csv(cd / "load.csv", index=False)
    if unlimited:
        ln = pd.read_csv(cd / "links.csv")
        ln[["ntc_fwd_mw", "ntc_rev_mw"]] = float("nan")
        ln.to_csv(cd / "links.csv", index=False)
    g4lib.repin(cd)
    assert yaml.safe_load((cd / "case.yaml").read_text())["formulation_version"] == "F-0.10"
    return Run(cd, tmp / "out")


def test_dcpf_uncongested_tie_gets_the_interval(tmp_path):
    r = _pjm5(tmp_path, load_mw=600.0, unlimited=True)
    assert r.failing() == []
    ps = r.csv("price_setter")
    assert len(ps) == 360 and set(ps.primary_class) == {TIE}, ps.primary_class.value_counts().to_dict()
    assert not ps["flags"].fillna("").str.contains("CONGESTED").any()
    assert ps.price_lo.to_numpy() == pytest.approx(10.0, abs=1e-6)
    assert ps.price_hi.to_numpy() == pytest.approx(14.0, abs=1e-6)


def test_dcpf_congested_tie_stays_empty(tmp_path):
    base = _pjm5(tmp_path / "base")
    z = base.csv("zone_hourly")
    pi_d = float(z[(z.zone == "D") & (z.t == 1)].lmp_usd_mwh.iloc[0])

    def edit(rs):
        rs.loc[rs.resource_id == "sundance", "mc_override_usd_mwh"] = pi_d + 0.005
        return rs
    ps = _pjm5(tmp_path / "near", gen_edit=edit).csv("price_setter")
    tie = ps[(ps.primary_class == TIE) & ps["flags"].fillna("").str.contains("CONGESTED")]
    assert len(tie), "vacuity guard: no bus-local tie in a congested hour"
    assert tie.price_lo.isna().all() and tie.price_hi.isna().all()
