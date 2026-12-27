"""G9-11: F7-R-2 re-judge, scarcity rent as a range (docs/gates/gate-9.md section 7; docs/benchmarks.md section 6.1).

  job NAME --x0 X0_OUT [--base ARTIFACT] --out DIR
      One job of `res_run.py matrix f7r2`: DIR/rep16 (the expansion run) and DIR/fy (its fleet, full chronology), both copied from
      ARTIFACT or solved here (with reserves on, from the basis of the reserves-off twin); then DIR/minus and DIR/plus (-1 / +1 MW
      of pk, from the FY basis). pk and C^fix are the Q17r terms of X0_OUT. Q20i goes to fy/summary.json `q20i` and the log.
  judge ROOT [--out verdict.md]
      ROOT/<run_id>/g9-res-<job>/..., the f7r2 run and the `all` run with the X0 runs. Q20i is computed again from the tables.
      Exit code: 1 if a judged line is FAIL, else 2 if one is NOT RUN, else 0.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import q20i                      # noqa: E402
import res_judge as j            # noqa: E402
import res_run                   # noqa: E402

PASS, FAIL, NOT_RUN = j.PASS, j.FAIL, j.NOT_RUN
MODES = ("rep16", "fy", "minus", "plus")
CASES = (f"{res_run.X}_lcstor", j.ONE_ZONE, res_run.ALT)              # the three cases of the restriction rule
LABELS = {("off", "na"): "off", ("S1", "O2"): "O2", ("S1", "O8"): "O8"}
BASE_SETTING = "n16-k4-h100"
Q20_MAX = 0.15
STORAGE = "storage value/MW: not lifted (battery ±1 MW test not run; carried)"
TABLES = (*j.EXPANSION_TABLES, "reserve_price_setter")


def measure(objectives: dict[str, pd.DataFrame], cfix: float) -> dict:
    """Q20i from the `objective` tables of the three FY runs. The LP objective is convex in the MW with the tie-break cost in it, and
    Z^op leaves that cost out: R^- >= R^+ holds up to its second difference, which is added to the solver tolerance."""
    z = [q20i.z_op(objectives[m]) for m in ("minus", "fy", "plus")]
    tie = [float(objectives[m].query("component == 'reserve_tiebreak'")["value_usd_yr"].sum()) for m in ("minus", "fy", "plus")]
    tol = q20i.CONVEX_REL * max(abs(z[1]), 1.0) + max(0.0, tie[0] - 2 * tie[1] + tie[2])
    return q20i.q20i(*z, cfix, convex_tol=tol)


# ---------------------------------------------------------------------------------------------------------------- job
def cmd_job(args: argparse.Namespace) -> int:
    spec = next(s for s in res_run.f7r2_jobs() if s["name"] == args.name)
    out, one = args.out, [spec["set"], spec["curve"]]

    def run(pset: list[str], dest: Path, *extra: str) -> None:
        cmd = [sys.executable, str(Path(res_run.__file__)), "run", spec["case"], *pset, "--out", str(dest), "--time-limit", str(spec["limit_s"]), *extra]
        if subprocess.run(cmd).returncode:
            log = dest / "run.log"
            raise SystemExit(f"{dest.name} failed\n" + ("\n".join(log.read_text(errors="replace").splitlines()[-80:]) if log.exists() else ""))

    if args.base:
        for mode in ("rep16", "fy"):
            shutil.copytree(args.base / mode, out / mode)
    else:
        with tempfile.TemporaryDirectory() as twin:
            build = ["--mode", spec["mode"], *spec["args"].split()]
            if spec["set"] != "off":
                run(["off", "na"], Path(twin), *build)
                build += ["--warm-from", twin]
            run(one, out / "rep16", *build)
        run(one, out / "fy", "--fixed-fleet", str(out / "rep16"))
    for mode, delta in (("minus", -1), ("plus", 1)):
        run(one, out / mode, "--fixed-fleet", str(out / "rep16"), "--delta-mw", str(delta), "--pk-from", str(args.x0), "--warm-from", str(out / "fy"))
    pk = json.loads((out / "minus" / "summary.json").read_text())["q20i"]
    result = measure({m: res_run.read_table(out / m, "objective") for m in ("minus", "fy", "plus")}, pk["cfix_usd_mw_yr"]) | {"pk": pk["pk"], "x0_job": spec["x0_job"]}
    path = out / "fy" / "summary.json"
    path.write_text(json.dumps(json.loads(path.read_text()) | {"q20i": result}, indent=2))
    print(f"Q20I {args.name}: " + json.dumps(result))
    return 0


# -------------------------------------------------------------------------------------------------------------- rules
def verdicts(o: dict) -> tuple[str, str]:
    """((a) distance, (b) width). A range that is not convex is a bug (benchmarks 6.1): neither part can pass."""
    return tuple(PASS if o[k] and o["convex"] else FAIL for k in ("pass_a", "pass_b"))


def narrower(off: dict, on: dict) -> str:
    """Is the range narrower with the ORDC on? Differences inside the solver noise of the two widths are no difference."""
    change = (on["r_minus"] - on["r_plus"]) - (off["r_minus"] - off["r_plus"])
    noise = 2 * (off["convex_tol"] + on["convex_tol"])
    return "same" if abs(change) <= noise else "yes" if change < 0 else "no"


def restriction(a: list[str], b: list[str], crit8: str, q21: str) -> str:
    """Scarcity revenue, section 7: lifts if (a) and (b) pass with O2 on all three cases, criterion 8 holds and Q21 passes; (a) without
    (b): range only. Criterion 8 failing means the cases cannot support a decision (gate-9.md section 6 item 8): nothing changes."""
    if not a or not b or NOT_RUN in (*a, *b, crit8):
        return "NOT DECIDED (a needed run is missing)"
    if crit8 != PASS or any(v != PASS for v in a):
        return "STAYS RESTRICTED"
    if any(v != PASS for v in b):
        return "RANGE ONLY"
    if q21 == NOT_RUN:
        return "NOT DECIDED (a needed run is missing)"
    return "LIFTED" if q21 == PASS else "STAYS RESTRICTED"


def width_by_class(setter: pd.DataFrame, zone: pd.Series, share: pd.Series, mc: pd.Series, shed: set, priced: set) -> pd.DataFrame:
    """Rent range of 1 MW of pk by kind of hour and price-setter class, from the FY price intervals: w (max(0, hi - MC) - max(0, lo - MC)).
    `zone`, `share` (of the MW) and `mc` by pk resource. Hours are taken one by one, so links between hours (storage) are not seen."""
    t = setter[(setter["price_hi"] - setter["price_lo"]) > 1e-6]
    parts = []
    for r in share.index:
        h = t[t["zone"] == zone[r]]
        rent = lambda col: (h[col] - mc[r]).clip(lower=0.0)  # noqa: E731, B023
        parts.append(h.assign(usd_mw_yr=(rent("price_hi") - rent("price_lo")) * h["weight_hours"] * share[r]))
    rows = pd.concat(parts)
    rows = rows[rows["usd_mw_yr"] > 1e-6]
    hour = list(zip(rows["period_id"], rows["t"]))
    rows = rows.assign(kind=["unserved" if h in shed else "reserve priced" if h in priced else "other" for h in hour], hour=[f"{p}/{t}" for p, t in hour])
    return rows.groupby(["kind", "primary_class"]).agg(
        hours=("hour", "nunique"), usd_mw_yr=("usd_mw_yr", "sum"), lo=("price_lo", "min"), hi=("price_hi", "max"),
        which=("hour", lambda s: ", ".join(sorted(set(s))[:6]) + (" ..." if s.nunique() > 6 else ""))).reset_index().sort_values("usd_mw_yr", ascending=False)


# -------------------------------------------------------------------------------------------------------------- judge
def folders(root: Path) -> dict[str, tuple[str, Path]]:
    """{job: (run id, artifact folder)}, the largest run id wins."""
    out: dict[str, tuple[str, Path]] = {}
    for path in root.glob("*/g9-res-*"):
        name, run_id = path.name.removeprefix("g9-res-"), path.parent.name
        if name not in out or (len(run_id), run_id) > (len(out[name][0]), out[name][0]):
            out[name] = (run_id, path)
    return out


def case_of(spec: dict) -> str:
    return res_run.ALT if spec["case"] == res_run.ALT_CASE else spec["case"].removesuffix("_res")


def judge_job(spec: dict, runs: dict, x0: j.Artifact | str) -> dict | str:
    """Q20i of one job from its tables, the pointwise Q20 and the width by class; a string says why it cannot be judged."""
    for k, a in (*runs.items(), ("x0", x0)):
        verdict, text = j.health_line(a)
        if verdict != PASS:
            return f"{k}: {text}"
    case = case_of(spec)
    terms = j.q5b.q17r_inputs(j.expansion_run(x0, case), float(j.case_config(case)["voll_usd_mwh"]))
    for mode, delta in (("minus", -1.0), ("plus", 1.0)):               # the re-solves moved the right MW
        s = runs[mode].summary.get("q20i") or {}
        if s.get("pk") != terms["pk"] or abs(s.get("cfix_usd_mw_yr", 0.0) / terms["cfix_pk"] - 1) > 1e-9 or abs(sum(s["deltas_mw"].values()) - delta) > 1e-9:
            return f"{mode}: re-solve used {s}, X0 gives pk {terms['pk']}, C_fix {terms['cfix_pk']:,.2f}"
    o = measure({m: runs[m].table("objective") for m in ("minus", "fy", "plus")}, terms["cfix_pk"])
    fy, share = runs["fy"], pd.Series(runs["plus"].summary["q20i"]["deltas_mw"])
    rents = fy.table("rents").set_index("resource_id").reindex(share.index)
    disp, res = fy.table("dispatch"), j.expansion_run(fy, case).res.set_index("resource_id")
    weight = fy.table("zone_hourly").drop_duplicates(["period", "t"]).set_index(["period", "t"])["weight_hours"]
    disp = disp[disp["resource"].isin(share.index)]
    mwh = (disp["g_mw"] * weight.reindex(pd.MultiIndex.from_frame(disp[["period", "t"]])).to_numpy()).groupby(disp["resource"]).sum().reindex(share.index)
    mc = (rents["variable_cost"] / mwh.where(mwh > 0)).fillna(terms["mc_pk"])
    zh = fy.table("zone_hourly")
    keys = lambda t: set(zip(t["period"], t["t"]))  # noqa: E731
    priced = keys(fy.table("reserve_prices").query("price_usd_mwh > @fy.theta")) if spec["set"] != "off" else set()
    table = width_by_class(fy.table("price_setter"), res["zone"], share, mc, keys(zh[zh["unserved_mw"] > j.UNSERVED_TOL]), priced)
    rent = float((rents["rent_cap_usd_mw_yr"] * share).sum())
    new = j.new_mw(runs["rep16"]).get(terms["pk"], 0.0)
    return o | {"pk": terms["pk"], "rent": rent, "x_mw": new, "x0_mw": terms["x_pk"], "table": table, "q21": j.judge_q21(fy, x0) if spec["set"] != "off" else None}


def judge(root: Path) -> tuple[str, int]:
    found = folders(root)
    lines: list[str] = []
    results: dict[tuple, dict | str] = {}
    with tempfile.TemporaryDirectory() as tmp:
        def get(job: str, mode: str) -> j.Artifact | str:
            key = f"{job}/{mode}"
            return j.load(key, {key: (found[job][0], found[job][1] / mode)} if job in found else {}, Path(tmp), TABLES)

        x0s: dict[str, j.Artifact | str] = {}
        for spec in res_run.f7r2_jobs():
            x0 = x0s.setdefault(spec["x0_job"], get(spec["x0_job"], "x0"))
            runs = {m: get(spec["name"], m) for m in MODES}
            key = (case_of(spec), spec["name"].partition("f7r2-")[2], LABELS[spec["set"], spec["curve"]])
            try:
                results[key] = judge_job(spec, runs, x0)
            except (KeyError, ValueError, TypeError, OSError) as exc:
                results[key] = f"not computable ({type(exc).__name__}: {exc})"
            shutil.rmtree(Path(tmp) / spec["name"], ignore_errors=True)
        crit8 = {c: j.nonvacuous(a.summary) if not isinstance(a, str) else (NOT_RUN, a)
                 for c in j.FULL_SIZE for a in [get(j.job_name(c, "S1", "x0"), "x0")]}
        q21 = {c: j.judge_q21(get(j.job_name(c, "S1", "rep16"), "fy"), get(j.job_name(c, "S1", "x0"), "x0")) for c in j.EXPANSION_CASES}

    ab = lambda key: (NOT_RUN, NOT_RUN) if isinstance(results.get(key, ""), str) else verdicts(results[key])  # noqa: E731
    say = lines.append
    say("\n## Q20i per run (R-, R+, C_fix in $/MW-yr; limits: distance 0.15, width 0.30)\n")
    say("O8 has no X0 run: pk and C_fix come from the S1/O2 X0 of the same case. Gap in MW: 0 when C_fix is inside the range, else more than the 1 MW tested.\n")
    say("| case | setting | set | pk | R+ | R- | C_fix | (a) distance | (b) width | pointwise Q20 (reported) | gap MW | pk MW X / X0 |\n|" + "---|" * 12)
    for key, o in results.items():
        if isinstance(o, str):
            say(f"| {' | '.join(key)} | **NOT RUN** | {o} |" + " |" * 7)
            continue
        a, b = ab(key)
        q20 = (o["rent"] - o["cfix"]) / o["cfix"]
        gap = "0" if o["distance"] == 0 else "> 1"
        say(f"| {' | '.join(key)} | {o['pk']} | {o['r_plus']:,.0f} | {o['r_minus']:,.0f} | {o['cfix']:,.0f} | {o['distance']:.3f} **{a}** | {o['width']:.3f} **{b}** | "
            f"{o['rent']:,.0f} ({q20:+.1%}, {'inside' if abs(q20) <= Q20_MAX else 'outside'} 15 %) | {gap} | {o['x_mw']:,.1f} / {o['x0_mw']:,.1f} |"
            + ("" if o["convex"] else " **R- < R+: BUG**"))
    say("\n## Is the range narrower with the ORDC on? (width / C_fix)\n")
    say("| case | setting | off | O2 | O8 | narrower with O2 | narrower with O8 |\n|" + "---|" * 7)
    for case, setting in dict.fromkeys(k[:2] for k in results):
        got = {s: results.get((case, setting, s)) for s in ("off", "O2", "O8")}
        width = [f"{o['width']:.3f}" if isinstance(o, dict) else "not in the matrix" if o is None else NOT_RUN for o in got.values()]
        answer = [narrower(got["off"], got[s]) if isinstance(got["off"], dict) and isinstance(got[s], dict) else "" for s in ("O2", "O8")]
        say(f"| {case} | {setting} | {' | '.join([*width, *answer])} |")
    say("\n## Which hours carry the width (price intervals of the FY run, for 1 MW of pk)\n")
    say("Hours one by one; `closure` = their sum / the measured width. Far from 100 %: hours are linked, or the interval of an hour is not reported.\n")
    say("| case | setting | set | kind of hour | price-setter class | hours | $/MW-yr | price range $/MWh | period/hour | closure |\n|" + "---|" * 10)
    for key, o in results.items():
        if isinstance(o, dict):
            width = o["r_minus"] - o["r_plus"]
            closure = f"{o['table']['usd_mw_yr'].sum() / width:.0%}" if width > o["convex_tol"] else "no width"
            for r in o["table"].itertuples():
                say(f"| {' | '.join(key)} | {r.kind} | {r.primary_class} | {r.hours} | {r.usd_mw_yr:,.0f} | {r.lo:,.1f} to {r.hi:,.1f} | {r.which} | {closure} |")
            if o["table"].empty:
                say(f"| {' | '.join(key)} | none | | 0 | 0 | | | {closure} |")
    say("\n## Q21 (V_FY against V_X0, S1/O2)\n")
    say("| case | setting | value | limit | verdict |\n|" + "---|" * 5)
    for case, (value, limit, verdict) in q21.items():
        say(f"| {case} | {BASE_SETTING} | {value} | {limit} | **{verdict}** |")
    alt_q21 = {}
    for (case, setting, s), o in results.items():
        if s == "O2" and setting != BASE_SETTING:
            value, limit, verdict = (o, "", NOT_RUN) if isinstance(o, str) else o["q21"]
            alt_q21[setting] = verdict
            say(f"| {case} | {setting} | {value} | {limit} | **{verdict}** |")

    base = [ab((c, BASE_SETTING, "O2")) for c in CASES]
    hold8, hold21 = j.combine([v for v, _ in crit8.values()]), j.combine([v for _, _, v in q21.values()])
    final = restriction([a for a, _ in base], [b for _, b in base], hold8, hold21)
    say("\n## If the alternate year used another shoulder setting (reported; the frozen setting is (16, 4))\n")
    say("| setting | (a) | (b) | Q21 | rule would give |\n|" + "---|" * 5)
    rest = [v for c, (_, _, v) in q21.items() if c != res_run.ALT]
    for setting, v21 in alt_q21.items():
        a, b = ab((res_run.ALT, setting, "O2"))
        would = restriction([*(x for x, _ in base[:2]), a], [*(x for _, x in base[:2]), b], hold8, j.combine([*rest, v21]))
        say(f"| {setting} | {a} | {b} | {v21} | {would} |")
    head = ["# F7-R-2 re-judge (G9-11; gate-9.md section 7)", "", f"Run ids: {sorted({r for r, _ in found.values()})}; "
            f"usable {sum(isinstance(o, dict) for o in results.values())} of {len(results)} runs.", "", "## Restriction verdict", ""]
    head += [f"- {c} with O2: (a) **{a}**, (b) **{b}**" for c, (a, b) in zip(CASES, base)]
    head += [f"- criterion 8, {c}: **{v}** ({text})" for c, (v, text) in crit8.items()]
    head += [f"- Q21 over the four C9-3 cases: **{hold21}**", f"- **scarcity revenue: {final}**", f"- **{STORAGE}**"]
    judged = [v for pair in base for v in pair] + [hold8, hold21]
    judged += [NOT_RUN for o in results.values() if isinstance(o, str)]             # a run the paragraph asks for
    return "\n".join([*head, *lines]) + "\n", 1 if FAIL in judged else 2 if NOT_RUN in judged else 0


def main(argv: list[str]) -> int:
    top = argparse.ArgumentParser(description=__doc__)
    sub = top.add_subparsers(dest="command", required=True)
    p = sub.add_parser("job")
    p.add_argument("name")
    p.add_argument("--x0", type=Path, required=True)
    p.add_argument("--base", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p = sub.add_parser("judge")
    p.add_argument("root", type=Path)
    p.add_argument("--out", type=Path)
    args = top.parse_args(argv)
    if args.command == "job":
        return cmd_job(args)
    text, code = judge(args.root)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
