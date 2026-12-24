# G7 C7-2 judge addendum (prep P33)

Post-merge check per DECISIONS 120(5). Source: Actions run 51566029986 (`gate7-g710b`, branch `gate-7`,
head `4abd2dd`, concluded success), judge job 159457776323 and `y6_ipm` job 159372772817. Every number below is
copied from those two job logs unless marked "derived". Case `pjm_scale_synth` (data `assumed`), status of
every run `finished=True`, health "all pass".

## Runs (judge log, "C7-2 runs")

| job | N_y | rows | cols | nnz | solve s | peak RSS GiB | health |
|---|---|---|---|---|---|---|---|
| y1_ipm | 1 | 207,401 | 237,452 | 669,257 | 132.9 | 0.46 | pass |
| y1_ipm_nopresolve | 1 | 207,401 | 237,452 | 669,257 | 181.3 | 0.43 | pass |
| y1_simplex | 1 | 207,401 | 237,452 | 669,257 | 428.9 | 0.55 | pass |
| y2_ipm | 2 | 415,002 | 475,104 | 1,246,854 | 714.3 | 0.75 | pass |
| y2_ipm_nopresolve | 2 | 415,002 | 475,104 | 1,246,854 | 1,165.0 | 0.73 | pass |
| y2_simplex | 2 | 415,002 | 475,104 | 1,246,854 | 1,025.8 | 0.93 | pass |
| y4_ipm | 4 | 830,004 | 950,208 | 2,494,068 | 3,039.9 | 1.25 | pass |
| y6_ipm | 6 | 1,245,006 | 1,425,312 | 3,741,522 | 9,402.7 | 1.79 | pass |

N_y = 6 detail (`y6_ipm` job log): status Optimal, exit 0, solve 9,402.70 s (156.7 min, derived), wall 9,439.3 s
(`time`: 2:37:19), IPM 122 iterations + 192,622 crossover, Z = 483,891,394,110.87; peak RSS 1,829.84 MB =
1,873,752 kB (`time` maximum resident set and sampled VmHWM agree) = 1.79 GiB; health table 28 rows, 28 pass,
0 warn/fail.

## Judge verdict lines (verbatim)

```
C7-2 health N_y=1: PASS (all pass)
C7-2 health N_y=2: PASS (all pass)
C7-2 nnz fit b over {1,2,4,6}: 0.9634 -> PASS (limit [0.95, 1.1]); over {2,4,6} (reported): 1.0002
C7-2 N_y=4 solve <= 30 min: FAIL (solve 50.7 min)
C7-2 peak RSS <= 5.0 GiB (IPM, N_y 1,2,4): PASS (max 1.25 GiB, warn > 4.0)
C7-2 N_y=6 (reported): finished=True, solve s=9402.703502996, peak GiB=1.79, health=pass
```

Independent refit of log(nnz) on log(N_y) from the table (derived, verifier): 0.96336 over {1,2,4,6}, 1.00023
over {2,4,6}. Matches the judge.

## Verdict against DECISIONS 120(5)

| check | limit | value | result |
|---|---|---|---|
| b over {1,2,4,6} | [0.95, 1.10] | 0.9634 | PASS |
| b over {2,4,6} | reported | 1.0002 | - |
| N_y = 6 health | pass | pass (28/28) | PASS |
| N_y = 6 peak RSS | reported (5.0 GiB target) | 1.79 GiB | within target |
| N_y = 4 solve <= 30 min | 30 min | 50.7 min | FAIL (already waived for Gate 7 and carried as F7-R-1, DECISIONS 120(2)) |

**P33 post-merge check: PASS.** **Gate 8 finding: no** (no new finding from this judge). The only FAIL line is
the N_y = 4 30-minute bar, which the owner already waived for Gate 7 and made a Gate 8 criterion (F7-R-1); it is
not changed by this result and is not passed either.

## Notes for the Gate 8 reader (not findings)

- b = 0.9634 clears the lower limit by 0.013. The margin is thin because nnz from N_y = 1 to 2 grows 1.863x
  (derived), below 2; from 2 to 4 it is 2.0003x and from 4 to 6 1.5002x (derived), i.e. linear once N_y >= 2.
- Solve time is far from linear: 132.9 / 714.3 / 3,039.9 / 9,402.7 s for IPM presolve-on at N_y = 1/2/4/6, a
  fitted exponent of about 2.3 (derived, verifier; not a judged quantity). N_y = 6 took 157 min of a 340 min
  job time-out. Relevant to F7-R-1.
- The judge's peak-RSS criterion line covers N_y = 1, 2, 4 only; N_y = 6 (1.79 GiB) is reported, not judged.
- The judge ran on `gate-7` head `4abd2dd`; the merge CI cited in DECISIONS 120(5) was on `6fc0229`.
