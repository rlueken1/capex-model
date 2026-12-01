# Gate 5 — Representative periods + inter-period storage + renewables: exit criteria

Status: **APPROVED by the owner 2026-11-28 (live session, "Yes to all" to §12 questions 1–19; DECISIONS 63).** Drafted on
`prep` as P7 (revision 1, 2026-11-26) and P13 (revision 2, 2026-11-28); copied to `gate-5` unchanged apart from this line.
Criteria are frozen (docs/gates/README.md). Branch `gate-5` (created from `gate-4` on 2026-11-28, DECISIONS 62).
Spec: `docs/drafts/gate5-rep-periods-spec.md` (§7.1–§7.2, §8 additions) and `docs/drafts/architecture-spec.md` §A
(feature-block contract) and §C (weighted rep-period price duration curve, DECISIONS 45). The W-spec item (§10) copies
both into formulation.md as **F-0.5**. First gate under the scoreboard and complexity-review rules (README §3–4);
judged on RTS-GMLC (test ladder) until Gate 14.

What changed in revision 2: gate numbers follow DECISIONS 43 (reserves = Gate 9, UC = Gate 11, outages and PJM daily
gas = Gates 13–14); the weighted rep-period PDC becomes the primary price check (§4, DECISIONS 45, P11 §C); the
Gate 4 carry list (§7) and the markets forward notes (a)–(e) (§8) are folded in (DECISIONS 61(11)); full-year runs are
dispatch-only Actions jobs from the start (Gate 4 lesson, DECISIONS 61(6)); the sweep drops $n=122$ (equal to the
reference by T6a); owner questions 11–19 are new.

## 1. Scope
In: `capex.ts` aggregation (blocks, features, z-score, Ward + medoid, forced periods, weights, remainder, rescale, fit
report, `block_map`); daily fuel price $\phi_{f,p,t}$ data path (DECISIONS 29); `storage.inter_period` (`st_link*`,
`st_imax/imin`) under `transport` **and** `dcpf`; the weighted rep-period PDC, monthly means and daily spreads
(`capex.scoreboard`, `pdc.csv`, `daily_spread.csv`); feature-block contract §A in the spec; audit hook 12 and the new
health checks; reference runs §2; expansion variant `rts_gmlc_x` with wind/PV/battery/LDES candidates (the
"renewables" part); complexity-ledger rows for every `ts.*` / `storage.*` switch; the Gate 4 carry items (§7).
Out: k-means/k-medoids, iterative re-selection with the built fleet (spec risk R1), multi-year weather, outages in
features (`min_margin` stays off until Gate 14), reserves (Gate 9), UC (Gate 11), the must-run proxy (Gate 12a), `ra.prm`
(Gate 7; P11 §B and its O1–O3 stay open), PJM data, nodal full-year runs (R4-NF did not finish in 120 min).

## 2. Reference runs (RTS-GMLC 2020 zonal `rts_gmlc`, `transport`, $D=366$, $J=122$, no remainder)
| Id | Case | Config | Where | Role |
|---|---|---|---|---|
| R0 | `rts_gmlc` fixed fleet | `ts.mode=full_blocks`, `storage.inter_period=all` | Actions, dispatch | exact chronological full year: truth for §4 (fixed fleet) |
| R0c | same | `full_blocks`, `inter_period=off` | Actions, dispatch | = Gate 4 R4-F; regression (§5 "defaults unchanged") |
| C(n) | same | `clustered`, `n_periods=n`, defaults | Actions sweep; CI runs C(n*) only | candidate, $n\in\{4,8,12,16,24,32,48,61\}$ |
| X0 | `rts_gmlc_x` (expansion) | `full_blocks`, `inter_period=all` | Actions, dispatch | one-off full-chronology **capex** reference — owner question 4 (narrow exception to DECISIONS 3) |
| X(n) | `rts_gmlc_x` | `clustered`, `n_periods=n` | Actions sweep; CI runs X(n*) | candidate expansion runs |
| RS | `rts_gmlc_nodal` window p063–p067 | `dcpf`, `inter_period=all` | CI | linked storage under `dcpf`: health only (as R4-NS) |
| FY(n*) | `rts_gmlc_x` with X(n*) builds fixed | `full_blocks`, `inter_period=all` | Actions, dispatch | P11 §C6 period-selection check of the expansion result |

- $n=122$ is not run: clustered with $n_{periods}=J$ and forced off is the `full_blocks` LP (T6a), so C(122) ≡ R0, X(122) ≡ X0.
- Default `n_periods` = the smallest $n$ in the sweep for which every judged §4 criterion passes on both C and X; then
  fixed for later gates (owner question 8). If none passes, Gate 5 reports the best $n$ and the failing metrics; no
  tolerance edit.
- If X0 exceeds 60 min on Actions, thermal units are aggregated by (zone, tech, MC rounded to \$1/MWh) in **both** X0
  and X(n), and the evidence says so. Full-year jobs run on `workflow_dispatch` only, never on push (DECISIONS 61(6)).

## 3. Known-answer tests (verifier, from the spec; expected values computed independently, never via `capex` model code)
Toy family T5 (seasonal storage): one zone, $D_y=366$, 122 blocks, demand 100 MW all hours; VRE (`tech=wind`, $K^0=150$ MW)
MC 0 with availability 150 MW in type-A blocks and 50 MW in type-B blocks (zero cost, curtailable); gas 100 MW, MC 50;
storage existing $P^0=100$ MW, $\eta^c=\eta^d=1$, $\sigma=0$, VOM 0, `long_duration=true`; VOLL 10,000 (must not bind).
"blocked" = blocks 1–61 A, 62–122 B; "alt" = A, B alternating starting with A. Values below were reproduced by an
independent 8784-h chronological LP (`scipy.optimize.linprog(highs)`, 2026-11-26; the verifier re-derives them).
Tolerances: $Z$ rel $10^{-7}$, energy abs $10^{-3}$ MWh, $w$ exact.

| Case | Config | Must reproduce |
|---|---|---|
| T5a blocked, $E^0=109{,}800$ | linked (`all`), `full_blocks` | $Z=5{,}490{,}000$; gas 109,800 MWh; one cycle/yr; $R^E E^0$ = storage net revenue (revenue identity), $R^E=50$ \$/MWh-yr; $\pi=0$ in A hours, 50 in B hours with gas running |
| T5b blocked, $E^0=1{,}800$ | linked | $Z=10{,}890{,}000$; gas 217,800 MWh |
| T5c alt, $E^0=1{,}800$ | linked | $Z=5{,}490{,}000$; gas 109,800 MWh; $R^E=3{,}050$ (61 cycles × 50) — chronology matters (vs T5b) |
| T5d any of the above | `inter_period=off` | $Z=10{,}980{,}000$; gas 219,600 MWh (no transfer across periods) |
| T5e T5a–c | `clustered`, `n_periods=2`, forced off | partition = {A blocks}, {B blocks}; medoids = earliest block of each type; $w_A=w_B=61$; $Z$ identical to the `full_blocks` result (rel $10^{-9}$) |
| T5f T5a with $\sigma=10^{-4}$/h | linked | independent chronological $Z=6{,}017{,}174.77$; superposition is conservative: model $Z\ge$ that value and within 1% **[P]**; `storage.link_recompute` passes |
| T5g T5a on a 2-bus `dcpf` copy (storage at bus 2, line uncongested) | linked | same $Z$ and dispatch as T5a; `kvl.recompute`, `price_setter.loop_*` pass (linking adds no network term) |
| T6a identity | any case, `clustered`, `n_periods=J`, forced off | `block_map.csv` and all period data tables **byte-identical** to `full_blocks` (rescale snaps to 1); `periods.csv` identical except `rep_kind`/`cluster_size_blocks`; LP identical (same fingerprint apart from the `ts.*` config) |
| T6b remainder | synthetic 365-day case ($J=121$, $r_y=2$, $h_r=48$) | $\sum_pw_p=365/3$ (1e-9); remainder on the nearest **non-forced** period, its weight $+2/3$; `st_link` uses $h_r=48$ for $\bar J$; daily-spread day counts $\sum_{p,k}n_{p,k}=365$ (P11 §C4) |
| T6c Ward unit test | `ward_medoid(X=[[0],[1],[10],[11],[30]], k)` | $k=3$: {1,2},{3,4},{5}, medoids 1,3,5 (ties → earliest); $k=2$: {1,2,3,4},{5}, medoid 2 (tie 2 vs 3 → earliest); merge order (1,2) before (3,4) by tie-break; partition equals scipy `linkage(…,"ward")` on 20 random tie-free matrices |
| T6d forced | synthetic year with a unique load peak in block 40, net-load peak in 77, VRE drought in 95, 3-day gas spike in 12 (daily-gas fixture) | forced = {12, 40, 77, 95} with reasons; each $w=1$, not rescaled, excluded from clustering; coinciding peaks → one forced period with joined reasons; `n_periods ≤ n_F` → error `ts.too_many_forced` |
| T6e rescale | synthetic case, `rescale` on/off | weighted annual load energy and time-weighted fuel mean equal actual (rel 1e-12) when on; $s_q$ matches a hand formula; clipping residual reported when $A$ hits 1 |
| T6f fuel mapping | daily-gas fixture | $\phi_{f,p,t}$ equals the representative block's day $\lceil t/24\rceil$ price × $s_f$; constant-price series is dropped from features (`ts.feature_dropped`) and `max_fuel_price` is skipped |
| T6g determinism | C(16) run twice, and with rows of the source tables shuffled on disk | byte-identical `periods.csv`, `block_map.csv`, objective bit-identical |
| T6h PDC function | hand-built weighted sample (3 periods, $w=\{1,5,116\}$) vs a hand series | $W_1$ exact by step-function merge equals a hand value (1e-12); quantiles left-continuous; trimmed $W_1^{[0,0.95]}$; lo/hi envelopes and `degenerate_midpoint` set when an interval hour is included (P11 §C2) |
| T6i calendar mapping | synthetic 2-cluster year, weekday-shaped medoid representing weekend blocks | monthly on/off-peak means from the reconstruction equal a hand value; `onpeak_mismatch_share` equals the hand count (P11 §C3) |

## 4. RTS-GMLC full year vs clustered (criteria; [P] = proposed)
Metrics compare C(n) with R0 (fixed fleet) and X(n) with X0 (expansion). Prices at capacity are non-unique until Gate 9
(DECISIONS 23, 45): degenerate hours use the midpoint and carry `degenerate_midpoint`; upper-tail metrics are
`baseline` (reported) until Gate 9. Price metrics are computed by `capex.scoreboard` from the weighted rep-period sample
and its `block_map` reconstruction (P11 §C1–C4), the same code later used against PJM actuals.

| Id | Metric | Definition | Tolerance |
|---|---|---|---|
| Q1 | Annual variable cost (fixed fleet) | $\lvert Z^{var}_{C}-Z^{var}_{R0}\rvert/Z^{var}_{R0}$ | ≤ 2% [P] |
| Q2 | Total system cost (expansion) | $\lvert Z_X - Z_{X0}\rvert/Z_{X0}$ | ≤ 2% [P] |
| Q3 | Capacity mix (expansion) | per tech: $\lvert x_{X}-x_{X0}\rvert \le \max(0.10\,x_{X0},\ 0.02\sum x_{X0})$ | all techs [P] |
| Q4 | Net-load duration curve | system `dc_w1_rel` (`ts_fit`) | ≤ 3% [P] |
| Q5 | Peak net load | `peak_err` system net load | ≤ 1% [P] (0 by construction with forced peak on) |
| Q6 | Generation by tech (fixed fleet) | share of annual MWh, C vs R0 | ≤ 2 pp per tech [P] |
| Q7 | **Weighted rep-period PDC** (primary price check, DECISIONS 45) | system and per zone, trimmed $W_1^{[0,0.95]}/\overline{\pi}$ of C(n) vs R0 (P11 §C2/§C6) | ≤ 0.05 [P]; full $W_1$, p95, p99, share > \$100 and ≤ \$0 `baseline` |
| Q8 | Monthly on/off-peak mean price (both) | MAE over zone-month-blocks / mean, reconstruction calendar (P11 §C3) | ≤ 5% [P] |
| Q9 | Daily spread | monthly mean of daily max–min: rel bias and $r$ over 12 months, C vs R0 (P11 §C4) | rel bias ≤ 15%, $r\ge0.80$ [P] |
| Q10 | Marginal fuel shares | max abs share diff over fuel groups vs R0 (price-setter report, $w_p$-weighted) | ≤ 5 pp [P] |
| Q11 | Storage revenue | per storage resource, $\sum w\,\pi(d-c)$ vs R0 / X0 | ≤ 10% [P], judged where R0/X0 revenue ≥ 0.1% of $Z^{var}$; others reported |
| Q12 | Storage cycling | equivalent full cycles/yr vs R0 / X0 | ≤ 10% [P], same rule |
| Q13 | Unserved energy | MWh vs reference | must be 0 if reference is 0; else reported |
| Q14 | Correlation preservation | `corr_max_abs` | ≤ 0.10 [P] |
| Q15 | Period selection, expansion fleet | P11 §C6: trimmed $W_1(\hat F_{X(n^*)},F^{FY(n^*)})/\bar\pi$ | ≤ 0.05 [P] |

Also reported (not judged): error-vs-$n$ curves for every metric; solve time and size vs $n$; `profile_nrmse`, ramp
duration error, rescale factors; X-run PDC with lo/hi envelopes; `onpeak_mismatch_share` (P11 §C3/O5 — if > 10% and Q8
fails, the review proposes a day-type feature as a later ledger item; Gate 5 does not build it); the **must-run watch**
(§8 e). Q7–Q9 for X runs are reported (prices at capacity), Q8 judged.

## 5. Health checks (all Gate 1–4 checks keep their thresholds; `audit_profile: standard` on RTS cases) plus
| Check | Pass rule |
|---|---|
| `ts.weights`, `ts.assignment`, `ts.data_copy` | spec §8 table; hard fail |
| `ts.fit` | warn-level only; every warn explained in the evidence |
| `storage.link_recompute` | ≤ 1e-6 MWh on T5/T6; §6.2 thresholds on RTS |
| `storage.link_bounds`, `storage.link_duals` | spec §8 table |
| Price-setter | UNEXPLAINED = 0 on every run in §2–§3; STORAGE_* classes use $v=-y/w_p$ for linked storage; under `dcpf` (RS, T5g) the F-0.4 S2 interval rows take this $v$ |
| Strong duality / CS / zero-profit / revenue identity | Gate 1 rules, with $R^E$ from `st_link_hi` for linked storage |
| Conditioning (§6.2) | no `fail` on any run; `warn` explained ($B$ and $(1-\sigma)^{72}$ coefficients, $w_p$ up to 119 at $n=4$ with 3 forced) |
| Defaults unchanged | `ts.mode=full_blocks`, `inter_period=off`: T1–T4, `pjm5` (Gate 3 golden), Gate 4 R4-Z/C/N results, the G4-10 regression pin and R0c = R4-F, all unchanged apart from config/version fields and the one-time F4-3 `assumptions.md` refresh (§7) |
| Block contract (P11 §A, A1–A10) | checked for `ts.*` and `storage.inter_period` in the spec trace; F4-8 recorded as accepted deviations for `tx.dc_links` |

Audit-mutation tests (verifier) — at least one check must fail for each: (M11) `st_link` uses $(1-\sigma)$ instead of
$(1-\sigma)^{72}$ in the LP only; (M12) `block_map` with two blocks swapped after the solve (reconstruction vs LP);
(M13′) one forced period given $w=2$ with another cluster's weight reduced by 1 (identity still holds; `ts.weights`
must catch forced $w\ne1$); (M14) `st_link_hi` row dropped for one block; (M15) a period's data taken from the wrong
block (`ts.data_copy`); (M17) `pdc.csv`/Q7 computed with unweighted hours ($w_p$ ignored) — T6h must fail. (Gate 4 used
M13/M16 for loop hooks; the Gate 5 ids are M11, M12, M13′, M14, M15, M17.)

## 6. Complexity value review (`reports/complexity-ledger.md`, one row each; README §4)
Each row: Δ §4 metrics (vs the switch off, all else default), Δ solve time, Δ rows/cols/nonzeros, Δ memory, client
questions affected, verdict (keep / keep default-off / simplify / drop), owner decides.
| Row | Ablation | Note |
|---|---|---|
| `ts.mode=clustered` vs `full_blocks` | C(n*) vs R0, X(n*) vs X0 | the main trade: accuracy lost vs speed gained |
| `ts.n_periods` | the sweep | picks the default |
| `ts.features.fuel` | weight 0 vs 1 | **not measurable on RTS** (constant fuel): row says so; scored at Gate 14 (PJM daily gas) |
| each other `ts.features.*` | weight 0 vs 1 | on C(n*) and X(n*) |
| `ts.forced.*` | each rule off | |
| `ts.rescale.*` | off vs on | |
| `ts.zone_weighting` | `equal` vs `energy` | |
| `storage.inter_period` | `off` vs `flagged` vs `all` | on X(n*) with the LDES candidate |
Regression rule (benchmarks.md, enforced from Gate 5 on test systems): the §4 values at $n^*$ become the first RTS
scoreboard rows (`status=baseline`); ε per owner question 7 applies to every later merge. Performance ledger: rows for
R0, R0c, C(n*), X0, X(n*), RS, FY(n*) and the sweep; T1–T4/pjm5 and Gate 4 rows size-identical, time ≤ 2×.
Budgets [P]: C(n*) and X(n*) ≤ 60 s each (CI ≤ 10 min, DECISIONS 47); R0 ≤ 5 min (R4-F was 169–252 s); X0 ≤ 60 min.

## 7. Gate 4 carry list (DECISIONS 61(9),(11); `reports/gate-4-review.md` §5)
| ID | Item | Pass rule |
|---|---|---|
| F4-3 | Cell-level provenance: loader reads `provenance_cells.csv` into `resolved_provenance`; assumptions book gets data-sources.md sections 2 and 7 (mix by parameter family, overrides list) | R4-Z book shows the derived heat-rate cells (A5) and assumed `base_mva` (A11) as their own lines; T1–T4/pjm5 `assumptions.md` goldens refreshed **once**, at Gate 5 start, from the reviewed code with `SOURCE.txt` (owner question 13); every other canonical byte unchanged |
| F4-5 | Solver-status enum: `Solution.status` set by each adapter; scipy adapter returns its status instead of raising | an unbounded interval side gives ±∞ under `solver: scipy` (test); HiGHS strings no longer compared in `loop.py` |
| F4-10 / S2b | Constructive candidate-build fixture (formulation §7.4a.13 row 3): congested `pjm5` + one candidate with $0<x<x^{max}$ in the congested island at its cap with $\rho>tol_\pi$ in some hour + storage at bus D at a bound that hour | S2b strict xfail becomes a pass with its vacuity guard (case (c) hour exists). If the solved vertex still avoids case (c), the verifier adds the hook-level test (§7.4a.13) and S2b stays strict xfail; no third route (owner question 15) |
| F4-8 | `tx.dc_links` deviations from draft A2/A3 (DC rows in `links.csv`, read and hashed under `exclude`; columns inside `flow`) | recorded as accepted deviations when §A is adopted (W-spec) |
| F4-9 | Converter picks full-load average HR when `Fuel == Nuclear or secant ≤ 0`; spec says $F_N\le F_0$ | converter test uses the spec rule; every heat-rate cell of `rts_gmlc*` byte-identical (done when the converter gains `rts_gmlc_x`) |
| HR-S | Optional secant heat-rate sizing (DECISIONS 57, markets note on gas-CT order) | report only: R4-C rerun once with full-load-average HR in the scipy harness; Δ G1 by tech and Δ gas-CT setter share in the evidence; no model change |

## 8. Markets forward notes (a)–(e) (gate-4-review §4; DECISIONS 61(11)) — what Gate 5 does with each
| Note | Gate 5 action | Later |
|---|---|---|
| (a) one heat-rate convention for PJM, consistent with the setter benchmark | W-spec writes the convention into formulation §2.4 as a rule for all cases (secant incremental over the operating range, DECISIONS 57; full-load average only when $F_N\le F_0$); the assumptions book names the convention per run; HR-S (§7) sizes its effect | Gate 13 data slice applies it to EIA-923/CEMS-derived curves |
| (b) PJM DA price duration curve reported, unjudged until Gates 9/11 | `capex.scoreboard` emits M1.4 rows with `status`; benchmarks.md (W-spec, P11 §D E2) states that PJM M1.4 is `baseline` until the gate that enforces it, and the upper tail never before Gate 9 | Gate 14 criteria set when M1.4 is enforced (after 9, 11/12a) |
| (c) PJM load is net of BTM solar — no double count of rooftop PV | data-schema rule (W-spec): if `load_meta.csv` `net_of_btm = true` for a zone, any `solar_rtpv` resource in that zone is a `DataError`; net-load features then use the load as given. RTS-GMLC: `net_of_btm = false`, RTPV is a resource (unchanged). Verifier: one loader test | Gate 13 sets `net_of_btm` from the PJM load source |
| (d) state the missing loss component in LMP comparisons | every scoreboard price row carries `lmp_components = energy+congestion` and the benchmarks text says model LMPs have no marginal-loss component (formulation §7.4a: loss 0) | Gate 14 reports the PJM loss-component magnitude next to M1.x |
| (e) watch nuclear/coal must-run in backcasts | **must-run watch**, reported on R0 and C(n*): hours with $\pi\le$ \$0.01 and, per tech (nuclear, coal, gas CC), the share of unit-hours dispatched below `x_pmin_mw` and the energy below Pmin. Gives Gate 12a its full-year baseline | Gate 12a (proxy), Gate 11 (UC) |

## 9. Evidence file `reports/gate-5-evidence.md`
As gate-3.md §5, plus: T5/T6 expected vs obtained with margins; the $n$-sweep tables and curves; chosen `n_periods` and
why; `periods.csv`/`block_map.csv`/`ts_fit.csv` for C(n*) and X(n*); forced-period table with values; storage SOC
chronology plot R0 vs C(n*) and X0 vs X(n*); PDC overlays (model, lo/hi envelopes, R0/X0/FY) and net-load-duration
overlays; Q1–Q15 table; must-run watch; carry items §7 with their pass evidence; ledger rows; `rts_gmlc_x` provenance
(candidate costs and the load factor, methods and confidence); run fingerprints; runtimes; Actions run links.

## 10. Proposed work items (PM writes them into PLAN.md on `gate-5`; builder ≠ verifier; one item per session)
- **G5-1** Formulation lead [Opus], W-spec: copy the gate5 spec draft (§7.1–§7.2, §8) and P11 §A and §C into
  formulation.md (F-0.5) with draft edits E1–E4 and P11 §D E1–E2 (E3 only the `pdc.csv`/`daily_spread.csv` outputs;
  `ra.prm` parts wait for Gate 7); §2.4 heat-rate rule (§8 a); `net_of_btm` rule (§8 c); benchmarks.md price-series
  text, M1.3 → `info`, regression ε (question 7), `lmp_components` (§8 d); F-0.4 adaptation of the draft: linked storage
  under `dcpf` (no network term; S2 rows take the linked $v$), `audit_profile` for the new recompute checks; one
  DECISIONS entry.
- **G5-2** Builder [Sonnet]: F4-3 provenance cells + assumptions book; golden refresh of `assumptions.md` (T1–T4, pjm5)
  in the same commit with `SOURCE.txt`; F4-5 status enum. No judging tests.
- **G5-3** Data lead [Sonnet]: daily-gas fixture, synthetic T6 cases (365-day, forced, calendar), `rts_gmlc_x`
  (owner question 5) with provenance, F4-9 converter rule; `net_of_btm` set on every case's `load_meta.csv`.
- **G5-4** Verifier [Sonnet]: T5/T6 tests, M11–M17, §7 S2b fixture and F4-5 test, §8 (c) loader test, Q1–Q15 harness
  from the spec (independent PDC/W1 code), all strict xfail before the code exists.
- **G5-5** Builder [Sonnet]: `capex.ts` (aggregation, fit, outputs, hook 12).
- **G5-6** Builder [Sonnet]: `storage.inter_period` rows, duals, link checks; `capex.scoreboard` (PDC, monthly, spreads,
  must-run watch).
- **G5-7** Builder [Sonnet]: `gate5-fullyear.yml` (R0, R0c, X0, FY, sweep; `workflow_dispatch` only, 60-min jobs,
  artifacts) — owner copies it to `main` in a live session (as DECISIONS 59(2)); CI runs toys, RS, C(n*), X(n*).
- **G5-8** Verifier [Sonnet]: runs §2, writes the evidence file, ledger rows, chosen $n^*$; HR-S report.
- **G5-9** Formulation lead [Opus]: code-vs-spec trace `reports/gate-5-spec-trace.md` incl. A1–A10 per new block.
- **G5-10** PM + markets reviewer [Opus] (consulting reviewer as the second subagent if storage value needs it):
  `reports/gate-5-review.md`, price shape and storage-value plausibility, decision list §11.

## 11. Review and sign-off — decision list (format as gate-1.md §6)
Required items at the end of Gate 5: (1) T5–T6 pass within tolerance? (2) all health checks pass, UNEXPLAINED = 0,
mutations M11–M17 caught? (3) §4 criteria met at the chosen `n_periods` — adopt that default? (4) linked storage
(`flagged`) default accepted? (5) ledger verdicts for each row accepted? (6) defaults unchanged (T1–T4, pjm5, Gate 4
results and pin, R0c)? (7) §7 carry items closed (or S2b on its fallback)? (8) §8 forward-note actions done? (9) spec
version F-0.5 and DECISIONS entry accepted? (10) merge `gate-5` to `main` and mark Gate 5 DONE (live owner session)?

## 12. Owner questions (for approval of this draft; yes/no, recommendation in brackets)
Carried from revision 1 (P7), reworded where gate numbers moved:
1. Ward hierarchical + medoid as the only clustering method; no seed (deterministic) [yes].
2. Forced-period defaults: peak load, peak net load, VRE drought, max fuel price on; `min_margin` off until outages
   (Gate 14); every forced period has weight exactly 1 and never takes the remainder [yes].
3. Rescale load, VRE and fuel to annual totals by default (clustered periods only) [yes; ablated in the ledger].
4. Allow one full-chronology **expansion** reference run (X0, 8784 h) on RTS-GMLC as a test-only check, a narrow
   exception to DECISIONS 3; never on PJM. If no: Q2/Q3 are replaced by convergence over the $n$ sweep [yes].
5. Build `rts_gmlc_x`: RTS-GMLC + candidates (gas CT, gas CC, wind and PV on existing zone profiles, 4-h battery,
   100-h LDES flagged `long_duration`), load × 1.15 so new firm capacity is needed, costs from NREL ATB via the Actions
   download (level 4) or stylised `assumed` costs if ATB is not yet available [yes].
6. Fuel-price feature tested on a synthetic daily-gas fixture only; its accuracy value is scored at Gate 14 [yes].
7. Regression-rule ε: replace "5 clustering seeds" (no seeds exist) with the spread over `n_periods` $n^*\pm2$ sweep
   neighbours [yes].
8. Default `n_periods` chosen by the sweep rule in §2 [yes].
9. Remainder rule wording: nearest **non-forced** period [yes].
10. Tolerances in §4 as proposed (all [P]) [yes].
New in revision 2:
11. Primary price check = weighted rep-period PDC (Q7, trimmed $W_1^{[0,0.95]}$ ≤ 0.05 vs R0) plus monthly means and
    daily spreads from the same periods, per P11 §C; upper tail `baseline` until Gate 9 (P11 O4); `onpeak_mismatch_share`
    reported, day-type feature only as a later ledger item (P11 O5) [yes].
12. Adopt the feature-block contract (P11 §A, A1–A10) in formulation at G5-1, with F4-8 recorded as accepted deviations;
    `ra.prm` (§B, O1–O3) waits for Gate 7; its §B7 toy is renamed T7p there (T5 is the Gate 5 storage toy) [yes].
13. Golden sets are refreshed only at gate boundaries from approved code (P11 O6); the first refresh is F4-3's
    `assumptions.md` change at Gate 5 start (G5-2) [yes].
14. `net_of_btm = true` + a `solar_rtpv` resource in the same zone is a load error (forward note c), added now [yes].
15. S2b: try the constructive candidate fixture; if it cannot reach case (c), close by the hook-level test; S2b stays
    strict xfail in that case [yes].
16. F4-5 solver-status enum done in Gate 5 (small, G5-2) rather than later [yes].
17. Full-year runs (R0, R0c, X0, FY) and the sweep run only on `workflow_dispatch` in a new `gate5-fullyear.yml`
    (60-min jobs); CI runs toys, RS, C(n*), X(n*); the file is copied to `main` by the owner [yes].
18. HR-S secant heat-rate sizing on R4-C included as one report-only run [yes; cheap, informs note (a)].
19. Must-run watch (§8 e) reported on R0 and C(n*) as Gate 12a's baseline; not judged [yes].
