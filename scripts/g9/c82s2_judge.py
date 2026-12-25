"""G9-F13b judge (verifier): C8-2-style comparison of `my.ts` shared vs per_year against X0^my on rts_gmlc_x_my_shift2.

  python scripts/g9/c82s2_judge.py ROOT [--emit] [--json FILE]

ROOT holds downloaded `g9-c82s2-*` artifacts (any depth), labelled `c82.<case>...` as scripts/g8/c82_judge.py reads them.
Every definition and threshold is the frozen Gate 8 judge's (imported, not copied): Q2/Q3/Q16/Q17r per reported year,
tail year listed only, keep rule (per_year cuts Q16tot by >= 20 % or turns a fail into a pass), reference preference
ipx, hipo, decomposition. Each of the two cases is judged on its own; there is no control case here (rts_gmlc_x_my was
judged at Gate 8) and this is not a gate rule. Exit 0 = each case has a passing mode, 1 = some case has none,
2 = not judged (inputs missing).
"""
from __future__ import annotations

import argparse
import base64
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "g8"))
import c82_judge as j8  # noqa: E402

CASES = ("my_shift2", "my_shift2_1z")


def judge_case(case: str, found: dict, perf: list) -> dict:
    refs = {s: found["digest"].get(f"c82.{case}.X0.{s}") for s in j8.REFS}
    entry: dict = {"refs": {s: (j8.x0_health(d) if d else None) for s, d in refs.items()}, "by_ref": {}}
    entry["cross"] = {f"{a} vs {b}": j8.cross(refs[a], refs[b]) for i, a in enumerate(j8.REFS) for b in j8.REFS[i + 1:]
                      if refs[a] and refs[b]}
    entry["benders"] = refs["benders"]["benders"] if refs["benders"] else None
    entry["judged_ref"] = next((s for s in j8.REFS if refs[s] and entry["refs"][s]["ok"]), None)
    for s, x0 in refs.items():
        if not x0:
            continue
        entry["by_ref"][s] = {m: j8.judge_mode(x0, found["digest"].get(f"c82.{case}.{m}.X16"), found["ev"].get(f"c82.{case}.{m}"),
                                               found["digest"].get(f"c82.{case}.shared.X16")) for m in j8.MODES}
        for m in j8.MODES:
            entry["by_ref"][s][m]["pass"] &= entry["refs"][s]["ok"]
        perf.append(j8.perf_row(f"c82.{case}.X0.{s}", x0, None))
    for m in j8.MODES:
        if found["digest"].get(f"c82.{case}.{m}.X16"):
            perf.append(j8.perf_row(f"c82.{case}.{m}.X16", found["digest"][f"c82.{case}.{m}.X16"], None))
        if found["ev"].get(f"c82.{case}.{m}"):
            perf.append(j8.perf_row(f"c82.{case}.{m}.EV", None, found["ev"][f"c82.{case}.{m}"]["record"]))
    entry["forced"] = {m: j8.forced_periods(found["digest"].get(f"c82.{case}.{m}.X16")) for m in j8.MODES}
    entry["modes"] = j8.modes_table(case, found)

    ref = entry["judged_ref"]
    judged = {m: entry["by_ref"][ref][m] for m in j8.MODES} if ref else {}
    entry["verdicts"] = {m: (None if not judged or judged[m]["missing"] else judged[m]["pass"]) for m in j8.MODES}
    if judged and all("q16_tot" in judged[m] for m in j8.MODES):
        s, p = judged["shared"], judged["per_year"]
        cut = 1 - p["q16_tot"] / s["q16_tot"] if s["q16_tot"] > 0 else float("nan")
        vac = s["q16_tot"] < j8.KEEP_VACUOUS
        turned = (not s["pass"]) and p["pass"]
        entry["keep"] = {"q16_tot_shared": s["q16_tot"], "q16_tot_per_year": p["q16_tot"], "cut": cut, "vacuous": bool(vac),
                         "q16_reported_shared": s["q16_reported"], "q16_reported_per_year": p["q16_reported"],
                         "turns_fail_into_pass": bool(turned), "default_on": bool(turned or (not vac and cut >= j8.KEEP_CUT))}
    return entry


def judge(root: Path) -> dict:
    found = j8.find(root)
    perf: list = []
    res = {"labels": sorted(found["digest"]), "ev_labels": sorted(found["ev"]),
           "cases": {c: judge_case(c, found, perf) for c in CASES}, "perf": perf}
    v = [list(c["verdicts"].values()) for c in res["cases"].values()]
    res["result"] = "NOT JUDGED" if any(x is None for row in v for x in row) else ("PASS" if all(any(row) for row in v) else "FAIL")
    return res


def verdict_tables(res: dict) -> list[str]:
    pf = {True: "PASS", False: "FAIL", None: "NOT JUDGED"}
    L = ["# G9-F13b: rts_gmlc_x_my_shift2, `my.ts` shared vs per_year against X0^my (scripts/g9/c82s2_judge.py)", "",
         f"Digests found: {res['labels']}", f"Evaluation LPs found: {res['ev_labels']}", "",
         f"## Result: **{res['result']}** (each case has a passing mode; not a gate rule)", ""]
    for case, c in res["cases"].items():
        ref = c["judged_ref"]
        L += [f"### rts_gmlc_x_{case}: judged reference `{ref}`; verdicts " +
              ", ".join(f"{m} {pf[v]}" for m, v in c["verdicts"].items()), "",
              "| mode | year | judged | Q2 (<= 2 %) | Q3 | Q16 (<= 1 %) | Q17r dUSE / limit MWh |", "|---|---|---|---|---|---|---|"]
        for m in j8.MODES:
            j = c["by_ref"][ref][m] if ref else None
            if not j or j["missing"]:
                L.append(f"| {m} | - | NOT JUDGED | - | - | - | - |")
                continue
            for r in j["rows"]:
                L.append(f"| {m} | {r['year']} | reported | {j8.pct(r.get('q2'))} {pf[bool(r.get('q2_ok'))]} | {pf[bool(r.get('q3_ok'))]} | "
                         f"{j8.pct(r.get('q16'))} {pf[bool(r.get('q16_ok'))]} | {j8.fnum(r.get('q17r_value'), 1)} / "
                         f"{j8.fnum(r.get('q17r_limit'), 1)} {pf[bool(r.get('q17r_ok'))]} |")
            t = j["tail"]
            L.append(f"| {m} | {t['year']} | tail (not judged) | {j8.pct(t.get('q2'))} | - | {j8.pct(t.get('q16'))} | "
                     f"USE eval / X0 {j8.fnum(t.get('use_ev'), 1)} / {j8.fnum(t.get('use_x0'), 1)} |")
        if "keep" in c:
            k = c["keep"]
            L += ["", f"Keep rule: Q16tot shared {j8.pct(k['q16_tot_shared'], 4)}, per_year {j8.pct(k['q16_tot_per_year'], 4)}, cut "
                      f"{j8.pct(k['cut'], 1)} (vacuous = {k['vacuous']}); turns a fail into a pass: {k['turns_fail_into_pass']} -> "
                      f"per_year default-on by the rule: **{k['default_on']}**. Reported years only: shared "
                      f"{j8.pct(k['q16_reported_shared'], 4)}, per_year {j8.pct(k['q16_reported_per_year'], 4)}."]
        L.append("")
    return L


def render(res: dict) -> str:
    """Verdict tables, then the Gate 8 judge's per-case detail and performance sections (its gate header and eoh cut off)."""
    dummy = {"labels": [], "ev_labels": [], "gate": "", "shift_case_judged": "", "verdicts": {}, "eoh": None,
             "cases": res["cases"], "perf": res["perf"]}
    full = j8.render(dummy)
    detail = full[full.index("## rts_gmlc_x_"):full.index("## my.eoh")]
    return "\n".join(verdict_tables(res)) + "\n" + detail + full[full.index("## Performance"):]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--emit", action="store_true", help="also print the JSON as base64 gzip lines `C82B64 <n> <chunk>`")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res = judge(a.root)
    print(render(res))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str))
    if a.emit:
        b64 = base64.b64encode(gzip.compress(json.dumps(res, default=str).encode())).decode()
        for i in range(0, len(b64), 3000):
            print(f"C82B64 {i // 3000:04d} {b64[i:i + 3000]}")
        print("C82B64 END")
    return {"PASS": 0, "FAIL": 1}.get(res["result"], 2)


if __name__ == "__main__":
    sys.exit(main())
