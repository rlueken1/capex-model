"""Inter-period storage linking (formulation 7.2): the linked set, the block structure and the chronological state."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .data import T, Case
from .ts.config import INTER_PERIOD


@dataclass(frozen=True)
class Linking:
    """Linked storage R^LD and the real blocks j of `block_map` (formulation 7.2)."""
    res: np.ndarray        # (L,) positions in `case.storage` of the linked resources
    blocks: tuple[int, ...]  # block ids j = 1..J-bar
    rep: np.ndarray        # (J,) position in `case.periods` of rep(j)
    hours: np.ndarray      # (J,) h_j

    @property
    def n_blocks(self) -> int:
        return len(self.blocks)


def linked_mask(case: Case) -> np.ndarray:
    """(S,) bool: resources in R^LD. `off` and every case below F-0.5 (no `ts` record): none; `flagged`: `long_duration`; `all`: all."""
    st = case.storage
    mode = (case.switches or {}).get(INTER_PERIOD, "flagged") if case.ts is not None else "off"
    return np.ones(len(st.ids), bool) if mode == "all" else st.long_duration & (mode == "flagged")


def linking(case: Case) -> Linking | None:
    """The linking structure of a case, or None when R^LD is empty (the LP and outputs are then Gate 4 unchanged)."""
    mask = linked_mask(case)
    if not mask.any():
        return None
    bm = case.block_map.sort_values("block_j")
    pos = {p: i for i, p in enumerate(case.periods)}
    return Linking(res=np.flatnonzero(mask), blocks=tuple(int(j) for j in bm["block_j"]),
                   rep=np.array([pos[p] for p in bm["period_id"]], dtype=np.int64), hours=bm["hours"].to_numpy(np.int64))


def unlinked(n_storage: int, link: Linking | None) -> np.ndarray:
    """Positions of the storage resources that keep the cyclic Gate 1 rows (everything outside R^LD)."""
    keep = np.ones(n_storage, bool)
    if link is not None:
        keep[link.res] = False
    return np.flatnonzero(keep)


def local_trajectory(case: Case, link: Linking, ch: np.ndarray, dis: np.ndarray) -> np.ndarray:
    """(L,J,T) intra-block SOC change recomputed from case eta_c, eta_d, sigma and the primal c, d of each block's
    representative period, starting at 0 (the `st_soc` recursion of 7.2)."""
    st, r = case.storage, link.res
    sig, eta_c, eta_d = (a[r][:, None] for a in (st.sigma, st.eta_c, st.eta_d))
    c, d = ch[r][:, link.rep], dis[r][:, link.rep]
    e = np.zeros(c.shape)
    prev = np.zeros(c.shape[:2])
    for t in range(T):
        prev = (1 - sig) * prev + eta_c * c[:, :, t] - d[:, :, t] / eta_d
        e[:, :, t] = prev
    return e


def chronological_start(case: Case, link: Linking, local: np.ndarray, b_first: np.ndarray) -> np.ndarray:
    """(L,J+1) block-start SOC from the chronological recursion over all hours started at B_1 (column J = year closure)."""
    sig = case.storage.sigma[link.res]
    start = np.empty((len(link.res), link.n_blocks + 1))
    start[:, 0] = b_first
    for j in range(link.n_blocks):
        h = link.hours[j]
        start[:, j + 1] = (1 - sig) ** h * start[:, j] + local[:, j, h - 1]
    return start


def chronological_soc(case: Case, link: Linking, start: np.ndarray, local: np.ndarray) -> np.ndarray:
    """(L,J,T) e^chr_{r,j,t} = (1-sigma)^t S_j + e_{rep(j),t} for start states S_j (7.2, exact superposition)."""
    sig = case.storage.sigma[link.res][:, None, None]
    return (1 - sig) ** np.arange(1, T + 1) * start[:, :, None] + local
