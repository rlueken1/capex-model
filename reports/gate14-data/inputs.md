# Gate 14 inputs (G14-1, data lead, 2026-12-28)

Tables: `cases/raw/pjm_dom_2023/g14/` (written by `scripts/g14/make_inputs.py <EIA-923 2023 folder>`; 0 blank provenance cells). Published numbers were read from the
publishers' PDFs in Actions run 52319272348 (`gate13-inspect`, `scripts/g14/actions_refs.py`: caption, row and page footer in the job log; nothing stored).

## 1. Reference numbers, checked against the page (`reference_numbers.csv`)
| Number | Value | Where | Check |
|---|---|---|---|
| Dominion day-ahead, load-weighted, 2023 | 37.82 = 31.88 + 5.17 + 0.77 $/MWh | SOM 2023 Table 11-6, p. 622 | as frozen |
| Western Hub day-ahead, 2023 | 33.07 $/MWh | SOM 2023 Table 11-8, p. 623 | as frozen; title says "average" (no "load-weighted"): read as a simple average, the [R] of C14-1 |
| Dominion Jan–Sep 2023, load-weighted / simple | 37.41 / 35.12 $/MWh | 2023 Q3 report Table 3-54, **p. 197** | values as frozen; gate-14.md says p. 198 (wording, no number moves) |
| RGGI auctions 59–62 | 12.50, 12.73, 13.85, 14.88 $/short ton; mean 13.49 | press releases | as frozen |
| RGGI in 2024 $ | 13.84 $/short ton | mean / 0.97503 | derived |
| 25 MW threshold; Virginia in RGGI through 31 Dec 2023 | 9VAC5-140-6040 A; repeal effective 31 Dec 2023 | Virginia Register | the [R] of C14-4 (b) is now cited |
| Outage factors 2023 | Table 5-33, p. 346 (EFORd: Table 5-34, p. 347) | SOM 2023 sec. 5 | see §2 (c) |

**Deflator:** BEA GDP implicit price deflator 2023 = 122.451, 2024 = 125.587 (2017 = 100) → 2023 = **97.503** with 2024 = 100. The case had a recalled 97.64 (0.14 % off);
`cases/pjm_dom_2023/deflator.csv` now holds the observed value (the one change to the case; run health still passes, 40 Gate 13 judge tests pass).

## 2. Sensitivity inputs
- **(a) imports** (`sens_a_net_imports.csv`): case load 116.25 TWh − EIA-923 in-zone net generation 97.33 TWh = **18.92 TWh net import (16.3 % of load)**; flat by month
  1,232 MW (August) to 3,225 MW (October). Derived, low confidence. Column `net_import_run_e_*` adds back the 2.46 TWh of solar below 69 kV for run (e).
- **(b) CO2** (`sens_b_co2.csv`): 83 Virginia units of 25 MW and more, 15,556 MW. Adder = heat rate × fuel factor × 13.84 $/short ton: combined cycle 5.3–7.2 (mean 6.1),
  gas turbines 8.7–10.8, gas steam 8.6–9.5, coal 14.7–19.0 $/MWh. Fuel CO2 factors (EPA 40 CFR 98 Table C-1) are recalled, not opened: confidence medium.
- **(c) outages** (`sens_c_outages.csv`): derate = EFOF + EPOF + EMOF, 2023, PJM-wide: coal 28.5 %, combined cycle 16.6 %, combustion turbine 11.1 %, diesel 16.0 %,
  other steam 20.5 %, hydro 21.6 %. Planned outages are spread flat over the year, which overstates them in peak months.
- **(d) distribution solar** (`sens_d_dist_solar.csv`): 157 generators, 151 plants, 1,519.8 MW, 2.46 TWh in EIA-923 (7 plants without generation). Upper bound.
- `sources_g14.csv`: the four new source ids for the builder to add to each sensitivity case's `sources.csv`.

## 3. For the gate review (no verdict moves; nothing added to the gate)
1. **Hydro derate in (c):** the case's hydro availability already equals observed EIA-923 monthly energy, so a derate counts outages twice. C14-4 (c) says "fossil and hydro";
   the builder follows it. Yes/no for the review: read "hydro" as pumped storage only (recommended yes; (c) ranks no gate either way). The pumped-storage rate is in the table.
2. Page of Table 3-54 is 197, not 198 (gate-14.md wording).

## 4. Data checks of gate-13 review §4 item 5 (looked at with EIA-923 in hand; case not changed)
- Roanoke Rapids: EIA-923 reports 6,682 MWh in 2023 (zero in October and November). The 0.8 % capacity factor is observed, not an error.
- Yorktown 3: EIA-923 reports zero generation in every month of 2023; the case lets it run January–May. Named in the error-table text (gas steam capacity factor); fix carried.
- Not looked at (no Gate 14 verdict needs them): combustion-turbine variable cost, flat within-month hydro, the `load_meta.csv` label of the 49 filled hours, Bath County's
  24,000 MWh and 79 % (EIA-923 shows −1.03 TWh net for 2023, a cross-check for the error table).

Algorithm: questioned which criterion needs each part of the item (C14-1 references, C14-2 deflator, C14-4 inputs; the review §4 checks serve none); deleted/carried the case fixes
of §4, Bath County sourcing, a second fetch for the EPA factors; skipped steps none (the inspect job reuses an existing workflow; the hosts cannot be reached by hand).
