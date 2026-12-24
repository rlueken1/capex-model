#!/usr/bin/env python3
"""G8-7 (gate-8.md section 6): record what the pinned GenX clone holds for multi-stage runs.

Usage: python scripts/genx_multistage/discover.py GENX_CLONE OUT_DIR [--run-id ID] [--sha SHA]
Writes into OUT_DIR (reports/genx-data/multistage/):
  examples.txt        every directory under example_systems/ and which ones hold a multi_stage_settings.yml
  source_files.csv    every file of each multi-stage example: path, bytes, sha256, csv rows / columns, and the 1_three_zones
                      file with the same sha256 (if any)
  source/<example>/   copies of the settings (.yml) and of every input file <= 40 kB (data only); the first 6 lines of larger ones
Prints to stdout (job log only, never committed; GenX is GPL-2.0 and its code is not copied, DECISIONS 1) the GenX source lines
that define the multi-stage conventions, so the convention table can cite them by file and function.
Deterministic; reads only.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import re
import shutil
from pathlib import Path

SMALL = 40_000
KEYWORDS = re.compile(r"OPEXMULT|DF\b|WACC|StageLen|Myopic|Capital_Recovery|Lifetime|overnight|CurStage|Min_Retired|"
                      r"ConvergenceTolerance|payment_yrs|model_yrs|eTotalCFix|eObj|lower bound|upper bound|z_lower|z_upper|"
                      r"write_multi_stage|vRETCAP|fix\(|cRetired|cLifetimeRet|NumStages")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("clone", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--run-id", default="")
    ap.add_argument("--sha", default="")
    a = ap.parse_args()
    ex_root = a.clone / "example_systems"
    a.out.mkdir(parents=True, exist_ok=True)
    examples = sorted(p for p in ex_root.iterdir() if p.is_dir())
    ms = [p for p in examples if list(p.rglob("multi_stage_settings.yml"))]
    base = {sha(p): str(p.relative_to(a.clone)) for p in sorted((ex_root / "1_three_zones").rglob("*")) if p.is_file()}
    lines = [f"GenX clone HEAD (workflow run {a.run_id}, repo sha {a.sha}); directories under example_systems/:"]
    lines += [f"  {p.name}{'   <-- multi_stage_settings.yml present' if p in ms else ''}" for p in examples]
    (a.out / "examples.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))

    rows = []
    for ex in ms:
        for p in sorted(ex.rglob("*")):
            if not p.is_file():
                continue
            rel = p.relative_to(a.clone)
            n_rows = n_cols = ""
            if p.suffix == ".csv":
                with open(p, newline="", encoding="utf-8-sig") as fh:
                    data = list(csv.reader(fh))
                n_rows, n_cols = len(data) - 1, len(data[0]) if data else 0
            h = sha(p)
            rows.append([str(rel), p.stat().st_size, h, n_rows, n_cols, base.get(h, "")])
            dst = a.out / "source" / p.relative_to(ex_root)
            dst.parent.mkdir(parents=True, exist_ok=True)
            if p.suffix in (".yml", ".csv", ".md", ".jl", ".txt"):
                if p.stat().st_size <= SMALL:
                    shutil.copyfile(p, dst)
                else:
                    head = p.read_text(encoding="utf-8-sig").splitlines()[:6]
                    Path(str(dst) + ".head.txt").write_text("\n".join(head) + f"\n... ({n_rows} data rows, sha256 {h})\n")
    with open(a.out / "source_files.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["genx_path", "bytes", "sha256", "csv_rows", "csv_cols", "same_bytes_as_1_three_zones_file"])
        w.writerows(rows)
    print(f"\n{len(ms)} multi-stage example(s): {[p.name for p in ms]}; {len(rows)} files listed")
    for r in rows:
        print("FILE", *r)

    # Small inputs and settings, in full, to the log (also committed under source/).
    for ex in ms:
        for p in sorted(ex.rglob("*")):
            if p.is_file() and p.suffix in (".yml", ".csv", ".jl") and p.stat().st_size <= 6000:
                print(f"\n===== {p.relative_to(a.clone)} =====")
                print(p.read_text(encoding="utf-8-sig"))

    # GenX source: multi-stage convention lines, log only.
    src = a.clone / "src"
    for p in sorted(src.rglob("*.jl")):
        text = p.read_text(errors="replace").splitlines()
        in_ms = "multi_stage" in str(p)
        hits = [i for i, line in enumerate(text) if KEYWORDS.search(line)]
        if in_ms:
            print(f"\n##### SRC {p.relative_to(a.clone)} (full, {len(text)} lines) #####")
            for i, line in enumerate(text, 1):
                print(f"{i:4d}| {line}")
        elif hits and re.search(r"MultiStage|multi_stage|CurStage", "\n".join(text)):
            print(f"\n##### SRC {p.relative_to(a.clone)} (multi-stage lines +-2) #####")
            keep = sorted({j for i in hits for j in range(max(0, i - 2), min(len(text), i + 3))})
            for j in keep:
                print(f"{j + 1:4d}| {text[j]}")


if __name__ == "__main__":
    main()
