# Gate 10 review: priced imports for the one-zone backcast (Dominion zone, 2023, fixed fleet)

Item G10-5, 2026-12-28 UTC (scheduled run). PM (Fable main session) with a markets reviewer and a consulting reviewer (Opus, read-only). Criteria: `docs/gates/gate-10.md`
(frozen 2026-12-28, DECISIONS 176). Evidence: [gate-10-evidence.md](gate-10-evidence.md), [gate-10-error-table.md](gate-10-error-table.md), `reports/gate10-data/`.
Judged in Actions: run 52389949837 (attempt 1; the job ends "failure" because two criteria fail). CI green on `ec7f16c` (run 52393180825). PJM key: not set.

## 1. Bottom line
**Two of four criteria pass, two fail as documented failures. The gate cannot close by rule (DECISIONS 168): STATUS is AWAITING_OWNER_REVIEW with three yes/no questions.**
No defect was found; a second attempt cannot change either failure inside the frozen rules (F, the fill rule and the size of `pjm_rest` are fixed). No blocking reviewer finding.

| Criterion | Verdict | Note (both reviewers agree with every verdict) |
|---|---|---|
| C10-1 gas level pair | **pass** | `V` mean 3.2618 against 3.2616 $/MMBtu; island at gas `R` equals the Gate 14 baseline, difference 0 |
| C10-2 boundary case, switchable | **fail, one check** | F = 0 at gas `V`: 11 of 179 rows differ from the island, largest 0.14 pp. The two remainder days (30–31 December) are weighted to another block; LP and dispatch of every block are the same. All other checks pass, `src/capex` unchanged |
| C10-3 who runs, given market prices | **pass, not quotable alone** | Combined-cycle capacity-factor error +31.4 → +5.0 pp (gas `R`), +33.3 → +16.0 pp (gas `V`, bar 16.7, margin 0.65 pp). At F/2, F, 2F (gas `R`): +20.0 / +5.0 / −12.2 pp |
| C10-4 guard on the link limit | **fail** | M1.1 error 5.76 / 4.88 against the bar 3.77 $/MWh. The link is at a limit in 59 % / 50 % of hours, so the premise of C10-3 does not hold |

## 2. What the gate found
- **An island overstates gas burn; priced imports reduce it, by an amount that depends on the assumed limit.** That is the result, with its range (+20.0 to −12.2 pp across F/2 to 2F).
- **F = 5,164 MW is not an hourly energy limit** (markets reviewer): it is a capacity-emergency limit for 2025/2026 set by one 230 kV facility. Run `BR` imports at the full limit in about 49 % of hours;
  derived actual imports average 2,160 MW. The hours at the limit are not Dominion congestion. At 2F the link still binds in 15 % of hours, so F is not the only cause.
- **The annual import match is offsetting errors:** `BR` 17.3 against 18.9 TWh derived, but February 3.16 against 1.23 and October 0.10 against 2.40 TWh. Zone minus hub in February is +15.0 (`R`) / +8.5 (`V`) against +1.5 actual;
  in October −1.7 / −5.2 against +5.0. Both reviewers: monthly average gas costs and flat outages, not the annual gas level alone.
- **Coal runs 3.4–3.8 TWh low at both gas levels and in every run:** not the gas level; must-run, commitment or coal cost (untested here).
- **Storage numbers do not move enough to be used:** with the boundary the daily spread is still −61 % and storage arbitrage −63 to −66 %.

## 3. Questions for the owner (yes/no; recommendation yes to all three)
1. **Accept C10-4 as a documented failure and close Gate 10?** The cited limit binds half the year, so the result of C10-3 is recorded as "direction and range", never as +5.0 pp. Both reviewers: yes.
2. **Accept the one failed check of C10-2 (remainder-day weight, 11 rows ≤ 0.14 pp) as a documented failure?** Dispatch is identical; the carrier block of the remainder days is fixed in the next PJM case build. Both reviewers: yes.
3. **Next gate 15 (PJM single node, PJM-wide prices) before 11 (unit commitment) and 12a (must-run)?** Behind a boundary a one-zone price is either the hub price or set behind an uncertain limit: neither is a clean test of an in-zone feature,
   and the storage study needs spreads that only PJM-wide prices can score. Then 11, with 12a folded in unless 11 stalls. Both reviewers: yes. It changes the order of DECISIONS 168 (10, 11, 12, 12a before 15).
   Risk: Gate 15 needs a PJM-wide fleet build; full-year actual prices need the PJM key (the keyless route B has no August).

## 4. Decided by the PM on the reviewers' recommendation (for information; the owner may overrule)
1. **Gas series: unchanged.** The case keeps `R` (DECISIONS 172 (3)); `V` is shown beside it in every scored run. `R`'s better annual numbers are not evidence that `R` is right; neither is a spot price. A spot-like monthly shape goes to Gate 15.
2. **Priced boundary: keep, default off** (complexity ledger). The island stays the one-zone case; the boundary is a who-runs diagnostic, always shown with both gas levels and the F range.
3. **No second attempt.** Nothing inside the frozen rules changes either failure (DECISIONS 166: two attempts, then a documented failure).
4. All reviewer findings are carried (§5); no verdict moves.

## 5. Reviewer findings (none blocking; all carried)
- **M10-1:** monthly import error beside the annual total → Gate 15, Gate 20.
- **M10-2, K10-1:** observed hourly flows or interface limits instead of the emergency limit; export limit assumed equal → Gate 20.
- **M10-3:** neighbouring-zone prices instead of one hub → Gate 20.
- **M10-4, K10-2:** gas series with a spot-like monthly or daily shape, settled before scoring → Gate 15.
- **M10-5:** a single node has no congestion: compare with PJM's system energy price, load-weighted total LMP beside it → Gate 15 criteria.
- **M10-6, K10-6:** remainder-day weights must not depend on boundary features; fix the carrier block → Gate 15 case build.
- **K10-3:** seasonal outage shape (spring, autumn) → Gate 15 case build.
- **K10-4:** coal under-run 3.4–3.8 TWh → Gate 11.
- **K10-5:** in-zone supply plus imports rises about 0.9 TWh from island to boundary at fixed load; inferred extra Bath County pumping (not verified); report storage throughput → Gate 15, before any storage claim.
- `docs/client-questions.md` gate numbers out of date (Q1, Q6) → next scrum.
- **Client-ready:** the method, the cited inputs, and "a one-zone island overstates gas burn" with its range and the failed guard. **Never quoted:** any boundary-run price, basis, spread or storage revenue;
  C10-3 without C10-4; hours at the limit as Dominion congestion; 17.3 TWh as validation; F as an actual hourly limit. Figures the markets reviewer recalled (PJM-wide 2023 congestion cost) are not used here.

## 6. Gate rigor (docs/gates/README.md)
CI green on `ec7f16c`. Health checks and price-setter report pass on all eight runs (`UNEXPLAINED` 0). No model feature added (`src/capex/` diff against the Gate 14 merge is empty): no spec trace;
one complexity-ledger row for the boundary as a data treatment. Scoreboard: Gate 14 baseline reproduced exactly; rows of `B` runs are `status = reported`, no regression rule yet. Performance: eight runs and the table 11 min by blocks.
Algorithm count for Gate 10: 7 items done (G10-0…G10-5, G10-3 in two), 6 carried or deleted (four `tx.*` features, quantity-imposed imports, the remainder-rule fix; plus the reviewer findings above as one carry line).
