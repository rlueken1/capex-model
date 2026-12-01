"""Periods, assignment and weights (formulation 7.1.4, 7.1.5)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..errors import DataError
from . import forced as forced_mod
from .config import TsConfig
from .features import FeatureSpace
from .source import Source
from .ward import ward_cluster


@dataclass(frozen=True)
class Plan:
    """Result of period selection: representative block and forced reason per period, period of every block."""
    rep_block: np.ndarray            # (P,) 0-based source block of each period, increasing
    reason: tuple[str, ...]          # (P,) forced reason, "" for a medoid / ordinary period
    rep: np.ndarray                  # (J + remainder,) period index of every block (the remainder block last)
    picks: tuple[forced_mod.Pick, ...]
    merges: tuple[tuple[int, int, float, int], ...]    # linkage table in 1-based block ids: (a, b, cost, size)

    @property
    def n_periods(self) -> int:
        return len(self.rep_block)

    @property
    def is_forced(self) -> np.ndarray:
        return np.array([bool(r) for r in self.reason], dtype=bool)


def remainder_period(src: Source, space: FeatureSpace, rep_block: np.ndarray, candidates: np.ndarray) -> int:
    """Candidate period whose representative's first h_r hours (and r_y fuel days) are nearest in scaled feature space."""
    near = ((space.truncated(space.x[rep_block[candidates]]) - space.rem) ** 2).sum(axis=1)
    return int(candidates[int(np.argmin(near))])


def _with_remainder(src: Source, space: FeatureSpace, rep: np.ndarray, rep_block: np.ndarray,
                    free: np.ndarray) -> np.ndarray:
    if not src.r_days:
        return rep
    return np.r_[rep, remainder_period(src, space, rep_block, np.flatnonzero(free))]


def identity_plan(src: Source, space: FeatureSpace) -> Plan:
    """`full_blocks`: every block is its own period; the remainder joins the nearest period (1.2)."""
    rep_block = np.arange(src.n_blocks)
    rep = _with_remainder(src, space, rep_block, rep_block, np.ones(src.n_blocks, dtype=bool))
    return Plan(rep_block, ("",) * src.n_blocks, rep, (), ())


def cluster_plan(src: Source, space: FeatureSpace, cfg: TsConfig, picks: list[forced_mod.Pick]) -> Plan:
    """Forced blocks become periods; the other blocks are Ward-clustered into n_periods - n_F clusters with medoids."""
    reasons = forced_mod.merged(picks)
    n_f, k_c = len(reasons), cfg.n_periods - len(reasons)
    if k_c < 1:
        raise DataError(f"ts.too_many_forced: n_periods = {cfg.n_periods} leaves no cluster for {n_f} forced periods")
    pool = np.array([j for j in range(src.n_blocks) if j not in reasons], dtype=int)
    if k_c > len(pool):
        raise DataError(f"ts.n_periods = {cfg.n_periods} exceeds the {src.n_blocks} blocks (forced: {n_f})")
    labels, medoids, history = ward_cluster(space.x[pool], k_c)
    medoid_blocks = {c: int(pool[m]) for c, m in medoids.items()}
    rep_block = np.array(sorted(set(reasons) | set(medoid_blocks.values())))
    period_of = {int(b): i for i, b in enumerate(rep_block)}
    rep = np.empty(src.n_blocks, dtype=int)
    for j in reasons:
        rep[j] = period_of[j]
    rep[pool] = [period_of[medoid_blocks[int(c)]] for c in labels]
    reason = tuple(reasons.get(int(b), "") for b in rep_block)
    rep = _with_remainder(src, space, rep, rep_block, np.array([not r for r in reason]))
    merges = tuple((int(pool[a]) + 1, int(pool[b]) + 1, cost, size) for a, b, cost, size in history)
    return Plan(rep_block, reason, rep, tuple(picks), merges)


def weights(src: Source, plan: Plan) -> np.ndarray:
    """w_p = sum of omega_j over the blocks mapped to p (7.1.5)."""
    return np.bincount(plan.rep, weights=src.omega, minlength=plan.n_periods)
