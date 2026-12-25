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
