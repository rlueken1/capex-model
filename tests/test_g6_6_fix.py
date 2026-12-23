"""Verifier tests for G6-6 (F-0.7 amendment 2 `congestion_rent` scale; C6-8 P5 values in the slow-run artefact), from the spec only.

Spec: formulation 7.4a.6 row `congestion_rent` and "F-0.7 amendment 2" (DECISIONS 99): residual per rent component-hour
C,p,t = |sum_{n in C} pi(-inj) - sum_{l in C} mu f| / max(1, sum_{n in C}|pi inj|, sum_{l in C}|mu f|); max over (C,p,t)
(components must not cancel); pass <= congestion_rent_rel = 1e-7.
Constructed arrays on the pjm5 islands grid: island 1 = {A,B,E} (node idx 0,1,4; links ab=0, ae=1), island 2 = {C,D}
(node idx 2,3; link cd=2). Arrays are (nodes, 1, T) and (links, 1, T).
"""
from __future__ import annotations

import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from healthlib import T
from test_g3_fix3 import ISLANDS, islands  # noqa: F401  (module fixture)
from test_pjm5bus import LETTERS, make_pjm5

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def g():
    from capex.audit.network import grid
    from capex.data import load_case
    with tempfile.TemporaryDirectory() as d:
        cd = make_pjm5(Path(d), drop_links=("ad", "bc", "de"),
                       switches={"tx.model": "dcpf", "tx.ref_bus": ["A", "C"]})
        case = load_case(cd)
    return grid(case)


def _arr():
    return np.zeros((5, 1, T)), np.zeros((5, 1, T)), np.zeros((3, 1, T)), np.zeros((3, 1, T))


def _res(g, pi, inj, mu, f):
    from capex.audit.network import _rent_residual
    return _rent_residual(g, pi, inj, mu, f)


def test_uncongested_cancelling_terms_roundoff_passes(g):
    """(a) mu = 0; pi*inj terms +-3e5 $/h cancel to 4e-7 (round-off sized): old scale max(1,|sum mu f|)=1 gives ~4e-7."""
    pi, inj, mu, f = _arr()
    pi[0, 0, 0], inj[0, 0, 0] = 1000.0, 300.0       # A: pi*inj = +3e5
    pi[1, 0, 0], inj[1, 0, 0] = 1000.0, -300.0      # B: -3e5
    pi[4, 0, 0], inj[4, 0, 0] = 1.0, 4e-7           # E: +4e-7 -> sum pi inj = 4e-7, gross 6e5 + 4e-7
    r = _res(g, pi, inj, mu, f)
    assert r <= 1e-7
    assert r == pytest.approx(4e-7 / (6e5 + 4e-7), rel=1e-6)


def test_genuine_violation_one_percent_still_fails(g):
    """(b) lhs = 0 (pi inj gross 2000), rhs = mu f = 20: |0-20| / max(1, 2000, 20) = 0.01."""
    pi, inj, mu, f = _arr()
    pi[0, 0, 5], inj[0, 0, 5] = 10.0, -100.0        # lhs term pi(-inj) = +1000
    pi[1, 0, 5], inj[1, 0, 5] = 10.0, 100.0         # -1000
    mu[0, 0, 5], f[0, 0, 5] = 1.0, 20.0             # ab: mu f = 20
    r = _res(g, pi, inj, mu, f)
    assert r == pytest.approx(0.01, rel=1e-12)
    assert r > 1e-7


def test_components_do_not_cancel_under_new_scale(g):
    """(c) island 1 lhs-rhs = +10 (gross 10) -> 1.0; island 2 lhs-rhs = -10 (gross 10) -> 1.0; a sum over islands gives 0."""
    pi, inj, mu, f = _arr()
    pi[0, 0, 3], inj[0, 0, 3] = 1.0, -10.0          # A: pi(-inj) = +10
    pi[2, 0, 3], inj[2, 0, 3] = 1.0, 10.0           # C: pi(-inj) = -10
    assert _res(g, pi, inj, mu, f) == pytest.approx(1.0, rel=1e-12)


def test_denominator_is_larger_gross_sum_rent_side(g):
    """(d) sum|mu f| = 200 > sum|pi inj| = 2 while sum mu f = 0: |2 - 0| / max(1, 2, 200) = 0.01 (old scale would give 2)."""
    pi, inj, mu, f = _arr()
    pi[0, 0, 7], inj[0, 0, 7] = 1.0, -2.0           # lhs = +2, gross 2
    mu[0, 0, 7], f[0, 0, 7] = 1.0, 100.0            # ab: +100
    mu[1, 0, 7], f[1, 0, 7] = -1.0, 100.0           # ae: -100
    assert _res(g, pi, inj, mu, f) == pytest.approx(0.01, rel=1e-12)


def test_denominator_is_larger_gross_sum_price_side_and_floor(g):
    """(d') pi inj gross dominates: lhs = 0, rhs = 5, gross pi inj = 1000 -> 5/1000; and the floor 1 holds for tiny terms."""
    pi, inj, mu, f = _arr()
    pi[0, 0, 0], inj[0, 0, 0] = 1.0, -500.0
    pi[1, 0, 0], inj[1, 0, 0] = 1.0, 500.0
    mu[0, 0, 0], f[0, 0, 0] = 1.0, 5.0
    pi[2, 0, 1], inj[2, 0, 1] = 1e-3, -2e-3         # island 2, hour 1: lhs 2e-6, gross 2e-6 -> |2e-6| / 1
    assert _res(g, pi, inj, mu, f) == pytest.approx(5.0 / 1000.0, rel=1e-12)
    pi2, inj2, mu2, f2 = _arr()
    pi2[2, 0, 1], inj2[2, 0, 1] = 1e-3, -2e-3
    assert _res(g, pi2, inj2, mu2, f2) == pytest.approx(2e-6, rel=1e-9)


def test_real_dcpf_health_row_matches_independent_recomputation(islands):  # noqa: F811
    """(e) pjm5 islands dcpf solve: health row passes; value == own recomputation of the spec formula from the outputs."""
    cd, _sv, health, _fp, t = islands
    zh, fl = t["zone_hourly"], t["flows"]
    isl_of = {z: ("i1" if z in "ABE" else "i2") for z in LETTERS}
    link_isl = {"ab": "i1", "ae": "i1", "cd": "i2"}
    gen_zone = pd.read_csv(cd / "resources.csv").set_index("resource_id")["zone"]
    disp = t["dispatch"].assign(zone=lambda d: d["resource"].map(gen_zone))
    gen = disp.groupby(["zone", "t"])["g_mw"].sum()
    worst = 0.0
    for hour in sorted(zh["t"].unique()):
        z = zh[zh["t"] == hour].set_index("zone")
        f = fl[fl["t"] == hour].set_index("link")
        for isl in ("i1", "i2"):
            terms = [z.loc[n, "lmp_usd_mwh"] * (z.loc[n, "demand_mw"] - z.loc[n, "unserved_mw"] - gen.get((n, hour), 0.0))
                     for n in LETTERS if isl_of[n] == isl]
            rent = [f.loc[k, "congestion_rent_usd_mwh"] * f.loc[k, "flow_mw"] for k in f.index if link_isl.get(k) == isl]
            den = max(1.0, sum(abs(x) for x in terms), sum(abs(x) for x in rent))
            worst = max(worst, abs(sum(terms) - sum(rent)) / den)
    row = health.checks.set_index("check_id").loc["congestion_rent"]
    assert row["status"] == "pass" and row["value"] <= 1e-7
    assert abs(row["value"] - worst) <= 1e-9


def test_health_row_detail_describes_gross_denominator(islands):  # noqa: F811
    _cd, _sv, health, _fp, _t = islands
    row = health.checks.set_index("check_id").loc["congestion_rent"]
    detail = " ".join(str(row[c]) for c in health.checks.columns if c in ("detail", "details", "description", "note", "message"))
    assert detail, f"no detail column in {list(health.checks.columns)}"
    assert re.search(r"\|\s*(pi|π)\s*[* ]?\s*inj|gross|abs", detail, re.I), detail
    assert re.search(r"\|\s*(mu|μ)\s*[* ]?\s*f|gross|abs", detail, re.I), detail


# =================================================================== C6-8: P5 values in the slow-run artefact
def test_record_property_reaches_junit_xml(tmp_path):
    """DECISIONS 99 (3): with the repo pyproject config (xunit1) a record_property value appears in the junit XML."""
    tf = tmp_path / "test_p5_tmp.py"
    tf.write_text(textwrap.dedent("""
        def test_p5(record_property):
            record_property("p5_x", 1.5)
    """))
    xml = tmp_path / "junit.xml"
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-c", str(ROOT / "pyproject.toml"), "--rootdir", str(tmp_path),
                        f"--junitxml={xml}", str(tf)], cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stdout + p.stderr
    text = xml.read_text()
    assert re.search(r'<property\s+name="p5_x"\s+value="1\.5"', text), text


def _slow_job_text():
    wf = (ROOT / ".github/workflows/gate5b-expansion.yml").read_text()
    m = re.search(r"^  slow:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|\Z)", wf, re.S | re.M)
    assert m, "slow job not found"
    return m.group(1)


def test_slow_job_pytest_has_rP_and_writes_P5_to_step_summary():
    job = _slow_job_text()
    cmds = [ln for ln in job.splitlines() if re.search(r"\bpytest\b", ln) and "-m slow" in ln]
    assert cmds, "slow job pytest command not found"
    assert any(re.search(r"(^|\s)-[a-zA-Z]*rP[a-zA-Z]*(\s|$)", c) for c in cmds), cmds
    assert any("P5 " in ln and "GITHUB_STEP_SUMMARY" in ln for ln in job.splitlines()), "P5 lines not written to $GITHUB_STEP_SUMMARY"
