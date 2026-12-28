#!/usr/bin/env python3
"""Gate 13, G13-4: look inside the two sources the cloud workspace cannot reach (run in Actions; stdlib only).

Prints to the job log (sessions cannot download artifacts):
  1. NRC 2023 daily reactor status: the header and every line of North Anna 1, 2 and Surry 1, 2 (about 1,460 lines).
  2. LBNL plant-level hourly solar estimates (5.1 GB zip): the member list and the first lines of a few members,
     so the next session can write the extract of the in-zone plants.
Usage: python scripts/g13/actions_inspect.py <nrc txt> <lbnl zip>
"""
from __future__ import annotations

import io
import sys
import zipfile
from collections import Counter
from pathlib import Path


def nrc(path: Path) -> None:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    print(f"NRC file: {len(lines)} lines; header: {lines[0]!r}")
    print("NRC_BEGIN")
    n = 0
    for ln in lines:
        low = ln.lower()
        if "north anna" in low or "surry" in low:
            print(ln)
            n += 1
    print(f"NRC_END rows={n}")


def head(zf: zipfile.ZipFile, name: str, k: int = 6) -> None:
    with zf.open(name) as fh:
        if name.lower().endswith(".zip"):
            inner = zipfile.ZipFile(io.BytesIO(fh.read())) if zf.getinfo(name).file_size < 800_000_000 else None
            if inner is None:
                print(f"  (nested zip too large to open in memory: {name})")
                return
            names = inner.namelist()
            print(f"  nested zip {name}: {len(names)} members; first 40: {names[:40]}")
            if names:
                with inner.open(names[0]) as g:
                    for _ in range(k):
                        print("   |", g.readline().decode("utf-8", "replace").rstrip()[:400])
            return
        raw = fh.read(4000)
    if b"\x00" in raw[:200]:
        print(f"  binary member, first bytes: {raw[:40]!r}")
        return
    for ln in raw.decode("utf-8", "replace").splitlines()[:k]:
        print("   |", ln[:400])


def lbnl(path: Path) -> None:
    zf = zipfile.ZipFile(path)
    infos = zf.infolist()
    print(f"LBNL zip: {len(infos)} members, {sum(i.file_size for i in infos):,} bytes uncompressed")
    ext = Counter(Path(i.filename).suffix.lower() for i in infos if not i.is_dir())
    print("extensions:", dict(ext))
    print("top-level:", sorted({i.filename.split('/')[0] for i in infos})[:50])
    for i in infos[:120]:
        print(f"  {i.file_size:>14,}  {i.filename}")
    with2023 = [i.filename for i in infos if "2023" in i.filename]
    print(f"members with 2023 in the name: {len(with2023)}; first 60: {with2023[:60]}")
    shown = set()
    for i in infos:
        if i.is_dir():
            continue
        key = (Path(i.filename).suffix.lower(), "2023" in i.filename)
        if key in shown:
            continue
        shown.add(key)
        print(f"HEAD {i.filename} ({i.file_size:,} bytes)")
        head(zf, i.filename)


if __name__ == "__main__":
    nrc(Path(sys.argv[1]))
    lbnl(Path(sys.argv[2]))
