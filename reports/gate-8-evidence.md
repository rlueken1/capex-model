# Gate 8 evidence: foresight modes, per-year periods, perpetuity, GenX multi-stage, Gate 7 carries

Assembled for G8-12 (2026-12-25) from the verifier and data-lead drafts, unchanged, in the order of gate-8.md §9:
A and D (`drafts/gate-8-evidence-A-D.md`, G8-8 part A), B and C (`drafts/gate-8-evidence-B-C.md`, G8-8 part B), E
(`drafts/gate-8-evidence-E.md`, G8-9), F carries and G gate rigor (`drafts/gate-8-evidence-F.md`, `-G.md`, G8-12 part A).
Added after the drafts: C8-1 judge checks J11 (PF and evaluation LP health; run 51704985099: 0 failing rows on 4/4 RTS chains)
and J12 (stranded value with its non-unique share; run 51713104402, §2 of `gate-8-review.md`); flat-ELCC sensitivity
`reports/gate8-data/c81/flatelcc_sensitivity.md`. If a draft is edited later, the draft is the source; re-assemble.

---
<!-- from reports/drafts/gate-8-evidence-A-D.md -->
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

---
<!-- from reports/drafts/gate-8-evidence-B-C.md -->
# Gate 8 evidence — draft sections B and C (G8-8 part B, verifier)

Draft for `reports/gate-8-evidence.md` (gate-8.md §9). Written by the verifier from the frozen gate text (gate-8.md §3–§5, §8),
formulation F-0.9 §7.0.5, §7.0.12, §7.0.15 and benchmarks row G8 (c); the builder's diff (G8-6, `abd289e`) was not read. Sections A
and D are `reports/drafts/gate-8-evidence-A-D.md`. Nothing here changes a threshold. Numbers without thousands separators are
copied from the judge output.

Code under test: `gate-8` (formulation version F-0.9; solve runs at `da5175e` (X0^my), `f5afaf3` (X(16), evaluation, `my.eoh`),
`9baed5e` (decomposition reference)). Workflow `gate8-c82.yml`; scripts `scripts/g8/c82_run.py` (runner, evaluation LP),
`c82_digest.py`, `c82_judge.py` (read-only judge), `c82_benders.py` (verifier's decomposition reference). Actions runs:
**51698463071** (X0^my, six jobs), **51698784877** (X(16, 4) shared / per_year, evaluation LPs, `my.eoh`), **51701642397**
(decomposition reference), judge run **51711114785** (job 159855323688). Full judge output:
`reports/gate8-data/c82/judge_run51711114785.md` / `.json`.

## B. `my.ts = per_year` (gate-8.md §3, §5 C8-2)

### B.1 Toys T8e, T8f (verifier tests of G8-5, `tests/test_g8_5_per_year_perpetuity.py`)

Result at the gate-8 head of this session: **50 passed, 0 failed** locally (fast tier; with `tests/test_g8_7_shift_cases.py` and
`tests/test_g4_ledger_rows.py`: 82 passed).

| Id | Tests | Expected (gate text) | Result |
|---|---|---|---|
| T8e per-year identity | `test_t8e_collapse_per_year_lp_is_byte_identical_to_shared`, `test_t8e_small_identical_years_per_year_lp_and_z_equal_shared` | `per_year` on identical year data selects the shared periods; LP byte-identical, Z bit-identical | PASS |
| T8f per-year weights | `test_t8f_each_year_alone_is_the_single_year_optimum` (per year), `test_t8f_per_year_objective_builds_no_unserved`, `test_t8f_periods_by_year_*`, `test_t8f_shared_misses_the_moved_peak`, `test_reference_lp_reproduces_t8f_*` | forced peak moves to the new block, weight identity per year, Z = sum of the two single-year optima (71232000 per_year vs 68206330.58 shared) | PASS |
| Hourly table = scalar | `test_hourly_table_equal_to_scaled_profile_is_the_scalar_lp_*` | `load_hourly_by_year` equal to the scaled profile gives the scalar LP | PASS |
| A10 | `test_explicit_shared_and_perfect_stay_valid_and_unchanged_in_an_f08_case`, `test_f09_declared_shared_case_without_hourly_table_is_the_f08_lp` | `shared` without the table = F-0.8 | PASS. On Actions: `rts_gmlc_x_my` staged F-0.9 with `my.ts = shared` and `my.eoh = truncate` gives Z = 22432140782.58, the Gate 7 / C8-1 value |
| M33, M34 | `test_m33_*`, `test_m34_*` | mutations caught | PASS |

### B.2 C8-2 method (what was run, and the two things that differ from the plan)

Per case (`rts_gmlc_x_my` control, `rts_gmlc_x_my_shift`, fallback `rts_gmlc_x_my_shift_1z`), all at N = 16, k = 4, H = 100:
1. **X(16) `shared` and `per_year`**: `capex run` with the case's own solver settings (dual simplex, presolve on).
2. **Q16 evaluation**: the X0^my LP (`ts.mode = full_blocks`, `storage.inter_period = all`, all years) with every build column fixed at
   the X(16) builds and its case cost kept. It is solved as **one LP per model year** (the model's own window LP on that year with
   every vintage fixed): once every build is fixed the years share no row (gate-8.md F8-0-2). Checked before use, on the clustered
   `_shift_1z` case: the four year LPs equal the monolithic evaluation LP (`capex.multiyear.foresight.evaluation_case`) to 2e-16 in
   every `pv_cost_by_year` cell, and the evaluation of the `shared` builds on the `shared` LP returns that LP's own Z (regret 0 to
   2e-16). Each full-chronology year LP has 1539797 rows and solves in about 6 s.
3. **X0^my** (the reference): `capex run` with `full_blocks`, all years, presolve on, interior point + crossover, one job per case and
   solver: `ipx` (highspy 1.16.0 `solver = ipm`) and `hipo` (HiGHS HiPO from the pinned free wheel `highspy-extras==1.16.0`, DECISIONS 137).
4. **Decomposition reference** (added by the verifier, not in the gate text): `scripts/g8/c82_benders.py` solves the same X0^my LP by
   cutting planes over the build columns (92 variables and 48 build-only rows on the three-zone cases, 44 and 16 on `_1z`; the four
   full-chronology year LPs are the subproblems, column
   duals of the fixed build columns as subgradients). It returns a **proven bracket** LB <= Z* <= UB, stopped at a relative gap of 1e-6,
   and the best point is then audited by the same evaluation as item 2. Known-answer check before use: on the clustered `_shift_1z` LP
   it brackets the LP optimum 19976685255.81 with [19976683129.04, 19976691128.01] (gap 4e-7).

**Status of the X0^my solves when this draft was written (2026-12-25 02:45 UTC, jobs started 01:02 UTC):**

| case | `ipx` | `hipo` | decomposition reference |
|---|---|---|---|
| `rts_gmlc_x_my` (6.16 M rows) | still running | still running | done, 24 iterations, 3807 s, gap 6.8e-7 |
| `rts_gmlc_x_my_shift` (6.16 M rows) | still running | still running | done, 27 iterations, 2624 s, gap 6.4e-7 |
| `rts_gmlc_x_my_shift_1z` (5380260 rows) | **Optimal**, 5243 s, health pass | **Optimal**, 2236 s, health pass | done, 17 iterations, 1204 s, gap 1.8e-7 |

On `_shift_1z`, where all three exist: **IPX and HiPO return the same vertex** (Z = 19934644737.578, every build equal, relative
difference 0), UNEXPLAINED = 0 in every year, health `pass`; the decomposition reference agrees with them to 1.1e-7 in Z, 2.4e-6 in
the worst year cost and 3.6 MW in the largest build. So the decomposition reference is used below as the reference for the two
three-zone cases, **labelled as such**; it is not the gate's monolithic solve (see calls 1–2). The judge prefers `ipx`, then
`hipo`, then the decomposition reference, and will switch by itself when the three-zone jobs finish (re-judge command in §"Later session").

### B.3 Verdict (thresholds of benchmarks row G8 (c); judged per reported year 2025, 2030, 2035)

| case | mode | reference | Q2 max (<= 2 %) | Q3 | Q16 max (<= 1 %) | Q16tot PV | Q17r worst dUSE / limit | verdict |
|---|---|---|---|---|---|---|---|---|
| `my` | shared | benders (judged) | 0.247 % | PASS | 0.001 % | 0.0010 % (0.2 M$) | 18 / 2895 MWh (2025) PASS | **PASS** |
| `my` | per_year | benders (judged) | 0.247 % | PASS | 0.001 % | 0.0051 % (1.1 M$) | 18 / 2895 MWh (2025) PASS | **PASS** |
| `my_shift` | shared | benders (judged) | 0.247 % | PASS | 0.056 % | 0.9824 % (196.4 M$) | 1228 / 3329 MWh (2035) PASS | **PASS** |
| `my_shift` | per_year | benders (judged) | 0.384 % | FAIL: gas_ct 2030: 54 vs 208 MW (limit 73); gas_cc 2035: 264 vs 358 MW (limit 83) | 0.297 % | 0.1013 % (20.2 M$) | 2646 / 3329 MWh (2035) PASS | **FAIL** |
| `my_shift_1z` | shared | ipx (judged) | 1.004 % | FAIL: gas_ct 2030: 101 vs 229 MW (limit 73) | 0.063 % | 0.3209 % (64.0 M$) | 1228 / 3393 MWh (2035) PASS | **FAIL** |
| `my_shift_1z` | per_year | ipx (judged) | 0.497 % | FAIL: gas_ct 2030: 116 vs 229 MW (limit 73); gas_ct 2035: 0 vs 164 MW (limit 83) | 0.304 % | 0.1007 % (20.1 M$) | 2646 / 3393 MWh (2035) PASS | **FAIL** |
| `my_shift_1z` | shared | hipo | 1.004 % | FAIL: gas_ct 2030: 101 vs 229 MW (limit 73) | 0.063 % | 0.3209 % (64.0 M$) | 1228 / 3393 MWh (2035) PASS | **FAIL** |
| `my_shift_1z` | per_year | hipo | 0.497 % | FAIL: gas_ct 2030: 116 vs 229 MW (limit 73); gas_ct 2035: 0 vs 164 MW (limit 83) | 0.304 % | 0.1007 % (20.1 M$) | 2646 / 3393 MWh (2035) PASS | **FAIL** |
| `my_shift_1z` | shared | benders | 1.004 % | FAIL: gas_ct 2030: 101 vs 230 MW (limit 73) | 0.063 % | 0.3209 % (64.0 M$) | 1228 / 3391 MWh (2035) PASS | **FAIL** |
| `my_shift_1z` | per_year | benders | 0.497 % | FAIL: gas_ct 2030: 116 vs 230 MW (limit 73); gas_ct 2035: 0 vs 165 MW (limit 83) | 0.304 % | 0.1007 % (20.1 M$) | 2646 / 3391 MWh (2035) PASS | **FAIL** |

- **Control `rts_gmlc_x_my`**: `shared` and `per_year` both pass every Q in every reported year (decomposition reference). The two modes
  build the same MW through 2035; they differ only in the 2040 tail vintage.
- **`rts_gmlc_x_my_shift` (three zones)**: `shared` passes; `per_year` **fails Q3** (2030 CT 54 vs 208 MW, 2035 CC 264 vs 358 MW) and
  passes Q2, Q16, Q17r.
- **`rts_gmlc_x_my_shift_1z` (fallback case, monolithic IPX reference)**: **both modes fail Q3** (2030 CT 101 / 116 vs 229 MW; `per_year`
  also 2035 CT 0 vs 164 MW); Q2, Q16, Q17r pass.
- **Gate rule** ("`shared` or `per_year` passes Q2/Q3/Q16/Q17r on both cases", read as: one mode passes on both cases):
  **PASS with `shared`** on the two three-zone cases, resting on the decomposition reference;
  **FAIL** if the shift case is judged on the copper-plate fallback `_shift_1z` (the gate's own route when the three-zone X0^my times
  out). The verifier does not choose between the two: it is call 1 for the coordinator / owner. If the monolithic three-zone X0^my
  finishes, the first reading becomes a monolithic verdict and the question is closed.
- Every failing row is a CC/CT split or timing difference worth little money (Q16 per year <= 0.30 %) but not nothing: Q17r in 2035
  under `per_year` uses 78–80 % of its limit (2646 of 3329–3393 MWh).

### B.4 Per-year tables, `rts_gmlc_x_my_shift` (decomposition reference; the other cases are in the judge file)

#### `my_shift` / shared vs X0^my (benders): PASS

Q16tot against the proven lower bound (upper bound on the true Q16tot) = 0.9825 %; Q17r MC from: X(16) shared run (input data).
Q16 on reported years (PV) = 0.0259 % (4.299 M$ PV). Q16tot (PV) = 0.9824 % (196.419 M$ PV; sign ok True); Q2 on PV total = -0.6870 %; X(16) health warn, valid True; evaluation status Optimal, health fail rows []; Q3 guard True (X0my new MW through y_N-1 4131.7, techs >= 2 %: ['gas_cc', 'gas_ct'])

| year | Q2 (<= 2 %) | Q3 | Q16 (<= 1 %) | Q17r dUSE MWh | Q17r limit MWh | pk | dK MW | h* h | MC $/MWh | Cfix $/MW-yr | USE eval / X0 MWh |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | 0.247 % PASS | PASS | 0.001 % PASS | 18.29 PASS | 2893.56 | gas_ct | 222.0 | 13.033 | 43.32 | 129762 | 939.8 / 921.6 |
| 2030 | 0.173 % PASS | PASS | 0.037 % PASS | 1127.27 PASS | 3158.65 | gas_ct | 242.9 | 13.006 | 43.32 | 129493 | 2244.9 / 1117.6 |
| 2035 | 0.135 % PASS | PASS | 0.056 % PASS | 1228.10 PASS | 3329.08 | gas_ct | 256.5 | 12.979 | 43.32 | 129229 | 2604.5 / 1376.4 |

Tail year 2040 (reported, not judged): Q2 4.727 %, Q16 5.698 %, USE eval / X0 23171.5 / 2052.4 MWh.

| vintage | tech | X(16) MW | X0my MW | diff MW | limit MW | Q3 |
|---|---|---|---|---|---|---|
| 2025 | gas_cc | 944.4 | 952.7 | -8.3 | 95.3 | PASS |
| 2025 | gas_ct | 2227.2 | 2220.2 | 7.0 | 222.0 | PASS |
| 2030 | gas_cc | 231.5 | 256.0 | -24.4 | 72.7 | PASS |
| 2030 | gas_ct | 149.8 | 208.5 | -58.6 | 72.7 | PASS |
| 2035 | gas_cc | 330.8 | 358.1 | -27.3 | 82.6 | PASS |
| 2035 | gas_ct | 158.2 | 136.3 | 21.9 | 82.6 | PASS |
| 2040 (tail) | battery_4h | 0.0 | 0.0 | -0.0 | - | not judged |
| 2040 (tail) | gas_cc | 669.3 | 744.2 | -74.9 | - | not judged |
| 2040 (tail) | gas_ct | 0.0 | 569.5 | -569.5 | - | not judged |

#### `my_shift` / per_year vs X0^my (benders): FAIL

Q16tot against the proven lower bound (upper bound on the true Q16tot) = 0.1013 %; Q17r MC from: X(16) shared run (input data).
Q16 on reported years (PV) = 0.0825 % (13.718 M$ PV). Q16tot (PV) = 0.1013 % (20.250 M$ PV; sign ok True); Q2 on PV total = 0.1046 %; X(16) health warn, valid True; evaluation status Optimal, health fail rows []; Q3 guard True (X0my new MW through y_N-1 4131.7, techs >= 2 %: ['gas_cc', 'gas_ct'])

| year | Q2 (<= 2 %) | Q3 | Q16 (<= 1 %) | Q17r dUSE MWh | Q17r limit MWh | pk | dK MW | h* h | MC $/MWh | Cfix $/MW-yr | USE eval / X0 MWh |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025 | 0.247 % PASS | PASS | 0.002 % PASS | 18.29 PASS | 2893.56 | gas_ct | 222.0 | 13.033 | 43.32 | 129762 | 939.8 / 921.6 |
| 2030 | 0.384 % PASS | FAIL | 0.035 % PASS | 1127.27 PASS | 3158.65 | gas_ct | 242.9 | 13.006 | 43.32 | 129493 | 2244.9 / 1117.6 |
| 2035 | 0.277 % PASS | FAIL | 0.297 % PASS | 2646.11 PASS | 3329.08 | gas_ct | 256.5 | 12.979 | 43.32 | 129229 | 4022.5 / 1376.4 |

Tail year 2040 (reported, not judged): Q2 0.200 %, Q16 0.194 %, USE eval / X0 4669.4 / 2052.4 MWh.

| vintage | tech | X(16) MW | X0my MW | diff MW | limit MW | Q3 |
|---|---|---|---|---|---|---|
| 2025 | gas_cc | 944.4 | 952.7 | -8.3 | 95.3 | PASS |
| 2025 | gas_ct | 2227.2 | 2220.2 | 7.0 | 222.0 | PASS |
| 2030 | gas_cc | 327.7 | 256.0 | 71.7 | 72.7 | PASS |
| 2030 | gas_ct | 53.7 | 208.5 | -154.8 | 72.7 | FAIL |
| 2035 | gas_cc | 264.5 | 358.1 | -93.6 | 82.6 | FAIL |
| 2035 | gas_ct | 144.2 | 136.3 | 7.9 | 82.6 | PASS |
| 2040 (tail) | battery_4h | 0.0 | 0.0 | -0.0 | - | not judged |
| 2040 (tail) | gas_cc | 601.3 | 744.2 | -142.9 | - | not judged |
| 2040 (tail) | gas_ct | 705.3 | 569.5 | 135.8 | - | not judged |

### B.5 What `per_year` changes (no reference needed: both sets of builds costed on the full chronology)

| case | Zhat shared, M$ PV | Zhat per_year, M$ PV | per_year − shared | where |
|---|---|---|---|---|
| `rts_gmlc_x_my` | 22390.266 | 22391.191 | +0.925 M$ (+0.004 %) | identical builds through 2035; 2040 only |
| `rts_gmlc_x_my_shift` | 20189.321 | 20013.152 | −176.169 M$ (−0.873 %) | 2040: shared builds no CT (0 vs 705 MW), USE 23171 vs 4669 MWh (X0^my 2052) |
| `rts_gmlc_x_my_shift_1z` | 19998.613 | 19954.718 | −43.894 M$ (−0.220 %) | 2040: CT 159 vs 667 MW, USE 11688 vs 4664 MWh (X0^my 2055) |

Why: on `_shift` the per-year transform forces different periods once the net-load peak moves. `shared` (and `per_year` in 2025, 2030)
force 23 Jul – 25 Aug (peak net load 26 Jul, peak load 25 Aug, four summer shoulders) and the 15 Oct minimum-renewable period. `per_year` in 2035 moves shoulders to 3 and 6 Sep and 20 Dec, and
in **2040 forces 13 Jan as the net-load peak** with shoulders on 3 Feb, 8, 20 and 23 Dec. The shared periods have no winter scarcity
period, so the `shared` LP understates the cost of its own builds by 1.68 % of total PV (Zhat − Z(X16)), builds no 2040 CT and leaves
23171 MWh unserved in 2040 on the full chronology (X0^my: 2052 MWh; tail-year Q16 5.70 %). `per_year` gets 2040 nearly right (tail-year
Q16 0.19 %) but is **worse in the reported years**: regret on 2025–2035 is 13.72 M$ PV vs 4.30 M$ PV for `shared`, and it fails Q3.
This matches the data lead's note that the net-load peak moves to winter only in the tail year (DECISIONS 126(1)).

### B.6 Keep rule (ledger; benchmarks G8 (c))

On `rts_gmlc_x_my_shift`: Q16tot `shared` 0.9824 % (196.4 M$ PV), `per_year` 0.1013 % (20.2 M$ PV): **cut 89.7 % >= 20 %**, not
vacuous (Q16tot shared >= 0.01 %). On the fallback `_shift_1z`: 0.3209 % vs 0.1007 %, cut 68.6 %. **By the rule as written `per_year`
earns default-on.** Two facts the rule does not look at, for the owner: (i) the whole gain is in the tail year 2040, which is not a
reported year; on the reported years `per_year` has about three times the regret of `shared` (0.0825 % vs 0.0259 %); (ii) `per_year`
fails Q3 on `_shift` where `shared` passes, so it does not "turn a failing Q into a pass" — it does the opposite on the three-zone case.
Verifier's proposal (call 3): keep `per_year` as an option, default stays `shared`, and record that the tail year of a case with a
moving peak is not reliable under `shared`.

### B.7 Health of the runs

- X(16) runs (six): status Optimal, valid, health `warn` with the single warning `ts.fit` (as C8-1), no fail row.
- Evaluation LPs (24 year LPs + 12 for the decomposition references): Optimal, no fail row; fixed columns returned exactly.
- X0^my `_shift_1z` IPX and HiPO: Optimal, valid, health `pass`, UNEXPLAINED = 0 in 2025, 2030, 2035, 2040.
- Q16tot >= −1e-7 in all ten (case, mode, reference) rows of B.3 (smallest +0.0010 %): no negative regret.
- Q3 guard: X0^my new MW through 2035 is 4855.5 (`_my`) and 4131.7 (`_shift`, `_1z`), two techs (CC, CT) above 2 %: non-vacuous.

### B.8 Size, time, memory (Actions, github-hosted ubuntu-24.04, one sample each, different CPUs: no speed claim)

| run | rows | cols | nnz | solve s | peak RSS GiB | solver |
|---|---|---|---|---|---|---|
| X(16) shared / per_year, `_my` | 792500 | 795148 | 1805644 / 1805647 | 168 / 266 | 1.37 | simplex |
| X(16) shared / per_year, `_shift` | 792500 | 795148 | 1805644 / 1805449 | 138 / 186 | 1.38 | simplex |
| X(16) shared / per_year, `_shift_1z` | 697332 | 692444 | 1475372 / 1475127 | 19 / 17 | 1.45 | simplex |
| evaluation, one year LP (three-zone) | 1539797 | 1513654 | 3504303 | 18–25 (four LPs) | 2.5–3.0 | simplex |
| X0^my `_shift_1z`, IPX + crossover | 5380260 | 5275420 | 11403136 | 5243 | **9.54** | ipm |
| X0^my `_shift_1z`, HiPO + crossover | 5380260 | 5275420 | 11403136 | 2236 | **10.33** | hipo |
| decomposition reference `_shift_1z` / `_shift` / `_my` | 1345065 / 1539797 (one year LP) | | | 1204 / 2624 / 3807 (whole run) | not measured | simplex, warm-started |

`per_year` adds no row or column type (same LP size, nnz differs by the availability pattern). **Memory finding:** the monolithic
X0^my needs 9.5–10.3 GiB, above the 5.0 GiB per-job budget (gate-8.md §8, DECISIONS 102(10)); it is a reference run, not a product
run, but it breaks the budget as written (call 4). HiPO is 2.3 times faster than IPX here, same vertex.

## C. `my.eoh = perpetuity` (gate-8.md §4)

### C.1 Toy T8g and the F-0.9 rule (`tests/test_g8_5_per_year_perpetuity.py`; all pass)

| Id | Tests | Expected | Result |
|---|---|---|---|
| T8g steady state | `test_t8g_single_year_goldens_have_the_spec_objective`, `test_t8g_perpetuity_n1_is_the_single_year_lp_times_21` (per golden) | N = 1 perpetuity: builds = single-year builds, Z = (1 + rho)/rho Z_single = 21 Z_single at 5 % | PASS |
| T7c closed form | `test_t7c_perpetuity_f09_closed_form` | x_v = 100 each vintage, last-vintage cost DF(y_N)(1 + rho)/rho a (rel 1e-12) | PASS |
| A10 | `test_a10_f08_perpetuity_case_keeps_the_f08_coefficients`, `test_a10_same_case_two_versions_differ_only_by_the_rule` | an F-0.8 case keeps the F-0.8 coefficients | PASS |
| M35 | `test_m35_f08_rule_in_an_f09_case_fails_omega`, `test_m35_fails_t8g` | mutation caught | PASS |

### C.2 Ledger run: `rts_gmlc_x_my` staged F-0.9, (16, 4), `shared` (run 51698784877, jobs `eoh_truncate`, `eoh_perpetuity`)

Both runs Optimal, valid, health `warn` (`ts.fit` only), no fail row. Z truncate 22432140782.58 (= Gate 7 C7-1 and C8-1 `perfect`);
Z perpetuity 32419344367.23 (an infinite horizon: not comparable in level).

| tech | vintage | reported | truncate MW | perpetuity MW | diff MW |
|---|---|---|---|---|---|
| gas_cc | 2025 | yes | 944.4 | 928.9 | −15.5 |
| gas_cc | 2030 | yes | 645.9 | 640.5 | −5.4 |
| gas_cc | 2035 | yes | 686.6 | 663.6 | −23.0 |
| gas_cc | 2040 | tail | 649.5 | 693.3 | +43.8 |
| gas_ct | 2025 | yes | 2227.2 | 2242.7 | +15.5 |
| gas_ct | 2030 | yes | 161.7 | 160.5 | −1.3 |
| gas_ct | 2035 | yes | 189.7 | 219.3 | +29.6 |
| gas_ct | 2040 | tail | 272.0 | 228.2 | −43.8 |
| solar_pv | 2040 | tail | 503.9 | 503.9 | 0.0 |

**End effect in the reported years: none in total MW (4855.5 MW under both rules), 90.2 MW of CC/CT re-split (sum of |diff|, 1.86 % of the
reported builds; CC −43.8 MW, CT +43.8 MW), mirrored in the tail vintage.** No storage, wind or reported-year solar is built under
either rule. So on this case the five-year tail already absorbs the end effect; `truncate` stays the default (proposal).

## Ledger rows written with this item

`reports/complexity-ledger.md`: rows `my.ts = per_year` and `my.eoh = perpetuity`. `reports/performance-ledger.md`: rows
`G8-C82-*` (X(16) shared / per_year, evaluation, X0^my IPX / HiPO, decomposition reference, `my.eoh`), notes in
`reports/performance-ledger-notes.md`.

## Later session: finishing the three-zone monolithic X0^my

Run **51698463071** jobs `x0_my_ipx`, `x0_my_hipo`, `x0_my_shift_ipx`, `x0_my_shift_hipo` were still running at 02:45 UTC (job limit
350 min, solve limit 335 min: they end by about 06:55 UTC at the latest). To judge again with whatever has finished, push a change to
`reports/gate8-data/c82/trigger.txt` on `gate-8` with the first line
`judge 51698463071,51698784877,51701642397`
(or, once the workflow is on `main`: `gh workflow run gate8-c82.yml -f part=judge -f judge_runs=51698463071,51698784877,51701642397`),
then read the `judge` job log (`C82B64` lines hold the JSON). The judge then uses `ipx` (else `hipo`) as the reference of each
three-zone case and prints the cross-check against the decomposition reference.

## Open points and calls made by the verifier (for the coordinator / G8-12)

1. **Which reference decides the gate rule.** Monolithic X0^my exists only for `_shift_1z` so far. On the decomposition reference the
   rule passes with `shared` on both three-zone cases; on the gate's fallback route (`_shift_1z`) both modes fail Q3. Reported both
   ways; not decided here.
2. **Decomposition reference added** (`c82_benders.py`): not in the gate text. It is exact up to its printed gap (<= 6.8e-7), checked
   against the LP optimum on the clustered case and against IPX and HiPO on `_shift_1z` (1.1e-7). Q17r takes MC of the peaker from the
   X(16) shared run for this reference (input data: 43.32 $/MWh, the same in every run); builds, capacity, Cfix and USE are the reference's own.
3. **Keep rule**: met as written (cut 89.7 %), but the gain is all in the unreported tail year and `per_year` fails Q3 where `shared`
   passes. Proposal: option, default `shared`.
4. **Memory**: monolithic X0^my 9.5–10.3 GiB > 5.0 GiB budget. Proposal: record as a reference-run exception, or adopt the
   decomposition (about 3 GiB per process) as the X0^my route.
5. **X0^my definition**: `full_blocks` + `storage.inter_period = all` (the Gate 6 X0 convention; the gate text names only
   `full_blocks`), clustering switches removed in the staged copy, `my.ts = shared`.
6. **Q16 evaluation by year** instead of one LP (exact; identity shown at clustered size to 2e-16).
7. **Gate rule reading**: one mode must pass on both cases (stricter than "some mode on each case"; both readings give the same
   answer here).
8. **Q3** uses MW columns (`x`, `xP`) by tech summed over zones, per vintage 2025, 2030, 2035; the guard is taken on X0^my new MW
   through 2035. **Q17r** takes pk and MC from candidates only (not existing units of the same tech) and USE per year from the
   `use` rows of `pv_cost_by_year` (span 5 years, VOLL 10000).
9. `rts_gmlc_x_my` is an F-0.8 case: it is staged F-0.9 when `my.ts` or `my.eoh` is overridden (same LP: Z equal to the Gate 7 value).
10. **HiPO vs IPX**: same vertex on the 5.4 M-row `_shift_1z` LP (answers the DECISIONS 137 caveat for this LP); `highspy-extras` was
    installed only in the HiPO jobs, so `solver = ipm` in the IPX jobs is IPX.
11. `_shift` moves the net-load peak only in the tail year (DECISIONS 126(1)), so C8-2 as frozen cannot show a reported-year benefit
    of `per_year`; a case whose peak moves inside the reported years would be the fair test (not added: criteria frozen).

---
<!-- from reports/drafts/gate-8-evidence-E.md -->
# Gate 8 evidence, part E — GenX multi-stage three-zone cross-check (G8-9, verifier)

Rules: `docs/gates/gate-8.md` §6, `docs/benchmarks.md` row G8 (d) and row "GenX cross-check (G6)". Conventions:
`reports/genx-data/multistage/conventions.md` (G8-7). Judge: `scripts/g8/g89_genx_ms_judge.py` (tolerances are constants in the
file). Results: `reports/genx-data/multistage/judge/<variant>/{verdict.md, comparison.csv, summary.json}`.
GenX side: GenX.jl v0.4.5 `c1000b9`, HiGHS, run 51669965284 (`genx-multistage.yml`). Our side: solved by the judge (code F-0.9,
`4efe8b2` + later gate-8 commits), 22 s per variant in the session; reproduced on a clean runner by `gate8-genx-judge.yml`
(run ids in the table; the workflow fails if any row status differs from the committed `comparison.csv`).

## E.1 Verdict

| Case | Mode | Judged rows | Result | Run |
|---|---|---|---|---|
| `genx_3zone_ms_growth` (assumed growth; DECISIONS 126 ruling) | myopic, per stage | 84 pass / 0 fail | **PASS** | 51685994333, 51688022356 |
| `genx_3zone_ms_growth` | perfect (DDP bracket) | 2 pass / 0 fail; 86 reported rows, 0 outside the myopic tolerances | **PASS** | same |
| `genx_3zone_ms_growth` | cross-evaluation + regret | 6 pass / 0 fail | **PASS** | same |
| `genx_3zone_ms` (the example as published; loads since G8-6 `abd289e`) | myopic, per stage | 82 pass / **2 outside tolerance** (stage-3 ME mean price, time- and load-weighted: one zone-hour) | **outside tolerance, explained** (E.4 item 1: non-unique price, proven; objective, capacity, energy exact) | 51688022356 (job red by design: exit 1 on the two rows) |
| `genx_3zone_ms` | perfect (DDP bracket) | 2 pass / 0 fail; 91 reported rows, 24 price rows outside the myopic tolerances (explained, E.4 item 2) | **PASS** | same |
| `genx_3zone_ms` | cross-evaluation + regret | 6 pass / 0 fail | **PASS** | same |

Reading under the gate rule ("every larger difference explained line by line; unexplained > 0.5 % of objective = fail"): no
unexplained difference on either case; largest objective effect of any difference 2.1e-5 (plain) and 1.9e-5 (growth). The two
myopic price rows on the plain example are outside the 1e-2 tolerance and are reported as such; whether "explained" closes them
is the reviewer's call (verifier's recommendation: yes — E.4 item 1).

Preconditions (section P of the judge), all pass on every judged case: GenX commit = the pin; `Can_Retire` 0; DDP tolerance 1e-4;
stage demand in GenX's `Demand_data.csv` = our demand in every model hour of every stage (≤ 4e-12 MW); ω_p = DF_p × OPEXMULT_p
(rel ≤ 2e-16, computed in the judge from WACC and stage lengths); the multiplier used for GenX prices equals the one GenX
reports; every evaluation LP holds the fixed build values exactly; our health checks: 0 fail (PF LP, 3 window LPs, chain checks
`my.chain`, `my.regret_sign`, `my.fingerprint`, `my.window_feasible`, 4 evaluation LPs).

## E.2 `genx_3zone_ms_growth` — numbers

**Myopic, per stage** (ours = `genx_3zone_ms_growth_myopic`, `my.foresight = myopic`; stage objective map of conventions row 8:
Z_GenX,p = Z_ours(W_p)/ω_p + Σ_{v<p} FOM·x̂_v, FOM read from GenX's input files):

| Stage | Objective ours / GenX ($/yr) | rel diff (tol 1e-3) | max capacity diff (tol 1 % of peak) | max energy diff (tol 1 % of load) | max mean-price diff (tol 1e-2) |
|---|---|---|---|---|---|
| 1 (2021) | 4,629,532,251 / 4,629,532,251 | 3.7e-15 | 2e-12 MW | 7e-8 MWh | 4e-16 |
| 2 (2031) | 3,697,035,700 / 3,697,035,700 | 3.9e-16 | 4e-12 MW | 6e-8 MWh | 1.4e-15 |
| 3 (2041) | 3,904,986,744 / 3,904,891,190 | 2.4e-5 | 52.6 MW (CT wind; 17 % of the 309 MW tolerance) | 260,407 MWh (CT gas; 17 % of tolerance) | 1.2e-3 (ME) |

Hourly prices equal GenX's in every model hour of stages 1 and 2 (max 4e-10 $/MWh).

**Perfect foresight:** Z_PF = 82,336,481,007 $ inside GenX's final DDP bracket [82,335,303,902 ; 82,342,520,952] $ (gap 8.77e-5,
4 iterations), at 16 % of the bracket width above the lower bound. Reported per stage (not judged): largest capacity difference
25.5 MW (CT wind, stage 3; 8 % of the myopic tolerance), largest mean-price difference 7.1e-4 (CT, stage 3), energy ≤ 8 % of the
tolerance. Stage-1 capacities and energies equal GenX's to 1e-11.

**Cross-evaluation (one cost basis: our PF case, conventions row 8):**

| Row | Ours | GenX | Difference | Tolerance | |
|---|---|---|---|---|---|
| C1 Z_ours(x̂ GenX DDP) − Z* | 82,336,491,621 | 82,336,481,007 (Z*) | +10,614 $ = 1.3e-7 Z* | 0 ≤ · ≤ 1e-3 Z* | pass |
| C1b same builds costed by GenX (Σ_p DF_p·OPEXMULT_p·cTotal_p of GenX's final forward pass) | 82,336,491,621 | 82,336,491,621 | rel 1.9e-16 | reported | — |
| C2 Z(x̂ ours myopic) vs Z(x̂ GenX myopic), PF basis | 82,731,077,651 | 82,729,524,778 | +1,552,874 $ = 1.9e-5 | 1e-3 Z | pass |
| C2 same, myopic twin's basis (Z_chain = Z_eval) | 80,664,348,797 | 80,664,021,180 | +327,617 $ = 4.1e-6 | 1e-3 Z | pass |
| C3 regret, PF basis | 394,596,645 (0.479 % of Z_PF) | 393,033,157 (0.477 %) | 1,563,488 $ | 1e-3 Z_PF + DDP gap = 89.6 M$ | pass |
| C4 objective effect of all build differences | | | 1.9e-5 | 5e-3 (unexplained-fail line) | pass |

C1b is the strongest single line: GenX's DDP build path, costed by our LP (dispatch re-optimised by us), gives GenX's own total to
16 digits, so discounting, OPEX multipliers, the truncated overnight cost and FOM (conventions rows 2–5, `cfix_override` per
vintage) are the same arithmetic in both models. GenX's DDP solution is 10,614 $ above the exact optimum (GenX tolerance: 7.2 M$).

## E.3 Differences and their explanation (line by line)

1. **Myopic stage 3, objective +95,554 $/yr (2.4e-5), capacity up to 52.6 MW, ME price 0.12 %: storage duration rule.** GenX bounds
   storage duration (1–10 h here) on a stage's **total** capacity; ours has `st_dur_lo/hi[r,v]` **per vintage** (formulation §7.0.3).
   GenX's stage 3 adds 153.6 MWh of energy to the 232.6 MW ME battery of stage 2 with no new power (total 505.2 MWh / 232.6 MW =
   2.2 h). Our stage 3 cannot add energy without power to an earlier vintage, so it buys a slightly different mix (ME battery
   +9.4 MW / +93.6 MWh on top of stage 2 instead of +0 MW / +153.6 MWh; against GenX: CT wind +52.6 MW, CT gas −43.2 MW). **Proof (judge section D):** our stage-3 LP on GenX's history with the
   per-vintage duration rows left out returns GenX's stage objective to 2.8e-15 and GenX's builds to 6e-12 MW, and its solution
   meets GenX's total-duration bounds; with our rows it returns exactly our myopic stage 3 (same +95,554 $/yr). Stages 1 and 2
   are unaffected (≤ 1e-14). The twin-basis C2 difference is the same number: 95,554 × ω_3 (3.4286) = 327,617 $.
   Not in `conventions.md` yet — proposed row 17 (listed difference, L).
2. **GenX's myopic path is infeasible in our LP as written** (same cause: vintage 2041 has xE = 153.6 MWh with xP = 0). The
   cross-evaluation of that path (C2, C3) is therefore done in our LP with the per-vintage duration rows left out; with all builds
   fixed these rows have no cost effect, and the judge checks that the path meets the bounds on totals. Our own myopic path and
   GenX's DDP path are feasible as they are and are evaluated in the unchanged LP.
3. **Perfect foresight, stages 2–3, capacity ≤ 25.5 MW, CT price ≤ 0.07 %: DDP stops inside its tolerance.** GenX's path costs
   10,614 $ more than the optimum (C1) — a flat direction of the objective (20.9 MW of gas moved MA → CT from stage 2, 25.5 MW less
   CT wind and 7.5 MW more ME battery in stage 3). All differences are inside the myopic tolerances; none needs more.
4. **Regret, ours vs GenX: 1.56 M$** = item 1 carried through the PF-basis evaluation (ours 394.6 M$, GenX 393.0 M$; both 0.48 %
   of Z_PF). On the myopic twin's own cost table (GenX's annual costs, not the DDP costs) the same builds give 994.7 M$ (1.25 %,
   DECISIONS 130): the two GenX cost tables value the same path differently, which is why regret is judged on one basis.

Unexplained difference: none (largest objective effect 1.9e-5, all of it item 1; fail line 5e-3).

## E.4 `genx_3zone_ms` (plain example)

The example's three stages are the same problem (conventions row 14): everything is built in stage 1, myopic = perfect.

**Myopic, per stage:** stage objectives 4,629,532,250.81 / 3,002,548,915.52 / 3,002,548,940.97 $/yr on both sides (rel ≤ 4e-15;
stage 3 is 25.45 $ above stage 2 on both sides — the example's 1 MW in one hour of stage-3 demand, carried by
`load_hourly_by_year`, G8-6). Capacity and energy by tech-zone: equal to 1e-11 in every stage. Mean prices: equal in stage 1
(every hour); stage 2 within 7e-5; **stage 3, zone ME: ours 31.40, GenX 34.21 $/MWh time-weighted (8.2 %), 35.69 vs 40.67
load-weighted (12.2 %) — outside the 1 % tolerance.**

**Perfect foresight:** Z_PF = 73,744,184,560 $ inside GenX's final DDP bracket [73,742,098,267 ; 73,745,198,109] $ (gap 4.2e-5,
9 iterations; 67 % of the width above the lower bound). Capacity: largest difference 15.0 MW (CT gas; 6 % of the myopic
tolerance; GenX also builds 14.6 MW of ME wind that we do not). Energy ≤ 5 % of the tolerance.

**Cross-evaluation:** C1 Z_ours(x̂ GenX DDP) − Z* = +1,541,891 $ (2.1e-5; GenX's own gap allows 3.1 M$); C1b the same builds
costed by GenX: 73,745,726,451 $ on both sides (rel 2.7e-15); C2 our myopic and GenX's myopic builds: identical cost on both
bases (difference 0); C3 regret ours +574,954 $ (8e-6 of Z_PF; the myopic twin optimises GenX's annual cost table, not the DDP
table), GenX −966,937 $ (GenX's DDP path is 1.54 M$ dearer than its own myopic path — inside its tolerance), difference 1.54 M$
against a tolerance of 76.8 M$; C4 2.1e-5.

Differences, line by line:

1. **Myopic stage 3, ME mean price (the two rows outside tolerance): the price of one zone-hour is not unique.** Capacities,
   dispatch and objective equal GenX's, and prices equal GenX's in 1,151 of 1,152 model hours of ME. In hour 65 of period `p010`
   (the system peak) ours is 28.35 and GenX's 24,610.75 $/MWh. The judge measured the price interval of that zone-hour in our
   stage-3 LP by moving its demand by ∓0.01 MW: [28.35, 31,747.70] $/MWh. Both prices are optimal duals of the same LP: no new
   capacity is built in stage 3, the existing fleet meets the peak exactly, so the LP does not determine the scarcity price of
   that hour (left derivative = marginal cost, right derivative = cost of new capacity or unserved energy). The same holds for
   the single stage-2 hours that differ (MA and CT, hour 65 of `p010`; 7–11 $/MWh, inside the tolerance). Effect on objective,
   capacity and energy: none. Not a formulation or conversion difference.
2. **Perfect foresight, prices by stage (24 reported rows, up to 34 % time-weighted, 57 % load-weighted; present-value mean over
   stages 7 % (MA, CT) and 1.4 % (ME) below ours).** GenX's DDP prices are duals of its last forward-pass stage problems, in which
   incoming capacity is a fixed state (conventions row 11). Test (section D): our one-year dispatch LP of each stage with all
   capacity fixed at GenX's DDP builds reproduces GenX's prices in all but 1–2 hours per zone and stage (hours 65 and 66 of
   `p010`), and in each of those 15 zone-hours GenX's price lies inside our LP's price interval (≈ [21–28, 50,000] $/MWh). So
   GenX's stage prices are valid stage-dispatch duals; the differences from our PF-LP prices sit entirely in two scarcity hours
   whose price the stage dispatch does not determine. Our PF LP fixes their present-value sum by zero profit of the stage-1
   build (Σ_p ω_p × rent_p = cost); the DDP stage problems carry part of that value in the capacity-link duals / cuts instead,
   so GenX's present-value price is lower. **Correction to conventions.md "open point 3":** the present-value price sum is not
   comparable either on the plain example; on the growth variant (every stage builds) all stage prices agree to ≤ 7e-4.
3. **Perfect foresight, capacity ≤ 15 MW:** DDP stopped inside its tolerance, 1.54 M$ (2.1e-5) above the optimum (C1).

Unexplained difference: none.

## E.5 Verifier calls (decided without the owner, per the burst delegation)

1. Regret and the myopic cross-evaluation are judged on the PF case's cost basis (conventions row 8, open point 2); the twin's
   basis is reported.
2. GenX builds that violate our per-vintage duration rows are evaluated with those rows left out (E.3 item 2), not clipped:
   clipping the 153.6 MWh changes the point (the clipped path evaluates 38 M$ dearer, which would have looked like a GenX error).
3. `Can_Retire = 0` kept (gate text; open point 1); the lifetime-retirement variant is not judged.
4. Mean prices are judged both time-weighted and load-weighted (as Gate 6).
5. C2 is judged two-sided (|difference|), stricter than the one-sided gate wording, because a myopic path is not an optimum of
   the evaluation LP.
6. Perfect-mode stage tables are reported with the myopic tolerances as the "needs an explanation" line (ok / DIFF), never FAIL.
7. The judge was run in the session (22–25 s per variant) and reproduced on Actions; no solve exceeded 10 s.
8. Rows outside tolerance are never re-labelled by the judge: the two myopic price rows of the plain example stay FAIL in
   `comparison.csv` and the judge's own verdict line for that case is FAIL; the explanation is evidence, not a status change.
9. A price difference at equal capacity is tested, not asserted: the judge measures the zone-hour's dual interval in our LP
   (two solves with demand ∓0.01 MW). Inside = non-unique price; outside = a real difference (status DIFF).
10. Judge self-test (not committed): four seeded errors in a copy of the GenX results (stage objective ×1.002, +400 MW wind,
   DDP bounds ×1.0001, +2,000 MW gas in the DDP path) all turn the verdict to FAIL (rows A objective, A capacity, B bracket, C1,
   C3, C4).

## E.6 Findings for other roles

- Formulation lead / data lead: add conventions row 17 — "Storage duration bounds: GenX on a stage's total capacity, ours per
  vintage (§7.0.3). **L**." (GenX's rule is inferred from its result and proven by the section D solve, not read from the GenX
  source in this session; the data lead should name the source line.) Effect on the growth variant:
  myopic stage 3 +2.4e-5; GenX build paths that add energy or power alone to an earlier vintage are infeasible in our LP."
  No code or spec change is proposed: per-vintage rows are the spec.
- Data lead: conventions.md open point 3 / row 11 — the present-value price sum is not comparable on the plain example (E.4
  item 2); the stage-dispatch test of the judge is the comparison that works.
- G8-6 (builder): `load_hourly_by_year` on the shared-period path reproduces GenX's stage-3 demand in every model hour (≤ 4e-12 MW)
  and the 25.45 $/yr stage-3 cost difference to the cent.
- No converter issue found: every stage demand, ω and cost coefficient checked by the judge agrees with GenX.

---
<!-- from reports/drafts/gate-8-evidence-F.md -->
# Gate 8 evidence, section F: Gate 7 carries (draft)

Criteria: `docs/gates/gate-8.md` section 7 (frozen, DECISIONS 122). Numbers are from committed files, DECISIONS.md and Actions job
logs. Times are solve times on GitHub-hosted runners; CPU models differ between jobs.

| carry | verdict |
|---|---|
| F7-R-1 N_y = 4 stress solve <= 30 min | **MET** on HiPO (gate text allows any per-case HiGHS setting). HiPO vs IPX not compared at N_y = 4; no DECISIONS entry closes G8-10b yet |
| F7-R-2 Q20 storage-heavy + alternate year | **NOT MET (documented)** |
| F7-R-3 Q19 by tech | **MET** |
| F7-R-4 X-family FY baselines under presolve on | **MET** |
| C7-P C7-2 judge | **MET** |

## F.1 F7-R-1: N_y = 4 stress solve

**Criterion (gate-8.md section 7):** "`pjm_scale_synth` N_y = 4 solve <= 30 min on the Actions runner [P, owner-set in Gate 7] with
any per-case solver setting (HiGHS options only ...) that keeps every health check and C1-C9; **or** a root-cause record ... + owner
ruling. Myopic N_y = 4 time reported alongside (not a substitute: different answer)." Case data are synthetic (`assumed`).

**Evidence:** `reports/gate8-data/g810b/` (`summary.csv`, `verdict.md`, `compare/verdict_run51701379470.md`; runs 51698756876,
51701379470); DECISIONS 127, 136, 137; `reports/performance-ledger.md` rows G7-C72-*, G8-F7R1-*, G8-C81-synth-*.

**IPX (not met).** N_y = 4: 3,040 s (Gate 7, run 51566029986). G8-10 option study (run 51662232300): base 3,257 s; best 2,554 s
(42.6 min, `ipm_optimality_tolerance` 1e-4); no option set within 30 min; simplex >= 86 min (DECISIONS 127, which records the root
cause and the then ruling: not met, carried to Gate 20). DECISIONS 137 then adopted HiPO (`highspy-extras==1.16.0`) as item G8-10b.

**HiPO, and IPX in the same workflow** (solve seconds, run 51698756876 / run 51701379470):

| N_y | rows | HiPO s | IPX s | health (HiPO) | certificate rows pass | peak GiB (HiPO) |
|---|---|---|---|---|---|---|
| 1 | 207401 | 43.2 / 34.8 | 121.7 / 73.2 | 42/42 | 80/80 | 0.66 |
| 2 | 415002 | 190.8 / 147.8 | 671.5 / 732.1 | 42/42 | 160/160 | 1.33 / 1.34 |
| 4 (first job) | 830004 | 212.3 / 217.8 | not run | 42/42 | 320/320 | 2.29 / 2.27 |
| 4 (repeat job) | 830004 | 249.7 / 187.7 | not run | 42/42 | 320/320 | 2.29 / 2.28 |
| 6 (reported) | 1245006 | 737.5 / 877.8 | not run | 42/42 | 480/480 | 3.61 / 3.56 |

**HiPO vs IPX: what was compared.** N_y = 1 and 2 only, in both runs: PASS. Objective rel diff 0 to 3.1e-15 (limit 1e-9), builds max
rel diff <= 1.25e-14 (limit 1e-6), price hash equal. **N_y = 4 and 6: not compared** (no IPX job at those sizes in this workflow).
Their optimality rests on each HiPO run's own checks (C1 duality gap 1e-15 and 4e-15, C6 money closure, certificate rows, health),
and the N_y = 4 repeats give identical Z and price hash. The only HiPO/IPX number at N_y = 4 is the P35 probe (objective rel 1.5e-12,
DECISIONS 137; vertex not compared, C1-C9 not run). Closing it needs one IPX job at N_y = 4 (verdict.md estimates 55-70 min).

**Two record inconsistencies, not explained:** health is 42 rows here and 43 in the P35 probe; `verdict.md` (run 51698756876) prints
"C1-C9 11/11" in its single-run lines while its tables, `summary.csv` and the later run print 9/9. All listed rows pass in each.

**Myopic N_y = 4 alongside (IPX, `my.regret` off, run 51685381910):** 571 s myopic, 2,898 s rolling 2 (sum of window solves;
DECISIONS 136). These are different answers from the monolithic LP.

**Verdict: MET** (HiPO 188-250 s at N_y = 4 against 1,800 s; health and certificates pass). Open for the reviewer: accept HiPO = IPX
at N_y = 4 as not run, or run the IPX job; record the G8-10b closure in DECISIONS.md.

## F.2 F7-R-2: Q20 on storage-heavy and alternate-year cases

**Criterion:** "Q20 |R_FY,pk - C_fix,pk| / C_fix,pk <= 0.15 [P, Gate 7 value] judged on `_lcstor`, `_lcstor_1z` and the `_x`
alternate-year variant at (16, 4). No new feature this gate: on a fail, a diagnosis ... and a proposed remedy item for a later gate;
the DECISIONS 101(3) restrictions stay until all pass."

**Evidence:** `reports/drafts/g8-q20-diagnosis.md`; runs 51662232300 (alternate year), 51664712063 (judge and interval jobs);
DECISIONS 127.

| case | pk | C_fix $/MW-yr | R_FY $/MW-yr | (R - C)/C | verdict |
|---|---|---|---|---|---|
| `rts_gmlc_x_lcstor` | gas_ct | 129,762 | 102,041 | -0.2136 | FAIL |
| `rts_gmlc_x_lcstor_1z` | gas_ct | 129,762 | 102,054 | -0.2135 | FAIL |
| `rts_gmlc_x` alternate year | gas_ct | 129,762 | 155,861 | +0.2011 | FAIL |

The `_lcstor` pair uses the stored Gate 7 outputs (run 51564821965); health of X(16) and FY(16) passes on all three.

**Root cause (two different ones).** (a) `_lcstor` / `_1z`: the FY peaker rent is not unique at the X(16) fleet. One-sided values
on `_lcstor` are 141,638 (remove 1 MW) and 102,041 (add 1 MW) $/MW-yr; C_fix 129,762 lies between them. The gap sits in the
storage-discharging hours of one shoulder period; the run reports the lower end. (b) Alternate year: a real representative-period
miss, C_fix outside the FY interval: 7 VOLL hours in five FY blocks that X(16) sees only through a medoid period. In MW it is small:
the average value of the next 10 MW of CT is 130,783, about C_fix (about 10 MW of 2,132 MW, 0.5 %).

**Ruling (DECISIONS 127, coordinator under owner delegation):** not met; remedies (judge Q20 on the FY rent interval, report the
gap in MW, test larger `ts.shoulder` k / hours on the alternate year) are proposals for Gate 9 scoping. Nothing changed in the model
or the metric. **Restrictions that stay (DECISIONS 101(3)):** storage value per MW and scarcity revenue are not reported as results;
101(3) also lists per-zone VRE MW, tied in that entry to C6-1 X0 and F6-R-1 (this carry does not judge them).

**Verdict: NOT MET (documented).**

## F.3 F7-R-3: Q19 by tech, system level

**Criterion:** "Q19 for **candidate** storage judged per tech summed over zones: revenue per MW and cycles within 10 % (Gate 5b
value); existing storage stays per resource. Re-judged on `_lcstor` ... and every X-family case."

**Evidence:** job `judge` (159702231818) of run 51664712063, output of `scripts/g8/g810_judge.py q19`, copied below from the job log
(X-family artifacts of run 51544367252, `_lcstor` artifacts of run 51564821965); DECISIONS 127; verifier tests
`tests/test_g8_10_q19_by_tech.py` (20 pass, DECISIONS 132). The inputs are Gate 7 run outputs, not the F.4 refreshed baselines
(DECISIONS 124: those match the Gate 6 Z and MW by tech up to degenerate zone splits); Q19 by tech was not re-run on them.

| case | unit | level | rev/MW X | rev/MW X0 | rev rel | cycles X | cycles X0 | cycles rel | MW X / X0 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| `rts_gmlc_x` | 313_storage_1 | resource | 129,099.46 | 129,402.99 | 0.0023 | 206.10 | 198.17 | 0.0400 | 50.0 / 50.0 | PASS |
| `rts_gmlc_x_ret` | 313_storage_1 | resource | 129,097.85 | 129,367.54 | 0.0021 | 206.10 | 197.97 | 0.0411 | 50.0 / 50.0 | PASS |
| `rts_gmlc_x_hgas` | 313_storage_1 | resource | 128,324.28 | 128,319.53 | 0.0000 | 77.52 | 80.39 | 0.0357 | 50.0 / 50.0 | PASS |
| `rts_gmlc_x_lcstor` | 313_storage_1 | resource | 93,879.65 | 93,727.07 | 0.0016 | 190.69 | 176.53 | 0.0802 | 50.0 / 50.0 | PASS |
| `rts_gmlc_x_lcstor` | battery_4h | tech | 110,464.45 | 110,464.45 | 0.0000 | 170.23 | 166.45 | 0.0227 | 382.0 / 387.4 | PASS |
| `rts_gmlc_x_green` | - | - | - | - | - | - | - | - | - | not judged (no storage) |
| `rts_gmlc_x_green_cp` | - | - | - | - | - | - | - | - | - | not judged (no storage) |
| `rts_gmlc_x_lcstor_1z` (outside the six X-family cases) | 313_storage_1 | resource | 93,585.64 | 93,727.43 | 0.0015 | 192.67 | 172.04 | 0.1199 | 50.0 / 50.0 | **FAIL** |
| `rts_gmlc_x_lcstor_1z` | battery_4h | tech | 110,464.45 | 110,464.45 | 0.0000 | 161.06 | 167.10 | 0.0362 | 382.0 / 387.4 | PASS |

**Verdict: MET** on `_lcstor` and every X-family case with storage. Reported: the copper-plate `_1z` variant fails on its existing
unit (cycles 12.0 % vs 10 %).

## F.4 F7-R-4: X-family FY baselines under presolve on

**Criterion:** "**first item** (non-feature, DECISIONS 90): all six X-family cases at (16, 4), FY and X0 re-solved with the
presolve-on default once; Q2/Q3/Q15/Q16/Q17r/Q18/Q20 recorded as the new accepted baselines with the degenerate zone split noted per
file; no other change in that commit."

**Evidence:** commit `12e59668` (`reports/gate5b-data/*.k4.*`, inventory, `reports/scoreboard/`); FY run 51661462166, X0/X0r run
51661476006, summary run 51679137961; DECISIONS 124 and 132. The commit touches only those report and scoreboard files.

| case | run_id | scoreboard rows | Q2 | Q15 | Q20 | M1.4 system |
|---|---|---|---|---|---|---|
| `rts_gmlc_x` | 2fb6d475b80f4c508575698ea963f5d2 | 229 | 2.472e-03 | 0.00352 | +0.0071 PASS | 0.003463 |
| `rts_gmlc_x_hgas` | fa3a99b9c98942e680d675436cf18371 | 229 | 3.938e-03 | 0.001897 | +0.0745 PASS | 0.002033 |
| `rts_gmlc_x_ret` | 76f8f179740a4b198e654736b3646391 | 229 | 2.300e-03 | 0.003198 | +0.0073 PASS | 0.003139 |
| `rts_gmlc_x_lcstor` | 01f05a6e15cc4b3d81f62ffd2ab27c09 | 229 | 2.632e-03 | 0.004172 | -0.2136 FAIL | 0.003631 |
| `rts_gmlc_x_green` | 9668ac80f3294d87b203754ff1a9df5a | 229 | 1.565e-04 | 0.004502 | -0.0058 PASS | 0.0002268 |
| `rts_gmlc_x_green_cp` | fb087c524bfa4b22bd30c5802804992b | 58 | 2.512e-04 | 0.0001701 | +0.0742 PASS | n/a |

**What moved (DECISIONS 124):** Q2, Q3, Q15, Q16, Q17r, Q18 pass on all six; Q20 passes on five and fails on `_lcstor` (carried to
F.2). Z and MW by tech equal the Gate 6 presolve-off baselines (rel <= 5e-11); five cases differ only by a degenerate zone split,
`_green_cp` is identical; `_lcstor` has an X0 baseline for the first time. The old presolve-off X(12) sections were dropped from the
files (kept in git history). Verifier tests: 94 pass, 8 seeded mutations caught (DECISIONS 132).

**Verdict: MET.**

## F.5 C7-P: C7-2 judge

**Criterion:** "the C7-2 judge (run 51566029986: N_y = 6 health, fitted b over {1,2,4,6} and {2,4,6}) recorded by prep P33 before the
Gate 8 review; b outside [0.95, 1.10] or an N_y = 6 health fail is a Gate 8 finding."

**Evidence:** `reports/drafts/g7-c72-judge.md`, on branch `prep` only (`17cd676` per DECISIONS 128; read at `prep` `0680957`); run
51566029986, judge job 159457776323.

| check | limit | value | result |
|---|---|---|---|
| b over {1,2,4,6} (log nnz on log N_y) | [0.95, 1.10] | 0.9634 | PASS (0.013 above the lower limit) |
| b over {2,4,6} | reported | 1.0002 | - |
| N_y = 6 health | pass | 28/28 | PASS |
| N_y = 6 peak RSS | reported | 1.79 GiB | within 5.0 |
| N_y = 6 solve (IPX) | reported | 9,402.7 s | - |

The one FAIL line of that judge (N_y = 4 solve 50.7 min) is F7-R-1 (F.1). **No Gate 8 finding. Verdict: MET.**

---
<!-- from reports/drafts/gate-8-evidence-G.md -->
# Gate 8 evidence, section G: gate rigor (draft)

Rules: `docs/gates/README.md`. Status of the four items below.

| item | status |
|---|---|
| G.1 price-setter share by marginal technology (C8-1) | **NOT AVAILABLE** (only UNEXPLAINED counts are in committed files and job logs) |
| G.2 PF and evaluation LP health (J11) | **PASS** 4/4 RTS chains |
| G.3 ablation identity tests | **PASS** 49 passed, 0 failed |
| G.4 scoreboard no-regression | **PASS** (file comparison; model and scorer not re-run) |

## G.1 Price-setter share of hours by marginal technology

The README requires the share of hours by marginal fuel/tech per zone. **This table is not available for the C8-1 runs.**

- What exists: judge check J2 (UNEXPLAINED zone-hours = 0 for every window-year and chain year on `rts_gmlc_x_my` and `_my_prm`;
  `reports/gate8-data/c81/judge_rts_run51685381910.md`) and the health rows `price_setter.unexplained`, `.link_inconsistent`,
  `.shares_sum_to_one` (pass) in the job logs. The synthetic timing runs rest on the health row only.
- What is missing: the content of `price_setter_summary.csv` (`zone, tech, fuel, class, share_weighted_hours, weighted_hours`;
  data-schema). Neither `reports/gate8-data/c81/` nor the job logs of run 51685381910 print it, and artifact zips cannot be
  downloaded from this workspace.
- Where it is: artifacts of run 51685381910, `g88-c81-rts-{my,prm}-{perfect,myopic,rolling2}` (for example `rts-my-perfect` ID
  17809067349), expiring 2027-01-23.
- Step that would emit it: in `.github/workflows/gate8-c81.yml`, job `judge` (matrix part `rts`), after "Judge C8-1", then a
  judge-only dispatch on source run 51685381910 (as run 51704985099 was):

```yaml
      - name: Price-setter shares
        run: |
          find "$RUNNER_TEMP/a" -name price_setter_summary.csv | sort | while read -r f; do echo "== ${f#"$RUNNER_TEMP"/a/}"; cat "$f"; done
```

The IMM marginal-resource comparison does not apply to these test systems (RTS-GMLC, synthetic).

## G.2 J11: PF and evaluation LP health (judge-only run 51704985099, job `judge_rts`, on the artifacts of run 51685381910)

| run | `windows/pf` rows (fail) | `windows/eval` rows (fail) | verdict |
|---|---|---|---|
| `c81.my.myopic` | 44 (0) | 31 (0) | PASS |
| `c81.my.rolling2` | 44 (0) | 31 (0) | PASS |
| `c81.prm.myopic` | 47 (0) | 32 (0) | PASS |
| `c81.prm.rolling2` | 47 (0) | 32 (0) | PASS |

Overall C8-1 verdict in that run: all six runs PASS (11 checks on each chain run, 6 on each perfect run). The artifacts predate F-0.9
amendment 2, so the `my.regret_runs` health row is absent ("pre-amendment-2 artifact"); it is first written by the next solve run.
`pjm_scale_synth` chains ran with `my.regret: off`, so J11 does not apply (DECISIONS 140).

## G.3 Ablation-identity tests (contract A10)

Run in this drafting session at `a28c2a4`:
`PYTHONPATH=src python -m pytest -q tests/test_g8_3_foresight.py tests/test_g8_5_per_year_perpetuity.py -k "a10 or t8c or t8e or explicit or f09_declared"`
gave **49 passed, 135 deselected** (136 s).

| switch at default | tests |
|---|---|
| `my.foresight: perfect` | `test_a10_f09_perfect_equals_f08`, `test_a10_f08_explicit_defaults_equal_the_committed_case`, `test_t8c_rolling_k_ge_n_is_perfect_byte_for_byte`, `test_t8c_rolling_k_ge_n_rts_gmlc_x_my_lp_identity` |
| `my.ts: shared` | `test_explicit_shared_and_perfect_stay_valid_and_unchanged_in_an_f08_case`, `test_f09_declared_shared_case_without_hourly_table_is_the_f08_lp`, `test_t8e_small_identical_years_per_year_lp_and_z_equal_shared`, `test_t8e_collapse_per_year_lp_is_byte_identical_to_shared` |
| `my.eoh: truncate` | `test_a10_f08_explicit_defaults_equal_the_committed_case`, `test_a10_f09_perfect_equals_f08`; `test_a10_f08_perpetuity_case_keeps_the_f08_coefficients` covers F-0.8 `perpetuity` |

Identity here is against the F-0.8 (Gate 7) formulation on the current code.

## G.4 Scoreboard no-regression

Source: the Gate 8 rigor audit (read-only, at `31328f5`); not repeated here.

- `git diff origin/main -- reports/gate-5-data reports/scoreboard`: additions only; `gate-5-data` unchanged; main's `history.csv`
  (1,143 gate-6 rows) is a byte prefix of the current file.
- gate-8 vs gate-6 rows: 1,143 matched keys, 60 new (`_lcstor` gained X0); 847 M1.1/M1.2/M1.5/M5/M6 rows, 0 worse by more than 1 %;
  max abs rel change 1.2e-10.
- `pytest tests/test_g8_1_baselines.py -k scoreboard`: 2 passed, 1 skipped (history commit absent in that shallow clone).
- Not done: no re-run of the model or the scorer; the RTS full-year Gate 5 C(n*) rows were not recomputed.

The only baseline change in Gate 8 is the F7-R-4 refresh (section F.4), labelled as such.
