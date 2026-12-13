"""Time-series aggregation entry point (formulation 7.1): source tables in, period tables and the audit record out."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .. import F05_FORMULATIONS
from ..errors import DataError
from . import forced as forced_mod
from . import shoulder as shoulder_mod
from .config import TsConfig, read_config
from .features import FeatureSpace, feature_space
from .fit import fit_report
from .plan import Plan, cluster_plan, identity_plan, weights
from .profiles import copy_blocks, rescale
from .source import REMAINDER, T_BLOCK, Source, check_full_year, read_fleet, read_source

AGGREGATION_VERSION = "ts-1"
PERIOD_COLUMNS = ["period_id", "weight_blocks", "rep_kind", "days_represented", "source_start_date", "forced_reason",
                  "cluster_size_blocks"]
BLOCK_COLUMNS = ["block_j", "block_start_date", "period_id", "weight_fraction", "hours"]


@dataclass(frozen=True)
class TsRecord:
    """What the audit needs to re-check an aggregation: resolved config, `periods.csv`, source block per period, outputs."""
    config: TsConfig
    periods: pd.DataFrame            # periods.csv (rows in `Case.periods` order)
    rep_block: np.ndarray            # (P,) 0-based source block whose data period p carries
    rescale: pd.DataFrame | None     # ts_rescale.csv (clustered only)
    fit: pd.DataFrame | None         # ts_fit.csv (clustered only)
    meta: dict                       # periods_meta.json


@dataclass(frozen=True)
class Applied:
    """Replacement tables for the loader (periods, load, availability, fuel_prices), the record and `block_map.csv`."""
    tables: dict[str, pd.DataFrame]
    record: TsRecord
    block_map: pd.DataFrame


def _dates(year: int, blocks: np.ndarray) -> list[str]:
    return [(dt.date(year, 1, 1) + dt.timedelta(days=3 * int(j))).isoformat() for j in blocks]


def _periods_frame(ids, w, kinds, starts, reasons, sizes) -> pd.DataFrame:
    return pd.DataFrame({"period_id": ids, "weight_blocks": w, "rep_kind": kinds, "days_represented": 3 * np.asarray(w),
                         "source_start_date": starts, "forced_reason": [r or None for r in reasons],
                         "cluster_size_blocks": sizes}, columns=PERIOD_COLUMNS)


def _long(key: str, keys, pids, values: np.ndarray, value: str) -> pd.DataFrame:
    """Long (key, period_id, t, value) table of an array (K, P, 72)."""
    k, p, t = np.indices(values.shape)
    return pd.DataFrame({key: np.asarray(keys, dtype=object)[k.ravel()], "period_id": np.asarray(pids, dtype=object)[p.ravel()],
                         "t": t.ravel() + 1, value: values.ravel()})


def _block_map(year: int, src: Source, ids: list[str], plan: Plan) -> pd.DataFrame:
    n = len(plan.rep)
    return pd.DataFrame({"block_j": np.arange(1, n + 1), "block_start_date": _dates(year, np.arange(n)),
                         "period_id": [ids[i] for i in plan.rep], "weight_fraction": src.omega,
                         "hours": [T_BLOCK] * src.n_blocks + [src.h_r] * bool(src.r_days)})


def _meta(cfg: TsConfig, year: int, src: Source, space: FeatureSpace, plan: Plan, infos: list[dict],
          shoulder: shoulder_mod.Shoulder | None = None) -> dict:
    merges = [list(m) for m in plan.merges]
    extra = {"shoulder": shoulder.as_dict()} if shoulder is not None else {}
    return {**extra,
        "aggregation_version": AGGREGATION_VERSION, "seed": "none", "config": cfg.as_dict(), "year": year,
        "n_blocks": src.n_blocks, "remainder_days": src.r_days,
        "features": [{"group": s.group, "key": s.key, "mu": s.mu, "sd": s.sd, "zeta": z, "columns": s.n_g}
                     for s, z in zip(space.series, space.zeta)],
        "dropped": [{"code": "ts.feature_dropped", "group": s.group, "key": s.key, "mu": s.mu, "sd": s.sd}
                    for s in space.dropped],
        "forced": [{"block": p.block + 1, "reason": p.reason, "value": p.value} for p in plan.picks],
        "infos": infos, "merges": merges,
        "merges_sha256": hashlib.sha256(json.dumps(merges, separators=(",", ":")).encode()).hexdigest()}


def _filtered(tables: dict[str, pd.DataFrame], drop_period: str | None) -> dict[str, pd.DataFrame]:
    """The tables without the remainder period's rows (full_blocks: the data of every other period is untouched)."""
    if drop_period is None:
        return tables
    out = dict(tables)
    for name in ("load", "availability", "fuel_prices"):
        if name in out:
            out[name] = out[name][out[name]["period_id"] != drop_period].reset_index(drop=True)
    return out


def _source_periods(per: pd.DataFrame) -> pd.DataFrame:
    """Full-block source periods in the output format (weights as given; the remainder row removed)."""
    full = per[per["rep_kind"] != REMAINDER]
    starts = full["source_start_date"] if "source_start_date" in full else [None] * len(full)
    return _periods_frame(list(full["period_id"]), full["weight_blocks"].to_numpy(float), list(full["rep_kind"]), list(starts),
                          [""] * len(full), [1] * len(full))


def _trivial_block_map(year: int, periods: pd.DataFrame) -> pd.DataFrame:
    """`full_blocks` without a remainder: every period is its own block (weight_fraction = its weight)."""
    starts = [d if isinstance(d, str) else s for d, s in zip(periods["source_start_date"], _dates(year, np.arange(len(periods))))]
    return pd.DataFrame({"block_j": np.arange(1, len(periods) + 1), "block_start_date": starts,
                         "period_id": periods["period_id"], "weight_fraction": periods["weight_blocks"],
                         "hours": T_BLOCK}, columns=BLOCK_COLUMNS)


def _trivial(tables: dict[str, pd.DataFrame], cfg: TsConfig, year: int) -> Applied:
    periods = _source_periods(tables["periods"])
    meta = {"aggregation_version": AGGREGATION_VERSION, "seed": "none", "config": cfg.as_dict(), "year": year,
            "dropped": [], "forced": [], "infos": [], "merges": []}
    rec = TsRecord(cfg, periods, np.arange(len(periods)), None, None, meta)
    return Applied({**tables, "periods": periods}, rec, _trivial_block_map(year, periods))


def _full_blocks(tables, cfg, year, src, space) -> Applied:
    """`full_blocks` with a remainder period: the remainder joins the nearest period (1.2); data tables are untouched."""
    plan = identity_plan(src, space)
    per = tables["periods"]
    periods = _source_periods(per)
    periods["weight_blocks"] = periods["weight_blocks"] + np.bincount(plan.rep[src.n_blocks:], weights=src.omega[src.n_blocks:],
                                                                      minlength=len(periods))
    periods["days_represented"] = 3 * periods["weight_blocks"]
    ids = list(periods["period_id"])
    meta = _meta(cfg, year, src, space, plan, [])
    rec = TsRecord(cfg, periods, plan.rep_block, None, None, meta)
    return Applied({**_filtered(tables, src.period_ids[-1]), "periods": periods}, rec, _block_map(year, src, ids, plan))


def _with_shoulder(src: Source, fleet, cfg: TsConfig, picks: list[forced_mod.Pick], infos: list[dict]
                   ) -> shoulder_mod.Shoulder | None:
    """7.1.3a after 7.1.3: append the shoulder blocks to `picks` (and the short-of-k info to `infos`); None when k = 0."""
    if cfg.shoulder_k == 0:
        return None
    sh = shoulder_mod.select(shoulder_mod.system_net_load(src, fleet), {p.block for p in picks}, cfg.shoulder_hours,
                             cfg.shoulder_k)
    picks += [forced_mod.Pick(j, shoulder_mod.REASON, float(sh.c[j])) for j in sh.blocks]
    if sh.k_eff < sh.k:
        infos.append({"code": shoulder_mod.SHORT, "k": sh.k, "k_eff": sh.k_eff,
                      "why": "fewer unforced blocks hold top-H net-load hours than ts.shoulder.k"})
    return sh


def _clustered(tables, cfg, year, src, space, fleet) -> Applied:
    picks, infos = forced_mod.select(src, fleet, cfg, space, year)
    sh = _with_shoulder(src, fleet, cfg, picks, infos)
    plan = cluster_plan(src, space, cfg, picks)
    w = weights(src, plan)
    pre = copy_blocks(src, plan.rep_block)
    post, rescale_df = rescale(src, fleet, plan, cfg, w, pre)
    ids = [f"p{i + 1:03d}" for i in range(plan.n_periods)]
    sizes = np.bincount(plan.rep[:src.n_blocks], minlength=plan.n_periods)
    periods = _periods_frame(ids, w, ["forced" if r else "medoid" for r in plan.reason], _dates(year, plan.rep_block),
                             plan.reason, sizes)
    out = {**tables, "periods": periods, "load": _long("zone", src.zones, ids, post.demand, "demand_mw")}
    if "availability" in tables:
        out["availability"] = _long("resource_id", src.avail_ids, ids, post.avail, "availability_frac")
    if "fuel_prices" in tables:
        out["fuel_prices"] = _long("fuel_hub", src.hubs, ids, post.phi, "price_usd_mmbtu")
    fit = fit_report(src, fleet, plan, w, pre, post, cfg.shoulder_hours if sh is not None else None)
    rec = TsRecord(cfg, periods, plan.rep_block, rescale_df, fit, _meta(cfg, year, src, space, plan, infos, sh))
    return Applied(out, rec, _block_map(year, src, ids, plan))


def apply(tables: dict[str, pd.DataFrame], manifest: dict, year: int, n_days: int, zones: list[str]) -> Applied | None:
    """Aggregate the source tables as the case's `ts.*` switches say. None for a case below F-0.5 (nothing written)."""
    has_remainder = bool((tables["periods"]["rep_kind"] == REMAINDER).any())
    if manifest["formulation_version"] not in F05_FORMULATIONS:
        if has_remainder:
            raise DataError(f"periods: rep_kind = remainder is an F-0.5 input: requires formulation_version in {F05_FORMULATIONS}")
        return None
    cfg = read_config(manifest)
    if not (cfg.clustered or has_remainder):
        return _trivial(tables, cfg, year)
    src, fleet = read_source(tables, n_days, zones), read_fleet(tables)
    missing = [r for r in fleet.vre_ids if r not in src.avail_ids]
    if missing:
        raise DataError(f"availability required for every VRE: missing {missing}")
    if cfg.clustered:
        check_full_year(src, tables["periods"], year)
    space = feature_space(src, fleet, cfg)
    if cfg.clustered:
        return _clustered(tables, cfg, year, src, space, fleet)
    return _full_blocks(tables, cfg, year, src, space)
