# Gate 10, G10-2: the link limit F and the boundary rows (data lead, 2026-12-28)

## 1. F = 5,164 MW, fixed before any `B` run (gate-10.md §2: no attempt changes it)
Read in Actions run 52364837813 (`gate13-inspect`, `scripts/g10/actions_cetl.py`; documents from `www.pjm.com`, not stored; hashes in `cases/raw/pjm_dom_2023/g10/transfer_limit.csv`).

| Delivery year | Dominion area, as published | Where | Usable as a limit |
|---|---|---|---|
| 2023/2024 | CETO 860, CETL **">989.0"**, ratio ">115%" | workbook, sheet Planning Parameters, row 57 (B57:D57); no Dominion row in the PDF's Table 2 | no: a lower bound (PJM stops the calculation at 1.15 × the objective) |
| 2024/2025 | CETO 2,810, CETL **">3,231.5"** | workbook, row 57 | no: a lower bound |
| 2025/2026 | CETO 5,156, CETL **5,164.0** (ratio 1.0016) | PDF Table 2, p. 4; workbook C57 and Q11 | **yes: the first published value** |

The order of precedence of gate-10.md §2 asks for the 2023/2024 limit, else 2024/2025, else 5,164 MW. The two earlier years publish no limit, only "more than"; a lower bound is not a limit, so **F = 5,164 MW**
(the text-extract value of the criteria is confirmed on the page and in the workbook). `method = estimated`, confidence low: a capacity-emergency import limit of a later year, set by one 230 kV facility
(Goose Creek – Ashburn), used as an hourly energy limit for 2023; the 2023 limit was above 989 MW and may have been above or below 5,164. Exports: the same F, `assumed`. Scale: the derived 2023 net import averages 2,160 MW, highest month 3,225 MW.

## 2. Committed rows (`cases/raw/pjm_dom_2023/g10/`; no price table, 0 blank provenance cells)
| File | Goes into | Content |
|---|---|---|
| `boundary_zones.csv` | `zones.csv` | zone `pjm_rest` |
| `boundary_links.csv` | `links.csv` (new table in `case.yaml`) | `dom_pjm_rest`, from `pjm_rest` to `dom`, 5,164 MW both ways; forward = imports of `dom` |
| `boundary_load.csv` | `load.csv` (every hour) and `load_meta.csv` | constant **11,000 MW** (≥ 2F) |
| `boundary_resources.csv` | `resources.csv` | `pjm_rest_market`, **22,000 MW** (≥ load + 2F), heat rate 1, fuel `pjm_power`, no other cost |
| `boundary_fuel.csv` | `fuel_map.csv`, `fuel_prices_meta.csv` | fuel `pjm_power` → hub `west_hub_da`, nominal 2023 $, `license_class = restricted` |
| `boundary_sources.csv` | `sources.csv` | `pjm_rpm_params`, `eia_wholesale_markets`, `gate10_boundary_assumed` |
| `transfer_limit.csv` | – | the three delivery years above with cell, page and hash |

Built in the job by G10-3a, never committed: `fuel_prices.csv` rows of hub `west_hub_da` = max(0, Western Hub day-ahead price) per model hour (local hour join; hours below 0 counted),
with the fill rule of gate-10.md §2 for the 1,176 hours without a value (same hour of day and weekday class in the same calendar month if it has present hours, else the mean of July and September).

## 3. Check of the rows with synthetic prices (scratch; not the builder's script, no actual price used)
The rows load and solve by blocks with `scripts/g13/run_case.py`: health pass and `UNEXPLAINED` 0 at F = 0 and F = 5,164; at F = 0 the `dom` price equals the island's in all hours (difference 0.0);
flow stays within ±5,164 MW. Tech name `market` is accepted by the loader.
