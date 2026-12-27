# Gate 9 review: reserves + shortage pricing (RTS-GMLC)

Item G9-17, 2026-12-27 UTC (scheduled run). PM (Fable main session) with a markets reviewer and a consulting reviewer (Opus, read-only). Criteria: `docs/gates/gate-9.md`
(frozen, DECISIONS 148; amendments DECISIONS 156, 157/160). Evidence: [gate-9-evidence.md](gate-9-evidence.md) A–G; trace [gate-9-spec-trace.md](gate-9-spec-trace.md).
CI: green on `1704452` (last change to code under test); later heads (reports, one judge label) were still running at review time.

## 1. Bottom line
**Gate 9 does not close itself: one criterion fails (Q21 on one of four cases) and one holds only on a reading the owner must confirm (C9-5 time). No reviewer raised a blocking finding.
Recommendation: close as "pass with one documented failure" — three yes/no questions in §3. STATUS: AWAITING_OWNER_REVIEW.**

- **Proved.** The code builds the F-0.10 LP (trace: 167 clauses, 148 match, no finding moves a judged result). Switch off reproduces every earlier case byte for byte; toys T9a–T9n exact.
  C9-1, C9-2, C9-3 items 6, 8, 9, C9-4 and the size and memory budgets pass; UNEXPLAINED = 0 on all 43 judged runs.
- **Failed.** Q21 (reserve scarcity value, rep-period fleet against full chronology, ≤ 15 %) on the `_x` alternate year at the frozen X(16, 4): +17.5 % after two attempts. Cost regret there is
  0.096 % and the payment to providers is off by 4.7 %. Larger shoulder settings pass, but they were chosen after seeing this case.
- **What the numbers mean.** Without commitment, spin is free on the fixed fleet (idle units hold it): reserves never priced, C9-1/C9-2 vacuous. With `online_proxy` spin is priced in every hour
  (1.5–3.1 $/MW per h, non-unique in about 1,800 h) and cost rises 0.3–0.5 %. In expansion runs the reserve is short in 50–66 h a year and cost rises 0.48 %, mostly shortage penalty.
  With a planning reserve margin on, reserves are never priced. The ORDC narrows the peaker-rent range on the two cheap-storage cases (0.305 → 0.140 of fixed cost), hardly on the alternate year.
- **Not client-ready (both reviewers):** storage $/MW and its revenue split (zero profit fixes the total; the case assumes battery cost −60 %), scarcity or peaker rent as a point value, reserve
  prices, anything labelled PJM. Showable as a test-system result: the method, the direction of cost, and that the storage build depends on the shortage curve (O2 → O8: 390 → 643–657 MW).

## 2. Decision list (gate-9.md §11)
| # | Item | Verdict |
|---|---|---|
| 1 | Switch-off identity, T9a–T9j exact | **pass** (evidence A) |
| 2 | C9-1 / C9-2 | **pass**; vacuous with S1 alone, not vacuous with S1 + proxy (evidence C) |
| 3 | C9-3 Q-metrics and Q21 | Q-metrics **pass** on four cases; **Q21 fails on one** (documented failure) → question 1 |
| 4 | C9-4 | **pass** (reserves unpriced with the PRM on) |
| 5 | F7-R-2 / 101(3) restrictions | range narrower: yes; **both restrictions stay** (lift rule not met; battery ±1 MW test carried) |
| 6 | UNEXPLAINED = 0, energy and reserves | **pass** |
| 7 | Carries M8-7, decisions 10–14, B-2; `my.ts` default | closed except decision 14's run (`gate8-setters.yml` runs only from `main`: first step after the merge, artifacts expire 2027-01-23); `my.ts` → question 3 |
| 8 | Ledger: defaults, cost within budget | `reserves.enabled` and `online_proxy` kept as options, default off; size and memory pass; **time passes only with the warm start** → question 2 |
| 9 | F-0.10 + DECISIONS accepted | **yes** (trace; rulings below) |
| 10 | Merge `gate-9` to `main` | on the owner's yes to question 1 |

## 3. Questions for the owner (yes/no; recommendation in brackets)
1. **Accept Q21 on the alternate year as a documented failure and close Gate 9** (merge to `main`, open Gate 13)? The restrictions on scarcity revenue and storage value stay; the shoulder
   setting k = 8, 150 h goes to Gate 14 as a candidate to test on PJM years, not as settled. **[yes — both reviewers]**
2. **Count the warm-started run for the C9-5 time budget** (reserve run ≤ 2 × the off run)? Warm: 0.04–0.35 × (expansion), 1.41 × (full-year linked storage). Cold: 2.14 × and 3.78 × (61 s);
   the cold ratios stay printed. **[yes — both reviewers; DECISIONS 168 drops time budgets from later gates anyway]**
3. **Make `my.ts = per_year` the default for new multi-year cases**, existing cases pinned to `shared` so baselines hold? On the shifted-peak case `shared` leaves 26–33 GWh unserved
   (Q16 7.5 % / 9.5 %), `per_year` passes Q2, Q16, Q17r every year and misses Q3 in 2030 (155 MW of CT short). Untested with reserves on. **[yes — both reviewers]**

## 4. Decided by the PM on the reviewers' recommendation (for information)
- Defaults: `reserves.enabled` off; `online_proxy` option, default off, until Gate 11; curve O2 the test curve, O8 a sensitivity; `pool.identical` on (F-0.10 cases); `reserves.ramp_form` `bound`;
  `reserves.tiebreak_eps` 0.01 as the owner instructed (DECISIONS 157) — the consulting reviewer would default it to 0; say so if you want that.
- Rulings confirmed: DECISIONS 149 (F9-3-1, F9-3-3), 160 (1)–(5), 163 (1)–(2): pooling version-gated, priced hour at 0.025, Q21 over priced hours, C9-5 against the pooled off twin, fingerprint unchanged by a warm start, twin labels.
- Evidence text corrected where the reviewers found it overstated (marked [review] in the evidence file); no verdict changed.
- All 19 trace findings and the reviewer findings below are carried, none fixed in Gate 9. Trace B-1 is closed before the proxy runs in an expansion or on a PJM shortage event.

## 5. Reviewer findings (M9 markets, K9 consulting) — carried
| id | Finding | Where it lands |
|---|---|---|
| M9-1 / K9-1 | Q21 is scarcity value, not provider payment; print both | evidence corrected; Gate 14 reports |
| M9-2 | +0.48 % is mostly penalty: split cost into resource, reserve penalty, VOLL | Gate 14 reports |
| M9-3 / K9-3 | part of the "shortage" peaker rent sits in tied hours above the top step; narrowing is case-specific | restriction stays |
| K9-2 | storage build +65 % from O2 to O8 | evidence and ledger; K9-8 |
| K9-5 | shoulder grid does not separate k from hours | Gate 14 (K9-10) |
| K9-6, K9-7 | storage revenue split is not a value finding; zero reserve revenue under a PRM is not credible for PJM | Gates 14, 16, 17 |
| M9-5 | Gates 13–14 now come before UC: do not score reserve prices at Gate 14 without the proxy; close B-1 first | Gate 14 |
| M9-6, M9-8, K9-8 | PJM requirement by largest contingency and sub-zone; actual ORDC steps and extension MW (from memory, verify) | Gate 13 |
| M9-7, K9-9 | score against the right PJM price series (product, DA/RT, before/after the 2022 reform) | Gate 14 |
| M9-9 | price-cap treatment before scoring upper-tail prices or Elliott (VOLL 10,000 against PJM's cap) | Gate 14 |
| M9-10 | energy and ancillary offset biased low with the capacity curve on | Gate 16 |
| K9-11 | battery ±1 MW power and energy test before any storage $/MW | Gate 17 (carry list) |
| K9-12 | run `gate8-setters.yml` right after the merge | first step after question 1 |

**Complexity (consulting reviewer, on DECISIONS 166–167):** pooling paid (−30 to −37 % size, exact); warm start and the block runner are useful later; the ramp-form switch, the tie-break cost
and the G9-8e write speed-up would not have been built had the 2 × budget on runs of one to nine minutes been questioned first.

**Not verified at the review:** PJM rules (memory only), raw Actions artifacts (judge logs were read), `per_year` with reserves, the proxy outside the fixed fleet, CI on the newest heads.
