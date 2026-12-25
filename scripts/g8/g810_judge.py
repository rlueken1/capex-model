"""G8-10 judge (gate-8.md section 7: F7-R-1, F7-R-2, F7-R-3). Read-only on run folders; thresholds are the spec numbers.
A missing or failed run is reported as such, never filled in. Exit code 0 always (verdicts are in the text).

  python scripts/g8/g810_judge.py stress ROOT            F7-R-1: ROOT = merged artifacts of gate8-g810.yml (y4_<set>/,
                                                         profile_y<N>_<set>/)
  python scripts/g8/g810_judge.py q19 ROOT CASE [...]    F7-R-3: ROOT/<case>/{X0,X16}/ run folders
  python scripts/g8/g810_judge.py q20 ROOT CASE [...]    F7-R-2: ROOT/<case>/{X0,X16,FY16}/; Q20 and its hour-class split
  python scripts/g8/g810_judge.py perturb ROOT CASE DELTA_MW OUT   F7-R-2 diagnosis: OUT/capacity.csv = the X(16) fleet
                                                         with the pk tech shifted by DELTA_MW (pro rata to its built MW)
  python scripts/g8/g810_judge.py interval ROOT CASE     F7-R-2 diagnosis: one-sided FY values of a pk MW from the
                                                         fixed-fleet runs ROOT/<case>/FY16_<m|p><delta>/ against C_fix"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
for p in (REPO / "tests", REPO / "scripts", REPO / "scripts/gate5b", REPO / "scripts/g7"):
    sys.path.insert(0, str(p))
import g5b6b_q as q                              # noqa: E402
import g79_judge as g79                          # noqa: E402
import g710b_judge as g710b                      # noqa: E402
from g7_8_judge import case_resources, pf, table  # noqa: E402

Q19_MAX, ZERO = 0.10, 1e-6
SOLVE_MAX_S = 30 * 60
PROFILE_YEARS = (1, 2, 4)
PRICE_TOL = 1e-6
TOP_BLOCKS = 8


# ------------------------------------------------------------------------------------------------ F7-R-3 Q19 by tech
def storage_frame(run) -> pd.DataFrame:
    """Per storage resource of one run: revenue [$/yr], discharge_mwh [MWh/yr], e_mwh [MWh], p_mw [MW] (existing + new)."""
    cap = run.t("capacity").set_index("resource_id")
    out = run.storage()[["revenue", "discharge_mwh", "e_mwh"]]
    return out.assign(p_mw=(cap["existing_mw"].fillna(0.0) + cap["new_mw"].fillna(0.0)).reindex(out.index)).fillna(0.0)


def rel_gap(a: float, b: float) -> float:
    """|a - b| / |b|; 0 when both are zero, inf when only the reference b is zero."""
    if abs(b) > ZERO:
        return abs(a - b) / abs(b)
    return 0.0 if abs(a) <= ZERO else float("inf")


def q19_units(meta: pd.DataFrame) -> pd.DataFrame:
    """The judged unit of every storage resource: its tech (level `tech`) for a candidate, itself (level `resource`) else."""
    cand = meta["status"].eq("candidate")
    return pd.DataFrame({"unit": np.where(cand, meta["tech"], meta.index), "level": np.where(cand, "tech", "resource")},
                        index=meta.index)


def q19_by_tech(x: pd.DataFrame, x0: pd.DataFrame, meta: pd.DataFrame) -> pd.DataFrame:
    """Q19 from Gate 8 on (gate-8.md F7-R-3). `x` (the judged run) and `x0` (the reference) are indexed by resource_id with
    columns revenue, discharge_mwh, e_mwh, p_mw; `meta` is indexed by resource_id with columns tech, status. Candidate
    storage is summed over its resources (zones) per tech, existing storage is judged per resource. Per unit: revenue per
    MW = sum revenue / sum p_mw and cycles = sum discharge_mwh / sum e_mwh, each |X - X0| / |X0| <= 10 %. A unit with no
    energy capacity in both runs is left out; one with capacity in only one run fails (no floor)."""
    units = q19_units(meta.loc[x0.index])
    cols = ["revenue", "discharge_mwh", "e_mwh", "p_mw"]
    a, b = (f[cols].groupby([units["unit"], units["level"]]).sum() for f in (x.reindex(x0.index).fillna(0.0), x0))
    rows = []
    for (unit, level), ref in b.iterrows():
        run = a.loc[(unit, level)]
        if run["e_mwh"] <= ZERO and ref["e_mwh"] <= ZERO:
            continue
        in_both = run["e_mwh"] > ZERO and ref["e_mwh"] > ZERO
        rev = [float(r["revenue"] / r["p_mw"]) if r["p_mw"] > ZERO else 0.0 for r in (run, ref)]
        cyc = [float(r["discharge_mwh"] / r["e_mwh"]) if r["e_mwh"] > ZERO else 0.0 for r in (run, ref)]
        gaps = rel_gap(*rev), rel_gap(*cyc)
        rows.append({"unit": unit, "level": level, "rev_per_mw_x": rev[0], "rev_per_mw_x0": rev[1], "rev_rel": gaps[0],
                     "cycles_x": cyc[0], "cycles_x0": cyc[1], "cycles_rel": gaps[1], "p_mw_x": float(run["p_mw"]),
                     "p_mw_x0": float(ref["p_mw"]), "e_mwh_x": float(run["e_mwh"]), "e_mwh_x0": float(ref["e_mwh"]),
                     "pass": bool(in_both and max(gaps) <= Q19_MAX)})
    return pd.DataFrame(rows)


def q19_case(root: Path, case: str) -> str:
    x0, x = (q.load(case, root / case / t) for t in ("X0", "X16"))
    if x0 is None or x is None:
        return f"### {case}\n\nQ19 by tech: not judged (X0 or X(16) run missing)."
    meta = case_resources(case)[["tech", "status"]]
    rows = q19_by_tech(storage_frame(x), storage_frame(x0), meta)
    if rows.empty:
        return f"### {case}\n\nQ19 by tech: not judged (no storage with energy capacity in either run)."
    shown = rows.assign(**{"pass": rows["pass"].map(pf)})
    return f"### {case}\n\nQ19 by tech (limit {Q19_MAX:.0%}): {pf(rows['pass'].all())}\n\n{table(shown, ',.4f')}"


# ------------------------------------------------------------------------------------------------ F7-R-2 Q20 split
def pk_terms(case: str, x, fy, terms: dict) -> tuple[pd.Series, float]:
    """Zone weights and MC of the pk tech as Q20 reads them (g79_judge.q20): weights = X(N) new MW of its candidates by
    zone (equal over candidate zones if none is built); MC = the built candidates' own FY variable cost per MWh (the
    Q17r MC, which blends existing units of the tech, if they did not run)."""
    res = case_resources(case)
    ids = res.index[(res["tech"] == terms["pk"]) & (res["status"] == "candidate")]
    new = x.t("capacity").set_index("resource_id")["new_mw"].reindex(ids).fillna(0.0)
    mw = new.groupby(res.loc[ids, "zone"].to_numpy()).sum()
    weights = mw / mw.sum() if mw.sum() > ZERO else pd.Series(1.0 / len(mw), index=mw.index)
    disp = fy.t("dispatch")
    energy = (disp["g_mw"] * disp["period"].map(fy.w)).groupby(disp["resource"]).sum().reindex(new[new > ZERO].index)
    cost = fy.t("rents").set_index("resource_id")["variable_cost"].reindex(energy.index)
    ran = energy > ZERO
    return weights, float((cost[ran] / energy[ran]).mean()) if ran.any() else terms["mc_pk"]


def hourly_rent(run, weights: pd.Series, mc: float, voll: float) -> pd.DataFrame:
    """One row per (period, t): the zone-weighted price rent of a fully available MW at `mc` [$/MW per hour, times the
    period weight], the system storage discharge and charge [MW], and whether the pk zones see unserved energy."""
    zh = run.zh[run.zh["zone"].isin(weights.index)]
    share = zh["zone"].map(weights)
    zh = zh.assign(rent=share * zh["period"].map(run.w) * np.maximum(zh["lmp_usd_mwh"] - mc, 0.0),
                   at_voll=zh["lmp_usd_mwh"] >= voll * (1.0 - PRICE_TOL))
    hours = zh.groupby(["period", "t"]).agg(rent=("rent", "sum"), at_voll=("at_voll", "any"))
    d = run.t("dispatch")
    st = d[d["discharge_mw"].notna()].groupby(["period", "t"])[["discharge_mw", "charge_mw"]].sum()
    return hours.join(st).fillna({"discharge_mw": 0.0, "charge_mw": 0.0}).reset_index()


def storage_class(hours: pd.DataFrame) -> pd.Series:
    """Hour class by what sets scarcity: `VOLL (unserved)`, else `storage discharging` (storage-shifted), `charging`, `idle`."""
    net = hours["discharge_mw"] - hours["charge_mw"]
    state = np.where(net > ZERO, "storage discharging", np.where(net < -ZERO, "storage charging", "storage idle"))
    return pd.Series(np.where(hours["at_voll"], "VOLL (unserved)", state), index=hours.index)


def period_class(periods: pd.DataFrame) -> pd.Series:
    """X(N) period -> `shoulder`, `forced (other)` or `medoid cluster`."""
    reason = periods["forced_reason"].fillna("")
    kind = np.where(reason.eq("shoulder"), "shoulder", np.where(periods["rep_kind"].eq("forced"), "forced (other)", "medoid cluster"))
    return pd.Series(kind, index=periods["period_id"])


def split_rows(fy_hours: pd.DataFrame, x_hours: pd.DataFrame, key: str, cfix: float) -> pd.DataFrame:
    """Rent of FY(N) and X(N) by `key` [$/MW-yr], their difference, and the difference as a share of C_fix."""
    out = pd.DataFrame({"FY rent": fy_hours.groupby(key)["rent"].sum(), "X(N) rent": x_hours.groupby(key)["rent"].sum(),
                        "FY hours > 0": fy_hours[fy_hours["rent"] > 0].groupby(key).size()}).fillna(0.0)
    out.loc["total"] = out.sum()
    return out.assign(**{"FY - X(N)": out["FY rent"] - out["X(N) rent"],
                         "(FY - X(N)) / C_fix": (out["FY rent"] - out["X(N) rent"]) / cfix}).rename_axis(key).reset_index()


def q20_split(root: Path, case: str) -> str:
    """FY(N) and X(N) price rent of the pk tech split by X(N) period class (the FY blocks a period stands for), by the
    representative block itself vs the other blocks of its cluster, and by storage state."""
    x0, x, fy = (q.load(case, root / case / t) for t in ("X0", "X16", "FY16"))
    if x0 is None or x is None or fy is None:
        return "split not available (run missing)."
    voll = float(yaml.safe_load((REPO / "cases" / case / "case.yaml").read_text())["voll_usd_mwh"])
    terms = q.q17r_inputs(x0, voll)
    weights, mc = pk_terms(case, x, fy, terms)
    fy_hours, x_hours = (hourly_rent(r, weights, mc, voll) for r in (fy, x))
    blocks = fy.t("block_map")[["block_j", "period_id"]].merge(x.t("block_map")[["block_j", "block_start_date", "period_id"]],
                                                              on="block_j", suffixes=("", "_x"))
    periods = x.t("periods")
    blocks["own"] = blocks["block_start_date"].eq(blocks["period_id_x"].map(periods.set_index("period_id")["source_start_date"]))
    fy_hours = fy_hours.merge(blocks.rename(columns={"period_id": "period"}), on="period", how="left")
    kind = period_class(periods)
    fy_hours["period class"], x_hours["period class"] = fy_hours["period_id_x"].map(kind), x_hours["period"].map(kind)
    fy_hours["block"] = np.where(fy_hours["own"], "representative block", "other block of the cluster")
    x_hours["block"] = "representative block"
    fy_hours["storage class"], x_hours["storage class"] = storage_class(fy_hours), storage_class(x_hours)
    by_period = pd.DataFrame({"class": kind, "weight": periods.set_index("period_id")["weight_blocks"],
                              "X(N) rent": x_hours.groupby("period")["rent"].sum(),
                              "FY rent of its blocks": fy_hours.groupby("period_id_x")["rent"].sum()}).fillna(0.0)
    by_period["FY - X(N)"] = by_period["FY rent of its blocks"] - by_period["X(N) rent"]
    cfix = terms["cfix_pk"]
    head = (f"pk = {terms['pk']}, MC {mc:.2f} $/MWh, C_fix {cfix:,.0f} $/MW-yr, zone weights "
            f"{ {z: round(float(v), 3) for z, v in weights.items()} }; rent = sum w max(0, price - MC) of a fully available MW")
    parts = [head]
    for key in ("period class", "block", "storage class"):
        parts += [f"By {key}:", table(split_rows(fy_hours, x_hours, key, cfix), ",.4g")]
    parts += ["By period class and storage class (FY rent / X(N) rent, $/MW-yr):",
              table(cross(fy_hours, x_hours), ",.0f"), "By X(N) period:", table(by_period.rename_axis("period"), ",.0f"),
              f"FY blocks that are not a representative block, by FY rent (top {TOP_BLOCKS}):",
              table(unseen_blocks(fy_hours), ",.0f")]
    return "\n\n".join(parts)


def unseen_blocks(fy_hours: pd.DataFrame) -> pd.DataFrame:
    """The FY blocks X(N) saw only through another block, largest FY rent first."""
    other = fy_hours[~fy_hours["own"]]
    rows = other.groupby(["block_j", "block_start_date", "period_id_x", "period class"]).agg(
        rent=("rent", "sum"), voll_hours=("at_voll", "sum")).reset_index()
    return rows.sort_values("rent", ascending=False).head(TOP_BLOCKS).rename(columns={"period_id_x": "X(N) period"})


def cross(fy_hours: pd.DataFrame, x_hours: pd.DataFrame) -> pd.DataFrame:
    keys = ["period class", "storage class"]
    both = pd.DataFrame({"FY rent": fy_hours.groupby(keys)["rent"].sum(), "X(N) rent": x_hours.groupby(keys)["rent"].sum(),
                         "FY hours": fy_hours.groupby(keys).size(), "X(N) hours": x_hours.groupby(keys).size()}).fillna(0.0)
    return both[(both["FY rent"] > 0) | (both["X(N) rent"] > 0)].reset_index()


def q20_case(root: Path, case: str) -> str:
    row = g79.q20(root, case)
    out = [f"### {case}", f"Q20 (limit {g79.Q20_MAX}): {row['verdict']}", table(pd.DataFrame([row]).fillna("-"))]
    try:
        out.append(q20_split(root, case))
    except Exception as exc:                           # the split is a diagnosis; it must not hide the verdict
        out.append(f"split error {type(exc).__name__}: {exc}")
    return "\n\n".join(out)


def perturb(root: Path, case: str, delta_mw: float, out: Path) -> pd.DataFrame:
    """The X(16) capacity table with the built candidates of the pk tech (Q17r term of the X0 run) shifted by `delta_mw`
    in total, pro rata to their new MW; written to OUT/capacity.csv for `gate5b_run.py --fixed-fleet OUT`."""
    x0, x = (q.load(case, root / case / t) for t in ("X0", "X16"))
    res = case_resources(case)
    pk = q.q17r_inputs(x0, x0.voll)["pk"]
    cap = x.t("capacity")
    is_pk = cap["resource_id"].isin(res.index[(res["tech"] == pk) & (res["status"] == "candidate")]) & (cap["new_mw"] > ZERO)
    built = cap.loc[is_pk, "new_mw"]
    cap.loc[is_pk, "new_mw"] = built * (1.0 + delta_mw / built.sum())
    out.mkdir(parents=True, exist_ok=True)
    cap.to_csv(out / "capacity.csv", index=False)
    return cap[is_pk]


def operating_cost(run_dir: Path) -> float:
    """Z without the fleet's fixed cost (Z0) and investment (Z_inv): what a fixed-fleet run minimises [$/yr]."""
    obj = pd.read_csv(run_dir / "objective.csv")
    return float(obj.loc[~obj["component"].isin(("Z0", "Z_inv", "total")), "value_usd_yr"].sum())


def interval(root: Path, case: str) -> str:
    """One-sided values of a pk MW in FY(N) [$/MW-yr]: -(dZ_op/dK) by finite differences of the perturbed fixed-fleet runs.
    A gap between the two sides is a kink of the FY cost at the X(N) fleet: every value in between is a valid FY rent."""
    d = root / case
    terms = q.q17r_inputs(q.load(case, d / "X0"), 0.0)
    base, rows = operating_cost(d / "FY16"), []
    for run in sorted(d.glob("FY16_[mp]*")):
        sign, size = re.fullmatch(r"FY16_([mp])([\d.]+)", run.name).groups()
        delta = (-1.0 if sign == "m" else 1.0) * float(size)
        if (run / "objective.csv").exists():
            rows.append({"delta MW": delta, "value of a pk MW $/MW-yr": (base - operating_cost(run)) / delta})
    if not rows:
        return f"### {case}\n\nFY rent interval: perturbed runs missing."
    t = pd.DataFrame(rows).sort_values("delta MW")
    near = t.loc[t["delta MW"].abs().groupby(np.sign(t["delta MW"])).idxmin()]
    lo, hi = sorted(near["value of a pk MW $/MW-yr"])
    cfix = terms["cfix_pk"]
    miss = max(lo - cfix, cfix - hi, 0.0) / cfix
    return "\n\n".join([f"### {case}", table(t, ",.1f"),
                        f"pk = {terms['pk']}, C_fix {cfix:,.0f}; FY one-sided values at the smallest step: [{lo:,.0f}, {hi:,.0f}] "
                        f"$/MW-yr = [{lo / cfix - 1:+.4f}, {hi / cfix - 1:+.4f}] of C_fix; C_fix "
                        f"{'inside' if miss == 0 else 'outside'} the interval, distance {miss:.4f} of C_fix "
                        f"(reported, not a criterion; Q20 as specified judges the solver's rent)"])


# ------------------------------------------------------------------------------------------------ F7-R-1 stress study
def stress_row(job: Path) -> dict:
    """One `capex run` job y4_<set>: time, health and certificate state, verdict of that option set."""
    row = g710b.job_row(job)
    rec, machine = g710b.read_json(job / f"{job.name}.record.json"), g710b.read_json(job / "machine.json")
    health = pd.read_csv(job / job.name / "health.csv") if (job / job.name / "health.csv").exists() else None
    certs = None if health is None else health[health["family"] == "build"]
    certs_ok = certs is not None and len(certs) > 0 and certs["status"].isin(("pass", "warn")).all()
    health_ok = health is not None and not health["status"].eq("fail").any() and rec.get("valid") is True
    t = row["solve s"]
    ok = bool(row["finished"] and health_ok and certs_ok and t is not None and t <= SOLVE_MAX_S)
    stage = rec.get("stage_s") or {}
    return {"job": job.name, "options": " ".join(f"{k}={v}" for k, v in (rec.get("options") or {}).items()) or "-",
            "cpu": machine.get("cpu_model", "-"), "finished": row["finished"], "valid": rec.get("valid"),
            "solve min": None if t is None else round(t / 60, 1), "crossover s": stage.get("crossover"),
            "ipm it": (rec.get("iterations") or {}).get("ipm"), "simplex it": (rec.get("iterations") or {}).get("simplex"),
            "peak GiB": row["peak GiB"], "Z": row["Z"], "health": rec.get("health"), "non-pass checks": row["non-pass checks"],
            "C1-C9 rows": "-" if certs is None else f"{int(certs['status'].eq('pass').sum())}/{len(certs)} pass",
            "verdict": pf(ok) if row["finished"] else "not finished (FAIL)"}


def profile_rows(root: Path) -> pd.DataFrame:
    rows = []
    for path in sorted(root.glob("profile_y*_*/profile.json")):
        rec = json.loads(path.read_text())
        n, name = path.parent.name.removeprefix("profile_y").split("_", 1)
        cpu = g710b.read_json(path.parent / "machine.json").get("cpu_model", "-")
        rows.append({"set": name, "N_y": int(n), "cpu": cpu, "nnz": rec["nnz"], "presolved nnz": (rec["presolved"] or {}).get("nnz"),
                     "dense cols": rec["ipx_numbers"].get("Number of dense columns"), "ipm it": rec["ipm_iterations"],
                     "s / it": rec["ipm_s_per_iteration"], "s / it by quarter": rec["ipm_s_per_iteration_by_quarter"],
                     "ipm s": rec["ipm_s"], "crossover s": rec["crossover_s"], "clean-up s": rec.get("cleanup_simplex_s"),
                     "total s": rec["solve_s"], "crossover share": rec.get("crossover_share"), "status": rec["status"]})
    return pd.DataFrame(rows)


def exponents(rows: pd.DataFrame) -> list[str]:
    """Log-log slopes over N_y of the profile columns, per option set with all of N_y = 1, 2, 4."""
    out = []
    for name, grp in rows.groupby("set"):
        grp = grp.set_index("N_y")
        if not set(PROFILE_YEARS) <= set(grp.index):
            continue
        fit = {c: np.polyfit(np.log(PROFILE_YEARS), np.log(grp.loc[list(PROFILE_YEARS), c].astype(float)), 1)[0]
               for c in ("nnz", "ipm it", "s / it", "total s")}
        out.append(f"- {name}: exponent of N_y over {{1,2,4}}: " + ", ".join(f"{c} {v:.2f}" for c, v in fit.items()))
    return out


def stress(root: Path) -> str:
    rows = pd.DataFrame([stress_row(p) for p in sorted(root.glob("y4_*")) if p.is_dir()])
    out = ["## F7-R-1 `pjm_scale_synth` N_y = 4, HiGHS option sets", table(rows.fillna("-")) if len(rows) else "(no runs)"]
    passed = rows[rows["verdict"] == "PASS"] if len(rows) else rows
    if len(passed):
        best = passed.sort_values("solve min").iloc[0]
        out.append(f"F7-R-1 solve <= 30 min with health and C1-C9: PASS ({best['job']}, {best['solve min']} min)")
    else:
        fastest = rows.dropna(subset=["solve min"]).sort_values("solve min").head(1) if len(rows) else rows
        note = "no finished run" if fastest.empty else f"fastest {fastest.iloc[0]['job']} {fastest.iloc[0]['solve min']} min"
        out.append(f"F7-R-1 solve <= 30 min with health and C1-C9: **FAIL** ({note}) -> root-cause record + owner ruling")
    prof = profile_rows(root)
    out += ["## Root-cause profile (HiGHS log, timing record)", table(prof.fillna("-"), ",.4g") if len(prof) else "(no profile)",
            *exponents(prof)]
    return "\n\n".join(out)


def main() -> int:
    mode, root, cases = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    if mode == "stress":
        print(stress(root))
    elif mode == "perturb":
        print(perturb(root, cases[0], float(cases[1]), Path(cases[2])).to_string())
    else:
        section = {"q19": q19_case, "q20": q20_case, "interval": interval}[mode]
        print("\n\n".join(section(root, c) for c in cases))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
