# G9-14: S1 + `online_proxy` on the fixed fleet (C9-1 item 1 as amended, C9-2 shown)

Runs: part `proxy` 52182900994 (4 jobs, commit af635d6); off and S1 twins from part `all` 52154614220; judge run 52183571615 (copied from the job log).
The judge job is red for two known lines outside this item: Q21 on the alternate year (evidence D) and the myopic `pool.identity` row of run
In the copied log the 13 `S1p Q…` lines of C9-2 were printed with the label `off` (label fixed in the judge after this run); relabelled here.
52154614220, fixed by G9-10a and green in run 52156647474 (evidence E). Every C9-1 and C9-2 line passes; all four proxy runs: health pass, UNEXPLAINED 0.

## Size and time (collect job tables; S1p of run 52182900994, twins of run 52154614220)

| job | set | curve | mode | status | blocks | rows | cols | nnz | build s | solve s | audit s | total s | solve / off | total / off | peak RSS MB | Z $/yr | Z_net $/yr | health | priced reserve h | payment $/yr |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rts_gmlc_px_cp_res-S1p-O2 | S1p | O2 | case | ok | 122 | 1,247,328 | 1,256,214 | 3,778,782 | 0.172 | 3.48 | 1.16 | 10.1 |  |  | 1,058 | 414,608,754 | 414,593,209 | pass 49 | 8,784 | 1,925,519 |
| rts_gmlc_px_res-S1p-O2 | S1p | O2 | case | ok | 122 | 1,300,032 | 1,361,623 | 3,963,246 | 0.484 | 3.9 | 2.48 | 12.7 |  |  | 1,127 | 415,170,860 | 415,154,684 | pass 49 | 8,784 | 2,342,666 |
| rts_gmlc_res-S1p-O2-c12 | S1p | O2 | rep12 | ok | 12 | 131,328 | 137,482 | 401,076 | 0.0466 | 1.94 | 0.937 | 6.54 |  |  | 339 | 403,524,610 | 403,508,479 | pass 49 warn 1 | 8,784 | 2,417,941 |
| rts_gmlc_res-S1p-O2-r0 | S1p | O2 | full | ok | 1 | 1,344,318 | 1,397,128 | 4,099,291 | 0.294 | 48.2 | 2.61 | 61.7 |  |  | 2,456 | 402,718,536 | 402,702,362 | pass 52 | 8,784 | 2,498,335 |
| rts_gmlc_px_cp_res-S1-O2 | S1 | O2 | case | ok | 122 | 913,536 | 1,256,214 | 3,111,198 | 0.178 | 3.55 | 1.33 | 11.6 | 1.45 | 1.51 | 949 | 413,289,361 | 413,276,541 | pass 48 | 0 | 13,169 |
| rts_gmlc_px_cp_res-off-na | off | na | case | ok | 122 | 904,752 | 904,854 | 2,426,046 | 0.104 | 2.45 | 0.755 | 7.65 | 1.00 | 1.00 | 769 | 413,276,541 | 413,276,541 | pass 36 |  |  |
| rts_gmlc_px_res-S1-O2 | S1 | O2 | case | ok | 122 | 957,456 | 1,361,623 | 3,278,094 | 0.363 | 3.14 | 1.67 | 10.7 | 0.85 | 0.93 | 1,013 | 413,397,684 | 413,385,158 | pass 48 | 0 | 12,818 |
| rts_gmlc_px_res-off-na | off | na | case | ok | 122 | 931,104 | 966,343 | 2,540,238 | 0.146 | 3.68 | 1.34 | 11.5 | 1.00 | 1.00 | 806 | 413,385,158 | 413,385,158 | pass 36 |  |  |
| rts_gmlc_res-S1-O2-c12 | S1 | O2 | rep12 | ok | 12 | 97,632 | 137,482 | 333,684 | 0.0458 | 1.57 | 0.727 | 5.54 | 0.95 | 0.98 | 333 | 401,687,335 | 401,674,811 | pass 48 warn 1 | 0 | 12,798 |
| rts_gmlc_res-S1-O2-r0 | S1 | O2 | full | ok | 1 | 1,001,742 | 1,397,128 | 3,414,139 | 0.461 | 47.8 | 2.42 | 60.7 | 7.30 | 3.78 | 2,012 | 400,801,677 | 400,789,152 | pass 51 | 0 | 12,816 |
| rts_gmlc_res-off-na-c12 | off | na | rep12 | ok | 12 | 95,040 | 98,602 | 261,108 | 0.0172 | 1.66 | 0.646 | 5.63 | 1.00 | 1.00 | 315 | 401,674,811 | 401,674,811 | pass 36 warn 1 |  |  |
| rts_gmlc_res-off-na-r0 | off | na | full | ok | 1 | 975,390 | 1,001,848 | 2,676,283 | 0.161 | 6.55 | 1.39 | 16.1 | 1.00 | 1.00 | 1,663 | 400,789,152 | 400,789,152 | pass 39 |  |  |

## C9-1 fixed fleet, 336-h window (rts_gmlc_px, rts_gmlc_px_cp; full-year runs cut to the window)

### Criterion 1: Z_off <= Z_S1 (<= Z_S3) (rel 1e-7; full-year Z_net of each run)
- **PASS** rts_gmlc_px: Z_off <= Z_S1: 413,385,157.86 vs 413,385,157.86; (Z_off - Z_S1)/Z_S1 = -2.019e-15
- **PASS** rts_gmlc_px: Z_S1 <= Z_S1p: 413,385,157.86 vs 415,154,684.13; (Z_S1 - Z_S1p)/Z_S1p = -4.262e-03
- **PASS** rts_gmlc_px_cp: Z_off <= Z_S1: 413,276,541.03 vs 413,276,541.03; (Z_off - Z_S1)/Z_S1 = -3.606e-15
- **PASS** rts_gmlc_px_cp: Z_S1 <= Z_S1p: 413,276,541.03 vs 414,593,209.39; (Z_S1 - Z_S1p)/Z_S1p = -3.176e-03

### Criterion 2: Gate 4 cost gap C1 <= stored, tech-share gaps G1 <= stored + 0.5 pp
- **REPORTED** rts_gmlc_px off: C1 = 7.0968 % vs stored 7.10 % (reproduction of the stored run, not judged); Z_our(window) = 23,879,956, C^PX_our = 25,704,132; C0 (Z_our <= C^PX) holds
- **REPORTED** rts_gmlc_px off: G1 abs gap pp / limit: coal 8.44/8.94, gas_cc 10.36/10.86, gas_ct 1.19/1.69, oil 0.02/0.52, nuclear 0.01/0.51, hydro 0.00/0.50, wind 0.60/1.10, pv 0.14/0.64, rtpv 0.00/0.50
- **PASS** rts_gmlc_px S1: C1 = 7.0968 % vs stored 7.10 %; Z_our(window) = 23,879,956, C^PX_our = 25,704,132; C0 (Z_our <= C^PX) holds
- **PASS** rts_gmlc_px S1: G1 abs gap pp / limit: coal 8.44/8.94, gas_cc 10.36/10.86, gas_ct 1.19/1.69, oil 0.02/0.52, nuclear 0.01/0.51, hydro 0.00/0.50, wind 0.60/1.10, pv 0.14/0.64, rtpv 0.00/0.50
- **PASS** rts_gmlc_px S1p: C1 = 6.9747 % vs stored 7.10 %; Z_our(window) = 23,911,339, C^PX_our = 25,704,132; C0 (Z_our <= C^PX) holds
- **PASS** rts_gmlc_px S1p: G1 abs gap pp / limit: coal 8.12/8.94, gas_cc 10.46/10.86, gas_ct 1.60/1.69, oil 0.02/0.52, nuclear 0.01/0.51, hydro 0.00/0.50, wind 0.60/1.10, pv 0.14/0.64, rtpv 0.00/0.50
- **REPORTED** rts_gmlc_px_cp off: C1 = 7.1360 % vs stored 7.14 % (reproduction of the stored run, not judged); Z_our(window) = 23,879,956, C^PX_our = 25,714,970; C0 (Z_our <= C^PX) holds
- **REPORTED** rts_gmlc_px_cp off: G1 abs gap pp / limit: coal 8.37/8.87, gas_cc 10.29/10.79, gas_ct 1.18/1.68, oil 0.02/0.52, nuclear 0.01/0.51, hydro 0.00/0.50, wind 0.55/1.05, pv 0.19/0.69, rtpv 0.00/0.50
- **PASS** rts_gmlc_px_cp S1: C1 = 7.1360 % vs stored 7.14 %; Z_our(window) = 23,879,956, C^PX_our = 25,714,970; C0 (Z_our <= C^PX) holds
- **PASS** rts_gmlc_px_cp S1: G1 abs gap pp / limit: coal 8.37/8.87, gas_cc 10.29/10.79, gas_ct 1.18/1.68, oil 0.02/0.52, nuclear 0.01/0.51, hydro 0.00/0.50, wind 0.55/1.05, pv 0.19/0.69, rtpv 0.00/0.50
- **PASS** rts_gmlc_px_cp S1p: C1 = 7.0482 % vs stored 7.14 %; Z_our(window) = 23,902,531, C^PX_our = 25,714,970; C0 (Z_our <= C^PX) holds
- **PASS** rts_gmlc_px_cp S1p: G1 abs gap pp / limit: coal 8.06/8.87, gas_cc 10.24/10.79, gas_ct 1.45/1.68, oil 0.02/0.52, nuclear 0.01/0.51, hydro 0.00/0.50, wind 0.55/1.05, pv 0.19/0.69, rtpv 0.00/0.50

### Criterion 3: unserved energy 0 (window)
- **REPORTED** rts_gmlc_px off: unserved 0 MWh in the window, 0 MWh in the year
- **PASS** rts_gmlc_px S1: unserved 0 MWh in the window, 0 MWh in the year
- **PASS** rts_gmlc_px S1p: unserved 0 MWh in the window, 0 MWh in the year
- **REPORTED** rts_gmlc_px_cp off: unserved 0 MWh in the window, 0 MWh in the year
- **PASS** rts_gmlc_px_cp S1: unserved 0 MWh in the window, 0 MWh in the year
- **PASS** rts_gmlc_px_cp S1p: unserved 0 MWh in the window, 0 MWh in the year

### Reported: PLEXOS price comparison (window, $/MWh), label `expected gap: UC`
- **REPORTED** rts_gmlc_px off (expected gap: UC): load-weighted mean 25.8799 (mean_lo 25.8799, mean_hi 25.8799); simple area mean 25.5913 (mean_lo 25.5913, mean_hi 25.5913) vs PLEXOS 21.7859; ours q05 22.18, q50 25.41, q95 28.53, q99 28.59; PLEXOS q05 0.00, q50 22.58, q95 33.95, q99 87.37
- **REPORTED** rts_gmlc_px S1 (expected gap: UC): load-weighted mean 25.8799 (mean_lo 25.8799, mean_hi 25.8799); simple area mean 25.5913 (mean_lo 25.5913, mean_hi 25.5913) vs PLEXOS 21.7859; ours q05 22.18, q50 25.41, q95 28.53, q99 28.59; PLEXOS q05 0.00, q50 22.58, q95 33.95, q99 87.37
- **REPORTED** rts_gmlc_px S1p (expected gap: UC): load-weighted mean 25.8505 (mean_lo 25.7558, mean_hi 25.9721); simple area mean 25.5653 (mean_lo 25.4684, mean_hi 25.6833) vs PLEXOS 21.7859; ours q05 22.18, q50 25.61, q95 28.53, q99 28.59; PLEXOS q05 0.00, q50 22.58, q95 33.95, q99 87.37
- **REPORTED** rts_gmlc_px_cp off (expected gap: UC): load-weighted mean 25.8799 (mean_lo 25.8799, mean_hi 25.8799); simple area mean 25.5913 (mean_lo 25.5913, mean_hi 25.5913) vs PLEXOS 21.9020; ours q05 22.18, q50 25.41, q95 28.53, q99 28.59; PLEXOS q05 0.00, q50 22.65, q95 33.95, q99 98.07
- **REPORTED** rts_gmlc_px_cp S1 (expected gap: UC): load-weighted mean 25.8799 (mean_lo 25.8799, mean_hi 25.8799); simple area mean 25.5913 (mean_lo 25.5913, mean_hi 25.5913) vs PLEXOS 21.9020; ours q05 22.18, q50 25.41, q95 28.53, q99 28.59; PLEXOS q05 0.00, q50 22.65, q95 33.95, q99 98.07
- **REPORTED** rts_gmlc_px_cp S1p (expected gap: UC): load-weighted mean 25.8652 (mean_lo 25.7506, mean_hi 26.0447); simple area mean 25.5808 (mean_lo 25.4627, mean_hi 25.7630) vs PLEXOS 21.9020; ours q05 22.26, q50 25.41, q95 28.53, q99 28.59; PLEXOS q05 0.00, q50 22.65, q95 33.95, q99 98.07

### Reported: priced hours (lambda > theta) and reserve awards by tech (full year of the run)
- **REPORTED** rts_gmlc_px S1: lambda > 0.025 in 0 weighted h (0.000 %) (below 0.1 %); mean award MW by tech spin_up: coal 1.1, gas_ct 0.3, oil_ct 140.1
- **REPORTED** rts_gmlc_px S1p: lambda > 0.025 in 8784 weighted h (100.000 %); mean award MW by tech spin_up: coal 73.4, gas_cc 35.8, gas_ct 32.2
- **REPORTED** rts_gmlc_px_cp S1: lambda > 0.025 in 0 weighted h (0.000 %) (below 0.1 %); mean award MW by tech spin_up: coal 7.0, gas_cc 26.6, gas_ct 28.3, oil_ct 79.5
- **REPORTED** rts_gmlc_px_cp S1p: lambda > 0.025 in 8784 weighted h (100.000 %); mean award MW by tech spin_up: coal 81.1, gas_cc 36.5, gas_ct 23.8
- **NOT RUN** sensitivity with VRE eligible: not run (the eligibility table marks VRE ineligible with capability 0; no VRE capability data or case yet)

## C9-2 fixed fleet, full year (rts_gmlc: C(12) vs full chronology R0)

### Reserve binding (vacuity: priced hours, lambda > theta, in < 0.1 % of hours) and Q21 value over priced hours
- **REPORTED** S1 r0: lambda > 0.025 in 0 weighted h (0.000 %); Q21 value 0 $/yr
- **REPORTED** S1 c12: lambda > 0.025 in 0 weighted h (0.000 %); Q21 value 0 $/yr
  - S1 is VACUOUS: a plumbing check, not evidence of value
- **REPORTED** S1p r0: lambda > 0.025 in 8784 weighted h (100.000 %); Q21 value 2,496,382 $/yr
- **REPORTED** S1p c12: lambda > 0.025 in 8784 weighted h (100.000 %); Q21 value 2,415,888 $/yr
  - S1p is not vacuous

### Criterion 4: Gate 5 Q-metrics at their thresholds, S1 (S3 where run; off shown, not judged)
- **REPORTED** off Q1 variable cost: 0.0022 (limit 0.02) [within limit]
- **REPORTED** off Q4 net-load duration W1: 0.0237 (limit 0.03) [within limit]
- **REPORTED** off Q5 peak net load: 0.0000 (limit 0.01) [within limit]
- **REPORTED** off Q6 generation share pp: max 0.4600 (limit 2.0) [within limit]
- **REPORTED** off Q7 trimmed PDC W1/mean: max 0.0109 (limit 0.05) [within limit]
- **REPORTED** off Q8 monthly on/off-peak MAE: 0.0292 (limit 0.05) [within limit]
- **REPORTED** off Q9 daily spread: bias -0.0393 (15 %), r 0.9758 (>= 0.80) [within limit]
- **REPORTED** off Q10 marginal fuel pp: 0.907 (limit 5.0) [within limit]
- **REPORTED** off Q11 storage revenue: no storage resource above the 0.1 % revenue floor [within limit]
- **REPORTED** off Q12 storage cycles: no storage resource above the 0.1 % revenue floor [within limit]
- **REPORTED** off Q13 unserved: C 0 MWh, R0 0 MWh [within limit]
- **REPORTED** off Q14 correlation: 0.0662 (limit 0.1) [within limit]
- **PASS** S1 Q1 variable cost: 0.0022 (limit 0.02) (vacuous)
- **PASS** S1 Q4 net-load duration W1: 0.0237 (limit 0.03) (vacuous)
- **PASS** S1 Q5 peak net load: 0.0000 (limit 0.01) (vacuous)
- **PASS** S1 Q6 generation share pp: max 0.4600 (limit 2.0) (vacuous)
- **PASS** S1 Q7 trimmed PDC W1/mean: max 0.0109 (limit 0.05) (vacuous)
- **PASS** S1 Q8 monthly on/off-peak MAE: 0.0292 (limit 0.05) (vacuous)
- **PASS** S1 Q9 daily spread: bias -0.0393 (15 %), r 0.9758 (>= 0.80) (vacuous)
- **PASS** S1 Q10 marginal fuel pp: 0.888 (limit 5.0) (vacuous)
- **PASS** S1 Q11 storage revenue: no storage resource above the 0.1 % revenue floor (vacuous)
- **PASS** S1 Q12 storage cycles: no storage resource above the 0.1 % revenue floor (vacuous)
- **PASS** S1 Q13 unserved: C 0 MWh, R0 0 MWh (vacuous)
- **PASS** S1 Q14 correlation: 0.0662 (limit 0.1) (vacuous)
- **REPORTED** S1p Q1 variable cost: 0.0020 (limit 0.02) [within limit]
- **REPORTED** S1p Q4 net-load duration W1: 0.0237 (limit 0.03) [within limit]
- **REPORTED** S1p Q5 peak net load: 0.0000 (limit 0.01) [within limit]
- **REPORTED** S1p Q6 generation share pp: max 0.4360 (limit 2.0) [within limit]
- **REPORTED** S1p Q7 trimmed PDC W1/mean: max 0.0125 (limit 0.05) [within limit]
- **REPORTED** S1p Q8 monthly on/off-peak MAE: 0.0283 (limit 0.05) [within limit]
- **REPORTED** S1p Q9 daily spread: bias -0.0582 (15 %), r 0.9745 (>= 0.80) [within limit]
- **REPORTED** S1p Q10 marginal fuel pp: 1.360 (limit 5.0) [within limit]
- **REPORTED** S1p Q11 storage revenue: max rel 0.0377 (limit 0.1), 1 judged [within limit]
- **REPORTED** S1p Q12 storage cycles: max rel 0.2000 (limit 0.1), 1 judged [outside limit]
- **REPORTED** S1p Q13 unserved: C 0 MWh, R0 0 MWh [within limit]
- **REPORTED** S1p Q14 correlation: 0.0662 (limit 0.1) [within limit]

### Criterion 5 (reported): weighted price duration curve against the reference PDC (R0, reserves off)

System (load-weighted) price, $/MWh. mean_lo / mean_hi: ends of the non-unique hours; top 1 % / 5 %: mean of the highest-priced weighted hours.

| run | W1 | W1 / ref mean | mean | mean_lo | mean_hi | top 1 % | top 5 % |
|---|---|---|---|---|---|---|---|
| off r0 | 0.0000 | 0.0000 | 22.5304 | 22.5304 | 22.5304 | 28.658 | 28.560 |
| off c12 | 0.2306 | 0.0105 | 22.6189 | 22.6189 | 22.6189 | 28.605 | 28.554 |
| S1 r0 | 0.0000 | 0.0000 | 22.5304 | 22.5304 | 22.5304 | 28.658 | 28.560 |
| S1 c12 | 0.2306 | 0.0105 | 22.6189 | 22.6189 | 22.6189 | 28.605 | 28.554 |
| S1p r0 | 0.2199 | 0.0100 | 22.3813 | 22.3098 | 22.4570 | 28.677 | 28.547 |
| S1p c12 | 0.1711 | 0.0078 | 22.5064 | 22.4305 | 22.5943 | 28.611 | 28.539 |

- **REPORTED** PDC table above

Hours by price-setter class (energy, weighted h/yr, mean over zones):

| class | off r0 | off c12 | S1 r0 | S1 c12 | S1p r0 | S1p c12 |
|---|---|---|---|---|---|---|
| CAPACITY_RENT | 0.0 | 0.0 | 0.0 | 0.0 | 1,523.0 | 1,652.0 |
| MARGINAL_UNIT | 8,565.3 | 8,497.0 | 8,564.7 | 8,487.0 | 6,953.0 | 6,849.0 |
| STORAGE_CH | 126.0 | 205.0 | 123.7 | 215.0 | 125.3 | 151.0 |
| STORAGE_DIS | 92.7 | 82.0 | 95.7 | 82.0 | 137.7 | 68.0 |
| TIE_AT_BOUND | 0.0 | 0.0 | 0.0 | 0.0 | 45.0 | 64.0 |
