# Gate 14 — Scoreboard v0 (Dominion zone, 2023, fixed fleet, model as it stands): exit criteria

Status: **FROZEN 2026-12-28** (drafted by the formulation lead with the data lead, checked by the PM — 8 wording findings applied —, frozen without owner approval; DECISIONS 168).
**C14-1 is subject to the owner's answer at the Gate 13 review** (it takes over C13-5 and the C13-3 second source, and its route B accepts 7,500 hours where C13-5 asked for 8,760).
Branch `gate-14` (from `gate-13` when Gate 13 closes). Four criteria, each with a pass/fail number. Criteria do not move during the work.
Tags: **[C]** opened by the data lead on 2026-12-28 (PDF numbers by text extract: the item that uses one checks it against the page);
**[R]** recalled, verify in the item that uses it. Data-lead notes: `reports/gate14-data/routes.md`.

## 1. What this gate is for
One table: **how far the model as it stands is from the actual 2023 Dominion day-ahead prices and generation, and how much of that
gap each candidate gate (10 transmission, 11 unit commitment, 12 policy, 12a must-run) could explain.** The daily scrum uses the table
to propose the order of Gates 10, 11, 12, 12a (DECISIONS 168). Every error is a **baseline**: no error target of `docs/benchmarks.md`
is enforced here (its table: "G14 baseline, G15 enforced"). **No model feature is built; `src/capex/` changes only inside
`src/capex/scoreboard/`, and only if a row of C14-2 or C14-3 cannot be written otherwise.**

Run: `cases/pjm_dom_2023` exactly as Gate 13 left it, full year in 3-day blocks (`ts_mode = full_blocks`, `scripts/g13/run_case.py`, 11 s).

### Gate-table row 14, questioned (step 1) and cut (step 2)
| Row 14 said | Ruling | Restore |
|---|---|---|
| Outages (forced, maintenance) | **Not in the baseline.** One data-only sensitivity run in C14-4 (class-average derate). | A modelled outage treatment enters with the gate the table puts first, if its row is among the two largest. |
| Imports / exports | **Not in the baseline** (the model has one zone). One data-only sensitivity in C14-4 (derived monthly net imports taken off load). | Gate 10. |
| Nuclear, hydro, pumped storage | Already in the case (Gate 13: NRC daily status, EIA-923 monthly energy, storage parameters). Nothing to do. | – |
| Demand response | **Carried.** No free hourly data; it acts in a few peak hours that the baseline cannot price yet. | When the upper tail (p99) is scored (Gate 16 or the PJM ORDC gate). |
| Extreme events as forced periods | **Deleted for this gate.** The run covers every day of 2023, so there are no periods to force; Winter Storm Elliott is December 2022. | With clustered scoring (below). |

Also out, one line each:
- **Scoring of clustered representative periods** (benchmarks §2 a, b; the architecture's client numbers): Gate 15. The baseline must not mix clustering error into the feature ranking; in `full_blocks` every hour has weight 1 except the block that carries 30–31 December.
- **M1.3** (info only), **M1.6 as a target**, **M2, M3.2** (real-time), **M4**, **M5** (the free reference is PJM-wide, real-time, January–September: it orders nothing), **M7, M8.2**: Gate 15 or their own gates. M1.6 appears in C14-4 as a diagnostic, reported only.
- **A second row set against energy + congestion:** cut; the mean actual loss component is reported beside M1.2 (benchmarks §2).
- **Gate 13 carries not taken in:** weak back-test classes (2 biogas turbines, 6 other steam units) and CEMS unit heat rates stay carried; restore if M6.2 points at heat rates.
- **Results tab shows the case** (carry of the 2026-12-28 scrum): no criterion needs it; stays carried.
- **Year 2024 stays sealed** (benchmarks §4): no 2024 price file is downloaded, opened or scored.
- Regression rule on PJM (benchmarks §4): starts at Gate 15 with the hold-out year; Gate 14 only writes the first rows.

## 2. Criteria

| # | Criterion | Pass/fail number | Serves |
|---|---|---|---|
| **C14-1** | **Actual prices and load to score against** (takes over C13-5 and the load second source of C13-3). Hourly day-ahead LMP for the Dominion zone and Western Hub, 2023, and hourly Dominion load. **Route A (key):** PJM Data Miner `da_hrl_lmps`, `hrl_load_metered`. **Route B (no key):** EIA wholesale-markets files `pjm_lmp_da_hr_zones_2023.csv`, `pjm_lmp_da_hr_hubs_2023.csv`, `pjm_load_act_hr_2023.csv` [C: 7,584 of 8,760 price hours; August absent]. Either route is read inside the job, **never committed, never uploaded**; logs print aggregates only; no file with actual hourly or daily values or an actual price-duration curve is committed or uploaded (committed output holds metric rows and model-side curves only). Route A replaces B the moment the key exists (re-score, one command). | Route A: 8,760 h for both locations, 0 missing; Dominion load-weighted annual mean within **±1 %** of 37.82 $/MWh and Western Hub within ±1 % of 33.07 (Market Monitor SOM 2023 Tables 11-6, 11-8, pp. 622–623 [C]). Route B: **≥ 7,500 h** for both locations, energy + congestion + loss = LMP in every hour, and the Dominion load-weighted **January–September** mean over the hours present within **±3 %** of 37.41 $/MWh (Market Monitor 2023 Q3 report, Table 3-54, p. 198 [C]; ±3 % because August is absent — the PM's check of the file gave −2.3 %, a narrow pass; the simple mean, 35.12 published, is reported beside). Reference means are nominal 2023 $; whether 33.07 is a simple average is [R]. Load, either route: over the hours both sources have (zeros = missing), energy within **±2 %** and the peak over those common hours (not the annual peak, which falls in the gap) within **±3 %** of the case load. The **scored-hours mask** is written: hours with an actual price, minus the 49 filled load hours, minus 30–31 December. | M1.x, M8.1 (all need actual LMP); Q1; C13-3, C13-5 |
| **C14-2** | **Price rows of the scoreboard**, model against actual, both restricted to the scored-hours mask, joined on local (Eastern prevailing) hour, real 2024 $: **M1.1** (monthly mean, on-peak and off-peak), **M1.2** (bias over all scored hours: on-peak, off-peak, all), **M1.4** (trimmed W1 [0, 0.95] and full W1, percentiles per formulation §7.1.10 C2), **M1.5** (daily max–min spread, complete scored days only: relative bias and r of the monthly values), **M3.1** (on-peak minus off-peak, monthly), **M8.1** (storage arbitrage on actual against model prices: each complete scored day solved alone, state of charge 0 at start and end, 100 MW charge and discharge at the grid, 400 MWh, efficiency √0.85 each way; $/kW over the scored days with the day count, not annualised). Months with < 600 scored hours are reported, not counted, in M1.1, M1.5 and M3.1 (route B: nine counted months, no summer month; M1.2 includes the July and September hours). Model price = the audit's midpoint price. Compared with the actual total LMP; the mean actual loss component is printed beside M1.2. The judge lists the expected row ids. Written by `capex.scoreboard` to `reports/scoreboard/`, `status = baseline`, with `n_obs` and the route in `notes`. | **0** rows missing of the list above; the verifier's own recomputation from the same hourly model prices and actuals (written from this file and benchmarks §2–§3, not from the builder's code) agrees on every row within **0.1 % relative or 0.01 $/MWh**; scoring the actual series against itself gives **0** on every error row and r = 1; a second run with the same fingerprint reproduces every value exactly. | Q1, Q3 (price level and shape); storage value (first use case) via M1.5, M8.1 |
| **C14-3** | **Generation rows**, full year (no price needed): **M6.1** (generation by fuel, share and TWh) and **M6.2** (capacity factor: gas CC, gas CT/steam, coal, nuclear, hydro, wind, solar) against EIA-923 2023 net generation of the mapped in-zone plants; the 10 solar plants without EIA-923 generation are left out of both sides and listed. Generation, losses and load all use the run's block weights. **M6.3** in-zone generation against load (derived net imports) is **reported, not judged**; the model's price-setter shares are printed without a reference. | **0** rows missing; the verifier's recomputation of both sides agrees within **0.1 %**; model energy balance (generation − storage losses − load) within **0.01 %** of load. | Q7, Q8 (who runs); M6 |
| **C14-4** | **Error table by candidate gate** (`reports/gate-14-error-table.md`). The baseline plus **data-only** runs, each changing input tables only, each scored exactly as C14-2 and C14-3: **(a) imports** — load reduced each month by the derived net import energy (zone load − EIA-923 in-zone generation), flat within the month → Gate 10; **(b) CO2 price** — the mean 2023 RGGI allowance price (13.49 $/short ton, from the four auctions [C: 12.50, 12.73, 13.85, 14.88], in 2024 $) added as a variable cost to Virginia fossil units of 25 MW and more (threshold [R]: G14-1 cites it; not West Virginia or North Carolina) → Gate 12; **(c) outages** — availability of fossil and hydro units reduced by the 2023 class rates (Market Monitor SOM 2023 Tables 5-33, 5-34 [C]; nuclear not, it has NRC status) → data treatment; **(d) distribution solar** — the 1,520 MW that may already be netted from metered load removed → data treatment; **(e)** all four together. In (d) and (e) those plants are left out of both sides of M6, and in (e) the net import is recomputed without their generation. (a) fixes total in-zone energy by construction, so its M6.1 TWh total is not evidence. (c) and (d) rank no gate; they exist so that (e) is clean, and are not extended. For **Gates 11 and 12a**, which no input change can imitate, fixed diagnostics read from run (e) — **12a:** off-peak M1.2 bias, coal and combined-cycle capacity-factor error; **11:** M1.5 spread bias, gas CT/steam capacity-factor error; hours with a model price ≤ 0.01 $/MWh are reported. **Ranking numbers, fixed now:** "M1.1 in $/MWh" = mean absolute error over the counted month-blocks; Gates 10 and 12 show the reduction in it (baseline minus run a, b); Gates 11 and 12a show the run (e) residual in their diagnostics, labelled an upper bound. The scrum orders on these numbers and states where the bases differ. Also reported: M1.6 actual zone-to-hub basis and the actual congestion component (what one zone cannot see → Gate 10). | **6** runs (baseline, a–e), each with health **pass** and `UNEXPLAINED` **= 0**; the table has for **each of Gates 10, 11, 12, 12a at least one number** in $/MWh of M1.1 error (change against the baseline, or the residual in run (e)) and one in percentage points of M6; every sensitivity input carries provenance (**0** blank cells). The table states what it cannot separate. The diagnostics above are fixed here, before any result (DECISIONS 21). | the order of Gates 10, 11, 12, 12a (DECISIONS 168); Q1, Q3 |

Rules for judging: as Gate 13 — a verifier script written from this file, run in Actions, verdict printed in the job log; transcribed
reference numbers carry the page in `basis`; a criterion that fails after two attempts goes to the review as a documented failure.
**What the gate does not judge:** the size of any error. A large baseline error is the gate's product, not a failure.
**Route B closes the gate.** A 7,584-hour scoreboard without August is enough to order four gates; every row says which hours it
covers, and the summer peak is under-sampled (stated in the table). The full-year re-score under route A is carried to Gate 15's first item if the key arrives later.

## 3. Data routes (data lead, 2026-12-28; hosts tested from the workspace)
| Need | Source | Key | Workspace |
|---|---|---|---|
| Hourly DA LMP with components, zone and hubs | `eia.gov/electricity/wholesalemarkets/csv/pjm_lmp_da_hr_{zones,hubs}_2023.csv` [C]; columns `Dominion Energy LMP` (+ Energy, Congestion, Loss), `Western Hub LMP` | no | reachable |
| Hourly Dominion load, second source | same folder, `pjm_load_act_hr_2023.csv` [C]; 256 zero hours are missing values; 0.993 of the case load on the rest | no | reachable |
| Full-year DA LMP, metered load | PJM Data Miner 2 (`type = ZONE` / `HUB`, match on name) | **yes** | Actions only |
| Annual and Jan–Sep reference means | Market Monitor SOM 2023 sec. 11 Tables 11-6, 11-8 (pp. 622–623); 2023 Q3 report sec. 3 Table 3-54 (p. 198) [C] | no | Actions only |
| CO2 price | RGGI auctions 59–62 press releases [C]; Virginia covered through 31 Dec 2023 (9VAC5-140-6445 [C]) | no | Actions only |
| Outage rates | Market Monitor SOM 2023 sec. 5 Tables 5-33, 5-34 (pp. 346–347) [C]; flat hourly derate = forced + maintenance + planned outage factors | no | Actions only |
| Net imports | derived: monthly zone load − EIA-923 in-zone net generation; `method = derived`, low confidence | no | in the repo |
| Generation by fuel | EIA-923 2023 (pinned in Gate 13) | no | in the repo |

Risks: the EIA files answer but no live EIA page links them — record sha256 at the first download; if they vanish, route A is the only route.
The files say "EIA collected from PJM": treated like PJM data (not committed, aggregates only) until the owner says otherwise.
Clock: `load.csv` is in local prevailing time; join on local hour and handle the 23- and 25-hour days explicitly.

## 4. Work items (enter PLAN.md when Gate 13 closes)
- G14-1 Data lead: uses P36's pins of §3; verify the deflator; transcribe the reference numbers with pages; sensitivity inputs (a)–(d) with provenance. `after: none`
- G14-2 Builder: `scripts/g14/score.py` — actuals reader (routes A and B), mask, local-hour join, rows of C14-2 and C14-3 through `capex.scoreboard`; `scripts/g14/make_sens.py` writes the five sensitivity cases from G14-1's tables and the script generates `reports/gate-14-error-table.md`; run in Actions through `gate13-judge.yml` with a script argument if it can take one (no new workflow before the run and score were done by hand once). `after: G14-1`
- G14-3 Verifier: judge `scripts/g14/judge.py` from this file (own recomputation, ≤ 40 tests), Actions run, C14-1…C14-3 verdicts, `reports/gate-14-evidence.md`. `after: G14-1` (tests) and G14-2 (verdicts)
- G14-4 Verifier: judges the six runs and the builder's error table (C14-4). `after: G14-2, G14-3`
- G14-5 PM + markets and consulting reviewers: gate review; closes by rule if all four pass. The next scrum proposes the gate order from the table.

## 5. Needs owner (nothing blocks)
- The PJM key (asked 2026-12-28, yes given, DECISIONS 172) is now needed only for August and a complete year.
- For information: whether the EIA copy of PJM prices may be committed (recommendation: no, treat as PJM data).
