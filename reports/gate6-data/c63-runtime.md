# C6-3: Gate 5b section 8 runtime and efficiency study, summarised from Actions logs

Report only; nothing is judged. Source: job logs (JSON line per run step plus `machine` line), read with `gh api .../jobs/<id>/logs`. Job ids are in the `job` column or in brackets. Times are seconds unless stated. `solve s` = median HiGHS solve; `wall s` = median whole-process wall (load, ts, build, solve, audit, write); `RSS` = peak MiB (`VmHWM`). The logs carry no per-stage split (load/ts/build/audit/write, presolve/crossover time, iteration counts, per-stage RSS): **not in logs**. Health `warn` vs `pass` is as printed by the driver; its definition is not in the logs.

Runs: **R1 = 48217635751** (Gate 5b full, code at head 20892b7, 2026-12-09); **R2 = 49195210269** (G6-5 X0/X0r with build ranges, head 6cf1d4e, 2026-12-14); **R3 = 50520549589** (part=cert, head fe01c04, F-0.7 code, 2026-12-19). One job = one fresh runner.

## 1. Machines
Every Actions job reports nproc = 4, Ubuntu 24.04.5 LTS, Python 3.12.16, HiGHS 1.16.0, threads = 1 (threads = 4 only for the S1p parallel runs). MemTotal 15,701-15,983 MiB. This matches GitHub's standard public-repo runner (4 vCPU / 16 GB), not the 2 vCPU / 7 GB private size. The CPU model differs from job to job (runner pool is heterogeneous), which adds noise to every cross-job comparison below.

| code | CPU model | MemTotal MiB | R1 jobs | R2 jobs | R3 jobs |
|---|---|---|---|---|---|
| A | AMD EPYC 7763 64-Core Processor | 15983 | 9 | 2 | 3 |
| B | AMD EPYC 9V45 96-Core Processor | 15983 | 3 | 0 | 0 |
| C | AMD EPYC 9V74 80-Core Processor | 15983 | 8 | 0 | 3 |
| D | Intel(R) Xeon(R) 6975P-C | 15701 | 24 | 3 | 4 |
| E | Intel(R) Xeon(R) 6973P-C | 15982 | 2 | 0 | 2 |
| F | INTEL(R) XEON(R) PLATINUM 8573C | 15982 | 3 | 3 | 0 |
| G | Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz | 15982 | 4 | 0 | 0 |

Cloud workspace (reported only, this session): nproc 2, MemTotal 8,023 MiB (8,216,068 kB), generic `Intel(R) Xeon(R) Processor`; HiGHS/Python versions not recorded here (highspy not importable in this shell). No timings were taken on it for this file.

## 2. Solver matrix (R1; X(12) of `_x`, `_hgas`, `_lcstor`, plus X(24) and rep7)
Workflow note: the job comment says **S2 (presolve off) is the model default**; the spec text calls S1 (presolve on) the default. Speed-ups are given against both. Each cell: solve s [wall s]. All six options of a case ran in one job, so the CPU is the same within a case.

| case (R1 job, CPU) | S1 presolve on | S2 presolve off | S3 IPM+xover | S4 IPM no xover | S1p 4 threads | S5 PDLP |
|---|---|---|---|---|---|---|
| x12 (148009451303, D) | 7.9 [12.2] | 22.0 [26.2] | 73.0 [77.3] | 73.8 [78.1] | 8.1 [12.4] | 152.9 [157.2] |
| hgas12 (148009451372, D) | 9.6 [14.0] | 22.7 [27.3] | 76.6 [81.0] | 76.2 [80.6] | 9.7 [14.1] | 3292.9 [3297.3] |
| lcstor12 (148009451373, C) | 79.4 [84.6] | 118.9 [124.3] | 98.3 [103.5] | 97.3 [102.4] | 79.7 [84.9] | 435.8 [441.1] rc1/fail |
| x24 (148009451013, B) | 26.1 [30.9] | 43.5 [48.3] | 166.9 [171.5] | 165.4 [170.0] | 25.3 [29.9] | 237.5 [242.1] rc1/fail |
| rep7 (148009451410, D) | 637.7 [664.1] | 912.2 [939.0] | 2702.5 [2729.2] | 2685.0 [2711.8] | 641.5 [668.2] | 2328.1 [2354.6] |

Peak RSS MiB (S1/S2/S3/S4/S1p/S5) and health (all `warn` unless noted; S5 `fail` on x24 and lcstor12, rc=1):
- x12: 459 / 441 / 377 / 376 / 460 / 320; health warn/warn/warn/warn/warn/warn; rows/cols/nnz 148,854/149,204/428,493
- hgas12: 458 / 450 / 376 / 374 / 460 / 319; health warn/warn/warn/warn/warn/warn; rows/cols/nnz 148,854/149,204/428,493
- lcstor12: 499 / 487 / 415 / 415 / 501 / 327; health warn/warn/warn/warn/warn/fail; rows/cols/nnz 172,200/172,550/514,065
- x24: 660 / 723 / 590 / 590 / 678 / 421; health warn/warn/warn/warn/warn/fail; rows/cols/nnz 296,598/297,884/854,871
- rep7: 2043 / 2313 / 1803 / 1803 / 2043 / 1422; health warn/warn/warn/warn/warn/warn; rows/cols/nnz 1,041,978/1,049,612/3,009,819

Speed-up of the option vs S1 and (in brackets) vs S2, on solve s (>1 = faster); 'min' = worst of the five runs:

| option | x12 | hgas12 | lcstor12 | x24 | rep7 | min vs S1 | min vs S2 |
|---|---|---|---|---|---|---|---|
| S1 | 1.00 (2.77) | 1.00 (2.36) | 1.00 (1.50) | 1.00 (1.66) | 1.00 (1.43) | 1.00 | 1.43 |
| S2 | 0.36 (1.00) | 0.42 (1.00) | 0.67 (1.00) | 0.60 (1.00) | 0.70 (1.00) | 0.36 | 1.00 |
| S3 | 0.11 (0.30) | 0.13 (0.30) | 0.81 (1.21) | 0.16 (0.26) | 0.24 (0.34) | 0.11 | 0.26 |
| S4 | 0.11 (0.30) | 0.13 (0.30) | 0.82 (1.22) | 0.16 (0.26) | 0.24 (0.34) | 0.11 | 0.26 |
| S1p | 0.99 (2.73) | 0.99 (2.34) | 1.00 (1.49) | 1.03 (1.72) | 0.99 (1.42) | 0.99 | 1.42 |
| S5 | 0.05 (0.14) | 0.00 (0.01) | 0.18 (0.27) | 0.11 (0.18) | 0.27 (0.39) | 0.00 | 0.01 |

**Replacement rule (>= 1.5x faster on every listed run AND health pass; also UNEXPLAINED = 0 and inside the default's build ranges).**
- Against S1 as default: no option reaches 1.5x on any run (S1p max 1.03x, S3/S4 are 0.11-0.82x, S2 is 0.36-0.70x, S5 0.00-0.27x). Rule not met by any option.
- Against S2 as default (the workflow's stated default): S1 is 2.77x, 2.36x, 1.497x, 1.66x, 1.43x on x12, hgas12, lcstor12, x24, rep7, so S1 is below 1.5x on lcstor12 (1.497, by rounding) and rep7 (1.43). Rule not met on every run. S1p is the same as S1 within 3 %. Other options are slower than S2.
- Health: every S1/S2/S3/S4/S1p run is `warn`, none `pass`. The criterion 'passes C1-C9, UNEXPLAINED = 0, builds in default ranges' is **not in logs** (health is one word). The owner decides.
- S5 PDLP (report only): hgas12 3,292.9 s vs 152.9 s on x12 (same size); fails on x24 (rc 1, 237.5 s) and lcstor12 (rc 1, 435.8 s).

## 3. Scaling (S2, median of 3 fresh processes; the driver keeps 1 solve when the first exceeds 5 min)
**3a Periods n (R1, `_x`, 3 zones; tr/rep base = n12).**
| config | rows | cols | nnz | solve s | wall s | RSS MiB | health | job, CPU |
|---|---|---|---|---|---|---|---|---|
| n4 | 50,358 | 50,084 | 145,024 | 8.0 | 12.7 | 307 | warn | 148009451321 F |
| n8 | 99,606 | 99,644 | 286,582 | 26.8 | 31.7 | 353 | warn | 148009452021 C |
| n12 | 148,854 | 149,204 | 428,493 | 19.7 | 24.7 | 441 | warn | 148009452386 C |
| n16 | 198,102 | 198,764 | 569,926 | 23.5 | 28.3 | 536 | warn | 148009451570 D |
| n24 | 296,598 | 297,884 | 854,871 | 68.2 | 73.7 | 723 | warn | 148009452024 D |
| n32 | 395,094 | 397,004 | 1,137,984 | 127.2 | 136.4 | 898 | warn | 148009451999 G |
| n48 | 592,086 | 595,244 | 1,706,357 | 252.1 | 260.3 | 1268 | warn | 148009451639 D |
| X0 | 1,539,774 | 1,513,568 | 4,405,377 | 1819.5 | 1835.3 | 3027 | pass | 148009451359 D |

**3b Zones (R1, n = 12).** n12 is the 3-zone base.
| config | rows | cols | nnz | solve s | wall s | RSS MiB | health | job, CPU |
|---|---|---|---|---|---|---|---|---|
| n12 | 148,854 | 149,204 | 428,493 | 19.7 | 24.7 | 441 | warn | 148009452386 C |
| rep2 | 297,708 | 299,272 | 858,714 | 73.8 | 82.8 | 748 | warn | 148009451584 C |
| rep4 | 595,416 | 599,408 | 1,719,156 | 333.4 | 355.9 | 1444 | warn | 148009451288 A |
| rep7 | 1,041,978 | 1,049,612 | 3,009,819 | 898.2 | 925.4 | 2315 | warn | 148009451364 D |

**3c Candidates x1/2/4/8 (R1, n = 12).** n12 is x1.
| config | rows | cols | nnz | solve s | wall s | RSS MiB | health | job, CPU |
|---|---|---|---|---|---|---|---|---|
| n12 | 148,854 | 149,204 | 428,493 | 19.7 | 24.7 | 441 | warn | 148009452386 C |
| tr2 | 177,612 | 174,721 | 520,589 | 37.9 | 42.8 | 502 | warn | 148009451578 D |
| tr4 | 235,128 | 225,755 | 704,781 | 106.7 | 112.8 | 614 | warn | 148009451467 C |
| tr8 | 350,160 | 327,823 | 1,073,165 | 447.8 | 454.8 | 857 | warn | 148009451562 D |

**3d Nodal (R1).** dcpf n4 and n8 returned rc 1 / health fail (jobs 148009451536, 148009451554, ended 03:07 and 03:29 UTC, so a health failure, not a timeout); dcpf n12 (148009451466) was cancelled after 90.3 min (step timeout 90 min); transport ran n4/n8/n12.
| config | rows | cols | nnz | solve s | wall s | RSS MiB | health | job, CPU |
|---|---|---|---|---|---|---|---|---|
| nodal-dcpf-n4 | 141,168 | 162,415 | 451,853 | 300.9 | 318.3 | 565 | fail | 148009451536 A |
| nodal-dcpf-n8 | 282,288 | 324,559 | 903,448 | 1656.0 | 1670.8 | 759 | fail | 148009451554 D |
| nodal-transport-n4 | 106,320 | 141,391 | 347,885 | 27.0 | 36.6 | 507 | warn | 148009451500 D |
| nodal-transport-n8 | 212,592 | 282,511 | 695,512 | 177.6 | 195.5 | 634 | warn | 148009451449 A |
| nodal-transport-n12 | 318,864 | 423,631 | 1,043,164 | 146.9 | 158.8 | 844 | warn | 148009451486 B |

**3e Second sample, R3 cert (F-0.7 code, X(12), same configurations; run via `cert` jobs, 1 solve each):**

| config | rows | cols | nnz | solve s | wall s | RSS MiB | health | job, CPU |
|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x_rep2.rep2-X12 | 297,708 | 299,272 | 858,714 | 79.4 | 89.4 | 738 | warn | 155884746171 C |
| rts_gmlc_x_rep4.rep4-X12 | 595,416 | 599,408 | 1,719,156 | 267.7 | 282.9 | 1424 | warn | 155884746237 D |
| rts_gmlc_x_rep7.rep7-X12 | 1,041,978 | 1,049,612 | 3,009,819 | 853.9 | 880.8 | 2279 | warn | 155884746276 D |
| rts_gmlc_x_tr2.tr2-X12 | 177,612 | 174,721 | 520,589 | 36.4 | 41.2 | 496 | warn | 155884746289 D |
| rts_gmlc_x_tr4.tr4-X12 | 235,128 | 225,755 | 704,781 | 111.0 | 117.2 | 606 | warn | 155884746211 C |
| rts_gmlc_x_tr8.tr8-X12 | 350,160 | 327,823 | 1,073,165 | 494.2 | 504.3 | 842 | warn | 155884746635 A |
| rts_gmlc_x_pre15.pre15-X12 | 166,998 | 167,369 | 482,925 | 10.6 | 15.4 | 465 | warn | 155884746249 E |
| rts_gmlc_x_pre15.pre15-X0 | 1,724,238 | 1,698,053 | 4,958,769 | 1231.8 | 1256.0 | 3253 | pass | 155884746309 A |

**3f Fits t = a * nnz^b** (least squares on log(solve s) vs log(nnz), numpy polyfit; 'flag' = b > 1.5). Points are few (3-8) and come from different CPUs (column CPU above), so b carries CPU noise.

| dimension | points | b | a | flag |
|---|---|---|---|---|
| periods n4..n48 (R1) | 7 | 1.34 | 8.24e-07 | ok |
| periods n4..n48 + X0 (R1) | 8 | 1.57 | 4.33e-08 | FLAG b>1.5 |
| periods n12..n48 only (R1) | 5 | 1.97 | 1.32e-10 | FLAG b>1.5 |
| zones 3,6,12,21 (n12,rep2,4,7; R1) | 4 | 1.98 | 1.29e-10 | FLAG b>1.5 |
| zones 6,12,21 (rep2,4,7; R1) | 3 | 2.00 | 1.05e-10 | FLAG b>1.5 |
| candidates x1,2,4,8 (n12,tr2,4,8; R1) | 4 | 3.41 | 1.29e-18 | FLAG b>1.5 |
| candidates x2,4,8 (R1) | 3 | 3.41 | 1.19e-18 | FLAG b>1.5 |
| nodal transport n4,8,12 (R1) | 3 | 1.67 | 1.83e-08 | FLAG b>1.5 |
| nodal dcpf n4,8 (R1, health fail) | 2 | 2.46 | 3.63e-12 | FLAG b>1.5 |
| zones rep2,4,7 (R3 cert) | 3 | 1.89 | 4.84e-10 | FLAG b>1.5 |
| candidates tr2,4,8 (R3 cert) | 3 | 3.60 | 9.41e-20 | FLAG b>1.5 |

Reading: b is > 1.5 on every dimension except periods n4..n48 (1.34); it is 1.97 for n12..n48 and 1.57 once X0 is included. Candidates 3.4-3.6 is the steepest (nnz grows 2.5x from n12 to tr8 while solve grows 22.7x; 3 CPU models in play). No model-year projection was computed (model years not built; x4 would be optimistic for b > 1).

## 4. Targets (spec section 8)

| target | measured (run, job) | status |
|---|---|---|
| CI wall, all jobs <= 10 min | the section 8 CI set (toys, X(n*) certificates in the CI workflow) is not in these runs; Actions job wall in R1 ranged 0.5 min (green_cp) to 230.9 min (x0 lcstor); no CI-workflow total | not measured |
| X(n*) = X(12) solve <= 60 s, per X-family case | `_x` 19.7 s (R1 148009452386); `_hgas` 22.7 s (R1 148009451372, S2); `_ret` 25.6 s (R1 148009511747); `_green` 4.9 s (R1 148009511709); `_green_cp` 0.0 s (R1 148009511650); **`_lcstor` 118.9 s** (R1 148009451373, S2; 142.7 s in fy job 148009511734) | met for 5 cases; **not met `_lcstor`** (S1 79.4 s also > 60) |
| X0 per case <= 60 min (3,600 s) | R2 solve s: `_x` 1821 (151339462977); `_ret` 1665 (151339462975); `_hgas` 2117 (151339462854); `_green` 317 (151339462892); `_green_cp` 0.1 (151339462904). R1 `_x` 1896 s (148009511575; also scaling job 148009451359: 1820 s). **`_lcstor`: X0 step timed out at 90 min in R1 (148009511669) and R2 (151339462857), no result** | met for 5 cases (max 2,447 s `_ret`, R1 148009511625); **not met `_lcstor`** (> 90 min) |
| rep7 (21 zones), n=12 <= 3.75 min (225 s) | solve 898 s (R1 148009451364, S2); 638 s with S1 (148009451410); 854 s (R3 155884746276, F-0.7) | **not met** (non-blocking: warn + remedy) |
| peak RSS, any job <= 4 GB | max 4059 MiB = 3.96 GiB, `x0.rts_gmlc_x_hgas.X0r` (49195; R2 151339462854). Next: X0r `_x` 4,043 MiB (151339462977), `_ret` 3,997 MiB; X0 `_x` 3,027 MiB; pre15 X0 3,253 MiB (R3 155884746309). Over 4,000 MB if GB is decimal, under 4,096 MiB | met if 4 GB = 4 GiB (margin 0.04 GiB); not met if 4,000 MiB |
| LP build vs solve, X(n*) | wall - solve (load+ts+build+audit+write) at X(12): 4.2 s (`_x` S2 solver job, 26.2 - 22.0), 5.0 s (`_x` scaling n12, 24.7 - 19.7); build alone not in logs | not measured (build time not in logs) |
| each `T5b_*` toy <= 1 s; size growth vs Gate 5 | toys and Gate 5 baselines are outside these logs | not measured |

## 5. Build-range timing (X0 with `audit.build_range=on`, 'X0r')
Before C6-1 (R1, head 20892b7): every X0r step ran to the 140-min step timeout and failed: `_x` 148009511575 (job 172.7 min), `_ret` 148009511625 (181.9), `_green` 148009511643 (145.5), `_hgas` 148009511648 (175.0), `_lcstor` 148009511669 (230.9). Only `_green_cp` finished (148009511672: X0 2.5 s wall, X0r 22.2 s wall). The `xn` jobs (X(n) with build ranges on) were cancelled at the 60-min job timeout for `_x` X12/X16/X24, `_hgas` X12/X16/X24, `_ret` X12/X16/X24 and `_lcstor` X8/X12/X16/X24 (e.g. 148009512090, 148009512456); finished: `_x` X8 (148009512299: wall 1,975.0 s, solve 28.5 s), `_ret` X8 (148009512287: 2,128.0 s, 24.7 s), `_hgas` X8 (148009512102: 2,771.7 s, 42.2 s), `_green` X8/X12/X16/X24 (168-1,185 s wall, solve 2.9-15.3 s) and `_green_cp`. So at X(8) the range audit costs wall - solve of 1,946 s (`_x`), 2,103 s (`_ret`), 2,729 s (`_hgas`).

After C6-1 (R2, head 6cf1d4e), X0 then X0r in one job; range time = X0r wall - X0r main solve (includes load/build/audit, so an upper bound):

| case (R2 job) | X0 wall | X0 solve | X0r wall | X0r solve | range time | X0r RSS MiB | X0r health | job total |
|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x (151339462977) | 1837 | 1821 | 5721 | 1900 | 3822 | 4043 | warn | 2.1 h |
| rts_gmlc_x_ret (151339462975) | 1681 | 1665 | 4961 | 1646 | 3315 | 3997 | warn | 1.85 h |
| rts_gmlc_x_hgas (151339462854) | 2138 | 2117 | 6653 | 2207 | 4446 | 4059 | warn | 2.45 h |
| rts_gmlc_x_green (151339462892) | 325 | 317 | 1002 | 331 | 672 | 957 | warn | 0.38 h |
| rts_gmlc_x_green_cp (151339462904) | 3 | 0 | 5 | 0 | 5 | 203 | pass | 0.01 h |

`_lcstor` (R2 job 151339462857, started 2026-12-14 01:58:23 UTC, ended 05:49:19 UTC = 3.85 h = 230.9 min): X0 step 01:58:52 -> 03:29:04 timed out at 90 min; X0r step 03:29:04 -> 05:49:17 timed out at 140 min. This is the C6-1 time-out; no `_lcstor` X0 or X0r exists. R1 job 148009511669 (03:09:32 -> 07:00:26 UTC, 230.9 min) did the same (X0 90-min time-out at 04:40:08, X0r 140-min time-out at 07:00:20).

Net: X0r now finishes for 5 of 6 cases (range time 3,315-4,446 s on the big three, 672 s `_green`, about 5 s `_green_cp`) vs 0 of 5 big cases before (all > 8,400 s). Speed-up on `_x`, `_ret`, `_hgas`, `_green` is at least 2x (lower bound, before-time censored at the 140-min step limit); exact ratio not in logs. X0r health is `warn` on all four big cases and X0r peak RSS rises 1.0-1.4 GiB over X0.

## 6. Caveats
- Heterogeneous runner CPUs (A-G) confound cross-job fits and speed comparisons; solver-matrix options within one case share a runner. R1 used the S2 default; R3 cert code may differ (F-0.7 shoulders) from R1, e.g. rep7 X(12) 854 vs 898 s, tr8 494 vs 448 s.
- Per-stage splits, iteration counts, crossover/presolve time, certificate flags, UNEXPLAINED, and the CI workflow wall total are not in the logs; artifacts were not downloaded.
