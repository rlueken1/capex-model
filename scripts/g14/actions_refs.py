#!/usr/bin/env python3
"""Gate 14, G14-1: print the published reference numbers of docs/gates/gate-14.md to the job log (run in Actions; stdlib + `pdftotext`).

The workspace cannot reach these hosts. Each PDF is downloaded to the runner's temp folder, the pages that hold the named table are
found by its caption, and only the caption, the wanted rows and the page footer are printed. Nothing is committed or uploaded.
Usage: python scripts/g14/actions_refs.py <temp dir>
"""
from __future__ import annotations

import hashlib
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

UA = "capex-model data-download (research; github.com/rlueken1/capex-model)"
MM = "https://www.monitoringanalytics.com/reports/PJM_State_of_the_Market/2023/"
RGGI = "https://www.rggi.org/sites/default/files/Uploads/Auction-Materials/"

# (name, url, [(caption regex, row regex, lines printed after the caption)])
PDFS = [
    ("som2023_sec11", MM + "2023-som-pjm-sec11.pdf",
     [(r"Table 11-6\b", r"\b(DOM|Dominion)\b", 8), (r"Table 11-8\b", r"(Western|Dominion)", 8)]),
    ("som2023_sec5", MM + "2023-som-pjm-sec5.pdf",
     [(r"Table 5-33\b", r"^\s*(2023\b|EFOF|Coal|Hydro)", 3), (r"Table 5-34\b", r"^\s*(Coal|Combined|Combustion|Diesel|Hydro|Nuclear|Other|Total|2007)\b", 1)]),
    ("som2023q3_sec3", MM + "2023q3-som-pjm-sec3.pdf",
     [(r"Table 3-54\b", r"\b(DOM|Dominion)\b", 8), (r"Table 3-34\b", r"Western", 8)]),
    ("rggi_a59", RGGI + "59/PR031023_Auction59.pdf", [(r"[Cc]learing [Pp]rice", r"([Cc]learing [Pp]rice|Auction \d+)", 2)]),
    ("rggi_a60", RGGI + "60/PR060923_Auction60.pdf", [(r"[Cc]learing [Pp]rice", r"([Cc]learing [Pp]rice|Auction \d+)", 2)]),
    ("rggi_a61", RGGI + "61/PR090823_Auction61.pdf", [(r"[Cc]learing [Pp]rice", r"([Cc]learing [Pp]rice|Auction \d+)", 2)]),
    ("rggi_a62", RGGI + "62/PR120823_Auction62.pdf", [(r"[Cc]learing [Pp]rice", r"([Cc]learing [Pp]rice|Auction \d+)", 2)]),
]
# (name, url, line regex)
TEXTS = [
    ("fred_gdp_deflator_annual", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=A191RD3A086NBEA", r"^(observation_date|DATE|202[1-5])"),
    ("va_register_repeal", "https://register.dls.virginia.gov/details.aspx?id=10564", r"(?i)(December 31, 2023|March 1, 2024|25 MW)"),
    ("va_9vac5_140_6040", "https://law.lis.virginia.gov/admincode/title9/agency5/chapter140/section6040/", r"(?i)(25 MW|repealed)"),
]


def get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def pdf_pages(path: Path) -> list[str]:
    out = subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, check=True).stdout.decode("utf-8", "replace")
    return out.split("\f")


def main(tmp: Path) -> None:
    tmp.mkdir(parents=True, exist_ok=True)
    for name, url, wants in PDFS:
        print(f"\n=== {name}  {url}")
        try:
            data = get(url)
            f = tmp / f"{name}.pdf"
            f.write_bytes(data)
            pages = pdf_pages(f)
        except Exception as e:  # one refused host must not hide the others
            print(f"FAILED: {type(e).__name__}: {str(e)[:200]}")
            continue
        print(f"bytes {len(data)}  sha256 {hashlib.sha256(data).hexdigest()}  pdf pages {len(pages)}")
        for cap, row, after in wants:
            hits = 0
            for i, text in enumerate(pages, start=1):
                lines = [ln.rstrip() for ln in text.splitlines() if ln.strip()]
                idx = [k for k, ln in enumerate(lines) if re.search(cap, ln)]
                # a caption line starts with the table name; a text mention does not
                idx = [k for k in idx if re.match(r"\s*" + cap, lines[k]) or after <= 2]
                if not idx:
                    continue
                hits += 1
                nxt = [ln.strip() for ln in (pages[i].splitlines() if i < len(pages) else []) if ln.strip()][-1:]
                print(f"--- /{cap}/ on pdf page {i}; footer: {' | '.join(s.strip()[-90:] for s in lines[-2:])}; next page footer: {nxt[0][-90:] if nxt else ''}")
                shown = set()
                for k in idx:
                    shown.update(range(k, min(len(lines), k + after + 1)))
                shown.update(k for k, ln in enumerate(lines) if re.search(row, ln) and idx[0] <= k)
                for k in sorted(shown)[:80]:
                    print("   |", re.sub(r" {3,}", "   ", lines[k])[:420])
            if not hits:
                print(f"--- /{cap}/ NOT FOUND")
    for name, url, rx in TEXTS:
        print(f"\n=== {name}  {url}")
        try:
            text = get(url).decode("utf-8", "replace")
        except Exception as e:
            print(f"FAILED: {type(e).__name__}: {str(e)[:200]}")
            continue
        text = re.sub(r"<[^>]+>", " ", text)
        n = 0
        for ln in text.splitlines():
            if re.search(rx, ln) and n < 25:
                n += 1
                print("   |", re.sub(r"\s+", " ", ln).strip()[:400])
        print(f"lines shown: {n}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
