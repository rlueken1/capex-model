# Gate 13 — PJM one-zone data slice (Dominion zone, 2023): exit criteria

Status: **FROZEN 2026-12-28** (drafted by the formulation lead with the data lead, checked by the PM, frozen without owner approval; DECISIONS 168).
Branch `gate-13` (from `gate-9`, DECISIONS 170). Five criteria, each with a pass/fail number. Criteria do not move during the work.
Tags: **[C]** read on a public page by the data lead on 2026-12-28 (automated text extract; the first Actions run proves each URL);
**[R]** recalled, verify in the item that uses it.

## 1. What this gate is for
Gate 14 scores a fixed-fleet day-ahead price backcast of one PJM zone with the model as it stands (DECISIONS 168). Gate 13 delivers
the inputs for that and nothing else: case `cases/pjm_dom_2023` (fleet, unit characteristics, hourly load and profiles, fuel prices,
all with provenance) and the actual 2023 prices to score against. **No model feature is built in this gate; `src/capex/` changes only
if the loader cannot read a table the criteria need.**

Zone and year: **Dominion (DOM), 2023** — the owner's example in the gate table; 2023 is the development year (benchmarks §4); the
zone carries the data-centre load growth of client question Q11.

Out, on purpose (Gate 14 or later; one line each so they can be restored):
- Imports and exports, outages (forced, maintenance), demand response, extreme-event periods, the backcast metrics M1–M8: Gate 14 (gate table row 14).
- PJM reserve requirements and ORDC data (reviewer findings M9-6, M9-8, K9-8): not needed for an energy-only fixed-fleet baseline; carry to the gate that scores reserve prices (M9-5).
- Years 2022 and 2024, other zones, candidate (new-build) costs from ATB: Gates 15, 18, 19.
- Unit-level hourly heat rates from EPA CEMS (hierarchy level 1 for every unit): plant-level EIA-923 (level 2) is enough for the baseline; restore if Gate 14's M6.2 errors point at heat rates.
- Licensed daily hub gas (Tetco M3, Transco Z6, Dominion South in the gate table): no licence is bought (DECISIONS 27); no free daily regional series was found. The fallback of C13-4 is the method.

## 2. Criteria

| # | Criterion | Pass/fail number | Serves |
|---|---|---|---|
| **C13-1** | **Fleet.** Every EIA-860 2023 generator that was operable at any time in 2023 and maps to the Dominion zone is in the case, with in-service and retirement dates. Capacity is checked against an independent list: the Market Monitor's installed capacity by zone, 31 Dec 2023 (State of the Market 2023, Table 12-1 [C]). | Units operable on 31 Dec 2023: zone total within **±5 %** of the Table 12-1 total, and combined cycle, gas CT, coal, nuclear and solar each within **±10 %**. Zero generators left unassigned by the zone map (each PJM-area plant in VA, NC, WV is in or out with a written reason). | M6.1, M6.2 (generation and capacity factor by fuel); Q7, Q8 |
| **C13-2** | **Unit characteristics, provenance, and the case runs.** Heat rate, VOM, FOM and storage parameters filled by the estimation hierarchy of `docs/data-sources.md`; the model as it stands runs the case as a full-year fixed-fleet dispatch on Actions. | **0** blank provenance cells; **≥ 80 %** of fossil MW with a heat rate observed at unit or plant level (levels 1–2, EIA-923 2023, value inside 6–20 MMBtu/MWh); level-3 estimates back-tested on the units that have observed values: median absolute error **≤ 10 %**; the run ends with health **pass**, `UNEXPLAINED` **= 0**, and writes the assumptions book. Unserved energy and price-setter shares are reported, not judged (the zone imports; Gate 14). | Q14 (which inputs are observed); M1.1, M1.2 drivers |
| **C13-3** | **Hourly series.** Zone load for 2023 from EIA-930 (PJM sub-region DOM), solar by plant from the LBNL plant-level hourly estimates [C], wind and hydro from EIA-923 monthly energy, nuclear availability from the NRC daily status file [C]. | Load: 8,760 hours, at most **24** filled; annual energy within **±2 %** and annual peak within **±3 %** of a second source (PJM metered hourly load if the key of C13-5 exists, else the 2023 Dominion-zone energy and peak in PJM's January 2024 Load Forecast Report, transcribed with page numbers). Solar, wind, hydro: each month's energy in the case within **±2 %** of the EIA-923 net generation of the mapped plants. | every price metric; Q11 |
| **C13-4** | **Fuel prices.** Daily gas price for the zone = Henry Hub daily spot (EIA) scaled so each month's mean equals EIA's monthly price of gas delivered to Virginia power plants (series N3045VA3 [C]); `method = estimated`, level 3 (DECISIONS 27). Coal and oil from EIA-923 fuel receipts; nuclear fuel from a cited default. | 365 daily gas values; annual mean within **±10 %** of the receipts-weighted 2023 gas cost of the in-zone plants that publish cost in EIA-923 Schedule 2; every fuel used by a unit has a 2023 price with provenance (**0** missing). No daily-spike test: the method cannot see cold-snap prices, and the assumptions book says so. | M1.1 (monthly mean price); Q3 |
| **C13-5** | **Actual prices to score against.** Hourly day-ahead LMP for the Dominion zone and Western Hub, 2023, from PJM Data Miner (`da_hrl_lmps`; needs a free PJM key). Read inside the Actions job only: **never committed, never uploaded as an artifact** (the repo is public; PJM terms); logs print aggregates only. | 8,760 hours for each of the two locations, 0 missing; annual means within **±1 %** of the Market Monitor's published 2023 day-ahead figures for the same location and weighting (extracted 2026-12-28: Dominion load-weighted 37.82 $/MWh, Western Hub simple average 33.07 $/MWh, SOM 2023 Tables 11-6 and 11-8 [C]; the item confirms table, market and weighting with page numbers before judging). | M1.1, M1.2, M1.5, M8.1 (all need actual LMP); Q1 |

**Owner ruling 2026-12-28 (DECISIONS 172), C13-4 second attempt:** the daily gas series is scaled month by month to the receipts-weighted EIA-923 gas cost of the in-zone plants that publish cost, not to N3045VA3 (first attempt: −11.8 %). The pass/fail number is unchanged; the annual-mean check is then close to circular, which the evidence states.

Rules for judging: each criterion is judged by a verifier script from this file, run in Actions, verdict printed in the job log
(sessions cannot download artifacts). Reference numbers transcribed from PDFs carry the page number in `basis`. A criterion that
fails after two attempts goes to the review as a documented failure (DECISIONS 166).

## 3. Data routes (data lead, 2026-12-28)
| Need | Source | Key | Note |
|---|---|---|---|
| Fleet | EIA-860 2023, `eia.gov/electricity/data/eia860/archive/xls/eia8602023.zip` [C] | no | the manifest URL lacks `/archive/`: fix |
| Generation, fuel use, fuel cost | EIA-923 2023, `eia.gov/electricity/data/eia923/archive/xls/f923_2023.zip` [C] | no | sum CA + CT for combined cycles; Schedule 2 cost is withheld for most merchant plants [R] |
| Capacity check | Market Monitor SOM 2023 section 12, Table 12-1 [C] | no | summer MW, nameplate for wind and solar; year-end, so units retired in 2023 are excluded from the comparison |
| Load | EIA-930 six-month SUBREGION files, `eia.gov/electricity/gridmonitor/sixMonthFiles/EIA930_SUBREGION_2023_{Jan_Jun,Jul_Dec}.csv` [R] | no | hour-ending local time; 23- and 25-hour days |
| Solar | LBNL plant-level hourly generation estimates 2012–2023 (OpenEI submission 6200) [C], CC-BY | no | modelled, scaled to EIA-923 monthly; UTC hour-beginning |
| Nuclear | NRC `2023PowerStatus.txt` [C] | no | one daily reading, % of power |
| Gas | `eia.gov/dnav/ng/hist_xls/RNGWHHDd.xls` [R]; `N3045VA3m.xls` [C] | no | $/Mcf → $/MMBtu; fill weekends |
| DA LMP, metered load | PJM Data Miner 2 | **yes (free account)** | 2023 is archived: filter by `type`, not `pnode_id`; 6 calls/min; terms: see §5 |

Zone map rule [R, hand-reviewed in the item]: balancing authority PJM and transmission owner Virginia Electric & Power, then by
hand: Mount Storm (WV) is in; north-east North Carolina plants on Dominion's system are in; APCo western Virginia, the Eastern Shore
(Delmarva) and Potomac Edison areas are out; co-operative plants (ODEC, NOVEC) by location; Virginia City by hand.

Where the data lives: tables built from EIA, NRC and LBNL files (public domain, CC-BY with attribution) are committed under
`cases/pjm_dom_2023/` so sessions can read them; the build runs in Actions if the workspace cannot reach the sites. PJM data stays inside the Actions job.

## 4. Work items (enter PLAN.md with this file)
- G13-1 Data lead, Actions: fix and enable the EIA-860/923 manifests, add EIA-930 sub-region, Henry Hub, N3045VA3, LBNL solar, NRC; download once and record the pins. `after: G13-0`
- G13-2 Data lead: zone map and fleet tables of `cases/pjm_dom_2023` (C13-1); Table 12-1 transcribed. `after: G13-1`
- G13-3 Data lead: unit characteristics by the hierarchy with back-test, fuel prices (C13-2 data part, C13-4). `after: G13-2`
- G13-4 Data lead: hourly load, solar, wind, hydro, nuclear availability (C13-3). `after: G13-2`
- G13-5 Data lead, Actions: Data Miner pull and the C13-5 check (and the metered-load second source). `after: G13-1` and the owner's key (§5)
- G13-6 Verifier, Actions: judging script and tests for C13-1…C13-4 from this file (≤ 40 tests), full-year fixed-fleet run of the case, evidence file. `after: G13-3, G13-4`
- G13-7 PM + markets and consulting reviewers: gate review; closes the gate by rule if all five pass.

## 5. Needs owner (sent 2026-12-28)
**PJM Data Miner key.** C13-5 needs a free PJM account key stored as the repository secret `PJM_DATAMINER_KEY`, and PJM's terms ask
non-members to confirm internal use (the API guide and the data licence disagree on whether commercial use needs a membership).
Recommendation: yes — create the free account, add the secret, and send PJM the internal-use confirmation; do not buy a membership
(DECISIONS 26). Without the key Gate 14 can only be scored against published annual averages.
