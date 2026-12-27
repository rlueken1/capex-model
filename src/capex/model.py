"""LP assembly (formulation section 2) with scaling (section 6.1). Every row/column block carries its spec label."""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
import scipy.sparse as sp

from . import network
from .config import Scaling
from .data import T, Case
from .prm import AREA
from .reserves import lp as reserves_lp
from .storage_link import Linking, linking, unlinked

INF = np.inf


@dataclass(frozen=True)
class Block:
    """A contiguous family of rows or columns: spec label, index sets and their ids."""
    name: str
    dims: tuple[str, ...]
    ids: tuple[tuple, ...]
    offset: int

    @property
    def shape(self) -> tuple[int, ...]:
        return tuple(len(i) for i in self.ids)

    @property
    def size(self) -> int:
        return int(np.prod(self.shape))

    def idx(self, *ix: np.ndarray) -> np.ndarray:
        """Flat positions of index tuples (integer positions per dimension)."""
        grids = np.broadcast_arrays(*(np.asarray(a, dtype=np.int64) for a in ix))
        if self.size == 0 or grids[0].size == 0:
            return np.empty(grids[0].shape, dtype=np.int64)
        return self.offset + np.ravel_multi_index(tuple(grids), self.shape)

    def view(self, vec: np.ndarray) -> np.ndarray:
        """Slice of a full-length vector reshaped to this block's shape."""
        return vec[self.offset:self.offset + self.size].reshape(self.shape)

    def at(self, flat: np.ndarray) -> np.ndarray:
        """Vector positions of row-major positions inside this block's shape."""
        return self.offset + flat

    def flats(self) -> np.ndarray:
        """Row-major positions inside the shape of the members, in `frame()` order."""
        return np.arange(self.size)

    def put(self, vec: np.ndarray, values: np.ndarray) -> None:
        """Write a shape-like array into the members' positions of a full-length vector."""
        vec[self.at(self.flats())] = self.members(values)

    def members(self, values: np.ndarray) -> np.ndarray:
        """A shape-like array as the vector of this block's members, in `frame()` order."""
        return np.broadcast_to(values, self.shape).ravel()

    def frame(self) -> pd.DataFrame:
        """Labelled index table: one row per member, columns = dims."""
        return self._index_table(np.indices(self.shape).reshape(len(self.shape), -1))

    def _index_table(self, grids: Sequence[np.ndarray]) -> pd.DataFrame:
        """Label and ids at the given positions per dimension. Pandas infers the type of each id once, not once per member;
        a block with an empty dimension has untyped (object) columns."""
        typed = {d: pd.Series(np.asarray(() if 0 in self.shape else ids, dtype=object)).array for d, ids in zip(self.dims, self.ids)}
        cols = {d: ids.take(g) for (d, ids), g in zip(typed.items(), grids)}
        return pd.DataFrame({"label": self.name, **cols})


@dataclass(frozen=True, eq=False)
class RaggedBlock(Block):
    """A block with members only where `present` (an array of the block's shape) is True: the build columns of a foresight
    window, where a vintage dead before the window has no column (formulation 7.0.11 item 2e). `view` gives a read-only
    array of the full shape with 0 for absent members."""
    present: np.ndarray

    @property
    def size(self) -> int:
        return int(self.present.sum())

    def at(self, flat: np.ndarray) -> np.ndarray:
        rank = np.cumsum(self.present.ravel()) - 1
        if not self.present.ravel()[flat].all():
            raise IndexError(f"block {self.name}: absent member addressed")
        return self.offset + rank[flat]

    def idx(self, *ix: np.ndarray) -> np.ndarray:
        grids = np.broadcast_arrays(*(np.asarray(a, dtype=np.int64) for a in ix))
        return self.at(np.ravel_multi_index(tuple(grids), self.shape))

    def flats(self) -> np.ndarray:
        return np.flatnonzero(self.present)

    def view(self, vec: np.ndarray) -> np.ndarray:
        out = np.zeros(self.shape, dtype=vec.dtype)
        out[self.present] = self._entries(vec)
        out.flags.writeable = False
        return out

    def _entries(self, vec: np.ndarray) -> np.ndarray:
        """The members' entries of a full-length vector, in `frame()` order: they are contiguous."""
        return vec[self.offset:self.offset + self.size]

    def members(self, values: np.ndarray) -> np.ndarray:
        return np.broadcast_to(values, self.shape)[self.present]

    def frame(self) -> pd.DataFrame:
        return self._index_table(np.nonzero(self.present))


@dataclass(frozen=True, eq=False)
class InterleavedBlock(RaggedBlock):
    """One of two row families sharing a span of rows member by member (`gen_max` / `res_head`, formulation 7.3.5):
    `offset` is the start of the span, and a member sits at its row-major position in the full shape."""

    def at(self, flat: np.ndarray) -> np.ndarray:
        if not self.present.ravel()[flat].all():
            raise IndexError(f"block {self.name}: absent member addressed")
        return self.offset + flat

    def _entries(self, vec: np.ndarray) -> np.ndarray:
        return vec[self.offset:self.offset + self.present.size][self.present.ravel()]


@dataclass(frozen=True)
class LP:
    """min c'x s.t. row_lo <= A x <= row_hi, col_lo <= x <= col_hi, in scaled units."""
    a: sp.csr_matrix
    c: np.ndarray
    row_lo: np.ndarray
    row_hi: np.ndarray
    col_lo: np.ndarray
    col_hi: np.ndarray
    rows: dict[str, Block]
    cols: dict[str, Block]
    scaling: Scaling
    integrality: np.ndarray | None = None    # per-column integrality flags; None = every column continuous (L1: must stay so)

    @property
    def col_scale(self) -> np.ndarray:
        return column_scale(self.cols, self.n_cols, self.scaling.k_p)

    @property
    def row_scale(self) -> np.ndarray:
        return row_scale(self.rows, self.n_rows, self.scaling.k_p)

    @property
    def n_rows(self) -> int:
        return self.a.shape[0]

    @property
    def n_cols(self) -> int:
        return self.a.shape[1]


@dataclass(frozen=True)
class _Net:
    """DC power flow data of one build (formulation 7.4a.2): form, islands, susceptance, PTDF (ptdf form only)."""
    form: str
    isl: network.Islands
    b: np.ndarray           # (L,) MW/rad (0 for DC links)
    h: np.ndarray | None    # (L,N) (zero rows for DC links)
    ac: np.ndarray          # (La,) positions of the AC lines in links.csv order


def _net(case: Case) -> _Net | None:
    if not case.dcpf:
        return None
    isl = network.islands(case)
    return _Net(case.dcpf_form, isl, network.susceptance_mw_rad(case),
                network.ptdf(case, isl) if case.dcpf_form == "ptdf" else None, np.flatnonzero(~case.links.is_dc))


def column_scale(cols: dict[str, Block], n_cols: int, k_p: float) -> np.ndarray:
    """Per-column scale of x~ = scale x: k_P, except the unscaled angles theta (formulation 7.4a.2)."""
    scale = np.full(n_cols, k_p)
    if "theta" in cols:
        scale[cols["theta"].offset:cols["theta"].offset + cols["theta"].size] = 1.0
    return scale


def row_scale(rows: dict[str, Block], n_rows: int, k_p: float) -> np.ndarray:
    """Per-row scale k_i (scaled row = k_i x I/O row): k_P, except the rad rows `ref_angle` (k = 1, formulation 6.1)."""
    scale = np.full(n_rows, k_p)
    if "ref_angle" in rows:
        scale[rows["ref_angle"].offset:rows["ref_angle"].offset + rows["ref_angle"].size] = 1.0
    return scale


class _Layout:
    """Sequential block allocator."""

    def __init__(self) -> None:
        self.blocks: dict[str, Block] = {}
        self.size = 0

    def add(self, name: str, dims: tuple[str, ...], ids: tuple[tuple, ...], present: np.ndarray | None = None) -> Block:
        """`present` (default: every member) marks the members of a ragged block."""
        whole = present is None or bool(present.all())
        block = Block(name, dims, ids, self.size) if whole else RaggedBlock(name, dims, ids, self.size, present)
        self.blocks[name] = block
        self.size += block.size
        return block

    def split(self, first: str, second: str, dims: tuple[str, ...], ids: tuple[tuple, ...], present: np.ndarray,
              offset: int | None = None) -> None:
        """Two interleaved families over one span: `first` holds the members of `present`, `second` the rest. With
        `offset` the span already exists and `first` is relabelled in place; without it the span is appended."""
        span = offset is None
        offset = self.size if span else offset
        pair = {first: InterleavedBlock(first, dims, ids, offset, present),
                second: InterleavedBlock(second, dims, ids, offset, ~present)}
        blocks: dict[str, Block] = {}
        for name, block in self.blocks.items():       # keep the order: the pair takes the place of `first`
            blocks.update(pair if name == first else {name: block})
        self.blocks = blocks if first in blocks else {**blocks, **pair}
        self.size += present.size if span else 0


def _layouts(case: Case, dur_lo_ix: np.ndarray, dur_hi_ix: np.ndarray, net: _Net | None, link: Linking | None
             ) -> tuple[_Layout, _Layout]:
    gen_ids, st_ids = case.gen.ids, case.storage.ids
    pt = (tuple(case.periods), tuple(range(1, T + 1)))
    cols, rows = _Layout(), _Layout()
    for name, ids in (("x", gen_ids), ("xP", st_ids), ("xE", st_ids)):
        cols.add(name, ("resource",), (ids,))
    for name, dim, ids in (("g", "resource", gen_ids), ("ch", "resource", st_ids), ("dis", "resource", st_ids),
                           ("soc", "resource", st_ids), ("flow", "link", case.links.ids),
                           ("use", "zone", case.zones)):
        cols.add(name, (dim, "period", "t"), (ids, *pt))
    if net is None or net.form == "angle":
        rows.add("bal", ("zone", "period", "t"), (case.zones, *pt))
    rows.add("gen_max", ("resource", "period", "t"), (gen_ids, *pt))
    for name in ("st_pwr", "st_soc"):
        rows.add(name, ("resource", "period", "t"), (st_ids, *pt))
    cyclic_ids = tuple(np.asarray(st_ids, dtype=object)[unlinked(len(st_ids), link)])
    rows.add("st_emax", ("resource", "period", "t"), (cyclic_ids, *pt))
    st_ids_arr = np.asarray(st_ids, dtype=object)
    rows.add("st_dur_lo", ("resource",), (tuple(st_ids_arr[dur_lo_ix]),))
    rows.add("st_dur_hi", ("resource",), (tuple(st_ids_arr[dur_hi_ix]),))
    if net is not None:
        _add_network(case, cols, rows, net, pt)
    if link is not None:
        _add_linking(case, cols, rows, link, pt)
    if case.prm is not None:
        rows.add("prm", ("area",), ((AREA,),))
    if case.reserves is not None:
        reserves_lp.add_blocks(case, cols, rows, pt)
    return cols, rows


def _add_linking(case: Case, cols: _Layout, rows: _Layout, link: Linking, pt: tuple[tuple, tuple]) -> None:
    """Formulation 7.2: columns soc_hi, soc_lo, soc_b and rows st_imax, st_imin, st_link, st_link_hi, st_link_lo."""
    ids = tuple(np.asarray(case.storage.ids, dtype=object)[link.res])
    cols.add("soc_hi", ("resource", "period"), (ids, pt[0]))
    cols.add("soc_lo", ("resource", "period"), (ids, pt[0]))
    cols.add("soc_b", ("resource", "block"), (ids, link.blocks))
    for name in ("st_imax", "st_imin"):
        rows.add(name, ("resource", "period", "t"), (ids, *pt))
    for name in ("st_link", "st_link_hi", "st_link_lo"):
        rows.add(name, ("resource", "block"), (ids, link.blocks))


def _add_network(case: Case, cols: _Layout, rows: _Layout, net: _Net, pt: tuple[tuple, tuple]) -> None:
    """dcpf blocks (7.4a.3, 7.4a.4): kvl/ref_angle rows and theta columns, or bal_sys/ptdf_flow rows."""
    ac_ids = tuple(np.asarray(case.links.ids, dtype=object)[net.ac])      # DC links have no kvl / ptdf_flow row (7.4a.12)
    if net.form == "angle":
        cols.add("theta", ("zone", "period", "t"), (case.zones, *pt))
        rows.add("kvl", ("link", "period", "t"), (ac_ids, *pt))
        rows.add("ref_angle", ("island", "period", "t"), (net.isl.ids, *pt))
    else:
        rows.add("bal_sys", ("island", "period", "t"), (net.isl.ids, *pt))
        rows.add("ptdf_flow", ("link", "period", "t"), (ac_ids, *pt))


def _triplets(parts: list[tuple[np.ndarray, np.ndarray, np.ndarray]], shape: tuple[int, int]) -> sp.csr_matrix:
    rows = np.concatenate([p[0].ravel() for p in parts])
    cols = np.concatenate([p[1].ravel() for p in parts])
    vals = np.concatenate([np.broadcast_to(p[2], p[0].shape).ravel() for p in parts]).astype(float)
    mat = sp.coo_matrix((vals, (rows, cols)), shape=shape).tocsr()
    mat.eliminate_zeros()
    return mat


def _bal_parts(case: Case, cols: _Layout, rows: _Layout) -> list[tuple]:
    """bal[z,p,t]: nodal balance with transport links (formulation 2.2)."""
    gen, st, lk = case.gen, case.storage, case.links
    cb, rb = cols.blocks, rows.blocks
    gi, gp, gt = np.indices((len(gen.ids), len(case.periods), T))
    si, sp_, stt = np.indices((len(st.ids), len(case.periods), T))
    li, lp_, lt = np.indices((len(lk.ids), len(case.periods), T))
    zi, zp, zt = np.indices((len(case.zones), len(case.periods), T))
    return [
        (rb["bal"].idx(gen.zone[gi], gp, gt), cb["g"].idx(gi, gp, gt), 1.0),
        (rb["bal"].idx(st.zone[si], sp_, stt), cb["dis"].idx(si, sp_, stt), 1.0),
        (rb["bal"].idx(st.zone[si], sp_, stt), cb["ch"].idx(si, sp_, stt), -1.0),
        (rb["bal"].idx(lk.end[li], lp_, lt), cb["flow"].idx(li, lp_, lt), 1.0),
        (rb["bal"].idx(lk.origin[li], lp_, lt), cb["flow"].idx(li, lp_, lt), -1.0),
        (rb["bal"].idx(zi, zp, zt), cb["use"].idx(zi, zp, zt), 1.0)]


def _angle_parts(case: Case, cols: _Layout, rows: _Layout, net: _Net, k_p: float) -> list[tuple]:
    """kvl[l,p,t] over AC lines: f - b (theta_o - theta_e) = 0 with b scaled by k_P; ref_angle[i,p,t]: theta_ref = 0."""
    lk, n_p = case.links, len(case.periods)
    cb, rb = cols.blocks, rows.blocks
    li, lp_, lt = np.indices((len(net.ac), n_p, T))
    ii, ip, it = np.indices((len(net.isl.ids), n_p, T))
    kb = (k_p * net.b[net.ac])[li]
    return [
        (rb["kvl"].idx(li, lp_, lt), cb["flow"].idx(net.ac[li], lp_, lt), 1.0),
        (rb["kvl"].idx(li, lp_, lt), cb["theta"].idx(lk.origin[net.ac][li], lp_, lt), -kb),
        (rb["kvl"].idx(li, lp_, lt), cb["theta"].idx(lk.end[net.ac][li], lp_, lt), kb),
        (rb["ref_angle"].idx(ii, ip, it), cb["theta"].idx(net.isl.ref[ii], ip, it), 1.0)]


def _ptdf_parts(case: Case, cols: _Layout, rows: _Layout, net: _Net) -> list[tuple]:
    """bal_sys[i,p,t] and ptdf_flow[l,p,t] over AC lines: every injection column enters with its sign and node
    (7.4a.4); a DC link enters as an injection pair at its end buses (hook H1, 7.4a.12)."""
    gen, st, n_p = case.gen, case.storage, len(case.periods)
    cb, rb, h, ac = cols.blocks, rows.blocks, net.h[net.ac], net.ac
    injection = [(cb["g"], gen.zone, 1.0), (cb["dis"], st.zone, 1.0), (cb["ch"], st.zone, -1.0),
                 (cb["use"], np.arange(len(case.zones)), 1.0)]
    parts = []
    for blk, node, sign in injection:
        mi, mp, mt = np.indices((len(node), n_p, T))
        parts.append((rb["bal_sys"].idx(net.isl.node[node][mi], mp, mt), blk.idx(mi, mp, mt), sign))
        li, mi, mp, mt = np.indices((len(ac), len(node), n_p, T))
        parts.append((rb["ptdf_flow"].idx(li, mp, mt), blk.idx(mi, mp, mt), -sign * h[li, node[mi]]))
    li, lp_, lt = np.indices((len(ac), n_p, T))
    parts.append((rb["ptdf_flow"].idx(li, lp_, lt), cb["flow"].idx(ac[li], lp_, lt), 1.0))
    return parts + _dc_ptdf_parts(case, cols, rows, net)


def _dc_ptdf_parts(case: Case, cols: _Layout, rows: _Layout, net: _Net) -> list[tuple]:
    """DC flow f_k as +f_k at e(k) and -f_k at o(k): `bal_sys` and `ptdf_flow` coefficients -(H_{l,e}-H_{l,o})."""
    lk, n_p, ac = case.links, len(case.periods), net.ac
    cb, rb, h = cols.blocks, rows.blocks, net.h[net.ac]
    dc = np.flatnonzero(lk.is_dc)
    ki, kp, kt = np.indices((len(dc), n_p, T))
    li, lki, lp_, lt = np.indices((len(ac), len(dc), n_p, T))
    return [
        (rb["bal_sys"].idx(net.isl.node[lk.end[dc]][ki], kp, kt), cb["flow"].idx(dc[ki], kp, kt), 1.0),
        (rb["bal_sys"].idx(net.isl.node[lk.origin[dc]][ki], kp, kt), cb["flow"].idx(dc[ki], kp, kt), -1.0),
        (rb["ptdf_flow"].idx(li, lp_, lt), cb["flow"].idx(dc[lki], lp_, lt),
         -(h[li, lk.end[dc][lki]] - h[li, lk.origin[dc][lki]]))]


def _device_parts(case: Case, cols: _Layout, rows: _Layout, dur_lo_ix: np.ndarray, dur_hi_ix: np.ndarray,
                  link: Linking | None) -> list[tuple]:
    gen, st = case.gen, case.storage
    cb, rb = cols.blocks, rows.blocks
    n_g, n_s, n_p = len(gen.ids), len(st.ids), len(case.periods)
    gi, gp, gt = np.indices((n_g, n_p, T))
    si, sp_, stt = np.indices((n_s, n_p, T))
    t_prev = (stt - 1) % T
    cyclic = np.ones(n_s, bool)                 # linked storage starts each period at e = 0 (non-cyclic st_soc, 7.2)
    if link is not None:
        cyclic[link.res] = False
    keep_prev = cyclic[si] | (stt > 0)
    unl = unlinked(n_s, link)
    ui, up, ut = np.indices((len(unl), n_p, T))
    return [
        # gen_max[r,p,t]: g - A x <= A K0
        (rb["gen_max"].idx(gi, gp, gt), cb["g"].idx(gi, gp, gt), 1.0),
        (rb["gen_max"].idx(gi, gp, gt), cb["x"].idx(gi), -gen.avail),
        # st_pwr[r,p,t]: c + d - xP <= P0
        (rb["st_pwr"].idx(si, sp_, stt), cb["ch"].idx(si, sp_, stt), 1.0),
        (rb["st_pwr"].idx(si, sp_, stt), cb["dis"].idx(si, sp_, stt), 1.0),
        (rb["st_pwr"].idx(si, sp_, stt), cb["xP"].idx(si), -1.0),
        # st_soc[r,p,t]: e_t - (1-sigma) e_{t-} - eta_c c + d / eta_d = 0
        (rb["st_soc"].idx(si, sp_, stt), cb["soc"].idx(si, sp_, stt), 1.0),
        (rb["st_soc"].idx(si, sp_, stt), cb["soc"].idx(si, sp_, t_prev), -(1.0 - st.sigma[si]) * keep_prev),
        (rb["st_soc"].idx(si, sp_, stt), cb["ch"].idx(si, sp_, stt), -st.eta_c[si]),
        (rb["st_soc"].idx(si, sp_, stt), cb["dis"].idx(si, sp_, stt), 1.0 / st.eta_d[si]),
        # st_emax[r,p,t] (unlinked storage): e - xE <= E0
        (rb["st_emax"].idx(ui, up, ut), cb["soc"].idx(unl[ui], up, ut), 1.0),
        (rb["st_emax"].idx(ui, up, ut), cb["xE"].idx(unl[ui]), -1.0),
        # st_dur_lo[r]: xE - dur_lo xP >= 0 ; st_dur_hi[r]: xE - dur_hi xP <= 0
        (rb["st_dur_lo"].idx(np.arange(len(dur_lo_ix))), cb["xE"].idx(dur_lo_ix), 1.0),
        (rb["st_dur_lo"].idx(np.arange(len(dur_lo_ix))), cb["xP"].idx(dur_lo_ix), -st.dur_lo[dur_lo_ix]),
        (rb["st_dur_hi"].idx(np.arange(len(dur_hi_ix))), cb["xE"].idx(dur_hi_ix), 1.0),
        (rb["st_dur_hi"].idx(np.arange(len(dur_hi_ix))), cb["xP"].idx(dur_hi_ix), -st.dur_hi[dur_hi_ix])]


def _link_parts(case: Case, cols: _Layout, rows: _Layout, link: Linking) -> list[tuple]:
    """7.2 rows (no network coefficients): st_imax/st_imin envelopes, st_link carry, st_link_hi/st_link_lo limits."""
    st, cb, rb, res = case.storage, cols.blocks, rows.blocks, link.res
    li, lp_, lt = np.indices((len(res), len(case.periods), T))
    lj, jj = np.indices((len(res), link.n_blocks))
    rep, hours, sig = link.rep[jj], link.hours[jj], st.sigma[res][lj]
    return [
        (rb["st_imax"].idx(li, lp_, lt), cb["soc"].idx(res[li], lp_, lt), 1.0),
        (rb["st_imax"].idx(li, lp_, lt), cb["soc_hi"].idx(li, lp_), -1.0),
        (rb["st_imin"].idx(li, lp_, lt), cb["soc"].idx(res[li], lp_, lt), 1.0),
        (rb["st_imin"].idx(li, lp_, lt), cb["soc_lo"].idx(li, lp_), -1.0),
        # st_link[r,j]: B_{j+} - (1-sigma)^{h_j} B_j - e_{rep(j),h_j} = 0 (cyclic year)
        (rb["st_link"].idx(lj, jj), cb["soc_b"].idx(lj, (jj + 1) % link.n_blocks), 1.0),
        (rb["st_link"].idx(lj, jj), cb["soc_b"].idx(lj, jj), -(1.0 - sig) ** hours),
        (rb["st_link"].idx(lj, jj), cb["soc"].idx(res[lj], rep, hours - 1), -1.0),
        # st_link_hi[r,j]: B_j + e_hi_{rep(j)} - xE <= E0
        (rb["st_link_hi"].idx(lj, jj), cb["soc_b"].idx(lj, jj), 1.0),
        (rb["st_link_hi"].idx(lj, jj), cb["soc_hi"].idx(lj, rep), 1.0),
        (rb["st_link_hi"].idx(lj, jj), cb["xE"].idx(res[lj]), -1.0),
        # st_link_lo[r,j]: (1-sigma)^72 B_j + e_lo_{rep(j)} >= 0
        (rb["st_link_lo"].idx(lj, jj), cb["soc_b"].idx(lj, jj), (1.0 - sig) ** T),
        (rb["st_link_lo"].idx(lj, jj), cb["soc_lo"].idx(lj, rep), 1.0)]


def _prm_parts(case: Case, cols: _Layout, rows: _Layout) -> list[tuple]:
    """prm[y] (7.9.2): accredited new capacity of the candidates, ELCC x ICAP (storage: discharge power)."""
    parts = []
    for block, unit, eps in (("x", case.gen, case.prm.eps_gen), ("xP", case.storage, case.prm.eps_st)):
        cand = np.flatnonzero(unit.status == "candidate")
        row = rows.blocks["prm"].idx(np.zeros(len(cand), dtype=np.int64))
        parts.append((row, cols.blocks[block].idx(cand), eps[cand]))
    return parts


def _matrix(case: Case, cols: _Layout, rows: _Layout, dur_lo_ix: np.ndarray, dur_hi_ix: np.ndarray,
            net: _Net | None, link: Linking | None, k_p: float) -> sp.csr_matrix:
    ptdf_form = net is not None and net.form == "ptdf"
    parts = [] if ptdf_form else _bal_parts(case, cols, rows)
    parts += _device_parts(case, cols, rows, dur_lo_ix, dur_hi_ix, link)
    if net is not None:
        parts += _ptdf_parts(case, cols, rows, net) if ptdf_form else _angle_parts(case, cols, rows, net, k_p)
    if link is not None:
        parts += _link_parts(case, cols, rows, link)
    if case.prm is not None:
        parts += _prm_parts(case, cols, rows)
    if case.reserves is not None:
        parts += reserves_lp.matrix_parts(case, cols, rows)
    return _triplets(parts, (rows.size, cols.size))


def _costs(case: Case, cols: _Layout) -> np.ndarray:
    """Objective coefficients in I/O units (formulation 2.3, without Z0)."""
    gen, st, cb = case.gen, case.storage, cols.blocks
    wt = case.w[None, :, None]
    c = np.zeros(cols.size)
    cb["x"].view(c)[:] = gen.cfix
    cb["xP"].view(c)[:] = st.cp
    cb["xE"].view(c)[:] = st.ce
    cb["g"].view(c)[:] = wt * gen.mc
    cb["dis"].view(c)[:] = wt * st.vom[:, None, None]
    cb["use"].view(c)[:] = wt * case.voll
    if case.reserves is not None:
        reserves_lp.costs(case, cols, c)
    return c


def _col_bounds(case: Case, cols: _Layout, link: Linking | None) -> tuple[np.ndarray, np.ndarray]:
    cb = cols.blocks
    lo, hi = np.zeros(cols.size), np.full(cols.size, INF)
    cb["x"].view(hi)[:] = case.gen.xmax
    cb["xP"].view(hi)[:] = case.storage.xp_max
    cb["xE"].view(hi)[:] = case.storage.xe_max
    cb["flow"].view(lo)[:] = -case.links.f_minus[:, None, None]
    cb["flow"].view(hi)[:] = case.links.f_plus[:, None, None]
    cb["use"].view(hi)[:] = case.demand
    if "theta" in cb:
        cb["theta"].view(lo)[:] = -INF
    if link is not None:                                         # e is free and the envelope columns carry its sign (7.2)
        cb["soc"].view(lo)[link.res] = -INF
        cb["soc_lo"].view(lo)[:] = -INF
        cb["soc_lo"].view(hi)[:] = 0.0
    if case.reserves is not None:
        reserves_lp.col_bounds(case, cols, hi)
    return lo, hi


def _equalities(case: Case, net: _Net | None) -> dict[str, np.ndarray]:
    """Right-hand sides of the equality rows that carry demand (zero rows stay at their default 0)."""
    if net is None or net.form == "angle":
        return {"bal": case.demand}
    island_demand = np.zeros((len(net.isl.ids), *case.demand.shape[1:]))
    np.add.at(island_demand, net.isl.node, case.demand)
    return {"bal_sys": island_demand, "ptdf_flow": -np.einsum("ln,npt->lpt", net.h[net.ac], case.demand)}


def _row_bounds(case: Case, rows: _Layout, net: _Net | None, link: Linking | None) -> tuple[np.ndarray, np.ndarray]:
    """Equalities have lo = hi = rhs; <= rows have lo = -inf; >= rows have hi = +inf."""
    rb, gen, st = rows.blocks, case.gen, case.storage
    lo, hi = np.full(rows.size, -INF), np.zeros(rows.size)
    for name, rhs in _equalities(case, net).items():
        rb[name].view(lo)[:] = rhs
        rb[name].view(hi)[:] = rhs
    for name in ("kvl", "ref_angle"):
        if name in rb:
            rb[name].view(lo)[:] = 0.0
    rb["gen_max"].view(hi)[:] = gen.avail * gen.k0[:, None, None]
    rb["st_pwr"].view(hi)[:] = st.p0[:, None, None]
    rb["st_soc"].view(lo)[:] = 0.0
    rb["st_emax"].view(hi)[:] = st.e0[unlinked(len(case.storage.ids), link)][:, None, None]
    rb["st_dur_lo"].view(lo)[:] = 0.0
    rb["st_dur_lo"].view(hi)[:] = INF
    if link is not None:
        _link_row_bounds(case, rb, lo, hi, link)
    if case.prm is not None:                      # Req minus the accredited existing fleet, MW UCAP
        rb["prm"].view(lo)[:] = case.prm.req - case.prm.eps_gen @ gen.k0 - case.prm.eps_st @ st.p0
        rb["prm"].view(hi)[:] = INF
    if case.reserves is not None:
        reserves_lp.row_bounds(case, rows, lo, hi)
    return lo, hi


def _link_row_bounds(case: Case, rb: dict[str, Block], lo: np.ndarray, hi: np.ndarray, link: Linking) -> None:
    """7.2 right-hand sides: st_imax <= 0, st_imin >= 0, st_link = 0, st_link_hi <= E0, st_link_lo >= 0."""
    rb["st_imin"].view(lo)[:] = 0.0
    rb["st_imin"].view(hi)[:] = INF
    rb["st_link"].view(lo)[:] = 0.0
    rb["st_link_hi"].view(hi)[:] = case.storage.e0[link.res][:, None]
    rb["st_link_lo"].view(lo)[:] = 0.0
    rb["st_link_lo"].view(hi)[:] = INF


def build_lp(case: Case, scaling: Scaling = Scaling()) -> LP:
    """Assemble the scaled LP. Power/energy quantities scale by k_P, costs by k_C s_obj / k_P."""
    if case.my is not None:
        from .multiyear import lp as multiyear_lp     # imports this module
        return multiyear_lp.build_lp(case, scaling)
    st = case.storage
    candidate = st.status == "candidate"
    dur_lo_ix = np.flatnonzero(candidate & ~np.isnan(st.dur_lo))
    dur_hi_ix = np.flatnonzero(candidate & ~np.isnan(st.dur_hi))
    net, link = _net(case), linking(case)
    cols, rows = _layouts(case, dur_lo_ix, dur_hi_ix, net, link)
    row_lo, row_hi = _row_bounds(case, rows, net, link)
    col_lo, col_hi = _col_bounds(case, cols, link)
    scale = column_scale(cols.blocks, cols.size, scaling.k_p)
    k_row = row_scale(rows.blocks, rows.size, scaling.k_p)
    a = _matrix(case, cols, rows, dur_lo_ix, dur_hi_ix, net, link, scaling.k_p)
    if case.reserves is not None:
        reserves_lp.split_head(case, rows)          # after the matrix: coefficients are addressed as `gen_max`
    return LP(a=a,
              c=_costs(case, cols) * scaling.cost_factor, row_lo=row_lo * k_row, row_hi=row_hi * k_row,
              col_lo=col_lo * scale, col_hi=col_hi * scale, rows=rows.blocks, cols=cols.blocks, scaling=scaling)
