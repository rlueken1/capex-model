"""`my.*` switches (formulation 7.0.1; data-schema section 6 rule 13)."""
from __future__ import annotations

from dataclasses import dataclass

from ..errors import DataError

SUB_KEYS = ("my.years", "my.tail_years", "my.discount_rate", "my.eoh", "my.foresight", "my.ts")
SWITCH_KEYS = ("my.mode",) + SUB_KEYS
VERSIONS = ("F-0.8",)


@dataclass(frozen=True)
class MyConfig:
    years: tuple[int, ...]
    tail: int
    rho: float
    eoh: str


def _int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _years(switches: dict) -> tuple[int, ...]:
    years = switches.get("my.years")
    if not isinstance(years, list) or not years or not all(map(_int, years)) or sorted(set(years)) != years:
        raise DataError(f"switch my.years must be a strictly increasing list of int, got {years!r}")
    return tuple(years)


def _choice(switches: dict, key: str, allowed: tuple[str, ...]) -> str:
    value = switches.get(key, allowed[0])
    if value not in allowed:
        raise DataError(f"switch {key} must be one of {allowed}, got {value!r}")
    return value


def read_config(manifest: dict) -> MyConfig | None:
    """The resolved `my.*` configuration; None under `my.mode: single`."""
    switches = manifest.get("switches") or {}
    given = [k for k in switches if k in SWITCH_KEYS]
    if given and manifest["formulation_version"] not in VERSIONS:
        raise DataError(f"switch {given[0]} requires formulation_version in {VERSIONS}")
    if _choice(switches, "my.mode", ("single", "multi")) == "single":
        extra = [k for k in given if k in SUB_KEYS]
        if extra:
            raise DataError(f"switch {extra[0]} is valid only with my.mode = multi")
        return None
    years = _years(switches)
    tail = switches.get("my.tail_years", years[-1] - years[-2] if len(years) > 1 else 1)
    if not _int(tail) or tail < 1:
        raise DataError(f"switch my.tail_years must be an int >= 1, got {tail!r}")
    rho = switches.get("my.discount_rate")
    if not isinstance(rho, (int, float)) or isinstance(rho, bool) or not -1 < rho < 1:
        raise DataError(f"switch my.discount_rate must be a real rate in (-1, 1), got {rho!r}")
    eoh = _choice(switches, "my.eoh", ("truncate", "perpetuity"))
    if eoh == "perpetuity" and rho <= 0:
        raise DataError("switch my.eoh = perpetuity needs my.discount_rate > 0")
    _choice(switches, "my.foresight", ("perfect",))
    _choice(switches, "my.ts", ("shared",))
    return MyConfig(years, tail, float(rho), eoh)
