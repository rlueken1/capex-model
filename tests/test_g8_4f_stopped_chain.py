"""Verifier tests, G8-4f: the stopped foresight chain and the labels of fixed build columns (formulation F-0.9 7.0.11 items
2e, 6, 7, 8; 7.0.15 items 2, 3, 4e, 5, 8 with the builder findings F8-2a-1..3). Written from the spec only; the fix diff of
G8-4f was not read. Tests the code at 283c1f7 fails carry the strict xfail `G84F` (the builder removes the marker as the fix
lands; never edit an assertion to do so).

Fixture `T7q3` (a staged copy of `cases/T7q`, no new directory): years 2025, 2026, 2027, tail 1, rho = 0, flat 100 MW with
load factors 1.0 / 1.1 / 1.1; base (a = 100,050, MC 20, ELCC 0.9) and peaker (a = 50,000, MC 60, ELCC 0.8), n = L = 2,
unbounded in 2025 and 2026, X^max = 0 in 2027; PRM peaks 100 / 110 / 125 with IRM 0.15 -> Req = 115 / 126.5 / 143.75 MW UCAP.
Closed form under `myopic` (one-year windows, c^(j) = a):
  window 1 (2025): base 100, peaker 31.25 (UCAP 90 + 25 = 115), kappa = 62,500, Z_1 = 100*100,050 + 31.25*50,000 + 100*8760*20
                   = 29,087,500;
  window 2 (2026): both 2025 vintages alive and fixed (UCAP 115, cost 0); base 10 (energy: 40*8760 > 100,050 - 0.9*62,500) and
                   peaker 3.125 (UCAP 9 + 2.5 = 11.5), Z_2 = 10*100,050 + 3.125*50,000 + 110*8760*20 = 20,428,750;
  window 3 (2027): the 2025 vintages are dead, nothing can be built, UCAP = 11.5 < 143.75 -> deficit 132.25 MW: the chain stops
                   after TWO finished windows, so "one health row per check_id = worst finished window" is not vacuous.
Under `perfect` the case is feasible (the 2026 vintages are unbounded and alive in 2027): the stop is caused by myopia alone.

Interface assumptions: those of `tests/test_g8_3_foresight.py` (its `stage`, `Run`, `MODES`, `solver_hook` are reused).
"""
from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from test_g8_3_foresight import MODES, Run, expect, solver_hook, stage  # noqa: F401  (solver_hook is a fixture)

G84F = pytest.mark.xfail(strict=True, reason="G8-4f (Gate 8; fix item per DECISIONS 90)")
H = 8760.0
REQ = {2025: 115.0, 2026: 126.5, 2027: 143.75}
ELCC = {"base": 0.9, "peaker": 0.8}
ANN = {"base": 100_050.0, "peaker": 50_000.0}
Z_WIN = [100 * 100_050 + 31.25 * 50_000 + 100 * H * 20, 10 * 100_050 + 3.125 * 50_000 + 110 * H * 20]
DEFICIT = REQ[2027] - (0.9 * 10 + 0.8 * 3.125)
INT_COLS = ["window", "first_year", "last_year", "t_end", "n_fixed_cols", "n_free_cols", "rows", "cols", "nnz"]
CHAIN_TABLES = ("builds", "regret", "stranded", "unrecovered", "unrecovered_summary", "objective", "pv_cost_by_year", "capacity_by_year", "capacity_price", "rents",
                "dispatch", "zone_hourly", "flows", "storage", "unserved", "curtailment", "price_setter", "capacity")
KEPT = ("foresight_chain.csv", "health.csv", "health_report.md", "run.json", "assumptions.md", "conditioning.json",
        "periods_meta.json")
RANK = {"fail": 3, "warn": 2, "pass": 1}                       # worst status first; any other status (skipped, info) ranks last


def _three_years_stranded_in_2027(cd: Path, cfg: dict) -> None:
    cfg["switches"]["my.years"] = [2025, 2026, 2027]

    def add_year(d, col="year"):
        last = d[d[col] == 2026].copy()
        last[col] = 2027
        return pd.concat([d, last], ignore_index=True)

    def write(table, fn):
        f = cd / f"{table}.csv"
        fn(pd.read_csv(f, float_precision="round_trip")).to_csv(f, index=False)
        cfg["tables"][table]["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()

    write("resources", lambda d: d.assign(life_yr=2, tech_life_yr=2))
    write("candidate_by_vintage", lambda d: (lambda e: e.assign(
        xmax_mw=np.where(e.build_year == 2027, 0.0, e.xmax_mw.astype(float))))(add_year(d, "build_year")))
    for table in ("elcc", "existing_by_year", "load_by_year"):
        write(table, add_year)
    write("ra_requirement", lambda d: (lambda e: e.assign(peak_mw=np.where(e.year == 2027, 125, e.peak_mw)))(add_year(d)))


@pytest.fixture(scope="module")
def stopped(tmp_path_factory) -> Run:
    tmp = tmp_path_factory.mktemp("g84f_stopped")
    return Run(stage("T7q", tmp, edit=_three_years_stranded_in_2027, **MODES["myopic"]), tmp / "out", must_finish=False)


@pytest.fixture(scope="module")
def t8b(tmp_path_factory):
    cache: dict = {}

    def get(mode):
        if mode not in cache:
            tmp = tmp_path_factory.mktemp(f"g84f_T8b_{mode}")
            cache[mode] = Run(stage("T8b", tmp, **MODES[mode]), tmp / "out")
        return cache[mode]
    return get


def _text(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


# ================================================================ harness controls (pass today)
def test_control_fixture_is_feasible_under_perfect(tmp_path):
    """The case-level prm.precheck passes and perfect foresight meets every requirement: only the myopic chain strands 2027."""
    r = Run(stage("T7q", tmp_path, version=None, edit=_three_years_stranded_in_2027), tmp_path / "out")
    assert r.failing() == []
    b = r.builds()
    ucap_2027 = sum(ELCC[rid] * b.loc[(rid, 2026), "x"] for rid in ELCC)
    assert ucap_2027 >= REQ[2027] - 1e-6
    assert b.loc[("base", 2027), "x"] == 0 == b.loc[("peaker", 2027), "x"]


def test_control_closed_form_numbers():
    assert Z_WIN == [29_087_500.0, 20_428_750.0] and DEFICIT == pytest.approx(132.25, abs=1e-12)
    assert 40 * H > 100_050 - 0.9 * 62_500, "window 2: a base MW displaces peaker energy and earns kappa on 0.9 MW UCAP"
    assert 0.9 * 100 + 0.8 * 31.25 == REQ[2025] and 0.9 * 110 + 0.8 * 34.375 == pytest.approx(REQ[2026])


# ================================================================ 7.0.15 item 8: the stop itself
def test_stopped_chain_returns_without_raising(stopped):
    assert stopped.error is None, f"a stopped chain ends normally, it does not raise (7.0.15 item 8): {stopped.error!r}"


def test_stopped_two_windows_finished_with_the_closed_form(stopped):
    w1, w2 = stopped.builds("windows/w01"), stopped.builds("windows/w02")
    for (key, q) in {("base", 2025): 100.0, ("peaker", 2025): 31.25}.items():
        assert w1.loc[key, "x"] == pytest.approx(q, rel=1e-9), key
        assert w2.loc[key, "x"] == w1.loc[key, "x"], f"{key}: x-hat carried bitwise into window 2"
    for (key, q) in {("base", 2026): 10.0, ("peaker", 2026): 3.125}.items():
        assert w2.loc[key, "x"] == pytest.approx(q, rel=1e-9), key
    cp = stopped.csv("capacity_price", "windows/w02").set_index("year")
    assert cp.loc[2026, "kappa_mw_yr"] == pytest.approx(62_500, rel=1e-6)
    assert set(cp.loc[2026, "setter_ids"].split(";")) == {"base@2026", "peaker@2026"}, "fixed columns never set kappa (item 6)"
    for sub in ("windows/w01", "windows/w02"):
        assert stopped.failing(sub) == [], f"{sub}: a finished window passes its own audit"


def test_stopped_window_feasible_row(stopped):
    h = stopped.health()
    row = h[h.check_id == "my.window_feasible"]
    assert len(row) == 1
    row = row.iloc[0]
    w2 = stopped.builds("windows/w02")
    own = REQ[2027] - sum(ELCC[rid] * w2.loc[(rid, 2026), "x"] for rid in ELCC)
    assert row["status"] == "fail" and row["family"] == "my"
    assert float(row["value"]) == pytest.approx(own, abs=1e-6) and own == pytest.approx(DEFICIT, abs=1e-6), "deficit MW UCAP"
    detail = str(row["detail"])
    assert re.search(r"(w0?3|window 3)\b", detail) and "2027" in detail and "132.2" in detail, f"window, year, deficit: {detail!r}"


def test_stopped_run_json_status_health_and_windows(stopped):
    rj = stopped.run_json()
    assert rj["health"] == "fail"
    assert rj["status"] == "stopped: my.window_feasible, window 3"
    assert [w["window"] for w in rj["windows"]] == [1, 2], "one record per solved window (7.0.15 item 5)"
    assert [w["years"] for w in rj["windows"]] == [[2025], [2026]] == [w["decided"] for w in rj["windows"]]
    for w, z in zip(rj["windows"], Z_WIN):
        assert w["z_window_usd"] == pytest.approx(z, rel=1e-9) and w["health"] == "pass"
        assert set(w) >= {"rows", "cols", "nnz", "status", "solve_time_s", "stage_s", "iterations"}
    fps = rj["window_fingerprints"]
    assert len(fps) == 2 and len(set(fps)) == 2 and all(re.fullmatch(r"[0-9a-f]{64}", f) for f in fps)
    assert re.fullmatch(r"[0-9a-f]{64}", rj["input_fingerprint"])


def test_stopped_outputs_kept_and_no_chain_table(stopped):
    out = stopped.out
    missing = [f for f in KEPT if not (out / f).exists()]
    assert not missing, f"kept at the top level (7.0.15 item 8): {missing}"
    assert sorted(p.name for p in (out / "windows").iterdir()) == ["w01", "w02"], "LP_3 is not built; no PF, no evaluation LP"
    for sub in ("w01", "w02"):
        for f in ("builds.csv", "health.csv", "run.json", "objective.csv", "zone_hourly.csv", "capacity_price.csv"):
            assert (out / "windows" / sub / f).exists(), f"windows/{sub}/{f}: finished windows are complete"
    written = [t for t in CHAIN_TABLES if (out / f"{t}.csv").exists()]
    assert not written, f"a partial chain is not a result: no chain table at the top level, found {written}"
    extra = sorted(p.name for p in out.glob("*.csv") if p.name not in ("foresight_chain.csv", "health.csv"))
    assert not extra, f"top-level tables of a stopped chain are foresight_chain.csv and health.csv only: {extra}"


def test_stopped_chain_solves_the_finished_windows_only(tmp_path, solver_hook):
    snaps = solver_hook()
    r = Run(stage("T7q", tmp_path, edit=_three_years_stranded_in_2027, **MODES["myopic"]), tmp_path / "out", must_finish=False)
    assert r.error is None
    assert [s.years for s in snaps] == [[2025], [2026]], "two window LPs; LP_3, the PF LP and the evaluation LP are never solved"


# ================================================================ F8-2a-1: one health row per check_id = worst finished window
def _worst(per_window: dict) -> tuple[str, float, set]:
    """per_window {wNN: (status, value)} -> (worst status, largest value among the worst-status windows, windows attaining it)."""
    top = max(RANK.get(s, 0) for s, _v in per_window.values())
    cand = {w: (s, v) for w, (s, v) in per_window.items() if RANK.get(s, 0) == top}
    vals = [v for _s, v in cand.values() if not math.isnan(v)]
    vmax = max(vals) if vals else math.nan
    hit = {w for w, (_s, v) in cand.items() if (math.isnan(vmax) and math.isnan(v)) or v == vmax}
    return next(iter(cand.values()))[0], vmax, hit


def _health_text(r: Run, sub: str = "") -> pd.DataFrame:
    return _text(r.out / sub / "health.csv")


def _num(s: str) -> float:
    return float(s) if s != "" else math.nan


def _window_rows(r: Run, subs) -> dict:
    out: dict = {}
    for sub in subs:
        h = _health_text(r, f"windows/{sub}")
        assert not h.check_id.duplicated().any(), f"{sub}: a window writes one row per check_id"
        for cid, s, v in zip(h.check_id, h.status, h.value):
            out.setdefault(cid, {})[sub] = (s, _num(v))
    return out


def _assert_worst_window_rows(r: Run, subs, own_rows: set) -> None:
    top = _health_text(r)
    per = _window_rows(r, subs)
    dup = sorted(top.check_id[top.check_id.duplicated()].unique())
    assert not dup, f"one health.csv row per check_id (7.0.15 items 4e, 8; F8-2a-1); repeated: {dup[:6]} ({len(dup)} ids)"
    ids = set(top.check_id)
    assert set(per) <= ids, f"window checks missing at the top level: {sorted(set(per) - ids)}"
    assert ids - set(per) <= own_rows, f"unexpected top-level rows: {sorted(ids - set(per) - own_rows)}"
    top = top.set_index("check_id")
    bad = []
    for cid, pw in per.items():
        status, vmax, hit = _worst(pw)
        row = top.loc[cid]
        v = _num(row["value"])
        m = re.search(r"; worst window (w\d\d)$", row["detail"])
        ok = (row["status"] == status and (v == vmax or (math.isnan(v) and math.isnan(vmax))) and m is not None and m.group(1) in hit)
        if not ok:
            bad.append((cid, row["status"], row["value"], row["detail"][-24:], status, vmax, sorted(hit)))
    assert not bad, f"row = worst window (worst status, then largest value; detail ends '; worst window wNN'): {bad[:5]}"


def test_control_stopped_fixture_separates_the_windows(stopped):
    """Vacuity guard for F8-2a-1: some checks have their largest value in w01 and some in w02 (strictly)."""
    per = _window_rows(stopped, ("w01", "w02"))
    lead = {cid: _worst(pw)[2] for cid, pw in per.items()}
    assert any(v == {"w01"} for v in lead.values()) and any(v == {"w02"} for v in lead.values()), lead
    assert all(set(pw) == {"w01", "w02"} for pw in per.values())


def test_stopped_health_has_one_row_per_check_id(stopped):
    h = stopped.health()
    counts = h.check_id.value_counts()
    assert (counts == 1).all(), f"F8-2a-1: {int((counts > 1).sum())} check_ids have more than one row"
    assert stopped.status("my.window_feasible") == "fail"
    assert stopped.failing() == ["my.window_feasible"], "the finished windows pass; the stop is the only failing row"


def test_stopped_health_rows_are_the_worst_finished_window(stopped):
    _assert_worst_window_rows(stopped, ("w01", "w02"),
                              own_rows={"my.window_feasible", "my.chain", "my.regret_sign", "my.fingerprint"})


def test_finished_chain_health_rows_are_the_worst_window(t8b):
    """Regression guard for the same rule on a finished chain (7.0.15 item 4e): the fix must not change it."""
    r = t8b("myopic")
    _assert_worst_window_rows(r, ("w01", "w02", "w03"), own_rows={"my.window_feasible", "my.chain", "my.regret_sign", "my.fingerprint", "my.regret_runs"})
    assert r.failing() == []


# ================================================================ F8-2a-2: stopped foresight_chain.csv
def test_stopped_foresight_chain_rows(stopped):
    c = stopped.chain()
    assert c["window"].astype(float).tolist() == [1, 2, 3], "finished windows, then a last row for the window that stopped"
    assert c["status"].tolist()[2] == "infeasible: prm 2027"
    assert not c["status"].iloc[:2].str.startswith("infeasible").any()
    assert c["z_window_usd"].iloc[:2].astype(float).tolist() == pytest.approx(Z_WIN, rel=1e-9)
    assert (c["z_chain_term_usd"] == "").all(), "no chain total exists: z_chain_term_usd is blank in every row"
    blank = [col for col in ("rows", "cols", "nnz", "z_window_usd") if c[col].iloc[2] != ""]
    assert not blank, f"LP_3 is not built: its LP columns are blank, found values in {blank}"
    assert c["decided_vintages"].iloc[:2].tolist() == ["2025", "2026"] and c["fixed_vintages"].iloc[:2].tolist() == ["", "2025"]
    assert c["eoh"].iloc[:2].tolist() == ["truncate", "truncate"]


def test_stopped_foresight_chain_integer_columns_are_integers(stopped):
    c = stopped.chain()
    bad = {col: c[col].tolist() for col in INT_COLS if not c[col].map(lambda s: s == "" or re.fullmatch(r"-?\d+", s) is not None).all()}
    assert not bad, f"F8-2a-2: integer columns are written as integers, blank where unknown: {bad}"
    rj = stopped.run_json()
    want = {"window": ["1", "2"], "first_year": ["2025", "2026"], "last_year": ["2025", "2026"], "t_end": ["2025", "2026"],
            "n_fixed_cols": ["0", "2"], "n_free_cols": ["2", "2"],
            **{k: [str(w[k]) for w in rj["windows"]] for k in ("rows", "cols", "nnz")}}
    got = {col: c[col].iloc[:2].tolist() for col in want}
    assert got == want
    assert c["window"].iloc[2] == "3"


def test_finished_chain_integer_columns_are_integers(t8b):
    """The same columns on a finished chain (no blank row): regression guard for the fix."""
    c = t8b("myopic").chain()
    for col in INT_COLS:
        assert c[col].map(lambda s: re.fullmatch(r"\d+", s) is not None).all(), (col, c[col].tolist())
    assert c["n_fixed_cols"].tolist() == ["0", "2", "3"] and c["n_free_cols"].tolist() == ["3", "3", "3"]


# ================================================================ F8-2a-3: stopped run.json has no total
def test_stopped_run_json_total_is_null(stopped):
    rj = stopped.run_json()
    assert "z_total_usd_yr" in rj, "the key stays; its value is null"
    assert rj["z_total_usd_yr"] is None, f"F8-2a-3: no chain total exists, got {rj['z_total_usd_yr']!r} (Z_2 = {Z_WIN[1]})"


def test_finished_chain_run_json_total_is_the_chain_total(t8b):
    r, e = t8b("myopic"), expect("T8b", "myopic")
    assert r.run_json()["z_total_usd_yr"] is not None
    assert r.total("z_chain_pv_usd") == pytest.approx(e["z_chain"], rel=1e-9)


# ================================================================ 7.0.15 items 2-3: fixed columns in windows/wNN/builds.csv
def _fixed_rows_ok(r: Run, sub: str, win_years: list, want: dict, omega: dict, ann: dict) -> list[str]:
    """want {(resource, vintage): (x-hat, status)} = exactly the fixed (earlier-vintage) rows of the window."""
    b = r.csv("builds", f"windows/{sub}")
    cert = r.csv("build_cert", f"windows/{sub}").set_index(["resource_id", "vintage"])
    early = b[b.vintage < min(win_years)].set_index(["resource_id", "vintage"])
    out = []
    if set(early.index) != set(want):
        out.append(f"{sub}: fixed rows {sorted(early.index)} != {sorted(want)} (item 2: per resource and vintage, alive in W_j)")
    free = b[b.vintage >= min(win_years)]
    if sorted(free.vintage.unique()) != win_years or len(free) != b.resource_id.nunique() * len(win_years):
        out.append(f"{sub}: free vintages are the full resource x W_j block")
    for key, (xhat, status) in want.items():
        if key not in early.index:
            continue
        row = early.loc[key]
        checks = {"x": row["x"] == pytest.approx(xhat, rel=1e-9, abs=1e-9), "x_max = x": row["x_max"] == row["x"],
                  "c_pv_usd = 0": row["c_pv_usd"] == 0, "pva = 0": row["pva"] == 0,
                  "omega_life": row["omega_life"] == pytest.approx(omega[key], rel=1e-12),
                  "ann_usd": row["ann_usd"] == pytest.approx(ann[key[0]], rel=1e-12),
                  f"status {status}": row["status"] == status,
                  "no zero-profit condition": pd.isna(row["zero_profit_gap_rel"]) or row["zero_profit_gap_rel"] == 0,
                  "cert c_data = 0": cert.loc[key, "c_data"] == 0, "cert x_max = x": cert.loc[key, "x_max"] == cert.loc[key, "x"]}
        out += [f"{sub} {key}: {name} (row: {row.to_dict()})" for name, ok in checks.items() if not ok]
    return out


def test_stopped_w02_fixed_columns(stopped):
    """Both 2025 vintages are fixed at x-hat > 0 and earn rent in 2026 (R + eps kappa = a > 0): `at_max`."""
    w1 = stopped.builds("windows/w01")
    want = {(rid, 2025): (w1.loc[(rid, 2025), "x"], "at_max") for rid in ELCC}
    errs = _fixed_rows_ok(stopped, "w02", [2026], want, {k: 1.0 for k in want}, ANN)
    assert not errs, errs
    b = stopped.builds("windows/w02")
    for rid in ELCC:
        assert b.loc[(rid, 2025), "x"] == w1.loc[(rid, 2025), "x"] == b.loc[(rid, 2025), "x_max"], "bitwise x-hat"
        assert b.loc[(rid, 2026), "status"] == "interior" and np.isinf(b.loc[(rid, 2026), "x_max"])
        assert b.loc[(rid, 2026), "c_pv_usd"] == pytest.approx(ANN[rid], rel=1e-12) and b.loc[(rid, 2026), "pva"] == 1.0
    assert not (stopped.builds("windows/w01").reset_index().vintage < 2025).any()


T8B_ANN = {"G": 60_000.0, "T": 80_000.0, "Nw": 50_000.0}
T8B_FIXED = [
    # mode, window, W_j, {(resource, vintage): (x-hat, status)}, {(resource, vintage): Omega^(j)}
    ("myopic", "w02", [2026], {("G", 2025): (100.0, "at_zero"), ("Nw", 2025): (0.0, "at_max")},
     {("G", 2025): 1.0, ("Nw", 2025): 1.0}),
    ("myopic", "w03", [2027], {("G", 2025): (100.0, "at_zero"), ("G", 2026): (0.0, "at_zero"), ("Nw", 2026): (100.0, "at_zero")},
     {("G", 2025): 1.0, ("G", 2026): 1.0, ("Nw", 2026): 1.0}),
    ("rolling2", "w02", [2026, 2027], {("G", 2025): (0.0, "at_zero"), ("Nw", 2025): (0.0, "at_max")},
     {("G", 2025): 2.0, ("Nw", 2025): 1.0}),
]


@pytest.mark.parametrize("mode, sub, years, want, omega", T8B_FIXED, ids=[f"{m}-{s}" for m, s, *_ in T8B_FIXED])
def test_t8b_fixed_columns_in_window_builds(t8b, mode, sub, years, want, omega):
    """T8b (7.0.15 item 2 lists the columns). Status by R_eff > 0 (item 3), whatever x-hat is: G@2025 at 100 MW is idle in
    2026-2027 (price 0, rent 0) -> `at_zero`; Nw@2025 fixed at 0 with the window's Nw rent 50,000 > 0 -> `at_max`;
    window 3 of myopic returns the zero-price vertex (rent 0 for every resource) -> `at_zero`. T@2025 (L = 1) has no row."""
    r = t8b(mode)
    errs = _fixed_rows_ok(r, sub, years, want, omega, T8B_ANN)
    assert not errs, errs
    b = r.csv("builds", f"windows/{sub}")
    early = b[b.vintage < min(years)]
    assert not (early.status == "interior").any(), "a fixed column is never `interior`"
    assert not ((early.resource_id == "T")).any(), "T@2025 is dead in every window year: no column, no row"
    rent_pos = early.pv_rent_usd > 0
    assert (early.status[rent_pos] == "at_max").all() and (early.status[~rent_pos] == "at_zero").all()


def test_t8b_window_objective_excludes_sunk_cost(t8b):
    """7.0.15 item 3: Z_j holds the free vintages at c^(j) and the operating cost of W_j only."""
    r, e = t8b("myopic"), expect("T8b", "myopic")
    z = r.chain()["z_window_usd"].astype(float).tolist()
    assert z == pytest.approx(e["z_win"], rel=1e-9, abs=1e-6)
    for sub, zj in zip(("w01", "w02", "w03"), z):
        b = r.csv("builds", f"windows/{sub}")
        assert float((b.x * b.c_pv_usd).sum()) <= zj + 1e-6, "build cost in the window objective is the free columns' only"
