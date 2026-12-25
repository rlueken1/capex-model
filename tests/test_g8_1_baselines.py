"""G8-1v: judging tests for the F7-R-4 baseline refresh (docs/gates/gate-8.md section 7 row F7-R-4, section 8).

Verifier-written from the criterion and the recorded file formats; file reads only (fast tier).

Criterion: all six X-family cases at (16, 4), FY and X0 re-solved once with the presolve-on default;
Q2/Q3/Q15/Q16/Q17r/Q18/Q20 recorded as the new accepted baselines with the degenerate zone split noted per
file; no other change in that commit; the refresh is the only baseline change and is labelled.
Thresholds: docs/benchmarks.md rows G5b / G6 / G7. Every PASS is recomputed here from the recorded numbers.

Carried finding (not a failure of this item): `_lcstor` Q20 fails (F7-R-2). It must be RECORDED as FAIL.
"""
from __future__ import annotations

import csv
import io
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "reports" / "gate5b-data"
HISTORY = ROOT / "reports" / "scoreboard" / "history.csv"
BASELINE_COMMIT = "12e5966"

CASES = [
    "rts_gmlc_x",
    "rts_gmlc_x_ret",
    "rts_gmlc_x_hgas",
    "rts_gmlc_x_green",
    "rts_gmlc_x_green_cp",
    "rts_gmlc_x_lcstor",
]
Q20_CARRY = "rts_gmlc_x_lcstor"  # F7-R-2
TAGS = ["X0", "X0r", "X16", "FY16"]

# docs/benchmarks.md limits
Q2_LIM = 0.02
Q3_REL, Q3_TOT = 0.10, 0.02
Q15_LIM = 0.05
Q16_LIM = 0.01
Q17R_PK, Q17R_TOT = 0.10, 0.02
Q18_Q05, Q18_PP = 0.10, 2.0
Q20_LIM = 0.15

NUM = r"[-+]?(?:\d[\d,]*\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
HEX32 = r"[0-9a-f]{32}"


def f(s: str) -> float:
    return float(s.replace(",", ""))


def text(case: str) -> str:
    p = DATA / f"{case}.k4.q.txt"
    assert p.is_file(), f"missing baseline file {p}"
    return p.read_text()


def one(pattern: str, s: str, what: str) -> re.Match:
    m = re.findall(pattern, s, flags=re.M)
    assert len(m) == 1, f"{what}: expected exactly one match, found {len(m)}"
    return re.search(pattern, s, flags=re.M)


def x16_block(case: str) -> str:
    t = text(case)
    m = re.search(r"^### X\(16\).*?(?=^## )", t, flags=re.M | re.S)
    assert m, f"{case}: no '### X(16)' block"
    return m.group(0)


def provenance(case: str) -> dict[str, dict[str, str]]:
    t = text(case)
    m = re.search(r"^## Baseline provenance[^\n]*\n(.*?)(?=^## )", t, flags=re.M | re.S)
    assert m, f"{case}: no '## Baseline provenance' section"
    out = {}
    for line in m.group(1).splitlines():
        if not line.strip():
            continue
        tag, rest = line.split(None, 1)
        fields = [x.strip() for x in rest.split("|")]
        d = {"presolve": fields[0]}
        for fld in fields[1:]:
            k, _, v = fld.partition(" ")
            d[k] = v
        assert tag not in out, f"{case}: provenance tag {tag} twice"
        out[tag] = d
    return out


def history_rows(src: str | None = None) -> list[dict[str, str]]:
    s = HISTORY.read_text() if src is None else src
    return list(csv.DictReader(io.StringIO(s)))


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def need_commit(rev: str) -> None:
    if git("cat-file", "-e", f"{rev}^{{commit}}").returncode != 0:
        pytest.skip(f"Gate 8 (G8-1v): commit {rev} not in this checkout (shallow clone); run with history")


# ---------------------------------------------------------------- files and provenance

def test_all_six_cases_present_at_k4():
    found = sorted(p.name[: -len(".k4.q.txt")] for p in DATA.glob("*.k4.q.txt"))
    assert found == sorted(CASES)
    for c in CASES:
        t = text(c)
        assert t.splitlines()[0].strip() == "# shoulder k = 4"
        assert t.splitlines()[1].strip() == f"## {c}"
        assert len(re.findall(r"^### X\(16\)", t, flags=re.M)) == 1


@pytest.mark.parametrize("case", CASES)
def test_provenance_four_tags_presolve_on_optimal(case):
    prov = provenance(case)
    assert sorted(prov) == sorted(TAGS)
    for tag in TAGS:
        d = prov[tag]
        assert d["presolve"] == "presolve=on", f"{case} {tag}: {d['presolve']}"
        assert d["status"] == "Optimal", f"{case} {tag}: status {d['status']}"
        assert re.fullmatch(HEX32, d["run_id"]), f"{case} {tag}: run_id {d['run_id']!r}"
        assert d["health"] in ("pass", "warn"), f"{case} {tag}: health {d['health']}"
    # the judged solves (X0 reference and FY(16)) carry a clean health verdict
    assert prov["X0"]["health"] == "pass"
    assert prov["FY16"]["health"] == "pass"
    # "re-solved once": four distinct runs, one solver commit
    assert len({prov[t]["run_id"] for t in TAGS}) == 4
    assert len({prov[t]["commit"] for t in TAGS}) == 1


def test_provenance_run_ids_unique_across_cases_and_one_commit():
    ids, commits = [], set()
    for c in CASES:
        for d in provenance(c).values():
            ids.append(d["run_id"])
            commits.add(d["commit"])
    assert len(ids) == 24 and len(set(ids)) == 24
    assert len(commits) == 1, f"refresh not from one code commit: {commits}"


@pytest.mark.parametrize("case", CASES)
def test_provenance_heading_labelled_f7_r_4(case):
    h = one(r"^## Baseline provenance.*$", text(case), "provenance heading").group(0)
    assert "F7-R-4" in h and "G8-1" in h and "presolve-on" in h


# ---------------------------------------------------------------- Q2 .. Q18 (recomputed)

@pytest.mark.parametrize("case", CASES)
def test_q3g_non_vacuous(case):
    m = one(r"^Q3g: (\w+) \(sum x_X0 = (%s) MW; techs >= 2%%: \[(.*?)\]\)" % NUM, text(case), "Q3g")
    assert m.group(1) == "PASS"
    techs = [x for x in m.group(3).split(",") if x.strip()]
    assert len(techs) >= 2
    assert f(m.group(2)) > 0


@pytest.mark.parametrize("case", CASES)
def test_q2_cost(case):
    t, b = text(case), x16_block(case)
    z0 = f(one(r"Z_X0 = (%s)$" % NUM, t, "Z_X0").group(1))
    z = f(one(r"^### X\(16\)\s+Z = (%s)$" % NUM, b, "Z X16").group(1))
    m = one(r"^Q2 = (%s) \(limit (%s)\) (PASS|FAIL)$" % (NUM, NUM), b, "Q2")
    v = f(m.group(1))
    assert f(m.group(2)) == Q2_LIM
    assert m.group(3) == "PASS"
    assert abs(v) <= Q2_LIM
    assert v == pytest.approx(abs(z - z0) / z0, rel=2e-3, abs=1e-9)


def q3_rows(case: str) -> list[tuple[str, float, float, float, float, str, float]]:
    b = x16_block(case)
    m = re.search(r"^Q2 =.*?\n(.*?)^Q15 =", b, flags=re.M | re.S)
    assert m, f"{case}: no Q3 table between Q2 and Q15"
    lines = m.group(1).splitlines()
    assert lines[0].split()[:5] == ["x", "x0", "diff", "limit", "ok"]
    rows = []
    for ln in lines[1:]:
        p = ln.split()
        rows.append((p[0], f(p[1]), f(p[2]), f(p[3]), f(p[4]), p[5], f(p[6])))
    return rows


@pytest.mark.parametrize("case", CASES)
def test_q3_capacity_per_tech(case):
    rows = q3_rows(case)
    assert rows
    tot = sum(r[2] for r in rows)
    sum_x0 = f(one(r"^Q3g: \w+ \(sum x_X0 = (%s) MW" % NUM, text(case), "Q3g").group(1))
    assert tot == pytest.approx(sum_x0, abs=0.1)
    big = 0
    for tech, x, x0, diff, limit, ok, share in rows:
        want = max(Q3_REL * x0, Q3_TOT * tot)
        assert diff == pytest.approx(abs(x - x0), abs=2e-3), tech
        assert limit == pytest.approx(want, abs=2e-3), tech
        assert abs(x - x0) <= want, f"{case} {tech}: |{x} - {x0}| > {want}"
        assert ok == "True", tech
        assert share == pytest.approx(x0 / tot, abs=6e-4), tech
        big += x0 >= Q3_TOT * tot
    assert big >= 2, "Q3 vacuous: fewer than two techs with >= 2% of X0 builds"


@pytest.mark.parametrize("case", CASES)
def test_q15_trimmed_pdc(case):
    m = one(r"^Q15 = (%s) \(limit (%s)\) (PASS|FAIL);" % (NUM, NUM), x16_block(case), "Q15")
    assert f(m.group(2)) == Q15_LIM
    assert m.group(3) == "PASS"
    assert 0.0 <= f(m.group(1)) <= Q15_LIM


@pytest.mark.parametrize("case", CASES)
def test_q16_regret_on_x0_basis(case):
    t = text(case)
    z0 = f(one(r"Z_X0 = (%s)$" % NUM, t, "Z_X0").group(1))
    m = one(
        r"^Q16 \(Z_FY on X0 basis = (%s); raw FY total (%s)\) = (%s) \(limit (%s), >= 0 by C8\) (PASS|FAIL)$"
        % (NUM, NUM, NUM, NUM),
        x16_block(case),
        "Q16",
    )
    zfy, v = f(m.group(1)), f(m.group(3))
    assert f(m.group(4)) == Q16_LIM
    assert m.group(5) == "PASS"
    assert v == pytest.approx((zfy - z0) / z0, rel=2e-3, abs=1e-11)
    # C8: FY on the X(16) fleet cannot beat the X0 optimum (tolerance 1e-9 relative)
    assert -1e-9 <= (zfy - z0) / z0 <= Q16_LIM


@pytest.mark.parametrize("case", CASES)
def test_q17r_use_shortfall(case):
    b = x16_block(case)
    m = one(
        r"^Q17r \(JUDGED\) USE_FY - USE_X0 = (%s) MWh vs dK\*h\* = (%s) MW x (%s) h = (%s) MWh "
        r"\(pk = (\w+), x_pk (%s) MW, sum x (%s) MW, MC (%s), Cfix (%s) \$/MW-yr; ratio (%s)\) (PASS|FAIL);"
        % ((NUM,) * 4 + (NUM,) * 5),
        b,
        "Q17r",
    )
    d_use, dk, hstar, lim = (f(m.group(i)) for i in (1, 2, 3, 4))
    pk, x_pk, sum_x = m.group(5), f(m.group(6)), f(m.group(7))
    assert m.group(11) == "PASS"
    assert dk == pytest.approx(max(Q17R_PK * x_pk, Q17R_TOT * sum_x), abs=0.02)
    assert lim == pytest.approx(dk * hstar, rel=1e-3)
    assert d_use <= lim
    # the judged number is the difference of the two recorded USE figures
    o = one(r"^Q17 \(old, reported\) USE_FY = (%s) MWh vs limit %s \(USE_X0 (%s)," % (NUM, NUM, NUM), b, "Q17 old")
    assert d_use == pytest.approx(f(o.group(1)) - f(o.group(2)), abs=2e-4)
    # pk is a built tech of the Q3 table and x_pk its X0 build
    x0 = {r[0]: r[2] for r in q3_rows(case)}
    assert pk in x0 and x0[pk] == pytest.approx(x_pk, abs=0.06)


@pytest.mark.parametrize("case", CASES)
def test_q18_low_tail(case):
    m = one(
        r"^Q18 q05 err = (%s) \$/MWh \((%s) x mean (%s); limit (%s)\), share <= \$0: X (%s)%% vs X0 (%s)%% "
        r"\(diff (%s) pp; limit (%s)\) (PASS|FAIL);" % ((NUM,) * 8),
        x16_block(case),
        "Q18",
    )
    err, rel, mean, lim, sx, sx0, dpp, lim_pp = (f(m.group(i)) for i in range(1, 9))
    assert lim == Q18_Q05 and lim_pp == Q18_PP
    assert m.group(9) == "PASS"
    assert mean > 0
    assert abs(err) <= Q18_Q05 * mean
    assert rel == pytest.approx(err / mean, rel=2e-3, abs=1e-12)
    assert abs(sx - sx0) <= Q18_PP
    assert abs(dpp) == pytest.approx(abs(sx - sx0), abs=1e-3)


# ---------------------------------------------------------------- Q20

def q20(case: str):
    t = text(case)
    s = re.search(r"^## Q20 at \(16, k of this file\)\n(.*?)(?=^## )", t, flags=re.M | re.S)
    assert s, f"{case}: no '## Q20 at (16, k of this file)' section"
    m = one(
        r"^Q20 \(R_FY - C_fix\)/C_fix = (%s) \(limit \|\.\| <= (%s)\) (PASS|FAIL); pk = (\w+),.*?"
        r"C_fix (%s) \$/MW-yr, R_FY (%s) \$/MW-yr \(from rents; from FY prices (%s)\);.*health X16/FY16 (\S+)$"
        % ((NUM,) * 5),
        s.group(1),
        "Q20",
    )
    return m


@pytest.mark.parametrize("case", CASES)
def test_q20_recorded_and_consistent(case):
    m = q20(case)
    v, lim, verdict = f(m.group(1)), f(m.group(2)), m.group(3)
    cfix, r_rent, r_price = f(m.group(5)), f(m.group(6)), f(m.group(7))
    assert lim == Q20_LIM
    assert v == pytest.approx((r_rent - cfix) / cfix, abs=1e-4)
    assert r_rent == pytest.approx(r_price, rel=1e-4), "rent-based and price-based R_FY disagree"
    assert verdict == ("PASS" if abs(v) <= Q20_LIM else "FAIL"), "recorded verdict contradicts the value"
    assert m.group(8) == "ok/ok"
    # same pk and C_fix as the Q17r line (benchmarks G7: the Q17r terms from the X0 run)
    q17 = one(r"^Q17r \(JUDGED\).*\(pk = (\w+),.*Cfix (%s) \$/MW-yr" % NUM, x16_block(case), "Q17r")
    assert m.group(4) == q17.group(1)
    assert cfix == f(q17.group(2))


@pytest.mark.parametrize("case", [c for c in CASES if c != Q20_CARRY])
def test_q20_within_limit(case):
    m = q20(case)
    assert abs(f(m.group(1))) <= Q20_LIM
    assert m.group(3) == "PASS"


def test_q20_lcstor_carried_fail_is_recorded_as_fail():
    """F7-R-2 carry: the refresh must not hide it. Expected: recorded FAIL, value outside the limit."""
    m = q20(Q20_CARRY)
    v = f(m.group(1))
    assert m.group(3) == "FAIL"
    assert abs(v) > Q20_LIM
    assert v == pytest.approx(-0.214, abs=5e-3), "carried value moved from the F7-R-2 finding; re-open it"


# ---------------------------------------------------------------- degenerate zone split

VERDICTS = ("DEGENERATE ZONE SPLIT", "same zone split as the previous baseline")
NO_PREVIOUS = "previous accepted baseline: no run of this tag (nothing to compare)"


def zone_sections(case: str) -> dict[str, str]:
    t = text(case)
    s = re.search(r"^## Degenerate zone split.*\Z", t, flags=re.M | re.S)
    assert s, f"{case}: no '## Degenerate zone split' section"
    parts = re.split(r"^### (X16|X0) new MW by tech and zone\n", s.group(0), flags=re.M)
    assert parts[1::2] == ["X16", "X0"], f"{case}: zone-split subsections {parts[1::2]}"
    return {"head": parts[0], "X16": parts[2], "X0": parts[4]}


@pytest.mark.parametrize("case", CASES)
def test_zone_split_section_with_verdict_per_tag(case):
    z = zone_sections(case)
    assert "not unique" in z["head"]
    for tag in ("X16", "X0"):
        body = z[tag]
        if NO_PREVIOUS in body:
            continue
        m = one(
            r"^Z rel diff (%s); MW by tech worst rel diff (%s); \(tech, zone\) cells moved > 0\.001 MW: (\d+) -> (.*)$"
            % (NUM, NUM),
            body,
            f"{case} {tag} verdict",
        )
        zrel, mwrel, moved, verdict = f(m.group(1)), f(m.group(2)), int(m.group(3)), m.group(4)
        # a refresh that only moves to another optimal vertex keeps Z and MW by tech
        assert zrel <= 1e-6 and mwrel <= 1e-6, f"{case} {tag}: not the same optimum ({zrel}, {mwrel})"
        want = VERDICTS[0] if moved > 0 else VERDICTS[1]
        assert verdict.startswith(want), f"{case} {tag}: verdict {verdict!r} vs {moved} cells moved"
        # recount the moved cells from the table (last column = diff)
        diffs = [f(ln.split()[-1]) for ln in body.splitlines() if re.search(r"\s%s\s+%s\s+%s$" % ((NUM,) * 3), ln)]
        assert diffs, f"{case} {tag}: empty zone table"
        assert sum(abs(d) > 0.001 for d in diffs) == moved
        assert abs(sum(diffs)) < 0.01, f"{case} {tag}: zone diffs do not net to zero"
        p = one(r"^previous: run_id (%s), presolve=(\w+)$" % HEX32, body, f"{case} {tag} previous")
        assert p.group(2) == "off"


@pytest.mark.parametrize("case", CASES)
def test_zone_split_previous_is_the_gate6_baseline(case):
    """The split is compared with the previously accepted (gate-6) baseline, not with some other run."""
    z = zone_sections(case)
    g6 = [r for r in history_rows() if r["gate"] == "6" and r["case"].endswith(f".{case}.X16.k4")]
    assert g6
    prev_x16, prev_x0 = {r["run_id"] for r in g6}, {r["ref_source_id"] for r in g6}
    assert len(prev_x16) == 1 and len(prev_x0) == 1
    for tag, prev in (("X16", prev_x16.pop()), ("X0", prev_x0.pop())):
        if prev == "":
            assert NO_PREVIOUS in z[tag], f"{case} {tag}: no gate-6 run exists but a comparison is shown"
        else:
            m = one(r"^previous: run_id (%s)," % HEX32, z[tag], f"{case} {tag} previous")
            assert m.group(1) == prev


def test_zone_split_no_previous_only_where_gate6_had_none():
    missing = [(c, t) for c in CASES for t in ("X16", "X0") if NO_PREVIOUS in zone_sections(c)[t]]
    assert missing == [("rts_gmlc_x_lcstor", "X0")]


@pytest.mark.parametrize("case", CASES)
def test_zone_table_totals_match_q3(case):
    """New MW by (tech, zone) sums to the Q3 system totals by tech (X16 -> x, X0 -> x0)."""
    z = zone_sections(case)
    q3 = {r[0]: (r[1], r[2]) for r in q3_rows(case)}
    for tag, col in (("X16", 0), ("X0", 1)):
        tot: dict[str, float] = {}
        body = z[tag]
        if NO_PREVIOUS in body:  # wide layout: tech row, one column per zone
            for ln in body.splitlines():
                p = ln.split()
                if len(p) >= 2 and p[0] in q3 and all(re.fullmatch(NUM, x) for x in p[1:]):
                    tot[p[0]] = sum(f(x) for x in p[1:])
        else:  # long layout: [tech] zone new previous diff
            tech = None
            for ln in body.splitlines():
                p = ln.split()
                if len(p) == 5 and p[0] in q3:
                    tech = p[0]
                    tot[tech] = tot.get(tech, 0.0) + f(p[2])
                elif len(p) == 4 and tech and all(re.fullmatch(NUM, x) for x in p[1:]):
                    tot[tech] += f(p[1])
        assert tot, f"{case} {tag}: no zone rows parsed"
        for tech, (x, x0) in q3.items():
            assert tot.get(tech, 0.0) == pytest.approx((x, x0)[col], abs=0.01), f"{case} {tag} {tech}"


# ---------------------------------------------------------------- baselines.k4.md

def baselines_md():
    t = (DATA / "baselines.k4.md").read_text()
    lines = t.splitlines()
    rows = {}
    for ln in lines:
        if ln.startswith("| rts_gmlc_x"):
            c = [x.strip() for x in ln.strip("|").split("|")]
            assert c[0] not in rows
            rows[c[0]] = c
    return lines[0], rows


def test_baselines_md_labelled_and_six_rows():
    title, rows = baselines_md()
    assert title.startswith("# ")
    assert "gate 8" in title and "F7-R-4" in title and "presolve-on" in title
    assert sorted(rows) == sorted(CASES)
    for c, r in rows.items():
        prov = provenance(c)
        assert r[1] == prov["X16"]["run_id"], f"{c}: run_id is not the X16 run"
        assert r[3] == "baseline"
        assert r[4] == prov["X0"]["run_id"], f"{c}: ref_source_id is not the X0 run"


def test_baselines_md_m14_matches_q18_line():
    _, rows = baselines_md()
    for c, r in rows.items():
        if r[5] == "n/a":
            continue
        w1 = f(re.search(r"W1_trim\(X, X0\)/mean = (%s) \(info\)" % NUM, x16_block(c)).group(1))
        assert f(r[5]) == pytest.approx(w1, rel=1e-3), c


# ---------------------------------------------------------------- scoreboard history

def test_scoreboard_gate8_baseline_rows():
    rows = history_rows()
    g8 = [r for r in rows if r["gate"] == "8"]
    assert g8
    assert {r["status"] for r in g8} == {"baseline"}
    _, md = baselines_md()
    seen = set()
    for c in CASES:
        prov = provenance(c)
        mine = [r for r in g8 if r["run_id"] == prov["X16"]["run_id"]]
        assert mine, f"{c}: no gate-8 rows for the X16 run"
        assert {r["case"] for r in mine} == {f"{c}_fy.{c}.X16.k4"}
        assert {r["ref_source_id"] for r in mine} == {prov["X0"]["run_id"]}, f"{c}: ref_source_id != X0 run_id"
        assert len(mine) == int(md[c][2]), f"{c}: row count differs from baselines.k4.md"
        assert all(r["value"] not in ("", "nan", "NaN") for r in mine if r["metric_id"].startswith("M1.4"))
        seen.add(prov["X16"]["run_id"])
        per_run = ROOT / "reports" / "scoreboard" / prov["X16"]["run_id"] / "scoreboard.csv"
        assert per_run.is_file(), f"{c}: per-run scoreboard missing"
    assert {r["run_id"] for r in g8} == seen, "gate-8 rows from runs other than the six X16 baselines"


def test_scoreboard_only_gate6_and_gate8_and_no_run_in_both():
    rows = history_rows()
    assert {r["gate"] for r in rows} == {"6", "8"}
    assert not ({r["run_id"] for r in rows if r["gate"] == "6"} & {r["run_id"] for r in rows if r["gate"] == "8"})
    # same metric set per case as the gate-6 baseline, or a superset (lcstor gained its X0 reference)
    for c in CASES:
        k6 = {(r["metric_id"], r["location"], r["block"], r["period"]) for r in rows
              if r["gate"] == "6" and f".{c}.X16" in r["case"]}
        k8 = {(r["metric_id"], r["location"], r["block"], r["period"]) for r in rows
              if r["gate"] == "8" and f".{c}.X16" in r["case"]}
        assert k6 <= k8, f"{c}: gate-8 baseline lost metrics the gate-6 baseline had"


def test_scoreboard_gate6_rows_unchanged_by_the_refresh():
    need_commit(f"{BASELINE_COMMIT}~1")
    old = git("show", f"{BASELINE_COMMIT}~1:reports/scoreboard/history.csv")
    assert old.returncode == 0, old.stderr
    old_rows = history_rows(old.stdout)
    assert old_rows and {r["gate"] for r in old_rows} == {"6"}
    now6 = [r for r in history_rows() if r["gate"] == "6"]
    assert now6 == old_rows
    # append-only: the old file is a byte prefix of the new one
    assert HISTORY.read_text().startswith(old.stdout)


# ---------------------------------------------------------------- the commit

def test_baseline_commit_touches_only_reports():
    need_commit(BASELINE_COMMIT)
    out = git("show", "--name-status", "--format=", BASELINE_COMMIT)
    assert out.returncode == 0, out.stderr
    changed = [ln.split("\t") for ln in out.stdout.splitlines() if ln.strip()]
    assert changed
    bad = [c for c in changed if not c[-1].startswith("reports/")]
    assert not bad, f"baseline commit changes files outside reports/: {bad}"
    paths = {c[-1] for c in changed}
    for c in CASES:
        assert f"reports/gate5b-data/{c}.k4.q.txt" in paths
    assert "reports/gate5b-data/baselines.k4.md" in paths
    assert "reports/scoreboard/history.csv" in paths
    # nothing deleted, and no other k (2, 6, root) baseline file rewritten in the same commit
    assert not [c for c in changed if c[0].startswith("D")]
    other_k = [p for p in paths if re.search(r"gate5b-data/rts_gmlc_x\w*(\.k[26])?\.q\.txt$", p)]
    assert not other_k, f"other-k baseline files changed: {other_k}"


def test_k4_baseline_files_unchanged_since_the_baseline_commit():
    """Section 8: the F7-R-4 refresh is the only baseline change."""
    need_commit(BASELINE_COMMIT)
    out = git("diff", "--name-only", BASELINE_COMMIT, "HEAD", "--",
              "reports/gate5b-data", "reports/scoreboard")
    assert out.returncode == 0, out.stderr
    judged = [p for p in out.stdout.splitlines()
              if p.endswith(".q.txt") or p.endswith("baselines.k4.md") or p.startswith("reports/scoreboard/")]
    assert not judged, f"baseline files changed after the labelled refresh: {judged}"
