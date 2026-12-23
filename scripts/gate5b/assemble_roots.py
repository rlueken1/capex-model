"""G5b-6b (DECISIONS 89/91): map Actions run folders `<part>.<case>.<tag>/` (as written by scripts/gate5b_run.py) found under
one or more SRC trees to DEST/<case>/<tag> symlinks, the ROOT layout scripts/gate5b/g5b6b_q.py reads (X0, X0r, X<n>, FY<n>).
SRC trees are given in priority order: the first folder found for a (case, tag) wins. Only folders holding run.json count.
G6-4 (F-0.7 ts.shoulder): run folders of a k > 0 run carry a 4th label part `k<k>` (`xn.<case>.X12.k2`). With `--k K` (K > 0)
only those `k<K>` folders count, plus the k-independent X0 / X0r folders (full chronology, no periods); K = 0 (default) keeps
the Gate 5b behaviour (3-part labels only).
Usage: python -I scripts/gate5b/assemble_roots.py [--k K] DEST SRC [SRC ...]"""
from __future__ import annotations

import sys
from pathlib import Path


def main() -> int:
    args = sys.argv[1:]
    k = 0
    if args[:1] == ["--k"]:
        k, args = int(args[1]), args[2:]
    dest, srcs = Path(args[0]), [Path(p) for p in args[1:]]
    seen = {}
    for src in srcs:
        for rj in sorted(src.rglob("run.json")):
            d = rj.parent
            parts = d.name.split(".")
            if len(parts) not in (3, 4) or parts[0] not in ("x0", "xn", "fy"):
                continue
            if len(parts) == 4:
                if k == 0 or parts[3] != f"k{k}":
                    continue
            elif k > 0 and parts[2] not in ("X0", "X0r"):
                continue
            case, tag = parts[1], parts[2]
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
