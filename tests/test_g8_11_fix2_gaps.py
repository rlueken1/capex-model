"""Verifier regression tests, G8-11-fix2: test gaps of the Gate 8 spec trace (reports/gate-8-spec-trace.md): a myopic chain
under `my.eoh = perpetuity` and a `per_year` x myopic chain pass every health row (formulation 7.0.11 items 7-8,
7.0.16 item 4)."""
from __future__ import annotations

import pytest

import test_g8_5_per_year_perpetuity as g85
from test_g8_3_foresight import G_CHECKS, Run, stage


def _assert_healthy(r: Run):
    assert r.failing() == []
    for c in G_CHECKS:
        assert r.status(c) == "pass", c
    for sub in ("windows/pf", "windows/eval"):
        assert r.failing(sub) == [], sub
    assert r.run_json()["valid"] is True


@pytest.mark.parametrize("name", ["T7f", "T8b"])
def test_myopic_perpetuity_chain_is_healthy_and_z_chain_equals_z_eval(tmp_path, name):
    sw = {"my.foresight": "myopic", "my.eoh": "perpetuity", "my.discount_rate": 0.05}
    r = Run(stage(name, tmp_path, drop=("my.foresight_window", "my.regret"), switches=sw), tmp_path / "out")
    assert set(r.chain()["eoh"]) >= {"perpetuity"}, "the switch reached the chain"
    _assert_healthy(r)
    assert r.total("z_chain_pv_usd") == pytest.approx(r.total("z_eval_pv_usd"), abs=1e-7 * r.total("z_pf_pv_usd"))


def test_per_year_myopic_chain_is_healthy(tmp_path):
    r = Run(g85.stage("T8f", tmp_path, switches={"my.ts": "per_year", "my.foresight": "myopic"}), tmp_path / "out")
    _assert_healthy(r)
    assert r.status("my.ts_year") == "pass"
