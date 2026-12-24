# Gate 7 evidence (verifier, G7-8)

Spec basis: `docs/gates/gate-7.md` §4 C7-1, §5 D7-1 / D7-6 / D7-7, §7; `docs/formulation.md` §7.0, §7.9 (F-0.8). Judge:
`scripts/g7_8_judge.py` (read-only, no `capex` import). Workflows: `gate7-multiyear.yml` run **51544367252** (gate-7 `bd01542`; C7-1,
PRM-on X run, D7-7, fresh X0), `gate7-d77-control.yml` run **51545730673** (D7-7 with presolve off, D7-1 re-judge). The judge runs
inside Actions because the session cannot download artifacts (DECISIONS 91). All data are stylised `assumed / low` test data.

## Summary of verdicts
| Criterion | Verdict |
|---|---|
| A: toys, identity, health, mutations (fast tier) | PASS (127 + 38 tests) |
| B: T7p/T7q, inert, M28/M29 | PASS (31 tests) |
| C7-1 item 1: health, UNEXPLAINED = 0 every year, `capacity_price.unexplained` = 0 | PASS both variants |
| C7-1 item 2: PV zero profit per vintage, C1-C9, L1 | PASS both variants |
| C7-1 item 3: year collapse (Z, system totals by tech and vintage) | PASS (Z rel 6.0e-15) |
| C7-1 item 4: size bound and solve <= 60 min | PASS (max wall 5.8 min) |
| D7-6 memory <= 5 GiB | PASS (max 2.61 GiB) |
| D7-7 PRM-off X-family regression, as worded (default solver) | **FAIL** 5 of 6; all six PASS with presolve off (solver degeneracy, not the code) |
| D7-7 PRM-on run | reported: USE_FY = 0 with PRM alone |
| D7-1 (Actions timings read) | **findings:** `_tr4` 1.65x, `_tr8` 1.36x slower with presolve; `nodal` health fail (UNEXPLAINED, loop_alpha) |

## A. Identity, toys, health, mutations (fast tier, re-run in this session)
| File | Result | Covers |
|---|---|---|
| `tests/test_g7_3_multiyear.py` | 127 passed | toys T7b, c, d, e, g, h, i vs closed forms; T7a (`single` byte-identical to F-0.7; `multi` N = 1 same LP, Z bit-identical); health (a)-(f); mutations M25 (survival), M26 (omega on `cap_acc`), M27 (PVA offset) each caught; loader rejects |
| `tests/test_g7_4b_my_outputs.py` | 38 passed | `multi` outputs by vintage and year, storage PV zero profit, certificates and build ranges per vintage, `my.omega_ratio`, perturbed cost fails `my.zero_profit` |
| `tests/test_g7_5_ra_prm.py` | 31 passed | see B |

No test was changed in G7-8. T7a on the X-family at RTS scale is judged through D7-7 (section D).

## B. `ra.prm` toys and mutations
`tests/test_g7_5_ra_prm.py`, 31 passed, no xfail left: T7p-off / a / b / c (precheck `DataError` naming year and deficit), T7q
(multi-year PRM), inert case (`PRM_SLACK`, Z = off), switch off with `elcc_class` present, loader rejects, mutations M28
(accreditation basis / year; architecture-spec "M11") and M29 (existing-fleet credit omitted; "M12") caught by `prm.recompute`
(M29 also by zero profit). **PASS.**

## C. C7-1 `rts_gmlc_x_my` and `_my_prm` (N = 16, k = 4; 2025/30/35 + tail 2040; rho 7%)
**Results are reported to 2035**; the 2040 builds (tail vintage) are distorted by the horizon end (design O3). Verdicts: every item
of C7-1 passes for both variants (health, UNEXPLAINED = 0 every year, `capacity_price.unexplained` = 0, per-vintage PV zero profit,
C1-C9 and L1, collapse, size bound, solve time). The only warn is `ts.fit` (known, 16-period fit). Degeneracy note
(DECISIONS 110): zone splits of builds are not unique; only system totals are meaningful across runs.

#### C7-1 run records (peak RSS is the child process's ru_maxrss, the figure /usr/bin/time -v prints)

| run | exit | solve s | wall s | peak RSS GiB | rows | cols | nnz | health | Z |
|---|---|---|---|---|---|---|---|---|---|
| c71.collapse | 0 | 103.9 | 118.0 | 1.36 | 792500 | 795148 | 1805512 | warn | 6,718,098,645.35 |
| c71.my | 0 | 264.6 | 285.1 | 1.37 | 792500 | 795148 | 1805644 | warn | 22,432,140,782.58 |
| c71.my_perp | 0 | 335.3 | 349.4 | 1.36 | 792500 | 795148 | 1805644 | warn | 31,343,451,949.54 |
| c71.my_r05 | 0 | 259.2 | 273.9 | 1.33 | 792500 | 795148 | 1805644 | warn | 26,298,221,420.39 |
| c71.my_r09 | 0 | 306.8 | 322.2 | 1.37 | 792500 | 795148 | 1805644 | warn | 19,404,959,555.19 |
| c71.prm | 0 | 97.0 | 107.9 | 1.36 | 792504 | 795148 | 1805712 | warn | 28,097,021,823.53 |
| c71.prm_perp | 0 | 208.4 | 222.8 | 1.36 | 792504 | 795148 | 1805712 | warn | 38,132,374,753.78 |
| c71.prm_r05 | 0 | 179.0 | 199.5 | 1.37 | 792504 | 795148 | 1805712 | warn | 32,878,770,541.49 |
| c71.prm_r09 | 0 | 162.6 | 177.9 | 1.32 | 792504 | 795148 | 1805712 | warn | 24,348,585,301.09 |
| c71.single16 | 0 | 10.8 | 16.9 | 0.50 | 198102 | 198764 | 571411 | warn | 1,679,524,661.34 |
| xprm.k0.FY16 | 0 | 7.8 | 28.0 | 2.11 | 1265262 | 1291753 | 3544736 | pass | 1,240,047,752.26 |
| xprm.k0.X16 | 0 | 9.7 | 17.3 | 0.50 | 198103 | 198764 | 569943 | warn | 2,141,209,316.08 |
| xprm.k4.FY16 | 0 | 5.3 | 18.9 | 2.13 | 1265262 | 1291753 | 3544736 | pass | 1,240,194,067.84 |
| xprm.k4.X16 | 0 | 5.7 | 10.9 | 0.50 | 198103 | 198764 | 571428 | warn | 2,144,082,634.51 |

D7-6: max peak RSS 2.13 GiB (target <= 5.0, warn 4.0) PASS

#### Judged: rts_gmlc_x_my

1. Health / UNEXPLAINED: PASS. health rows 44: fail 0, warn ['ts.fit']; UNEXPLAINED hours per year {2025: 0, 2030: 0, 2035: 0, 2040: 0}

2. Independent recompute: PASS
- c_(r,v) from case data (own CRF / PVA / Omega closed forms) vs builds.c_pv_usd, 92 build columns: worst rel 4.4e-16 (1e-12) PASS
- capacity accounting K0 + surviving vintages vs capacity_by_year (632 rows): worst 4.5e-13 MW (1e-6) PASS
- objective decomposition: sum of pv_cost_by_year vs Z = 22,432,140,782.58: rel 3.1e-15 (1e-9) PASS
- energy balance: max |bal_residual_mw| 8.2e-12 PASS
- PV zero profit per vintage (rent vs own c): TH/VRE worst 2.8e-15; all interior columns incl. storage gap (builds.zero_profit_gap_rel) 2.8e-15 (1e-6) PASS
- own zero profit from the price output (R = sum w max(0, lmp - MC); TH candidate vintages 24, interior 16): worst |gap| interior / positive gap at zero 2.6e-15 (1e-6) PASS

   Certificates C1-C9 / L1 (health family build): build.dual_objective pass (1.2e-14), build.zero_profit_data pass (3.0e-15), build.bound_rent pass (4.6e-16), build.cost_recompute pass (3.0e-16), build.revenue_identity_data pass (6.7e-16), build.reduced_cost pass (3.0e-15), build.money_closure pass (1.4e-15), build.solver_infeas pass (6.8e-13), build.linear pass (0.0e+00)

   Solve on Actions <= 60 min: wall 4.8 min PASS

##### Builds by vintage, system total (MW; MWh on E rows)

| col | 2025 | 2030 | 2035 | 2040 |
|---|---|---|---|---|
| battery_4h E (MWh) | 0.0 | 0.0 | 0.0 | 0.0 |
| battery_4h P | 0.0 | 0.0 | 0.0 | 0.0 |
| gas_cc | 944.4 | 645.9 | 686.6 | 649.5 |
| gas_ct | 2,227.2 | 161.7 | 189.7 | 272.0 |
| ldes_100h E (MWh) | 0.0 | 0.0 | 0.0 | 0.0 |
| ldes_100h P | 0.0 | 0.0 | 0.0 | 0.0 |
| solar_pv | 0.0 | 0.0 | 0.0 | 503.9 |
| wind | 0.0 | 0.0 | 0.0 | 0.0 |

##### Builds by vintage and zone (non-zero rows)

| col | zone | 2025 | 2030 | 2035 | 2040 |
|---|---|---|---|---|---|
| gas_cc | r1 | 0.0 | 159.6 | 0.0 | 136.4 |
| gas_cc | r2 | 944.4 | 465.3 | 457.0 | 381.7 |
| gas_cc | r3 | 0.0 | 21.0 | 229.6 | 131.5 |
| gas_ct | r1 | 595.0 | 0.0 | 0.0 | 73.2 |
| gas_ct | r2 | 837.6 | 0.0 | 0.0 | 0.0 |
| gas_ct | r3 | 794.6 | 161.7 | 189.7 | 198.9 |
| solar_pv | r3 | 0.0 | 0.0 | 0.0 | 503.9 |

##### Capacity mix, ICAP MW (all resources)

| tech | 2025 | 2030 | 2035 | 2040 |
|---|---|---|---|---|
| battery_4h | 0.0 | 0.0 | 0.0 | 0.0 |
| coal | 700.0 | 700.0 | 700.0 | 700.0 |
| csp | 200.0 | 200.0 | 200.0 | 200.0 |
| gas_cc | 4,494.4 | 5,140.3 | 5,826.9 | 6,476.3 |
| gas_ct | 3,712.2 | 3,874.0 | 4,063.7 | 4,335.7 |
| hydro | 1,000.0 | 1,000.0 | 1,000.0 | 1,000.0 |
| ldes_100h | 0.0 | 0.0 | 0.0 | 0.0 |
| nuclear | 400.0 | 400.0 | 400.0 | 400.0 |
| oil_ct | 240.0 | 240.0 | 240.0 | 240.0 |
| solar_pv | 1,554.5 | 1,554.5 | 1,554.5 | 2,058.4 |
| solar_rtpv | 1,161.4 | 1,161.4 | 1,161.4 | 1,161.4 |
| storage | 50.0 | 50.0 | 50.0 | 50.0 |
| wind | 2,507.9 | 2,507.9 | 2,507.9 | 2,507.9 |

##### Price duration curve per year (all zones, hour-weighted)

| year | load-wtd mean $/MWh | p10 | p50 | p90 | p99 | max | zone-h at >= VOLL (h/yr per zone) | USE MWh |
|---|---|---|---|---|---|---|---|---|
| 2025 | 53.5 | 27.9 | 28.9 | 43.3 | 43.3 | 10,000.0 | 13.0 | 928.8 |
| 2030 | 53.0 | 27.9 | 28.6 | 43.3 | 43.3 | 10,000.0 | 12.0 | 1,067.3 |
| 2035 | 52.7 | 27.9 | 28.6 | 43.3 | 43.3 | 10,000.0 | 12.0 | 1,397.2 |
| 2040 | 51.8 | 27.9 | 28.6 | 43.3 | 43.3 | 10,000.0 | 12.0 | 1,210.7 |

##### PV cost by year ($)

| component | 2025 | 2030 | 2035 | 2040 |
|---|---|---|---|---|
| fom | 368,580,255 | 336,050,347 | 296,112,541 | 264,908,870 |
| inv | 1,557,888,559 | 1,414,846,485 | 1,238,432,646 | 1,106,055,686 |
| use | 40,747,951 | 33,385,491 | 31,159,875 | 19,252,098 |
| var | 5,401,307,087 | 4,292,536,150 | 3,400,686,889 | 2,630,189,852 |
| z0 | 0 | 0 | 0 | 0 |

#### Judged: rts_gmlc_x_my_prm

1. Health / UNEXPLAINED: PASS. health rows 47: fail 0, warn ['ts.fit']; UNEXPLAINED hours per year {2025: 0, 2030: 0, 2035: 0, 2040: 0}; capacity_price UNEXPLAINED area-years 0

2. Independent recompute: PASS
- c_(r,v) from case data (own CRF / PVA / Omega closed forms) vs builds.c_pv_usd, 92 build columns: worst rel 4.4e-16 (1e-12) PASS
- capacity accounting K0 + surviving vintages vs capacity_by_year (632 rows): worst 1.1e-13 MW (1e-6) PASS
- objective decomposition: sum of pv_cost_by_year vs Z = 28,097,021,823.53: rel 1.6e-15 (1e-9) PASS
- energy balance: max |bal_residual_mw| 5.5e-12 PASS
- prm own recompute (ELCC x ICAP, storage on P): 2025: UCAP 10,811.3 vs Req 10,811.3 (slack 0.0e+00), kappa 224,567 PASS; 2030: UCAP 11,896.7 vs Req 11,896.7 (slack 3.6e-12), kappa 192,804 PASS; 2035: UCAP 12,816.2 vs Req 12,816.2 (slack 3.6e-12), kappa 190,272 PASS; 2040: UCAP 13,806.6 vs Req 13,806.6 (slack 5.5e-12), kappa 179,664 PASS
- PV zero profit per vintage (rent vs own c): TH/VRE worst 2.8e-15; all interior columns incl. storage gap (builds.zero_profit_gap_rel) 2.8e-15 (1e-6) PASS
- own zero profit from the price output (R = sum w max(0, lmp - MC) + eps kappa; TH candidate vintages 24, interior 9): worst |gap| interior / positive gap at zero 2.6e-15 (1e-6) PASS

   Certificates C1-C9 / L1 (health family build): build.dual_objective pass (1.2e-15), build.zero_profit_data pass (3.0e-15), build.bound_rent pass (1.1e-15), build.cost_recompute pass (3.0e-16), build.revenue_identity_data pass (6.3e-10), build.reduced_cost pass (3.0e-15), build.money_closure pass (2.0e-15), build.solver_infeas pass (1.7e-12), build.linear pass (0.0e+00)

   Solve on Actions <= 60 min: wall 1.8 min PASS

##### Builds by vintage, system total (MW; MWh on E rows)

| col | 2025 | 2030 | 2035 | 2040 |
|---|---|---|---|---|
| battery_4h E (MWh) | 0.0 | 0.0 | 0.0 | 0.0 |
| battery_4h P | 0.0 | 0.0 | 0.0 | 0.0 |
| gas_cc | 3,728.5 | 0.0 | 503.6 | 3.0 |
| gas_ct | 2,780.5 | 1,047.5 | 786.0 | 0.0 |
| ldes_100h E (MWh) | 0.0 | 0.0 | 0.0 | 0.0 |
| ldes_100h P | 0.0 | 0.0 | 0.0 | 0.0 |
| solar_pv | 0.0 | 0.0 | 0.0 | 645.6 |
| wind | 0.0 | 0.0 | 0.0 | 2,716.3 |

##### Builds by vintage and zone (non-zero rows)

| col | zone | 2025 | 2030 | 2035 | 2040 |
|---|---|---|---|---|---|
| gas_cc | r1 | 380.0 | 0.0 | 224.1 | 3.0 |
| gas_cc | r2 | 2,330.6 | 0.0 | 279.5 | 0.0 |
| gas_cc | r3 | 1,017.9 | 0.0 | 0.0 | 0.0 |
| gas_ct | r1 | 0.0 | 0.0 | 786.0 | 0.0 |
| gas_ct | r2 | 0.0 | 1,047.5 | 0.0 | 0.0 |
| gas_ct | r3 | 2,780.5 | 0.0 | 0.0 | 0.0 |
| solar_pv | r3 | 0.0 | 0.0 | 0.0 | 645.6 |
| wind | r1 | 0.0 | 0.0 | 0.0 | 2,716.3 |

##### Capacity mix, ICAP MW (all resources)

| tech | 2025 | 2030 | 2035 | 2040 |
|---|---|---|---|---|
| battery_4h | 0.0 | 0.0 | 0.0 | 0.0 |
| coal | 700.0 | 700.0 | 700.0 | 700.0 |
| csp | 200.0 | 200.0 | 200.0 | 200.0 |
| gas_cc | 7,278.5 | 7,278.5 | 7,782.1 | 7,785.1 |
| gas_ct | 4,265.5 | 5,313.1 | 6,099.1 | 6,099.1 |
| hydro | 1,000.0 | 1,000.0 | 1,000.0 | 1,000.0 |
| ldes_100h | 0.0 | 0.0 | 0.0 | 0.0 |
| nuclear | 400.0 | 400.0 | 400.0 | 400.0 |
| oil_ct | 240.0 | 240.0 | 240.0 | 240.0 |
| solar_pv | 1,554.5 | 1,554.5 | 1,554.5 | 2,200.1 |
| solar_rtpv | 1,161.4 | 1,161.4 | 1,161.4 | 1,161.4 |
| storage | 50.0 | 50.0 | 50.0 | 50.0 |
| wind | 2,507.9 | 2,507.9 | 2,507.9 | 5,224.2 |

##### Price duration curve per year (all zones, hour-weighted)

| year | load-wtd mean $/MWh | p10 | p50 | p90 | p99 | max | zone-h at >= VOLL (h/yr per zone) | USE MWh |
|---|---|---|---|---|---|---|---|---|
| 2025 | 28.1 | 27.9 | 27.9 | 28.6 | 29.5 | 39.5 | 0.0 | 0.0 |
| 2030 | 28.5 | 27.9 | 27.9 | 28.6 | 36.9 | 43.3 | 0.0 | 0.0 |
| 2035 | 28.7 | 27.9 | 27.9 | 28.9 | 43.3 | 43.3 | 0.0 | 0.0 |
| 2040 | 28.9 | 27.6 | 27.9 | 29.5 | 43.3 | 43.3 | 0.0 | 0.0 |

##### Capacity price kappa_y

| year | kappa_mw_yr | kappa_mw_day | class | kappa_lo | kappa_hi | req_mw | ucap_mw | setter_ids |
|---|---|---|---|---|---|---|---|---|
| 2025 | 224,566.6 | 615.3 | PRM_MARGINAL_BUILD | nan | nan | 10,811.3 | 10,811.3 | x_r1_gas_cc@2025;x_r2_gas_cc@2025;x_r3_gas_cc@2025;x_r3_gas_ct@2025 |
| 2030 | 192,803.7 | 528.2 | PRM_MARGINAL_BUILD | nan | nan | 11,896.7 | 11,896.7 | x_r1_gas_cc@2025;x_r2_gas_cc@2025;x_r2_gas_ct@2030;x_r3_gas_cc@2025;x_r3_gas_ct@2025 |
| 2035 | 190,272.2 | 521.3 | PRM_MARGINAL_BUILD | nan | nan | 12,816.2 | 12,816.2 | x_r1_gas_cc@2025;x_r1_gas_cc@2035;x_r1_gas_ct@2035;x_r2_gas_cc@2025;x_r2_gas_cc@2035;x_r2_gas_ct@2030;x_r3_gas_cc@2025;x_r3_gas_ct@2025 |
| 2040 | 179,664.5 | 490.9 | PRM_MARGINAL_BUILD | nan | nan | 13,806.6 | 13,806.6 | x_r1_gas_cc@2025;x_r1_gas_cc@2035;x_r1_gas_cc@2040;x_r1_gas_ct@2035;x_r1_wind@2040;x_r2_gas_cc@2025;x_r2_gas_cc@2035;x_r2_gas_ct@2030;x_r3_gas_cc@2025;x_r3_gas_ct@2025;x_r3_solar_pv@2040 |

##### PV cost by year ($)

| component | 2025 | 2030 | 2035 | 2040 |
|---|---|---|---|---|
| fom | 795,699,260 | 649,240,701 | 540,420,224 | 508,361,805 |
| inv | 3,387,100,384 | 2,747,934,774 | 2,271,286,025 | 2,184,229,734 |
| use | 0 | 0 | 0 | 0 |
| var | 5,263,522,283 | 4,198,521,801 | 3,334,467,945 | 2,216,236,888 |
| z0 | 0 | 0 | 0 | 0 |

#### 3. Year-collapse check (collapse vs 4 x rts_gmlc_x X(16) k = 4)

- Z collapse 6,718,098,645.35; 4 x Z single 6,718,098,645.35; rel 5.96e-15 (1e-9) PASS
- collapse health: PASS health rows 44: fail 0, warn ['ts.fit']; UNEXPLAINED hours per year {2025: 0, 2026: 0, 2027: 0, 2028: 0}
- builds, system total by tech and vintage vs single (rel, floor 1 MW): worst 4.15e-16 (1e-6) PASS

| tech/col | single X(16) | 2025 | 2026 | 2027 | 2028 |
|---|---|---|---|---|---|
| gas_cc x | 983.251 | 983.251 | 983.251 | 983.251 | 983.251 |
| gas_ct x | 2,189.674 | 2,189.674 | 2,189.674 | 2,189.674 | 2,189.674 |
| solar_pv x | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| wind x | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| battery_4h xP | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| ldes_100h xP | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| battery_4h xE | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| ldes_100h xE | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |

- per-zone builds (not judged, DECISIONS 110: degenerate across zones): largest |collapse - single| 957.0 MW

### 4. Size bound (C7-1 item 4, N = 4)
|R^cand| = 23 build columns of the single-year LP (11 `x` for TH/VRE, 6 `xP`, 6 `xE`; formulation §7.0.3). (The job-log table of
run 51544367252 used 17, the combined `build_cert` rows; that was a judge error, fixed in the script. Numbers below are the
corrected arithmetic on the same run records.)

| variant | multi rows / cols / nnz | single-year rows / cols / nnz | limits rows / cols / nnz | verdict |
|---|---|---|---|---|
| `_my` | 792,500 / 795,148 / 1,805,644 | 198,102 / 198,764 / 571,411 | 792,592 / 795,240 / 2,285,966 | PASS |
| `_my_collapse` | 792,500 / 795,148 / 1,805,512 | same | same | PASS |
| `_my_prm` | 792,504 / 795,148 / 1,805,712 | 198,103 / 198,764 / 571,428 (PRM on) | 792,596 / 795,240 / 2,286,034 | PASS |

Formulation §7.0.3's tighter rows bound (N x single + N |R^cand| = 792,500 for `_my`; 792,504 for `_my_prm`) is met exactly.

### Sensitivities (reported): rho 7% +/- 2 pt (design O4) and `perpetuity` tail

Effect of rho +/- 2 pt: Z PV moves -13.5% / +17.2% (`_my`) and -13.3% / +17.0% (`_prm`); 2025 and 2030 builds move by under 6 MW
in `_my`, under 55 MW in `_prm`; the largest shift is `_prm` 2035 gas CT (737 / 786 / 853 MW at 5 / 7 / 9%). `perpetuity` adds 4-h
battery in 2040 (299 / 178 MW) and re-mixes the 2040 vintage (and, in `_prm`, 2035 wind 1,067 MW). Reported, not judged.

#### Sensitivities, rts_gmlc_x_my (reported)

| variant | Z PV $bn | health+UNEXPLAINED |
|---|---|---|
| rho 5% | 26.2982 | PASS |
| base rho 7% | 22.4321 | PASS |
| rho 9% | 19.4050 | PASS |
| perpetuity (rho 7%) | 31.3435 | PASS |

Builds by tech and vintage, system total (MW; MWh on E rows):

| col | vintage | rho 5% | base rho 7% | rho 9% | perpetuity (rho 7%) |
|---|---|---|---|---|---|
| battery_4h E (MWh) | 2040 | 0.0 | 0.0 | 0.0 | 1,195.5 |
| battery_4h P | 2040 | 0.0 | 0.0 | 0.0 | 298.9 |
| gas_cc | 2025 | 941.9 | 944.4 | 946.3 | 1,051.9 |
| gas_cc | 2030 | 641.6 | 645.9 | 644.8 | 641.6 |
| gas_cc | 2035 | 693.3 | 686.6 | 689.2 | 683.9 |
| gas_cc | 2040 | 649.5 | 649.5 | 646.1 | 552.0 |
| gas_ct | 2025 | 2,229.7 | 2,227.2 | 2,225.3 | 2,121.0 |
| gas_ct | 2030 | 166.0 | 161.7 | 162.8 | 165.3 |
| gas_ct | 2035 | 182.9 | 189.7 | 187.1 | 204.6 |
| gas_ct | 2040 | 272.0 | 272.0 | 275.4 | 57.3 |
| solar_pv | 2040 | 503.9 | 503.9 | 503.9 | 1,035.4 |

#### Sensitivities, rts_gmlc_x_my_prm (reported)

| variant | Z PV $bn | health+UNEXPLAINED | kappa by year k$/MW-yr |
|---|---|---|---|
| rho 5% | 32.8788 | PASS | 226.1 / 193.4 / 190.7 / 179.7 |
| base rho 7% | 28.0970 | PASS | 224.6 / 192.8 / 190.3 / 179.7 |
| rho 9% | 24.3486 | PASS | 223.3 / 192.3 / 189.9 / 179.6 |
| perpetuity (rho 7%) | 38.1324 | PASS | 204.6 / 175.8 / 178.8 / 161.3 |

Builds by tech and vintage, system total (MW; MWh on E rows):

| col | vintage | rho 5% | base rho 7% | rho 9% | perpetuity (rho 7%) |
|---|---|---|---|---|---|
| battery_4h E (MWh) | 2040 | 0.0 | 0.0 | 0.0 | 711.0 |
| battery_4h P | 2040 | 0.0 | 0.0 | 0.0 | 177.8 |
| gas_cc | 2025 | 3,696.2 | 3,728.5 | 3,771.6 | 3,804.9 |
| gas_cc | 2035 | 545.4 | 503.6 | 446.2 | 395.7 |
| gas_cc | 2040 | 1.5 | 3.0 | 3.0 | 0.0 |
| gas_ct | 2025 | 2,820.4 | 2,780.5 | 2,727.4 | 2,686.2 |
| gas_ct | 2030 | 1,045.3 | 1,047.5 | 1,050.5 | 1,052.8 |
| gas_ct | 2035 | 737.3 | 786.0 | 852.9 | 369.9 |
| solar_pv | 2040 | 638.9 | 645.6 | 645.6 | 3,043.4 |
| wind | 2035 | 0.0 | 0.0 | 0.0 | 1,067.4 |
| wind | 2040 | 2,721.5 | 2,716.3 | 2,716.3 | 1,709.4 |

## D. Carries

### D7-6 memory (all Gate 7 jobs in this item)
Peak RSS per child process: C7-1 runs max 1.37 GiB; PRM-on FY(16) 2.13; D7-7 FY(16) max 2.21; fresh X0 max 2.61 (`_hgas`). Target
<= 5.0 GiB: **PASS**.

### D7-7 PRM-off X-family regression at (16, 4)
Baseline = stored Gate 6 runs (X(16)/FY(16) 49676351384, X0 49195210269); Q lines from `scripts/gate5b/g5b6b_q.py` on both, every
printed number to rel 1e-6, plus full-precision Z, new MW by tech and USE. `_lcstor` has no X0 (only Q15 exists).

**As worded (gate-7 code, default solver = presolve on): FAIL on 5 of 6 cases** (run 51544367252):
| case | X(16) Z and new MW by tech | what differs from the Gate 6 baseline | verdict |
|---|---|---|---|
| `_x` | identical | nothing | PASS |
| `_ret` | identical | Q16 5.783e-06 -> 6.919e-06; FY Z 1,376,662,673 -> 1,376,664,744 | **FAIL** |
| `_hgas` | identical | Q15 0.001963 -> 0.001897 (FY Z, USE identical) | **FAIL** |
| `_green` | identical | Q15 0.004514 -> 0.004502; Q16 3.60e-05 -> 5.55e-04; Q17r dUSE -1.55 -> 185.54 MWh; FY Z 2,122,014,110 -> 2,123,876,872; FY USE 2,455 -> 2,642 MWh | **FAIL** |
| `_green_cp` | identical | Q15 0.0001722 -> 0.0001701 | **FAIL** |
| `_lcstor` | identical | Q15 0.004169 -> 0.004172 | **FAIL** |
All Q values remain inside their Gate 6 limits; health has no fail and UNEXPLAINED = 0 on every X(16) and FY(16).

**Control (same code, `solver.options.presolve=off`, the setting the baselines were solved with; run 51545730673): all six PASS**,
every Q number and full-precision value at rel 1e-6. So `my.*` / `ra.prm` change nothing with the switch off (A10 holds on the
X-family); the differences come from the G7-1 presolve default (DECISIONS 103), which picks another vertex among degenerate
solutions (zone split of builds, so the FY fleet differs; price duals in scarcity hours, so Q15 differs). The criterion is not
rewritten here: **owner / gate review decides** whether to accept D7-7 on the control, or refresh the X-family baselines under the
presolve-on default. Related: FY-based metrics (Q16, Q17r, and Q20 in G7-9) depend on which degenerate zone split X(N) returns.

Fresh X0 under gate-7 code (presolve on) equals the stored X0 (Z, new MW by tech, USE, rel 1e-6) on all five X0 cases, health pass.

### D7-7 PRM-on X-family run (reported): does PRM alone close adequacy?
`scripts/gate7/make_x_prm.py` (`rts_gmlc_x` + the 2025 ELCC/IRM rows of `_my_prm`, peak 11,920.6 MW). **Yes on this case**:
both without the peak-shoulder remedy (k = 0) and with it (k = 4), the FY(16) dispatch of the PRM fleet has USE = 0 MWh. PRM binds
(`PRM_MARGINAL_BUILD`, kappa 214.3 k$/MW-yr, UCAP = Req = 10,811.3 MW), new build about 4,960 MW gas CC + 1,845 MW wind, Z about
2.14 bn$ against 1.68 bn$ energy-only X(16). It closes adequacy by building to a stylised requirement (`assumed` IRM and classes),
not at the energy-only optimum; one case, not a general claim.

Job-log detail:

- shoulder k4: X(16) health PASS (health rows 43: fail 0, warn ['ts.fit']; UNEXPLAINED hours per year {'-': 0}; capacity_price UNEXPLAINED area-years 0); class PRM_MARGINAL_BUILD, kappa 214,376 $/MW-yr, UCAP 10,811.3 vs Req 10,811.3; new MW {'gas_cc': 4961.3, 'wind': 1844.0}; Z 2,144,082,635
  - FY(16) of that fleet (PRM off): USE 0.0 MWh, unserved zone-hours 0
- shoulder k0: X(16) health PASS (health rows 42: fail 0, warn ['ts.fit']; UNEXPLAINED hours per year {'-': 0}; capacity_price UNEXPLAINED area-years 0); class PRM_MARGINAL_BUILD, kappa 214,320 $/MW-yr, UCAP 10,811.3 vs Req 10,811.3; new MW {'gas_cc': 4960.1, 'wind': 1846.1}; Z 2,141,209,316
  - FY(16) of that fleet (PRM off): USE 0.0 MWh, unserved zone-hours 0

### D7-1 presolve on vs off (artifacts `gate5b-presolve-*`, run 51477912711, X(12))
Z agrees to rel <= 2.9e-15 on all 15 cases; system total new MW / MWh by tech agrees (max difference 0.000), so the file
differences listed by `presolve_compare.py` (capacity, objective by zone, dispatch, duals) are alternative zone splits / dual
vertices. Findings (> 1.2x slowdown or any health change):

| case | solves | off s | on s | on/off | Z rel | max |sys MW diff| | health changed | peak GiB |
|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x_green | 1 | 4.9 | 3.5 | 0.72 | 6.7e-16 | 0.000 | none | 0.20 |
| rts_gmlc_x_green_cp | 1 | 0.0 | 0.0 | 1.66 | 0.0e+00 | 0.000 | none | 0.14 |
| rts_gmlc_x_hgas | 1 | 16.4 | 6.8 | 0.41 | 0.0e+00 | 0.000 | none | 0.44 |
| rts_gmlc_x_lcstor | 1 | 134.0 | 91.4 | 0.68 | 2.9e-16 | 0.000 | none | 0.48 |
| rts_gmlc_x_nodal | 1 | 4202.1 | 4722.1 | 1.12 | 1.8e-13 | 0.000 | build.revenue_identity_data fail->pass; revenue_identity fail->pass | 1.04 |
| rts_gmlc_x_pre15 | 1 | 10.8 | 0.9 | 0.09 | 0.0e+00 | 0.000 | none | 0.47 |
| rts_gmlc_x_rep2 | 1 | 103.7 | 43.8 | 0.42 | 7.2e-16 | 0.000 | none | 0.72 |
| rts_gmlc_x_rep4 | 1 | 271.6 | 196.1 | 0.72 | 4.3e-16 | 0.000 | none | 1.39 |
| rts_gmlc_x_rep7 | 1 | 981.6 | 733.7 | 0.75 | 2.9e-15 | 0.000 | none | 2.23 |
| rts_gmlc_x_ret | 1 | 25.5 | 10.0 | 0.39 | 1.3e-16 | 0.000 | none | 0.43 |
| rts_gmlc_x_shoulder | 1 | 21.3 | 4.5 | 0.21 | 2.8e-16 | 0.000 | none | 0.44 |
| rts_gmlc_x_tr2 | 3 | 34.4 | 33.4 | 0.97 | 1.4e-16 | 0.000 | none | 0.49 |
| rts_gmlc_x_tr4 | 3 | 107.4 | 177.6 | 1.65 | 2.9e-16 | 0.000 | none | 0.62 |
| rts_gmlc_x_tr8 | 1 | 523.1 | 709.6 | 1.36 | 4.3e-16 | 0.000 | none | 0.84 |
| rts_gmlc_x | 1 | 26.0 | 9.5 | 0.37 | 0.0e+00 | 0.000 | none | 0.44 |

- **F-D71-1 (slowdown):** `_tr4` presolve on 177.6 s vs off 107.4 s median of 3 (**1.65x**); `_tr8` 709.6 vs 523.1 s (**1.36x**),
  but **one sample each**: the driver stops repeating above 300 s, so D7-1's ">= 3 samples" is not met for `_tr8`. (`green_cp`
  1.66x is noise on a solve under 0.05 s.) Elsewhere presolve on is as fast or faster (down to 0.09x); `nodal` 1.12x.
- **F-D71-2 (`nodal` job failed; code/spec finding, not fixed here):** `rts_gmlc_x_nodal` X(12) (dcpf, 423,408 rows) exit 1 because
  health = fail in **both** configs, not a time-out (solves 4,722 s on, 4,202 s off). Both fail `price_setter.unexplained`
  (value 1.0, UNEXPLAINED zone-hours) and `price_setter.loop_alpha` (0.00766, the `CONGESTION_LOOP` attribution identity).
  Presolve off additionally fails `revenue_identity` and `build.revenue_identity_data` (4.2e-06); presolve on passes them
  (the health change). UNEXPLAINED = 0 is a hard rule, so this needs a fix item (price setter under loop flows at 73 buses).

### G7-8f `rts_gmlc_x_nodal` X(12) price-setter fix (2026-12-24, DECISIONS 113)
Diagnosis from the stored outputs of run 51477912711 (no re-solve; `scripts/g7/nodal_diag.py`, run 51553752807), identical with presolve on and off:
- UNEXPLAINED: 1 bus-hour, b303 p009 t21 (CONGESTION_LOOP check failed), binding_links `ac_c6,dc_113_316`.
- loop_alpha: 7.66e-3 at b309 p009 t21; 206 case-(b) bus-hours > 1e-6 (p009 t21, p007 t49, p001 t31 …); Σα − 1 ≤ 3e-16 everywhere.
- Members at p009 t21 (307_ct_1/2, 315_ct_6/7/8, 323_cc_1/2) are exact ties (|π_m − c_m| ≤ 7e-15).
- `ac_c11` at limit with μ = 6.281e-3 < tol_π: max |π_n − (λ − Σ H μ)| = 6.28e-3 over the old K, 1.8e-12 (off) / 4.1e-13 (on) with |μ| > 1e-7.
Fix: F-0.8 amendment 4 (K uses ε_μ = 1e-7). Judging tests `tests/test_g7_8f_loop_binding.py` (verifier, 11 pass; 6 fail pre-fix).
Re-run of X(12) after the fix: Actions `g7-8f-nodal-diag.yml` job `rerun` — **pending, read by a later session**.

### G7-9 D7-2 Q20 / D7-3 robustness

Workflow `gate7-g79.yml`, run **51556067252** (gate-7 `1ee3048`, success). Judge `scripts/g7/g79_judge.py` (read-only), variants
`scripts/g7/make_robust_variant.py` (generated at run time, not committed). All cases at (16, 4), PRM off.

**D7-2 Q20** (job 159339496759; no new solves: stored G7-8 runs 51544367252 for presolve on, 51545730673 + Gate 5b X0 49195210269
for presolve off). Criterion |R^FY_pk - C^fix_pk| / C^fix_pk <= 0.15; `pk` = gas_ct in every case. `_lcstor` has no X0 and is not
judged here (D7-4). **All five judged cases PASS, with presolve on (the default) and off.**

Presolve on:

| case | pk | X(16) pk MW | X0 pk MW | C_fix $/MW-yr | R_FY $/MW-yr | from | R from FY prices | (R-C)/C | W1[.95,1]/mean | health X16/FY16 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x | gas_ct | 2,189.7 | 2,170.0 | 129,762 | 130,683 | rents | 147,816 | +0.0071 | 0.0130 | ok/ok | PASS |
| rts_gmlc_x_ret | gas_ct | 2,189.7 | 2,169.9 | 129,762 | 130,707 | rents | 147,826 | +0.0073 | 0.0131 | ok/ok | PASS |
| rts_gmlc_x_hgas | gas_ct | 807.3 | 754.4 | 129,762 | 139,429 | rents | 150,204 | +0.0745 | 0.0154 | ok/ok | PASS |
| rts_gmlc_x_green | gas_ct | 3,140.4 | 3,069.9 | 129,762 | 129,003 | rents | 129,003 | -0.0058 | 0.0096 | ok/ok | PASS |
| rts_gmlc_x_green_cp | gas_ct | 3,390.8 | 3,386.9 | 129,762 | 139,394 | rents | 139,394 | +0.0742 | 0.0000 | ok/ok | PASS |

Presolve off:

| case | pk | X(16) pk MW | X0 pk MW | C_fix $/MW-yr | R_FY $/MW-yr | from | R from FY prices | (R-C)/C | W1[.95,1]/mean | health X16/FY16 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x | gas_ct | 2,189.7 | 2,170.0 | 129,762 | 130,683 | rents | 147,875 | +0.0071 | 0.0130 | ok/ok | PASS |
| rts_gmlc_x_ret | gas_ct | 2,189.7 | 2,169.9 | 129,762 | 130,705 | rents | 147,824 | +0.0073 | 0.0130 | ok/ok | PASS |
| rts_gmlc_x_hgas | gas_ct | 807.3 | 754.4 | 129,762 | 119,631 | rents | 130,393 | -0.0781 | 0.0269 | ok/ok | PASS |
| rts_gmlc_x_green | gas_ct | 3,140.4 | 3,069.9 | 129,762 | 129,437 | rents | 129,437 | -0.0025 | 0.0368 | ok/ok | PASS |
| rts_gmlc_x_green_cp | gas_ct | 3,390.8 | 3,386.9 | 129,762 | 129,437 | rents | 129,437 | -0.0025 | 0.0123 | ok/ok | PASS |

- R^FY moves with the X(16) zone split / dual vertex (DECISIONS 112(3)): `_hgas` +0.074 (on) vs -0.078 (off), `_green_cp` +0.074
  vs -0.003. The verdict does not change.
- The column `R from FY prices` in these logs priced at the Q17r `MC_pk`, which blends existing and candidate units of the tech,
  so it is not comparable with R where existing gas_ct exist (`_x`, `_ret`, `_hgas`). At the candidate's own MC the price-based rent
  of `rts_gmlc_x` equals `rents` (130,683 $/MW-yr in all three zones, local re-solve). The script now uses that MC (reported column only).

**D7-3 robustness** (jobs 159339497115, 159339497376, 159339497275, 159339497396). **All 4 variants PASS Q2, Q3, Q16, Q17r**
(Q3g non-vacuous); X0, X(16) and FY(16) health have no failing row and UNEXPLAINED = 0 (`ts.fit` warns on both `_x` X(16) runs).

| variant | Q3g | Q2 | Q3 | Q16 | Q17r |
|---|---|---|---|---|---|
| _x stress | PASS | PASS (3.002e-03) | PASS | PASS (1.536e-04) | PASS (value/limit 0.009) |
| _x altyear | PASS | PASS (3.424e-03) | PASS | PASS (1.718e-03) | PASS (value/limit 0.127) |
| _green_cp stress | PASS | PASS (2.749e-04) | PASS | PASS (2.772e-08) | PASS (value/limit 0.000) |
| _green_cp altyear | PASS | PASS (6.261e-04) | PASS | PASS (2.029e-04) | PASS (value/limit -0.192) |

- Definitions used (`assumed`). Stress: every hour x1.05; the top-100 system-load hours get a factor falling linearly by rank from
  1.10 towards 1.05 (the 1.10 is the total factor, not compounded on 1.05); energy +5.04 %, peak +10.0 %. Alternate year: 7-day
  chunks from the 1st of each month resampled with replacement within the month, days 29+ kept, seed 1 (fixed before results),
  one day map for load and availability; energy +0.42 %, peak -1.30 %.
- **Reported, not a D7-3 criterion: Q20 on the variants** (R-C)/C: _x stress -0.0669 (PASS); _x altyear +0.2011 (FAIL); _green_cp stress +0.0742 (PASS); _green_cp altyear -0.0792 (PASS). On `_x` alternate year Q20 would
  **fail** (+0.201, W1[.95,1]/mean 0.117). The D7-2 pass is on the base year only; owner should see this before the scarcity-revenue
  restriction (DECISIONS 101(3)) is lifted.
- Finding in the G7-8 judge: `g7_8_judge.q_lines` requires leading blanks on Q3 table rows and matches none, so the D7-7 judge
  never compared the Q3 rows. The D7-7 new-MW-by-tech full-precision check covers the same quantities. `g79_judge.py` parses Q3 itself.

### G7-10a D7-4 `_lcstor` X0 / D7-5 / D7-6 (judge job of run 51564821965, read by G7-11 session 2026-12-24)
- D7-4 route: full `rts_gmlc_x_lcstor` X0 solved with presolve on (2,268 s solve, 3.14 GiB, health pass); IPM route not needed.
  Judged on the full case: Q3g, Q2 (2.6e-3), Q3, Q15 (0.0042), Q16 (6.0e-6), Q17r (ratio 0.004), Q18 **PASS**.
  **Q19 FAIL** as worded: new 4 h batteries `x_r1` / `x_r3` swap their zone split between X(16) and X0 (revenue rel 1.55 / 0.67;
  system battery_4h 382 vs 387 MW, 1,528 vs 1,549 MWh); existing `313_storage_1` passes. **Q20 FAIL**: gas_ct (R−C)/C = −0.214.
  Fallback `_lcstor_1z` (information): X0 204 s; Q2–Q18 pass; Q20 −0.2135 (so not the zone split); Q19 fails only on existing storage cycles 0.12.
  Spec-trace reading: DECISIONS 117 (Q19/Q20 → gate-review owner questions; DECISIONS 101(3) restrictions stay).
- D7-5 PASS (`_hgas` median k4/k0 0.87 presolve, 1.09 IPM). D7-6 peak RSS ≤ 3.14 GiB on every G7-10a job PASS.
