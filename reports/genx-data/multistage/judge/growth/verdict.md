# G8-9 judge: genx_3zone_ms_growth (growth)

Rules: docs/gates/gate-8.md section 6, docs/benchmarks.md G8 (d). PASS / FAIL = judged row; ok / DIFF = reported row inside / outside the myopic tolerance (a DIFF needs an explanation, it is not a fail); INFO = listed.

| section | mode | PASS | FAIL | ok | DIFF | INFO |
|---|---|---|---|---|---|---|
| A myopic per stage | myopic | 84 | 0 | 5 | 0 | 12 |
| B perfect (bracket judged; stage tables reported) | perfect | 2 | 0 | 92 | 0 | 12 |
| C cross-evaluation | both | 1 | 0 | 0 | 0 | 0 |
| C cross-evaluation | myopic | 4 | 0 | 2 | 0 | 0 |
| C cross-evaluation | perfect | 1 | 0 | 2 | 0 | 0 |
| D diagnostic (reported) | myopic | 0 | 0 | 20 | 0 | 0 |
| P preconditions | myopic | 23 | 0 | 1 | 2 | 0 |
| P preconditions | perfect | 17 | 0 | 1 | 0 | 0 |

**Verdict: PASS** (0 failing judged rows, 2 reported differences)

## Key numbers ($ present value unless noted)
```
case                         genx_3zone_ms_growth
variant                      growth
z_pf                         8.2336481e+10
ddp_lb                       8.2335304e+10
ddp_ub                       8.2342521e+10
ddp_gap                      8.7654385e-05
z_at_genx_ddp                8.2336492e+10
z_at_genx_myopic             8.2729525e+10
z_at_ours_myopic             8.2731078e+10
genx_final_pass_total        8.2336492e+10
regret_ours                  3.9459664e+08
regret_genx                  3.9303316e+08
twin_z_chain                 8.0664349e+10
twin_z_pf                    7.9669672e+10
twin_regret                  9.9467645e+08
twin_z_at_genx_myopic        8.0664021e+10
```

## Failing judged rows

none

## Reported differences (DIFF)

| mode | sec | metric | stage | location | ours | genx | diff | tolerance | status | note |
|---|---|---|---|---|---|---|---|---|---|---|
| myopic | P | builds_outside_our_per_vintage_duration_rows_mwh[x_GenX_myopic in PF case] |  |  |  |  | 153.64667 | 0 | DIFF | me_battery vintage 2041: xE 153.647 MWh with xP 0.000 MW -- GenX bounds duration on a stage's total capacity, ours per vintage (formulation 7.0.3): the point is infeasible in our LP as written; it is evaluated with the per-vintage duration rows left out (no cost effect at fixed builds) |
| myopic | P | builds_outside_our_per_vintage_duration_rows_mwh[x_GenX_myopic in myopic twin] |  |  |  |  | 153.64667 | 0 | DIFF | me_battery vintage 2041: xE 153.647 MWh with xP 0.000 MW -- GenX bounds duration on a stage's total capacity, ours per vintage (formulation 7.0.3): the point is infeasible in our LP as written; it is evaluated with the per-vintage duration rows left out (no cost effect at fixed builds) |

## Objective, bracket, cross-evaluation, prices and preconditions

| mode | sec | metric | stage | location | ours | genx | diff | tolerance | status | note |
|---|---|---|---|---|---|---|---|---|---|---|
| perfect | P | ours_health_fail_count |  |  | 0 | 0 | 0 | 0 | PASS | overall warn |
| perfect | P | genx_commit_is_pin |  |  | 1 | 1 | 0 | 0 | PASS |  |
| perfect | P | genx_can_retire |  |  |  | 0 | 0 | 0 | PASS | matched setting Can_Retire = 0 (conventions.md rows 6-7) |
| perfect | P | genx_convergence_tolerance |  |  |  | 0.0001 | 0 | 0 | PASS | gate: 1e-4 |
| perfect | P | stage_years |  |  |  |  | 0 | 0 | PASS |  |
| perfect | P | omega_vs_DF_x_OPEXMULT | 1 |  | 8.2687905 | 8.2687905 | 0 | 8.2687905e-12 | PASS | DF 1 OPEXMULT 8.26879049508; GenX meta DF 1 |
| perfect | P | genx_dual_multiplier | 1 |  | 8.2687905 | 8.2687905 | 0 | 8.2687905e-12 | PASS | M of price = dual x 1000 / (omega x M) |
| perfect | P | stage_demand_max_abs_diff_mw | 1 | all zones |  |  | 1.8189894e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| perfect | P | omega_vs_DF_x_OPEXMULT | 2 |  | 5.3245031 | 5.3245031 | 8.8817842e-16 | 5.3245031e-12 | PASS | DF 0.64392768203 OPEXMULT 8.26879049508; GenX meta DF 0.64392768203 |
| perfect | P | genx_dual_multiplier | 2 |  | 5.3245031 | 5.3245031 | -8.8817842e-16 | 5.3245031e-12 | PASS | M of price = dual x 1000 / (omega x M) |
| perfect | P | stage_demand_max_abs_diff_mw | 2 | all zones |  |  | 3.6379788e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| perfect | P | omega_vs_DF_x_OPEXMULT | 3 |  | 3.4285949 | 3.4285949 | 8.8817842e-16 | 3.4285949e-12 | PASS | DF 0.414642859685 OPEXMULT 8.26879049508; GenX meta DF 0.414642859685 |
| perfect | P | genx_dual_multiplier | 3 |  | 3.4285949 | 3.4285949 | 4.4408921e-16 | 3.4285949e-12 | PASS | M of price = dual x 1000 / (omega x M) |
| perfect | P | stage_demand_max_abs_diff_mw | 3 | all zones |  |  | 3.6379788e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| perfect | B | ddp_relative_gap |  |  |  | 8.7654385e-05 | 8.7654385e-05 | 0.0001 | PASS | 4 iterations; LB 82335303901.91 UB 82342520952.37 $ |
| perfect | B | z_pf_inside_ddp_bracket_usd |  |  | 8.2336481e+10 | 8.2335304e+10 | 1177104.9 | 0 | PASS | bracket [82335221566.61, 82342603294.89]; position (Z-LB)/(UB-LB) = 0.1631; Z/LB-1 = 1.430e-05, Z/UB-1 = -7.335e-05 |
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | ma | 31.202592 | 31.202592 | 7.1054274e-15 | 0.31202592 | ok | rel diff 2.277e-16; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | ct | 28.134029 | 28.134029 | -7.1054274e-15 | 0.28134029 | ok | rel diff 2.526e-16; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | me | 31.962205 | 31.962205 | 3.5527137e-15 | 0.31962205 | ok | rel diff 1.112e-16; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | ma | 34.435153 | 34.435153 | 7.1054274e-15 | 0.34435153 | ok | rel diff 2.063e-16; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | ct | 31.744567 | 31.729401 | 0.0151662 | 0.31729401 | ok | rel diff 4.780e-04; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | me | 36.006777 | 36.006777 | 0 | 0.36006777 | ok | rel diff 0.000e+00; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | ma | 34.154254 | 34.154254 | 1.4210855e-14 | 0.34154254 | ok | rel diff 4.161e-16; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | ct | 30.498706 | 30.47696 | 0.021745473 | 0.3047696 | ok | rel diff 7.135e-04; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | me | 34.072145 | 34.072145 | -1.1368684e-13 | 0.34072145 | ok | rel diff 3.337e-15; tol rel 0.01 |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | ma | 32.808279 | 32.808279 | 7.1054274e-15 | 0.32808279 | ok | rel diff 3.807e-16; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | ma | 38.473349 | 38.473523 | -0.00017393071 | 0.38473523 | ok | rel diff 4.521e-06; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | ct | 29.739717 | 29.730593 | 0.0091240696 | 0.29730593 | ok | rel diff 3.069e-04; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | ct | 35.28056 | 35.26915 | 0.011409436 | 0.3526915 | ok | rel diff 3.235e-04; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | me | 33.652351 | 33.652351 | -2.1316282e-14 | 0.33652351 | ok | rel diff 5.568e-16; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | me | 39.919182 | 39.919349 | -0.00016641297 | 0.39919349 | ok | rel diff 4.169e-06; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | genx_final_pass_total_usd |  |  | 8.2336481e+10 | 8.2336492e+10 | -10613.907 | 82336492 | ok | GenX: sum_p DF_p x OPEXMULT_p x cTotal_p of the final forward pass (rebuilt here); reported |
| myopic | P | ours_health_fail_count |  |  | 0 | 0 | 0 | 0 | PASS | chain health (windows worst, my.chain, my.regret_sign, my.fingerprint, my.window_feasible) |
| myopic | P | genx_commit_is_pin |  |  | 1 | 1 | 0 | 0 | PASS |  |
| myopic | P | genx_can_retire |  |  |  | 0 | 0 | 0 | PASS | matched setting Can_Retire = 0 (conventions.md rows 6-7) |
| myopic | P | genx_convergence_tolerance |  |  |  | 0.0001 | 0 | 0 | PASS | gate: 1e-4 |
| myopic | P | stage_years |  |  |  |  | 0 | 0 | PASS |  |
| myopic | P | omega_vs_DF_x_OPEXMULT | 1 |  | 8.2687905 | 8.2687905 | 0 | 8.2687905e-12 | PASS | DF 1 OPEXMULT 8.26879049508; GenX meta DF 1 |
| myopic | P | genx_dual_multiplier | 1 |  | 1 | 1 | 0 | 1e-12 | PASS | M of price = dual x 1000 / (omega x M) |
| myopic | P | stage_demand_max_abs_diff_mw | 1 | all zones |  |  | 1.8189894e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| myopic | P | omega_vs_DF_x_OPEXMULT | 2 |  | 5.3245031 | 5.3245031 | 8.8817842e-16 | 5.3245031e-12 | PASS | DF 0.64392768203 OPEXMULT 8.26879049508; GenX meta DF 0.64392768203 |
| myopic | P | genx_dual_multiplier | 2 |  | 1 | 1 | 0 | 1e-12 | PASS | M of price = dual x 1000 / (omega x M) |
| myopic | P | stage_demand_max_abs_diff_mw | 2 | all zones |  |  | 3.6379788e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| myopic | P | omega_vs_DF_x_OPEXMULT | 3 |  | 3.4285949 | 3.4285949 | 8.8817842e-16 | 3.4285949e-12 | PASS | DF 0.414642859685 OPEXMULT 8.26879049508; GenX meta DF 0.414642859685 |
| myopic | P | genx_dual_multiplier | 3 |  | 1 | 1 | 0 | 1e-12 | PASS | M of price = dual x 1000 / (omega x M) |
| myopic | P | stage_demand_max_abs_diff_mw | 3 | all zones |  |  | 3.6379788e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| myopic | A | stage_objective_usd_yr | 1 | system | 4.6295323e+09 | 4.6295323e+09 | -1.7166138e-05 | 4629532.3 | PASS | rel diff 3.708e-15; ours = Z(W_p)/omega_p 4629532250.81 + FOM of earlier vintages 0.00 |
| myopic | A | mean_price_time_weighted_usd_mwh | 1 | ma | 34.260222 | 34.260222 | 7.1054274e-15 | 0.34260222 | PASS | rel diff 2.074e-16; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 1 | ct | 31.19166 | 31.19166 | 0 | 0.3119166 | PASS | rel diff 0.000e+00; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 1 | me | 35.019835 | 35.019835 | 1.4210855e-14 | 0.35019835 | PASS | rel diff 4.058e-16; tol rel 0.01 |
| myopic | D | stage_objective_on_genx_history_usd_yr | 1 | system | 4.6295323e+09 | 4.6295323e+09 | -1.7166138e-05 | 4629532.3 | ok | rel diff 3.708e-15; our stage LP with earlier vintages fixed at GenX's myopic builds |
| myopic | A | stage_objective_usd_yr | 2 | system | 3.6970357e+09 | 3.6970357e+09 | 1.4305115e-06 | 3697035.7 | PASS | rel diff 3.869e-16; ours = Z(W_p)/omega_p 3396783294.52 + FOM of earlier vintages 300252405.00 |
| myopic | A | mean_price_time_weighted_usd_mwh | 2 | ma | 34.260222 | 34.260222 | 1.4210855e-14 | 0.34260222 | PASS | rel diff 4.148e-16; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 2 | ct | 29.709446 | 29.709446 | 4.2632564e-14 | 0.29709446 | PASS | rel diff 1.435e-15; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 2 | me | 34.181828 | 34.181828 | 2.1316282e-14 | 0.34181828 | PASS | rel diff 6.236e-16; tol rel 0.01 |
| myopic | D | stage_objective_on_genx_history_usd_yr | 2 | system | 3.6970357e+09 | 3.6970357e+09 | 1.9073486e-06 | 3697035.7 | ok | rel diff 5.159e-16; our stage LP with earlier vintages fixed at GenX's myopic builds |
| myopic | D | stage_objective_on_genx_history_duration_on_total_usd_yr | 2 | system | 3.6970357e+09 | 3.6970357e+09 | 1.9073486e-06 | 3697035.7 | ok | rel diff 5.159e-16; as the row above with GenX's duration rule; total-duration violation of the solution 0 MWh (0 = a solution of GenX's stage LP) |
| myopic | A | stage_objective_usd_yr | 3 | system | 3.9049867e+09 | 3.9048912e+09 | 95554.407 | 3904891.2 | PASS | rel diff 2.447e-05; ours = Z(W_p)/omega_p 3407411067.04 + FOM of earlier vintages 497575677.10 |
| myopic | A | mean_price_time_weighted_usd_mwh | 3 | ma | 34.260222 | 34.260222 | 1.4210855e-14 | 0.34260222 | PASS | rel diff 4.148e-16; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 3 | ct | 31.19166 | 31.19166 | 2.1316282e-14 | 0.3119166 | PASS | rel diff 6.834e-16; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 3 | me | 34.198048 | 34.2404 | -0.042351398 | 0.342404 | PASS | rel diff 1.237e-03; tol rel 0.01 |
| myopic | D | stage_objective_on_genx_history_usd_yr | 3 | system | 3.9049867e+09 | 3.9048912e+09 | 95554.407 | 3904891.2 | ok | rel diff 2.447e-05; our stage LP with earlier vintages fixed at GenX's myopic builds |
| myopic | D | stage_objective_on_genx_history_duration_on_total_usd_yr | 3 | system | 3.9048912e+09 | 3.9048912e+09 | -1.0967255e-05 | 3904891.2 | ok | rel diff 2.809e-15; as the row above with GenX's duration rule; total-duration violation of the solution 0 MWh (0 = a solution of GenX's stage LP) |
| perfect | P | builds_outside_our_per_vintage_duration_rows_mwh[x_GenX_DDP in PF case] |  |  |  |  | 0 | 0 | ok | feasible as is; evaluated in the unchanged LP |
| perfect | P | builds_total_duration_violation_mwh[x_GenX_DDP in PF case] |  |  |  |  | 0 | 1e-06 | PASS | GenX's rule: bounds on total E/P per stage |
| perfect | P | fixed_columns_max_abs_dev[x_GenX_DDP in PF case] |  |  |  |  | 0 | 1e-06 | PASS | solved build columns vs the fixed values |
| perfect | P | evaluation_health_fail_count[x_GenX_DDP in PF case] |  |  | 0 | 0 | 0 | 0 | PASS |  |
| myopic | P | builds_outside_our_per_vintage_duration_rows_mwh[x_GenX_myopic in PF case] |  |  |  |  | 153.64667 | 0 | DIFF | me_battery vintage 2041: xE 153.647 MWh with xP 0.000 MW -- GenX bounds duration on a stage's total capacity, ours per vintage (formulation 7.0.3): the point is infeasible in our LP as written; it is evaluated with the per-vintage duration rows left out (no cost effect at fixed builds) |
| myopic | P | builds_total_duration_violation_mwh[x_GenX_myopic in PF case] |  |  |  |  | 0 | 1e-06 | PASS | GenX's rule: bounds on total E/P per stage |
| myopic | P | fixed_columns_max_abs_dev[x_GenX_myopic in PF case] |  |  |  |  | 0 | 1e-06 | PASS | solved build columns vs the fixed values |
| myopic | P | evaluation_health_fail_count[x_GenX_myopic in PF case] |  |  | 0 | 0 | 0 | 0 | PASS |  |
| myopic | P | builds_outside_our_per_vintage_duration_rows_mwh[x_ours_myopic in PF case] |  |  |  |  | 0 | 0 | ok | feasible as is; evaluated in the unchanged LP |
| myopic | P | builds_total_duration_violation_mwh[x_ours_myopic in PF case] |  |  |  |  | 0 | 1e-06 | PASS | GenX's rule: bounds on total E/P per stage |
| myopic | P | fixed_columns_max_abs_dev[x_ours_myopic in PF case] |  |  |  |  | 0 | 1e-06 | PASS | solved build columns vs the fixed values |
| myopic | P | evaluation_health_fail_count[x_ours_myopic in PF case] |  |  | 0 | 0 | 0 | 0 | PASS |  |
| myopic | P | builds_outside_our_per_vintage_duration_rows_mwh[x_GenX_myopic in myopic twin] |  |  |  |  | 153.64667 | 0 | DIFF | me_battery vintage 2041: xE 153.647 MWh with xP 0.000 MW -- GenX bounds duration on a stage's total capacity, ours per vintage (formulation 7.0.3): the point is infeasible in our LP as written; it is evaluated with the per-vintage duration rows left out (no cost effect at fixed builds) |
| myopic | P | builds_total_duration_violation_mwh[x_GenX_myopic in myopic twin] |  |  |  |  | 0 | 1e-06 | PASS | GenX's rule: bounds on total E/P per stage |
| myopic | P | fixed_columns_max_abs_dev[x_GenX_myopic in myopic twin] |  |  |  |  | 0 | 1e-06 | PASS | solved build columns vs the fixed values |
| myopic | P | evaluation_health_fail_count[x_GenX_myopic in myopic twin] |  |  | 0 | 0 | 0 | 0 | PASS |  |
| perfect | C | C1_z_ours_at_genx_ddp_builds_minus_z_star_usd |  |  | 8.2336492e+10 | 8.2336481e+10 | 10613.907 | 82336481 | PASS | rel 1.289e-07; must be >= 0 and <= 0.001 |
| perfect | C | C1b_z_ours_at_genx_ddp_builds_vs_genx_final_pass_usd |  |  | 8.2336492e+10 | 8.2336492e+10 | 1.5258789e-05 | 82336492 | ok | rel 1.853e-16; the same builds costed by both models (reported; convention check) |
| perfect | C | C1c_genx_ub_minus_z_ours_at_genx_builds_usd |  |  | 8.2336492e+10 | 8.2342521e+10 | -6029331.6 | 82342521 | ok | reported: GenX UB is the best forward pass, not necessarily the final one |
| myopic | C | C2_pf_basis_z_at_genx_myopic_vs_ours_myopic_usd |  |  | 8.2731078e+10 | 8.2729525e+10 | 1552874 | 82729525 | PASS | rel 1.877e-05; both build paths fixed in our PF-case LP |
| myopic | C | C2_twin_basis_z_at_genx_myopic_vs_ours_chain_usd |  |  | 8.0664349e+10 | 8.0664021e+10 | 327617.36 | 80664021 | PASS | rel 4.062e-06; myopic twin (annual cost table) evaluation LP; ours = Z_eval = Z_chain |
| myopic | C | C3_regret_ours_vs_genx_usd |  |  | 3.9459664e+08 | 3.9303316e+08 | 1563487.9 | 89553531 | PASS | PF-case basis; R_ours/Z_PF 0.4792%, R_GenX/Z_PF 0.4773%; tol = 1e-3 Z_PF + DDP gap 7217050 $ |
| myopic | C | C3b_regret_ours_sign |  |  | 3.9459664e+08 | 0 | 3.9459664e+08 | 0 | PASS | regret of our myopic builds on the PF-case basis must be >= 0 |
| myopic | C | C3c_regret_genx_vs_z_star_usd |  |  | 3.9304377e+08 | 3.9303316e+08 | 10613.907 | 7217050.5 | ok | reported: GenX myopic regret against our exact Z* instead of Z(x_DDP) |
| myopic | C | C3d_regret_twin_basis_usd |  |  | 9.9467645e+08 | 9.9434883e+08 | 327617.36 | 79669672 | ok | reported: myopic twin's own basis (regret.csv); Z_PF twin 79669672344.98 |
| both | C | C4_objective_effect_of_build_differences_rel |  |  |  |  | 1.8860096e-05 | 0.005 | PASS | max(|Z(x_DDP) - Z*|, |Z(x_ours,my) - Z(x_GenX,my)|) / Z*: an upper bound on any unexplained objective difference |

## Capacity and energy rows with a non-zero value

| mode | sec | metric | stage | location | ours | genx | diff | tolerance | status | note |
|---|---|---|---|---|---|---|---|---|---|---|
| perfect | B | capacity_end_mw | 1 | ma_natural_gas_combined_cycle | 15767 | 15767 | 0 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 1 | ct_natural_gas_combined_cycle | 6382.9091 | 6382.9091 | -8.1854523e-12 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 1 | me_natural_gas_combined_cycle | 279 | 279 | 0 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 1 | ct_onshore_wind | 1635.2594 | 1635.2594 | 1.0004442e-11 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | energy_mwh | 1 | ma_natural_gas_combined_cycle | 68035655 | 68035655 | 7.4505806e-08 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | ct_natural_gas_combined_cycle | 43400569 | 43400569 | -2.2351742e-08 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | me_natural_gas_combined_cycle | 4547.2049 | 4547.2049 | 1.0913936e-11 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | ct_onshore_wind | 5863838.5 | 5863838.5 | 3.4458935e-08 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | system_total | 1.1730461e+08 | 1.1730461e+08 | 8.9406967e-08 | 1173046.1 | ok |  |
| perfect | B | capacity_end_mw | 2 | ma_natural_gas_combined_cycle | 18812.395 | 18791.463 | 20.932023 | 273.355 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 2 | ct_natural_gas_combined_cycle | 6546.8642 | 6567.7962 | -20.932023 | 273.355 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 2 | me_natural_gas_combined_cycle | 605.9 | 605.9 | 0 | 273.355 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 2 | ct_onshore_wind | 1635.2594 | 1635.2594 | 1.4324542e-11 | 273.355 | ok | tol = 1 % of stage peak load |
| perfect | B | energy_mwh | 2 | ma_natural_gas_combined_cycle | 82271298 | 82254966 | 16332.117 | 1349003 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | ct_natural_gas_combined_cycle | 46673101 | 46689433 | -16332.117 | 1349003 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | me_natural_gas_combined_cycle | 92033.719 | 92033.719 | 4.3655746e-11 | 1349003 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | ct_onshore_wind | 5863838.5 | 5863838.5 | 5.0291419e-08 | 1349003 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | system_total | 1.3490027e+08 | 1.3490027e+08 | 8.9406967e-08 | 1349003 | ok |  |
| perfect | B | capacity_end_mw | 3 | ma_natural_gas_combined_cycle | 20344.168 | 20336.653 | 7.5150077 | 309.01 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | ct_natural_gas_combined_cycle | 6546.8642 | 6567.7962 | -20.932023 | 309.01 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | me_natural_gas_combined_cycle | 605.9 | 605.9 | 0 | 309.01 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | ct_onshore_wind | 3181.6938 | 3156.1704 | 25.523464 | 309.01 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | me_onshore_wind | 3293.0884 | 3293.0884 | 0 | 309.01 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | me_battery | 89.814387 | 97.329395 | -7.5150077 | 309.01 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mwh | 3 | me_battery | 97.624334 | 105.79282 | -8.1684866 | 309.01 | ok | reported (MWh against 1 % of peak MW x 1 h) |
| perfect | B | energy_mwh | 3 | ma_natural_gas_combined_cycle | 83259010 | 83225796 | 33214.063 | 1524959.9 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | ct_natural_gas_combined_cycle | 44225448 | 44350159 | -124711 | 1524959.9 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | me_natural_gas_combined_cycle | 12181.755 | 12060.89 | 120.86437 | 1524959.9 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | ct_onshore_wind | 11409162 | 11317638 | 91523.996 | 1524959.9 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | me_onshore_wind | 13591233 | 13591428 | -195.33338 | 1524959.9 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | me_battery | 5745.4658 | 6006.7274 | -261.26169 | 1524959.9 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | system_total | 1.5250278e+08 | 1.5250309e+08 | -308.67401 | 1524959.9 | ok |  |
| myopic | A | capacity_end_mw | 1 | ma_natural_gas_combined_cycle | 15767 | 15767 | 0 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 1 | ct_natural_gas_combined_cycle | 6360.5925 | 6360.5925 | 1.8189894e-12 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 1 | me_natural_gas_combined_cycle | 279 | 279 | 0 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 1 | ct_onshore_wind | 1662.471 | 1662.471 | -2.2737368e-12 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | energy_mwh | 1 | ma_natural_gas_combined_cycle | 68044557 | 68044557 | 7.4505806e-08 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 1 | ct_natural_gas_combined_cycle | 43294074 | 43294074 | 7.4505806e-09 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 1 | me_natural_gas_combined_cycle | 4559.2519 | 4559.2519 | 6.3664629e-12 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 1 | ct_onshore_wind | 5961416.2 | 5961416.2 | -4.6566129e-09 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 1 | system_total | 1.1730461e+08 | 1.1730461e+08 | 7.4505806e-08 | 1173046.1 | PASS |  |
| myopic | A | capacity_end_mw | 2 | ma_natural_gas_combined_cycle | 17707.394 | 17707.394 | 0 | 273.355 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 2 | ct_natural_gas_combined_cycle | 6360.5925 | 6360.5925 | 1.8189894e-12 | 273.355 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 2 | me_natural_gas_combined_cycle | 279 | 279 | 0 | 273.355 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 2 | ct_onshore_wind | 2535.6476 | 2535.6476 | 0 | 273.355 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 2 | me_onshore_wind | 3159.8577 | 3159.8577 | 0 | 273.355 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 2 | me_battery | 232.6082 | 232.6082 | -2.8421709e-14 | 273.355 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mwh | 2 | me_battery | 351.57867 | 351.57867 | -3.9221959e-12 | 273.355 | ok | reported (MWh against 1 % of peak MW x 1 h) |
| myopic | A | energy_mwh | 2 | ma_natural_gas_combined_cycle | 69387748 | 69387748 | -5.9604645e-08 | 1349003 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | ct_natural_gas_combined_cycle | 43374849 | 43374849 | -7.4505806e-09 | 1349003 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | me_natural_gas_combined_cycle | 2249.9428 | 2249.9428 | -5.0022209e-12 | 1349003 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | ct_onshore_wind | 9092519.9 | 9092519.9 | 0 | 1349003 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | me_onshore_wind | 13044231 | 13044231 | 2.0489097e-08 | 1349003 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | me_battery | 7149.4292 | 7149.4292 | -3.1832315e-11 | 1349003 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | system_total | 1.3490875e+08 | 1.3490875e+08 | -5.9604645e-08 | 1349003 | PASS |  |
| myopic | A | capacity_end_mw | 3 | ma_natural_gas_combined_cycle | 20452.934 | 20437.26 | 15.674341 | 309.01 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 3 | ct_natural_gas_combined_cycle | 6500.1663 | 6543.3276 | -43.161332 | 309.01 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 3 | me_natural_gas_combined_cycle | 327.40258 | 320.12081 | 7.2817731 | 309.01 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 3 | ct_onshore_wind | 3238.635 | 3186.0062 | 52.628774 | 309.01 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 3 | me_onshore_wind | 3544.4865 | 3526.1723 | 18.314188 | 309.01 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 3 | me_battery | 241.96447 | 232.6082 | 9.3562755 | 309.01 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mwh | 3 | me_battery | 445.14143 | 505.22535 | -60.083916 | 309.01 | ok | reported (MWh against 1 % of peak MW x 1 h) |
| myopic | A | energy_mwh | 3 | ma_natural_gas_combined_cycle | 82343182 | 82339273 | 3908.9776 | 1524959.9 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | ct_natural_gas_combined_cycle | 43943941 | 44204348 | -260407.46 | 1524959.9 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | me_natural_gas_combined_cycle | 4975.3463 | 4987.6198 | -12.273484 | 1524959.9 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | ct_onshore_wind | 11613346 | 11424626 | 188720.3 | 1524959.9 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | me_onshore_wind | 14596555 | 14529042 | 67513.034 | 1524959.9 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | me_battery | 33099.188 | 34627.913 | -1528.7248 | 1524959.9 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | system_total | 1.525351e+08 | 1.525369e+08 | -1806.1494 | 1524959.9 | PASS |  |
