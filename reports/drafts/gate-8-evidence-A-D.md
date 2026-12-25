# Gate 8 evidence — draft sections A and D (G8-8 part A, verifier)

Draft for `reports/gate-8-evidence.md` (gate-8.md §9). Written by the verifier from the frozen gate text (gate-8.md §2, §5, §8) and
formulation F-0.9 §7.0.11; the builder's diff (G8-4, `4efe8b2`) was not read. Sections B and C (per-year periods, perpetuity, C8-2) are
G8-8 part B and are not in this file. Nothing here changes a threshold.

Code under test: `gate-8` at `bca7fe1` (formulation version F-0.9). Actions run **51685381910** (`gate8-c81.yml`), judge
`scripts/g8/c81_judge.py` (read-only; job `judge_rts_early` 159774780011, job `judge_synth` 159791672297; the end-of-run `judge_rts` job 159791672368 repeats the RTS verdicts). Full judge output and tables:
`reports/gate8-data/c81/judge_rts_run51685381910.md` / `.json`, `judge_synth_run51685381910.md` / `.json`.

## A. `my.foresight` toys, chain / regret checks, mutations (gate-8.md §2)

Tests: `tests/test_g8_3_foresight.py` (verifier G8-3, written from the F-0.9 spec before the code existed, DECISIONS 129; toy
generator `tests/g8_toys.py`; cases `cases/T7f`, `cases/T8b`, T8d on `cases/T7q`). Result at `bca7fe1`: **134 passed, 0 failed,
0 xfail** locally (56.6 s, fast tier, this session); CI run **51685381791** on `bca7fe1`: success. The G8-4 builder removed the strict
xfail markers and edited no assertion (DECISIONS 130).

| Id | What is tested (test function, cases) | Expected (gate text) | Result |
|---|---|---|---|
| T7f myopic vs perfect | `test_toy_builds_by_vintage`, `test_toy_chain_eval_pf_totals_and_regret`, `test_toy_myopic_regret_by_year`, `test_toy_stranded_value` | PF: T then N, Z_PF 39.28 M$; myopic: G then N, Z_eval 43.28 M$; regret 4.0 M$ (rel 1e-9) | PASS. Re-run here: Z_PF 39,280,000, Z_chain = Z_eval 43,280,000, regret 4,000,000.0000000037 (rel 9e-16); stranded G 2025 = 6.0 M$ |
| T8b rolling look-ahead | same functions, T8b `myopic` and `rolling2` | PF = rolling(2): T, Nw, –, Z 44.28 M$; myopic: G, Nw, –, Z_eval 54.28 M$, regret 10.0 M$ | PASS. Re-run here (rolling 2): T 2025 100 MW, Nw 2026 100 MW, Z_chain = Z_eval = Z_PF = 44,280,000, regret 0 |
| T8c rolling identity | `test_t8c_rolling_k_ge_n_is_perfect_byte_for_byte` (20 cases: every Gate 7 toy + T7f, T8b, k = N and N + 1), `test_t8c_rolling_k_ge_n_rts_gmlc_x_my_lp_identity` (k = 4, 5) | one window, LP byte-identical to `perfect`, Z bit-identical, regret 0 (exact) | PASS (22 tests) |
| T8d myopic PRM | `test_t8d_myopic_prm_on_t7q` | kappa = 62,500 both years, builds as T7q, regret 0 | PASS. Re-run here through the C8-1 runner: kappa 62,500 / 62,500, builds base 100 / 110, peaker 31.25 / 34.375, regret 0 |
| T7a carry (A10) | `test_a10_f09_perfect_equals_f08` (16), `test_a10_f08_explicit_defaults_equal_the_committed_case` (3) | `perfect` (default): Gate 7 LPs byte-identical | PASS. On Actions: `perfect` Z equals the Gate 7 C7-1 value to 2e-13 (`_my`) and 2e-14 (`_my_prm`); no foresight file written |
| g1 `my.chain`, g2 `my.regret_sign`, g3 `my.fingerprint`, every window check | `test_health_g1_g2_g3_and_every_window_check_pass_on_good_runs` (6), `test_fingerprints_per_window_and_chain` (4), `test_fingerprint_is_reproducible_and_separates_modes`, `test_window_lp_columns_bounds_costs` (3), `test_regret_off_solves_windows_only`, `test_regret_on_solves_j_star_plus_two`, `test_rolling_k1_equals_myopic` | all pass on good runs; `my.regret = off` writes `skipped`, never `pass` | PASS |
| `my.window_feasible` | `test_window_feasible_fails_with_deficit_and_keeps_finished_windows` | a PRM deficit in a later window stops the run with a health fail and keeps the finished windows | PASS |
| M30 window end not truncated | `test_m30_window_end_not_truncated_fails_the_toy_and_zero_profit` (T7f, T8b) | toy fails (chain builds T, regret 0) and zero profit / C4 fail | PASS (mutation caught) |
| M31 fixed vintage keeps its cost | `test_m31_fixed_vintage_keeps_its_cost_fails_chain` (T7f, T8b) | `my.chain` legs (i), (iii) fail | PASS (mutation caught) |
| M32 vintage y(j+1) fixed instead of y(j) | `test_m32_next_vintage_fixed_instead_of_decided_one_fails_chain` (T8b rolling 2) | `my.chain` legs (i), (ii) fail | PASS (mutation caught) |

Independent closed forms: `test_closed_forms_match_spec_numbers` and `test_own_window_loop_on_case_files_reproduces_closed_form`
(the verifier's own scipy window loop, no `capex` code) reproduce 39.28 / 43.28 and 44.28 / 54.28 M$.

## D. C8-1 foresight runs on RTS-GMLC multi-year (gate-8.md §5)

Cases `rts_gmlc_x_my` and `rts_gmlc_x_my_prm` (Gate 7 cases, files unchanged; N = 4 model years 2025 / 2030 / 2035 / 2040, rho 7 %,
16 periods, shoulder k = 4). `perfect` = the case as committed (F-0.8). `myopic` and `rolling` k = 2 = the same case staged with
`my.foresight` (and `my.foresight_window: 2`) and `formulation_version: F-0.9` (`scripts/g8/c81_run.py`; needed by §7.0.11 item 11; with
`truncate` the F-0.9 LP equals the F-0.8 LP). `my.regret` on. All cost and growth paths are `assumed / low` (DECISIONS 26, 34, 67): the
numbers below show the mechanism and the size of the effect on this test system, not a PJM result.

### D.1 Verdict (judged; thresholds from gate-8.md §2, §5, §8)

| Check | `_my` perfect | `_my` myopic | `_my` rolling 2 | `_my_prm` perfect | `_my_prm` myopic | `_my_prm` rolling 2 |
|---|---|---|---|---|---|---|
| J1 exit 0, Optimal, valid, health fail rows = 0 (chain and every window) | PASS | PASS | PASS | PASS | PASS | PASS |
| J2 UNEXPLAINED = 0 every year of every window (counted by the judge from `price_setter.csv`; kappa class) | PASS | PASS | PASS | PASS | PASS | PASS |
| J3 C1–C9 pass in every window; L1 `build.linear` = 0 | PASS | PASS | PASS | PASS | PASS | PASS |
| J4 g1 `my.chain`: health pass + own legs (i) fixed x = x_max = chain x exactly, cost 0, set = item 2e; (ii) free bounds; (iii) Z_chain recomputed, rel ≤ 1e-9; (iv) abs(Z_chain − Z_eval) ≤ 1e-7 Z_PF | n/a | PASS ((iii) 0, (iv) 0) | PASS (0, 0) | n/a | PASS (0, 0) | PASS (1.4e-16, 0) |
| J5 g2 regret ≥ −1e-7 Z_PF | n/a | PASS (+623,599 $) | PASS (+29,124 $) | n/a | PASS (+235,300,802 $) | PASS (+3,999 $) |
| J6 g3 fingerprints: J* windows, pairwise different | n/a | PASS (4) | PASS (3) | n/a | PASS (4) | PASS (3) |
| J7 `my.window_feasible` | n/a | PASS (PRM off) | PASS (PRM off) | n/a | PASS (4 windows) | PASS (3 windows) |
| J8 per-vintage PV zero profit vs window coefficients (max gap, limit 1e-6) | n/a | PASS (1.2e-14) | PASS (8.5e-15) | n/a | PASS (4.5e-15) | PASS (2.6e-15) |
| J9 `windows/pf` Z = separately solved `perfect` Z (rel ≤ 1e-9) | n/a | PASS (0) | PASS (0) | n/a | PASS (0) | PASS (0) |
| J10 peak RSS ≤ 5.0 GiB (warn 4.0) | PASS 1.36 | PASS 1.98 | PASS 2.20 | PASS 1.36 | PASS 2.00 | PASS 2.20 |
| **Run verdict** | **PASS** | **PASS** | **PASS** | **PASS** | **PASS** | **PASS** |

Health status of every run is `warn` from one row, `ts.fit` (the Gate 7 C7-1 runs were also `warn`; no fail row). J4 legs and J8 are the
judge's own recompute from `builds.csv`, `windows/wNN/builds.csv`, `windows/wNN/pv_cost_by_year.csv`, `windows/eval`, `windows/pf`; they do
not read the model's `my.chain` value. Chain total equals the evaluation LP to the last digit in all four chains (years separable once
builds are fixed, as §7.0.11 item 4 says).

### D.2 Objective and regret (PV to 2025, 2024 $, without the constant Z0)

| Case | Mode | Z_PF $ | Z_chain = Z_eval $ | Regret $ PV | Regret % of Z_PF |
|---|---|---|---|---|---|
| `_my` | myopic | 22,432,140,782.58 | 22,432,764,382.00 | 623,599 | 0.0028 |
| `_my` | rolling 2 | 22,432,140,782.58 | 22,432,169,907.05 | 29,124 | 0.00013 |
| `_my_prm` | myopic | 28,097,021,823.53 | 28,332,322,625.60 | 235,300,802 | 0.837 |
| `_my_prm` | rolling 2 | 28,097,021,823.53 | 28,097,025,822.47 | 3,999 | 0.000014 |

Regret by model year, PV $ (a single year may be negative; only the total is sign-checked):

| Case, mode | 2025 | 2030 | 2035 | 2040 | Total |
|---|---|---|---|---|---|
| `_my` myopic | −94,352 | +81,417 | −248,530 | +885,065 | +623,599 |
| `_my` rolling 2 | −57,648 | +26,783 | +35,021 | +24,969 | +29,124 |
| `_my_prm` myopic | −39,778,500 | +124,266,000 | +77,279,200 | +73,533,600 | +235,300,802 |
| `_my_prm` rolling 2 | −220,827 | +215,211 | +5,590 | +4,025 | +3,999 |

(`_my_prm` myopic by-year values are printed to 6 significant digits by the judge; full precision in the `.json`.)

### D.3 Builds by vintage and tech (MW, system level; no storage is built in any mode)

`rts_gmlc_x_my` (PRM off):

| Tech | Vintage | perfect | myopic | rolling 2 |
|---|---|---|---|---|
| gas_cc | 2025 | 944.39 | 983.25 | 961.01 |
| gas_cc | 2030 | 645.88 | 627.80 | 636.81 |
| gas_cc | 2035 | 686.58 | 665.80 | 679.03 |
| gas_cc | 2040 | 649.48 | 649.48 | 649.48 |
| gas_ct | 2025 | 2,227.23 | 2,189.67 | 2,210.60 |
| gas_ct | 2030 | 161.73 | 178.51 | 170.81 |
| gas_ct | 2035 | 189.69 | 210.47 | 197.24 |
| gas_ct | 2040 | 272.03 | 272.03 | 272.03 |
| solar_pv | 2035 | 0.00 | 81.14 | 0.00 |
| solar_pv | 2040 | 503.94 | 422.80 | 503.94 |

`rts_gmlc_x_my_prm` (PRM on):

| Tech | Vintage | perfect | myopic | rolling 2 |
|---|---|---|---|---|
| gas_cc | 2025 | 3,728.49 | 4,961.31 | 3,747.55 |
| gas_cc | 2035 | 503.62 | 0.00 | 484.56 |
| gas_cc | 2040 | 2.95 | 0.00 | 2.95 |
| gas_ct | 2025 | 2,780.53 | 0.00 | 2,757.02 |
| gas_ct | 2030 | 1,047.54 | 1,457.09 | 1,048.86 |
| gas_ct | 2035 | 786.01 | 1,241.90 | 808.20 |
| gas_ct | 2040 | 0.00 | 1,057.20 | 0.00 |
| solar_pv | 2040 | 645.64 | 406.37 | 645.64 |
| wind | 2025 | 0.00 | 1,843.97 | 0.00 |
| wind | 2035 | 0.00 | 257.00 | 0.00 |
| wind | 2040 | 2,716.31 | 710.16 | 2,716.31 |

### D.4 Myopic − perfect and rolling 2 − perfect build timing (MW; "cum" = difference in installed new capacity in that year)

| Case, mode | Tech | build 2025 | build 2030 | build 2035 | build 2040 | cum 2025 | cum 2030 | cum 2035 | cum 2040 |
|---|---|---|---|---|---|---|---|---|---|
| `_my` myopic | gas_cc | +38.9 | −18.1 | −20.8 | 0.0 | +38.9 | +20.8 | 0.0 | 0.0 |
| `_my` myopic | gas_ct | −37.6 | +16.8 | +20.8 | 0.0 | −37.6 | −20.8 | 0.0 | 0.0 |
| `_my` myopic | solar_pv | 0.0 | 0.0 | +81.1 | −81.1 | 0.0 | 0.0 | +81.1 | 0.0 |
| `_my` rolling 2 | gas_cc | +16.6 | −9.1 | −7.5 | 0.0 | +16.6 | +7.5 | 0.0 | 0.0 |
| `_my` rolling 2 | gas_ct | −16.6 | +9.1 | +7.5 | 0.0 | −16.6 | −7.5 | 0.0 | 0.0 |
| `_my_prm` myopic | gas_cc | +1,232.8 | 0.0 | −503.6 | −3.0 | +1,232.8 | +1,232.8 | +729.2 | +726.2 |
| `_my_prm` myopic | gas_ct | −2,780.5 | +409.6 | +455.9 | +1,057.2 | −2,780.5 | −2,371.0 | −1,915.1 | −857.9 |
| `_my_prm` myopic | solar_pv | 0.0 | 0.0 | 0.0 | −239.3 | 0.0 | 0.0 | 0.0 | −239.3 |
| `_my_prm` myopic | wind | +1,844.0 | 0.0 | +257.0 | −2,006.1 | +1,844.0 | +1,844.0 | +2,101.0 | +94.8 |
| `_my_prm` rolling 2 | gas_cc | +19.1 | 0.0 | −19.1 | 0.0 | +19.1 | +19.1 | 0.0 | 0.0 |
| `_my_prm` rolling 2 | gas_ct | −23.5 | +1.3 | +22.2 | 0.0 | −23.5 | −22.2 | 0.0 | 0.0 |

Reading (verifier's reading of the tables; the economics are for the G8-12 review):
- PRM off: foresight hardly matters on this system. Myopic moves about 40 MW between CC and CT in 2025 and pulls 81 MW of solar forward
  from 2040 to 2035; regret 0.6 M$ PV (0.003 %).
- PRM on: myopic builds the static 2025 optimum — 1,844 MW of wind fifteen years before perfect foresight builds any, 1,233 MW more CC and
  no CT in 2025 (perfect: 2,781 MW CT) — then fills later years with CT. Regret 235 M$ PV (0.84 % of Z_PF). The regret is far above the
  LP tolerance, so this is not a tie between near-equal techs; it is still one path on `assumed` costs (path-dependence flag, §7.0.11 item 12).
- One period of look-ahead (rolling k = 2, ten years seen) removes nearly all of it: regret 3,999 $ (`_my_prm`) and 29,124 $ (`_my`),
  build differences ≤ 24 MW.

### D.5 Capacity price kappa per year (`_my_prm`, $/MW-yr; class `PRM_MARGINAL_BUILD` in every year and mode, UNEXPLAINED = 0)

| Year | perfect | myopic | rolling 2 |
|---|---|---|---|
| 2025 | 224,567 | 214,376 | 220,005 |
| 2030 | 192,804 | 188,984 | 191,214 |
| 2035 | 190,272 | 185,857 | 190,272 |
| 2040 | 179,664 | 182,730 | 179,664 |

### D.6 Stranded value per vintage (PV $; `stranded.csv`, §7.0.11 item 7: max(0, case PV cost − PV chain rent) × MW; a report, not a check)

The judge recomputed every row from `pv_rent_chain_usd`, `c_case_pv_usd` and `x`: largest difference from the file 7e-7 $.

| Case, mode | Vintage | PV cost of the vintage $ | Stranded $ | % of cost | Largest tech rows |
|---|---|---|---|---|---|
| `_my` myopic | 2025 | 4,992,347,028 | 112,786,513 | 2.26 | gas_cc 40.1 M$, gas_ct 72.6 M$ |
| `_my` myopic | 2030 | 833,499,720 | 10,782,956 | 1.29 | gas_cc 8.8 M$ |
| `_my` myopic | 2035 | 516,687,030 | 4,249,128 | 0.82 | gas_cc 2.7 M$, solar_pv 0.8 M$ (2.85 %) |
| `_my` myopic | 2040 | 265,733,642 | 0 | 0.00 | |
| `_my` rolling 2 | 2025 | 4,983,071,567 | 52,049,906 | 1.04 | gas_ct 33.9 M$ |
| `_my` rolling 2 | 2030 | 836,429,083 | 3,180,355 | 0.38 | |
| `_my` rolling 2 | 2035, 2040 | 766,271,328 | 0 | 0.00 | |
| `_my_prm` myopic | 2025 | 12,429,247,152 | 689,808,413 | 5.55 | gas_cc 395.0 M$ (4.42 %), wind 294.8 M$ (8.45 %) |
| `_my_prm` myopic | 2030 | 1,281,952,413 | 16,518,074 | 1.29 | gas_ct |
| `_my_prm` myopic | 2035 | 733,454,055 | 6,867,479 | 0.94 | gas_ct 4.1 M$, wind 2.7 M$ |
| `_my_prm` myopic | 2040 | 418,034,416 | 0 | 0.00 | |
| `_my_prm` rolling 2 | 2025 | 10,807,202,155 | 114,314,187 | 1.06 | gas_cc 72.0 M$, gas_ct 42.3 M$ |
| `_my_prm` rolling 2 | 2030 | 922,785,684 | 3,494,488 | 0.38 | |
| `_my_prm` rolling 2 | 2035, 2040 | 1,354,658,944 | 0 | 0.00 | |

Points for the review:
- Stranded value is much larger than regret (`_my` myopic: 113 M$ stranded on the 2025 vintage vs 0.6 M$ regret). They answer different
  questions: regret is the system cost of the chain's builds; stranded value is investment cost that the chain's own prices do not repay
  (a transfer between owners and load, plus the window convention). A window charges only the annuities inside it, and later windows
  price capacity at the then-cheaper new vintage, so an early vintage under falling costs earns less than its book cost (§7.0.11 item 12,
  third flag). The last vintage is 0 by construction. Do not read stranded $ as a welfare loss.
- Rows with `rent_note = non-unique` (per-year rent not pinned by an interior free vintage) are in the totals: `_my` myopic 2,
  `_my` rolling 2 3, `_my_prm` myopic 4, `_my_prm` rolling 2 3 (resource-vintage rows; see the `.md`). Their stranded $ is one
  value of a range.

### D.7 Solve time, size and memory (Actions, github-hosted ubuntu-24.04, one sample each, different CPUs per job: no speed claim)

| Case | Mode | Windows | Largest window rows / cols / nnz | Window solves s | Sum of window solves s | Run solve s (with PF + evaluation LPs) | Wall s | Peak RSS GiB |
|---|---|---|---|---|---|---|---|---|
| `_my` | perfect | 1 LP | 792,500 / 795,148 / 1,805,644 | 231.3 | 231.3 | 231.3 | 245 | 1.36 |
| `_my` | myopic | 4 | 198,125 / 198,850 / 451,441 | 7.7, 10.2, 7.7, 9.8 | 35.4 | 223.4 | 261 | 1.98 |
| `_my` | rolling 2 | 3 | 396,250 / 397,620 / 902,865 | 57.0, 65.5, 71.0 | 193.5 | 463.1 | 533 | 2.20 |
| `_my_prm` | perfect | 1 LP | 792,504 / 795,148 / 1,805,712 | 149.9 | 149.9 | 149.9 | 164 | 1.36 |
| `_my_prm` | myopic | 4 | 198,126 / 198,850 / 451,458 | 6.9, 6.4, 7.3, 9.3 | 29.9 | 199.9 | 266 | 2.00 |
| `_my_prm` | rolling 2 | 3 | 396,252 / 397,620 / 902,899 | 30.1, 21.2, 31.3 | 82.6 | 229.3 | 283 | 2.20 |

The chain alone (`my.regret = off`) costs 15–20 % (myopic) and 55–84 % (rolling 2) of the perfect-foresight solve on these samples; with
regret on, the run also solves the PF and evaluation LPs, so a regret run is never cheaper than `perfect`. Memory rises from 1.36 to
2.0–2.2 GiB (the chain keeps window outputs and the PF model), under the 4.0 GiB warn line.

### D.8 `pjm_scale_synth` N_y = 4 chains, timing only (F7-R-1 companion, DECISIONS 127(1); `my.regret = off`)

Case generated at run time (`scripts/gen_pjm_scale_synth.py --years 4`, synthetic), case solver options (IPM + crossover, presolve on),
staged F-0.9 with `my.regret: off`. Not a regret result and not a substitute for the monolithic bar (different answer).

| Check | myopic | rolling 2 |
|---|---|---|
| J1 exit 0, Optimal, valid, health fail rows = 0 (chain and every window; no warn) | PASS | PASS |
| J2 UNEXPLAINED = 0 (health row per window-year only: bulk outputs dropped from the artifact) | PASS | PASS |
| J3 C1–C9 in every window, L1 = 0 | PASS (45 rows) | PASS (36 rows) |
| J4 `my.chain`: legs (i)–(iii) ok and recomputed by the judge (Z_chain rel 0 / 2e-16), leg (iv) `skipped` | PASS | PASS |
| J5 `my.regret_sign` reads `skipped`, never `pass` | PASS | PASS |
| J6 fingerprints (J* = 4 / 3, pairwise different), J7 `my.window_feasible` | PASS | PASS |
| J10 peak RSS ≤ 5.0 GiB | PASS 0.92 | PASS 1.26 |

| Mode | Windows | Window LP rows / cols / nnz | Window solves s | Total solve s | Wall s | IPM iterations per window | Peak RSS GiB | CPU |
|---|---|---|---|---|---|---|---|---|
| myopic | 4 | 207,501 / 237,812 / 623,637 | 176.4, 131.4, 128.4, 135.2 | **571.3 (9.5 min)** | 613 | 95, 77, 78, 88 | 0.92 | EPYC 7763 |
| rolling 2 | 3 | 415,002 / 475,304 / 1,247,214 | 950.4, 955.3, 991.9 | **2,897.6 (48.3 min)** | 2,949 | 106, 109, 102 | 1.26 | Xeon 8370C |
| monolithic `perfect` (G8-10, for scale) | 1 LP | 830,004 / 950,208 / 2,494,068 | | 2,554–3,257 (best option sets; 42.6 min best) | | 117 | 1.25 | several |

Z_chain (PV, without Z0): myopic 292,536,226,463 $; rolling 2 292,532,855,040 $ (3.4 M$ = 0.0012 % lower). No Z_PF on the same basis
was solved in this run (regret off), so no regret is claimed for the synthetic case.
Finding: myopic N_y = 4 runs in 9.5 min, under the 30-min bar that the monolithic LP misses; rolling k = 2 does not (48 min, as slow as
the monolithic LP on these samples, because three N_y = 2 windows each cost about 16 min).

## Ledger rows written with this item
- `reports/complexity-ledger.md`: row `my.foresight` (Gate 8). Proposed judgment: keep as option, default `perfect`; owner decides.
- `reports/performance-ledger.md`: 8 rows `G8-C81-*` (6 RTS, 2 synthetic); notes in `reports/performance-ledger-notes.md`.

## Open points and calls made by the verifier (for the coordinator / G8-12)
1. `perfect` was run on the committed F-0.8 case; `myopic` / `rolling` on a staged copy with `formulation_version: F-0.9` and the two
   switches, nothing else changed. J9 shows the F-0.9 PF LP inside the chain gives the same Z as the F-0.8 run.
2. "Solve time per window" is reported, not judged (the gate text sets no limit for C8-1).
3. UNEXPLAINED on the synthetic timing runs is read from the health rows only (the artifact drops the hourly tables to stay small).
4. Per-vintage PV zero profit per window (J8) uses the model's `zero_profit_gap_rel` on interior free columns plus the per-window
   `my.zero_profit` row; the judge did not rebuild rents from hourly prices per window (the Gate 7 judge did that for the PF LP only).
5. Observation, not a failure of any gate check: in `windows/wNN/builds.csv` a fixed column is printed with `status = at_zero` and
   `x_max = x` although x > 0 (seen on T7f w02: G 2025, x = 100). The spec says a fixed column has both bounds active and no
   zero-profit condition (§7.0.11 item 7); a `fixed` status label would be clearer. Wording / output-label item for the builder.
6. `gate8-c81.yml` can be dispatched only after it is on `main`; until then it runs on a push to `gate-8` that touches the workflow
   or `reports/gate8-data/c81/trigger.txt` (`solve`, or `judge <run_id>` to re-judge stored artifacts without solving).
7. Stranded value and regret measure different things (D.6); the review should say so wherever a stranded $ figure is quoted.

