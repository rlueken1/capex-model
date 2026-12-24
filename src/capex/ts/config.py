"""`ts.*` and `storage.inter_period` switches (formulation 7.1.11): keys, values, defaults, F-0.5 / F-0.7 gating."""
from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass

from .. import F05_FORMULATIONS, F07_FORMULATIONS
from ..errors import DataError

GROUPS = ("load", "wind", "solar", "net_load", "fuel")
FORCED_RULES = ("peak_load", "peak_net_load", "min_vre", "max_fuel_price", "min_margin")
RESCALE_FAMILIES = ("load", "vre", "fuel")
MODES = ("full_blocks", "clustered")
ZONE_WEIGHTINGS = ("energy", "equal")
INTER_PERIOD = "storage.inter_period"
INTER_PERIOD_VALUES = ("off", "flagged", "all")
DEFAULT_N_PERIODS = 12
FORCED_DEFAULTS = {"peak_load": True, "peak_net_load": True, "min_vre": True, "max_fuel_price": True, "min_margin": False}
TS_KEYS = (("ts.mode", "ts.n_periods", "ts.method", "ts.zone_weighting", "ts.forced.events", "ts.forced.fuel_hub")
           + tuple(f"ts.features.{g}" for g in GROUPS) + tuple(f"ts.forced.{r}" for r in FORCED_RULES)
           + tuple(f"ts.rescale.{f}" for f in RESCALE_FAMILIES))
SHOULDER_K, SHOULDER_HOURS = "ts.shoulder.k", "ts.shoulder.hours"
SHOULDER_KEYS = (SHOULDER_K, SHOULDER_HOURS)                 # F-0.7 inputs (7.1.3a)
DEFAULT_SHOULDER_HOURS = 100
SWITCH_KEYS = TS_KEYS + SHOULDER_KEYS + (INTER_PERIOD,)


@dataclass(frozen=True)
class Event:
    """A named date range; every full block overlapping [start, end] is forced (7.1.3)."""
    name: str
    start: dt.date
    end: dt.date


@dataclass(frozen=True)
class TsConfig:
    """The `ts.*` switches with defaults written out (7.1.11)."""
    mode: str = "full_blocks"
    n_periods: int | None = None
    features: tuple[tuple[str, float], ...] = tuple((g, 1.0) for g in GROUPS)
    zone_weighting: str = "energy"
    forced: tuple[tuple[str, bool], ...] = tuple(FORCED_DEFAULTS.items())
    events: tuple[Event, ...] = ()
    fuel_hub: str | None = None
    rescale: tuple[tuple[str, bool], ...] = tuple((f, True) for f in RESCALE_FAMILIES)
    shoulder_k: int = 0                                      # 7.1.3a; 0 = off
    shoulder_hours: int = DEFAULT_SHOULDER_HOURS

    @property
    def clustered(self) -> bool:
        return self.mode == "clustered"

    def weight(self, group: str) -> float:
        return dict(self.features)[group]

    def forced_on(self, rule: str) -> bool:
        return dict(self.forced)[rule]

    def rescale_on(self, family: str) -> bool:
        return dict(self.rescale)[family]

    def as_dict(self) -> dict:
        """JSON-able form with every default written out (fingerprint, `periods_meta.json`); `shoulder` only with k > 0, so a
        k = 0 F-0.7 run keeps the F-0.6 record (7.1.11, A10)."""
        shoulder = {"shoulder": {"k": self.shoulder_k, "hours": self.shoulder_hours}} if self.shoulder_k > 0 else {}
        return {"mode": self.mode, "n_periods": self.n_periods, "method": "ward_medoid",
                "features": dict(self.features), "zone_weighting": self.zone_weighting,
                "forced": {**dict(self.forced), "events": [{"name": e.name, "start": e.start.isoformat(),
                                                            "end": e.end.isoformat()} for e in self.events],
                           "fuel_hub": self.fuel_hub},
                "rescale": dict(self.rescale), **shoulder}


def _flag(switches: dict, key: str, default: bool) -> bool:
    value = switches.get(key, default)
    if not isinstance(value, bool):
        raise DataError(f"switch {key} must be true or false, got {value!r}")
    return value


def _weight(switches: dict, key: str) -> float:
    value = switches.get(key, 1.0)
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise DataError(f"switch {key} must be a number >= 0, got {value!r}")
    return float(value)


def _date(value: object, key: str) -> dt.date:
    try:
        return value if isinstance(value, dt.date) else dt.date.fromisoformat(str(value))
    except ValueError as exc:
        raise DataError(f"switch {key}: {value!r} is not an ISO date") from exc


def _events(switches: dict) -> tuple[Event, ...]:
    raw = switches.get("ts.forced.events", [])
    if not isinstance(raw, list) or not all(isinstance(e, dict) and {"name", "start", "end"} <= set(e) for e in raw):
        raise DataError("switch ts.forced.events must be a list of {name, start, end}")
    events = tuple(Event(str(e["name"]), _date(e["start"], "ts.forced.events"), _date(e["end"], "ts.forced.events"))
                   for e in raw)
    if any(not e.name or "|" in e.name or e.start > e.end for e in events):
        raise DataError("switch ts.forced.events: names must be non-empty without '|' and start <= end")
    return events


def _n_periods(switches: dict) -> int:
    value = switches.get("ts.n_periods", DEFAULT_N_PERIODS)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise DataError(f"switch ts.n_periods must be an integer >= 1 with ts.mode = clustered, got {value!r}")
    return value


def _int(switches: dict, key: str, low: int, default: int) -> int:
    value = switches.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or value < low:
        raise DataError(f"switch {key} must be an integer >= {low}, got {value!r}")
    return value


def _shoulder(switches: dict, version: str) -> tuple[int, int]:
    """(k, H) of 7.1.3a: F-0.7 keys; `ts.shoulder.hours` only with k > 0 (sub-switch rule)."""
    given = [k for k in switches if k in SHOULDER_KEYS]
    if given and version not in F07_FORMULATIONS:
        raise DataError(f"switch {', '.join(given)} is an F-0.7 input: requires formulation_version in {F07_FORMULATIONS}")
    k = _int(switches, SHOULDER_K, 0, 0)
    hours = _int(switches, SHOULDER_HOURS, 1, DEFAULT_SHOULDER_HOURS)
    if SHOULDER_HOURS in switches and k == 0:
        raise DataError(f"switch {SHOULDER_HOURS} requires {SHOULDER_K} > 0")
    return k, hours


def read_config(manifest: dict) -> TsConfig:
    """Validate every `ts.*` / `storage.inter_period` key of the manifest and return the resolved config."""
    switches = manifest.get("switches") or {}
    given = [k for k in switches if k in TS_KEYS + (INTER_PERIOD,)]
    if given and manifest["formulation_version"] not in F05_FORMULATIONS:
        raise DataError(f"switch {given[0]!r} is an F-0.5 input: requires formulation_version in {F05_FORMULATIONS}")
    if switches.get(INTER_PERIOD, "flagged") not in INTER_PERIOD_VALUES:
        raise DataError(f"switch {INTER_PERIOD} must be one of {INTER_PERIOD_VALUES}, got {switches[INTER_PERIOD]!r}")
    mode = switches.get("ts.mode", "full_blocks")
    if mode not in MODES:
        raise DataError(f"switch ts.mode must be one of {MODES}, got {mode!r}")
    shoulder_k, shoulder_hours = _shoulder(switches, manifest["formulation_version"])
    sub = [k for k in switches if k in TS_KEYS + SHOULDER_KEYS and k != "ts.mode"]
    if sub and mode != "clustered":
        raise DataError(f"switch {sub[0]!r} requires ts.mode = clustered")
    if mode == "full_blocks":
        return TsConfig()
    if switches.get("ts.method", "ward_medoid") != "ward_medoid":
        raise DataError(f"switch ts.method must be 'ward_medoid', got {switches['ts.method']!r}")
    if switches.get("ts.zone_weighting", "energy") not in ZONE_WEIGHTINGS:
        raise DataError(f"switch ts.zone_weighting must be one of {ZONE_WEIGHTINGS}, got {switches['ts.zone_weighting']!r}")
    hub = switches.get("ts.forced.fuel_hub")
    if hub is not None and not (isinstance(hub, str) and hub):
        raise DataError(f"switch ts.forced.fuel_hub must be a hub id, got {hub!r}")
    return TsConfig(
        mode=mode, n_periods=_n_periods(switches),
        features=tuple((g, _weight(switches, f"ts.features.{g}")) for g in GROUPS),
        zone_weighting=switches.get("ts.zone_weighting", "energy"),
        forced=tuple((r, _flag(switches, f"ts.forced.{r}", FORCED_DEFAULTS[r])) for r in FORCED_RULES),
        events=_events(switches), fuel_hub=hub,
        rescale=tuple((f, _flag(switches, f"ts.rescale.{f}", True)) for f in RESCALE_FAMILIES),
        shoulder_k=shoulder_k, shoulder_hours=shoulder_hours)
