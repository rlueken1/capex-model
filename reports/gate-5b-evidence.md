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

**Data access.** First pass (workspace): the artifact blob host was refused by the agent proxy, so only `_green_cp` and `_green` could be judged (re-solved locally). **Resolved by `gate5b-summary.yml` (DECISIONS 91):** it ran `scripts/gate5b/g5b6b_q.py` and `g5b6b_nconv.py` inside Actions on runs 48288057156 and 48217635751 and committed the outputs to `reports/gate5b-data/` (`inventory.md`, `<case>.q.txt`, workflow run 48751358762, commit 65742c9). All numbers below for `_x`, `_hgas`, `_ret`, `_lcstor` are read from those files; `_green` and `_green_cp` Actions outputs equal my local re-solves line for line (Z, builds, Q2, Q3, Q15-Q18 at n = 12), which also validates the local runs. **Limits that remain:** FY exists on Actions only at n = 12, so Q15-Q18 are judged at n = 12 for the four main cases (for `_green`, `_green_cp` I also have local FY at n = 8, 16, 24); `_lcstor` has no X0 (job lost) so only Q15 (X(12) vs FY12) is judgeable; no X0 build range exists for any case but `_green_cp` (X0r jobs timed out), so there is no "range pending" exemption anywhere else and every Q3 miss is a point miss. Local runs (2 cores, HiGHS 1.16.0) are timings-not-judged.

#### Q2, Q3, Q16, Q17 at n = 12 (all cases)
| case | Q2 (<= 2%) | Q3 per tech (limit max(10% x_X0, 2% sum x_X0)) | Q3g | Q16 regret (<= 1%) | Q17 USE_FY vs limit (MWh) |
|---|---|---|---|---|---|
| `rts_gmlc_x` | 0.717% PASS | **FAIL**: gas_ct 1,873.0 vs X0 2,170.0 (diff 297.0 > 217.0, -13.7%); gas_cc 27.6 <= 100.3 pass | PASS (3,173 MW: CC 31.6%, CT 68.4%) | 3.37% **FAIL** | 10,744 vs 1,216 (USE_X0 920) **FAIL** |
| `_hgas` | 0.554% PASS | **FAIL**: gas_ct 487.0 vs 754.4 (diff 267.4 > 75.4); solar_pv 706.5 vs 97.1 (609.5 > 65.4); wind 317.6 vs 0 (317.6 > 65.4); gas_cc 147.9 <= 241.8 pass | PASS (3,270 MW: CC 74.0%, CT 23.1%, PV 3.0%) | 2.16% **FAIL** | 10,858 vs 1,163 (USE_X0 879) **FAIL** |
| `_ret` | 0.657% PASS | **FAIL**: gas_ct 1,873.0 vs 2,169.9 (296.9 > 217.0, -13.7%); gas_cc 27.8 <= 170.3 pass | PASS (3,873 MW: CC 44%, CT 56%) | 3.09% **FAIL** | 10,744 vs 1,216 (USE_X0 920) **FAIL** |
| `_lcstor` | X0 lost, Gate 6 carry | X0 lost, Gate 6 carry | X0 lost | X0 lost | X0 lost (Q15 only, below) |
| `_green` | 0.921% PASS | **FAIL**: gas_ct 349.8 > 307.0; solar_pv 903.2 > 244.9; gas_cc 178.5 <= 774.4 | PASS (12,245 MW: CC 63.2%, CT 25.1%, PV 11.7%) | 6.21% **FAIL** | 31,562 vs 3,136 **FAIL** |
| `_green_cp` | 0.804% PASS | PASS: gas_cc 15.3 <= 812.2; gas_ct 181.3 <= 338.7; both flagged "range pending (C6-1)", pass holds for every point of the local range | PASS (11,509 MW) | 0.642% PASS | 7,313 vs 3,093 **FAIL** |
No `build_range.csv` exists for X0 of `_x`, `_hgas`, `_ret`, `_green`, so their Q3 misses are point misses, not "range pending". Q15 (n = 12, trimmed, <= 0.05): `_x` 0.00128, `_hgas` 0.00344, `_ret` 0.00116, `_lcstor` 0.00169, `_green` 0.00078, `_green_cp` 0.00042, all PASS (full W1/mean 0.29-0.61: the trimmed form drops the VOLL tail). Q18 (n = 12): q05 error `_x` 0.280 $/MWh (0.006 x mean 45.47; limit 0.10), `_hgas` 0, `_ret` 0, share <= $0 equal (0.00%) on every case: PASS. Q19 (`_lcstor`) needs X0: not judged. Q17 weighted USE hours, FY12 vs X0: `_x` 51 vs 11, `_hgas` 50 vs 11, `_ret` 51 vs 12, `_green` 95 vs 12, `_green_cp` 34 vs 13.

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

#### `_x`, `_hgas`, `_ret` over n (X0 from run 48217635751; Q2 and Q3 at every n; FY exists only at n = 12)
| case | n | Q2 | Q3 (misses; diff vs limit MW) | Q3 |
|---|---|---|---|---|
| `_x` (X0: CC 1,003.0, CT 2,170.0; Z 1,675.38 M) | 8 | 0.108% P | gas_ct 293.9 > 217.0 | **F** |
| | 12 | 0.717% P | gas_ct 297.0 > 217.0 | **F** |
| | 16 | 0.880% P | gas_ct 304.2 > 217.0 | **F** |
| | 24 | 0.288% P | none (CT 117.1 <= 217.0; CC 1.3) | **P** |
| `_ret` (X0: CC 1,703.1, CT 2,169.9; Z 1,823.08 M) | 8 / 12 / 16 | 0.101% / 0.657% / 0.806% P | gas_ct 293.8 / 296.9 / 304.0 > 217.0 | **F** |
| | 24 | 0.264% P | none (CT 116.9) | **P** |
| `_hgas` (X0: CC 2,418.5, CT 754.4, PV 97.1, wind 0; Z 2,476.85 M) | 8 | 0.497% P | gas_ct 385.2 > 75.4; solar_pv 567.1 > 65.4 | **F** |
| | 12 | 0.554% P | gas_ct 267.4; solar_pv 609.5; wind 317.6 (limits 75.4 / 65.4 / 65.4) | **F** |
| | 16 | 0.642% P | gas_ct 294.8; solar_pv 319.9; wind 258.9 | **F** |
| | 24 | 0.064% P | gas_ct 138.2 > 75.4; solar_pv 103.8 > 65.4 (wind 0 pass) | **F** |
Q15-Q18 at n = 12 are in the table above (FY12 only). Z(X(n)) differs from Z_X0 by 0.06-0.93% with mixed sign (above at n = 8 on `_x`, `_ret`, `_hgas`; below at n = 12, 16, 24 except `_x`/`_ret`/`_hgas` n = 8); Q2 passes everywhere. `_hgas` has a thin X0 renewable build (PV 97 MW, wind 0; PV 3% of the total) so its Q3 limits for PV and wind are small (65 MW); no X(n) reproduces the zero wind of X0 except n = 8 and 24, and PV is above X0 at every n.

#### `_lcstor` (X0 lost)
Only Q15 is judgeable: X(12) vs FY12 trimmed W1/mean 0.00169 PASS (full 0.4515). Q2, Q3, Q3g, Q16, Q17, Q18, Q19 need X0: "X0 lost, Gate 6 carry". Information (X(n) over n, not a verdict): battery_4h 111.7 / 111.7 / 111.7 / 284.9 MW at n = 8 / 12 / 16 / 24; CC 964 / 952 / 972 / 985; CT 1,819 / 1,831 / 1,811 / 1,805; Z 1,676.38 / 1,662.53 / 1,660.01 / 1,667.64 M. The battery build jumps +173 MW (+155%) between n = 16 and 24, so the battery's n-stability is the open question for this case.

#### n* (section 7 rule)
- Rule: n* = 12 stays if every judged metric passes on all cases; otherwise the smallest passing n is proposed (owner decides, DECISIONS 73(1)); if no n <= 24 passes, Gate 5b reports the failing metrics and no tolerance is edited.
- **n = 12 fails on five of the six cases (all but `_green_cp`; `_lcstor` is unjudgeable):** Q3 fails on `_x`, `_hgas`, `_ret`, `_green` (gas_ct on all four; plus solar_pv on `_hgas`, `_green`; wind on `_hgas`); Q16 fails on `_x` (3.37%), `_hgas` (2.16%), `_ret` (3.09%), `_green` (6.21%); Q17 fails on all five judged cases. Q2, Q15, Q18 pass everywhere.
- **No n in {8, 12, 16, 24} passes every judged metric.** Q3 alone: n = 24 passes `_x`, `_ret`, `_green`, `_green_cp`, fails `_hgas` (gas_ct 138 > 75, solar_pv 104 > 65 MW) and `_lcstor` is unjudgeable; n = 16 passes `_green`, `_green_cp` but fails `_x`, `_ret`, `_hgas`. Q17 fails at every n on `_green_cp` and `_green`; for the four main cases Q16/Q17 exist at n = 12 only (FY at n = 24 was not run), so I cannot say whether n = 24 also fixes Q16 there.
- **Recommendation:** n* = 12 is **not** supported; formally, no n <= 24 passes (failing metrics: Q3 at every n on `_hgas`, Q3 gas_ct at n <= 16 on `_x`/`_ret`, Q16 at n = 12, Q17 everywhere). The only n that clears Q3 on `_x`, `_ret`, `_green`, `_green_cp` is **24** (X(24) solve 78 s vs 24 s for X(12) on `_x`, about 3x); it still needs an FY(24) run for Q16/Q17 on all cases before it can be proposed as n*, and `_hgas` (renewable mix unstable in n) fails Q3 even there. Suggested owner choices: (a) dispatch FY at n = 16 and 24 (the `fy` job with `n_star` = 24) and decide n* on that, (b) accept `_hgas` as a known Q3 failure with the X0 range (C6-1) pending, (c) decide whether the [P] thresholds for Q17/Q16 stay (not changed here), (d) consider more forced peak periods (a design change for Gate 6, not tested here).

#### CT note (spec section 7 accuracy risk)
- **`_x`, `_ret`, `_green_cp`: the CT note fits.** The only Q3 miss on `_x`/`_ret` is gas_ct (-13.7% at n = 12, -13.5% at n = 8, -14.0% at n = 16) while gas_cc is within 3%; at n = 24 CT is 2,053 MW (-5.4%) and passes. On `_green_cp` CT is 4-6.5% low at every n. The Q16/Q17 failures follow the same direction: with 297 MW less CT than X0 the FY dispatch has 51 weighted USE hours vs 11 at X0 (10,744 vs 920 MWh). That is a firm-capacity shortfall of the kind the spec predicts for energy-only pricing (CT revenue from ~12 VOLL hours in forced w = 1 periods). I cannot prove the mechanism from these runs (the forced-period set is the same at every n and the miss shrinks only at n = 24), so the review should say "consistent with" and not "caused by".
- **`_hgas`, `_green`: the CT note is not enough.** On `_hgas` CT is 35% low at n = 12 and PV is 7x X0 with 318 MW of wind that X0 does not build; on `_green` CT -11.4% comes with solar_pv -63%. These are energy-value effects of how 8-12 periods represent renewable availability, not the VOLL peak. Do not file them under the CT note.

### Bottom line (Part 2)
- **X(12) does not build what full chronology builds on the energy-only RTS cases.** On `_x` and `_ret` it gets gas_cc right (within 3%) and total cost right (Z within 0.7%), but builds about 14% too little gas CT (1,873 vs 2,170 MW), failing Q3; on `_hgas` it builds the wrong renewable mix as well (CT 35% low, PV 7x X0, wind 318 MW where X0 builds none); on `_green` solar_pv is 63% low and CT 11% low.
- **Run over the full year, the X(12) fleet costs 2-6% more than the optimum** (Q16 limit 1%): 3.4% `_x`, 2.2% `_hgas`, 3.1% `_ret`, 6.2% `_green`; only `_green_cp` passes (0.64%). It also leaves 5-13x the unserved energy of the optimum (Q17: 10,744 MWh vs 920 on `_x`; limit 1.25x). Price-shape checks (Q15, Q18) and cost (Q2) pass everywhere, so the clustered model prices the year well but under-builds firm capacity.
- **n\*:** no n <= 24 passes every judged metric. n = 12 is not supported. n = 24 clears Q3 on `_x`, `_ret`, `_green`, `_green_cp` (not `_hgas`) at about 3x the solve time, but its Q16/Q17 are unknown (no FY(24) on Actions). Owner decides; see the options above.
- `_lcstor`: only Q15 judgeable (pass); X0 lost, Gate 6 carry. Slow suite (run 48682633444): 66 passed, 0 failed.

### Findings (Part 2, for G5b-8)
1. **F5b-6b-1 data access: resolved by `gate5b-summary.yml`** (DECISIONS 91; outputs in `reports/gate5b-data/`). The proxy still refuses the artifact blob host from the workspace; the data now arrive through the committed summaries. Remaining gap: FY only at n = 12 for the four main cases.
2. **F5b-6b-2 Q17 fails on all five judged cases (d97 judged).** `green_cp` 2.4x the limit at n = 12 (fails at every n, 1.6x at n = 24); `green` 10x at n = 12 (1.65x at n = 16); `_x` and `_ret` 8.8x; `_hgas` 9.3x. The ratio is to a small base (X0 USE about 0.0014-0.004% of energy), so the owner should decide whether the [P] threshold stays or is reworded (for example a cap on added USE hours); **no threshold was changed**.
3. **F5b-6b-3 `_green`: n = 12 fails Q3 and Q16**; n = 16 and 24 pass Q2/Q3/Q15/Q16/Q18. X0 has no build range; r1 solar R/C = 0.975 and R = C storage ties make the X0 point fragile; solar_pv is the likeliest row to become "range pending (C6-1)".
4. **F5b-6b-4 `_hgas` fails Q3 at every n** (gas_ct and solar_pv at all four, wind at n = 12, 16), and the renewable mix is unstable in n (wind 0 / 318 / 259 / 0 MW, PV 664 / 707 / 417 / 201 MW). X0 builds PV 97 MW and no wind, so Q3 limits are 65 MW for those techs; the X0 range (C6-1) is needed before treating it as a genuine failure rather than non-uniqueness.
5. **F5b-6b-5 CT is the Q3 driver on `_x`/`_ret`** (-13.7% at n = 12, passes at n = 24, +9.6% vs n = 12). Consistent with the spec's forced-peak note (see CT note above), unproved.
6. **F5b-6b-6 Q16 needs a stated formula.** The FY run (fleet as existing) excludes the fleet's capex and carries only its fixed cost in Z0 (green_cp: FY total 2,253 M vs X0 3,611 M, an apparent -37%). I used Z_FY(X0 basis) = Z_FY total - Z0 of the candidate rows + Z_inv of X(n*) (same as the C8 test in `tests/gate5b/test_certs.py`); add one sentence to section 7.
7. **F5b-6b-7 P5 values are lost in the slow run.** `record_property` is dropped under `junit_family xunit2` (pytest warning on `_x`, `_hgas`, `_lcstor`) and `pytest -v` hides stdout of passing tests. Use `junit_family=xunit1` or print with `-rP`. No test failed.
8. **F5b-6b-8 Slow suite clean but long** (`_lcstor` 5,559 s; `_ret` runs certificates + xcheck only).
9. **F5b-6b-9 clustered cost is within 1% of the optimum at every n** (Q2 passes everywhere; sign mixed), so cost agreement hides the firm-capacity shortfall that Q16/Q17 expose.
10. **F5b-6b-10 FY at n = 24 (and 16) is missing for the four main cases.** Needed to decide n* between 12 and 24: dispatch `fy` with `n_star` = 24 (about 200 s of FY solve per case on Actions plus the X(24) solve; `_lcstor` about 330 s FY).
11. **F5b-6b-11 `_lcstor` battery build jumps at n = 24** (111.7 MW at n = 8-16, 284.9 MW at n = 24). With X0 lost, the battery's n-stability and Q19 cannot be judged; a carry for Gate 6 (X0 on a shorter horizon or a different solver setting).

Run artefacts: `reports/gate5b-data/*.q.txt` (Actions), local run folders under the verifier scratch directory (green cases), job logs of run 48682633444.

### Part 2 addendum (G6-0, 2026-12-11) — FY at n = 16 and 24 (C6-4, F5b-6b-10)
Source: `gate5b-expansion.yml` `part=fy` on `gate-6` (n\* = 16: run 48784472764; n\* = 24: run 48784499039; all 6 FY jobs per run
succeeded, 1–12 min each), read inside Actions by `gate5b-summary.yml` run 48850199380 (runs 48784472764 48784499039 48288057156
48217635751; commit 8f78b4e, `reports/gate5b-data/*.q.txt`, `inventory.md`). Same scripts and thresholds as Part 2; nothing edited.
X(16), X(24) here come from the FY jobs; their Q2/Q3 equal the Part 2 rows. `_green`, `_green_cp` Actions FY16/FY24 equal the local
re-solves in Part 2 line for line. Gate 5b verdicts (DECISIONS 93) are unchanged by this addendum; it is the Gate 6 baseline.

| case | Q16 regret n = 12 / 16 / 24 (≤ 1%) | Q17 USE_FY MWh n = 12 / 16 / 24 (limit) | USE weighted zone-hours FY 12/16/24 (X0) |
|---|---|---|---|
| `rts_gmlc_x` | 3.37% F / 3.26% F / **0.43% P** | 10,744 / 10,558 / 3,142 F (1,216) | 51 / 47 / 22 (11) |
| `_hgas` | 2.16% F / 2.42% F / **0.33% P** | 10,858 / 11,662 / 3,602 F (1,163) | 50 / 53 / 21 (11) |
| `_ret` | 3.09% F / 3.08% F / **0.42% P** | 10,744 / 10,721 / 3,174 F (1,216) | 51 / 52 / 23 (12) |
| `_green` | 6.21% F / **0.35% P** / **0.59% P** | 31,562 / 5,183 / 6,818 F (3,136) | 95 / 24 / 27 (12) |
| `_green_cp` | 0.64% P / 0.91% P / 0.25% P | 7,313 / 8,856 / 4,894 F (3,093) | 34 / 36 / 28 (13) |
| `_lcstor` | X0 lost | X0 lost | Q15 only: 0.00169 / 0.00124 / 0.00111 P |
Q15 and Q18 pass at n = 16 and 24 on every case (33/33 rows across n = 12/16/24). Q2/Q3 over n: Part 2 table.

**Reading.** (1) **n = 24 passes Q16 on all five judged cases** (0.25–0.59%), and with Q3 (Part 2) on four of five (`_hgas` fails Q3).
(2) **n = 16 does not help the existing-fleet cases:** `_x`, `_ret`, `_hgas` keep ~3% regret and ~10,600 MWh USE, the same as n = 12 —
the extra 4 medoids do not catch the shoulder; only the greenfield cases improve. This is consistent with the review §1 diagnosis
(shoulder hours, not n) and with Ward nesting (n = 16 splits clusters that do not hold the hot days). (3) **Q17 as written fails at
every n on every case**, including n = 24 (2.6–3.1× the limit); the [P] threshold is a ratio to a small base (C6-6). (4) Under the
reworked Q17r proposed in `docs/gates/gate-6.md` §3 (USE_FY − USE_X0 ≤ ΔK_Q3 · h\*), n = 24 would pass on `_x`, `_ret`, `_green_cp`
and fail on `_hgas` (1.93×) and `_green` (1.06×); n = 12 fails on all five (1.07–5.8×). Preview only; Gate 5b keeps its FAIL.
(5) Cost of n = 24: X(24) solve ~3× X(12) (Part 2 n\*). This is the bar the Gate 6 remedy must beat at fewer periods.

### Part 3 — moved to Gate 6 carry C6-3 (DECISIONS 89)
