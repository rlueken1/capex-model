"""G6-10-fix1 verifier tests: the `ts.shoulder` health check recomputes the selection with the audit's own code. Written from
docs/formulation.md 7.1.3a, F-0.7 amendment 3 items 4-5, 8 hook 13 (M23) and 10 toy T6s; src/capex/audit/ts.py was NOT read.

M23 is applied at CODE level: the ranking key of the production selection is replaced (largest max_h NL instead of largest
c_j) in `capex.ts.shoulder.select`, and in every other loaded `capex` module that holds a binding to that function. The
pipeline, the health checks and the case data are otherwise untouched, so a check that calls the production selection agrees
with the faulty pick and passes.
"""
from __future__ import annotations

import dataclasses
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

import g5lib as g
import g6lib as L

# (70, 37-40, 180) + (70, 41, 185): tie on c_j (5, 5) between b60 and b70, but b70 has the larger max_h NL (185 > 180).
T6S_MAXNL_TIE_SPIKES = [s for s in L.T6S_B_SPIKES if s[0] != 70] + [(70, (37, 40), 180.0), (70, (41, 41), 185.0)]


def _run(tmp_path: Path, k: int, hours: int, spikes=L.T6S_SPIKES, sub: str = "run"):
    from capex.run import run_case
    sw = {"ts.mode": "clustered", "ts.n_periods": 4 + k, "ts.shoulder.k": k, "ts.shoulder.hours": hours}
    if spikes is L.T6S_SPIKES:
        sw["ts.n_periods"] = 6                                              # the spec'd T6s budget
    cd = L.stage_t6s(tmp_path / sub / "a", "t6s", sw, spikes=spikes, version="F-0.7")
    _sv, h, _fp = run_case(cd, tmp_path / sub / "o")
    return h, tmp_path / sub / "o"


def _shoulder_blocks(out: Path) -> tuple[list[int], list[int]]:
    """(blocks with forced_reason shoulder in periods.csv, sorted; the meta `shoulder.blocks` list in greedy order)."""
    per = pd.read_csv(out / "periods.csv")
    blk = L.block_of(per)
    in_periods = sorted(int(b) for b in blk[per["forced_reason"].astype(str) == "shoulder"])
    meta = json.loads((out / "periods_meta.json").read_text())["shoulder"]
    return in_periods, [int(e["block"]) for e in meta["blocks"]]


def _fault_select(monkeypatch, key) -> dict:
    """Replace the ranking key of the production selection. `key(c, block_max, j)` sorts the unforced blocks with c_j > 0."""
    from capex.ts import shoulder as mod
    orig = mod.select
    hits = {"n": 0}

    def faulty(nl, forced, hours, k):
        sh = orig(nl, forced, hours, k)
        block_max = nl.max(axis=1)
        chosen = tuple(sorted((j for j in sh.c if j not in forced), key=lambda j: key(sh.c, block_max, j))[:k])
        hits["n"] += 1
        covered = sum(v for j, v in sh.c.items() if j in forced or j in chosen)
        return dataclasses.replace(sh, blocks=chosen, max_nl=tuple(float(block_max[j]) for j in chosen), coverage=covered / hours)

    for name, m in list(sys.modules.items()):
        if m is not None and (name == "capex" or name.startswith("capex.")):
            for attr, val in list(vars(m).items()):
                if val is orig:
                    monkeypatch.setattr(m, attr, faulty)
    assert mod.select is faulty
    return hits


def _m23_key(c, block_max, j):
    return (-block_max[j], -c[j], j)


@pytest.mark.parametrize("k,right", [(1, [60]), (2, [60, 70])])
def test_control_unpatched_t6s_passes(tmp_path, k, right):
    h, out = _run(tmp_path, k=k, hours=12)
    assert _shoulder_blocks(out) == (right, right)
    assert g.status_of(h, "ts.shoulder") == "pass"
    assert g.failing(h) == []


@pytest.mark.parametrize("k,wrong", [(1, [80]), (2, [80, 60])])
def test_m23_code_level_ranking_by_max_nl_fails_ts_shoulder(tmp_path, monkeypatch, k, wrong):
    hits = _fault_select(monkeypatch, _m23_key)
    h, out = _run(tmp_path, k=k, hours=12)
    assert hits["n"] >= 1, "vacuity guard: the faulty selection was never called"
    assert _shoulder_blocks(out) == (sorted(wrong), wrong), "vacuity guard: the production pick did not change"
    assert g.status_of(h, "ts.shoulder") == "fail", f"M23 not caught; failing: {g.failing(h)}"


# --------------------------------------------------------------------------------------------- 7.1.3a step 3 tie order
@pytest.mark.parametrize("k,want", [(1, [60]), (2, [60, 70])])
def test_t6s_b_tie_on_c_and_max_nl_takes_smaller_block(tmp_path, k, want):
    h, out = _run(tmp_path, k=k, hours=13, spikes=L.T6S_B_SPIKES)
    assert _shoulder_blocks(out) == (want, want)
    assert g.status_of(h, "ts.shoulder") == "pass"
    assert g.failing(h) == []


@pytest.mark.parametrize("k,want", [(1, [70]), (2, [70, 60])])
def test_tie_on_c_takes_larger_max_nl_before_smaller_block(tmp_path, k, want):
    ref = L.ref_select(L.t6s_nl(T6S_MAXNL_TIE_SPIKES), H=13, k=k, forced=[50])
    assert ref["picked"] == want and ref["c"][60] == ref["c"][70] == 5        # the fixture really ties on c_j
    h, out = _run(tmp_path, k=k, hours=13, spikes=T6S_MAXNL_TIE_SPIKES)
    assert _shoulder_blocks(out) == (sorted(want), want)
    assert g.status_of(h, "ts.shoulder") == "pass"
    assert g.failing(h) == []


@pytest.mark.parametrize("spikes,key,wrong", [
    pytest.param(L.T6S_B_SPIKES, lambda c, m, j: (-c[j], -m[j], -j), [70], id="larger-j-on-full-tie"),
    pytest.param(T6S_MAXNL_TIE_SPIKES, lambda c, m, j: (-c[j], j), [60], id="max-nl-tiebreak-dropped"),
])
def test_code_level_tie_order_fault_fails_ts_shoulder(tmp_path, monkeypatch, spikes, key, wrong):
    """The audit's own greedy list must apply the whole tie order, so a fault in a production tie key is also caught."""
    hits = _fault_select(monkeypatch, key)
    h, out = _run(tmp_path, k=1, hours=13, spikes=spikes)
    assert hits["n"] >= 1
    assert _shoulder_blocks(out) == (wrong, wrong), "vacuity guard: the production pick did not change"
    assert g.status_of(h, "ts.shoulder") == "fail", f"tie-order fault not caught; failing: {g.failing(h)}"
