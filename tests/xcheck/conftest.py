"""Fixtures for tests/xcheck (G5b-3)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "gate5b"))

import pytest  # noqa: E402

import g5blib as g  # noqa: E402


@pytest.fixture(scope="session")
def solved():
    cache = {}

    def get(name):
        if name not in cache:
            cache[name] = g.solve(g.CASES / name)
        return cache[name]
    return get


@pytest.fixture(scope="session")
def staged_solve(tmp_path_factory):
    cache = {}

    def get(case, key, **kw):
        if (case, key) not in cache:
            d = g.stage(case, tmp_path_factory.mktemp(f"{case}_{key}"), name=f"{case}_{key}", **kw)
            cache[(case, key)] = (g.solve(d), d)
        return cache[(case, key)]
    return get
