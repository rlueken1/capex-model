"""Warm start from a stored basis (formulation 7.3.16 D.2): store the optimal basis of an LP by family label and index ids,
and fit it to another LP. The fitted basis is only a starting point for the solver; the LP solved is unchanged."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from math import prod
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from .model import LP, Block

if TYPE_CHECKING:
    from .solver import Solution

LOWER, BASIC, UPPER, ZERO, NONBASIC = range(5)      # HiGHS status codes
ABSENT = -1                                         # index tuple of a ragged family without a member
TWIN = {"res_head": "gen_max", "gen_max": "res_head"}    # row labels: one row per unit-hour under either (formulation 7.3.16 D.2 item 2)


class WarmRefused(ValueError):
    """The stored basis is not fitted: the two LPs have different scaling constants."""


@dataclass(frozen=True)
class Family:
    """Statuses of one row or column family over its full index grid, flat in C order (`ABSENT` where it has no member)."""
    dims: tuple[str, ...]
    ids: tuple[tuple, ...]
    status: np.ndarray

    def __post_init__(self) -> None:
        if len(self.dims) != len(self.ids) or len(self.status) != prod(map(len, self.ids)):
            raise ValueError("stored family: dimensions, ids and statuses do not agree")


@dataclass(frozen=True)
class StoredBasis:
    cols: dict[str, Family]
    rows: dict[str, Family]
    source_case_id: str | None
    scaling: dict


@dataclass(frozen=True)
class Fitted:
    """One status code per column and row of the target LP, and how many index tuples of it the source has."""
    col_status: np.ndarray
    row_status: np.ndarray
    cols: int
    cols_matched: int
    rows: int
    rows_matched: int
    source_case_id: str | None = None


WarmSource = StoredBasis | Fitted | Path | str      # a path names a `save` file; a Fitted belongs to the LP it is given with


# ------------------------------------------------------------------------------------------------- HiGHS basis <-> codes
def basis_codes(basis) -> tuple[np.ndarray, np.ndarray]:
    """(column, row) status codes of a HiGHS basis."""
    col, row = (np.fromiter(map(int, side), np.int8) for side in (basis.col_status, basis.row_status))
    return col, row


def highs_basis(col_status: np.ndarray, row_status: np.ndarray):
    """The HiGHS basis of (column, row) status codes; HiGHS completes or repairs one that is not square."""
    import highspy
    kinds = [highspy.HighsBasisStatus(code) for code in range(5)]
    basis = highspy.HighsBasis()
    basis.col_status, basis.row_status = ([kinds[v] for v in side.tolist()] for side in (col_status, row_status))
    basis.valid = True
    return basis


# ----------------------------------------------------------------------------------------------------- store, save, load
def _family(block: Block, codes: np.ndarray) -> Family:
    status = np.full(prod(block.shape), ABSENT, np.int8)
    if block.size:
        flats = block.flats()
        status[flats] = codes[block.at(flats)]
    return Family(block.dims, block.ids, status)


def store(lp: LP, sol: Solution, case_id: str = "") -> StoredBasis:
    """The basis of an optimal solution of `lp`, by family label and index ids."""
    if not sol.optimal or sol.basis is None:
        raise ValueError("only the valid basis of an optimal solve can be stored")
    cols, rows = ({name: _family(b, codes) for name, b in blocks.items()}
                  for blocks, codes in zip((lp.cols, lp.rows), basis_codes(sol.basis)))
    return StoredBasis(cols, rows, case_id or None, asdict(lp.scaling))


def _plain(value):
    return value.item() if isinstance(value, np.generic) else value


def _header(families: dict[str, Family]) -> list:
    return [[name, f.dims, [[_plain(i) for i in ids] for ids in f.ids]] for name, f in families.items()]


def _statuses(families: dict[str, Family]) -> np.ndarray:
    return np.concatenate([np.empty(0, np.int8), *(f.status for f in families.values())])


def save(path: str | Path, stored: StoredBasis) -> None:
    """Write `basis.npz`: one status vector per side and a JSON header with labels, dimensions, ids, case and scaling."""
    header = {"source_case_id": stored.source_case_id, "scaling": stored.scaling,
              "cols": _header(stored.cols), "rows": _header(stored.rows)}
    with Path(path).open("wb") as sink:
        np.savez_compressed(sink, header=np.array(json.dumps(header)), cols=_statuses(stored.cols), rows=_statuses(stored.rows))


def _families(header: list, status: np.ndarray) -> dict[str, Family]:
    out, start = {}, 0
    for name, dims, ids in header:
        end = start + prod(map(len, ids))
        out[name] = Family(tuple(dims), tuple(map(tuple, ids)), status[start:end])
        start = end
    return out


def load(path: str | Path) -> StoredBasis:
    with np.load(path, allow_pickle=False) as data:
        header = json.loads(str(data["header"]))
        return StoredBasis(_families(header["cols"], data["cols"]), _families(header["rows"], data["rows"]),
                           header["source_case_id"], header["scaling"])


# ------------------------------------------------------------------------------------------------------------------- fit
def _stored_codes(source: Family, block: Block, flats: np.ndarray) -> np.ndarray:
    """Stored status of every member of `block` (row-major positions `flats`), by index ids; `ABSENT` where there is none."""
    if source.ids == block.ids:
        return source.status[flats]
    at, known = np.zeros(len(flats), np.int64), np.ones(len(flats), bool)
    for have, want, grid in zip(source.ids, block.ids, np.unravel_index(flats, block.shape)):
        place = {i: n for n, i in enumerate(have)}
        found = np.array([place.get(i, ABSENT) for i in want], np.int64)[grid]
        at, known = at * len(have) + found, known & (found != ABSENT)
    out = np.full(len(flats), ABSENT, np.int8)
    out[known] = source.status[at[known]]
    return out


def _fit_side(families: dict[str, Family], blocks: dict[str, Block], lo: np.ndarray, hi: np.ndarray, default: np.ndarray,
              twins: dict[str, str]
              ) -> tuple[np.ndarray, int]:
    """Statuses of one side of the target LP and the number of matched elements."""
    status, matched = default.copy(), 0
    for name, block in blocks.items():
        if not block.size:
            continue
        flats = block.flats()
        codes = np.full(len(flats), ABSENT, np.int8)
        for label in (twins.get(name), name):                    # the family's own label last: it wins
            source = families.get(label)
            if source is not None and source.dims == block.dims:
                found = _stored_codes(source, block, flats)
                codes = np.where(found == ABSENT, codes, found)
        known = codes != ABSENT
        status[block.at(flats[known])] = codes[known]
        matched += int(known.sum())
    barred = ((status == LOWER) & ~np.isfinite(lo)) | ((status == UPPER) & ~np.isfinite(hi)) | (status < LOWER) | (status > NONBASIC)
    return np.where(barred, default, status).astype(np.int8), matched


def fit(stored: StoredBasis, lp: LP) -> Fitted:
    """The stored basis on another LP, matched by family label and index ids (D.2 item 2). Everything unmatched, and every
    status the target bounds do not allow, takes the default: a column nonbasic at a finite bound, a row basic."""
    if stored.scaling != asdict(lp.scaling):
        raise WarmRefused(f"scaling differs: stored {stored.scaling}, LP {asdict(lp.scaling)}")
    at_bound = np.where(np.isfinite(lp.col_lo), LOWER, np.where(np.isfinite(lp.col_hi), UPPER, ZERO)).astype(np.int8)
    col, cols_matched = _fit_side(stored.cols, lp.cols, lp.col_lo, lp.col_hi, at_bound, {})
    row, rows_matched = _fit_side(stored.rows, lp.rows, lp.row_lo, lp.row_hi, np.full(lp.n_rows, BASIC, np.int8), TWIN)
    return Fitted(col, row, lp.n_cols, cols_matched, lp.n_rows, rows_matched, stored.source_case_id)


# ---------------------------------------------------------------------------------------------------------------- record
def cold_record(lp: LP, fallback: str, iterations: int = 0) -> dict:
    """The record of D.2 item 6 for a warm start that was asked for and fitted nothing."""
    return {"source_case_id": None, "cols": lp.n_cols, "cols_matched": 0, "rows": lp.n_rows, "rows_matched": 0,
            "used": False, "fallback": fallback, "simplex_iterations": iterations}


def prepare(source: WarmSource, lp: LP) -> tuple[Fitted | None, dict]:
    """The basis fitted to `lp` and its record; no basis, with the reason in the record, when the source cannot be read or
    fitted. Any exception counts: a warm start cannot make a run fail (D.2 item 5)."""
    try:
        stored = load(source) if isinstance(source, (str, Path)) else source
        fitted = stored if isinstance(stored, Fitted) else fit(stored, lp)
    except Exception as exc:
        return None, cold_record(lp, f"{type(exc).__name__}: {exc}")
    return fitted, cold_record(lp, "") | {"source_case_id": fitted.source_case_id, "cols_matched": fitted.cols_matched,
                                          "rows_matched": fitted.rows_matched, "fallback": None}
