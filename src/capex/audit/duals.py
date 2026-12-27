"""Hooks 1-3: balance residuals, raw and economic duals, binding report."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from ..model import Block, RaggedBlock
from ..storage_link import linking, unlinked
from .solved import Solved

# bound family label -> (column block, side)
BOUND_FAMILIES = {"x_ub": ("x", "hi"), "xP_ub": ("xP", "hi"), "xE_ub": ("xE", "hi"), "flow_ub": ("flow", "hi"),
                  "flow_lb": ("flow", "lo"), "use_ub": ("use", "hi")}


RAMP_FAMILY = ("res_ramp", "res_q")     # a ramp limit written as the bound of an award column keeps the row's label (7.3.16 C)


@dataclass(frozen=True)
class Economics:
    """Economic duals of formulation section 3 (all >= 0 in normal operation)."""
    pi: np.ndarray        # (Z,P,T) energy price, $/MWh
    rho: np.ndarray       # (G,P,T) capacity scarcity rent per available MW-hour
    rho_p: np.ndarray     # (S,P,T) storage power rent
    rho_e: np.ndarray     # (S,P,T) storage energy rent (0 for linked storage)
    rho_e_block: np.ndarray  # (S,J) linked storage energy rent per real block, rho^E_{r,j} = -y (formulation 7.2; J = 0 if none)
    v: np.ndarray         # (S,P,T) water value, $/MWh stored
    mu_link: np.ndarray   # (L,P,T) signed congestion rent pi_e - pi_o
    mu_use: np.ndarray    # (Z,P,T) blackout rent (use_ub), <= 0 side only


def nodal_price(sv: Solved) -> np.ndarray:
    """pi_{n,p,t}: dual of a unit injection at n, $/MWh. Sums coefficient x dual over every row that touches the
    column use[n]: `bal` (transport, angle form) or `bal_sys` + `ptdf_flow` (PTDF form, formulation 7.4a.5)."""
    use = sv.lp.cols["use"]
    touching = sv.lp.a[:, use.offset:use.offset + use.size]
    return (touching.T @ sv.y).reshape(use.shape) / sv.case.w[None, :, None]


def energy_rents(sv: Solved, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(rho^E per hour (S,P,T), rho^E per real block (S,J)): `st_emax` for unlinked storage, `st_link_hi` for linked (7.2)."""
    link = linking(sv.case)
    hourly = np.zeros(sv.var("soc").shape)
    hourly[unlinked(len(sv.case.storage.ids), link)] = -sv.row_dual("st_emax") / w
    block = np.zeros((hourly.shape[0], link.n_blocks if link else 0))
    if link:
        block[link.res] = -sv.row_dual("st_link_hi")
    return hourly, block


def head_dual(sv: Solved) -> np.ndarray:
    """Raw dual of the capacity row of every generator-hour: `gen_max`, or `res_head` where it replaces it (7.3.7)."""
    dual = sv.row_dual("gen_max")
    return dual + sv.row_dual("res_head") if "res_head" in sv.lp.rows else dual


def economic_duals(sv: Solved) -> Economics:
    w = sv.case.w[None, :, None]
    rho_e, rho_e_block = energy_rents(sv, w)
    return Economics(
        pi=nodal_price(sv), rho=-head_dual(sv) / w, rho_p=-sv.row_dual("st_pwr") / w,
        rho_e=rho_e, rho_e_block=rho_e_block, v=-sv.row_dual("st_soc") / w, mu_link=-sv.col_dual("flow") / w,
        mu_use=-np.minimum(sv.col_dual("use"), 0.0) / w)


def balance_residuals(sv: Solved) -> np.ndarray:
    """LHS - D of `bal` recomputed from the primal solution and case data, unscaled MW, shape (Z,P,T)."""
    case, gen, st, lk = sv.case, sv.case.gen, sv.case.storage, sv.case.links
    lhs = sv.var("use").copy()
    np.add.at(lhs, gen.zone, sv.var("g"))
    np.add.at(lhs, st.zone, sv.var("dis") - sv.var("ch"))
    np.add.at(lhs, lk.end, sv.var("flow"))
    np.add.at(lhs, lk.origin, -sv.var("flow"))
    return lhs - case.demand


def _frame(block: Block, **columns: np.ndarray) -> pd.DataFrame:
    return block.frame().assign(**{k: block.members(v) for k, v in columns.items()})


def _bound_families(sv: Solved) -> dict[str, tuple[str, str]]:
    """The bound families of this LP: the ramp bounds of the awards only where the LP has some."""
    label, col = RAMP_FAMILY
    blk = sv.lp.cols.get(col)
    bounded = blk is not None and np.isfinite(blk.members(blk.view(sv.col_hi))).any()
    return BOUND_FAMILIES | ({label: (col, "hi")} if bounded else {})


def raw_duals(sv: Solved) -> pd.DataFrame:
    """Canonical raw duals per row family and per bound family, with slack and weight (hook 2)."""
    frames = [_frame(b, dual=sv.row_dual(n), slack=sv.row_slack(n), weight=sv.weights(b)) for n, b in sv.lp.rows.items()]
    for label, (col, side) in _bound_families(sv).items():
        blk, x, s = sv.lp.cols[col], sv.var(col), sv.col_dual(col)
        bound = blk.view(sv.col_hi if side == "hi" else sv.col_lo)
        dual = np.minimum(s, 0.0) if side == "hi" else np.maximum(s, 0.0)
        slack = np.abs(bound - x)
        finite = blk.members(np.isfinite(bound))
        frame = _frame(blk, dual=dual, slack=slack, weight=sv.weights(blk))[finite]
        frames.append(frame.assign(label=label))
    return pd.concat([*frames, *_theta_reduced_costs(sv)], ignore_index=True)


def _theta_reduced_costs(sv: Solved) -> list[pd.DataFrame]:
    """Angle reduced costs ($/rad-yr, formulation 6.1 S4). They are 0 at every optimum, so rows are listed only where
    nonzero (a mutation or a non-optimal basis); the unscaling uses k_theta = 1."""
    if "theta" not in sv.lp.cols:
        return []
    blk, rc = sv.lp.cols["theta"], sv.col_dual("theta")
    frame = _frame(blk, dual=rc, slack=np.full(rc.shape, np.nan), weight=sv.weights(blk))
    return [frame[(rc != 0.0).ravel()]]


def reduced_costs(sv: Solved) -> pd.DataFrame:
    """Column reduced costs s_j (and primal value) for every column family."""
    return pd.concat([_frame(b, value=sv.var(n), reduced_cost=sv.col_dual(n)) for n, b in sv.lp.cols.items()],
                     ignore_index=True)


def economic_table(sv: Solved, eco: Economics) -> pd.DataFrame:
    """Hourly prices and balance residuals per (zone, period, t) (output zone_hourly)."""
    blk = sv.lp.cols["use"]
    return _frame(blk, demand_mw=sv.case.demand, unserved_mw=sv.var("use"), lmp_usd_mwh=eco.pi,
                  bal_residual_mw=balance_residuals(sv), weight_hours=sv.weights(blk)).drop(columns="label")


def _binding_rows(sv: Solved, tol: float) -> list[tuple[str, str | None, np.ndarray, np.ndarray]]:
    """(family, column block of a bound family or None, binding mask, weights) over members whose bound is present."""
    out = []
    for name, blk in sv.lp.rows.items():
        binding, weights = sv.row_slack(name) <= tol, sv.weights(blk)
        if isinstance(blk, RaggedBlock):              # absent members of a ragged family are not rows
            binding, weights = blk.members(binding), blk.members(weights)
        out.append((name, None, binding, weights))
    for label, (col, side) in _bound_families(sv).items():
        blk = sv.lp.cols[col]
        lo, hi = blk.view(sv.col_lo), blk.view(sv.col_hi)
        bound = hi if side == "hi" else lo
        # a bound of zero (xmax=0, D=0, NTC=0) is trivially binding and carries no information
        present = np.isfinite(bound) & ((hi > 0) if side == "hi" else (lo < 0))
        slack = np.abs(bound - sv.var(col))
        out.append((label, col, present & (slack <= tol), np.where(present, sv.weights(blk), 0.0)))
    return out


def binding_report(sv: Solved) -> pd.DataFrame:
    """Per label family: count and w_p-weighted share of binding rows/bounds (hook 3)."""
    tol = sv.case.tolerances.binding_slack
    families: dict[str, np.ndarray] = {}              # members, binding members, their weight, total weight
    for name, col, binding, weights in _binding_rows(sv, tol):
        n_members = binding.size if col is None else np.count_nonzero(weights)
        part = np.array([n_members, binding.sum(), (weights * binding).sum(), weights.sum()], float)
        families[name] = families.get(name, 0.0) + part          # `res_ramp` may hold rows and bounds
    return pd.DataFrame([{"family": name, "n_rows": int(n), "n_binding": int(b),
                          "weighted_share_binding": float(share / total) if total else 0.0}
                         for name, (n, b, share, total) in families.items()])


def binding_bounds(sv: Solved) -> pd.DataFrame:
    """List of binding bounds (x_ub, xP_ub, xE_ub, flow_*, use_ub, res_ramp where a bound) with their members."""
    tol = sv.case.tolerances.binding_slack
    frames = []
    for name, col, binding, _ in _binding_rows(sv, tol):
        if col is not None and binding.any():
            blk = sv.lp.cols[col]
            frames.append(blk.frame()[blk.members(binding)].assign(label=name))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=["label"])
