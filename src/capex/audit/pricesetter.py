"""Hook 7: price-setter algorithm (formulation section 4). Requires a basic solution."""
from __future__ import annotations

from dataclasses import dataclass
from typing import NamedTuple

import numpy as np
import pandas as pd
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from .. import F06_FORMULATIONS, F010_FORMULATIONS
from .duals import Economics
from .reserve_setter import Members, ReserveSetter
from .solved import Solved

CLASS_ORDER = ["VOLL", "VOLL_BLACKOUT", "MARGINAL_UNIT", "STORAGE_DIS", "STORAGE_CH", "TIE_AT_BOUND", "CAPACITY_RENT"]
PRIMARY_NAME = {"VOLL_BLACKOUT": "VOLL"}


class _Class(NamedTuple):
    """One candidate class: where its condition holds, where it also passes its price check, and its setters."""
    name: str
    cond: np.ndarray        # (Z,P,T)
    ok: np.ndarray          # (Z,P,T) condition holds and every candidate passes the price check
    setters: np.ndarray     # (Z,R,P,T) bool over the class's resource index set
    kind: str               # "gen" | "storage" | "zone" | "resource" (generators then storage, F-0.6 TIE_AT_BOUND/CAPACITY_RENT)
    cost: np.ndarray | None = None   # (R,P,T) setter cost of a "resource" pool (storage: discharge or charge cost)


class _Interval(NamedTuple):
    """CAPACITY_RENT price interval (Z,P,T) and the build status of generators."""
    lo: np.ndarray
    hi: np.ndarray
    rent: np.ndarray        # (Z,G,P,T) rent set S: at-cap units in the island with rho > tol_pi
    invest: np.ndarray      # (G,) interior build (0 < x < xmax)
    tie_ok: np.ndarray | None = None   # (Z,P,T) TIE_AT_BOUND hours that report [lo, hi] (F-0.10 amendment 1); None before F-0.10


class LoopRow(NamedTuple):
    """CONGESTION_LOOP setter data of one bus-hour (formulation 7.4a.7), built by `loopsetter`."""
    ids: list[str]
    techs: list[str]
    fuels: list[str]
    zones: list[str]        # bus of each marginal member
    costs: np.ndarray       # c_m of each member
    alpha: np.ndarray       # alpha_{n,m} per member (empty in case (c))
    cost: float             # setter_cost: sum alpha c (case (c): price_lo)
    lo: float
    hi: float
    case: str               # "unique" | "weights_nonunique" | "interval"
    failed: int = 0         # case (c): interval sides that ended in a failed solve (NaN)
    storage_rows: int = 0   # case (c): S2 storage rows in the interval LP


@dataclass(frozen=True)
class PriceSetter:
    table: pd.DataFrame
    summary: pd.DataFrame
    link_issues: pd.DataFrame
    unexplained: int
    link_inconsistent: int
    islands: np.ndarray     # (Z,P,T)
    loop: pd.DataFrame | None = None   # price_setter_loop (dcpf only)
    loop_interval: int = 0             # price_setter.loop_interval value (dcpf only)
    storage_rows_used: bool = False    # an S2 storage row entered some interval LP
    reserve: pd.DataFrame | None = None   # reserve_price_setter (reserves.enabled only)


def _components(edges: np.ndarray, origin: np.ndarray, end: np.ndarray, n_zones: int) -> np.ndarray:
    """Island labels (Z,P,T): zones joined by links whose price gap is within tolerance, found once per set of links."""
    patterns, where = np.unique(edges.reshape(len(edges), int(np.prod(edges.shape[1:]))), axis=1, return_inverse=True)
    labels = np.empty((n_zones, patterns.shape[1]), dtype=int)
    for i, on in enumerate(patterns.T):
        graph = coo_matrix((np.ones(on.sum()), (origin[on], end[on])), shape=(n_zones, n_zones))
        labels[:, i] = connected_components(graph, directed=False)[1]
    return labels[:, where].reshape(n_zones, *edges.shape[1:])


def _link_state(sv: Solved, eco: Economics, tol_pi: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(price gap beyond tolerance, link at a bound, link inconsistent) per (l,p,t); step 0 of section 4."""
    lk, tol = sv.case.links, sv.case.tolerances
    gap = eco.pi[lk.end] - eco.pi[lk.origin]
    tol_l = np.maximum(tol_pi[lk.end], tol_pi[lk.origin])
    flow = sv.var("flow")
    tq = tol.tol_q_abs_mw
    at_high = flow >= lk.f_plus[:, None, None] - tq
    at_low = flow <= -lk.f_minus[:, None, None] + tq
    separated = np.abs(gap) > tol_l
    consistent = np.where(gap > 0, at_high, at_low) & (np.abs(eco.mu_link - gap) <= tol_l)
    return separated, at_high | at_low, separated & ~consistent


def _gen_class(name: str, cond_g: np.ndarray, pc: np.ndarray, inisl: np.ndarray) -> _Class:
    """Class over generators: cond_g (G,P,T), price check pc (Z,G,P,T), island membership inisl (Z,G,P,T)."""
    cand = inisl & cond_g[None]
    cond = cand.any(axis=1)
    return _Class(name, cond, cond & ~(cand & ~pc).any(axis=1), cand & pc, "gen")


def _storage_class(name: str, cond_s: np.ndarray, pc: np.ndarray, inisl: np.ndarray) -> _Class:
    cand = inisl & cond_s[None]
    cond = cand.any(axis=1)
    return _Class(name, cond, cond & ~(cand & ~pc).any(axis=1), cand & pc, "storage")


class _StorageBound(NamedTuple):
    """Storage at its power bound (formulation 4 "Storage at a power bound", F-0.6): costs and class membership, (S,P,T)/(Z,S,P,T)."""
    cost: np.ndarray        # (S,P,T) k^dis where discharging at the bound, else k^ch
    tie: np.ndarray         # (Z,S,P,T) TIE_AT_BOUND candidates: at bound, flowing, price within tol of that cost
    rent: np.ndarray        # (Z,S,P,T) CAPACITY_RENT at-cap units with power rent above tolerance
    at_cap: np.ndarray      # (Z,S,P,T) discharging at the bound, in the island
    k_dis: np.ndarray       # (S,P,T)
    invest: np.ndarray      # (S,) interior power build


def _storage_bound(sv: Solved, eco: Economics, isl: np.ndarray, tol_pi: np.ndarray,
                   res: ReserveSetter | None = None) -> _StorageBound:
    st, tol = sv.case.storage, sv.case.tolerances
    ch, dis, xp = sv.var("ch"), sv.var("dis"), sv.var("xP")
    p_cap = (st.p0 + xp)[:, None, None]
    tq = np.maximum(tol.tol_q_abs_mw, tol.tol_q_rel * p_cap)
    at_bound = ch + dis >= p_cap - tq
    rho_p = eco.rho_p
    if res is not None:                           # reserves: a priced award uses power too (formulation 7.3.9)
        at_bound = at_bound | (dis - ch + res.q_hat[res.n_gen:] >= p_cap - tq)
        rho_p = rho_p + res.mu_h
    dis_b, ch_b = at_bound & (dis > tq), at_bound & (ch > tq)
    k_dis = st.vom[:, None, None] + eco.v / st.eta_d[:, None, None]
    k_ch = st.eta_c[:, None, None] * eco.v
    inisl = (isl[:, None] == isl[st.zone][None])
    pi_z, tpi_z = eco.pi[:, None], tol_pi[:, None]
    tie = inisl & ((dis_b[None] & (np.abs(pi_z - k_dis[None]) <= tpi_z)) | (ch_b[None] & (np.abs(pi_z - k_ch[None]) <= tpi_z)))
    at_cap = inisl & dis_b[None]
    rent = at_cap & (rho_p > tol_pi[st.zone])[None]
    invest = (xp > tq[:, 0, 0]) & (xp < st.xp_max - tq[:, 0, 0])
    return _StorageBound(np.where(dis_b, k_dis, k_ch), tie, rent, at_cap, k_dis, invest)


def _classes(sv: Solved, eco: Economics, isl: np.ndarray, tol_pi: np.ndarray,
             res: ReserveSetter | None = None) -> tuple[list[_Class], _Interval]:
    case, gen, st, tol = sv.case, sv.case.gen, sv.case.storage, sv.case.tolerances
    pi, pi_z = eco.pi, eco.pi[:, None]
    tpi_z = tol_pi[:, None]
    g, x = sv.var("g"), sv.var("x")
    cap = gen.avail * (gen.k0 + x)[:, None, None]
    tq = np.maximum(tol.tol_q_abs_mw, tol.tol_q_rel * (gen.k0 + x))[:, None, None]
    used = g if res is None else g + res.q_hat[:res.n_gen]      # priced awards use capacity (formulation 7.3.9)
    present, interior = cap > tq, (g > tq) & (used < cap - tq)
    at_cap, room = present & (used >= cap - tq), present & (used < cap - tq)
    isl_g = isl[gen.zone]
    inisl_g = isl[:, None] == isl_g[None]                                     # (Z,G,P,T)
    near_mc = np.abs(pi_z - gen.mc[None]) <= tpi_z
    # storage
    ch, dis, xp = sv.var("ch"), sv.var("dis"), sv.var("xP")
    p_cap = (st.p0 + xp)[:, None, None]
    tq_s = np.maximum(tol.tol_q_abs_mw, tol.tol_q_rel * p_cap)
    pwr_slack = p_cap - ch - dis > tq_s
    if res is not None:
        pwr_slack &= p_cap - dis + ch - res.q_hat[res.n_gen:] > tq_s
    inisl_s = isl[:, None] == isl[st.zone][None]
    pc_dis = np.abs(pi_z - st.vom[None, :, None, None] - eco.v[None] / st.eta_d[None, :, None, None]) <= tpi_z
    pc_ch = np.abs(pi_z - st.eta_c[None, :, None, None] * eco.v[None]) <= tpi_z
    # unserved energy
    u, d_mw = sv.var("use"), case.demand
    tq_z = np.maximum(tol.tol_q_abs_mw, tol.tol_q_rel * d_mw)
    inisl_z = isl[:, None] == isl[None]                                       # (Z,Z',P,T)
    partial, blackout = (u > tq_z) & (u < d_mw - tq_z), (u >= d_mw - tq_z) & (d_mw > tol.tol_q_abs_mw)
    pc_voll = np.abs(pi - case.voll) <= tol_pi
    cand_vo, cand_bl = inisl_z & partial[None], inisl_z & blackout[None]
    pc_black = (pi >= case.voll - tol_pi)[:, None] & (np.abs(pi[:, None] - case.voll - eco.mu_use[None]) <= tol_pi[:, None])
    cond_vo, cond_bl = cand_vo.any(axis=1), cand_bl.any(axis=1)
    voll = _Class("VOLL", cond_vo, cond_vo & pc_voll, cand_vo & pc_voll[:, None], "zone")
    black = _Class("VOLL_BLACKOUT", cond_bl, cond_bl & ~(cand_bl & ~pc_black).any(axis=1), cand_bl & pc_black, "zone")
    # capacity rent
    mc_b = np.broadcast_to(gen.mc[None], inisl_g.shape)
    violators = (inisl_g & room[None] & (mc_b < pi_z - tpi_z)).any(axis=1)
    rent_units = inisl_g & (at_cap & (eco.rho > tol_pi[gen.zone]))[None]
    lo_units = at_cap if res is None else at_cap & (g > tq) & ~res.online_binding[:res.n_gen]
    pins = interior if res is None else interior & res.sets_energy[:res.n_gen]
    lo = np.where(inisl_g & lo_units[None], mc_b, -np.inf).max(axis=1, initial=-np.inf)
    hi = np.minimum(case.voll, np.where(inisl_g & room[None], mc_b, np.inf).min(axis=1, initial=np.inf))
    invest = (x > tq[:, 0, 0]) & (x < gen.xmax - tq[:, 0, 0])
    tie_gen, kind, rent_cost, tie_cost = inisl_g & near_mc & (present & ~interior)[None], "gen", mc_b, None
    tie = _gen_class("TIE_AT_BOUND", present & ~interior, np.ones_like(near_mc), inisl_g & near_mc)
    if case.formulation_version in F06_FORMULATIONS:       # storage at its power bound joins both classes (formulation 4)
        sb = _storage_bound(sv, eco, isl, tol_pi, res)
        kind, n_g = "resource", len(gen.ids)
        cand = np.concatenate([tie_gen, sb.tie], axis=1)
        tie = _Class("TIE_AT_BOUND", cand.any(axis=1), cand.any(axis=1), cand, kind, np.concatenate([gen.mc, sb.cost]))
        rent_cost = np.concatenate([mc_b, np.broadcast_to(sb.k_dis[None], sb.at_cap.shape)], axis=1)
        lo_cost = rent_cost[:, n_g:] if res is None else np.broadcast_to(sb.cost[None], sb.at_cap.shape)
        lo = np.maximum(lo, np.where(sb.at_cap, lo_cost, -np.inf).max(axis=1, initial=-np.inf))
        rent_units = np.concatenate([rent_units, sb.rent], axis=1)
        invest = np.concatenate([invest, sb.invest])
    base = [
        voll, black,
        _gen_class("MARGINAL_UNIT", pins, near_mc, inisl_g),
        _storage_class("STORAGE_DIS", (dis > tq_s) & pwr_slack, pc_dis, inisl_s),
        _storage_class("STORAGE_CH", (ch > tq_s) & pwr_slack, pc_ch, inisl_s),
        tie]
    if res is not None:
        ordc, lo_r, hi_r = _reserve_class(base, inisl_z, res)
        base.append(ordc)
        lo_res, hi = _reserve_interval(res, lo_units, at_cap, inisl_g, mc_b, hi, lo_r, hi_r)
        lo = np.maximum(lo, lo_res)
    rent_setters = _rent_setters(rent_units, invest, rent_cost, tpi_z)
    cond_cr = ~violators & rent_units.any(axis=1)
    ok_cr = cond_cr & (pi >= lo - tol_pi) & (pi <= hi + tol_pi)
    tie_ok = np.ones(pi.shape, bool) if case.formulation_version in F010_FORMULATIONS else None
    return [*base, _Class("CAPACITY_RENT", cond_cr, ok_cr, rent_setters, kind)], _Interval(lo, hi, rent_units, invest, tie_ok)


def _reserve_class(base: list[_Class], inisl_z: np.ndarray, res: ReserveSetter) -> tuple[_Class, np.ndarray, np.ndarray]:
    """RESERVE_ORDC and the ends of lambda_eff, after the explained-input procedure (formulation 7.3.9)."""
    matched = np.stack([c.cond for c in base])
    first = matched.argmax(axis=0)
    explained = matched.any(axis=0) & np.take_along_axis(np.stack([c.ok for c in base]), first[None], 0)[0]
    members, lo, hi = res.resolve(inisl_z, explained)
    setters = inisl_z[:, res.d.zone] & members.member[None]
    cond = setters.any(axis=1)
    return _Class("RESERVE_ORDC", cond, cond, setters, "resource", members.cost), lo, hi


def _reserve_interval(res: ReserveSetter, at_cap_on: np.ndarray, at_cap: np.ndarray, inisl_g: np.ndarray,
                      mc: np.ndarray, hi: np.ndarray, lam_lo: np.ndarray, lam_hi: np.ndarray
                      ) -> tuple[np.ndarray, np.ndarray]:
    """Reserve terms of the CAPACITY_RENT interval: a freed MW goes to reserve (lo), a unit at cap with a priced award
    can give it up (hi). A unit with `res_online` binding (never in `at_cap_on`) gives MC - h lambda, lambda the smallest
    upper end over its awards (lo; formulation 7.3.13)."""
    d, n = res.d, res.n_gen
    up, down = np.zeros(at_cap.shape), np.full(at_cap.shape, np.inf)
    tied, h = np.full(at_cap.shape, np.inf), d.h[:n, None, None]
    for r, k in zip(*np.nonzero(d.eligible[:n])):
        z, eps = d.zone[r], d.eps[r, k]                       # net of the award's tie-break cost (7.3.16 B.5)
        free = ~res.tight[r][d.tau >= d.tau[k]].any(axis=0)
        up[r] = np.maximum(up[r], np.where(free, lam_lo[k, z] - eps, 0.0))
        held = res.awarded[r, k] & res.priced[r, k]
        down[r] = np.minimum(down[r], np.where(held, lam_hi[k, z] - eps, np.inf))
        tied[r] = np.minimum(tied[r], np.where(res.awarded[r, k], np.maximum(lam_hi[k, z] - eps, 0.0), np.inf))
    lo = np.where(inisl_g & at_cap_on[None], mc + up[None], -np.inf).max(axis=1, initial=-np.inf)
    online = res.online_binding[:n] & res.generating[:n]
    fall = np.multiply(h, tied, out=np.zeros(at_cap.shape), where=h > 0)
    lo = np.maximum(lo, np.where(inisl_g & online[None], mc - fall[None], -np.inf).max(axis=1, initial=-np.inf))
    return lo, np.minimum(hi, np.where(inisl_g & at_cap[None], mc + down[None], np.inf).min(axis=1, initial=np.inf))


def _rent_setters(rent: np.ndarray, invest: np.ndarray, mc: np.ndarray, tol_pi: np.ndarray) -> np.ndarray:
    """(tol_pi is (Z,1,P,T).) CAPACITY_RENT setters (Z,G,P,T): rent-set units with an interior build, else the highest-MC rent-set units."""
    built = rent & invest[None, :, None, None]
    top = np.where(rent, mc, -np.inf).max(axis=1, keepdims=True, initial=-np.inf)
    return np.where(built.any(axis=1, keepdims=True), built, rent & (mc >= top - tol_pi))


def _boundary_links(sv: Solved, isl: np.ndarray, at_bound: np.ndarray, bad: np.ndarray
                    ) -> tuple[np.ndarray, np.ndarray]:
    """(binding boundary links, links with inconsistent price gap touching the island) as (Z,L,P,T) masks."""
    lk = sv.case.links
    touch = (isl[:, None] == isl[lk.origin][None]) | (isl[:, None] == isl[lk.end][None])
    crossing = (isl[lk.origin] != isl[lk.end])[None]
    return touch & crossing & at_bound[None], touch & bad[None]


def _join(items) -> str:
    return ",".join(map(str, items))


def pools(case, kind: str, n_p: int, n_t: int) -> dict[str, np.ndarray]:
    """ids, zone index, tech, fuel and cost (over p,t) of the resource set a class kind indexes."""
    gen, st = case.gen, case.storage
    if kind == "gen":
        return {"ids": np.asarray(gen.ids, dtype=object), "zone": gen.zone, "tech": gen.tech, "fuel": gen.fuel,
                "cost": gen.mc}
    if kind == "resource":
        g, r = pools(case, "gen", n_p, n_t), pools(case, "storage", n_p, n_t)
        return {k: np.concatenate([g[k], r[k]]) for k in g}
    if kind == "storage":
        return {"ids": np.asarray(st.ids, dtype=object), "zone": st.zone, "tech": st.tech,
                "fuel": np.full(len(st.ids), "storage"),
                "cost": np.broadcast_to(st.vom[:, None, None], (len(st.ids), n_p, n_t))}
    n_z = len(case.zones)
    return {"ids": np.asarray([f"unserved:{z}" for z in case.zones], dtype=object), "zone": np.arange(n_z),
            "tech": np.full(n_z, "unserved"), "fuel": np.full(n_z, "none"),
            "cost": np.full((n_z, n_p, n_t), case.voll)}


def setter_costs(case, eco: Economics, cls: _Class, members: np.ndarray, p, t) -> np.ndarray:
    """Section 4 Outputs: class cost of each setter; STORAGE_DIS VOM + v/eta_d, STORAGE_CH eta_c v (v = water value).
    `p` and `t` are one hour, or index arrays that broadcast against `members`."""
    st = case.storage
    if cls.cost is not None:
        return cls.cost[members, p, t]
    if cls.kind == "storage":
        v = eco.v[members, p, t]
        return st.vom[members] + v / st.eta_d[members] if cls.name == "STORAGE_DIS" else st.eta_c[members] * v
    return pools(case, cls.kind, *eco.pi.shape[1:])["cost"][members, p, t]


TEXT_COLUMNS = ("zone", "primary_class", "all_classes", "setter_ids", "setter_tech", "setter_fuel", "setter_zone", "binding_links",
                "flags", "rent_ids", "reserve_steps")
TABLE_COLUMNS = ["zone", "period_id", "t", "primary_class", "all_classes", "setter_ids", "setter_tech", "setter_fuel", "setter_zone",
                 "price", "setter_cost", "residual", "island_id", "binding_links", "flags", "price_lo", "price_hi", "rent_ids",
                 "weight_hours"]


class _Shared(NamedTuple):
    """What the zone-hours of one signature have in common."""
    text: dict[str, str]            # TEXT_COLUMNS cells
    setters: list[tuple[str, str]]  # (tech, fuel) of every setter; ("none", "none") when there is none


def _packed(mask: np.ndarray) -> np.ndarray:
    """A (Z,N,P,T) mask as bytes per zone-hour, (Z,P,T,bytes)."""
    return np.moveaxis(np.packbits(mask, axis=1), 1, -1)


@dataclass(frozen=True)
class _Ctx:
    """Everything the output rows need, bundled once. The text of a row depends only on its zone, classes, setters and
    links, so it is written once per signature (the zone-hours that share all of these); the numbers are arrays."""
    sv: Solved
    eco: Economics
    classes: list[_Class]
    interval: _Interval
    matched: np.ndarray
    primary: np.ndarray
    explained: np.ndarray
    binding: np.ndarray
    touching_bad: np.ndarray
    islands: np.ndarray
    loops: dict[tuple[int, int, int], LoopRow]
    reserve: Members | None = None

    def _of_class(self, name: str) -> np.ndarray:
        """(Z,P,T) zone-hours explained by the class `name`."""
        return self.explained & np.array([c.name == name for c in self.classes])[self.primary]

    def _reserve_masks(self, cls: _Class) -> np.ndarray:
        """(Z,N,P,T): each `reserve_steps` label, then SHORTAGE, held by a setter of RESERVE_ORDC."""
        return np.stack([(cls.setters & held[None]).any(axis=1) for held in (*self.reserve.steps.values(), self.reserve.shortage)], axis=1)

    def _signature(self) -> np.ndarray:
        """(zone-hours, bytes): equal rows have equal text. A CONGESTION_LOOP zone-hour is a signature of its own."""
        shape = self.primary.shape
        loop_no = np.zeros(shape, dtype=np.int64)
        for i, key in enumerate(self.loops):
            loop_no[key] = i + 1
        numbers = np.stack([np.broadcast_to(np.arange(shape[0])[:, None, None], shape), np.where(self.explained, self.primary, -1),
                            np.where(self._of_class("CONGESTION_LOOP"), loop_no, 0)], axis=-1).astype(np.int64)
        parts = [np.ascontiguousarray(numbers).view(np.uint8), _packed(np.moveaxis(self.matched, 0, 1)), _packed(self.binding),
                 self.touching_bad.any(axis=1)[..., None].astype(np.uint8)]
        for i, cls in enumerate(self.classes):
            here = (self.explained & (self.primary == i))[..., None]
            if not here.any():
                continue
            parts.append(_packed(cls.setters) * here)
            if cls.name == "CAPACITY_RENT":
                parts.append(_packed(self.interval.rent) * here)
            if cls.name == "RESERVE_ORDC":
                parts.append(_packed(self._reserve_masks(cls)) * here)
        return np.concatenate(parts, axis=-1).reshape(self.primary.size, -1)

    def _price_ends(self) -> tuple[np.ndarray, np.ndarray]:
        """(price_lo, price_hi) (Z,P,T), NaN = empty: the check interval of CAPACITY_RENT; of TIE_AT_BOUND only where both
        ends are finite and hold the price within tol_pi (formulation 4, interval rule 1); the ends of a loop row."""
        lo, hi, price, tol = self.interval.lo, self.interval.hi, self.eco.pi, self.sv.case.tolerances
        shown = self._of_class("CAPACITY_RENT")
        if self.interval.tie_ok is not None:
            tpi = np.maximum(tol.tol_pi_abs, tol.tol_pi_rel * np.abs(price))
            held = np.isfinite(lo) & np.isfinite(hi) & (lo - tpi <= price) & (price <= hi + tpi)
            shown = shown | (self._of_class("TIE_AT_BOUND") & self.interval.tie_ok & held)
        out_lo, out_hi = np.where(shown, lo, np.nan), np.where(shown, hi, np.nan)
        for key in zip(*np.nonzero(self._of_class("CONGESTION_LOOP"))):
            out_lo[key], out_hi[key] = self.loops[key].lo, self.loops[key].hi
        return out_lo, out_hi

    def _mean_cost(self, z: int, p: np.ndarray, t: np.ndarray) -> np.ndarray | float:
        """Mean setter cost of the hours (p, t) of one signature in zone z."""
        first = (z, p[0], t[0])
        cls = self.classes[self.primary[first]]
        if not self.explained[first]:
            return np.nan
        if cls.kind == "loop":
            return self.loops[first].cost
        if cls.name == "CAPACITY_RENT":
            return self.interval.lo[z, p, t]
        members = np.flatnonzero(cls.setters[z, :, p[0], t[0]])
        costs = setter_costs(self.sv.case, self.eco, cls, members[None, :], p[:, None], t[:, None])
        return np.ascontiguousarray(costs).mean(axis=1) if len(members) else np.nan

    def _shared(self, z: int, p: int, t: int) -> _Shared:
        """Text cells and setters of the signature of one zone-hour."""
        case, zones = self.sv.case, self.sv.case.zones
        explained = bool(self.explained[z, p, t])
        cls = self.classes[self.primary[z, p, t]]
        name = PRIMARY_NAME.get(cls.name, cls.name) if explained else "UNEXPLAINED"
        flags: list[str] = [] if explained else ["UNEXPLAINED"]
        ids = techs = fuels = szones = []
        rent_ids: list[str] = []
        steps: list[str] = []
        if explained and cls.kind == "loop":
            loop = self.loops[(z, p, t)]
            ids, techs, fuels, szones = loop.ids, loop.techs, loop.fuels, loop.zones
            flags += ["DEGENERATE"] * (loop.case != "unique")
        elif explained:
            pool = pools(case, cls.kind, *self.eco.pi.shape[1:])
            members = np.flatnonzero(cls.setters[z, :, p, t])
            ids, techs, fuels = pool["ids"][members], pool["tech"][members], pool["fuel"][members]
            szones = [zones[i] for i in pool["zone"][members]]
            if cls.name == "CAPACITY_RENT":
                rent_ids = sorted(pool["ids"][self.interval.rent[z, :, p, t]])
                flags.append("INVESTMENT_MARGIN" if self.interval.invest[members].any() else "DEGENERATE")
            if cls.name == "VOLL_BLACKOUT":
                flags.append("BLACKOUT")
        if any(sz != zones[z] for sz in szones):
            flags.append("IMPORT")
        links = np.asarray(case.links.ids, dtype=object)[self.binding[z, :, p, t]]
        if len(links):
            flags.append("CONGESTED")
        if self.touching_bad[z, :, p, t].any():
            flags.append("LINK_INCONSISTENT")
        if explained and cls.name == "RESERVE_ORDC":
            steps = sorted(label for label, held in self.reserve.steps.items() if held[members, p, t].any())
            flags.append("SHORTAGE" if self.reserve.shortage[members, p, t].any() else "OPP_COST")
        all_classes = [PRIMARY_NAME.get(c.name, c.name) + (":BLACKOUT" if c.name == "VOLL_BLACKOUT" else "")
                       for c, m in zip(self.classes, self.matched[:, z, p, t]) if m]
        cells = (zones[z], name, *map(_join, (all_classes, ids, sorted(set(techs)), sorted(set(fuels)), sorted(set(szones)), links,
                                              flags, rent_ids, steps)))
        return _Shared(dict(zip(TEXT_COLUMNS, cells)), list(zip(techs, fuels)) or [("none", "none")])

    def tables(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """(price_setter table, price_setter_summary), one table row per zone-hour in (z, p, t) order."""
        case, price = self.sv.case, self.eco.pi.ravel()
        z, p, t = (ix.ravel() for ix in np.indices(self.primary.shape))
        _, first, label = np.unique(self._signature(), axis=0, return_index=True, return_inverse=True)
        shared = [self._shared(*ix) for ix in zip(z[first], p[first], t[first])]
        cost = np.empty(len(price))
        for hours in np.split(np.argsort(label, kind="stable"), np.cumsum(np.bincount(label))[:-1]):
            cost[hours] = self._mean_cost(z[hours[0]], p[hours], t[hours])
        lo, hi = self._price_ends()
        columns = {c: np.array([s.text[c] for s in shared], dtype=object)[label] for c in TEXT_COLUMNS}
        columns |= {"period_id": np.asarray(case.periods, dtype=object)[p], "t": t + 1, "price": price, "setter_cost": cost,
                    "residual": price - cost, "island_id": np.asarray(self.islands).ravel().astype(int), "price_lo": lo.ravel(),
                    "price_hi": hi.ravel(), "weight_hours": case.w[p]}
        names = TABLE_COLUMNS + ["reserve_steps"] * (self.reserve is not None)
        return _empty_cells(pd.DataFrame({c: columns[c] for c in names})), _summary(shared, label, case.w[p])


def price_setter(sv: Solved, eco: Economics) -> PriceSetter:
    """Classify every zone-hour; raises if the solution has no valid basis (section 4)."""
    if not sv.sol.basis_valid:
        raise ValueError("price-setter requires a basic solution (basis_valid is False)")
    lk = sv.case.links
    n_z = eco.pi.shape[0]
    tol_pi = np.maximum(sv.case.tolerances.tol_pi_abs, sv.case.tolerances.tol_pi_rel * np.abs(eco.pi))
    separated, at_bound, bad = _link_state(sv, eco, tol_pi)
    isl = _components(~separated, lk.origin, lk.end, n_z)
    res = None if sv.case.reserves is None else ReserveSetter(sv, eco)
    classes, interval = _classes(sv, eco, isl, tol_pi, res)
    binding, touching_bad = _boundary_links(sv, isl, at_bound, bad)
    return assemble(sv, eco, classes, interval, isl, binding, touching_bad, (separated, bad), {}, res)


def assemble(sv: Solved, eco: Economics, classes: list[_Class], interval: _Interval, isl: np.ndarray,
             binding: np.ndarray, touching_bad: np.ndarray, link_state: tuple[np.ndarray, np.ndarray],
             loops: dict[tuple[int, int, int], LoopRow], res: ReserveSetter | None = None) -> PriceSetter:
    """First matching class per zone-hour (section 4 Step 2) and the output tables for the given class list."""
    matched = np.stack([c.cond for c in classes])
    ok = np.stack([c.ok for c in classes])
    primary = matched.argmax(axis=0)
    explained = matched.any(axis=0) & np.take_along_axis(ok, primary[None], 0)[0]
    ctx = _Ctx(sv, eco, classes, interval, matched, primary, explained, binding, touching_bad, isl, loops,
               None if res is None else res.members)
    table, summary = ctx.tables()
    separated, bad = link_state
    return PriceSetter(table=table, summary=summary,
                       link_issues=_link_issues(sv, separated, bad), unexplained=int((~explained).sum()),
                       link_inconsistent=int(bad.sum()), islands=isl, reserve=None if res is None else res.table())


def _empty_cells(table: pd.DataFrame) -> pd.DataFrame:
    """price_lo / price_hi: an empty cell is None, never NaN (a failed interval side is written empty, formulation 7.4a.7)."""
    for col in ("price_lo", "price_hi"):
        table[col] = table[col].astype(object).where(table[col].notna(), None)
    return table


def _summary(shared: list[_Shared], label: np.ndarray, hours: np.ndarray) -> pd.DataFrame:
    """Weighted hours by (zone, tech, fuel, class); ties split the hour equally (section 4). `label` is the signature of
    every zone-hour, `hours` its weight; the pieces are summed zone-hour by zone-hour."""
    count = np.array([len(s.setters) for s in shared])
    pieces = np.array([(s.text["zone"], tech, fuel, s.text["primary_class"]) for s in shared for tech, fuel in s.setters], dtype=object)
    n = count[label]
    start = (np.cumsum(count) - count)[label] - (np.cumsum(n) - n)         # piece of the signature less piece of the table
    at = np.repeat(start, n) + np.arange(n.sum())
    summary = pd.DataFrame(pieces[at], columns=["zone", "tech", "fuel", "class"]).assign(weighted_hours=np.repeat(hours / n, n))
    summary = summary.groupby(["zone", "tech", "fuel", "class"], as_index=False)["weighted_hours"].sum()
    summary["share_weighted_hours"] = summary["weighted_hours"] / summary.groupby("zone")["weighted_hours"].transform("sum")
    return summary


def _link_issues(sv: Solved, separated: np.ndarray, bad: np.ndarray) -> pd.DataFrame:
    blk = sv.lp.cols["flow"]
    frame = blk.frame().drop(columns="label").assign(separated=separated.ravel(), inconsistent=bad.ravel())
    return frame[bad.ravel()]
