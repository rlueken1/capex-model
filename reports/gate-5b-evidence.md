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

## Part 1b — X-family X(12): certificates, I/P, xcheck (G5b-6a2)

Verifier: G5b-6a2, branch `gate-5b`, commit `66104b1`, date 2026-12-05. Machine: cloud workspace, 2 cores, 8 GB, HiGHS 1.16.1, Python 3.13.18; **timings are cloud-workspace, not judged** (judged timings are the Actions runs per section 8). Cases: `rts_gmlc_x`, `rts_gmlc_x_hgas`, `rts_gmlc_x_ret`, `rts_gmlc_x_lcstor`, each at X(12) = `ts.mode clustered`, `ts.n_periods 12` (the CLI has no n option, so the case was staged with `g5blib.stage(..., switches=x_switches(12))`, formulation F-0.6, and run with `python -m capex run <staged> --out /tmp/g5b6a2/out/<case>`; two runs concurrent on the 2 cores). Pytest was run with `CAPEX_RUN_SLOW=1`, one case per pytest call, `PYTHONPATH=src`. Run outputs are in `/tmp` and not committed. No test, tolerance or source file was changed.

### Bottom line
- Certificates C1-C7 and C9 pass on all four X(12) runs (every `build_cert.csv` row `pass`, nine `build.*` health rows `pass`); C8 is `green_cp` only and does not apply here.
- All 23 slow tests selected for these cases pass (16 certificate, 3 I/P battery, 4 xcheck); 0 failed, 0 skipped, 0 xfailed.
- Independent LP agrees with the model on Z to <= 1.0e-15 relative (all four; spec 1e-6). Per tech-zone builds lie inside the independent build range (test). The model's per-resource and per-zone build split differs from the independent LP's by up to 1,125 MW, but tech totals across zones are identical (see F5b-1b-2).
- Health: no fail on any case (38 pass, 1 warn each: `ts.fit`, the same warning on all four); 0 UNEXPLAINED price-setter hours; exit code 0.
- `_lcstor` X(12) solve 168.7 s here (target <= 60 s is reported only, not judged here).
- Coverage gaps against the item text are findings, not failures: no certificate test for `_ret` (F5b-1b-4), and the X(12) I/P battery covers only I4, I6, P2, P4 (F5b-1b-5).

### Pytest results (`CAPEX_RUN_SLOW=1`, one case per call)
| call | passed | failed | skipped / xfailed | duration |
|---|---|---|---|---|
| `test_certs.py -k rts_gmlc_x-x12` (C1-C7, C9; 8 tests) | 8 | 0 | 0 / 0 | 33 s |
| `test_certs.py -k rts_gmlc_x_hgas-x12` (8 tests) | 8 | 0 | 0 / 0 | 34 s |
| `test_certs.py` for `_ret`, `_lcstor` | not parametrised (F5b-1b-4) | | | |
| `test_invariance.py::test_x12_invariance_and_perturbation_battery[rts_gmlc_x]` | 1 | 0 | 0 / 0 | 125 s |
| same `[rts_gmlc_x_hgas]` | 1 | 0 | 0 / 0 | 330 s |
| same `[rts_gmlc_x_lcstor]` | 1 | 0 | 0 / 0 | 825 s |
| `test_xcheck.py::test_x12_family_z_and_builds_agree[rts_gmlc_x]` | 1 | 0 | 0 / 0 | 223 s |
| same `[rts_gmlc_x_hgas]` | 1 | 0 | 0 / 0 | 469 s |
| same `[rts_gmlc_x_ret]` | 1 | 0 | 0 / 0 | 343 s |
| same `[rts_gmlc_x_lcstor]` | 1 | 0 | 0 / 0 | 886 s |
| total | 23 | 0 | 0 / 0 | |

The 23 matches the 23 slow tests skipped in Part 1a (16 + 3 + 4). The certificate tests use a staged F-0.5 X(12) fixture; the CLI table below uses the F-0.6 run that writes `build_cert.csv`.

### What X(12) builds (from `capacity.csv`, Z from `run.json`)
| case | Z (\$/yr) | new MW (total) | builds (MW) | solve (s) | simplex iters | rows x cols |
|---|---|---|---|---|---|---|
| rts_gmlc_x | 1,663,372,184.95 | 2,848.4 | gas_cc r1 975.4; gas_ct r1 755.0, r3 1,118.1 | 26.0 | 132,650 | 148,854 x 149,204 |
| rts_gmlc_x_hgas | 2,463,140,303.88 | 3,781.7 | gas_cc r1 1,368.4, r2 611.6, r3 290.5; gas_ct r3 487.0; wind r1 317.6; solar_pv r3 706.5 | 23.5 | 140,610 | 148,854 x 149,204 |
| rts_gmlc_x_ret | 1,811,110,438.58 | 3,548.4 | gas_cc r1 1,499.4, r2 175.9; gas_ct r1 295.9, r2 459.1, r3 1,118.1 | 36.4 | 135,811 | 147,126 x 147,474 |
| rts_gmlc_x_lcstor | 1,662,534,540.31 | 2,894.6 (+446.6 MWh) | gas_cc r1 951.6; gas_ct r2 1,831.3; battery_4h r1 111.7 MW / 446.6 MWh | 168.7 | 282,266 | 172,200 x 172,550 |

### Section 4 certificates (from `build_cert.csv`, `build_cert_summary.csv`, `health.csv`; worst over rows)
Tolerances as Part 1a (`standard` profile: C2 rel 1e-5). Rows: interior / at_zero (of which ties, |R-C|/C < 1e-6; the others have R < C: solar_pv, wind).
| case | C1 duals / HiGHS gap | C2 (interior rows) | C3 (at_zero rows, max (R-C)/C) | C4 | C5 | C6 | C7 (primal / dual infeas) | C9 | rows pass | result |
|---|---|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x | 7.7e-15 / 2.7e-16 | 4.9e-15 (3) | 4.9e-15 (14; 9 ties) | 1.8e-16 | 3.4e-10 | 5.5e-16 | Optimal, 1.3e-15 / 1.1e-12 | 4.9e-15 | 17/17 | PASS |
| rts_gmlc_x_hgas | 1.8e-15 / 1.8e-16 | 4.2e-15 (6) | 8.9e-16 (11; 8 ties) | 1.8e-16 | 2.2e-8 | 2.0e-16 | Optimal, 9.2e-15 / 2.0e-13 | 4.2e-15 | 17/17 | PASS |
| rts_gmlc_x_ret | 5.4e-15 / 5.0e-16 | 6.4e-15 (5) | 6.0e-15 (12; 7 ties) | 1.8e-16 | 1.3e-8 | 1.4e-16 | Optimal, 2.6e-14 / 1.2e-12 | 6.4e-15 | 17/17 | PASS |
| rts_gmlc_x_lcstor | 1.6e-15 / 2.1e-16 | 2.9e-15 (3) | 2.9e-15 (23; 18 ties) | 1.8e-16 | 2.0e-16 | 4.1e-16 | Optimal, 1.8e-15 / 7.4e-13 | 2.9e-15 | 26/26 | PASS |

C6 terms ($/yr): money 3.464e9 / 4.729e9 / 3.465e9 / 3.468e9; existing-unit rent 1.800e9 / 2.266e9 / 1.654e9 / 1.805e9; congestion rent about 0 / 4.3e4 / 5.1e4 / 0 (x, hgas, ret, lcstor); blackout rent about 0 (5e-9 to 6e-9); absolute residual <= 1.9e-6 \$/yr. C5 is the `build.revenue_identity_data` health value. At-zero storage rows (battery_4h, ldes_100h, battery_6h/8h/10h) have R = C (degenerate ties, allowed by C3). C7 values are scaled-LP units.

### Section 5 — I/P on X(12) (`test_x12_invariance_and_perturbation_battery`)
The test runs a reduced battery (5 solves per case): I4 (all MW inputs x 10: Z x 10 rel 1e-6, builds x 10 or inside the independent range), I6 (w and fixed costs x 2: Z x 2, builds equal or in range), P2 (gas price +10%: gas burn in MMBtu non-increasing), P4 (largest build capped at 50%: Z' >= Z). I1, I2, I3, I5, I7, P1, P3, P5 are not run at X(12) (F5b-1b-5).
| Id | rts_gmlc_x | rts_gmlc_x_hgas | rts_gmlc_x_lcstor |
|---|---|---|---|
| I1 split candidate | not run | not run | not run |
| I2 merge / tranches | not run | not run | not run |
| I3 \$ x 1e-3, x 1e3 | not run | not run | not run |
| I4 MW x 10 | PASS | PASS | PASS |
| I5 relabel / shuffle | not run | not run | not run |
| I6 w x 2, fixed costs x 2 | PASS | PASS | PASS |
| I7 period duplicated | not run | not run | not run |
| P1 capex +-10% | not run | not run | not run |
| P2 gas price +10% (one direction) | PASS | PASS | PASS |
| P3 VOLL +-10% | not run | not run | not run |
| P4 cap largest build at 50% | PASS | PASS | PASS |
| P5 load x 1.1 | not run | not run | not run |
Battery duration per case: 125 s, 330 s, 825 s. `_ret` is not in the section 5 case list.

### Section 6 — independent cross-check (`tests/xcheck/xlp.py`, IPM + crossover, no capex import)
Test result (the asserts): Z rel <= 1e-6 and every built tech-zone group inside the independent build range +- 1e-3 MW (`only_built=True`, so zero-build groups are checked only through the Z agreement). Numbers below are an **ad hoc, not a test** recompute with the same inputs (staged F-0.5 X(12), period arrays from the clustered Case, `xlp.build_and_solve(presolve="on")`); the test itself reports only pass/fail. Section 6 states toy prices only, so the price columns are extra.
| case | Z capex (\$/yr) | Z xlp (\$/yr) | Z rel diff | tech-total build diff (MW, all techs) | max per-resource build diff (MW) | zone-weighted-mean price diff (\$/MWh) | max hourly price diff (\$/MWh) | range test | independent solve (s) |
|---|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x | 1,663,372,184.9475 | 1,663,372,184.9475 | 1.0e-15 | 0 (gas_cc 975.35, gas_ct 1,873.04) | 761.1 | 6.4e-14 | 5.3e-11 | PASS | 13.4 |
| rts_gmlc_x_hgas | 2,463,140,303.8762 | 2,463,140,303.8762 | 0 | 0 | 756.9 | 8.5e-14 | 7.1e-10 | PASS | 15.4 |
| rts_gmlc_x_ret | 1,811,110,438.5793 | 1,811,110,438.5793 | 2.6e-16 | 0 | 684.7 | 9.2e-14 | 4.4e-10 | PASS | 13.6 |
| rts_gmlc_x_lcstor | 1,662,534,540.3125 | 1,662,534,540.3125 | 1.9e-15 | 0 (battery_4h 111.66 MW) | 1,124.5 (storage energy 303.0 MWh) | 7.1e-15 | 1.6e-10 | PASS | 34.9 |
Weighted-mean prices (r1, r2, r3, \$/MWh): x 45.952 / 45.952 / 45.952; hgas 65.817 / 65.817 / 65.812; ret 45.971 / 45.971 / 45.966; lcstor 45.955 on all three zones. Fraction of zone-hours with price diff > 1e-4: 0 on all four.

### Health per case (`python -m capex run`, X(12))
| case | overall | warn | price_setter.unexplained | balance residual (MW) | SOC recompute / closure | USE weighted hours |
|---|---|---|---|---|---|---|
| rts_gmlc_x | pass (38 pass, 1 warn) | `ts.fit`: 33 flags (energy_err_pre 0.0815 > 0.05; per-resource |s_q - 1| up to 0.174 for vre:317_wind_1; clipping residuals up to 0.038) | 0 | 3.2e-12 | 1.4e-12 / 1.4e-12 | 12 |
| rts_gmlc_x_hgas | pass (38 pass, 1 warn) | same `ts.fit` | 0 | 6.4e-12 | 9.1e-12 / 1.1e-11 | 10 |
| rts_gmlc_x_ret | pass (38 pass, 1 warn) | same `ts.fit` | 0 | 2.4e-11 | 2.6e-11 / 2.6e-11 | 12 |
| rts_gmlc_x_lcstor | pass (38 pass, 1 warn) | same `ts.fit` | 0 | 3.6e-12 | 3.8e-13 / 3.4e-13 | 10 |

Price-setter report (weighted-hour shares, per zone, identical across r1-r3 except where noted): `rts_gmlc_x`: gas_cc MARGINAL_UNIT 56.5%, gas_ct 38.8%, oil_ct 1.7%, STORAGE_CH 2.0%, STORAGE_DIS 0.5%, VOLL 0.14%, CAPACITY_RENT 0.3% (gas_cc). `_hgas`: gas_cc 79.6%, gas_ct 17.2-17.5%, oil_ct 1.3%, storage 0.8-1.0%, VOLL 0.11%, CAPACITY_RENT wind 0.15%, solar_pv 0.05%, gas_cc 0.46%, gas_ct 0.12%. `_ret`: gas_cc 56.8%, gas_ct 38.5%, TIE_AT_BOUND gas_ct 0.31%, oil_ct 1.7%, VOLL 0.14%. `_lcstor`: gas_cc 55.9%, gas_ct 35.9%, oil_ct 1.6%, battery_4h CH 2.4% / DIS 1.6%, existing storage CH 1.3% / DIS 1.2%, VOLL 0.11%.

Binding families (`binding.csv`, `rts_gmlc_x`): bal 100%; gen_max 77.6% of weighted rows; st_soc 100%; st_emax 79.7%; st_pwr 87.3%; flow_ub 24.2% and flow_lb 26.1%; `x_ub`, `xP_ub`, `xE_ub` (candidate caps) and `use_ub` 0 (no candidate at its cap, as expected with infinite X^max). `_lcstor`: same pattern (flow_ub 23.8%, flow_lb 26.3%).

### Findings
1. **F5b-1b-1 `rts_gmlc_x_lcstor` — X(12) solve time (reported, not judged).** CLI solve 168.7 s (wall 173 s, 282,266 simplex iterations, 172,200 x 172,550) (the other three X(12) solves take 23-36 s); target <= 60 s is not met on this 2-core cloud workspace with a concurrent run. Judged timings are the Actions runs (section 8). The other three solve in 23-36 s.
2. **F5b-1b-2 all four — per-zone build split is non-unique (non-blocking).** The model and the independent LP agree on Z (<= 1e-15) and on tech totals across zones (gas_cc, gas_ct, wind, solar_pv, battery_4h all identical), but differ in the split between zones by 685-1,125 MW per resource (e.g. `rts_gmlc_x`: model builds gas_cc 975 MW in r1 only; the independent LP spreads it 465 / 360 / 150 MW over r1/r2/r3). Zone prices are equal (45.952 on all three zones, differences <= 1e-13) so zone placement is degenerate when the transport network is not binding on price. The section 6 test passes because it compares each tech-zone group to the independent build *range*. A study that reports per-zone builds should use `build_range.csv` ranges, not point values (links to Q3/Q15).
3. **F5b-1b-3 all four — `ts.fit` health warning (non-blocking, identical on all four).** Same 33 flags: pre-fit energy error 0.0815 > 0.05, per-resource scale factors up to 0.174 off 1 (vre:317_wind_1), clipping residuals up to 0.038 (vre:317_wind_1). It is a property of the 12-period clustering of the shared RTS-GMLC data, not of the build LP.
4. **F5b-1b-4 `rts_gmlc_x_ret`, `rts_gmlc_x_lcstor` — certificate tests not parametrised (coverage gap, non-blocking).** `test_certs.py` `RUNS` includes X(12) only for `rts_gmlc_x` and `rts_gmlc_x_hgas`; section 4 says every run, and the item lists all four. C1-C9 for `_ret` and `_lcstor` are judged here from the CLI `build_cert.csv`, `build_cert_summary.csv` and `health.csv` only (all pass); there is no independent verifier recompute (`g5blib.certificates`) of them. No test was written. Suggested follow-up: add the two X(12) `slow` params in the next verifier item.
5. **F5b-1b-5 X-family — I/P battery reduced (coverage gap, non-blocking).** Section 5 lists I1-I7 and P1-P5 on X(12) of `_x`, `_hgas`, `_lcstor`; `test_x12_invariance_and_perturbation_battery` runs I4, I6, P2 (+10% only) and P4 (docstring: "reduced battery"). I1, I2, I3, I5, I7, P1, P3, P5 are not run at X(12) (they pass on the toys, Part 1a). P5 would be reported, not judged.
6. **F5b-1b-6 `rts_gmlc_x_hgas` — build mix (information).** At the higher gas price X(12) builds wind r1 317.6 MW and solar_pv r3 706.5 MW in addition to 2,758 MW of gas (gas_cc 2,270.5, gas_ct 487.0); base `rts_gmlc_x`, `_ret`, `_lcstor` build gas only (plus 111.7 MW battery_4h in `_lcstor`). Unbuilt solar_pv/wind rows have R/C of 0.59-0.70 on `_x`, `_ret`, `_lcstor` (rent 75-117 k vs cost 127-167 k \$/MW-yr) and 0.86-0.94 on `_hgas` (closer to entry).
7. **F5b-1b-7 `rts_gmlc_x_lcstor` — what the long-duration and longer batteries do (information).** Only battery_4h is built (111.7 MW / 446.6 MWh, r1, interior, R = C to 1e-15); battery_6h/8h/10h and ldes_100h stay at zero with R = C (ties). Offering the battery family lowers Z from 1,663,372,185 (`_x`) to 1,662,534,540 \$/yr (-837,645 \$/yr, -0.050%), and the battery_4h build goes with 42 MW less gas_ct (1,873 MW in `_x` vs 1,831 MW here) and 24 MW less gas_cc (975.4 vs 951.6 MW), total new MW 2,848 vs 2,895.
8. **F5b-1b-8 `rts_gmlc_x_ret` — TIE_AT_BOUND (information).** 27 weighted hours per zone (0.31%) are flagged `gas_ct` TIE_AT_BOUND in the price-setter report; they are not UNEXPLAINED and do not fail health.

No test failures, no weakened or modified tests, no tolerance changed. Run artefacts: `/tmp/g5b6a2/out/<case>/`, pytest logs `/tmp/g5b6a2/pt_*.log`, ad hoc xcheck `/tmp/g5b6a2/adhoc_<case>.json`.

### Slow suite on Actions (run 48682633444, `part=slow`, ref `gate-5b`; read by G5b-6b, was fix2c)
Source: the four `gate5b-slow-*` artifacts could **not** be downloaded from the verifier workspace (the artifact blob host `productionresultssa5.blob.core.windows.net` is refused by the agent proxy, HTTP 403). The same pytest output (`pytest -v -m slow --durations=0`, the text that goes into `pytest.<case>.log`) was read from the job logs (`gh api .../actions/jobs/<id>/logs`), so the counts and durations below are pytest's own, not the junit XML. Every job concluded `success`. Each job collects the whole slow suite and runs only its own case (`CAPEX_SLOW_CASE`); the "skipped" counts are the other cases' parametrisations, not skipped checks.
| case (job) | passed | failed | skipped (other cases' params) | warnings | pytest wall time | slowest tests (s) |
|---|---|---|---|---|---|---|
| `rts_gmlc_x` | 19 | 0 | 47 | 1 | 1,570.8 s (26:10) | I3 x1e-3 313.8; I2 241.6; I7 204.8; I1 195.0; xcheck 182.1; I5 150.4; P1 99.4; battery 96.3; P3 29.9; P5 18.1; I3 x1e3 13.3 |
| `rts_gmlc_x_hgas` | 19 | 0 | 47 | 1 | 2,504.4 s (41:44) | I3 x1e-3 345.9; xcheck 344.2; I5 319.3; I2 297.3; I7 260.2; battery 244.1; P1 213.2; I1 192.8; I3 x1e3 180.5; P3 50.0; P5 30.2 |
| `rts_gmlc_x_ret` | 9 | 0 | 57 | 0 | 343.4 s (5:43) | xcheck 314.0; certificates C1-C7, C9 (8 tests) each < 0.2 |
| `rts_gmlc_x_lcstor` | 19 | 0 | 47 | 1 | 5,559.4 s (1:32:39) | xcheck 752.6; I3 x1e-3 718.4; P1 658.3; I7 655.6; I3 x1e3 638.2; battery 561.2; I5 490.7; I2 385.4; P3 246.5; P5 154.0; I1 139.4 |
| **total** | **66** | **0** | n/a | | | |
Tests per full case (19): 8 certificates (C1-C7, C9), the reduced battery (I4, I6, P2, P4), I1, I2, I3 (two scales), I5, I7, P1, P3, P5, and the xcheck Z/build agreement; `_ret` has certificates + xcheck only (it is not in the section 5 case list). 0 failed, 0 xfailed, 0 errors; the table has no failure, so there is **no finding for G5b-8 from a test failure**. One pytest warning on `_x`, `_hgas`, `_lcstor` (P5): `record_property is incompatible with junit_family 'xunit2'`. F5b-6b-7 below.

### Part 2 (G5b-6b) — X(n) vs X0 and FY (gate-5b.md section 7), 2026-12-11

Verifier: G5b-6b, branch `gate-5b`, base commit `c56bb3b`, tools `scripts/gate5b/g5b6b_q.py` (Q2, Q3, Q3g, Q15-Q18 on run folders, uses the Gate-5 verifier harness `tests/test_gate5_comparison.py` and `tests/g5pdc.py` for Q2/Q3/Q15 and the PDC metrics, no capex import) and `scripts/gate5b/g5b6b_nconv.py` (n-convergence when X0 is missing). Thresholds are the spec numbers and are not parameters of either script. No test, tolerance, source or case file was changed.

**Data access (what was and was not judged).** The Actions artifacts of runs 48288057156 (xn) and 48217635751 (x0, fy, solver, scaling) are stored on the same blob host that the agent proxy refuses (HTTP 403 on every `.../artifacts/<id>/zip`; the job logs are reachable but carry only timing tables, no builds or costs). So the X0 and FY outputs of `rts_gmlc_x`, `_hgas`, `_ret`, `_lcstor` (X0 job: 1.5 M rows, 1,896-2,470 s on Actions; FY12 about 200 s on 4 cores) could **not be read and are too big to re-solve here** (limit about 5 min). What could be done in the workspace: **`_green_cp`** completely (X0, X0 with build range, X(8/12/16/24), FY(8/12/16/24); 1-3 s each) and **`_green`** completely (X0 solved in 283.7 s wall, 279.3 s solve, 336,000 x 318,443, health pass; X(n) 4-18 s; FY(n) 4 s). Those two cases are judged in full below. The other four cases get Z and build totals of X(n) re-run locally (n = 8, 12, 16, 24; `_lcstor` not re-run, 169 s at n = 12 and more beyond) and are marked **NOT JUDGED** where a metric needs X0 or FY. Local X(n) of `rts_gmlc_x`, `_hgas`, `_ret` at n = 12 reproduce Part 1b to the printed digits (Z 1,663,372,185 / 2,463,140,304 / 1,811,110,439; same builds), a check that the local numbers are the Actions numbers. Local runs: this workspace (2 cores), HiGHS 1.16.0, formulation F-0.6, run folders in the verifier scratch directory (not committed); timings here are not judged.

#### Q2 and Q3 at n = 12 (the first thing asked)
| case | X0 source | Q2 \|Z_X(12)-Z_X0\|/Z_X0 (limit 2%) | Q3 per tech (limit max(10% x_X0, 2% sum x_X0)) | Q3g non-vacuity |
|---|---|---|---|---|
| `rts_gmlc_x` | X0 point exists on Actions (not readable here) | NOT JUDGED (data) | NOT JUDGED (data) | NOT JUDGED (X(12) builds CC 975 / CT 1,873 MW) |
| `_hgas` | same | NOT JUDGED (data) | NOT JUDGED (data) | NOT JUDGED |
| `_ret` | same | NOT JUDGED (data) | NOT JUDGED (data) | NOT JUDGED |
| `_green` | local re-solve, point build; **no build range exists** (X0r timed out on Actions) | 0.921% **PASS** | **FAIL**: gas_ct 349.8 > 307.0 MW; solar_pv 903.2 > 244.9 MW; gas_cc 178.5 <= 774.4 pass; wind, battery_4h, ldes_100h 0 vs 0 | **PASS** (sum x_X0 12,245 MW: gas_cc 63.2%, gas_ct 25.1%, solar_pv 11.7%) |
| `_green_cp` | local re-solve; build range computed locally | 0.804% **PASS** | **PASS**: gas_cc 15.3 <= 812.2; gas_ct 181.3 <= 338.7 MW. Both techs flagged "range pending (Gate 6 carry C6-1)" (X0 range gas_cc [8,100.7, 8,144.0], gas_ct [3,364.9, 3,408.2] MW, width 43 MW); the pass holds for every point in the range (worst gap 241 MW <= 336) | **PASS** (sum 11,509 MW: gas_cc 70.6%, gas_ct 29.4%) |
| `_lcstor` | **X0 lost** (job failed, artifact 1 KB) | X0 lost, Gate 6 carry | X0 lost, Gate 6 carry | X0 lost, Gate 6 carry |

#### `rts_gmlc_x_green_cp` (copper plate, CC + CT only; X0: gas_cc 8,121.96 MW, gas_ct 3,386.94 MW, Z 3,610,930,868)
| n | Q2 | Q3 gas_cc diff / limit 812.2 | Q3 gas_ct diff / limit 338.7 | Q3 | Q15 trimmed W1/mean (<= 0.05) | Q16 regret (<= 1%, >= 0) | Q17 USE_FY MWh vs limit 3,092.6 (USE_X0 2,421.9) | Q18 q05 err / share <= $0 diff | n verdict |
|---|---|---|---|---|---|---|---|---|---|
| 8 | 0.867% P | 90.1 | 161.2 | P | 0.00234 P | 0.981% P | 9,248 **F** | 0 $/MWh; 0.00 pp P | **FAIL** (Q17) |
| 12 | 0.804% P | 15.3 | 181.3 | P | 0.00042 P | 0.642% P | 7,313 **F** | 0; 0.00 pp P | **FAIL** (Q17) |
| 16 | 0.319% P | 21.3 | 219.4 | P | 0.00050 P | 0.910% P | 8,856 **F** | 0; 0.00 pp P | **FAIL** (Q17) |
| 24 | 0.327% P | 18.5 | 139.2 | P | 0.00039 P | 0.248% P | 4,894 **F** | 0; 0.00 pp P | **FAIL** (Q17) |
Q17 hours (weighted hours with USE): X0 13 (the breakeven is 13.03 h); FY(8/12/16/24) 37 / 34 / 36 / 28. Q16 uses Z_FY on the X0 basis: the FY run carries the fleet as existing (Z_inv = 0, its fixed cost in Z0), so Z_FY(X0 basis) = Z_FY total - Z0 of the candidate rows + Z_inv of X(n) (the same formula as the C8 test; F5b-6b-6). C8 holds at every n (regret >= 0: 0.25% to 0.98%). The full (untrimmed) W1/mean of X(n) vs FY(n) is 0.27-0.38; Q15 judges the trimmed form, which excludes the top 5% (the VOLL hours), so it says nothing about scarcity prices. Q18 prices: mean pi_X0 = 46.50 $/MWh; the 5th percentile and share <= $0 are identical (price never <= 0). Z(X(n)) is below Z_X0 at n = 8, 12 (by 0.87%, 0.80%) and at 16, 24 (by 0.32%, 0.33%): the clustered model under-states cost, never over-states it, here.

**Q17 for `green_cp` (owner d97): FAIL at every n in {8, 12, 16, 24}**, the first time the test warning is judged: the X(12) fleet, dispatched over the full year, has 7,313 MWh of USE against the limit 3,092.6 MWh (2.36x the limit, 3.02x USE_X0 = 2,422 MWh; limit is 1.25 x USE_X0 + 65 MWh). In energy terms it is small (7.3 GWh of 65.3 TWh, 0.011% vs 0.004% at X0), but the test is a ratio to a small base and the number of USE hours grows 13 -> 34. Direction: X(n) builds less firm capacity than X0 (CC + CT 11,312 MW at n = 12 vs 11,509 MW at X0; the CT shortfall is 5.4% at n = 12), and the FY dispatch then sees extra shortage hours that the representative periods did not. n = 24 is the closest (4,894 MWh, 1.58x the limit).

#### `rts_gmlc_x_green` (no existing resources, 3 zones; X0: gas_cc 7,743.5, gas_ct 3,069.9, solar_pv 1,431.9 MW; Z 3,590,190,718)
| n | Q2 | Q3 gas_cc diff / 774.4 | Q3 gas_ct diff / 307.0 | Q3 solar_pv diff / 244.9 | Q3 | Q15 (<= 0.05) | Q16 regret (<= 1%) | Q17 USE_FY MWh vs limit 3,136.3 (USE_X0 2,456.8) | Q18 | n verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 | 0.932% P | 168.8 | 366.5 **F** | 983.3 **F** | **F** | 0.00103 P | 10.40% **F** | 47,282 **F** | P | **FAIL** (Q3, Q16, Q17) |
| 12 | 0.921% P | 178.5 | 349.8 **F** | 903.2 **F** | **F** | 0.00078 P | 6.21% **F** | 31,562 **F** | P | **FAIL** (Q3, Q16, Q17) |
| 16 | 0.354% P | 107.7 | 63.6 | 158.7 | P | 0.00442 P | 0.349% P | 5,183 **F** | P | **FAIL** (Q17 only) |
| 24 | 0.382% P | 78.9 | 92.3 | 19.7 | P | 0.00370 P | 0.591% P | 6,818 **F** | P | **FAIL** (Q17 only) |
wind, battery_4h, ldes_100h: 0 MW at X0 and at every X(n) (Q3 limit 244.9 MW, pass). Q17 hours: X0 12 (weighted zone-hours); FY(8/12/16/24) 203 / 95 / 24 / 27. Q18: q05 error 0 (to 4e-15) and share <= $0 equal (0.00%) at every n. Full W1/mean of X(n) vs FY(n): 0.71, 0.61, 0.18, 0.24; trimmed Q15 passes at every n, with the same caveat as above. Per tech-zone builds (reported, not judged; MW, X0 / X(12) / X(16)): r1 gas_cc 1,944 / 1,244 / 3,829, r2 gas_cc 3,329 / 3,559 / 1,801, r3 gas_cc 2,470 / 3,119 / 2,006; the zone split moves by more than 1,800 MW between n while the tech totals at n = 16 and 24 are close to X0, the same non-uniqueness as F5b-1b-2 (prices equal across zones).
Degeneracy of X0 (why the X0 point may be fragile): `build_cert.csv` of the X0 shows r1 solar_pv at_zero with R/C = 0.975 and r1/r3 battery_4h, all ldes_100h at_zero with R = C (ties). No `build_range.csv` exists for this X0 (the Actions X0r job timed out; I did not compute it here: about 70x the main solve), so DECISIONS 89 gives no "range pending" exemption: the solar_pv and gas_ct fails at n = 8, 12 stand as point failures and are the most likely rows to turn into "range pending" once C6-1 delivers ranges.

#### The other four cases: what can and cannot be said (X(n) rebuilt locally; Z and build totals; no X0, no FY)
| case | n = 8 | n = 12 | n = 16 | n = 24 | read against X(24), not X0 (Q3 rule with X(24) in place of X0; information, **not a Q3 verdict**) |
|---|---|---|---|---|---|
| `rts_gmlc_x` Z; CC / CT MW | 1,677.19 M; 972 / 1,876 | 1,663.37 M; 975 / 1,873 | 1,660.64 M; 983 / 1,866 | 1,670.57 M; 1,004 / 2,053 | all techs within at n = 8, 12, 16; \|dZ\| 0.40%, 0.43%, 0.59%. CT at n = 24 is +9.6% above n = 12 (a drift of 180 MW with n) |
| `_hgas` Z; CC / CT / PV / wind MW | 2,489.17 M; 2,425 / 369 / 664 / 0 | 2,463.14 M; 2,271 / 487 / 707 / 318 | 2,460.95 M; 2,306 / 460 / 417 / 259 | 2,475.27 M; 2,407 / 616 / 201 / 0 | outside the rule at every n (gas_ct, solar_pv, wind move by 129-506 MW); wind is 0, 318, 259, 0 MW and PV 664, 707, 417, 201 MW over n: the renewable mix is unstable in n |
| `_ret` Z; CC / CT MW | 1,824.93 M; 1,672 / 1,876 | 1,811.11 M; 1,675 / 1,873 | 1,808.38 M; 1,683 / 1,866 | 1,818.26 M; 1,704 / 2,053 | same pattern as `rts_gmlc_x`: within at n = 8, 12, 16; CT +9.6% at n = 24 |
| `_lcstor` | not re-run | Part 1b: CC 951.6, CT 1,831.3, battery_4h 111.7 MW | not re-run | not re-run | X0 lost; a Gate 6 carry |
For these four cases Q2, Q3, Q3g, Q15, Q16, Q17, Q18 and (for `_lcstor`) Q19 are **NOT JUDGED**: they need X0 and/or FY outputs I could not read. Q19 additionally needs the storage dispatch of X0, which is lost for `_lcstor`.

#### n* (section 7 rule)
- The rule: n* = 12 stays if every judged section 7 metric passes on all cases and re-sweep values; otherwise the smallest passing n is proposed (owner decides, DECISIONS 73(1)); if no n <= 24 passes, Gate 5b reports the failing metrics and no tolerance is edited.
- With the two cases I could judge: **no n in {8, 12, 16, 24} passes**, because Q17 fails at every n on both cases (the `green_cp` and `green` USE ratios are 1.6x to 15x the limit). **n = 12 itself fails** on `_green` (Q3 gas_ct and solar_pv, Q16 6.2%, Q17), so the "keep 12" outcome is not supported by the evidence.
- If Q17 is set aside (it is not, and I did not change it), n = 16 is the smallest n at which every other judged metric (Q2, Q3, Q15, Q16, Q18) passes on both judged cases; n = 8 and 12 fail on `_green`. n = 16 is 1.1-1.8x the X(12) solve time in these runs (green 9.6 s vs 5.4 s; `rts_gmlc_x` 26 s vs 24 s; green_cp 7 ms vs 5 ms).
- **Recommendation for the owner:** do not call n* = 12 validated; the formal outcome is "no n <= 24 passes, failing metric Q17"; the practical candidate is n = 16 pending (a) the owner's decision on Q17 (see F5b-6b-2) and (b) the Q2/Q3/Q15-Q19 evidence for `rts_gmlc_x`, `_hgas`, `_ret`, `_lcstor`, which needs the X0/FY artifacts to be read once the blob host is reachable (F5b-6b-1). The rule is "all judged cases", so the four unread cases can still move this answer, and `_hgas`'s unstable renewable mix is the case I would expect to push n up, not down.

#### CT note (spec section 7 accuracy risk)
- `green_cp`: the only miss-prone tech is gas_ct, and it is below X0 at every n (-4.8%, -5.4%, -6.5%, -4.1%) but inside the Q3 limit (10% of 3,387 MW = 339 MW; worst 219 MW). One forced period (`peak_load|peak_net_load`, w = 1) at every n. That is the pattern the spec predicts (CT revenue from the ~13 VOLL hours; the shortfall is a peak-selection effect, not a clustering failure) and it is consistent with the Q17 fail, which the CT shortfall feeds. I cannot prove the mechanism from these runs.
- `green`: the gas_ct Q3 fail at n = 8, 12 (-11.9%, -11.4%) is **not** explained by the CT note alone: it comes with a solar_pv shortfall of 69% and 63% at n = 8 and 12 (449 and 529 vs 1,432 MW) that has nothing to do with the VOLL peak hours (solar is built for energy value; r1 solar sits at R/C = 0.975 at X0). The two forced periods (peak, min_renewable) have w = 1 at every n, so peak selection does not change with n, yet both fails vanish at n = 16. The more likely reading is how the 8 and 12 representative periods weight solar availability, which is a clustering-quality effect. Reviewers should not file this under the CT peak-selection note.
- `rts_gmlc_x`, `_ret`: CT 1,873 MW at n = 12 and 2,053 MW at n = 24 (+9.6%) while CC changes by 3%: CT moves with n; X0 would settle which n is right, and I have no X0 for them.

### Bottom line (Part 2)
- **I cannot yet say whether X(12) builds what full chronology builds for the four main cases** (`rts_gmlc_x`, `_hgas`, `_ret`, `_lcstor`): their X0/FY results sit on Actions artifacts the workspace proxy refuses, and X0 is too big to re-solve here (`_lcstor` X0 was lost anyway). Two cases were judged in full.
- **Where I could judge, X(12) is not good enough on `_green`:** total cost is within 0.9% (Q2 pass) but the build mix is wrong (gas_ct 11% low, solar_pv 63% low, both fail Q3) and the X(12) fleet costs 6.2% more than the optimum when run over the full year (regret limit 1%). On `_green_cp` X(12) passes Q2, Q3, Q15, Q16 and Q18 (gas_cc within 0.2%, gas_ct 5% low; total cost 0.8% low).
- **Adequacy (Q17, d97) fails on both cases at every n up to 24:** the X(n) fleet leaves 2x to 19x the unserved energy of the optimum in the full-year check (1.6x to 15x the allowed limit of about 1.25x). Small in energy terms (0.011% of annual energy at n = 12 on `green_cp`), but it is the spec number and I did not loosen it.
- **n\*:** no n <= 24 passes every judged metric (Q17); n = 12 specifically fails `_green` on Q3 and Q16; n = 16 is the smallest n where everything except Q17 passes on the two judged cases and costs about the same to solve. Recommendation: do not treat 12 as validated; the owner decides on n = 16 and on the Q17 threshold, after the four unread cases are judged.
- Slow suite (run 48682633444): 66 tests passed, 0 failed, on all four cases.

### Findings (Part 2, for G5b-8)
1. **F5b-6b-1 data access (blocking the judgement of 4 of 6 cases).** The agent proxy refuses `productionresultssa5.blob.core.windows.net`, so no `gate5b-*` artifact zip can be downloaded (X0, FY, xn, slow); only job logs are readable. Q2/Q3/Q3g/Q15-Q19 for `rts_gmlc_x`, `_hgas`, `_ret` and `_lcstor` are NOT JUDGED. Fix options (owner/main session): allow that host for the verifier session and re-run `scripts/gate5b/g5b6b_q.py` per case (it needs `X0/`, `FY12/`, `X<n>/` folders); or add to `gate5b_run.py summary` (which already goes to the job log) one line per run with Z, `capacity.csv` totals by tech, USE and weighted USE hours so Q2/Q3/Q16/Q17 can be judged from logs alone (Q15/Q18 still need hourly prices).
2. **F5b-6b-2 Q17 fails on both judged cases at every n (d97 judged).** `green_cp` 2.4x the limit at n = 12 (1.6x at n = 24); `green` 10x at n = 12, 1.65x at n = 16. Findings for the review: (a) the metric is a ratio to a small base (X0 USE 0.004% of energy), so a few more shortage hours fails it; (b) USE_FY/USE_X0 is not monotone in n (`green`: 31,562 / 5,183 / 6,818 MWh at n = 12 / 16 / 24); (c) the decision on whether the [P] threshold stays or the check is reworded (for example a cap on the added USE hours) is the owner's; **no threshold was changed here**.
3. **F5b-6b-3 `rts_gmlc_x_green`: n = 12 fails Q3 and Q16.** gas_ct and solar_pv outside the limits at n = 8, 12; regret 10.4% and 6.2%; n = 16 and 24 pass Q2/Q3/Q15/Q16/Q18. The X0 here has no build range (X0r timed out): the solar_pv row is the likeliest to become "range pending (C6-1)"; R/C of r1 solar 0.975 and R = C ties in storage make the X0 point fragile. Until C6-1, treat as a point failure.
4. **F5b-6b-4 `rts_gmlc_x_hgas`: the renewable mix is unstable in n.** Wind 0 / 318 / 259 / 0 MW and PV 664 / 707 / 417 / 201 MW at n = 8 / 12 / 16 / 24 (Z within 0.6% of X(24) throughout). Q3 against an X0 point will be fragile for wind and PV; the X0 range (C6-1) is needed before a verdict.
5. **F5b-6b-5 CT builds drift with n on `rts_gmlc_x` and `_ret`** (1,873 MW at n = 12, 2,053 MW at n = 24, +9.6%). Judge with X0 when readable; cite the section 7 CT note only for forced-peak effects, not this.
6. **F5b-6b-6 Q16 needs a stated formula.** The FY run (fleet as existing) reports a total that excludes the fleet's capex and carries only its fixed cost in Z0 (green_cp: FY total 2,253 M vs X0 3,611 M, an apparent -37%). Section 7 and benchmarks.md Q16 do not say so. I used Z_FY(X0 basis) = Z_FY total - Z0 of the candidate rows + Z_inv of X(n*) (identical to the C8 test in `tests/gate5b/test_certs.py`); suggest one sentence in section 7. Z0 rows for the fleet equal x times the FOM rate (CC 8,106.7 MW x 30,000 $/MW-yr = 243.2 M), which is also inside `c_data`/Z_inv, hence the swap.
7. **F5b-6b-7 P5 values are lost in the slow run.** `record_property` is dropped under `junit_family xunit2` (pytest warning on `_x`, `_hgas`, `_lcstor`) and stdout of passing tests is not shown by `pytest -v`, so the P5 "new MW at load x 1.1" numbers (reported, not judged) are in neither the junit nor the log. Set `junit_family=xunit1` (or `-o junit_family=legacy`) in the workflow call, or write the numbers to the log with `-rP`/`print` + `-s`. No test failed.
8. **F5b-6b-8 Slow suite is clean but long.** `_lcstor` 5,559 s of pytest (xcheck 753 s, I3 718 s); no failures; nothing to fix beyond item 7. `_ret` runs certificates + xcheck only (not in the section 5 list).
9. **F5b-6b-9 clustered cost is below the optimum.** Z(X(n)) < Z_X0 on both judged cases at all n (green_cp 0.3-0.9%, green 0.35-0.93%), as the model relaxes the chronology; Q2 passes, but the sign matters for the review text ("X(n) is optimistic").

Run artefacts (not committed): local run folders under the verifier scratch directory (`.../scratchpad/local/<case>/{X0,X0r,X8,...,FY8,...}`), job logs of run 48682633444 and `*.q.txt` outputs of `g5b6b_q.py`.

### Part 3 — moved to Gate 6 carry C6-3 (DECISIONS 89)
