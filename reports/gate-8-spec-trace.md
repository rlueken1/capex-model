# Gate 8 code-vs-spec trace: F-0.9 `my.foresight` (§7.0.11), `my.ts = per_year` (§7.0.12), `my.eoh` perpetuity (§7.0.5), amendment 1 (§7.0.15)

Item G8-11 (formulation lead; main session Fable, owner live 2026-12-25 "keep going hard"; three formulation-lead subagents on Opus, one per
block, read-only). Spec: `docs/formulation.md` F-0.9 (§0 contract A1–A10, §7.0.2, §7.0.5, §7.0.6, §7.0.11, §7.0.12, §7.0.15, §10 T7f, T8b–T8g),
`docs/gates/gate-8.md` (frozen, DECISIONS 122), DECISIONS 125–137. Code traced at `gate-8` `8e64920`; the four G8-4f rows of block A were
re-checked by the main session at `acf204d` after G8-4f landed (`4ac2472`, `e787e37`, `1b05143`). This item changes no `src/capex/` file.

**Bottom line.** All three blocks implement the F-0.9 LP: every objective coefficient, row, dual convention and closed-form toy number traced
matches (152 clauses: 126 MATCH, 8 MISMATCH, 14 GAP, 4 formerly open G8-4f rows now MATCH). **No finding moves a Gate 8 evidence number and
every fix is a non-feature fix (DECISIONS 90).** The mismatches are in outputs and edge handling, not in the optimization:

| # | Finding | Kind | Action |
|---|---|---|---|
| A-1 | UCAP deficit between ~1e-6 and 1e-3 MW passes the window precheck, then the LP is infeasible and the run raises instead of stopping | code MISMATCH (latent) | fix item G8-11-fix1 |
| A-2 | top-level `periods_meta.json` under `per_year` + myopic/rolling holds only the last window's years | code MISMATCH | G8-11-fix1 |
| A-3 | top-level `run.json` `stage_s.solve` is the last window's, not the sum | code MISMATCH (minor) | G8-11-fix1 |
| A-4 | failing audits of the PF and evaluation LPs never reach chain `health.csv`, `valid` or the exit code; the C8-1 judge does not read `windows/eval` health either | spec GAP — **close before the gate review** | G8-11-fix1 (new row `my.regret_runs`, amendment 2) + judge re-read |
| A-5 | `stranded_usd` clips storage `xP` and `xE` separately (GenX growth case: 4.90 M$ reported vs 1.85 M$ netted) | spec GAP (definition) | G8-11-fix1; no C8-1 chain built storage |
| A-6 | `skipped` ranks equal to `pass` in worst-window health rows | GAP (low) | G8-11-fix1 |
| A-7 = C-1 | under `perpetuity`, `regret.csv` undiscounted `total` is a partial sum (T7f: −2.0 M$ vs PV regret +118.0 M$) | code MISMATCH (low) | G8-11-fix1: blank total; data-schema line |
| B-3 | scoreboard `read_sample` errors on `per_year` runs (known F8-6-9, unbuilt) | MISMATCH (known) | reword in amendment 2 or build at Gate 14; review note |
| B-4 | `per_year` + `load_hourly_by_year`: a malformed `load.csv` fails only after the solve | code MISMATCH (latent) | G8-11-fix1 |
| B-5 | under `shared`, `ts.fit` judges `load.csv` only: peak error 0 reported while 2040 misses the net-load peak by 5.1 % (`rts_gmlc_x_my_shift_1z`) | spec GAP, **accuracy flag for the review** | gate-review item (C8-2 is the evidence that prices it) |
| B-6 | `ts.shoulder_short` names the least-short year | MISMATCH (minor) | G8-11-fix1 |
| B-8 | §7.0.15 item 14(b) bit-identity fails by one ulp (pandas parser) | spec wording | amendment 2 (fix wording, not loader) |
| A-8, B-7, C-2, C-3 | wording: table totals include Z0; PF fingerprint; `conditioning.json` of a chain; κ=1 rule vs "candidates never enter features"; `inf` undiscounted cost; N=1 identities only under `truncate` | spec wording | amendment 2 |
| A-9, B-1, B-2, C-6 | test gaps: foresight × `perpetuity`/`per_year`/storage; `per_year` with VRE or a fleet that changes by year (a wrong-fleet feature build passes all 60 tests; `my.ts_year` catches it); fail sides of g1(iv)/g2/g3; perpetuity × PRM/storage/FOM/n≠L | test GAP | verifier half of G8-11-fix1 |
| A-10 | DECISIONS 136 quotes stranded value 2.3–5.5 % without the `non-unique` share §7.0.15 item 9 requires | evidence wording | G8-12 review quotes "of which non-unique" |
| C-4 | superseded F-0.8 `perpetuity` rows unmarked in Gate 7 evidence/review | reports | note in G8-12 |
| C-5 | the (1+ρ)/ρ factor in `recompute.py` sits outside the allow-listed `build_cert.py` | nit | none |

**G8-4f re-check (main session, `acf204d`).** Rows 15-3 and 15-8 of block A were "open, G8-4f" at trace time. After G8-4f:
`tests/test_g8_3_foresight.py` + `tests/test_g8_4f_stopped_chain.py` **156 passed** (134 + 22); stopped chain writes worst-window health
rows per `check_id`, integer chain columns and null `z_total_usd_yr`. Those four rows are MATCH.

**Checks run** (scratchpad only): g8_3 134 passed; g8_5 + g8_7 shift 60 passed; independent recompute of 8 chains (rel ≤ 1e-15, fingerprints
included); T7e/T8g perpetuity coefficients by exact arithmetic (rel ≤ 1.6e-15); F-0.8 cases incl. `perpetuity` byte-identical to the Gate 7
code (16/16 toys); T8e/T8f, ablation LP hashes, 365-day-year runs. Not run: RTS-GMLC under `perpetuity` (Actions, G8-8B).

Block detail follows (finding ids F8-11-A-n, -B-n, -C-n).

## G8-11 trace, block A: `my.foresight` (myopic | rolling), F-0.9 §7.0.11 + §7.0.15

Spec: `docs/formulation.md` §0 Gate 8 column `my.foresight` (A1–A10), §7.0.11 items 1–12, §7.0.15 items 1–10 (they rule over §7.0.11), §8
hook 18, §10 T8; `docs/gates/gate-8.md` §2 (frozen). Code: `src/capex/multiyear/` at `gate-8` head `8e64920` (code last changed `b52b618`).
Read-only trace; all runs were staged copies outside the repo. File names without a path are in `src/capex/multiyear/`; "g8_3" =
`tests/test_g8_3_foresight.py`; "own check n" = section 3.

**Bottom line.** The chain itself is right: windows, coefficients, fixed columns, accounting, regret, duals, stranded value and fingerprints
all equal an independent recompute (no `capex` import) on toys, on a 23-candidate RTS case with `ra.prm` and network, and on a GenX case
with storage. The mismatches are at the edges: two output fields that describe only the last window, a near-tolerance deficit that raises
instead of stopping, and the three already-open G8-4f rows. None moves an evidence number. All fixes are non-feature (DECISIONS 90).

### 1. Trace table
| Spec clause | Code (file:lines) | Test(s) | Result | Evidence |
|---|---|---|---|---|
| **A1** switch, defaults, sub-keys, F-0.9 only | config.py:8-15, 53-59, 62-81, 84-109 | g8_3 `test_loader_*` (valid / invalid / single) | MATCH | `perfect` default; window int ≥ 1 only with `rolling`; `my.regret` only with `myopic`/`rolling`; `DataError` names the key |
| **A2** no new table | data.py:133-146 | g8_3 loader tests | MATCH | reads the `multi` tables only |
| **A3** no new family; earlier vintages = same build columns, $\hat x\le x\le\hat x$, cost 0 | foresight.py:120-134; lp.py:111-118; model.py `RaggedBlock` | `test_window_lp_columns_bounds_costs` | MATCH | own check 2 |
| **A4** rows only for $W_j$; `cap_acc` form when $N\ge2$ | foresight.py:148-159 (`accounted` carried over); lp.py:43-69, 121-142 | same test (`K` size = R × \|W\|) | MATCH | |
| **A5** $c^{(j)}$ at the window end; $Z^{chain}$ at case coefficients | foresight.py:86-91, 128-131; chain.py:52-67 | same test; `test_toy_chain_eval_pf_totals_and_regret` | MATCH | own closed form: $c^{(j)}$ and $c^{case}$ rel ≤ 4.2e-16 at $\rho=0.07$, spans 5 |
| **A6** duals per window; year $y$ from $j(y)$; fixed column reduced cost = −window PV rent | audit.py:38-52; cert.py:23-28; chain.py:39-41, 70-103 | `test_toy_prices_come_from_the_decision_window`, T8d ($\kappa$) | MATCH | own PV-rent recompute rel ≤ 3.3e-16, $\varepsilon\kappa$ included |
| **A7** g1–g3, `my.window_feasible`, every Gate 7 check per window | chain_health.py:24-182; audit.py:154-186 | `test_health_g1_g2_g3_…` | MATCH | per check: rows g1–g3 below |
| **A8** no hourly class; `UNEXPLAINED` = 0 in every window-year | audit.py:146-151 | same; C8-1 J2 | MATCH | 0 in all window-years (C8-1 run 51685381910; own runs) |
| **A9** hook 18 files; M30–M32 | chain.py:145-287; chain_io.py:27-39; foresight.py:81-96 | file, column and mutation tests | MATCH | field-level exceptions are rows 15-4c, 15-4e, 15-8 below |
| **A10** `perfect` = F-0.8; `rolling` $k\ge N$ = one identical LP | run.py:160-162; foresight.py:252, 266 | `test_a10_*`, `test_t8c_*` | MATCH | own check 3: LP hash equal for F-0.8 / key absent / `perfect` on `rts_gmlc_x_my` and `_my_prm` |
| **11-1** windows, $J^*$, $\mathcal D_j$, $j(y)$ | foresight.py:69-83; chain_health.py:38-41 | `test_window_rule_own_code`, `test_toy_foresight_chain_rows` | MATCH | |
| **11-2a** years, rows, columns of $W_j$ only | foresight.py:153-159 | `test_window_lp_columns_bounds_costs` | MATCH | |
| **11-2b** case base year, case $\omega_k$ and last span | foresight.py:103-107, 157 (slices) | same (`use_cost` bitwise = PF) | MATCH | |
| **11-2c** $T^{end}_j$, `truncate` before $J^*$, case `my.eoh` in $J^*$ | foresight.py:86-107 | `truncate` only | GAP (untested) | code right: own check 4 (`perpetuity`, myopic and rolling 2, $c^{(j)}$ and chain exact). **F8-11-A-9** |
| **11-2d** free columns: bounds and $c^{(j)}$ | foresight.py:128-133; lp.py:113-118 | `test_window_lp_columns_bounds_costs` | MATCH | |
| **11-2e / 15-2** fixed columns per (resource, family, vintage), zeros kept, ragged; clip, no rounding, never in $K^0$ | foresight.py:110-134, 216-225; model.py:62-100 | same; T8b rows | MATCH | own column-set difference 0 in every window of 8 chains |
| **11-2f** `cap_acc` form; `st_dur` for free vintages only | lp.py:15-40, 54-69 | same (thermal toys) | MATCH | storage chain solved and recomputed (own check 5) |
| **11-2g** case solver options, scaling, audit | foresight.py:234-236; audit.py:154-186 | – | MATCH | |
| **11-3** year $y$ from $LP_{j(y)}$; look-ahead only under `windows/` | chain.py:70-85, 122-128, 265-273 | `test_toy_prices_…`, `test_toy_chain_tables_…` | MATCH | |
| **11-4i** $Z^{chain}$ | chain.py:44-67 | `test_toy_chain_eval_pf_…` | MATCH | own recompute rel ≤ 1.4e-16 |
| **11-4ii** evaluation LP | foresight.py:162-171, 239-243 | `test_window_lp_…` (matrix = PF) | MATCH | |
| **11-4iii** PF LP, regret | foresight.py:174-176; chain.py:34-36, 175-197 | `test_toy_chain_eval_pf_…`, `test_regret_on_solves_j_star_plus_two` | MATCH | |
| **11-4** health of the PF and evaluation LPs | foresight.py:243 computes it; chain_health.py:24-35 and chain_io.py:270 (`valid`) read windows only | none | **GAP** (spec silent) | a failing PF or evaluation audit leaves the chain `pass`, `valid` true: **F8-11-A-4** |
| **11-5** window cost convention | foresight.py:130-131 | T7f, T8b | MATCH | |
| **11-6** `prm[y]` with fixed vintages; $\kappa_y$; setters = free interior columns | prm.py:33-52; foresight.py:137-145, 179-185 | T8d (no fixed column there) | MATCH | RTS `_my_prm` myopic: 3 windows with fixed columns, all `prm.*` pass |
| **11-6** precheck formula and stop rule | foresight.py:179-185, 253-257; capex/prm.py:70-75 | `test_window_feasible_*` | **MISMATCH** | 11.5 MW stops correctly; a deficit in (~1e-6, 1e-3] MW passes the precheck and the run **raises** `SolverError`: **F8-11-A-1** |
| **11-7** per-window zero profit; none on fixed columns; `c_data` 0 | health.py:90-106; cert.py:23-61; recompute.py:80-98 | `test_health_g1_g2_g3_…`, M30 | MATCH | |
| **11-7 / 15-9** `stranded.csv`: net, effective rent, $\hat x>0$ | chain.py:88-103, 244-262 | `test_toy_stranded_value` (thermal) | MATCH | storage with binding duration duals: code = own $R^{eff}$, rel 0.0 (own check 5); no test has it (F8-11-A-9) |
| **11-7** meaning of `stranded_usd` for storage | per column, as written | none | **GAP** (spec) | `xP` and `xE` are clipped separately, so the unit is overstated (4.90 vs 1.85 M$): **F8-11-A-5** |
| **11-7 / 15-9** `rent_note`, pinning and at-limit rule | chain.py:200-241 | T8b row | MATCH | tolerance and `xE`→`xP` rule as written |
| **11-8 g1** `my.chain` (i) bounds bitwise, column set, cost 0 | chain_health.py:73-84 | M31, M32 | MATCH | both directions of the column set |
| **11-8 g1** (ii) free columns = case bounds | chain_health.py:87-97 | M32 | MATCH | |
| **11-8 g1** (iii) window objective, 1e-9 | chain_health.py:100-108; recompute.py | M31 | MATCH | $c^{(j)}$ from the audit's closed form |
| **11-8 g1** (iv) $\lvert Z^{chain}-Z^{eval}\rvert\le10^{-7}Z^{PF}$ | chain_health.py:120-127 | pass side only | MATCH | own check 6: 0.9e-7 passes, 1.1e-7 fails |
| **11-8 g2** `my.regret_sign` | chain_health.py:132-139 | pass side only | MATCH | own check 6: −1.1e-7 fails |
| **11-8 g3** `my.fingerprint` | chain_health.py:142-163 (own encoder) | pass side only | MATCH | own check 6: duplicate and wrong hash fail |
| **11-8** `my.window_feasible` row | chain_health.py:166-176 | T8d, `test_window_feasible_*` | MATCH | |
| **11-8 / 15-4e** one row per `check_id` = worst window | chain_health.py:24-35 | `check_id.is_unique` | **GAP** | `skipped` ranks with `pass`, so one unjudged window is hidden behind another's `pass`: **F8-11-A-6** |
| **11-9 / 15-4a, b** decision-window rows; tables without a key get `window` | chain.py:70-85 | `test_toy_chain_tables_…` | MATCH | `build_cert_summary.csv` has a leading `window` |
| **15-4c** case echoes and `ts` outputs once, whole case | chain.py:270-273 (tables); **run.py:143-144** (`periods_meta.json`) | `per_year` tested under `perfect` only | **MISMATCH** | T8f myopic: top-level `by_year` = {2026}; 2025 missing: **F8-11-A-2** |
| **11-9 / 15-4d** `builds`, `objective`, `pv_cost_by_year` accounting | chain.py:106-137; tables.py:76-116, 186-208 | `test_toy_builds_by_vintage`, `…_totals_…` | MATCH | totals = $Z^{chain}$ + PV $Z^0$; spec text says $Z^{chain}$: wording, F8-11-A-8 |
| **15-4e** `run.json` size, status, scaling of the last window; `solve_time_s` sum; `stage_s` build/solve/audit sum the windows | chain_io.py:51-70; run.py:67-71 | none | **MISMATCH** | `stage_s.solve` = last window only: **F8-11-A-3** |
| **out** `foresight_chain.csv` | chain.py:140-165 | `test_toy_foresight_chain_rows` | MATCH | finished chains; stopped chains: row 15-8 |
| **out** `regret.csv` | chain.py:168-197 | `test_toy_myopic_regret_by_year`, `test_regret_off_…` | **GAP** (spec) | PV columns right; undiscounted columns meaningless under `perpetuity`: **F8-11-A-7** |
| **out** `windows/w*`, `pf/`, `eval/` | chain_io.py:27-39 | `test_toy_chain_tables_…` | MATCH | `pf/run.json` identity: F8-11-A-8 |
| **11-10 / 15-10** M30 | foresight.py:86-91 | `test_m30_…` | MATCH | fails toy and `my.zero_profit`/C4 |
| **11-10 / 15-10** M31 | foresight.py:94-96 | `test_m31_…` | MATCH | |
| **11-10 / 15-10** M32 | foresight.py:81-83 | `test_m32_…` | MATCH | |
| **11-11 / 15-6** fingerprints: input, window, PF, evaluation, chain | foresight.py:188-213, 228-231; chain_io.py:21-24, 270 | reproducible and distinct only; encoding untested | MATCH | re-encoded from the spec text: all window and chain hashes equal on 8 chains |
| **11-11** `rolling` 1 = `myopic` | config.py:62-71 | `test_rolling_k1_equals_myopic` | MATCH | |
| **15-1** committed switches of T7f, T8b | cases/T7f, cases/T8b | `test_committed_toy_equals_generator_and_pins` | MATCH | |
| **15-3** fixed column in window outputs; $Z_j$ without sunk cost | tables.py:28-47, 77-101; cert.py:58-61 | `test_toy_chain_tables_…` (part) | **open, G8-4f** | values right; `status` label at HEAD: `at_max` if $R^{eff}>0$ else `at_zero`, as the spec now says. G8-4f changes it to `fixed`; items 15-3 and 7.0.14-2 need the same edit |
| **15-5** `run.json` `windows[]` | chain_io.py:42-62 | `test_fingerprints_per_window_and_chain` (length) | MATCH | all 12 keys; none under `perfect` |
| **15-7** `my.regret: off` → `skipped`; blanks; $J^*$ solves; spelling | chain_health.py:120-137; config.py:74-81; chain.py:179 | `test_regret_off_solves_windows_only` | MATCH | `on/off/true/false` accepted; `yes`, `1`, null → `DataError` |
| **15-8** stopped chain: rows per `check_id` (F8-2a-1) | chain_health.py:185-188 | – | **open, G8-4f** | HEAD: rows of every finished window concatenated (85 rows, 43 ids, two finished windows) |
| **15-8** stopped chain: integer columns (F8-2a-2) | chain.py:158-165 | – | **open, G8-4f** | HEAD writes `2025.0`, `219.0` |
| **15-8** stopped chain: `z_total_usd_yr` (F8-2a-3) | chain_io.py:59-60 (no override); run.py:88 | – | **open, G8-4f** | HEAD writes the last finished window's $Z_j$ + $Z^0$ (20,428,750) |
| **15-8** stopped chain: other rules (no exception, files, `status`, no PF/eval) | chain_io.py:87-93; chain.py:284-287 | `test_window_feasible_fails_…` | MATCH | file list as the spec, for deficits > `tol_q` |
| **T7f** | – | g8_3, 3 modes | MATCH | 39.28 / 43.28 / 4.0 M\$, G stranded 6.0 M\$ |
| **T8b** | – | g8_3, 3 modes | MATCH | 44.28 / 54.28 / 10.0 M\$; rolling 2 regret 0 |
| **T8c** | – | 9 toys × ($N$, $N{+}1$) + `rts_gmlc_x_my` LP | MATCH | |
| **T8d** | – | `test_t8d_myopic_prm_on_t7q` | MATCH | $Z_1, Z_2$, $\kappa=62{,}500$, 61,083,750 |

**Counts:** 62 rows: 50 MATCH, 3 MISMATCH, 5 GAP, 4 open (G8-4f).

### 2. Findings
Every item below is a **non-feature** fix. None changes an LP coefficient and **none moves an evidence number**.

**F8-11-A-1 — code MISMATCH (raises instead of stopping).** `foresight.py:255` stops only for a deficit > `tol_q_abs_mw` (1e-3 MW), but the LP
is infeasible well below that. T7q with $n=L=3$, nothing buildable in 2026: deficits of 9e-4, 3e-4, 5e-5 and 1e-5 MW all end in
`SolverError: solver status Infeasible`; no output is written, not even the finished window. At ≤ 1e-6 MW the run solves. §7.0.15 item 8 says
a stopped chain returns. It needs a later window with no free accredited candidate, so it is latent, but $\hat x$ sits exactly on Req by
construction, within the solver tolerance (deficits ≤ 1e-6 MW, which solve). *Fix:* keep `tol_q` for the health row's scale but stop the window when the deficit exceeds the
LP's own feasibility, primal tolerance / $k_P$ = 1e-9 / 1e-3 = 1e-6 MW (matches the probe); state that threshold in §7.0.11 item 6. Test: deficit 5e-4 MW returns with `my.window_feasible` = `fail`.

**F8-11-A-2 — code MISMATCH.** Top-level `periods_meta.json` under `my.ts: per_year` + `myopic`/`rolling` holds only the last window's years
(`run.py:144` passes the last window's case). The CSV `ts` tables are right (`chain.py:270` uses the whole case). *Fix:* pass the
chain's case to `ts.meta_json` at the top level. Also in stopped chains.

**F8-11-A-3 — code MISMATCH (non-canonical field).** Top-level `run.json` `stage_s.solve` is the last window's solve time, not the sum of the
windows: `chain_io._stages` sums it, but `run._stage_s` takes `solve` from the last `Solution`. RTS rolling 2: 3.41 s written, windows sum
8.42 s. `presolve` and `crossover` have the same source, and the spec does not say what they mean for a chain. The performance numbers in
DECISIONS 136 use `solve_time_s` or `windows[]`, which are right.

**F8-11-A-4 — spec GAP, worth closing before the gate review.** The PF and evaluation LPs are audited, but their result reaches neither the
chain's `health.csv`, nor `run.json` `health`/`valid`, nor the CLI exit code. With a failing row injected into both reports, the chain said
`pass`, `valid` true. Regret and g2 rest on these two LPs. The C8-1 judge does not read the health of `windows/pf` or `windows/eval` either
(J9 covers PF through the separate `perfect` run; nothing covers `eval`). *Fix:* add to §7.0.11 item 8 one row, e.g. `my.regret_runs` =
number of failing rows in the PF and evaluation reports (`skipped` under `my.regret: off`), and include both in `valid`; add the two
folders to the judge's levels. Re-reading the C8-1 artifacts should confirm there is no failing row; I did not have them.

**F8-11-A-5 — spec GAP (definition).** `stranded_usd` $=\max(0,-\text{net})\hat x$ is applied to `xP` and `xE` separately. The duration duals only move
value between the two columns, so for one storage unit the clipping can count a loss on energy and drop the gain on power. GenX
growth case, battery fixed at 2 h, vintage 2031: power net +36,469 $/MW, energy net −29,304 $/MWh, so the unit loses 22,139 $/MW =
**1.85 M\$**, but the file reports **4.90 M\$**. *Fix:* net a storage vintage over P and E before the max (report it on the `xP` row, `xE` blank), at least
when $\underline\delta=\overline\delta$. No storage was built in the four C8-1 chains, so no evidence number moves.

**F8-11-A-6 — GAP (low).** `worst_rows` (and `_worst` over years in `audit.py:63`) ranks `skipped` equal to `pass`. If one window lacks a valid
basis, its `skipped: no basis` rows vanish behind another window's `pass`. The fingerprint is still marked `-INVALID`, which limits the
damage. *Fix:* rank fail > warn > skipped > pass and say so in §7.0.15 item 4e.

**F8-11-A-7 — GAP (low).** Under `my.eoh: perpetuity` the last span is infinite, so `regret.csv` has `inf` in `z_*_undisc_usd`, a blank regret for the
last year, and a finite `total` that silently sums only the earlier years (T8b, $\rho=5\,\%$: total 4.0 M\$ undiscounted against 118.0 M\$ PV).
*Fix:* leave the `total` of `regret_undisc_usd` blank and say in data-schema §5 that undiscounted totals do not exist under `perpetuity`.

**F8-11-A-8 — spec wording (three lines).** (a) §7.0.11 item 9 says the chain `objective`/`pv_cost_by_year` total is $Z^{chain}$; the code writes
$Z^{chain}+\sum\omega_kZ^0$, the Gate 7 convention, as does `z_total_usd_yr` (`z_chain_usd` is without it). (b) `windows/pf/run.json` `fingerprint`
equals the chain's `input_fingerprint`, not the PF fingerprint of §7.0.15 item 6: say so or write $h(\cdot,\texttt{"pf"})$. (c) top-level
`conditioning.json` is the worst window's; the spec does not say.

**F8-11-A-9 — test GAPs (code checked right by my own runs).** No committed test covers: foresight with `perpetuity` (11-2c); foresight with
`per_year` (would have caught A-2); a chain with storage, incl. the `st_dur` term of the stranded rent; $\rho>0$ with $\Delta>1$ against closed-form
chain numbers (T7b, T7c run health checks only); the fingerprint encoding of 15-6; the fail side of g1 (iv), g2 and g3; `stage_s` of a chain.

**F8-11-A-10 — evidence wording.** DECISIONS 136 quotes "stranded value of the 2025 vintage 2.3–5.5 %" without the share that is
`non-unique`, which §7.0.15 item 9 requires. The judge table lists only the count of such rows; in the PRM myopic run, 4 rows of the 2025
vintage (3 gas CC, 1 wind) are flagged. In my reduced RTS run (4 periods, PRM on) 843 of 868 M\$ was non-unique. The numbers stay; quote
them as "of which non-unique: …".

**Open, G8-4f (not new):** F8-2a-1, F8-2a-2, F8-2a-3 and the `status = fixed` label. The HEAD behaviour is in rows 15-3 and 15-8.

### 3. Checks run
Scripts are in `/tmp/claude-0/-home-claude-capex-model/34010c45-2ee3-5f56-899f-fa69fecd852a/scratchpad/tf/`. `chk.py` recomputes from the CSV files and the spec text only and imports nothing from `capex`.
1. `PYTHONPATH=src python -m pytest -q tests/test_g8_3_foresight.py`: **134 passed, 0 failed** (100 s).
2. **Chain recompute** on 8 chains: T7f, T8b, T8f and T7b (rolling 2) toys, `rts_gmlc_x_my_prm` at 4 periods (myopic, rolling 2), GenX growth
   myopic at 4 periods (battery 1–10 h and fixed 2 h). Column sets and $\hat x$ exact; $c^{(j)}$, $c^{case}$, $Z^{chain}$, chain terms, table totals
   rel ≤ 4.2e-16; leg (iv) ≤ 2.8e-16; no health row failed. RTS regret: 286.2 M\$ myopic, 1.8 M\$ rolling 2 (reduced case, not evidence).
3. **Ablation identity**, LP built, not solved: SHA-256 over matrix, costs, bounds and block labels. `rts_gmlc_x_my` `e8b27f3c5eff38f0`
   and `_my_prm` `a6b4b083ff2a3722`, each the same for the committed F-0.8 case, F-0.9 without the key, and F-0.9 `perfect`.
4. **`perpetuity`**: T7b myopic and rolling 2, T8b myopic at $\rho=5\,\%$: health all pass; chain = evaluation LP; found A-7.
5. **Storage stranded rent** with binding duration duals (2 h battery): own $R^{eff}$ from `duals_raw.csv` = file, rel 0.0; found A-5.
6. **Fail side** of g1 (iv), g2, g3 by edited totals and hashes: trips just above 1e-7, passes just below.
7. **Fault probes:** near-tolerance deficits (A-1), injected PF/evaluation failure (A-4), a `skipped` window (A-6), a chain stopped after two
   windows (G8-4f rows), T8f myopic (A-2).

Not done: 16-period RTS chains (relied on C8-1 run 51685381910); `my.regret: off` at scale; a solved T8c on `rts_gmlc_x_my` (LP identity only).

## G8-11 trace, block B: `my.ts = per_year` and `load_hourly_by_year` (F-0.9 §7.0.12, §7.0.15 items 11-14)

Formulation lead, read-only, branch `gate-8` at `8e64920`. Spec: `docs/formulation.md` §0 A1-A10 (F-0.9 table), §7.0.12, §7.0.15 items 11-14,
§7.1 where referenced, §8 hook 18, §10 T8e/T8f; `docs/data-schema.md` §3.8, §5, §6 rule 14; `docs/gates/gate-8.md` §3; DECISIONS 125, 131, 133, 135.
`my.eoh` is not traced here. Paths are under `src/capex/`. `g8_5` = `tests/test_g8_5_per_year_perpetuity.py`.
"chk n" = my independent check in §3.

**Bottom line.** 54 clauses: 45 MATCH, 4 MISMATCH, 5 GAP. The LP built under `per_year` and under the hourly table is the spec's LP: no formulation or LP mismatch, no evidence
number moves. The four mismatches sit at the edges: one unbuilt scoreboard reader, one validation that fires after the solve instead of at load, one
"worst year" label, and one bit-exactness claim the CSV loader does not honour. The main weakness is coverage, not code: four seeded faults in the
per-year transform pass all 60 judging tests, and three of them also pass every health check (F8-11-B-1, B-2).

### 1. Trace table
| Spec clause | Code (file:lines) | Test(s) | Result | Evidence |
|---|---|---|---|---|
| A1 `my.ts` default `shared`; `per_year` needs `ts.mode = clustered`; hourly table has no key (listed = on); F-0.9 only | multiyear/config.py:15, 53-59, 105-107, 112-123 | g8_5 `test_loader_rejects_…` (12 faults), `test_explicit_shared_…` | MATCH | `DataError` for each fault; an F-0.8 case with explicit `shared` loads |
| A2 `load_hourly_by_year.csv` optional, replaces `load_by_year`; `per_year` reads `existing_by_year` for features | data.py:40, 68-69; multiyear/data.py:125-146; multiyear/periods.py:14-28 | g8_5 loader tests; `test_both_load_tables_error_…` | MATCH | chk 3: fleet is the year's |
| A3 no new variable family; LP shape as `shared` | multiyear/lp.py:98-104, 121-142 | g8_5 T8e tests | MATCH | chk 3: identical row blocks, offsets and ids in every year, also with `storage.inter_period: all` |
| A4 no new rows; `st_link` uses the year's `block_map` | storage_link.py:32-40 via multiyear/data.py:248-249 | none with linked storage | MATCH | chk 3, 6: linked storage, year 2 map differs, all storage checks pass; mutant e (year-1 map) fails `ts.assignment` |
| A5 objective weight ω_k w_{y_k,p}, product formed first | multiyear/lp.py:131-132 | g8_5 `test_t8f_per_year_objective_…` | MATCH | chk 3: `use` coefficient / (ω_k w_{y,p} VOLL) within 1.2e-14 |
| A6 prices and rents with w_{y,p}: π = S·y/(ω_k w_{y,p}), R_{r,y} = Σ w_{y,p} Σ A μ | multiyear/audit.py:38-52; audit/duals.py:36, 51; audit/economics.py:18-52; audit/solved.py:88-99 | g8_5 `test_t8f_per_year_rents_and_prices_…` | MATCH | both screening identities hold per year; `year_view` uses the year's `Case`, so every audit reads w_{y,p} |
| A7 `my.ts_year`; `ts.*` and `my.weights` per year | multiyear/audit.py:107-114; multiyear/ts_audit.py; multiyear/health.py:28-38 | g8_5 `test_t8f_per_year_health_…` | MATCH | detail in the §7.0.12 item 5 rows |
| A8 no new hourly class; `UNEXPLAINED` = 0 per year | multiyear/audit.py:146-151 | g8_5 health test | MATCH | T8f and chk 6: pass |
| A9 hook 18 outputs; M33, M34 | ts/outputs.py:20-39; tests patch `_clustered`, `factors` | g8_5 `test_m33_…`, `test_m34_…` | MATCH | both have vacuity guards |
| A10 `shared`/absent without the table = F-0.8; `per_year` on identical data = `shared` | data.py:774-781, 806-807; multiyear/data.py:268-275 | g8_5 `test_f09_declared_…`, T8e tests | MATCH | chk 1 (7 cases), chk 6 |
| §7.0.12 intro: transform once per year, before any LP, no new LP family | data.py:806; multiyear/periods.py:31-41 | g8_5 T8f | MATCH | |
| item 1 load: λ_{z,y} D, or the table's value | multiyear/periods.py:18-22 | g8_5 T8f (table); λ ≠ 1 under `per_year`: none | MATCH | chk 5: λ path = table path under `per_year` |
| item 1 availability as the case; fuel γ_{f,y} φ | multiyear/periods.py:23-26 | none with γ ≠ 1 under `per_year` | MATCH | chk 6: γ = 1.3, `ts.data_copy` passes; the audit applies γ itself (ts_audit.py:43-45) |
| item 1 exogenous fleet K0_{r,y}, P0_{r,y} in net load, κ_r, `min_margin`, default hub | multiyear/periods.py:27; ts/source.py:141-155 | **none** (T8f has no VRE, all K0 = 0) | GAP (untested) | code correct (chk 3, VRE ×1.0/1.6/2.7/4.1); mutant a passes 60/60 tests: **B-1** |
| item 1 "candidate builds never enter the features" | ts/source.py:131-138 (κ_r = 1 fallback) | – | GAP (wording) | §7.1.2 gives candidates κ_r = 1 where the zone-group has no existing capacity, so their *availability* does enter: **B-7** |
| item 2 §7.1.2-§7.1.6 and §7.1.3a per year with the case's `ts.*`; `events` are weather-year dates | multiyear/periods.py:36-38; ts/aggregate.py:151-191 | g8_5 `test_t8f_periods_by_year_rows_equal_each_single_year_…` | MATCH | chk 3: each year = a stand-alone single-year transform (D, w, periods, `block_map` equal bit for bit) |
| item 2 \|P_y\| = `ts.n_periods` every year; ids `p001…` in block order | ts/aggregate.py:158; ts/plan.py:55-79 | g8_5 T8f, T8e collapse | MATCH | chk 3 |
| item 2 `ts.too_many_forced` and other §7.1 load errors name the year | multiyear/periods.py:39-40 | none | MATCH | chk 7: "my.ts = per_year, model year 2025: ts.too_many_forced: …" |
| item 3 hourly coefficients, RHS, A, D, φ of the year | multiyear/data.py:234-249, 278-285; multiyear/lp.py:123-134 | g8_5 T8f, `test_reference_lp_reproduces_t8f_per_year` (scipy LP) | MATCH | chk 3: demand in the LP = year demand within 1e-12 MW |
| item 3 linked storage year-cyclic on rep_y; no inter-year state | storage_link.py:32-40; multiyear/audit.py:74-94 | none with linked storage and per-year maps | MATCH | chk 6: `storage.no_interyear` passes |
| item 3 price sample, PDC, chronological reconstruction per year with the year's weights and map (§7.1.10 C8) | scoreboard/sample.py:71-81 | none | **MISMATCH (not built)** | `read_sample` on a `per_year` run raises `FileNotFoundError: periods.csv`; it has no `year` handling. Known call F8-6-9: **B-3** |
| item 3 transform done once for all years before window 1 (foresight) | data.py:806 (at load); multiyear/chain.py:265-273 | none for `per_year` × `myopic`/`rolling` | MATCH | chk 7: Z = 71,232,000 all three modes; window files hold the window's years, top level holds all |
| item 4 table on when listed; `multi` and F-0.9 only; exactly one of the two load tables | multiyear/config.py:112-123 | g8_5 loader faults | MATCH | |
| item 4 every zone × year × source period × t, incl. the remainder; missing row = `DataError` | multiyear/data.py:125-130; ts/source.py:58-71 | g8_5 missing hour, missing year; remainder: none | MATCH | chk 7: duplicate, negative and extra-year rows also rejected; chk 6: 365-day year |
| item 4 `load.csv` stays required | data.py:798-815 | none | **MISMATCH (latent)** | with `per_year` + table, a `load.csv` with a missing or negative hour loads and solves, then the audit raises `DataError`; `shared` rejects it at load: **B-4** |
| item 4 `per_year`: the table is the item-1 load | multiyear/periods.py:18-19 | g8_5 T8f | MATCH | |
| item 4 `shared`: shared blocks sample the year's hours, own s_{z,y} = (T-F)/C, forced unscaled, snap and C = 0 rules, 1 if rescale off or `full_blocks` | multiyear/data.py:252-265; ts/profiles.py:33-52, 82-93 | g8_5 `test_t8f_shared_misses_the_moved_peak` | MATCH | s_{2026} = 871800/871200; Z = 68,206,330.58 |
| item 4 absent: λ_{z,y} D_{z,p,t} on the rescaled case periods | multiyear/data.py:271-272 | g8_5 `test_f09_declared_…` | MATCH | chk 1 |
| item 4 `ra_requirement.peak_mw` stays its own input | multiyear/prm.py | – (data rule) | MATCH | no code reads the table for `peak_mw`; no committed case combines `ra.prm` with the table |
| item 5 `ts.weights`, `ts.assignment`, `ts.data_copy`, `ts.shoulder`, `ts.fit` against each year's data under `per_year` | multiyear/ts_audit.py:39-55; audit/ts.py:191-197 | g8_5 health test | MATCH | year data rebuilt from case tables, not from `multiyear.periods` |
| item 5 strength of `ts.data_copy` under `per_year` | audit/ts.py:68-82 | – | GAP (check too weak) | uses the run's own s_q (allowed by §8.13). `shared` recomputes s_{z,y}; `per_year` does not. Mutant c passes everything: **B-2** |
| item 5 `ts.data_copy` under `shared` + table: year's table and s_{z,y} | multiyear/ts_audit.py:63-100 | g8_5 `test_m34_…` | MATCH | own factor code |
| item 5 `ts.fit`, `ts.shoulder` "per year" under `shared` | multiyear/ts_audit.py:87-100; ts/outputs.py:34-38 | none | GAP (spec silent) | they judge `load.csv` and the resources.csv fleet only. On `rts_gmlc_x_my_shift_1z` `ts_fit.csv` says `peak_err` 0.0; the 2040 error is -5.1 %: **B-5** |
| item 5 one row per `check_id` = worst year | multiyear/audit.py:63-71 | g8_5 "not duplicated" | **MISMATCH (minor)** | `ts.shoulder_short` has value k_eff (small = bad); `_worst` takes the largest: k_eff 3 and 1 reports 3: **B-6** |
| item 5 `my.weights` with w_{y,p} | multiyear/health.py:28-38 | g8_5 health test | MATCH | |
| item 5 `my.ts_year`: own load and net load, arg-max blocks, greedy shoulder list, Σw = D_y/3; hard; only under `per_year` | multiyear/ts_audit.py:103-150; audit/ts.py:135-149 | g8_5 `test_m33_…`, shared-absent assert | MATCH | uses `_audit_select`; chk 4: mutant a fails 2030-2040 |
| item 5 which per-year selections are judged | same | – | GAP (spec) | `min_renewable`, `max_fuel_price`, `min_margin`, event blocks and the clustering are judged by no check; mutants b, d pass: **B-2** |
| item 6 `periods_by_year.csv` replaces `periods.csv`; `year` key on the other `ts` files; `by_year` meta | ts/outputs.py:14-48 | g8_5 columns/rows, `…fit_and_meta_carry_the_year` | MATCH | |
| item 6 `shared` + table: only `ts_rescale.csv` gains `year` | ts/outputs.py:34-38 | g8_5 `test_t8f_shared_outputs_…` | MATCH | see B-5 for what this hides |
| item 6 fingerprint: SHA-256 of `periods_by_year.csv` and the per-year `block_map` | ts/outputs.py:51-62 | g8_5 `test_fingerprint_carries_…` | MATCH | hash = file bytes |
| item 7 M33 | – | g8_5 `test_m33_…` | MATCH | fails `my.ts_year` and the period assertion |
| item 7 M34 | – | g8_5 `test_m34_…` | MATCH | fails `ts.data_copy`; Z = 68,184,000 |
| item 8 identity and versioning | multiyear/config.py:15, 57-59 | g8_5 T8e, version faults | MATCH | chk 1, 6 |
| item 9 accuracy flags | – | – | MATCH | flags only; the full-chronology reference is C8-2 (run separately) |
| §7.0.15 item 11 M33 judged on `my.ts_year` and the 2026 periods, not Z | – | g8_5 `test_m33_leaves_the_t8f_objective_unchanged_…` | MATCH | |
| §7.0.15 item 12 layouts: `year` first, sorted (`year`, `period_id`), no `periods.csv`, year-string meta keys | ts/outputs.py:14-48 | g8_5 layout tests | MATCH | |
| §7.0.15 item 13 hourly tables: Gate 7 header, `period` (`period_id` in `price_setter`), `year` last | multiyear/audit.py:117-131 | g8_5 reads either name; order not asserted | MATCH | chk 7: `shared` and `per_year` headers equal, `year` last in all five files written |
| §7.0.15 item 14(a) power-of-two λ: table LP = scalar LP bit for bit | multiyear/data.py:252-275; ts/profiles.py:82-93 | g8_5 `…is_the_scalar_lp_clustered` | MATCH | chk 5: λ = 1, 2, 4, 0.5 on `rts_gmlc_x_my_shift_1z`, `shared` and `per_year` |
| §7.0.15 item 14(b) no load rescale: identical for any λ if the table holds shortest round-trip decimals | data.py:322 (`pd.read_csv` default parser) | g8_5 `…unclustered` (λ·D has few digits) | **MISMATCH** | chk 5: λ = 1.07/1.17/1.31, rescale off: LPs differ, 2,917 cells one ulp off; identical with a round-trip parser: **B-8** |
| §7.0.15 item 14, otherwise RHS rel ≤ 1e-12 | as above | none | MATCH | chk 5: 6.5e-16 (`shared`), 4.3e-16 (`per_year`) |
| data-schema §3.8, §5, §6 rule 14 | data.py:38-42; multiyear/config.py:112-123 | g8_5 loader and layout tests | MATCH | |
| gate-8.md §3 (switch, F8-0-4, outputs, `ts.shoulder` per year) | as above | as above | MATCH | |
| T8e per-year identity | – | g8_5 toy (solved), `rts_gmlc_x_my_collapse` (LP) | MATCH | LP byte-identical; Z bit-identical on the toy. The collapse LP is not solved in the fast tier, as item 14 says |
| T8f per-year weights | cases/T8f | g8_5 (own selection, scipy LP, product) | MATCH | per_year 71,232,000; shared 68,206,330.58; builds, weights, s_q as §10 |

### 2. Findings
None is a new feature. **None moves an evidence number.**

- **F8-11-B-1: test gap. Non-feature (verifier).** No test runs `per_year` with VRE or with K0_{r,y} that changes by year, though item 1 exists for
  that. T8f has one zone, no VRE, no fuel hub, no storage, and every s_q = 1. Mutant a (features built on the resources.csv fleet) passes all 60 tests.
  `my.ts_year` does catch it on a real case. Also untested: γ ≠ 1, λ ≠ 1, a 365-day (remainder) year, linked storage with per-year maps,
  `per_year` × `myopic`/`rolling`, and the year in §7.1 errors. All were correct in my checks. *Fix:* one toy, `T6_365day_ld` with two years
  (setup in check 6), covers all but λ ≠ 1, the foresight pair and the error text; add a mutation test for mutant a.
- **F8-11-B-2: spec gap (health check). Non-feature.** Three wrong per-year transforms pass every health check and every test:
  mutant b (`min_renewable` block taken from the first-year fleet), mutant c (s_q frozen at the first year: demand off by up to 113 MW, so annual
  energy is wrong), mutant d (clustering features frozen at the first year). M33 does not expose this because it moves the peak as well.
  *Fix, cheapest first:* (i) under `per_year`, `ts.data_copy` recomputes s_{q,y} with the audit's own factor (`_own_factor` exists and is
  used under `shared`); (ii) `my.ts_year` also tests `min_renewable`, `max_fuel_price` and `min_margin`; (iii) state that medoid choice is judged
  only through `ts_fit` and C8-2.
- **F8-11-B-3: code MISMATCH (not built), known as F8-6-9 (DECISIONS 133).** `scoreboard.read_sample` cannot read a `per_year` run; it stops with an
  error. The spec states the per-year sample as a present rule. *Fix:* reword item 3 to "built when the scoreboard first scores a multi-year run",
  or add a `year` argument that filters `zone_hourly`, `price_setter`, `periods_by_year` and `block_map`. No backcast effect: backcasts are
  single-year. Building it is small, but a feature.
- **F8-11-B-4: code MISMATCH (latent). Non-feature.** With `per_year` and the hourly table, nothing checks `load.csv` at load time. A missing or
  negative hour is found only by `my.ts_year`, after the solve, as an uncaught `DataError`; the solve is lost. *Fix:* densify `load.csv` once in
  `_per_year_periods` when the hourly table is listed. No committed case is affected.
- **F8-11-B-5: spec wording gap with an accuracy cost. Non-feature.** Under `shared`, `ts.fit` and `ts.shoulder` describe `load.csv` only. On
  `rts_gmlc_x_my_shift_1z` they report `peak_err` 0.0, while the shared periods miss the 2040 net-load peak by 5.1 % (11,576 vs 12,202 MW). That is
  the error `per_year` exists to fix, and a `shared` run does not show it. *Fix:* say in item 5 that under `shared` the two checks judge the case-level
  data; better, write `ts_fit.csv` per year under `shared` + table (report only, warn). **Flag for backcast accuracy:** do not read `ts.fit` = good
  in a `shared` multi-year run as evidence for later years.
- **F8-11-B-6: code MISMATCH, minor. Non-feature.** The `ts.shoulder_short` row reports the year with the *largest* k_eff, i.e. the least short one.
  Info row, never fails. *Fix:* reverse the order for this id.
- **F8-11-B-7: spec wording gap.** "Candidate builds never enter the features" (item 1) conflicts with §7.1.2, where a zone-group without existing
  capacity uses its candidates' availability with κ_r = 1. Code follows §7.1.2. Under `per_year` this can switch on mid-horizon when the last
  existing unit retires. *Fix:* "candidate **capacity** never enters; candidate availability enters only through the κ_r = 1 rule".
- **F8-11-B-8: spec claim not met by the loader (§7.0.15 item 14(b)).** pandas' default parser is not correctly rounded, so 17-digit decimals can load
  one ulp off. *Fix: wording* ("and every value survives the loader's parser, e.g. ≤ 15 significant digits"). I advise against changing the parser now:
  the period weight in 29 `periods.csv` files and some GenX and `rts_gmlc_x_my_collapse` cost cells would shift by one ulp, breaking golden LP
  hashes for no accuracy gain. No cell of the committed `load_hourly_by_year` tables is misread.

Suggested packaging under DECISIONS 90: one item for B-2(i), B-4, B-6 and the B-1 tests; one wording amendment for B-3, B-5, B-7, B-8 and B-2(ii)-(iii).

### 3. Checks run
Scripts are in `b/` next to this file; the repo was not changed.
1. **Ablation identity** (`e1.py`): SHA-256 over CSR matrix, c, row and column bounds for key absent, `my.ts: shared`, and key absent declared F-0.9.
   Identical on T7b, T7c, T7q, T8f, `rts_gmlc_x_my` (792,500 rows, `09386170b3ad`), `_my_prm` (`75b02001f1d2`), `_my_shift_1z` (`168eb28d7dd4`).
2. **Tests:** `test_g8_5_per_year_perpetuity.py` + `test_g8_7_shift_cases.py`: **60 passed** (26.8 s), 0 failed, 0 xfail.
   `test_g8_3_foresight.py`: 134 passed (82 s).
3. **Independent year data** (`e3.py`): `rts_gmlc_x_my_shift_1z`, `per_year`, VRE K0 ×1.0/1.6/2.7/4.1 by year. My arg-max load and net-load blocks equal the
   forced blocks in all years (net-load peak b70, b71, b5, b5). My year tables through a stand-alone transform give the same D, w, periods and
   `block_map` bit for bit. LP coefficients and RHS match. Repeated with `storage.inter_period: all` and `min_margin` on: same. `my.ts_year` passes.
4. **Seeded faults** (`e4.py`, `mutp.py`), health checks on a VRE case with a changing fleet, then the 60 tests:

   | Mutant | Health checks | 60 tests |
   |---|---|---|
   | a: features on the resources.csv fleet | `my.ts_year`, `ts.shoulder` fail | all pass |
   | b: `min_renewable` from first-year fleet | all pass | all pass |
   | c: s_q frozen at first year | all pass | all pass |
   | d: clustering features frozen at first year | all pass | all pass |
   | e: year-1 `block_map` in every year | `ts.assignment` fails (on T8f) | 3 fail |
5. **Hourly table = λ × `load.csv`** (`e5.py`, `e13.py`) on `rts_gmlc_x_my_shift_1z`: λ = 1, 2, 4, 0.5 gives identical hashes (`shared`, `per_year`,
   rescale off). λ = 1, 1.07, 1.17, 1.31: not identical, max rel 6.5e-16, costs equal. Rescale off becomes identical with a round-trip parser.
6. **365-day year** (`e12.py`): `T6_365day_ld` as two years (linked storage, remainder, n = 9, k = 1), eight solved runs. Identical data: `shared`, `per_year`,
   scalar and table all give one LP hash (`16e19c6f6f70`) and one Z (1,009,768,481.95). Different load, VRE fleet and fuel by year: 0 failed checks in
   all runs, Σw = 121.667 each year, the remainder maps to a different period in year 2.
7. **Edges** (`e6.py`): T8f under `perfect`/`myopic`/`rolling 2` all give Z = 71,232,000 with 0 failures; N = 1 gives 35,616,000; hourly headers equal
   across `my.ts`; duplicate, negative and extra-year rows are rejected; the year is named in `ts.too_many_forced`; malformed `load.csv` → B-4.
8. **`ts.fit` under `shared`** (`e10.py`): NL peak error 0, 0, 0, -5.1 % for 2025-2040 under `shared`; 0 in every year under `per_year`.

## G8-11 trace, block C: `my.eoh` (`truncate` | `perpetuity`, F8-0-5)

Code read at `gate-8` head `8e64920`, `FORMULATION_VERSION = F-0.9`. Spec: formulation §0 (Gate 8 block table, column 3), §7.0.1–§7.0.10,
§7.0.11 item 2, §7.0.15 item 6, §8 hook 18, §10 T8g / `T7c`-perpetuity; `gate-8.md` §4; DECISIONS 121, 122, 125, 131, 133, 135.
Paths are relative to `src/capex/`; `my/` = `multiyear/`. Test files: **g8_5** = `tests/test_g8_5_per_year_perpetuity.py`, **g8_3** =
`tests/test_g8_3_foresight.py`, **g7_3** = `tests/test_g7_3_multiyear.py`, **b8_4**, **b8_6** = `tests/builder/test_builder_g8_{4_foresight,6_per_year}.py`.
"Check n" = section 3.

**Bottom line.** The F-0.9 perpetuity LP, duals and health checks match the spec on every case tried, and F-0.8 cases (including `perpetuity`)
are byte-identical to the Gate 7 code. One code MISMATCH, in an output table only: the undiscounted regret total under
`perpetuity` with `myopic`/`rolling` is wrong (C-1). No finding moves an LP result or a recorded evidence number.

### 1. Trace table

| Spec clause | Code (file:lines) | Test(s) | Result | Evidence |
|---|---|---|---|---|
| A1 `my.eoh` in {`truncate`, `perpetuity`}, default `truncate`; valid only with `multi`; $\rho\le0$ → `DataError` | my/config.py:8, 89-93, 98-103 | g7_3 `test_loader_rejects…` (`perpetuity_rho_zero`) | MATCH | check 9: $\rho$ = 0, $\rho$ = -0.02, bad value and `single` + `my.eoh` all raise `DataError` naming the key |
| A1 the F-0.9 rule applies only to a case declaring F-0.9 | my/config.py:28, 108-109 | b8_4 `test_perpetuity_rule_follows_the_case_version`; g8_5 `test_a10_same_case_two_versions_differ_only_by_the_rule` | MATCH | only the cost of `x[peaker,2035]` differs in `T7c` |
| A2 no new input | my/data.py:288-308 | — | MATCH | no table read is conditional on `eoh` |
| A3 no new column; A4 no new row | my/lp.py:98-142 (no `eoh` branch) | g8_5 `test_a10_same_case_…` (same matrix, bounds) | MATCH | check 1: matrix equals the single-year matrix on 3 goldens |
| A5 $\text{PVA}=\text{DF}(v)(1+\rho)/\rho$ if alive at $y_N$ | econ.py:118-121; my/data.py:199-205, 227 | g8_5 T8g, T7c, T7b perpetuity tests | MATCH | checks 1, 2, 4: exact rational arithmetic, rel ≤ 1.6e-15 |
| A6 §7.0.6 duals with the new $c_{r,v}$; $\pi=S\,y/(\omega_kw_p)$ with infinite-span $\omega_N$ | my/audit.py:36-50; my/rents.py:33-48 | g8_5 T8g, T7b (via health) | MATCH | check 1: PV rent from the output price table equals $c_{r,v}$ to ≤ 2.5e-15 on interior builds |
| A7 `my.omega` (b) with the new closed form | my/health.py:41-53; my/recompute.py:38-48, 80-98 | g8_5 `test_m35_f08_rule_in_an_f09_case_fails_omega` | MATCH | independent of the builder: see the §7.0.7 rows |
| A7 `my.zero_profit` (d) with the new closed form | my/health.py:90-106; my/recompute.py:97 | g8_5 T7b, T7c, T8g (pass) | MATCH | check 8: (d) also fails under M35 |
| A8 no hourly class; `UNEXPLAINED` = 0 | no `eoh` branch in `audit/` | g8_5 `failing() == []` | MATCH | no fail or warn row in any run of checks 1–7 |
| A9 hook 18, M35 fails `my.omega` and T8g | mutation is a test seam on `econ.pv_factor` / the LP cost | g8_5 `test_m35_f08_rule…`, `test_m35_fails_t8g` | MATCH | check 8: fails `my.omega`, `my.zero_profit`, `my.decomposition`, `build.cost_recompute`, `build.reduced_cost`, `build.zero_profit_data` |
| A10 `truncate` = F-0.8 | my/data.py:192-193, 204-205 | g8_3 `test_a10_f09_perfect_equals_f08`, `test_a10_f08_explicit_defaults…` | MATCH | check 3: 8 of 8 toys, same LP hash and all CSVs, Gate 7 code vs current code vs F-0.9 case |
| A10 an F-0.8 case under `perpetuity` keeps the F-0.8 coefficients | my/data.py:202 (falls through to 204-205) | g8_5 `test_a10_f08_perpetuity_case_keeps_the_f08_coefficients` | MATCH | check 3: 8 of 8 toys, LP hash, $Z$ and all CSVs equal to the Gate 7 code |
| Ledger bookkeeping: `my.eoh` row | `reports/complexity-ledger.md` | — | pending G8-8B | not a finding: two `gate8-c82` Actions runs were in progress when I looked (51698463071, 51700294165; which parts they solve not checked). The runner stages the case F-0.9 (`scripts/g8/c82_run.py:46-47`), so the row will use the right rule |
| §7.0.2 $\omega_N=\text{DF}(y_N)(1+\rho)/\rho$, $T^{end}=\infty$, evaluated as `pv_factor(ρ,y_N,1,y_1)·(1+ρ)/ρ` | econ.py:121; my/data.py:194-196 | g8_5 T7c; b8_6 `test_pv_perpetuity_is_the_limit_of_pv_factor` | MATCH | same expression and order |
| §7.0.2 `my.tail_years` not used | my/data.py:190-195; my/recompute.py:43-47 (last entry overwritten) | none | MATCH | check 5: tail 1 and tail 40 give the same $Z$, bit for bit |
| §7.0.5 dead before $y_N$ → full $n_r$ annuities, `pv_factor(ρ,v,n_r,y_1)` | my/data.py:204-205 | g8_5 T7c (2025, 2030) | MATCH | check 4 with $n\ne L$, incl. annuities that run past $y_N$ ($n=30$, $L=20$) |
| §7.0.5 $\Omega_{r,v}$ unchanged, with infinite $\omega_N$; FOM term | my/data.py:228, 230 | g8_5 T7b, T7c `omega_life` (FOM 0 only) | MATCH | check 4 with FOM 10,000: rel ≤ 1.6e-15 |
| §7.0.5 `cfix_override` paid for ever, FOM 0 | my/data.py:223-227 | g8_5 T8g, T7c (all override) | MATCH | |
| §7.0.5 $N=1$: LP = single-year LP × $(1+\rho)/\rho$ | as above | g8_5 `test_t8g_perpetuity_n1_is_the_single_year_lp_times_21` | MATCH | check 1: every cost ratio 21 within 2.3e-16 |
| §7.0.5 last bullet and §7.0.10: "$N=1$, $\Delta_1=1$: $\omega_1=\text{PVA}=\Omega=1.0$ exactly … for any $\rho$" | — | — | **GAP (wording)** | true only under `truncate`; under `perpetuity` all three are 21 at 5 %: **C-3** |
| §7.0.5 F-0.8 `perpetuity` results "superseded and must not be quoted" | no code flag | — | **GAP (reports)** | unmarked in `reports/gate-7-evidence.md` and `gate-7-review.md`: **C-4** |
| §7.0.6 `cap_acc` identity $-S\,y^{acc}=\omega_yR_{r,y}$ | my/health.py:79-87 | g8_5 T7b | MATCH | passes in every $N\ge2$ run of checks 2–7 |
| §7.0.6 PV zero profit per vintage: interior =, at zero ≤ | my/health.py:98-105 | g8_5 T7b, T7c | MATCH | check 5: `T7b` 2025 at zero, rent 21.6 % below cost; 2030 and 2035 interior, 1.1e-15 |
| §7.0.6 with `ra.prm`: $\varepsilon\kappa$ in the rent, $\kappa_y=S\tilde y/\omega_y$ | my/prm.py:33-85 | none under `perpetuity` | MATCH | check 6: $\kappa$ = 62,500 both years, $Z$ = 669,012,500 = own value |
| §7.0.7 (b), (d): recompute from case data, never via `pv_factor` | my/recompute.py:11-15; audit/build_cert.py:88-91 (geometric form) | test_econ `test_build_cert_audit_does_not_import_econ` (only `build_cert.py`) | MATCH | own survival (`alive`), own PVA, own $\omega$; no `econ` import. Shares only the version list `F09_VERSIONS`, the vintage axis and the candidate mask with the builder |
| §7.0.14 item 7: closed-form discount factors of (b), (d) live in the allow-listed `audit/build_cert.py` | my/recompute.py:47, 96 write `(1+ρ)/ρ` outside it | test_econ static scan does not see it | **GAP (structure)** | value correct: **C-5** |
| §7.0.7 (e) decomposition sums to $Z$ | my/tables.py:77-106, 193-208 | g8_5 T7b, T7c, T8g | MATCH | `pv_usd` right; annuities allocated by calendar year, the last one via `pv_perpetuity` |
| §7.0.8 / data-schema `pv_cost_by_year.undiscounted_usd` ("sum over the span's calendar years") | my/tables.py:91, 99, 202 | none under `perpetuity` | **GAP (wording)** | writes `inf` for $y_N$ and `total`; schema does not say so: **C-2** |
| §7.0.8 `builds`, `capacity_by_year`, `rents`, `capacity` columns under the rule | my/tables.py:28-47, 82-101, 119-166 | g8_5 T7b, T7c (`pva`, `omega_life`, `c_pv_usd`) | MATCH | `cfix`, `fixed_cost`, `profit` read, not separately recomputed |
| §7.0.11 item 2c–d: windows $j<J^*$ `truncate`, window $J^*$ the case rule | my/foresight.py:86-107, 130 | b8_6 `test_annuity_pv_rules` (unit only) | MATCH | check 7: `t_end` 2029 / 2034 / `inf`, `my.chain` passes on 7 runs |
| §7.0.11 item 4 $Z^{chain}=Z^{eval}$, regret (PV) at the case coefficients under `perpetuity` | my/chain.py:52-71 | none under `perpetuity` | MATCH | check 7: `T7f` regret 118.0 M\$ PV = own value |
| §7.0.11 item 9 / data-schema `regret.csv`: `regret_undisc_usd` = eval − pf, plus `total` | my/chain.py:190, 192 | g8_3 `regret_undisc_usd` at $\rho=0$, `truncate` only | **MISMATCH** | $y_N$ is `inf − inf` = NaN and the total skips it: **C-1** |
| §7.0.15 item 6: fingerprint uses `repr(T_end)`, `inf` in window $J^*$ | my/foresight.py:99-100, 202-204 | none under `perpetuity` | MATCH | code read |
| §10 T8g: `T1` 857,304,000; `T7p_off` 578,025,000; `T5b_screen` = 21 × single | — | g8_5 T8g (3 goldens) | MATCH | check 1 |
| §10 `T7c` perpetuity: $x_v=100$, last vintage 773,530.6995, $Z$ = 677,880,000 | — | g8_5 `test_t7c_perpetuity_f09_closed_form` | MATCH | |
| §10 T7e (`truncate`) unchanged | my/data.py:204-205 | g7_3 `test_t7e_coefficients_rel_1e12` | MATCH | check 2: rel ≤ 1.7e-15 also when declared F-0.9 |
| gate-8 §4 T8g and `T7c` tolerances; default stays `truncate` | — | g8_5 | MATCH | |

Counts (table rows, excluding the pending ledger row): **31 MATCH, 1 MISMATCH, 4 GAP**. Finding C-6 is a separate test gap.

### 2. Findings

1. **F8-11-C-1 — code MISMATCH (low; output table only). Non-feature fix. Moves no evidence number.** `regret.csv` `regret_undisc_usd` under
   `perpetuity` with `myopic` or `rolling` (more than one window, `my.regret: on`). For $y_N$ both terms are `inf`, so the difference is NaN,
   and the `total` row sums the finite years only (`my/chain.py:190, 192`). On `T7f` ($\rho$ = 5 %, `perpetuity`, `myopic`) it
   reports **−2,000,000 \$** while the PV regret is **+118,000,000 \$**, so the sign is wrong too. No health check sees it. PV columns and
   `regret_rel` are right. Fix: leave the undiscounted regret of $y_N$ and of `total` blank when the last span is infinite (rule set
   with C-2), plus one verifier test. No recorded run combines `perpetuity` with a foresight mode.
2. **F8-11-C-2 — spec wording gap. Non-feature. Moves nothing.** An infinite last span has no finite undiscounted sum.
   `pv_cost_by_year.undiscounted_usd` is `inf` for $y_N$ (nonzero components) and `total`, and `regret.csv` `z_*_undisc_usd` follows. Data-schema
   §5 is silent. Suggested rule: `inf` in the level columns, blank in the undiscounted regret; only `pv_usd` is comparable across `my.eoh` values.
3. **F8-11-C-3 — spec wording gap. Non-feature. Moves nothing.** The $N=1$ identities in §7.0.5 (last bullet) and §7.0.10 need "under
   `truncate`"; under `perpetuity` the factor is $(1+\rho)/\rho$ (T8g).
4. **F8-11-C-4 — report gap. Non-feature. Changes labels, not numbers.** §7.0.5 says the Gate 7 F-0.8 `perpetuity` rows must not be quoted, but
   `reports/gate-7-evidence.md` (sensitivity text and tables, about lines 263–312: 31.3435 and 38.1324 bn\$, +299 / 178 MW battery) and
   `reports/gate-7-review.md:55` carry no note. `gate7-multiyear.yml:41, 45` (`my_perp`, `prm_perp`) still run the F-0.8 rule. A
   current F-0.8 `perpetuity` run passes health with no warning; only `run.json` `formulation_version` tells the two rules
   apart. Fix: one "superseded by F8-0-5" line in both reports. Optional: a warn row, which would change the F-0.8 `health.csv` and so
   needs an A10 exception.
5. **F8-11-C-5 — structure gap (nit). Non-feature. Moves nothing.** `my/recompute.py:47, 96` writes the factor $(1+\rho)/\rho$ outside
   `audit/build_cert.py`, against §7.0.14 item 7. Fix: a `pv_perpetuity_closed_form` in `build_cert.py`, or widen the wording of item 7.
6. **F8-11-C-6 — test gap. Non-feature. Moves nothing.** No committed test runs `perpetuity` with a foresight mode (this is why C-1 was
   missed), `ra.prm`, storage builds, FOM > 0, $n\ne L$, or a changed `my.tail_years`. All pass in checks 4–7 apart from C-1, so
   they can be added as regression tests with the C-1 fix.

**Accuracy flag (settled choice, not a finding).** The rule prices all service after a vintage's own life at that vintage's own annuity. At
$\rho$ = 7 % the share of the perpetual PVA beyond year $n$ is $(1.07)^{-n}$: 26 % for $n$ = 20, 13 % for $n$ = 30. If real candidate costs fall over
time, vintages before $y_N$ that are alive at $y_N$ are therefore charged too much relative to later ones, which delays builds. Read the
`my.eoh` ledger difference on `rts_gmlc_x_my` as end effect plus this bias. The default `truncate` is not affected.

### 3. Checks run

Scripts: `eoh/chk.py`, `eoh/ident.py`, `eoh/f.py` in this scratchpad. Expected coefficients come from my own `fractions.Fraction` arithmetic
(no `capex` formula and no test closed form). The staging helpers of g8_5 were reused to copy cases.

1. **T8g** ($\rho$ = 5 %, F-0.9). $Z/(21\,Z_{single})-1$: `T1` 0, `T7p_off` 0, `T5b_screen` −2.2e-16. PVA, $\Omega$, $c$ and $\omega$ equal the exact
   values. Constraint matrix identical. PV rent per vintage, recomputed from `zone_hourly.csv` prices, period weights and MC, equals $c$ within 2.5e-15 on
   all six interior builds (`T1` 2, `T7p_off` 1, `T5b_screen` 3). The unbuilt `T7p_off` peaker earns rent 0, below its cost.
2. **T7e.** F-0.9 `perpetuity`: 1,070,000.0000 / 733,478.5339 / 372,863.2935 (2025 is dead at 2045), rel ≤ 1.6e-15. F-0.8 `perpetuity`:
   1,070,000.0000 / 543,933.7426 / 276,508.3330. F-0.9 `truncate`: 1,070,000.0000 / 543,933.7426 / 183,318.5022, rel ≤ 1.7e-15.
3. **Versioning.** `T7b, c, d, e, g, h, i, q` × {`truncate`, `perpetuity`} ($\rho$ set to 5 % where 0), Gate 7 trace code `3bbdfb2` (from
   `git archive`) vs current code. F-0.8 case: 16 of 16 same LP hash (matrix, costs, bounds), same $Z$, all CSVs byte-identical. F-0.8 vs F-0.9
   declaration on current code: `truncate` 8 of 8 identical; `perpetuity` differs on 7 of 8, as intended (`T7h` has no candidate). Example `T7b`: 728,066,905 →
   741,339,247.
4. **FOM and $n\ne L$** (`T7e` with FOM 10,000, load 1.2 / 1.4 / 1.6, F-0.9 `perpetuity`; $(n,L)$ = (20,20), (20,30), (30,20), (15,10)):
   coefficients rel ≤ 1.6e-15, all 12 vintages interior with zero-profit gap ≤ 2.3e-15, health clean.
5. **`T7b` `perpetuity`**, tail 1 vs tail 40: $Z$ = 741,339,246.8071698 both times; zero profit as in the table.
6. **`T7q` + `ra.prm`** ($\rho$ = 5 %): $Z$ = 669,012,500 = 29,087,500 + 20 × 31,996,250; $\kappa$ = 62,500 in both years. **Storage** (`T5b_arb` restated,
   $N=1$): $Z$ = 21 × single within 2.2e-16, P 50 MW, E 1,620 MWh, gap ≤ 4.2e-16. Health clean.
7. **Foresight × `perpetuity`**: `T7b`, `T7c`, `T7q` × `myopic` / `rolling` 2, and `T7f` `myopic` (7 runs). No fail, warn or skipped row; PV regret 0 on the
   first six. `T7f`: $Z^{PF}$ = 134.28 M\$, $Z^{eval}$ = 252.28 M\$, regret 118.0 M\$, equal to the hand value ($126+26.28+100$ minus $8+26.28+100$).
   This run exposed C-1.
8. **M35** on `T7b`: six checks fail (listed in row A9).
9. **Loader**: four bad inputs, four `DataError`s.
10. **Committed tests**: `test_g8_5_per_year_perpetuity.py -k "perp or …"` selects the whole file, because the file name contains "perpetuity": **50 passed**
    (28 s). Perpetuity, A10, M35, T7e and closed-form subset of g8_5 + g7_3: **23 passed**, 154 deselected. g8_3 `-k "carry or explicit or identity"`: **15 passed**.
    `test_econ.py` + b8_4 + b8_6: **89 passed**. No failure.

Not run: RTS-GMLC under `perpetuity` (Actions, G8-8B), so nothing here covers `perpetuity` at that size.
