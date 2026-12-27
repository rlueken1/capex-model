"""G9-9 / G9-10 judge of C9-1 to C9-4 (docs/gates/gate-9.md section 6, criteria 1-11) over the artifacts of gate9-reserves.yml.

  python scripts/g9/res_judge.py ROOT [--out verdict.md]
ROOT holds `<run_id>/g9-res-<job>/<mode>/{summary.json, run/*.csv.gz, run/run.json}`; the full-year run on the builds of an
X(16, 4) job is its sibling folder `fy` and is addressed as `<job>/fy`. A job found under several run ids is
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

C9-3 (criteria 6-10): Q2, Q3, Q16, Q17r, Q18 from scripts/gate5b/g5b6b_q.py, Q19 by tech from scripts/g8/g810_judge.py, S1 against
the X0 with S1; the off column is shown, not judged. An X0 that is missing or timed out makes every line that needs it NOT RUN;
for `_x` and `_lcstor` the 1-zone case is then the judged one (gate-9.md C9-5) and its non-vacuity is judged too.
C9-4 (criterion 11): the Gate 8 judge scripts/g8/c81_judge.py on the multi-year runs, plus zero profit from the money columns.
The O8 runs belong to a later item: one reported line each.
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
import yaml

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parent
sys.path[:0] = [str(SCRIPTS / "g9"), str(REPO / "tests"), str(SCRIPTS / "g8"), str(SCRIPTS / "gate5b")]
import c81_judge as c81                    # noqa: E402
import g5b6b_q as q5b                      # noqa: E402
import g5pdc as g                          # noqa: E402
import g810_judge as g810                  # noqa: E402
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
# C9-3 / C9-4 (gate-9.md section 6 items 6-11, benchmarks sections 6 and 6.1)
THETA = 0.025                              # $/MW per h: a priced hour is lambda > theta_lambda (amendment 2 (d))
Q21_REL, Q21_Z_SHARE = 0.15, 0.001         # |V_FY - V_X0| <= max(15 % of V_X0, 0.1 % of Z_X0)
PRICED_HOURS_MIN = 10.0                    # h/yr in X0 (item 8)
ZERO_PROFIT_REL = 1e-6
ONE_ZONE = f"{res_run.X}_lcstor_1z"
FULL_SIZE = (res_run.X, f"{res_run.X}_lcstor")                       # item 8 names these two; the 1-zone case stands in (C9-5)
EXPANSION_CASES = (*FULL_SIZE, ONE_ZONE, res_run.ALT)
Q19_JUDGED = (f"{res_run.X}_lcstor", ONE_ZONE)
MULTI_YEAR = (f"{res_run.X}_my", f"{res_run.X}_my_prm")
EXPANSION_TABLES = ("objective", "zone_hourly", "dispatch", "periods", "price_setter", "price_setter_summary", "block_map",
                    "capacity", "rents", "pool_members", "reserve_prices", "reserve_awards")      # the rest is not unpacked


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
    """{job name: (run id, mode folder)}, a full-year `fy` folder as `<job>/fy`; the largest run id wins."""
    out: dict[str, tuple[str, Path]] = {}
    for path in root.rglob("summary.json"):
        art = path.parent.parent
        if not art.name.startswith("g9-res-"):
            continue
        job, run_id = art.name.removeprefix("g9-res-") + ("/fy" if path.parent.name == "fy" else ""), art.parent.name
        key = (len(run_id), run_id)
        if job not in out or key > (len(out[job][0]), out[job][0]):
            out[job] = (run_id, path.parent)
    return out


def objective_by_member(objective: pd.DataFrame, members: pd.DataFrame) -> pd.DataFrame:
    """The `objective` rows of a pool split pro rata to its members, so that a cost by technology includes pooled units."""
    split = members[["pool_id", "resource_id", "share"]]
    out = objective.merge(split, left_on="id", right_on="pool_id", how="left")
    share = out["share"].fillna(1.0)
    values = {c: out[c] * share for c in ("value_usd_yr", "pv_usd") if c in out}
    return out.assign(id=out["resource_id"].fillna(out["id"]), **values)[objective.columns]


def load(name: str, found: dict, work: Path, only: tuple[str, ...] | None = None) -> Artifact | str:
    """The artifact of a job, or the reason it cannot be used (`only`: the tables to unpack, default all). A run with a failing health check is used (and reported);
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
        shutil.copyfile(run_file, dest / "run.json")
        if (folder / "run" / "windows").exists():                  # a myopic run: one folder per window, plain CSV
            (dest / "windows").symlink_to((folder / "run" / "windows").resolve(), target_is_directory=True)
        for packed in (folder / "run").glob("*.csv*"):
            if only is not None and packed.name.split(".")[0] not in only:
                continue
            with (gzip.open if packed.suffix == ".gz" else open)(packed, "rb") as src, \
                    (dest / packed.name.removesuffix(".gz")).open("wb") as sink:
                shutil.copyfileobj(src, sink)
        members = pool_tables.read_members(dest)
        for table in (() if members is None else pool_tables.EXTENSIVE):
            path = dest / f"{table}.csv"
            if path.exists():
                pool_tables.by_member(table, pd.read_csv(path), members).to_csv(path, index=False)
        if members is not None and (dest / "objective.csv").exists():
            objective_by_member(pd.read_csv(dest / "objective.csv"), members).to_csv(dest / "objective.csv", index=False)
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

    def row(self, crit: str, verdict: str, cells: list[str]) -> None:
        """A judged table row; its verdict cell is written as **{verdict}**."""
        self.say("| " + " | ".join(cells) + " |")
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


# ------------------------------------------------------------------------------------------------------------ C9-3 rules
def q21(v_fy: float, v_x0: float, z_x0: float) -> dict:
    """Q21 (benchmarks 6.1): |V_FY - V_X0| <= max(0.15 V_X0, 0.001 Z_X0), V over priced hours only, $/yr."""
    gap, limit = abs(v_fy - v_x0), max(Q21_REL * v_x0, Q21_Z_SHARE * z_x0)
    return {"gap": gap, "limit": limit, "ok": gap <= limit}


def nonvacuous(summary: dict) -> tuple[str, str]:
    """Item 8 on an X0 summary: at least one ORDC step used and >= 10 weighted h/yr with lambda > theta."""
    hours, theta = summary.get("priced_hours_per_year"), summary.get("priced_threshold_usd_mwh")
    if hours is None or theta is None or "shortage_by_step" not in summary:
        return NOT_RUN, "priced hours or shortage by step not in summary.json"
    if abs(theta - THETA) > 1e-12:
        return NOT_RUN, f"priced hours counted at lambda > {theta:g}, the criterion needs {THETA:g}"
    used = sorted({int(s["step_s"]) for s in summary["shortage_by_step"] if s["hours"] > 0 and s["shortfall_mwh"] > 0})
    ok = bool(used) and hours >= PRICED_HOURS_MIN
    return PASS if ok else FAIL, f"ORDC steps used {used or 'none'}; lambda > {theta:g} in {hours:g} h/yr (>= {PRICED_HOURS_MIN:g})"


def q16_ok(q16: float, tiebreak_rel: float) -> bool:
    """Q16 <= 1 %, and not below zero (X0 is optimal) by more than the tie-break cost of the FY run can explain."""
    return -(Z_REL + tiebreak_rel) <= q16 <= q5b.Q16_MAX


def case_config(case: str) -> dict:
    return yaml.safe_load((REPO / "cases" / f"{base_case(case)}_res" / "case.yaml").read_text())


def base_case(case: str) -> str:
    """The case folder that holds `resources.csv`; the alternate year changes hourly tables only."""
    return res_run.X if case == res_run.ALT else case


def expansion_run(a: Artifact, case: str) -> t5.Run:
    res = pd.read_csv(REPO / "cases" / base_case(case) / "resources.csv")
    return t5.Run(a.dir, res[["resource_id", "zone", "type", "tech"]])


def tiebreak(a: Artifact) -> float:
    return float(a.run["z_total_usd_yr"]) - a.z


def expansion_metrics(case: str, x: Artifact | str, fy: Artifact | str, x0: Artifact | str) -> list[tuple[str, str, str, str]]:
    """(metric, value, limit, verdict) of item 6 for one reserve set: X(16, 4) and FY(16) against X0. Costs are Z_net."""
    runs = {k: a if isinstance(a, str) else expansion_run(a, case) for k, a in (("x", x), ("fy", fy), ("x0", x0))}
    q5b.CASE = base_case(case)                                     # read by q5b.cand_ids

    def q2() -> tuple:
        v = abs(x.z - x0.z) / x0.z
        return f"{v:.4%} ({x.z:,.0f} vs {x0.z:,.0f})", "<= 2 %", v <= t5.LIM["q2"]

    def q3() -> tuple:
        t = t5.q3(runs["x"], runs["x0"])
        big, why = q5b.q3g(runs["x0"])
        shown = t[(t["x"] > 0.05) | (t["x0"] > 0.05)]
        text = ", ".join(f"{k} {r.x:,.0f}/{r.x0:,.0f} (gap {r['diff']:,.0f}, limit {r.limit:,.0f}{'' if r.ok else ', OVER'})" for k, r in shown.iterrows())
        return f"MW X/X0: {text}; {why}", "<= max(10 %, 2 % of total); >= 2 techs", bool(t["ok"].all()) and big

    def q16() -> tuple:
        z = q5b.z_fy_comparable(runs["fy"], runs["x"]) - tiebreak(fy)
        v = (z - x0.z) / x0.z
        return f"{v:.4%} (FY on X0 basis {z:,.0f})", "0 to 1 %", q16_ok(v, tiebreak(fy) / x0.z)

    def q17r() -> tuple:
        voll = float(case_config(case)["voll_usd_mwh"])
        i = q5b.q17r_inputs(runs["x0"], voll)
        use_fy, use_0 = q5b.use_and_energy(runs["fy"])[0], q5b.use_and_energy(runs["x0"])[0]
        o = q5b.q17r(use_fy, use_0, i["x_pk"], i["sum_x"], i["cfix_pk"], i["mc_pk"], voll)
        return (f"USE FY {use_fy:,.1f} - X0 {use_0:,.1f} = {o['value']:,.1f} MWh (pk {i['pk']}, MC {i['mc_pk']:.2f}, C_fix {i['cfix_pk']:,.0f}, "
                f"dK {o['dk']:,.1f} MW x h* {o['h_star']:.3f} h)"), f"<= {o['limit']:,.1f} MWh", o["ok"]

    def q18() -> tuple:
        m = g.pdc_metrics(runs["x"].sample(None), runs["x0"].sample(None))
        q05, (sx, s0) = m["q_err"][0.05] / m["norm"], m["share_le0"]
        return (f"q05 err {q05:+.4f} x mean; share <= $0 {sx:.3%} vs {s0:.3%}", "0.10 x mean; 2 pp",
                abs(q05) <= q5b.Q18_Q05 and abs(sx - s0) * 100 <= q5b.Q18_SHARE_PP)

    def q19() -> tuple:
        meta = pd.read_csv(REPO / "cases" / base_case(case) / "resources.csv").set_index("resource_id")[["tech", "status"]]
        t = g810.q19_by_tech(g810.storage_frame(runs["x"]), g810.storage_frame(runs["x0"]), meta)
        if t.empty:
            return "no storage with energy capacity in either run", "<= 10 %", None
        text = "; ".join(f"{r.unit}: revenue/MW {r.rev_per_mw_x:,.0f} vs {r.rev_per_mw_x0:,.0f} (rel {r.rev_rel:.3f}), cycles {r.cycles_x:,.1f} vs "
                         f"{r.cycles_x0:,.1f} (rel {r.cycles_rel:.3f}){'' if ok else ' OVER'}" for r, ok in zip(t.itertuples(), t["pass"]))
        return f"energy revenue; {text}", "<= 10 % each", bool(t["pass"].all())

    out = []
    for name, need, fn in (("Q2 cost", ("x", "x0"), q2), ("Q3 new MW by tech", ("x", "x0"), q3), ("Q16 regret", ("x", "fy", "x0"), q16),
                           ("Q17r unserved", ("fy", "x0"), q17r), ("Q18 low tail", ("x", "x0"), q18), ("Q19 by tech", ("x", "x0"), q19)):
        gone = [f"{k}: {runs[k]}" for k in need if isinstance(runs[k], str)]
        if gone:
            out.append((name, "; ".join(gone), "", NOT_RUN))
            continue
        try:
            value, limit, ok = fn()
            out.append((name, value, limit, NOT_RUN if ok is None else PASS if ok else FAIL))
        except (t5.RunsMissing, KeyError, ValueError) as exc:      # e.g. no built firm candidate at X0: never filled in
            out.append((name, f"not computable ({type(exc).__name__}: {exc})", "", NOT_RUN))
    return out


def expansion_runs(runs: dict, case: str, pset: str) -> dict[str, Artifact | str]:
    """{x, fy, x0} of one case and reserve set (curve O2)."""
    x = job_name(case, pset, "rep16")
    return {k: runs.get(n, "no artifact") for k, n in (("x", x), ("fy", f"{x}/fy"), ("x0", job_name(case, pset, "x0")))}


def steps_text(summary: dict) -> str:
    rows = summary.get("shortage_by_step") or []
    by: dict[tuple, float] = {}
    for r in rows:
        key = (r["product"], int(r["step_s"]))
        by[key] = by.get(key, 0.0) + r["shortfall_mwh"]
    return ", ".join(f"{p} step {s}: {v:,.1f}" for (p, s), v in sorted(by.items())) or "none"


def judge_q21(fy: Artifact | str, x0: Artifact | str) -> tuple[str, str, str]:
    """(value, limit, verdict) of item 7 for one case."""
    gone = [f"{k}: {a}" for k, a in (("fy", fy), ("x0", x0)) if isinstance(a, str)]
    if gone:
        return "; ".join(gone), "", NOT_RUN
    v, theta = [a.summary.get("q21_value_usd_yr") for a in (fy, x0)], [a.summary.get("priced_threshold_usd_mwh") for a in (fy, x0)]
    if None in v:
        return "q21_value_usd_yr not in summary.json", "", NOT_RUN
    if any(t is None or abs(t - THETA) > 1e-12 for t in theta):
        return f"priced hours counted at {theta}, the criterion needs {THETA:g}", "", NOT_RUN
    o = q21(v[0], v[1], x0.z)
    rel = f"{(v[0] - v[1]) / v[1]:+.2%}" if v[1] else "n/a"
    return (f"V_FY {v[0]:,.0f} vs V_X0 {v[1]:,.0f} $/yr ({rel}); gap {o['gap']:,.0f}",
            f"<= {o['limit']:,.0f} (max of 15 % V_X0, 0.1 % Z_X0)", PASS if o["ok"] else FAIL)


# ------------------------------------------------------------------------------------------------------------ C9-3 item 10
def scarcity(a: Artifact) -> tuple[float, float]:
    """(weighted hours with unserved energy in some zone, unserved MWh) per year."""
    zh = a.table("zone_hourly")
    shed = zh[zh["unserved_mw"] > UNSERVED_TOL].drop_duplicates(["period", "t"])
    return float(shed["weight_hours"].sum()), float((zh["unserved_mw"] * zh["weight_hours"]).sum())


def new_mw(a: Artifact) -> dict[str, float]:
    return {r["tech"]: float(r["new_mw"]) for r in a.summary.get("builds_by_tech") or []}


def firm_mw(a: Artifact, case: str) -> float:
    """New MW of thermal candidates (`firm` of the Q17r row)."""
    run = expansion_run(a, case)
    cap = run.t("capacity").set_index("resource_id")["new_mw"]
    return float(cap[cap.index.isin(run.res.loc[run.res["type"] == "TH", "resource_id"])].sum())


def peaker_split(a: Artifact, zone: pd.Series, mw: float) -> dict[str, float]:
    """Rent of the units in `zone` (their zones by id) per MW-yr by hour: margin over MC in hours with unserved energy in the zone (VOLL), in other
    hours with a priced reserve, in the rest (energy), and the reserve payment. From dispatch, prices, awards and rents."""
    rents, ids = a.table("rents").set_index("resource_id"), zone.index
    zh = a.table("zone_hourly")[["zone", "period", "t", "lmp_usd_mwh", "unserved_mw", "weight_hours"]]
    d = a.table("dispatch")
    d = d.loc[d["resource"].isin(ids), ["resource", "period", "t", "g_mw"]]
    d = d.assign(zone=d["resource"].map(zone)).merge(zh, on=["zone", "period", "t"])
    mwh = d["g_mw"] * d["weight_hours"]
    cost = rents["variable_cost"].reindex(ids) / mwh.groupby(d["resource"]).sum().reindex(ids)
    margin = mwh * (d["lmp_usd_mwh"] - d["resource"].map(cost))
    shed, priced = d["unserved_mw"] > UNSERVED_TOL, pd.Series(False, index=d.index)
    if (a.dir / "reserve_prices.csv").exists():
        p = a.table("reserve_prices")
        hours = pd.MultiIndex.from_frame(p.loc[p["price_usd_mwh"] > a.theta, ["period", "t"]])
        priced = pd.Series(pd.MultiIndex.from_frame(d[["period", "t"]]).isin(hours), index=d.index)
    paid = float(rents["reserve_rev"].reindex(ids).sum()) if "reserve_rev" in rents else 0.0
    return {k: float(v) / mw for k, v in (("energy at MC", margin[~shed & ~priced].sum()), ("reserve shortage hours", margin[~shed & priced].sum()),
                                          ("VOLL hours", margin[shed].sum()), ("reserve payment", paid))}


def splits_text(a: Artifact, x_like: Artifact, case: str) -> str:
    """Peaker and candidate-battery splits of run `a`, on the builds of `x_like` (its own for X0, those of X(16) for FY)."""
    if any(not (a.dir / f"{n}.csv").exists() for n in ("rents", "dispatch")):
        return "rent and revenue splits: not in artifact"
    res = pd.read_csv(REPO / "cases" / base_case(case) / "resources.csv").set_index("resource_id")
    new = x_like.table("capacity").set_index("resource_id")["new_mw"]
    built = new[(new > 1e-6) & (res["status"].reindex(new.index) == "candidate")]
    parts = []
    peak = [r for r in built.index if res.loc[r, "tech"] == "gas_ct"]
    if peak:
        split = peaker_split(a, res.loc[peak, "zone"], float(built[peak].sum()))
        parts.append("gas_ct $/MW-yr: " + ", ".join(f"{k} {v:,.0f}" for k, v in split.items()))
    rents = a.table("rents").set_index("resource_id")
    bat = [r for r in built.index if res.loc[r, "type"] == "ST" and r in rents.index]
    if bat:
        paid = float(rents.loc[bat, "reserve_rev"].sum()) if "reserve_rev" in rents else 0.0
        mw = float(built[bat].sum())
        parts.append(f"new storage $/MW-yr: arbitrage {rents.loc[bat, 'energy_revenue'].sum() / mw:,.0f}, reserve {paid / mw:,.0f}")
    return "; ".join(parts) or "no gas_ct or storage built"


def guarded(rep: Report, crit: str, what: str, judge_part) -> None:
    """One broken artifact must not hide the other verdicts: an error is a NOT RUN line of its criterion."""
    try:
        judge_part()
    except Exception as exc:
        rep.check(crit, NOT_RUN, f"{what}: judge error {type(exc).__name__}: {exc}")


def judge_c93_case(rep: Report, runs: dict, case: str, x0_down: list[str]) -> None:
    on, off = (expansion_runs(runs, case, s) for s in ("S1", "off"))
    rep.say(f"\n### {case}_res: X(16, 4), FY(16), X0")
    if case in x0_down:
        rep.say(f"\nX0 with S1 is not usable: the lines that need it are NOT RUN, and the 1-zone case `{ONE_ZONE}_res` is the judged one (C9-5).")
    rep.say("\n| item | S1 (O2) | limit | verdict | reserves off (reported) |\n|" + "---|" * 5)
    for (name, value, limit, verdict), (_, ref, _, ref_verdict) in zip(expansion_metrics(case, **on), expansion_metrics(case, **off)):
        shown = {PASS: " [within]", FAIL: " [outside]", NOT_RUN: " [not run]"}[ref_verdict]
        if name.startswith("Q19") and (case not in Q19_JUDGED or value.startswith("no storage")):
            verdict = REPORTED
        rep.row("C9-3.6", verdict, [f"6 {name}", value, limit, f"**{verdict}**", ref + shown])
    value, limit, verdict = judge_q21(on["fy"], on["x0"])
    rep.row("C9-3.7", verdict, ["7 Q21 reserve value", value, limit, f"**{verdict}**", ""])
    x0 = on["x0"]
    verdict, text = (NOT_RUN, x0) if isinstance(x0, str) else nonvacuous(x0.summary)
    judged = case in FULL_SIZE or (case == ONE_ZONE and bool(x0_down))
    note = "" if judged else f" [{verdict}]"
    if case == ONE_ZONE and judged:
        text += f"; judged in place of {', '.join(x0_down)} (no X0)"
    if case in FULL_SIZE and verdict == FAIL:
        text += "; the case cannot support the F7-R-2 decision"
    rep.row("C9-3.8", verdict if judged else REPORTED, ["8 non-vacuity in X0", text + note, "step used, >= 10 h/yr", f"**{verdict if judged else REPORTED}**", ""])
    judge_costs(rep, case, on, off)
    rep.say("")
    report_case(rep, case, on, off)


def judge_costs(rep: Report, case: str, on: dict, off: dict) -> None:
    """Item 9 (hard): Z_off <= Z_net,on. X(16) and X0 compare one LP with and without reserves, where it holds by construction.
    The two FY runs carry different fleets: each is put on the X0 basis (Q16: the fleet's annualised capex added), and the
    relation is not implied there (a better fleet of the S1 run can cost less). Judged as the gate text says; the line says so."""
    for k, label in (("x", "X(16)"), ("fy", "FY(16)"), ("x0", "X0")):
        a, b = off[k], on[k]
        pair = [None if isinstance(r, str) else r.z for r in (a, b)]
        if k == "fy":
            pair = [None if isinstance(s["fy"], str) or isinstance(s["x"], str) else fy_cost(case, s["fy"], s["x"]) for s in (off, on)]
        _, verdict, text = monotone([("off", pair[0]), ("S1", pair[1])])[0]
        why = "; ".join(f"{n}: {r}" for n, r in (("off", a), ("S1", b)) if isinstance(r, str))
        extra = " (X0 basis; two different fleets, so not implied by the LP)" if k == "fy" else ""
        rep.row("C9-3.9", verdict, [f"9 Z_off <= Z_net,S1 {label}{extra}", why or text, "rel 1e-7", f"**{verdict}**", ""])


def fy_cost(case: str, fy: Artifact, x: Artifact) -> float:
    q5b.CASE = base_case(case)
    return q5b.z_fy_comparable(expansion_run(fy, case), expansion_run(x, case)) - tiebreak(fy)


def report_case(rep: Report, case: str, on: dict, off: dict) -> None:
    """Items 7, 9, 10, reported: shortfall by step, expected effects, off against on."""
    say = lambda text: rep.check("C9-3.10", REPORTED, f"{case}: {text}")
    for k, label in (("fy", "FY(16)"), ("x0", "X0")):
        if not isinstance(on[k], str):
            s = on[k].summary
            say(f"{label} S1: shortfall MWh by step {steps_text(s)}; priced {s.get('priced_hours_per_year', float('nan')):g} h/yr; payment to providers "
                f"{res_run.payment(s) or 0.0:,.0f} $/yr")
    for k, label in (("x", "X(16)"), ("x0", "X0")):
        pair = off[k], on[k]
        if any(isinstance(a, str) for a in pair):
            say(f"{label} off vs S1: " + "; ".join(f"{n}: {a}" for n, a in zip(("off", "S1"), pair) if isinstance(a, str)))
            continue
        mw = [new_mw(a) for a in pair]
        techs = [t for t in sorted({*mw[0], *mw[1]}) if max(m.get(t, 0.0) for m in mw) > 0.05]
        firm = firm_mw(on[k], case) - firm_mw(off[k], case)
        prices = on[k].table("reserve_prices")
        peak = float(prices.groupby(["product", "period", "t"])["requirement_mw"].sum().max())
        seen = 0 < firm <= peak * (1 + Z_REL)
        say(f"{label} new MW off -> S1: " + ", ".join(f"{t} {mw[0].get(t, 0.0):,.1f} -> {mw[1].get(t, 0.0):,.1f}" for t in techs)
            + f"; firm {firm:+,.1f} MW, peak requirement {peak:,.1f} MW: {'as expected' if seen else 'NOT as expected (0 < change <= peak requirement): to be explained'}")
    for k, label in (("fy", "FY(16)"), ("x0", "X0")):
        pair = off[k], on[k]
        if any(isinstance(a, str) for a in pair):
            say(f"{label} unserved energy off vs S1: " + "; ".join(f"{n}: {a}" for n, a in zip(("off", "S1"), pair) if isinstance(a, str)))
        else:
            (h0, u0), (h1, u1) = (scarcity(a) for a in pair)
            seen = h1 <= h0 and u1 <= u0
            say(f"{label} off -> S1: hours with unserved energy {h0:g} -> {h1:g}, unserved {u0:,.1f} -> {u1:,.1f} MWh: "
                f"{'as expected' if seen else 'NOT as expected (fewer hours, less energy): to be explained'}")
        for name, runs in (("off", off), ("S1", on)):
            like = runs["x"] if k == "fy" else runs["x0"]
            gone = next((a for a in (runs[k], like) if isinstance(a, str)), None)
            say(f"{label} {name} splits: " + (gone or splits_text(runs[k], like, case)))


def report_variant(rep: Report, runs: dict, name: str, label: str) -> None:
    for job, what in ((name, "X(16)"), (f"{name}/fy", "FY(16)")):
        a = runs.get(job, "no artifact")
        if isinstance(a, str):
            rep.check("C9-3.10", REPORTED, f"{label} {what}: {a}")
            continue
        hours, use = scarcity(a)
        s = a.summary
        builds = ", ".join(f"{t} {v:,.0f}" for t, v in new_mw(a).items() if v > 0.05)
        rep.check("C9-3.10", REPORTED, f"{label} {what}: Z_net {a.z:,.0f}; new MW {builds or 'none (fixed fleet)'}; priced {s.get('priced_hours_per_year', float('nan')):g} h/yr; "
                                       f"Q21 value {s.get('q21_value_usd_yr', float('nan')):,.0f} $/yr; shortfall MWh {steps_text(s)}; unserved {use:,.1f} MWh in {hours:g} h")


def judge_c93(rep: Report, runs: dict) -> None:
    rep.say("\n## C9-3 expansion (S1, curve O2; X(16, 4) and FY(16) against X0, all with reserves on; costs Z_net)")
    x0_down = [c for c in FULL_SIZE if isinstance(expansion_runs(runs, c, "S1")["x0"], str)]
    for case in EXPANSION_CASES:
        guarded(rep, "C9-3.6", case, lambda: judge_c93_case(rep, runs, case, x0_down))  # noqa: B023
    rep.say(f"\n### Penalty sensitivity on {ONE_ZONE}_res and the O8 runs (reported)")
    for tag, label in (("rep16-pen0.5", "penalties x 0.5"), ("rep16", "penalties x 1"), ("rep16-pen2", "penalties x 2")):
        report_variant(rep, runs, job_name(ONE_ZONE, "S1", tag), label)
    for j in res_run.expansion_jobs():
        if j["curve"] == "O8":
            report_variant(rep, runs, j["name"], j["name"])


# ------------------------------------------------------------------------------------------------------------ C9-4
def money_zero_profit(d: Path) -> tuple[float, str, int]:
    """(worst relative gap, resource, number judged) of PV zero profit from the money columns, reserve payment included: for a candidate
    with no vintage at a positive build bound, sum_y omega_y (energy + reserve - tie-break + capacity revenue - variable cost)
    equals sum_v c_v x_v. A candidate that builds nothing has neither side and is not counted."""
    builds, rents, pv = c81.rd(d / "builds.csv"), c81.rd(d / "rents.csv"), c81.rd(d / "pv_cost_by_year.csv")
    omega = pv.dropna(subset=["year"]).drop_duplicates("year").assign(year=lambda t: t["year"].astype(int)).set_index("year")["omega"]
    zero = pd.Series(0.0, index=rents.index)
    cash = sum(sign * rents.get(c, zero).fillna(0.0) for c, sign in (("energy_revenue", 1), ("reserve_rev", 1), ("reserve_tiebreak_cost", -1),
                                                                   ("cap_rev", 1), ("variable_cost", -1)))
    earned = (cash * rents["year"].map(omega)).groupby(rents["resource_id"]).sum()
    builds = builds[builds["x_max"] > 0]
    paid = (builds["c_pv_usd"] * builds["x"]).groupby(builds["resource_id"]).sum()
    bound = set(builds.loc[(builds["x"] > 1e-6) & (builds["status"] != "interior"), "resource_id"])
    paid = paid[(paid > 0) & ~paid.index.isin(bound)]
    gap = ((earned.reindex(paid.index).fillna(0.0) - paid) / paid).abs()
    return (float(gap.max()), str(gap.idxmax()), len(gap)) if len(gap) else (0.0, "none built", 0)


def multi_year_verdicts(a: Artifact, perfect: Artifact | str | None) -> list[dict]:
    """The rows of the Gate 8 judge on one run: `perfect` None for a perfect-foresight run, else the run to compare with."""
    record = {"returncode": a.summary.get("returncode"), "peak_rss_mb": a.summary.get("peak_rss_mb")}
    v = c81.Verdict(a.name)
    try:
        if perfect is None:
            c81.judge_perfect(v, a.dir, record, "")
        else:
            c81.judge_foresight(v, a.dir, record, None if isinstance(perfect, str) else perfect.dir, a.run.get("regret") is False)
    except Exception as exc:                                       # a judge crash is a FAIL of that run, never a silent pass
        v.add("judge error", False, f"{type(exc).__name__}: {exc}")
    return v.rows


def my_criterion(check: str) -> str | None:
    """Where a row of the Gate 8 judge counts: g1-g3, the per-year checks, zero profit; None = reported only (memory is C9-5,
    J9 is a cross-check of two solves that no Gate 9 criterion names)."""
    if check.startswith(("J4", "J5", "J6")):
        return "C9-4.g"
    if check.startswith("J8"):
        return "C9-4.zp"
    return None if check.startswith(("J9", "J10", "J12", "A10")) else "C9-4.y"


def judge_my_run(rep: Report, a: Artifact, perfect: Artifact | str | None, judged: bool) -> None:
    for r in multi_year_verdicts(a, perfect):
        crit, verdict = my_criterion(r["check"]), {"PASS": PASS, "FAIL": FAIL}.get(r["verdict"], REPORTED)
        if crit is None or not judged:
            crit, verdict, note = "C9-4.r", REPORTED, f" [{r['verdict']}]"
        else:
            note = ""
        rep.check(crit, verdict, f"{a.name}: {r['check']}{note}: {r['detail']}")


def judge_zero_profit(rep: Report, a: Artifact, judged: bool) -> None:
    row = c81.hrow(c81.health(a.dir), "my.zero_profit")
    worst, where, n = money_zero_profit(a.dir)
    ok = row is not None and row["status"] == "pass" and n > 0 and worst <= ZERO_PROFIT_REL
    text = (f"{a.name}: PV zero profit: my.zero_profit {None if row is None else row['status']}; from the money columns with the reserve payment: worst rel gap "
            f"{worst:.1e} ({where}) over {n} built candidates (1e-6)")
    rep.check("C9-4.zp" if judged else "C9-4.r", (PASS if ok else FAIL) if judged else REPORTED, text + ("" if judged else f" [{PASS if ok else FAIL}]"))


def report_my_pair(rep: Report, case: str, off: Artifact, on: Artifact) -> None:
    say = lambda text: rep.check("C9-4.r", REPORTED, f"{case}: {text}")
    say(f"PV cost off {off.z:,.0f}, S1 Z_net {on.z:,.0f} ({(on.z - off.z) / off.z:+.4%})")
    prices = on.table("reserve_prices")
    hours = {int(y): round(priced_share(t, on.theta)[0], 3) for y, t in prices.groupby("year")}
    say(f"S1 priced hours by year {hours}")
    if all((a.dir / "capacity_price.csv").exists() for a in (off, on)):
        k = pd.DataFrame({n: a.table("capacity_price").set_index("year")["kappa_mw_yr"] for n, a in (("off", off), ("on", on))})
        for y, r in k.iterrows():
            rises = r["on"] - r["off"] > 1e-6 * max(1.0, abs(r["off"]))
            say(f"kappa {y}: off {r['off']:,.1f}, S1 {r['on']:,.1f} $/MW-yr ({r['on'] - r['off']:+,.1f}){' RISES with reserves on: to be explained, or a finding' if rises else ''}")
    else:
        say("kappa: no capacity requirement in this case")
    keys = ["tech", "column", "vintage"]
    b = pd.DataFrame({n: c81.builds_table(a.dir).set_index(keys)["x"] for n, a in (("off", off), ("S1", on))}).fillna(0.0)
    b = b[b.max(axis=1) > 0.05]
    rep.say(f"\nBuilds by vintage, {case} (MW; column xE = MWh):\n\n| tech | column | vintage | off | S1 | S1 - off |\n|" + "---|" * 6)
    for (tech, column, vintage), r in b.iterrows():
        rep.say(f"| {tech} | {column} | {vintage} | {r['off']:,.1f} | {r['S1']:,.1f} | {r['S1'] - r['off']:+,.1f} |")
    rep.say("")


def judge_c94(rep: Report, runs: dict) -> None:
    rep.say("\n## C9-4 multi-year (criterion 11; S1, curve O2; off shown, not judged)")
    for case in MULTI_YEAR:
        rep.say(f"\n### {case}_res")
        pair = {s: runs.get(job_name(case, s), "no artifact") for s in SETS}
        for s, a in pair.items():
            if isinstance(a, str):
                for crit in ("C9-4.y", "C9-4.zp") if s == "S1" else ("C9-4.r",):
                    rep.check(crit, NOT_RUN if s == "S1" else REPORTED, f"{case} {s}: {a}")
                continue
            judge_my_run(rep, a, None, s == "S1")
            guarded(rep, "C9-4.zp" if s == "S1" else "C9-4.r", a.name, lambda: judge_zero_profit(rep, a, s == "S1"))  # noqa: B023
        if not any(isinstance(a, str) for a in pair.values()):
            guarded(rep, "C9-4.r", case, lambda: report_my_pair(rep, case, pair["off"], pair["S1"]))  # noqa: B023
    prm = MULTI_YEAR[1]
    rep.say(f"\n### {prm}_res, my.foresight = myopic: chain and regret checks g1 (J4), g2 (J5), g3 (J6)")
    a = runs.get(job_name(prm, "S1", "myopic"), "no artifact")
    if isinstance(a, str):
        for crit in ("C9-4.g", "C9-4.y", "C9-4.zp"):
            rep.check(crit, NOT_RUN, f"{prm} S1 myopic: {a}")
    else:
        judge_my_run(rep, a, runs.get(job_name(prm, "S1"), "no artifact"), True)
    rep.not_built("Gate 8 C8-2 metrics per year (Q2, Q3, Q16, Q17r against X0^my) with reserves on: no X0^my run with reserves is in the job list")


def expansion_names() -> list[str]:
    return [n for j in res_run.expansion_jobs() for n in ([j["name"], f"{j['name']}/fy"] if j["fy"] else [j["name"]])]


def multi_year_names() -> list[str]:
    return [j["name"] for j in res_run.all_jobs() if j["case"] in {f"{c}_res" for c in MULTI_YEAR}]


def judge(root: Path) -> tuple[str, int]:
    rep = Report()
    found = find(root)
    with tempfile.TemporaryDirectory() as tmp:
        optional = [j for j in res_run.s3_jobs() if j["name"] in found]
        runs = {j["name"]: load(j["name"], found, Path(tmp)) for j in [*res_run.c912_jobs(), *optional]}
        runs |= {n: load(n, found, Path(tmp), EXPANSION_TABLES) for n in expansion_names()}
        runs |= {n: load(n, found, Path(tmp)) for n in multi_year_names()}
        rep.say("# G9-9 judge: C9-1 to C9-4 (gate-9.md section 6)")
        rep.say(f"\nRun ids used: {sorted({a.run_id for a in runs.values() if not isinstance(a, str)})}; "
                f"jobs usable {sum(not isinstance(a, str) for a in runs.values())} of {len(runs)}.")
        rep.say("\n## Health and UNEXPLAINED per run")
        for name, a in runs.items():
            verdict, text = health_line(a)
            if "-O8-" in name:                                     # a later item: shown, not judged
                verdict, text = REPORTED, f"{text} [{verdict}]"
            rep.check("health", verdict, f"{name}: {text}")
        judge_c91(rep, runs)
        judge_c92(rep, runs)
        judge_c93(rep, runs)
        judge_c94(rep, runs)
        rep.say("\n## Mean prices per zone and reserve product x area (run.json price_range, full year)\n")
        rep.say("| run | zone / product area | mean_lo | mean_solver | mean_hi | non-unique h |\n|" + "---|" * 6)
        for a in runs.values():
            if not isinstance(a, str) and not any("year" in r for r in a.run.get("price_range") or []):
                rep.lines += range_lines(a)
    names = {"health": "Every run: health, UNEXPLAINED = 0", "C9-1.1": "C9-1 crit. 1 monotone Z (off, S1, S3)",
             "C9-1.2": "C9-1 crit. 2 C1 and G1", "C9-1.3": "C9-1 crit. 3 unserved = 0", "C9-1.r": "C9-1 reported items",
             "C9-2.4": "C9-2 crit. 4 Q-metrics", "C9-2.5": "C9-2 crit. 5 PDC (reported)", "C9-2.v": "C9-2 vacuity hours",
             "C9-3.6": "C9-3 item 6 Q2, Q3, Q16, Q17r, Q18, Q19", "C9-3.7": "C9-3 item 7 Q21", "C9-3.8": "C9-3 item 8 non-vacuity in X0",
             "C9-3.9": "C9-3 item 9 Z_net,on >= Z_off", "C9-3.10": "C9-3 item 10 reported items",
             "C9-4.y": "C9-4 item 11 per-year checks", "C9-4.zp": "C9-4 item 11 PV zero profit with reserve rent",
             "C9-4.g": "C9-4 item 11 myopic g1-g3", "C9-4.r": "C9-4 reported items"}
    summary = ["", "## Summary", "", "| criterion | verdict | PASS | FAIL | NOT RUN |", "|---|---|---|---|---|"]
    for key, label in names.items():
        v = rep.verdicts.get(key, [])
        note = f" (vacuous: {', '.join(rep.vacuous)})" if key == "C9-2.4" and rep.vacuous else ""
        summary.append(f"| {label} | **{combine(v)}**{note} | {v.count(PASS)} | {v.count(FAIL)} | {v.count(NOT_RUN)} |")
    summary += ["| Not buildable yet (proxy, VRE sensitivity, X0^my with reserves) | **NOT RUN** | | | " + f"{len(rep.pending)} |"]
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
