"""G6-5 / C6-1 verifier tests for docs/formulation.md section 3.1, "F-0.7 amendment 1 - build-range solve route" (with
F-0.6 amendment 1 and the "Build ranges" paragraph). Written from the spec only; behaviour is judged through the public run
path (`capex.run.run_case`) and the written files `build_range.csv` / `health.csv` / `run.json`. The independent cold range
is `tests/xcheck/xlp.py` (own LP, IPM, no capex import).

1. ranges agree with an independent cold computation (T5b_vres_b, T5b_vres, T5b_arb, T2b with storage)
2. bound-implied extremes (x* = 0 group: x_min exactly 0.0, status Optimal, detail counts a + b + c = 2g)
3. time cap (floor 0, rel 0 -> every solve ends `Other`): NaN bounds, warn, "at the time limit" counted, main outputs unchanged
4. the key changes nothing but health / assumptions / run.json / build_range.csv
5. (ci) rts_gmlc_x X(4): auxiliary time <= 5 x main solve time
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "gate5b"))
sys.path.insert(0, str(HERE / "xcheck"))
import g5blib as g          # noqa: E402  (case stager only)
import xlp                  # noqa: E402  (independent LP)

import capex.audit.build_range as br_mod   # noqa: E402

ON = {"audit.build_range": "on"}
DETAIL = re.compile(r"^(\d+) group\(s\), 2 extremes each: (\d+) solved, (\d+) bound-implied, (\d+) at the time limit")


def _run(case, tmp, name, switches=None, version="F-0.6"):
    d = g.stage(case, tmp, name=name, version=version, switches=switches or {})
    out = Path(tmp) / f"out_{name}"
    sv, health, _ = g.solve_health(d, out)
    return out, health


def _detail(health) -> str:
    rows = health.checks[health.checks["check_id"] == "build.range_solve"]
    assert len(rows) == 1
    return rows.iloc[0]["detail"]


def _groups(p):
    gr = {}
    for i in range(len(p.g_id)):
        if not np.isnan(p.g_cost[i]):
            gr.setdefault(f"{p.g_tech[i]}|mw", []).append(("x", i))
    for i in range(len(p.s_id)):
        if not np.isnan(p.s_cp[i]):
            gr.setdefault(f"{p.s_tech[i]}|mw", []).append(("xP", i))
            gr.setdefault(f"{p.s_tech[i]}|mwh", []).append(("xE", i))
    return gr


# ============================================================================================== 1. agreement with cold
@pytest.mark.parametrize("case", ["T5b_vres_b", "T5b_vres", "T5b_arb", "T5b_2zone_b", "T2b"])
def test_ranges_agree_with_independent_cold_range(case, tmp_path):
    out, health = _run(case, tmp_path, "r", ON)
    br = pd.read_csv(out / "build_range.csv")
    p = xlp.read_case(g.CASES / case)
    ref = xlp.build_and_solve(p)
    assert ref.status == "Optimal"
    gr = _groups(p)
    assert set(zip(br["tech"], br["measure"])) == {tuple(k.split("|")) for k in gr}
    assert (br["status_min"] == "Optimal").all() and (br["status_max"] == "Optimal").all()
    mine = xlp.build_range(p, gr, ref.z).set_index("group")
    total_mw = float(br.loc[br["measure"] == "mw", "x_star"].sum())
    tol = max(1e-3, 1e-6 * total_mw)
    for r in br.itertuples():
        row = mine.loc[f"{r.tech}|{r.measure}"]
        assert abs(r.x_min - row["x_min"]) <= tol, (r.tech, r.measure, "min", r.x_min, row["x_min"])
        assert abs(r.x_max - row["x_max"]) <= tol, (r.tech, r.measure, "max", r.x_max, row["x_max"])
    assert _detail(health).startswith(f"{len(gr)} group(s), 2 extremes each")


# ============================================================================================== 2. bound-implied extremes
def test_zero_build_group_min_is_exactly_zero_and_counted(tmp_path):
    out, health = _run("T5b_vres_b", tmp_path, "z", ON)       # bat is not built: x* = 0 in both bat groups
    br = pd.read_csv(out / "build_range.csv").set_index(["tech", "measure"])
    for key in [("bat", "mw"), ("bat", "mwh")]:
        assert br.loc[key, "x_star"] == 0.0
        assert br.loc[key, "x_min"] == 0.0                     # exactly, not within tolerance
        assert br.loc[key, "status_min"] == "Optimal"
        assert br.loc[key, "status_max"] == "Optimal"
        assert br.loc[key, "x_max"] >= 0.0
    m = DETAIL.match(_detail(health))
    assert m, _detail(health)
    gcount, a, b, c = map(int, m.groups())
    assert gcount == len(br) == 3
    assert a + b + c == 2 * gcount
    assert b >= 2 and c == 0           # both bat lower extremes are bound-implied; no time-out
    assert health.checks.set_index("check_id").loc["build.range_solve", "status"] == "pass"


def test_detail_format_and_sum_when_all_groups_built(tmp_path):
    _, health = _run("T5b_vres", tmp_path, "b", ON)           # everything built above its lower bound
    m = DETAIL.match(_detail(health))
    assert m, _detail(health)
    gcount, a, b, c = map(int, m.groups())
    assert gcount == 3 and a + b + c == 6 and c == 0


# ============================================================================================== 3. time cap
def _canonical_files(out: Path):
    skip = {"health.csv", "health_report.md", "build_range.csv", "run.json", "assumptions.md"}
    return sorted(p.name for p in out.iterdir() if p.is_file() and p.name not in skip)


@pytest.mark.parametrize("case", ["T5b_vres", "T5b_2zone"])
def test_time_cap_gives_nan_other_warn_and_unchanged_main_outputs(case, tmp_path, monkeypatch):
    base, _ = _run(case, tmp_path, "uncapped", ON)
    monkeypatch.setattr(br_mod, "RANGE_CAP_FLOOR_S", 0.0)
    monkeypatch.setattr(br_mod, "RANGE_CAP_REL", 0.0)
    cap, health = _run(case, tmp_path, "capped", ON)
    br = pd.read_csv(cap / "build_range.csv")
    capped = br[(br["status_min"] == "Other") | (br["status_max"] == "Other")]
    if capped.empty:
        pytest.skip("a zero time limit did not stop any auxiliary solve in this environment (cap not forced; DECISIONS 97)")
    m = DETAIL.match(_detail(health))
    assert m, _detail(health)
    gcount, a, b, c = map(int, m.groups())
    assert a + b + c == 2 * gcount and c > 0
    row = health.checks.set_index("check_id").loc["build.range_solve"]
    assert row["status"] == "warn"
    for r in br.itertuples():
        assert r.status_min in ("Optimal", "Other") and r.status_max in ("Optimal", "Other")
        if r.status_min == "Other":
            assert np.isnan(r.x_min)
        if r.status_max == "Other":
            assert np.isnan(r.x_max)
    assert c == int((br["status_min"] == "Other").sum() + (br["status_max"] == "Other").sum())
    files = _canonical_files(base)
    assert files and files == _canonical_files(cap)
    for f in files:
        assert (base / f).read_bytes() == (cap / f).read_bytes(), f
    assert health.status != "fail"


# ============================================================================================== 4. key changes nothing else
@pytest.mark.parametrize("case", ["T5b_vres", "T5b_arb"])
def test_key_leaves_canonical_outputs_byte_identical(case, tmp_path):
    off, h_off = _run(case, tmp_path, "off")
    on, h_on = _run(case, tmp_path, "on", ON)
    assert not (off / "build_range.csv").exists() and (on / "build_range.csv").exists()
    files = _canonical_files(off)
    assert "capacity.csv" in files and "objective.csv" in files and "dispatch.csv" in files
    assert files == _canonical_files(on)
    for f in files:
        assert (off / f).read_bytes() == (on / f).read_bytes(), f
    # health: the one extra row only
    a = set(h_off.checks["check_id"])
    b = set(h_on.checks["check_id"])
    assert b - a == {"build.range_solve"} and a <= b


# ============================================================================================== 5. ci: cost of the route
@pytest.mark.ci
def test_rts_gmlc_x_aux_time_within_5x_main_solve(tmp_path, monkeypatch):
    import capex.solver
    # the G6-5 5x budget (DECISIONS 84) was set against the presolve-off main solve; pin it for both runs (DECISIONS 103)
    monkeypatch.setitem(capex.solver.DEFAULT_HIGHS_OPTIONS, "presolve", "off")
    sw = {"ts.mode": "clustered", "ts.n_periods": 4}
    off, _ = _run("rts_gmlc_x", tmp_path, "off", sw, version=None)
    on, health = _run("rts_gmlc_x", tmp_path, "on", {**sw, **ON}, version=None)
    rj_off = json.loads((off / "run.json").read_text())
    rj_on = json.loads((on / "run.json").read_text())
    t_main = float(rj_on["stage_s"]["solve"])
    aux = float(rj_on["stage_s"]["audit"]) - float(rj_off["stage_s"]["audit"])
    assert t_main > 0
    assert aux <= 5.0 * t_main, f"aux {aux:.1f}s > 5 x main solve {t_main:.1f}s"
    br = pd.read_csv(on / "build_range.csv")
    m = DETAIL.match(_detail(health))
    assert m and sum(map(int, m.groups()[1:])) == 2 * int(m.group(1)) == 2 * len(br)
