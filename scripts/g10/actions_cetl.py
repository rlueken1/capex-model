#!/usr/bin/env python3
"""Gate 10, G10-2: print the Dominion area's capacity emergency transfer limit (CETL) from PJM's RPM planning-parameter documents to the job log.

Run in Actions (the workspace cannot reach pjm.com). Each document is downloaded to the runner's temp folder; for a PDF the pages that
mention CETL are searched and the header lines and Dominion rows printed with the page number; for a workbook every row that names the
Dominion area is printed with sheet and cell, plus the header rows above it. Nothing is committed or uploaded.
Usage: python scripts/g10/actions_cetl.py <temp dir>
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

UA = "capex-model data-download (research; github.com/rlueken1/capex-model)"
HOSTS = ["https://www.pjm.com", "https://ftp.pjm.com"]
BASE = "/-/media/markets-ops/rpm/rpm-auction-info/"
# delivery year -> candidate file names (the first that answers on either host is read); PDF report, then workbook
DOCS = {
    "2023-2024": ["2023-2024/2023-2024-planning-period-parameters-for-base-residual-auction-pdf.ashx",
                  "2023-2024/2023-2024-planning-period-parameters-for-base-residual-auction.ashx",
                  "2023-2024/2023-2024-rpm-bra-planning-parameters.ashx"],
    "2024-2025": ["2024-2025/2024-2025-planning-period-parameters-for-base-residual-auction-pdf.ashx",
                  "2024-2025/2024-2025-planning-period-parameters-for-base-residual-auction.ashx",
                  "2024-2025/2024-2025-rpm-bra-planning-parameters.ashx"],
    "2025-2026": ["2025-2026/2025-2026-planning-period-parameters-for-base-residual-auction-pdf.ashx",
                  "2025-2026/2025-2026-planning-period-parameters-for-base-residual-auction.ashx",
                  "2025-2026/2025-2026-rpm-bra-planning-parameters.ashx"],
}
DOM = re.compile(r"\b(DOM|Dominion)\b")


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def pdf(path: Path) -> None:
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    for n, page in enumerate(text.split("\f"), 1):
        if "CETL" not in page:
            continue
        lines = page.splitlines()
        hits = [i for i, line in enumerate(lines) if DOM.search(line)]
        print(f"  page {n}: mentions CETL; Dominion lines: {len(hits)}")
        for i, line in enumerate(lines):
            if re.search(r"(Table \d|CETL|CETO|LDA\b)", line) and i not in hits:
                print(f"    p{n} head | {line.strip()[:230]}")
        for i in hits:
            print(f"    p{n} DOM  | {lines[i].strip()[:230]}")


def workbook(path: Path) -> None:
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, read_only=True)
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        head = [i for i, r in enumerate(rows) if any(isinstance(c, str) and re.search(r"CETL|CETO", c) for c in r)]
        dom = [i for i, r in enumerate(rows) if any(isinstance(c, str) and DOM.search(c) for c in r)]
        if not head or not dom:
            continue
        print(f"  sheet '{ws.title}': {len(rows)} rows")
        for i in head[:4] + dom:
            cells = [f"{chr(65 + j) if j < 26 else j}{i + 1}={c}" for j, c in enumerate(rows[i]) if c is not None]
            print(f"    {'head' if i in head else 'DOM '} | " + " ; ".join(str(x)[:60] for x in cells)[:600])


def main(tmp: Path) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    for year, names in DOCS.items():
        print(f"\n=== delivery year {year}")
        for name in names:
            data = None
            for host in HOSTS:
                url = host + BASE + name
                try:
                    data = get(url)
                    break
                except Exception as e:  # noqa: BLE001  (report and try the next host)
                    print(f"  FAILED {url}: {type(e).__name__} {e}")
            if data is None:
                continue
            kind = "pdf" if data[:4] == b"%PDF" else "xlsx" if data[:2] == b"PK" else "other"
            print(f"  OK {url}  {len(data)} bytes  sha256 {hashlib.sha256(data).hexdigest()}  type {kind}")
            f = tmp / f"{year}_{abs(hash(name))}.{kind}"
            f.write_bytes(data)
            try:
                if kind == "pdf":
                    pdf(f)
                elif kind == "xlsx":
                    workbook(f)
                else:
                    print("  first bytes:", data[:200].decode("utf-8", "replace").replace("\n", " "))
            except Exception as e:  # noqa: BLE001
                print(f"  READ FAILED: {type(e).__name__} {e}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
