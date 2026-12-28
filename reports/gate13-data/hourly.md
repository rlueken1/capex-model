# Gate 13 hourly series and the case (G13-4, 2026-12-28) — C13-3

Scripts `scripts/g13/make_hourly.py`, `make_availability.py`, `actions_solar.py`; numbers in `hourly.json` and `availability.json`. The case
`cases/pjm_dom_2023` is complete and **loads with the model's loader** (822 resources, 121 three-day blocks + a 2-day remainder). It has not been solved
(G13-6, Actions). G13-6 judges; these are the builder's own numbers.

**Load (EIA-930, PJM sub-region DOM):** 8,760 hours, 116.25 TWh, peak 22,050 MW (28 July, hour 17).
- **49 hours filled, the criterion allows 24.** EIA-930 has no values at all on the two clock-change days (12 March, 5 November) and one hour on 4 November.
  Filled from the same weekday a week before and after. Only PJM's metered load (G13-5, needs the key) can replace them: without it this number misses.
- Second source: PJM's January 2024 Load Forecast Report gives the metered 2023 summer peak, 21,993 MW (Table B-1; read through an automated extract, cell and
  page number not checked) → case peak **+0.3 %** (band ±3 %). **The report has no 2023 zone energy**, so the ±2 % energy check has no second source without the PJM key.

**Solar (LBNL plant-level hourly estimates):** the 5.1 GB file is read inside an Actions job (run 52214023100; 180 of 193 in-zone plants are in the file, 8,169 GWh).
The job prints the zone-total hourly profile; each plant gets that hourly shape scaled to its own EIA-923 monthly energy. In a one-zone model the hourly zone total is
the same as with plant-by-plant shapes. Month energy against EIA-923, mapped plants: worst month **−0.45 %** (band ±2 %; 13.8 GWh a year is cut where a plant's month would exceed its capacity).
**Wind, hydro (EIA-923 monthly energy, flat within the month):** 0.0 % in every month. Wind 1,434 GWh, hydro 600 GWh.
- Plants with no 2023 generation in EIA-923 get the zone-average capacity factor (level 3): solar 289 MW (8 plants), hydro 2 MW. They add 22 GWh of solar in December over the mapped plants' total.
**Nuclear (NRC daily status, run 52213504299):** 365 readings per unit; mean availability North Anna 1 0.99, North Anna 2 0.88 (40 days at zero), Surry 1 1.00, Surry 2 0.84 (51 days at zero).
**In-year dates:** Chesterfield 5 and 6 and Yorktown 3 are off after May 2023; new solar is off before its in-service month. The loader takes no availability for storage, so a battery that entered in 2023 counts all year.

**For G13-6 and Gate 14:**
- Costs are in 2023 $; the case carries its own `deflator.csv` (2023 = 97.64 with 2024 = 100, a recalled BEA ratio, low confidence). Model prices come out in 2024 $: divide by 1.0242 before comparing with actual 2023 prices.
- Load is PJM's metered demand, so solar behind the meter is already netted; EIA-860 solar plants on distribution systems may be counted on both sides.
- No imports, no thermal outages except nuclear, hydro flat within a month (gate-13.md leaves these to Gate 14).
