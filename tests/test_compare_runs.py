"""Verifier test of scripts/compare_runs.py compare_exact under formulation 8.10a (no solver)."""
from __future__ import annotations

import importlib.util
import json
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GOLD = REPO / "tests" / "golden" / "gate2" / "T1"
_spec = importlib.util.spec_from_file_location("compare_runs", REPO / "scripts" / "compare_runs.py")
cr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cr)


def _tree(root: Path, name: str) -> Path:
    d = root / name
    shutil.copytree(GOLD, d)
    (d / "components.json").unlink()
    (d / "run.json").write_text(json.dumps({"fingerprint": "abc"}))
    return d


def _sub_sd(path: Path, value: bytes) -> None:
    """Replace the value field of the strong_duality row (independent of the literal stored in the golden)."""
    pat = (rb"(?m)^(strong_duality,strong_duality,pass,)[^,]*" if path.suffix == ".csv"
           else rb"(?m)^(\| strong_duality \| pass \| )[^|]*?(?= \|)")
    old = path.read_bytes()
    new, n = re.subn(pat, lambda m: m.group(1) + value, old)
    assert n == 1 and new != old
    path.write_bytes(new)


def test_compare_exact_accepts_health_noise_rejects_flip(tmp_path):
    a, b = _tree(tmp_path, "a"), _tree(tmp_path, "b")
    assert cr.compare_exact(a, b) == []
    _sub_sd(b / "health.csv", b"1.7405024881444741e-16")
    _sub_sd(b / "health_report.md", b"1.7405e-16")
    assert cr.compare_exact(a, b) == []
    (b / "health.csv").write_bytes((b / "health.csv").read_bytes().replace(b"strong_duality,strong_duality,pass", b"strong_duality,strong_duality,warn"))
    assert any("health.csv" in p for p in cr.compare_exact(a, b))


def test_compare_exact_rejects_value_and_other_file_changes(tmp_path):
    a, b = _tree(tmp_path, "a"), _tree(tmp_path, "b")
    _sub_sd(b / "health.csv", b"1e-09")
    assert any("health.csv" in p for p in cr.compare_exact(a, b))
    b2 = _tree(tmp_path, "b2")
    d = (b2 / "dispatch.csv").read_bytes()
    (b2 / "dispatch.csv").write_bytes(d.replace(b"0", b"1", 1))
    assert cr.compare_exact(a, b2) == ["dispatch.csv differs"]
