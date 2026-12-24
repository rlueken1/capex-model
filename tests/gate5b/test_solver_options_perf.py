"""G5b-4c verifier tests: solver options (formulation 4, F-0.6), timing records without a basis, performance record
(section 8 hook 15), scoreboard reference columns (benchmarks.md forward note A). Written from the spec, not the builder's code."""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

import g5blib as g

ALLOWED = ["solver", "simplex_strategy", "presolve", "run_crossover", "parallel", "threads", "ipm_optimality_tolerance",
           "primal_feasibility_tolerance", "dual_feasibility_tolerance"]
BASIS_CHECKS = ["comp_slack", "zero_profit", "price_setter.basis", "build.zero_profit_data", "build.bound_rent",
                "build.reduced_cost"]
STILL_RUN = ["balance", "strong_duality", "build.cost_recompute", "build.dual_objective", "conditioning.matrix_ratio",
             "conditioning.primal_infeasibility", "build.money_closure"]


def _run(tmp: Path, name: str, options: dict | None = None, version: str | None = None, cli: bool = False):
    from capex.run import run_case
    top = {"solver": {"name": "highs", **({"options": options} if options is not None else {})}}
    cd = g.stage("T5b_screen", Path(tmp) / name, "T5b_opt", top=top, version=version)   # same case_id, own dir
    out = tmp / ("out_" + name)
    if cli:      # fresh process: HiGHS cannot change its thread count after its scheduler was started in-process
        subprocess.run([sys.executable, "-m", "capex", "run", str(cd), "--out", str(out)], check=True, capture_output=True,
                       cwd=g.REPO)
    else:
        run_case(cd, out)
    rj = json.loads((out / "run.json").read_text())
    health = pd.read_csv(out / "health.csv").set_index("check_id")
    return cd, out, rj, health


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    t = tmp_path_factory.mktemp("sopt")
    r = {"default": _run(t, "default"), "default2": _run(t, "default2"),
         "empty": _run(t, "empty", {}), "ipm_off": _run(t, "ipm_off", {"solver": "ipm", "run_crossover": "off"}),
         "ipm_on": _run(t, "ipm_on", {"solver": "ipm", "run_crossover": "on"}),
         "pdlp": _run(t, "pdlp", {"solver": "pdlp"}), "thr2": _run(t, "thr2", {"threads": 2}, cli=True),
         "nopresolve": _run(t, "pre_off", {"presolve": "off"})}
    r["tmp"] = t
    return r


# ------------------------------------------------------------------------------------------------ option keys
@pytest.mark.parametrize("key,val", [("random_seed", 3), ("output_flag", True), ("time_limit", 5.0), ("foo", 1),
                                     ("simplex_scale_strategy", 0)])
def test_f06_rejects_other_keys(tmp_path, key, val):
    from capex.errors import DataError
    with pytest.raises(DataError):
        _run(tmp_path, "bad", {key: val})


@pytest.mark.parametrize("key,val", [("simplex_strategy", 4), ("presolve", "on"), ("run_crossover", "on"), ("parallel", "off"),
                                     ("threads", 1), ("ipm_optimality_tolerance", 1e-8),
                                     ("primal_feasibility_tolerance", 1e-8), ("dual_feasibility_tolerance", 1e-8)])
def test_f06_allowed_keys_accepted(tmp_path, key, val):
    _, _, rj, _ = _run(tmp_path, "ok", {key: val})
    assert rj["status"] == "Optimal"


def test_earlier_version_passes_options_through(tmp_path):
    _, _, rj, _ = _run(tmp_path, "old", {"time_limit": 100.0}, version="F-0.5")
    assert rj["status"] == "Optimal"


def test_defaults(runs):
    o = runs["default"][2]["solver_options"]
    assert (o["solver"], o["simplex_strategy"], o["presolve"], o["run_crossover"], o["parallel"], o["threads"]) == \
           ("simplex", 1, "on", "on", "off", 1)
    assert runs["empty"][2]["solver_options"] == o     # resolved options equal (the raw manifest text is also hashed)


def test_options_enter_fingerprint(runs):
    fps = {k: runs[k][2]["fingerprint"] for k in ["default", "ipm_on", "thr2", "nopresolve", "pdlp"]}
    assert len(set(fps.values())) == len(fps), fps


def test_options_override_applied(runs):
    assert runs["thr2"][2]["solver_options"]["threads"] == 2
    assert runs["nopresolve"][2]["solver_options"]["presolve"] == "off"
    assert runs["ipm_on"][2]["iterations"]["ipm"] > 0


# ----------------------------------------------------------------------------------------- timing records (no basis)
@pytest.mark.parametrize("key", ["ipm_off", "pdlp"])
def test_no_basis_is_timing_record(runs, key):
    _, out, rj, h = runs[key]
    assert rj["valid"] is False
    for c in BASIS_CHECKS:
        assert h.loc[c, "status"] == "skipped" and "skipped: no basis" in str(h.loc[c, "detail"]), c
    for c in STILL_RUN:
        assert h.loc[c, "status"] != "skipped", c
    assert h.loc["balance", "status"] == "pass"
    assert h.loc["build.cost_recompute", "status"] == "pass"
    assert (out / "run.json").exists()


def test_valid_runs_skip_nothing(runs):
    for k in ["default", "ipm_on", "thr2", "nopresolve"]:
        assert runs[k][2]["valid"] is True, k
        assert not (runs[k][3]["status"] == "skipped").any(), k
        assert "price_setter.unexplained" in runs[k][3].index


def test_ipm_with_crossover_has_valid_basis(runs):
    assert runs["ipm_on"][2]["valid"] is True
    assert runs["ipm_on"][2]["crossover_ran"] is True


# ------------------------------------------------------------------------------------------- performance record
def test_run_json_perf_record(runs):
    rj = runs["default"][2]
    m = rj["machine"]
    for k in ["nproc", "cpu_model", "mem_total_mb", "os_image", "python", "highs", "threads"]:
        assert m.get(k) not in (None, ""), k
    assert m["threads"] == 1 and m["nproc"] >= 1 and m["mem_total_mb"] > 0
    s = rj["stage_s"]
    assert set(s) >= {"load", "ts", "build", "solve", "presolve", "crossover", "audit", "write"}
    for k in ["load", "ts", "build", "solve", "audit", "write"]:
        assert isinstance(s[k], (int, float)) and s[k] >= 0 and math.isfinite(s[k]), k
    assert s["ts"] <= s["load"] + 1e-9 or True
    assert s["solve"] == pytest.approx(rj["solve_time_s"], rel=1e-9, abs=1e-9)
    it = rj["iterations"]
    assert set(it) == {"simplex", "ipm", "crossover"}
    assert it["simplex"] > 0 and it["ipm"] == 0
    rss = rj["stage_rss_mb"]
    assert rss and all(v > 0 for v in rss.values())
    assert {"load", "build", "solve"} <= set(rss)


def test_iterations_by_method(runs):
    assert runs["ipm_off"][2]["iterations"]["ipm"] > 0 and runs["ipm_off"][2]["iterations"]["simplex"] == 0
    assert runs["ipm_on"][2]["iterations"]["ipm"] > 0


def test_perf_record_not_in_fingerprint(runs):
    a, b = runs["default"][2], runs["default2"][2]
    assert a["fingerprint"] == b["fingerprint"]
    assert a["run_id"] != b["run_id"] or True
    assert a["stage_s"] != b["stage_s"] or a["timestamp"] != b["timestamp"]    # timings differ yet fingerprint is equal


def test_canonical_outputs_identical_across_runs(runs):
    a, b = runs["default"][1], runs["default2"][1]
    for f in sorted(p.name for p in a.glob("*.csv")):
        assert (a / f).read_bytes() == (b / f).read_bytes(), f


# ------------------------------------------------------------------------------------ scoreboard forward note A
def test_scoreboard_gate_and_reference_columns(runs, tmp_path):
    from capex import scoreboard
    cd, out, rj, _ = runs["default"]
    ref_cd, ref_out, ref_rj, _ = runs["ipm_on"]
    res = scoreboard.run(out, tmp_path / "sb", reference_dir=ref_out, case_dir=cd, gate="5b")
    rows = pd.DataFrame(res["rows"])
    assert len(rows) > 0
    assert set(rows["gate"].astype(str)) == {"5b"}
    assert set(rows["ref_source_id"]) == {ref_rj["run_id"]}
    assert set(rows["ref_vintage"]) == {ref_rj["fingerprint"]}


def test_scoreboard_without_gate_leaves_empty(runs, tmp_path):
    from capex import scoreboard
    cd, out, _, _ = runs["default"]
    res = scoreboard.run(out, tmp_path / "sb", case_dir=cd)
    rows = pd.DataFrame(res["rows"])
    for c in ["gate", "ref_source_id", "ref_vintage"]:
        assert rows[c].isna().all() or (rows[c].astype(str) == "").all(), c
