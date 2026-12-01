"""Forced periods (formulation 7.1.3): extreme blocks selected on the full year before clustering."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np

from ..errors import DataError
from .config import TsConfig
from .features import FeatureSpace, net_load, used_hubs, vre_energy_weights, vre_mix
from .source import Fleet, Source


@dataclass(frozen=True)
class Pick:
    """One forced block (0-based) with the rule that chose it and the value that made it extreme."""
    block: int
    reason: str
    value: float | None


def _by_block(src: Source, hourly: np.ndarray) -> np.ndarray:
    """Hourly series (H,) -> full blocks (J, 72)."""
    return src.blocks(hourly)[0]


def _argmax(values: np.ndarray) -> int:
    return int(np.argmax(values))          # ties: earliest block


def _hub_series(src: Source, space: FeatureSpace, hub: str) -> np.ndarray | None:
    """Daily prices of a hub as (J, 3), or None if the series is absent or was dropped as constant."""
    alive = any(s.group == "fuel" and s.key == hub for s in space.series)
    return src.blocks(src.daily(src.phi[src.hubs.index(hub)]), 3)[0] if alive else None


def default_hub(fleet: Fleet, hubs: list[str]) -> str | None:
    """Hub with the largest mapped thermal K0, tie -> smallest id."""
    return min(hubs, key=lambda h: (-fleet.hub_k0[h], h)) if hubs else None


def _margin(src: Source, fleet: Fleet) -> np.ndarray:
    """Hourly existing-fleet supply less demand (7.1.3 `min_margin`); thermal availability defaults to 1."""
    th = sum(k0 * (src.avail[src.avail_ids.index(r)] if r in src.avail_ids else 1.0)
             for r, k0 in zip(fleet.th_ids, fleet.th_k0))
    return th + vre_mix(src, fleet, fleet.vre_k0) + fleet.st_p0 - src.demand.sum(axis=0)


def _event_blocks(src: Source, cfg: TsConfig, year: int) -> list[tuple[str, list[int]]]:
    """Every full block overlapping each event; an event touching the remainder or no block is a DataError."""
    first = dt.date(year, 1, 1)
    out = []
    for e in cfg.events:
        lo, hi = (e.start - first).days, (e.end - first).days
        if (hi >= src.n_blocks * 3 and src.r_days) or lo < 0 or hi >= src.n_days:
            raise DataError(f"ts.forced.events {e.name!r}: dates must lie inside the year and outside the remainder block")
        out.append((f"event:{e.name}", list(range(lo // 3, hi // 3 + 1))))
    return out


def select(src: Source, fleet: Fleet, cfg: TsConfig, space: FeatureSpace, year: int) -> tuple[list[Pick], list[dict]]:
    """Forced blocks in rule-table order and the infos of skipped rules. A block chosen by several rules appears once per rule."""
    picks: list[Pick] = []
    infos: list[dict] = []
    demand = _by_block(src, src.demand.sum(axis=0))
    nl = _by_block(src, sum(net_load(src, fleet, z) for z in range(len(src.zones))))
    if cfg.forced_on("peak_load"):
        j = _argmax(demand.max(axis=1))
        picks.append(Pick(j, "peak_load", float(demand[j].max())))
    if cfg.forced_on("peak_net_load"):
        j = _argmax(nl.max(axis=1))
        picks.append(Pick(j, "peak_net_load", float(nl[j].max())))
    if cfg.forced_on("min_vre") and vre_energy_weights(fleet).any():
        energy = _by_block(src, vre_mix(src, fleet, vre_energy_weights(fleet))).sum(axis=1)
        j = int(np.argmin(energy))
        picks.append(Pick(j, "min_renewable", float(energy[j])))
    if cfg.forced_on("max_fuel_price"):
        if cfg.fuel_hub is not None and cfg.fuel_hub not in used_hubs(src, fleet):
            raise DataError(f"ts.forced.fuel_hub {cfg.fuel_hub!r} has no fuel_prices rows or no thermal unit mapped to it")
        hub = cfg.fuel_hub or default_hub(fleet, used_hubs(src, fleet))
        daily = None if hub is None else _hub_series(src, space, hub)
        if daily is None:
            infos.append({"code": "ts.forced_skipped", "rule": "max_fuel_price", "hub": hub,
                          "why": "no usable fuel hub or its series was dropped as constant"})
        else:
            mean = daily.mean(axis=1)
            j = _argmax(mean)
            picks.append(Pick(j, "max_fuel_price", float(mean[j])))
    if cfg.forced_on("min_margin"):
        margin = _by_block(src, _margin(src, fleet)).min(axis=1)
        j = int(np.argmin(margin))
        picks.append(Pick(j, "min_margin", float(margin[j])))
    picks += [Pick(j, reason, None) for reason, blocks in _event_blocks(src, cfg, year) for j in blocks]
    return picks, infos


def merged(picks: list[Pick]) -> dict[int, str]:
    """Forced block -> reasons joined by '|' in table order."""
    out: dict[int, list[str]] = {}
    for p in picks:
        out.setdefault(p.block, [])
        if p.reason not in out[p.block]:
            out[p.block].append(p.reason)
    return {j: "|".join(r) for j, r in sorted(out.items())}
