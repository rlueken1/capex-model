"""Judge of Gate 14 criterion C14-4 (item G14-4): the six runs and the error table by candidate gate.

Written from docs/gates/gate-14.md (C14-4) and docs/benchmarks.md 8.1, not from the builder's scripts. The expected input tables of
each sensitivity are built here from the base case, EIA-923 and the published numbers; every run is rescored with the recomputation
of judge.py; every number printed in the error table is checked against those values. Exit code 1 unless C14-4 passes.
Only aggregates are printed.
"""
from __future__ import annotations

import argparse
import calendar
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

if "g14_judge" not in sys.modules:
    _s = importlib.util.spec_from_file_location("g14_judge", Path(__file__).resolve().parent / "judge.py")
    sys.modules["g14_judge"] = importlib.util.module_from_spec(_s)
    _s.loader.exec_module(sys.modules["g14_judge"])
J = sys.modules["g14_judge"]
G, equal, at_most, info, verdict = J.G, J.equal, J.at_most, J.info, J.verdict

LABELS = ("baseline", "a", "b", "c", "d", "e")
GATES = ("10", "11", "12", "12a")
Y = "annual"
FOSSIL = ("coal", "gas", "distillate")
CO2_KG = {"coal": 93.28, "gas": 53.06, "distillate": 73.96}          # kg/MMBtu, 40 CFR 98 Table C-1
KG_TON, AUCTIONS, MIN_MW = 907.18474, (12.50, 12.73, 13.85, 14.88), 25.0
PROVENANCE = ["source_id", "vintage", "method", "basis", "confidence"]  # docs/data-sources.md
DATA = ("load.csv", "resources.csv", "availability.csv.gz", "availability_meta.csv")     # compared cell by cell
PAPER = ("load_meta.csv", "provenance_cells.csv", "sources.csv", "case.yaml")            # provenance and the file list
TOL = {"demand_mw": 0.011, "vom_usd_mwh": 1e-3, "k0_mw": 1e-3}       # rounding of the written tables


# ---------------------------------------------------------------- the runs
def judge_health(runs: dict, listed: list) -> list:
    """`runs` = {label: folder}: health and UNEXPLAINED from each run's own report, checks and price-setter table."""
    listed = {r["label"]: r for r in listed}
    missing, sick, unexplained, differs, prints = [x for x in LABELS if x not in runs], [], {}, [], {}
    for x, run in runs.items():
        h, meta = pd.read_csv(run / "health.csv"), json.loads((run / "run.json").read_text())
        s = pd.read_csv(run / "price_setter.csv", usecols=["primary_class", "all_classes"]).fillna("")
        n = int((s.primary_class.str.contains("UNEXPLAINED") | s.all_classes.str.contains("UNEXPLAINED") | (s.primary_class == "")).sum())
        overall = re.search(r"Overall: \*\*(\w+)\*\*", (run / "health_report.md").read_text())
        bad = list(h[h.status != "pass"].check_id)
        own = h[h.check_id == "price_setter.unexplained"].value
        if not overall or overall[1] != "pass" or bad or meta["health"] != "pass" or not len(h):
            sick.append(f"{x}: {bad or 'report'}")
        unexplained[x] = n if len(s) and len(own) == 1 and own.iloc[0] == n else -1
        prints[x] = meta["fingerprint"]
        r = listed.get(x, {})
        if (r.get("health"), r.get("unexplained_hours"), r.get("fingerprint")) != (meta["health"], n, prints[x]):
            differs.append(x)
    return [equal("runs missing (of 6)", len(missing), 0, ", ".join(missing)),
            equal("runs with the same fingerprint as another", len(prints) - len(set(prints.values())), 0),
            equal("runs whose health is not pass", len(sick), 0, "; ".join(sick)),
            equal("runs with UNEXPLAINED hours", sum(v != 0 for v in unexplained.values()), 0, str(unexplained)),
            equal("runs that runs.json reports otherwise", len(differs), 0, ", ".join(differs))]


# ---------------------------------------------------------------- the input changes
def day_of(periods: pd.DataFrame, t: pd.DataFrame) -> pd.Series:
    return pd.to_datetime(t.period_id.map(periods.set_index("period_id").source_start_date)) + pd.to_timedelta((t.t - 1) // 24, unit="D")


def expected_inputs(label: str, base: dict, page1: pd.DataFrame, zone: pd.DataFrame, fleet: pd.DataFrame, derate: pd.Series) -> dict:
    """The data tables criterion C14-4 describes for run `label`. `base` holds load, resources, availability, availability_meta, periods."""
    out = {k: v.copy() for k, v in base.items()}
    res = out["resources"]
    f = fleet[(fleet["class"] == "solar") & (fleet.transmission_connected == 0)]
    small = set(zip(f.plant_id.astype(int), f.generator_id.astype(str)))
    small = res[(res.tech == "solar") & np.array([k in small for k in zip(res.x_eia_plant_id.astype(int), res.x_eia_gen_id.astype(str))])]
    if label in "ae":
        p = page1[G.num(page1["Plant Id"]).isin(set(zone[zone.decision == "in"].plant_id))]
        if label == "e":                                             # net import without the removed plants' generation
            p = p[~(G.num(p["Plant Id"]).isin(set(small.x_eia_plant_id)) & (p["Reported Fuel Type Code"].astype(str).str.strip() == "SUN"))]
        load, mon = out["load"], day_of(base["periods"], base["load"]).dt.month
        own = load.demand_mw.groupby(mon).sum()
        flat = {m: (own[m] - G.num(p[f"Netgen {calendar.month_name[m]}"]).fillna(0).sum())
                / (24 * calendar.monthrange(2023, m)[1] - (m == 3) + (m == 11)) for m in own.index}
        load["demand_mw"] = load.demand_mw - mon.map(flat)
    if label in "be":
        state = res.x_eia_plant_id.astype(int).map(zone.set_index("plant_id").state)
        on = res.fuel.isin(FOSSIL) & (res.type == "TH") & (state == "VA") & (res.x_nameplate_mw >= MIN_MW)
        # mean auction price, nominal 2023 $, as the variable cost of the table (dollar_year 2023; 2024 $ in the model)
        assert (res.dollar_year[on] == 2023).all()
        res.loc[on, "vom_usd_mwh"] += res.heat_rate_mmbtu_mwh[on] * res.fuel[on].map(CO2_KG) / KG_TON * np.mean(AUCTIONS)
    if label in "ce":
        on = res.fuel.isin(FOSSIL) | (res.tech == "hydro")
        res.loc[on, "k0_mw"] *= 1 - res.tech[on].map(derate)
    if label in "de":
        for k in ("resources", "availability", "availability_meta"):
            out[k] = out[k][~out[k].resource_id.isin(small.resource_id)]
    return out


def differences(have: pd.DataFrame, want: pd.DataFrame, key: list) -> list[str]:
    """Rows on one side only, and cells that differ: numbers beyond TOL (default 1e-9), others exactly."""
    if list(have.columns) != list(want.columns):
        return ["columns"]
    h, w = have.set_index(key), want.set_index(key)
    if len(h) != len(w) or h.index.has_duplicates or not w.index.isin(h.index).all():
        return [f"rows {len(h)}, expected {len(w)}"]
    h, out = h.reindex(w.index), []
    for c in w.columns:
        if pd.api.types.is_numeric_dtype(w[c]) and pd.api.types.is_numeric_dtype(h[c]):
            off = ~(((h[c] - w[c]).abs() <= TOL.get(c, 1e-9)) | (h[c].isna() & w[c].isna()))
        else:
            off = h[c].fillna("").astype(str) != w[c].fillna("").astype(str)
        out += [f"{c} {i}" for i in w.index[off]]
    return out


def read_tables(case: Path) -> dict:
    return {f.split(".")[0]: pd.read_csv(case / f) for f in (*DATA, "periods.csv")}


def beyond_tables(case: Path, base: Path) -> list[str]:
    """What differs outside the data and provenance tables: other files, case settings, meta columns the model reads."""
    a, b = ({p.name for p in x.iterdir()} for x in (case, base))
    out = sorted(a ^ b) + [f for f in sorted(a & b) if f not in DATA + PAPER and (case / f).read_bytes() != (base / f).read_bytes()]

    def settings(p):
        y = yaml.safe_load((p / "case.yaml").read_text())
        return {k: ({n: t["file"] for n, t in v.items()} if k == "tables" else v) for k, v in y.items() if k not in ("case_id", "description")}
    m = [pd.read_csv(p / "load_meta.csv")[["zone", "net_of_btm", "year"]] for p in (case, base)]
    return out + (["case.yaml settings"] if settings(case) != settings(base) else []) + ([] if m[0].equals(m[1]) else ["load_meta.csv"])


def judge_inputs(label: str, case: Path, base_dir: Path, base: dict, model: pd.DataFrame, run_meta: dict, **ctx) -> list:
    have, want = read_tables(case), expected_inputs(label, base, **ctx)
    keys = {"load": ["zone", "period_id", "t"], "resources": ["resource_id"], "availability": ["resource_id", "period_id", "t"],
            "availability_meta": ["resource_id"]}
    diff = {k: differences(have[k], want[k], v) for k, v in keys.items()}
    n, note = sum(map(len, diff.values())), "; ".join(f"{k}: {len(v)} ({', '.join(v[:4])})" for k, v in diff.items() if v)
    if any(x.startswith("k0_mw") for x in diff["resources"]):
        r = have["resources"].set_index("resource_id")
        off = r.loc[[x.split(" ", 1)[1] for x in diff["resources"] if x.startswith("k0_mw")]]
        was = base["resources"].set_index("resource_id").k0_mw
        s = off.assign(was=was).groupby([off.fuel.fillna(off.tech)]).agg(n=("k0_mw", "size"), now=("k0_mw", "sum"), was=("was", "sum"))
        note += "; capacity that differs from the criterion, by fuel: " + ", ".join(
            f"{i} {x.n:.0f} units {x.was:.1f} -> {x.now:.1f} MW" for i, x in s.iterrows())
    b, h = base["resources"].set_index("resource_id"), have["resources"].set_index("resource_id")
    size = (f"load {(have['load'].demand_mw.sum() - base['load'].demand_mw.sum()) / 1e6:+.2f} TWh, "
            f"variable cost up on {int((h.vom_usd_mwh > b.vom_usd_mwh.reindex(h.index)).sum())} units, capacity down on "
            f"{int((h.k0_mw < b.k0_mw.reindex(h.index)).sum())} units, {len(b) - len(h)} units ({b.k0_mw.drop(h.index).sum():.1f} MW) removed")
    beyond = beyond_tables(case, base_dir)
    hour = have["load"].assign(date=day_of(base["periods"], have["load"]), he=(have["load"].t - 1) % 24 + 1)
    m = model.merge(hour[["date", "he", "demand_mw"]], on=["date", "he"], how="left", suffixes=("", "_case"))
    off = int((~((m.demand_mw - m.demand_mw_case).abs() <= 1e-6)).sum()) + int((~hour[~hour.date.isin(J.LAST2)].date.isin(m.date)).sum())
    same = run_meta["case_id"] == yaml.safe_load((case / "case.yaml").read_text())["case_id"]
    return [equal(f"run {label}: input cells that differ from the criterion's change", n, 0, note or size),
            equal(f"run {label}: differences outside the input tables", len(beyond), 0, ", ".join(beyond)),
            equal(f"run {label}: the run used this case (its id, its load in every model hour)", bool(same and off == 0), True)]


def judge_provenance(files: dict) -> list:
    """`files` = {name: frame}: blank provenance cells of the sensitivity inputs and source ids without a description."""
    out, sources = [], set(files["sources"].source_id)
    for f, d in files.items():
        if f != "sources":
            gone = [c for c in PROVENANCE if c not in d.columns]
            n = len(gone) * max(len(d), 1) + sum(int(G.blank(d[c]).sum()) for c in PROVENANCE if c in d.columns) + (len(d) == 0)
            lost = sorted(set(d.get("source_id", pd.Series(dtype=str)).dropna()) - sources)
            out.append(equal(f"{f}: blank provenance cells", n, 0, f"{len(d)} rows"))
            if lost:
                out.append(equal(f"{f}: source ids without a description", len(lost), 0, ", ".join(lost)))
    return out


# ---------------------------------------------------------------- the scores
def rescore(run: Path, model: pd.DataFrame, act: dict, deflator: float, res: pd.DataFrame, page1: pd.DataFrame, plants: set,
            out_solar: pd.DataFrame | None) -> tuple:
    """Price rows, M6 rows, scored hours and energy frame. `res` = base capacities (denominator of both sides of M6.2);
    `out_solar` = units left out of both sides (runs d and e)."""
    if out_solar is not None:
        res = res[~res.resource_id.isin(out_solar.resource_id)]
        page1 = page1[~(G.num(page1["Plant Id"]).isin(set(out_solar.x_eia_plant_id)) & (page1["Reported Fuel Type Code"].astype(str).str.strip() == "SUN"))]
    d = J.scored_hours(model, act, deflator)
    e, split = J.model_energy(run)
    gen, _ = J.generation_rows(res, split.g_mw, page1, plants, float((model.demand_mw * model.weight).sum()))
    return J.price_rows(d), gen, d, e


def judge_scores(label: str, rows: pd.DataFrame, price: dict, gen: dict, e: pd.DataFrame, model: pd.DataFrame, fingerprint: str) -> list:
    """The checks of C14-2 (rows against the recomputation) and C14-3 (rows, energy balance) for one run."""
    out = J.compare(rows, price, f"run {label}, price") + J.compare(rows, gen, f"run {label}, M6", lambda k: k[0] != "M6.3")
    bal = next(r for r in J.judge_c3(rows, gen, [], e, model) if r.quantity.startswith("energy balance"))
    bal.quantity = f"run {label}: {bal.quantity}"
    return out + [bal, equal(f"run {label}: rows not from this run (fingerprint)", int((rows.fingerprint != fingerprint).sum()), 0)]


# ---------------------------------------------------------------- the table
def table_numbers(price: dict, gen: dict, d: pd.DataFrame, model: pd.DataFrame) -> dict:
    """The numbers the table prints for one run, from the judge's own rows; percentages and percentage points as printed."""
    p = lambda m, b="all": price[m, b, Y][0]
    return {"mae": p("M1.1.usd_mwh"), "bias": [p("M1.2.usd_mwh", b) for b in ("all", "onpeak", "offpeak")],
            "spread": 100 * p("M1.5"), "r": p("M1.5.r"), "arb": 100 * p("M8.1"),
            "cf": {c: gen["M6.2", c, Y][0] for c in J.CLASSES},
            "abs_cf": float(np.mean([abs(gen["M6.2", c, Y][0]) for c in J.CLASSES])),
            "low": int((model.price <= 0.01).sum()), "basis": p("M1.6.actual"), "congestion": p("M1.2.actual_congestion"),
            "twh": {f: (gen["M6.1.model", f, Y][0], gen["M6.1.actual", f, Y][0]) for f in J.FUELS}, "m63": gen["M6.3", "all", Y][0],
            "hours": len(d), "days": price["M8.1", "all", Y][1]}


def numbers(cell: str) -> list[tuple[float, int]]:
    """(value, decimals) of the numbers printed in a cell; metric names and the 0.01 $ threshold are not numbers of the cell."""
    s = re.sub(r"M\d+\.\d+|≤ ?0\.01", " ", cell.replace("−", "-"))
    return [(float(x.replace(",", "")), len(x.partition(".")[2])) for x in re.findall(r"(?<![\w.])[+-]?\d[\d,]*(?:\.\d+)?(?!\w)", s)]


def disagree(where: str, cell: str, want: list) -> list[str]:
    have = numbers(cell)
    if len(have) != len(want):
        return [f"{where}: {len(have)} numbers printed, {len(want)} expected"]
    return [f"{where}: printed {v:g}, judge {w:.4f}" for (v, k), w in zip(have, want) if not abs(v - w) <= 0.5 * 10.0 ** -k + 1e-6]


def section(text: str, words: str) -> str:
    """Body of the `## ` section whose heading contains `words`."""
    for part in re.split(r"^## ", text, flags=re.M)[1:]:
        head, _, body = part.partition("\n")
        if words.lower() in head.lower():
            return body
    return ""


def table_rows(body: str) -> dict:
    """{first cell: other cells} of the first markdown table; a gate is keyed by its number."""
    lines = [[c.strip() for c in x.strip().strip("|").split("|")] for x in body.splitlines() if x.startswith("|")]
    return {r[0]: r[1:] for r in lines[2:]}


def judge_table(text: str, v: dict) -> list:
    """`v` = {label: table_numbers}. Every number of the four tables and the fixed diagnostics of C14-4."""
    bad, base, e = [], v["baseline"], v["e"]
    six = table_rows(section(text, "six runs"))
    for x in LABELS:
        r, n = six.get(x, []), v[x]
        if len(r) != 10:
            bad.append(f"run {x}: row missing or not 11 cells")
            continue
        bad += [] if r[1] == "pass" else [f"run {x}: health printed {r[1]}"]
        for name, cell, want in (("UNEXPLAINED", r[2], [0]), ("M1.1", r[3], [n["mae"]]), ("bias", r[4], n["bias"]), ("spread", r[5], [n["spread"]]),
                                 ("arbitrage", r[6], [n["arb"]]), ("capacity factors", r[7], [n["cf"][c] for c in ("gas_cc", "gas_ct_steam", "coal")]),
                                 ("mean abs M6.2", r[8], [n["abs_cf"]]), ("low-price hours", r[9], [n["low"]])):
            bad += disagree(f"run {x} {name}", cell, want)
    gates = {k.split()[0]: c for k, c in table_rows(section(text, "candidate gate")).items() if k}
    want = {"10": ([base["mae"] - v["a"]["mae"], base["mae"], v["a"]["mae"]], [base["abs_cf"] - v["a"]["abs_cf"], base["abs_cf"], v["a"]["abs_cf"]],
                   [base["basis"], base["congestion"]]),
            "12": ([base["mae"] - v["b"]["mae"], v["b"]["mae"]], [base["abs_cf"] - v["b"]["abs_cf"], v["b"]["abs_cf"]], [base["bias"][0], v["b"]["bias"][0]]),
            "11": ([e["mae"]], [e["cf"]["gas_ct_steam"]], [e["spread"], e["r"], e["arb"]]),
            "12a": ([e["mae"]], [e["cf"]["coal"], e["cf"]["gas_cc"]], [e["bias"][2], e["low"]])}
    no_usd, no_pp, label = [], [], []
    for g in GATES:
        c = gates.get(g, []) + [""] * 4
        no_usd += [] if numbers(c[0]) else [g]
        no_pp += [] if numbers(c[1]) else [g]
        label += [] if g in ("10", "12") or "upper bound" in c[0] + c[2] else [g]
        for name, cell, w in zip(("$/MWh", "M6", "diagnostics"), (c[0], c[1], c[3]), want[g]):
            bad += disagree(f"gate {g} {name}", cell, w)
    twh = table_rows(section(text, "Generation by fuel"))
    for f in J.FUELS:
        for x, cell in zip(("baseline", "e"), twh.get(f, ["", ""])):
            bad += disagree(f"{f} TWh, {x}", cell, list(v[x]["twh"][f]))
    for name, rx, w in (("scored hours", r"([\d,]+) scored hours", base["hours"]), ("complete days", r"([\d,]+) complete days", base["days"]),
                        ("M6.3", r"M6\.3[^:]*: ([+\-−]?[\d.]+) TWh", base["m63"])):
        m = re.search(rx, text)
        bad += disagree(name, m[1] if m else "", [w])
    limits = section(text, "cannot separate")
    return [equal("gates without a number in $/MWh of M1.1 error (of 4)", len(no_usd), 0, ", ".join(no_usd)),
            equal("gates without a number in percentage points of M6 (of 4)", len(no_pp), 0, ", ".join(no_pp)),
            equal("residuals of Gates 11 and 12a not labelled an upper bound", len(label), 0, ", ".join(label)),
            equal("printed numbers missing or not the judge's (runs, gates, fixed diagnostics, TWh)", len(bad), 0, "; ".join(bad[:12])),
            equal("the table states what it cannot separate, Gate 11 from Gate 12a named", bool(re.search(r"Gate 11\b", limits) and "12a" in limits), True)]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for o in ("--work", "--rows", "--table", "--case", "--raw", "--actual", "--eia923"):
        ap.add_argument(o, type=Path, required=True)
    ap.add_argument("--out-md", type=Path, help="markdown summary, appended to")
    a = ap.parse_args(argv)
    runs = {x: a.work / f"run_{x}" for x in LABELS if (a.work / f"run_{x}" / "run.json").exists()}
    out = {"runs": judge_health(runs, json.loads((a.rows / "runs.json").read_text()))}
    idx = pd.read_csv(a.case / "deflator.csv").set_index("year").gdp_deflator_index
    deflator, base, act = idx[2023] / idx[2024], read_tables(a.case), J.load_actuals(a.actual)
    zone, page1 = pd.read_csv(a.raw / "zone_map.csv"), G.load_eia923(a.eia923)["page1"]
    outages = pd.read_csv(a.raw / "g14" / "sens_c_outages.csv").set_index("tech")
    ctx = dict(page1=page1, zone=zone, fleet=pd.read_csv(a.raw / "fleet.csv"),
               derate=(outages.efof_pct + outages.epof_pct + outages.emof_pct) / 100)
    kept = expected_inputs("d", base, **ctx)["resources"].resource_id
    small = base["resources"][~base["resources"].resource_id.isin(kept)]
    v, inputs, scores = {}, [], []
    for x, run in runs.items():
        model, meta = J.model_hours(run), json.loads((run / "run.json").read_text())
        if x != "baseline":
            inputs += judge_inputs(x, a.work / "cases" / f"pjm_dom_2023_g14{x}", a.case, base, model, meta, **ctx)
        price, gen, d, e = rescore(run, model, act, deflator, base["resources"], page1, set(zone[zone.decision == "in"].plant_id),
                                   small if x in "de" else None)
        scores += judge_scores(x, pd.read_csv(a.rows / f"{x}.csv"), price, gen, e, model, meta["fingerprint"])
        v[x] = table_numbers(price, gen, d, model)
    files = {p.name: pd.read_csv(p) for p in sorted((a.raw / "g14").glob("sens_*.csv"))}
    files["sources"] = pd.concat([pd.read_csv(a.case / "sources.csv"), pd.read_csv(a.raw / "g14" / "sources_g14.csv")])
    out |= {"inputs": inputs, "scores": scores, "provenance": [equal("sensitivity input files", len(files) - 1, 4), *judge_provenance(files)],
            "table": judge_table(a.table.read_text(), v) if len(v) == 6 else [equal("error table judged", False, True, "a run is missing")]}
    final = verdict([r for rows in out.values() for r in rows])
    text = "# Gate 14 judge (C14-4)\n\n" + G.tables({f"C14-4 {k}": r for k, r in out.items()})
    text += "\n".join(f"{x}: M1.1 {n['mae']:.4f} $/MWh, mean abs M6.2 {n['abs_cf']:.4f} pp" for x, n in v.items()) + "\n"
    print(f"{text}\nC14-4 {final}")
    if a.out_md:
        with a.out_md.open("a") as f:
            f.write(f"\n{text}\n`C14-4 {final}`\n")
    return 0 if final == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
