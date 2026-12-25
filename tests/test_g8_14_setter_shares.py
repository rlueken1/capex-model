"""Verifier tests, Gate 8 follow-up 14: `scripts/g8/setter_shares.py` on toy multi-year runs.

Hand counts over the 72 h of the one period (equal weights): T7h -- 2025 wind marginal in 72 h; 2026 gas marginal 26 h,
storage charging 23 h, discharging 23 h. T8b (rolling chain) -- capacity rent 1 h (2025), 28 h (2026), 0 h (2027), the
rest ties at a bound."""
from __future__ import annotations

import csv
import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("setter_shares", REPO / "scripts" / "g8" / "setter_shares.py")
ss = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ss)


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    from capex.run import run_case
    out = {}
    for name in ("T7h", "T8b"):
        out[name] = tmp_path_factory.mktemp("g814") / name
        run_case(REPO / "cases" / name, out[name])
    return out


def load(path: Path):
    with (path / ss.NAME).open(newline="") as f:
        return ss.shares(list(csv.DictReader(f)))


def check(table, expected):
    """expected: {year: {column: hours out of 72}}; the zone row and the system row (one zone) both match."""
    assert set(table) == {(y, z) for y in expected for z in ("A", "system")}
    for (year, _), got in table.items():
        assert sum(got.values()) == pytest.approx(1.0, abs=1e-9)
        assert dict(got) == pytest.approx({c: h / 72 for c, h in expected[year].items()}, abs=1e-9)


def test_t7h_hand_count(runs):
    by_class, by_tech, hours, problems = load(runs["T7h"])
    assert problems == []
    check(by_class, {"2025": {"MARGINAL_UNIT": 72}, "2026": {"MARGINAL_UNIT": 26, "STORAGE_CH": 23, "STORAGE_DIS": 23}})
    check(by_tech, {"2025": {"wind": 72}, "2026": {"gas": 26, "sto/storage": 46}})
    assert hours[("2025", "A")] == pytest.approx(8784.0) and hours[("2026", "A")] == pytest.approx(8784.0)


def test_t8b_chain_hand_count_and_every_window(runs, capsys):
    by_class, by_tech, hours, problems = load(runs["T8b"])
    assert problems == []
    check(by_class, {"2025": {"CAPACITY_RENT": 1, "TIE_AT_BOUND": 71}, "2026": {"CAPACITY_RENT": 28, "TIE_AT_BOUND": 44},
                     "2027": {"TIE_AT_BOUND": 72}})
    check(by_tech, {"2025": {"T": 72}, "2026": {"Nw": 72}, "2027": {"Nw": 72}})
    assert all(h == pytest.approx(8760.0) for h in hours.values())
    assert ss.main([str(runs["T8b"])]) == 0
    text = capsys.readouterr().out
    for label in ("### T8b\n", "### T8b/windows/w01\n", "### T8b/windows/w02\n", "### T8b/windows/pf\n"):
        assert label in text
    assert "UNEXPLAINED" in text and "PASS" in text


def _write(folder: Path, rows: list[tuple]) -> None:
    head = "zone,tech,fuel,class,weighted_hours,share_weighted_hours,year\n"
    (folder / ss.NAME).write_text(head + "".join(",".join(map(str, r)) + "\n" for r in rows))


def test_system_row_is_weighted_by_hours_and_unexplained_is_shown(tmp_path):
    _write(tmp_path, [("A", "gas", "NG", "MARGINAL_UNIT", 60, 0.6, 2025), ("A", "none", "none", "UNEXPLAINED", 40, 0.4, 2025),
                      ("B", "gas", "NG", "MARGINAL_UNIT", 300, 1.0, 2025)])
    by_class, by_tech, _, problems = load(tmp_path)
    assert problems == []
    assert by_class[("2025", "system")] == pytest.approx({"MARGINAL_UNIT": 0.9, "UNEXPLAINED": 0.1})
    assert by_tech[("2025", "system")] == pytest.approx({"gas/NG": 0.9, "none": 0.1})
    assert ss.main([str(tmp_path)]) == 0        # UNEXPLAINED is reported, not judged here (judge J2 does that)


@pytest.mark.parametrize("share", ["0.5", "nan"])
def test_share_row_not_summing_to_one_exits_1(tmp_path, share):
    _write(tmp_path, [("A", "gas", "NG", "MARGINAL_UNIT", 100, share, 2025)])
    assert ss.main([str(tmp_path)]) == 1


def test_no_table_found_is_not_a_silent_pass(tmp_path):
    assert ss.main([str(tmp_path)]) == 2
