"""Judge of Gate 10 (item G10-4): criteria C10-1 to C10-4 of docs/gates/gate-10.md.

Written from the criteria file, not from the builder's scripts. Price and generation rows are recomputed with the Gate 14 judge
(scripts/g14/judge.py); the nine-month capacity factors, the boundary price, the fill rule and the link flows are recomputed here.
Exit code 1 unless all four criteria pass. Aggregates only: no hourly price, hub price or price-duration curve is printed or written.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

if "g14_judge" not in sys.modules:      # by path: all judges are called judge.py
    _s = importlib.util.spec_from_file_location("g14_judge", Path(__file__).resolve().parents[1] / "g14" / "judge.py")
    sys.modules["g14_judge"] = importlib.util.module_from_spec(_s)
    _s.loader.exec_module(sys.modules["g14_judge"])
J = sys.modules["g14_judge"]
G, Row, equal, at_most, info, verdict = J.G, J.Row, J.equal, J.at_most, J.info, J.verdict

ROOT = Path(__file__).resolve().parents[2]
CASE_ID = {"IR": "pjm_dom_2023", "IV": "pjm_dom_2023_gasv", "BR": "pjm_dom_2023_b1", "BV": "pjm_dom_2023_gasv_b1",
           "ZR": "pjm_dom_2023_b0", "ZV": "pjm_dom_2023_gasv_b0", "HR": "pjm_dom_2023_b0.5", "DR": "pjm_dom_2023_b2"}
SCALE = {"BR": 1.0, "BV": 1.0, "ZR": 0.0, "ZV": 0.0, "HR": 0.5, "DR": 2.0}          # link limit as a multiple of F
JUDGED = ("IR", "IV", "BR", "BV", "ZR", "ZV")                                       # HR and DR are reported only
LEVELS = ("R", "V")
COUNTED = (1, 2, 3, 4, 5, 6, 10, 11, 12)
REL, ABS, PRICE_TOL, FLOW_TOL, GUARD = 1e-3, 0.01, 0.01, 1e-3, 0.50
GAS_TARGET, GAS_TOL = 3.2616, 0.005                                                 # $/MMBtu nominal; 0.5 %
N_PRICE, N_GEN = 107, 50
DOM, REST, LINK, HUB, MARKET = "dom", "pjm_rest", "dom_pjm_rest", "west_hub_da", "pjm_rest_market"
Y = "annual"


# ---------------------------------------------------------------- tolerance and row comparison
def close(x, ref) -> bool:
    """0.1 % relative or 0.01 in the row's own unit; a value missing on one side only is a difference."""
    if pd.isna(x) or pd.isna(ref):
        return bool(pd.isna(x) and pd.isna(ref))
    return bool(abs(x - ref) <= max(REL * abs(ref), ABS) + 1e-12)


def values(rows: pd.DataFrame) -> dict:
    """{(metric, block, period): value} of zone dom; a key written twice is an error of the row file."""
    r = rows[rows.location == DOM]
    keys = list(zip(r.metric_id, r.block, r.period.astype(str)))
    assert len(keys) == len(set(keys)), "a row is written twice"
    return dict(zip(keys, r.value))


def compare(have: dict, want: dict, label: str, judged=True) -> list[Row]:
    """Rows of `want` missing in `have`, and rows beyond the tolerance."""
    gone = [k for k in want if k not in have]
    both = [k for k in want if k in have]
    off = [k for k in both if not close(have[k], want[k])]
    gap = {k: abs(have[k] - want[k]) for k in both if not (pd.isna(have[k]) or pd.isna(want[k]))}
    text = lambda ks: "; ".join(f"{'/'.join(k)} {have[k]:.5g} against {want[k]:.5g}" for k in sorted(ks, key=lambda k: -gap.get(k, np.inf))[:14])
    big = max(gap, key=gap.get, default=None)
    note = text(off) or (f"largest absolute difference {gap[big]:.2g} ({'/'.join(big)})" if big else "")
    out = [equal(f"{label}: rows missing (of {len(want)})", len(gone), 0, J.names(gone)),
           equal(f"{label}: rows that differ (of {len(both)})", len(off), 0, note)]
    if not want:
        out.append(equal(f"{label}: there are rows to compare", False, True))
    for r in out:
        r.judged = judged
    return out


# ---------------------------------------------------------------- run readers
def dom_hours(run: Path) -> pd.DataFrame:
    """Model hours of zone dom (audit-midpoint price) as the Gate 14 judge reads them."""
    zone, m = pd.read_csv(run / "zone_hourly.csv", usecols=["zone"]).zone, J.model_hours(run)
    assert len(m) == len(zone)
    return m[(zone == DOM).to_numpy()].reset_index(drop=True)


def dated(t: pd.DataFrame, periods: pd.DataFrame, period: str) -> pd.DataFrame:
    """`t` with the local date and hour ending of its model hour."""
    start = pd.to_datetime(t[period].map(periods.set_index("period_id").source_start_date))
    return t.assign(date=start + pd.to_timedelta((t.t - 1) // 24, unit="D"), he=(t.t - 1) % 24 + 1)


def health(run: Path, case_id: str) -> tuple[list, int]:
    """(what is not pass, hours UNEXPLAINED or without a class) from the run's checks, report, run.json and price-setter table."""
    h, meta = pd.read_csv(run / "health.csv"), json.loads((run / "run.json").read_text())
    s = pd.read_csv(run / "price_setter.csv", usecols=["primary_class", "all_classes"]).fillna("")
    n = int((s.primary_class.str.contains("UNEXPLAINED") | s.all_classes.str.contains("UNEXPLAINED") | (s.primary_class == "")).sum())
    m = re.search(r"Overall: \*\*(\w+)\*\*", (run / "health_report.md").read_text())
    own = h[h.check_id == "price_setter.unexplained"].value
    bad = list(h[h.status != "pass"].check_id) + ([] if len(h) else ["no checks"])
    bad += [] if m and m[1] == "pass" else ["health report"]
    bad += [] if meta["health"] == "pass" else ["run.json"]
    bad += [] if meta["case_id"] == case_id else [f"case {meta['case_id']}, expected {case_id}"]
    return bad, n if len(s) and len(own) == 1 and own.iloc[0] == n else -1


def health_rows(runs: dict, labels) -> list[Row]:
    out = []
    for x in labels:
        bad, n = health(runs[x], CASE_ID[x]) if x in runs else (["run missing"], None)
        out += [equal(f"{x}: health checks not pass", len(bad), 0, ", ".join(bad)), equal(f"{x}: UNEXPLAINED hours", n, 0)]
    return out


# ---------------------------------------------------------------- nine-month capacity factors (C10-3)
def monthly_energy(run: Path) -> pd.DataFrame:
    """Weighted MWh per case resource (rows) and calendar month (columns); pools split by share."""
    p = pd.read_csv(run / "periods.csv")
    d = pd.read_csv(run / "dispatch.csv", usecols=["resource", "period", "t", "g_mw"])
    d["day"] = (d.t - 1) // 24
    e = d.groupby(["resource", "period", "day"]).g_mw.sum().reset_index()
    p = p.set_index("period_id")
    e["month"] = (pd.to_datetime(e.period.map(p.source_start_date)) + pd.to_timedelta(e.day, unit="D")).dt.month
    w = e.period.map(p.weight_blocks)
    extra = e.assign(month=12, mwh=e.g_mw * (w - 1).clip(lower=0))          # 30-31 December come from the block that carries them
    e = pd.concat([e.assign(mwh=e.g_mw * w.clip(upper=1)), extra])
    e = e.pivot_table(index="resource", columns="month", values="mwh", aggfunc="sum", fill_value=0.0)
    f = run / "pool_members.csv"
    pool = pd.read_csv(f, usecols=["pool_id", "resource_id", "share"]) if f.exists() else pd.DataFrame(columns=["pool_id", "resource_id", "share"])
    pool = pool[pool.pool_id.isin(e.index)]
    own = e[~e.index.isin(pool.pool_id)]
    parts = e.loc[pool.pool_id].mul(pool.share.to_numpy(float), axis=0).set_axis(pool.resource_id.to_numpy())
    return pd.concat([own, parts]).groupby(level=0).sum()


def service_hours(start, end, months=COUNTED) -> int:
    """Hours of the counted months of 2023 from the in-service month to the retirement month, both included."""
    lo = str(start)[:7] if pd.notna(start) else "0000"
    hi = str(end)[:7] if pd.notna(end) else "9999"
    return sum(24 * pd.Period(f"2023-{m:02d}", "M").days_in_month for m in months if lo <= f"2023-{m:02d}" <= hi)


def capacity_factors(res: pd.DataFrame, energy: pd.DataFrame, page1: pd.DataFrame, plants: set, left_out: list, months=COUNTED) -> pd.DataFrame:
    """Model and actual capacity factor and error in pp by class over `months`. `left_out` = solar plants the Gate 14 rows leave out."""
    a = page1[G.num(page1["Plant Id"]).isin(plants) & (page1["Reported Prime Mover"].astype(str).str.strip() != "PS")]
    code, pm = a["Reported Fuel Type Code"].astype(str).str.strip(), a["Reported Prime Mover"].astype(str).str.strip()
    cls = pd.Series("", index=a.index)
    cls[code.isin(G.COAL)] = "coal"
    for c, name in (("NUC", "nuclear"), ("WAT", "hydro"), ("WND", "wind"), ("SUN", "solar")):
        cls[code == c] = name
    cls[(code == "NG") & pm.isin(G.CC_PM)] = "gas_cc"
    cls[(code == "NG") & pm.isin(["GT", "ST"])] = "gas_ct_steam"
    cls[(cls == "solar") & G.num(a["Plant Id"]).isin(left_out)] = ""
    actual = sum(G.num(a[f"Netgen {G.MONTHS[m - 1]}"]).fillna(0) for m in months).groupby(cls).sum()
    r = res[(res.type != "ST") & ~((res.tech == "solar") & res.x_eia_plant_id.isin(left_out))]
    rc = pd.Series("", index=r.index)
    rc[(r.tech == "combined_cycle") & (r.fuel == "gas")] = "gas_cc"
    rc[r.tech.isin(["ct_gas", "steam_gas"])] = "gas_ct_steam"
    for c in ("coal", "nuclear", "hydro", "wind", "solar"):
        rc[r.tech == c] = c
    e = energy.reindex(columns=list(months), fill_value=0.0).sum(axis=1)
    model = r.resource_id.map(e).fillna(0.0).groupby(rc).sum()
    potential = (r.k0_mw * [service_hours(s, x, months) for s, x in zip(r.x_in_service, r.x_retired)]).groupby(rc).sum()
    out = pd.DataFrame({"model": model / potential, "actual": actual / potential}).reindex(J.CLASSES)
    return out.assign(error=100 * (out.model - out.actual))


def mean_abs(error: pd.Series) -> float:
    """Simple mean over the seven classes; NaN when one is missing."""
    return float(error.reindex(J.CLASSES).abs().mean(skipna=False))


def who_runs(island: pd.Series, boundary: pd.Series, level: str, judged=True) -> list[Row]:
    """The two bars of C10-3 at one gas level, from capacity-factor errors in pp by class."""
    i, b = abs(island["gas_cc"]), abs(boundary["gas_cc"])
    mi, mb = mean_abs(island), mean_abs(boundary)
    out = [at_most(f"{level}: |combined-cycle error| of the boundary run, pp", float(b), float(i / 2), f"half of the island's {i:.3f}", fmt="≤ {:.3f}"),
           Row(f"{level}: mean absolute M6.2 error of the boundary run, pp", mb, mi, f"{mb - mi:+.3f}", "< island", "PASS" if mb < mi else "FAIL")]
    for r in out:
        r.judged = judged
    return out


# ---------------------------------------------------------------- boundary (C10-2)
def fill_hub(hub: pd.DataFrame, pooled=False) -> pd.DataFrame:
    """Every hour of 2023 (date, he) with max(0, price), nominal, and `filled`: a missing hour takes the mean of present hours with the
    same hour of day and weekday class (weekday, weekend) in its calendar month, else the mean of July and September. The criteria file does not say
    whether that is the mean of the two monthly means or of their hours (`pooled`); it matters in August only, which is not counted."""
    d = pd.date_range("2023-01-01", "2023-12-31")
    g = pd.DataFrame({"date": np.repeat(d, 24), "he": np.tile(np.arange(1, 25), len(d))}).merge(hub[["date", "he", "lmp"]], on=["date", "he"], how="left")
    g["price"], g["filled"] = g.lmp.clip(lower=0), g.lmp.isna()
    month, weekend = g.date.dt.month, g.date.dt.dayofweek >= 5
    same = g.price.groupby([month, weekend, g.he]).transform("mean")
    js = g[month.isin([7, 9])]
    js = js.groupby([js.date.dt.dayofweek >= 5, "he"] if pooled else [js.date.dt.dayofweek >= 5, "he", js.date.dt.month.rename("month")]).price.mean()
    js = js if pooled else js.groupby(level=[0, 1]).mean()
    other = pd.Series(js.reindex(pd.MultiIndex.from_arrays([weekend, g.he])).to_numpy(), index=g.index)
    g["price"] = g.price.fillna(same).fillna(other)
    return g[["date", "he", "price", "filled"]]


def rest_price(run: Path, hub: pd.DataFrame, deflator: float) -> tuple[float, int, int]:
    """(largest |price of pjm_rest - max(0, hub price) x deflator|, hours compared, hub hours without a model hour); clock-change days
    and the two days without a model hour are left out. `deflator` = price level 2023 over 2024."""
    z = pd.read_csv(run / "zone_hourly.csv", usecols=["zone", "period", "t", "lmp_usd_mwh"])
    z = dated(z[z.zone == REST], pd.read_csv(run / "periods.csv"), "period")
    h = hub[hub.lmp.notna() & ~hub.date.isin(J.CLOCK) & ~hub.date.isin(J.LAST2)]
    m = h.merge(z, on=["date", "he"], how="left", validate="1:1")
    gap = (m.lmp_usd_mwh - m.lmp.clip(lower=0) / deflator).abs()
    return float(gap.max()), int(gap.notna().sum()), int(gap.isna().sum())


def fill_gap(case: Path, hub: pd.DataFrame, pooled=False) -> tuple[float, int]:
    """(largest |table - fill rule| in nominal $/MWh, hours) over the model hours without a hub price, clock-change days left out."""
    f = pd.read_csv(case / "fuel_prices.csv")
    f = dated(f[f.fuel_hub == HUB], pd.read_csv(case / "periods.csv"), "period_id")
    want = fill_hub(hub, pooled)
    m = want[want.filled & ~want.date.isin(J.CLOCK) & ~want.date.isin(J.LAST2)].merge(f, on=["date", "he"], how="left")
    gap = (m.price_usd_mmbtu - m.price).abs()
    return (float(gap.max()) if gap.notna().all() else np.inf), len(m)


def link_flows(run: Path) -> pd.DataFrame:
    f = pd.read_csv(run / "flows.csv", usecols=["link", "period", "t", "flow_mw"])
    p = pd.read_csv(run / "periods.csv")
    f = dated(f[f.link == LINK], p, "period")
    return f.assign(weight=f.period.map(p.set_index("period_id").weight_blocks))


def flow_row(flow: pd.Series, limit: float, hours: int, label: str, judged=True) -> Row:
    """|flow| <= limit + 0.001 MW in every hour; a missing hour fails."""
    top = float(flow.abs().max()) if len(flow) == hours and flow.notna().all() else np.nan
    r = at_most(f"{label}: largest |link flow|, MW", top, limit + FLOW_TOL, f"{len(flow)} hours of {hours}")
    r.judged = judged
    return r


def blanks(t: pd.DataFrame) -> int:
    """Blank provenance cells (five columns); a missing column counts once per row, an empty table counts as one."""
    return sum(int(G.blank(t[c]).sum()) if c in t.columns else len(t) for c in G.P5) + (len(t) == 0)


def boundary_rows(folder: Path) -> dict:
    """{file: its boundary rows} of a built case."""
    r = lambda f: pd.read_csv(folder / f)
    pick = lambda t, c, v: t[t[c] == v]
    return {"links.csv": pick(r("links.csv"), "link_id", LINK), "zones.csv": pick(r("zones.csv"), "zone_id", REST),
            "resources.csv": pick(r("resources.csv"), "resource_id", MARKET), "load_meta.csv": pick(r("load_meta.csv"), "zone", REST),
            "fuel_prices_meta.csv": pick(r("fuel_prices_meta.csv"), "fuel_hub", HUB)}


def src_row(path: Path | None) -> Row:
    text = path.read_text().strip() if path and path.exists() else None
    return equal("lines of git diff of src/capex against Gate 14", None if text is None else len(text.splitlines()), 0, "" if text is not None else "file missing")


# ---------------------------------------------------------------- gas level (C10-1)
def gas_rows(case: Path) -> list[Row]:
    """The V series: 2023 mean of the daily table, the hourly table equal to it, provenance of its row."""
    daily = pd.read_csv(case / "fuel_prices_daily.csv", parse_dates=["date"])
    daily = daily[(daily.fuel_hub == "dom_gas") & (daily.date.dt.year == 2023)]
    f = pd.read_csv(case / "fuel_prices.csv")
    f = dated(f[f.fuel_hub == "dom_gas"], pd.read_csv(case / "periods.csv"), "period_id")
    off = int((~((f.price_usd_mmbtu - f.date.map(daily.set_index("date").price_usd_mmbtu)).abs() <= 1e-3)).sum()) if daily.date.is_unique else -1
    meta = pd.read_csv(case / "fuel_prices_meta.csv")
    return [equal("gas V: days in the daily series", int(daily.price_usd_mmbtu.notna().sum()), 365),
            Row("gas V: day-weighted 2023 mean, $/MMBtu nominal", round(float(daily.price_usd_mmbtu.mean()), 4), GAS_TARGET,
                f"{daily.price_usd_mmbtu.mean() / GAS_TARGET - 1:+.3%}", "±0.5 %",
                "PASS" if abs(daily.price_usd_mmbtu.mean() / GAS_TARGET - 1) <= GAS_TOL + 1e-12 else "FAIL"),
            equal("gas V: model hours whose price is not the daily series", off if len(f) else -1, 0, f"{len(f)} hours"),
            equal("gas V: blank provenance cells", blanks(meta[meta.fuel_hub == "dom_gas"]), 0)]


# ---------------------------------------------------------------- guard (C10-4)
def guard_row(m11: float, hub: float, level: str) -> Row:
    return at_most(f"{level}: M1.1 error of the boundary run, $/MWh", float(m11), float(hub + GUARD), f"hub predictor {hub:.3f} + {GUARD:.2f}", fmt="≤ {:.3f}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for o in ("--work", "--rows", "--case", "--raw", "--actual", "--eia923", "--src-diff", "--out-md"):
        ap.add_argument(o, type=Path, required=True)
    ap.add_argument("--baseline", type=Path, default=ROOT / "reports/scoreboard/g14/baseline.csv")
    a = ap.parse_args(argv)
    runs = {x: a.work / f"run_{x}" for x in CASE_ID if (a.work / f"run_{x}" / "run.json").exists()}
    rows = {x: values(pd.read_csv(a.rows / f"{x}.csv")) for x in (*CASE_ID, "hub") if (a.rows / f"{x}.csv").exists()}
    gone = [x for x in JUDGED if x not in runs or x not in rows] + ([] if "hub" in rows else ["hub"])
    if gone:
        print(f"GATE10 JUDGE: runs or rows missing: {', '.join(gone)}\nC10-1 FAIL\nC10-2 FAIL\nC10-3 FAIL\nC10-4 FAIL")
        a.out_md.write_text(f"# Gate 10 judge\n\nFAIL: runs or rows missing: {', '.join(gone)}\n")
        return 1
    idx = pd.read_csv(a.case / "deflator.csv").set_index("year").gdp_deflator_index
    deflator, act = idx[2023] / idx[2024], J.load_actuals(a.actual)
    zone, page1, res = pd.read_csv(a.raw / "zone_map.csv"), G.load_eia923(a.eia923)["page1"], pd.read_csv(a.case / "resources.csv")
    plants = set(zone[zone.decision == "in"].plant_id)
    base = values(pd.read_csv(a.baseline))
    F = float(pd.read_csv(a.raw / "g10" / "boundary_links.csv").ntc_fwd_mw.iloc[0])

    # own recomputation of every run
    price, gen, cf, flow, hours, strange = {}, {}, {}, {}, {}, {}
    for x, run in runs.items():
        m = dom_hours(run)
        hours[x], energy = len(m), monthly_energy(run)
        strange[x] = sorted(set(energy.index) - set(res.resource_id) - {MARKET})
        rowsg, left_out = J.generation_rows(res, energy.sum(axis=1), page1, plants, float((m.demand_mw * m.weight).sum()))
        gen[x] = {k: v[0] for k, v in rowsg.items()}
        price[x] = {k: v[0] for k, v in J.price_rows(J.scored_hours(m, act, deflator)).items()}
        cf[x] = capacity_factors(res, energy, page1, plants, left_out)
        if x in SCALE:
            flow[x] = link_flows(run)
        if x == "IR":
            h = m.drop(columns="price").merge(act["hub"][["date", "he", "lmp"]], on=["date", "he"], how="left")
            price["hub"] = {k: v[0] for k, v in J.price_rows(J.scored_hours(h.assign(price=h.lmp / deflator).drop(columns="lmp"), act, deflator)).items()}
    err = {x: cf[x].error for x in cf}
    nine = lambda x: {k: v for k, v in rows[x].items() if k[0] == "M6.2.nine" and k[1] in J.CLASSES}

    # C10-1
    c1 = gas_rows(a.work / "cases" / CASE_ID["IV"]) + health_rows(runs, ("IR", "IV"))
    want = {**price["IR"], **gen["IR"]}                              # the judged rows are those the Gate 14 judge recomputes
    c1.append(equal("Gate 14 judged rows in the baseline (price, generation)", tuple(sum(k in base for k in t["IR"]) for t in (price, gen)), (N_PRICE, N_GEN),
                    "also in the file, compared but not judged in Gate 14: " + (J.names([k for k in base if k not in want]) or "none")))
    c1 += [equal(f"{x}: Gate 14 judged rows missing or blank", sum(pd.isna(rows[x].get(k, np.nan)) and not pd.isna(v) for k, v in want.items()), 0) for x in ("IR", "IV")]
    c1 += compare(rows["IR"], base, "IR against the Gate 14 baseline")
    c1 += [r for x in ("IR", "IV") for r in compare(rows[x], {**price[x], **gen[x]}, f"{x} against the judge", judged=False)]

    # C10-2
    c2 = health_rows(runs, ("BR", "BV"))
    for x in [x for x in SCALE if x in runs]:
        gap, n, lost = rest_price(runs[x], act["hub"], deflator)
        two = [at_most(f"{x}: largest |pjm_rest price - max(0, hub) x deflator|, $/MWh", gap, PRICE_TOL, f"{n} hours"),
               equal(f"{x}: hub hours without a model hour", lost if n else -1, 0), flow_row(flow[x].flow_mw, SCALE[x] * F, hours[x], x)]
        built = boundary_rows(a.work / "cases" / CASE_ID[x])
        two.append(equal(f"{x}: blank provenance cells of the built boundary rows", sum(map(blanks, built.values())), 0, ", ".join(built)))
        link = built["links.csv"]
        two.append(equal(f"{x}: link limits are {SCALE[x]:g} F both ways", [float(v) for v in link[["ntc_fwd_mw", "ntc_rev_mw"]].to_numpy().ravel()], [SCALE[x] * F] * 2))
        two += [] if x in ("BR", "BV") else health_rows(runs, (x,))
        for r in two:
            r.judged = x in JUDGED
        c2 += two
    for x in ("BR", "BV"):
        (gap, n), (other, _) = (fill_gap(a.work / "cases" / CASE_ID[x], act["hub"], pooled) for pooled in (False, True))
        c2.append(at_most(f"{x}: fill rule, largest difference in hours without a hub price, $/MWh nominal", min(gap, other), PRICE_TOL,
                          f"{n} hours; August as the mean of the July and September means: {gap:.3f}, as the mean of their hours: {other:.3f}"))
    for g in LEVELS:
        want = {k: v for k, v in rows[f"I{g}"].items() if k in base or k[0].startswith("M6.2.nine")}
        c2 += compare(rows[f"Z{g}"], want, f"Z{g} (link limit 0) against I{g}")
    raw = {p.name: pd.read_csv(p) for p in (a.raw / "g10" / f"boundary_{f}.csv" for f in ("links", "zones", "load", "resources", "fuel"))}
    c2 += [equal("blank provenance cells of the committed boundary rows", sum(map(blanks, raw.values())), 0, ", ".join(raw)), src_row(a.src_diff)]

    # C10-3
    c3 = [r for g in LEVELS for r in who_runs(err[f"I{g}"], err[f"B{g}"], f"gas {g}")]
    for x in runs:
        want = {("M6.2.nine", c, Y): v for c, v in err[x].items()}
        have = {("M6.2.nine", k[1], Y): v for k, v in nine(x).items()}
        c3 += compare(have, want, f"{x}: builder's M6.2.nine against the judge", judged=x in ("IR", "IV", "BR", "BV"))
        c3.append(equal(f"{x}: dispatched resources unknown to the zone", len(strange[x]), 0, ", ".join(strange[x][:5])))
    passed = verdict(who_runs(err["IR"], err["BR"], ""))
    for x, name in (("HR", "F/2"), ("DR", "2F")):
        if x in runs:
            c3 += who_runs(err["IR"], err[x], f"gas R at {name} (reported)", judged=False)
            c3.append(info(f"gas-R verdict flips at {name}", verdict(who_runs(err["IR"], err[x], "")) != passed))
    for x, f in flow.items():
        lim, w = SCALE[x] * F, f.weight
        at = [int((s * f.flow_mw >= lim - FLOW_TOL).sum()) if lim else 0 for s in (1, -1)]
        c3.append(info(f"{x}: net import, TWh", float((f.flow_mw * w).sum() / 1e6), f"model hours at the import limit {at[0]}, at the export limit {at[1]}, of {len(f)}"))

    # C10-4
    m11 = {x: p["M1.1.usd_mwh", "all", Y] for x, p in price.items()}
    c4 = [equal("counted month-blocks of the hub predictor", len({k[1:] for k in price["hub"] if k[0] == "M1.5.model"}) * 2, 18)]
    c4 += [guard_row(m11[f"B{g}"], m11["hub"], f"gas {g}") for g in LEVELS]
    c4 += compare(rows["hub"], price["hub"], "hub predictor, price rows against the judge")
    c4 += [r for x in ("BR", "BV") for r in compare(rows[x], {**price[x], **gen[x]}, f"{x}, price and generation rows against the judge")]
    c4 += [info(f"M1.1 error of {x}, $/MWh", float(v)) for x, v in m11.items() if x not in ("BR", "BV", "hub")]

    out = {"C10-1": c1, "C10-2": c2, "C10-3": c3, "C10-4": c4}
    for c, rs in out.items():
        for r in rs:
            state = r.status if r.judged or r.status == "INFO" else f"{r.status} (not the verdict)"
            print(f"{c} {state}: {r.quantity} = {G.fmt(r.value)} {r.band} {r.note}".rstrip())
    head = ["| run | combined-cycle error, pp | mean abs M6.2, pp | M1.1 error, $/MWh |", "|---|---|---|---|"]
    head += [f"| {x} | {err[x]['gas_cc']:+.3f} | {mean_abs(err[x]):.3f} | {m11[x]:.3f} |" for x in runs] + [f"| hub | - | - | {m11['hub']:.3f} |"]
    head += ["", "| nine-month M6.2 error, pp | " + " | ".join(runs) + " |", "|---" * (len(runs) + 1) + "|"]
    head += [f"| {c} | " + " | ".join(f"{err[x][c]:+.3f}" for x in runs) + " |" for c in J.CLASSES]
    lines = [f"{c} {'PASS' if verdict(rs) == 'PASS' else 'FAIL'}" for c, rs in out.items()]
    a.out_md.write_text("# Gate 10 judge (C10-1 to C10-4)\n\n" + "\n".join(f"- {x}" for x in lines) + "\n\n" + "\n".join(head) + "\n\n" + G.tables(out) + "\n")
    print("\n".join(head + lines))
    return 0 if all(x.endswith("PASS") for x in lines) else 1


if __name__ == "__main__":
    sys.exit(main())
