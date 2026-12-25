# G8-8 part A: C8-1 foresight judge (gate-8.md sections 2, 5, 8; formulation 7.0.11)

Runs found: ['c81.synth.myopic', 'c81.synth.rolling2']

## 1. Verdict per run

| run | verdict | checks | failed |
|---|---|---|---|
| c81.synth.myopic | PASS | 8 | - |
| c81.synth.rolling2 | PASS | 8 | - |

## 2. Every check

| run | check | verdict | detail |
|---|---|---|---|
| c81.synth.myopic | J1 finished, health | PASS | exit 0, status Optimal, valid True, health pass; fail rows 0; warn none; levels 5 |
| c81.synth.myopic | J3 C1-C9, L1 | PASS | 45 build rows over 5 level(s), not pass: 0; build.linear values ['0.0'] |
| c81.synth.myopic | J10 memory | PASS | peak RSS 0.92 GiB (limit 5.0, warn 4.0) |
| c81.synth.myopic | J2 UNEXPLAINED = 0 | PASS | health row only (slim timing run): UNEXPLAINED zone-hours; worst year 2025; per year 2025: 0; worst window w01 |
| c81.synth.myopic | J4 g1 my.chain | PASS | health skipped: (i) fixed columns: ok; (ii) free columns: ok; (iii) window objective rel 2.52e-15; (iv) skipped: my.regret = off; own (i) PASS, (ii) PASS, (iii) Z_chain own vs run.json rel 0.0e+00; (iv) not solved (my.regret off) |
| c81.synth.myopic | J5 g2 my.regret_sign | PASS | status skipped (must be skipped, never pass) |
| c81.synth.myopic | J6 g3 fingerprints | PASS | health pass; 4 window fingerprints, 4 distinct, J* = 4, window folders 4 |
| c81.synth.myopic | J7 my.window_feasible | PASS | 4 window(s) prechecked, MW UCAP deficit |
| c81.synth.rolling2 | J1 finished, health | PASS | exit 0, status Optimal, valid True, health pass; fail rows 0; warn none; levels 4 |
| c81.synth.rolling2 | J3 C1-C9, L1 | PASS | 36 build rows over 4 level(s), not pass: 0; build.linear values ['0.0'] |
| c81.synth.rolling2 | J10 memory | PASS | peak RSS 1.26 GiB (limit 5.0, warn 4.0) |
| c81.synth.rolling2 | J2 UNEXPLAINED = 0 | PASS | health row only (slim timing run): UNEXPLAINED zone-hours; worst year 2025; per year 2025: 0, 2030: 0; worst window w01 |
| c81.synth.rolling2 | J4 g1 my.chain | PASS | health skipped: (i) fixed columns: ok; (ii) free columns: ok; (iii) window objective rel 1.75e-15; (iv) skipped: my.regret = off; own (i) PASS, (ii) PASS, (iii) Z_chain own vs run.json rel 2.1e-16; (iv) not solved (my.regret off) |
| c81.synth.rolling2 | J5 g2 my.regret_sign | PASS | status skipped (must be skipped, never pass) |
| c81.synth.rolling2 | J6 g3 fingerprints | PASS | health pass; 3 window fingerprints, 3 distinct, J* = 3, window folders 3 |
| c81.synth.rolling2 | J7 my.window_feasible | PASS | 3 window(s) prechecked, MW UCAP deficit |

## 4. Solve time per window and total

| run | window | years | rows | cols | nnz | solve_s | build_s | audit_s | iter |
|---|---|---|---|---|---|---|---|---|---|
| c81.synth.myopic | w01 | 2025 | 207501 | 237552 | 623377 | 176.39 | 0.09 | 2.94 | {"simplex":0,"ipm":95,"crossover":35150} |
| c81.synth.myopic | w02 | 2030 | 207501 | 237652 | 623477 | 131.42 | 0.05 | 2.98 | {"simplex":0,"ipm":77,"crossover":36211} |
| c81.synth.myopic | w03 | 2035 | 207501 | 237752 | 623577 | 128.35 | 0.05 | 2.93 | {"simplex":0,"ipm":78,"crossover":27701} |
| c81.synth.myopic | w04 | 2040 | 207501 | 237812 | 623637 | 135.19 | 0.05 | 2.97 | {"simplex":0,"ipm":88,"crossover":29874} |
| c81.synth.myopic | total |  | 207501 | 237812 | 623637 | 571.35 | 0.22 | 11.83 | wall 613 s; peak RSS 943 MB; run solve_time_s 571.3491785749998; cpu AMD EPYC 7763 64-Core Processor; options {"solver":"ipm","simplex_strategy":1,"presolve":"on","run_crossover":"on","parallel":"off","threads":1,"random_seed":0,"primal_feasibility_tolerance":1e-09,"dual_feasibility_tolerance":1e-09} |
| c81.synth.rolling2 | w01 | 2025 2030 | 415002 | 475104 | 1246854 | 950.35 | 0.17 | 5.00 | {"simplex":0,"ipm":106,"crossover":70823} |
| c81.synth.rolling2 | w02 | 2030 2035 | 415002 | 475204 | 1247054 | 955.28 | 0.13 | 5.05 | {"simplex":0,"ipm":109,"crossover":58874} |
| c81.synth.rolling2 | w03 | 2035 2040 | 415002 | 475304 | 1247214 | 991.94 | 0.13 | 5.12 | {"simplex":0,"ipm":102,"crossover":59423} |
| c81.synth.rolling2 | total |  | 415002 | 475304 | 1247214 | 2,897.56 | 0.43 | 15.16 | wall 2949 s; peak RSS 1294 MB; run solve_time_s 2897.562942689; cpu Intel(R) Xeon(R) Platinum 8370C CPU @ 2.80GHz; options {"solver":"ipm","simplex_strategy":1,"presolve":"on","run_crossover":"on","parallel":"off","threads":1,"random_seed":0,"primal_feasibility_tolerance":1e-09,"dual_feasibility_tolerance":1e-09} |

### foresight_chain.csv, c81.synth.myopic

| window | first_year | last_year | years | t_end | eoh | decided_vintages | fixed_vintages | n_fixed_cols | n_free_cols | rows | cols | nnz | z_window_usd | z_chain_term_usd | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2025 | 2025 | 2025 | 2029 | truncate | 2025 |  | 0 | 100 | 207501 | 237552 | 623377 | 9.62622e+10 | 1.22593e+11 | Optimal |
| 2 | 2030 | 2030 | 2030 | 2034 | truncate | 2030 | 2025 | 100 | 100 | 207501 | 237652 | 623477 | 6.66251e+10 | 7.20093e+10 | Optimal |
| 3 | 2035 | 2035 | 2035 | 2039 | truncate | 2035 | 2025;2030 | 200 | 100 | 207501 | 237752 | 623577 | 5.32714e+10 | 5.73081e+10 | Optimal |
| 4 | 2040 | 2040 | 2040 | 2044 | truncate | 2040 | 2025;2030;2035 | 260 | 100 | 207501 | 237812 | 623637 | 4.06262e+10 | 4.06262e+10 | Optimal |

### foresight_chain.csv, c81.synth.rolling2

| window | first_year | last_year | years | t_end | eoh | decided_vintages | fixed_vintages | n_fixed_cols | n_free_cols | rows | cols | nnz | z_window_usd | z_chain_term_usd | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2025 | 2030 | 2025;2030 | 2034 | truncate | 2025 |  | 0 | 200 | 415002 | 475104 | 1246854 | 1.74741e+11 | 1.22593e+11 | Optimal |
| 2 | 2030 | 2035 | 2030;2035 | 2039 | truncate | 2030 | 2025 | 100 | 200 | 415002 | 475204 | 1247054 | 1.2304e+11 | 7.20093e+10 | Optimal |
| 3 | 2035 | 2040 | 2035;2040 | 2044 | truncate | 2035;2040 | 2025;2030 | 200 | 200 | 415002 | 475304 | 1247214 | 9.79309e+10 | 9.79309e+10 | Optimal |

## Overall: PASS (2 of 2 runs pass)
