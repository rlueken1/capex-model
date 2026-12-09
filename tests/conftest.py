"""Fixtures for the verifier health tests (tests/test_health_*.py). See tests/healthlib.py for the helpers."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import pytest

from capex.audit.fingerprint import Fingerprint
from capex.audit.report import HealthReport
from capex.audit.solved import Solved
from capex.run import output_tables, run_case
from healthlib import CASES, TOYS, toy_spec, write_case


@dataclass
class Canon:
    name: str
    case_dir: Path
    out_dir: Path
    sv: Solved
    health: HealthReport
    fp: Fingerprint
    tables: dict


@pytest.fixture(scope="session")
def canon(tmp_path_factory):
    """canon("T1") (or a toy name from healthlib.TOYS) -> Canon with the Solved run, HealthReport, fingerprint and output tables (cached per session)."""
    cache: dict[str, Canon] = {}

    def get(name: str) -> Canon:
        if name not in cache:
            out = tmp_path_factory.mktemp(f"canon_{name}")
            case_dir = CASES / name if name not in TOYS else write_case(
                toy_spec(name), tmp_path_factory.mktemp(f"toy_{name}"), case_id=name)
            sv, health, fp = run_case(case_dir, out)
            cache[name] = Canon(name, case_dir, out, sv, health, fp, output_tables(sv, health))
        return cache[name]
    return get


# ---- Test tiers (DECISIONS 87; Gate 5b G5b-3 for `slow`). check_markers.py requires skip reasons to cite a Gate or DECISIONS number.
#   fast (unmarked): every session runs these locally (target <= ~4 min on the 2-core cloud workspace).
#   ci   (> ~10 s each): skipped locally; run on every push in GitHub CI (GitHub sets CI=true) or with CAPEX_RUN_CI=1.
#   slow (X(12) solves of the X-family, minutes each): never in a session; run in gate5b-expansion.yml part=slow (CAPEX_RUN_SLOW=1),
#        one job per case via CAPEX_SLOW_CASE=<case> (keeps slow tests with that exact parameter value). Smoke a new slow test
#        locally with CAPEX_RUN_SLOW=1 CAPEX_SLOW_N=4 (g5blib.x_switches then uses n=4; X(12) value pins may fail, as expected).
def pytest_configure(config):
    config.addinivalue_line("markers", "slow: > ~60 s; skipped unless CAPEX_RUN_SLOW=1 (Gate 5b, DECISIONS 87)")
    config.addinivalue_line("markers", "ci: ~10-60 s; skipped locally unless CI or CAPEX_RUN_CI is set (DECISIONS 87)")


def pytest_collection_modifyitems(config, items):
    import os
    run_slow = bool(os.environ.get("CAPEX_RUN_SLOW"))
    run_ci = bool(os.environ.get("CI") or os.environ.get("CAPEX_RUN_CI") or run_slow)
    slow_case = os.environ.get("CAPEX_SLOW_CASE", "").strip()
    skip_slow = pytest.mark.skip(reason="Gate 5b: slow test, set CAPEX_RUN_SLOW=1 to run (X(12) solves of the X-family)")
    skip_ci = pytest.mark.skip(reason="DECISIONS 87: ci-tier test (> ~10 s), runs in GitHub CI or with CAPEX_RUN_CI=1")
    skip_case = pytest.mark.skip(reason="DECISIONS 87: CAPEX_SLOW_CASE selects another case in this job")
    for item in items:
        if "slow" in item.keywords:
            if not run_slow:
                item.add_marker(skip_slow)
            elif slow_case:
                params = getattr(getattr(item, "callspec", None), "params", {}) or {}
                vals = [x for v in params.values() for x in (v if isinstance(v, (tuple, list)) else (v,))]
                if slow_case not in [x for x in vals if isinstance(x, str)]:
                    item.add_marker(skip_case)
        elif "ci" in item.keywords and not run_ci:
            item.add_marker(skip_ci)
