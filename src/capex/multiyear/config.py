"""`my.*` switches (formulation 7.0.1; data-schema section 6 rules 13-14)."""
from __future__ import annotations

from dataclasses import dataclass

from ..errors import DataError

SUB_KEYS = ("my.years", "my.tail_years", "my.discount_rate", "my.eoh", "my.foresight", "my.foresight_window", "my.regret",
            "my.ts")
SWITCH_KEYS = ("my.mode",) + SUB_KEYS
VERSIONS = ("F-0.8", "F-0.9", "F-0.10")
F09_VERSIONS = ("F-0.9", "F-0.10")
F09_KEYS = ("my.foresight_window", "my.regret")                       # keys that need an F-0.9 case
HOURLY_BY_YEAR = "load_hourly_by_year"                               # optional F-0.9 table (7.0.12 item 4; data-schema 3.8)
F09_VALUES = {"my.foresight": ("myopic", "rolling"), "my.ts": ("per_year",)}    # values that need an F-0.9 case


@dataclass(frozen=True)
class MyConfig:
    years: tuple[int, ...]
    tail: int
    rho: float
    eoh: str
    foresight: str = "perfect"
    window: int | None = None          # look-ahead k in model years (myopic: 1); None under perfect foresight
    regret: bool = True                # also solve the perfect-foresight and the evaluation LP (7.0.11 item 4)
    ts: str = "shared"                 # `shared` periods (7.0.4) or the transform `per_year` (7.0.12)
    perpetual_annuity: bool = False    # F-0.9 perpetuity rule (7.0.5, F8-0-5); False keeps the F-0.8 coefficients (A10)

    @property
    def per_year(self) -> bool:
        return self.ts == "per_year"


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


def _check_versions(switches: dict, given: list[str], version: str) -> None:
    """Every `my.*` key needs F-0.8 or F-0.9; the F-0.9 keys and values need F-0.9 (7.0.1)."""
    if given and version not in VERSIONS:
        raise DataError(f"switch {given[0]} requires formulation_version in {VERSIONS}")
    new = [k for k in given if k in F09_KEYS or switches[k] in F09_VALUES.get(k, ())]
    if new and version not in F09_VERSIONS:
        raise DataError(f"switch {new[0]} = {switches[new[0]]!r} requires formulation_version in {F09_VERSIONS}")


def _window(switches: dict, foresight: str) -> int | None:
    """k of 7.0.11 item 1: required with `rolling`, an error otherwise; `myopic` is k = 1."""
    k = switches.get("my.foresight_window")
    if foresight != "rolling":
        if k is not None:
            raise DataError(f"switch my.foresight_window is valid only with my.foresight = rolling, got {foresight!r}")
        return 1 if foresight == "myopic" else None
    if not _int(k) or k < 1:
        raise DataError(f"switch my.foresight_window must be an int >= 1 with my.foresight = rolling, got {k!r}")
    return k


def _regret(switches: dict, foresight: str) -> bool:
    """`my.regret` (YAML 1.1 reads an unquoted on/off as a boolean); valid only with myopic or rolling."""
    value = switches.get("my.regret", "on")
    if value not in ("on", "off") and not isinstance(value, bool):
        raise DataError(f"switch my.regret must be on or off, got {value!r}")
    if "my.regret" in switches and foresight == "perfect":
        raise DataError("switch my.regret is valid only with my.foresight = myopic or rolling")
    return value in ("on", True)


def read_config(manifest: dict) -> MyConfig | None:
    """The resolved `my.*` configuration; None under `my.mode: single`."""
    switches = manifest.get("switches") or {}
    given = [k for k in switches if k in SWITCH_KEYS]
    _check_versions(switches, given, manifest["formulation_version"])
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
    foresight = _choice(switches, "my.foresight", ("perfect", "myopic", "rolling"))
    ts = _choice(switches, "my.ts", ("shared", "per_year"))
    if ts == "per_year" and switches.get("ts.mode", "full_blocks") != "clustered":
        raise DataError("switch my.ts = per_year requires ts.mode = clustered (formulation 7.0.12)")
    return MyConfig(years, tail, float(rho), eoh, foresight, _window(switches, foresight), _regret(switches, foresight), ts,
                    eoh == "perpetuity" and manifest["formulation_version"] in F09_VERSIONS)


def check_load_tables(manifest: dict, multi: bool) -> None:
    """`load_hourly_by_year` needs `my.mode = multi` and an F-0.9 case, and `multi` needs exactly one of the two
    load-by-year tables (7.0.12 item 4; data-schema section 6 rule 14)."""
    listed = manifest["tables"]
    hourly, scalar = HOURLY_BY_YEAR in listed, "load_by_year" in listed
    if hourly and not multi:
        raise DataError(f"table {HOURLY_BY_YEAR} is valid only with my.mode = multi")
    if hourly and manifest["formulation_version"] not in F09_VERSIONS:
        raise DataError(f"table {HOURLY_BY_YEAR} requires formulation_version in {F09_VERSIONS}")
    if multi and hourly == scalar:
        raise DataError(f"my.mode = multi needs exactly one of the tables load_by_year, {HOURLY_BY_YEAR} "
                        f"(listed: {'both' if hourly else 'neither'})")
