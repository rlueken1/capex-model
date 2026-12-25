"""Multi-year LP (formulation 7.0.3-7.0.5): per-year copies of the single-year LP, vintage build columns and `cap_acc`.
A foresight window (7.0.11) is the same LP on the window's years, with earlier vintages as fixed build columns."""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .. import model
from ..config import Scaling
from ..data import Case
from ..reserves import lp as reserves_lp
from .data import BUILD_BLOCKS

CAP_BLOCKS = {"x": "K", "xP": "P", "xE": "E"}
VINTAGE_ROWS = ("st_dur_lo", "st_dur_hi")     # one pair per vintage, on the build columns


def _expand(layout: model._Layout, blocks: dict[str, model.Block], case: Case, vintage: tuple[str, ...]) -> None:
    """Add every single-year block with a year axis after its first dimension. Build families get the vintage axis of
    the case (ragged where a vintage has no column); the `vintage` row families get one member per model year."""
    my = case.my
    for name, b in blocks.items():
        if name in BUILD_BLOCKS:
            layout.add(name, (b.dims[0], "vintage"), (b.ids[0], my.vintages), my.builds[name].present)
            continue
        lead = b.dims.index("period") if "period" in b.dims else 1     # the year axis follows the leading index sets
        dim = "vintage" if name in vintage else "year"
        dims, ids = (*b.dims[:lead], dim, *b.dims[lead:]), (*b.ids[:lead], my.cfg.years, *b.ids[lead:])
        present = None
        if isinstance(b, model.RaggedBlock):
            present = np.broadcast_to(np.expand_dims(b.present, lead), tuple(map(len, ids)))
        if isinstance(b, model.InterleavedBlock):
            if name == "gen_max":
                layout.split("gen_max", "res_head", dims, ids, present)
        else:
            layout.add(name, dims, ids, present)


def year_index(single: dict[str, model.Block], multi: dict[str, model.Block], size: int, n_years: int, k: int) -> np.ndarray:
    """Position in the multi-year LP of every member of the single-year layout, for year k (build columns: the year's
    own vintage, which follows any earlier fixed vintage on the vintage axis)."""
    out = np.empty(size, dtype=np.int64)
    for name, b in single.items():
        if b.size:
            lead = next(a for a, d in enumerate(multi[name].dims) if d in ("year", "vintage"))
            rest, width = int(np.prod(b.shape[lead:])), multi[name].shape[lead]
            i = b.flats()
            out[b.at(i)] = multi[name].at((i // rest * width + width - n_years + k) * rest + i % rest)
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
        ri3, vi, yi3 = np.nonzero(b.survival[cand])
        parts.append((row + ri3 * n + yi3, build.idx(cand[ri3], vi), -1.0))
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
    if not case.my.accounted:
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
    cols, rows = model._Layout(), model._Layout()
    _expand(cols, {n: b for n, b in lp.cols.items() if n not in reserves_lp.COLUMNS}, case, BUILD_BLOCKS)
    _expand(rows, {n: b for n, b in lp.rows.items() if n not in reserves_lp.ROWS}, case, VINTAGE_ROWS)
    if case.my.accounted:
        _capacity_blocks(case, cols, rows)
    _expand(cols, {n: b for n, b in lp.cols.items() if n in reserves_lp.COLUMNS}, case, BUILD_BLOCKS)
    _expand(rows, {n: b for n, b in lp.rows.items() if n in reserves_lp.ROWS}, case, VINTAGE_ROWS)
    return cols, rows


def _put(vec: np.ndarray, block: model.Block, values: np.ndarray) -> None:
    vec[block.offset:block.offset + block.size] = block.members(values)


def _build_columns(case: Case, cols: model._Layout, scaling: Scaling, c: np.ndarray, col_lo: np.ndarray,
                   col_hi: np.ndarray) -> None:
    """Cost and bounds of the build columns: 0 <= x <= X^max, or x = x^ for a fixed column (7.0.11 item 2e)."""
    for name in BUILD_BLOCKS:
        b, blk = case.my.builds[name], cols.blocks[name]
        _put(c, blk, b.cost * scaling.cost_factor)
        _put(col_hi, blk, b.xmax * scaling.k_p)
        _put(col_lo, blk, np.where(b.fixed, b.xmax, 0.0) * scaling.k_p)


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
    _build_columns(case, cols, scaling, c, col_lo, col_hi)
    if my.accounted:
        cap, rhs = _capacity_parts(case, cols, rows)
        parts += cap
        blk = rows.blocks["cap_acc"]
        blk.put(row_lo, (rhs * scaling.k_p).reshape(blk.shape))
        blk.put(row_hi, (rhs * scaling.k_p).reshape(blk.shape))
    return model.LP(a=model._triplets(parts, (rows.size, cols.size)), c=c, row_lo=row_lo, row_hi=row_hi, col_lo=col_lo,
                    col_hi=col_hi, rows=rows.blocks, cols=cols.blocks, scaling=scaling)


def _as_layout(lp: model.LP) -> model._Layout:
    layout = model._Layout()
    layout.blocks, layout.size = lp.cols, lp.n_cols
    return layout
