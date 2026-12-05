# Gate 5b evidence

Gate 5b, branch `gate-5b`, commit `5001d60`, date 2026-12-05. Machine: cloud workspace (Linux 6.18, Python 3.13.18, HiGHS 1.16.1 via highspy, numpy 2.5.3 / pandas 3.0.5 / scipy 1.18.1); **fast tests only** (no `CAPEX_RUN_SLOW`). `highspy` and `pyyaml` were not installed in the workspace and were pip-installed for this run; the code ran from `PYTHONPATH=src`. Run outputs were written to `/tmp` and are not committed.

## Part 1a — toys, certificates, I/P (G5b-6a1)

Verifier: G5b-6a1. Cases: `T5b_screen`, `T5b_arb`, `T5b_arb_b`, `T5b_vres`, `T5b_vres_b`, `T5b_2zone`, `T5b_2zone_b`, `rts_gmlc_x_green_cp`. Each case was solved with `python -m capex run cases/<case> --out /tmp/...`; tables below are read from the written `capacity.csv`, `zone_hourly.csv`, `flows.csv`, `run.json`, `build_cert.csv`, `build_cert_summary.csv`, `health.csv`, `price_setter.csv`.

### Bottom line
- 7/7 toys reproduce every gate-5b section 3 known answer (44/44 quantities within tolerance).
- Certificates C1-C9: all pass on all 8 cases (C8 exists only on `rts_gmlc_x_green_cp`).
- I1-I7, P1-P5 pass on all T5b toys where they run; one P5 direction violation reported, not judged (`T5b_arb`).
- Rule S passes on X0 and X(8/12/16/24) of `rts_gmlc_x_green_cp` (max build error 2.8e-16).
- One health fail: `T5b_vres` has 30 UNEXPLAINED price-setter zone-hours (F5b-1a-1). No other case has a health fail.

### Pytest (fast suites)
`python -m pytest tests/gate5b tests/xcheck -q -rfEx`: **313 passed, 23 skipped, 1 xfailed, 0 failed** (337 tests, 81 s).
- xfailed (1): `tests/gate5b/test_toys.py::test_toy_health_and_unexplained_zero[T5b_vres]` (strict xfail citing DECISIONS 81; the check does fail, so the xfail holds).
- skipped (23, all slow-only: "set CAPEX_RUN_SLOW=1"): 16 in `test_certs.py` and 3 in `test_invariance.py` (X(12) of the X-family `rts_gmlc_x`, `_hgas`, `_lcstor`), 4 in `tests/xcheck/test_xcheck.py` (X-family X(12) cross-check). These belong to Part 1b/2, not 1a.
- No test was changed or weakened.
- Also passing in the same run (not tabulated): mutation tests M18-M22 and L1 (`test_mutations.py`), solver-option/perf tests, xcheck independent-LP agreement of Z and builds on T1-T4 and all 7 toys plus `green_cp` (`test_z_and_builds_agree`), xcheck block-average prices on all 7 toys, `build_range.csv` agreement on all 7 toys.

### Section 3 — known answers, expected vs model
Expected values from `docs/gates/gate-5b.md` section 3 (formulas evaluated exactly where the spec gives a formula; spec's 4-dp figures otherwise). Tolerances: Z and builds rel 1e-7; block-average prices abs 1e-4 \$/MWh. Zero-expected quantities are judged abs 1e-7. Price rows use weighted means of `zone_hourly.csv` `lmp_usd_mwh` over the stated block.

| case | quantity | expected | model | error | tol | result |
|---|---|---|---|---|---|---|
| T5b_screen | Z | 60589000.000000 | 60589000.000000 | 2.46e-16 | rel 1e-07 | PASS |
| T5b_screen | x_base | 80.000000 | 80.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_screen | x_mid | 80.000000 | 80.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_screen | x_peak | 40.000000 | 40.000000 | 1.78e-16 | rel 1e-07 | PASS |
| T5b_screen | USE MW (230h hr) | 30.000000 | 30.000000 | 3.55e-16 | rel 1e-07 | PASS |
| T5b_screen | price @230 MW block | 500.000000 | 500.000000 | 5.68e-14 | abs 0.0001 | PASS |
| T5b_screen | price @200 MW block | 115.506849 | 115.506849 | 1.42e-14 | abs 0.0001 | PASS |
| T5b_screen | price @160 MW block | 48.630100 | 48.630137 | 3.70e-05 | abs 0.0001 | PASS |
| T5b_screen | price @120 MW block | 30.000000 | 30.000000 | 3.55e-15 | abs 0.0001 | PASS |
| T5b_screen | price @80 MW block | 21.369900 | 21.369863 | 3.70e-05 | abs 0.0001 | PASS |
| T5b_arb | Z | 22136600.000000 | 22136600.000000 | 5.05e-16 | rel 1e-07 | PASS |
| T5b_arb | x^P | 50.000000 | 50.000000 | 8.53e-16 | rel 1e-07 | PASS |
| T5b_arb | x^E | 1620.000000 | 1620.000000 | 2.81e-16 | rel 1e-07 | PASS |
| T5b_arb | pi high hours | 60.000000 | 60.000000 | 0.00e+00 | abs 0.0001 | PASS |
| T5b_arb | pi low-hour mean | 38.919635 | 38.919635 | 0.00e+00 | abs 0.0001 | PASS |
| T5b_arb_b | Z | 26280000.000000 | 26280000.000000 | 1.42e-16 | rel 1e-07 | PASS |
| T5b_arb_b | x^P (0) | 0.000000 | 0.000000 | 0.00e+00 | abs 1e-07 | PASS |
| T5b_arb_b | x^E (0) | 0.000000 | -0.000000 | 0.00e+00 | abs 1e-07 | PASS |
| T5b_vres | Z | 16000000.000000 | 16000000.000000 | 1.16e-16 | rel 1e-07 | PASS |
| T5b_vres | x_PV | 200.000000 | 200.000000 | 1.42e-16 | rel 1e-07 | PASS |
| T5b_vres | x_bat MW | 100.000000 | 100.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_vres | x_bat MWh | 1200.000000 | 1200.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_vres | gas build | 0.000000 | 0.000000 | 0.00e+00 | abs 1e-07 | PASS |
| T5b_vres | mean pi day | 9.132420 | 9.132420 | 3.55e-15 | abs 0.0001 | PASS |
| T5b_vres | mean pi night | 27.397260 | 27.397260 | 7.11e-15 | abs 0.0001 | PASS |
| T5b_vres_b | Z | 25900000.000000 | 25900000.000000 | 2.88e-16 | rel 1e-07 | PASS |
| T5b_vres_b | x_PV | 100.000000 | 100.000000 | 4.26e-16 | rel 1e-07 | PASS |
| T5b_vres_b | x_bat (0) | 0.000000 | -0.000000 | 0.00e+00 | abs 1e-07 | PASS |
| T5b_vres_b | mean pi night | 50.000000 | 50.000000 | 1.42e-14 | abs 0.0001 | PASS |
| T5b_2zone | Z | 50688000.000000 | 50688000.000000 | 4.41e-16 | rel 1e-07 | PASS |
| T5b_2zone | x_a_base | 110.000000 | 110.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_2zone | x_b_base | 40.000000 | 40.000000 | 1.78e-16 | rel 1e-07 | PASS |
| T5b_2zone | x_b_peak | 60.000000 | 60.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_2zone | flow (all hours) | 60.000000 | 60.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_2zone | sum w*mu | 87600.000000 | 87600.000000 | 0.00e+00 | rel 1e-06 | PASS |
| T5b_2zone | mean pi A | 31.415500 | 31.415525 | 2.51e-05 | abs 0.0001 | PASS |
| T5b_2zone | pi B off-peak | 32.926500 | 32.926526 | 2.55e-05 | abs 0.0001 | PASS |
| T5b_2zone | pi B peak | 134.794500 | 134.794521 | 2.05e-05 | abs 0.0001 | PASS |
| T5b_2zone_b | Z | 47184000.000000 | 47184000.000000 | 3.16e-16 | rel 1e-07 | PASS |
| T5b_2zone_b | x_a_base | 150.000000 | 150.000000 | 1.89e-16 | rel 1e-07 | PASS |
| T5b_2zone_b | x_b_base | 0.000000 | 0.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_2zone_b | x_b_peak | 60.000000 | 60.000000 | 0.00e+00 | rel 1e-07 | PASS |
| T5b_2zone_b | sum w*mu | 0.000000 | 0.000000 | 0.00e+00 | abs 0.0001 | PASS |
| T5b_2zone(_b) | Za-Zb | 3504000.000000 | 3504000.000000 | 2.13e-15 | rel 1e-07 | PASS |

Note: spec 4-dp prices (48.6301, 21.3699, 31.4155, 32.9265, 134.7945) differ from the model by up to 3.7e-5 only because the spec rounds; against the exact closed form the errors are below 1e-12. Breakevens C^E* (T5b_arb 3,557.65; T5b_vres 13,250) are covered by the bracketing tests `test_arb_breakeven_cE_star_by_bracketing` and `test_vres_breakeven_by_bracketing` (pass).

### Section 4 — certificates C1-C9 (from `build_cert.csv`, `build_cert_summary.csv`, `health.csv`)
Tolerances: C1 rel 1e-7; C2 rel 1e-6 (`exact`; green_cp uses `standard`, 1e-5); C3 R <= C(1+1e-6) at zero, R >= C at max; C4 rel 1e-9; C5 rel 1e-6; C6 rel 1e-7; C7 Optimal and infeasibilities <= 1e-7; C9 abs <= 1e-6 C. Values are the worst over the case's rows. C1 shows duals-based / HiGHS-dual-objective gap.

| case | C1 | C2 (interior rows) | C3 (non-interior rows) | C4 | C5 | C6 | C7 | C9 | rows pass | result |
|---|---|---|---|---|---|---|---|---|---|---|
| T5b_screen | 1.4e-15 / 7.0e-16 | 3.3e-15 (3) | none | 0 | 1.6e-16 | 1.7e-15 | Optimal, 0, 0 | 3.3e-15 | 3/3 | PASS |
| T5b_arb | 8.0e-16 / 1.6e-16 | 3.6e-16 (2) | none | 0 | 2.4e-15 | 1.6e-16 | Optimal, 0, 0 | 3.6e-16 | 2/2 | PASS |
| T5b_arb_b | 0 / 0 | n/a (0 interior) | bat.xP at_zero R=0 <= C=10,000; bat.xE at_zero R=4,000 = C=4,000 (tie, allowed) | 2.3e-16 | 0 | 3.4e-16 | Optimal, 0, 0 | 1.8e-16 | 2/2 | PASS |
| T5b_vres | 1.1e-16 / 5.4e-17 | 0 (3) | none | 0 | 3.5e-16 | 3.5e-16 | Optimal, 0, 0 | 0 | 3/3 | PASS |
| T5b_vres_b | 0 / 6.7e-17 | 3.6e-16 (pv) | bat.xP at_zero R=20,000 = C (tie); bat.xE R=15,000 = C (tie) | 0 | 0 | 1.4e-16 | Optimal, 0, 0 | 3.6e-16 | 3/3 | PASS |
| T5b_2zone | 1.4e-16 / 0 | 5.8e-16 (3) | none | 0 | 6.8e-16 | 1.3e-16 | Optimal, 1e-17, 0 | 5.8e-16 | 3/3 | PASS |
| T5b_2zone_b | 0 / 0 | 1.8e-16 (2) | b_base at_zero R=76,500 <= C=100,000 | 0 | 7.5e-16 | 1.6e-16 | Optimal, 0, 0 | 1.8e-16 | 3/3 | PASS |
| rts_gmlc_x_green_cp (X0) | 1.5e-14 / 6.0e-15 | 3.4e-14 (cc, ct) | none | 1.8e-16 | 5.5e-16 | 1.5e-14 | Optimal, 0, 0 | 3.4e-14 | 2/2 | PASS |

All nine `build.*` health rows (dual_objective, zero_profit_data, bound_rent, cost_recompute, revenue_identity_data, reduced_cost, money_closure, solver_infeas, linear) are `pass` on all 8 cases (the `T5b_vres` fail is a price-setter row, not a `build.*` row). The `build_cert.csv` summary has no separate C5 or C9 row; C5 is the `build.revenue_identity_data` health value and C9 is computed here from `s_solver` vs `s_recomp` columns. Congestion rent term of C6 is reported per case in `build_cert_summary.csv` (0 on all single-zone cases; `T5b_2zone` carries the link rent, congestion rent 5,256,000 \$/yr, closure rel residual 1.3e-16).

**C8 (full-chronology dominance), `rts_gmlc_x_green_cp` only:** Z_X0 = 3,610,930,868.37 \$/yr; Z_FY(12) (X(12) fleet dispatched over the full 122-block year, fixed-fleet) = 3,634,127,585.73 \$/yr; Z_FY >= Z_X0 (1 - 1e-7) holds; regret +0.642% (Q16 bound 1%). PASS. Also solved at X(12): C1-C7, C9 pass (`test_c*[rts_gmlc_x_green_cp-x12]`).

### Section 5 — invariance (I1-I7) and perturbation (P1-P5) on the T5b toys
Result from the test run (all `PASSED`; 7 toys = screen, arb, arb_b, vres, vres_b, 2zone, 2zone_b). I/P are specified on the toys and X(12) of the three X-family cases; X-family runs are slow tests (skipped here). `rts_gmlc_x_green_cp` is not in the section 5 list and was not run through I/P.

| Id | screen | arb | arb_b | vres | vres_b | 2zone | 2zone_b |
|---|---|---|---|---|---|---|---|
| I1 split candidate | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| I2 merge / tranches | PASS | not run | not run | PASS | PASS | PASS | PASS |
| I3 \$ x 1e-3 and x 1e3 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| I4 MW x 10 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| I5 relabel / shuffle | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| I6 w x 2, fixed costs x 2 | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| I7 period duplicated | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| P1 capex +-10% | PASS | PASS | PASS (dedicated: stays unbuilt) | PASS | PASS | PASS | PASS |
| P2 gas price +-10% | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| P3 VOLL +-10% | PASS | PASS | PASS | PASS | PASS | PASS | PASS |
| P4 cap largest build at 50% | PASS | PASS | not run | PASS | PASS | PASS | PASS |
| P5 load x 1.1 (direction, not judged) | PASS | **direction violated: new MW 50.0 -> 45.0 (reported)** | PASS | PASS | PASS | PASS | PASS |

I6 is carried out on the in-memory Case (not expressible as case data; `test_i6_is_not_expressible_as_case_data` passes). I2 and P4 are absent for toys with no finite-X^max copy to merge (arb, arb_b) or no build to cap (arb_b); the test parametrisation excludes them.

### Rule S — `rts_gmlc_x_green_cp` (model vs verifier's own screening-curve code)
Single node, no existing units; rule S code is the verifier's (`tests/gate5b/test_rule_s.py`), judged against each run's own weighted LDC, builds rel 1e-6. Breakeven durations from case data: CC/CT 1,889.74 h, CT/USE 13.03 h.

| run | CC model = rule S (MW) | CT model = rule S (MW) | max build rel err | Z rel err | uniqueness flag | result |
|---|---|---|---|---|---|---|
| X0 | 8,121.9561 | 3,386.9362 | 0 | 2.5e-15 | non-unique (a breakeven within 0.5 h of an LDC step; Z judged, builds also equal) | PASS |
| X(8) | 8,031.8067 | 3,225.6991 | 0 | 1.3e-16 | unique | PASS |
| X(12) | 8,106.6933 | 3,205.6201 | 1.4e-16 | 0 | unique | PASS |
| X(16) | 8,100.6793 | 3,167.5749 | 1.4e-16 | 0 | non-unique (Z only per spec) | PASS |
| X(24) | 8,140.4559 | 3,247.7433 | 2.8e-16 | 1.3e-16 | non-unique (Z only per spec) | PASS |

### Health status per case (`python -m capex run`)
| case | overall | price_setter.unexplained | notes |
|---|---|---|---|
| T5b_screen, T5b_arb, T5b_arb_b, T5b_vres_b, T5b_2zone, T5b_2zone_b | pass | 0 | balance residual <= 2e-13 MW; all conditioning rows pass |
| **T5b_vres** | **fail** (exit code 1) | **30** | see F5b-1a-1; balance, build.*, conditioning rows pass |
| rts_gmlc_x_green_cp | pass | 0 | balance 1.8e-12 MW, SOC recompute 0 |

### Findings
1. **F5b-1a-1 `T5b_vres` — health fail, 30 UNEXPLAINED price-setter zone-hours (blocks the gate's health criterion until the owner answers d94; does not affect any section 3 value).** Observed count 30 of 72 hours = 3,650 weighted hours (41.7% of the year, `price_setter_summary.csv`). Hours (period p1): t = 1, 19-30, 43-54, 67-70, 72 (evening, night, early morning). Their prices are 32.1918 (12 h), 13.6986 (12 h) and 22.6027 (6 h) \$/MWh, all `flags=UNEXPLAINED` with no matched setter. Day hours are classified (pv CAPACITY_RENT 2,920 weighted h, TIE_AT_BOUND pv 1,460 and gas 730). Z = 16,000,000, builds, mean day/night prices, and C1-C9 are all correct; the unclassified hours are the storage-charging/discharging hours where the hourly price differs from the block mean (night mean 27.3973 is correct); d94 frames the cause as the setter classifier lacking a class for storage water-value hours (not diagnosed further here). Open owner question d94 (scrum 2026-12-04). Strict xfail in `test_toys.py` stays in place.
2. **F5b-1a-2 `T5b_arb` — P5 direction violated (reported, not judged; non-blocking).** At load x 1.1 new MW falls 50.0 -> 45.0. P5 is a direction check, not a theorem; with more load, G1's headroom shrinks (storage is limited by G1's 50 MW headroom), so the fall is consistent with the toy's structure.
3. **F5b-1a-3 `rts_gmlc_x_green_cp` — Q17 warning (non-blocking here; judged in G5b-6b, d97).** USE_FY(12) = 7,313.4 MWh vs USE_X0 = 2,421.9 MWh (limit 1.25 x USE_X0 + 1e-6 E = 3,092.6). C8 itself passes (regret 0.642%).
4. **F5b-1a-4 `rts_gmlc_x_green_cp` — spec figure vs case data (non-blocking).** Gate-5b section 3 quotes CC/CT breakeven 1,888.7 h from a rounded gas price (3.89); the case carries 3.88722, giving 1,889.74 h (MC 27.8782 / 43.3173). Rule S uses the case data; model matches it to 1e-15. Wording for the spec trace (G5b-7). Also X0, X(16), X(24) are flagged non-unique by rule S (a breakeven within 0.5 h of an LDC step); they are judged by Z per spec, and the builds happen to agree as well.
5. **F5b-1a-5 coverage (non-blocking for 1a).** I2 not run on `T5b_arb`/`T5b_arb_b`, P4 not run on `T5b_arb_b` (nothing to merge or cap); I/P not run on `rts_gmlc_x_green_cp` (outside section 5's list); the 23 slow tests (X-family I/P, certificates and xcheck at X(12)) are not run in 1a and move to Part 1b/Actions (d99).
6. **F5b-1a-6 environment (non-blocking).** The workspace lacked `highspy` and `pyyaml`; both were pip-installed to run the suites. `pytest` without `PYTHONPATH=src` fails at `tests/conftest.py` (`No module named 'capex'`) because the package is not installed in the workspace.

No test failures, no weakened or modified tests, no tolerance changed.

### Part 1b (G5b-6a2) — pending
### Part 2 (G5b-6b) — pending
### Part 3 (G5b-6c) — pending
