"""Health family `my` (formulation 7.0.7, checks a-e) and the multi-year warnings (data-schema 6 rule 13). Expected
values come from case data through `recompute`, never from matrix coefficients or `capex.econ`."""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..audit import report
from ..audit.solved import Solved
from ..data import days_in_year
from .data import BUILD_BLOCKS
from .lp import CAP_BLOCKS
from .recompute import Recomputed, alive, lives
from .rents import Rents

TOL_WEIGHT = 1e-9
TOL_OMEGA = 1e-12
TOL_ZERO_PROFIT = 1e-6
TOL_CAPACITY = 1e-6
TOL_DECOMPOSITION = 1e-9
OMEGA_RATIO_WARN = 1e2


def _rel(value: np.ndarray, expected: np.ndarray) -> float:
    return float((np.abs(value - expected) / np.maximum(np.abs(expected), 1e-300)).max(initial=0.0))


def weights(sv: Solved, own: Recomputed) -> dict:
    """(a) sum w = D/3 (window rule: <=) and the `use` objective coefficient = omega_y w_p VOLL."""
    case = sv.case
    w, target = np.stack([c.w for c in case.my.cases]), days_in_year(case.model_year) / 3      # w_{y,p} (7.0.12 item 3)
    window = case.ts is None and bool((w.sum(axis=1) < target).all()) and bool((w == 1.0).all())
    identity = 0.0 if window else float(np.abs(w.sum(axis=1) - target).max()) / target
    block = sv.lp.cols["use"]
    used = block.view(sv.lp.c * sv.lp.col_scale) / (sv.lp.scaling.k_c * sv.lp.scaling.s_obj)
    expected = (own.omega[:, None] * w)[None, :, :, None] * case.voll
    worst = max(identity, _rel(used, np.broadcast_to(expected, used.shape)))
    return report._check("my.weights", "my", worst, TOL_WEIGHT, "sum w = D/3 and use coefficient = omega w VOLL")


def omega(sv: Solved, own: Recomputed, builds: pd.DataFrame) -> dict:
    """(b) omega_k, PVA and Omega by the geometric closed form vs the values used."""
    my = sv.case.my
    worst = _rel(my.omega, own.omega)
    table = builds.set_index(["column", "resource_id", "vintage"]).sort_index()
    for name in BUILD_BLOCKS:
        b, family = my.builds[name], own.families[name]
        for i in np.flatnonzero(b.candidate):
            here = b.present[i]
            used = table.loc[(name, b.ids[i])].loc[list(np.asarray(my.vintages)[here])]
            worst = max(worst, _rel(used["pva"].to_numpy(float), family.pva[i, here]),
                        _rel(used["omega_life"].to_numpy(float), family.omega_life[i, here]))
    return report._check("my.omega", "my", worst, TOL_OMEGA, "omega, PVA, Omega vs closed form, relative")


def capacity(sv: Solved, builds: pd.DataFrame, table: pd.DataFrame) -> dict:
    """(c) K0 + sum_v s x from builds.csv and the case lives vs capacity_by_year.csv and the K, P, E columns."""
    my, case = sv.case.my, sv.case
    existing = case.lp_tables["existing_by_year"].set_index(["resource_id", "year"])
    x = builds.set_index(["column", "resource_id", "vintage"])["x"].sort_index()
    totals = table.set_index(["column", "resource_id", "year"])["total"].sort_index()
    years, worst = list(my.cfg.years), 0.0
    for name in BUILD_BLOCKS:
        b = my.builds[name]
        survival = alive(case, b.ids)
        for i, rid in enumerate(b.ids):
            expected = existing.loc[rid].loc[years]["e0_mwh" if name == "xE" else "k0_mw"].to_numpy(float)
            if b.candidate[i]:
                here = b.present[i]
                built = x.loc[(name, rid)].loc[list(np.asarray(my.vintages)[here])].to_numpy(float)
                expected = expected + built @ survival[i, here]
            worst = max(worst, float(np.abs(totals.loc[(name, rid)].loc[years].to_numpy(float) - expected).max()))
            if b.candidate[i] and CAP_BLOCKS[name] in sv.lp.cols:
                column = sv.var(CAP_BLOCKS[name])[int(b.candidate[:i].sum())]
                worst = max(worst, float(np.abs(column - expected).max()))
    return report._profile_check(sv, "my.capacity", "my", worst, TOL_CAPACITY, "K0 + surviving builds vs capacity, MW/MWh")


def _identity_gap(sv: Solved, own: Recomputed, rent: Rents) -> float:
    """max |-S y_acc - omega_y R_{r,y}| / c_{r,v=y} (N >= 2: the `cap_acc` rows exist)."""
    if "cap_acc" not in sv.lp.rows:
        return 0.0
    builds = sv.case.my.builds
    pv_rent = np.concatenate([(own.omega * rent.by_year[n])[builds[n].candidate] for n in BUILD_BLOCKS])
    own_vintage = sv.case.my.year_pos
    cost = np.concatenate([own.families[n].cost[builds[n].candidate][:, own_vintage] for n in BUILD_BLOCKS])
    return float((np.abs(-sv.row_dual("cap_acc") - pv_rent) / np.maximum(np.abs(cost), 1.0)).max(initial=0.0))


def zero_profit(sv: Solved, own: Recomputed, rent: Rents, builds: pd.DataFrame) -> dict:
    """(d) PV zero profit per vintage with R from the hourly duals and c_{r,v} recomputed, plus the `cap_acc` identity."""
    my = sv.case.my
    worst, where = _identity_gap(sv, own, rent), "cap_acc dual identity"
    status = builds.set_index(["column", "resource_id", "vintage"])["status"]
    for name in BUILD_BLOCKS:
        b, cost = my.builds[name], own.families[name].cost
        for i in np.flatnonzero(b.candidate):
            for j, v in enumerate(my.vintages):
                if b.fixed[i, j] or not b.present[i, j] or b.xmax[i, j] <= sv.case.tolerances.tol_q_abs_mw:
                    continue                       # a fixed column has both bounds active: no condition (7.0.11 item 7)
                diff = float(rent.effective[name][i, j] - cost[i, j])
                side = status[(name, b.ids[i], v)]
                gap = abs(diff) if side == "interior" else max(diff if side == "at_zero" else -diff, 0.0)
                if gap / max(abs(cost[i, j]), 1.0) > worst:
                    worst, where = gap / max(abs(cost[i, j]), 1.0), f"{name}[{b.ids[i]},{v}] {side}"
    return report._check("my.zero_profit", "my", worst, TOL_ZERO_PROFIT, f"PV rent vs c_(r,v), worst: {where}")


def decomposition(sv: Solved, pv_cost: pd.DataFrame, objective: pd.DataFrame) -> dict:
    """(e) the PV parts of pv_cost_by_year.csv, its total row and objective.csv each sum to Z (+ PV Z0)."""
    z = sv.z_total
    sums = [pv_cost.loc[pv_cost["component"] != "total", "pv_usd"].sum(),
            pv_cost.loc[pv_cost["component"] == "total", "pv_usd"].sum(),
            objective.loc[objective["component"] != "total", "pv_usd"].sum()]
    worst = max(abs(s - z) for s in sums) / max(abs(z), 1.0)
    return report._check("my.decomposition", "my", worst, TOL_DECOMPOSITION, f"PV by year vs Z {z:.6f}")


def omega_ratio(value: float) -> dict:
    return {"check_id": "my.omega_ratio", "family": "my", "status": "warn" if value > OMEGA_RATIO_WARN else "pass",
            "value": value, "tolerance": OMEGA_RATIO_WARN, "detail": "max omega / min omega over model years"}


def tech_life_span(sv: Solved) -> list[dict]:
    """Warning row only when a candidate's technical life is not a multiple of every span (start-of-span rule)."""
    my = sv.case.my
    life = lives(sv.case)["life"]
    spans = [int(s) for s in my.spans if np.isfinite(s)]
    ids = [rid for name in ("x", "xP") for rid, c in zip(my.builds[name].ids, my.builds[name].candidate) if c]
    odd = [rid for rid in ids if any(int(life[rid]) % s for s in spans)]
    if not odd:
        return []
    return [{"check_id": "my.tech_life_span", "family": "my", "status": "warn", "value": float(len(odd)), "tolerance": 0.0,
             "detail": f"tech_life_yr not a multiple of the spans (start-of-span rule): {odd}"}]
