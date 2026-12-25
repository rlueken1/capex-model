"""G8-10b compare (verifier): HiPO vs IPX on the same case and N_y (gate-8.md section 7 F7-R-1; DECISIONS 137).

  python scripts/g8/g810b_compare.py HIPO.json IPX.json [--explain EXPLAIN.json] [--json OUT.json]
  python scripts/g8/g810b_compare.py --single RUN.json        F7-R-1 on one run: time <= 30 min, health, C1-C9

Thresholds (spec numbers, never loosened here):
  Z_REL      1e-9   |Z_a - Z_b| / max(|Z_a|, |Z_b|)                              (DECISIONS 137)
  BUILD_REL  1e-6   |a - b| / max(|a|, |b|, 1 MW), per resource x vintage and per tech system-wide
  SOLVE_MAX  1800 s solve time on the Actions runner                             (F7-R-1)

Verdict of a pair:
  FAIL    a run did not finish; a health check fails; a certificate C1-C9 fails or is missing; the two runs do not
          carry the same certificate ids; Z differs by more than Z_REL; case or N_y differ.
  REVIEW  Z equal and both runs optimal, but capacity by tech system-wide differs by more than BUILD_REL and no
          explanation is given for that tech (--explain: {"<tech>": "<reason>"}). Not a pass.
  PASS    everything above holds. Notes say which kind: `same vertex` (resource x vintage builds within BUILD_REL),
          or `degenerate: other optimal vertex` (resource x vintage builds differ, tech totals equal or explained).
          A price-hash difference is a note, not a failure: two optimal solutions of a degenerate LP may carry
          different duals; it is only accepted because Z is equal and every health check and certificate passes on
          both runs.

Run summary (one JSON file per run; the format this script expects):
  {"case": "pjm_scale_synth", "n_years": 4, "solver": "hipo" | "ipx", "run_id": "...",
   "finished": true, "z": 2.9e11, "solve_s": 201.3,
   "health": [{"check_id": "...", "family": "...", "status": "pass|warn|fail"}, ...]
             (or counts {"pass": 43, "warn": 0, "fail": 0, "failed": [..]}; the certificates must then be in "certs"),
   "certs":  {"C1": "pass", ...}   (optional if health rows of family `build` are given: those rows are the
             certificates, keyed by check_id),
   "builds": [{"resource_id": "...", "zone": "...", "tech": "...", "vintage": 2030, "mw": 123.4}, ...],
   "price_hash": "sha256 of the price table"}
   optional: "column" on a build row (`x`, `xP`, `xE`; part of the key, and the tech total is then per tech and column),
   "size": {"rows", "cols", "nnz"} (must then be equal on both runs).
A missing field is reported as missing and fails the run; nothing is filled in.

Raw job summaries of `reports/gate8-data/g810b/` (keys `z_total_usd_yr`, `health_rows`, `build_cert_rows`; builds as
resource x vintage x column without zone / tech) are read directly: `adapt()` re-keys them here, independently of the
builder's re-keyed copies. Zone and tech come from --resources (a case `resources.csv`, default
`cases/pjm_scale_synth_y1/resources.csv`); a resource not in that table fails the run. The certificates are the 9 health
rows of family `build` plus one entry `build_cert.rows` (pass only if every per-column row of `build_cert.csv` passes)
and `c7_optimal`; the price hash is the sha256 of the LMP column at 6 decimals.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

Z_REL = 1e-9
BUILD_REL = 1e-6
BUILD_FLOOR_MW = 1.0
SOLVE_MAX_S = 30 * 60
TOP = 10
REPO = Path(__file__).resolve().parents[2]
RESOURCES = REPO / "cases" / "pjm_scale_synth_y1" / "resources.csv"


def is_raw(s: dict) -> bool:
    return "health_rows" in s or "z_total_usd_yr" in s


def adapt(raw: dict, resources: dict) -> dict:
    """Builder's raw job summary -> this script's format. resources: {resource_id: (zone, tech)}. Nothing is filled in:
    an absent raw field stays absent, an unknown resource makes `builds` malformed (None)."""
    out = {"case": raw.get("case"), "n_years": raw.get("n_years"), "run_id": f"{raw.get('run_id')}/{raw.get('job')}",
           "solver": (raw.get("solver_options") or {}).get("solver"), "z": raw.get("z_total_usd_yr"),
           "solve_s": raw.get("solve_time_s"), "size": {k: (raw.get("size") or {}).get(k) for k in ("rows", "cols", "nnz")},
           "finished": raw.get("status") == "Optimal" and raw.get("valid") is True,
           "iterations": raw.get("iterations"), "cpu": (raw.get("machine") or {}).get("cpu_model"),
           "peak_rss_mb": raw.get("peak_rss_mb")}
    if isinstance(raw.get("health_rows"), list):
        out["health"] = raw["health_rows"]
        certs = {str(r.get("check_id")): r.get("status") for r in raw["health_rows"] if r.get("family") == "build"}
        bc = raw.get("build_cert_rows") or {}
        n, npass = _num(bc.get("n")), _num(bc.get("pass"))
        certs["build_cert.rows"] = "pass" if n and npass == n else "fail"
        c7 = [r.get("value") for r in raw.get("build_cert_summary") or [] if r.get("term") == "c7_optimal"]
        certs["c7_optimal"] = "pass" if c7 == [1.0] else "fail"
        out["certs"] = certs
        out["cert_rows"] = None if n is None else f"{int(npass or 0)}/{int(n)}"
    b = raw.get("builds")
    if isinstance(b, list):
        rows = []
        for r in b:
            zt = resources.get(str(r.get("resource_id")))
            if zt is None:
                rows = None
                break
            rows.append({"resource_id": r.get("resource_id"), "vintage": r.get("vintage"), "column": r.get("column"),
                         "zone": zt[0], "tech": zt[1], "mw": r.get("x")})
        out["builds"] = rows
    out["price_hash"] = ((raw.get("prices") or {}).get("sha256_by_decimals") or {}).get("6")
    return out


def read_resources(path) -> dict:
    with open(path, newline="") as f:
        return {r["resource_id"]: (r["zone"], r["tech"]) for r in csv.DictReader(f)}


def load_summary(path, resources_path=RESOURCES) -> dict:
    s = json.loads(Path(path).read_text())
    return adapt(s, read_resources(resources_path)) if is_raw(s) else s


def rel(a: float, b: float, floor: float = 0.0) -> float:
    d = max(abs(a), abs(b), floor)
    return 0.0 if d == 0.0 else abs(a - b) / d


def _num(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def health_state(s: dict) -> dict:
    """{'ok', 'n', 'fail': [ids], 'warn': n, 'problem': str|None} from health rows or counts."""
    h = s.get("health")
    if isinstance(h, list):
        if not h:
            return {"ok": False, "n": 0, "fail": [], "warn": 0, "problem": "health: no rows"}
        bad = [str(r.get("check_id")) for r in h if r.get("status") not in ("pass", "warn")]
        return {"ok": not bad, "n": len(h), "fail": bad, "warn": sum(r.get("status") == "warn" for r in h),
                "problem": None}
    if isinstance(h, dict):
        nf, npass = _num(h.get("fail")), _num(h.get("pass"))
        if nf is None or npass is None:
            return {"ok": False, "n": 0, "fail": [], "warn": 0, "problem": "health: counts incomplete"}
        nw = int(_num(h.get("warn")) or 0)
        n = int(npass + nw + nf)
        failed = [str(x) for x in h.get("failed", [])]
        return {"ok": nf == 0 and not failed and n > 0, "n": n, "fail": failed or (["?"] * int(nf)), "warn": nw,
                "problem": None if n > 0 else "health: zero checks"}
    return {"ok": False, "n": 0, "fail": [], "warn": 0, "problem": "health: missing"}


def cert_state(s: dict) -> dict:
    """Certificates C1-C9: {'ok', 'certs': {id: status}, 'fail': [ids], 'problem'}. Missing or empty is not ok."""
    c = s.get("certs")
    if isinstance(c, list):
        c = {str(r.get("check_id", r.get("id"))): r.get("status") for r in c}
    if not isinstance(c, dict):
        h = s.get("health")
        c = ({str(r.get("check_id")): r.get("status") for r in h if r.get("family") == "build"}
             if isinstance(h, list) else {})
    if not c:
        return {"ok": False, "certs": {}, "fail": [], "problem": "certificates C1-C9: missing"}
    norm = {k: ("pass" if v is True else "fail" if v is False else str(v)) for k, v in c.items()}
    bad = sorted(k for k, v in norm.items() if v not in ("pass", "warn"))
    return {"ok": not bad, "certs": norm, "fail": bad, "problem": None}


def run_state(s: dict) -> dict:
    """Optimality evidence of one run (finished, Z present, health, certificates) and its solve time."""
    problems = []
    if s.get("finished") is not True:
        problems.append("run not finished")
    z = _num(s.get("z"))
    if z is None:
        problems.append("z missing")
    hs, cs = health_state(s), cert_state(s)
    for st in (hs, cs):
        if st["problem"]:
            problems.append(st["problem"])
    if hs["fail"]:
        problems.append("health fail: " + ", ".join(hs["fail"][:TOP]))
    if cs["fail"]:
        problems.append("certificate fail: " + ", ".join(cs["fail"][:TOP]))
    return {"solver": s.get("solver"), "run_id": s.get("run_id"), "z": z, "solve_s": _num(s.get("solve_s")),
            "health_ok": hs["ok"], "health_n": hs["n"], "health_warn": hs["warn"], "health_fail": hs["fail"],
            "certs_ok": cs["ok"], "certs": cs["certs"], "cert_fail": cs["fail"],
            "optimal": not problems, "problems": problems}


def judge_single(s: dict) -> dict:
    """F7-R-1 on one run: solve <= 30 min and every health check and C1-C9."""
    st = run_state(s)
    problems = list(st["problems"])
    if st["solve_s"] is None:
        problems.append("solve_s missing")
    elif st["solve_s"] > SOLVE_MAX_S:
        problems.append(f"solve {st['solve_s']:.0f} s > {SOLVE_MAX_S} s")
    return {**st, "case": s.get("case"), "n_years": s.get("n_years"), "problems": problems,
            "verdict": "PASS" if not problems else "FAIL"}


def _builds(s: dict) -> dict | None:
    b = s.get("builds")
    if not isinstance(b, list):
        return None
    out: dict = {}
    for r in b:
        col = r.get("column")
        k = (str(r.get("resource_id")) + ("" if col in (None, "x") else f"[{col}]"), str(r.get("vintage")))
        mw = _num(r.get("mw"))
        if mw is None or k in out:
            return None
        out[k] = (mw, str(r.get("tech")) + ("" if col in (None, "x") else f"[{col}]"), str(r.get("zone")))
    return out


def build_diffs(a: dict, b: dict) -> dict:
    """Diffs by resource x vintage, by tech x vintage and by tech (system level). a, b from _builds."""
    keys = sorted(set(a) | set(b))
    rv, tech, tv = [], {}, {}
    for k in keys:
        ma, mb = a.get(k, (0.0,))[0], b.get(k, (0.0,))[0]
        t = (a.get(k) or b.get(k))[1]
        z = (a.get(k) or b.get(k))[2]
        rv.append({"resource_id": k[0], "vintage": k[1], "tech": t, "zone": z, "a_mw": ma, "b_mw": mb,
                   "diff_mw": ma - mb, "rel": rel(ma, mb, BUILD_FLOOR_MW)})
        for d, kk in ((tech, t), (tv, (t, k[1]))):
            x = d.setdefault(kk, [0.0, 0.0])
            x[0] += ma
            x[1] += mb

    def rows(d, name):
        return [{name: k, "a_mw": v[0], "b_mw": v[1], "diff_mw": v[0] - v[1], "rel": rel(v[0], v[1], BUILD_FLOOR_MW)}
                for k, v in sorted(d.items(), key=lambda kv: str(kv[0]))]
    return {"resource_vintage": rv, "tech": rows(tech, "tech"),
            "tech_vintage": [{**r, "tech_vintage": "|".join(r["tech_vintage"])} for r in rows(tv, "tech_vintage")]}


def compare(a: dict, b: dict, explain: dict | None = None) -> dict:
    """a = HiPO summary, b = IPX summary (same case, same N_y). Returns the report dict with 'verdict' and 'notes'."""
    explain = explain or {}
    sa, sb = run_state(a), run_state(b)
    fails, review, notes = [], [], []
    if a.get("case") != b.get("case") or a.get("n_years") != b.get("n_years"):
        fails.append(f"not the same problem: {a.get('case')}/N_y={a.get('n_years')} vs {b.get('case')}/N_y={b.get('n_years')}")
    for lab, st in (("a", sa), ("b", sb)):
        fails += [f"{lab} ({st['solver']}): {p}" for p in st["problems"]]
    if sa["certs"] and sb["certs"] and set(sa["certs"]) != set(sb["certs"]):
        fails.append("certificate ids differ: " + ", ".join(sorted(set(sa["certs"]) ^ set(sb["certs"]))[:TOP]))

    za, zb = a.get("size"), b.get("size")
    if isinstance(za, dict) and isinstance(zb, dict) and za != zb:
        fails.append(f"LP size differs: {za} vs {zb}")
    if a.get("solver") and a.get("solver") == b.get("solver"):
        notes.append(f"both runs report solver = {a.get('solver')}: not a HiPO vs IPX comparison")

    z_rel = None
    if sa["z"] is not None and sb["z"] is not None:
        z_rel = rel(sa["z"], sb["z"])
        if z_rel > Z_REL:
            fails.append(f"Z rel diff {z_rel:.3e} > {Z_REL:.0e}")

    ba, bb = _builds(a), _builds(b)
    diffs, same_vertex, max_rv, max_tech = None, None, None, None
    if ba is None or bb is None:
        fails.append("builds missing or malformed (non-numeric mw or duplicate resource x vintage)")
    else:
        diffs = build_diffs(ba, bb)
        max_rv = max((r["rel"] for r in diffs["resource_vintage"]), default=0.0)
        max_tech = max((r["rel"] for r in diffs["tech"]), default=0.0)
        same_vertex = max_rv <= BUILD_REL
        if same_vertex:
            notes.append(f"same vertex: builds by resource x vintage within {BUILD_REL:.0e} (max rel {max_rv:.2e})")
        else:
            n = sum(r["rel"] > BUILD_REL for r in diffs["resource_vintage"])
            off = [r for r in diffs["tech"] if r["rel"] > BUILD_REL]
            unexplained = [r["tech"] for r in off if not str(explain.get(r["tech"], "")).strip()]
            if unexplained:
                review.append("capacity by tech system-wide differs, no explanation: " + ", ".join(
                    f"{r['tech']} {r['diff_mw']:+.3f} MW (rel {r['rel']:.2e})" for r in off if r["tech"] in unexplained))
            for r in off:
                if r["tech"] not in unexplained:
                    notes.append(f"tech {r['tech']} differs {r['diff_mw']:+.3f} MW, explained: {explain[r['tech']]}")
            notes.append(f"degenerate: other optimal vertex ({n} resource x vintage builds differ, max rel {max_rv:.2e}; "
                         f"tech totals max rel {max_tech:.2e})")
            ntv = sum(r["rel"] > BUILD_REL for r in diffs["tech_vintage"])
            if ntv:
                notes.append(f"{ntv} tech x vintage totals differ (info; judged level is tech system-wide)")

    pa, pb = a.get("price_hash"), b.get("price_hash")
    price_equal = None if not pa or not pb else pa == pb
    if price_equal is None:
        notes.append("price hash missing on a run: price equality not judged")
    elif not price_equal:
        notes.append("price hashes differ: different optimal duals (accepted only with equal Z and health + C1-C9 pass on both)")

    verdict = "FAIL" if fails else "REVIEW" if review else "PASS"
    return {"case": a.get("case"), "n_years": a.get("n_years"), "a": sa, "b": sb, "z_rel": z_rel,
            "same_vertex": same_vertex, "max_rel_resource_vintage": max_rv, "max_rel_tech": max_tech,
            "price_hash_equal": price_equal, "diffs": diffs, "fails": fails, "review": review, "notes": notes,
            "verdict": verdict}


def render(r: dict) -> str:
    def f(x, fmt):
        return "-" if x is None else format(x, fmt)
    out = [f"### {r['case']} N_y = {r['n_years']}: {r['a']['solver']} (a) vs {r['b']['solver']} (b) -> **{r['verdict']}**", "",
           "| run | solver | Z | solve s | health | C1-C9 |", "|---|---|---|---|---|---|"]
    for lab in ("a", "b"):
        s = r[lab]
        h = f"{s['health_n'] - len(s['health_fail'])}/{s['health_n']} ok" + (f" ({s['health_warn']} warn)" if s["health_warn"] else "")
        c = f"{sum(v in ('pass', 'warn') for v in s['certs'].values())}/{len(s['certs'])} pass" if s["certs"] else "missing"
        out.append(f"| {lab} {s['run_id'] or ''} | {s['solver']} | {f(s['z'], '.9e')} | {f(s['solve_s'], '.0f')} | {h} | {c} |")
    out += ["", f"- Z rel diff: {f(r['z_rel'], '.3e')} (limit {Z_REL:.0e})",
            f"- builds max rel diff: resource x vintage {f(r['max_rel_resource_vintage'], '.3e')}, "
            f"tech system-wide {f(r['max_rel_tech'], '.3e')} (limit {BUILD_REL:.0e})",
            f"- price hash equal: {'-' if r['price_hash_equal'] is None else 'yes' if r['price_hash_equal'] else 'no'}"]
    out += [f"- FAIL: {x}" for x in r["fails"]] + [f"- REVIEW: {x}" for x in r["review"]] + [f"- note: {x}" for x in r["notes"]]
    if r["diffs"] and not r["same_vertex"]:
        out += ["", "| tech | a MW | b MW | diff MW | rel |", "|---|---|---|---|---|"]
        out += [f"| {t['tech']} | {t['a_mw']:.3f} | {t['b_mw']:.3f} | {t['diff_mw']:+.3f} | {t['rel']:.2e} |" for t in r["diffs"]["tech"]]
        top = sorted(r["diffs"]["resource_vintage"], key=lambda x: -abs(x["diff_mw"]))[:TOP]
        out += ["", f"Largest resource x vintage differences (top {TOP}):", "",
                "| resource | vintage | zone | tech | a MW | b MW | diff MW |", "|---|---|---|---|---|---|---|"]
        out += [f"| {x['resource_id']} | {x['vintage']} | {x['zone']} | {x['tech']} | {x['a_mw']:.3f} | {x['b_mw']:.3f} | {x['diff_mw']:+.3f} |"
                for x in top]
    return "\n".join(out)


def render_single(r: dict) -> str:
    t = "-" if r["solve_s"] is None else f"{r['solve_s']:.0f} s ({r['solve_s'] / 60:.1f} min)"
    c = f"{sum(v in ('pass', 'warn') for v in r['certs'].values())}/{len(r['certs'])}" if r["certs"] else "missing"
    line = (f"- {r['case']} N_y = {r['n_years']} {r['solver']}: solve {t} (limit 30 min), health "
            f"{r['health_n'] - len(r['health_fail'])}/{r['health_n']}, C1-C9 {c} -> **{r['verdict']}**")
    return "\n".join([line] + [f"  - FAIL: {p}" for p in r["problems"]])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("files", nargs="+")
    ap.add_argument("--single", action="store_true")
    ap.add_argument("--explain")
    ap.add_argument("--resources", default=str(RESOURCES))
    ap.add_argument("--json")
    ns = ap.parse_args(argv)
    load = lambda p: load_summary(p, ns.resources)  # noqa: E731
    if ns.single:
        res = [judge_single(load(p)) for p in ns.files]
        print("\n".join(render_single(r) for r in res))
        ok = all(r["verdict"] == "PASS" for r in res)
    else:
        if len(ns.files) != 2:
            ap.error("give HIPO.json IPX.json")
        res = compare(load(ns.files[0]), load(ns.files[1]), json.loads(Path(ns.explain).read_text()) if ns.explain else None)
        print(render(res))
        ok = res["verdict"] == "PASS"
    if ns.json:
        Path(ns.json).write_text(json.dumps(res, indent=1, default=str))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
