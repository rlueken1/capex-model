"""Hook 18, `ts` family of a multi-year solve (formulation 7.0.12 item 5): the hook-13 checks per model year against the
year source data, `ts.data_copy` of the hourly table on shared periods, `my.ts_year`, and (7.0.17 items 5-6) the fit of
the shared periods to every year (`ts_fit_by_year.csv`, `ts.fit_year`). Under `my.ts = per_year` (carry trace B-2,
gate-9.md 7) `ts.data_copy` also re-derives every s_{q,y} and `my.ts_year` the whole period selection of every year.

The year source data, the load factor s_{z,y} and the peak blocks are rebuilt here from the case tables; nothing is taken
from the transform (`multiyear.periods`, the load sampling of `ts.profiles`) that the checks judge. The per-year fit applies
the 7.1.8 metrics of `ts.fit.fit_report` to those data and to the period data of the LP."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from ..audit import ts as audit_ts
from ..audit import ts_select
from ..audit.solved import Solved
from ..data import Case, days_in_year
from ..ts import shoulder as shoulder_mod
from ..ts.fit import RAMP_SERIES, fit_report
from ..ts.plan import Plan
from ..ts.profiles import PeriodData, copy_blocks
from ..ts.source import DAY_H, Source, read_fleet, read_source
from .config import HOURLY_BY_YEAR

SNAP = 1e-12
PEAK_RULES = ("peak_load", "peak_net_load")
PEAK_ERR_LIMIT = 0.03           # system net load `peak_err`, judged by `ts.fit_year` only (7.0.17 item 6)


def _of_year(case: Case, table: str, key: str, column: str, year: int) -> pd.Series:
    df = case.tables[table]
    return df[df["year"] == year].set_index(key)[column]


def _year_load(case: Case, year: int) -> pd.DataFrame:
    """D_{z,y,j,h}: the hourly table of the year, or lambda_{z,y} times `load.csv`."""
    if HOURLY_BY_YEAR in case.tables:
        hourly = case.tables[HOURLY_BY_YEAR]
        return hourly.loc[hourly["year"] == year, ["zone", "period_id", "t", "demand_mw"]].reset_index(drop=True)
    load = case.tables["load"]
    return load.assign(demand_mw=load["demand_mw"] * load["zone"].map(_of_year(case, "load_by_year", "zone", "load_factor", year)))


def year_source(case: Case, year: int) -> dict[str, pd.DataFrame]:
    """The year source data of 7.0.12 item 1 from the case tables: load, fuel gamma_{f,y} phi and the fleet K0_{r,y}."""
    out = {**case.tables, "load": _year_load(case, year)}
    if "fuel_prices" in out:
        fuel = out["fuel_prices"]
        gamma = fuel["fuel_hub"].map(_of_year(case, "fuel_by_year", "fuel_hub", "price_factor", year))
        out["fuel_prices"] = fuel.assign(price_usd_mmbtu=fuel["price_usd_mmbtu"] * gamma)
    res = out["resources"]
    out["resources"] = res.assign(k0_mw=res["resource_id"].map(_of_year(case, "existing_by_year", "resource_id", "k0_mw", year)))
    return out


def _shortest_year_first(frames: list[pd.DataFrame]) -> list[pd.DataFrame]:
    """`ts.shoulder_short` names the shortest year (7.0.16 item 9). The per-year merge takes the largest value, so the
    value of every year above the smallest k_eff is blanked (blanks sort last, ties keep the earliest year)."""
    least = min((v for f in frames for v in f.loc[f["check_id"] == shoulder_mod.SHORT, "value"]), default=None)
    return [f.assign(value=f["value"].mask((f["check_id"] == shoulder_mod.SHORT) & (f["value"] > least)))
            if least is not None else f for f in frames]


def _year_factors(case: Case, k: int) -> dict[str, np.ndarray]:
    """s_{q,y} of every rescaled series of year k (7.1.6) from the year source data on the year's periods, with the
    audit's own factor; keyed like `ts_rescale.series`."""
    year_case = case.my.cases[k]
    rec = year_case.ts
    src = read_source(year_source(case, case.my.cfg.years[k]), days_in_year(case.model_year), list(case.zones))
    fleet = read_fleet(case.tables)
    pre = copy_blocks(src, rec.rep_block)
    vre = [src.avail_ids.index(r) for r in fleet.vre_ids]
    families = {"load": (src.zones, src.demand.sum(axis=1), pre.demand),
                "vre": (fleet.vre_ids, src.avail[vre].sum(axis=1), pre.avail[vre]),
                "fuel": (src.hubs, DAY_H * src.daily(src.phi).sum(axis=1), pre.phi)}
    forced = (rec.periods["rep_kind"] == "forced").to_numpy()
    return {f"{name}:{key}": s for name, (keys, total, data) in families.items() if rec.config.rescale_on(name) and len(keys)
            for key, s in zip(keys, _own_factor(total, data, year_case.w, forced))}


def _with_factor_check(rows: list[dict], case: Case, k: int) -> list[dict]:
    """`ts.data_copy` of year k also fails when a written s_{q,y} is not the re-derived one; a passing row is unchanged."""
    want = _year_factors(case, k)
    written = case.my.cases[k].ts.rescale.set_index("series")["s_q"].reindex(list(want)).to_numpy(float)
    off = audit_ts._worst(np.nan_to_num(written, nan=np.inf), np.array(list(want.values()))) if want else 0.0
    if off <= audit_ts.TOL_COPY:
        return rows
    return [audit_ts._hard(r["check_id"], max(r["value"], off), audit_ts.TOL_COPY,
                           f"{r['detail']}; s_(q,y) vs re-derived {off:.3g}") if r["check_id"] == "ts.data_copy" else r
            for r in rows]


def year_checks(sv: Solved) -> list[pd.DataFrame]:
    """`my.ts = per_year`: the hook-13 checks of every model year, each against its own year source data."""
    case = sv.case
    return _shortest_year_first([
        pd.DataFrame(_with_factor_check(audit_ts.ts_checks(Solved(replace(yc.unpooled, tables=year_source(case, y)), sv.lp, sv.sol)),
                                        case, k))
        for k, (y, yc) in enumerate(zip(case.my.cfg.years, case.my.cases))])


def _load_source(case: Case, year: int) -> Source:
    tables = {"periods": case.tables["periods"], "load": _year_load(case, year)}
    return read_source(tables, days_in_year(case.model_year), list(case.zones))


def _own_factor(total: np.ndarray, pre: np.ndarray, w: np.ndarray, forced: np.ndarray) -> np.ndarray:
    """s_{z,y} = (T - F) / C of 7.1.6 on the shared periods, with the C = 0 and snap rules."""
    part = pre.sum(axis=2) * w
    c, f = part[:, ~forced].sum(axis=1), part[:, forced].sum(axis=1)
    s = np.divide(total - f, c, out=np.ones(len(c)), where=c != 0)
    return np.where(np.abs(s - 1.0) <= SNAP, 1.0, s)


def _hourly_copy(case: Case, k: int) -> float:
    """Year k on shared periods with the hourly table: demand vs the year's table on the representative blocks times the
    audit's s_{z,y} (non-forced periods), and the `ts_rescale` rows of the year vs that factor."""
    rec, year_case = case.ts, case.my.cases[k]
    src = _load_source(case, case.my.cfg.years[k])
    want = src.blocks(src.demand)[0][:, rec.rep_block].copy()
    forced = (rec.periods["rep_kind"] == "forced").to_numpy()
    s = np.ones(len(case.zones))
    if rec.config.clustered and rec.config.rescale_on("load"):
        s = _own_factor(src.demand.sum(axis=1), want, case.w, forced)
        written = year_case.ts.rescale.set_index("series")["s_q"].reindex([f"load:{z}" for z in case.zones]).to_numpy(float)
        want[:, ~forced] *= s[:, None, None]
        return max(audit_ts._worst(year_case.demand, want), audit_ts._worst(written, s))
    return audit_ts._worst(year_case.demand, want)


@dataclass(frozen=True)
class FitByYear:
    table: pd.DataFrame              # ts_fit_by_year.csv: year, series, metric, value
    scale: pd.DataFrame              # the same columns: s_{z,y} - 1 per zone and year (judged, not written)


def _block_periods(case: Case) -> Plan:
    """The shared representative blocks and the period of every block, from the record and `block_map`."""
    index = {p: i for i, p in enumerate(case.periods)}
    rep = case.block_map.sort_values("block_j")["period_id"].map(index).to_numpy(int)
    return Plan(case.ts.rep_block, ("",) * len(index), rep, (), ())


def _year_fit(case: Case, k: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(fit rows, s_{z,y} - 1 rows) of year k: actual = the year source data, model = the period data of the year's LP
    on the shared periods; fuel in base-year dollars on both sides."""
    year, year_case, rec = case.my.cfg.years[k], case.my.cases[k], case.ts
    tables = year_source(case, year)
    src = read_source(tables, days_in_year(case.model_year), list(case.zones))
    src = replace(src, phi=src.phi * audit_ts.fuel_factors(case, src.hubs)[:, None])
    pre = copy_blocks(src, rec.rep_block)
    gen_rows = [list(year_case.unpooled.gen.ids).index(r) for r in src.avail_ids]
    phi = np.array([year_case.phi[h] for h in src.hubs]).reshape(pre.phi.shape)
    post = PeriodData(year_case.demand, year_case.unpooled.gen.avail[gen_rows], phi)
    hours = rec.config.shoulder_hours if rec.config.shoulder_k > 0 else None
    table = fit_report(src, read_fleet(tables), _block_periods(case), case.w, pre, post, hours)
    forced = (rec.periods["rep_kind"] == "forced").to_numpy()
    s = _own_factor(src.demand.sum(axis=1), pre.demand, case.w, forced) if rec.config.rescale_on("load") \
        else np.ones(len(case.zones))
    scale = pd.DataFrame({"series": [f"load:{z}" for z in case.zones], "metric": "s_q - 1", "value": s - 1.0})
    return table.assign(year=year)[["year", *table.columns]], scale.assign(year=year)[["year", *scale.columns]]


def fit_by_year(case: Case) -> FitByYear | None:
    """The per-year fit, or None unless `my.ts = shared`, `load_hourly_by_year` is listed and `ts.mode = clustered`."""
    if case.my.cfg.per_year or HOURLY_BY_YEAR not in case.tables or case.ts is None or case.ts.fit is None:
        return None
    tables, scales = zip(*(_year_fit(case, k) for k in range(len(case.my.cfg.years))))
    return FitByYear(pd.concat(tables, ignore_index=True), pd.concat(scales, ignore_index=True))


def _limits(rows: pd.DataFrame) -> pd.Series:
    """Limit of every judged row (NaN: not judged): the `ts.fit` limits and the system net load `peak_err` limit."""
    system = rows["series"] == RAMP_SERIES
    limit = rows["metric"].map({"energy_err_pre": audit_ts.FIT_LIMITS["energy_err_pre"],
                                "corr_max_abs": audit_ts.FIT_LIMITS["corr_max_abs"], "s_q - 1": audit_ts.FIT_SCALE})
    limit = limit.mask(system & (rows["metric"] == "dc_w1_rel"), audit_ts.FIT_LIMITS["dc_w1_rel"])
    return limit.mask(system & (rows["metric"] == "peak_err"), PEAK_ERR_LIMIT)


def fit_year_check(fit: FitByYear) -> dict:
    """`ts.fit_year` (warn only): the largest |statistic| / limit over years; the detail names where it occurs."""
    rows = pd.concat([fit.table, fit.scale], ignore_index=True)
    rows = rows.assign(limit=_limits(rows))
    ratio = (rows["value"].abs() / rows["limit"]).dropna()
    top, value = rows.loc[ratio.idxmax()], float(ratio.max())
    detail = (f"worst year {top['year']}: {top['series']} {top['metric']} {top['value']:.3g}, "
              f"limit {top['limit']:g}")
    return {"check_id": "ts.fit_year", "family": "ts", "status": "warn" if value > 1 else "pass", "value": value,
            "tolerance": 1.0, "detail": detail}


def shared_checks(sv: Solved, fit: FitByYear | None) -> list[dict]:
    """Shared periods: the hook-13 checks of the case; with `load_hourly_by_year`, `ts.data_copy` also holds every
    year's demand copy (the worst year is named), and `ts.fit_year` judges the per-year fit `fit`."""
    case = sv.case
    rows = audit_ts.ts_checks(Solved(case, sv.lp, sv.sol))
    if HOURLY_BY_YEAR not in case.tables:
        return rows
    years = case.my.cfg.years
    values = [_hourly_copy(case, k) for k in range(len(years))]
    worst = int(np.argmax(values))
    base = next(r for r in rows if r["check_id"] == "ts.data_copy")
    detail = f"{base['detail']}; {HOURLY_BY_YEAR} demand and s_(z,y) {values[worst]:.3g}, worst year {years[worst]}"
    merged = audit_ts._hard("ts.data_copy", max(base["value"], values[worst]), audit_ts.TOL_COPY, detail)
    rows = [merged if r is base else r for r in rows]
    return rows if fit is None else [*rows, fit_year_check(fit)]


def _forced(case: Case, periods: pd.DataFrame) -> dict[int, set[str]]:
    """0-based source block -> forced reasons, read from the rows of `periods_by_year` (block from `source_start_date`)."""
    first = dt.date(case.model_year, 1, 1)
    reasons = periods["forced_reason"].fillna("").astype(str)
    return {(dt.date.fromisoformat(str(d)) - first).days // 3: set(r.split("|")) for d, r in
            zip(periods["source_start_date"], reasons) if r}


def _net_load(case: Case, year: int, load: np.ndarray, avail: Source) -> np.ndarray:
    """System net load (J, 72): load less the VRE output of the year's exogenous fleet K0_{r,y}."""
    res = case.tables["resources"]
    vre = [r for r in res.loc[res["type"] == "VRE", "resource_id"] if r in avail.avail_ids]
    k0 = _of_year(case, "existing_by_year", "resource_id", "k0_mw", year).reindex(vre).to_numpy(float)
    return load - avail.blocks(k0 @ avail.avail[[avail.avail_ids.index(r) for r in vre]])[0] if vre else load


def _year_mismatches(case: Case, k: int, avail: Source) -> list[str]:
    """Rules of year k whose periods are not the recomputed blocks, and the weight identity."""
    year, year_case = case.my.cfg.years[k], case.my.cases[k]
    cfg, periods = year_case.ts.config, year_case.ts.periods
    src = _load_source(case, year)
    load = src.blocks(src.demand.sum(axis=0))[0]
    net = _net_load(case, year, load, avail)
    forced = _forced(case, periods)
    want = {rule: {int(np.argmax(series.max(axis=1)))} if cfg.forced_on(rule) else set()
            for rule, series in zip(PEAK_RULES, (load, net))}
    if cfg.shoulder_k > 0:
        other = {j for j, reasons in forced.items() if reasons != {shoulder_mod.REASON}}
        want[shoulder_mod.REASON] = set(audit_ts._audit_select(net, other, cfg.shoulder_hours, cfg.shoulder_k).blocks)
    got = {rule: {j for j, reasons in forced.items() if rule in reasons} for rule in want}
    bad = [f"{year} {rule}: blocks {sorted(j + 1 for j in got[rule])} vs recomputed {sorted(j + 1 for j in want[rule])}"
           for rule in want if got[rule] != want[rule]]
    total = float(periods["weight_blocks"].sum())
    if abs(total - days_in_year(case.model_year) / 3) > audit_ts.TOL_WEIGHT:
        bad.append(f"{year} sum of weights {total!r} != D_y/3")
    return bad


def _selection_mismatches(case: Case, k: int) -> list[str]:
    """Forced blocks with their reasons, and the representative block of every block, against the audit's own 7.1
    selection on the year source data."""
    year, year_case = case.my.cfg.years[k], case.my.cases[k]
    tables = year_source(case, year)
    src = read_source(tables, days_in_year(case.model_year), list(case.zones))
    want = ts_select.select(src, read_fleet(tables), year_case.ts.config, case.model_year)
    got = _forced(case, year_case.ts.periods)
    expected = {j: set(r.split("|")) for j, r in want.forced.items()}
    bad = []
    if got != expected:
        differ = sorted(j + 1 for j in got.keys() | expected.keys() if got.get(j) != expected.get(j))
        bad.append(f"{year} forced periods differ from the recomputed ones at blocks {differ}")
    index = {p: i for i, p in enumerate(year_case.periods)}
    bm = year_case.block_map.sort_values("block_j")
    rep = year_case.ts.rep_block[bm["period_id"].map(index).to_numpy(int)]
    if not np.array_equal(rep, want.rep_block_of):
        differ = [j + 1 for j in range(min(len(rep), len(want.rep_block_of))) if rep[j] != want.rep_block_of[j]]
        bad.append(f"{year} representative block differs from the recomputed one for blocks {differ[:8]}")
    return bad


def ts_year_check(sv: Solved) -> dict:
    """`my.ts_year` (hard): in every year the periods with reasons `peak_load`, `peak_net_load` and `shoulder` are the
    blocks recomputed from the year's load and exogenous fleet, sum_p w_{y,p} = D_y/3, and (carry trace B-2) every
    forced period and the clustering equal the audit's own selection. Value = mismatches."""
    case = sv.case
    avail = read_source({k: v for k, v in case.tables.items() if k != "fuel_prices"}, days_in_year(case.model_year),
                        list(case.zones))
    bad = [m for k in range(len(case.my.cfg.years))
           for m in [*_year_mismatches(case, k, avail), *_selection_mismatches(case, k)]]
    detail = "; ".join(bad[:3]) or "forced peak and shoulder blocks and the weight identity hold in every year"
    return {"check_id": "my.ts_year", "family": "my", "status": "fail" if bad else "pass", "value": float(len(bad)),
            "tolerance": 0.0, "detail": detail}
