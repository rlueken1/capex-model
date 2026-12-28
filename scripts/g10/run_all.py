#!/usr/bin/env python3
"""Gate 10, G10-3b (builder): the runs of gate-10.md (island and boundary at gas levels R and V, the F = 0 switch, F/2 and 2F at R,
the hub predictor), each scored by scripts/g14/score.py, and `reports/gate-10-error-table.md`.

Usage: python scripts/g10/run_all.py --actual <EIA market files> --eia923 <EIA-923 folder> --work <temp dir>
       [--out reports/scoreboard/g10] [--table reports/gate-10-error-table.md] [--only IR BR ...] [--keep BR ...]
Cases and run folders live under --work and are never committed; run folders are deleted after scoring unless named in --keep.
Full rows go to <work>/rows (the judge reads them there). --out gets the rows to commit: for boundary runs and the hub predictor
without the price-distribution rows (data rule of gate-10.md section 2). The table prints the builder's reading; verdicts are the verifier's.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "cases/pjm_dom_2023"
sys.path.insert(0, str(Path(__file__).parent))
import gas_v  # noqa: E402
import make_boundary  # noqa: E402

_spec = importlib.util.spec_from_file_location("g14_run_all", ROOT / "scripts/g14/run_all.py")
_g14 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_g14)
level_free, value = _g14.level_free, _g14.value

# label: (gas level, link limit as a multiple of F or None for the island, description)
RUNS = {"IR": ("R", None, "island, gas R (the Gate 14 baseline)"), "IV": ("V", None, "island, gas V"),
        "BR": ("R", 1.0, "boundary at F, gas R"), "BV": ("V", 1.0, "boundary at F, gas V"),
        "ZR": ("R", 0.0, "boundary at F = 0, gas R (switch)"), "ZV": ("V", 0.0, "boundary at F = 0, gas V (switch)"),
        "HR": ("R", 0.5, "boundary at F/2, gas R (reported)"), "DR": ("R", 2.0, "boundary at 2F, gas R (reported)")}
LABELS = ["IR", "hub"] + [k for k in RUNS if k != "IR"]
CLASSES = ["gas_cc", "gas_ct_steam", "coal", "nuclear", "hydro", "wind", "solar"]
GUARD = 0.50          # C10-4, $/MWh


def one(label: str, a: argparse.Namespace) -> dict:
    work, rows = Path(a.work), Path(a.work) / "rows"
    score = [sys.executable, str(ROOT / "scripts/g14/score.py"), "--actual", a.actual, "--eia923", a.eia923, "--out", str(rows), "--label", label]
    if label == "hub":           # the actual Western Hub price scored as the zone price; any run gives the hours
        run = work / "run_IR"
        if not run.exists():
            subprocess.run([sys.executable, str(ROOT / "scripts/g13/run_case.py"), str(BASE), str(run)], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(score + ["--run", str(run), "--case", str(BASE), "--hub-predictor"], check=True, stdout=subprocess.DEVNULL)
        rec = {"label": label, "case_id": "actual Western Hub price as the zone price", "fingerprint": None, "health": None, "unexplained_hours": None}
    else:
        gas, factor, _ = RUNS[label]
        case = BASE if gas == "R" else gas_v.build(BASE, work / "cases")
        if factor is not None:
            case = make_boundary.build(case, work / "cases", Path(a.actual), factor)
        run = work / f"run_{label}"
        subprocess.run([sys.executable, str(ROOT / "scripts/g13/run_case.py"), str(case), str(run)], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(score + ["--run", str(run), "--case", str(case), "--g10"], check=True, stdout=subprocess.DEVNULL)
        meta = json.loads((run / "run.json").read_text())
        flags = pd.read_csv(run / "price_setter.csv", usecols=["primary_class", "all_classes"])
        periods = pd.read_csv(run / "periods.csv")
        rec = {"label": label, "case_id": meta["case_id"], "fingerprint": meta["fingerprint"], "health": meta["health"],
               "remainder_carrier": ", ".join(periods.loc[periods["weight_blocks"] > 1.0, "source_start_date"]),
               "unexplained_hours": int(flags["all_classes"].fillna("").str.contains("UNEXPLAINED").sum() + (flags["primary_class"] == "UNEXPLAINED").sum())}
    gone = "IR" if label == "hub" else label                      # the hub predictor reads the hours of run IR, so IR waits for it
    if gone not in a.keep and not (label == "IR" and "hub" in a.only):
        shutil.rmtree(work / f"run_{gone}", ignore_errors=True)
    t = pd.read_csv(rows / f"{label}.csv")
    if label == "hub" or RUNS[label][1] is not None:
        t = t[~t["metric_id"].str.match(r"M1\.4\.(q|share)")]
    t.to_csv(Path(a.out) / f"{label}.csv", index=False, lineterminator="\n")
    return rec


def runs_done(a: argparse.Namespace) -> dict:
    path = Path(a.out) / "runs.json"
    return {r["label"]: r for r in json.loads(path.read_text())} if path.exists() else {}


def nine(t: pd.DataFrame) -> tuple[float, float]:
    """Combined-cycle capacity-factor error and the mean absolute M6.2 error over the seven classes, nine counted months, pp."""
    return value(t, "M6.2.nine", "gas_cc"), sum(abs(value(t, "M6.2.nine", c)) for c in CLASSES) / len(CLASSES)


def monthly(t: pd.DataFrame, metric: str) -> pd.Series:
    x = t[(t.metric_id == metric) & (t.period != "annual")]
    return x.set_index(x.period.str[-2:].astype(int))["value"]


def outside(a: pd.DataFrame, b: pd.DataFrame) -> tuple[int, int, float]:
    """Rows of `b` compared with `a` on the row key: rows compared, rows outside 0.1 % relative and 0.01 in the row's unit, largest difference."""
    key = ["location", "metric_id", "block", "period"]
    m = b.merge(a, on=key, suffixes=("_b", "_a"))
    d = (m["value_a"] - m["value_b"]).abs()
    return len(m), int(((d > 0.01) & (d > 0.001 * m["value_b"].abs())).sum()), float(d.max())


def c3(b: pd.DataFrame, i: pd.DataFrame) -> tuple[bool, str]:
    (cb, mb), (ci, mi) = nine(b), nine(i)
    ok = abs(cb) <= 0.5 * abs(ci) and mb < mi
    return ok, (f"combined cycle {ci:+.1f} → {cb:+.1f} pp (bar ≤ {0.5 * abs(ci):.1f} in absolute value: {'met' if abs(cb) <= 0.5 * abs(ci) else 'not met'}); "
                f"mean absolute M6.2 {mi:.2f} → {mb:.2f} pp ({'lower' if mb < mi else 'not lower'})")


def table(out: Path, work_rows: Path, dest: Path) -> None:
    runs = runs_done(argparse.Namespace(out=str(out)))
    t = {k: pd.read_csv(work_rows / f"{k}.csv") for k in LABELS}
    F = float(pd.read_csv(make_boundary.G10 / "boundary_links.csv")["ntc_fwd_mw"].iloc[0])
    n = int(t["IR"][t["IR"].metric_id == "M1.4"].n_obs.iloc[0])
    mae = {k: value(t[k], "M1.1.usd_mwh") for k in LABELS}
    L = ["# Gate 10 error table: priced boundary for the Dominion zone (generated by `scripts/g10/run_all.py`; do not edit by hand)", "",
         f"Dominion zone, 2023, fixed fleet, full year in 3-day blocks; route B prices, {n:,} scored hours, nine counted months (no July, August, September). Real 2024 $. "
         f"Boundary: zone `pjm_rest` at the actual Western Hub day-ahead price behind one link, **F = {F:,.0f} MW** (cited, never fitted). Gas `R` = receipts cost (3.81 $/MMBtu), "
         "`V` = EIA Virginia power series (3.26). **Prices of a boundary run are given by the boundary, not predicted: no price, spread or storage number of a `B` run is an accuracy claim.** "
         "The verdicts are the verifier's (`reports/gate-10-evidence.md`); this table is the builder's reading. Criteria: `docs/gates/gate-10.md`.", "",
         "## 1. The runs", "",
         "| Run | What | Health | UNEXPLAINED h | M1.1 error $/MWh | M1.1 with the mean error removed | Bias all / on / off $/MWh | CC capacity-factor error, nine months, pp | Mean abs M6.2, nine months, pp | Net import TWh | Hours at import / export limit |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k in RUNS:
        x, link = t[k], RUNS[k][1] is not None
        cc, m6 = nine(x)
        L.append(f"| {k} | {RUNS[k][2]} | {runs[k]['health']} | {runs[k]['unexplained_hours']} | {mae[k]:.2f} | {level_free(x):.2f} | {value(x, 'M1.2.usd_mwh'):+.2f} / "
                 f"{value(x, 'M1.2.usd_mwh', 'onpeak'):+.2f} / {value(x, 'M1.2.usd_mwh', 'offpeak'):+.2f} | {cc:+.1f} | {m6:.2f} | "
                 + (f"{value(x, 'G10.net_import'):.1f} | {value(x, 'G10.hours_at_limit', 'import'):,.0f} / {value(x, 'G10.hours_at_limit', 'export'):,.0f} |" if RUNS[k][1] else "– | – |"))
    h = t["hub"]
    L.append(f"| hub | actual Western Hub price used as the zone price | – | – | {mae['hub']:.2f} | {level_free(h):.2f} | {value(h, 'M1.2.usd_mwh'):+.2f} / "
             f"{value(h, 'M1.2.usd_mwh', 'onpeak'):+.2f} / {value(h, 'M1.2.usd_mwh', 'offpeak'):+.2f} | – | – | – | – |")
    L += ["", "M1.1 error = mean absolute error over the 18 counted month-blocks. Bias = model minus actual.", "", "**C10-2, the switch (F = 0 must give the island row by row):**"]
    for z, i in (("ZR", "IR"), ("ZV", "IV")):
        rows_, bad, worst = outside(t[z], t[i])
        same = runs[z].get("remainder_carrier") == runs[i].get("remainder_carrier")
        L.append(f"- `{z}` against `{i}`: {rows_} rows, **{bad} outside the tolerance**, largest difference {worst:.4f}. 30–31 December are carried by the block starting "
                 f"{runs[i].get('remainder_carrier')} in `{i}` and {runs[z].get('remainder_carrier')} in `{z}`"
                 + ("." if same else ": the time structure gives the two remainder days to the nearest block by features, and the boundary zone's hub price is a feature, "
                    "so the two runs weight different blocks. The LP and the dispatch of every common block are the same; the difference is this weight."))
    L += ["",
          "## 2. C10-1: the gas level pair on the island (full-year M6.2 by class, pp)", "",
          "| Run | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * len(CLASSES)]
    L += [f"| {k} | " + " | ".join(f"{value(t[k], 'M6.2', c):+.1f}" for c in CLASSES) + " |" for k in ("IR", "IV")]
    L += ["", "## 3. C10-3: who runs, given market prices (M6.2 against EIA-923 over the nine counted months, pp)", "",
          "| Run | " + " | ".join(CLASSES) + " |", "|---|" + "---|" * len(CLASSES)]
    L += [f"| {k} | " + " | ".join(f"{value(t[k], 'M6.2.nine', c):+.1f}" for c in CLASSES) + " |" for k in RUNS if not k.startswith("Z")]
    verdict = {g: c3(t["B" + g], t["I" + g]) for g in "RV"}
    side = {k: c3(t[k], t["IR"]) for k in ("HR", "DR")}
    L += [""] + [f"- Gas `{g}`: {verdict[g][1]}. **Builder's reading: {'pass' if verdict[g][0] else 'fail'}.**" for g in "RV"]
    L += [f"- **C10-3 as the builder reads it: {'pass' if all(v[0] for v in verdict.values()) else 'fail'}** (both gas levels must pass).",
          f"- Reported, not judged, gas `R`: at F/2 {side['HR'][1]}; at 2F {side['DR'][1]}. The gas `R` reading "
          + ("would flip at " + " and ".join(n_ for k, n_ in (("HR", "F/2"), ("DR", "2F")) if side[k][0] != verdict["R"][0]) if any(side[k][0] != verdict["R"][0] for k in side)
             else "does not flip at F/2 or 2F") + ".",
          "- Known confounder (Gate 14 run (c)): about 8.5 pp of the island's combined-cycle error is missing outages, which no boundary fixes.", "",
          "Generation by fuel, full year, TWh (model / EIA-923), M6.1:", "", "| Fuel | IR | BR | IV | BV |", "|---|---|---|---|---|"]
    for f in ["coal", "gas", "nuclear", "hydro", "wind", "solar", "other"]:
        L.append(f"| {f} | " + " | ".join(f"{value(t[k], 'M6.1.model', f):.2f} / {value(t[k], 'M6.1.actual', f):.2f}" for k in ("IR", "BR", "IV", "BV")) + " |")
    derived = pd.read_csv(ROOT / "cases/raw/pjm_dom_2023/g14/sens_a_net_imports.csv").set_index("month")["net_import_mwh"] / 1e6
    imp = {k: monthly(t[k], "G10.net_import") for k in ("BR", "BV")}
    L += ["", "Model net import by month against the derived net import (load minus EIA-923 in-zone generation; low confidence), TWh:", "",
          "| Month | " + " | ".join(str(m) for m in range(1, 13)) + " | Year |", "|---|" + "---|" * 13,
          "| derived | " + " | ".join(f"{derived[m]:.2f}" for m in range(1, 13)) + f" | {derived.sum():.1f} |"]
    L += [f"| {k} | " + " | ".join(f"{imp[k][m]:.2f}" for m in range(1, 13)) + f" | {imp[k].sum():.1f} |" for k in imp]
    guard = {g: mae["B" + g] <= mae["hub"] + GUARD for g in "RV"}
    L += ["", "## 4. C10-4: guard on the link limit (prices given by the boundary)", "",
          f"- Hub predictor M1.1 error {mae['hub']:.2f} $/MWh; bar = {mae['hub'] + GUARD:.2f}. `BR` {mae['BR']:.2f} ({'within' if guard['R'] else 'above'} the bar), `BV` {mae['BV']:.2f} "
          f"({'within' if guard['V'] else 'above'} the bar). **C10-4 as the builder reads it: {'pass' if all(guard.values()) else 'fail'}.**",
          f"- The link is not slack most of the year: `BR` is at its import limit in {value(t['BR'], 'G10.hours_at_limit', 'import'):,.0f} weighted hours and at its export limit in "
          f"{value(t['BR'], 'G10.hours_at_limit', 'export'):,.0f}; `BV` {value(t['BV'], 'G10.hours_at_limit', 'import'):,.0f} and {value(t['BV'], 'G10.hours_at_limit', 'export'):,.0f}. "
          "In those hours the zone price is set in the zone, not by the hub.", "",
          "Given by the boundary (reported, not accuracy claims):", "",
          "| Run | Bias all hours (M1.2) | Daily spread bias (M1.5) | On-/off-peak spread error (M3.1) | Storage arbitrage error (M8.1) | Zone minus hub, $/MWh |", "|---|---|---|---|---|---|"]
    for k in ("IR", "IV", "BR", "BV", "hub"):
        x = t[k]
        basis = "0 by definition" if k == "hub" else f"{value(x, 'M1.6.model'):+.2f}"
        L.append(f"| {k} | {value(x, 'M1.2'):+.1%} | {value(x, 'M1.5'):+.0%} | {value(x, 'M3.1'):.0%} | {value(x, 'M8.1'):+.0%} | {basis} |")
    act = monthly(t["BR"], "M1.6.actual")
    L += ["", f"Zone price minus Western Hub by counted month, $/MWh (M1.6; actual over the scored hours {value(t['IR'], 'M1.6.actual'):+.2f}):", "",
          "| Month | " + " | ".join(str(m) for m in act.index) + " |", "|---|" + "---|" * len(act), "| actual | " + " | ".join(f"{v:+.2f}" for v in act) + " |"]
    L += [f"| {k} | " + " | ".join(f"{v:+.2f}" for v in monthly(t[k], "M1.6.model").reindex(act.index)) + " |" for k in ("BR", "BV")]
    L += ["", "## 5. What this table cannot separate", "",
          "- **In-zone features from price.** While the link is slack an in-zone feature (unit commitment, must-run) moves generation, not price; where the link binds, the zone price is the model's own.",
          f"- **The limit's year and kind.** F is the 2025/2026 capacity-emergency import limit used as an hourly energy limit in 2023, the same for exports (assumed); the 2023 limit is only known to be above 989 MW. "
          "F/2 and 2F are reported in section 3.",
          "- **The gas level.** Every comparison is made at `R` and at `V`; the table does not say which is right.",
          "- **Summer.** No August and little of July and September in the prices; M6.2 is judged over the nine counted months. Hub prices of the hours without a value "
          "(1,224 model hours with the two clock-change days) are estimated from the same hour and weekday class; only 1 December lies in a counted month.",
          "- **Outages, CO2, Bath County.** Not in any run here (Gate 14 runs (b), (c); carries)."]
    dest.write_text("\n".join(L) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--actual", required=True)
    ap.add_argument("--eia923", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", default=str(ROOT / "reports/scoreboard/g10"))
    ap.add_argument("--table", default=str(ROOT / "reports/gate-10-error-table.md"))
    ap.add_argument("--only", nargs="*", default=LABELS)
    ap.add_argument("--keep", nargs="*", default=[])
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (Path(a.work) / "rows").mkdir(parents=True, exist_ok=True)
    for label in a.only:
        runs = runs_done(a)
        runs[label] = one(label, a)
        (out / "runs.json").write_text(json.dumps([runs[k] for k in LABELS if k in runs], indent=1) + "\n")
        print(f"G10 RUN {json.dumps(runs[label])}", flush=True)
    if all(k in runs_done(a) for k in LABELS):
        table(out, Path(a.work) / "rows", Path(a.table))
        print(f"error table -> {a.table}")


if __name__ == "__main__":
    main()
