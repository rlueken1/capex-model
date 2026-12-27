"""Text of the cells of large tables: every distinct value of a column is formatted once and looked up for its rows. The
hourly tables repeat a few values (ids, zeros, weights) millions of times, so formatting each cell on its own is most of the cost of `to_csv`."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

LARGE_ROWS = 5_000          # below this, plain `to_csv`
CHUNK_ROWS = 100_000        # rows joined at a time: bounds the memory of the writer
END = "\0"                  # row end of the lookup text; never part of a value


def coded(column: pd.Series) -> tuple[np.ndarray, pd.Series]:
    """(position of every cell, values) with column == values[position], and position -1 for a blank. Floats are told
    apart by their bits (0.0 and -0.0 differ, NaN is a value); in a column of mixed types every cell is its own value,
    because 1, 1.0 and True compare equal but print differently."""
    if column.dtype == np.float64:
        codes, bits = pd.factorize(column.to_numpy().view(np.int64))
        return codes, pd.Series(bits.view(np.float64))
    plain = isinstance(column.dtype, pd.StringDtype) or column.dtype.kind in "iub"
    if plain or pd.api.types.infer_dtype(column, skipna=True) in ("string", "integer"):
        codes, values = pd.factorize(column)
        return codes, pd.Series(values)
    return np.arange(len(column)), column.reset_index(drop=True)


def _csv_lookup(column: pd.Series) -> tuple[np.ndarray, np.ndarray]:
    """(codes, text): the CSV text of every cell is text[codes]; the text is `to_csv`'s own, quotes included."""
    codes, values = coded(column)
    lines = pd.DataFrame({"value": values, "end": ""}).to_csv(index=False, header=False, lineterminator=END)
    return codes.astype(np.int32), np.array([*(line.removesuffix(",") for line in lines.split(END)[:-1]), ""], dtype=object)


def write_csv(table: pd.DataFrame, path: Path) -> None:
    """`table.to_csv(path, index=False)`, byte for byte."""
    if len(table) < LARGE_ROWS or table.shape[1] < 2:             # a blank alone in its row is written quoted
        table.to_csv(path, index=False)
        return
    columns = [_csv_lookup(table.iloc[:, i]) for i in range(table.shape[1])]
    with path.open("w", encoding="utf-8") as sink:
        sink.write(table.iloc[:0].to_csv(index=False))
        for start in range(0, len(table), CHUNK_ROWS):
            cells = [text[codes[start:start + CHUNK_ROWS]].tolist() for codes, text in columns]
            sink.write("\n".join(map(",".join, zip(*cells))) + "\n")
