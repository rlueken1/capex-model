"""`reserves.*` switches (formulation 7.3.1; data-schema section 6 rule 15). `reserves.online_proxy` is not built yet:
it is not in the allowlist, so the loader rejects the key whatever its value."""
from __future__ import annotations

from ..errors import DataError

PARENT = "reserves.enabled"
SELECTORS = ("reserves.products", "reserves.curve")
SWITCH_KEYS = (PARENT,) + SELECTORS
VERSIONS = ("F-0.10",)
TABLES = ("reserve_products", "reserve_areas", "reserve_requirements", "reserve_requirements_meta",
          "reserve_eligibility", "ordc_curve")            # read, validated and hashed only when the switch is on


def enabled(manifest: dict) -> bool:
    """Value of `reserves.enabled` after checking every `reserves.*` key (YAML 1.1 reads an unquoted on/off as a boolean)."""
    switches = manifest.get("switches") or {}
    given = [k for k in switches if k in SWITCH_KEYS]
    if given and manifest["formulation_version"] not in VERSIONS:
        raise DataError(f"switch {given[0]} requires formulation_version in {VERSIONS}")
    value = switches.get(PARENT, "off")
    if value not in ("on", "off") and not isinstance(value, bool):
        raise DataError(f"switch {PARENT} must be on or off, got {value!r}")
    on = value in ("on", True)
    selectors = [k for k in given if k in SELECTORS]
    if selectors and not on:
        raise DataError(f"switch {selectors[0]} is valid only with {PARENT} = on")
    if on and switches.get("tx.model", "transport") == "dcpf":
        raise DataError(f"switch {PARENT} = on is not implemented with tx.model = dcpf (formulation F9-3-7)")
    return on
