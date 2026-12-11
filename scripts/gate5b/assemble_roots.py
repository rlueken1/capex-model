"""G5b-6b (DECISIONS 89/91): map Actions run folders `<part>.<case>.<tag>/` (as written by scripts/gate5b_run.py) found under
one or more SRC trees to DEST/<case>/<tag> symlinks, the ROOT layout scripts/gate5b/g5b6b_q.py reads (X0, X0r, X<n>, FY<n>).
SRC trees are given in priority order: the first folder found for a (case, tag) wins. Only folders holding run.json count.
Usage: python -I scripts/gate5b/assemble_roots.py DEST SRC [SRC ...]"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    dest, srcs = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
    seen = {}
    for src in srcs:
        for rj in sorted(src.rglob("run.json")):
            d = rj.parent
            parts = d.name.split(".")
            if len(parts) != 3 or parts[0] not in ("x0", "xn", "fy"):
                continue
            _, case, tag = parts
            if (case, tag) in seen:
                continue
            seen[(case, tag)] = d
            link = dest / case / tag
            link.parent.mkdir(parents=True, exist_ok=True)
            link.symlink_to(d.resolve(), target_is_directory=True)
    for (case, tag), d in sorted(seen.items()):
        print(f"{case:24s} {tag:5s} <- {d}")
    return 0 if seen else 1


if __name__ == "__main__":
    raise SystemExit(main())
