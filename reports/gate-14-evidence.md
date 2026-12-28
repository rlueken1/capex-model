# Gate 14 evidence (G14-3 verifier, 2026-12-28)

Judge: `scripts/g14/judge.py`, written by the verifier from `docs/gates/gate-14.md` and `docs/benchmarks.md` §8.1 without reading the builder's code (own recomputation of every row,
own W1 and storage LP); 39 tests (`tests/test_g14_3_judge.py`). Judged in Actions: **run 52324797228** (`gate13-judge`, commit `7f40765`), verdicts in the job log.
Route B (EIA copy of the PJM prices, read inside the job, nothing stored; the three files equal the pinned hashes). `PJM_DATAMINER_KEY set: false`.

| Criterion | Verdict | Numbers |
|---|---|---|
| **C14-1** actual prices and load (route B) | **PASS** | 7,584 h with a price at both locations (≥ 7,500); components sum to the LMP in every hour; Dominion load-weighted January–September mean 36.59 against 37.41 $/MWh: **−2.2 %** (band ±3 %; simple 34.93 against 35.12); load over 7,223 common hours: energy −0.7 % (±2 %), peak −0.1 % (±3 %); mask written, 7,487 scored hours, 0 hours differ from the judge's |
| **C14-2** price rows | **PASS** | 0 of 107 expected rows missing; 0 rows disagree with the recomputation (largest relative difference 1.6e-15); self-score: all 19 error rows 0, r = 1; second run with the same fingerprint: 0 values differ |
| **C14-3** generation rows | **PASS** | 0 of 50 rows missing; 0 disagree (largest 1.2e-10); energy balance 0.0000 % of load (generation 116.62 − storage losses 0.42 − load 116.20 TWh); 10 solar plants without EIA-923 generation left out of both sides |
| C14-4 error table | G14-4 | six runs health pass, UNEXPLAINED 0 in the same job; the job's error table equals the committed `reports/gate-14-error-table.md` |

First attempt (local, before the Actions run): C14-2 failed on 18 `M3.1` rows with a blank `n_obs`; fixed in the builder's code in the same session (DECISIONS 90), §8.1 says what the count is.

For the review (no verdict moves):
- The committed rows in `reports/scoreboard/g14/` are from the session's own machine (other fingerprint than the Actions run; the error table printed from them is identical).
- C14-1 passes narrowly on the price mean (−2.2 % of ±3 %): August is absent and July and September are partial.
- §8.1 wording settled by this item: M6 rows carry no `n_obs` and no route; M6.3 counts pumped storage at its negative net.
- Model price-setter shares (no reference): gas 48.5 %, storage 41.7 %, coal 6.2 %, wood 3.6 %.
