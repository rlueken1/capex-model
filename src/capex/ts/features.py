"""Feature vector per block (formulation 7.1.2): series, z-scores, zone weights, dropped series, truncated remainder coordinates."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import GROUPS, TsConfig
from .source import T_BLOCK, Fleet, Source

DROP_REL = 1e-9
DAILY = 3                       # fuel coordinates per block: one price per day


@dataclass(frozen=True)
class Series:
    """One feature series (group, zone or hub): block values, remainder values, coordinates per block."""
    group: str
    key: str
    full: np.ndarray             # (J, n_g)
    rem: np.ndarray              # (m,) remainder hours (or days for fuel)
    raw_zeta: float              # zone weight before renormalisation over the surviving series
    mu: float
    sd: float

    @property
    def n_g(self) -> int:
        return self.full.shape[1]

    @property
    def dropped(self) -> bool:
        return self.sd <= DROP_REL * max(1.0, abs(self.mu))


def _series(src: Source, group: str, key: str, x: np.ndarray, zeta: float) -> Series:
    per_block = DAILY if group == "fuel" else T_BLOCK
    full, rem = src.blocks(x, per_block)
    return Series(group, key, full, rem, zeta, float(full.mean()), float(full.std()))


def vre_mix(src: Source, fleet: Fleet, weights: np.ndarray) -> np.ndarray:
    """sum_r weights_r A_r (hourly) over the VRE resources with availability rows."""
    rows = [src.avail_ids.index(r) for r in fleet.vre_ids]
    return weights @ src.avail[rows] if rows else np.zeros(src.n_hours)


def vre_energy_weights(fleet: Fleet) -> np.ndarray:
    """kappa_r summed over the wind and solar groups (each VRE belongs to at most one)."""
    return fleet.kappa("wind") + fleet.kappa("solar")


def net_load(src: Source, fleet: Fleet, z: int) -> np.ndarray:
    """NL_z = D_z - sum_{r in VRE_z} A_r K0_r over the existing fleet (7.1.2)."""
    in_zone = (fleet.vre_zone == src.zones[z]) * fleet.vre_k0
    return src.demand[z] - vre_mix(src, fleet, in_zone)


def capacity_factor(src: Source, fleet: Fleet, group: str, z: int) -> tuple[np.ndarray, float] | None:
    """(CF_{group,z}, sum of kappa) or None when the zone has no resource of the group."""
    kappa = fleet.kappa(group) * (fleet.vre_zone == src.zones[z])
    return None if kappa.sum() == 0 else (vre_mix(src, fleet, kappa) / kappa.sum(), float(kappa.sum()))


def used_hubs(src: Source, fleet: Fleet) -> list[str]:
    """Hubs of thermal units that have price rows, sorted."""
    return sorted(h for h in fleet.hub_k0 if h in src.hubs)


def candidate_series(src: Source, fleet: Fleet, cfg: TsConfig) -> list[Series]:
    """Series of every group with a positive weight, in the fixed order: group, zone (zones.csv order) / hub (sorted)."""
    energy = src.demand.sum(axis=1)
    zeta = (lambda raw: raw) if cfg.zone_weighting == "energy" else (lambda raw: 1.0)
    out: list[Series] = []
    for group in GROUPS:
        if cfg.weight(group) <= 0:
            continue
        if group in ("load", "net_load"):
            out += [_series(src, group, z, net_load(src, fleet, i) if group == "net_load" else src.demand[i],
                            zeta(energy[i])) for i, z in enumerate(src.zones)]
        elif group in ("wind", "solar"):
            for i, z in enumerate(src.zones):
                cf = capacity_factor(src, fleet, group, i)
                if cf is not None:
                    out.append(_series(src, group, z, cf[0], zeta(cf[1])))
        else:
            out += [_series(src, group, h, src.daily(src.phi[src.hubs.index(h)]), 1.0) for h in used_hubs(src, fleet)]
    return out


@dataclass(frozen=True)
class FeatureSpace:
    """Scaled feature matrix X (J x F), its columns, the scaled remainder coordinates and per-series statistics."""
    x: np.ndarray
    series: tuple[Series, ...]       # surviving series in column order
    zeta: tuple[float, ...]
    dropped: tuple[Series, ...]
    rem: np.ndarray                  # (F_trunc,)
    widths: tuple[int, ...]          # remainder width per surviving series

    def truncated(self, rows: np.ndarray) -> np.ndarray:
        """Block coordinates restricted to the remainder's hours / days (same scale factors)."""
        start, cols = 0, []
        for s, keep in zip(self.series, self.widths):
            cols.append(rows[:, start:start + keep])
            start += s.n_g
        return np.hstack(cols) if cols else np.zeros((len(rows), 0))


def feature_space(src: Source, fleet: Fleet, cfg: TsConfig) -> FeatureSpace:
    """Z-score per series over the full blocks, drop constants, weight so that group g adds omega_g on average (7.1.2)."""
    series = candidate_series(src, fleet, cfg)
    kept = [s for s in series if not s.dropped]
    total = {g: sum(s.raw_zeta for s in kept if s.group == g) for g in GROUPS}
    count = {g: sum(s.group == g for s in kept) for g in GROUPS}
    zeta = [s.raw_zeta / total[s.group] if total[s.group] > 0 else 1.0 / count[s.group] for s in kept]
    scale = [np.sqrt(cfg.weight(s.group) * z / s.n_g) for s, z in zip(kept, zeta)]
    x = np.hstack([(s.full - s.mu) / s.sd * c for s, c in zip(kept, scale)]) if kept else np.zeros((src.n_blocks, 0))
    rem = np.concatenate([(s.rem - s.mu) / s.sd * c for s, c in zip(kept, scale)]) if kept else np.zeros(0)
    return FeatureSpace(x=x, series=tuple(kept), zeta=tuple(zeta), dropped=tuple(s for s in series if s.dropped), rem=rem,
                        widths=tuple(len(s.rem) for s in kept))

