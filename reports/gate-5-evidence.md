# Gate 5 evidence: representative periods, inter-period storage, expansion case (RTS-GMLC)

Item G5-8 (verifier). Branch `gate-5`, head at start of the item `e5087b3` (the claim commit; it differs from the dispatched head `8c2da6b` only in `PLAN.md`, so the code is the dispatched code). Criteria: `docs/gates/gate-5.md` (frozen; no tolerance was changed). Judged numbers below come from the verifier's **local reproduction** of the dispatched Actions run, linked to the official run by objective equality (section 1). Expected values were computed independently of `capex` model code wherever the criteria allow (sections 3 and 5).

## Bottom line
- **Chosen `n_periods` n\* = 12** (smallest sweep value for which every judged Q passes on both C and X; passing set is {12, 24, 61}). The provisional 16 (DECISIONS 71) **fails Q14 on the expansion case** (X16 corr_max_abs 0.1199 > 0.10), so the default moves from 16 to 12. Runner-up: **24** (see section 6 and Needs owner 1 and 3).
- At n\* = 12: Q1 0.22%, Q2 0.48%, Q4 2.37% (C) / 1.89% (X), Q5 0, Q6 0.46 pp, Q7 1.05% (system), Q8 2.92% (C) / 2.28% (X), Q9 bias -3.9% r 0.976, Q10 1.69 pp, Q13 0, Q14 0.066 (C) / 0.089 (X), Q15 0.78%. **No FAIL at n\* = 12.** Two criteria pass **vacuously** (Q3, Q15: the expansion case builds nothing) and two are **not judged** by their own floor (Q11, Q12: the only RTS storage earns 0.097% / 0.050% of Z^var, below the 0.1% floor).
- **Finding 1 (owner decision): `rts_gmlc_x` never builds anything.** X0 and every X(n) (n = 4..61) have Z_inv = 0 and zero new MW/MWh; max LMP in X0 is 33.8 USD/MWh, there is no scarcity. This is why **FY16 equals X0 to the dollar** (expected, not a model defect; section 8) and why Q2/Q3/Q15 and the LDES ablation test no expansion decision. The premise "load x 1.15 so that new firm capacity is needed" does not hold in an energy-only model (existing 14.5 GW installed vs 9.4 GW peak at x 1.15).
- **Finding 2 (defect, no effect on n\*): `ts_fit` `corr_max_abs` reports a spurious 2.0** on C48 (and on 4 of the 32 ablation runs). My independent recomputation gives 0.0402 for C48. Cause: `capex.ts.fit._wcorr` guards a constant series with `va > 0`; float-noise variance (1e-31) passes it (section 7). Builder item needed; verifier code cannot fix `src/capex`.
- **Reproduction:** all 20 runs of the Actions step summary were re-solved locally; every objective matches the CI table to <= 1.2e-9 relative (the table rounds to 1 USD; 0.5/4e8 = 1.25e-9). Health, UNEXPLAINED = 0, sizes match.
- **Tests:** `pytest -q` whole suite: **1004 passed, 6 skipped, 32 xfailed** (7 m 27 s, Python 3.13.18). With the run folders present (`CAPEX_GATE5_RUNS`, `CAPEX_GATE5_NSTAR=12`) the 24 Part-2 xfails of `tests/test_gate5_comparison.py` all pass (43 passed). Remaining 8 xfails are the Gate 4 UC-gap pair set (6), S2b (1), T6i (1).
- **HR-S** (report only, section 15): full-load-average heat rate on R4-C moves G1 coal +0.33 pp (worse) and gas CC -1.00 pp (better), removes gas CT from the ranking (G1 gas CT 1.33% -> 0.00%, setter share 6.25% -> 0%), C1 7.14% -> 4.90%; coal/CC G1 stay at 8.7/9.3 pp. The gap remains a UC gap; no model change.

## 1. Provenance of the numbers
| Item | Value |
|---|---|
| Official run | GitHub Actions run **46284648516** (`gate5-fullyear.yml`, `workflow_dispatch`, ref `gate-5`, head 8c2da6b, ubuntu-24.04, HiGHS 1.16.0, Python 3.12.16), all 13 jobs green; link https://github.com/rlueken1/capex-model/actions/runs/46284648516. Artifacts (gate5-R0, R0c, X0, FY16, sweep-{4..61}, scoreboard) **could not be downloaded** from the verifier workspace (artifact blob host refused by the network proxy); only the score job's step summary was available. |
| Local reproduction | `python scripts/gate5_fullyear.py solve <RUN> --out <dir> [--n N]` then `score <dir>`; 2-cpu, 7 GB sandbox; HiGHS 1.16.0, Python 3.13.18 (CI: 3.12.16), numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1 pinned as CI; repo at `e5087b3`. Output folders in the session scratchpad (`.../scratchpad/g58runs`, 1.7 GB; `abl12`, 0.65 GB; not committed). Committed extracts: `reports/gate-5-data/` (periods, block_map, ts_fit, ts_rescale, health, capacity, scoreboard and must-run files of C12 and X12; per-n Q JSON; ablation table; verifier scripts). |
| Link local <-> CI | Objective (`Z total`) per run, relative difference, tolerance **1e-8** (CI table is rounded to 1 USD, so differences up to 1.25e-9 are rounding). **Max observed 1.16e-9.** Table below. Fingerprints differ from CI by construction (git commit, Python 3.13 vs 3.12). |
| Reproduced from the CI table | **All 20 rows** (C4..C61, R0, R0c, X0, X4..X61, FY16). Additional local-only runs: **FY12** (needed for Q15 at n\*), **RS** (nodal window, `dcpf`, linked storage), 32 ablation runs at n = 12 (+ 6 timing re-runs, 2 load probes). |
| Not reproduced / not available | CI artifacts and the CI `scoreboard` artifact (replaced by a local `score` run: every scoreboard M1.4 value equals my independent PDC code to < 1e-15, section 5); CI per-run health files (the step summary gives only the health verdict: all `pass`/`warn`, none `fail`, locally identical); CI wall time and RSS are reported from the CI table, local ones differ (R0 ran concurrently with X0 locally, 346 s vs CI 135 s). |

Local vs CI (`reports/gate-5-data/ci_vs_local.md`; wall, RSS and solve seconds: local (CI)):
| run | local Z total USD/yr | CI Z | rel diff | local wall s (CI) | local RSS MB (CI) | local solve s (CI) | health | fingerprint | rows | cols | nnz |
|---|---|---|---|---|---|---|---|---|---|---|---|
| C12 | 401,674,811 | 401,674,811 | -9.56e-10 | 10 (8) | 474 (415) | 5 (3) | warn | 64619ed33065 | 138,240 | 141,852 | 390,708 |
| C16 | 402,484,180 | 402,484,180 | -5.40e-10 | 15 (11) | 560 (502) | 9 (5) | warn | e5a9fe9fe3fe | 184,320 | 189,084 | 521,145 |
| C24 | 403,421,172 | 403,421,172 | -8.66e-11 | 22 (21) | 727 (667) | 15 (13) | warn | af30f2f1cbba | 276,480 | 283,548 | 781,540 |
| C32 | 401,472,542 | 401,472,542 | -1.04e-09 | 35 (25) | 833 (840) | 27 (19) | warn | 07868b394b00 | 368,640 | 378,012 | 1,042,441 |
| C4 | 384,887,375 | 384,887,375 | 1.00e-09 | 6 (6) | 314 (293) | 1 (1) | warn | 5f2b1c43570e | 46,080 | 47,388 | 130,503 |
| C48 | 401,220,486 | 401,220,486 | -1.08e-09 | 62 (41) | 1178 (1175) | 51 (33) | warn | 56820161acd6 | 552,960 | 566,940 | 1,564,195 |
| C61 | 401,390,280 | 401,390,280 | -7.54e-10 | 89 (56) | 1430 (1444) | 71 (47) | pass | 76d101d8ef9d | 702,720 | 720,444 | 1,986,899 |
| C8 | 403,499,810 | 403,499,810 | -2.69e-10 | 7 (7) | 387 (337) | 3 (2) | warn | d62f68750a1f | 92,160 | 94,620 | 261,065 |
| FY16 | 533,485,477 | 533,485,477 | -4.25e-11 | 327 (233) | 2770 (2782) | 306 (219) | pass | 6004b5cf6b2c | 1,414,590 | 1,441,098 | 3,993,883 |
| R0 | 400,789,152 | 400,789,152 | -1.04e-09 | 346 (135) | 2413 (2382) | 323 (124) | pass | 0ed8a20982ee | 1,414,590 | 1,441,098 | 3,993,883 |
| R0c | 400,788,145 | 400,788,145 | 1.16e-09 | 241 (218) | 2717 (2729) | 221 (198) | pass | c38a042d0084 | 1,405,440 | 1,440,732 | 3,975,461 |
| X0 | 533,485,477 | 533,485,477 | -4.25e-11 | 1508 (1218) | 3341 (3316) | 1483 (1194) | pass | 0d06d2a04129 | 1,724,238 | 1,698,053 | 4,958,769 |
| X12 | 536,040,484 | 536,040,484 | 6.62e-10 | 22 (15) | 534 (469) | 17 (11) | warn | 26d02dac664a | 166,998 | 167,369 | 482,925 |
| X16 | 535,153,965 | 535,153,965 | 7.51e-10 | 39 (21) | 670 (573) | 32 (15) | warn | 610663b21f05 | 222,294 | 222,977 | 642,502 |
| X24 | 538,102,426 | 538,102,426 | 3.93e-10 | 52 (46) | 771 (776) | 44 (38) | warn | 161cb63cc94e | 332,886 | 334,193 | 963,735 |
| X32 | 534,413,375 | 534,413,375 | -2.73e-11 | 98 (70) | 987 (986) | 89 (63) | warn | 8c76f7ae0c0e | 443,478 | 445,409 | 1,283,136 |
| X4 | 521,305,281 | 521,305,281 | -2.37e-10 | 7 (8) | 336 (327) | 3 (3) | warn | 7d287a7e66ac | 56,406 | 56,153 | 163,168 |
| X48 | 533,917,229 | 533,917,229 | 6.81e-10 | 190 (137) | 1385 (1399) | 178 (129) | warn | 3a59f0d3ffef | 664,662 | 667,841 | 1,924,085 |
| X61 | 533,950,600 | 533,950,600 | 4.01e-10 | 242 (174) | 1709 (1721) | 229 (164) | pass | ad7aef2fca77 | 844,374 | 848,567 | 2,443,100 |
| X8 | 548,229,965 | 548,229,965 | -3.07e-10 | 14 (12) | 429 (365) | 8 (7) | warn | 46cbd8014d6b | 111,702 | 111,761 | 322,870 |
max abs rel diff 1.1639340878284029e-09

## 2. Pass/fail by criterion (gate-5.md §2, §4, §5)
Legend: **PASS** measured; **PASS (vacuous)** passes only because the quantity is identically zero in both runs; **NOT JUDGED** (the criterion's own floor excludes it); **REPORT**; **FAIL**.

| Id | Criterion | Result at n\* = 12 | Verdict |
|---|---|---|---|
| §2 | R0, R0c, X0, FY(n\*), RS, C(n), X(n) all solved, exit 0, no health fail | all 20 CI-table runs + FY12 + RS: exit 0, no `fail` | PASS |
| §2 | X0 <= 60 min (else thermal aggregation, DECISIONS 72) | CI solve 1,194 s (20.3 min job step), local 1,483 s; aggregation not triggered | PASS |
| Q1 | annual variable cost C vs R0 <= 2% | 0.221% (Z_var 401,674,811 vs 400,789,152; independent recompute from dispatch x MC matches to 1e-16) | PASS |
| Q2 | total cost X vs X0 <= 2% | 0.479% | PASS |
| Q3 | capacity mix per tech | all techs 0 MW vs 0 MW (limit 0): X0 builds nothing | PASS (vacuous) |
| Q4 | net-load duration W1 <= 3% | C 2.372%, X 1.891% (independent recompute equals `ts_fit` to 5 digits) | PASS |
| Q5 | peak net load <= 1% | 0.000% both (forced peak net load) | PASS |
| Q6 | generation share <= 2 pp | 0.46 pp (coal) | PASS |
| Q7 | trimmed weighted-PDC W1 <= 0.05, system and zones | system 0.0105, worst zone 0.0109 (r3); full W1 0.0105 | PASS |
| Q8 | monthly on/off-peak MAE <= 5% | C 2.92%, X 2.28% (72 zone-month-blocks) | PASS |
| Q9 | daily spread: rel bias <= 15%, r >= 0.80 | bias -3.93%, r 0.976 | PASS |
| Q10 | marginal fuel shares <= 5 pp | 1.69 pp (wind/solar group) | PASS |
| Q11 | storage revenue <= 10% where reference >= 0.1% of Z^var | R0 revenue 388,231 USD = **0.0969%** of Z^var; X0 267,468 USD = **0.0501%**: below the floor | NOT JUDGED (REPORT: C12 -4.1%, X12 -13.5%) |
| Q12 | storage cycling <= 10%, same rule | same floor; REPORT: C12 **+19.3%**, X12 **-12.4%** | NOT JUDGED (REPORT) |
| Q13 | unserved energy 0 | 0 MWh in C12, X12, R0, X0 | PASS |
| Q14 | `corr_max_abs` <= 0.10 | C 0.0662, X 0.0889 (independent recompute equals `ts_fit`) | PASS |
| Q15 | period selection, trimmed W1(X(n\*), FY(n\*)) <= 0.05 | 0.00776 (FY12) | PASS (vacuous fleet: FY12 = X0 fleet, no builds) |
| §5 | `ts.weights`, `ts.assignment`, `ts.data_copy` hard-fail checks | pass on all 62 local run folders (sweep, ablations, timing re-runs, probes, R0, R0c, X0, FY12, FY16, RS); 0 `fail` anywhere | PASS |
| §5 | `ts.fit` warn-only, every warn explained | `warn` on C4..C48, X4..X48; explained in section 9 | PASS |
| §5 | `storage.link_recompute/bounds/duals` | pass on R0, X0, FY12, FY16, RS (1e-11 / 3e-12 / 2e-16) and on every run that links storage | PASS |
| §5 | price-setter UNEXPLAINED = 0 on every run | 0 on all 62 local runs (health value 0.0) | PASS |
| §5 | strong duality / CS / zero-profit / revenue identity | pass on all 62 runs (`solver.optimal`, `balance`, `strong_duality`, `comp_slack`, `dual_sign`, `zero_profit`, `revenue_identity`, `decomposition`) | PASS |
| §5 | conditioning: no `fail` | pass on all (worst matrix ratio 9.99e4 on X, limit 1e6) | PASS |
| §5 | defaults unchanged | R0c = 400,788,145 USD = Gate 4 R4-F (rel 0); R0c size 1,405,440 x 1,440,732 x 3,975,461 = R4-F; T1-T4/pjm5 ledger sizes identical (216/218/504 ... 1,224/1,517/3,672), times 0.74-1.50x; golden tests pass | PASS |
| §5 | mutations M11, M12, M13', M14, M15, M17 each caught | `tests/test_gate5_mutations.py`: 6 pass (each mutation makes at least one check fail) | PASS |
| §5 | block contract A1-A10 | spec trace is G5-9 | not mine (G5-9) |
| §2 | n\* by the sweep rule | 12 (section 6) | done |

**Tally: 23 PASS (2 of them vacuous: Q3, Q15), 2 NOT JUDGED (Q11, Q12), 0 FAIL, 1 deferred to G5-9.** Findings outside the criteria: provisional n = 16 fails Q14(X); `ts_fit` spurious 2.0; rts_gmlc_x degenerate; T6i still strict xfail.

## 3. Known-answer tests T5/T6 and mutations (expected vs obtained, margins)
All 156 tests in `test_gate5_known_answers.py`, `test_gate5_mutations.py`, `test_gate5_carry.py`, `test_g5pdc.py`, `test_g4_ledger_rows.py`, `test_g4_pjm5_golden.py` pass (1 xfail: T6i). Margins below were recomputed by `reports/gate-5-data/verifier-scripts/t5margins.py` from the independent chronological LP expectations (gate-5.md §3):

| Case | Expected | Obtained | Margin (tolerance) |
|---|---|---|---|
| T5a linked, full_blocks | Z 5,490,000; gas 109,800 MWh; R^E 50; one cycle | Z 5,490,000.00; gas 109,800.000000; R^E 50.000000; cycles 1.000000 | Z rel 8.5e-16 (1e-7); gas 1.8e-10 MWh (1e-3) |
| T5b | Z 10,890,000; gas 217,800 | exact | rel 8.6e-16 |
| T5c | Z 5,490,000; gas 109,800; R^E 3,050; 61 cycles | exact; R^E 3,050.000000; cycles 61.000000 | rel 5.1e-16 |
| T5d (off) | Z 10,980,000; gas 219,600 (all three layouts) | exact | rel 6.8e-16 |
| T5e clustered n=2 | partition {A},{B}, medoids earliest, w 61/61, Z = full_blocks | exact; Z rel 1.7e-16 (T5a/c), 3.4e-16 (T5b) | tol 1e-9 |
| T5f sigma = 1e-4/h | independent Z 6,017,174.77; model >= it, within 1% | model 6,048,434.14 (+0.52%); `storage.link_recompute` pass | inside [-1e-9, +1%] |
| T5g 2-bus dcpf | same Z/dispatch as T5a | Z 5,490,000.00, rel 0 | `kvl.recompute`, `price_setter.loop_*` pass |
| T5a prices | 0 in A, 50 in B with gas | pass (atol 1e-6) | |
| T6a identity, T6b remainder (sum w = 365/3, w + 2/3, h_r = 48, day counts 365), T6c Ward (hand + scipy on 20 matrices), T6d forced (12, 40, 77, 95; `ts.too_many_forced`), T6e rescale, T6f fuel mapping, T6g determinism, T6h PDC (hand values), T6i hand toy | pass | pass | see test files |
| **T6i capex-side test** | | **strict xfail kept** | its vacuity guard `0 < share < 1` is unreachable on T6_calendar for n = 1..6 (probe: hand share = scoreboard share = 0.0 every time; monthly means match to 3e-16). Needs owner 5. |
| M11, M12, M13', M14, M15, M17 | each mutation is caught | 6/6 pass | |

## 4. Sweep tables (n in {4, 8, 12, 16, 24, 32, 48, 61}; local reproduction, objective-linked to Actions)
Metrics are computed by the independent harness `tests/test_gate5_comparison.py` + `tests/g5pdc.py` (nothing imports `capex`), run on the run folders; **F** marks a miss of the frozen tolerance.

**C(n) vs R0 (fixed fleet).**
| n | Q1 | Q4 | Q5 | Q6 pp | Q7 sys (worst zone) | Q8 | Q9 bias / r | Q10 pp | Q13 | Q14 | every judged Q |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 0.0397 **F** | 0.1188 **F** | 0.0000  | 2.06 **F** (gas_cc) | 0.0785 **F** (0.0803 r3) | 0.1196 **F** | -0.069 / 0.444 **F** | 11.53 **F** | 0 pass | 0.4103 **F** | no |
| 8 | 0.0068  | 0.0209  | 0.0000  | 0.23  (gas_cc) | 0.0085  (0.0099 r3) | 0.0402  | 0.021 / 0.932  | 2.06  | 0 pass | 0.1666 **F** | no |
| 12 | 0.0022  | 0.0237  | 0.0000  | 0.46  (coal) | 0.0105  (0.0109 r3) | 0.0292  | -0.039 / 0.976  | 1.69  | 0 pass | 0.0662 | **yes** |
| 16 | 0.0042  | 0.0158  | 0.0000  | 0.11  (hydro) | 0.0047  (0.0050 r2) | 0.0242  | 0.026 / 0.974  | 2.22  | 0 pass | 0.0954 | **yes** |
| 24 | 0.0066  | 0.0129  | 0.0000  | 0.31  (coal) | 0.0046  (0.0052 r3) | 0.0230  | -0.002 / 0.980  | 0.63  | 0 pass | 0.0965 | **yes** |
| 32 | 0.0017  | 0.0181  | 0.0000  | 0.47  (coal) | 0.0067  (0.0072 r3) | 0.0196  | -0.037 / 0.988  | 1.07  | 0 pass | 0.1019 **F** | no |
| 48 | 0.0011  | 0.0117  | 0.0000  | 0.15  (coal) | 0.0051  (0.0052 r3) | 0.0125  | -0.011 / 0.987  | 0.24  | 0 pass | 2.0000 **F** (indep. 0.04017) | no |
| 61 | 0.0015  | 0.0091  | 0.0000  | 0.11  (coal) | 0.0034  (0.0036 r1) | 0.0107  | -0.013 / 0.994  | 0.38  | 0 pass | 0.0285 | **yes** |

**X(n) vs X0 (expansion case; Q7/Q9 reported only).**
| n | Q2 | Q3 | Q4 | Q5 | Q8 | Q13 | Q14 | Q7 sys / zone max (reported) | Q9 bias / r (reported) | every judged Q |
|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 0.0228 **F** | pass (0 = 0) | 0.1046 **F** | 0.0000  | 0.0874 **F** | 0 pass | 0.4103 **F** | 0.0480 / 0.0508 | -0.284 / 0.434 | no |
| 8 | 0.0276 **F** | pass (0 = 0) | 0.0351 **F** | 0.0000  | 0.0337  | 0 pass | 0.1589 **F** | 0.0110 / 0.0116 | -0.102 / 0.933 | no |
| 12 | 0.0048  | pass (0 = 0) | 0.0189  | 0.0000  | 0.0228  | 0 pass | 0.0889  | 0.0078 / 0.0091 | -0.068 / 0.912 | **yes** |
| 16 | 0.0031  | pass (0 = 0) | 0.0163  | 0.0000  | 0.0211  | 0 pass | 0.1199 **F** | 0.0098 / 0.0114 | -0.082 / 0.926 | no |
| 24 | 0.0087  | pass (0 = 0) | 0.0127  | 0.0000  | 0.0161  | 0 pass | 0.0878  | 0.0045 / 0.0060 | -0.033 / 0.967 | **yes** |
| 32 | 0.0017  | pass (0 = 0) | 0.0102  | 0.0000  | 0.0154  | 0 pass | 0.0690  | 0.0033 / 0.0045 | -0.011 / 0.975 | **yes** |
| 48 | 0.0008  | pass (0 = 0) | 0.0114  | 0.0000  | 0.0136  | 0 pass | 0.0499  | 0.0062 / 0.0073 | 0.041 / 0.989 | **yes** |
| 61 | 0.0009  | pass (0 = 0) | 0.0067  | 0.0000  | 0.0107  | 0 pass | 0.0262  | 0.0041 / 0.0047 | 0.032 / 0.992 | **yes** |

Size and time vs n (CI step summary; rows/cols/nnz local): see section 1 table. C12 has 138,240 x 141,852 x 390,708 vs R0 1,414,590 x 1,441,098 x 3,993,883 (10.2x fewer rows); X12 166,998 x 167,369 x 482,925 vs X0 1,724,238 x 1,698,053 x 4,958,769 (10.3x). CI solve seconds: C4 1, C8 2, C12 3, C16 5, C24 13, C32 19, C48 33, C61 47 vs R0 124; X4 3, X8 7, X12 11, X16 15, X24 38, X32 63, X48 129, X61 164 vs X0 1,194. Error-vs-n curves: `reports/gate-5-figs/error_vs_n.png`.

Observations: (i) accuracy is not monotone in n: Q14(X) fails at 16 but passes at 12 and 24 (X16 0.1199; X12 0.0889); Q14(C) fails at 8 and 32; (ii) Q4, Q7, Q8 improve broadly with n and are far inside tolerance from n = 12; (iii) the binding metric at small n is Q14 (correlation), not cost; (iv) n = 4 fails nearly everything (3 forced + 1 cluster).

## 5. Independent checks of the model's own numbers
- **Q1 / objective:** `Z_var` recomputed from `dispatch.csv` x weights x (HR x fuel price + VOM) from the case tables: R0, R0c, C12, C16, X0, X12 all agree with `objective.csv` to <= 1.5e-16 relative (`verifier-scripts/indep_z.py`).
- **Q4/Q5** (system net-load duration curve): recomputed from `load.csv`, `availability.csv.gz`, `block_map.csv`, `periods.csv`, `ts_rescale.csv` (forced periods not rescaled, availability clipped at 1) with the test-suite's exact W1: equals `ts_fit` to 5 digits on all 16 C/X runs (`indep_q4.py`).
- **Q14:** recomputed over all 91 series pairs: equals `ts_fit` to 5 digits on 15 of 16 runs; **C48 differs: independent 0.0402, `ts_fit` 2.0000** (section 7).
- **Q7:** the `capex.scoreboard` M1.4 (trimmed W1, system) equals the independent Q7 for all 8 C runs to < 1e-15 (e.g. C12 0.0104791 both).
- **Forced periods** (independent argmax from the case tables): peak load block 80, peak net load block 70, min wind+solar energy block 97, for both case variants; these are the forced periods the model chose.

## 6. Choice of n\*
Rule (gate-5.md §2): the smallest n in the sweep for which every judged Q passes on both C and X; none passing would mean report best n, no tolerance edit.
- C passes at {12, 16, 24, 61}; X passes at {12, 24, 32, 48, 61}. Both: **{12, 24, 61}**, so **n\* = 12**. (C48 has a spurious `ts_fit` Q14 = 2.0 and is excluded as measured; with the independent 0.0402 it would pass, which does not change the minimum.) `test_default_n_periods_is_the_smallest_sweep_value_passing_every_judged_q_on_both_C_and_X` passes with `CAPEX_GATE5_NSTAR=12` and **fails with 16** (also `test_q14_correlation_preservation[X]`), run on my folders.
- **Reading of the rule:** Q11/Q12 are applied with their floor (0.1% of Z^var), so they do not bind. If the owner wants storage judged regardless of the floor, 12 fails (Q12 C +19.3%, Q11 X -13.5%, Q12 X -12.4%) and the first n passing everything is **24** (C24: revenue -3.2%, cycles +0.2%; X24: -3.5%, -1.8%). That is the runner-up. n = 61 is the only value comfortably inside every limit (Q14 0.028 / 0.026).
- **Robustness warning:** n\* = 12 has thin margins on Q4 (2.37% of 3%, C), Q8 (2.92% of 5%, C) and Q14 (0.089 of 0.10, X), and its neighbours 8 and 16 fail Q14. The chosen default is the rule's output, not a plateau.
- **Budgets at n\* [P]:** C12 CI wall 8 s, X12 15 s (<= 60 s); R0 135 s (<= 5 min); X0 1,218 s wall (<= 60 min). All met.
- **Regression-rule ε (owner question 7):** spread of each metric over the sweep neighbours of n\* (the `scoreboard` rows of C12/X12 vs R0/X0 are the first RTS rows, status `baseline`; files `reports/gate-5-data/{C12,X12}/scoreboard.csv`, `R0_scoreboard.csv`):
| metric | value at n*=12 | spread over n=8,12,16 (+-1 sweep step) | spread over n=4,8,12,16,24 (+-2) |
|---|---|---|---|
| Q1 (C) | 0.0022 | 0.0046 | 0.0375 |
| Q4 (C) | 0.0237 | 0.0079 | 0.1059 |
| Q7 system (C) | 0.0105 | 0.0058 | 0.0739 |
| Q8 (C) | 0.0292 | 0.0161 | 0.0966 |
| Q9 bias (C) | -0.0393 | 0.0651 | 0.0945 |
| Q10 pp (C) | 1.6868 | 0.5294 | 10.9062 |
| Q14 (C) | 0.0662 | 0.1005 | 0.3441 |
| Q2 (X) | 0.0048 | 0.0245 | 0.0245 |
| Q4 (X) | 0.0189 | 0.0189 | 0.0919 |
| Q8 (X) | 0.0228 | 0.0126 | 0.0714 |
| Q14 (X) | 0.0889 | 0.0700 | 0.3225 |
  Over ±1 sweep step the spread of the cost/price metrics is small (Q1 0.46 pp, Q4 0.79 pp, Q7 0.58 pp, Q8 1.61 pp, Q10 0.53 pp) but Q9 bias moves 6.5 pp and Q14 0.10 (C) / 0.07 (X); the ±2 column is dominated by n = 4. Proposal only: take ε per metric from the ±1 column; the owner sets ε.

## 7. `ts_fit` `corr_max_abs` defect (spurious 2.0)
`capex/ts/fit.py::_wcorr` returns NaN for a constant series only when the weighted variance is exactly 0 (`va > 0`). The constant RTS gas price (3.88722 USD/MMBtu) leaves a weighted variance of order 1e-31 after mean subtraction at some period weightings (verified with the real `_wcorr` on a constant series and each run's weights: C12 2.0e-31, C48 7.9e-31, C61 3.2e-30, C16 and C32 exactly 0; the source fuel series themselves carry noise, e.g. `rts_coal` sd 4.4e-16 in `periods_meta.json`, and were dropped as constant by the feature code, not by `_wcorr`), so the "correlation" of rounding noise (|rho| near 1) is compared with a real one and `corr_max_abs` becomes ~2.0. Seen in `ts_fit.csv` of C48 and in the ablations `forced_all_off`, `forced_minvre_off` (C) and `feat_solar0`, `feat_wind0` (X). It drives the only ts.fit `corr` warn at C48 and makes C48 fail Q14 as measured. Fix (builder, `src/capex/ts/fit.py`): treat variance below a relative tolerance (e.g. `1e-18 * scale**2`) as constant. The verifier did not touch `src/capex`. n\* is unaffected. Needs owner 4.

### G5-8a fix, 2026-11-29
- **Rule** (`capex/ts/fit.py::_wcorr`): a series is constant (correlation NaN) when its weighted variance <= `1e-18 * max|x|**2` (relative std <= 1e-9; `CONSTANT_REL_VAR`). Scale-invariant, exact-zero variance still NaN. Companion change: `ts.n_periods` defaults to 12 under `ts.mode: clustered` (`DEFAULT_N_PERIODS`, DECISIONS 73(1)).
- **C48 re-run** (`gate5_fullyear.py solve C --n 48`, local): `corr_max_abs` = 0.04017 (was 2.0), matching the verifier's independent 0.0402 (`indep_q14.py` itself not re-run). C48 now passes Q14 (<= 0.10). The ts.fit `corr` warn is cleared; the remaining ts.fit warn is the 3 `|s_q - 1|` (~0.05) VRE items.
- **C12 check:** `corr_max_abs` = 0.06620, unchanged (0.0662). X12 not re-run.

## 8. Expansion case findings (rts_gmlc_x)
- **No builds anywhere:** `capacity.csv` of X0 and of X4, X8, X12, X16, X24, X32, X48, X61 has `new_mw = new_mwh = 0` for all 17 candidates; `Z_inv = Z0 = Z_use = 0`; `Z_total = Z_var`. Candidate reduced costs (USD/MW-yr): gas CC 157,984, gas CT 129,762, wind 101,330-109,789, PV 73,857-77,059; battery and LDES 0 (not entering).
- **Why:** X0 peak load 9,420.6 MW (x 1.15) against 14,549.8 MW installed (thermal 8,076, hydro 1,000, wind/PV/CSP 5,424, storage 50); max LMP 33.83 USD/MWh, 0 hours above 50 USD/MWh, 0 MWh unserved. A gas CT (MC 9.6 x 3.887 + 6 = 43.3 USD/MWh) earns zero scarcity rent in every zone. With no reserves and no capacity requirement (Gates 7/9), an energy-only LP has no reason to build.
- **FY16 = X0 to the dollar (533,485,477): expected.** FY(n) fixes the X(n) builds as existing units; with zero builds the fleet is the existing fleet, the chronology and `inter_period = all` are the same as X0 (whose optimum also builds nothing), so FY12 and FY16 equal X0 to <= 3e-16 relative (`run.json` Z 533,485,476.9773309 vs 533,485,476.9773310; `objective.csv` totals identical) and the FY-vs-X0 PDC W1 is 3.9e-17. In general FY's Z counts only dispatch cost (built units are existing, no Z_inv), so equality with X0 holds only in the no-build case. It is not a red flag for the model; it shows the FY check and Q15 have no power on this case.
- **Probe (not a reference run, n = 12 only, load multiplied again):** x 1.1 (total 1.265): 38 MWh unserved, still no build; x 1.3 (total 1.495): 1,211 MW gas CT in r2 only, 2,752 MWh still unserved (Z_use 27.5 M USD), wind/PV/storage never built. Raising the load alone does not create a useful expansion test.
- **Candidate costs/provenance** (`cases/rts_gmlc_x`, `provenance_cells.csv`): stylised, method `assumed`, confidence `low`, source `rts_gmlc_x_assumed`, vintage `G5-3 stylised` (not NREL ATB: no ATB file in the workspace; owner accepted, DECISIONS 67). capex USD/MW: gas CC 1.6 M, gas CT 1.3 M, wind 1.7 M, PV 1.3 M, 4-h battery 250 k (+ energy cost per MWh), 100-h LDES 1.0 M; lives 30/30/30/30/15/20 yr; real WACC 7% simple CRF; load = `rts_gmlc` x 1.15 (`assumed`, `low`).
- Consequence for the criteria: Q2 compares dispatch cost of the same fleet; Q3 and Q15 are vacuous; Q11/Q12 on X compare only the existing 50 MW unit; the `storage.inter_period` ablation "on X(n\*) with the LDES candidate" cannot show LDES value (section 10). Needs owner 2.

## 9. Health checks (section 5 of the criteria)
Per run: pass / warn / fail counts and the `ts.fit` warn items (energy_err_pre > 5% / |s_q - 1| > 5% / clipping residual / dc_w1 > 3% / corr > 0.10). Worst conditioning ratio (matrix) shown; all conditioning checks `pass` (warn thresholds 1e6/1e8).
| run | pass | warn | fail | UNEXPLAINED | ts.fit warn items (energy_err_pre / s_q off-1 >0.05 / clipping / dc_w1>3% / corr>0.10) | conditioning (worst ratio) |
|---|---|---|---|---|---|---|
| R0 | 29 | 0 | 0 | 0.0 |  | 1.08e+03 |
| R0c | 26 | 0 | 0 | 0.0 |  | 1.08e+03 |
| C4 | 26 | 1 | 0 | 0.0 | 1 / 54 / 0 / 1 / 1 | 1.08e+03 |
| C8 | 26 | 1 | 0 | 0.0 | 1 / 71 / 4 / 0 / 1 | 1.08e+03 |
| C12 | 26 | 1 | 0 | 0.0 | 1 / 24 / 4 / 0 / 0 | 1.08e+03 |
| C16 | 26 | 1 | 0 | 0.0 | 1 / 13 / 2 / 0 / 0 | 1.08e+03 |
| C24 | 26 | 1 | 0 | 0.0 | 1 / 35 / 2 / 0 / 0 | 1.08e+03 |
| C32 | 26 | 1 | 0 | 0.0 | 0 / 13 / 1 / 0 / 1 | 1.08e+03 |
| C48 | 26 | 1 | 0 | 0.0 | 0 / 3 / 0 / 0 / 1 | 1.08e+03 |
| C61 | 27 | 0 | 0 | 0.0 | 0 / 0 / 0 / 0 / 0 other=['within warn thresholds'] | 1.08e+03 |
| X0 | 29 | 0 | 0 | 0.0 |  | 9.99e+04 |
| X4 | 29 | 1 | 0 | 0.0 | 1 / 57 / 0 / 1 / 1 | 9.99e+04 |
| X8 | 29 | 1 | 0 | 0.0 | 1 / 28 / 9 / 1 / 1 | 9.99e+04 |
| X12 | 29 | 1 | 0 | 0.0 | 1 / 27 / 5 / 0 / 0 | 9.99e+04 |
| X16 | 29 | 1 | 0 | 0.0 | 1 / 28 / 5 / 0 / 1 | 9.99e+04 |
| X24 | 29 | 1 | 0 | 0.0 | 1 / 26 / 6 / 0 / 0 | 9.99e+04 |
| X32 | 29 | 1 | 0 | 0.0 | 1 / 4 / 2 / 0 / 0 | 9.99e+04 |
| X48 | 29 | 1 | 0 | 0.0 | 0 / 4 / 1 / 0 / 0 | 9.99e+04 |
| X61 | 30 | 0 | 0 | 0.0 | 0 / 0 / 0 / 0 / 0 other=['within warn thresholds'] | 9.99e+04 |
| FY12 | 29 | 0 | 0 | 0.0 |  | 1.08e+03 |
| FY16 | 29 | 0 | 0 | 0.0 |  | 1.08e+03 |

Explanation of every `ts.fit` warn (health value = number of warn items; limits are warn-only in gate-5.md §5):
1. `energy_err_pre` (1 per run, n <= 24): the **pre-rescale** annual energy error of the net-load series (e.g. net_load:r3 17.8% at C16, system net load 5.5%) before `ts.rescale` fixes load and VRE energy; net load is a difference of two scaled series so it is not itself rescaled. Post-rescale annual load and VRE energy are exact (T6e).
2. `|s_q - 1| > 0.05` (3-71 items): the rescale factor of a load zone or VRE unit exceeds 5% (representatives under- or over-sample hydro/PV/RTPV months); largest 0.18 (hydro at n = 4). Reported factors are in `ts_rescale.csv`.
3. `clipping residual` (1-9 items): scaled availability hit 1.0 (wind r1/r3 at n <= 24), clipped energy reported (<= 1.5% of the unit's annual energy at C16).
4. `dc_w1_rel > 0.03` (C4, X4, X8) and `corr_max_abs > 0.10` (C4, C8, C32, X4, X8, X16): genuine misses of the same Q4/Q14 limits judged in the sweep (independent recompute agrees). C32 `corr` 0.1019 is a genuine Q14 miss; **C48 `corr` 2.0 is the spurious value** of section 7.
5. C61/X61: no warn (every metric within thresholds).
R0, R0c, X0, FY12, FY16, RS: 29 / 26 / 29 / 29 / 29 / 37 checks, all pass (RS: includes `kvl.recompute` 5e-11, `price_setter.loop_alpha` 1.4e-11, `storage.link_recompute` 1e-11).

**Price-setter shares (R0, C12, X0; w-weighted hours).** Classes: MARGINAL_UNIT 97.6% / 96.6% / 98.0%, STORAGE_CH 1.40% / 2.45% / 1.26%, STORAGE_DIS 1.01% / 0.93% / 0.77%; no CONGESTION, UNSERVED or UNEXPLAINED class occurs. Marginal fuel group shares R0: coal 51.5%, gas 37.5%, nuclear/hydro 4.6%, wind/solar 4.0%, storage 2.4%; C12: 51.0 / 37.8 / 5.6 / 2.3 / 3.4 (max diff 1.69 pp, Q10).

## 10. Storage
- The only RTS storage, `313_storage_1` (50 MW / 150 MWh, eta 0.922, no self-discharge), is **not** `long_duration`, so under the default `flagged` it is **not linked** in C(n)/X(n); R0, X0, FY use `all`.
- **R0 vs R0c** (`all` vs `off`, same chronology, full_blocks): Z 400,789,152 vs 400,788,145 USD (+1,007 USD, +0.00025%); `all` is slightly dearer because `off` lets each block pick a free start SOC, `all` carries it. Size +9,150 rows / +366 cols / +18,422 nnz (+0.65% / +0.03% / +0.46%).
- **R0 vs C12** (reported): storage revenue 388,231 vs 372,296 USD (-4.1%); equivalent cycles 294.9 vs 351.9 (+19.3%, clustered unit not chronologically linked). Across n the cycling error is +11.3% (C16), +14.6% (C8), +0.2% (C24), -2.8% (C32), +1.6% (C61); X: -12.4% (X12), +12.1% (X16), -1.8% (X24), +2.6% (X61).
- SOC chronology R0 vs C12 and X0 vs X12 (hours 3000-3335 and daily means): `reports/gate-5-figs/soc_chronology_n12.png`. The clustered curves reproduce the daily charge/discharge shape; multi-day holds in R0 (e.g. 55 and 70 MWh plateaus) are the link effect that the unlinked clustered unit cannot show.
- `storage.link_*` checks pass on R0, X0, FY12/16, RS and the `all` ablations. With `flagged`, no RTS storage is linked, so the value of linking is shown only by the toys (T5a-g, section 3).

## 11. Figures (reports/gate-5-figs/)
`error_vs_n.png` (Q1, Q2, Q4, Q7, Q8, Q9, Q10, Q14 vs n); `pdc_overlay_n12.png` (system PDC: C12 vs R0; X12 vs X0 and FY12, with lo/hi envelopes; on RTS the envelopes coincide with the curve, no degenerate hour at capacity); `netload_duration_n12.png` (independent recompute from case data, actual vs reconstruction); `soc_chronology_n12.png`.

## 12. Forced periods, `periods.csv`, `block_map.csv`, `ts_fit.csv` at n\* = 12
Files: `reports/gate-5-data/C12/` and `X12/` (periods.csv, block_map.csv, ts_fit.csv, ts_rescale.csv, health.csv, capacity.csv, scoreboard.csv, must_run_watch.csv, daily_spread.csv). Cluster weights C12: 9..21 blocks per medoid cluster plus three forced periods with w = 1 (sum w = 122); `max_fuel_price` is skipped (constant gas price: `ts.feature_dropped`/`ts.forced_skipped` path, T6f). Forced periods with values (independent argmax confirms each block):
**C12** (annual system peak load 8,191.8 MW in block 80; annual peak net load 6,227.8 MW in block 70)

| period | reason | source start | block_j | w | block peak load MW | block peak net load MW | block mean existing VRE-type MW (incl. hydro) |
|---|---|---|---|---|---|---|---|
| p006 | peak_net_load | 2020-07-26 | 70 | 1 | 8,057.4 | 6,227.8 | 1,890.4 |
| p007 | peak_load | 2020-08-25 | 80 | 1 | 8,191.8 | 5,886.5 | 2,227.9 |
| p010 | min_renewable | 2020-10-15 | 97 | 1 | 4,840.8 | 4,148.5 | 1,173.1 |

**X12** (annual system peak load 9,420.6 MW in block 80; annual peak net load 7,324.0 MW in block 70)

| period | reason | source start | block_j | w | block peak load MW | block peak net load MW | block mean existing VRE-type MW (incl. hydro) |
|---|---|---|---|---|---|---|---|
| p006 | peak_net_load | 2020-07-26 | 70 | 1 | 9,266.1 | 7,324.0 | 1,890.4 |
| p007 | peak_load | 2020-08-25 | 80 | 1 | 9,420.6 | 6,948.6 | 2,227.9 |
| p009 | min_renewable | 2020-10-15 | 97 | 1 | 5,566.9 | 4,858.0 | 1,173.1 |

## 13. Must-run watch (gate-5.md §8 e; report only; Gate 12a baseline)
Definition as built (`capex.scoreboard.mustrun`): share of weighted hours with g < Pmin - tol (**including g = 0**, i.e. the unit off), and the energy shortfall to Pmin. The LP has no commitment, so a high share mostly means "off", not "dispatched below Pmin".
| tech | units | R0: mean share of hours below Pmin (incl. g = 0) | R0: units >= 50% | R0: shortfall to Pmin GWh | C12: mean share | C12: units >= 50% | C12: shortfall GWh |
|---|---|---|---|---|---|---|---|
| nuclear | 1 | 8.6% | 0 | 239 | 7.6% | 0 | 208 |
| coal | 16 | 32.2% | 3 | 2,618 | 31.5% | 3 | 2,555 |
| gas_cc | 10 | 89.9% | 10 | 13,295 | 90.4% | 10 | 13,349 |

Zero-price hours (price <= 0.01 USD/MWh, system): R0 457 h (5.20%), C12 369 h (4.20%).
Gas CC: all 10 units below Pmin in about 90% of hours (the LP keeps them off or partial when coal is cheaper), coal 32% (3 units >= 50%), nuclear 8.6%. C12 reproduces R0's mean share within 1.0 pp per tech (nuclear 8.6% vs 7.6%, coal 32.2% vs 31.5%, gas CC 89.9% vs 90.4%) and the shortfall energy within 2.5% for coal and gas CC (nuclear -13%). This is the full-year companion of Gate 4 U0 (PLEXOS holds gas CC at Pmin 38.8% of its energy).

## 14. Carry items (gate-5.md §7)
| ID | Result | Evidence |
|---|---|---|
| F4-3 provenance cells | pass | R0 `assumptions.md`: heat-rate cells as own lines (73 derived lines, one per thermal unit) and mix-by-family section; RS `assumptions.md`: `links.ac_a*.base_mva` as own `assumed` lines; golden `assumptions.md` tests pass |
| F4-5 solver-status enum | pass | `tests/test_gate5_carry.py` (members, adapters, unbounded side under scipy, `loop.py` no HiGHS strings): pass |
| F4-10 / S2b | fallback: hook-level tests pass, S2b stays strict xfail | the constructive fixture does not reach case (c) at the HiGHS vertex (`test_s2b_interval_equals_verifiers_own_interval_lp` xfail); `test_hook_interval_*`, `test_hook_storage_bounds_*` pass |
| F4-8 | accepted deviations | W-spec / G5-9 |
| F4-9 | pass | `rts_gmlc_x` converter rule; heat-rate cells of `rts_gmlc*` unchanged (R0c = R4-F to the dollar, section 2) |
| HR-S | done, section 15 | |
| Note (c) `net_of_btm` loader rule | pass | 6 tests in `test_gate5_carry.py`; both RTS cases `net_of_btm = false` |
| Note (e) must-run watch | done, section 13 | |
Notes (a), (b), (d) are W-spec text changes (G5-1); not re-verified here.

## 15. HR-S report (secant vs full-load-average heat rate, R4-C; report only, no model change)
Method: R4-C (`rts_gmlc_px_cp`, 336 h window vs PLEXOS `noTX`) in the independent scipy harness `tests/rts_compare.zonal_lp`; MC re-priced with `x_hr_full_load_avg_mmbtu_mwh` instead of the secant `heat_rate_mmbtu_mwh` (VOM, fuel price unchanged; nuclear unaffected). The secant control reproduces Gate 4: C1 7.14%, G1 coal 8.37 pp, gas CC 10.29 pp. Script and raw output: `reports/gate-5-data/verifier-scripts/hrs.py`, `reports/gate-5-data/hrs_output.txt`.

| Metric | Secant (control) | Full-load average | Delta |
|---|---|---|---|
| Z (our dispatch cost, USD, 336 h) | 23,879,506 | 25,328,456 | +6.1% (higher MC) |
| C1 = (C^PX_our - Z)/C^PX_our (C^PX re-priced at the same MC) | 7.14% | 4.90% | -2.24 pp |
| G1 coal: ours % / abs pp vs PLEXOS 31.86% | 40.23 / 8.37 | 40.56 / 8.70 | **+0.33 pp (worse)** |
| G1 gas CC: ours % / abs pp vs PLEXOS 24.61% | 14.32 / 10.29 | 15.33 / 9.29 | -1.00 pp (better) |
| G1 gas CT: ours % / abs pp vs PLEXOS 0.15% | 1.33 / 1.18 | 0.00 / 0.15 | -1.04 pp |
| G1 nuclear / hydro / wind / PV / RTPV | unchanged (<= 0.01 pp) | | 0 |
| Gas-CT price-setter share (zone-hours, unit strictly inside its range with MC within 0.01 of the price) | 6.25% | **0%** | -6.25 pp (Gate 4 capex report: 6.1%) |
| Gas-CC setter share | 66.07% | 68.15% | +2.08 pp |
| Coal setter share | 27.68% | 31.85% | +4.17 pp |

Reading: full-load-average rates fold no-load fuel into the energy cost, put every CT above every CC (the CT-below-CC ordering of the secant disappears: CT energy 1.33% -> 0.00%, setter share 6.25% -> 0%), and shift price setting toward coal (31.9% vs PLEXOS-inferred 58.9%). C1 falls because both sides are re-priced at higher MC (the like-for-like gap narrows), not because dispatch gets closer: coal +0.33 pp, gas CC -1.00 pp, so both G1 fails (8.7 and 9.3 pp vs 3 pp) remain. The residual gap is the UC must-run effect (G4-9 diagnostic), not the heat-rate convention. **Recommendation: keep the secant rule (DECISIONS 57); sizing is closed as a report.** Needs owner 6.

## 16. Performance (gate-5.md §6; reports/performance-ledger.md rows are for the PM)
| Run | rows x cols x nnz | CI solve s / wall s / RSS MB | local solve s / wall s / RSS MB |
|---|---|---|---|
| R0 | 1,414,590 x 1,441,098 x 3,993,883 | 124 / 135 / 2,382 | 323 / 346 / 2,413 (concurrent with X0) |
| R0c (= R4-F size) | 1,405,440 x 1,440,732 x 3,975,461 | 198 / 218 / 2,729 | 221 / n.m. / n.m. |
| C12 (n\*) | 138,240 x 141,852 x 390,708 | 3 / 8 / 415 | 5.2 / 10.4 / 474 (idle machine) |
| X0 | 1,724,238 x 1,698,053 x 4,958,769 | 1,194 / 1,218 / 3,316 | 1,483 / 1,508 / 3,341 |
| X12 (n\*) | 166,998 x 167,369 x 482,925 | 11 / 15 / 469 | 16.1 / 21.5 / 534 (idle machine) |
| FY16 / FY12 | 1,414,590 x 1,441,098 x 3,993,883 | 219 / 233 / 2,782 | 306 / 327 / 2,770; 375 / 399 / 2,771 |
| RS (nodal window, dcpf, linked) | 126,735 x 152,811 x 404,617 | CI light job (green, 81 s per G5-7) | 36 / 41 / 407 |
Times vs the Gate 4 ledger: T1, T2a-c, T3a-b, T4, pjm5 sizes identical (re-run, median of 7), solve ratios 0.74-1.50 (all <= 2x). `inter_period = all` on R0 vs `off`: CI solve 124 s vs 198 s (faster), local 323 s vs 221 s (concurrency); no consistent time penalty, a small size increase.

## 17. Complexity ledger (rows appended to `reports/complexity-ledger.md`)
Ablations at n = 12 (all else default) vs R0 (C) and X0 (X), local, `reports/gate-5-data/ablation/`. Solve times of the ablation runs were measured while the pytest suite ran in parallel and are not used; sizes are deterministic.

**C12 (fixed fleet):**
| variant (n=12) | rows / nnz | Z_var vs R0 (Q1) | Q4 | Q5 | Q7 sys | Q8 | Q9 bias / r | Q10 pp | Q14 (ts_fit) | storage rev, cycles vs R0 |
|---|---|---|---|---|---|---|---|---|---|---|
| default (flagged, all switches on) | 138,240 / 390,708 | 0.22% | 2.37% | 0.00% | 1.05% | 2.92% | -0.039 / 0.976 | 1.69 | 0.0662 | -4.1%, +19.3% |
| feat_load0 | 138,240 / 391,109 | 0.35% | 2.66% | 0.00% | 1.92% | 3.01% | -0.122 / 0.970 | 3.30 | 0.1021 | -21.4%, +7.4% |
| feat_netload0 | 138,240 / 390,782 | 0.02% | 3.27% | 0.00% | 2.17% | 3.14% | -0.101 / 0.970 | 2.55 | 0.0754 | -20.3%, -4.8% |
| feat_solar0 | 138,240 / 391,551 | 1.55% | 3.12% | 0.00% | 1.38% | 4.07% | -0.016 / 0.928 | 2.21 | 0.1928 | -7.3%, +11.5% |
| feat_wind0 | 138,240 / 391,425 | 2.49% | 3.79% | 0.00% | 2.56% | 3.89% | -0.147 / 0.867 | 2.29 | 0.1163 | -24.9%, +0.3% |
| forced_all_off | 138,240 / 390,362 | 0.30% | 1.84% | 9.21% | 0.82% | 2.52% | +0.020 / 0.977 | 1.56 | 2.0000 | -3.1%, +13.6% |
| forced_maxfuel_off | 138,240 / 390,708 | 0.22% | 2.37% | 0.00% | 1.05% | 2.92% | -0.039 / 0.976 | 1.69 | 0.0662 | -4.1%, +19.3% |
| forced_minvre_off | 138,240 / 390,618 | 0.47% | 2.63% | 0.00% | 1.35% | 2.53% | -0.034 / 0.979 | 1.26 | 2.0000 | -11.1%, +7.9% |
| forced_peakload_off | 138,240 / 390,772 | 0.39% | 2.12% | 0.00% | 0.92% | 2.68% | -0.017 / 0.971 | 2.16 | 0.0703 | -2.2%, +15.4% |
| forced_peaknet_off | 138,240 / 389,920 | 0.60% | 2.33% | 5.48% | 0.95% | 2.51% | -0.011 / 0.970 | 1.37 | 0.1168 | -1.1%, +19.9% |
| inter_all | 139,470 / 393,400 | 0.22% | 2.37% | 0.00% | 1.05% | 2.92% | -0.039 / 0.976 | 1.74 | 0.0662 | -4.1%, +19.3% |
| inter_off | 138,240 / 390,708 | 0.22% | 2.37% | 0.00% | 1.05% | 2.92% | -0.039 / 0.976 | 1.69 | 0.0662 | -4.1%, +19.3% |
| rescale_all_off | 138,240 / 390,706 | 6.20% | 6.40% | 0.00% | 3.44% | 3.68% | -0.092 / 0.979 | 3.94 | 0.0756 | -17.7%, +9.6% |
| rescale_fuel_off | 138,240 / 390,708 | 0.22% | 2.37% | 0.00% | 1.05% | 2.92% | -0.039 / 0.976 | 1.69 | 0.0662 | -4.1%, +19.3% |
| rescale_load_off | 138,240 / 390,708 | 2.96% | 3.54% | 0.00% | 1.89% | 2.93% | -0.048 / 0.977 | 2.34 | 0.0681 | -10.5%, +14.5% |
| rescale_vre_off | 138,240 / 390,706 | 3.41% | 4.28% | 0.00% | 2.74% | 3.22% | -0.093 / 0.980 | 2.70 | 0.0707 | -15.6%, +12.6% |
| zw_equal | 138,240 / 390,821 | 0.96% | 1.94% | 0.00% | 0.58% | 3.64% | -0.002 / 0.959 | 3.03 | 0.0868 | -6.2%, +20.2% |

**X12 (expansion case):**
| variant (n=12) | rows / nnz | Q2 | Q4 | Q5 | Q7 sys (rep.) | Q8 | Q9 bias / r (rep.) | Q14 (ts_fit) |
|---|---|---|---|---|---|---|---|---|
| default (flagged, all switches on) | 166,998 / 482,925 | 0.48% | 1.89% | 0.00% | 0.78% | 2.28% | -0.068 / 0.912 | 0.0889 |
| feat_load0 | 166,998 / 483,195 | 0.46% | 1.98% | 0.00% | 0.62% | 2.23% | -0.068 / 0.967 | 0.1021 |
| feat_netload0 | 166,998 / 482,873 | 0.16% | 2.78% | 0.00% | 1.31% | 2.25% | -0.082 / 0.935 | 0.0754 |
| feat_solar0 | 166,998 / 483,561 | 0.81% | 2.38% | 0.00% | 0.59% | 2.15% | -0.065 / 0.893 | 2.0000 |
| feat_wind0 | 166,998 / 483,073 | 1.74% | 2.16% | 0.00% | 0.56% | 2.39% | -0.027 / 0.951 | 2.0000 |
| forced_all_off | 166,998 / 482,680 | 0.88% | 1.77% | 8.52% | 0.79% | 2.43% | -0.085 / 0.938 | 0.1359 |
| forced_maxfuel_off | 166,998 / 482,925 | 0.48% | 1.89% | 0.00% | 0.78% | 2.28% | -0.068 / 0.912 | 0.0889 |
| forced_minvre_off | 166,998 / 483,952 | 1.14% | 2.14% | 0.00% | 0.86% | 2.22% | -0.088 / 0.903 | 0.1153 |
| forced_peakload_off | 166,998 / 483,012 | 0.54% | 1.91% | 0.00% | 0.99% | 2.09% | -0.064 / 0.902 | 0.1289 |
| forced_peaknet_off | 166,998 / 482,889 | 0.44% | 2.01% | 5.13% | 1.06% | 2.04% | -0.066 / 0.903 | 0.1307 |
| inter_all | 171,918 / 493,693 | 0.48% | 1.89% | 0.00% | 0.78% | 2.28% | -0.068 / 0.912 | 0.0889 |
| inter_off | 163,308 / 474,849 | 0.48% | 1.89% | 0.00% | 0.78% | 2.28% | -0.068 / 0.912 | 0.0889 |
| rescale_all_off | 166,998 / 482,921 | 3.06% | 2.88% | 0.00% | 1.35% | 2.28% | -0.087 / 0.908 | 0.0915 |
| rescale_fuel_off | 166,998 / 482,925 | 0.48% | 1.89% | 0.00% | 0.78% | 2.28% | -0.068 / 0.912 | 0.0889 |
| rescale_load_off | 166,998 / 482,925 | 3.00% | 2.87% | 0.00% | 1.22% | 2.15% | -0.074 / 0.911 | 0.0948 |
| rescale_vre_off | 166,998 / 482,921 | 0.54% | 1.77% | 0.00% | 0.86% | 2.27% | -0.075 / 0.913 | 0.0887 |
| zw_equal | 166,998 / 482,905 | 0.77% | 1.37% | 0.00% | 0.61% | 2.80% | -0.002 / 0.946 | 0.0889 |

Clean (idle machine) timings of `storage.inter_period`: C12 flagged = off 5.2 s (138,240 rows), all 7.7 s (+1,230 rows, +146 cols, +2,692 nnz); X12 off 11.7 s (163,308 rows), flagged 16.1 s (166,998; the LDES candidates are linked), all 24.8 s (171,918; +4,920 rows, +584 cols, +10,768 nnz vs flagged). Z identical for flagged and off; `all` adds +16 USD (C12) and +3,995 USD (0.00075%, X12).

Reading, per row (ledger has the verdicts):
- `ts.mode = clustered` n = 12 vs `full_blocks`: cost error 0.22% (C) / 0.48% (X), 10x smaller LP, solve 3 s vs 124 s (C) and 11 s vs 1,194 s (X) on Actions.
- `ts.features.{load, net_load, solar, wind} = 0`: each breaks a judged limit on C (wind 0: Q1 2.49% F, Q4 3.79% F, Q14 0.116 F; solar 0: Q4 3.12% F, Q14 0.193 F; load 0: Q14 0.102 F; net_load 0: Q4 3.27% F); on X, load 0 gives Q14 0.102 F and solar 0 / wind 0 give the spurious 2.0. `fuel`: not measurable on RTS (constant fuel); identical rows for `max_fuel_price` off and `rescale.fuel` off.
- `ts.forced.peak_net_load` off: Q5 5.48% F (C), 5.13% F (X), Q14 X 0.131 F; all forced off: Q5 9.21% F (C), 8.52% F (X). `peak_load` off: C metrics move by tenths of a percent (Q1 0.39%, Q10 2.16 pp) but X Q14 0.129 F; `min_vre` off: Q1 0.47%, X Q2 1.14%, X Q14 0.115 F (C Q14 is the spurious 2.0). Every forced rule that can act on RTS earns its place on a judged metric; `max_fuel_price` is not measurable (constant fuel).
- `ts.rescale.{load, vre}` off: Q1 2.96% / 3.41% F; both: Q1 6.20% F, Q4 6.40% F. Strongly valuable.
- `ts.zone_weighting = equal`: improves Q4, Q7, Q9 bias, worsens Q1 (0.96%), Q10 (3.03 pp), Q14 (0.087): mixed; keep `energy`.
- `storage.inter_period`: on RTS no metric moves (the only unit is unflagged); `all` costs +1.2 k rows / +2.7 k nnz at C12 and +4.9 k rows / +10.8 k nnz at X12 over `flagged` (LDES candidates), 1.5x solve time (2.1x vs `off`) on X12, for zero measured gain (Z +3,995 USD). The T5 toys show the feature is needed when long-duration storage exists.

## 18. Run fingerprints and links
Local fingerprints (SHA-256, first 16): R0 0ed8a20982ee4f7a, C12 64619ed330659d03, X12 26d02dac664a9794, X0 0d06d2a041292768, R0c c38a042d00840962, FY12 39543d017d2a635f, FY16 6004b5cf6b2c22a4, RS 52559cd13055d115 (full values in `reports/gate-5-data/sweep/run_*.json` and `ci_vs_local.md`). CI run 46284648516 (above). The local code commit recorded in `run.json` is `e5087b3` (this item's claim commit).

## 19. Changes made by this item
- `tests/test_gate5_comparison.py`: `xf5` now sets `condition=not RUNS_DIR` on the strict xfail (marker off when the run folders exist, as the module docstring prescribes; no assertion changed, `scripts/check_markers.py` passes). Without `CAPEX_GATE5_RUNS`: 19 passed + 24 xfailed (unchanged). With the folders and `CAPEX_GATE5_NSTAR=12`: 43 passed.
- New: `reports/gate-5-evidence.md`, `reports/gate-5-data/`, `reports/gate-5-figs/`; ledger rows in `reports/complexity-ledger.md`. The scripts in `reports/gate-5-data/verifier-scripts/` are the ones that produced the tables (they take the run directory as an argument but still hard-code the session scratchpad path in places).
- Not done (parent / owner): `GATE5_NSTAR` in `ci.yml` and the `n_star` default in `gate5-fullyear.yml` still say 16 (DECISIONS 71 says G5-8 replaces them; they are code/workflow files I did not edit); performance-ledger rows; `PLAN.md`, session log, dashboard.

## Needs owner
1. **Adopt n_periods = 12 as the default (replacing the provisional 16)?** Rule output: smallest n passing every judged Q on both C and X; 16 fails Q14 on X (0.1199 > 0.10); runner-up 24. If yes, `GATE5_NSTAR` (ci.yml) and the `n_star` default (workflow) change from 16 to 12 in a builder/PM step. Recommendation: **yes**.
2. **Accept Gate 5 with Q3 and Q15 recorded as vacuous, and open a follow-up item to redesign `rts_gmlc_x` so that candidates are built?** (X0 builds nothing; x 1.3 more load builds only 1,211 MW of CT in one zone; a useful case needs retirements, a capacity or reserve requirement, or a carbon price, i.e. an owner choice of premise; Q2/Q3/Q15 and the LDES ablation would then be re-run, about 1 h of Actions.) Recommendation: **yes** (accept now; redesign before Gate 7/10 rely on expansion accuracy).
3. **Keep n\* = 12 although Q11/Q12 (storage) would fail it if the 0.1% floor did not exclude the only RTS storage (alternative n\* = 24)?** Recommendation: **yes** (the frozen rule applies the floor; the storage is 50 MW; revisit when Gate 7+ adds meaningful storage).
4. **Authorise a builder item to fix the `_wcorr` constant-series guard in `src/capex/ts/fit.py` (spurious `corr_max_abs` = 2.0) and re-run C48?** Recommendation: **yes** (no effect on n\*).
5. **Replace the T6i capex-side test fixture/guard?** The guard `0 < onpeak_mismatch_share < 1` cannot be met on `T6_calendar` for n = 1..6 (share is 0 each time; a weekday-shaped medoid for weekend blocks never gives off-peak representative hours for real on-peak hours, by the definition). Option: new fixture where a weekend-containing medoid represents weekday blocks, hand count verified by the verifier. Recommendation: **yes** (verifier item in Gate 6 prep; keep the strict xfail until then, no assertion weakened).
6. **Close HR-S as a report with the secant heat-rate rule unchanged (DECISIONS 57)?** Recommendation: **yes** (full-load average does not close G1; it removes the CT-below-CC artefact and raises coal setting).

## Addendum G5-8b (2026-11-30, verifier, Sonnet) — T6i fixture and `_wcorr` test
- **T6i now passes; strict xfail removed.** Root cause: the T6_calendar +0.02 %/day load trend made the n=2 weekend medoid a Sunday-start block, whose weekday positions match every block it represents, so the on-peak mismatch share was 0.0 for every n. Fix: trend removed in `scripts/make_t6_cases.py` (calendar kind only); fixture regenerated (`load.csv`, `case.yaml` sha256, `README.md`, values still `assumed`). Medoid tie rule §7.1.4(3) "earliest block" then gives reps Wed 2020-01-01 and Sat 2020-01-04.
- Hand count (spec tie rule + 2020 calendar): 17 Sun-start blocks × 16 Monday on-peak hours = 272 mismatches of 262 × 16 = 4192 on-peak hours → share = 17/262 = 0.0649; test asserts rep dates and the exact share, plus 0 < share < 1. n = 2 unchanged.
- New `tests/test_gate5_wcorr.py` (11 tests, from §7.1.8 Pearson): constant and near-constant series (rel. std ≤ 1e-12) → corr not reported (NaN), never 2.0; |corr| ≤ 1 and matches numpy on normal series. Discriminates: 3 cases fail with the old `var > 0` guard.
- Suite: **1016 passed, 6 skipped, 31 xfailed** (was 1004/6/32). Remaining xfails: Gate 4 UC-gap set (6), S2b (1), the rest as before; T6i no longer among them. This supersedes the T6i lines in Tests, the tally note, §T6i row and Needs-owner item 5 above.
