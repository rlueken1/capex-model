"""G8-8 part B judge (verifier): C8-2 per-year periods vs X0^my and the `my.eoh` ledger numbers.

  python scripts/g8/c82_judge.py ROOT [--emit] [--json FILE]

ROOT holds downloaded `g88-c82-*` artifacts of one or more gate8-c82 runs (any depth). Read-only. Inputs per label:
  c82.<case>.X0.<solver>.digest.json          X0^my (full_blocks, all years), solver in {ipx, hipo}
  c82.<case>.<mode>.X16.digest.json           X(16, 4), mode in {shared, per_year}
  c82.<case>.<mode>.EV/pv_cost_by_year.csv    the X0^my LP with every build fixed at the X(16) builds (+ .EV.record.json)
  c82.eoh.<truncate|perpetuity>.digest.json   rts_gmlc_x_my staged F-0.9
Definitions and thresholds are docs/benchmarks.md row G8 (c) and are not parameters:
  per reported year y1..y_{N-1}; Z_y = the year's undiscounted inv + fom + var + use of pv_cost_by_year.
  Q2   |Z_y(X(n)) - Z_y(X0my)| / Z_y(X0my) <= 2 %
  Q3   new MW by tech (system level) per vintage v: |x - x0| <= max(10 % x0, 2 % of all new MW built through v at X0my);
       non-vacuous: at least 2 techs with >= 2 % of the X0my new MW built through y_{N-1}
  Q16  (Zhat_y - Z_y(X0my)) / Z_y(X0my) <= 1 % (signed); PV total Q16tot >= -1e-7 (X0my is optimal; below that is a bug)
  Q17r USE_y(Zhat) - USE_y(X0my) <= dK_y h*_y, dK_y = max(0.10 K_pk,y, 0.02 sum K_new,y), h* = Cfix_pk,y / (VOLL - MC_pk,y),
       pk = built firm (type TH) candidate tech alive in y with the highest MC, all terms from year y of the X0my run
  gate pass: `shared` or `per_year` passes Q2/Q3/Q16/Q17r on both cases; keep rule: 1 - Q16tot(per_year)/Q16tot(shared) >= 20 %
  on the shift case (vacuous when Q16tot(shared) < 1e-4), or per_year turns a failing Q into a pass.
A missing input is reported as NOT JUDGED, never filled in. Exit 0 = gate rule PASS, 1 = FAIL, 2 = not judged (inputs missing).
"""
from __future__ import annotations

import argparse
import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd

Q2_MAX, Q3_REL, Q3_ABS, Q3G_SHARE, Q16_MAX, Q16_SIGN = 0.02, 0.10, 0.02, 0.02, 0.01, -1e-7
KEEP_CUT, KEEP_VACUOUS = 0.20, 1e-4
CASES = ("my", "my_shift", "my_shift_1z")
REFS = ("ipx", "hipo", "benders")       # order of preference for the judged reference
MODES = ("shared", "per_year")
COMP = ("inv", "fom", "var", "use")
MW_COLS = ("x", "xP")
EPS = 1e-6


def fnum(v: float, d: int = 1) -> str:
    """A number without thousands separators (ledger rule)."""
    return "n/a" if v is None or v != v else f"{v:.{d}f}"


def pct(v: float, d: int = 3) -> str:
    return "n/a" if v is None or v != v else f"{100 * v:.{d}f} %"


def find(root: Path) -> dict:
    out: dict = {"digest": {}, "ev": {}, "record": {}}
    for f in sorted(root.rglob("*.digest.json")):
        out["digest"][f.name[:-len(".digest.json")]] = json.loads(f.read_text())
    for f in sorted(root.rglob("*.record.json")):
        label = f.name[:-len(".record.json")]
        out["record"][label] = json.loads(f.read_text())
        pv = f.parent / label / "pv_cost_by_year.csv"
        if label.endswith(".EV") and pv.exists():
            out["ev"][label[:-3]] = {"pv": pd.read_csv(pv).to_dict("records"), "record": out["record"][label]}
    return out


def spans(d: dict) -> dict[int, int]:
    years = [int(y) for y in d["years"]]
    return {y: (years[i + 1] - y if i + 1 < len(years) else int(d["tail_years"])) for i, y in enumerate(years)}


def pv_table(rows: list[dict]) -> pd.DataFrame:
    t = pd.DataFrame(rows)
    t = t[t["year"].notna() & t["component"].isin(COMP)].copy()
    t["year"] = t["year"].astype(float).astype(int)
    return t


def z_by_year(rows: list[dict]) -> dict[int, float]:
    t = pv_table(rows)
    return {int(y): float(v) for y, v in t.groupby("year")["undiscounted_usd"].sum().items()}


def pv_total(rows: list[dict]) -> float:
    return float(pv_table(rows)["pv_usd"].sum())


def pv_years(rows: list[dict], years: list[int]) -> float:
    t = pv_table(rows)
    return float(t[t["year"].isin(years)]["pv_usd"].sum())


def use_by_year(rows: list[dict], span: dict[int, int], voll: float) -> dict[int, float]:
    """Unserved energy [MWh per model year] from the `use` rows (undiscounted sum over the span's calendar years)."""
    t = pv_table(rows)
    t = t[t["component"] == "use"].set_index("year")["undiscounted_usd"]
    return {int(y): float(v) / (span[int(y)] * voll) for y, v in t.items()}


def builds_mw(d: dict) -> pd.Series:
    b = pd.DataFrame(d["builds"])
    b = b[b["column"].isin(MW_COLS)]
    return b.groupby(["tech", "vintage"])["x"].sum()


def builds_mwh(d: dict) -> pd.Series:
    b = pd.DataFrame(d["builds"])
    return b[b["column"] == "xE"].groupby(["tech", "vintage"])["x"].sum()


def q3(x: pd.Series, x0: pd.Series, reported: list[int]) -> tuple[bool, list[dict], dict]:
    techs = sorted(set(x.index.get_level_values(0)) | set(x0.index.get_level_values(0)))
    rows, ok = [], True
    for v in reported:
        through = float(sum(val for (t, vv), val in x0.items() if vv <= v))
        for t in techs:
            a, b = float(x.get((t, v), 0.0)), float(x0.get((t, v), 0.0))
            if a < EPS and b < EPS:
                continue
            limit = max(Q3_REL * b, Q3_ABS * through)
            good = abs(a - b) <= limit
            ok &= good
            rows.append({"vintage": v, "tech": t, "x": a, "x0": b, "diff": a - b, "limit": limit, "ok": bool(good)})
    cum = {t: float(sum(val for (tt, vv), val in x0.items() if tt == t and vv <= reported[-1])) for t in techs}
    total = sum(cum.values())
    big = [t for t, v in cum.items() if total > 0 and v >= Q3G_SHARE * total]
    guard = {"ok": total > 0 and len(big) >= 2, "total_mw": total, "techs": big}
    return ok, rows, guard


def q17r_terms(x0: dict, y: int, mc_src: dict | None = None) -> dict:
    """pk and its numbers in year y of the X0my run: built firm candidate tech alive in y with the highest MC.
    A reference without a dispatch table (the Benders reference) takes MC (input data: heat rate x fuel + VOM, the same in
    every run of the case) from `mc_src`, the X(16) shared run of the same case; builds, capacity and Cfix stay the reference's."""
    alive = pd.DataFrame(x0["new_alive"])
    alive = alive[(alive["year"] == y) & alive["column"].isin(MW_COLS)]
    sum_new = float(alive["new"].sum())
    firm = alive[(alive["type"] == "TH") & (alive["column"] == "x") & (alive["new"] > EPS)].set_index("tech")["new"]
    en = pd.DataFrame(x0["energy_by_tech"] if "energy_by_tech" in x0 else mc_src["energy_by_tech"])
    en = en[en["year"] == y].set_index("tech")
    mc = {t: float(en.loc[t, "cand_zvar_usd_yr"] / en.loc[t, "cand_energy_mwh"]) for t in firm.index
          if t in en.index and en.loc[t, "cand_energy_mwh"] > EPS}
    no_energy = sorted(set(firm.index) - set(mc))
    if not mc:
        raise ValueError(f"no built firm candidate tech with energy in {y}")
    pk = max(mc, key=mc.get)
    b = pd.DataFrame(x0["builds"])
    b = b[(b["tech"] == pk) & (b["column"] == "x") & (b["vintage"] <= y) & (b["x"] > 0)]
    k_pk = float(b["x"].sum())
    if abs(k_pk - float(firm[pk])) > 1e-6 * max(1.0, k_pk):
        raise ValueError(f"{pk} {y}: vintages <= y sum to {k_pk} MW but capacity_by_year says {float(firm[pk])} MW alive")
    cfix = float((b["x"] * (b["ann_usd"] + b["fom_usd"])).sum() / k_pk)
    return {"pk": pk, "k_pk": k_pk, "sum_new": sum_new, "mc_pk": mc[pk], "cfix_pk": cfix, "firm_without_energy": no_energy,
            "mc_from": "reference run" if "energy_by_tech" in x0 else "X(16) shared run (input data)"}


def judge_mode(x0: dict, xn: dict | None, ev: dict | None, mc_src: dict | None = None) -> dict:
    span, voll = spans(x0), float(x0["voll_usd_mwh"])
    years = [int(y) for y in x0["years"]]
    reported = years[:-1]
    out: dict = {"reported_years": reported, "rows": [], "missing": []}
    z0, zt0 = z_by_year(x0["pv_cost_by_year"]), pv_total(x0["pv_cost_by_year"])
    use0 = use_by_year(x0["pv_cost_by_year"], span, voll)
    if xn is None:
        out["missing"].append("X(16) run")
    if ev is None:
        out["missing"].append("evaluation LP")
    zx = z_by_year(xn["pv_cost_by_year"]) if xn else {}
    ze = z_by_year(ev["pv"]) if ev else {}
    usee = use_by_year(ev["pv"], span, voll) if ev else {}
    ok_all = not out["missing"]
    if xn:
        ok3, rows3, guard = q3(builds_mw(xn), builds_mw(x0), reported)
        out |= {"q3_rows": rows3, "q3g": guard, "q3_ok": bool(ok3 and guard["ok"])}
        bx, b0 = builds_mw(xn), builds_mw(x0)
        out["tail_builds"] = [{"tech": t, "x": float(bx.get((t, years[-1]), 0.0)), "x0": float(b0.get((t, years[-1]), 0.0))}
                              for t in sorted(set(bx.index.get_level_values(0)) | set(b0.index.get_level_values(0)))
                              if max(bx.get((t, years[-1]), 0.0), b0.get((t, years[-1]), 0.0)) > EPS]
        ok_all &= out["q3_ok"]
        out["z_xn_pv"] = pv_total(xn["pv_cost_by_year"])
        out["q2_tot"] = (out["z_xn_pv"] - zt0) / zt0
    if ev:
        out["q16_tot"] = (pv_total(ev["pv"]) - zt0) / zt0
        out["q16_tot_usd_pv"] = pv_total(ev["pv"]) - zt0
        rep0 = pv_years(x0["pv_cost_by_year"], reported)          # information: the same ratio on the reported years only
        out["q16_reported_usd_pv"] = pv_years(ev["pv"], reported) - rep0
        out["q16_reported"] = out["q16_reported_usd_pv"] / rep0
        bd = x0.get("benders")
        gap = float(bd["gap"]) if bd else 0.0          # a Benders reference is optimal only to its proven gap
        out["q16_sign_ok"] = bool(out["q16_tot"] >= Q16_SIGN - gap)
        if bd:
            out["q16_tot_vs_lb"] = (pv_total(ev["pv"]) - bd["lb_usd_pv"]) / bd["lb_usd_pv"]      # upper bound on the true Q16tot
        out["ev_health_fail"] = ev["record"].get("health_fail")
        out["ev_status"] = ev["record"].get("status")
        ok_all &= out["q16_sign_ok"] and not out["ev_health_fail"] and out["ev_status"] == "Optimal"
    if xn:
        out["xn_health"] = xn["run"].get("health")
        out["xn_valid"] = xn["run"].get("valid")
        ok_all &= bool(out["xn_valid"]) and out["xn_health"] != "fail"
    for y in reported:
        row: dict = {"year": y, "z_x0": z0[y]}
        if xn:
            row["q2"] = abs(zx[y] - z0[y]) / z0[y]
            row["q2_ok"] = bool(row["q2"] <= Q2_MAX)
            row["q3_ok"] = bool(all(r["ok"] for r in out["q3_rows"] if r["vintage"] == y))
            ok_all &= row["q2_ok"]
        if ev:
            row["q16"] = (ze[y] - z0[y]) / z0[y]
            row["q16_ok"] = bool(row["q16"] <= Q16_MAX)
            ok_all &= row["q16_ok"]
            try:
                t = q17r_terms(x0, y, mc_src)
                dk = max(0.10 * t["k_pk"], 0.02 * t["sum_new"])
                h = t["cfix_pk"] / (voll - t["mc_pk"])
                row |= {"use_ev": usee[y], "use_x0": use0[y], "q17r_value": usee[y] - use0[y], "q17r_limit": dk * h, "dk": dk, "h_star": h} | t
                row["q17r_ok"] = bool(row["q17r_value"] <= row["q17r_limit"])
            except (ValueError, KeyError) as e:
                row |= {"q17r_ok": False, "q17r_error": f"{type(e).__name__}: {e}"}
            ok_all &= row["q17r_ok"]
        out["rows"].append(row)
    yt = years[-1]                                   # tail year: reported, not judged (benchmarks G8 (c): y1..y_N-1)
    tail: dict = {"year": yt, "z_x0": z0[yt], "use_x0": use0[yt]}
    if xn:
        tail["q2"] = abs(zx[yt] - z0[yt]) / z0[yt]
    if ev:
        tail |= {"q16": (ze[yt] - z0[yt]) / z0[yt], "use_ev": usee[yt]}
    out["tail"] = tail
    out["pass"] = bool(ok_all)
    return out


def x0_health(d: dict) -> dict:
    r = d["run"]
    bad = [h["check_id"] for h in d.get("health_not_pass", []) if h["status"] == "fail"]
    warn = [h["check_id"] for h in d.get("health_not_pass", []) if h["status"] == "warn"]
    return {"status": r.get("status"), "valid": r.get("valid"), "health": r.get("health"), "fail": bad, "warn": warn,
            "ok": bool(r.get("status") == "Optimal" and r.get("valid") and not bad and not d["missing"])}


def cross(a: dict, b: dict) -> dict:
    """Two X0my solves of one case (ipx, hipo): objective and builds."""
    za, zb = pv_total(a["pv_cost_by_year"]), pv_total(b["pv_cost_by_year"])
    xa, xb = builds_mw(a), builds_mw(b)
    diff = (xa.subtract(xb, fill_value=0.0)).abs()
    ya, yb = z_by_year(a["pv_cost_by_year"]), z_by_year(b["pv_cost_by_year"])
    return {"z_rel": (zb - za) / za, "max_build_diff_mw": float(diff.max()) if len(diff) else 0.0,
            "at": [str(k) for k in ([diff.idxmax()] if len(diff) else [])],
            "max_zy_rel": max(abs(yb[y] - ya[y]) / ya[y] for y in ya)}


def perf_row(label: str, d: dict | None, rec: dict | None) -> dict:
    run = (d or {}).get("run") or {}
    r = rec or (d or {}).get("record") or {}
    opt = run.get("solver_options") or r.get("solver_options") or {}
    return {"label": label, "rows": run.get("rows") or r.get("rows"), "cols": run.get("cols") or r.get("cols"),
            "nnz": run.get("nnz") or r.get("nnz"), "solve_s": run.get("solve_time_s") or r.get("solve_time_s"),
            "wall_s": r.get("median_wall_s") or r.get("wall_s"), "peak_rss_mb": r.get("peak_rss_mb"),
            "solver": opt.get("solver"), "presolve": opt.get("presolve"), "crossover": opt.get("run_crossover"),
            "iterations": run.get("iterations"), "status": run.get("status") or r.get("status"), "health": run.get("health"),
            "cpu": ((run.get("machine") or {}).get("cpu_model"))}


def eoh(found: dict) -> dict | None:
    t, p = found["digest"].get("c82.eoh.truncate"), found["digest"].get("c82.eoh.perpetuity")
    if not t or not p:
        return None
    years = [int(y) for y in t["years"]]
    xt, xp = builds_mw(t), builds_mw(p)
    et, ep = builds_mwh(t), builds_mwh(p)
    rows = []
    for tech in sorted(set(xt.index.get_level_values(0)) | set(xp.index.get_level_values(0))):
        for v in years:
            a, b = float(xt.get((tech, v), 0.0)), float(xp.get((tech, v), 0.0))
            ea, eb = float(et.get((tech, v), 0.0)), float(ep.get((tech, v), 0.0))
            if max(a, b, ea, eb) > EPS:
                rows.append({"tech": tech, "vintage": v, "truncate_mw": a, "perpetuity_mw": b, "diff_mw": b - a,
                             "truncate_mwh": ea, "perpetuity_mwh": eb, "reported": v != years[-1]})
    rep = [r for r in rows if r["reported"]]
    tot_t = sum(r["truncate_mw"] for r in rep)
    return {"rows": rows, "reported_total_truncate_mw": tot_t, "reported_total_perpetuity_mw": sum(r["perpetuity_mw"] for r in rep),
            "reported_abs_diff_mw": sum(abs(r["diff_mw"]) for r in rep),
            "reported_abs_diff_rel": sum(abs(r["diff_mw"]) for r in rep) / tot_t if tot_t > 0 else float("nan"),
            "tail_truncate_mw": sum(r["truncate_mw"] for r in rows if not r["reported"]),
            "tail_perpetuity_mw": sum(r["perpetuity_mw"] for r in rows if not r["reported"]),
            "z_truncate": t["run"].get("z_total_usd_yr"), "z_perpetuity": p["run"].get("z_total_usd_yr"),
            "health": {"truncate": t["run"].get("health"), "perpetuity": p["run"].get("health")},
            "valid": {"truncate": t["run"].get("valid"), "perpetuity": p["run"].get("valid")},
            "fail": {k: [h["check_id"] for h in d.get("health_not_pass", []) if h["status"] == "fail"] for k, d in (("truncate", t), ("perpetuity", p))}}


def forced_periods(d: dict | None) -> list[dict]:
    if not d:
        return []
    rows = d.get("periods_by_year") or d.get("periods") or []
    return [{"year": r.get("year"), "period": r.get("period_id"), "start": r.get("source_start_date"), "reason": r.get("forced_reason"),
             "weight_blocks": r.get("weight_blocks")} for r in rows if r.get("forced_reason") not in (None, "", float("nan")) and r.get("forced_reason") == r.get("forced_reason")]


def modes_table(case: str, found: dict) -> dict | None:
    """No reference needed: both modes' X(16) cost, their full-chronology evaluation and builds side by side."""
    xs = {m: found["digest"].get(f"c82.{case}.{m}.X16") for m in MODES}
    evs = {m: found["ev"].get(f"c82.{case}.{m}") for m in MODES}
    if not all(xs.values()) or not all(evs.values()):
        return None
    span, voll = spans(xs["shared"]), float(xs["shared"]["voll_usd_mwh"])
    out: dict = {"z_xn_pv": {m: pv_total(xs[m]["pv_cost_by_year"]) for m in MODES}, "z_ev_pv": {m: pv_total(evs[m]["pv"]) for m in MODES}}
    out["ev_minus_xn_rel"] = {m: (out["z_ev_pv"][m] - out["z_xn_pv"][m]) / out["z_xn_pv"][m] for m in MODES}
    out["per_year_minus_shared_ev_usd_pv"] = out["z_ev_pv"]["per_year"] - out["z_ev_pv"]["shared"]
    out["per_year_minus_shared_ev_rel"] = out["per_year_minus_shared_ev_usd_pv"] / out["z_ev_pv"]["shared"]
    zx = {m: z_by_year(xs[m]["pv_cost_by_year"]) for m in MODES}
    ze = {m: z_by_year(evs[m]["pv"]) for m in MODES}
    ue = {m: use_by_year(evs[m]["pv"], span, voll) for m in MODES}
    ux = {m: use_by_year(xs[m]["pv_cost_by_year"], span, voll) for m in MODES}
    out["years"] = [{"year": y} | {f"z_xn_{m}": zx[m][y] for m in MODES} | {f"z_ev_{m}": ze[m][y] for m in MODES}
                    | {f"use_xn_{m}": ux[m][y] for m in MODES} | {f"use_ev_{m}": ue[m][y] for m in MODES} for y in sorted(zx["shared"])]
    b = {m: builds_mw(xs[m]) for m in MODES}
    keys = sorted(set(b["shared"].index) | set(b["per_year"].index))
    out["builds"] = [{"tech": t, "vintage": int(v), "shared": float(b["shared"].get((t, v), 0.0)), "per_year": float(b["per_year"].get((t, v), 0.0))}
                     for t, v in keys if max(b["shared"].get((t, v), 0.0), b["per_year"].get((t, v), 0.0)) > EPS]
    return out


def judge(root: Path) -> dict:
    found = find(root)
    res: dict = {"labels": sorted(found["digest"]), "ev_labels": sorted(found["ev"]), "cases": {}, "perf": []}
    for case in CASES:
        refs = {s: found["digest"].get(f"c82.{case}.X0.{s}") for s in REFS}
        entry: dict = {"refs": {s: (x0_health(d) if d else None) for s, d in refs.items()}, "by_ref": {}}
        entry["cross"] = {f"{a} vs {b}": cross(refs[a], refs[b]) for i, a in enumerate(REFS) for b in REFS[i + 1:] if refs[a] and refs[b]}
        entry["benders"] = refs["benders"]["benders"] if refs["benders"] else None
        entry["judged_ref"] = next((s for s in REFS if refs[s] and entry["refs"][s]["ok"]), None)
        for s, x0 in refs.items():
            if not x0:
                continue
            entry["by_ref"][s] = {m: judge_mode(x0, found["digest"].get(f"c82.{case}.{m}.X16"), found["ev"].get(f"c82.{case}.{m}"),
                                                found["digest"].get(f"c82.{case}.shared.X16")) for m in MODES}
            for m in MODES:
                entry["by_ref"][s][m]["pass"] &= entry["refs"][s]["ok"]
            res["perf"].append(perf_row(f"c82.{case}.X0.{s}", x0, None))
        for m in MODES:
            if found["digest"].get(f"c82.{case}.{m}.X16"):
                res["perf"].append(perf_row(f"c82.{case}.{m}.X16", found["digest"][f"c82.{case}.{m}.X16"], None))
            if found["ev"].get(f"c82.{case}.{m}"):
                res["perf"].append(perf_row(f"c82.{case}.{m}.EV", None, found["ev"][f"c82.{case}.{m}"]["record"]))
        entry["forced"] = {m: forced_periods(found["digest"].get(f"c82.{case}.{m}.X16")) for m in MODES}
        entry["modes"] = modes_table(case, found)
        res["cases"][case] = entry
    for e in ("truncate", "perpetuity"):
        if found["digest"].get(f"c82.eoh.{e}"):
            res["perf"].append(perf_row(f"c82.eoh.{e}", found["digest"][f"c82.eoh.{e}"], None))
    res["eoh"] = eoh(found)

    def verdict(case: str, mode: str) -> bool | None:
        c = res["cases"][case]
        return None if c["judged_ref"] is None or c["by_ref"][c["judged_ref"]][mode]["missing"] else c["by_ref"][c["judged_ref"]][mode]["pass"]

    shift = "my_shift" if res["cases"]["my_shift"]["judged_ref"] else "my_shift_1z"
    res["shift_case_judged"] = shift
    v = {(c, m): verdict(c, m) for c in ("my", shift) for m in MODES}
    res["verdicts"] = {f"{c}.{m}": val for (c, m), val in v.items()}
    if any(val is None for val in v.values()):
        res["gate"] = "NOT JUDGED"
    else:
        same = any(v[("my", m)] and v[(shift, m)] for m in MODES)
        each = all(any(v[(c, m)] for m in MODES) for c in ("my", shift))
        res["gate_same_mode_both_cases"] = bool(same)
        res["gate_some_mode_each_case"] = bool(each)
        res["gate"] = "PASS" if same else "FAIL"
    res["gate_refs"] = {c: res["cases"][c]["judged_ref"] for c in ("my", shift)}
    res["by_shift_case"] = {}
    for sc in ("my_shift", "my_shift_1z"):           # the verdict with either shift case, each on its own judged reference
        vv = {(c, m): verdict(c, m) for c in ("my", sc) for m in MODES}
        res["by_shift_case"][sc] = {"refs": {c: res["cases"][c]["judged_ref"] for c in ("my", sc)},
                                    "verdicts": {f"{c}.{m}": val for (c, m), val in vv.items()},
                                    "gate": "NOT JUDGED" if any(val is None for val in vv.values()) else
                                    ("PASS" if any(vv[("my", m)] and vv[(sc, m)] for m in MODES) else "FAIL")}
    c = res["cases"][shift]
    if c["judged_ref"] and all("q16_tot" in c["by_ref"][c["judged_ref"]][m] for m in MODES):
        s, p = (c["by_ref"][c["judged_ref"]][m] for m in MODES)
        cut = 1 - p["q16_tot"] / s["q16_tot"] if s["q16_tot"] > 0 else float("nan")
        vac = s["q16_tot"] < KEEP_VACUOUS
        turned = (not s["pass"]) and p["pass"]
        res["keep"] = {"case": shift, "q16_tot_shared": s["q16_tot"], "q16_tot_per_year": p["q16_tot"], "cut": cut, "vacuous": bool(vac),
                       "q16_reported_shared": s["q16_reported"], "q16_reported_per_year": p["q16_reported"],
                       "q16_reported_usd_pv_shared": s["q16_reported_usd_pv"], "q16_reported_usd_pv_per_year": p["q16_reported_usd_pv"],
                       "turns_fail_into_pass": bool(turned), "default_on": bool(turned or (not vac and cut >= KEEP_CUT))}
    return res


def render(res: dict) -> str:
    L = ["# G8-8 part B: C8-2 per-year periods vs X0^my, and `my.eoh` (scripts/g8/c82_judge.py)", "",
         f"Digests found: {res['labels']}", f"Evaluation LPs found: {res['ev_labels']}", ""]
    L += [f"## Gate rule: **{res['gate']}**", "",
          f"Judged shift case: `rts_gmlc_x_{res['shift_case_judged']}`. Verdicts on the judged reference (True = every Q passes in every reported year): {res['verdicts']}.",
          f"References this verdict rests on: {res.get('gate_refs')} (ipx / hipo = the gate's monolithic X0^my; benders = the verifier's "
          f"decomposition reference, a proven bracket, NOT the gate's monolithic solve).",
          f"With each shift case on its own judged reference: " + "; ".join(
              f"`{sc}` -> {v['gate']} (references {v['refs']})" for sc, v in res.get("by_shift_case", {}).items()) + ".",
          f"Same mode passes on both cases (judged reading): {res.get('gate_same_mode_both_cases', 'n/a')}; "
          f"some mode passes on each case (loose reading): {res.get('gate_some_mode_each_case', 'n/a')}.", ""]
    if "keep" in res:
        k = res["keep"]
        L += [f"Keep rule on `{k['case']}`: Q16tot shared {pct(k['q16_tot_shared'], 4)}, per_year {pct(k['q16_tot_per_year'], 4)}, "
              f"cut {pct(k['cut'], 1)} (needs >= 20 %; vacuous = {k['vacuous']}: Q16tot shared < 0.01 %); turns a fail into a pass: "
              f"{k['turns_fail_into_pass']} -> per_year default-on by the rule: **{k['default_on']}**",
              f"Information (not in the rule): the same regret on the reported years y1..y_N-1 only is shared {pct(k['q16_reported_shared'], 4)} "
              f"({fnum(k['q16_reported_usd_pv_shared'] / 1e6, 2)} M$ PV), per_year {pct(k['q16_reported_per_year'], 4)} "
              f"({fnum(k['q16_reported_usd_pv_per_year'] / 1e6, 2)} M$ PV); the rest of Q16tot is in the tail year.", ""]
    for case, c in res["cases"].items():
        L += [f"## rts_gmlc_x_{case}", ""]
        for s, h in c["refs"].items():
            L.append(f"- X0^my {s}: " + ("not available" if h is None else
                     f"status {h['status']}, valid {h['valid']}, health {h['health']}, fail rows {h['fail']}, warn {h['warn']} -> usable {h['ok']}"))
        for name, x in c["cross"].items():
            L.append(f"- X0^my {name}: PV Z rel {x['z_rel']:.2e}, max |Z_y| rel {x['max_zy_rel']:.2e}, largest build difference "
                     f"{fnum(x['max_build_diff_mw'], 3)} MW at {x['at']}")
        if c.get("benders"):
            b = c["benders"]
            L.append(f"- Benders reference (verifier's decomposition, scripts/g8/c82_benders.py): stop `{b['stop']}` after {b['iterations']} iterations, "
                     f"{b['cuts']} cuts; LB {fnum(b['lb_usd_pv'], 2)} <= Z* <= UB {fnum(b['ub_usd_pv'], 2)} $ PV, gap {b['gap']:.2e}; "
                     f"audited evaluation of the best point {fnum(b['z_eval_usd_pv'], 2)} (UB - evaluation rel {b['ub_vs_eval_rel']:.1e})")
        L.append(f"- judged reference: {c['judged_ref']}")
        L.append("")
        for s, modes in c["by_ref"].items():
            for m, j in modes.items():
                L += [f"### {case} / {m} vs X0^my ({s}): {'PASS' if j['pass'] else ('NOT JUDGED ' + str(j['missing']) if j['missing'] else 'FAIL')}", ""]
                if j["missing"]:
                    continue
                if "q16_tot_vs_lb" in j:
                    L.append(f"Q16tot against the proven lower bound (upper bound on the true Q16tot) = {pct(j['q16_tot_vs_lb'], 4)}; "
                             f"Q17r MC from: {j['rows'][0].get('mc_from')}.")
                L.append(f"Q16 on reported years (PV) = {pct(j.get('q16_reported'), 4)} ({fnum(j.get('q16_reported_usd_pv', float('nan')) / 1e6, 3)} M$ PV). "
                         f"Q16tot (PV) = {pct(j.get('q16_tot'), 4)} ({fnum(j.get('q16_tot_usd_pv', float('nan')) / 1e6, 3)} M$ PV; sign ok {j.get('q16_sign_ok')}); "
                         f"Q2 on PV total = {pct(j.get('q2_tot'), 4)}; X(16) health {j.get('xn_health')}, valid {j.get('xn_valid')}; "
                         f"evaluation status {j.get('ev_status')}, health fail rows {j.get('ev_health_fail')}; "
                         f"Q3 guard {j['q3g']['ok']} (X0my new MW through y_N-1 {fnum(j['q3g']['total_mw'])}, techs >= 2 %: {j['q3g']['techs']})")
                L += ["", "| year | Q2 (<= 2 %) | Q3 | Q16 (<= 1 %) | Q17r dUSE MWh | Q17r limit MWh | pk | dK MW | h* h | MC $/MWh | Cfix $/MW-yr | USE eval / X0 MWh |",
                      "|---|---|---|---|---|---|---|---|---|---|---|---|"]
                for r in j["rows"]:
                    def pf(key: str) -> str:
                        return "PASS" if r.get(key) else "FAIL"
                    L.append(f"| {r['year']} | {pct(r.get('q2'))} {pf('q2_ok')} | {pf('q3_ok')} | {pct(r.get('q16'))} {pf('q16_ok')} | "
                             f"{fnum(r.get('q17r_value'), 2)} {pf('q17r_ok')} | {fnum(r.get('q17r_limit'), 2)} | {r.get('pk', r.get('q17r_error'))} | "
                             f"{fnum(r.get('dk'), 1)} | {fnum(r.get('h_star'), 3)} | {fnum(r.get('mc_pk'), 2)} | {fnum(r.get('cfix_pk'), 0)} | "
                             f"{fnum(r.get('use_ev'), 1)} / {fnum(r.get('use_x0'), 1)} |")
                t = j["tail"]
                L += ["", f"Tail year {t['year']} (reported, not judged): Q2 {pct(t.get('q2'))}, Q16 {pct(t.get('q16'))}, "
                          f"USE eval / X0 {fnum(t.get('use_ev'), 1)} / {fnum(t.get('use_x0'), 1)} MWh."]
                L += ["", "| vintage | tech | X(16) MW | X0my MW | diff MW | limit MW | Q3 |", "|---|---|---|---|---|---|---|"]
                for r in j["q3_rows"]:
                    L.append(f"| {r['vintage']} | {r['tech']} | {fnum(r['x'])} | {fnum(r['x0'])} | {fnum(r['diff'])} | {fnum(r['limit'])} | {'PASS' if r['ok'] else 'FAIL'} |")
                for r in j.get("tail_builds", []):
                    L.append(f"| {j['tail']['year']} (tail) | {r['tech']} | {fnum(r['x'])} | {fnum(r['x0'])} | {fnum(r['x'] - r['x0'])} | - | not judged |")
                L.append("")
        mt = c.get("modes")
        if mt:
            L += [f"### {case}: shared vs per_year without a reference (X(16) cost and the full-chronology evaluation of its builds)", "",
                  f"PV cost of the X(16) LP: shared {fnum(mt['z_xn_pv']['shared'] / 1e6, 3)} M$, per_year {fnum(mt['z_xn_pv']['per_year'] / 1e6, 3)} M$. "
                  f"Full-chronology evaluation Zhat (PV): shared {fnum(mt['z_ev_pv']['shared'] / 1e6, 3)} M$, per_year {fnum(mt['z_ev_pv']['per_year'] / 1e6, 3)} M$; "
                  f"per_year - shared = {fnum(mt['per_year_minus_shared_ev_usd_pv'] / 1e6, 3)} M$ ({pct(mt['per_year_minus_shared_ev_rel'], 4)}; negative = per_year builds are cheaper on the full chronology). "
                  f"Zhat - Z(X16): shared {pct(mt['ev_minus_xn_rel']['shared'], 3)}, per_year {pct(mt['ev_minus_xn_rel']['per_year'], 3)}.", "",
                  "| year | Z_y X(16) shared M$ | Z_y X(16) per_year M$ | Zhat_y shared M$ | Zhat_y per_year M$ | USE X(16) shared / per_year MWh | USE eval shared / per_year MWh |",
                  "|---|---|---|---|---|---|---|"]
            for r in mt["years"]:
                L.append(f"| {r['year']} | {fnum(r['z_xn_shared'] / 1e6, 2)} | {fnum(r['z_xn_per_year'] / 1e6, 2)} | {fnum(r['z_ev_shared'] / 1e6, 2)} | {fnum(r['z_ev_per_year'] / 1e6, 2)} | "
                         f"{fnum(r['use_xn_shared'])} / {fnum(r['use_xn_per_year'])} | {fnum(r['use_ev_shared'])} / {fnum(r['use_ev_per_year'])} |")
            L += ["", "| tech | vintage | shared MW | per_year MW | per_year - shared MW |", "|---|---|---|---|---|"]
            for r in mt["builds"]:
                L.append(f"| {r['tech']} | {r['vintage']} | {fnum(r['shared'])} | {fnum(r['per_year'])} | {fnum(r['per_year'] - r['shared'])} |")
            L.append("")
        for m, rows in c["forced"].items():
            if rows:
                L.append(f"Forced periods ({m}): " + "; ".join(f"{r['year'] or 'all'} {r['period']} {r['start']} {r['reason']}" for r in rows))
        L.append("")
    L += ["## my.eoh (rts_gmlc_x_my staged F-0.9, (16, 4)): perpetuity vs truncate", ""]
    e = res["eoh"]
    if not e:
        L.append("NOT AVAILABLE")
    else:
        L += [f"Z truncate {fnum(e['z_truncate'], 2)}, Z perpetuity {fnum(e['z_perpetuity'], 2)}; health {e['health']}, valid {e['valid']}, fail rows {e['fail']}.",
              f"Reported vintages (y1..y_N-1): new MW truncate {fnum(e['reported_total_truncate_mw'])}, perpetuity {fnum(e['reported_total_perpetuity_mw'])}; "
              f"sum |diff| {fnum(e['reported_abs_diff_mw'])} MW = {pct(e['reported_abs_diff_rel'], 2)} of the truncate builds. "
              f"Tail vintage: truncate {fnum(e['tail_truncate_mw'])} MW, perpetuity {fnum(e['tail_perpetuity_mw'])} MW.", "",
              "| tech | vintage | reported | truncate MW | perpetuity MW | diff MW | truncate MWh | perpetuity MWh |", "|---|---|---|---|---|---|---|---|"]
        for r in e["rows"]:
            L.append(f"| {r['tech']} | {r['vintage']} | {'yes' if r['reported'] else 'tail'} | {fnum(r['truncate_mw'])} | {fnum(r['perpetuity_mw'])} | "
                     f"{fnum(r['diff_mw'])} | {fnum(r['truncate_mwh'])} | {fnum(r['perpetuity_mwh'])} |")
    L += ["", "## Performance", "", "| run | rows | cols | nnz | solve s | wall s | peak RSS MiB | solver | presolve | iterations | status | health | CPU |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in res["perf"]:
        L.append(f"| {p['label']} | {p['rows']} | {p['cols']} | {p['nnz']} | {fnum(p['solve_s'])} | {fnum(p['wall_s'])} | {fnum(p['peak_rss_mb'], 0)} | "
                 f"{p['solver']} | {p['presolve']} | {p['iterations']} | {p['status']} | {p['health']} | {p['cpu']} |")
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--emit", action="store_true", help="also print the JSON as base64 gzip lines `C82B64 <n> <chunk>`")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    res = judge(a.root)
    print(render(res))
    blob = json.dumps(res, default=str)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, default=str))
    if a.emit:
        b64 = base64.b64encode(gzip.compress(blob.encode())).decode()
        for i in range(0, len(b64), 3000):
            print(f"C82B64 {i // 3000:04d} {b64[i:i + 3000]}")
        print("C82B64 END")
    return {"PASS": 0, "FAIL": 1}.get(res["gate"], 2)


if __name__ == "__main__":
    sys.exit(main())
