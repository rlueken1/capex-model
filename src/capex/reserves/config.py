"""`reserves.*` switches (formulation 7.3.1; data-schema section 6 rule 15)."""
from __future__ import annotations

import math

from ..errors import DataError

PARENT = "reserves.enabled"
TIEBREAK, RAMP_FORM, PROXY = "reserves.tiebreak_eps", "reserves.ramp_form", "reserves.online_proxy"
SUB_KEYS = ("reserves.products", "reserves.curve", TIEBREAK, RAMP_FORM, PROXY)
SWITCH_KEYS = (PARENT,) + SUB_KEYS
TIEBREAK_DEFAULT = 0.01                    # $/MW per h (formulation 7.3.16 B)
RAMP_FORMS = ("bound", "row")              # the default first (formulation 7.3.16 C)
VERSIONS = ("F-0.10",)
TABLES = ("reserve_products", "reserve_areas", "reserve_requirements", "reserve_requirements_meta",
          "reserve_eligibility", "ordc_curve")            # read, validated and hashed only when the switch is on


def tiebreak_eps(switches: dict) -> float:
    """eps_0 of the graded tie-break cost on awards, $/MW per h; 0 = no cost term."""
    value = switches.get(TIEBREAK, TIEBREAK_DEFAULT)
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value) or value < 0:
        raise DataError(f"switch {TIEBREAK} must be a finite number >= 0, got {value!r}")
    return float(value)


def ramp_form(switches: dict) -> str:
    """`bound`: a single-column ramp limit of a resource without build column is a column bound; `row`: always a row."""
    value = switches.get(RAMP_FORM, RAMP_FORMS[0])
    if value not in RAMP_FORMS:
        raise DataError(f"switch {RAMP_FORM} must be one of {RAMP_FORMS}, got {value!r}")
    return value


def _is_on(switches: dict, key: str) -> bool:
    """An on/off switch, off when absent (YAML 1.1 reads an unquoted on/off as a boolean)."""
    value = switches.get(key, "off")
    if value not in ("on", "off") and not isinstance(value, bool):
        raise DataError(f"switch {key} must be on or off, got {value!r}")
    return value in ("on", True)


def online_proxy(switches: dict) -> bool:
    """The rows `res_online`: a thermal unit holds reserve only against its own output (formulation 7.3.13)."""
    return _is_on(switches, PROXY)


def enabled(manifest: dict) -> bool:
    """Value of `reserves.enabled` after checking every `reserves.*` key."""
    switches = manifest.get("switches") or {}
    given = [k for k in switches if k in SWITCH_KEYS]
    if given and manifest["formulation_version"] not in VERSIONS:
        raise DataError(f"switch {given[0]} requires formulation_version in {VERSIONS}")
    on = _is_on(switches, PARENT)
    sub_keys = [k for k in given if k in SUB_KEYS]
    if sub_keys and not on:
        raise DataError(f"switch {', '.join(sub_keys)} is valid only with {PARENT} = on")
    tiebreak_eps(switches)
    ramp_form(switches)
    online_proxy(switches)
    if on and switches.get("tx.model", "transport") == "dcpf":
        raise DataError(f"switch {PARENT} = on is not implemented with tx.model = dcpf (formulation F9-3-7)")
    return on
