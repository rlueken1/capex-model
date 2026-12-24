"""Multi-year LP (formulation 7.0.3-7.0.5): per-year copies of the single-year LP, vintage build columns and `cap_acc`."""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import scipy.sparse as sp

from .. import model
from ..config import Scaling
from ..data import Case
from .data import BUILD_BLOCKS

CAP_BLOCKS = {"x": "K", "xP": "P", "xE": "E"}
VINTAGE_ROWS = ("st_dur_lo", "st_dur_hi")     # one pair per vintage, on the build columns


def _expand(layout: model._Layout, blocks: dict[str, model.Block], years: tuple[int, ...], vintage: tuple[str, ...]) -> None:
    """Add every single-year block with a year axis (`vintage` for build families) after its first dimension."""
    for name, b in blocks.items():
        dim = "vintage" if name in vintage else "year"
        layout.add(name, (b.dims[0], dim, *b.dims[1:]), (b.ids[0], years, *b.ids[1:]))


def year_index(single: dict[str, model.Block], multi: dict[str, model.Block], size: int, n_years: int, k: int) -> np.ndarray:
    """Position in the multi-year LP of every member of the single-year layout, for year (or vintage) k."""
    out = np.empty(size, dtype=np.int64)
    for name, b in single.items():
        rest = int(np.prod(b.shape[1:]))
        i = np.arange(b.size)
        if b.size:
            out[b.offset:b.offset + b.size] = multi[name].offset + (i // rest * n_years + k) * rest + i % rest
    return out


def _capacity_blocks(case: Case, cols: model._Layout, rows: model._Layout) -> None:
    """K, P, E columns (candidates) and the `cap_acc` rows, appended after everything else (N >= 2 only)."""
    years, members = case.my.cfg.years, []
    for name in BUILD_BLOCKS:
        b = case.my.builds[name]
        ids = tuple(i for i, c in zip(b.ids, b.candidate) if c)
        cols.add(CAP_BLOCKS[name], ("resource", "year"), (ids, years))
        members += [i if name == "x" else f"{i}:{CAP_BLOCKS[name]}" for i in ids]
    rows.add("cap_acc", ("resource", "year"), (tuple(members), years))


def _capacity_parts(case: Case, cols: model._Layout, rows: model._Layout) -> tuple[list[tuple], np.ndarray]:
    """`cap_acc`: K_{r,y} - sum_v s_{r,v,y} x_{r,v} = K0_{r,y}; returns the triplets and the right-hand sides."""
    parts, rhs, row = [], [], rows.blocks["cap_acc"].offset
    n = len(case.my.cfg.years)
    for name in BUILD_BLOCKS:
        b = case.my.builds[name]
        cand = np.flatnonzero(b.candidate)
        cap, build = cols.blocks[CAP_BLOCKS[name]], cols.blocks[name]
        ri, yi = np.indices((len(cand), n))
        rid = row + ri * n + yi
        parts.append((rid, cap.idx(ri, yi), 1.0))
        ri3, vi, yi3 = np.indices((len(cand), n, n))
        parts.append((row + ri3 * n + yi3, build.idx(cand[ri3], vi), -b.survival[cand].astype(float)))
        rhs.append(b.k0[cand].ravel())
        row += rid.size
    return parts, np.concatenate(rhs)


def _to_capacity(case: Case, lp: model.LP, cols: model._Layout, k: int) -> np.ndarray:
    """For every single-year build column of year k: its K/P/E column (-1 for existing-only resources, which have none)."""
    out = np.full(lp.n_cols, -1, dtype=np.int64)
    for name in BUILD_BLOCKS:
        cand = np.flatnonzero(case.my.builds[name].candidate)
        out[lp.cols[name].offset + cand] = cols.blocks[CAP_BLOCKS[name]].idx(np.arange(len(cand)), np.full(len(cand), k))
    return out


def _year_parts(case: Case, lp: model.LP, rows: model._Layout, cols: model._Layout, rmap: np.ndarray, cmap: np.ndarray,
                k: int) -> tuple:
    """Matrix triplets of year k; under N >= 2 capacity expressions use the K/P/E columns instead of the build columns."""
    a = lp.a.tocoo()
    r, c, v = rmap[a.row], cmap[a.col], a.data
    if len(case.my.cfg.years) == 1:
        return r, c, v
    build, vintage = np.zeros(lp.n_cols, bool), np.zeros(lp.n_rows, bool)
    for blocks, names, mask in ((lp.cols, BUILD_BLOCKS, build), (lp.rows, VINTAGE_ROWS, vintage)):
        for name in names:
            mask[blocks[name].offset:blocks[name].offset + blocks[name].size] = True
    swap = build[a.col] & ~vintage[a.row]
    c = np.where(swap, _to_capacity(case, lp, cols, k)[a.col], c)
    keep = c >= 0
    return r[keep], c[keep], v[keep]


def _layouts(case: Case, lp: model.LP) -> tuple[model._Layout, model._Layout]:
    years = case.my.cfg.years
    cols, rows = model._Layout(), model._Layout()
    _expand(cols, lp.cols, years, BUILD_BLOCKS)
    _expand(rows, lp.rows, years, VINTAGE_ROWS)
    if len(years) > 1:
        _capacity_blocks(case, cols, rows)
    return cols, rows


def build_lp(case: Case, scaling: Scaling) -> model.LP:
    my, n = case.my, len(case.my.cfg.years)
    singles = [model.build_lp(yc, scaling) for yc in my.cases]
    cols, rows = _layouts(case, singles[0])
    c, col_lo, col_hi = np.zeros(cols.size), np.full(cols.size, -np.inf), np.full(cols.size, np.inf)
    row_lo, row_hi = np.zeros(rows.size), np.zeros(rows.size)
    parts = []
    for k, (yc, lp) in enumerate(zip(my.cases, singles)):
        cmap = year_index(lp.cols, cols.blocks, lp.n_cols, n, k)
        rmap = year_index(lp.rows, rows.blocks, lp.n_rows, n, k)
        weighted = replace(yc, w=my.omega[k] * yc.w)        # (omega_y w_p) is formed first (7.0.5)
        c[cmap] = model._costs(weighted, _as_layout(lp)) * scaling.cost_factor
        col_lo[cmap], col_hi[cmap], row_lo[rmap], row_hi[rmap] = lp.col_lo, lp.col_hi, lp.row_lo, lp.row_hi
        parts.append(_year_parts(case, lp, rows, cols, rmap, cmap, k))
    for name in BUILD_BLOCKS:
        b, blk = my.builds[name], cols.blocks[name]
        blk.view(c)[:] = b.cost * scaling.cost_factor
        blk.view(col_hi)[:] = b.xmax * scaling.k_p
    if n > 1:
        cap, rhs = _capacity_parts(case, cols, rows)
        parts += cap
        blk = rows.blocks["cap_acc"]
        row_lo[blk.offset:], row_hi[blk.offset:] = rhs * scaling.k_p, rhs * scaling.k_p
    return model.LP(a=model._triplets(parts, (rows.size, cols.size)), c=c, row_lo=row_lo, row_hi=row_hi, col_lo=col_lo,
                    col_hi=col_hi, rows=rows.blocks, cols=cols.blocks, scaling=scaling)


def _as_layout(lp: model.LP) -> model._Layout:
    layout = model._Layout()
    layout.blocks, layout.size = lp.cols, lp.n_cols
    return layout
