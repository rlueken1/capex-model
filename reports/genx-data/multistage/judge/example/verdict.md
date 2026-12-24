# G8-9 judge: genx_3zone_ms (example)

Rules: docs/gates/gate-8.md section 6, docs/benchmarks.md G8 (d). PASS / FAIL = judged row; ok / DIFF = reported row inside / outside the myopic tolerance (a DIFF needs an explanation, it is not a fail); INFO = listed.

| section | mode | PASS | FAIL | ok | DIFF | INFO |
|---|---|---|---|---|---|---|
| A myopic per stage | myopic | 82 | 2 | 3 | 0 | 12 |
| B perfect (bracket judged; stage tables reported) | perfect | 2 | 0 | 67 | 24 | 12 |
| C cross-evaluation | both | 1 | 0 | 0 | 0 | 0 |
| C cross-evaluation | myopic | 4 | 0 | 2 | 0 | 0 |
| C cross-evaluation | perfect | 1 | 0 | 2 | 0 | 0 |
| D diagnostic (reported) | myopic | 0 | 0 | 23 | 0 | 0 |
| D diagnostic (reported) | perfect | 0 | 0 | 15 | 0 | 9 |
| P preconditions | myopic | 23 | 0 | 3 | 0 | 0 |
| P preconditions | perfect | 17 | 0 | 1 | 0 | 0 |

**Verdict: FAIL** (2 failing judged rows, 24 reported differences)

## Key numbers ($ present value unless noted)
```
case                         genx_3zone_ms
variant                      example
z_pf                         7.3744185e+10
ddp_lb                       7.3742098e+10
ddp_ub                       7.3745198e+10
ddp_gap                      4.203626e-05
z_at_genx_ddp                7.3745726e+10
z_at_genx_myopic             7.374476e+10
z_at_ours_myopic             7.374476e+10
genx_final_pass_total        7.3745726e+10
regret_ours                  574954.23
regret_genx                  -966936.72
twin_z_chain                 7.2195671e+10
twin_z_pf                    7.1141449e+10
twin_regret                  1.0542221e+09
twin_z_at_genx_myopic        7.2195671e+10
```

## Failing judged rows

| mode | sec | metric | stage | location | ours | genx | diff | tolerance | status | note |
|---|---|---|---|---|---|---|---|---|---|---|
| myopic | A | mean_price_time_weighted_usd_mwh | 3 | me | 31.398905 | 34.205115 | -2.8062104 | 0.34205115 | FAIL | rel diff 8.204e-02; tol rel 0.01 |
| myopic | A | mean_price_load_weighted_usd_mwh | 3 | me | 35.687558 | 40.66908 | -4.9815227 | 0.4066908 | FAIL | rel diff 1.225e-01; tol rel 0.01 |

## Reported differences (DIFF)

| mode | sec | metric | stage | location | ours | genx | diff | tolerance | status | note |
|---|---|---|---|---|---|---|---|---|---|---|
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | ma | 31.480949 | 33.059427 | -1.5784777 | 0.33059427 | DIFF | rel diff 4.775e-02; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 1 | ma | 35.87424 | 38.696933 | -2.8226933 | 0.38696933 | DIFF | rel diff 7.294e-02; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | ct | 28.134029 | 30.26011 | -2.1260804 | 0.3026011 | DIFF | rel diff 7.026e-02; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 1 | ct | 32.279815 | 36.070566 | -3.7907509 | 0.36070566 | DIFF | rel diff 1.051e-01; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | me | 31.962205 | 33.538929 | -1.5767239 | 0.33538929 | DIFF | rel diff 4.701e-02; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 1 | me | 36.717592 | 39.538692 | -2.8210999 | 0.39538692 | DIFF | rel diff 7.135e-02; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | ma | 35.123081 | 26.922746 | 8.2003351 | 0.26922746 | DIFF | rel diff 3.046e-01; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 2 | ma | 42.314356 | 27.825316 | 14.48904 | 0.27825316 | DIFF | rel diff 5.207e-01; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | ct | 32.317474 | 24.123428 | 8.1940461 | 0.24123428 | DIFF | rel diff 3.397e-01; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 2 | ct | 39.679371 | 25.201281 | 14.478089 | 0.25201281 | DIFF | rel diff 5.745e-01; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | me | 35.194766 | 32.037811 | 3.1569557 | 0.32037811 | DIFF | rel diff 9.854e-02; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 2 | me | 42.431792 | 36.894986 | 5.5368055 | 0.36894986 | DIFF | rel diff 1.501e-01; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | ma | 32.414604 | 30.368322 | 2.0462824 | 0.30368322 | DIFF | rel diff 6.738e-02; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 3 | ma | 37.500195 | 33.916531 | 3.5836631 | 0.33916531 | DIFF | rel diff 1.057e-01; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | ct | 29.608998 | 27.569004 | 2.0399933 | 0.27569004 | DIFF | rel diff 7.400e-02; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 3 | ct | 34.866408 | 31.291324 | 3.5750835 | 0.31291324 | DIFF | rel diff 1.143e-01; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | me | 34.913867 | 33.760599 | 1.1532683 | 0.33760599 | DIFF | rel diff 3.416e-02; tol rel 0.01 |
| perfect | B | mean_price_load_weighted_usd_mwh | 3 | me | 41.927241 | 39.929087 | 1.9981541 | 0.39929087 | DIFF | rel diff 5.004e-02; tol rel 0.01 |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | ma | 32.808279 | 30.597803 | 2.2104763 | 0.30597803 | DIFF | rel diff 7.224e-02; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | ma | 38.216233 | 34.333374 | 3.8828599 | 0.34333374 | DIFF | rel diff 1.131e-01; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | ct | 29.739717 | 27.798486 | 1.9412312 | 0.27798486 | DIFF | rel diff 6.983e-02; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | ct | 35.115419 | 31.70797 | 3.4074492 | 0.3170797 | DIFF | rel diff 1.075e-01; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | me | 33.567893 | 33.114024 | 0.45386916 | 0.33114024 | DIFF | rel diff 1.371e-02; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | me | 39.554354 | 38.790367 | 0.76398782 | 0.38790367 | DIFF | rel diff 1.970e-02; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |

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
| perfect | P | stage_demand_max_abs_diff_mw | 2 | all zones |  |  | 1.8189894e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| perfect | P | omega_vs_DF_x_OPEXMULT | 3 |  | 3.4285949 | 3.4285949 | 8.8817842e-16 | 3.4285949e-12 | PASS | DF 0.414642859685 OPEXMULT 8.26879049508; GenX meta DF 0.414642859685 |
| perfect | P | genx_dual_multiplier | 3 |  | 3.4285949 | 3.4285949 | 4.4408921e-16 | 3.4285949e-12 | PASS | M of price = dual x 1000 / (omega x M) |
| perfect | P | stage_demand_max_abs_diff_mw | 3 | all zones |  |  | 1.8189894e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| perfect | B | ddp_relative_gap |  |  |  | 4.203626e-05 | 4.203626e-05 | 0.0001 | PASS | 9 iterations; LB 73742098266.80 UB 73745198108.85 $ |
| perfect | B | z_pf_inside_ddp_bracket_usd |  |  | 7.3744185e+10 | 7.3742098e+10 | 2086293.3 | 0 | PASS | bracket [73742024524.70, 73745271854.05]; position (Z-LB)/(UB-LB) = 0.6730; Z/LB-1 = 2.829e-05, Z/UB-1 = -1.374e-05 |
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | ma | 31.480949 | 33.059427 | -1.5784777 | 0.33059427 | DIFF | rel diff 4.775e-02; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | ct | 28.134029 | 30.26011 | -2.1260804 | 0.3026011 | DIFF | rel diff 7.026e-02; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 1 | me | 31.962205 | 33.538929 | -1.5767239 | 0.33538929 | DIFF | rel diff 4.701e-02; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | ma | 35.123081 | 26.922746 | 8.2003351 | 0.26922746 | DIFF | rel diff 3.046e-01; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | ct | 32.317474 | 24.123428 | 8.1940461 | 0.24123428 | DIFF | rel diff 3.397e-01; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 2 | me | 35.194766 | 32.037811 | 3.1569557 | 0.32037811 | DIFF | rel diff 9.854e-02; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | ma | 32.414604 | 30.368322 | 2.0462824 | 0.30368322 | DIFF | rel diff 6.738e-02; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | ct | 29.608998 | 27.569004 | 2.0399933 | 0.27569004 | DIFF | rel diff 7.400e-02; tol rel 0.01 |
| perfect | B | mean_price_time_weighted_usd_mwh | 3 | me | 34.913867 | 33.760599 | 1.1532683 | 0.33760599 | DIFF | rel diff 3.416e-02; tol rel 0.01 |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | ma | 32.808279 | 30.597803 | 2.2104763 | 0.30597803 | DIFF | rel diff 7.224e-02; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | ma | 38.216233 | 34.333374 | 3.8828599 | 0.34333374 | DIFF | rel diff 1.131e-01; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | ct | 29.739717 | 27.798486 | 1.9412312 | 0.27798486 | DIFF | rel diff 6.983e-02; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | ct | 35.115419 | 31.70797 | 3.4074492 | 0.3170797 | DIFF | rel diff 1.075e-01; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_time_weighted_usd_mwh | all | me | 33.567893 | 33.114024 | 0.45386916 | 0.33114024 | DIFF | rel diff 1.371e-02; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | pv_mean_price_load_weighted_usd_mwh | all | me | 39.554354 | 38.790367 | 0.76398782 | 0.38790367 | DIFF | rel diff 1.970e-02; stages weighted by omega_p (conventions.md row 11, open point 3: the split of scarcity rent between stages need not be unique, the present-value sum is) |
| perfect | B | genx_final_pass_total_usd |  |  | 7.3744185e+10 | 7.3745726e+10 | -1541891 | 73745726 | ok | GenX: sum_p DF_p x OPEXMULT_p x cTotal_p of the final forward pass (rebuilt here); reported |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 1 | ma | 25.621846 | 33.059427 | -7.4375806 | 0.33059427 | INFO | rel diff 2.250e-01; ours = price of our one-year LP of 2021 with all capacity fixed at GenX's DDP builds; 2 of 1152 hours differ |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 1 | ct | 22.822529 | 30.26011 | -7.4375806 | 0.3026011 | INFO | rel diff 2.458e-01; ours = price of our one-year LP of 2021 with all capacity fixed at GenX's DDP builds; 2 of 1152 hours differ |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 1 | me | 31.387784 | 33.538929 | -2.1511447 | 0.33538929 | INFO | rel diff 6.414e-02; ours = price of our one-year LP of 2021 with all capacity fixed at GenX's DDP builds; 1 of 1152 hours differ |
| perfect | D | hourly_price_inside_our_dual_interval | 1 | ma:p010:65 | 20.9362 | 46330.115 | -46309.178 | 49979.064 | ok | our dispatch LP of 2021 at GenX's capacity: price interval of this zone-hour [20.9362, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 1 | ma:p010:66 | 28.3518 | 18872.379 | -18844.027 | 49971.648 | ok | our dispatch LP of 2021 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 1 | ct:p010:65 | 20.9362 | 46330.115 | -46309.178 | 49979.064 | ok | our dispatch LP of 2021 at GenX's capacity: price interval of this zone-hour [20.9362, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 1 | ct:p010:66 | 28.3518 | 18872.379 | -18844.027 | 49971.648 | ok | our dispatch LP of 2021 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 1 | me:p010:66 | 28.3518 | 18872.379 | -18844.027 | 49971.648 | ok | our dispatch LP of 2021 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 2 | ma | 25.621846 | 26.922746 | -1.3008991 | 0.26922746 | INFO | rel diff 4.832e-02; ours = price of our one-year LP of 2031 with all capacity fixed at GenX's DDP builds; 2 of 1152 hours differ |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 2 | ct | 22.822529 | 24.123428 | -1.3008991 | 0.24123428 | INFO | rel diff 5.393e-02; ours = price of our one-year LP of 2031 with all capacity fixed at GenX's DDP builds; 2 of 1152 hours differ |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 2 | me | 31.387784 | 32.037811 | -0.6500263 | 0.32037811 | INFO | rel diff 2.029e-02; ours = price of our one-year LP of 2031 with all capacity fixed at GenX's DDP builds; 1 of 1152 hours differ |
| perfect | D | hourly_price_inside_our_dual_interval | 2 | ma:p010:65 | 20.9362 | 5722.5822 | -5701.646 | 49979.064 | ok | our dispatch LP of 2031 at GenX's capacity: price interval of this zone-hour [20.9362, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 2 | ma:p010:66 | 28.3518 | 5722.5822 | -5694.2304 | 49971.648 | ok | our dispatch LP of 2031 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 2 | ct:p010:65 | 20.9362 | 5722.5822 | -5701.646 | 49979.064 | ok | our dispatch LP of 2031 at GenX's capacity: price interval of this zone-hour [20.9362, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 2 | ct:p010:66 | 28.3518 | 5722.5822 | -5694.2304 | 49971.648 | ok | our dispatch LP of 2031 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 2 | me:p010:66 | 28.3518 | 5722.5822 | -5694.2304 | 49971.648 | ok | our dispatch LP of 2031 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 3 | ma | 25.621846 | 30.368322 | -4.7464752 | 0.30368322 | INFO | rel diff 1.563e-01; ours = price of our one-year LP of 2041 with all capacity fixed at GenX's DDP builds; 2 of 1152 hours differ |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 3 | ct | 22.822529 | 27.569004 | -4.7464752 | 0.27569004 | INFO | rel diff 1.722e-01; ours = price of our one-year LP of 2041 with all capacity fixed at GenX's DDP builds; 2 of 1152 hours differ |
| perfect | D | dispatch_at_genx_capacity_mean_price_time_weighted_usd_mwh | 3 | me | 31.387784 | 33.760599 | -2.3728143 | 0.33760599 | INFO | rel diff 7.028e-02; ours = price of our one-year LP of 2041 with all capacity fixed at GenX's DDP builds; 1 of 1152 hours differ |
| perfect | D | hourly_price_inside_our_dual_interval | 3 | ma:p010:65 | 20.9362 | 20814.205 | -20793.269 | 49979.064 | ok | our dispatch LP of 2041 at GenX's capacity: price interval of this zone-hour [20.9363, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 3 | ma:p010:66 | 28.3518 | 20814.205 | -20785.853 | 49971.648 | ok | our dispatch LP of 2041 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 3 | ct:p010:65 | 20.9362 | 20814.205 | -20793.269 | 49979.064 | ok | our dispatch LP of 2041 at GenX's capacity: price interval of this zone-hour [20.9363, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 3 | ct:p010:66 | 28.3518 | 20814.205 | -20785.853 | 49971.648 | ok | our dispatch LP of 2041 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| perfect | D | hourly_price_inside_our_dual_interval | 3 | me:p010:66 | 28.3518 | 20814.205 | -20785.853 | 49971.648 | ok | our dispatch LP of 2041 at GenX's capacity: price interval of this zone-hour [28.3518, 50000.0000] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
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
| myopic | P | stage_demand_max_abs_diff_mw | 2 | all zones |  |  | 1.8189894e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| myopic | P | omega_vs_DF_x_OPEXMULT | 3 |  | 3.4285949 | 3.4285949 | 8.8817842e-16 | 3.4285949e-12 | PASS | DF 0.414642859685 OPEXMULT 8.26879049508; GenX meta DF 0.414642859685 |
| myopic | P | genx_dual_multiplier | 3 |  | 1 | 1 | 0 | 1e-12 | PASS | M of price = dual x 1000 / (omega x M) |
| myopic | P | stage_demand_max_abs_diff_mw | 3 | all zones |  |  | 1.8189894e-12 | 1e-06 | PASS | GenX Demand_data.csv of the stage vs our demand, every model hour |
| myopic | A | stage_objective_usd_yr | 1 | system | 4.6295323e+09 | 4.6295323e+09 | -1.7166138e-05 | 4629532.3 | PASS | rel diff 3.708e-15; ours = Z(W_p)/omega_p 4629532250.81 + FOM of earlier vintages 0.00 |
| myopic | A | mean_price_time_weighted_usd_mwh | 1 | ma | 34.260222 | 34.260222 | 7.1054274e-15 | 0.34260222 | PASS | rel diff 2.074e-16; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 1 | ct | 31.19166 | 31.19166 | 0 | 0.3119166 | PASS | rel diff 0.000e+00; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 1 | me | 35.019835 | 35.019835 | 1.4210855e-14 | 0.35019835 | PASS | rel diff 4.058e-16; tol rel 0.01 |
| myopic | D | stage_objective_on_genx_history_usd_yr | 1 | system | 4.6295323e+09 | 4.6295323e+09 | -1.7166138e-05 | 4629532.3 | ok | rel diff 3.708e-15; our stage LP with earlier vintages fixed at GenX's myopic builds |
| myopic | A | stage_objective_usd_yr | 2 | system | 3.0025489e+09 | 3.0025489e+09 | -4.7683716e-07 | 3002548.9 | PASS | rel diff 1.588e-16; ours = Z(W_p)/omega_p 2702296510.52 + FOM of earlier vintages 300252405.00 |
| myopic | A | mean_price_time_weighted_usd_mwh | 2 | ma | 31.326373 | 31.327219 | -0.00084652968 | 0.31327219 | PASS | rel diff 2.702e-05; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 2 | ct | 28.526609 | 28.527902 | -0.0012928082 | 0.28527902 | PASS | rel diff 4.532e-05; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 2 | me | 31.398905 | 31.398905 | 1.4210855e-14 | 0.31398905 | PASS | rel diff 4.526e-16; tol rel 0.01 |
| myopic | D | hourly_price_inside_our_dual_interval | 2 | ma:p010:65 | 20.9362 | 28.3518 | -7.4156 | 25700.521 | ok | our stage LP: price interval of this zone-hour [20.9362, 25721.4568] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| myopic | D | hourly_price_inside_our_dual_interval | 2 | ct:p010:65 | 17.0268 | 28.3518 | -11.325 | 21116.094 | ok | our stage LP: price interval of this zone-hour [17.0268, 21133.1205] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| myopic | D | stage_objective_on_genx_history_usd_yr | 2 | system | 3.0025489e+09 | 3.0025489e+09 | 0 | 3002548.9 | ok | rel diff 0.000e+00; our stage LP with earlier vintages fixed at GenX's myopic builds |
| myopic | D | stage_objective_on_genx_history_duration_on_total_usd_yr | 2 | system | 3.0025489e+09 | 3.0025489e+09 | 0 | 3002548.9 | ok | rel diff 0.000e+00; as the row above with GenX's duration rule; total-duration violation of the solution 0 MWh (0 = a solution of GenX's stage LP) |
| myopic | A | stage_objective_usd_yr | 3 | system | 3.0025489e+09 | 3.0025489e+09 | 1.9073486e-06 | 3002548.9 | PASS | rel diff 6.352e-16; ours = Z(W_p)/omega_p 2702296535.97 + FOM of earlier vintages 300252405.00 |
| myopic | A | mean_price_time_weighted_usd_mwh | 3 | ma | 31.326373 | 31.326373 | 7.1054274e-15 | 0.31326373 | PASS | rel diff 2.268e-16; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 3 | ct | 28.526609 | 28.526609 | 7.1054274e-15 | 0.28526609 | PASS | rel diff 2.491e-16; tol rel 0.01 |
| myopic | A | mean_price_time_weighted_usd_mwh | 3 | me | 31.398905 | 34.205115 | -2.8062104 | 0.34205115 | FAIL | rel diff 8.204e-02; tol rel 0.01 |
| myopic | D | hourly_price_inside_our_dual_interval | 3 | me:p010:65 | 28.3518 | 24610.754 | -24582.403 | 31719.352 | ok | our stage LP: price interval of this zone-hour [28.3518, 31747.7037] $/MWh (one-sided derivatives, demand -/+ 0.01 MW); both prices are optimal duals: the price is not unique |
| myopic | D | stage_objective_on_genx_history_usd_yr | 3 | system | 3.0025489e+09 | 3.0025489e+09 | 2.3841858e-06 | 3002548.9 | ok | rel diff 7.941e-16; our stage LP with earlier vintages fixed at GenX's myopic builds |
| myopic | D | stage_objective_on_genx_history_duration_on_total_usd_yr | 3 | system | 3.0025489e+09 | 3.0025489e+09 | 2.3841858e-06 | 3002548.9 | ok | rel diff 7.941e-16; as the row above with GenX's duration rule; total-duration violation of the solution 0 MWh (0 = a solution of GenX's stage LP) |
| perfect | P | builds_outside_our_per_vintage_duration_rows_mwh[x_GenX_DDP in PF case] |  |  |  |  | 0 | 0 | ok | feasible as is; evaluated in the unchanged LP |
| perfect | P | builds_total_duration_violation_mwh[x_GenX_DDP in PF case] |  |  |  |  | 0 | 1e-06 | PASS | GenX's rule: bounds on total E/P per stage |
| perfect | P | fixed_columns_max_abs_dev[x_GenX_DDP in PF case] |  |  |  |  | 0 | 1e-06 | PASS | solved build columns vs the fixed values |
| perfect | P | evaluation_health_fail_count[x_GenX_DDP in PF case] |  |  | 0 | 0 | 0 | 0 | PASS |  |
| myopic | P | builds_outside_our_per_vintage_duration_rows_mwh[x_GenX_myopic in PF case] |  |  |  |  | 0 | 0 | ok | feasible as is; evaluated in the unchanged LP |
| myopic | P | builds_total_duration_violation_mwh[x_GenX_myopic in PF case] |  |  |  |  | 0 | 1e-06 | PASS | GenX's rule: bounds on total E/P per stage |
| myopic | P | fixed_columns_max_abs_dev[x_GenX_myopic in PF case] |  |  |  |  | 0 | 1e-06 | PASS | solved build columns vs the fixed values |
| myopic | P | evaluation_health_fail_count[x_GenX_myopic in PF case] |  |  | 0 | 0 | 0 | 0 | PASS |  |
| myopic | P | builds_outside_our_per_vintage_duration_rows_mwh[x_ours_myopic in PF case] |  |  |  |  | 0 | 0 | ok | feasible as is; evaluated in the unchanged LP |
| myopic | P | builds_total_duration_violation_mwh[x_ours_myopic in PF case] |  |  |  |  | 0 | 1e-06 | PASS | GenX's rule: bounds on total E/P per stage |
| myopic | P | fixed_columns_max_abs_dev[x_ours_myopic in PF case] |  |  |  |  | 0 | 1e-06 | PASS | solved build columns vs the fixed values |
| myopic | P | evaluation_health_fail_count[x_ours_myopic in PF case] |  |  | 0 | 0 | 0 | 0 | PASS |  |
| myopic | P | builds_outside_our_per_vintage_duration_rows_mwh[x_GenX_myopic in myopic twin] |  |  |  |  | 0 | 0 | ok | feasible as is; evaluated in the unchanged LP |
| myopic | P | builds_total_duration_violation_mwh[x_GenX_myopic in myopic twin] |  |  |  |  | 0 | 1e-06 | PASS | GenX's rule: bounds on total E/P per stage |
| myopic | P | fixed_columns_max_abs_dev[x_GenX_myopic in myopic twin] |  |  |  |  | 0 | 1e-06 | PASS | solved build columns vs the fixed values |
| myopic | P | evaluation_health_fail_count[x_GenX_myopic in myopic twin] |  |  | 0 | 0 | 0 | 0 | PASS |  |
| perfect | C | C1_z_ours_at_genx_ddp_builds_minus_z_star_usd |  |  | 7.3745726e+10 | 7.3744185e+10 | 1541891 | 73744185 | PASS | rel 2.091e-05; must be >= 0 and <= 0.001 |
| perfect | C | C1b_z_ours_at_genx_ddp_builds_vs_genx_final_pass_usd |  |  | 7.3745726e+10 | 7.3745726e+10 | 0.00019836426 | 73745726 | ok | rel 2.690e-15; the same builds costed by both models (reported; convention check) |
| perfect | C | C1c_genx_ub_minus_z_ours_at_genx_builds_usd |  |  | 7.3745726e+10 | 7.3745198e+10 | 528342.17 | 73745198 | ok | reported: GenX UB is the best forward pass, not necessarily the final one |
| myopic | C | C2_pf_basis_z_at_genx_myopic_vs_ours_myopic_usd |  |  | 7.374476e+10 | 7.374476e+10 | 0 | 73744760 | PASS | rel 0.000e+00; both build paths fixed in our PF-case LP |
| myopic | C | C2_twin_basis_z_at_genx_myopic_vs_ours_chain_usd |  |  | 7.2195671e+10 | 7.2195671e+10 | 0 | 72195671 | PASS | rel 0.000e+00; myopic twin (annual cost table) evaluation LP; ours = Z_eval = Z_chain |
| myopic | C | C3_regret_ours_vs_genx_usd |  |  | 574954.23 | -966936.72 | 1541891 | 76844027 | PASS | PF-case basis; R_ours/Z_PF 0.0008%, R_GenX/Z_PF -0.0013%; tol = 1e-3 Z_PF + DDP gap 3099842 $ |
| myopic | C | C3b_regret_ours_sign |  |  | 574954.23 | 0 | 574954.23 | 0 | PASS | regret of our myopic builds on the PF-case basis must be >= 0 |
| myopic | C | C3c_regret_genx_vs_z_star_usd |  |  | 574954.23 | -966936.72 | 1541891 | 3099842 | ok | reported: GenX myopic regret against our exact Z* instead of Z(x_DDP) |
| myopic | C | C3d_regret_twin_basis_usd |  |  | 1.0542221e+09 | 1.0542221e+09 | 0 | 71141449 | ok | reported: myopic twin's own basis (regret.csv); Z_PF twin 71141449190.64 |
| both | C | C4_objective_effect_of_build_differences_rel |  |  |  |  | 2.0908645e-05 | 0.005 | PASS | max(|Z(x_DDP) - Z*|, |Z(x_ours,my) - Z(x_GenX,my)|) / Z*: an upper bound on any unexplained objective difference |

## Capacity and energy rows with a non-zero value

| mode | sec | metric | stage | location | ours | genx | diff | tolerance | status | note |
|---|---|---|---|---|---|---|---|---|---|---|
| perfect | B | capacity_end_mw | 1 | ma_natural_gas_combined_cycle | 15767 | 15780.171 | -13.171474 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 1 | ct_natural_gas_combined_cycle | 6382.9091 | 6367.8687 | 15.040384 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 1 | me_natural_gas_combined_cycle | 279 | 275.12786 | 3.8721449 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 1 | ct_onshore_wind | 1635.2594 | 1637.5382 | -2.2788554 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 1 | me_onshore_wind | 0 | 14.609384 | -14.609384 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | energy_mwh | 1 | ma_natural_gas_combined_cycle | 68035655 | 67982595 | 53059.746 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | ct_natural_gas_combined_cycle | 43400569 | 43385465 | 15103.326 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | me_natural_gas_combined_cycle | 4547.2049 | 4226.809 | 320.39594 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | ct_onshore_wind | 5863838.5 | 5872010.2 | -8171.6946 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | me_onshore_wind | 0 | 60311.029 | -60311.029 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 1 | system_total | 1.1730461e+08 | 1.1730461e+08 | 0.74486563 | 1173046.1 | ok |  |
| perfect | B | capacity_end_mw | 2 | ma_natural_gas_combined_cycle | 15767 | 15780.171 | -13.171474 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 2 | ct_natural_gas_combined_cycle | 6382.9091 | 6367.8687 | 15.040384 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 2 | me_natural_gas_combined_cycle | 279 | 275.12786 | 3.8721449 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 2 | ct_onshore_wind | 1635.2594 | 1637.5382 | -2.2788554 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 2 | me_onshore_wind | 0 | 14.609384 | -14.609384 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | energy_mwh | 2 | ma_natural_gas_combined_cycle | 68035655 | 67982595 | 53059.746 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | ct_natural_gas_combined_cycle | 43400569 | 43385465 | 15103.326 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | me_natural_gas_combined_cycle | 4547.2049 | 4226.809 | 320.39594 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | ct_onshore_wind | 5863838.5 | 5872010.2 | -8171.6946 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | me_onshore_wind | 0 | 60311.029 | -60311.029 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 2 | system_total | 1.1730461e+08 | 1.1730461e+08 | 0.74486563 | 1173046.1 | ok |  |
| perfect | B | capacity_end_mw | 3 | ma_natural_gas_combined_cycle | 15767 | 15780.171 | -13.171474 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | ct_natural_gas_combined_cycle | 6382.9091 | 6367.8687 | 15.040384 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | me_natural_gas_combined_cycle | 279 | 275.12786 | 3.8721449 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | ct_onshore_wind | 1635.2594 | 1637.5382 | -2.2788554 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | capacity_end_mw | 3 | me_onshore_wind | 0 | 14.609384 | -14.609384 | 237.7 | ok | tol = 1 % of stage peak load |
| perfect | B | energy_mwh | 3 | ma_natural_gas_combined_cycle | 68035656 | 67982596 | 53059.746 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | ct_natural_gas_combined_cycle | 43400569 | 43385465 | 15103.326 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | me_natural_gas_combined_cycle | 4547.2049 | 4226.809 | 320.39594 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | ct_onshore_wind | 5863838.5 | 5872010.2 | -8171.6946 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | me_onshore_wind | 0 | 60311.029 | -60311.029 | 1173046.1 | ok | tol = 1 % of stage load; storage = discharge |
| perfect | B | energy_mwh | 3 | system_total | 1.1730461e+08 | 1.1730461e+08 | 0.74486566 | 1173046.1 | ok |  |
| myopic | A | capacity_end_mw | 1 | ma_natural_gas_combined_cycle | 15767 | 15767 | 0 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 1 | ct_natural_gas_combined_cycle | 6360.5925 | 6360.5925 | 1.8189894e-12 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 1 | me_natural_gas_combined_cycle | 279 | 279 | 0 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 1 | ct_onshore_wind | 1662.471 | 1662.471 | -2.2737368e-12 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | energy_mwh | 1 | ma_natural_gas_combined_cycle | 68044557 | 68044557 | 7.4505806e-08 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 1 | ct_natural_gas_combined_cycle | 43294074 | 43294074 | 7.4505806e-09 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 1 | me_natural_gas_combined_cycle | 4559.2519 | 4559.2519 | 6.3664629e-12 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 1 | ct_onshore_wind | 5961416.2 | 5961416.2 | -4.6566129e-09 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 1 | system_total | 1.1730461e+08 | 1.1730461e+08 | 7.4505806e-08 | 1173046.1 | PASS |  |
| myopic | A | capacity_end_mw | 2 | ma_natural_gas_combined_cycle | 15767 | 15767 | 0 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 2 | ct_natural_gas_combined_cycle | 6360.5925 | 6360.5925 | 1.8189894e-12 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 2 | me_natural_gas_combined_cycle | 279 | 279 | 0 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 2 | ct_onshore_wind | 1662.471 | 1662.471 | -2.2737368e-12 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | energy_mwh | 2 | ma_natural_gas_combined_cycle | 68044557 | 68044557 | 7.4505806e-08 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | ct_natural_gas_combined_cycle | 43294074 | 43294074 | 7.4505806e-09 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | me_natural_gas_combined_cycle | 4559.2519 | 4559.2519 | 5.4569682e-12 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | ct_onshore_wind | 5961416.2 | 5961416.2 | -4.6566129e-09 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 2 | system_total | 1.1730461e+08 | 1.1730461e+08 | 7.4505806e-08 | 1173046.1 | PASS |  |
| myopic | A | capacity_end_mw | 3 | ma_natural_gas_combined_cycle | 15767 | 15767 | 0 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 3 | ct_natural_gas_combined_cycle | 6360.5925 | 6360.5925 | 1.8189894e-12 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 3 | me_natural_gas_combined_cycle | 279 | 279 | 0 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | capacity_end_mw | 3 | ct_onshore_wind | 1662.471 | 1662.471 | -2.2737368e-12 | 237.7 | PASS | tol = 1 % of stage peak load |
| myopic | A | energy_mwh | 3 | ma_natural_gas_combined_cycle | 68044558 | 68044558 | -1.4901161e-08 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | ct_natural_gas_combined_cycle | 43294074 | 43294074 | 7.4505806e-09 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | me_natural_gas_combined_cycle | 4559.2519 | 4559.2519 | 6.3664629e-12 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | ct_onshore_wind | 5961416.2 | 5961416.2 | -4.6566129e-09 | 1173046.1 | PASS | tol = 1 % of stage load; storage = discharge |
| myopic | A | energy_mwh | 3 | system_total | 1.1730461e+08 | 1.1730461e+08 | -1.4901161e-08 | 1173046.1 | PASS |  |
