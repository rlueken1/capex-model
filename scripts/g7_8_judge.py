"""G7-8 verifier judge (gate-7.md §4 C7-1, §5 D7-1 / D7-7; formulation §7.0, §7.9). Read-only on run folders: reading and
arithmetic from the spec definitions; no `capex` import. Thresholds are the spec numbers and are not parameters.

  python scripts/g7_8_judge.py c71 ROOT       ROOT holds run folders c71.<name>/ and xprm.k<k>.{X16,FY16}/ (+ *.record.json)
  python scripts/g7_8_judge.py d77 OLD NEW    OLD / NEW: roots <case>/{X0,X16,FY16} (assemble_roots layout); Gate 6 vs now
  python scripts/g7_8_judge.py presolve ROOT  ROOT holds the gate5b-presolve-* run folders presolve.<name>.{on,off}/
  python scripts/g7_8_judge.py x0 OLD NEW     fresh X0 vs the stored Gate 5b X0
Prints markdown; exit code 0 always (verdicts are in the text)."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[1]
REL = 1e-6


def case_resources(case: str) -> pd.DataFrame:
    """The resources table a case actually reads (case.yaml path), indexed by resource_id."""
    cdir = REPO / "cases" / case
    cfg = yaml.safe_load((cdir / "case.yaml").read_text())
    return pd.read_csv((cdir / cfg["tables"]["resources"]["file"]).resolve()).set_index("resource_id")


def pf(ok) -> str:
    return "PASS" if ok else "**FAIL**"


def rd(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def table(df: pd.DataFrame, fmt: str = ",.1f") -> str:
    df = df.reset_index() if df.index.name or isinstance(df.index, pd.MultiIndex) else df
    cell = lambda v: format(v, fmt) if isinstance(v, (float, np.floating)) else str(v)
    head = "| " + " | ".join(map(str, df.columns)) + " |"
    rows = ["| " + " | ".join(cell(v) for v in r) + " |" for r in df.astype(object).itertuples(index=False, name=None)]
    return "\n".join([head, "|" + "---|" * len(df.columns), *rows])


def find_runs(root: Path) -> dict[str, Path]:
    return {p.parent.name: p.parent for p in sorted(root.rglob("run.json"))}


def records(root: Path) -> dict[str, dict]:
    return {p.name[: -len(".record.json")]: json.loads(p.read_text()) for p in sorted(root.rglob("*.record.json"))}


def run_json(d: Path) -> dict:
    return json.loads((d / "run.json").read_text())


def case_of(name: str) -> str:
    base = "rts_gmlc_x_my"
    if name.startswith("prm"):
        return base + "_prm"
    if name.startswith("collapse"):
        return base + "_collapse"
    return base


def switches_of(d: Path, rec: dict) -> dict:
    cfg = yaml.safe_load((REPO / "cases" / case_of(d.name.split(".")[-1]) / "case.yaml").read_text())
    return {**cfg["switches"], **(rec.get("switches") or {})}


def health_report(d: Path) -> tuple[bool, str]:
    h = rd(d / "health.csv")
    fails = h[h["status"] == "fail"]
    warns = sorted(h.loc[h["status"] == "warn", "check_id"])
    ps = rd(d / "price_setter.csv")
    un = ps[ps["primary_class"] == "UNEXPLAINED"]
    years = sorted(ps["year"].unique()) if "year" in ps else ["-"]
    per_year = {int(y): int((un["year"] == y).sum()) for y in years} if "year" in ps else {"-": len(un)}
    line = f"health rows {len(h)}: fail {len(fails)}, warn {warns or 'none'}; UNEXPLAINED hours per year {per_year}"
    cap = d / "capacity_price.csv"
    cap_un = 0
    if cap.exists():
        cap_un = int((rd(cap)["class"].astype(str).str.startswith("UNEXPLAINED")).sum())
        line += f"; capacity_price UNEXPLAINED area-years {cap_un}"
    for _, r in fails.iterrows():
        line += f"\n  - FAIL {r['check_id']} value {r['value']} : {str(r.get('detail', ''))[:200]}"
    return (len(fails) == 0 and len(un) == 0 and cap_un == 0), line


def cert_report(d: Path) -> str:
    h = rd(d / "health.csv")
    b = h[h["family"] == "build"]
    return ", ".join(f"{r.check_id} {r.status} ({float(r.value):.1e})" for r in b.itertuples())


# ------------------------------------------------------------------ independent recompute (own closed forms)
def df_sum(rho: float, start: int, span: int, y1: int) -> float:
    return sum((1.0 + rho) ** -(t - y1) for t in range(start, start + span))


def recompute(d: Path, name: str, rec: dict) -> tuple[bool, str]:
    cdir = REPO / "cases" / case_of(name)
    cfg = yaml.safe_load((cdir / "case.yaml").read_text())
    sw = {**cfg["switches"], **(rec.get("switches") or {})}
    path = lambda k: (cdir / cfg["tables"][k]["file"]).resolve()
    years = [int(y) for y in sw["my.years"]]
    rho = float(sw["my.discount_rate"])
    tail = int(sw.get("my.tail_years", years[-1] - years[-2] if len(years) > 1 else 1))
    spans = [b - a for a, b in zip(years, years[1:])] + [tail]
    perp = sw.get("my.eoh") == "perpetuity"
    y1, t_end = years[0], years[-1] + tail - 1
    omega = [df_sum(rho, y, s, y1) for y, s in zip(years, spans)]
    if perp:
        omega[-1] = (1 + rho) ** -(years[-1] - y1) * (1 + rho) / rho
    res = rd(path("resources")).set_index("resource_id")
    fin = rd(path("finance")).set_index("finance_class")
    cbv = rd(path("candidate_by_vintage")).set_index(["resource_id", "build_year"])
    ex = rd(path("existing_by_year")).set_index(["resource_id", "year"])
    b = rd(d / "builds.csv")
    cap = rd(d / "capacity_by_year.csv")
    out, ok_all = [], True

    def life(rid):                      # (financing life n, technical life L)
        n = int(res.loc[rid, "life_yr"])
        tl = res.loc[rid].get("tech_life_yr")
        return n, int(tl) if pd.notna(tl) else n

    alive = lambda rid, v, y: v <= y < v + life(rid)[1]
    # (b) c_{r,v}
    cost = {}
    for r in b.itertuples():
        rid, v, col = r.resource_id, int(r.vintage), r.column
        row = cbv.loc[(rid, v)]
        n = life(rid)[0]
        wacc = float(fin.loc[res.loc[rid, "finance_class"], "wacc_real_frac"])
        crf = wacc / (1 - (1 + wacc) ** -n)
        pva = df_sum(rho, v, n if perp else min(n, t_end - v + 1), y1)
        om = sum(w for y, w in zip(years, omega) if alive(rid, v, y))
        e = col == "xE"
        over = row["cfix_e_override_usd_mwh_yr" if e else "cfix_override_usd_mw_yr"]
        if pd.notna(over):
            cost[(rid, v, col)] = float(over) * pva
        else:
            capex = float(row["capex_usd_mwh" if e else "capex_usd_mw"])
            fom = float(np.nan_to_num(row["fom_usd_mwh_yr" if e else "fom_usd_mw_yr"]))
            cost[(rid, v, col)] = capex * crf * pva + fom * om
    err = max(abs(cost[(r.resource_id, int(r.vintage), r.column)] - r.c_pv_usd) / abs(r.c_pv_usd) for r in b.itertuples())
    ok = err <= 1e-12
    ok_all &= ok
    out.append(f"- c_(r,v) from case data (own CRF / PVA / Omega closed forms) vs builds.c_pv_usd, {len(b)} build columns: worst rel "
               f"{err:.1e} (1e-12) {pf(ok)}")
    # (c) capacity accounting
    x = {(r.resource_id, int(r.vintage), r.column): r.x for r in b.itertuples()}
    worst = 0.0
    for r in cap.itertuples():
        rid, y, col = r.resource_id, int(r.year), r.column
        k0 = 0.0
        if (rid, y) in ex.index:
            k0 = float(np.nan_to_num(ex.loc[(rid, y), "e0_mwh" if col == "xE" else "k0_mw"]))
        want = k0 + sum(val for (i, v, c), val in x.items() if i == rid and c == col and alive(rid, v, y))
        worst = max(worst, abs(want - r.total))
    ok = worst <= 1e-6
    ok_all &= ok
    out.append(f"- capacity accounting K0 + surviving vintages vs capacity_by_year ({len(cap)} rows): worst {worst:.1e} MW (1e-6) {pf(ok)}")
    # (e) decomposition
    z = float(run_json(d)["z_total_usd_yr"])
    pv = rd(d / "pv_cost_by_year.csv")
    total = float(pv.loc[pv["component"] == "total", "pv_usd"].sum())            # data-schema: total row = Z + PV Z0
    parts = pv[pv["component"] != "total"]
    z0 = float(parts.loc[parts["component"] == "z0", "pv_usd"].sum())
    gap = max(abs(parts["pv_usd"].sum() - z0 - z), abs(total - z0 - z)) / abs(z)
    ok = gap <= 1e-9
    ok_all &= ok
    out.append(f"- objective decomposition: sum of pv_cost_by_year vs Z = {z:,.2f}: rel {gap:.1e} (1e-9) {pf(ok)}")
    # balance per zone-hour-year
    zh = rd(d / "zone_hourly.csv")
    bal = float(zh["bal_residual_mw"].abs().max())
    ok_all &= bal <= 1e-6
    out.append(f"- energy balance: max |bal_residual_mw| {bal:.1e} {pf(bal <= 1e-6)}")
    # PRM
    kappa, eps = {}, None
    if str(sw.get("ra.prm")) == "on":
        elcc = rd(path("elcc")).set_index(["class", "year"])["elcc_frac"]
        req = rd(path("ra_requirement")).set_index("year")
        cp = rd(d / "capacity_price.csv").set_index("year")
        eps = lambda rid, y: float(elcc.loc[(res.loc[rid, "elcc_class"], y)])
        lines = []
        for y in years:
            ucap = 0.0
            for rid in res.index:
                col = "xP" if res.loc[rid, "type"] == "ST" else "x"
                k0 = float(np.nan_to_num(ex.loc[(rid, y), "k0_mw"])) if (rid, y) in ex.index else 0.0
                new = sum(val for (i, v, c), val in x.items() if i == rid and c == col and alive(rid, v, y))
                ucap += eps(rid, y) * (k0 + new)
            rq = float(req.loc[y, "peak_mw"] * (1 + req.loc[y, "irm_frac"]) * req.loc[y, "pool_ucap_frac"])
            k = float(cp.loc[y, "kappa_mw_yr"])
            kappa[y] = k if ucap - rq <= 1e-6 else 0.0
            good = ucap - rq >= -1e-5 and abs(k * (ucap - rq)) <= 1e-6 * z and abs(ucap - cp.loc[y, "ucap_mw"]) <= 1e-5 \
                and abs(rq - cp.loc[y, "req_mw"]) <= 1e-5
            ok_all &= bool(good)
            lines.append(f"{y}: UCAP {ucap:,.1f} vs Req {rq:,.1f} (slack {ucap - rq:.1e}), kappa {k:,.0f} {pf(good)}")
        out.append("- prm own recompute (ELCC x ICAP, storage on P): " + "; ".join(lines))
    # (d) PV zero profit per vintage: identity on the code's rents for every column, and own rent lower bound from prices
    worst, bad = 0.0, []
    for r in b.itertuples():
        if r.x_max == 0:
            continue
        c = cost[(r.resource_id, int(r.vintage), r.column)]
        if res.loc[r.resource_id, "type"] == "ST":
            continue                    # storage rent sits on P and E columns; judged below through the code's effective rent
        g = (r.pv_rent_usd - c) / c
        v = abs(g) if r.status == "interior" else (g if r.status == "at_zero" else -g)
        worst = max(worst, v)
    gapcol = float(b["zero_profit_gap_rel"].abs().where(b["status"] == "interior").max())
    ok = worst <= REL and (not np.isfinite(gapcol) or gapcol <= REL)
    ok_all &= ok
    out.append(f"- PV zero profit per vintage (rent vs own c): TH/VRE worst {worst:.1e}; all interior columns incl. storage gap "
               f"(builds.zero_profit_gap_rel) {0.0 if not np.isfinite(gapcol) else gapcol:.1e} (1e-6) {pf(ok)}")
    # own rents from the price output, TH candidates: R = sum_p w sum_t max(0, lmp - MC)
    fp = rd(path("fuel_prices"))
    fmap = rd(path("fuel_map")).set_index("fuel")["fuel_hub"]
    fby = rd(path("fuel_by_year")).set_index(["fuel_hub", "year"])["price_factor"]
    flat = fp.groupby("fuel_hub")["price_usd_mmbtu"].agg(["min", "max"])
    n_checked, worst_own, n_int = 0, 0.0, 0
    for r in b.itertuples():
        rid, v = r.resource_id, int(r.vintage)
        if res.loc[rid, "type"] != "TH" or r.x_max == 0:
            continue
        hub = fmap[res.loc[rid, "fuel"]]
        assert abs(flat.loc[hub, "max"] - flat.loc[hub, "min"]) < 1e-9, "fuel price not flat"
        total = 0.0
        for y, om in zip(years, omega):
            if not alive(rid, v, y):
                continue
            mc = float(res.loc[rid, "heat_rate_mmbtu_mwh"] * flat.loc[hub, "max"] * fby.loc[(hub, y)]
                       + np.nan_to_num(res.loc[rid, "vom_usd_mwh"]))
            z_y = zh[(zh["year"] == y) & (zh["zone"] == res.loc[rid, "zone"])]
            rent = float((z_y["weight_hours"] * np.maximum(z_y["lmp_usd_mwh"] - mc, 0.0)).sum())
            total += om * (rent + (eps(rid, y) * kappa[y] if eps else 0.0))
        c = cost[(rid, v, r.column)]
        g = (total - c) / c
        n_checked += 1
        n_int += r.status == "interior"
        worst_own = max(worst_own, abs(g) if r.status == "interior" else g)
    ok = worst_own <= REL
    ok_all &= ok
    out.append(f"- own zero profit from the price output (R = sum w max(0, lmp - MC){' + eps kappa' if eps else ''}; TH candidate "
               f"vintages {n_checked}, interior {n_int}): worst |gap| interior / positive gap at zero {worst_own:.1e} (1e-6) {pf(ok)}")
    return ok_all, "\n".join(out)


def builds_by(d: Path, keys: list[str]) -> pd.DataFrame:
    b = rd(d / "builds.csv")
    b = b.assign(col=b["tech"] + b["column"].map({"x": "", "xP": " P", "xE": " E (MWh)"}).fillna(""))
    t = b.groupby(["col", *keys, "vintage"])["x"].sum().unstack("vintage")
    return t.where(t.abs() > 1e-6, 0.0)


def mix(d: Path, res: pd.DataFrame) -> pd.DataFrame:
    cap = rd(d / "capacity_by_year.csv")
    cap = cap[cap["column"] != "xE"]
    ex = rd(d / "existing_by_year.csv")
    tech = res["tech"]
    cand = set(cap["resource_id"])
    old = ex[~ex["resource_id"].isin(cand)].assign(total=lambda t: t["k0_mw"])
    a = pd.concat([cap[["resource_id", "year", "total"]], old[["resource_id", "year", "total"]]])
    return a.assign(tech=a["resource_id"].map(tech)).groupby(["tech", "year"])["total"].sum().unstack("year")


def pdc(d: Path) -> pd.DataFrame:
    zh = rd(d / "zone_hourly.csv")
    rows = []
    for y, g in zh.groupby("year"):
        w = g["weight_hours"].to_numpy()
        price, dem = g["lmp_usd_mwh"].to_numpy(), g["demand_mw"].to_numpy()
        order = np.argsort(price)
        cw = np.cumsum(w[order]) / w.sum()
        q = lambda p: float(price[order][min(np.searchsorted(cw, p), len(cw) - 1)])
        nz = g["zone"].nunique()
        rows.append({"year": int(y), "load-wtd mean $/MWh": float((w * price * dem).sum() / (w * dem).sum()), "p10": q(0.10),
                     "p50": q(0.50), "p90": q(0.90), "p99": q(0.99), "max": float(price.max()),
                     "zone-h at >= VOLL (h/yr per zone)": float(w[price >= 9999.0].sum() / nz),
                     "USE MWh": float((w * g["unserved_mw"]).sum())})
    return pd.DataFrame(rows)


def judge_c71(root: Path) -> None:
    runs, recs = find_runs(root), records(root)
    res = pd.read_csv(REPO / "cases" / "rts_gmlc_x_my" / "resources.csv") if (REPO / "cases" / "rts_gmlc_x_my" / "resources.csv").exists() \
        else pd.read_csv(REPO / "cases" / "rts_gmlc_x" / "resources.csv")
    res = res.set_index("resource_id")
    print("## C7-1 run records (peak RSS is the child process's ru_maxrss, the figure /usr/bin/time -v prints)\n")
    rows = []
    for label, r in sorted(recs.items()):
        gib = r["peak_rss_mb"] / 1024
        rows.append({"run": label, "exit": r["returncode"], "solve s": round(r.get("median_solve_s") or 0, 1),
                     "wall s": round(r["median_wall_s"], 1), "peak RSS GiB": f"{gib:.2f}", "rows": r.get("rows"), "cols": r.get("cols"),
                     "nnz": r.get("nnz"), "health": r.get("health"), "Z": f"{r.get('z_total_usd_yr') or 0:,.2f}"})
    print(table(pd.DataFrame(rows)))
    worst = max(r["peak_rss_mb"] for r in recs.values()) / 1024
    print(f"\nD7-6: max peak RSS {worst:.2f} GiB (target <= 5.0, warn 4.0) {pf(worst <= 5.0)}\n")

    for name in ("my", "prm"):
        label = f"c71.{name}"
        if label not in runs:
            print(f"## {name}: run missing\n")
            continue
        d, rec = runs[label], recs[label]
        print(f"## Judged: {case_of(name)}\n")
        ok1, line = health_report(d)
        print(f"1. Health / UNEXPLAINED: {pf(ok1)}. {line}\n")
        ok2, text = recompute(d, name, rec)
        print(f"2. Independent recompute: {pf(ok2)}\n{text}\n")
        print(f"   Certificates C1-C9 / L1 (health family build): {cert_report(d)}\n")
        t = rec["solve_s"] if "solve_s" in rec else rec.get("median_wall_s")
        print(f"   Solve on Actions <= 60 min: wall {rec['median_wall_s'] / 60:.1f} min {pf(rec['median_wall_s'] <= 3600)}\n")
        print("### Builds by vintage, system total (MW; MWh on E rows)\n\n" + table(builds_by(d, [])) + "\n")
        print("### Builds by vintage and zone (non-zero rows)\n")
        z = builds_by(d, ["zone"])
        print(table(z[(z.abs() > 1e-6).any(axis=1)]) + "\n")
        print("### Capacity mix, ICAP MW (all resources)\n\n" + table(mix(d, res).fillna(0.0)) + "\n")
        print("### Price duration curve per year (all zones, hour-weighted)\n\n" + table(pdc(d)) + "\n")
        if (d / "capacity_price.csv").exists():
            cp = rd(d / "capacity_price.csv")
            print("### Capacity price kappa_y\n\n" + table(cp[["year", "kappa_mw_yr", "kappa_mw_day", "class", "kappa_lo", "kappa_hi",
                                                             "req_mw", "ucap_mw", "setter_ids"]]) + "\n")
        pv = rd(d / "pv_cost_by_year.csv").dropna(subset=["year"]).astype({"year": int}).pivot_table(index="component", columns="year", values="pv_usd", aggfunc="sum")
        print("### PV cost by year ($)\n\n" + table(pv.fillna(0.0), ",.0f") + "\n")

    print("## 3. Year-collapse check (collapse vs 4 x rts_gmlc_x X(16) k = 4)\n")
    if "c71.collapse" in runs and "c71.single16" in runs:
        c, s = runs["c71.collapse"], runs["c71.single16"]
        zc, zs = float(run_json(c)["z_total_usd_yr"]), float(run_json(s)["z_total_usd_yr"])
        rel = abs(zc - 4 * zs) / abs(4 * zs)
        print(f"- Z collapse {zc:,.2f}; 4 x Z single {4 * zs:,.2f}; rel {rel:.2e} (1e-9) {pf(rel <= 1e-9)}")
        ok, line = health_report(c)
        print(f"- collapse health: {pf(ok)} {line}")
        cap = rd(s / "capacity.csv")
        cap = cap.assign(tech=cap["resource_id"].map(res["tech"]), type=cap["resource_id"].map(res["type"]))
        b = rd(c / "builds.csv")
        worst, out = 0.0, []
        for col, field in (("x", "new_mw"), ("xP", "new_mw"), ("xE", "new_mwh")):
            want = cap[(cap["type"] == "ST") == (col != "x")].groupby("tech")[field].sum()
            got = b[b["column"] == col].groupby(["tech", "vintage"])["x"].sum().unstack("vintage")
            for tech in got.index:
                w = float(want.get(tech, 0.0))
                for v in got.columns:
                    diff = abs(float(got.loc[tech, v]) - w)
                    worst = max(worst, diff / max(abs(w), 1.0))
                out.append({"tech/col": f"{tech} {col}", "single X(16)": w, **{str(v): float(got.loc[tech, v]) for v in got.columns}})
        print(f"- builds, system total by tech and vintage vs single (rel, floor 1 MW): worst {worst:.2e} (1e-6) {pf(worst <= 1e-6)}\n")
        print(table(pd.DataFrame(out), ",.3f") + "\n")
        bs = cap.set_index("resource_id")["new_mw"]
        bz = b[b["column"] != "xE"].groupby(["resource_id", "vintage"])["x"].sum()
        zdiff = max(abs(val - bs.get(rid, 0.0)) for (rid, v), val in bz.items())
        print(f"- per-zone builds (not judged, DECISIONS 110: degenerate across zones): largest |collapse - single| {zdiff:,.1f} MW\n")
    else:
        print("run missing\n")

    print("## 4. Size bound (N = 4)\n")
    for name, single in (("my", "c71.single16"), ("collapse", "c71.single16"), ("prm", "xprm.k4.X16")):
        if f"c71.{name}" not in recs or single not in recs:
            print(f"- {name}: run missing")
            continue
        m, s, n = recs[f"c71.{name}"], recs[single], 4
        # |R^cand| = build columns of the single-year LP (formulation §7.0.3): x per TH/VRE candidate, xP and xE per storage
        r = case_resources("rts_gmlc_x")
        cand = r[r["status"] == "candidate"]
        rc = int(len(cand) + (cand["type"] == "ST").sum())
        nnz_lim = n * s["nnz"] + rc * n * (n + 3) // 2
        extra = rc * n if name == "prm" else 0
        rows_lim, cols_lim = n * s["rows"] + 2 * rc * n, n * s["cols"] + 2 * rc * n
        ok_nnz = m["nnz"] <= nnz_lim + extra
        note = f" + PRM row allowance |Rcand| N = {extra} (formulation §7.9.2)" if extra else ""
        print(f"- {name}: |Rcand| = {rc}; single ({single}) rows/cols/nnz {s['rows']:,} / {s['cols']:,} / {s['nnz']:,}; multi "
              f"{m['rows']:,} / {m['cols']:,} / {m['nnz']:,}; nnz limit {nnz_lim:,}{note} {pf(ok_nnz)}; rows limit {rows_lim:,} "
              f"{pf(m['rows'] <= rows_lim)}; cols limit {cols_lim:,} {pf(m['cols'] <= cols_lim)}; formulation's tighter rows limit "
              f"{n * s['rows'] + n * rc:,}: {pf(m['rows'] <= n * s['rows'] + n * rc + (n if name == 'prm' else 0))}")
    print()

    for base in ("my", "prm"):
        print(f"## Sensitivities, {case_of(base)} (reported)\n")
        variants = [("rho 5%", f"c71.{base}_r05"), ("base rho 7%", f"c71.{base}"), ("rho 9%", f"c71.{base}_r09"),
                    ("perpetuity (rho 7%)", f"c71.{base}_perp")]
        have = [(t, l) for t, l in variants if l in runs]
        rows = []
        for title, label in have:
            d = runs[label]
            ok, _ = health_report(d)
            row = {"variant": title, "Z PV $bn": f"{run_json(d)['z_total_usd_yr'] / 1e9:,.4f}", "health+UNEXPLAINED": pf(ok)}
            if (d / "capacity_price.csv").exists():
                row["kappa by year k$/MW-yr"] = " / ".join(f"{v / 1e3:,.1f}" for v in rd(d / "capacity_price.csv")["kappa_mw_yr"])
            rows.append(row)
        print(table(pd.DataFrame(rows)) + "\n")
        frames = {t: builds_by(runs[l], []).stack() for t, l in have}
        both = pd.DataFrame(frames).fillna(0.0)
        both = both[(both.abs() > 1e-6).any(axis=1)]
        print("Builds by tech and vintage, system total (MW; MWh on E rows):\n\n" + table(both) + "\n")

    print("## PRM-on X-family run (rts_gmlc_x + 2025 ELCC/IRM, single year, D7-7 reported)\n")
    for k in ("k4", "k0"):
        x, f = runs.get(f"xprm.{k}.X16"), runs.get(f"xprm.{k}.FY16")
        if x is None:
            print(f"- {k}: run missing")
            continue
        ok, line = health_report(x)
        cp = rd(x / "capacity_price.csv").iloc[0]
        cap = rd(x / "capacity.csv")
        new = cap.assign(tech=cap["resource_id"].map(res["tech"])).groupby("tech")["new_mw"].sum()
        print(f"- shoulder {k}: X(16) health {pf(ok)} ({line}); class {cp['class']}, kappa {cp['kappa_mw_yr']:,.0f} $/MW-yr, UCAP "
              f"{cp['ucap_mw']:,.1f} vs Req {cp['req_mw']:,.1f}; new MW {({t: round(v, 1) for t, v in new.items() if v > 1e-6})}; "
              f"Z {run_json(x)['z_total_usd_yr']:,.0f}")
        if f is not None:
            zh = rd(f / "zone_hourly.csv")
            w = zh["weight_hours"] if "weight_hours" in zh else 1.0
            use = float((w * zh["unserved_mw"]).sum())
            print(f"  - FY(16) of that fleet (PRM off): USE {use:,.1f} MWh, unserved zone-hours {int((zh['unserved_mw'] > 1e-6).sum())} "
                  f"(Gate 6 X0 USE of rts_gmlc_x, energy-only: see D7-7 Q17r line)")


# ------------------------------------------------------------------ D7-7
NUM = re.compile(r"-?\d[\d,]*\.?\d*(?:e[-+]?\d+)?")


def q_text(case: str, root: Path) -> str:
    p = subprocess.run([sys.executable, "-I", str(REPO / "scripts/gate5b/g5b6b_q.py"), case, str(root / case), "--ns", "16",
                        "--nstar", "16"], capture_output=True, text=True)
    return p.stdout + (p.stderr[-2000:] if p.returncode else "")


def q_lines(text: str) -> dict[str, str]:
    out = {}
    for line in text.splitlines():
        m = re.match(r"(Q2|Q15|Q16|Q17r|Q18|Q3g|Q3)\b", line.strip())
        if m:
            out[m.group(1)] = line.strip()
        row = re.match(r"\s*(\w+)\s+(-?[\d.]+)\s+(-?[\d.]+)\s+([\d.]+)\s+([\d.]+)\s+(True|False)\b", line)
        if row:
            out[f"Q3 {row.group(1)}"] = line.strip()
    return out


def same_line(a: str, b: str) -> tuple[bool, float]:
    """Every number of the two printed lines equal to rel 1e-6 (abs 1e-6 floor); words equal."""
    na, nb = NUM.findall(a), NUM.findall(b)
    if NUM.sub("#", a).split() != NUM.sub("#", b).split() or len(na) != len(nb):
        return False, float("inf")
    worst = 0.0
    for x, y in zip(na, nb):
        x, y = float(x.replace(",", "").rstrip(".")), float(y.replace(",", "").rstrip("."))
        if abs(x - y) > 1e-6 * max(1.0, abs(x)):
            worst = max(worst, abs(x - y) / max(1.0, abs(x)))
    return worst == 0.0, worst


def full_precision(old: Path, new: Path, res: pd.DataFrame) -> list[tuple[str, float, float]]:
    out = [("Z", float(run_json(old)["z_total_usd_yr"]), float(run_json(new)["z_total_usd_yr"]))]
    for d_old, d_new in [(old, new)]:
        a, b = rd(d_old / "capacity.csv"), rd(d_new / "capacity.csv")
        for field in ("new_mw", "new_mwh"):
            sa = a.assign(t=a["resource_id"].map(res["tech"])).groupby("t")[field].sum()
            sb = b.assign(t=b["resource_id"].map(res["tech"])).groupby("t")[field].sum()
            for t in sorted(set(sa.index) | set(sb.index)):
                va, vb = float(sa.get(t, 0.0)), float(sb.get(t, 0.0))
                if abs(va) > 1e-3 or abs(vb) > 1e-3:
                    out.append((f"{field} {t}", va, vb))
    za, zb = rd(old / "zone_hourly.csv"), rd(new / "zone_hourly.csv")
    for label, col in (("USE weighted MWh", "unserved_mw"),):
        wa = za["weight_hours"] if "weight_hours" in za else 1.0
        wb = zb["weight_hours"] if "weight_hours" in zb else 1.0
        out.append((label, float((wa * za[col]).sum()), float((wb * zb[col]).sum())))
    return out


def judge_d77(old: Path, new: Path, cases: list[str]) -> None:
    print("## D7-7 PRM-off X-family regression at (16, 4): Gate 6 baseline (stored runs) vs gate-7 code\n")
    summary = []
    for case in cases:
        res = case_resources(case)
        print(f"### {case}\n")
        committed = REPO / "reports/gate5b-data" / f"{case}.k4.q.txt"
        t_old, t_new = q_text(case, old), q_text(case, new)
        lo, ln = q_lines(t_old.split("### X(16)")[-1]), q_lines(t_new.split("### X(16)")[-1])
        lc = q_lines(committed.read_text().split("### X(16)")[-1]) if committed.exists() else {}
        verdict, rows = True, []
        for key in sorted(set(lo) | set(ln)):
            if key == "Q3g":
                continue
            ok, worst = same_line(lo.get(key, ""), ln.get(key, ""))
            okc = same_line(lc[key], lo[key])[0] if key in lc and key in lo else None
            rows.append((key, ok, worst, okc))
            verdict &= ok
        if not rows:
            print("no judged Q lines (no X0 for this case: Q2/Q3/Q16/Q17r not judged, DECISIONS 101); full-precision values below")
        for key, ok, worst, okc in rows:
            if not ok or key.startswith(("Q2", "Q15", "Q16", "Q17r", "Q18")):
                print(f"- {key}: {pf(ok)} {'' if ok else f'worst rel {worst:.2e}'}; new: {ln.get(key, '(absent)')}"
                      + ("" if ok else f"\n  old: {lo.get(key, '(absent)')}") + ("" if okc is None or okc else " [old re-run differs from committed q.txt]"))
        q3 = [r for r in rows if r[0].startswith("Q3 ")]
        if q3:
            print(f"- Q3 per tech ({len(q3)} rows): {pf(all(r[1] for r in q3))}")
        for tag in ("X16", "FY16"):
            o, n = old / case / tag, new / case / tag
            if not ((o / "run.json").exists() and (n / "run.json").exists()):
                print(f"- {tag}: run missing {pf(False)}")
                verdict = False
                continue
            vals = full_precision(o, n, res)
            bad = [(k, a, b) for k, a, b in vals if abs(a - b) > 1e-6 * max(1.0, abs(a))]
            print(f"- {tag} full precision (Z, new MW/MWh by tech, USE; {len(vals)} values, rel 1e-6): {pf(not bad)}"
                  + "".join(f"\n  - {k}: old {a:,.6f} new {b:,.6f}" for k, a, b in bad))
            verdict &= not bad
            ok, line = health_report(n)
            print(f"  - {tag} health {pf(ok)}: {line}")
        if not rows:
            text = [l for l in t_new.splitlines() if l.startswith("Q15")]
            print("\n".join("- new " + l for l in text))
        if "Q17r" not in ln and case != "rts_gmlc_x_lcstor":
            print("- script output tail:\n```\n" + t_new[-1500:] + "\n```")
            verdict = False
        summary.append((case, verdict))
        print()
    print("### D7-7 verdicts\n")
    for case, ok in summary:
        print(f"- {case}: {pf(ok)}")


# ------------------------------------------------------------------ D7-1 presolve
def judge_presolve(root: Path) -> None:
    runs, recs = find_runs(root), records(root)
    res = {}
    print("## D7-1 presolve on vs off (run 51477912711), system totals by tech and failing health rows\n")
    names = sorted({l.split(".")[1] for l in recs if l.startswith("presolve.")})
    rows = []
    for name in names:
        on, off = recs.get(f"presolve.{name}.on"), recs.get(f"presolve.{name}.off")
        d_on, d_off = runs.get(f"presolve.{name}.on"), runs.get(f"presolve.{name}.off")
        if not (on and off and d_on and d_off):
            print(f"- {name}: missing")
            continue
        case = on["case"]
        r = case_resources(case)
        a, b = rd(d_off / "capacity.csv"), rd(d_on / "capacity.csv")
        sa = a.assign(t=a["resource_id"].map(r["tech"])).groupby("t")[["new_mw", "new_mwh"]].sum()
        sb = b.assign(t=b["resource_id"].map(r["tech"])).groupby("t")[["new_mw", "new_mwh"]].sum()
        diff = float((sa - sb).abs().max().max())
        za, zb = off["z_total_usd_yr"], on["z_total_usd_yr"]
        ha = rd(d_off / "health.csv").set_index("check_id")["status"]
        hb = rd(d_on / "health.csv").set_index("check_id")["status"]
        changed = [f"{k} {ha.get(k)}->{hb.get(k)}" for k in sorted(set(ha.index) | set(hb.index)) if ha.get(k) != hb.get(k)]
        ratio = on["median_solve_s"] / off["median_solve_s"] if off["median_solve_s"] else float("nan")
        rows.append({"case": case, "solves": on["n_solves"], "off s": f"{off['median_solve_s']:.1f}", "on s": f"{on['median_solve_s']:.1f}",
                     "on/off": f"{ratio:.2f}", "Z rel": f"{abs(za - zb) / abs(za):.1e}", "max |sys MW diff|": f"{diff:.3f}",
                     "health changed": "; ".join(changed) or "none", "peak GiB": f"{max(on['peak_rss_mb'], off['peak_rss_mb']) / 1024:.2f}"})
        for tag, d in (("on", d_on), ("off", d_off)):
            h = rd(d / "health.csv")
            for _, f in h[h["status"] == "fail"].iterrows():
                res.setdefault(name, []).append(f"{tag}: {f['check_id']} value {f['value']}: {str(f.get('detail', ''))[:250]}")
        if diff > 1e-3:
            res.setdefault(name, []).append("system totals by tech off vs on:\n" + table(sa.join(sb, lsuffix=" off", rsuffix=" on"), ",.2f"))
    print(table(pd.DataFrame(rows)) + "\n")
    for name, lines in res.items():
        print(f"### {name}\n" + "\n".join("- " + l for l in lines) + "\n")


def judge_x0(old: Path, new: Path, cases: list[str]) -> None:
    print("## Fresh X0 (gate-7 code, presolve on) vs stored Gate 5b X0 (information for D7-7)\n")
    for case in cases:
        o, n = old / case / "X0", new / case / "X0"
        if not ((o / "run.json").exists() and (n / "run.json").exists()):
            print(f"- {case}: run missing")
            continue
        res = case_resources(case)
        vals = full_precision(o, n, res)
        bad = [(k, a, b) for k, a, b in vals if abs(a - b) > 1e-6 * max(1.0, abs(a))]
        ok, line = health_report(n)
        print(f"- {case}: {len(vals)} values rel 1e-6 {pf(not bad)}; health {pf(ok)}"
              + "".join(f"\n  - {k}: old {a:,.4f} new {b:,.4f}" for k, a, b in bad))


def main() -> None:
    mode, args = sys.argv[1], sys.argv[2:]
    cases = ["rts_gmlc_x", "rts_gmlc_x_ret", "rts_gmlc_x_hgas", "rts_gmlc_x_green", "rts_gmlc_x_green_cp", "rts_gmlc_x_lcstor"]
    if mode == "c71":
        judge_c71(Path(args[0]))
    elif mode == "d77":
        judge_d77(Path(args[0]), Path(args[1]), cases)
    elif mode == "presolve":
        judge_presolve(Path(args[0]))
    elif mode == "x0":
        judge_x0(Path(args[0]), Path(args[1]), [c for c in cases if c != "rts_gmlc_x_lcstor"])
    else:
        raise SystemExit(f"unknown mode {mode}")


if __name__ == "__main__":
    main()
