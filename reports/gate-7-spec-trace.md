# Gate 7 code-vs-spec trace: F-0.8 `my.*` (§7.0, amendments 1–2, 4) and `ra.prm` (§7.9, amendment 3)

Item G7-11 (formulation lead, Opus, 2026-12-24, scheduled burst, no subagent). Spec: `docs/formulation.md` F-0.8 (§0 Gate 7
contract rows A1–A10, §7.0.1–§7.0.12, §7.9.1–§7.9.6, §8 hooks 16–17, §10 T7; amendment 4 = §7.4a.7 $\varepsilon_\mu$),
`docs/gates/gate-7.md` (frozen, DECISIONS 102), DECISIONS 103–116. Code at `gate-7` head `3bbdfb2` (`FORMULATION_VERSION = F-0.8`);
this item changes no `src/capex/` file. Carried inputs: DECISIONS 109(3), 110(3), 113(6), 114(4), 115(3), 116(2); the D7-4 judge
results of run 51564821965 (read by the main session).

Checks I ran (scratchpad, nothing committed): (1) **candidate-$K^0$ toy**: `T7c` with `existing_by_year` peaker $K^0=50$ MW in every
year (sha256 repinned), solved; (2) **T7a LP identity at RTS scale**: `rts_gmlc_x` at (16, 4) built at F-0.7 and at F-0.8 with
`my.mode: single`, `ra.prm: off` — sha256 over CSR matrix, $c$, row and column bounds; (3) `scripts/g7_8_judge.py::q_lines` on the
committed `reports/gate5b-data/rts_gmlc_x.k4.q.txt`; (4) every `existing_by_year.csv` in `cases/` scanned for candidate rows with
$K^0>0$; (5) `tests/test_g7_{3_multiyear,4b_my_outputs,5_ra_prm,8f_loop_binding}.py`: **207 passed** (21.8 s).

**Bottom line.** Both blocks implement F-0.8 on every case the gate judges (§1, §2). One code finding: **F7-11-1** — under `multi`,
$N\ge2$, a candidate with nonzero $K^0_{r,y}$ is credited twice: in the cap_acc RHS (so in $K_{r,y}$) *and* in the RHS of every
hourly capacity row and of `prm[y]`. §7.0.3 writes `gen_max` as $g-AK_{r,y}\le0$, so this is a code MISMATCH. It is latent (no case
in the repo has such a row: check 4), but **silent**: on the toy the LP builds 0 MW instead of 50 MW per vintage, dispatches 100 MW on
a reported 50 MW, and every health row passes. It is a non-feature fix (DECISIONS 90). It moves no evidence number. Two wording gaps
are closed by **F-0.8 amendment 5** (§7.9.7, DECISIONS 117; wording only, no code or LP change). The five carried items are resolved
in §3. The D7-4 Q19/Q20 failures are gate-review findings (§4), not spec defects.

## 1. Trace table — `my.*` (§7.0)
| Spec clause | Code | Test(s) | Result | Evidence |
|---|---|---|---|---|
| A1 `my.mode` default `single`; sub-keys only with `multi`; F-0.8 only; allowlist | multiyear/config.py:39-62; data.py:73 | g7_3 `test_loader_rejects_with_dataerror_and_control_loads` | MATCH | `DataError` names the key |
| A2 four year tables, read and hashed only with `multi`; complete keys; `tech_life_yr` default $n$ | data.py:66, 310-311; multiyear/data.py:45-60, 81-88, 174-180 | g7_3 `test_toy_case_year_tables_are_complete`, loader test | MATCH | missing (key, year) → `DataError` |
| §7.0.2 `pv_factor` left-to-right from 0.0; $\omega_k$; perpetuity $\omega_N=\text{DF}(y_N)(1+\rho)/\rho$ | econ.py:110-115; multiyear/data.py:119-128 | g7_3 `test_pv_factor_direct`, `test_closed_forms_match_spec_numbers` | MATCH | `pv_factor(ρ,y1,1,y1)` = 1.0 exact |
| §7.0.3 vintage columns replace `x/xP/xE` in place; $0\le x_{r,v}\le X^{max}_{r,v}$ | multiyear/lp.py:18-22, 115-118 | g7_3 `test_toy_builds_by_vintage` | MATCH | |
| §7.0.3 survival $v\le y<v+L_r$ (start-of-span) | multiyear/data.py:151 | g7_3 `test_t7c_capacity_is_100_every_year`, M25 test | MATCH | |
| §7.0.3 `K/P/E` free, cost 0, appended last; `cap_acc`: $K-\sum s\,x=K^0$, $W=\omega_y$ | multiyear/lp.py:36-62, 105, 119-123 | g7_3 `test_t7b_t7g_rents_…`, `test_m26_…` | MATCH | |
| §7.0.3 hourly/H2 rows use $K_{r,y}$; RHS 0 for candidates; `st_dur` stays per vintage | multiyear/lp.py:74-88 (swap); model.py:392-395 (RHS $A K^0$) | none with candidate $K^0>0$ | **MISMATCH (latent)** | RHS keeps $AK^0_{r,y}$ of candidates: **F7-11-1** |
| §7.0.3 $N=1$ inline form, no `K`/`cap_acc` | multiyear/lp.py:79-80, 96-97, 119 | g7_3 `test_t7a_multi_n1_same_lp_and_bit_identical_z` | MATCH | |
| §7.0.4 per-year rows; demand $\lambda_{z,y}$, fuel $\gamma_{f,y}$, $K^0_{r,y}$; shared periods; no inter-year state | multiyear/data.py:157-171; lp.py:108-114 | g7_3 `test_t7h_prices_per_year`, `test_t7i_…` | MATCH | |
| §7.0.5 $c_{r,v}=a\,\text{PVA}+FOM\,\Omega$; PVA span $\min(n,T^{end}-v+1)$ (truncate) or $n$; override ⇒ FOM 0 | multiyear/data.py:143-154 | g7_3 `test_t7e_coefficients_rel_1e12` (2045 truncated 183,318.5022) | MATCH | |
| §7.0.5 hourly coefficients $(\omega_kw_p)\,MC$, product formed first; $Z^0$ constant | multiyear/lp.py:111-112; data.py:197 | g7_3 `test_toy_objective`, `test_decomposition_and_outputs_by_year` | MATCH | |
| A6 §7.0.6 $\pi=S\,y/(\omega w)$; `cap_acc` dual $=\omega_yR_{r,y}$; PV zero profit per vintage | multiyear/audit.py:36-50 (`year_view`); health.py:76-102 | g7_3 `test_t7g_checks_pass_scaled_and_unscaled` | MATCH | |
| A7 (a) `my.weights`, (b) `my.omega` (own closed form), (c) `my.capacity` (own survival), (d) `my.zero_profit` (no `pv_factor`), (e) `my.decomposition`, (f) `storage.no_interyear`, `my.omega_ratio` | multiyear/health.py:28-118; recompute.py (imports `build_cert.pv_closed_form`, not `econ`); audit.py:72-93 | g7_3 `test_toy_health_a_to_f_…`; g7_4b `test_omega_ratio_…`, `test_perturbed_build_cost_fails_my_zero_profit` | MATCH | (c) compares with the `K` column, so it cannot see the extra RHS credit of F7-11-1 |
| A8 no hourly class; §4 per year; `UNEXPLAINED` = 0 every year | multiyear/audit.py:53-58, 135-141 | evidence C7-1 item 1 | MATCH | |
| A9 outputs `builds`, `capacity_by_year`, `existing_by_year`, `pv_cost_by_year`, `year` keys; amdt 2 rents/capacity columns | multiyear/tables.py:27-190 | g7_4b (25 tests) | MATCH | |
| A9 M25 / M26 / M27 caught by (c) / (c) / (b)+(d) | tests monkeypatch survival, `cap_acc`, PVA | g7_3 `test_m25_…`, `test_m26_…`, `test_m27_…` | MATCH | |
| amdt 1 (`build_year` key, header-only fuel table, `model_year` = data year, `pv_rent_usd` per MW, one health row per id) | multiyear/data.py:57; audit.py:61-69 | g7_3, g7_4b | MATCH | |
| amdt 2 effective rent incl. `st_dur` duals; $X^{max}=0$ no condition; C5 worst year, C6 PV; build range per vintage | multiyear/rents.py:23-48; cert.py:57-80; health.py:93-95 | g7_4b `test_storage_*`, `test_build_range_*` | MATCH | |
| amdt 4 $\mathcal K_i$: AC line at limit with $\lvert\mu\rvert>10^{-7}$ | audit/loop.py:17; loopsetter.py:248 | `test_g7_8f_loop_binding.py` (6 of 11 failed pre-fix) | MATCH | X(12) re-run passes (DECISIONS 116(4)) |
| A10 `single` = F-0.7 (LP, fingerprint, outputs) on goldens and X-family at (16, 4) | model.py:420 (`case.my is None` → Gate 6 path) | g7_3 `test_t7a_single_is_byte_identical_…` (9 goldens); D7-7 control (presolve off, 6/6) | MATCH | **new:** `rts_gmlc_x` (16, 4) LP hash F-0.7 = F-0.8 `single` (198,102 × 198,764, nnz 571,411, `48cd1149…`) |
| A10 `multi`, $N=1$, $\Delta=1$: same matrix, $Z$ bit-identical | as above | g7_3 `test_t7a_multi_n1_…` ($\rho\in\{0,0.07\}$) | MATCH | |
| gate-7 §2 static check: `pv_factor` next to `annualize`, "no annuity math elsewhere" | econ.py; tests/test_econ.py:220 allow-list (`build_cert.py`, amdt 2 item 7) | test_econ | MATCH | |

## 2. Trace table — `ra.prm` (§7.9)
| Spec clause | Code | Test(s) | Result | Evidence |
|---|---|---|---|---|
| A1 `ra.prm` default off; F-0.8 only; YAML bool accepted | prm.py:26-34; data.py:73 | g7_5 `test_loader_rejects` | MATCH | |
| A2 `elcc.csv`, `ra_requirement.csv`, `elcc_class`; not read when off (amdt 3) | prm.py:37-67, 88-92; data.py:312 | g7_5 `test_off_with_elcc_class_column_is_t7p_off` | MATCH | |
| §7.9.1 fixed-duration candidate storage, else `DataError` | prm.py:93-97 | g7_5 `test_loader_rejects` | MATCH | |
| §7.9.1 existing storage class "from $E^0/P^0$ rounded down" | — (class read from `elcc_class`) | — | **GAP (wording)** | no code derives or checks it; RTS 3 h unit has no class ≤ 3 h → amdt 5 (1) |
| §7.9.2 single: $\sum\varepsilon x+\sum\varepsilon x^P\ge\text{Req}-\varepsilon K^0-\varepsilon P^0$ | model.py:157-158, 319-327, 402-404 | g7_5 `test_a_closed_form` (κ 62,500, Z 29,087,500) | MATCH | |
| §7.9.2 multi $N\ge2$: candidates via $K_{r,y}$/$P_{r,y}$; RHS credits existing-only resources | multiyear/lp.py:85-86 (swap); model.py:403 (all resources) | g7_5 `test_q_multiyear` (T7q) | **MISMATCH (latent)** | candidate $K^0$ counted twice: **F7-11-1** |
| A6 §7.9.3 $\kappa_y=S\tilde y/\omega_y$; stationarity / PV zero profit incl. $\varepsilon\kappa$ | audit/prm.py:64-70 (views divide by $\omega$); multiyear/prm.py:33-85 | g7_5 `test_q_multiyear` ($\kappa_y$ = 62,500 both years) | MATCH | |
| A7 `prm.precheck` (load, $K^0+\sum s X^{max}$) | prm.py:70-85 (year case `xmax` = alive vintages) | g7_5 `test_c_precheck_dataerror_…` (17 MW) | MATCH | |
| A7 `prm.recompute` from case data (own $\varepsilon$, Req); amdt 3 value form | audit/prm.py:29-37, 170-175; report.py:193-199 | g7_5 `test_mutation_caught_by_recompute` | MATCH | |
| A7 `prm.zero_profit` with κ = 0 where recomputed slack > tol (amdt 3) | audit/prm.py:177-195; multiyear/prm.py:37 | g7_5 `test_m29_also_fails_zero_profit` | MATCH | |
| A8 no hourly class; header note; `capacity_price.csv` classes and order, $tol_\kappa$, `CLASS:DEGENERATE`, `id@vintage` | audit/prm.py:126-168; report.py:240-241 | g7_5 `test_a_…`, `test_b_degenerate_price`, `test_inert_equals_off` | MATCH | |
| A9 `capacity_price.csv`, `capacity_mix.csv`, rents `ucap_mw`/`cap_rev`; M28, M29 | run.py:120-121; audit/prm.py:40-86 | g7_5 `test_mutation_caught_by_recompute[M28/M29]` | MATCH | |
| A10 off = F-0.7 goldens (either `my.mode`); inert test | model.py:157, 338, 402 (all under `case.prm is not None`) | g7_5 `test_off_product`, `test_inert_equals_off`; D7-7 control | MATCH | LP hash check above includes `ra.prm: off` |

## 3. Carried items
| # | Item (source) | Resolution |
|---|---|---|
| 1 | Double credit of a candidate's $K^0$ under `multi` (DECISIONS 109(3), §7.9.6 open) | **Real (latent) defect, F7-11-1.** Mechanism: the year case keeps `gen.k0 = K0_{r,y}` for candidates, so `gen_max`/`st_pwr`/`st_emax` RHS $=AK^0$ and `prm` RHS subtracts $\varepsilon K^0$; after the swap the LHS uses $K_{r,y}=K^0+\sum s\,x$. Toy: `T7c` (100 MW flat, peaker $a$ 60,000, $n=L=5$) with candidate $K^0=50$ every year → LP builds $x_v=0$ (right answer 50), `capacity_by_year` total 50 MW, $Z_{var}$ = 100 MW × 8,760 h × 30 each year, **every health row pass**. Single-year forbids it (data.py:511 "candidate needs k0=0"); `existing_by_year` has no such rule. No repo case has a candidate row with $K^0>0$ (all `cases/*/existing_by_year.csv` scanned), so no Gate 7 number moves. **Fix item G7-11-fix1 (one session, DECISIONS 90):** builder adds the loader rule (candidate rows of `existing_by_year` need `k0_mw = 0` and `e0_mwh` 0/blank, `DataError` naming resource and year) and the spec line in §7.0.8 / §7.9.6 in the same commit; verifier [Sonnet] writes, from the spec only, the toy above as a load-error test plus an $N=1$ and a storage variant. Spec reading of §7.0.3 ("RHS 0") is also possible but is a feature (expansion of an existing plant), so the rule is the minimal fix |
| 2 | `revenue_identity` / C5 4.2e-6 with presolve off on `_nodal` X(12) (DECISIONS 113(6)) | **Tolerance, not a model error.** C5 is complementary slackness of `gen_max` plus dispatch stationarity, recomputed from case MC and hourly $\pi$. The same LP with presolve on (the default) passes it, with $Z$ equal to rel 1.8e-13 and system MW equal; a code or spec error would show under both settings. 4.2e-6 is 4.2× the 1e-6 tolerance on the largest LP of the gate (423k rows, 70-min simplex), the size of residual that HiGHS's 1e-7 feasibility tolerances leave after unscaling. Accepted; no fix item. For the review: D7-1's "health unchanged" is not met to the letter on `_nodal` (fail → pass, an improvement); record it as explained |
| 3 | `q_lines` matches no Q3 row (DECISIONS 114(4)) | **Confirmed.** The regex `\s+(\w+)\s+…` needs leading whitespace, but `g5b6b_q.py` prints the tech in column 0; on the committed `rts_gmlc_x.k4.q.txt` it returns only Q2, Q15, Q16, Q17r, Q18. **No impact on the D7-7 verdict:** each Q3 row is a function of X(16) new MW by tech and X0 MW by tech. D7-7 compared the first at full precision (rel 1e-6), and the fresh X0 equals the stored X0 (evidence §D). So Q3 is covered implicitly, and the presolve-off control's 6/6 stands. Scripts-only fix (`^\s*(\w+)`), not a gate item |
| 4 | F7-0-2 banner only in `basis`/README, not `run_header` (DECISIONS 110(3)) | **No A-contract impact.** A2 needs provenance cells: every `existing_by_year` row of `rts_gmlc_x_my(_prm)` is `method = assumed` with basis "F7-0-2 BANNER: no age retirement…". The assumptions book prints the whole table (assumptions.py:88-89, untruncated), so gate-7 §2 "banner in the assumptions book" is met as table text, though not as a header line. Accepted. A `run_header` case-banner line is an optional reporting item, not this gate |
| 5 | Judge readings 115(3) and 116(2) | **Faithful.** Q3 as a point test: gate-6.md §Q3 "read as its build range *where C6-1 delivers one*", and none exists for `_lcstor` X0 (DECISIONS 89 precedent). Q19 per resource, no floor: gate-5b.md §7 row Q19 "storage per resource **without the 0.1% floor** … ≤ 10% each" (so a unit built in only one run fails). 116(2): IPM is the case's own solver setting (DECISIONS 111(2)). "warn = pass" is the Gate 1–6 convention (`my.omega_ratio` is "warn, never fail"). $b$ is fitted over the $N_y$ run, {1,2,4,6} as worded; {2,4,6} reported because $N_y=1$ is the inline form. "Time-out = FAIL" follows the "≤ 30 min" wording |

## 4. D7-4 results (run 51564821965 judge job; read by the main session) and recommendation
`_lcstor` full X0 solved with presolve on (2,268 s, 3.14 GiB, health pass). Results: Q3g, Q2, Q3, Q15, Q16, Q17r, Q18 **PASS**. **Q19
FAIL**: new `x_r1_battery_4h` / `x_r3_battery_4h` revenue rel 1.55 / 0.67 and energy 1,169 vs 458 and 359 vs 1,091 MWh, so the zone split
of battery MWh swaps between X(16) and X0. System battery_4h is 382 vs 387 MW (−1.3 %) and system energy 1,528 vs 1,549 MWh (−1.4 %).
**Q20 FAIL**: gas_ct $(R-C)/C=-0.214$. Fallback `_lcstor_1z`: Q20 −0.2135; Q19 fails only on existing `313_storage_1` cycles 0.12. D7-5
PASS; D7-6 peak RSS ≤ 3.14 GiB PASS.
- **Q19 is ill-posed per resource for candidates whose zone split is degenerate.** Identical battery candidates in zones the
  network does not congest can trade MWh at no cost. The system totals agree within 1.5 %, and the one-zone fallback has no new-battery fail. This
  is the same pattern as DECISIONS 110 (collapse) and 112(3) (D7-7). It is plausible, but not proven, without a build range on X0.
  The criterion is frozen, so **Q19 stays FAIL as worded**. Owner question: judge candidate storage by tech at system level (existing units
  per resource) from Gate 8 on. A cheap recompute of system revenue/cycles by tech from the stored artifacts (scripts only) would show
  whether the full case passes under that reading. The 1z existing-unit miss (0.12 vs 0.10) is genuine but not robust: the 1z case
  changes the network.
- **Q20 −0.21 is a real representation miss, not zone degeneracy.** It is the same on the full and the 1z case. The X(16) fleet run
  over the full year gives the peaker 79 % of $C^{fix}$, so the representative periods overstate scarcity when cheap storage shaves
  peaks. Regret stays small (Q16 passes). With `_x` alternate year at +0.20 (DECISIONS 114(3)), the ±15 % band is tight against
  scarcity-rent noise. This was not a documented "known lcstor issue" before this run: it is first measured here. Consequence by the
  frozen wording: D7-2 does **not** pass on all judged cases, so the DECISIONS 101(3) scarcity-revenue restriction stays. D7-4's
  storage-value restriction also stays: it needs D7-2 and Q19. Carry to Gate 8 (per-year periods / storage chronology).

## 5. Verdict summary
| Block | A1 | A2 | A3 | A4 | A5 | A6 | A7 | A8 | A9 | A10 |
|---|---|---|---|---|---|---|---|---|---|---|
| `my.*` | MATCH | MATCH | MATCH | **MISMATCH (latent, F7-11-1)** | MATCH | MATCH | MATCH (blind to F7-11-1) | MATCH | MATCH | MATCH |
| `ra.prm` | MATCH | GAP (wording, amdt 5 (1)) | MATCH (none) | **MISMATCH (latent, F7-11-1)** | MATCH (none) | MATCH | MATCH | MATCH | MATCH | MATCH |

## 6. Findings
| Id | Finding | Classification |
|---|---|---|
| F7-11-1 | Candidate $K^0_{r,y}>0$ under `multi` $N\ge2$ double-credited in hourly rows and `prm[y]`; silent (health passes) | **non-feature fix item G7-11-fix1** (DECISIONS 90): loader rule + verifier toy test; no evidence number moves |
| F7-11-2 | §7.9.1 storage-class rounding has no code and no sub-4 h class | **accepted, wording** — amendment 5 (1): class is upstream data; sub-4 h takes a case class flagged `assumed` |
| F7-11-3 | `my.capacity` (c) checks $K$ against $K^0+\sum s\,x$ but no check recomputes the hourly capacity rows' RHS from case data | **accepted** — closed by the F7-11-1 loader rule (amendment 5 (2) records it); a primal-row recompute is a later audit feature |
| F7-11-4 | `_nodal` X(12) presolve-off C5 4.2e-6 | **accepted** (solver tolerance, default passes) |
| F7-11-5 | `q_lines` Q3 regex | **accepted** (no verdict impact); scripts-only fix when convenient |
| F7-11-6 | F7-0-2 banner as table text, not header | **accepted** |
| F7-11-7 | `_lcstor` Q19 FAIL (degenerate zone split) | **owner question** (system-by-tech reading for candidates from Gate 8; criterion frozen now) |
| F7-11-8 | `_lcstor` Q20 FAIL −0.21 (and 1z −0.21) | **owner question / gate-review finding**: restriction 101(3) stays; carry to Gate 8 |

## 7. Recommendations for G7-12
1. Run G7-11-fix1 (≤ 1 session) before the review, or record it as a gate-review condition. It is the only code finding, and it is latent.
2. Judge A1–A10 MATCH for both blocks apart from F7-11-1; A10 is now also shown by an LP hash at RTS scale.
3. D7-4/D7-2: report Q19 and Q20 on `_lcstor` as FAIL as worded; keep both DECISIONS 101(3) restrictions; ask the owner about the
   Q19 system-by-tech reading and about carrying Q20 to Gate 8.
4. Close carried items 2–5 as accepted (§3); D7-7 stays the owner's presolve-off-control vs baseline-refresh choice (DECISIONS 112(3)).
5. Open from DECISIONS 107(4) (C6 meaning when an annuity ends mid-span) remains non-blocking; no case has it.
