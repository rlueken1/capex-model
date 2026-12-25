"""Verifier tests, G8-11-fix2: the C8-1 judge (scripts/g8/c81_judge.py) reads the health of `windows/pf` and
`windows/eval` and reports `my.regret_runs` (formulation 7.0.16 item 4; finding F8-11-A-4).

The run folders are real toy runs (T7f, perfect and myopic) laid out as the C8-1 artifacts are; faults are edits of the
written health.csv files, so the chain's own rows stay `pass` and only the judge's direct read can catch them."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from test_g8_3_foresight import MODES, REPO, Run, stage

J11 = "J11 PF and evaluation LP health"
LABEL = "c81.my.myopic"


@pytest.fixture(scope="module")
def artifacts(tmp_path_factory):
    root = tmp_path_factory.mktemp("g811f2")
    for mode in ("perfect", "myopic"):
        label = f"c81.my.{mode}"
        Run(stage("T7f", root / f"stage_{mode}", **MODES[mode]), root / "art" / label)
        (root / "art" / f"{label}.record.json").write_text(json.dumps({"returncode": 0, "peak_rss_mb": 100.0}))
    return root / "art"


def judge(artifacts: Path, tmp: Path, edit=None) -> dict:
    """{check: (verdict, detail)} of the myopic run, after `edit(run_dir)` on a copy of the artifacts."""
    art = tmp / "art"
    shutil.copytree(artifacts, art)
    if edit:
        edit(art / LABEL)
    out = tmp / "judge.json"
    # the other C8-1 labels are missing here, so the overall exit is 1; only the myopic verdicts are read
    subprocess.run([sys.executable, str(REPO / "scripts/g8/c81_judge.py"), str(art), "--part", "rts", "--json", str(out)],
                   capture_output=True, text=True, check=False)
    rows = json.loads(out.read_text())["tables"]["verdicts"]
    return {r["check"]: (r["verdict"], r["detail"]) for r in rows if r["run"] == LABEL}


def failed(v: dict) -> list[str]:
    return [k for k, (verdict, _) in v.items() if verdict == "FAIL"]


def _set_first_row_fail(sub: str):
    def edit(d: Path):
        f = d / sub / "health.csv"
        h = pd.read_csv(f, dtype=str, keep_default_na=False)
        h.loc[0, "status"] = "fail"
        h.to_csv(f, index=False)
    return edit


def test_clean_chain_passes(artifacts, tmp_path):
    v = judge(artifacts, tmp_path)
    assert failed(v) == [], v
    verdict, detail = v[J11]
    assert verdict == "PASS"
    assert "windows/pf: 0 fail" in detail and "windows/eval: 0 fail" in detail
    assert "my.regret_runs pass" in detail


@pytest.mark.parametrize("sub", ["windows/eval", "windows/pf"])
def test_fail_row_in_pf_or_eval_fails_the_run(artifacts, tmp_path, sub):
    v = judge(artifacts, tmp_path, _set_first_row_fail(sub))
    assert failed(v) == [J11], v
    assert f"{sub}: 1 fail" in v[J11][1]


def test_artifact_without_regret_runs_row_is_reported_not_failed(artifacts, tmp_path):
    def drop(d: Path):
        f = d / "health.csv"
        h = pd.read_csv(f, dtype=str, keep_default_na=False)
        h[h.check_id != "my.regret_runs"].to_csv(f, index=False)

    v = judge(artifacts, tmp_path, drop)
    assert failed(v) == [], v
    assert v[J11][0] == "PASS"
    assert "my.regret_runs absent (pre-amendment-2 artifact)" in v[J11][1]


# ---- J12: stranded value with its non-unique share (formulation 7.0.15 item 9); information only ----
J12 = "J12 stranded value (information)"


@pytest.fixture(scope="module")
def t8b(tmp_path_factory):
    """T8b myopic: G@2025 stranded 12.0 M$ (unique), Nw@2026 5.0 M$ (non-unique); first-vintage cost 18.0 M$."""
    root = tmp_path_factory.mktemp("g812j12")
    for mode in ("perfect", "myopic"):
        label = f"c81.my.{mode}"
        Run(stage("T8b", root / f"stage_{mode}", **MODES[mode]), root / "art" / label)
        (root / "art" / f"{label}.record.json").write_text(json.dumps({"returncode": 0, "peak_rss_mb": 100.0}))
    return root / "art"


def test_stranded_is_reported_with_non_unique_share(t8b, tmp_path):
    v = judge(t8b, tmp_path)
    assert failed(v) == [], v
    verdict, detail = v[J12]
    assert verdict == "n/a"
    assert "total stranded $ 17,000,000, of which non-unique $ 5,000,000 (29.4%)" in detail
    assert "2025: $ 12,000,000, of which non-unique $ 0 (0.0%)" in detail
    assert "2026: $ 5,000,000, of which non-unique $ 5,000,000 (100.0%)" in detail
    assert "First vintage 2025 stranded 66.67% of its cost $ 18,000,000" in detail
    assert "net (unclipped) $ -17,000,000" in detail


@pytest.mark.parametrize("gate8_names", [False, True], ids=["new_names", "gate8_names"])
def test_storage_flag_on_the_energy_row_covers_the_power_row(t8b, tmp_path, gate8_names):
    def edit(d: Path):
        f = d / "unrecovered.csv"
        s = pd.read_csv(f, dtype=str, keep_default_na=False)
        xe = s[s.resource_id == "G"].assign(column="xE", x="0", unrecovered_usd="", rent_note="non-unique")
        for c in ("net_usd", "cost_usd", "non_unique"):           # 7.0.17 item 2: blank on xE; the flag stands on xP
            if c in s:
                xe[c] = ""
        if "non_unique" in s:
            s.loc[s.resource_id == "G", "non_unique"] = "true"
        pd.concat([s, xe]).to_csv(f, index=False)
        if gate8_names:
            _to_gate8_names(d)

    assert "of which non-unique $ 17,000,000 (100.0%)" in judge(t8b, tmp_path, edit)[J12][1]


def test_missing_stranded_table_never_fails(t8b, tmp_path):
    v = judge(t8b, tmp_path, lambda d: (d / "unrecovered.csv").unlink())
    # 7.0.17 item 1 fixes no wording for the missing-table text: it may name either file
    assert v[J12] in (("n/a", "unrecovered.csv absent"), ("n/a", "stranded.csv absent"))
    assert J12 not in failed(v)


def _to_gate8_names(d: Path):
    """The stored Gate 8 artifact layout: `stranded.csv` / `stranded_usd`, none of the amendment 3 columns or files."""
    new = d / "unrecovered.csv"
    f = new if new.exists() else d / "stranded.csv"
    s = pd.read_csv(f, dtype=str, keep_default_na=False).rename(columns={"unrecovered_usd": "stranded_usd"})
    s = s.drop(columns=[c for c in ("net_usd", "cost_usd", "non_unique") if c in s])
    new.unlink(missing_ok=True)
    (d / "unrecovered_summary.csv").unlink(missing_ok=True)
    s.to_csv(d / "stranded.csv", index=False)


def _j12_numbers(v: dict):
    verdict, detail = v[J12]
    assert verdict == "n/a"
    assert "total stranded $ 17,000,000, of which non-unique $ 5,000,000 (29.4%)" in detail
    assert "First vintage 2025 stranded 66.67% of its cost $ 18,000,000" in detail
    assert "net (unclipped) $ -17,000,000" in detail


def test_gate8_artifact_with_old_names_is_still_read(t8b, tmp_path):
    v = judge(t8b, tmp_path, _to_gate8_names)
    assert failed(v) == [], v
    _j12_numbers(v)


def test_new_names_are_read(t8b, tmp_path):
    def check(d: Path):
        assert (d / "unrecovered.csv").exists() and not (d / "stranded.csv").exists()

    v = judge(t8b, tmp_path, check)
    assert failed(v) == [], v
    _j12_numbers(v)
