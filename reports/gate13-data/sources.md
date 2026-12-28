# Gate 13 sources — first downloads (G13-1, 2026-12-28)

All seven `data-download` runs on `gate-13` (890deb1) succeeded; hashes are in `data/manifests/`.

| source_id | file | bytes | pin | Actions run |
|---|---|---|---|---|
| `eia860` | eia8602023.zip (final, files dated 2024-09-20) | 21,237,983 | pinned, verified | 52198579558 |
| `eia923` (vintage `2023`) | f923_2023.zip (final revision, 2025-08-19) | 22,359,936 | pinned, verified | 52198581677 |
| `eia930` | EIA930_SUBREGION_2023_Jan_Jun.csv, _Jul_Dec.csv | 25,950,536 + 26,403,762 | pinned, verified | 52198583852 |
| `gas_hh` | RNGWHHDd.xls (Henry Hub daily) | 297,472 | live file, recorded | 52198586158 |
| `gas_basis_fallback` | N3045VA3m.xls (Virginia power-sector gas price, monthly) | 40,448 | live file, recorded | 52198588097 |
| `nrc_status` | 2023PowerStatus.txt | 1,296,511 | pinned from this run | 52198590336 |
| `lbnl_solar` | Plant-Level Hourly Generation Estimates.zip | 5,129,259,277 | pinned from this run | 52198592434 |

Findings:
- `eia.gov` is reachable from the cloud workspace (the three pinned EIA sources were also fetched and verified locally); `nrc.gov`, `data.openei.org` and `monitoringanalytics.com` are not, so those stay Actions-only.
- EIA answered 403 to the old request header of `scripts/fetch_source.py`; the header now names the project and is accepted.
- EIA-930 Dominion sub-region (`PJM`/`DOM`), raw file: 8,760 rows, **49 hours with no value**, 115.6 TWh over the hours present, largest hour 22,050 MW. **C13-3 allows at most 24 filled hours**: G13-4 must fill from the second source where it can, or the load part of C13-3 goes to the review as a documented failure.
- The LBNL solar file is 5.1 GB: G13-4 reads the in-zone plants inside an Actions job and commits only that extract (CC-BY, cite LBNL).
- Market Monitor PDFs (Table 12-1, Tables 11-6/11-8) are not downloaded by a workflow (copyright; public repo): G13-2 and G13-5 transcribe the numbers with page references.
