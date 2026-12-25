"""G8-10b verifier tests: the HiPO vs IPX compare logic (gate-8.md section 7 F7-R-1; DECISIONS 137), on synthetic run
summaries. Known answers only; thresholds are the spec numbers (Z rel 1e-9, builds rel 1e-6, solve 30 min)."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts" / "g8"))
import g810b_compare as cmp  # noqa: E402

CERTS = ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C9")


def summary(solver="ipx", **kw):
    s = {"case": "pjm_scale_synth", "n_years": 2, "solver": solver, "run_id": f"r_{solver}", "finished": True,
         "z": 2.925e11, "solve_s": 200.0,
         "health": [{"check_id": "balance.residual", "family": "balance", "status": "pass"},
                    {"check_id": "strong_duality.gap", "family": "strong_duality", "status": "pass"},
                    {"check_id": "conditioning.range", "family": "conditioning", "status": "warn"}]
         + [{"check_id": f"build.{c}", "family": "build", "status": "pass"} for c in CERTS],
         "builds": [{"resource_id": "cc_A", "zone": "A", "tech": "cc", "vintage": 2030, "mw": 1000.0},
                    {"resource_id": "cc_B", "zone": "B", "tech": "cc", "vintage": 2030, "mw": 500.0},
                    {"resource_id": "pv_A", "zone": "A", "tech": "pv", "vintage": 2030, "mw": 2000.0},
                    {"resource_id": "pv_A", "zone": "A", "tech": "pv", "vintage": 2035, "mw": 0.0},
                    {"resource_id": "bat_B", "zone": "B", "tech": "bat", "vintage": 2035, "mw": 300.0}],
         "price_hash": "abc"}
    s.update(kw)
    return s


def mw(s, rid, vintage, value):
    s = copy.deepcopy(s)
    for r in s["builds"]:
        if r["resource_id"] == rid and r["vintage"] == vintage:
            r["mw"] = value
            return s
    raise KeyError((rid, vintage))


def test_identical_runs_pass():
    r = cmp.compare(summary("hipo"), summary("ipx"))
    assert r["verdict"] == "PASS" and r["z_rel"] == 0.0 and r["same_vertex"] is True
    assert r["price_hash_equal"] is True and not r["fails"] and not r["review"]
    assert r["a"]["optimal"] and r["b"]["optimal"] and len(r["a"]["certs"]) == len(CERTS)


def test_z_inside_tolerance_passes_outside_fails():
    z = 2.925e11
    assert cmp.compare(summary("hipo", z=z * (1 + 5e-10)), summary())["verdict"] == "PASS"
    assert cmp.compare(summary("hipo", z=z * (1 + 1.5e-12)), summary())["verdict"] == "PASS"   # DECISIONS 137 value
    for off in (1e-6, 2e-9, -1e-6):
        r = cmp.compare(summary("hipo", z=z * (1 + off)), summary())
        assert r["verdict"] == "FAIL" and any("Z rel diff" in f for f in r["fails"])
        assert r["z_rel"] == pytest.approx(abs(off), rel=1e-3)


def test_z_fail_is_symmetric():
    a, b = summary("hipo", z=2.925e11 * (1 + 1e-6)), summary()
    assert cmp.compare(a, b)["verdict"] == cmp.compare(b, a)["verdict"] == "FAIL"


def test_degenerate_zone_swap_passes_with_note():
    a = mw(mw(summary("hipo", price_hash="xyz"), "cc_A", 2030, 900.0), "cc_B", 2030, 600.0)   # 100 MW of cc moves A -> B
    r = cmp.compare(a, summary())
    assert r["verdict"] == "PASS" and r["same_vertex"] is False
    assert r["max_rel_tech"] <= cmp.BUILD_REL < r["max_rel_resource_vintage"]
    assert any("degenerate" in n for n in r["notes"]) and any("price hashes differ" in n for n in r["notes"])
    cc = next(t for t in r["diffs"]["tech"] if t["tech"] == "cc")
    assert cc["a_mw"] == pytest.approx(1500.0) and cc["diff_mw"] == pytest.approx(0.0)
    assert "degenerate" in cmp.render(r)


def test_tech_total_difference_is_review_until_explained():
    a = mw(summary("hipo"), "cc_A", 2030, 1010.0)       # +10 MW of cc system-wide, Z equal
    r = cmp.compare(a, summary())
    assert r["verdict"] == "REVIEW" and any("cc" in x for x in r["review"]) and not r["fails"]
    assert cmp.compare(a, summary(), {"pv": "not this one"})["verdict"] == "REVIEW"
    assert cmp.compare(a, summary(), {"cc": "  "})["verdict"] == "REVIEW"
    r2 = cmp.compare(a, summary(), {"cc": "cc and ct tie at the margin in 2030 (equal C_fix + energy rent)"})
    assert r2["verdict"] == "PASS" and any("explained" in n for n in r2["notes"])


def test_build_tolerance_edge():
    assert cmp.compare(mw(summary("hipo"), "cc_A", 2030, 1000.0 * (1 + 5e-7)), summary())["same_vertex"] is True
    r = cmp.compare(mw(summary("hipo"), "cc_A", 2030, 1000.0 * (1 + 5e-6)), summary())
    assert r["same_vertex"] is False and r["verdict"] == "REVIEW"


def test_vintage_swap_same_tech_is_noted():
    a = mw(mw(summary("hipo"), "pv_A", 2030, 1900.0), "pv_A", 2035, 100.0)
    r = cmp.compare(a, summary())
    assert r["verdict"] == "PASS" and any("tech x vintage" in n for n in r["notes"])


def test_resource_missing_on_one_side_counts_as_zero():
    a = summary("hipo")
    a["builds"] = [x for x in a["builds"] if x["resource_id"] != "bat_B"]
    r = cmp.compare(a, summary())
    assert r["verdict"] == "REVIEW" and any("bat" in x for x in r["review"])
    b = summary()
    a2 = summary("hipo")
    a2["builds"] = [x for x in a2["builds"] if not (x["resource_id"] == "pv_A" and x["vintage"] == 2035)]   # a 0 MW row
    assert cmp.compare(a2, b)["verdict"] == "PASS"


@pytest.mark.parametrize("side", ["a", "b"])
@pytest.mark.parametrize("cert", ["C1", "C4", "C9"])
def test_certificate_fail_fails(side, cert):
    bad = summary("hipo" if side == "a" else "ipx")
    next(h for h in bad["health"] if h["check_id"] == f"build.{cert}")["status"] = "fail"
    r = cmp.compare(bad, summary()) if side == "a" else cmp.compare(summary("hipo"), bad)
    assert r["verdict"] == "FAIL" and r[side]["certs_ok"] is False and r[side]["cert_fail"] == [f"build.{cert}"]
    assert any("certificate fail" in f for f in r["fails"])


def test_certificate_fail_fails_even_with_identical_z_and_builds_and_explanation():
    bad = summary("hipo", certs={c: "pass" for c in CERTS} | {"C6": "fail"})
    assert cmp.compare(bad, summary(), {"cc": "x"})["verdict"] == "FAIL"


def test_certificates_missing_or_unequal_sets_fail():
    a = summary("hipo")
    a["health"] = [h for h in a["health"] if h["family"] != "build"]
    r = cmp.compare(a, summary())
    assert r["verdict"] == "FAIL" and any("certificates C1-C9: missing" in f for f in r["fails"])
    a = summary("hipo")
    a["health"] = [h for h in a["health"] if h["check_id"] != "build.C9"]
    r = cmp.compare(a, summary())
    assert r["verdict"] == "FAIL" and any("certificate ids differ" in f for f in r["fails"])


def test_health_fail_fails():
    bad = summary("hipo")
    bad["health"][0]["status"] = "fail"
    r = cmp.compare(bad, summary())
    assert r["verdict"] == "FAIL" and r["a"]["health_fail"] == ["balance.residual"]
    assert cmp.compare(summary("hipo"), summary())["a"]["health_warn"] == 1          # a warn is not a fail


def test_health_counts_form():
    ok = summary("hipo", health={"pass": 43, "warn": 0, "fail": 0}, certs={c: "pass" for c in CERTS})
    assert cmp.compare(ok, summary(health={"pass": 43, "warn": 0, "fail": 0}, certs={c: True for c in CERTS}))["verdict"] == "PASS"
    assert cmp.compare(summary("hipo", health={"pass": 42, "warn": 0, "fail": 1}, certs={c: "pass" for c in CERTS}),
                       summary())["verdict"] == "FAIL"
    r = cmp.compare(summary("hipo", health={"pass": 43, "warn": 0, "fail": 0}), summary())     # counts only: no certificates
    assert r["verdict"] == "FAIL" and any("missing" in f for f in r["fails"])
    assert cmp.compare(summary("hipo", health={"pass": 0, "warn": 0, "fail": 0}, certs={c: "pass" for c in CERTS}),
                       summary())["verdict"] == "FAIL"


@pytest.mark.parametrize("field", ["finished", "z", "health", "builds"])
def test_missing_field_fails(field):
    a = summary("hipo")
    del a[field]
    assert cmp.compare(a, summary())["verdict"] == "FAIL"
    assert cmp.compare(summary("hipo"), a)["verdict"] == "FAIL"


def test_unfinished_nan_and_mismatched_problem_fail():
    assert cmp.compare(summary("hipo", finished=False), summary())["verdict"] == "FAIL"
    assert cmp.compare(summary("hipo", z=float("nan")), summary())["verdict"] == "FAIL"
    assert cmp.compare(summary("hipo", n_years=4), summary())["verdict"] == "FAIL"
    assert cmp.compare(summary("hipo", case="other"), summary())["verdict"] == "FAIL"
    a = summary("hipo")
    a["builds"].append(dict(a["builds"][0]))                                           # duplicate key
    assert cmp.compare(a, summary())["verdict"] == "FAIL"


def test_price_hash_is_a_note_not_a_verdict():
    r = cmp.compare(summary("hipo", price_hash="other"), summary())
    assert r["verdict"] == "PASS" and r["price_hash_equal"] is False
    r = cmp.compare(summary("hipo", price_hash=None), summary())
    assert r["verdict"] == "PASS" and r["price_hash_equal"] is None and any("not judged" in n for n in r["notes"])


def test_single_run_f7r1():
    assert cmp.judge_single(summary("hipo", n_years=4, solve_s=298.0))["verdict"] == "PASS"
    assert cmp.judge_single(summary("hipo", solve_s=1800.0))["verdict"] == "PASS"
    r = cmp.judge_single(summary("ipx", n_years=4, solve_s=3275.0))                     # the IPX time of DECISIONS 137
    assert r["verdict"] == "FAIL" and any("> 1800" in p for p in r["problems"])
    assert cmp.judge_single(summary("hipo", solve_s=None))["verdict"] == "FAIL"
    bad = summary("hipo", solve_s=100.0)
    bad["health"][-1]["status"] = "fail"
    assert cmp.judge_single(bad)["verdict"] == "FAIL"                                   # fast but a certificate fails
    assert "FAIL" in cmp.render_single(cmp.judge_single(bad))


def test_cli_exit_codes(tmp_path, capsys):
    pa, pb, pc = tmp_path / "a.json", tmp_path / "b.json", tmp_path / "c.json"
    pa.write_text(json.dumps(summary("hipo")))
    pb.write_text(json.dumps(summary()))
    pc.write_text(json.dumps(summary("hipo", z=2.925e11 * (1 + 1e-6))))
    out = tmp_path / "o.json"
    assert cmp.main([str(pa), str(pb), "--json", str(out)]) == 0
    assert json.loads(out.read_text())["verdict"] == "PASS"
    assert cmp.main([str(pc), str(pb)]) == 1
    assert cmp.main(["--single", str(pa)]) == 0
    assert "PASS" in capsys.readouterr().out


# ---------------------------------------------------------------- raw job summaries (reports/gate8-data/g810b format)
RES = {"cc_A": ("A", "cc"), "cc_B": ("B", "cc"), "bat_B": ("B", "bat")}


def raw(solver="ipx", **kw):
    r = {"job": f"y2_{solver}", "run_id": 1, "n_years": 2, "case": "pjm_scale_synth_y2", "status": "Optimal", "valid": True,
         "solver_options": {"solver": solver}, "size": {"rows": 10, "cols": 12, "nnz": 30, "load_build_s": 0.5},
         "z_total_usd_yr": 2.39e11, "solve_time_s": 190.0, "machine": {"cpu_model": "x"},
         "health_rows": [{"check_id": "balance.residual", "family": "balance", "status": "pass"}]
         + [{"check_id": f"build.c{i}", "family": "build", "status": "pass"} for i in range(9)],
         "build_cert_summary": [{"term": "c7_optimal", "value": 1.0, "unit": "flag"}],
         "build_cert_rows": {"n": 4, "pass": 4},
         "builds": [{"resource_id": "cc_A", "vintage": 2025, "column": "x", "x": 100.0},
                    {"resource_id": "cc_B", "vintage": 2025, "column": "x", "x": 50.0},
                    {"resource_id": "bat_B", "vintage": 2025, "column": "xP", "x": 10.0},
                    {"resource_id": "bat_B", "vintage": 2025, "column": "xE", "x": 40.0}],
         "prices": {"sha256_by_decimals": {"6": "h6"}}}
    r.update(kw)
    return r


def test_raw_adapter_identical_and_fields():
    a, b = cmp.adapt(raw("hipo"), RES), cmp.adapt(raw(), RES)
    assert cmp.is_raw(raw()) and not cmp.is_raw(summary())
    assert a["solver"] == "hipo" and a["finished"] is True and a["price_hash"] == "h6" and len(a["certs"]) == 11
    r = cmp.compare(a, b)
    assert r["verdict"] == "PASS" and r["same_vertex"] is True
    assert {t["tech"] for t in r["diffs"]["tech"]} == {"cc", "bat[xP]", "bat[xE]"}       # MW and MWh never summed


def test_raw_adapter_failures_are_kept():
    ok = cmp.adapt(raw(), RES)
    assert cmp.compare(cmp.adapt(raw("hipo", build_cert_rows={"n": 4, "pass": 3}), RES), ok)["verdict"] == "FAIL"
    assert cmp.compare(cmp.adapt(raw("hipo", build_cert_rows={}), RES), ok)["verdict"] == "FAIL"
    assert cmp.compare(cmp.adapt(raw("hipo", build_cert_summary=[]), RES), ok)["verdict"] == "FAIL"
    assert cmp.compare(cmp.adapt(raw("hipo", status="Time limit reached"), RES), ok)["verdict"] == "FAIL"
    assert cmp.compare(cmp.adapt(raw("hipo", valid=False), RES), ok)["verdict"] == "FAIL"
    assert cmp.compare(cmp.adapt(raw("hipo", size={"rows": 11, "cols": 12, "nnz": 30}), RES), ok)["verdict"] == "FAIL"
    assert cmp.compare(cmp.adapt(raw("hipo"), {"cc_A": ("A", "cc")}), ok)["verdict"] == "FAIL"   # unknown resource
    assert cmp.compare(cmp.adapt(raw("hipo", z_total_usd_yr=2.39e11 * (1 + 1e-6)), RES), ok)["verdict"] == "FAIL"
    bad = raw("hipo")
    bad["health_rows"][3]["status"] = "fail"
    assert cmp.compare(cmp.adapt(bad, RES), ok)["verdict"] == "FAIL"
    del bad["health_rows"]
    assert cmp.compare(cmp.adapt(bad, RES), ok)["verdict"] == "FAIL"


def test_raw_zone_swap_and_same_solver_note():
    sw = raw("hipo")
    sw["builds"][0]["x"], sw["builds"][1]["x"] = 90.0, 60.0
    r = cmp.compare(cmp.adapt(sw, RES), cmp.adapt(raw(), RES))
    assert r["verdict"] == "PASS" and any("degenerate" in n for n in r["notes"])
    sw["builds"][2]["x"] = 11.0                                                          # battery power differs system-wide
    assert cmp.compare(cmp.adapt(sw, RES), cmp.adapt(raw(), RES))["verdict"] == "REVIEW"
    r = cmp.compare(cmp.adapt(raw("ipx"), RES), cmp.adapt(raw("ipx"), RES))
    assert any("not a HiPO vs IPX comparison" in n for n in r["notes"])


def test_cli_reads_raw_files(tmp_path):
    res = tmp_path / "resources.csv"
    res.write_text("resource_id,zone,type,tech\n" + "".join(f"{k},{z},TH,{t}\n" for k, (z, t) in RES.items()))
    pa, pb = tmp_path / "a.json", tmp_path / "b.json"
    pa.write_text(json.dumps(raw("hipo")))
    pb.write_text(json.dumps(raw()))
    assert cmp.main([str(pa), str(pb), "--resources", str(res)]) == 0
    assert cmp.main(["--single", str(pa), "--resources", str(res)]) == 0
    pa.write_text(json.dumps(raw("hipo", solve_time_s=1801.0)))
    assert cmp.main(["--single", str(pa), "--resources", str(res)]) == 1
