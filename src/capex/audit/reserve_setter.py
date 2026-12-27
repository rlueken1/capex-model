"""Price-setter with reserves on (formulation 7.3.9): the reserve classes of every requirement price, the energy class
RESERVE_ORDC, the explained-input procedure and the `reserve_price_setter` table."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .duals import Economics
from .reserves import GRADE_TOP, Data, Primal, net_price, price_tol, online_rent, primal, ramp_excess, ramp_rows, storage_row
from .solved import Solved

UNSET, ZERO, TIEBREAK, ORDC_STEP, OPP_COST, STORAGE_ENERGY, ONLINE, KINK, UNEXPLAINED = range(9)
NAMES = np.array(["", "ZERO", "TIEBREAK", "ORDC_STEP", "OPP_COST", "STORAGE_ENERGY", "ONLINE", "KINK", "UNEXPLAINED"],
                 dtype=object)


def _append(text: np.ndarray, mask: np.ndarray, label: str) -> np.ndarray:
    """Add `label` to the comma-joined strings where `mask` holds."""
    if mask.any():
        text = text.copy()
        text[mask] = np.where(text[mask] == "", label, text[mask] + "," + label)
    return text


@dataclass
class _Lambda:
    """State of the requirement prices during the procedure, (K,A,P,T)."""
    cls: np.ndarray
    cost: np.ndarray
    step: np.ndarray
    basis: np.ndarray
    setters: np.ndarray

    @property
    def explained(self) -> np.ndarray:
        return (self.cls != UNSET) & (self.cls != UNEXPLAINED)


@dataclass(frozen=True)
class Members:
    """RESERVE_ORDC members: (R,P,T) membership, setter cost, `reserve_steps` text and the SHORTAGE flag."""
    member: np.ndarray
    cost: np.ndarray
    steps: dict[str, np.ndarray]     # `<product>@<area>:<s>` -> (R,P,T)
    shortage: np.ndarray


class ReserveSetter:
    """One solve's reserve price-setting: `priced_awards` feeds the energy classes, `resolve` runs the procedure."""

    def __init__(self, sv: Solved, eco: Economics) -> None:
        self.sv, self.eco = sv, eco
        self.d: Data = sv.reserve_data
        self.p: Primal = primal(sv, self.d)
        d, p, st = self.d, self.p, sv.case.storage
        self.n_gen = len(sv.case.gen.ids)
        w = sv.case.w[None, :, None]
        self.mu_h = -storage_row(sv, "res_st_head") / w
        self.psi = -storage_row(sv, "res_st_soc") / w
        self.pi = eco.pi[d.zone]                                                  # (R,P,T)
        self.price = d.effective(p.lam)                                           # (K,Z,P,T)
        self.net = net_price(d, p.lam)                                            # (R,K,P,T) price of an award less its tie-break cost
        self.priced = self.net > price_tol(sv, self.net)
        tq = p.tol_q[:, None, None]
        self.awarded = (p.q > tq[:, None]) & d.eligible[:, :, None, None]
        self.q_hat = (p.q * self.priced).sum(axis=1)                              # (R,P,T)
        used = np.concatenate([p.g, p.dis - p.ch]) + self.q_hat
        self.head_binding = used >= p.cap - tq
        self.generating = np.concatenate([p.g, p.dis]) > tq
        self.charging = np.concatenate([np.zeros(p.g.shape, bool), p.ch > tq[self.n_gen:]])
        self.pwr_slack = np.concatenate([np.ones(p.g.shape, bool), p.cap[self.n_gen:] - p.ch - p.dis > tq[self.n_gen:]])
        self.tight = ramp_rows(d, self.n_gen)[:, :, None, None] & (ramp_excess(p) >= -tq[:, None])
        mc = np.broadcast_to(sv.case.gen.mc, p.g.shape)
        h, output = d.h[:, None, None], np.concatenate([p.g, np.zeros(p.dis.shape)])
        self.online_binding = d.online[:, None, None] & (p.q.sum(axis=1) >= h * output - tq)     # `res_online` (7.3.13)
        nu = online_rent(sv)
        self.online_free = nu <= price_tol(sv, nu)
        self.sets_energy = h * nu <= price_tol(sv, nu)          # MARGINAL_UNIT: pi = MC - h nu is MC within tol_pi
        v = eco.v
        self.k_out = np.concatenate([mc, st.vom[:, None, None] + v / st.eta_d[:, None, None]])   # generating cost
        self.k_in = np.concatenate([mc, st.eta_c[:, None, None] * v])                            # charging cost
        self.psi_all = np.concatenate([np.zeros(p.g.shape), self.psi])
        self.eta_d = np.r_[np.ones(self.n_gen), st.eta_d]
        self.lam = self._initial()
        self.members: Members | None = None
        self.price_lo = self.price_hi = p.lam

    # ---------------------------------------------------------------- reserve classes that need no other price
    def _initial(self) -> _Lambda:
        """ZERO and ORDC_STEP (formulation 7.3.9 step 0); a partial step at another price is UNEXPLAINED."""
        d, p, sv = self.d, self.p, self.sv
        t = sv.case.tolerances.tol_q_abs_mw
        s = np.arange(p.short.shape[2])[None, None, :]
        partial = ((s < d.n_steps[:, :, None])[..., None, None] & (p.short > t)
                   & ((s == d.n_steps[:, :, None] - 1)[..., None, None] | (p.short < d.width - t)))
        penalty = d.penalty[..., None, None]
        gap = np.where(partial, np.abs(p.lam[:, :, None] - penalty), np.inf)
        best = gap.argmin(axis=2)
        cost = np.take_along_axis(np.broadcast_to(penalty, p.short.shape), best[:, :, None], axis=2)[:, :, 0]
        zero = p.lam <= price_tol(sv, p.lam)
        step = partial.any(axis=2) & ~zero
        matched = step & (gap.min(axis=2) <= price_tol(sv, p.lam))
        cls = np.where(zero, ZERO, np.where(matched, ORDC_STEP, np.where(step, UNEXPLAINED, UNSET)))
        return _Lambda(cls, np.where(zero, 0.0, np.where(step, cost, np.nan)), np.where(matched, best + 1, 0),
                       np.full(cls.shape, "", dtype=object), np.full(cls.shape, "", dtype=object))

    def _explain_tiebreaks(self) -> bool:
        """TIEBREAK (7.3.16 B.5): a price of at most theta_lambda that is the tie-break cost of an award counting toward
        the row, every other price in that award's lambda_eff being explained. The setter is the award with the largest
        cost. True when something became explained."""
        d, lam, changed = self.d, self.lam, False
        if not d.eps0:
            return changed
        open_terms, ids = self._unexplained_terms(), [*self.sv.case.gen.ids, *self.sv.case.storage.ids]
        at_grade = self.awarded & (np.abs(self.net) <= price_tol(self.sv, self.net))
        for k, a in zip(*np.nonzero(d.has_req)):
            open_here = (lam.cls[k, a] == UNSET) & (self.p.lam[k, a] <= price_tol(self.sv, self.p.lam[k, a]) + GRADE_TOP * d.eps0)
            pairs = [(r, k2) for r, k2 in zip(*np.nonzero(d.eligible & d.nests[:, k])) if d.in_area[a, d.zone[r]]]
            for r, k2 in sorted(pairs, key=lambda p: d.eps[p], reverse=True):
                use = open_here & at_grade[r, k2] & (open_terms[k2, d.zone[r]] == 1)
                lam.cls[k, a][use], lam.setters[k, a][use] = TIEBREAK, ids[r]
                lam.cost[k, a][use] = (d.eps[r, k2] - self.price[k2, d.zone[r]] + self.p.lam[k, a])[use]
                open_here &= ~use
                changed |= bool(use.any())
        return changed

    # ---------------------------------------------------------------- energy class
    def _unexplained_terms(self) -> np.ndarray:
        """(K,Z,P,T) number of requirement prices inside lambda_eff that are not yet explained."""
        return self.d.effective((~self.lam.explained).astype(float))

    def _members(self) -> Members:
        """Members of RESERVE_ORDC whose reserve prices are all explained, with their price check."""
        d, sv = self.d, self.sv
        open_terms = self._unexplained_terms()
        shape = self.pi.shape
        member, cost = np.zeros(shape, bool), np.full(shape, np.nan)
        steps: dict[str, np.ndarray] = {}
        shortage = np.zeros(shape, bool)
        for r, k in zip(*np.nonzero(d.eligible)):
            z = d.zone[r]
            base = (self.awarded[r, k] & self.priced[r, k] & (self.head_binding[r] | self.online_binding[r])
                    & (open_terms[k, z] == 0) & ~self.tight[r][d.tau >= d.tau[k]].any(axis=0) & self.pwr_slack[r])
            if not base.any():
                continue
            swap = self.net[r, k] - (d.sigma[k] / self.eta_d[r]) * self.psi_all[r]
            head = self.head_binding[r]
            for active, rhs in ((head & self.generating[r], self.k_out[r] + swap), (head & self.charging[r], self.k_in[r] + swap),
                                (~head & self.generating[r], self.k_out[r] - d.h[r] * self.net[r, k])):       # 7.3.13
                ok = base & active & (np.abs(self.pi[r] - rhs) <= price_tol(sv, self.pi[r]))
                cost[r] = np.where(ok & ~member[r], rhs, cost[r])
                member[r] |= ok
                for k2, a in zip(*np.nonzero(d.has_req)):
                    if d.nests[k, k2] and d.in_area[a, z]:
                        here = ok & (self.lam.cls[k2, a] == ORDC_STEP)
                        shortage[r] |= here
                        for s in np.unique(self.lam.step[k2, a][here]):
                            label = f"{d.products[k2]}@{d.areas[a]}:{s}"
                            steps.setdefault(label, np.zeros(shape, bool))[r] |= here & (self.lam.step[k2, a] == s)
        return Members(member, cost, steps, shortage)

    # ---------------------------------------------------------------- opportunity cost and storage energy
    def _energy_basis(self, k: int, r: int, k2: int, pi_known: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
        """(condition, rhs) pairs: lambda_eff of k2 equals the provider's margin on energy."""
        storage = r >= self.n_gen
        base = self.head_binding[r] & pi_known & self.pwr_slack[r] & self.online_free[r]
        if storage:
            base &= self.psi_all[r] <= price_tol(self.sv, self.psi_all[r])
        pairs = [(base & self.generating[r], self.pi[r] - self.k_out[r])]
        return pairs + [(base & self.charging[r], self.pi[r] - self.k_in[r])] if storage else pairs

    def _product_basis(self, r: int, k2: int, open_terms: np.ndarray) -> list[tuple[int, np.ndarray, np.ndarray]]:
        """(product j, condition, rhs): 1 MW moves between the provider's awards of k2 and j."""
        d, z, out = self.d, self.d.zone[r], []
        for j in np.flatnonzero(d.eligible[r]):
            if j == k2:
                continue
            low, high = sorted((d.tau[k2], d.tau[j]))
            cond = self.awarded[r, j] & (open_terms[j, z] == 0) & ~self.tight[r][(d.tau >= low) & (d.tau < high)].any(axis=0)
            if r >= self.n_gen and d.sigma[k2] != d.sigma[j]:
                cond &= self.psi_all[r] <= price_tol(self.sv, self.psi_all[r])
            out.append((j, cond, self.net[r, j]))
        return out

    def _storage_basis(self, r: int, k2: int, pi_known: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
        held = (self.d.sigma[k2] / self.eta_d[r]) * self.psi_all[r]
        base = self.psi_all[r] > price_tol(self.sv, self.psi_all[r])
        bound = base & self.head_binding[r] & pi_known
        return [(base & ~self.head_binding[r], held), (bound & self.generating[r], held + self.pi[r] - self.k_out[r]),
                (bound & self.charging[r], held + self.pi[r] - self.k_in[r])]

    def _online_basis(self, r: int, pi_known: np.ndarray) -> list[tuple[np.ndarray, np.ndarray]]:
        """(condition, rhs) of ONLINE: the provider runs above its merit order to hold the award (formulation 7.3.13)."""
        if self.d.h[r] == 0:                                    # no row, or m = 1: no award to hold
            return []
        cond = self.generating[r] & self.online_binding[r] & ~self.head_binding[r] & pi_known
        return [(cond, (self.k_out[r] - self.pi[r]) / self.d.h[r])]

    def _candidates(self, k: int, a: int, explained_energy: np.ndarray, open_terms: np.ndarray) -> list[tuple]:
        """(class, basis, setter id, condition with a passing check, setter cost) of one requirement price, in order."""
        d, sv = self.d, self.sv
        ids = [*sv.case.gen.ids, *sv.case.storage.ids]
        found: list[tuple] = []
        for r, k2 in zip(*np.nonzero(d.eligible & d.nests[:, k][None, :] & d.in_area[a][d.zone][:, None])):
            z = d.zone[r]
            common = self.awarded[r, k2] & (open_terms[k2, z] == 1)
            if not (common & (self.lam.cls[k, a] == UNSET)).any():
                continue
            free_ramp = ~self.tight[r][d.tau >= d.tau[k2]].any(axis=0)
            price, eps = self.price[k2, z], d.eps[r, k2]
            others = price - self.p.lam[k, a]
            options = [(OPP_COST, "energy", ids[r], free_ramp & c, rhs)
                       for c, rhs in self._energy_basis(k, r, k2, explained_energy[z])]
            options += [(OPP_COST, "product", f"{ids[r]}:{d.products[j]}", c, rhs)
                        for j, c, rhs in self._product_basis(r, k2, open_terms)]
            if r >= self.n_gen:
                options += [(STORAGE_ENERGY, "", ids[r], free_ramp & c, rhs)
                            for c, rhs in self._storage_basis(r, k2, explained_energy[z])]
            options += [(ONLINE, "", ids[r], free_ramp & c, rhs) for c, rhs in self._online_basis(r, explained_energy[z])]
            found += [(cls, basis, name, common & c & (np.abs(price - rhs - eps) <= price_tol(sv, price)), rhs + eps - others)
                      for cls, basis, name, c, rhs in options]
        order = {(OPP_COST, "energy"): 0, (OPP_COST, "product"): 1, (STORAGE_ENERGY, ""): 2, (ONLINE, ""): 3}
        return sorted(found, key=lambda f: order[(f[0], f[1])])

    def _round(self, explained_energy: np.ndarray) -> bool:
        """One round of step (1) for the requirement prices; True when something became explained."""
        open_terms = self._unexplained_terms()
        lam = self.lam
        updates = []
        for k, a in zip(*np.nonzero(self.d.has_req)):
            open_here = lam.cls[k, a] == UNSET
            if not open_here.any():
                continue
            found = self._candidates(k, a, explained_energy, open_terms)
            cls, basis = np.zeros(open_here.shape, int), np.full(open_here.shape, "", dtype=object)
            names, total, count = np.full(open_here.shape, "", dtype=object), np.zeros(open_here.shape), np.zeros(open_here.shape)
            for code, how, name, cond, cost in found:
                use = open_here & cond & ((cls == UNSET) | ((cls == code) & (basis == how)))
                cls[use], basis[use] = code, how
                names = _append(names, use, name)
                total += np.where(use, cost, 0.0)
                count += use
            updates.append((k, a, cls, basis, names, total / np.maximum(count, 1)))
        changed = False
        for k, a, cls, basis, names, cost in updates:
            new = cls != UNSET
            changed |= bool(new.any())
            lam.cls[k, a][new], lam.basis[k, a][new] = cls[new], basis[new]
            lam.setters[k, a][new], lam.cost[k, a][new] = names[new], cost[new]
        return changed

    def resolve(self, island: np.ndarray, explained: np.ndarray) -> tuple[Members, np.ndarray, np.ndarray]:
        """Steps (1) and (2). `island` (Z,Z',P,T) marks zones of one island, `explained` (Z,P,T) the zone-hours of the
        classes VOLL to TIE_AT_BOUND. Returns the members and the (K,Z,P,T) ends of lambda_eff."""
        explained = explained.copy()
        while True:
            graded = self._explain_tiebreaks()
            members = self._members()
            by_zone = np.stack([(members.member & (self.d.zone == z)[:, None, None]).any(axis=0)
                                for z in range(len(explained))])
            energy = explained | (island & by_zone[None]).any(axis=1)
            changed = self._round(explained) or graded
            if not changed and np.array_equal(energy, explained):
                break
            explained = energy
        self.members = members
        self._kink()
        return members, self.d.effective(self.price_lo), self.d.effective(self.price_hi)

    def _kink(self) -> None:
        """Step (2): the interval the curve leaves open for every price still without a class."""
        d, p, sv = self.d, self.p, self.sv
        t = sv.case.tolerances.tol_q_abs_mw
        s = np.arange(p.short.shape[2])[None, None, :]
        exists = (s < d.n_steps[:, :, None])[..., None, None]
        deepest = (s == d.n_steps[:, :, None] - 1)[..., None, None]
        penalty = d.penalty[..., None, None]
        full = exists & ~deepest & (d.width > t) & (p.short >= d.width - t)
        empty = exists & (p.short <= t) & ((d.width > t) | deepest)
        lo = np.where(full, penalty, 0.0).max(axis=2)
        hi = np.where(empty, penalty, np.inf).min(axis=2)
        tol = price_tol(sv, p.lam)
        kink = (self.lam.cls == UNSET) & (p.lam >= lo - tol) & (p.lam <= hi + tol)
        self.lam.cls[kink], self.lam.cost[kink] = KINK, p.lam[kink]
        self.lam.cls[self.lam.cls == UNSET] = UNEXPLAINED
        explained = self.lam.explained & (self.lam.cls != KINK)
        self.price_lo, self.price_hi = np.where(explained, p.lam, lo), np.where(explained, p.lam, hi)

    # ---------------------------------------------------------------- output
    def table(self) -> pd.DataFrame:
        """`reserve_price_setter`: one row per (product, area, period, t)."""
        sv, lam, price = self.sv, self.lam, self.p.lam
        block = sv.lp.rows["res_req"]
        frame = block.frame().drop(columns="label").rename(columns={"period": "period_id"})
        kink = lam.cls == KINK
        columns = {"class": NAMES[lam.cls], "basis": np.where(lam.cls == OPP_COST, lam.basis, ""),
                   "step_s": np.where(lam.cls == ORDC_STEP, lam.step.astype(float), np.nan), "setter_ids": lam.setters,
                   "price": price, "setter_cost": lam.cost, "residual": price - lam.cost,
                   "price_lo": np.where(kink, self.price_lo, price), "price_hi": np.where(kink, self.price_hi, price),
                   "weight_hours": sv.weights(block)}
        frame = frame.assign(**{name: block.members(values) for name, values in columns.items()})
        return frame.assign(step_s=frame["step_s"].astype("Int64"))
