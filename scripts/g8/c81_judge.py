"""G8-8 part A judge (verifier): C8-1 foresight runs, gate-8.md sections 2, 5, 8; formulation F-0.9 section 7.0.11.

  python scripts/g8/c81_judge.py ROOT [--part rts|synth|all] [--json FILE] [--emit]

ROOT holds the artifacts of .github/workflows/gate8-c81.yml: any depth, `<label>/` run folders with `<label>.record.json`
beside them. Labels `c81.<case>.<mode>`, case in {my, prm, synth}, mode in {perfect, myopic, rolling2, ...}.
Read-only: nothing is solved. Prints markdown; --json writes every table and verdict as one JSON file. Exit 1 on any FAIL.

Judged (thresholds from the frozen gate text; none is set here):
  J1  run finished: exit 0, status Optimal, `valid`, no health row `fail` (top level and every window)
  J2  UNEXPLAINED = 0 in every year of every window and of the chain: counted here from price_setter.csv (primary_class);
      capacity_price.csv class not UNEXPLAINED (prm)
  J3  certificates C1-C9 and L1: every `build.*` health row `pass` in every window; `build.linear` value 0
  J4  g1 `my.chain`: health row pass, and recomputed here from the stored tables:
      (i)   every earlier vintage in window j has x = x_max = chain x (exact float equality) and c_pv_usd = 0
      (ii)  every free column of window j carries the chain's (case) x_max
      (iii) Z_chain = sum c_case x_hat + sum_y PV(var + use) of year y in its decision window, rel 1e-9 vs run.json
      (iv)  |Z_chain - Z_eval| <= 1e-7 Z_PF
  J5  g2 `my.regret_sign`: R = Z_eval - Z_PF >= -1e-7 Z_PF (Z_eval, Z_PF read from windows/eval, windows/pf)
  J6  g3 `my.fingerprint` pass; J* window fingerprints, pairwise different; J* = max(1, N - k + 1)
  J7  `my.window_feasible` pass
  J8  per-vintage PV zero profit against the window coefficients: `my.zero_profit` pass in every window and
      max zero_profit_gap_rel over interior free columns <= 1e-6
  J9  windows/pf equals the separately solved `perfect` run: Z rel <= 1e-9 (same LP, two solves)
  J10 peak RSS <= 5.0 GiB (warn > 4.0 GiB)
  J11 no health row `fail` in windows/pf or windows/eval, where their health.csv is present (formulation 7.0.16 item 4,
      finding F8-11-A-4); the chain's `my.regret_runs` row is reported, and is absent in pre-amendment-2 artifacts
Timing runs (`my.regret = off`): J1, J3, J6, J7, J10 and `my.chain` pass; legs (iv) and g2 must read `skipped`, never `pass`.
Reported, not judged: builds by vintage and tech, kappa per year, stranded value, myopic - perfect build timing, solve times.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

GIB = 1024.0
OPERATING = ["var", "use", "res", "res_tb"]                      # a year's dispatch cost; res, res_tb exist only with reserves on (Gate 9)
TOL_CHAIN, TOL_RECOMP, TOL_ZP, TOL_PF = 1e-7, 1e-9, 1e-6, 1e-9
RSS_FAIL_MB, RSS_WARN_MB = 5.0 * GIB, 4.0 * GIB
G7_Z = {"my": 22_432_140_782.58, "prm": 28_097_021_823.53}      # reports/gate-7-evidence.md (run 51544367252), reported only


def rd(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, keep_default_na=False, na_values=[""])


def pf(ok: bool) -> str:
    return "PASS" if ok else "FAIL"


def table(df: pd.DataFrame, fmt: str = ",.1f") -> str:
    def cell(v):
        if isinstance(v, float):
            return "" if pd.isna(v) else format(v, fmt)
        return str(v)
    head = "| " + " | ".join(str(c) for c in df.columns) + " |"
    rows = ["| " + " | ".join(cell(v) for v in r) + " |" for r in df.astype(object).itertuples(index=False, name=None)]
    return "\n".join([head, "|" + "---|" * len(df.columns), *rows])


def z_of(d: Path) -> float:
    """PV objective without the constant Z0, from pv_cost_by_year.csv (own sum over components)."""
    pv = rd(d / "pv_cost_by_year.csv")
    pv = pv[pv["component"].isin(["inv", "fom", *OPERATING])]
    return float(pv["pv_usd"].sum())


def unexplained(d: Path) -> dict:
    out: dict = {}
    f = d / "price_setter.csv"
    if f.exists():
        ps = rd(f)
        for y, g in ps.groupby("year") if "year" in ps else [("-", ps)]:
            out[str(y)] = int((g["primary_class"] == "UNEXPLAINED").sum())
    f = d / "capacity_price.csv"
    if f.exists():
        out["kappa"] = int(rd(f)["class"].astype(str).str.startswith("UNEXPLAINED").sum())
    return out


def health(d: Path) -> pd.DataFrame:
    return rd(d / "health.csv")


def hrow(h: pd.DataFrame, check: str):
    r = h[h["check_id"] == check]
    return None if r.empty else r.iloc[0]


class Verdict:
    def __init__(self, label: str):
        self.label, self.rows = label, []

    def add(self, key: str, ok: bool | None, text: str) -> None:
        self.rows.append({"run": self.label, "check": key, "verdict": "n/a" if ok is None else pf(ok), "detail": text})

    @property
    def ok(self) -> bool:
        return all(r["verdict"] != "FAIL" for r in self.rows)


def window_dirs(d: Path) -> list[Path]:
    return sorted(p for p in (d / "windows").glob("w[0-9]*") if p.is_dir()) if (d / "windows").exists() else []


def judge_common(v: Verdict, d: Path, rec: dict, levels: list[tuple[str, Path]]) -> None:
    run = json.loads((d / "run.json").read_text())
    fails, warns = [], set()
    for name, p in levels:
        h = health(p)
        fails += [f"{name}:{r.check_id} ({r.value}; {str(r.detail)[:120]})" for r in h[h["status"] == "fail"].itertuples()]
        warns |= set(h.loc[h["status"] == "warn", "check_id"])
    ok = rec.get("returncode") == 0 and run.get("status") == "Optimal" and bool(run.get("valid")) and not fails
    v.add("J1 finished, health", ok, f"exit {rec.get('returncode')}, status {run.get('status')}, valid {run.get('valid')}, health "
          f"{run.get('health')}; fail rows {fails or 0}; warn {sorted(warns) or 'none'}; levels {len(levels)}")
    certs, bad, lin = 0, [], []
    for name, p in levels:
        h = health(p)
        b = h[h["family"] == "build"]
        certs += len(b)
        bad += [f"{name}:{r.check_id} {r.status}" for r in b.itertuples() if r.status != "pass"]
        r = hrow(h, "build.linear")
        lin.append(None if r is None else float(r["value"]))
    v.add("J3 C1-C9, L1", certs > 0 and not bad and all(x == 0.0 for x in lin),
          f"{certs} build rows over {len(levels)} level(s), not pass: {bad or 0}; build.linear values {sorted(set(map(str, lin)))}")
    rss = float(rec.get("peak_rss_mb") or float("nan"))
    v.add("J10 memory", rss <= RSS_FAIL_MB, f"peak RSS {rss / GIB:.2f} GiB (limit 5.0, warn 4.0{'; WARN' if rss > RSS_WARN_MB else ''})")


def judge_regret_runs(v: Verdict, d: Path) -> None:
    """J11: the health reports of the perfect-foresight and the evaluation LP, read directly (7.0.16 item 4)."""
    seen, parts, bad = 0, [], []
    for name in ("pf", "eval"):
        f = d / "windows" / name / "health.csv"
        if not f.exists():
            parts.append(f"windows/{name}/health.csv absent")
            continue
        h = rd(f)
        fails = h[h["status"] == "fail"]
        seen += 1
        parts.append(f"windows/{name}: {len(fails)} fail of {len(h)} rows")
        bad += [f"{name}:{r.check_id} ({r.value})" for r in fails.itertuples()]
    row = hrow(health(d), "my.regret_runs")
    parts.append("my.regret_runs absent (pre-amendment-2 artifact)" if row is None
                 else f"my.regret_runs {row['status']}, value {row['value']}")
    ok = False if bad or (row is not None and row["status"] == "fail") else (True if seen else None)
    v.add("J11 PF and evaluation LP health", ok, "; ".join(parts) + (f"; fail rows {bad}" if bad else ""))


def stored_unrecovered(d: Path) -> pd.DataFrame | None:
    """A run's unrecovered-cost table under either name (formulation 7.0.17 item 1; Gate 8 artifacts have
    stranded.csv / stranded_usd), with the value column as `stranded_usd`; None if the run has neither."""
    for name in ("unrecovered.csv", "stranded.csv"):
        if (d / name).exists():
            return rd(d / name).rename(columns={"unrecovered_usd": "stranded_usd"})
    return None


def stranded_report(d: Path) -> str:
    """J12 text (formulation 7.0.15 item 9): total stranded_usd with its non-unique share, by vintage and tech, and the unclipped net."""
    s = stored_unrecovered(d)
    if s is None:
        return "unrecovered.csv absent"
    if s.empty:
        return "unrecovered.csv has no rows"
    usd = s["stranded_usd"].fillna(0.0)
    # one asset per (resource, vintage): a storage flag on the xE row covers the value written on the xP row (7.0.16 item 5)
    flag = s["rent_note"].fillna("").astype(str).str.strip() != ""
    flag = flag.groupby([s["resource_id"], s["vintage"]]).transform("any")
    s = s.assign(usd=usd, nu=usd.where(flag, 0.0), cost=s["c_case_pv_usd"] * s["x"])

    def part(nu: float, tot: float) -> str:
        return f"$ {tot:,.0f}, of which non-unique $ {nu:,.0f} ({f'{nu / tot:.1%}' if tot > 0 else 'n/a'})"

    def split(col: str) -> str:
        key = s[col] if col in s else s["resource_id"]
        g = s.groupby(key)[["usd", "nu"]].sum()
        return "; ".join(f"{k}: {part(r.nu, r.usd)}" for k, r in g.iterrows())

    first = int(rd(d / "builds.csv")["vintage"].min())
    fv = s[s["vintage"] == first]
    cost = float(fv["cost"].sum())
    share = (f"{fv['usd'].sum() / cost:.2%} of its cost $ {cost:,.0f}, of which non-unique {fv['nu'].sum() / cost:.2%}"
             if cost > 0 else "n/a (no cost)")
    net = (f"$ {float((s['net_usd_per_unit'] * s['x']).sum()):,.0f}" if "net_usd_per_unit" in s else "n/a (no column)")
    return (f"total stranded {part(s['nu'].sum(), s['usd'].sum())}. By vintage [{split('vintage')}]. By tech [{split('tech')}]. "
            f"First vintage {first} stranded {share}. net (unclipped) {net}")


def judge_stranded(v: Verdict, d: Path) -> None:
    """J12: information only, never fails a case."""
    try:
        text = stranded_report(d)
    except Exception as exc:
        text = f"not computed: {type(exc).__name__}: {exc}"
    v.add("J12 stranded value (information)", None, text)


def judge_unexplained(v: Verdict, levels: list[tuple[str, Path]]) -> None:
    counts = {name: unexplained(p) for name, p in levels}
    seen = sum(len(c) for c in counts.values())
    tot = sum(sum(c.values()) for c in counts.values())
    v.add("J2 UNEXPLAINED = 0", seen > 0 and tot == 0 and all(counts[n] for n, _ in levels), f"zone-hours by level and year {counts}")


def judge_foresight(v: Verdict, d: Path, rec: dict, perfect: Path | None, timing: bool) -> dict:
    run = json.loads((d / "run.json").read_text())
    wins = window_dirs(d)
    levels = [("chain", d), *[(w.name, w) for w in wins]]
    judge_common(v, d, rec, levels if not timing else [("chain", d), *[(w.name, w) for w in wins if (w / "health.csv").exists()]])
    if not timing:
        judge_unexplained(v, levels)
    else:
        r = hrow(health(d), "price_setter.unexplained")
        v.add("J2 UNEXPLAINED = 0", r is not None and r["status"] == "pass" and float(r["value"]) == 0.0,
              f"health row only (slim timing run): {None if r is None else r['detail']}")
    judge_regret_runs(v, d)
    judge_stranded(v, d)
    h = health(d)
    chain = rd(d / "foresight_chain.csv")
    top = rd(d / "builds.csv")
    key = ["resource_id", "column", "vintage"]
    years = sorted(int(y) for y in top["vintage"].unique())
    k = int(run.get("foresight_window") or 1)
    j_star = max(1, len(years) - k + 1)
    # --- g1 own legs
    notes, ok_i, ok_ii = [], True, True
    if not timing or all((w / "builds.csv").exists() for w in wins):
        t = top.set_index(key)
        for j, w in enumerate(wins, start=1):
            b = rd(w / "builds.csv").set_index(key)
            first = int(chain.loc[chain["window"] == j, "first_year"].iloc[0])
            fixed = b[b.index.get_level_values("vintage") < first]
            free = b[b.index.get_level_values("vintage") >= first]
            ref = t.loc[fixed.index]
            n_bad = int(((fixed["x"].to_numpy() != ref["x"].to_numpy()) | (fixed["x_max"].to_numpy() != ref["x"].to_numpy())
                         | (fixed["c_pv_usd"].to_numpy() != 0.0)).sum())
            early = t[t.index.get_level_values("vintage") < first]     # item 2e: alive in some window year <=> v + L > first window year
            want = set(early.index[early.index.get_level_values("vintage") + early["life_tech_yr"].to_numpy() > first])
            missing = want ^ set(fixed.index)
            ok_i &= n_bad == 0 and not missing
            ref_free = t.loc[free.index]
            n_bad_free = int((free["x_max"].to_numpy() != ref_free["x_max"].to_numpy()).sum())
            ok_ii &= n_bad_free == 0
            notes.append(f"w{j:02d}: {len(fixed)} fixed (bad {n_bad}, set differs from item 2e by {len(missing)}), {len(free)} free (x_max differs {n_bad_free})")
    decided = {}
    for r in chain.itertuples():
        for y in str(r.decided_vintages).replace(";", " ").replace(",", " ").split():
            decided[int(float(y))] = int(r.window)
    inv = float((top["c_pv_usd"] * top["x"]).sum())
    op = 0.0
    for y, j in decided.items():
        pv = rd(d / "windows" / f"w{j:02d}" / "pv_cost_by_year.csv")
        pv = pv[pv["component"].isin(OPERATING)]
        op += float(pv.loc[pv["year"].astype(float) == float(y), "pv_usd"].sum())
    z_own = inv + op
    z_chain = float(run["z_chain_usd"])
    rel_iii = abs(z_own - z_chain) / max(1.0, abs(z_chain))
    row = hrow(h, "my.chain")
    out = {"z_chain": z_chain, "z_chain_own": z_own, "windows": len(wins), "k": k}
    if timing:
        ok = (row is not None and row["status"] in ("pass", "skipped") and "skipped" in str(row["detail"]) and ok_i and ok_ii
              and rel_iii <= TOL_RECOMP and set(decided) == set(years))
        v.add("J4 g1 my.chain", ok, f"health {None if row is None else row['status']}: {None if row is None else str(row['detail'])[:160]}; own (i) "
              f"{pf(ok_i)}, (ii) {pf(ok_ii)}, (iii) Z_chain own vs run.json rel {rel_iii:.1e}; (iv) not solved (my.regret off)")
        r2 = hrow(h, "my.regret_sign")
        v.add("J5 g2 my.regret_sign", r2 is not None and r2["status"] == "skipped", f"status {None if r2 is None else r2['status']} (must be skipped, never pass)")
    else:
        if (d / "windows" / "eval").exists():
            z_eval, z_pf = z_of(d / "windows" / "eval"), z_of(d / "windows" / "pf")
        else:                                                       # one window, k >= N (item 11): no PF or evaluation solve
            z_eval = z_pf = float(rd(d / "regret.csv").set_index("year").loc["total", "z_pf_pv_usd"])
            notes.append("one window (k >= N): Z_PF = Z_eval := window objective, read from regret.csv")
        rel_iv = abs(z_chain - z_eval) / z_pf
        regret = z_eval - z_pf
        ok = (row is not None and row["status"] == "pass" and ok_i and ok_ii and rel_iii <= TOL_RECOMP and rel_iv <= TOL_CHAIN
              and set(decided) == set(years))
        v.add("J4 g1 my.chain", ok, f"health {None if row is None else row['status']}; own (i) {pf(ok_i)}, (ii) {pf(ok_ii)}; (iii) Z_chain own "
              f"{z_own:,.2f} vs run.json {z_chain:,.2f} rel {rel_iii:.1e} (1e-9); (iv) |Z_chain - Z_eval| / Z_PF {rel_iv:.1e} (1e-7); "
              + "; ".join(notes))
        r2 = hrow(h, "my.regret_sign")
        v.add("J5 g2 regret >= 0", r2 is not None and r2["status"] == "pass" and regret >= -TOL_CHAIN * z_pf,
              f"R = {regret:,.2f} $ PV = {regret / z_pf:.3%} of Z_PF {z_pf:,.2f}; Z_eval {z_eval:,.2f}; health {None if r2 is None else r2['status']}")
        out |= {"z_eval": z_eval, "z_pf": z_pf, "regret": regret, "regret_rel": regret / z_pf}
        zp_rows, worst = [], 0.0
        for j, w in enumerate(wins, start=1):
            b = rd(w / "builds.csv")
            first = int(chain.loc[chain["window"] == j, "first_year"].iloc[0])
            fr = b[(b["vintage"] >= first) & (b["status"] == "interior")]
            worst = max(worst, float(fr["zero_profit_gap_rel"].abs().max()) if len(fr) else 0.0)
            r3 = hrow(health(w), "my.zero_profit")
            zp_rows.append(None if r3 is None else r3["status"])
        v.add("J8 window zero profit", all(s == "pass" for s in zp_rows) and worst <= TOL_ZP,
              f"my.zero_profit per window {zp_rows}; max gap over interior free columns {worst:.1e} (1e-6)")
        if perfect is not None:
            zp = z_of(perfect)
            rel = abs(zp - z_pf) / zp
            v.add("J9 windows/pf = perfect run", rel <= TOL_PF, f"Z {z_pf:,.2f} vs {zp:,.2f}, rel {rel:.1e} (1e-9)")
        else:
            v.add("J9 windows/pf = perfect run", False, "perfect run missing")
    fps = run.get("window_fingerprints") or []
    r4 = hrow(h, "my.fingerprint")
    v.add("J6 g3 fingerprints", r4 is not None and r4["status"] == "pass" and len(fps) == j_star == len(wins) and len(set(fps)) == len(fps),
          f"health {None if r4 is None else r4['status']}; {len(fps)} window fingerprints, {len(set(fps))} distinct, J* = {j_star}, window folders {len(wins)}")
    r5 = hrow(h, "my.window_feasible")
    v.add("J7 my.window_feasible", r5 is not None and r5["status"] == "pass", f"{None if r5 is None else r5['detail']}")
    return out


def judge_perfect(v: Verdict, d: Path, rec: dict, case: str) -> dict:
    judge_common(v, d, rec, [("perfect", d)])
    judge_unexplained(v, [("perfect", d)])
    z = z_of(d)
    ref = G7_Z.get(case)
    extra = (d / "foresight_chain.csv").exists() or (d / "windows").exists()
    v.add("A10 perfect writes no foresight file", not extra, "foresight_chain.csv / windows/ absent" if not extra else "present")
    if ref:
        v.add("Gate 7 Z (reported)", None, f"Z {z:,.2f} vs Gate 7 C7-1 {ref:,.2f}, rel {abs(z - ref) / ref:.1e}")
    return {"z_pf": z}


def builds_table(d: Path) -> pd.DataFrame:
    b = rd(d / "builds.csv")
    return b.groupby(["tech", "column", "vintage"], as_index=False)["x"].sum()


def timing_rows(label: str, d: Path, rec: dict) -> list[dict]:
    run = json.loads((d / "run.json").read_text())
    rows = []
    for w in run.get("windows") or []:
        st = w.get("stage_s") or {}
        rows.append({"run": label, "window": f"w{int(w['window']):02d}", "years": " ".join(str(y) for y in w.get("years", [])),
                     "rows": w.get("rows"), "cols": w.get("cols"), "nnz": w.get("nnz"), "solve_s": w.get("solve_time_s"),
                     "build_s": st.get("build"), "audit_s": st.get("audit"),
                     "iter": json.dumps(w.get("iterations") or {}, separators=(",", ":"))})
    tot = sum(float(r["solve_s"] or 0) for r in rows) if rows else float(run.get("solve_time_s") or 0)
    rows.append({"run": label, "window": "total" if rows else "single LP", "years": "", "rows": run.get("rows"), "cols": run.get("cols"),
                 "nnz": run.get("nnz"), "solve_s": tot if rows else run.get("solve_time_s"), "build_s": (run.get("stage_s") or {}).get("build"),
                 "audit_s": (run.get("stage_s") or {}).get("audit"),
                 "iter": f"wall {float(rec.get('median_wall_s') or 0):.0f} s; peak RSS {float(rec.get('peak_rss_mb') or 0):.0f} MB; "
                         f"run solve_time_s {run.get('solve_time_s')}; cpu {(run.get('machine') or {}).get('cpu_model')}; "
                         f"options {json.dumps(run.get('solver_options') or {}, separators=(',', ':'))}"})
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--part", choices=["rts", "synth", "all"], default="all", help="which runs must be present (a missing one is a FAIL)")
    ap.add_argument("--emit", action="store_true", help="also print the JSON as base64 gzip lines `C81B64 <n> <chunk>`")
    args = ap.parse_args()
    recs = {p.name[: -len(".record.json")]: (p, json.loads(p.read_text())) for p in sorted(args.root.rglob("c81.*.record.json"))}
    runs = {lab: (p.parent / lab, rec) for lab, (p, rec) in recs.items()}
    verdicts: list[Verdict] = []
    info: dict[str, dict] = {}
    tables: dict[str, list[dict]] = {"timing": []}
    print("# G8-8 part A: C8-1 foresight judge (gate-8.md sections 2, 5, 8; formulation 7.0.11)\n")
    print(f"Runs found: {sorted(runs)}\n")
    expected = ([f"c81.{c}.{m}" for c in ("my", "prm") for m in ("perfect", "myopic", "rolling2")] if args.part in ("rts", "all") else []) \
        + (["c81.synth.myopic"] if args.part in ("synth", "all") else [])
    for lab in sorted(set(expected) | set(runs)):
        v = Verdict(lab)
        verdicts.append(v)
        if lab not in runs or not (runs[lab][0] / "run.json").exists():
            rc = runs[lab][1].get("returncode") if lab in runs else None
            v.add("J1 finished, health", False if lab in expected else None, f"no run.json (record exit {rc}); run missing, failed or timed out")
            continue
        d, rec = runs[lab]
        _, case, mode = lab.split(".", 2)
        try:
            if mode == "perfect":
                info[lab] = judge_perfect(v, d, rec, case)
            else:
                pdir = runs.get(f"c81.{case}.perfect", (None, None))[0]
                timing = json.loads((d / "run.json").read_text()).get("regret") is False
                info[lab] = judge_foresight(v, d, rec, pdir if pdir is not None and (pdir / "run.json").exists() else None, timing)
                info[lab]["timing_only"] = timing
            tables["timing"] += timing_rows(lab, d, rec)
        except Exception as exc:  # a judge crash on one run is a FAIL of that run, and the other runs are still judged
            v.add("judge error", False, f"{type(exc).__name__}: {exc}")
    allrows = [r for v in verdicts for r in v.rows]
    tables["verdicts"] = allrows
    print("## 1. Verdict per run\n")
    print(table(pd.DataFrame([{"run": v.label, "verdict": pf(v.ok), "checks": len(v.rows),
                               "failed": ", ".join(r["check"] for r in v.rows if r["verdict"] == "FAIL") or "-"} for v in verdicts])))
    print("\n## 2. Every check\n")
    print(table(pd.DataFrame(allrows)))
    summary = []
    for case in ("my", "prm"):
        modes = [m for m in ("perfect", "myopic", "rolling2") if f"c81.{case}.{m}" in runs and (runs[f"c81.{case}.{m}"][0] / "run.json").exists()]
        if not modes:
            continue
        print(f"\n## 3. `rts_gmlc_x_{'my' if case == 'my' else 'my_prm'}`: reported tables\n")
        dirs = {m: runs[f"c81.{case}.{m}"][0] for m in modes}
        # regret
        rows = []
        for m in modes:
            i = info.get(f"c81.{case}.{m}", {})
            rows.append({"mode": m, "Z_PF $": i.get("z_pf"), "Z_chain $": i.get("z_chain"), "Z_eval $": i.get("z_eval"),
                         "regret $ PV": i.get("regret", 0.0 if m == "perfect" else None),
                         "regret % of Z_PF": 100 * i["regret_rel"] if "regret_rel" in i else (0.0 if m == "perfect" else None)})
        summary += [{"case": case, **r} for r in rows]
        print("### Objective and regret (PV to the first year, without Z0)\n\n" + table(pd.DataFrame(rows), ",.4f"))
        for m in modes:
            if m != "perfect" and (dirs[m] / "regret.csv").exists():
                rg = rd(dirs[m] / "regret.csv")
                tables[f"regret_by_year.{case}.{m}"] = rg.to_dict("records")
                print(f"\n### Regret by year, {m} ($; a year may be negative, only the total is sign-checked)\n\n"
                      + table(rg[["year", "z_pf_pv_usd", "z_eval_pv_usd", "regret_undisc_usd", "regret_pv_usd", "regret_rel"]], ",.6g"))
        # builds
        bt = None
        for m in modes:
            t = builds_table(dirs[m]).rename(columns={"x": m})
            bt = t if bt is None else bt.merge(t, on=["tech", "column", "vintage"], how="outer")
        bt = bt.fillna(0.0).sort_values(["tech", "column", "vintage"])
        bt = bt[(bt[modes].abs() > 1e-6).any(axis=1)]
        tables[f"builds.{case}"] = bt.to_dict("records")
        print("\n### Builds by tech and vintage (MW; column xe = MWh), system level\n\n" + table(bt, ",.2f"))
        if "perfect" in modes:
            for m in modes:
                if m == "perfect":
                    continue
                dt = bt.assign(delta=bt[m] - bt["perfect"]).pivot_table(index=["tech", "column"], columns="vintage", values="delta", aggfunc="sum").fillna(0.0)
                cum = dt.cumsum(axis=1)
                dt.columns = [f"build {c}" for c in dt.columns]
                cum.columns = [f"cum to {c}" for c in cum.columns]
                both = pd.concat([dt, cum], axis=1).reset_index()
                both = both[(both.drop(columns=["tech", "column"]).abs() > 0.05).any(axis=1)]
                tables[f"timing_delta.{case}.{m}"] = both.to_dict("records")
                print(f"\n### {m} minus perfect: build timing (MW by tech and vintage; cum = installed new capacity difference in that year)\n\n"
                      + table(both, ",.1f"))
        # kappa
        if all((dirs[m] / "capacity_price.csv").exists() for m in modes):
            kp = None
            for m in modes:
                cp = rd(dirs[m] / "capacity_price.csv")[["year", "kappa_mw_yr", "class"]].rename(columns={"kappa_mw_yr": f"kappa {m} $/MW-yr", "class": f"class {m}"})
                kp = cp if kp is None else kp.merge(cp, on="year", how="outer")
            tables[f"kappa.{case}"] = kp.to_dict("records")
            print("\n### Capacity price kappa per year\n\n" + table(kp, ",.0f"))
        # stranded
        for m in modes:
            s = stored_unrecovered(dirs[m])
            if s is None:
                continue
            s["rent_note"] = s["rent_note"].fillna("")
            own = (-(s["pv_rent_chain_usd"] - s["c_case_pv_usd"])).clip(lower=0.0) * s["x"]
            diff = float((own - s["stranded_usd"]).abs().max()) if len(s) else 0.0
            s["cost_usd"] = s["c_case_pv_usd"] * s["x"]
            g = s.groupby(["vintage", "tech", "column"], as_index=False).agg(x=("x", "sum"), pv_cost_usd=("cost_usd", "sum"),
                                                                           stranded_usd=("stranded_usd", "sum"),
                                                                           non_unique_rows=("rent_note", lambda c: int((c != "").sum())))
            g = g[g["x"].abs() > 1e-6]
            g["stranded % of cost"] = 100 * g["stranded_usd"] / g["pv_cost_usd"]
            tables[f"stranded.{case}.{m}"] = g.to_dict("records")
            byv = g.groupby("vintage", as_index=False)[["pv_cost_usd", "stranded_usd"]].sum()
            byv["stranded % of cost"] = 100 * byv["stranded_usd"] / byv["pv_cost_usd"]
            tables[f"stranded_by_vintage.{case}.{m}"] = byv.to_dict("records")
            print(f"\n### Stranded value, {m} (PV $; own recompute max(0, c_case - PV chain rent) x vs file: max abs diff {diff:.3g} $; "
                  f"rows flagged non-unique are a report, not judged)\n\n" + table(g, ",.2f") + "\n\n" + table(byv, ",.2f"))
    tables["summary"] = summary
    print("\n## 4. Solve time per window and total\n")
    print(table(pd.DataFrame(tables["timing"]), ",.2f"))
    for lab in sorted(runs):
        if ".synth." in lab and (runs[lab][0] / "foresight_chain.csv").exists():
            fc = rd(runs[lab][0] / "foresight_chain.csv")
            tables[f"chain.{lab}"] = fc.to_dict("records")
            print(f"\n### foresight_chain.csv, {lab}\n\n" + table(fc, ",.6g"))
    ok = all(v.ok for v in verdicts)
    print(f"\n## Overall: {pf(ok)} ({sum(v.ok for v in verdicts)} of {len(verdicts)} runs pass)")
    if args.emit:                                                  # the work session reads job logs only (DECISIONS 91)
        import base64
        import gzip
        blob = base64.b64encode(gzip.compress(json.dumps({"overall": pf(ok), "info": info, "tables": tables}, default=str,
                                                         separators=(",", ":")).encode())).decode()
        for i in range(0, len(blob), 3000):
            print(f"C81B64 {i // 3000:04d} {blob[i:i + 3000]}")
        print("C81B64 END")
    if args.json:
        args.json.write_text(json.dumps({"overall": pf(ok), "info": info, "tables": tables}, default=str, separators=(",", ":")))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
