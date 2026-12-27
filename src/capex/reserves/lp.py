"""Columns, rows and coefficients of the block (formulation 7.3.4-7.3.6, 7.3.13), appended after every earlier block's.

`res_head[r]` replaces `gen_max[r]` of an eligible thermal or VRE resource in the same row positions, so the `gen_max`
coefficients and right-hand sides are written as before and the awards are added to them.

Mutation points: `grades` (M45, formulation 7.3.16 B) and `ramp_bounds` (M46, 7.3.16 C)."""
from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from ..data import T, Case

if TYPE_CHECKING:
    from ..model import Block

COLUMNS = ("res_q", "res_short")
ROWS = ("res_req", "res_ramp", "res_st_head", "res_st_soc", "res_online")
RAMP_REDUNDANT_GEN, RAMP_REDUNDANT_STORAGE = 1.0, 2.0     # rr x tau at which the ramp row cannot bind (F9-3-4)


def _hours(mask: np.ndarray, pt: tuple[tuple, tuple]) -> np.ndarray:
    """A static presence mask broadcast over (period, t)."""
    return np.broadcast_to(mask[..., None, None], (*mask.shape, len(pt[0]), T))


def ramp_members(case: Case) -> np.ndarray:
    """(R,K) bool: the `res_ramp` rows, one per distinct response time of a resource's products, labelled by the first
    product with it, unless the ramp limit cannot bind."""
    res = case.reserves
    out = np.zeros(res.eligible.shape, bool)
    limit = np.r_[np.full(len(case.gen.ids), RAMP_REDUNDANT_GEN), np.full(len(case.storage.ids), RAMP_REDUNDANT_STORAGE)]
    for r, k in zip(*np.nonzero(res.eligible)):
        first = not (out[r] & (res.tau == res.tau[k])).any()
        out[r, k] = first and res.ramp[r] * res.tau[k] < limit[r]
    return out


def bounded_ramps(case: Case) -> np.ndarray:
    """(R,K) bool: the ramp limits written as the upper bound of their one award column (7.3.16 C): a single product of
    the resource has tau <= tau_k, and the resource has no build column, so its capacity is data."""
    res = case.reserves
    within = res.eligible.astype(int) @ (res.tau[:, None] <= res.tau[None, :]).astype(int)      # (R,K) columns of the limit
    existing = np.r_[case.gen.status, case.storage.status] != "candidate"
    return ramp_members(case) & (within == 1) & existing[:, None] & (res.ramp_form == "bound")


def ramp_bounds(case: Case) -> np.ndarray:
    """(R,K) MW: rr tau_k K0 of every resource and product (storage: P0), the bound or right-hand side of `res_ramp`."""
    res = case.reserves
    return (res.ramp * np.r_[case.gen.k0, case.storage.p0])[:, None] * res.tau[None, :]


def grades(case: Case) -> np.ndarray:
    """(R,K) eps_{r,k} = eps_0 (1 + (n + kappa / |K|) / (2 N)): n is the 0-based position of r among the N eligible
    providers of product k in its area, kappa the position of k among the selected products (7.3.16 B.2)."""
    res = case.reserves
    zone = np.r_[case.gen.zone, case.storage.zone]
    out = np.zeros(res.eligible.shape)
    for k, a in zip(*np.nonzero(res.has_req)):
        listed = np.flatnonzero(res.eligible[:, k] & res.in_area[a][zone])
        place = np.arange(len(listed)) + k / len(res.products)
        out[listed, k] = res.tiebreak_eps * (1.0 + 0.5 * place / max(len(listed), 1))
    return out


def storage_providers(case: Case) -> np.ndarray:
    """Positions in `case.storage` of the storage resources with a `res_q` column."""
    return np.flatnonzero(case.reserves.eligible[len(case.gen.ids):].any(axis=1))


def online_units(case: Case) -> np.ndarray:
    """Positions in `case.gen` of the units with a `res_online` row (formulation 7.3.13)."""
    return np.flatnonzero(case.reserves.min_load[:len(case.gen.ids)] > 0)


def add_blocks(case: Case, cols, rows, pt: tuple[tuple, tuple]) -> None:
    res = case.reserves
    resources = (*case.gen.ids, *case.storage.ids)
    steps = np.arange(res.penalty.shape[2])[None, None, :] < res.n_steps[:, :, None]
    cols.add("res_q", ("resource", "product", "period", "t"), (resources, res.products, *pt), _hours(res.eligible, pt))
    cols.add("res_short", ("product", "reserve_area", "step_s", "period", "t"),
             (res.products, res.areas, tuple(range(1, steps.shape[2] + 1)), *pt), _hours(steps, pt))
    rows.add("res_req", ("product", "reserve_area", "period", "t"), (res.products, res.areas, *pt), _hours(res.has_req, pt))
    rows.add("res_ramp", ("resource", "product", "period", "t"), (resources, res.products, *pt),
             _hours(ramp_members(case) & ~bounded_ramps(case), pt))
    stores = tuple(np.asarray(case.storage.ids, dtype=object)[storage_providers(case)])
    for name in ("res_st_head", "res_st_soc"):
        rows.add(name, ("resource", "period", "t"), (stores, *pt))
    if res.online_proxy:
        rows.add("res_online", ("resource", "period", "t"),
                 (tuple(np.asarray(case.gen.ids, dtype=object)[online_units(case)]), *pt))


def _requirement_parts(case: Case, cb: dict[str, Block], rb: dict[str, Block], grid: tuple) -> list[tuple]:
    """res_req[k,a]: sum over k' of N, r in the area of q_{r,k'}, plus sum_s delta_s."""
    res, (p, t) = case.reserves, grid
    zone = np.r_[case.gen.zone, case.storage.zone]
    parts = []
    for k, a in zip(*np.nonzero(res.has_req)):
        row = rb["res_req"].idx(k, a, p, t)
        for r, k2 in zip(*np.nonzero(res.eligible & res.nests[:, k] & res.in_area[a][zone][:, None])):
            parts.append((row, cb["res_q"].idx(r, k2, p, t), 1.0))
        parts += [(row, cb["res_short"].idx(k, a, s, p, t), 1.0) for s in range(res.n_steps[k, a])]
    return parts


def _generator_parts(case: Case, cb: dict[str, Block], rb: dict[str, Block], grid: tuple) -> list[tuple]:
    """The awards of thermal and VRE units in the rows of `gen_max`, which become `res_head`."""
    p, t = grid
    return [(rb["gen_max"].idx(r, p, t), cb["res_q"].idx(r, k, p, t), 1.0)
            for r, k in zip(*np.nonzero(case.reserves.eligible[:len(case.gen.ids)]))]


def _ramp_parts(case: Case, cb: dict[str, Block], rb: dict[str, Block], grid: tuple) -> list[tuple]:
    """res_ramp[r,k]: sum_{tau_k' <= tau_k} q_{r,k'} - rr tau_k x <= rr tau_k K0 (x of generators, xP of storage)."""
    res, (p, t), n_g = case.reserves, grid, len(case.gen.ids)
    parts = []
    for r, k in zip(*np.nonzero(ramp_members(case) & ~bounded_ramps(case))):
        row = rb["res_ramp"].idx(r, k, p, t)
        parts += [(row, cb["res_q"].idx(r, k2, p, t), 1.0)
                  for k2 in np.flatnonzero(res.eligible[r] & (res.tau <= res.tau[k]))]
        build = cb["x"].idx(r) if r < n_g else cb["xP"].idx(r - n_g)
        parts.append((row, np.broadcast_to(build, row.shape), -res.ramp[r] * res.tau[k]))
    return parts


def _storage_parts(case: Case, cb: dict[str, Block], rb: dict[str, Block], grid: tuple) -> list[tuple]:
    """res_st_head[r]: d - c + sum_k q - xP <= P0; res_st_soc[r]: sum_k sigma_k / eta_d q - e <= 0."""
    res, st, (p, t), n_g = case.reserves, case.storage, grid, len(case.gen.ids)
    parts = []
    for i, s in enumerate(storage_providers(case)):
        head, soc = rb["res_st_head"].idx(i, p, t), rb["res_st_soc"].idx(i, p, t)
        parts += [(head, cb["dis"].idx(s, p, t), 1.0), (head, cb["ch"].idx(s, p, t), -1.0),
                  (head, np.broadcast_to(cb["xP"].idx(s), head.shape), -1.0), (soc, cb["soc"].idx(s, p, t), -1.0)]
        for k in np.flatnonzero(res.eligible[n_g + s]):
            award = cb["res_q"].idx(n_g + s, k, p, t)
            parts += [(head, award, 1.0), (soc, award, res.sigma[k] / st.eta_d[s])]
    return parts


def _online_parts(case: Case, cb: dict[str, Block], rb: dict[str, Block], grid: tuple) -> list[tuple]:
    """res_online[r]: sum_k q - (1/m - 1) g <= 0 (the right-hand side is the default of a row)."""
    res, (p, t) = case.reserves, grid
    parts = []
    for i, r in enumerate(online_units(case)):
        row = rb["res_online"].idx(i, p, t)
        parts += [(row, cb["res_q"].idx(r, k, p, t), 1.0) for k in np.flatnonzero(res.eligible[r])]
        parts.append((row, cb["g"].idx(r, p, t), 1.0 - 1.0 / res.min_load[r]))
    return parts


def matrix_parts(case: Case, cols, rows) -> list[tuple]:
    grid = tuple(np.indices((len(case.periods), T)))
    cb, rb = cols.blocks, rows.blocks
    return [part for build in (_requirement_parts, _generator_parts, _ramp_parts, _storage_parts, _online_parts)
            for part in build(case, cb, rb, grid)]


def costs(case: Case, cols, c: np.ndarray) -> None:
    """Z_res = sum w P_{k,a,s} delta and Z_tb = sum w eps_{r,k} q; `case.w` already holds omega_y under multi."""
    cols.blocks["res_q"].put(c, case.w[:, None] * grades(case)[:, :, None, None])
    cols.blocks["res_short"].put(c, case.w[:, None] * case.reserves.penalty[:, :, :, None, None])


def col_bounds(case: Case, cols, hi: np.ndarray) -> None:
    """delta_s <= Delta_s below the deepest step; the deepest step has no upper bound (F9-0-1). An award carries its ramp
    limit where that is a bound (7.3.16 C)."""
    res = case.reserves
    width = res.widths(case.demand)
    deepest = np.arange(width.shape[2])[None, None, :] == res.n_steps[:, :, None] - 1
    cols.blocks["res_short"].put(hi, np.where(deepest[..., None, None], np.inf, width))
    cols.blocks["res_q"].put(hi, np.where(bounded_ramps(case), ramp_bounds(case), np.inf)[:, :, None, None])


def row_bounds(case: Case, rows, lo: np.ndarray, hi: np.ndarray) -> None:
    res, st, rb = case.reserves, case.storage, rows.blocks
    rb["res_req"].put(lo, res.widths(case.demand).sum(axis=2))
    rb["res_req"].put(hi, np.inf)
    rb["res_ramp"].put(hi, ramp_bounds(case)[:, :, None, None])
    rb["res_st_head"].put(hi, st.p0[storage_providers(case)][:, None, None])


def split_head(case: Case, rows) -> None:
    """Relabel the `gen_max` rows of eligible units as `res_head` (declared replacement, A4)."""
    eligible = case.reserves.eligible[:len(case.gen.ids)].any(axis=1)
    if not eligible.any():
        return
    block = rows.blocks["gen_max"]
    present = np.broadcast_to(~eligible[:, None, None], block.shape)
    rows.split("gen_max", "res_head", block.dims, block.ids, present, block.offset)
