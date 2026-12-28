# Gate 14 review: scoreboard v0 (Dominion zone, 2023, fixed fleet, model as it stands)

Item G14-5, 2026-12-28 UTC (scheduled run). PM (Fable main session) with a markets reviewer and a consulting reviewer (Opus, read-only). Criteria: `docs/gates/gate-14.md`
(frozen 2026-12-28, DECISIONS 168). Evidence: [gate-14-evidence.md](gate-14-evidence.md), [gate-14-error-table.md](gate-14-error-table.md), `reports/gate14-data/`.
Judged in Actions: run 52342781753 (all four criteria), run 52344711159 (again on the final table). CI green on `c40968c`. PJM key: not set.

## 1. Bottom line
**All four criteria pass, no blocking finding is open, CI is green on the code head: Gate 14 is closed by rule (DECISIONS 168).** `gate-14` is merged into `main`; `gate-10` is opened from it.
No question for the owner.

| Criterion | Verdict | Note |
|---|---|---|
| C14-1 actual prices and load | **pass** (route B) | 7,584 h; January–September mean −2.2 % of ±3 % (narrow: August absent); load energy −0.7 %, peak −0.1 %; 7,487 scored hours |
| C14-2 price rows | **pass** | 0 of 107 rows missing, 0 disagree with the verifier's recomputation; self-score 0; second run identical |
| C14-3 generation rows | **pass** | 0 of 50 rows missing, 0 disagree; energy balance 0.0000 % |
| C14-4 error table by candidate gate | **pass on the second attempt** | attempt 1 failed: runs (c), (e) derated 320 non-fossil units; fixed and re-judged the same session (rule: two attempts) |

## 2. What the table says (for the scrum, which proposes the order)
| Gate | Ranking number (fixed before the results) | Reading of both reviewers |
|---|---|---|
| 10 transmission | M1.1 error −1.32 $/MWh with imports (9.31 → 8.00) | **First, on structure, not on 1.32:** 18.9 TWh net imports (16 % of load), actual congestion 4.92 $/MWh, basis to Western Hub 2.75. Imports must be hourly and priced: the flat block made on-peak bias and the daily spread worse. |
| 11 unit commitment | 10.66 $/MWh left in run (e), upper bound, shared with 12a | **Second:** daily spread −77 to −89 % and storage arbitrage −90 to −98 % in every run; the most direct route to the first use case (storage value). |
| 12a must-run | same 10.66 | **With or after 11:** coal −11.8 pp, off-peak bias +11.2 $/MWh; the table cannot separate it from 11. |
| 12 policy (CO2) | M1.1 error +2.06 $/MWh worse with the RGGI cost | **Last as a gate:** a true 2023 cost added to prices already too high off-peak; no evidence against modelling CO2. It can enter as a data input when the level is fixed. |

**Both ranking numbers for Gates 10 and 12 are mainly price-level effects** (the consulting reviewer's blocking finding, taken into the table §3 and withdrawn): with each run's mean error removed the M1.1 error is
8.39 (baseline), 8.39 (a), 8.05 (b); with gas about 4 $/MWh cheaper the Gate 10 gain turns into a loss. **The gas price series (3.81 against 3.26 $/MMBtu) is settled before or beside the first feature gate,
or its before/after score is confounded.**

## 3. Decided by the PM on the reviewers' recommendation (for information; the owner may overrule)
1. **Hydro derate in run (c): kept as frozen for this gate** (both reviewers: yes). It double-counts 0.13 TWh; in the next PJM case rebuild the derate goes on Bath County's power instead.
2. **Next gate: 10** (both reviewers), opened as branch `gate-10`. Its first item drafts the criteria and takes the gas-level run in; **the scrum may change the order before the criteria are frozen.**
3. **C14-4 attempt 1** is a builder defect fixed within the two attempts the gate allows, not a documented failure: the frozen text was unambiguous and run (b) already read "fossil" the same way.
4. Baseline rows are **not** appended to `reports/scoreboard/history.csv`: the regression rule starts at Gate 15 with the full-year (route A) re-score.

## 4. Reviewer findings (none blocking; all carried, no frozen number changes)
- **M14-1, M14-2, M14-5, K14-2, K14-6:** level against shape; run (a)'s capacity-factor gain partly by construction; run (e) residual not comparable with the Gate 10 number; report a bias-removed M1.1 beside M1.1 → table §3 (done), Gate 15.
- **K14-1, M14-4:** gas series: data-only run on EIA N3045VA3 or a spot-based series; errors are seasonal (January, February, December too high by 7–20 $/MWh; April and October on-peak too low by 15–18) → first item of Gate 10.
- **M14-3, K14-3:** flat, unpriced imports cannot show hourly interchange or spread value → Gate 10.
- **M14-6, K14-4:** Bath County: perfect foresight, no derate, 24,000 MWh and 79 % recalled; the model cycles it at under half the observed rate (0.42 against 1.03 TWh) → before Gate 11 claims the spread.
- **M14-7, K14-7:** hydro double count; flat planned outages overstate peak-season derates → next PJM case rebuild.
- **M14-8, K14-8, K14-9:** upper tail missing (p99 −46 $/MWh, no model hour above 100 $), no owner among the four gates; summer not counted → Gate 16 or the ORDC gate; re-score with the PJM key.
- **K14-5:** run (b) charges Virginia only; part of the coal gain may be Mount Storm → Gate 12.
- **M14-9, M14-10:** Yorktown 3; holiday rule for on-peak (64 h); EPA CO2 factors not opened → next PJM case rebuild.
- **K14-10:** `docs/client-questions.md` Q1: storage arbitrage on PJM 2023 is −94 %, not quotable → next scrum.
- **Client-ready:** the method, fleet, load, generation by fuel from EIA-923. **Never quoted:** any model price, spread or storage revenue, the +2.27 $/MWh bias or the annual-mean match as accuracy, price-setter shares, the ranking numbers as "value of transmission".
- Published figures (markets reviewer): Market Monitor means, RGGI average and Virginia coverage, EFOF + EPOF + EMOF, DA total LMP are the right references; the PDFs were not reopened in the review.

## 5. Gate rigor (docs/gates/README.md)
CI: green on `c40968c` (run 52344713236, the last change to code and tests; the heads after it change paper only). Health checks and price-setter report pass on all six runs (`UNEXPLAINED` 0).
No model feature added (`src/capex/` changed only in `src/capex/scoreboard/`): no ledger row, no spec trace. Scoreboard: first PJM rows, `status = baseline`; no regression rule yet. Performance: each run 11 s–1 min by blocks; six runs and scoring 4.5 min.
Algorithm count for Gate 14: 6 items done (G14-0…G14-5), 5 carried or deleted (route A reader, case fixes, results-tab case, history append, M6.3 in runs d and e).
