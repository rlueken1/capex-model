"""G8-10v: verifier tests for the Q19-by-tech judge (gate-8.md section 7, F7-R-3; DECISIONS 120(4), 117(6), 115(3)).

Criterion: Q19 for candidate storage is judged per tech summed over zones: revenue per MW and cycles within 10 %
(Gate 5b value); existing storage stays per resource. Gate 5b/7 reading kept: no revenue floor; a unit with no energy
capacity in both runs is left out; a unit with energy capacity in only one run fails; relative gap = |X - X0| / |X0|.

Written from the criterion, not from the judge's code. Fast tier, no solve.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts" / "g8"))

from g810_judge import q19_by_tech  # noqa: E402

COLUMNS = ["unit", "level", "rev_per_mw_x", "rev_per_mw_x0", "rev_rel", "cycles_x", "cycles_x0", "cycles_rel",
           "p_mw_x", "p_mw_x0", "e_mwh_x", "e_mwh_x0", "pass"]


def run(rows: dict) -> pd.DataFrame:
    """rows: resource_id -> (p_mw, e_mwh, revenue per MW, cycles). Zero capacity gives an all-zero row."""
    out = {}
    for rid, (p, e, rev_mw, cyc) in rows.items():
        out[rid] = {"revenue": float(p * rev_mw), "discharge_mwh": float(e * cyc), "e_mwh": float(e), "p_mw": float(p)}
    df = pd.DataFrame.from_dict(out, orient="index")
    df.index.name = "resource_id"
    return df


def meta_of(rows: dict) -> pd.DataFrame:
    """rows: resource_id -> (tech, status)."""
    df = pd.DataFrame.from_dict({k: {"tech": t, "status": s} for k, (t, s) in rows.items()}, orient="index")
    df.index.name = "resource_id"
    return df


def row(res: pd.DataFrame, unit: str) -> pd.Series:
    hit = res[res["unit"] == unit]
    assert len(hit) == 1, f"expected exactly one row for unit {unit!r}, got {len(hit)}: {list(res['unit'])}"
    return hit.iloc[0]


ZERO = (0.0, 0.0, 0.0, 0.0)
SWAP_META = {"batt4h_r1": ("battery_4h", "candidate"), "batt4h_r3": ("battery_4h", "candidate")}


# ---- the Gate 7 `_lcstor` pattern: zones swap, system totals near-equal ------------------------------------------

def swap_runs():
    x = run({"batt4h_r1": (100.0, 400.0, 50000.0, 300.0), "batt4h_r3": ZERO})
    x0 = run({"batt4h_r1": ZERO, "batt4h_r3": (101.0, 404.0, 50500.0, 297.0)})
    return x, x0


def test_lcstor_zone_swap_passes_by_tech():
    x, x0 = swap_runs()
    res = q19_by_tech(x, x0, meta_of(SWAP_META))
    assert len(res) == 1
    r = row(res, "battery_4h")
    assert r["level"] == "tech"
    assert bool(r["pass"]) is True
    assert r["p_mw_x"] == pytest.approx(100.0) and r["p_mw_x0"] == pytest.approx(101.0)
    assert r["e_mwh_x"] == pytest.approx(400.0) and r["e_mwh_x0"] == pytest.approx(404.0)
    assert r["rev_per_mw_x"] == pytest.approx(50000.0) and r["rev_per_mw_x0"] == pytest.approx(50500.0)
    assert r["cycles_x"] == pytest.approx(300.0) and r["cycles_x0"] == pytest.approx(297.0)
    assert r["rev_rel"] == pytest.approx(500.0 / 50500.0)
    assert r["cycles_rel"] == pytest.approx(3.0 / 297.0)


def test_same_swap_fails_when_judged_per_resource():
    """Contrast: the same numbers as existing units are judged per resource, and each one fails (one-run capacity)."""
    x, x0 = swap_runs()
    meta = meta_of({k: (t, "existing") for k, (t, _) in SWAP_META.items()})
    res = q19_by_tech(x, x0, meta)
    assert sorted(res["unit"]) == ["batt4h_r1", "batt4h_r3"]
    assert set(res["level"]) == {"resource"}
    assert not res["pass"].any()


def test_output_columns_and_bool_pass():
    x, x0 = swap_runs()
    res = q19_by_tech(x, x0, meta_of(SWAP_META))
    assert isinstance(res, pd.DataFrame)
    assert set(COLUMNS) <= set(res.columns), f"missing columns: {set(COLUMNS) - set(res.columns)}"
    assert res["pass"].dtype == bool


def test_tech_values_are_ratios_of_sums_not_means_of_ratios():
    """Revenue per MW = sum revenue / sum p_mw; cycles = sum discharge / sum e_mwh over the tech's zones."""
    x = run({"batt4h_r1": (100.0, 400.0, 30000.0, 100.0), "batt4h_r3": (25.0, 100.0, 130000.0, 300.0)})
    x0 = run({"batt4h_r1": (125.0, 500.0, 50000.0, 140.0), "batt4h_r3": ZERO})
    r = row(q19_by_tech(x, x0, meta_of(SWAP_META)), "battery_4h")
    assert r["rev_per_mw_x"] == pytest.approx(50000.0)   # (3.0e6 + 3.25e6) / 125; mean of ratios would be 80000
    assert r["cycles_x"] == pytest.approx(140.0)         # (40000 + 30000) / 500; mean of ratios would be 200
    assert r["rev_rel"] == pytest.approx(0.0, abs=1e-12)
    assert r["cycles_rel"] == pytest.approx(0.0, abs=1e-12)
    assert bool(r["pass"]) is True


# ---- real gaps fail --------------------------------------------------------------------------------------------

@pytest.mark.parametrize("rev_x", [56500.0, 44000.0])
def test_revenue_per_mw_gap_over_10pct_fails_by_tech(rev_x):
    x = run({"batt4h_r1": (100.0, 400.0, rev_x, 300.0), "batt4h_r3": ZERO})
    x0 = run({"batt4h_r1": ZERO, "batt4h_r3": (100.0, 400.0, 50000.0, 300.0)})
    r = row(q19_by_tech(x, x0, meta_of(SWAP_META)), "battery_4h")
    assert r["rev_rel"] == pytest.approx(abs(rev_x - 50000.0) / 50000.0)
    assert r["cycles_rel"] == pytest.approx(0.0, abs=1e-12)
    assert bool(r["pass"]) is False


@pytest.mark.parametrize("cyc_x", [340.0, 260.0])
def test_cycles_gap_over_10pct_fails_by_tech(cyc_x):
    x = run({"batt4h_r1": (100.0, 400.0, 50000.0, cyc_x), "batt4h_r3": ZERO})
    x0 = run({"batt4h_r1": ZERO, "batt4h_r3": (100.0, 400.0, 50000.0, 300.0)})
    r = row(q19_by_tech(x, x0, meta_of(SWAP_META)), "battery_4h")
    assert r["cycles_rel"] == pytest.approx(abs(cyc_x - 300.0) / 300.0)
    assert r["rev_rel"] == pytest.approx(0.0, abs=1e-12)
    assert bool(r["pass"]) is False


def test_no_revenue_floor_small_revenue_still_judged():
    """Gate 5b/7 reading: no revenue floor. A tiny revenue per MW with a 50 % gap still fails."""
    x = run({"batt4h_r1": (100.0, 400.0, 1.5, 300.0), "batt4h_r3": ZERO})
    x0 = run({"batt4h_r1": (100.0, 400.0, 1.0, 300.0), "batt4h_r3": ZERO})
    r = row(q19_by_tech(x, x0, meta_of(SWAP_META)), "battery_4h")
    assert r["rev_rel"] == pytest.approx(0.5)
    assert bool(r["pass"]) is False


# ---- the 10 % edge and the denominator ---------------------------------------------------------------------------

def test_exactly_10pct_passes_and_gap_is_relative_to_x0():
    """X = 72, X0 = 80 on both measures: |X - X0| / |X0| = 0.1 (passes); relative to X it would be 0.111 (fail)."""
    x = run({"batt4h_r1": (64.0, 256.0, 72.0, 72.0), "batt4h_r3": ZERO})
    x0 = run({"batt4h_r1": ZERO, "batt4h_r3": (64.0, 256.0, 80.0, 80.0)})
    r = row(q19_by_tech(x, x0, meta_of(SWAP_META)), "battery_4h")
    assert r["rev_rel"] == pytest.approx(0.1, abs=1e-12)
    assert r["cycles_rel"] == pytest.approx(0.1, abs=1e-12)
    assert bool(r["pass"]) is True


def test_gap_relative_to_x0_fails_when_x_is_larger():
    """X = 89, X0 = 80: 11.25 % relative to X0, so it fails."""
    x = run({"batt4h_r1": (64.0, 256.0, 89.0, 80.0), "batt4h_r3": ZERO})
    x0 = run({"batt4h_r1": (64.0, 256.0, 80.0, 80.0), "batt4h_r3": ZERO})
    r = row(q19_by_tech(x, x0, meta_of(SWAP_META)), "battery_4h")
    assert r["rev_rel"] == pytest.approx(9.0 / 80.0)
    assert bool(r["pass"]) is False


def test_just_inside_10pct_passes():
    x = run({"batt4h_r1": (100.0, 400.0, 54500.0, 273.0), "batt4h_r3": ZERO})
    x0 = run({"batt4h_r1": (100.0, 400.0, 50000.0, 300.0), "batt4h_r3": ZERO})
    r = row(q19_by_tech(x, x0, meta_of(SWAP_META)), "battery_4h")
    assert r["rev_rel"] == pytest.approx(0.09) and r["cycles_rel"] == pytest.approx(0.09)
    assert bool(r["pass"]) is True


# ---- existing storage stays per resource -------------------------------------------------------------------------

def test_existing_units_that_offset_are_not_netted():
    """Two existing units of one tech: +20 % and -20 % on both measures. Summed by tech they would match exactly."""
    meta = meta_of({"ps_a": ("pumped_hydro", "existing"), "ps_b": ("pumped_hydro", "existing"),
                    "ps_c": ("pumped_hydro", "existing")})
    x = run({"ps_a": (100.0, 800.0, 60000.0, 240.0), "ps_b": (100.0, 800.0, 40000.0, 160.0),
             "ps_c": (50.0, 400.0, 51000.0, 205.0)})
    x0 = run({"ps_a": (100.0, 800.0, 50000.0, 200.0), "ps_b": (100.0, 800.0, 50000.0, 200.0),
              "ps_c": (50.0, 400.0, 50000.0, 200.0)})
    res = q19_by_tech(x, x0, meta)
    assert sorted(res["unit"]) == ["ps_a", "ps_b", "ps_c"]
    assert "pumped_hydro" not in set(res["unit"])
    assert set(res["level"]) == {"resource"}
    a, b, c = row(res, "ps_a"), row(res, "ps_b"), row(res, "ps_c")
    assert a["rev_rel"] == pytest.approx(0.2) and a["cycles_rel"] == pytest.approx(0.2)
    assert b["rev_rel"] == pytest.approx(0.2) and b["cycles_rel"] == pytest.approx(0.2)
    assert bool(a["pass"]) is False and bool(b["pass"]) is False
    assert bool(c["pass"]) is True


def test_existing_and_candidate_of_same_tech_are_kept_apart():
    """Candidates are summed by tech; an existing unit of the same tech keeps its own row and is not mixed in."""
    meta = meta_of({**SWAP_META, "batt4h_old": ("battery_4h", "existing")})
    x, x0 = swap_runs()
    x = pd.concat([x, run({"batt4h_old": (20.0, 80.0, 70000.0, 300.0)})])
    x0 = pd.concat([x0, run({"batt4h_old": (20.0, 80.0, 50000.0, 300.0)})])
    res = q19_by_tech(x, x0, meta)
    assert len(res) == 2
    t, e = row(res, "battery_4h"), row(res, "batt4h_old")
    assert t["level"] == "tech" and e["level"] == "resource"
    assert t["p_mw_x"] == pytest.approx(100.0) and t["p_mw_x0"] == pytest.approx(101.0)   # existing 20 MW not included
    assert t["rev_per_mw_x"] == pytest.approx(50000.0)
    assert bool(t["pass"]) is True
    assert e["rev_rel"] == pytest.approx(0.4)
    assert bool(e["pass"]) is False


# ---- two candidate techs ------------------------------------------------------------------------------------------

def test_two_candidate_techs_judged_separately():
    """4 h passes, 8 h fails (+30 % revenue per MW). Pooled over both techs the gap would be under 10 %."""
    meta = meta_of({**SWAP_META, "batt8h_r1": ("battery_8h", "candidate"), "batt8h_r2": ("battery_8h", "candidate")})
    x = run({"batt4h_r1": (900.0, 3600.0, 50000.0, 300.0), "batt4h_r3": ZERO,
             "batt8h_r1": (50.0, 400.0, 78000.0, 200.0), "batt8h_r2": (50.0, 400.0, 78000.0, 200.0)})
    x0 = run({"batt4h_r1": ZERO, "batt4h_r3": (900.0, 3600.0, 50000.0, 300.0),
              "batt8h_r1": (100.0, 800.0, 60000.0, 200.0), "batt8h_r2": ZERO})
    res = q19_by_tech(x, x0, meta)
    assert sorted(res["unit"]) == ["battery_4h", "battery_8h"]
    assert set(res["level"]) == {"tech"}
    r4, r8 = row(res, "battery_4h"), row(res, "battery_8h")
    assert bool(r4["pass"]) is True
    assert r8["rev_per_mw_x"] == pytest.approx(78000.0) and r8["rev_per_mw_x0"] == pytest.approx(60000.0)
    assert r8["rev_rel"] == pytest.approx(0.3)
    assert r8["p_mw_x"] == pytest.approx(100.0) and r8["e_mwh_x"] == pytest.approx(800.0)
    assert bool(r8["pass"]) is False


# ---- built in one run only / in neither ---------------------------------------------------------------------------

@pytest.mark.parametrize("built_in", ["x", "x0"])
def test_candidate_tech_built_in_only_one_run_fails(built_in):
    meta = meta_of({**SWAP_META, "batt8h_r1": ("battery_8h", "candidate"), "batt8h_r2": ("battery_8h", "candidate")})
    built = {"batt8h_r1": (100.0, 800.0, 60000.0, 200.0), "batt8h_r2": ZERO}
    empty = {"batt8h_r1": ZERO, "batt8h_r2": ZERO}
    four = {"batt4h_r1": (100.0, 400.0, 50000.0, 300.0), "batt4h_r3": ZERO}
    x = run({**four, **(built if built_in == "x" else empty)})
    x0 = run({**four, **(built if built_in == "x0" else empty)})
    res = q19_by_tech(x, x0, meta)
    r8 = row(res, "battery_8h")
    assert r8["level"] == "tech"
    assert bool(r8["pass"]) is False
    assert r8["e_mwh_x"] == pytest.approx(800.0 if built_in == "x" else 0.0)
    assert r8["e_mwh_x0"] == pytest.approx(800.0 if built_in == "x0" else 0.0)
    assert bool(row(res, "battery_4h")["pass"]) is True


def test_candidate_tech_built_in_neither_run_is_left_out():
    meta = meta_of({**SWAP_META, "batt8h_r1": ("battery_8h", "candidate"), "batt8h_r2": ("battery_8h", "candidate")})
    x, x0 = swap_runs()
    none = run({"batt8h_r1": ZERO, "batt8h_r2": ZERO})
    res = q19_by_tech(pd.concat([x, none]), pd.concat([x0, none]), meta)
    assert list(res["unit"]) == ["battery_4h"]
    assert bool(res["pass"].all()) is True


def test_existing_unit_with_no_energy_capacity_in_both_runs_is_left_out():
    meta = meta_of({"ps_a": ("pumped_hydro", "existing"), "ps_gone": ("pumped_hydro", "existing")})
    x = run({"ps_a": (100.0, 800.0, 50000.0, 200.0), "ps_gone": ZERO})
    x0 = run({"ps_a": (100.0, 800.0, 50000.0, 200.0), "ps_gone": ZERO})
    res = q19_by_tech(x, x0, meta)
    assert list(res["unit"]) == ["ps_a"]
    assert bool(res["pass"].all()) is True


def test_nothing_built_anywhere_gives_no_rows():
    none = run({"batt4h_r1": ZERO, "batt4h_r3": ZERO})
    res = q19_by_tech(none, none.copy(), meta_of(SWAP_META))
    assert len(res) == 0
