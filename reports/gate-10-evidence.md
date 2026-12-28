# Gate 10 evidence: verdicts of C10-1 … C10-4 (verifier, G10-4, 2026-12-28)

Judge `scripts/g10/judge.py`, written from `docs/gates/gate-10.md` by the verifier (Opus subagent; builder's scripts and error table not read), own recomputation, 36 tests (`tests/test_g10_4_judge.py`).
**Actions run 52389949837** (`gate13-judge` on `gate-10`, commit `f069ea4`): eight runs and the hub predictor rebuilt in the job, error table equal to the committed one, verdicts in the job log. Attempt 1.

| Criterion | Verdict | Numbers |
|---|---|---|
| C10-1 gas level pair | **PASS** | `V` mean 3.2618 against 3.2616 $/MMBtu (+0.01 %); 0 blank provenance cells; `IR`, `IV` health pass, `UNEXPLAINED` 0; 107 + 50 judged rows present; `IR` = Gate 14 baseline, difference 0 |
| C10-2 boundary case, switchable | **FAIL** (one check) | F = 0 at gas `V`: 11 of 179 rows differ from `IV`, largest 0.14 pp (nine-month nuclear capacity factor). All other checks pass: `BR`, `BV`, `ZR`, `ZV` health pass, `UNEXPLAINED` 0; `pjm_rest` price = max(0, hub) × deflator within 6e-14 $/MWh over 7,488 hours; flow ≤ 5,164.0 MW; F = 0 at gas `R`: 0 of 179 rows differ; 0 blank provenance cells; `src/capex` diff against the Gate 14 merge `0776e03` empty |
| C10-3 who runs, given market prices | **PASS** | Combined-cycle error, nine months: gas `R` +31.4 → +5.0 pp (bar 15.7); gas `V` +33.3 → +16.0 pp (bar 16.7, margin 0.65 pp). Mean absolute M6.2: 6.80 → 2.99 and 7.47 → 4.62 pp. Builder's rows agree within 1e-14 |
| C10-4 guard on the link limit | **FAIL** | Hub predictor M1.1 error 3.27, bar 3.77 $/MWh; `BR` 5.76, `BV` 4.88. Builder's rows agree within 2e-14 |

## Why the two fail (no defect found; no second attempt changes them inside the frozen rules)
- **C10-4.** The link is at a limit in 59 % of the model hours at gas `R` (import 4,255, export 849 of 8,712) and 50 % at gas `V`. In those hours the zone price is set in the zone, so the premise "the limit does not distort the price" does not hold at F = 5,164 MW.
  At 2F the M1.1 error is 3.12 (inside the bar) but the combined-cycle error changes sign (−12.2 pp); at F/2 C10-3 fails at gas `R` (+20.0 pp against 15.7). **C10-3's pass rests on a premise that failed: it must not be quoted alone.** gate-10.md forbids a second attempt that changes F, the fill rule or the size of `pjm_rest`.
- **C10-2.** The time structure gives the two remainder days (30–31 December) to the nearest block by features. In `IV` that is the block of 24 November; in every run with the boundary zone, and in `IR`, the block of 24 December (the hub price is a feature). The LP and the dispatch of every block are identical between `ZV` and `IV` (checked hour by hour by the builder); only that weight differs. Making them equal needs a change of the remainder rule or of the island case, neither a data-only step of this gate.

## For the review (G10-5)
- Both failures go to the review as documented failures (gate-10.md "Rules for judging"); the gate cannot close by rule.
- Readings the verifier chose: August fill = mean of the July and September cell means (the other reading differs by up to 0.69 $/MWh; August is not counted); `M1.4.hours_le_0.01` is compared but not counted among the 107 + 50 rows; 30–31 December count as December.
- Not judged: the wording of `reports/gate-10-error-table.md` (the job checks only that the regenerated table equals the committed one).
