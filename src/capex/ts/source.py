"""The full-year source case as flat hourly arrays (formulation 7.1.1) and the fleet facts the aggregation needs."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..errors import DataError

T_BLOCK = 72
DAY_H = 24
REMAINDER = "remainder"
WIND_TECH = ("wind", "offshore_wind")
SOLAR_TECH = ("solar_pv", "solar_rtpv", "csp")
VRE_GROUPS = {"wind": WIND_TECH, "solar": SOLAR_TECH}


@dataclass(frozen=True)
class Source:
    """Hourly series of every source period in order: J full blocks of 72 h, then (if any) the truncated remainder block.
    Array shapes are (series, J*72 + h_r)."""
    n_days: int
    n_blocks: int                    # J full blocks
    r_days: int                      # remainder days (0 when there is no remainder period)
    period_ids: tuple[str, ...]      # source periods in order (the remainder last)
    zones: tuple[str, ...]
    demand: np.ndarray               # (Z, H) MW
    avail_ids: tuple[str, ...]       # resources with explicit availability rows (sorted)
    avail: np.ndarray                # (R, H)
    hubs: tuple[str, ...]            # fuel hubs with price rows (sorted)
    phi: np.ndarray                  # (K, H) price as read (hourly rows)

    @property
    def h_r(self) -> int:
        return DAY_H * self.r_days

    @property
    def n_hours(self) -> int:
        return self.n_blocks * T_BLOCK + self.h_r

    @property
    def omega(self) -> np.ndarray:
        """Block fractions omega_j (1 for full blocks, r_y/3 for the remainder), shape (J + 1 [remainder])."""
        return np.r_[np.ones(self.n_blocks), [self.r_days / 3] if self.r_days else []]

    def blocks(self, flat: np.ndarray, per_block: int = T_BLOCK) -> tuple[np.ndarray, np.ndarray]:
        """Split series (..., H) into full blocks (..., J, per_block) and the remainder (..., rest)."""
        cut = self.n_blocks * per_block
        return flat[..., :cut].reshape(*flat.shape[:-1], self.n_blocks, per_block), flat[..., cut:]

    def daily(self, hourly: np.ndarray) -> np.ndarray:
        """Daily value = the price at the first hour of each day (formulation 1.4, 7.1.2)."""
        return hourly[..., ::DAY_H]


def _dense(df: pd.DataFrame, key: str, ids: list[str], pids: list[str], value: str, n_full: int, h_r: int, name: str) -> np.ndarray:
    """(len(ids), H) from a long (key, period_id, t) table that covers every full block t=1..72 and the remainder t=1..h_r."""
    ok = df[key].isin(ids).all() and df["period_id"].isin(pids).all() and df["t"].between(1, T_BLOCK).all()
    out = np.full((len(ids), len(pids), T_BLOCK), np.nan)
    if ok:
        out[df[key].map({k: i for i, k in enumerate(ids)}).to_numpy(), df["period_id"].map(
            {p: i for i, p in enumerate(pids)}).to_numpy(), df["t"].to_numpy(int) - 1] = df[value].to_numpy(float)
    want = np.zeros((len(pids), T_BLOCK), dtype=bool)
    want[:n_full] = True
    want[n_full:, :h_r] = True
    if not ok or (np.isnan(out) != ~want[None]).any():
        raise DataError(f"{name}: must cover every {key} x source period x t exactly once (remainder: t=1..{h_r} only)")
    full = out[:, :n_full].reshape(len(ids), -1)
    return np.concatenate([full, out[:, n_full, :h_r]], axis=1) if h_r else full


def read_source(tables: dict[str, pd.DataFrame], n_days: int, zones: list[str]) -> Source:
    """Densify the source tables; a `remainder` period (last row) carries t=1..24 (D_y mod 3) only."""
    per = tables["periods"]
    rem = per["rep_kind"] == REMAINDER
    if rem.sum() > 1 or (rem.any() and not rem.iloc[-1]):
        raise DataError("periods: at most one remainder period, and it must be the last row (formulation 7.1.1)")
    r_days = n_days % 3 if rem.any() else 0
    if rem.any() and r_days == 0:
        raise DataError(f"periods: a remainder period needs D_y mod 3 > 0 (D_y = {n_days})")
    pids, n_full = list(per["period_id"]), int((~rem).sum())
    h_r = DAY_H * r_days

    def table(name: str, key: str, value: str, ids: list[str]) -> np.ndarray:
        if name not in tables or not ids:
            return np.zeros((0, n_full * T_BLOCK + h_r))
        return _dense(tables[name], key, ids, pids, value, n_full, h_r, name)

    av_ids = sorted(tables["availability"]["resource_id"].unique()) if "availability" in tables else []
    hubs = sorted(tables["fuel_prices"]["fuel_hub"].unique()) if "fuel_prices" in tables else []
    src = Source(n_days=n_days, n_blocks=n_full, r_days=r_days, period_ids=tuple(pids), zones=tuple(zones),
                  demand=table("load", "zone", "demand_mw", list(zones)), avail_ids=tuple(av_ids),
                  avail=table("availability", "resource_id", "availability_frac", av_ids), hubs=tuple(hubs),
                  phi=table("fuel_prices", "fuel_hub", "price_usd_mmbtu", hubs))
    if (src.demand < 0).any() or (src.avail < 0).any() or (src.avail > 1).any() or (src.phi < 0).any():
        raise DataError("source tables: demand_mw >= 0, availability_frac in [0,1] and price_usd_mmbtu >= 0 required")
    return src


def check_full_year(src: Source, periods: pd.DataFrame, year: int) -> None:
    """`clustered` needs the full-year source case of 7.1.1, else DataError `ts.source_not_full_year`."""
    def bad(why: str) -> DataError:
        return DataError(f"ts.source_not_full_year: {why}")
    full = periods[periods["rep_kind"] != REMAINDER]
    if src.n_blocks != src.n_days // 3 or src.r_days != src.n_days % 3:
        raise bad(f"need {src.n_days // 3} full blocks and {src.n_days % 3} remainder days, got {src.n_blocks} blocks")
    if not (full["rep_kind"] == "full_block").all() or (full["weight_blocks"] != 1.0).any():
        raise bad("every full-block period must have rep_kind full_block and weight 1")
    start = dt.date(year, 1, 1)
    want = [(start + dt.timedelta(days=3 * j)).isoformat() for j in range(src.n_blocks)]
    if "source_start_date" not in full or [str(d) for d in full["source_start_date"]] != want:
        raise bad("source_start_date must be the consecutive block start dates from 1 January")
    if abs(periods["weight_blocks"].sum() - src.n_days / 3) > 1e-9:
        raise bad("sum of weights != D_y/3")


@dataclass(frozen=True)
class Fleet:
    """Existing-fleet facts of 7.1.2 / 7.1.3, from `resources.csv` and `fuel_map.csv` (resources in id order)."""
    vre_ids: tuple[str, ...]
    vre_zone: np.ndarray
    vre_tech: np.ndarray
    vre_k0: np.ndarray
    th_ids: tuple[str, ...]
    th_k0: np.ndarray
    st_p0: float
    hub_k0: dict[str, float]         # existing thermal capacity per fuel hub (hubs of thermal units without an override)

    def kappa(self, group: str) -> np.ndarray:
        """kappa_r of 7.1.2 for the VRE resources of a group: K0 where the zone-group has existing capacity, else 1."""
        member = np.isin(self.vre_tech, VRE_GROUPS[group])
        out = np.zeros(len(self.vre_ids))
        for z in np.unique(self.vre_zone[member]):
            sel = member & (self.vre_zone == z)
            out[sel] = self.vre_k0[sel] if self.vre_k0[sel].sum() > 0 else 1.0
        return out


def read_fleet(tables: dict[str, pd.DataFrame]) -> Fleet:
    res = tables["resources"].sort_values("resource_id")
    k0 = np.nan_to_num(res["k0_mw"].to_numpy(float)) if "k0_mw" in res else np.zeros(len(res))
    kind = res["type"].to_numpy()
    vre, th = kind == "VRE", kind == "TH"
    fuel_map = dict(zip(tables["fuel_map"]["fuel"], tables["fuel_map"]["fuel_hub"])) if "fuel_map" in tables else {}
    fuel = res["fuel"] if "fuel" in res else pd.Series(np.nan, index=res.index)
    override = res["mc_override_usd_mwh"].notna() if "mc_override_usd_mwh" in res else pd.Series(False, index=res.index)
    hubs: dict[str, float] = {}
    for f, ov, cap in zip(fuel[th], override[th], k0[th]):
        if not ov and f in fuel_map:
            hubs[fuel_map[f]] = hubs.get(fuel_map[f], 0.0) + cap
    return Fleet(vre_ids=tuple(res["resource_id"][vre]), vre_zone=res["zone"].to_numpy()[vre],
                 vre_tech=res["tech"].to_numpy()[vre], vre_k0=k0[vre], th_ids=tuple(res["resource_id"][th]),
                 th_k0=k0[th], st_p0=float(k0[kind == "ST"].sum()), hub_k0=hubs)
