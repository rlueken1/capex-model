"""Fixtures for tests/gate5b (G5b-3). Solves are cached per session: a toy is solved once however many tests read it."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g5blib as g  # noqa: E402


@pytest.fixture(scope="session")
def solved():
    """solved("T5b_screen") -> Solved of cases/<name> (cached)."""
    cache = {}

    def get(name):
        if name not in cache:
            cache[name] = g.solve(g.CASES / name)
        return cache[name]
    return get


@pytest.fixture(scope="session")
def staged_solve(tmp_path_factory):
    """staged_solve(case, key, **stage_kwargs) -> (Solved, case_dir); cached on (case, key)."""
    cache = {}

    def get(case, key, **kw):
        if (case, key) not in cache:
            d = g.stage(case, tmp_path_factory.mktemp(f"{case}_{key}"), name=f"{case}_{key}", **kw)
            cache[(case, key)] = (g.solve(d), d)
        return cache[(case, key)]
    return get
