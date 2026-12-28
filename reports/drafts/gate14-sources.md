# Gate 14 keyless sources — pins (prep P36, data lead, 2026-12-28)

Scope: only what `docs/gates/gate-14.md` §3 "data routes" names. Downloaded to the session scratch and **not committed** (gate-14.md C14-1: the EIA files are
"EIA collected from PJM" and are treated like PJM data; aggregates only). Request header as `scripts/fetch_source.py` (project name); all three answered 200 from the workspace.

| source_id (proposed) | URL | bytes | sha256 | rows after the 3 title lines + header |
|---|---|---|---|---|
| `eia_wm_da_zones` | `https://www.eia.gov/electricity/wholesalemarkets/csv/pjm_lmp_da_hr_zones_2023.csv` | 6,296,248 | `bc0a2ad2f6602b0fabb5b895ce4d69531442b4bb510506bf3df2aa83a00b6833` | 7,584 |
| `eia_wm_da_hubs` | `…/csv/pjm_lmp_da_hr_hubs_2023.csv` | 3,704,297 | `2a79138281c8cb904e7b1155b3522d85d2f85a1904e950824c8b109889620790` | 7,584 |
| `eia_wm_load` | `…/csv/pjm_load_act_hr_2023.csv` | 2,447,487 | `8a043e9d4e0ca32d567c8fa22ab39f4f49ea704f90c152b6d7b79752ccc2917e` | 7,552 |

The same hashes were obtained twice today (data-lead research for G14-0 and this item). No live EIA page links the files: if a later download differs or fails, say so in the Gate 14 evidence; route A (PJM key) is then the only route.

Coverage (counts only; columns `Dominion Energy LMP`, `Western Hub LMP`, `Dominion Energy Actual Load (MW)`; timestamps local Eastern, interval beginning and ending, plus UTC):
- Prices, both files: 7,584 hours, no blank. By month: Jan 744, Feb 672, Mar 743, Apr 720, May 744, Jun 720, **Jul 576, Aug 0, Sep 480**, Oct 744, Nov 721, Dec 720.
  With gate-14.md's 600-hour rule the counted months are Jan–Jun and Oct–Dec (nine). Simple means over the hours present: Dominion zone 35.73, Western Hub 33.07, Dominion Hub 33.29 $/MWh (nominal).
- Load: 7,552 rows (last day 30 Dec), 7,296 non-zero Dominion hours (zeros are missing values). By month: Jan 696, Feb 624, Mar 743, Apr 696, May 744, Jun 672, Jul 480, Aug 0, Sep 552, Oct 696, Nov 673, Dec 720.

Not downloaded here (hosts refused from the workspace; G14-1 verifies each number against the page, in Actions or by the owner's eyes):
Market Monitor SOM 2023 sec. 11 Tables 11-6, 11-8 (pp. 622–623), sec. 5 Tables 5-33, 5-34 (pp. 346–347), 2023 Q3 report sec. 3 Table 3-54 (p. 198); RGGI auction 59–62 releases.
These are PDFs under copyright and are transcribed with page numbers, not stored (as in Gate 13). Extracted values and URLs: `reports/gate14-data/routes.md` on `gate-13`.
Already in the repo: EIA-923 2023 (generation by fuel, net imports derivation).

Algorithm: questioned whether pinning needs a workflow (no: three files, reachable, done by hand); deleted/carried the PDF downloads (transcription in G14-1); skipped steps none.
