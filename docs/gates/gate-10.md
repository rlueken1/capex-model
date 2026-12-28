# Gate 10 — Priced imports for the one-zone backcast (Dominion zone, 2023, fixed fleet): exit criteria

Status: **FROZEN 2026-12-28** (drafted by the formulation lead with the data lead, checked by the PM — 11 blocking and 11 wording findings applied —, frozen without owner approval; DECISIONS 168, 176).
Branch `gate-10` (from `gate-14`). Four criteria, each with a pass/fail number fixed before any result (DECISIONS 21). Criteria do not move during the work.
Tags: **[C]** checked by the data lead or the PM on 2026-12-28; **[R]** recalled or read by text extract only: the item that uses it checks it against the page.
Data-lead notes: `reports/gate10-data/routes.md`.

## 1. What this gate is for
Gate 14 scored the Dominion zone as an island. Three of its numbers are the island, not the model: gas generation 72.2 TWh against 50.0 (combined-cycle
capacity factor +28.9 pp), 18.9 TWh of net imports missing (16 % of load), and a flat import block that made on-peak bias and the daily spread worse
(`reports/gate-14-error-table.md`, `reports/gate-14-review.md` §2). **This gate gives the zone a priced boundary — the rest of PJM as a second zone at the actual
hourly Western Hub day-ahead price, behind one limited link — and asks one thing that is not circular: given market prices, does the fleet run as EIA-923 says it did?**
It also runs every scored run at two gas price levels, so that no before/after number depends on which gas series is right.

**No model feature is built.** Transport links, link limits and the imported-marginal-unit price-setter class exist since Gates 1–4 (toy T4, `pjm5bus`, RTS-GMLC).
The boundary is input tables only (PM test with synthetic prices, 2026-12-28 [C]: a link limit of 0 loads and gives the island exactly; the boundary zone's price equals its input price; `UNEXPLAINED` 0; the block runner solves it).
`src/capex/` does not change; scoring one zone of two is a change in `scripts/`.

**Prices of a boundary run are given by the boundary, not predicted.** While the link is slack the zone price is the hub price. No price, spread or storage
revenue of a boundary run is an accuracy claim or quotable; C10-4 is only a guard on the link limit.

### Gate-table row 10, questioned (step 1) and cut (step 2)
| Row 10 said | Ruling | Restore |
|---|---|---|
| Zonal transmission on RTS-GMLC, congestion price-setters | **Already there** (transport and DC power flow, Gates 3–4; health and price-setter pass on 3 zones). Nothing to do. | – |
| `tx.losses`, `tx.hurdle` | **Carried.** No Gate 14 error asks for them (mean actual loss component 0.79 $/MWh, reported). | Gate 20 (PJM zonal), or when M1.6 by zone is enforced. |
| `tx.interfaces` (transfer interfaces) | **Carried.** One zone has one boundary; a link limit is enough. | Gate 20. |
| `tx.expansion` (link builds) | **Carried.** The backcast is fixed-fleet; no client question before Gate 20 asks for a transmission build. | Gate 20, or the first client study that asks build against transmit. |
| Ledger | One complexity-ledger row for the boundary as a data treatment (switch: link limit 0 = island, C10-2). | – |

Also out, one line each:
- **Hourly net imports imposed as quantities** (load minus hourly in-zone generation from EPA hourly emissions data, nuclear status and modelled rest): the largest and weakest data step (EPA files cover at most 56 % of in-zone energy [C], host refused from the workspace); prices would then be set in-zone and not circular. Restore if Gates 11 / 12a must be judged on one-zone prices before Gate 15.
- **Changing the case's gas series** (owner, DECISIONS 172 (3)): not done here. Both levels are run side by side.
- **A daily spot gas index** (Transco Zone 5 / 6 non-NY, Eastern Gas South): no keyless source found [C]. Stays carried.
- **August and the full year** (PJM key): unchanged; route A replaces route B with one command when the key exists.
- **Basis and congestion as targets** (M1.6 ≤ 2 $/MWh): Gate 20, as `docs/benchmarks.md` says. One link cannot show congestion inside the zone (actual congestion component 4.92 $/MWh). M1.6 is reported.
- Gate 14 carries not taken in: Bath County, hydro double count, seasonal outages, Yorktown 3, holiday rule (next PJM case rebuild); CO2 and outages stay sensitivities.

**Consequence for the scrum (not a criterion):** behind a price boundary an in-zone feature (unit commitment, must-run) moves generation, not price, while the link is slack. After this gate
Gates 11 and 12a can be judged on M6.2 in one zone; their price effect needs PJM-wide prices (Gate 15) or the quantity boundary above. The scrum orders with that in view.

## 2. Definitions fixed now
- **Gas levels.** `R` = the case as it is (receipts cost of the in-zone regulated plants, 3.81 $/MMBtu nominal 2023 day-weighted mean [C]). `V` = the same daily shape scaled month by month
  to EIA series N3045VA3 (3.26 [C]; monthly values in `reports/gate13-data/units.json`). On provenance `V` covers more plants (the receipts series is 65 % of in-zone receipts, 90 % firm contracts [C]);
  both are average delivered costs, neither is a spot price. The case keeps the receipts series (DECISIONS 172 (3)) unless the owner changes it.
- **Runs (four).** `I-R` island, the Gate 14 baseline; `I-V` island at gas `V`; `B-R`, `B-V` the boundary case at each gas level. All full year in 3-day blocks, scored exactly as gate-14.md C14-2, C14-3
  (same mask, same join, real 2024 $, route B until the key exists).
- **Boundary case.** Zone `pjm_rest` with a constant load and one resource whose hourly cost is the actual Western Hub day-ahead LMP (nominal, deflated at load; hours below 0 set to 0 and counted),
  so that the price of `pjm_rest` is the hub price in every hour; one link `dom`–`pjm_rest` with limit **F** both ways, no loss, no hurdle. Sizes fixed in G10-2: `pjm_rest` load ≥ 2F,
  supply ≥ load + 2F, both below about 24,000 MW (larger sizes trip the conditioning check [C]); if the cited F makes that impossible, the 2F run is dropped.
- **Data rule.** The hub price table is built inside the job from the pinned EIA file. **Committed: link, zone, load, resource and provenance rows only.** No hub price, hourly price, price-duration curve,
  daily spread file, price-setter table or run folder of a `B` run is committed or uploaded (a slack-link zone price is the hub price); committed output of `B` runs is metric rows. Tests use synthetic prices.
- **Link limit F: a cited number, never fitted.** In this order of precedence: the capacity emergency transfer limit (CETL) of the Dominion area in PJM's planning parameters for 2023/2024, else 2024/2025,
  else **5,164 MW** (2025/2026 base residual auction parameters, Table 2, p. 4 [R: text extract]; the Dominion area has no row in the 2023/2024 PDF table [C]). `method = estimated`, low confidence:
  a capacity-emergency limit, not an hourly energy limit. The same F for exports is `assumed`. **F is fixed and committed with its page or cell in G10-2, before any `B` run; no attempt changes it.**
  Runs at F/2 and 2F at gas `R` only are reported, not judged; the table says whether the C10-3 verdict would flip.
- **Missing hub hours** (1,176 h = 49 days: late July–5 September, mid-September, 1 December [C]): each takes the mean of present hours with the same hour of day and weekday class in the same
  calendar month if it has present hours, else the mean of July and September; `estimated`, low. Only 1 December touches a counted month.
- **Counted months:** the nine of Gate 14 (January–June, October–December).
- **Hub predictor:** the actual Western Hub price used as the zone price, scored like a model run. It is what the boundary gives for free.

## 3. Criteria

| # | Criterion | Pass/fail number | Serves |
|---|---|---|---|
| **C10-1** | **Gas level pair.** Case variant at gas `V` made by a data-only step (input tables only), with provenance. `I-R` and `I-V` scored; the table prints for each M1.1 error, bias on-peak / off-peak / all, M1.1 with the run's mean error removed, and M6.2 by class. | Day-weighted 2023 mean of the `V` series within **±0.5 %** of 3.2616 $/MMBtu nominal; **0** blank provenance cells; both runs health **pass**, `UNEXPLAINED` **= 0**, **0** of the Gate 14 judged rows missing (107 price, 50 generation). `I-R` reproduces every Gate 14 baseline row within 0.1 % relative or 0.01 in the row's own unit. | M1.1, M1.2 (level against shape; gate-14 review K14-1, M14-4); C10-3 needs it |
| **C10-2** | **Boundary case, built from data and switchable.** `B-R` and `B-V` as §2, and an F = 0 run at each gas level. | Both health **pass**, `UNEXPLAINED` **= 0**; price of `pjm_rest` equals max(0, hub price) × deflator within **0.01 $/MWh** in every model hour with a hub price (clock-change days excluded); link flow within F + 0.001 MW in every hour; **with F = 0 every scoreboard row of `dom` equals `I-R` / `I-V`** within 0.1 % relative or 0.01 in the row's own unit; F and every boundary input carry provenance (**0** blank cells); `git diff` of `src/capex/` against the Gate 14 merge commit is empty. | Q6, Q14; gate rigor (ablation switch) |
| **C10-3** | **Who runs, given market prices** (the non-circular test). M6.2 capacity factors of zone `dom` against EIA-923, `B` against `I` **at the same gas level, at both levels**. Both sides are recomputed over the nine counted months: model hours by calendar date with block weights (30–31 December come from the block that carries them), EIA-923 monthly net generation, potential over the same months; mean = simple mean of the seven classes. The full-year Gate 14 figures (+28.9 pp, 6.3 pp) are context, not the bar. Reported beside, not judged: model net import by month against the derived net import (low confidence), hours at the link limit in each direction, M6.1; and the known confounder (Gate 14 run (c): about 8.5 pp of the combined-cycle error is missing outages, which no boundary fixes). | At **both** gas levels: combined-cycle capacity-factor error of `B` no more than **half** of `I`'s in absolute value, **and** mean absolute M6.2 error of `B` below `I`'s. The verifier's own recomputation agrees within 0.1 %. | Q7, Q8 (who runs); M6; the 18.9 TWh of missing imports |
| **C10-4** | **Guard: the link limit does not distort the price `dom` sees** (the premise of C10-3; it passes by construction while the link is slack). `B` runs and the hub predictor scored on the scored-hours mask over the nine counted months. Reported with the label "given by the boundary": M1.2, M1.5, M3.1, M8.1, M1.6 by month. Written with C10-1 and C10-3 into `reports/gate-10-error-table.md` by one command; the table states what it cannot separate (in-zone features against price, the limit's year, the gas level, summer). | At **both** gas levels: M1.1 error of `B` ≤ the hub predictor's M1.1 error **+ 0.50 $/MWh** (about 5 % of the Gate 14 M1.1 error of 9.31; chosen, not derived). The verifier's recomputation agrees on every row within 0.1 % relative or 0.01 in the row's own unit. | premise of C10-3; M1.1 |

Rules for judging: as Gates 13 and 14 — a verifier script written from this file, run in Actions, verdict printed in the job log; a criterion that fails after two attempts goes to the review
as a documented failure. A second attempt may fix a defect; it never changes F, the fill rule or the size of `pjm_rest`.
**What the gate does not judge:** the size of the basis, the level of any price, or which gas series is right. If C10-3 passes at one gas level only, that is a failure of C10-3 and a finding about the gas level, for the owner.

## 4. Data routes (data lead, 2026-12-28)
| Need | Source | Key | Workspace |
|---|---|---|---|
| Gas `V` | N3045VA3 monthly, already in `reports/gate13-data/units.json` | no | in the repo |
| Hub price | `eia.gov/electricity/wholesalemarkets/csv/pjm_lmp_da_hr_hubs_2023.csv`, column `Western Hub LMP`, 7,584 h, pinned in Gate 14 [C] | no | Actions; workspace not reliable (200 and 403 on the same day) |
| Link limit | PJM planning parameters 2023/2024, 2024/2025 (spreadsheets, Dominion row [R]); 2025/2026 PDF Table 2 | no | refused: Actions only |
| Monthly generation by fuel | EIA-923 2023 (pinned in Gate 13) | no | in the repo |
| Derived monthly net import | `cases/raw/pjm_dom_2023/g14/sens_a_net_imports.csv` | no | in the repo |

## 5. Work items
- G10-1 Data lead: gas `V` step in `scripts/g14/make_sens.py` (about 15 lines: `fuel_prices.csv`, `fuel_prices_daily.csv`, meta row); run `I-V` by hand and score it. `after: none`
- G10-2 Data lead, Actions: read the Dominion CETL from the planning-parameter documents with page or cell (existing `gate13-inspect` job) and fix F; committed boundary rows (link, zone, load, resource, provenance; no price table), sizes and the fill rule; `reports/gate10-data/boundary.md`. `after: none`
- G10-3a Builder: `scripts/g10/make_boundary.py` (hub prices read in the job), zone filter in the scoring scripts, F = 0 identity by hand with synthetic prices. `after: G10-2`
- G10-3b Builder: `B-R`, `B-V`, hub predictor, nine-month M6.2, F/2 and 2F at gas `R`, `reports/gate-10-error-table.md` by one command; by hand once before any workflow change. `after: G10-1, G10-3a`
- G10-4 Verifier: judge `scripts/g10/judge.py` from this file (own recomputation, ≤ 40 tests; tests may start `after: G10-2`), Actions run through the existing judge workflow, C10-1…C10-4 verdicts, `reports/gate-10-evidence.md`. `after: G10-3b`
- G10-5 PM + markets and consulting reviewers: gate review; closes by rule if all four pass; complexity-ledger row. `after: G10-4`

## 6. Needs owner (nothing blocks)
- For information, taken as recommended (DECISIONS 173, 176): Gate 10 is cut to a data-only boundary; losses, hurdles, interfaces and link expansion are carried to Gate 20.
- For information: the review will carry the PM's recommendation on the gas level; the case keeps the receipts series (DECISIONS 172 (3)) unless the owner changes it.
