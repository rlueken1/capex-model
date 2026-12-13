"""G6-4 tooling: scripts/gate5b/assemble_roots.py --k selects ts.shoulder run folders (labels `<part>.<case>.<tag>.k<k>`)
plus the k-independent X0/X0r folders; k = 0 keeps the Gate 5b 3-part behaviour."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "gate5b" / "assemble_roots.py"


def _mk(src: Path, name: str) -> None:
    d = src / name
    d.mkdir(parents=True)
    (d / "run.json").write_text("{}")


def _run(dest: Path, src: Path, k: int | None) -> int:
    args = [sys.executable, "-I", str(SCRIPT)] + (["--k", str(k)] if k is not None else []) + [str(dest), str(src)]
    return subprocess.run(args, capture_output=True, text=True).returncode


def _tree(dest: Path) -> set[str]:
    return {f"{p.parent.name}/{p.name}" for p in dest.glob("*/*")}


def test_k_selects_suffix_and_shared_x0(tmp_path):
    src = tmp_path / "src"
    for n in ("x0.c.X0", "x0.c.X0r", "xn.c.X12", "fy.c.FY12", "xn.c.X12.k2", "fy.c.FY12.k2", "fy.c.X12.k2", "xn.c.X12.k4"):
        _mk(src, n)
    assert _run(tmp_path / "k2", src, 2) == 0
    assert _tree(tmp_path / "k2") == {"c/X0", "c/X0r", "c/X12", "c/FY12"}
    assert (tmp_path / "k2" / "c" / "X12").resolve().name in ("xn.c.X12.k2", "fy.c.X12.k2")
    assert (tmp_path / "k2" / "c" / "FY12").resolve().name == "fy.c.FY12.k2"


def test_k0_and_default_ignore_suffixed(tmp_path):
    src = tmp_path / "src"
    for n in ("x0.c.X0", "xn.c.X12", "xn.c.X12.k2"):
        _mk(src, n)
    for k, d in ((None, "dflt"), (0, "k0")):
        assert _run(tmp_path / d, src, k) == 0
        assert _tree(tmp_path / d) == {"c/X0", "c/X12"}
        assert (tmp_path / d / "c" / "X12").resolve().name == "xn.c.X12"
