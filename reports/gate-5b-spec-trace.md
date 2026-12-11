# Gate 5b code-vs-spec trace: F-0.6 (build certificates, build ranges, L1, solver options, performance record, scoreboard note A)

Item G5b-7 (formulation lead, Opus, 2026-12-06, scheduled run, no subagents). Spec: `docs/formulation.md` F-0.6 (§3.1, §4
"Solver options", §8 hooks 14/15 and M18–M22, §10 T5b toys and rule S), `docs/data-schema.md` (`formulation_version`,
`solver`, `run.json`, `build_cert*.csv`, `build_range.csv`), `docs/benchmarks.md` §8 (forward note A), `docs/gates/gate-5b.md`
§3–§9 (frozen, DECISIONS 79), DECISIONS 77, 81–84. Code at `gate-5b` head `be278d2` (`FORMULATION_VERSION = F-0.6`); no
`src/capex/` change in this item. Inputs carried to this item: PLAN "For G5b-6a/6c/7" (1)–(5), G5b-4b/4c carries,
evidence parts 1a/1b findings F5b-1a-1…6 and F5b-1b-1…8.

Checks I ran (scratchpad, not committed): `T5b_vres` through `python -m capex run` with `storage.csv` joined to
`price_setter.csv` (diagnosis of the 30 UNEXPLAINED hours); `pjm5bus` re-declared `F-0.6` (dcpf, congestion) to test C6's
congestion-rent term outside the X-family; `scripts/gate5_fullyear.fix_fleet` on an int64 `k0_mw` frame; fast suites
`tests/gate5b` + `tests/xcheck` (§6).

**Bottom line.** No blocker in the certificate, range, L1, solver-option, performance-record or scoreboard code: all of
§3.1 C1–C7, C9, L1, `audit.build_range`, §4 solver options, hooks 14/15 and forward note A implement the spec (§1). The one
item that blocks a gate criterion is **F5b-7-1**: the price-setter has no storage entry in `TIE_AT_BOUND`/`CAPACITY_RENT`,
so `T5b_vres` has 30 UNEXPLAINED zone-hours (gate-5b §9.2 needs 0). Diagnosis: every one of them is a store discharging at
its full power with $\pi=v/\eta^d$ **exactly** — a tie at a bound, not a pricing error. Fixed in the spec here (F-0.6
amendment 1 (a), §4) with no new class; the code follows in **G5b-7-fix1**. Two more code items (F5b-7-2 `fix_fleet`
TypeError, reproduced; F5b-7-3 build-range tech validation after the solve) and verifier coverage gaps (F5b-1b-4/-5) go to
the fix items. Seven spec clarifications ratify the G5b-4 builder flags (DECISIONS 82–84) and the carried wording points
(S1 presolve, `Optimal`, 1,888.7 h, data-schema version gates) — applied in this commit as F-0.6 amendment 1 (DECISIONS 85).
No evidence number in parts 1a/1b changes; only `T5b_vres`'s price-setter classification will.

## 1. Trace table (F-0.6 additions)
| Spec clause | Code | Result | Note |
|---|---|---|---|
| §3.1 emitted only for F-0.6 cases; absent below (A10) | audit/report.py:75 | MATCH | |
| §3.1 cost side from case tables with the audit's own annuity code (no `capex.econ` import): CRF, IDC κ, PFF (simple / ATB incl. MACRS), FOM after annualisation, override, deflator | audit/build_cert.py:43-114 | MATCH | re-codes §5.2 independently; M18/M19 tests catch LP-only edits |
| §3.1 rent side: unscaled duals × case availability, never matrix coefficients; linked storage $R^E$ from `st_link_hi` | build_cert.py:117-141 | MATCH | `gen.avail` is the post-`ts` case table |
| §3.1 judged columns: gen `x`; storage combined `xP+dxE` when $\underline\delta=\overline\delta$, else `xP` and `xE` | build_cert.py:165-201 | MATCH | |
| §3.1 status band $\epsilon_x=10^{-3}$ | build_cert.py:20, 144-146 | MATCH | |
| C1 strong duality + solver's own gap (`primal_dual_objective_error`), larger judged | build_cert.py:279-286, 328-333; solver.py:160 | MATCH | DECISIONS 82(1), already in §3.1 text |
| C2 interior zero-profit, 1e-6 `exact` / 1e-5 `standard` | build_cert.py:208-227, 310-318 | MATCH | uses effective rent for unequal-duration storage: **S-1** |
| C3 rent ≤ cost at zero, ≥ cost at max | same | MATCH | tested on the solver's dual point: **S-2** |
| C4 cost recompute vs objective coefficient unscaled by $k_C$ and column scale | build_cert.py:149-151 | MATCH | |
| C5 revenue identity from case MC, rel to max(1, \|RK\|) | build_cert.py:243-257 | MATCH | |
| C6 money closure incl. at-max, congestion ($\sum w\mu f$), blackout terms | build_cert.py:260-276 | MATCH | at-max as $-s^{recomp}X^{max}$: **S-4**. Independent check: `pjm5bus` as F-0.6 (dcpf, congestion rent 131.0 M\$/yr): residual −3.0e-8 \$/yr, rel 1e-16 |
| C7 status `Optimal`, max primal/dual infeasibility (scaled) ≤ 1e-7 | build_cert.py:334-339 | MATCH | `Optimal` vs `optimal`: **S-7** |
| C8 cross-run (verifier evidence, not a health row) | evidence part 1a (regret +0.642%) | MATCH | |
| C9 $s^{recomp}$ vs solver column dual, abs ≤ 1e-6 C | build_cert.py:208-216, 320-321 | MATCH | plus primal duration leg (M22): **S-3** |
| §3.1 `build_cert.csv` columns, `build_cert_summary.csv` terms, nine `build.*` health rows, `no candidates` pass | build_cert.py:22-23, 289-353 | MATCH | summary term names DECISIONS 82(8) |
| §3.1 L1: `ModelError` before any solve on a nonzero integrality entry; `build.linear` reads the HiGHS model's `integrality_` | solver.py:70-74, 131, 163, 174; build_cert.py:340 | MATCH | both adapters |
| §3.1 build ranges: groups per tech (`mw`/`mwh`), 2 aux LPs, cap row, same solver/options, NaN + warn on non-optimal | audit/build_range.py:27-85; report.py:57 | MATCH | cap row $Z+\varepsilon\lvert Z\rvert$, placement: **S-5**; tech check timing: **F5b-7-3** |
| §3.1 `unique` = width ≤ 1e-3 Σ all candidate MW | build_range.py:68, 77 | MATCH | per tech over all zones: **S-6** |
| §3.1 key gated to F-0.6, absent ⇒ byte-identical, enters fingerprint only when present | data.py:245-260 | MATCH | YAML `true`/`false`: DECISIONS 83(1), **S-5** |
| §4 solver options: F-0.6 key list, defaults merged, every option fingerprinted | data.py:60-61, 195-201; solver.py:21-24, 144 | MATCH | |
| §4 S1/S2 reading: default presolve **off**, S2 = baseline, S1 a candidate change | solver.py:22; `gate5b-expansion.yml` (S2 baseline) | MATCH | carried point (1) closed: the spec already says it (DECISIONS 81(5)); frozen gate-5b §8 not edited |
| §4 timing record (no basis): `valid=false`, basis-dependent rows `skipped: no basis` | report.py:180 | MATCH | skipped list and what still runs: **S-8** |
| §8 hook 15 performance record (`machine`, `stage_s`, `iterations` map, `stage_rss_mb`; non-canonical) | perf.py; run.py:67-88; solver.py:93-112 | MATCH | solve clock and `ts` timing: **S-8** |
| §8 hook 15 ledger columns | ledger.py:27, 83-106 | MATCH | hand tables break `read_ledger` (pre-existing) → G5b-6c, as planned |
| §8 M18–M22 | tests/gate5b/test_mutations.py | MATCH | caught (G5b-3/4a) |
| §10 T5b toys, rule S | cases/T5b_*; tests/gate5b/test_toys.py, g5blib.py | MATCH | 7/7 toys (part 1a); breakeven figure: **S-9** |
| benchmarks §8 forward note A: `gate`, `ref_source_id`, `ref_vintage` only with `gate=` | scoreboard/__init__.py:20-34; rows.py:35-45 | MATCH | DECISIONS 84(7) |
| data-schema `formulation_version`: F-0.6 accepts every F-0.5 input | `__init__.py` (`DCPF_`, `F04_`, `F05_FORMULATIONS` include F-0.6) | MATCH code; **spec text stale** | data-schema still said dcpf needs F-0.3/4/5: **S-10** |
| gate-5b §9.2 UNEXPLAINED = 0 on every run | audit/pricesetter.py:104-152 | **MISMATCH on `T5b_vres`** | **F5b-7-1** |

## 2. Findings → fix items
**F5b-7-1 (should-fix; blocks gate-5b §9.2 until fixed) — storage at a power bound matches no price-setter class.**
`pricesetter._classes` (pricesetter.py:146-151) gives storage only `STORAGE_DIS`/`STORAGE_CH`, both conditioned on `st_pwr`
slack; `TIE_AT_BOUND` and `CAPACITY_RENT` are generator-only (`_gen_class`, `kind="gen"`). Observed on `T5b_vres` (a): all 30
UNEXPLAINED hours (t = 1, 19–30, 43–54, 67–70, 72) have the battery discharging **100.0 MW = P** with charge 0 and
$\lvert\pi-v/\eta^d\rvert<10^{-12}$ (π = v = 32.19 / 13.70 / 22.60 \$/MWh; η = 1, VOM 0). The store is the price-setter
at a tie with its power bound (its power dual $\rho^P=\pi-v/\eta^d=0$ in those hours, positive in t = 71 where gas ties at 50).
The gas unit at MC 50 has room but $50>\pi$, so no class's condition holds. This is the gap the owner question d94
describes; it is a classifier gap, not a pricing or LP error (Z, builds, block prices and C1–C9 are right). Fix: F-0.6
amendment 1 (a), formulation §4 "Storage at a power bound": storage at power bound joins `TIE_AT_BOUND` (discharge cost
$VOM+v/\eta^d$, charge cost $\eta^c v$) and the `CAPACITY_RENT` at-cap set (cost $VOM+v/\eta^d$, rent $\rho^P$, setter by
rule 1 if $x^P$ interior, else rule 2), never the "with room" set; F-0.6 cases only, so every F-0.5-and-earlier output is
byte-identical (A10). No new class, so d94 needs no new class; recommendation to the owner: yes to this reading.

**F5b-7-2 (should-fix, tooling) — `scripts/gate5_fullyear.fix_fleet` raises `TypeError` on integer `k0_mw`.**
Reproduced with pandas 3.0.5: `Invalid value '[12.5]' for dtype 'int64'` at `out.loc[made, "k0_mw"] = new_mw[...]`
(line 98; same risk for `e0_mwh`, `xmax_*`). Toys write integer MW columns; X-family columns are floats, so only FY of a toy
fails. Fix: cast the assigned columns to float before the `.loc` writes. Case: `T5b_screen` (FY path).

**F5b-7-3 (nit) — `audit.build_range` names an unknown tech: `ModelError` after the main solve.** build_range.py:41-44
raises after a solve that may be an X0 (~25 min). Validate at load (the case knows its candidate techs) as a `DataError`
(spec amended: §3.1 amendment item 5).

**Coverage gaps carried from the evidence (verifier):** F5b-1b-4 no `test_certs.py` params for X(12) of `_ret`, `_lcstor`;
F5b-1b-5 the X(12) I/P battery runs I4, I6, P2(+10%), P4 only, gate-5b §5 lists I1–I7 and P1–P5 on X(12) of `_x`, `_hgas`,
`_lcstor`. Both are §4/§5 "every run" requirements, so they go to G5b-7-fix2 as `slow` tests (Actions, d99).

**Explained, no action.** F5b-1a-2 (P5 on `T5b_arb`, new MW 50 → 45 at load × 1.1): the store's size is G1's headroom in the
low block ($100-50=50$; at × 1.1, $100-55=45$), so the fall is exact and P5 is a direction check, not a theorem. F5b-1b-1
(`_lcstor` X(12) 169 s here vs 60 s target): judged on Actions only (gate-5b §8). F5b-1b-3 (`ts.fit` warn): a property of
12-period clustering, warn only. F5b-1b-6/-7/-8: information.

## 3. Spec clarifications applied here (F-0.6 amendment 1, DECISIONS 85; code already conforms)
- **S-1** (§3.1 item 1; DECISIONS 82(2)) effective rent $R^{eff}=C-s^{recomp}$ for `xP`/`xE` judged separately with duration
  rows; `rent` column raw; `rel_gap` signed margins per status. Correct: with $\delta x^P\le x^E$ binding, the zero-profit
  condition of $x^P$ includes $\overline\delta$ times the duration dual.
- **S-2** (§3.1 item 2) C3 on the solver's own dual point is exact, not a weaker test: an optimal basis is dual feasible, so
  "no unique rent asserted" is satisfied and a failure means a non-optimal dual.
- **S-3** (§3.1 item 3; DECISIONS 82(3)) C9 includes the primal duration leg (catches M22).
- **S-4** (§3.1 item 4; DECISIONS 82(4)–(5)) C6 at-max term $-s^{recomp}X^{max}$; π = audit economic price.
- **S-5** (§3.1 item 5; DECISIONS 83(1)–(3)) cap row $Z+\varepsilon\lvert Z\rvert$; aux solves before any output; only
  `health.csv`/`health_report.md` gain `build.range_solve`; YAML booleans; unknown tech → `DataError` at load (F5b-7-3).
- **S-6** (§3.1 item 6) a range is per tech over all zones; zone placement is degenerate on uncongested transport with
  equal regional costs (F5b-1b-2); per-zone builds are reported with the verifier's per tech-zone range, never judged as
  points. **Accuracy flag:** a client deliverable must not quote per-zone new-build MW without a range until regional cost
  multipliers (ATB/EIA, Gate 18) break the tie.
- **S-7** (§3.1 item 7; DECISIONS 83(5)) written status strings are the adapter values (`Optimal`, …); §7.4a.7's upper-case
  names label the same map. Closes the G5b-4b carry.
- **S-8** (§4 timing record; hook 15; DECISIONS 84(1)–(4)) the skipped-row list, what still runs (reported, not judged),
  option validation on `solver.options` keys only, `random_seed` fixed; `solve` = adapter wall clock (= `solve_time_s`),
  `ts` timed inside load.
- **S-9** (§10 rule S) breakevens from the run's own case data (1,889.74 h on `green_cp`, gas 3.88722); 1,888.7 h is the
  rounded-price illustration in frozen gate-5b §2 (F5b-1a-4).
- **S-10** (data-schema `formulation_version`) F-0.6 is a superset: every F-0.3/F-0.4/F-0.5 input is valid in F-0.6 (dcpf in
  `_nodal`, `ts.*` in the X-family), as the loader does (DECISIONS 82(7)).
Carried point (1) (S1 presolve wording) needed no new text: formulation §4 and DECISIONS 81(5) already read S2 as the
baseline; closed.

## 4. Block contract
Gate 5b adds no LP block (gate-5b §1). The amendment (a) touches the existing price-setter hook only: A8 stays "no hourly
class; hourly classes unchanged" — the class list and order are unchanged, only the storage pool of two classes grows, and
only for F-0.6 cases (A10 identity for every earlier case). `audit.build_range` and `solver.*` are audit/tooling switches
with identity tests (gate-5b §9.4).

## 5. Recommendation for the owner (not applied; decision at the G5b-8 review or earlier)
**R-1 build ranges without the dense cost row.** DECISIONS 83(6): one auxiliary LP took 8–15× the main solve at X(12), likely
the dense row $c^\top x\le Z^*(1+\varepsilon)$. Alternative with the same answer at $\varepsilon=0$: fix the optimal face by
complementary slackness with the solved dual — every column with $\lvert s_j\rvert>tol$ fixed at its bound, every row with
$\lvert y_i\rvert>tol$ fixed active — then min/max $\sum_{r\in k}x_r$ on that sparse LP, warm-started from the main basis. For
any optimal dual $(y,s)$, a primal-feasible $x$ is optimal iff it is complementary to $(y,s)$ (Bertsimas & Tsitsiklis 1997,
§4.3), so this is the exact optimal face (ε = 0, tolerance-dependent on $tol$). It is a spec change to §3.1 ($\varepsilon$
becomes a dual tolerance) and would only be adopted if G5b-6c shows the range LPs break the 60-min Actions job. Owner
question: allow it as a remedy item if needed? [yes]

## 6. Test run
`PYTHONPATH=src python -m pytest -q tests/gate5b tests/xcheck` on `gate-5b` head `be278d2`: **313 passed, 23 skipped
(slow), 1 xfailed (`T5b_vres` UNEXPLAINED, strict), 0 failed** (58 s, Python 3.13, highspy and pyyaml pip-installed in the
workspace). Same as part 1a. CI on push is the judge.

## 7. Fix items (for PLAN.md)
- **G5b-7-fix1** Builder [Sonnet], branch `gate-5b`: F5b-7-1 (formulation §4 "Storage at a power bound", F-0.6 cases only),
  F5b-7-2 (`fix_fleet` float cast), F5b-7-3 (`DataError` at load for an unknown `audit.build_range` tech). Builder smoke tests
  only; do not edit verifier tests (the strict xfail on `T5b_vres` will XPASS — expected red until fix2). Canonical outputs
  of every F-0.5-and-earlier case byte-identical; F-0.6 price-setter files may change (stores listed in tie/rent hours).
  Case `cases/T5b_vres` (UNEXPLAINED 30 → 0); dashboard export (`src/capex/` change).
- **G5b-7-fix2** Verifier [Sonnet], branch `gate-5b`, from this trace and the amended spec only: remove the `T5b_vres` xfail;
  direct tests of the storage tie and rent classification (positive cases, plus an F-0.5 identity case); `fix_fleet` on
  integer columns; build-range unknown tech is a `DataError` before any solve; F5b-1b-4 (`_ret`, `_lcstor` X(12) in
  `test_certs.py`, `slow`); F5b-1b-5 (I1, I2, I3, I5, I7, P1, P3, P5 at X(12) of `_x`, `_hgas`, `_lcstor`, `slow`; P5
  reported). Fast pytest + CI green. Cases: `T5b_vres`, X-family X(12).

Order after this item: 7-fix1 → 7-fix2 → 6b → 6c → 8 (6b/6c still wait for d100).

### References
Bertsimas, D., Tsitsiklis, J.N. (1997). *Introduction to Linear Optimization*, Athena Scientific (§4.3 complementary
slackness; §5.4 cost-vector dependence). Schweppe, F.C., Caramanis, M.C., Tabors, R.D., Bohn, R.E. (1988). *Spot Pricing of
Electricity*, Kluwer (money closure). Stoft, S. (2002). *Power System Economics*, IEEE/Wiley (ch. 3, screening curves).
