"""Judge of Gate 14 criteria C14-1, C14-2, C14-3 (item G14-3), route B.

Written from docs/gates/gate-14.md, docs/benchmarks.md 8.1 and docs/formulation.md 7.1.10 C2, not from the builder's scripts:
every number is recomputed here from the run directory, the actual files and EIA-923, then compared with the builder's rows.
Verdict of a criterion: FAIL if any judged check fails, else INCOMPLETE if any is NOT JUDGED, else PASS. Exit code 0 always.
Only aggregates are printed: no hourly or daily actual value leaves this script.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.optimize import linprog

if "g13_judge" not in sys.modules:      # by path: both judges are called judge.py
    _s = importlib.util.spec_from_file_location("g13_judge", Path(__file__).resolve().parents[1] / "g13" / "judge.py")
    sys.modules["g13_judge"] = importlib.util.module_from_spec(_s)
    _s.loader.exec_module(sys.modules["g13_judge"])
G = sys.modules["g13_judge"]
Row, band, at_most, at_least, equal, info, not_judged, verdict = (
    G.Row, G.band, G.at_most, G.at_least, G.equal, G.info, G.not_judged, G.verdict)

ZONES, HUBS, LOAD = "pjm_lmp_da_hr_zones_2023.csv", "pjm_lmp_da_hr_hubs_2023.csv", "pjm_load_act_hr_2023.csv"
PINS = {ZONES: "bc0a2ad2f6602b0fabb5b895ce4d69531442b4bb510506bf3df2aa83a00b6833",      # reports/drafts/gate14-sources.md, branch prep
        HUBS: "2a79138281c8cb904e7b1155b3522d85d2f85a1904e950824c8b109889620790",
        LOAD: "8a043e9d4e0ca32d567c8fa22ab39f4f49ea704f90c152b6d7b79752ccc2917e"}
CLOCK = pd.to_datetime(["2023-03-12", "2023-11-05"])                 # left out whole; also 48 of the 49 filled load hours
FILLED_1 = (pd.Timestamp("2023-11-04"), 1)                           # the 49th filled hour
LAST2 = pd.to_datetime(["2023-12-30", "2023-12-31"])                 # no model hour
INTERVAL = "DEGENERATE|INVESTMENT_MARGIN|BLACKOUT"
MIN_HOURS, COUNTED, REL, USD, ZERO = 7500, 600, 1e-3, 0.01, 1e-9
PART = 1e-6                                                          # $/MWh, energy + congestion + loss = LMP
MW, MWH, ETA = 100.0, 400.0, 0.85 ** 0.5
QS = (0.05, 0.25, 0.50, 0.75, 0.95, 0.99)
FUELS = ("coal", "gas", "nuclear", "hydro", "wind", "solar", "other")
CLASSES = ("gas_cc", "gas_ct_steam", "coal", "nuclear", "hydro", "wind", "solar")
SELF_ZERO = ("M1.1", "M1.1.usd_mwh", "M1.2", "M1.2.usd_mwh", "M1.4", "M1.4.full", "M1.5", "M3.1", "M8.1",
             *(f"M1.4.q{round(100 * q):02d}" for q in QS))
KEY = ["metric_id", "block", "period"]


# ---------------------------------------------------------------- readers
def read_actual(path: Path, columns: dict) -> pd.DataFrame:
    """date, he and the named columns of one EIA wholesale-markets file (3 title lines, then the header)."""
    d = pd.read_csv(path, skiprows=3, usecols=["Local Date", "Hour Number", *columns], thousands=",")
    d = d[d["Local Date"].notna()]
    out = pd.DataFrame({"date": pd.to_datetime(d["Local Date"]).dt.normalize(), "he": d["Hour Number"].astype(int)})
    for c, name in columns.items():
        out[name] = pd.to_numeric(d[c], errors="coerce")
    return out.reset_index(drop=True)


def load_actuals(folder: Path) -> dict:
    part = lambda x: {f"{x} LMP": "lmp", f"{x} (Energy)": "energy", f"{x} (Congestion)": "congestion", f"{x} (Loss)": "loss"}
    return {"dom": read_actual(folder / ZONES, part("Dominion Energy")), "hub": read_actual(folder / HUBS, part("Western Hub")),
            "load": read_actual(folder / LOAD, {"Dominion Energy Actual Load (MW)": "mw"})}


def model_hours(run: Path) -> pd.DataFrame:
    """date, he, price (audit midpoint), demand_mw, unserved_mw, weight of every model hour (8.1 Hours)."""
    z, p = pd.read_csv(run / "zone_hourly.csv"), pd.read_csv(run / "periods.csv")
    z = z.merge(p[["period_id", "source_start_date", "weight_blocks"]], left_on="period", right_on="period_id", validate="m:1")
    out = pd.DataFrame({"date": pd.to_datetime(z.source_start_date) + pd.to_timedelta((z.t - 1) // 24, unit="D"),
                        "he": (z.t - 1) % 24 + 1, "price": z.lmp_usd_mwh, "demand_mw": z.demand_mw,
                        "unserved_mw": z.unserved_mw, "weight": z.weight_blocks})
    if (run / "price_setter.csv").exists():
        s = pd.read_csv(run / "price_setter.csv", usecols=["period_id", "t", "zone", "flags", "price_lo", "price_hi"])
        s = z[["zone", "period", "t"]].merge(s, left_on=["zone", "period", "t"], right_on=["zone", "period_id", "t"],
                                             how="left", validate="1:1")
        on = s["flags"].fillna("").astype(str).str.contains(INTERVAL).values
        lo, hi = s.price_lo.fillna(z.lmp_usd_mwh), s.price_hi.fillna(z.lmp_usd_mwh)
        out["price"] = np.where(on, (lo + hi) / 2, z.lmp_usd_mwh)
    return out


def is_filled(date: pd.Series, he: pd.Series) -> pd.Series:
    return date.isin(CLOCK) | ((date == FILLED_1[0]) & (he == FILLED_1[1]))


def on_peak(date: pd.Series, he: pd.Series) -> pd.Series:
    return (date.dt.dayofweek < 5) & he.between(8, 23)


def scored_hours(model: pd.DataFrame, act: dict, deflator: float) -> pd.DataFrame:
    """The scored hours with model price m, actual a (and parts, hub) in 2024 $: one row per (date, he)."""
    a = act["dom"].merge(act["hub"][["date", "he", "lmp"]].rename(columns={"lmp": "hub"}), on=["date", "he"], how="left")
    a = a[a.lmp.notna() & ~is_filled(a.date, a.he) & ~a.date.isin(LAST2)]
    d = model.merge(a, on=["date", "he"], validate="1:1")
    for c in ("lmp", "hub", "congestion", "loss"):
        d[c] = d[c] / deflator
    d = d.rename(columns={"price": "m", "lmp": "a"}).sort_values(["date", "he"]).reset_index(drop=True)
    d["month"], d["block"] = d.date.dt.strftime("%Y-%m"), np.where(on_peak(d.date, d.he), "onpeak", "offpeak")
    return d


# ---------------------------------------------------------------- price metrics
def w1(m, a, top=1.0) -> float:
    """Integral over [0, top] of |Qm - Qa| for two samples of the same size and equal weights (exact: common breakpoints k/n)."""
    m, a = np.sort(np.asarray(m, float)), np.sort(np.asarray(a, float))
    assert len(m) == len(a)
    n = len(m)
    return float((np.abs(m - a) * np.clip(top * n - np.arange(n), 0, 1)).sum() / n)


def quantile(x, u) -> float:
    """inf{x: F(x) >= u}, no interpolation."""
    x = np.sort(np.asarray(x, float))
    return float(x[max(int(np.ceil(u * len(x) - 1e-9)) - 1, 0)])


def arbitrage(price: np.ndarray) -> float:
    """$ of the 100 MW / 400 MWh unit over the days in `price` (days x hours); each day alone, empty at start and end."""
    price = np.atleast_2d(np.asarray(price, float))
    h, total = price.shape[1], 0.0
    low = sp.csr_matrix(np.tril(np.ones((h, h))))
    soc = sp.hstack([low * ETA, -low / ETA]).tocsr()                 # state of charge after each hour; x = (charge, discharge)
    for p in price:
        r = linprog(np.r_[p, -p], A_ub=sp.vstack([soc[:-1], -soc[:-1]]), b_ub=np.r_[np.full(h - 1, MWH), np.zeros(h - 1)],
                    A_eq=soc[-1:], b_eq=[0.0], bounds=(0, MW), method="highs")
        assert r.status == 0, r.message
        total -= r.fun
    return total


def price_rows(d: pd.DataFrame) -> dict:
    """{(metric, block, period): (value, n_obs, unit)} of every price row of benchmarks 8.1, from the scored hours."""
    out, y, n = {}, "annual", len(d)
    hours = d.groupby("month").size()
    counted = list(hours[hours >= COUNTED].index)
    g = d.groupby(["month", "block"])[["m", "a"]].mean()
    size = d.groupby(["month", "block"]).size()
    for (mon, b), r in g.iterrows():
        for side, c in (("model", "m"), ("actual", "a")):
            out[f"M1.1.{side}", b, mon] = (r[c], size[mon, b], "usd_mwh")
    c = g[g.index.get_level_values("month").isin(counted)]
    mae = (c.m - c.a).abs().mean()
    out["M1.1", "all", y], out["M1.1.usd_mwh", "all", y] = (mae / c.a.mean(), len(c), "rel"), (mae, len(c), "usd_mwh")
    for b, x in (("onpeak", d[d.block == "onpeak"]), ("offpeak", d[d.block == "offpeak"]), ("all", d)):
        e = x.m.mean() - x.a.mean()
        out["M1.2", b, y], out["M1.2.usd_mwh", b, y] = (e / x.a.mean(), len(x), "rel"), (e, len(x), "usd_mwh")
    out["M1.2.actual_loss", "all", y] = (d.loss.mean(), n, "usd_mwh")
    out["M1.2.actual_congestion", "all", y] = (d.congestion.mean(), n, "usd_mwh")
    out["M1.6.actual", "all", y] = ((d.a - d.hub).mean(), n, "usd_mwh")
    out["M1.4", "all", y] = (w1(d.m, d.a, 0.95) / d.a.mean(), n, "rel")
    out["M1.4.full", "all", y] = (w1(d.m, d.a) / d.a.mean(), n, "rel")
    for q in QS:
        out[f"M1.4.q{round(100 * q):02d}", "all", y] = (quantile(d.m, q) - quantile(d.a, q), n, "usd_mwh")
    out["M1.4.share_above_100", "all", y] = ((d.m > 100).mean(), n, "share")
    out["M1.4.share_at_or_below_0", "all", y] = ((d.m <= 0).mean(), n, "share")
    day = d.groupby("date").agg(n=("he", "nunique"), month=("month", "first"), m_hi=("m", "max"), m_lo=("m", "min"),
                                a_hi=("a", "max"), a_lo=("a", "min"))
    day = day[day.n == 24].assign(m=lambda x: x.m_hi - x.m_lo, a=lambda x: x.a_hi - x.a_lo)
    s = day[day.month.isin(counted)].groupby("month").agg(m=("m", "mean"), a=("a", "mean"), n=("n", "size"))
    p = g.unstack("block").reindex(counted)
    t = pd.DataFrame({k: p[k, "onpeak"] - p[k, "offpeak"] for k in ("m", "a")})
    for mon in counted:
        for side, k in (("model", "m"), ("actual", "a")):
            out[f"M1.5.{side}", "all", mon] = (s.loc[mon, k], s.loc[mon, "n"], "usd_mwh")
            out[f"M3.1.{side}", "all", mon] = (t.loc[mon, k], None, "usd_mwh")
    out["M1.5", "all", y] = (s.m.sum() / s.a.sum() - 1, len(s), "rel")
    out["M1.5.r", "all", y] = (float(np.corrcoef(s.m, s.a)[0, 1]) if len(s) > 1 else np.nan, len(s), "r")
    out["M3.1", "all", y] = ((t.m - t.a).abs().mean() / t.a.mean(), len(t), "rel")
    full = d[d.date.isin(day.index)]                                 # complete days of every month, sorted by date, he
    v = {k: arbitrage(full[k].to_numpy().reshape(-1, 24)) / (1000 * MW) for k in ("m", "a")}
    out["M8.1.model", "all", y], out["M8.1.actual", "all", y] = (v["m"], len(day), "usd_kw"), (v["a"], len(day), "usd_kw")
    out["M8.1", "all", y] = (v["m"] / v["a"] - 1, len(day), "rel")
    return out


# ---------------------------------------------------------------- generation rows
def model_energy(run: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Block-weighted MWh (g, charge, discharge) per LP resource, and the same split to case resources by pool share."""
    w = pd.read_csv(run / "periods.csv").set_index("period_id").weight_blocks
    d = pd.read_csv(run / "dispatch.csv", usecols=["resource", "period", "g_mw", "charge_mw", "discharge_mw"])
    e = d.groupby(["resource", "period"])[["g_mw", "charge_mw", "discharge_mw"]].sum()
    e = e.mul(e.index.get_level_values("period").map(w), axis=0).groupby("resource").sum()
    p = run / "pool_members.csv"
    pool = pd.read_csv(p)[["pool_id", "resource_id", "share"]] if p.exists() else pd.DataFrame(columns=["pool_id", "resource_id", "share"])
    own = [r for r in e.index if r not in set(pool.pool_id)]
    pool = pd.concat([pool, pd.DataFrame({"pool_id": own, "resource_id": own, "share": 1.0})]) if len(pool) else \
        pd.DataFrame({"pool_id": own, "resource_id": own, "share": 1.0})
    pool = pool[pool.pool_id.isin(e.index)]
    split = e.loc[pool.pool_id].mul(pool.share.to_numpy(float), axis=0).set_axis(pool.resource_id.values)
    return e, split.groupby(level=0).sum()


def service_hours(start, end) -> int:
    """Hours of 2023 in the months from the in-service month to the retirement month, both included."""
    months = pd.period_range("2023-01", "2023-12", freq="M")
    lo = pd.Period(str(start)[:7], "M") if pd.notna(start) else months[0]
    hi = pd.Period(str(end)[:7], "M") if pd.notna(end) else months[-1]
    return int(sum(24 * m.days_in_month for m in months if lo <= m <= hi))


def generation_rows(res: pd.DataFrame, gen: pd.Series, page1: pd.DataFrame, plants: set, load_mwh: float) -> tuple[dict, list]:
    """M6 rows of 8.1 and the solar plants left out. `gen` = weighted MWh per case resource."""
    d = page1[G.num(page1["Plant Id"]).isin(plants)]
    a = pd.DataFrame({"plant": G.num(d["Plant Id"]).astype(int).values, "code": d["Reported Fuel Type Code"].astype(str).str.strip().values,
                      "pm": d["Reported Prime Mover"].astype(str).str.strip().values,
                      "mwh": G.num(d["Net Generation (Megawatthours)"]).fillna(0).values})
    everything = a.mwh.sum()                                         # M6.3: in-zone net generation, pumped storage included
    a = a[a.pm != "PS"]
    names = {"NG": "gas", "NUC": "nuclear", "WAT": "hydro", "WND": "wind", "SUN": "solar"}
    a["fuel"] = ["coal" if c in G.COAL else names.get(c, "other") for c in a.code]
    a["cls"] = np.where(a.fuel != "gas", a.fuel, np.where(a.pm.isin(G.CC_PM), "gas_cc", np.where(a.pm.isin(["GT", "ST"]), "gas_ct_steam", "")))
    r = res[res.type != "ST"].copy()
    sun = a[a.fuel == "solar"].groupby("plant").mwh.sum()
    solar = r[r.tech == "solar"].x_eia_plant_id.astype(int)
    out_plants = sorted(set(solar) - set(sun[sun > 0].index))
    r = r[~((r.tech == "solar") & r.x_eia_plant_id.isin(out_plants))]
    a = a[~((a.fuel == "solar") & a.plant.isin(out_plants))]
    r["mwh"] = r.resource_id.map(gen).fillna(0.0)
    r["f"] = np.where(r.type == "VRE", r.tech, r.fuel.where(r.fuel.isin(["coal", "gas", "nuclear"]), "other"))
    r["cls"] = np.select([(r.tech == "combined_cycle") & (r.fuel == "gas"), r.tech.isin(["ct_gas", "steam_gas"]),
                          r.tech.isin(CLASSES)], ["gas_cc", "gas_ct_steam", r.tech], "")
    r["cap"] = r.k0_mw * [service_hours(s, e) for s, e in zip(r.x_in_service, r.x_retired)]
    out, y = {}, "annual"
    m, act = r.groupby("f").mwh.sum(), a.groupby("fuel").mwh.sum()
    for f in FUELS:
        x, z = m.get(f, 0.0), act.get(f, 0.0)
        out["M6.1.model", f, y], out["M6.1.actual", f, y] = (x / 1e6, None, "twh"), (z / 1e6, None, "twh")
        out["M6.1", f, y] = (100 * (x / m.sum() - z / act.sum()), None, "pp")
        out["M6.1.twh", f, y] = (x / z - 1 if z else np.nan, None, "rel")
    for c in CLASSES:
        cap = r[r.cls == c].cap.sum()
        x, z = (s[s.cls == c].mwh.sum() / cap if cap else np.nan for s in (r, a))
        out["M6.2.model", c, y], out["M6.2.actual", c, y] = (x, None, "share"), (z, None, "share")
        out["M6.2", c, y] = (100 * (x - z), None, "pp")
    out["M6.3", "all", y] = ((everything - load_mwh) / 1e6, None, "twh")
    return out, out_plants


# ---------------------------------------------------------------- comparison
def agrees(theirs, mine, unit) -> bool:
    """0.1 % relative, or 0.01 $/MWh for rows in $/MWh only (a share or a ratio gets no $ allowance); 1e-9 is float noise."""
    if theirs is None or pd.isna(theirs) or pd.isna(mine):
        return theirs is not None and bool(pd.isna(theirs) and pd.isna(mine))
    return abs(theirs - mine) <= max(REL * abs(mine), USD if unit == "usd_mwh" else ZERO)


def keyed(rows: pd.DataFrame) -> pd.DataFrame:
    return rows.assign(period=rows.period.astype(str)).set_index(KEY)


def names(keys, most=12) -> str:
    keys = ["/".join(k) for k in keys]
    return ", ".join(keys[:most]) + (f" and {len(keys) - most} more" if len(keys) > most else "")


def compare(rows: pd.DataFrame, mine: dict, label: str, judged_values=lambda k: True) -> list[Row]:
    """Missing and duplicate rows, values and n_obs against the recomputation."""
    b = keyed(rows)
    missing, twice = [k for k in mine if k not in b.index], sorted(set(b.index[b.index.duplicated()]) & set(mine))
    b = b[~b.index.duplicated()]
    have = [k for k in mine if k in b.index]
    off = [k for k in have if not agrees(b.value[k], mine[k][0], mine[k][2])]
    n_off = [k for k in have if mine[k][1] is not None and b.n_obs[k] != mine[k][1]]
    gap = [abs(b.value[k] / mine[k][0] - 1) for k in have if mine[k][0] and not pd.isna(mine[k][0])]
    text = lambda ks: "; ".join(f"{'/'.join(k)}: builder {b.value[k]:.6g}, judge {mine[k][0]:.6g}" for k in ks[:12])
    out = [equal(f"{label}: expected rows missing (of {len(mine)})", len(missing), 0, names(missing)),
           equal(f"{label}: expected rows written twice", len(twice), 0, names(twice)),
           equal(f"{label}: rows that disagree with the recomputation", len([k for k in off if judged_values(k)]), 0,
                 text(off) or f"largest relative difference {max(gap, default=0):.1e}"),
           equal(f"{label}: n_obs that differs from the recomputation", len(n_off), 0, names(n_off))]
    return out[:3] if all(v[1] is None for v in mine.values()) else out


# ---------------------------------------------------------------- criteria
def judge_c1(act: dict, model: pd.DataFrame, refs: pd.Series, mask=None, shas: dict | None = None) -> list[Row]:
    out = []
    for loc, name in (("dom", "Dominion zone"), ("hub", "Western Hub")):
        x = act[loc]
        x = x[x.lmp.notna()]
        gap = (x.energy + x.congestion + x.loss - x.lmp).abs()
        out += [at_least(f"{name}: hours with a price", len(x), MIN_HOURS),
                equal(f"{name}: hours where energy + congestion + loss is not the LMP", int((~(gap <= PART)).sum()), 0,
                      f"largest gap {gap.max():.1e} $/MWh")]
    d = act["dom"].merge(model, on=["date", "he"])
    d = d[(d.date.dt.month <= 9) & d.lmp.notna() & ~d.date.isin(CLOCK)]
    note = f"nominal $, {len(d)} hours present, weights = case load, 12 March left out"
    out += [band("Dominion load-weighted mean, January-September", float(np.average(d.lmp, weights=d.demand_mw)),
                 float(refs["dom_da_lmp_load_weighted_jan_sep_2023"]), 0.03, note),
            info("Dominion simple mean, January-September", float(d.lmp.mean()),
                 f"published {refs['dom_da_lmp_simple_jan_sep_2023']}; reported only")]
    c = act["load"].merge(model, on=["date", "he"])
    c = c[(c.mw > 0) & (c.demand_mw > 0) & ~is_filled(c.date, c.he)]
    out += [band("load, energy over the common hours (MWh)", float(c.mw.sum()), float(c.demand_mw.sum()), 0.02, f"{len(c)} common hours"),
            band("load, peak over the common hours (MW)", float(c.mw.max()), float(c.demand_mw.max()), 0.03)]
    a = act["dom"][act["dom"].lmp.notna()]
    keys = set(zip(a.date, a.he))
    own = {k for k in zip(model.date, model.he) if k in keys and k[0] not in LAST2 and k[0] not in CLOCK and k != FILLED_1}
    if mask is None:
        out.append(not_judged("scored-hours mask: hours that differ", f"no --mask; the judge counts {len(own)} scored hours"))
    else:
        s = mask[mask.scored.astype(str).str.lower().isin(["true", "1"])]
        theirs = set(zip(pd.to_datetime(s.day), s.he.astype(int)))
        out.append(equal("scored-hours mask: hours that differ", len(own ^ theirs), 0, f"judge {len(own)}, builder {len(theirs)} scored hours"))
    for f, h in (shas or {}).items():
        out.append(info(f"sha256 {f}", "equals the pin" if h == PINS[f] else "DIFFERS from the pin", h))
    return out


def judge_c2(rows, self_rows, mine: dict, rows2=None, run_meta: dict | None = None) -> list[Row]:
    out = compare(rows, mine, "price rows")
    p = rows[~rows.metric_id.str.startswith("M6")]
    out += [equal("rows whose status is not baseline", int((rows.status != "baseline").sum()), 0),
            equal("price rows with n_obs blank", int(p.n_obs.isna().sum()), 0, names(p[p.n_obs.isna()][KEY].astype(str).values, 4)),
            equal("price rows whose notes do not start with the route", int((~p.notes.fillna("").str.startswith("route B")).sum()), 0)]
    if run_meta:
        out.append(equal("rows not from this run (fingerprint)", int((rows.fingerprint != run_meta["fingerprint"]).sum()), 0))
    if self_rows is None:
        out.append(not_judged("self-score", "no baseline_self.csv"))
    else:
        s, b = keyed(self_rows), keyed(rows)
        want = [k for k in mine if k[0] in SELF_ZERO]
        v = s.value.reindex(want)
        r = s.value.get(("M1.5.r", "all", "annual"), np.nan)
        pairs = [(s.value.get(k, np.nan), b.value.get((k[0].replace("model", "actual"), *k[1:]), np.nan))
                 for k in mine if k[0].endswith(".model")]
        out += [equal(f"self-score: error rows not 0 (of {len(want)})", int((~(v.abs() <= ZERO)).sum()), 0, names(v.index[~(v.abs() <= ZERO)])),
                equal("self-score: r is 1", bool(abs(r - 1) <= ZERO), True, f"r = {r:.12g}"),
                equal("self-score: model-side rows that are not the actual series", sum(not abs(x - y) <= ZERO for x, y in pairs), 0,
                      "guards against an empty self-score")]
    if rows2 is None:
        out.append(not_judged("second run: values that differ", "no --rows2"))
    else:
        x, y = keyed(rows).value, keyed(rows2).value
        same = x.index.is_unique and y.index.is_unique and set(x.index) == set(y.index)
        y = y.reindex(x.index) if same else y
        n = int((~((x == y) | (x.isna() & y.isna()))).sum()) if same else -1
        out += [equal("second run: same fingerprint", set(rows.fingerprint) == set(rows2.fingerprint), True),
                equal("second run: values that differ (exact)", n, 0, "" if same else "the two files do not hold the same rows"),
                info("second run: run ids", " / ".join(str(i)[:8] for i in (rows.run_id.iloc[0], rows2.run_id.iloc[0])))]
    return out


def setter_shares(run: Path) -> str:
    """Share of model hours (block weights) by the fuel or technology of the price setter; no reference exists."""
    s = pd.read_csv(run / "price_setter.csv", usecols=["setter_fuel", "setter_tech", "weight_hours"])
    w = s.weight_hours.groupby(s.setter_fuel.fillna(s.setter_tech).fillna("none")).sum().sort_values(ascending=False)
    return ", ".join(f"{k} {100 * v / w.sum():.1f} %" for k, v in w.items())


def judge_c3(rows, mine: dict, left_out: list, e: pd.DataFrame, model: pd.DataFrame, setters: str = "") -> list[Row]:
    out = compare(rows, mine, "generation rows", judged_values=lambda k: k[0] != "M6.3")
    load, uns = float((model.demand_mw * model.weight).sum()), float((model.unserved_mw * model.weight).sum())
    loss = float(e.charge_mw.sum() - e.discharge_mw.sum())
    res = float(e.g_mw.sum()) + uns - loss - load
    out += [at_most("energy balance residual, % of load", 100 * abs(res) / load, 0.01,
                    f"generation {e.g_mw.sum() / 1e6:.4f}, storage losses {loss / 1e6:.4f}, unserved {uns / 1e6:.4f}, load {load / 1e6:.4f} TWh"),
            info("M6.3 EIA-923 in-zone net generation minus load, TWh", mine["M6.3", "all", "annual"][0], "reported, not judged"),
            info("price-setter shares of the model", setters or None, "printed without a reference"),
            info("generation rows with n_obs blank", int(rows[rows.metric_id.str.startswith("M6")].n_obs.isna().sum()),
                 "8.1 says n_obs is filled; C14-3 sets no number on it"),
            info("solar plants left out (no EIA-923 generation)", len(left_out), ", ".join(map(str, left_out)))]
    return out


def row_table(rows: pd.DataFrame, mine: dict) -> str:
    b = keyed(rows)
    b = b[~b.index.duplicated()].value
    return "\n".join(["| row | builder | judge | n_obs | unit |", "|---|---|---|---|---|"] + [
        f"| {'/'.join(k)} | {b.get(k, np.nan):.6g} | {v:.6g} | {'-' if n is None else n} | {u} |" for k, (v, n, u) in mine.items()])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for o in ("--rows", "--run", "--case", "--raw", "--actual", "--eia923", "--out-md"):
        ap.add_argument(o, type=Path, required=True)
    for o in ("--rows2", "--mask"):
        ap.add_argument(o, type=Path)
    a = ap.parse_args(argv)
    rows = pd.read_csv(a.rows / "baseline.csv")
    self_rows = pd.read_csv(a.rows / "baseline_self.csv") if (a.rows / "baseline_self.csv").exists() else None
    rows2 = pd.read_csv(a.rows2 / "baseline.csv") if a.rows2 else None
    act, model = load_actuals(a.actual), model_hours(a.run)
    idx = pd.read_csv(a.case / "deflator.csv").set_index("year").gdp_deflator_index
    refs = pd.read_csv(a.raw / "g14" / "reference_numbers.csv").set_index("quantity").value
    zone = pd.read_csv(a.raw / "zone_map.csv")
    price = price_rows(scored_hours(model, act, idx[2023] / idx[2024]))
    e, split = model_energy(a.run)
    gen, left_out = generation_rows(pd.read_csv(a.case / "resources.csv"), split.g_mw, G.load_eia923(a.eia923)["page1"],
                                    set(zone[zone.decision == "in"].plant_id), float((model.demand_mw * model.weight).sum()))
    shas = {f: hashlib.sha256((a.actual / f).read_bytes()).hexdigest() for f in PINS}
    results = {"C14-1 (route B)": judge_c1(act, model, refs, pd.read_csv(a.mask) if a.mask else None, shas),
               "C14-2": judge_c2(rows, self_rows, price, rows2, json.loads((a.run / "run.json").read_text())),
               "C14-3": judge_c3(rows, gen, left_out, e, model, setter_shares(a.run))}
    extra = sorted({"/".join(map(str, k)) for k in keyed(rows).index} - {"/".join(k) for k in [*price, *gen]})
    line = "GATE14 JUDGE: " + " ".join(f"{c.split()[0]}={verdict(r)}" for c, r in results.items())
    text = "# Gate 14 judge (C14-1 to C14-3)\n\n" + G.tables(results)
    print(text + "\n" + line)
    a.out_md.write_text(f"{text}\n`{line}`\n\n## Expected rows\n\nRows outside the expected list: {', '.join(extra) or 'none'}.\n\n"
                        + row_table(rows, {**price, **gen}) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
