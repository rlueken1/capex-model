# Gate 13 review: PJM one-zone data slice (Dominion zone, 2023)

Item G13-7, 2026-12-28 UTC (scheduled run). PM (Fable main session) with a markets reviewer and a consulting reviewer (Opus, read-only). Criteria: `docs/gates/gate-13.md`
(frozen 2026-12-28, DECISIONS 168; C13-4 ruling DECISIONS 172). Evidence: [gate-13-evidence.md](gate-13-evidence.md), `reports/gate13-data/`. Next gate's criteria: `docs/gates/gate-14.md` (frozen).
CI: green on `2ba7afb` (last change to code and tests); the two paper-only heads after it were still running at review time. PJM key: not set (last `gate13-judge` log, 10:42 UTC; checked once).

## 1. Bottom line
**Gate 13 does not close itself: C13-3 fails on one number and C13-5 was not judged. No reviewer raised a blocking finding. Recommendation: close, with two yes/no questions (§3).
STATUS: AWAITING_OWNER_REVIEW.**

| Criterion | Verdict | Note |
|---|---|---|
| C13-1 fleet | **pass with a screened comparison** (attempt 2) | all 822 EIA units are in the case; the comparison with the Market Monitor counts plants at 69 kV and above: total −0.7 %, solar −7.8 % (see §2) |
| C13-2 characteristics and the run | **pass** | 0 blank cells; plant-level heat rates for 99.2 % of fossil MW; health pass, `UNEXPLAINED` 0 |
| C13-3 hourly series | **fail after one attempt** | load has 49 filled hours against 24 (two clock-change days and one hour on 4 November, absent from EIA-930); annual energy not judged; peak, solar, wind, hydro pass |
| C13-4 fuel prices | **pass** | +3.0 %; close to circular since DECISIONS 172 |
| C13-5 actual day-ahead prices | **not judged** | needs the PJM key; moved to Gate 14 if the owner agrees |

**New since the evidence (G14-0, today):** EIA publishes a keyless copy of the 2023 hourly day-ahead prices (Dominion zone, Western Hub) and of the hourly Dominion load:
7,584 of 8,760 price hours, August absent. On the common hours the EIA load is 0.7 % below the case load and the peak 0.1 % below (PM check, not yet a judge run) —
this points to a pass on the C13-3 energy check. Gate 14 can therefore be scored without the key; the key is still needed for August and a full year.

## 2. Decided by the PM on the reviewers' recommendation (for information)
1. **69 kV comparison rule (C13-1): accepted as a screen for the comparison only** (both reviewers). It was chosen after attempt 1 missed, and the solar result depends on the cut:
   +24.8 % at 34 kV, −7.8 % at 69 kV, −10.1 % at 100 kV; by plant size, +9.5 % at 20 MW and up, +16.8 % at 15 MW and up. Coal, combined cycle, gas CT and nuclear pass under either attempt.
   It is not a statement of what Table 12-1 counts: the table also holds units below 69 kV (the 12 MW offshore wind pilot, a 20 MW battery, 124 MW of engines). Both attempts are quoted whenever the result is used.
   Evidence corrected: wind equals the table only with the offshore pilot (587 MW; 575 under the rule).
2. **0.025 MW availability floor: accepted** (both reviewers; 797 MWh a year, 0.01 % of solar, no price effect; stays in the assumptions book).
3. **Zone map: no objection** (markets reviewer): Mount Storm and north-east North Carolina in, Virginia City and the Eastern Shore out, Bath County in whole.
4. **Gas method: no blocking objection**; the level is uncertain (finding 1 below).

## 3. Questions for the owner (yes/no; recommendation in brackets)
1. **Close Gate 13 with C13-5 recorded as "not judged, moved to Gate 14"** (merge to `main`, open Gate 14)? Gate 14's first criterion takes it over and accepts the keyless EIA copy
   until the key exists: 7,584 hours instead of 8,760, no August, no summer month in the monthly rows; the full year is re-scored when the key arrives. **[yes — both reviewers]**
2. **Accept C13-3 as a documented failure: 49 filled load hours instead of 24**, those hours left out of hourly scoring, and the annual-energy check done in Gate 14 against the EIA
   hourly load (first reading −0.7 %)? **[yes — both reviewers]**

## 4. Reviewer findings (none blocking; all carried to Gate 14, no frozen number changes)
1. **Gas price level (K13-1, M13-11):** the series (3.81 $/MMBtu) is average delivered cost; EIA's Virginia power series is 3.26, Henry Hub 2.53. The difference is about 4 $/MWh at a combined cycle,
   as large as the CO2 effect Gate 14 uses to rank gates. Print it beside the Gate 14 price rows as a level uncertainty; one extra data-only run on N3045VA3 may be reported beside the table.
2. **The 37.95 against 37.82 $/MWh match is a coincidence (K13-5, M13-7):** no CO2 cost and no outages push the model down, no imports and the gas level push it up. Never quoted as accuracy.
3. **Bath County (M13-5):** all 3,015 MW serve Dominion load alone with perfect foresight, so storage sets the price in 42 % of hours and the daily spread is probably too flat; part of
   Gate 14's spread error is this and missing imports, not unit commitment. Its 24,000 MWh and 79 % are recalled values: source them in G14-1.
4. **Distribution-connected capacity (M13-6, K13-11):** the rule leaves out 2,103 MW (solar 1,520, other 583); EIA exceeds the table by 1,199 MW of solar. Gate 14 run (d) is an upper bound and says so.
5. **Data checks for G14-1:** Roanoke Rapids hydro 0.8 % capacity factor (K13-2); CT variable cost from a new-unit case (K13-3); Yorktown 3 available January–May though it did not run (K13-4);
   run-of-month hydro at Gaston, Kerr, Roanoke Rapids is flat within the month (M13-8); `load_meta.csv` labels the 49 filled hours observed (K13-9).
6. **Wording (K13-7):** "observed" heat rates are plant-level annual averages from EIA-923 (the case labels them derived, level 2); they include starts and part load.
7. **Client-ready (K13-15):** fleet by technology against the Market Monitor (both attempts), plant heat rates, load and solar totals, the provenance method. Not: any model price, the
   price-setter shares, plant dispatch, or the gas series as a market price.

## 5. Gate rigor (docs/gates/README.md)
CI green on the code head; health checks and price-setter report pass on the full-year run (`UNEXPLAINED` 0); no feature added, so no ledger row and no spec trace;
scoreboard: first PJM rows come in Gate 14. Performance: the case solves in 11 s by blocks (122 blocks).
Algorithm count for Gate 13: 9 items done, 3 carried or deleted (G13-0a, G13-5, key polling).
