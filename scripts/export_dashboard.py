"""Refresh the owner's dashboard Model results tab from the cases in the repo (docs/status-dashboard.md).

Usage:
    python scripts/export_dashboard.py OUT_DIR [--budget-s 1500] [--cases a,b] [--force] [--dry-run]

What it does
1. Finds every case: each directory under cases/ with a case.yaml (minus `skip` in scripts/dashboard_cases.yaml).
   A new test case therefore appears on the tab with no other change.
2. Decides what is out of date. Each case's last export is cached in reports/dashboard/cases/<case>.json.gz with two
   hashes: its inputs (case files + any override) and the model code (src/capex + this script). Status:
   new (never exported) > changed (inputs differ) > code (model code changed since) > fresh.
3. Solves new and changed cases always, then code-stale ones cheapest first while --budget-s lasts. A case that fails
   or times out keeps its last good result, marked stale with the reason. Heavy cases may run a lighter variant
   (overrides in dashboard_cases.yaml, e.g. 12 representative periods); the tab says so.
4. Writes OUT_DIR/res_*.json for upload (one file per dataset, {"rows", "meta"}), and reports/dashboard/manifest.json.

Multi-year cases show builds by vintage and capacity by year. Their prices and setters rows cover every model year
(field `year`) and their cases row has `years`, `by_year` and `shown_year`; the other KPIs and annual tables show
`shown_year`. Single-year rows carry none of these fields.

Cases with `reserves.enabled` on add `reserve_*` fields to their cases row (and by_year entries) and a `reserves`
finding (formulation 7.3); other cases carry none of them.

Datasets: cases, highlights (key findings per case, ranked), builds (new capacity by tech), prices, prices_large,
resources, setters, links, binding, health. Numbers come straight from run outputs; only sums, weighted means, shares
and differences from the previous export are computed here. Build decisions are linear (DECISIONS 77).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import shutil
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
# Bump when export_case() changes what it reads or the table shapes: forces a re-solve of every case.
# Changes to highlights() need no bump: findings are recomputed from the cached tables on every export.
EXPORT_VERSION = "3"      # 3: regret.csv of a foresight chain (G8-4)
# Bump when the per-year tables of multi-year cases change: re-solves those cases only (as code-stale, within budget).
YEARS_VERSION = "1"
# Bump when the reserve fields change: re-solves the cases with reserves on only (same rule).
RESERVES_VERSION = "1"
CACHE = REPO / "reports" / "dashboard"
CONFIG = REPO / "scripts" / "dashboard_cases.yaml"
AGG_THRESHOLD = 60      # more resources than this -> aggregate by zone x tech, prices go to prices_large
LONG_HOURS = 2000      # more modelled hours than this -> prices go to prices_large
ZONE_PRICE_MAX = 8      # more zones than this -> hourly prices kept as system demand-weighted mean, min and max
SMALL_UNSERVED_SHARE = 1e-4  # of annual load: below this, shedding without ra.prm is normal energy-only scarcity
EQUALITY_FAMILIES = {"bal", "kvl", "ref_angle", "st_soc"}  # always "binding"; not informative
TABLES = ("cases", "highlights", "builds", "prices", "prices_large", "resources", "setters", "links", "binding", "health")

FAMILY_LABEL = {
    "gen_max": "unit at max output", "flow_ub": "link at limit (fwd)", "flow_lb": "link at limit (rev)",
    "x_ub": "build limit", "xP_ub": "storage power build limit", "xE_ub": "storage energy build limit",
    "st_pwr": "storage power", "st_soc": "storage state of charge", "st_emax": "storage energy capacity",
    "st_dur_lo": "storage min duration", "st_dur_hi": "storage max duration", "use_ub": "unserved-energy cap",
}


# ---------------------------------------------------------------- helpers
def rd(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open() as f:
        return list(csv.DictReader(f))


def num(v, default=0.0):
    try:
        x = float(v)
        return default if math.isnan(x) else x
    except (TypeError, ValueError):
        return default


def clean(x, nd=6):
    if isinstance(x, float):
        if math.isnan(x) or math.isinf(x):
            return None
        return round(x, nd)
    return x


def fmt_mw(x: float) -> str:
    return f"{x:,.0f} MW" if abs(x) >= 10 else f"{x:,.1f} MW"


def sha(paths: list[Path], extra: str = "") -> str:
    h = hashlib.sha256(extra.encode())
    for p in sorted(set(paths)):
        if p.is_file():
            h.update(str(p.relative_to(REPO) if p.is_relative_to(REPO) else p).encode())
            h.update(p.read_bytes())
    return h.hexdigest()[:16]


def case_inputs(case: str) -> list[Path]:
    d = REPO / "cases" / case
    files = [p.resolve() for p in d.rglob("*") if p.is_file()]
    cfg = yaml.safe_load((d / "case.yaml").read_text())
    for spec in (cfg.get("tables") or {}).values():
        if isinstance(spec, dict) and spec.get("file"):
            files.append((d / spec["file"]).resolve())
    return files


def code_hash() -> str:
    """Model code that can change a solve: src/capex, the variant stager, and the export's table version."""
    files = list((REPO / "src" / "capex").rglob("*.py")) + [REPO / "scripts" / "gate5_fullyear.py"]
    return sha(files, "export-v" + EXPORT_VERSION)


def git(*args) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True, text=True).stdout.strip()


# ---------------------------------------------------------------- solve
def solve(case: str, override: dict | None, runs: Path, timeout: int) -> tuple[Path, float]:
    out = runs / case
    shutil.rmtree(out, ignore_errors=True)
    case_dir = REPO / "cases" / case
    if override and override.get("switches"):
        sys.path.insert(0, str(REPO / "scripts"))
        from gate5_fullyear import stage_variant  # noqa: E402  (pandas import only when needed)
        stage = runs / "_staged" / case
        shutil.rmtree(stage, ignore_errors=True)
        case_dir = stage_variant(case, "dash", dict(override["switches"]), stage)
    t0 = time.time()
    subprocess.run([sys.executable, "-m", "capex", "run", str(case_dir), "--out", str(out)], check=True, cwd=REPO,
                   stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=timeout)
    return out, time.time() - t0


# ---------------------------------------------------------------- multi-year (my.mode = multi)
def model_years(run: Path) -> list[int]:
    """Model years of a multi-year run; empty for a single-year run."""
    return sorted({int(r["year"]) for r in rd(run / "capacity_by_year.csv")})


def case_switches(case: str, override: dict | None) -> dict:
    cy = yaml.safe_load((REPO / "cases" / case / "case.yaml").read_text())
    return {**(cy.get("switches") or {}), **((override or {}).get("switches") or {})}


def is_multi_year(case: str, override: dict | None) -> bool:
    sw = case_switches(case, override)
    return sw.get("my.mode") == "multi" and len(sw.get("my.years") or []) > 1


def report_year(run: Path) -> int | None:
    """The model year the annual and hourly tables show: y_{N-1} (the last is distorted by the horizon end, design O3);
    None for a single-year run."""
    years = model_years(run)
    return years[-2 if len(years) > 1 else 0] if years else None


def rd_year(path: Path, year: int | None) -> list[dict]:
    rows = rd(path)
    return rows if year is None else [r for r in rows if "year" not in r or int(r["year"]) == year]


def vintage_builds(case: str, run: Path) -> list[dict]:
    """New capacity by zone x tech x vintage (the tech label carries the vintage); recovery = PV rent / PV cost."""
    out: dict[tuple, dict] = {}
    for r in rd(run / "builds.csv"):
        kind = "ST" if r["column"] != "x" else ""
        key = (r["zone"], f"{r['tech']} {r['vintage']}")
        b = out.setdefault(key, {"case": case, "zone": key[0], "tech": key[1], "type": kind, "new_mw": 0.0, "new_mwh": 0.0,
                                 "candidates": 0, "at_limit": 0, "recovery": None, "rent_usd_mw_yr": None,
                                 "cfix_usd_mw_yr": None, "vintage": int(r["vintage"])})
        x = num(r["x"])
        b["new_mwh" if r["column"] == "xE" else "new_mw"] += x
        if r["column"] != "xE":
            b["candidates"] += 1
            b["at_limit"] += r["status"] == "at_max" and x > 1e-3
            rec = num(r["pv_rent_usd"]) / num(r["c_pv_usd"]) if num(r["c_pv_usd"]) > 0 else None
            if rec is not None and r["column"] == "x" and (b["recovery"] is None or rec > b["recovery"]):
                b["recovery"] = clean(rec, 4)
    return [{**b, "new_mw": clean(b["new_mw"], 2), "new_mwh": clean(b["new_mwh"], 2)} for b in out.values()]


def capacity_line(run: Path) -> str:
    """Candidate MW alive per model year, for the builds finding."""
    total: dict[int, float] = defaultdict(float)
    candidates = {(r["resource_id"], r["column"]) for r in rd(run / "builds.csv")}
    for r in rd(run / "capacity_by_year.csv"):
        if r["column"] != "xE":
            total[int(r["year"])] += num(r["new"]) if (r["resource_id"], r["column"]) in candidates else 0.0
    return "New capacity in service by year: " + ", ".join(f"{y} {fmt_mw(v)}" for y, v in sorted(total.items()))


def capacity_price_finding(rows: list[dict]) -> tuple[str, str]:
    """(headline, detail) of the capacity price kappa of a ra.prm run, one entry per model year."""
    many = len(rows) > 1
    head = "; ".join((f"{r['year']} " if many else "") +
                     f"${round(num(r['kappa_mw_yr'])) + 0:,}/MW-yr (${round(num(r['kappa_mw_day']), 2) + 0.0:,.2f}/MW-day)" for r in rows)
    detail = "; ".join((f"{r['year']}: " if many else "") + f"{r['class']}"
                       + (f", set by {r['setter_ids'].replace(';', ', ')}" if r["setter_ids"] else "")
                       + f", requirement {num(r['req_mw']):,.0f} MW vs {num(r['ucap_mw']):,.0f} MW accredited" for r in rows)
    return "Capacity price κ " + head, detail


def unrecovered_sentence(rows: list[dict]) -> str:
    """The chain total of unrecovered_summary.csv with its non-unique share (formulation 7.0.17 item 4); empty
    without the table."""
    total = next((r for r in rows if r["vintage"] == "total" and r["tech"] == "total"), None)
    if total is None:
        return ""
    share = f"{num(total['non_unique_pct']):.0f}%" if total["non_unique_pct"] not in ("", None) else "n/a"
    return (f" Unrecovered cost of new builds: {num(total['unrecovered_usd']) / 1e6:,.1f} M$ PV (non-unique share {share});"
            " by build in unrecovered.csv.")


def regret_finding(rows: list[dict], foresight: str, unrecovered: list[dict]) -> tuple[str, str, str] | None:
    """(severity, headline, detail) of the regret of a myopic or rolling chain (regret.csv `total` row, formulation
    7.0.11 item 4); None for a single window, which is the perfect-foresight run."""
    total = next((r for r in rows if r["year"] == "total"), None)
    if total is None:
        return None
    name = (foresight or "myopic").capitalize()
    chain = num(total["z_chain_pv_usd"])
    if total["z_pf_pv_usd"] in ("", None):
        return "info", f"{name} chain cost {chain / 1e6:,.1f} M$ (regret not computed)", "my.regret = off: windows only."
    pf, regret = num(total["z_pf_pv_usd"]), num(total["regret_pv_usd"])
    if regret == 0 and chain == pf:
        return None
    share = regret / pf if pf else 0.0
    by_year = "; ".join(f"{r['year']} {num(r['regret_pv_usd']) / 1e6:+,.1f}" for r in rows if r["year"] != "total")
    return ("warn" if share > 0.01 else "info", f"{name} regret {regret / 1e6:,.1f} M$ ({share:.1%} of {pf / 1e6:,.1f} M$)",
            f"Present-value cost of the {name.lower()} builds re-dispatched with full knowledge, minus the perfect-foresight "
            f"cost. By model year, M$ PV: {by_year}.{unrecovered_sentence(unrecovered)}")


# ---------------------------------------------------------------- hourly prices of one model year
def price_year(case: str, zh: list[dict], ps: dict, voll: float, long: bool) -> tuple[list[dict], dict]:
    """(price rows, totals) from one year's zone_hourly rows and price setters keyed (zone, period, t)."""
    w = {(r["period"], r["t"]): num(r["weight_hours"], 1.0) for r in zh}
    zones = sorted({r["zone"] for r in zh})
    total_h = sum(w.values())  # weights are per (period, t), shared by zones
    out: list[dict] = []
    dem_w = lmp_dem_w = unserved_mwh = 0.0
    zero_h = scarce_h = 0.0
    peak, lmps, unexplained = -1e99, [], 0
    hour = defaultdict(lambda: {"d": 0.0, "pd": 0.0, "u": 0.0, "lo": 1e99, "hi": -1e99, "w": 1.0, "cls": defaultdict(float)})
    seq = defaultdict(int)
    keyed = len(zones) > ZONE_PRICE_MAX
    for r in zh:
        z, lmp, d, u = r["zone"], num(r["lmp_usd_mwh"]), num(r["demand_mw"]), num(r["unserved_mw"])
        wt = num(r["weight_hours"], 1.0)
        p = ps.get((z, r["period"], r["t"]), {})
        dem_w += d * wt
        lmp_dem_w += lmp * d * wt
        unserved_mwh += u * wt
        peak = max(peak, lmp)
        lmps.append(lmp)
        zw = wt / len(zones)
        zero_h += zw if lmp <= 0.01 else 0.0
        scarce_h += zw if lmp >= 0.5 * voll else 0.0
        cls = p.get("primary_class", "")
        unexplained += cls == "UNEXPLAINED"
        if keyed:
            hh = hour[(r["period"], r["t"])]
            hh.update(w=wt)
            hh["d"] += d
            hh["pd"] += lmp * d
            hh["u"] += u
            hh["lo"], hh["hi"] = min(hh["lo"], lmp), max(hh["hi"], lmp)
            hh["cls"][(cls, p.get("setter_tech", ""))] += d
        else:
            seq[z] += 1
            out.append({
                "case": case, "zone": z, "i": seq[z], "weight": clean(wt, 4), "lmp": clean(lmp, 2),
                "demand_mw": clean(d, 1), "unserved_mw": clean(u, 2), "setter_class": cls,
                "setter_tech": p.get("setter_tech", "")})
    if keyed:  # many zones/buses: one system row per hour (demand-weighted mean, plus min and max across zones)
        for i, (k, hh) in enumerate(sorted(hour.items()), 1):
            cls, tech = max(hh["cls"].items(), key=lambda kv: kv[1])[0] if hh["cls"] else ("", "")
            out.append({
                "case": case, "zone": "system", "i": i, "weight": clean(hh["w"], 4),
                "lmp": clean(hh["pd"] / hh["d"], 2) if hh["d"] else None, "lmp_min": clean(hh["lo"], 2),
                "lmp_max": clean(hh["hi"], 2), "demand_mw": clean(hh["d"], 1), "unserved_mw": clean(hh["u"], 2),
                "setter_class": cls, "setter_tech": tech})
    return out, {"w": w, "zones": zones, "total_h": total_h, "dem_w": dem_w, "lmp_dem_w": lmp_dem_w, "lmps": lmps,
                 "peak": peak, "unserved_mwh": unserved_mwh, "zero_h": zero_h, "scarce_h": scarce_h,
                 "unexplained": unexplained}


def price_kpis(st: dict) -> dict:
    """The price and load KPIs of a cases row (and of one by_year entry)."""
    lmps, total_h = st["lmps"], st["total_h"]
    return {
        "avg_lmp": clean(st["lmp_dem_w"] / st["dem_w"], 3) if st["dem_w"] else None,
        "peak_lmp": clean(st["peak"], 2) if lmps else None, "min_lmp": clean(min(lmps), 2) if lmps else None,
        "zero_price_share": clean(st["zero_h"] / total_h, 4) if total_h else None,
        "scarcity_share": clean(st["scarce_h"] / total_h, 4) if total_h else None,
        "unserved_mwh": clean(st["unserved_mwh"], 2), "load_mwh": clean(st["dem_w"], 0),
    }


def all_years(case: str, run: Path, voll: float, long: bool, builds: list[dict]) -> tuple[list, list, list]:
    """(price rows, setter rows, by_year entries) over every model year of a multi-year run; rows carry `year`."""
    zh, ps = defaultdict(list), defaultdict(dict)
    for r in rd(run / "zone_hourly.csv"):
        zh[int(r["year"])].append(r)
    for r in rd(run / "price_setter.csv"):
        ps[int(r["year"])][(r["zone"], r["period_id"], r["t"])] = r
    kappa = {int(r["year"]): num(r["kappa_mw_yr"]) for r in rd(run / "capacity_price.csv")}
    prices, setters, by_year = [], [], []
    for y in model_years(run):
        rows, st = price_year(case, zh[y], ps[y], voll, long)
        prices += [{**r, "year": y} for r in rows]
        setters += [{**r, "year": y} for r in setter_rows(case, rd_year(run / "price_setter_summary.csv", y))]
        entry = {"year": y, **price_kpis(st), "new_mw": clean(sum(b["new_mw"] for b in builds if b["vintage"] == y), 2)}
        if y in kappa:
            entry["capacity_price_usd_mw_yr"] = clean(kappa[y], 0)
        by_year.append(entry)
    return prices, setters, by_year


def setter_rows(case: str, summary: list[dict]) -> list[dict]:
    return [{"case": case, "zone": r["zone"], "class": r["class"], "tech": r["tech"], "fuel": r["fuel"],
             "hours": clean(num(r["weighted_hours"]), 2), "share": clean(num(r["share_weighted_hours"]))} for r in summary]


# ---------------------------------------------------------------- operating reserves (formulation 7.3)
def has_reserves(case: str, override: dict | None) -> bool:
    return case_switches(case, override).get("reserves.enabled") in ("on", True)


def reserve_curve(case: str, override: dict | None) -> str:
    """The ORDC curve used: `reserves.curve`, else the only `curve_id` of the case's table."""
    curve = case_switches(case, override).get("reserves.curve")
    if curve:
        return curve
    d = REPO / "cases" / case
    spec = yaml.safe_load((d / "case.yaml").read_text())["tables"]["ordc_curve"]
    return rd((d / spec["file"]).resolve())[0]["curve_id"]


def priced_threshold(case: str, override: dict | None) -> float:
    """$/MW per h above which a reserve hour is priced: tol_pi + 1.5 x the tie-break cost (formulation 7.3.16 B.5)."""
    return 0.01 + 1.5 * num(case_switches(case, override).get("reserves.tiebreak_eps", 0.01))


def priced_hours(rows: list[dict], theta: float) -> float:
    """Weighted hours with a clearing reserve price above `theta` in any of the rows."""
    return sum({(r["period"], r["t"]): num(r["weight_hours"]) for r in rows
                if num(r["clearing_price_usd_mwh"]) > theta}.values())


def mean_price(rows: list[dict]) -> float | None:
    """Requirement-weighted mean clearing price over all hours."""
    req = [(num(r["weight_hours"]) * num(r["requirement_mw"]), num(r["clearing_price_usd_mwh"])) for r in rows]
    total = sum(q for q, _ in req)
    return clean(sum(q * p for q, p in req) / total, 4) if total else None


def reserve_kpis(prices: list[dict], shortage: list[dict], rents: list[dict], theta: float) -> dict:
    """The reserve fields of a cases row (and of one by_year entry) from one year's output rows.
    Payment is what providers receive; value is price x top of the curve (formulation 7.3.7)."""
    wl = [(num(r["weight_hours"]) * num(r["price_usd_mwh"]), r) for r in prices]
    payment = sum(v * num(r["award_mw"]) for v, r in wl)
    received = sum(num(r.get("reserve_rev")) for r in rents)
    if not math.isclose(payment, received, rel_tol=1e-6, abs_tol=1e-2):
        raise ValueError(f"reserve payment {payment} differs from sum of rents.reserve_rev {received}")
    products = list(dict.fromkeys(r["product"] for r in prices))
    return {
        "reserve_priced_hours": clean(priced_hours(prices, theta), 2),
        "reserve_mean_price_usd_mwh": {k: mean_price([r for r in prices if r["product"] == k]) for k in products},
        "reserve_payment_usd_yr": clean(payment, 0),
        "reserve_value_usd_yr": clean(sum(v * num(r["curve_top_mw"]) for v, r in wl), 0),
        "reserve_short_mwh": {
            "total": clean(sum(num(r["shortfall_mwh"]) for r in shortage), 2),
            "by_step": {f"{r['product']}@{r['reserve_area']}:{r['step_s']}": clean(num(r["shortfall_mwh"]), 2)
                        for r in shortage}},
    }


def reserve_year(run: Path, year: int | None, theta: float) -> dict:
    return reserve_kpis(*(rd_year(run / f, year) for f in ("reserve_prices.csv", "reserve_shortage.csv", "rents.csv")), theta)


def reserve_detail(run: Path, year: int | None, theta: float) -> list[dict]:
    """Per product, for the reserves finding: priced hours and weighted hours with a shortfall on each ORDC step."""
    prices, shortage = rd_year(run / "reserve_prices.csv", year), rd_year(run / "reserve_shortage.csv", year)
    return [{"product": k, "priced_hours": priced_hours([r for r in prices if r["product"] == k], theta),
             "steps": [{"area": r["reserve_area"], "step": int(r["step_s"]), "penalty": num(r["penalty_usd_mwh"]),
                        "hours": num(r["hours"])} for r in shortage if r["product"] == k]}
            for k in dict.fromkeys(r["product"] for r in prices)]


# ---------------------------------------------------------------- read one run
def export_case(case: str, run: Path, override: dict | None) -> dict:
    """All dashboard rows for one case, plus a `summary` used for deltas next time."""
    cy = yaml.safe_load((REPO / "cases" / case / "case.yaml").read_text())
    rj = json.loads((run / "run.json").read_text())
    voll = num(cy.get("voll_usd_mwh"), 10000.0)
    res_file = (cy.get("tables") or {}).get("resources", {}).get("file", "resources.csv")  # a case may read a parent's table
    res_in = {r["resource_id"]: r for r in rd((REPO / "cases" / case / res_file).resolve())}
    if (run / "pool_members.csv").exists():        # identical resources solved as one: one row per pool (formulation 7.3.16 A)
        for m in rd(run / "pool_members.csv"):
            res_in.setdefault(m["pool_id"], {**res_in[m["resource_id"]], "resource_id": m["pool_id"]})
            del res_in[m["resource_id"]]
    year = report_year(run)
    zh = rd_year(run / "zone_hourly.csv", year)
    ps = {(r["zone"], r["period_id"], r["t"]): r for r in rd_year(run / "price_setter.csv", year)}
    health = rd(run / "health.csv")
    disp = rd_year(run / "dispatch.csv", year)
    cap = {r["resource_id"]: r for r in rd_year(run / "capacity.csv", year)}
    rents = {r["resource_id"]: r for r in rd_year(run / "rents.csv", year)}
    flows = rd_year(run / "flows.csv", year)
    big = len(res_in) > AGG_THRESHOLD
    T = {k: [] for k in TABLES}
    long = big or len({(r["period"], r["t"]) for r in zh}) > LONG_HOURS  # loaded only when the case is opened

    # ---- prices
    px, st = price_year(case, zh, ps, voll, long)
    T["prices_large" if long else "prices"] = px
    w, total_h = st["w"], st["total_h"]
    zones, dem_w, lmp_dem_w, lmps, peak = st["zones"], st["dem_w"], st["lmp_dem_w"], st["lmps"], st["peak"]
    unserved_mwh, unexplained = st["unserved_mwh"], st["unexplained"]

    # ---- energy by resource (weighted)
    energy, charge, discharge = defaultdict(float), defaultdict(float), defaultdict(float)
    for r in disp:
        wt = w.get((r["period"], r["t"]), 1.0)
        energy[r["resource"]] += num(r["g_mw"]) * wt
        charge[r["resource"]] += num(r["charge_mw"]) * wt
        discharge[r["resource"]] += num(r["discharge_mw"]) * wt

    rows = []
    for rid, ri in res_in.items():
        c, rt = cap.get(rid, {}), rents.get(rid, {})
        mw = num(c.get("existing_mw")) + num(c.get("new_mw"))
        rows.append({
            "case": case, "resource": rid, "zone": ri.get("zone", ""), "tech": ri.get("tech", ""),
            "fuel": ri.get("fuel", ""), "type": ri.get("type", ""), "status": ri.get("status", ""),
            "existing_mw": num(c.get("existing_mw")), "new_mw": num(c.get("new_mw")),
            "existing_mwh": num(c.get("existing_mwh")), "new_mwh": num(c.get("new_mwh")),
            "energy_mwh": energy[rid] if ri.get("type") != "ST" else discharge[rid], "charge_mwh": charge[rid],
            "energy_revenue": num(rt.get("energy_revenue")), "variable_cost": num(rt.get("variable_cost")),
            "fixed_cost": num(rt.get("fixed_cost")), "rent_cap": num(rt.get("rent_cap_usd_mw_yr")),
            "cfix": num(rt.get("cfix")), "profit": num(rt.get("profit")),
            "zero_profit_ok": str(rt.get("zero_profit_ok", "True")).lower() in ("true", "1", ""),
            # rent per MW a candidate is paid: energy rent, plus the capacity payment under ra.prm
            "_rent": num(rt.get("excess_rent")) + num(rt.get("cfix")) if rt.get("excess_rent") and "cap_rev" in rt
            else num(rt.get("rent_cap_usd_mw_yr")),
            "build_status": rt.get("build_status", ""),
            "at_xmax": str(c.get("at_xmax", "")).lower() == "true", "_mw": mw,
        })

    # ---- builds (new capacity by zone x tech; candidates that built nothing are listed with their cost recovery)
    cand = [r for r in rows if r["status"] == "candidate" or r["build_status"] not in ("", "existing")]
    bk = {}
    for r in cand:
        # cost recovery: net revenue / fixed cost. Built: (fixed_cost + profit) / fixed_cost ($/yr). Not built: the
        # LP's capacity rent per MW vs fixed cost per MW (thermal/VRE; storage rent splits by power and energy).
        mw_new = r["new_mw"]
        if r["fixed_cost"] > 0:
            rec, rent_mw = (r["fixed_cost"] + r["profit"]) / r["fixed_cost"], None
            if mw_new > 0:
                rent_mw = (r["fixed_cost"] + r["profit"]) / mw_new
        elif r["type"] != "ST" and r["cfix"] > 0:
            rec, rent_mw = r["_rent"] / r["cfix"], r["_rent"]
        else:
            rec, rent_mw = None, None
        k = (r["zone"], r["tech"])
        b = bk.setdefault(k, {"case": case, "zone": r["zone"], "tech": r["tech"], "type": r["type"], "new_mw": 0.0,
                              "new_mwh": 0.0, "candidates": 0, "at_limit": 0, "recovery": None,
                              "rent_usd_mw_yr": None, "cfix_usd_mw_yr": None})
        b["new_mw"] += mw_new
        b["new_mwh"] += r["new_mwh"]
        b["candidates"] += 1
        b["at_limit"] += r["at_xmax"]
        if rec is not None and (b["recovery"] is None or rec > b["recovery"]):
            b["recovery"] = clean(rec, 4)
            b["rent_usd_mw_yr"] = clean(rent_mw, 0) if rent_mw is not None else None
            b["cfix_usd_mw_yr"] = clean(r["cfix"], 0) if r["cfix"] else None
    for b in bk.values():
        b["new_mw"], b["new_mwh"] = clean(b["new_mw"], 2), clean(b["new_mwh"], 2)
        T["builds"].append(b)
    if year is not None:
        T["builds"] = vintage_builds(case, run)

    zp_fail = [r["resource"] for r in rows if not r["zero_profit_ok"]]
    if big:
        agg = {}
        for r in rows:
            k = (r["zone"], r["tech"], r["fuel"], r["type"])
            a = agg.setdefault(k, {"case": case, "resource": f"{r['tech']} ({r['zone']})", "zone": r["zone"],
                                   "tech": r["tech"], "fuel": r["fuel"], "type": r["type"], "status": set(),
                                   "units": 0, "zero_profit_ok": True, "build_status": set(), "at_xmax": False})
            a["units"] += 1
            for f in ("existing_mw", "new_mw", "existing_mwh", "new_mwh", "energy_mwh", "charge_mwh",
                      "energy_revenue", "variable_cost", "fixed_cost", "profit", "cfix", "_mw"):
                a[f] = a.get(f, 0.0) + r[f]
            a["rent_cap"] = None
            a["zero_profit_ok"] &= r["zero_profit_ok"]
            a["at_xmax"] |= r["at_xmax"]
            a["status"].add(r["status"])
            a["build_status"].add(r["build_status"])
        for a in agg.values():
            a["status"] = "/".join(sorted(s for s in a["status"] if s))
            a["build_status"] = "/".join(sorted(s for s in a["build_status"] if s))
        rows = list(agg.values())
    for r in rows:
        mw = r.pop("_mw")
        r.pop("_rent", None)
        r.pop("cfix", None)
        r["cf"] = clean(r["energy_mwh"] / (mw * total_h)) if mw > 0 and total_h > 0 and r["type"] != "ST" else None
        r["avg_revenue_usd_mwh"] = clean(r["energy_revenue"] / r["energy_mwh"]) if r["energy_mwh"] > 0 else None
        r["units"] = r.get("units", 1)
        if year is not None:  # no annual fixed cost or profit by year under my.mode = multi
            r["fixed_cost"] = r["profit"] = None
        T["resources"].append({k: clean(v, 3) if isinstance(v, float) else v for k, v in r.items()})

    T["setters"] = setter_rows(case, rd_year(run / "price_setter_summary.csv", year))

    # ---- links
    lk = defaultdict(lambda: {"wt": 0.0, "at": 0.0, "absf": 0.0, "maxf": 0.0, "rent": 0.0})
    for r in flows:
        wt = w.get((r["period"], r["t"]), 1.0)
        a, f = lk[r["link"]], num(r["flow_mw"])
        a["wt"] += wt
        a["at"] += wt if str(r["at_bound"]).lower() == "true" else 0.0
        a["absf"] += abs(f) * wt
        a["maxf"] = max(a["maxf"], abs(f))
        a["rent"] += abs(num(r["congestion_rent_usd_mwh"])) * abs(f) * wt
    for link, a in lk.items():
        T["links"].append({"case": case, "link": link, "share_at_limit": clean(a["at"] / a["wt"]) if a["wt"] else None,
                           "avg_abs_flow_mw": clean(a["absf"] / a["wt"], 2) if a["wt"] else None,
                           "max_abs_flow_mw": clean(a["maxf"], 2), "congestion_rent_usd_yr": clean(a["rent"], 0)})

    for r in rd_year(run / "binding.csv", year):
        T["binding"].append({"case": case, "family": r["family"], "label": FAMILY_LABEL.get(r["family"], r["family"]),
                             "rows": int(num(r["n_rows"])), "binding": int(num(r["n_binding"])),
                             "share": clean(num(r["weighted_share_binding"]))})
    for r in health:
        T["health"].append({"case": case, "check": r["check_id"], "family": r["family"], "status": r["status"],
                            "value": clean(num(r["value"], float("nan")), 9), "tolerance": r["tolerance"],
                            "detail": r.get("detail", "")})

    sw = {**(cy.get("switches") or {}), **((override or {}).get("switches") or {})}
    new_mw = sum(b["new_mw"] or 0 for b in T["builds"])
    summary = {
        "z_total_usd_yr": num(rj.get("z_net_usd_yr", rj.get("z_total_usd_yr"))), "avg_lmp": lmp_dem_w / dem_w if dem_w else None,
        "peak_lmp": peak if lmps else None, "new_mw": new_mw, "unserved_mwh": unserved_mwh,
        "solve_s": num(rj.get("solve_time_s")), "health_fail": sum(r["status"] == "fail" for r in health),
        "lp_rows": rj.get("rows"),
    }
    why = (override or {}).get("why", "")
    multi = len(model_years(run)) > 1
    by_year = {}
    if multi:
        T["prices_large" if long else "prices"], T["setters"], entries = all_years(case, run, voll, long, T["builds"])
        by_year = {"shown_year": year, "years": [e["year"] for e in entries], "by_year": entries}
    reserves = {}
    if has_reserves(case, override):
        theta = priced_threshold(case, override)
        kpis = reserve_year(run, year, theta)
        reserves = {"reserve_products": list(kpis["reserve_mean_price_usd_mwh"]),
                    "reserve_curve": reserve_curve(case, override), **kpis}
        for e in by_year.get("by_year", []):
            e.update(reserve_year(run, e["year"], theta))
    if year is not None:
        shows = (f"prices and price-setters cover every model year, headline figures and annual tables show {year}"
                 if multi else f"hourly and annual tables show {year}")
        why = f"multi-year: {shows}; builds are by vintage; total cost is a present value. {why}".strip()
    T["cases"].append({
        "case": case, "description": " ".join(str(cy.get("description", "")).split()),
        "variant": why,
        "features": ", ".join(f"{k}={v}" for k, v in sorted(sw.items())) or "base",
        "formulation": rj.get("formulation_version"), "tx_model": sw.get("tx.model", "transport"),
        "zones": len(zones), "resources": len(res_in), "candidates": len(cand),
        "modelled_hours": len(w), "represented_hours": clean(total_h, 1), "status": rj.get("status"),
        "z_total_usd_yr": clean(summary["z_total_usd_yr"], 0), "z0_usd_yr": clean(num(rj.get("z0_usd_yr")), 0),
        **price_kpis(st), "new_mw": clean(new_mw, 2),
        "max_link_share_at_limit": clean(max((a["at"] / a["wt"] for a in lk.values() if a["wt"]), default=0.0), 4),
        "unexplained_hours": unexplained, "zero_profit_fail": len(zp_fail),
        "health_pass": sum(r["status"] == "pass" for r in health), "health_warn": sum(r["status"] == "warn" for r in health),
        "health_fail": summary["health_fail"], "health_total": len(health),
        "lp_rows": rj.get("rows"), "lp_cols": rj.get("cols"), "lp_nnz": rj.get("nnz"),
        "solve_s": clean(summary["solve_s"], 3), "solver": f"{rj.get('solver')} {rj.get('solver_version')}",
        "fingerprint": str(rj.get("fingerprint", ""))[:12], "git_commit": str(rj.get("git_commit", ""))[:10],
        "run_at": rj.get("timestamp"), **by_year, **reserves,
    })
    T["_ctx"] = {"voll": voll, "zp_fail": zp_fail, "total_h": total_h,
                 "by_year": capacity_line(run) if year is not None else "",
                 "capacity_price": rd(run / "capacity_price.csv") if (run / "capacity_price.csv").exists() else [],
                 "regret": rd(run / "regret.csv") if (run / "regret.csv").exists() else [],
                 "unrecovered": rd(run / "unrecovered_summary.csv"),
                 "foresight": rj.get("foresight")}
    if reserves:
        T["_ctx"]["reserves"] = reserve_detail(run, year, theta)
    return {"tables": T, "summary": summary}


# ---------------------------------------------------------------- key findings
def has_prm(c: dict) -> bool:
    return any(f"ra.prm={v}" in (c.get("features") or "") for v in ("on", "True"))


def years_finding(c: dict) -> tuple[str, str, str]:
    """(severity, headline, detail) of unserved energy and load-weighted price by model year."""
    Y = c["by_year"]
    bad = has_prm(c) and any(e["load_mwh"] and e["unserved_mwh"] / e["load_mwh"] > SMALL_UNSERVED_SHARE for e in Y)
    head = "Unserved energy by year: " + " · ".join(f"{e['year']} {e['unserved_mwh']:,.0f}" for e in Y) + " MWh"
    detail = "Load-weighted price by year: " + ", ".join(
        f"{e['year']} " + ("n/a" if e["avg_lmp"] is None else f"${e['avg_lmp']:,.2f}") for e in Y) + " per MWh"
    return "warn" if bad else "info", head, detail


def unserved_finding(c: dict, price_rows: list[dict]) -> tuple[str, str, str]:
    """(severity, headline, detail) of unserved energy. Without a reserve margin a small amount is the energy-only
    scarcity that pays for peakers (info); with ra.prm, or above SMALL_UNSERVED_SHARE of load, it is bad."""
    mwh, load = c["unserved_mwh"], c.get("load_mwh")
    head = f"Unserved energy {mwh:,.0f} MWh"
    if has_prm(c) or not load or mwh / load > SMALL_UNSERVED_SHARE:
        return "bad", head, "Load not met at VOLL; capacity short somewhere."
    hours = sum({r["i"]: r["weight"] for r in price_rows if (r.get("unserved_mw") or 0) > 0}.values())
    kind = "energy-only equilibrium" if c.get("candidates") else "fixed fleet"
    return "info", head, (f"{hours:,.0f} scarcity hour(s) at VOLL; {kind} (no reserve margin). "
                          f"Unserved energy is {100 * mwh / load:.2g}% of load.")


def reserves_finding(c: dict, products: list[dict], setters: list[dict]) -> tuple[str, str, str]:
    """(severity, headline, detail) of operating reserves; warn when no model year has a priced hour."""
    years = c.get("by_year") or []
    if not any(e["reserve_priced_hours"] for e in years or [c]):
        return ("warn", "Reserve requirement never binds: 0 hours with a reserve price",
                "Providers are paid nothing: idle capacity holds reserve for free (gate-9.md q6; the "
                "reserves.online_proxy sub-switch addresses this).")
    means = c["reserve_mean_price_usd_mwh"]
    mean = {k: "n/a" if v is None else f"${v:,.2f}" for k, v in means.items()}
    price = (f"mean {next(iter(mean.values()))}/MW-h" if len(mean) == 1
             else "mean per MW-h " + ", ".join(f"{k} {v}" for k, v in mean.items()))
    shown = f" {c['shown_year']}" if years else ""
    head = (f"Reserves{shown}: {', '.join(means)} priced in "
            f"{c['reserve_priced_hours']:,.0f} h/yr, {price}; {c['reserve_short_mwh']['total']:,.0f} MW-h short; "
            f"providers paid ${c['reserve_payment_usd_yr'] / 1e6:,.2f} M/yr")
    parts = []
    for p in products:
        steps = ", ".join(f"{s['area']} step {s['step']} (${s['penalty']:,.0f}) {s['hours'] / c['represented_hours']:.1%}"
                          for s in p["steps"])
        parts.append(f"{p['product']}: mean {mean[p['product']]}, priced {p['priced_hours']:,.0f} h; "
                     f"share of hours short by ORDC step: {steps}")
    hours = [s for s in setters if s.get("year") in (None, c.get("shown_year"))]
    coupled = sum(s["hours"] or 0 for s in hours if s["class"] == "RESERVE_ORDC")
    if coupled:
        share = coupled / sum(s["hours"] or 0 for s in hours)
        parts.append(f"Energy price set through the reserve coupling (RESERVE_ORDC) in {share:.1%} of hours")
    parts.append(f"Reserve value (price x top of the curve) ${c['reserve_value_usd_yr'] / 1e6:,.2f} M/yr")
    if years:
        parts.append("By year: " + ", ".join(f"{e['year']} {e['reserve_priced_hours']:,.0f} h priced, "
                                             f"${e['reserve_payment_usd_yr'] / 1e6:,.2f} M paid" for e in years))
    return "info", head, ". ".join(parts) + "."


def highlights(case: str, T: dict, prev: dict | None, regret_basis: str | None = None) -> list[dict]:
    """Ranked plain-language findings for one case: what was built and why, what binds, where prices come from,
    and anything wrong. sev: bad > warn > info > good; the tab shows them in rank order."""
    H = []

    def add(kind, sev, headline, detail=""):
        H.append({"case": case, "kind": kind, "sev": sev, "headline": headline, "detail": detail})

    c = T["cases"][0]
    ctx = T.get("_ctx") or {"zp_fail": [r["resource"] for r in T["resources"] if r.get("zero_profit_ok") is False]}
    # health first: a failing run makes every other number suspect
    fails = [h for h in T["health"] if h["status"] == "fail"]
    warns = [h for h in T["health"] if h["status"] == "warn"]
    if c["status"] not in ("optimal", "Optimal", None):
        add("health", "bad", f"Solver status: {c['status']}", "Results below may not be an optimum.")
    if fails:
        add("health", "bad", f"{len(fails)} health check(s) failed", ", ".join(h["check"] for h in fails[:6]))
    if warns:
        add("health", "warn", f"{len(warns)} health warning(s)", ", ".join(h["check"] for h in warns[:6]))
    if ctx["zp_fail"]:
        add("economics", "bad", f"Zero-profit check fails for {len(ctx['zp_fail'])} resource(s)",
            "LP optimality implies new builds earn exactly their cost: " + ", ".join(ctx["zp_fail"][:5]))
    # builds
    B = T["builds"]
    built = sorted((b for b in B if (b["new_mw"] or 0) > 1e-3 or (b["new_mwh"] or 0) > 1e-3), key=lambda b: -(b["new_mw"] or 0))
    if built:
        by_tech = defaultdict(float)
        for b in built:
            by_tech[b["tech"]] += b["new_mw"] or 0
        lim = [f"{b['tech']} ({b['zone']})" for b in built if b["at_limit"]]
        add("builds", "info", f"Built {fmt_mw(sum(by_tech.values()))}: " +
            ", ".join(f"{t} {fmt_mw(v)}" for t, v in sorted(by_tech.items(), key=lambda kv: -kv[1])[:4]),
            ("At build limit (limit binds, rent > cost): " + ", ".join(lim[:4])) if lim else "All builds interior (rent = cost).")
    elif B:
        best = max((b for b in B if b["recovery"] is not None), key=lambda b: b["recovery"], default=None)
        why = (f"Closest to entry: {best['tech']} ({best['zone']}) earns {best['recovery']:.0%} of its fixed cost" +
               (f" (${best['rent_usd_mw_yr']:,.0f} vs ${best['cfix_usd_mw_yr']:,.0f}/MW-yr)."
                if best["rent_usd_mw_yr"] is not None and best["cfix_usd_mw_yr"] else ".")) if best else ""
        add("builds", "warn", f"No new capacity built ({c['candidates']} candidates)",
            why + " Prices never pay for entry; check reserve margin, load growth, retirements or a capacity requirement.")
    elif not B:
        add("builds", "info", "Fixed fleet: dispatch only", "No build candidates in this case.")
    if ctx.get("by_year"):
        add("builds", "info", ctx["by_year"], "From capacity_by_year.csv (candidates, retirements by technical life).")
    if ctx.get("capacity_price"):
        add("prices", "info", *capacity_price_finding(ctx["capacity_price"]))
    regret = regret_finding(ctx.get("regret") or [], ctx.get("foresight"), ctx.get("unrecovered") or [])
    if regret:
        sev, headline, detail = regret
        if regret_basis:  # the run's cost table is not the one the case is judged on
            headline, detail = f"{headline} [annual-cost basis, not the judged basis]", f"{detail} {regret_basis}"
        add("foresight", sev, headline, detail)
    # prices
    if c["avg_lmp"] is not None:
        bits = [f"peak ${c['peak_lmp']:,.0f}"]
        if c["zero_price_share"]:
            bits.append(f"{c['zero_price_share']:.0%} of hours at $0")
        if c["scarcity_share"]:
            bits.append(f"{c['scarcity_share']:.1%} at scarcity (≥ ½ VOLL)")
        add("prices", "warn" if c["scarcity_share"] else "info", f"Load-weighted price ${c['avg_lmp']:,.2f}/MWh", ", ".join(bits))
    if c["unserved_mwh"] and c["unserved_mwh"] > 0.5:
        add("prices", *unserved_finding(c, [r for r in T["prices"] + T["prices_large"]
                                            if r.get("year") in (None, c.get("shown_year"))]))
    if "reserve_products" in c:
        add("reserves", *reserves_finding(c, ctx["reserves"], T["setters"]))
    # price setters (system, weighted by hours)
    st = defaultdict(float)
    for s in (s for s in T["setters"] if s.get("year") in (None, c.get("shown_year"))):
        st[s["tech"] if s["class"] == "MARGINAL_UNIT" else f"{s['class'].lower()}"] += s["hours"] or 0
    tot = sum(st.values())
    if tot:
        top = sorted(st.items(), key=lambda kv: -kv[1])[:3]
        add("setters", "info", f"Price set mostly by {top[0][0] or '?'} ({top[0][1] / tot:.0%} of hours)",
            ", ".join(f"{t} {h / tot:.0%}" for t, h in top[1:] if h / tot >= 0.005))
    if c["unexplained_hours"]:
        add("setters", "warn", f"{c['unexplained_hours']} hour(s) with unexplained price", "Price-setter report found no setter.")
    # binding constraints (balance always binds; skip it)
    # families binding on every row are structural (equalities, fixed storage duration, linking) - list them apart
    live = [b for b in T["binding"] if b["family"] not in EQUALITY_FAMILIES and (b["share"] or 0) > 0]
    always = [b for b in live if b["rows"] and b["binding"] == b["rows"] and (b["share"] or 0) >= 0.999
              and not b["family"].startswith("x")]
    bind = sorted((b for b in live if b not in always), key=lambda b: -(b["share"] or 0))
    if bind:
        add("binding", "info", "Binding: " + ", ".join(f"{b['label']} {b['share']:.0%}" for b in bind[:3]),
            "Share of weighted hours where each constraint family binds (energy balance always does)." +
            ("" if len(bind) <= 3 else " Also: " + ", ".join(f"{b['label']} {b['share']:.0%}" for b in bind[3:6]) + ".") +
            (" Structural, bind on every row: " + ", ".join(b["label"] for b in always[:5]) + "." if always else ""))
    else:
        add("binding", "info", "No constraint binds besides energy balance", "Every unit, link and build limit has slack.")
    # congestion
    L = sorted(T["links"], key=lambda l: -(l["congestion_rent_usd_yr"] or 0))
    if L and (L[0]["congestion_rent_usd_yr"] or 0) > 0:
        tot_rent = sum(l["congestion_rent_usd_yr"] or 0 for l in L)
        add("congestion", "info", f"Congestion rent ${tot_rent / 1e6:,.2f}M/yr; top link {L[0]['link']}",
            "; ".join([f"at limit {L[0]['share_at_limit']:.0%} of hours"] +
                      [f"{l['link']} {l['share_at_limit']:.0%}" for l in L[1:3] if (l["congestion_rent_usd_yr"] or 0) > 0]))
    elif L:
        add("congestion", "good", "No congestion", f"{len(L)} links, none at limit.")
    if c.get("by_year"):
        add("years", *years_finding(c))
    # size and speed
    add("size", "info", f"LP {c['lp_rows']:,} rows × {c['lp_cols']:,} cols, solved in {c['solve_s']:,.1f} s",
        f"{c['modelled_hours']:,} modelled hours representing {c['represented_hours']:,.0f} h; builds linear (continuous).")
    # change since the previous export
    if prev:
        d = []
        if prev.get("z_total_usd_yr"):
            d.append(f"cost {100 * (num(c['z_total_usd_yr']) / prev['z_total_usd_yr'] - 1):+.2f}%")
        if prev.get("avg_lmp") is not None and c["avg_lmp"] is not None:
            d.append(f"price {c['avg_lmp'] - prev['avg_lmp']:+.2f} $/MWh")
        if abs(num(c["new_mw"]) - num(prev.get("new_mw"))) > 0.5:
            d.append(f"builds {num(c['new_mw']) - num(prev.get('new_mw')):+,.0f} MW")
        if prev.get("solve_s"):
            d.append(f"solve time {num(c['solve_s']) / prev['solve_s']:.1f}×")
        moved = any(abs(x) > 1e-6 for x in (num(c["z_total_usd_yr"]) - num(prev.get("z_total_usd_yr")),
                                            num(c["new_mw"]) - num(prev.get("new_mw"))))
        add("change", "warn" if moved else "good", "Changed since last export" if moved else "Same result as last export",
            ", ".join(d))
    rank = {"bad": 0, "warn": 1, "info": 2, "good": 3}
    order = ["health", "economics", "builds", "foresight", "prices", "reserves", "binding", "congestion", "setters", "change", "size", "years"]
    H.sort(key=lambda h: (rank[h["sev"]] if h["sev"] in ("bad", "warn") else 2, order.index(h["kind"])))
    for i, h in enumerate(H, 1):
        h["rank"] = i
    return H


# ---------------------------------------------------------------- main
def load_frag(case: str) -> dict | None:
    p = CACHE / "cases" / f"{case}.json.gz"
    return json.loads(gzip.decompress(p.read_bytes())) if p.exists() else None


def save_frag(case: str, frag: dict) -> None:
    p = CACHE / "cases" / f"{case}.json.gz"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(gzip.compress(json.dumps(frag, separators=(",", ":"), allow_nan=False).encode(), mtime=0))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out")
    ap.add_argument("--runs", default="/tmp/capex_runs")
    ap.add_argument("--cases", default="", help="only these cases (default: all)")
    ap.add_argument("--budget-s", type=float, default=None)
    ap.add_argument("--force", action="store_true", help="re-solve the chosen cases even if fresh")
    ap.add_argument("--dry-run", action="store_true", help="only print what is stale")
    a = ap.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text()) or {}
    overrides = cfg.get("overrides") or {}
    budget = a.budget_s if a.budget_s is not None else float(cfg.get("budget_s", 1500))
    timeout = int(cfg.get("default_timeout_s", 900))
    out, runs = Path(a.out), Path(a.runs)
    out.mkdir(parents=True, exist_ok=True)
    runs.mkdir(parents=True, exist_ok=True)

    all_cases = sorted(p.parent.name for p in (REPO / "cases").glob("*/case.yaml") if p.parent.name not in (cfg.get("skip") or []))
    chosen = [c for c in a.cases.split(",") if c] or all_cases
    ch = code_hash()
    commit, branch = git("rev-parse", "--short", "HEAD"), git("rev-parse", "--abbrev-ref", "HEAD")
    plan = []
    for case in all_cases:
        ov = overrides.get(case)
        ih = sha(case_inputs(case), json.dumps(ov or {}, sort_keys=True))
        frag = load_frag(case)
        if frag is None:
            state = "new"
        elif frag["input_hash"] != ih:
            state = "changed"
        elif (frag["code_hash"] != ch or (is_multi_year(case, ov) and frag.get("years_version") != YEARS_VERSION)
              or (has_reserves(case, ov) and frag.get("reserves_version") != RESERVES_VERSION)):
            state = "code"
        else:
            state = "fresh"
        if a.force and case in chosen:
            state = "changed" if frag else "new"
        plan.append({"case": case, "ov": ov, "ih": ih, "frag": frag, "state": state})
    pri = {"new": 0, "changed": 1, "code": 2, "fresh": 3}
    todo = sorted((p for p in plan if p["state"] != "fresh" and p["case"] in chosen),
                  key=lambda p: (pri[p["state"]], (p["frag"] or {}).get("wall_s", 0)))
    for p in plan:
        print(f"{p['case']:22s} {p['state']:8s} last wall {(p['frag'] or {}).get('wall_s', '-')}")
    if a.dry_run:
        return

    spent = 0.0
    for p in todo:
        est = (p["frag"] or {}).get("wall_s", 0)
        if p["state"] == "code" and spent + 1.2 * est > budget:
            p["note"] = f"not re-run: refresh budget ({budget:.0f} s) spent"
            continue
        case = p["case"]
        try:
            run, wall = solve(case, p["ov"], runs, timeout)
            spent += wall
            prev = (p["frag"] or {}).get("summary")
            res = export_case(case, run, p["ov"])
            frag = {"case": case, "input_hash": p["ih"], "code_hash": ch, "commit": commit, "branch": branch,
                    "exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "wall_s": round(wall, 1),
                    "years_version": YEARS_VERSION, "reserves_version": RESERVES_VERSION,
                    "summary": res["summary"], "prev_summary": prev, "tables": res["tables"]}
            save_frag(case, frag)
            p["frag"], p["state"], p["note"] = frag, "fresh", "refreshed this export"
            print(f"  solved {case} in {wall:.0f} s")
        except subprocess.TimeoutExpired:
            spent += timeout
            p["note"] = f"timed out after {timeout} s; showing last good result"
        except subprocess.CalledProcessError as e:
            p["note"] = "run failed: " + (e.stderr or b"").decode(errors="replace").strip().splitlines()[-1:][0][:200] \
                if e.stderr else "run failed"
        except Exception as e:  # noqa: BLE001 - one bad case must not stop the export
            p["note"] = f"export failed: {type(e).__name__}: {e}"[:200]

    acc = {k: [] for k in TABLES}
    manifest = {"exported_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "repo_commit": commit,
                "branch": branch, "code_hash": ch, "cases": {}}
    for p in plan:
        frag, case = p["frag"], p["case"]
        refresh = {"fresh": "fresh", "new": "missing", "changed": "stale: inputs changed",
                   "code": "stale: model code changed"}[p["state"]]
        note = p.get("note", "")
        manifest["cases"][case] = {"state": refresh, "note": note, "commit": (frag or {}).get("commit"),
                                   "exported_at": (frag or {}).get("exported_at"), "wall_s": (frag or {}).get("wall_s")}
        if frag is None:
            acc["cases"].append({"case": case, "refresh": refresh, "refresh_note": note, "status": "not run"})
            acc["highlights"].append({"case": case, "kind": "health", "sev": "bad", "rank": 1,
                                      "headline": "No result yet", "detail": note})
            continue
        frag["tables"]["highlights"] = highlights(case, frag["tables"], frag.get("prev_summary"),
                                                  (cfg.get("regret_basis") or {}).get(case))
        for k in TABLES:
            rows = frag["tables"].get(k, [])
            if k == "cases":
                rows = [{**r, "refresh": refresh, "refresh_note": note, "result_commit": frag["commit"],
                         "exported_at": frag["exported_at"], "wall_s": frag["wall_s"]} for r in rows]
            if k == "prices_large":  # long series: keep only what the charts use (phone-sized download)
                keep = ("case", "zone", "i", "weight", "lmp", "lmp_min", "lmp_max", "setter_class", "setter_tech",
                        "year")
                rows = [{f: r[f] for f in keep if f in r} for r in rows]
            if k == "highlights" and refresh != "fresh":
                rows = [{"case": case, "kind": "health", "sev": "warn", "rank": 0, "headline": f"Result is {refresh}",
                         "detail": f"From commit {frag['commit']} ({frag['exported_at'][:10]}). {note}"}] + rows
            acc[k].extend(rows)
    (CACHE / "manifest.json").write_text(json.dumps(manifest, indent=1) + "\n")

    meta = [
        {"label": "export_dashboard.py", "value": Path(__file__).read_text(), "type": "code", "lang": "python"},
        {"label": "Repo", "value": f"rlueken1/capex-model @ {branch} {commit}"},
        {"label": "Exported", "value": manifest["exported_at"]},
        {"label": "Inputs", "value": "outputs of `python -m capex run cases/<case>` per case (variants per scripts/dashboard_cases.yaml)"},
    ]
    for k, rows in acc.items():
        (out / f"res_{k}.json").write_text(json.dumps({"rows": rows, "meta": meta}, separators=(",", ":"), allow_nan=False))
        print(f"res_{k}.json rows={len(rows)}")
    stale = [c for c, m in manifest["cases"].items() if m["state"] != "fresh"]
    print("STALE: " + (", ".join(stale) if stale else "none"))


if __name__ == "__main__":
    main()
