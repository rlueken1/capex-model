# Gate 13 evidence (G13-6, 2026-12-28) — C13-1 … C13-4 judged; C13-5 waits for the PJM key (G13-5)

Judge: `scripts/g13/judge.py` (verifier, written from gate-13.md without reading the builder's scripts; 40 tests in `tests/test_g13_6_judge.py`).
It re-derives from the pinned EIA-860, EIA-923 and EIA-930 files; full tables: `reports/gate13-data/judge_local.md` (session run) and the
log of workflow `gate13-judge` (Actions run 52228447857). Run: `scripts/g13/run_case.py` (the case's 121 blocks are independent, solved block by block).

| criterion | verdict | numbers |
|---|---|---|
| C13-1 fleet | **pass on the second attempt** | attempt 1 (all EIA units): total +6.7 % (±5 %), solar +29.3 % (±10 %) miss. Attempt 2 (units of plants connected at 69 kV and above, every class): total 27,918 against 28,127.5 MW, **−0.7 %**; solar **−7.8 %**; combined cycle −0.9 %, gas CT +1.6 %, coal +2.4 %, nuclear −0.4 %. 822 of 822 EIA generators in the case, dates and MW equal to EIA-860, 0 plants unassigned. |
| C13-2 characteristics and the run | **pass** | 0 blank provenance cells; heat rate observed for 99.2 % of fossil MW (≥ 80 %), each within 1 % of EIA-923; level-3 back-test 8.0 % (≤ 10 %), re-derived. Run: health **pass**, `UNEXPLAINED` 0, assumptions book written, 8,760 weighted hours. |
| C13-3 hourly series | **fail (load)** | load: 8,760 hours but **49 filled (≤ 24)**; annual energy **not judged** (no second source without PJM metered load); peak +0.3 % (±3 %; page number of the reference not confirmed). Solar worst month −0.46 %, wind 0.0 %, hydro −0.25 % (±2 %). |
| C13-4 fuel prices | **pass** | 365 daily gas values; annual mean 3.81 against 3.70 $/MMBtu, +3.0 % (±10 %); 0 fuels without a price. Close to circular since DECISIONS 172: the series is scaled to the receipts it is checked against. |

**What the review must accept or reject**
1. **C13-1 attempt 2 changes which units are compared.** The frozen text says "units operable on 31 Dec 2023"; the voltage rule is the data lead's reading of what the Market
   Monitor lists (units interconnected through PJM; EIA lists every plant of 1 MW and more, also on distribution systems). No in-zone plant reports a voltage between 37 and
   69 kV, and steam gas (55.0 MW) then equals the table to the MW (wind equals it, 587 MW, only with the 12 MW offshore pilot at 34.5 kV; 575 MW under the rule — corrected at the review); but solar depends on the limit: +24.8 % at 34 kV, −7.8 % at 69 kV, −10.1 % at 100 kV. The case keeps all 822 units.
2. **C13-3 load fails until PJM metered load is read (G13-5, needs the owner's key).** EIA-930 has no Dominion value on 12 March, 5 November and one hour of 4 November.
3. **Health pass needed one data change:** an hour in which a unit could give less than 0.025 MW is set to 0 in `availability.csv.gz` (797 MWh a year, 0.01 % of solar). Before it the
   run's only warning was `conditioning.rhs_ratio` (2.2e7 against 1e6: dawn hours of small solar plants beside the 22 GW peak).

**Reported, not judged (the run; Gate 14 scores it):** unserved energy 0; price set by a combined cycle in 37 % of hours, storage 42 % (pumped storage 32 %, batteries 10 %; charging or discharging), gas CT 11 %, coal 6 %.
Load-weighted price 38.87 $/MWh in 2024 $ = 37.95 in 2023 $ (actual day-ahead 37.82 per gate-13.md, not yet confirmed); highest hour 67 $/MWh: no imports, no outages, no scarcity, so the level agreeing says little yet.

**Findings carried to Gate 14 (no Gate 13 verdict moves):** 1,520 MW of solar on distribution systems may be counted in the fleet and already netted from PJM's metered load;
30–31 December are represented by 24–26 December (formulation 1.2: the 2-day remainder joins the nearest block), so leave those 48 hours out of hourly scoring;
10 solar plants (351 MW, most new in December 2023) have no EIA-923 generation and get the zone-average shape (December +5.5 % if they are counted against EIA-923);
back-test weak for 2 biogas turbines (45 %) and 6 other steam units (12 %).
