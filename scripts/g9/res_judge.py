"""G9-9 judge of C9-1 and C9-2 (docs/gates/gate-9.md section 6, criteria 1-5) over the artifacts of gate9-reserves.yml.

  python scripts/g9/res_judge.py ROOT [--out verdict.md]
ROOT holds `<run_id>/g9-res-<job>/<mode>/{summary.json, run/*.csv.gz, run/run.json}`. A job found under several run ids is
taken from the largest id. Every check line says PASS, FAIL, REPORTED or NOT RUN; a missing or unusable artifact is NOT RUN,
never a pass. Exit code: 1 if any line is FAIL, else 2 if a judged criterion is NOT RUN, else 0. Lines that have no code or
case yet (S3 + proxy, the VRE-eligible sensitivity) are NOT RUN and listed as such; they do not set the exit code.

Amendment 2 of gate-9.md: judged sets are off and S1; an S3 artifact is checked where one is present and never required.
Costs are Z_net (objective total less the tie-break component), a priced hour is lambda > theta_lambda = tol_pi + 1.5 eps_0
(formulation 7.3.16 B; 0.01 for a run without a tie-break cost), and the Q21 value sums priced hours only. Tables of a pooled
run are split to the members (`pool_members.csv`) before they meet the case's resource ids.

C9-1 compares the 336-hour PLEXOS window (blocks p063..p067) cut from the full-year fixed-fleet runs: the px cases have no
storage and reserve ramps do not link hours, so hours are independent and the cut equals the window run. The Gate 4 metrics
are computed by the Gate 4 harness tests/rts_compare.py, the Q-metrics by the Gate 5 harness tests/test_gate5_comparison.py.
"""
from __future__ import annotations

import argparse
import gzip
import json
import shutil
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS / "g9"), str(REPO / "tests")]
import g5pdc as g                          # noqa: E402
import pool_tables                         # noqa: E402
import res_run                             # noqa: E402
import rts_compare as rc                   # noqa: E402
import test_gate5_comparison as t5         # noqa: E402

PASS, FAIL, REPORTED, NOT_RUN = "PASS", "FAIL", "REPORTED", "NOT RUN"
Z_REL = 1e-7                               # C9-1 criterion 1
UNSERVED_TOL = 1e-6                        # MWh, solver zero
VACUOUS_SHARE = 0.001                      # priced hours are fewer than 0.1 % of hours
G1_SLACK_PP = 0.5
NSTAR = 12
SETS = ("off", "S1")                       # judged (gate-9.md amendment 2 (a))
OPTIONAL_SET = "S3"                        # checked where an artifact exists
WINDOW_CASES = {"rts_gmlc_px": "alltx", "rts_gmlc_px_cp": "notx"}
# Stored Gate 4 values (reports/gate-4-evidence.md sections 2 and 4: runs R4-Z and R4-C), two decimals as stored.
STORED_C1_PCT = {"rts_gmlc_px": 7.10, "rts_gmlc_px_cp": 7.14}
STORED_G1_PP = {
    "rts_gmlc_px": dict(coal=8.44, gas_cc=10.36, gas_ct=1.19, oil=0.02, nuclear=0.01, hydro=0.0, wind=0.60, pv=0.14, rtpv=0.0),
    "rts_gmlc_px_cp": dict(coal=8.37, gas_cc=10.29, gas_ct=1.18, oil=0.02, nuclear=0.01, hydro=0.0, wind=0.55, pv=0.19, rtpv=0.0)}
UC_LABEL = "expected gap: UC"


# ------------------------------------------------------------------------------------------------------------ small rules
def monotone(z: list[tuple[str, float | None]], rel: float = Z_REL) -> list[tuple[str, str, str]]:
    """(label, verdict, numbers) per neighbouring pair of [(set, Z)]: Z_a <= Z_b within rel; a missing Z is NOT RUN."""
    out = []
    for (a, za), (b, zb) in zip(z, z[1:]):
        label = f"Z_{a} <= Z_{b}"
        if za is None or zb is None:
            out.append((label, NOT_RUN, f"Z_{a} = {za}, Z_{b} = {zb}"))
        else:
            gap = (za - zb) / abs(zb)
            out.append((label, PASS if gap <= rel else FAIL, f"{za:,.2f} vs {zb:,.2f}; (Z_{a} - Z_{b})/Z_{b} = {gap:.3e}"))
    return out


def priced_share(prices: pd.DataFrame, theta: float = res_run.TOL_PI) -> tuple[float, float]:
    """(weighted hours with some lambda > theta, their share of all weighted hours) from a `reserve_prices` table."""
    hour = [c for c in ("year", "period", "t") if c in prices.columns]
    hours = prices.drop_duplicates(hour)["weight_hours"].sum()
    priced = prices[prices["price_usd_mwh"] > theta].drop_duplicates(hour)["weight_hours"].sum()
    return float(priced), float(priced / hours)


def vacuous(shares: list[float]) -> bool:
    """A reserve set is vacuous when hours are priced in < 0.1 % of hours in every run it is judged on."""
    return bool(shares) and all(s < VACUOUS_SHARE for s in shares)


def combine(verdicts: list[str]) -> str:
    if FAIL in verdicts:
        return FAIL
    if NOT_RUN in verdicts or not verdicts:
        return NOT_RUN
    return PASS if PASS in verdicts else REPORTED


# ------------------------------------------------------------------------------------------------------------ artifacts
@dataclass
class Artifact:
    name: str
    run_id: str
    summary: dict
    run: dict
    dir: Path                              # unpacked tables (plain CSV)

    def table(self, name: str) -> pd.DataFrame:
        return pd.read_csv(self.dir / f"{name}.csv")

    @property
    def z(self) -> float:
        """Z_net: the objective total less the tie-break cost (a run without one reports the total only)."""
        return float(self.run.get("z_net_usd_yr", self.run["z_total_usd_yr"]))

    @property
    def theta(self) -> float:
        """Priced-hour threshold; an artifact from before the tie-break cost has none stored."""
        return float(self.summary.get("priced_threshold_usd_mwh", res_run.TOL_PI))


def find(root: Path) -> dict[str, tuple[str, Path]]:
    """{job name: (run id, mode folder)}; the largest run id wins."""
    out: dict[str, tuple[str, Path]] = {}
    for path in root.rglob("summary.json"):
        art = path.parent.parent
        if not art.name.startswith("g9-res-"):
            continue
        job, run_id = art.name.removeprefix("g9-res-"), art.parent.name
        key = (len(run_id), run_id)
        if job not in out or key > (len(out[job][0]), out[job][0]):
            out[job] = (run_id, path.parent)
    return out


def load(name: str, found: dict, work: Path) -> Artifact | str:
    """The artifact of a job, or the reason it cannot be used. A run with a failing health check is used (and reported);
    a run without an optimal solution or without its tables is not."""
    if name not in found:
        return "no artifact"
    run_id, folder = found[name]
    try:
        summary = json.loads((folder / "summary.json").read_text())
        run_file = folder / "run" / "run.json"
        if summary.get("status") not in ("ok", "health_fail") or not run_file.exists():
            return f"run {run_id}: status {summary.get('status')!r}, {summary.get('message', '')}".strip(", ")
        run = json.loads(run_file.read_text())
        dest = work / name
        dest.mkdir(parents=True, exist_ok=True)
        for packed in (folder / "run").glob("*.csv*"):
            with (gzip.open if packed.suffix == ".gz" else open)(packed, "rb") as src, \
                    (dest / packed.name.removesuffix(".gz")).open("wb") as sink:
                shutil.copyfileobj(src, sink)
        members = pool_tables.read_members(dest)
        for table in (() if members is None else pool_tables.EXTENSIVE):
            path = dest / f"{table}.csv"
            if path.exists():
                pool_tables.by_member(table, pd.read_csv(path), members).to_csv(path, index=False)
        need = ["objective", "zone_hourly", "dispatch", "periods", "price_setter", "price_setter_summary", "block_map"]
        if summary.get("set") != "off":
            need += ["reserve_prices", "reserve_awards"]
        missing = [n for n in need if not (dest / f"{n}.csv").exists()]
        if missing:
            return f"run {run_id}: tables missing {missing}"
        return Artifact(name, run_id, summary, run, dest)
    except (OSError, ValueError, KeyError) as exc:
        return f"run {run_id}: unreadable ({type(exc).__name__}: {exc})"


def job_name(case: str, pset: str, tag: str = "") -> str:
    return res_run.job(f"{case}", pset, tag=tag)["name"]


def sets_of(runs: dict, case: str, tag: str = "") -> list[str]:
    """The judged sets, and the optional one where it has an artifact."""
    return [*SETS, *([OPTIONAL_SET] if job_name(case, OPTIONAL_SET, tag) in runs else [])]


def health_line(a: Artifact | str) -> tuple[str, str]:
    """Every run: status ok, no failing health check, UNEXPLAINED = 0 for energy and (reserves on) reserve."""
    if isinstance(a, str):
        return NOT_RUN, a
    s = a.summary
    counts = s.get("health_counts") or {}
    energy, reserve = s.get("unexplained_energy_hours"), s.get("unexplained_reserve_hours")
    off = s.get("set") == "off"
    ok = (s.get("status") == "ok" and counts.get("fail", 0) == 0 and bool(counts) and energy is not None and energy <= 1e-9
          and (off or (reserve is not None and reserve <= 1e-9)))
    warns = [x["check_id"] for x in s.get("health_not_pass", [])]
    return PASS if ok else FAIL, (f"status {s.get('status')}, health {counts}, warn/fail {warns}, UNEXPLAINED energy {energy} h, "
                                  f"reserve {'n/a' if off else reserve} h; run {a.run_id}")


# ------------------------------------------------------------------------------------------------------------ prices
def system_prices(a: Artifact, window: bool = False, load_weighted: bool = True) -> dict:
    """Load-weighted mean energy price with its low and high ends (formulation 4.1; DECISIONS 154): an hour with
    price_lo < price_hi enters at that end, every other hour at the solver price."""
    zh, ps = a.table("zone_hourly"), a.table("price_setter")
    ps = ps.rename(columns={"period_id": "period"})[["zone", "period", "t", "price_lo", "price_hi"]]
    m = zh.merge(ps, on=["zone", "period", "t"], how="left")
    if window:
        m = m[pd.MultiIndex.from_frame(m[["period", "t"]]).isin(rc.window_index())]
    weight = (m["demand_mw"] if load_weighted else 1.0) * (pd.Series(1.0, index=m.index) if window else m["weight_hours"])
    wide = m["price_lo"] < m["price_hi"]
    mean = {k: float(np.dot(v, weight) / weight.sum()) for k, v in (
        ("lo", m["lmp_usd_mwh"].mask(wide, m["price_lo"])), ("mid", m["lmp_usd_mwh"]),
        ("hi", m["lmp_usd_mwh"].mask(wide, m["price_hi"])))}
    return mean | {"nonunique_zone_hours": int(wide.sum())}


def price_text(p: dict) -> str:
    return f"{p['mid']:.4f} (mean_lo {p['lo']:.4f}, mean_hi {p['hi']:.4f})"


def range_lines(a: Artifact) -> list[str]:
    """run.json `price_range` (full year of the run), one row per zone and per reserve product x area."""
    out = []
    for r in a.run.get("price_range") or []:
        key = r.get("zone") or f"{r.get('product')} {r.get('area')}"
        fmt = lambda v: "inf" if v is None else f"{v:.4f}"
        out.append(f"| {a.name} | {key} | {fmt(r['mean_lo'])} | {fmt(r['mean_solver'])} | {fmt(r['mean_hi'])} | "
                   f"{r['hours_nonunique']:g} |")
    return out


# ------------------------------------------------------------------------------------------------------------ report
class Report:
    def __init__(self) -> None:
        self.lines: list[str] = []
        self.verdicts: dict[str, list[str]] = {}
        self.pending: list[str] = []          # declared not-buildable lines, outside the exit code
        self.vacuous: list[str] = []          # reserve sets of C9-2 that never bind

    def say(self, text: str = "") -> None:
        self.lines.append(text)

    def check(self, crit: str, verdict: str, text: str) -> None:
        self.say(f"- **{verdict}** {text}")
        self.verdicts.setdefault(crit, []).append(verdict)

    def not_built(self, text: str) -> None:
        self.say(f"- **{NOT_RUN}** {text}")
        self.pending.append(text)


def judge_c91(rep: Report, runs: dict) -> None:
    rep.say("\n## C9-1 fixed fleet, 336-h window (rts_gmlc_px, rts_gmlc_px_cp; full-year runs cut to the window)")
    rep.say("\n### Criterion 1: Z_off <= Z_S1 (<= Z_S3) (rel 1e-7; full-year Z_net of each run)")
    for case in WINDOW_CASES:
        arts = {s: runs[job_name(case, s)] for s in sets_of(runs, case)}
        for label, verdict, text in monotone([(s, None if isinstance(a, str) else a.z) for s, a in arts.items()]):
            rep.check("C9-1.1", verdict, f"{case}: {label}: {text}")
    rep.not_built("Z_S1 <= Z_S1+proxy: not run (G9-13/G9-14, no online_proxy code yet)")

    rep.say("\n### Criterion 2: Gate 4 cost gap C1 <= stored, tech-share gaps G1 <= stored + 0.5 pp")
    for case, variant in WINDOW_CASES.items():
        base = case
        px = rc.tech_shares(rc.ref_wide(variant, "generation"), base)
        for s in sets_of(runs, case):
            a = runs[job_name(case, s)]
            judged = s != "off"
            if isinstance(a, str):
                rep.check("C9-1.2", NOT_RUN if judged else REPORTED, f"{case} {s}: {a}")
                continue
            tables = {n: a.table(n) for n in ("dispatch", "zone_hourly")}
            cm = rc.c_metrics(rc.z_our(tables, base), variant, base)
            c1 = 100.0 * cm["c1_gap"]
            stored = STORED_C1_PCT[case]
            verdict = (PASS if round(c1, 2) <= stored else FAIL) if judged else REPORTED
            note = "" if judged else " (reproduction of the stored run, not judged)"
            rep.check("C9-1.2", verdict, f"{case} {s}: C1 = {c1:.4f} % vs stored {stored:.2f} %{note}; Z_our(window) = "
                                         f"{cm['Z_our']:,.0f}, C^PX_our = {cm['C_px_our']:,.0f}; C0 (Z_our <= C^PX) "
                                         f"{'holds' if cm['c0_ok'] else 'does not hold (PLEXOS dispatch carries no reserve rows of ours)'}")
            ours = rc.tech_shares(rc.run_dispatch(tables, base), base)
            gap = (ours - px).abs() * 100.0
            limit = pd.Series(STORED_G1_PP[case]) + G1_SLACK_PP
            bad = [t for t in rc.GROUPS if round(float(gap[t]), 2) > round(float(limit[t]), 2)]
            detail = ", ".join(f"{t} {gap[t]:.2f}/{limit[t]:.2f}" for t in rc.GROUPS)
            rep.check("C9-1.2", (FAIL if bad else PASS) if judged else REPORTED,
                      f"{case} {s}: G1 abs gap pp / limit: {detail}" + (f"; over: {bad}" if bad and judged else ""))

    rep.say("\n### Criterion 3: unserved energy 0 (window)")
    for case in WINDOW_CASES:
        for s in sets_of(runs, case):
            a = runs[job_name(case, s)]
            if isinstance(a, str):
                rep.check("C9-1.3", NOT_RUN if s != "off" else REPORTED, f"{case} {s}: {a}")
                continue
            zh = a.table("zone_hourly")
            window = rc.g2_unserved_mwh({"zone_hourly": zh})
            year = float((zh["unserved_mw"] * zh["weight_hours"]).sum())
            verdict = REPORTED if s == "off" else (PASS if abs(window) <= UNSERVED_TOL and abs(year) <= UNSERVED_TOL else FAIL)
            rep.check("C9-1.3", verdict, f"{case} {s}: unserved {window:.6g} MWh in the window, {year:.6g} MWh in the year")

    rep.say(f"\n### Reported: PLEXOS price comparison (window, $/MWh), label `{UC_LABEL}`")
    for case, variant in WINDOW_CASES.items():
        ref = rc.lmp_report(rc.px_price(variant, "area"))
        for s in sets_of(runs, case):
            a = runs[job_name(case, s)]
            if isinstance(a, str):
                rep.check("C9-1.r", NOT_RUN, f"{case} {s}: {a}")
                continue
            ours = rc.lmp_report(rc.run_zone_hourly({"zone_hourly": a.table("zone_hourly")}, "lmp_usd_mwh"))
            q = lambda r: ", ".join(f"q{int(k * 100):02d} {v:.2f}" for k, v in r["quantiles"].items() if k in (0.05, 0.5, 0.95, 0.99))
            rep.check("C9-1.r", REPORTED, f"{case} {s} ({UC_LABEL}): load-weighted mean {price_text(system_prices(a, True))}; "
                                          f"simple area mean {price_text(system_prices(a, True, False))} vs PLEXOS {ref['mean']:.4f}; ours {q(ours)}; "
                                          f"PLEXOS {q(ref)}")

    rep.say("\n### Reported: priced hours (lambda > theta) and reserve awards by tech (full year of the run)")
    for case in WINDOW_CASES:
        tech = pd.read_csv(REPO / "cases" / case / "resources.csv").set_index("resource_id")["tech"]
        for s in sets_of(runs, case)[1:]:
            a = runs[job_name(case, s)]
            if isinstance(a, str):
                rep.check("C9-1.r", NOT_RUN, f"{case} {s}: {a}")
                continue
            prices = a.table("reserve_prices")
            hours, share = priced_share(prices, a.theta)
            awards = a.table("reserve_awards").merge(prices[["period", "t", "weight_hours"]].drop_duplicates(), on=["period", "t"])
            awards = awards.assign(tech=awards["resource_id"].map(tech), mwh=awards["award_mw"] * awards["weight_hours"])
            by = awards.groupby(["product", "tech"])["mwh"].sum() / float(prices.drop_duplicates(["period", "t"])["weight_hours"].sum())
            text = "; ".join(f"{p}: " + ", ".join(f"{t} {v:.1f}" for t, v in by.loc[p].items() if v > 0.05)
                             for p in by.index.get_level_values(0).unique())
            rep.check("C9-1.r", REPORTED, f"{case} {s}: lambda > {a.theta:g} in {hours:g} weighted h ({100 * share:.3f} %)"
                                          f"{' (below 0.1 %)' if share < VACUOUS_SHARE else ''}; mean award MW by tech {text}")
    rep.not_built("sensitivity with VRE eligible: not run (the eligibility table marks VRE ineligible with capability 0; "
                  "no VRE capability data or case yet)")


def gate5_run(a: Artifact) -> t5.Run:
    res = pd.read_csv(REPO / "cases" / "rts_gmlc" / "resources.csv")
    return t5.Run(a.dir, res[["resource_id", "zone", "type", "tech"]])


def q_metrics(c: t5.Run, r0: t5.Run) -> list[tuple[str, bool, str]]:
    """The judged Gate 5 metrics of a fixed-fleet C(n) against R0 (benchmarks section 6, row G5; thresholds in t5.LIM)."""
    def scalar(o: dict) -> tuple[bool, str]:
        return o["ok"], f"{o['value']:.4f} (limit {o['limit']})"

    def frame(t: pd.DataFrame, col: str, limit: float) -> tuple[bool, str]:
        worst = t[col].astype(float).max()
        return bool(t["ok"].all()), f"max {worst:.4f} (limit {limit})"

    def storage(t: pd.DataFrame, limit: float) -> tuple[bool, str]:
        judged = t[t["judged"]]
        if judged.empty:
            return True, "no storage resource above the 0.1 % revenue floor"
        return bool(t["ok"].all()), f"max rel {judged['rel'].max():.4f} (limit {limit}), {len(judged)} judged"

    todo = [
        ("Q1 variable cost", lambda: scalar(t5.q1(c, r0))),
        ("Q4 net-load duration W1", lambda: scalar(t5.q4(c))),
        ("Q5 peak net load", lambda: scalar(t5.q5(c))),
        ("Q6 generation share pp", lambda: frame(t5.q6(c, r0), "abs_pp", t5.LIM["q6_pp"])),
        ("Q7 trimmed PDC W1/mean", lambda: frame(t5.q7(c, r0), "w1_rel_trim", t5.LIM["q7"])),
        ("Q8 monthly on/off-peak MAE", lambda: scalar(t5.q8(c, r0))),
        ("Q9 daily spread", lambda: (lambda o: (bool(o["ok"]), f"bias {o['bias']:.4f} (15 %), r {o['r']:.4f} (>= 0.80)"))(t5.q9(c, r0))),
        ("Q10 marginal fuel pp", lambda: (lambda o: (o["ok"], f"{o['value_pp']:.3f} (limit {o['limit_pp']})"))(t5.q10(c, r0))),
        ("Q11 storage revenue", lambda: storage(t5.q11(c, r0), t5.LIM["q11"])),
        ("Q12 storage cycles", lambda: storage(t5.q12(c, r0), t5.LIM["q12"])),
        ("Q13 unserved", lambda: (lambda o: (o["ok"], f"C {o['c']:.6g} MWh, R0 {o['ref']:.6g} MWh"))(t5.q13(c, r0))),
        ("Q14 correlation", lambda: scalar(t5.q14(c))),
    ]
    return [(name, *fn()) for name, fn in todo]


def pdc_row(label: str, a: Artifact, ref: t5.Run) -> str:
    sample, ref_s = gate5_run(a).sample(None), ref.sample(None)
    w1 = g.w1(sample.mid, ref_s.mid)
    v, w = sample.mid
    order = np.argsort(v)[::-1]

    def top(share: float) -> float:
        mass = share * w.sum()
        take = np.clip(mass - (np.cumsum(w[order]) - w[order]), 0.0, w[order])
        return float(np.dot(v[order], take) / mass)

    p = system_prices(a)
    return (f"| {label} | {w1:.4f} | {w1 / g.mean(ref_s.mid):.4f} | {p['mid']:.4f} | {p['lo']:.4f} | {p['hi']:.4f} | "
            f"{top(0.01):.3f} | {top(0.05):.3f} |")


def class_hours(a: Artifact) -> pd.Series:
    """Weighted hours by price-setter class, averaged over zones (energy)."""
    t = a.table("price_setter_summary")
    return t.groupby("class")["weighted_hours"].sum() / t["zone"].nunique()


def judge_c92(rep: Report, runs: dict) -> None:
    rep.say(f"\n## C9-2 fixed fleet, full year (rts_gmlc: C({NSTAR}) vs full chronology R0)")
    sets = sets_of(runs, "rts_gmlc", "r0")
    arts = {(s, m): runs.get(job_name("rts_gmlc", s, m), "no artifact") for s in sets for m in ("r0", f"c{NSTAR}")}
    rep.say("\n### Reserve binding (vacuity: priced hours, lambda > theta, in < 0.1 % of hours) and Q21 value over priced hours")
    vac: dict[str, bool | None] = {}
    for s in sets[1:]:
        shares = []
        for m in ("r0", f"c{NSTAR}"):
            a = arts[s, m]
            if isinstance(a, str):
                rep.check("C9-2.v", NOT_RUN, f"{s} {m}: {a}")
                continue
            hours, share = priced_share(a.table("reserve_prices"), a.theta)
            value = a.summary.get("q21_value_usd_yr")
            shares.append(share)
            rep.check("C9-2.v", REPORTED, f"{s} {m}: lambda > {a.theta:g} in {hours:g} weighted h ({100 * share:.3f} %); "
                                          f"Q21 value {'not stored' if value is None else f'{value:,.0f} $/yr'}")
        vac[s] = vacuous(shares) if len(shares) == 2 else None
        if vac[s]:
            rep.vacuous.append(s)
        word = {None: "not decidable", True: "VACUOUS: a plumbing check, not evidence of value", False: "not vacuous"}[vac[s]]
        rep.say(f"  - {s} is {word}")

    rep.say("\n### Criterion 4: Gate 5 Q-metrics at their thresholds, S1 (S3 where run; off shown, not judged)")
    for s in sets:
        c, r0 = arts[s, f"c{NSTAR}"], arts[s, "r0"]
        judged = s != "off"
        bad = next((x for x in (c, r0) if isinstance(x, str)), None)
        if bad is not None:
            rep.check("C9-2.4", NOT_RUN if judged else REPORTED, f"{s}: {bad}")
            continue
        try:
            results = q_metrics(gate5_run(c), gate5_run(r0))
        except (t5.RunsMissing, KeyError, ValueError) as exc:
            rep.check("C9-2.4", NOT_RUN if judged else REPORTED, f"{s}: metrics not computable ({type(exc).__name__}: {exc})")
            continue
        note = " (vacuous)" if vac.get(s) else ""
        for name, ok, text in results:
            word = PASS if ok else FAIL
            if judged:
                rep.check("C9-2.4", word, f"{s} {name}: {text}{note}")
            else:
                rep.check("C9-2.4", REPORTED, f"off {name}: {text} [{'within' if ok else 'outside'} limit]")

    rep.say("\n### Criterion 5 (reported): weighted price duration curve against the reference PDC (R0, reserves off)")
    ref = arts["off", "r0"]
    if isinstance(ref, str):
        rep.check("C9-2.5", NOT_RUN, f"reference off r0: {ref}")
    else:
        rep.say("\nSystem (load-weighted) price, $/MWh. mean_lo / mean_hi: ends of the non-unique hours; top 1 % / 5 %: mean of "
                "the highest-priced weighted hours.\n")
        rep.say("| run | W1 | W1 / ref mean | mean | mean_lo | mean_hi | top 1 % | top 5 % |\n|" + "---|" * 8)
        done = []
        for s in sets:
            for m in ("r0", f"c{NSTAR}"):
                a = arts[s, m]
                rep.say(f"| {s} {m} | {a} |" + " |" * 6 if isinstance(a, str) else pdc_row(f"{s} {m}", a, gate5_run(ref)))
                done.append(NOT_RUN if isinstance(a, str) else REPORTED)
        rep.say("")
        rep.check("C9-2.5", NOT_RUN if NOT_RUN in done else REPORTED, "PDC table above")
    have = {f"{s} {m}": class_hours(a) for (s, m), a in arts.items() if not isinstance(a, str)}
    if have:
        rep.say("\nHours by price-setter class (energy, weighted h/yr, mean over zones):\n")
        table = pd.DataFrame(have).fillna(0.0)
        rep.say("| class | " + " | ".join(table.columns) + " |\n|" + "---|" * (len(table.columns) + 1))
        for cls, row in table.iterrows():
            rep.say(f"| {cls} | " + " | ".join(f"{v:,.1f}" for v in row) + " |")


def judge(root: Path) -> tuple[str, int]:
    rep = Report()
    found = find(root)
    with tempfile.TemporaryDirectory() as tmp:
        optional = [j for j in res_run.s3_jobs() if j["name"] in found]
        runs = {j["name"]: load(j["name"], found, Path(tmp)) for j in [*res_run.c912_jobs(), *optional]}
        rep.say("# G9-9 judge: C9-1 and C9-2 (gate-9.md section 6)")
        rep.say(f"\nRun ids used: {sorted({a.run_id for a in runs.values() if not isinstance(a, str)})}; "
                f"jobs usable {sum(not isinstance(a, str) for a in runs.values())} of {len(runs)}.")
        rep.say("\n## Health and UNEXPLAINED per run")
        for name, a in runs.items():
            verdict, text = health_line(a)
            rep.check("health", verdict, f"{name}: {text}")
        judge_c91(rep, runs)
        judge_c92(rep, runs)
        rep.say("\n## Mean prices per zone and reserve product x area (run.json price_range, full year)\n")
        rep.say("| run | zone / product area | mean_lo | mean_solver | mean_hi | non-unique h |\n|" + "---|" * 6)
        for a in runs.values():
            if not isinstance(a, str):
                rep.lines += range_lines(a)
    names = {"health": "Every run: health, UNEXPLAINED = 0", "C9-1.1": "C9-1 crit. 1 monotone Z (off, S1, S3)",
             "C9-1.2": "C9-1 crit. 2 C1 and G1", "C9-1.3": "C9-1 crit. 3 unserved = 0", "C9-1.r": "C9-1 reported items",
             "C9-2.4": "C9-2 crit. 4 Q-metrics", "C9-2.5": "C9-2 crit. 5 PDC (reported)", "C9-2.v": "C9-2 vacuity hours"}
    summary = ["", "## Summary", "", "| criterion | verdict | PASS | FAIL | NOT RUN |", "|---|---|---|---|---|"]
    for key, label in names.items():
        v = rep.verdicts.get(key, [])
        note = f" (vacuous: {', '.join(rep.vacuous)})" if key == "C9-2.4" and rep.vacuous else ""
        summary.append(f"| {label} | **{combine(v)}**{note} | {v.count(PASS)} | {v.count(FAIL)} | {v.count(NOT_RUN)} |")
    summary += ["| Not buildable yet (proxy, VRE sensitivity) | **NOT RUN** | | | " + f"{len(rep.pending)} |"]
    all_verdicts = [v for vs in rep.verdicts.values() for v in vs]
    code = 1 if FAIL in all_verdicts else 2 if NOT_RUN in all_verdicts else 0
    head = rep.lines[:2]
    return "\n".join([*head, *summary, *rep.lines[2:]]) + "\n", code


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    text, code = judge(a.root)
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(text)
    print(text)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
