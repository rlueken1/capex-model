"""G9-8c (DECISIONS 158 (1)): solve a built LP block by block when no row couples two representative periods.

`partition` reads the coupling from the LP itself (matrix, bounds, `Block` labels), never from switches: a column with equal
bounds is a constant, every other column ties its rows together, and the LP separates when no connected part holds two
(year, period) blocks. `solve_blocks` solves the parts unchanged (same costs, scaling and solver options, right-hand sides less
the constants) in worker processes and stitches primal, duals, reduced costs and basis into one `Solution` of the full LP, so
audit and output code run as after a monolithic solve. A warm start (formulation 7.3.16 D.2) is fitted to the full LP and each
block starts from its own part of it. `BlockSolver` is the `capex.solver.Solver` that chooses between the two.
"""
from __future__ import annotations

import multiprocessing
import os
import sys
import time
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import scipy.sparse as sp

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from capex.model import LP, Block  # noqa: E402
from capex.perf import vm_hwm_mb  # noqa: E402
from capex.solver import Solution, SolverError, SolveStatus, make_solver, require_linear  # noqa: E402
from capex.warm import BASIC, LOWER, Fitted, WarmSource, basis_codes, highs_basis, prepare  # noqa: E402

ANNUAL = "annual"                       # label of the block holding what belongs to no period and couples none
FEASIBILITY_TOL = 1e-9                  # scaled units, the solver's own primal tolerance
MODES = ("auto", "off")


@dataclass(frozen=True)
class BlockIndex:
    """One independent part of an LP: ascending row and column positions in the full LP."""
    label: str
    rows: np.ndarray
    cols: np.ndarray


@dataclass(frozen=True)
class Partition:
    """The independent blocks of an LP, or (`reason`) why it has to be solved whole."""
    blocks: tuple[BlockIndex, ...]
    fixed_cols: np.ndarray              # columns with equal bounds: constants, in no block
    loose_rows: np.ndarray              # rows without a free column, in no block
    reason: str | None = None

    @property
    def separable(self) -> bool:
        return self.reason is None


@dataclass(frozen=True)
class _Labels:
    """Period key and family of every row (or column); key -1 = no period dimension."""
    key: np.ndarray
    family: np.ndarray
    names: tuple[str, ...]

    def named(self, positions: np.ndarray) -> str:
        return ", ".join(self.names[f] for f in np.unique(self.family[positions]))


def cores() -> int:
    return len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count() or 1


# ----------------------------------------------------------------------------------------------------------- partition
def _block_keys(block: Block, keys: dict[tuple, int]) -> np.ndarray:
    """(year, period) key of every member of a row or column family; `keys` grows as new pairs appear."""
    years = block.ids[block.dims.index("year")] if "year" in block.dims else (None,)
    periods = block.ids[block.dims.index("period")]
    codes = np.array([[keys.setdefault((y, p), len(keys)) for p in periods] for y in years], dtype=np.int64)
    grid = np.unravel_index(block.flats(), block.shape)
    year = grid[block.dims.index("year")] if "year" in block.dims else 0
    return codes[year, grid[block.dims.index("period")]]


def _labels(families: dict[str, Block], size: int, keys: dict[tuple, int]) -> _Labels:
    key, family = np.full(size, -1, dtype=np.int64), np.full(size, len(families), dtype=np.int64)
    for i, block in enumerate(families.values()):
        if not block.size:
            continue
        at = block.at(block.flats())
        family[at] = i
        if "period" in block.dims:
            key[at] = _block_keys(block, keys)
    return _Labels(key, family, (*families, "unlabelled"))


def _nodes(labels: _Labels, n_keys: int, offset: int) -> np.ndarray:
    """Graph node of every row or column: its period, or a node of its own when it has none."""
    return np.where(labels.key >= 0, labels.key, n_keys + offset + np.arange(len(labels.key)))


def _coupling(rows: _Labels, cols: _Labels, at_rows: np.ndarray, at_cols: np.ndarray, n_periods: int) -> str:
    """The reason text: which row and column families tie periods together."""
    whole_year = at_cols[cols.key[at_cols] < 0]
    columns = f" through columns {cols.named(whole_year)}" if len(whole_year) else ""
    return f"rows {rows.named(at_rows)}{columns} couple {n_periods} periods"


def partition(lp: LP) -> Partition:
    """Independent blocks of a built LP, one per (year, period), or the reason the LP does not separate."""
    keys: dict[tuple, int] = {}
    rows, cols = _labels(lp.rows, lp.n_rows, keys), _labels(lp.cols, lp.n_cols, keys)
    free = lp.col_lo != lp.col_hi
    a = lp.a.tocsr()
    at_rows, at_cols = np.repeat(np.arange(lp.n_rows), np.diff(a.indptr)), a.indices
    keep = free[at_cols] & (a.data != 0)
    at_rows, at_cols = at_rows[keep], at_cols[keep]
    used = np.zeros(lp.n_rows, bool)
    used[at_rows] = True
    row_node, col_node = _nodes(rows, len(keys), 0), _nodes(cols, len(keys), lp.n_rows)
    n_nodes = len(keys) + lp.n_rows + lp.n_cols
    cross = row_node[at_rows] != col_node[at_cols]
    ends = row_node[at_rows[cross]], col_node[at_cols[cross]]
    _, part = sp.csgraph.connected_components(
        sp.coo_matrix((np.ones(len(ends[0])), ends), shape=(n_nodes, n_nodes)), directed=False)
    fixed, loose = np.flatnonzero(~free), np.flatnonzero(~used)
    periods = np.bincount(part[:len(keys)], minlength=part.max(initial=0) + 1)
    if (periods > 1).any():
        tied = periods[part[ends[0]]] > 1
        reason = _coupling(rows, cols, at_rows[cross][tied], at_cols[cross][tied], int(periods[periods > 1].sum()))
        return Partition((), fixed, loose, reason)
    label = np.full(len(periods), len(keys))                       # block number of a connected part; last = annual
    label[part[:len(keys)]] = np.arange(len(keys))
    names = [":".join(str(k) for k in key if k is not None) for key in keys] + [ANNUAL]
    blocks = _collect(names, np.where(used, label[part[row_node]], -1), np.where(free, label[part[col_node]], -1))
    return Partition(blocks, fixed, loose, None if len(blocks) > 1 else "a single block: nothing to split")


def _collect(names: list[str], row_block: np.ndarray, col_block: np.ndarray) -> tuple[BlockIndex, ...]:
    """Positions by block number (-1 = in none); blocks without a free column are left out."""
    def split(block: np.ndarray) -> list[np.ndarray]:
        order = np.argsort(block, kind="stable")
        return np.split(order, np.searchsorted(block[order], np.arange(len(names))))[1:]
    return tuple(BlockIndex(n, r, c) for n, r, c in zip(names, split(row_block), split(col_block)) if len(c))


# --------------------------------------------------------------------------------------------------------------- solve
def _constants(lp: LP, part: Partition) -> tuple[np.ndarray, np.ndarray]:
    """Full-length primal with only the fixed columns set, and the row activity they give."""
    x = np.zeros(lp.n_cols)
    x[part.fixed_cols] = lp.col_lo[part.fixed_cols]
    return x, lp.a @ x


def _sub_lps(lp: LP, part: Partition, shift: np.ndarray) -> Iterator[LP]:
    """The LP of each block, rows and columns in their order in the full LP, right-hand sides less `shift`."""
    row_order = np.concatenate([b.rows for b in part.blocks])
    col_order = np.concatenate([b.cols for b in part.blocks])
    place = np.full(lp.n_cols, -1, dtype=np.int64)
    place[col_order] = np.arange(len(col_order))
    a = lp.a.tocsr()[row_order].tocoo()
    keep = place[a.col] >= 0
    a = sp.csr_matrix((a.data[keep], (a.row[keep], place[a.col[keep]])), shape=(len(row_order), len(col_order)))
    r0 = c0 = 0
    for b in part.blocks:
        r1, c1 = r0 + len(b.rows), c0 + len(b.cols)
        lo, hi = a.indptr[r0], a.indptr[r1]
        yield LP(a=sp.csr_matrix((a.data[lo:hi], a.indices[lo:hi] - c0, a.indptr[r0:r1 + 1] - lo), shape=(r1 - r0, c1 - c0)),
                 c=lp.c[b.cols], row_lo=lp.row_lo[b.rows] - shift[b.rows], row_hi=lp.row_hi[b.rows] - shift[b.rows],
                 col_lo=lp.col_lo[b.cols], col_hi=lp.col_hi[b.cols], rows={}, cols={}, scaling=lp.scaling)
        r0, c0 = r1, c1


def _sub_starts(part: Partition, start: Fitted | None) -> Iterator[Fitted | None]:
    """The part of a fitted basis that belongs to the rows and columns of each block."""
    for b in part.blocks:
        yield None if start is None else replace(start, col_status=start.col_status[b.cols], row_status=start.row_status[b.rows])


def _solve_one(task: tuple[LP, dict, Fitted | None]) -> tuple[Solution, float]:
    """One block with the solver of the case (a worker task); the basis as status codes, which can be sent between
    processes, and the peak RSS of the process in MB."""
    lp, config, start = task
    sol = make_solver(config, warm=start).solve(lp)
    return replace(sol, basis=None if sol.basis is None else basis_codes(sol.basis)), vm_hwm_mb()


def _solve_all(lps: Iterator[LP], starts: Iterator[Fitted | None], config: dict, workers: int) -> list[tuple[Solution, float]]:
    """Every block, in order. Fresh (spawned) workers: a fork would inherit the thread pool of an earlier HiGHS solve."""
    tasks = ((lp, config, start) for lp, start in zip(lps, starts))
    if workers == 1:
        return [_solve_one(t) for t in tasks]
    with ProcessPoolExecutor(workers, mp_context=multiprocessing.get_context("spawn")) as pool:
        return list(pool.map(_solve_one, tasks))


def _status(part: Partition, sols: list[Solution]) -> SolveStatus:
    """Optimal only when every block is; an infeasible block makes the whole LP infeasible."""
    found = {s.status for s in sols}
    for b, s in zip(part.blocks, sols):
        if not s.optimal:
            print(f"block {b.label}: solver status {s.status}", file=sys.stderr)
    others = found - {SolveStatus.OPTIMAL}
    return SolveStatus.INFEASIBLE if SolveStatus.INFEASIBLE in found else min(others, default=SolveStatus.OPTIMAL)


def _stitched_basis(lp: LP, part: Partition, sols: list[Solution]) -> object | None:
    """HiGHS basis of the full LP: block statuses, fixed columns nonbasic at their bound, loose rows basic."""
    if any(s.basis is None for s in sols):
        return None
    col, row = np.full(lp.n_cols, LOWER, np.int8), np.full(lp.n_rows, BASIC, np.int8)
    for b, s in zip(part.blocks, sols):
        col[b.cols], row[b.rows] = s.basis
    return highs_basis(col, row)


def _dual_side(dual: np.ndarray, lo: np.ndarray, hi: np.ndarray) -> tuple[float, float]:
    """(contribution to the dual objective, largest dual on an infinite bound) of a family of rows or columns."""
    bound = np.where(dual > 0, lo, hi)
    finite = np.isfinite(bound)
    return float(dual[finite] @ bound[finite]), float(np.abs(dual[~finite]).max(initial=0.0))


def certificate(lp: LP, sol: Solution) -> dict[str, float]:
    """Optimality of a solution for the full LP, scaled units: primal and dual infeasibility and the relative gap between the
    primal and the dual objective, with activities and reduced costs recomputed from the primal and the row duals."""
    activity, reduced = lp.a @ sol.x, lp.c - lp.a.T @ sol.row_dual
    primal = max(float(np.maximum(lo - v, v - hi).max(initial=0.0))
                 for v, lo, hi in ((activity, lp.row_lo, lp.row_hi), (sol.x, lp.col_lo, lp.col_hi)))
    (row_part, row_bad), (col_part, col_bad) = (_dual_side(sol.row_dual, lp.row_lo, lp.row_hi),
                                                _dual_side(reduced, lp.col_lo, lp.col_hi))
    z, bound = float(lp.c @ sol.x), row_part + col_part
    return {"primal_infeasibility": primal, "dual_infeasibility": max(row_bad, col_bad),
            "objective_gap": abs(z - bound) / max(abs(z), abs(bound), 1.0)}


def _failed(lp: LP, status: SolveStatus, first: Solution, wall_s: float) -> Solution:
    rows, cols = np.full(lp.n_rows, np.nan), np.full(lp.n_cols, np.nan)
    return replace(first, x=cols, col_dual=cols, row_dual=rows, row_activity=rows, objective=np.nan, status=status,
                   basis_valid=False, basis=None, solve_time_s=wall_s, objective_gap=None,
                   max_primal_infeasibility=None, max_dual_infeasibility=None)


def _stitch(lp: LP, part: Partition, sols: list[Solution], x: np.ndarray) -> Solution:
    """Block solutions as one solution of the full LP; `x` holds the fixed columns. Counts are sums over the blocks."""
    y, s, first = np.zeros(lp.n_rows), np.zeros(lp.n_cols), sols[0]
    for b, sol in zip(part.blocks, sols):
        x[b.cols], s[b.cols], y[b.rows] = sol.x, sol.col_dual, sol.row_dual
    s[part.fixed_cols] = (lp.c - lp.a.T @ y)[part.fixed_cols]
    whole = replace(
        first, x=x, row_dual=y, col_dual=s, row_activity=lp.a @ x, objective=float(lp.c @ x),
        basis=_stitched_basis(lp, part, sols), basis_valid=all(v.basis_valid for v in sols),
        crossover_ran=any(v.crossover_ran for v in sols), presolve_s=None, crossover_s=None,
        **{k: sum(getattr(v, k) for v in sols)
           for k in ("iterations", "simplex_iterations", "ipm_iterations", "crossover_iterations")})
    proof = certificate(lp, whole)
    return replace(whole, objective_gap=proof["objective_gap"], max_primal_infeasibility=proof["primal_infeasibility"],
                   max_dual_infeasibility=proof["dual_infeasibility"])


def _warm_record(record: dict, sols: list[Solution]) -> dict:
    """The warm-start record of the whole LP: used when every block ended from its warm start, else the reasons."""
    reasons = sorted({s.warm["fallback"] for s in sols if s.warm["fallback"]})
    cold = sum(not s.warm["used"] for s in sols)
    where = "" if cold == len(sols) else f" ({cold} of {len(sols)} blocks)"
    return record | {"used": not cold, "fallback": "; ".join(reasons) + where if cold else None}


def _solve(lp: LP, part: Partition, config: dict, workers: int, warm: WarmSource | None = None) -> tuple[Solution, dict]:
    start = time.perf_counter()
    fitted, record = (None, None) if warm is None else prepare(warm, lp)
    x, shift = _constants(lp, part)
    results = _solve_all(_sub_lps(lp, part, shift), _sub_starts(part, fitted), config, workers)
    sols = [r[0] for r in results]
    if record is not None:
        record |= {"simplex_iterations": sum(s.simplex_iterations for s in sols)}
        record = record if fitted is None else _warm_record(record, sols)
    status = _status(part, sols)
    loose, tol = part.loose_rows, FEASIBILITY_TOL
    if (shift[loose] < lp.row_lo[loose] - tol).any() or (shift[loose] > lp.row_hi[loose] + tol).any():
        status = SolveStatus.INFEASIBLE                             # a row of constants only that they do not meet
    if status is not SolveStatus.OPTIMAL:
        return replace(_failed(lp, status, sols[0], time.perf_counter() - start), warm=record), {}
    whole = _stitch(lp, part, sols, x)
    seconds = np.array([s.solve_time_s for s in sols])
    stats = {"block_solve_s": {"sum": seconds.sum(), "min": seconds.min(), "median": np.median(seconds), "max": seconds.max()},
             "worker_peak_rss_mb": max(r[1] for r in results),
             "certificate": {"primal_infeasibility": whole.max_primal_infeasibility,
                             "dual_infeasibility": whole.max_dual_infeasibility, "objective_gap": whole.objective_gap}}
    return replace(whole, solve_time_s=time.perf_counter() - start, warm=record), stats


def _workers(part: Partition, jobs: int | None) -> int:
    return max(1, min(jobs or cores(), len(part.blocks)))


def solve_blocks(lp: LP, part: Partition, config: dict | None = None, jobs: int | None = None) -> Solution:
    """Solve every block of a separable partition and return one solution of the full LP. `config`: the `solver:` map of the
    case; `jobs`: worker processes (default: cores; 1 = in this process). `solve_time_s` is the wall time of the whole route."""
    if not part.separable:
        raise SolverError(f"the LP does not separate: {part.reason}")
    require_linear(lp)
    return _solve(lp, part, config or {}, _workers(part, jobs))[0]


class BlockSolver:
    """A `capex.solver.Solver`: by blocks when the LP separates (`auto`), else, or with `off`, the case's own solver on the
    whole LP. `warm`: a stored basis to start from, either way (7.3.16 D.2). `record` describes the last solve."""

    def __init__(self, config: dict | None, mode: str = "auto", jobs: int | None = None,
                 warm: WarmSource | None = None) -> None:
        if mode not in MODES:
            raise ValueError(f"unknown blocks mode {mode!r}")
        self.config, self.mode, self.jobs, self.warm = config or {}, mode, jobs, warm
        self.name = make_solver(self.config).name
        self.record: dict = {}

    def solve(self, lp: LP) -> Solution:
        require_linear(lp)
        start = time.perf_counter()
        part = partition(lp) if self.mode == "auto" else None
        split_s = time.perf_counter() - start
        if part is None or not part.separable:
            sol, stats = make_solver(self.config, warm=self.warm).solve(lp), {}
            how = {"mode": "monolithic", "reason": part.reason if part else "--blocks off", "blocks": 1, "workers": 1}
        else:
            workers = _workers(part, self.jobs)
            sol, stats = _solve(lp, part, self.config, workers, self.warm)
            sol = replace(sol, solve_time_s=sol.solve_time_s + split_s)
            how = {"mode": "blocks", "reason": None, "blocks": len(part.blocks), "workers": workers}
        self.record = how | {"partition_s": split_s, "wall_s": time.perf_counter() - start} | stats
        return sol
