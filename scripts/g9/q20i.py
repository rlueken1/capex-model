"""Q20i, scarcity rent as a range (docs/benchmarks.md section 6.1; docs/gates/gate-9.md section 7). Pure arithmetic.

Z^op(d) = operating cost of FY(16) (variable + unserved + reserve shortage cost, $/yr) with the pk capacity changed by d MW.
R^- = Z^op(-1) - Z^op(0), R^+ = Z^op(0) - Z^op(+1) ($/MW-yr). Convexity of an LP value function gives R^- >= R^+.
(a) distance max(0, R^+ - C^fix, C^fix - R^-) <= 0.15 C^fix; (b) width (R^- - R^+) / C^fix <= 0.30. Pass = (a) and (b).
"""
from __future__ import annotations

import pandas as pd

DISTANCE_MAX, WIDTH_MAX = 0.15, 0.30
CONVEX_REL = 1e-9                     # solver noise in a difference of objectives, relative to Z^op(0)
OP_COMPONENTS = ("Z_var", "Z_use", "reserve_shortage")
OTHER_COMPONENTS = ("Z0", "Z_inv", "reserve_tiebreak")          # the tie-break cost is not a system cost (formulation 7.3.16 B.3)


def q20i(z_minus: float, z_zero: float, z_plus: float, cfix_usd_mw_yr: float, delta_mw: float = 1.0,
         convex_tol: float | None = None) -> dict:
    """Ranges, distance, width, pass flags and the convexity check. `convex_tol` is in $/MW-yr (default CONVEX_REL * |Z^op(0)|
    / delta). A convexity violation is a bug: `ok` is then False whatever the range says."""
    if not (cfix_usd_mw_yr > 0 and delta_mw > 0):
        raise ValueError("cfix_usd_mw_yr and delta_mw must be positive")
    r_minus = (z_minus - z_zero) / delta_mw
    r_plus = (z_zero - z_plus) / delta_mw
    tol = CONVEX_REL * max(abs(z_zero), 1.0) / delta_mw if convex_tol is None else convex_tol
    convex = r_minus >= r_plus - tol
    distance = max(0.0, r_plus - cfix_usd_mw_yr, cfix_usd_mw_yr - r_minus) / cfix_usd_mw_yr
    width = (r_minus - r_plus) / cfix_usd_mw_yr
    pass_a, pass_b = distance <= DISTANCE_MAX, width <= WIDTH_MAX
    return dict(r_minus=r_minus, r_plus=r_plus, cfix=cfix_usd_mw_yr, distance=distance, width=width, pass_a=bool(pass_a),
                pass_b=bool(pass_b), convex=bool(convex), convex_tol=tol, ok=bool(pass_a and pass_b and convex))


def z_op(objective: pd.DataFrame) -> float:
    """Variable + unserved + reserve shortage cost [$/yr] from a run's `objective` table. An unknown component is an error
    (it may or may not be an operating cost), and the components must add up to `total`."""
    by = objective.groupby("component")["value_usd_yr"].sum()
    unknown = set(by.index) - set(OP_COMPONENTS) - set(OTHER_COMPONENTS) - {"total"}
    if unknown:
        raise ValueError(f"unknown objective components: {sorted(unknown)}")
    parts = by.drop("total", errors="ignore").sum()
    if "total" in by.index and abs(parts - by["total"]) > 1e-6 * max(abs(by["total"]), 1.0):
        raise ValueError(f"objective components sum to {parts}, total is {by['total']}")
    return float(sum(by.get(c, 0.0) for c in OP_COMPONENTS))


def pk_deltas(capacity: pd.DataFrame, resources: pd.DataFrame, tech: str, delta_mw: float) -> dict[str, float]:
    """MW to add to each resource of a fixed fleet. `capacity` is the capacity table of the run whose builds were fixed
    (X(16)); `resources` the fixed fleet's resource table. The split is in proportion to the new MW of the `tech` resources
    (by resource, so by zone). If that run built none: equal shares over the zones that hold a `tech` resource, on the
    largest one of each zone."""
    fleet = resources[resources["tech"].astype(str) == tech]
    new = capacity.set_index("resource_id")["new_mw"]
    weight = fleet["resource_id"].map(new).fillna(0.0).clip(lower=0.0)
    weight.index = fleet["resource_id"]
    weight = weight[weight > 1e-9]
    if weight.empty:
        if fleet.empty:
            raise ValueError(f"no resource of tech {tech!r} in the fixed fleet")
        largest = fleet.sort_values("k0_mw", ascending=False, kind="stable").drop_duplicates("zone")
        weight = pd.Series(1.0, index=largest["resource_id"])
    out = {str(r): float(delta_mw * w / weight.sum()) for r, w in weight.items()}
    k0 = fleet.set_index("resource_id")["k0_mw"]
    short = [r for r, d in out.items() if k0[r] + d < -1e-12]
    if short:
        raise ValueError(f"delta {delta_mw} MW would make capacity negative at {short}")
    return out


# TODO (carried from G9-11, needed for storage value/MW): the same test on battery power (+-1 MW of k0_mw) and battery energy (+-1 MWh of e0_mwh); `pk_deltas`
# covers the power column only.
