"""G6-7c: tooling checks of the GenX cross-check scripts (reported-only native-TDR mode; no model feature is judged here)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[1]
N16 = REPO / "reports" / "genx-data" / "n16"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, REPO / "scripts" / "genx_crosscheck" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_part_b_comparison_is_committed():
    """Evidence Part B cites this file; a workflow re-run once deleted it."""
    assert (pd.read_csv(N16 / "comparison.csv")["status"] != "FAIL").all()


def test_summary_rerun_keeps_files_it_does_not_write(tmp_path):
    rep = tmp_path / "rep"
    (rep / "ours").mkdir(parents=True)
    (rep / "ours" / "stale.csv").write_text("x\n")
    (rep / "comparison.csv").write_text("metric\n")
    assert _load("summarize").main([str(tmp_path / "no_case"), str(tmp_path / "no_ours"), str(rep)]) == 0
    assert (rep / "comparison.csv").exists() and (rep / "summary.md").exists()
    assert not (rep / "ours" / "stale.csv").exists()


def test_tdr_summary_records_a_genx_failure(tmp_path):
    (tmp_path / "case").mkdir()
    assert _load("summarize_tdr").main([str(tmp_path / "case"), str(tmp_path / "rep")]) == 0
    assert "GenX produced no result" in (tmp_path / "rep" / "summary.md").read_text()
