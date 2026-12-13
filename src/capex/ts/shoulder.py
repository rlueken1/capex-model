"""Peak-shoulder periods `ts.shoulder` (formulation 7.1.3a, F-0.7): the blocks holding the top-H system net-load hours become
forced periods (w = 1, never rescaled), chosen greedily by uncovered top-hour count. Preprocessing only; the LP is unchanged."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ..errors import DataError
from .features import net_load
from .source import T_BLOCK, Fleet, Source

REASON = "shoulder"
SHORT = "ts.shoulder_short"


@dataclass(frozen=True)
class Shoulder:
    """The selection of 7.1.3a: H, L*, k, the chosen blocks (0-based, in greedy order), c_j of every block with a top hour,
    block max NL of the chosen blocks, and the coverage of T* by all forced blocks."""
    hours: int
    l_star: float
    k: int
    blocks: tuple[int, ...]
    c: dict[int, int]
    max_nl: tuple[float, ...]
    coverage: float

    @property
    def k_eff(self) -> int:
        return len(self.blocks)

    def as_dict(self) -> dict:
        """The `periods_meta.json` `shoulder` object (7.1.9); blocks 1-based."""
        return {"hours": self.hours, "l_star": self.l_star, "k": self.k, "k_eff": self.k_eff, "coverage": self.coverage,
                "blocks": [{"block": j + 1, "c_j": self.c[j], "max_nl": m} for j, m in zip(self.blocks, self.max_nl)]}


def system_net_load(src: Source, fleet: Fleet) -> np.ndarray:
    """System net load over the full blocks, (J, 72): the same sum over zones as the 7.1.3 `peak_net_load` rule."""
    return src.blocks(sum(net_load(src, fleet, z) for z in range(len(src.zones))))[0]


def select(nl: np.ndarray, forced: set[int], hours: int, k: int) -> Shoulder:
    """7.1.3a steps 1-5 on full-block net load `nl` (J, 72) with the forced set `forced` (0-based blocks)."""
    n_blocks = nl.shape[0]
    if hours > n_blocks * T_BLOCK:
        raise DataError(f"ts.shoulder.hours = {hours} exceeds the {n_blocks * T_BLOCK} full-block hours (J*72)")
    flat = nl.ravel()
    order = np.lexsort((np.arange(flat.size), -flat))[:hours]          # NL descending, ties by (j, h) ascending
    blocks_of_top = order // T_BLOCK
    counts = np.bincount(blocks_of_top, minlength=n_blocks)
    c = {int(j): int(counts[j]) for j in np.flatnonzero(counts)}
    block_max = nl.max(axis=1)
    candidates = sorted((j for j in c if j not in forced), key=lambda j: (-c[j], -block_max[j], j))
    chosen = tuple(candidates[:k])
    covered = sum(c[j] for j in c if j in forced or j in chosen)
    return Shoulder(hours, float(flat[order[-1]]), k, chosen, c, tuple(float(block_max[j]) for j in chosen), covered / hours)
