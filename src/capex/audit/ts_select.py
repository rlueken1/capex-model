"""The audit's own representative-period selection (formulation 7.1.2-7.1.5), used by `my.ts_year` under
`my.ts = per_year` (carry trace B-2, gate-9.md 7).

Written apart from the transform it judges: nothing is taken from `ts.features`, `ts.forced`, `ts.plan` or `ts.ward`.
Only the source reader is shared (`read_source`, `read_fleet`), as in the other hook-13 checks, and the shoulder
greedy rule is the audit's own `audit.ts._audit_select`."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np

from ..ts.config import GROUPS, TsConfig
from ..ts.shoulder import REASON as SHOULDER
from ..ts.source import DAY_H, SOLAR_TECH, T_BLOCK, VRE_GROUPS, WIND_TECH, Fleet, Source
from .ts import _audit_select

DAILY = 3
CONSTANT_REL = 1e-9


@dataclass(frozen=True)
class Selection:
    """Forced blocks (0-based) with their '|'-joined reasons, and the representative block of every block."""
    forced: dict[int, str]
    rep_block_of: np.ndarray          # (J [+ remainder],)


@dataclass(frozen=True)
class _Coord:
    """One surviving feature series: scaled full-block and remainder coordinates."""
    full: np.ndarray                  # (J, n_g)
    rem: np.ndarray                   # (m,)


def _full(src: Source, hourly: np.ndarray) -> np.ndarray:
    return hourly[: src.n_blocks * T_BLOCK].reshape(src.n_blocks, T_BLOCK)


def _kappa(src: Source, fleet: Fleet, techs: tuple[str, ...], z: int) -> np.ndarray:
    """kappa_r of zone z's resources of a group: K0, or 1 each when the zone-group has no existing capacity."""
    member = np.isin(fleet.vre_tech, techs) & (fleet.vre_zone == src.zones[z])
    k0 = np.where(member, fleet.vre_k0, 0.0)
    return k0 if k0.sum() > 0 else member.astype(float)


def _vre(src: Source, fleet: Fleet, weight: np.ndarray) -> np.ndarray:
    """(H,) sum_r weight_r A_r over the VRE resources."""
    out = np.zeros(src.n_hours)
    for r, w in zip(fleet.vre_ids, weight):
        if w != 0:
            out = out + w * src.avail[src.avail_ids.index(r)]
    return out


def _net_load(src: Source, fleet: Fleet, z: int) -> np.ndarray:
    return src.demand[z] - _vre(src, fleet, np.where(fleet.vre_zone == src.zones[z], fleet.vre_k0, 0.0))


def _thermal_hubs(src: Source, fleet: Fleet) -> list[str]:
    return sorted(h for h in fleet.hub_k0 if h in src.hubs)


def _daily_prices(src: Source, hub: str) -> np.ndarray:
    """(J, 3) price at the first hour of each day of each full block."""
    return src.phi[src.hubs.index(hub), ::DAY_H][: src.n_blocks * DAILY].reshape(src.n_blocks, DAILY)


def _is_constant(full: np.ndarray) -> bool:
    return float(full.std()) <= CONSTANT_REL * max(1.0, abs(float(full.mean())))


def _raw_series(src: Source, fleet: Fleet, group: str) -> list[tuple[np.ndarray, np.ndarray, float]]:
    """(full (J, n_g), remainder, unnormalised zone weight) of every series of a group, zones / hubs in order."""
    cut = src.n_blocks * T_BLOCK
    if group == "fuel":
        return [(_daily_prices(src, h), src.phi[src.hubs.index(h), ::DAY_H][src.n_blocks * DAILY:], 1.0)
                for h in _thermal_hubs(src, fleet)]
    out = []
    for z in range(len(src.zones)):
        if group == "load":
            x, zeta = src.demand[z], src.demand[z].sum()
        elif group == "net_load":
            x, zeta = _net_load(src, fleet, z), src.demand[z].sum()
        else:
            kappa = _kappa(src, fleet, VRE_GROUPS[group], z)
            zeta = kappa.sum()
            if zeta == 0:
                continue
            x = _vre(src, fleet, kappa) / zeta
        out.append((_full(src, x), x[cut:], float(zeta)))
    return out


def _coords(src: Source, fleet: Fleet, cfg: TsConfig) -> list[_Coord]:
    """Z-scored, weighted coordinates of the surviving series in group order (7.1.2)."""
    out = []
    for group in GROUPS:
        if cfg.weight(group) <= 0:
            continue
        kept = [s for s in _raw_series(src, fleet, group) if not _is_constant(s[0])]
        raw = [s[2] if cfg.zone_weighting == "energy" and group != "fuel" else 1.0 for s in kept]
        total = sum(raw)
        for (full, rem, _), zeta in zip(kept, raw):
            share = zeta / total if total > 0 else 1.0 / len(kept)
            scale = np.sqrt(cfg.weight(group) * share / full.shape[1])
            mu, sd = float(full.mean()), float(full.std())
            out.append(_Coord((full - mu) / sd * scale, (rem - mu) / sd * scale))
    return out


def _fuel_block(src: Source, fleet: Fleet, cfg: TsConfig) -> int | None:
    """`max_fuel_price` block, or None when no hub qualifies or its series is dropped (group off or constant)."""
    hubs = _thermal_hubs(src, fleet)
    hub = cfg.fuel_hub or min(hubs, key=lambda h: (-fleet.hub_k0[h], h), default=None)
    if hub is None or cfg.weight("fuel") <= 0 or _is_constant(_daily_prices(src, hub)):
        return None
    return int(np.argmax(_daily_prices(src, hub).mean(axis=1)))


def _margin(src: Source, fleet: Fleet) -> np.ndarray:
    supply = _vre(src, fleet, fleet.vre_k0) + fleet.st_p0
    for r, k0 in zip(fleet.th_ids, fleet.th_k0):
        supply = supply + k0 * (src.avail[src.avail_ids.index(r)] if r in src.avail_ids else 1.0)
    return supply - src.demand.sum(axis=0)


def _event_blocks(cfg: TsConfig, year: int) -> list[tuple[str, range]]:
    first = dt.date(year, 1, 1)
    return [(f"event:{e.name}", range((e.start - first).days // 3, (e.end - first).days // 3 + 1)) for e in cfg.events]


def _rule_blocks(src: Source, fleet: Fleet, cfg: TsConfig, year: int) -> list[tuple[str, int]]:
    """(reason, block) of every 7.1.3 rule that applies, in table order."""
    load = _full(src, src.demand.sum(axis=0))
    net = _full(src, sum(_net_load(src, fleet, z) for z in range(len(src.zones))))
    out = []
    if cfg.forced_on("peak_load"):
        out.append(("peak_load", int(np.argmax(load.max(axis=1)))))
    if cfg.forced_on("peak_net_load"):
        out.append(("peak_net_load", int(np.argmax(net.max(axis=1)))))
    zones = range(len(src.zones))
    kappa = sum(_kappa(src, fleet, t, z) for t in (WIND_TECH, SOLAR_TECH) for z in zones)
    if cfg.forced_on("min_vre") and np.any(kappa):
        out.append(("min_renewable", int(np.argmin(_full(src, _vre(src, fleet, kappa)).sum(axis=1)))))
    if cfg.forced_on("max_fuel_price") and (j := _fuel_block(src, fleet, cfg)) is not None:
        out.append(("max_fuel_price", j))
    if cfg.forced_on("min_margin"):
        out.append(("min_margin", int(np.argmin(_full(src, _margin(src, fleet)).min(axis=1)))))
    return out + [(reason, j) for reason, blocks in _event_blocks(cfg, year) for j in blocks]


def _forced(src: Source, fleet: Fleet, cfg: TsConfig, year: int) -> dict[int, str]:
    """Forced blocks of 7.1.3 and, with k > 0, the 7.1.3a shoulder blocks."""
    reasons: dict[int, list[str]] = {}
    for reason, j in _rule_blocks(src, fleet, cfg, year):
        reasons.setdefault(j, [])
        if reason not in reasons[j]:
            reasons[j].append(reason)
    if cfg.shoulder_k > 0:
        net = _full(src, sum(_net_load(src, fleet, z) for z in range(len(src.zones))))
        for j in _audit_select(net, set(reasons), cfg.shoulder_hours, cfg.shoulder_k).blocks:
            reasons[j] = [SHOULDER]
    return {j: "|".join(r) for j, r in reasons.items()}


def _ward_medoids(x: np.ndarray, k: int) -> np.ndarray:
    """Row of the medoid of every row's cluster after Ward clustering of the rows of x into k clusters (7.1.4)."""
    d2 = np.array([((row - x) ** 2).sum(axis=1) for row in x])
    cost, size = 0.5 * d2, np.ones(len(x))
    np.fill_diagonal(cost, np.inf)
    members = {i: [i] for i in range(len(x))}
    while len(members) > k:
        ids = np.array(sorted(members))
        upper = np.where(np.triu(np.ones((len(ids), len(ids)), bool), 1), cost[np.ix_(ids, ids)], np.inf)
        a, b = (int(ids[i]) for i in np.unravel_index(int(np.argmin(upper)), upper.shape))
        rest = ids[(ids != a) & (ids != b)]
        cost[a, rest] = cost[rest, a] = ((size[a] + size[rest]) * cost[a, rest] + (size[b] + size[rest]) * cost[b, rest]
                                         - size[rest] * cost[a, b]) / (size[a] + size[b] + size[rest])
        size[a] += size[b]
        members[a] += members.pop(b)
    out = np.empty(len(x), dtype=int)
    for group in members.values():
        rows = np.sort(group)
        out[rows] = rows[np.argmin(d2[np.ix_(rows, rows)].sum(axis=1))]
    return out


def _remainder_block(coords: list[_Coord], free: np.ndarray) -> int:
    """Non-forced representative block nearest to the remainder over its hours / days (7.1.5); ties: earliest."""
    near = sum(((c.full[free, : len(c.rem)] - c.rem) ** 2).sum(axis=1) for c in coords)
    return int(free[int(np.argmin(near))]) if coords else int(free[0])


def select(src: Source, fleet: Fleet, cfg: TsConfig, year: int) -> Selection:
    """The 7.1 selection of one year's source data: forced blocks, medoids and the block assignment."""
    forced = _forced(src, fleet, cfg, year)
    coords = _coords(src, fleet, cfg)
    x = np.hstack([c.full for c in coords]) if coords else np.zeros((src.n_blocks, 0))
    pool = np.array([j for j in range(src.n_blocks) if j not in forced], dtype=int)
    rep = np.arange(src.n_blocks)
    rep[pool] = pool[_ward_medoids(x[pool], cfg.n_periods - len(forced))]
    if src.r_days:
        free = np.array(sorted(set(rep.tolist()) - set(forced)), dtype=int)
        rep = np.r_[rep, _remainder_block(coords, free)]
    return Selection(forced, rep)
