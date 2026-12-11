# Gate 6 — Peak-shoulder remedy + GenX cross-check + Gate 5b carry: exit criteria

Status: **DRAFT (G6-0, 2026-12-11) — awaiting owner approval (§9).** Not frozen until approved; once approved, criteria do not
move (docs/gates/README.md). Branch `gate-6` (from `gate-5b`, DECISIONS 93). Spec base: F-0.6 (DECISIONS 81, 85, 92); the
remedy lands as **F-0.7** (G6-1). Tags: **[P]** proposed tolerance, owner confirms; **[D]** derived here; **[A]** assumed.
All cases are internal test data with stylised `assumed / low` costs (DECISIONS 26, 34). Builds stay linear (DECISIONS 77).

Why this gate exists (DECISIONS 93; `reports/gate-5b-review.md` §1, §4): the expansion LP is proven correct, but X(12) builds
~14% too little gas CT on the energy-only RTS cases; over the real year its fleet costs 2–6% more than the optimum (Q16) and sheds
3–13× X0's energy (Q17). The cause is the **shoulder** of the net-load duration curve (hours ~2–50 on hot days that are not the
forced peak block), averaged into medoids. Until a remedy passes, X(n) answers price-body and total-cost questions only
(DECISIONS 93(3)). **Order: (A) remedy first, then the C6 carry needed to judge it, then (B) GenX.**

## 1. Scope
In: (A) one `ts` feature block, `ts.shoulder` (§2), judged on the X-family with the §3 metrics; (B) GenX three-zone cross-check
(§4); (C) carry items C6-1..C6-9 as classified in §5.
Out: `ra.prm` (Gate 7), reserves/ORDC (Gate 9), tx expansion (Gate 10), UC (Gate 11), policy/retirement (Gate 12), PJM data,
any MILP period selection (DECISIONS 77: no integers anywhere, preprocessing included).

## 2. (A) Feature block `ts.shoulder` (spec in F-0.7, G6-1; feature-block contract A1–A10)
**A1 — shoulder coverage periods (build first).** After the §7.1.3 forced set $\mathcal F$ is chosen and before clustering:
1. System net load $NL_t$ over all full-block hours (coincident zone sum, existing fleet $K^0$, as §7.1.3).
   $T^\*$ = the $H$ highest hours, $H$ = `ts.shoulder.hours` (default 100 **[P]**; ≥ 7.7× the 13.03 h CT/USE breakeven, so
   the hours that pay for the peaker sit well inside it). Ties: earliest hour.
2. Hours of $T^\*$ inside blocks already in $\mathcal F$ are *covered*. Repeat up to $k$ = `ts.shoulder.k` times: pick the block
   $j\notin\mathcal F$ with the most uncovered $T^\*$ hours (tie → higher $\max_h NL$, then earliest); add it to $\mathcal F$ with
   `forced_reason = shoulder`; mark its hours covered. Stop early when no uncovered hour is left (info `ts.shoulder_short`).
3. Shoulder blocks are forced periods: $w_p=1$ exactly, never rescaled, never take the remainder (§7.1.3 weight rule). They count
   **inside** `ts.n_periods` ($k_c=n-n_F$), so the period budget, and therefore solve size, is unchanged at equal $n$.
4. Output: `periods_meta.json` lists $H$, the $NL$ threshold of $T^\*$, each shoulder block with its covered count, and
   **coverage** = share of $T^\*$ hours in $w=1$ periods; `ts_fit.csv` adds `nl_tail_err_h` = weighted-minus-actual hours above
   the $NL$ levels of ranks 1, 13, 50, 100 (reported).
Deterministic (no seed), linear (selection is preprocessing; the LP has no new row or column type).
**Off state:** `ts.shoulder.k = 0` (default). **Identity (judged):** with `k = 0`, `periods.csv`, `block_map.csv`, the LP
fingerprint and every canonical output are byte-identical to Gate 5b on every X-family case and to Gate 5 on C(n\*) and T6\*.

**A2 — tail weight fit (contingent; spec + build only if A1 fails §3 at both N = 12 and 16).** A small LP refits the
non-forced weights so the weighted $NL$ duration curve matches the actual curve at the $T^\*$ levels and a decile grid
(min $\sum|\cdot|$, $\sum w=D_y/3$, forced $w=1$, $w_p\ge1$, $|w_p-w^0_p|\le0.5\,w^0_p$ **[P]**). It breaks $w_p=\sum\omega_j$,
so the F-0.7 patch must first say how `block_map` chronology and inter-period storage use refit weights. Switch
`ts.shoulder.fit = off | ldc` (default off).

## 3. Judged metrics (X-family; gate-5b.md §7 definitions kept, Q16 stated, Q17 reworked)
| Id | Metric | Tolerance |
|---|---|---|
| Q2 | $\lvert Z_X-Z_{X0}\rvert/Z_{X0}$ | ≤ 2% (approved) |
| Q3 | per tech $\lvert x_X-x_{X0}\rvert\le\max(0.10\,x_{X0},0.02\sum x_{X0})$, $x_{X0}$ read as its build range where C6-1 delivers one | all techs (approved) |
| Q15 | trimmed $W_1^{[0,0.95]}(\hat F_{X(N)},F^{FY(N)})/\bar\pi$ | ≤ 0.05 (approved) |
| Q16 | **regret** $(Z^{X0\,basis}_{FY(N)}-Z_{X0})/Z_{X0}$, with $Z^{X0\,basis}_{FY}=Z^{total}_{FY}-\sum_{r\in\text{cand}}Z^0_r+Z^{inv}_{X(N)}$ (FY carries the fleet as existing; C6-6, F5b-6b-6) | ≤ 1% (approved 5b); ≥ 0 by C8 |
| **Q17r** | **adequacy, scaled to Q3:** $USE_{FY(N)}-USE_{X0}\le\Delta K\cdot h^\*$; $\Delta K=\max(0.10\,x_{X0,pk},0.02\sum x_{X0})$, $pk$ = built firm candidate tech with the highest marginal cost at X0 (gas CT on every case); $h^\*=C^{fix}_{pk}/(VOLL-MC_{pk})$ **[D]** | **[P]**; old Q17 and USE hours reported |
| Q18 | q05 abs error; share of hours ≤ \$0, X(N) vs X0 | ≤ $0.10\,\bar\pi$; ≤ 2 pp (approved 5b) |
| Q19 | `_lcstor` storage revenue and cycles per resource vs X0 (needs C6-1 X0) | ≤ 10% each (approved 5b) |

Why Q17r **[D]**: at X0 the marginal peaker MW is short $h^\*$ hours a year (zero profit under energy-only VOLL), so a fleet
$\Delta K$ MW short adds at least $\Delta K\,h^\*$ MWh of USE. Q17r therefore asks "no worse than a fleet short by exactly the
Q3 tolerance" (first order). Gate 5b's Q17 broke at ~23 MW of firm shortfall on `_x` while Q3 allowed 217 MW (review §3).
$h^\*$ = 13.03 h (base gas), 13.07 h (`_hgas`, CT MC 73.2 \$/MWh). Limits: `_x` 3,749, `_ret` 3,748, `_hgas` 1,865, `_green`
6,458, `_green_cp` 6,836 MWh.

**Baseline (Gate 5b, feature off; `reports/gate-5b-evidence.md` Part 2 + addendum).** Q16 regret / Q17r as $USE_{FY}\div(USE_{X0}+\Delta K\,h^\*)$, pass ≤ 1:
| case | n = 12 | n = 16 | n = 24 |
|---|---|---|---|
| `_x` | 3.37% F / 2.87× F | 3.26% F / 2.82× F | 0.43% P / 0.84 P |
| `_ret` | 3.09% F / 2.87× F | 3.08% F / 2.86× F | 0.42% P / 0.85 P |
| `_hgas` | 2.16% F / 5.82× F | 2.42% F / 6.25× F | 0.33% P / 1.93× F |
| `_green` | 6.21% F / 4.89× F | 0.35% P / 0.80 P | 0.59% P / 1.06× F |
| `_green_cp` | 0.64% P / 1.07× F | 0.91% P / 1.30× F | 0.25% P / 0.72 P |
Q3 baseline: CT fails at n ≤ 16 on `_x`/`_ret`; `_hgas` fails at every n. Q2/Q15/Q18 pass everywhere.

**Pass rule for (A).**
1. **Tuning, then freeze.** The verifier runs X(N)+FY(N) for $k\in\{2,4,6\}$, $N\in\{12,16\}$ on the tuning cases `_x` and
   `_green_cp` only. The formulation lead fixes the smallest $(N,k)$ that passes there and records it in DECISIONS before any
   judged run. No tolerance or case changes after that.
2. **Judged.** At the frozen $(N,k)$, every judged case (`_x`, `_ret`, `_hgas`, `_green`, `_green_cp`, and `_lcstor` once its X0
   exists) passes Q2, Q3, Q15, Q16, Q17r, Q18 (and Q19 on `_lcstor`). `_hgas` renewable rows of Q3 are judged only against its
   X0 build range (C6-1); without a range they are reported and CT is judged (review §3: an entry-margin effect, not the shoulder).
3. **No regression.** At equal $N$, no case's Q16 or USE_FY is worse than its baseline row; Q15/Q18 stay pass.
4. **Rule S still exact** on `_green_cp` with the feature on: X(N) builds = screening curve on its own weighted LDC (rel $10^{-6}$),
   and C1–C9, L1, UNEXPLAINED = 0 on every run.
5. **Cost.** X(N) solve with the feature on ≤ 1.2× X(N) baseline at equal $N$ and ≤ 0.6× X(24) baseline **[P]** (Actions timings).
6. **Toy T6s** (G6-1 defines; verifier's own code): one zone, synthetic year whose top-$H$ hours sit in known blocks → known
   shoulder set, coverage and `nl_tail_err_h`; exact.
If A1 fails at N = 12 and 16, A2 is built and judged by the same rule; if that fails too, the gate reports the failing rows and the
owner chooses (n = 24: passes Q16 on all, Q17r fails `_hgas`, `_green`; or keep the DECISIONS 93 restriction). No tolerance edit.

## 4. (B) GenX three-zone cross-check (benchmarks.md "GenX cross-check (G6)", data-sources `genx_examples`)
- **Inputs:** GenX `example_systems/1_three_zones` (MA, CT, ME) at a pinned release (tag + commit recorded by the data lead;
  license read and recorded). Converted by `scripts/convert_genx.py` to `cases/genx_3zone/` with provenance `observed`; GenX
  inputs used as data only, no code copied (DECISIONS 1).
- **Reference run:** GenX itself (Julia, pinned release, HiGHS) in a new `workflow_dispatch` workflow `genx-crosscheck.yml`
  in GitHub Actions; results summarised into `reports/genx-data/` by the same workflow (the workspace cannot read artifacts).
- **Matched options (judged comparison):** both models on the **same** 72-h periods and weights (ours from `ts.mode=clustered`,
  N = the frozen §3 value; GenX with TDR off reading those periods, `Timesteps_per_Rep_Period = 72`), cyclic storage within
  period (`storage.inter_period=off`, GenX LDS off), no UC, no transmission expansion, no losses, no CO2/ESR/min-cap/CRM
  policies, no operating reserves, no retirement, one non-served-energy segment at our VOLL, fuel prices as daily values,
  annualised costs taken from GenX's own `Inv_Cost_per_MWyr`/`Fixed_OM` (our case overrides the annualisation, flagged).
- **Tolerances (benchmarks.md, approved at Gate 0):** objective rel ≤ $10^{-3}$; capacity per tech-zone ≤ 1% of system peak
  load (non-unique techs compared to our build range); annual mean zonal price rel ≤ $10^{-2}$; plus energy by tech-zone ≤ 1%
  of annual load **[P]**. Every larger difference explained line by line; unexplained > 0.5% of objective = fail.
- **Reported, not judged:** GenX with its native TDR (rep weeks) vs ours with our 3-day clustering at similar hours — the
  aggregation-method difference, explained.

## 5. (C) Carry list C6-1..C6-9 (review §6)
| Item | Gate 6 status |
|---|---|
| C6-1 build-range speed-up; X0 ranges for every judged case; `_lcstor` X0 | **criterion**: ranges or a recorded time-out (then Q3 is a point test); `_lcstor` X0 → Q2/Q3/Q16/Q17r/Q19 judged |
| C6-2 ledger hand tables | reported (filled in evidence) |
| C6-3 §8 runtime study; `_nodal` n = 4 health fail | study reported; **health fail is a criterion** (fixed and tested in one session, DECISIONS 90) |
| C6-4 FY at n = 16, 24 | **done in G6-0** (evidence addendum) |
| C6-5 remedy | = (A), §2–§3 |
| C6-6 Q16 formula; Q17 rework | **in this draft** (§3), effective on approval |
| C6-7 `_hgas` renewable n-instability, per-zone non-uniqueness as ranges | reported (needs C6-1) |
| C6-8 P5 values lost under xunit2 | **criterion**: P5 values present in the slow-run artefact |
| C6-9 `_hgas` gas burn ≤ base; pre-P15 negative control $Z^{inv}=0$; `rep`/`tr` certificates; X-family scoreboard baselines | **criteria**: first three judged; baselines written `status=baseline`, `gate=6` at the frozen (N, k) |

## 6. Health, price-setter, scoreboard, ledgers
All Gate 1–5b checks keep their thresholds on every run, incl. C1–C9, L1 (empty integrality vector) and UNEXPLAINED = 0.
Scoreboard: Gate 5 C(n\*) rows unchanged (feature off by default). **Complexity ledger:** one row `ts.shoulder` (Δ Q16, Δ USE,
Δ Q3 CT error, Δ solve time and size, client questions affected: build MW, adequacy, scarcity revenue, storage value).
Performance ledger: X(N) with/without the feature, FY, GenX run. The feature stays **default off** in this gate; turning it on
(with the frozen k) for X(n) runs is an owner decision at the review, which also lifts or keeps DECISIONS 93(3).

## 7. Evidence and work items
Evidence `reports/gate-6-evidence.md`: A (identity, T6s, tuning table, judged table vs baseline, coverage, cost), B (GenX
tables and explanations), C (per carry item). Work items (one per session; builder ≠ verifier; non-feature findings fixed and
tested in one session, DECISIONS 90):
- **G6-1** Formulation lead [Opus]: F-0.7 spec patch (§7.1.3a `ts.shoulder` A1, A2 sketched as contingent, A1–A10, T6s toy,
  Q16/Q17r text in benchmarks.md); DECISIONS entry.
- **G6-2** Verifier [Sonnet]: tests from F-0.7 (T6s, greedy rule, `k=0` identity, w = 1/no rescale, Σw identity; Q17r in the
  summary scripts); strict xfail until the code exists.
- **G6-3** Builder [Sonnet]: `ts.shoulder` A1 in `src/capex/`, outputs, workflow switch inputs; fast tier green.
- **G6-4** Verifier [Sonnet], Actions: tuning sweep (§3.1) → formulation lead freezes (N, k) in DECISIONS → judged runs on all
  X-family cases + summary; evidence part A. (G6-4b, contingent: A2 spec → tests → build → judge.)
- **G6-5** Builder [Sonnet] (C6-1): build-range speed-up; then Actions X0r for judged cases and `_lcstor` X0.
- **G6-6** Fix item [Sonnet] (C6-3 `_nodal` health fail + C6-8), one session with verifier subagent.
- **G6-7** Data lead [Sonnet] (B): `cases/genx_3zone`, converter, `genx-crosscheck.yml` (GenX run in Actions).
- **G6-8** Verifier [Sonnet] (B): comparison script, evidence part B.
- **G6-9** Verifier [Sonnet] (C6-9, C6-2, C6-3 study tables): negative control, `_hgas` gas burn, `rep`/`tr` certificates,
  baselines, ledgers.
- **G6-10** Formulation lead [Opus]: spec trace `reports/gate-6-spec-trace.md`.
- **G6-11** PM + markets reviewer [Opus]: `reports/gate-6-review.md`, decision list §8 → AWAITING_OWNER_REVIEW.

## 8. Review and sign-off — decision list
(1) `k=0` identity and T6s pass? (2) remedy passes §3 at the frozen (N, k) on every judged case (or A2 / fallback)? (3) turn
`ts.shoulder` on for X(n) runs and lift DECISIONS 93(3)? (4) GenX within tolerance, every difference explained? (5) C6 criteria
met? (6) health, L1, UNEXPLAINED = 0 everywhere? (7) ledger rows and X-family baselines accepted? (8) F-0.7 + DECISIONS
accepted? (9) merge `gate-6` to `main`, mark DONE?

## 9. Owner questions (for approval of this draft; yes/no, recommendation in brackets)
1. Remedy A1 (shoulder coverage forced periods, w = 1) first; the weight fit A2 only if A1 fails at N = 12 and 16 [yes — simplest first, DECISIONS 26].
2. Shoulder periods count inside `ts.n_periods`, so the remedy is judged at an unchanged period budget [yes].
3. `ts.shoulder.hours` = 100; k tuned on `_x` + `_green_cp` from {2, 4, 6} at N ∈ {12, 16}, frozen in DECISIONS, then judged on all cases [yes].
4. Pass bar §3: Q2, Q3, Q15, Q16 ≤ 1%, Q17r, Q18 (+ Q19 on `_lcstor`) on every judged case, plus no-regression and rule S [yes].
5. Q17r ($USE_{FY}-USE_{X0}\le\Delta K\,h^\*$) replaces Q17 as the judged adequacy test from Gate 6 on; Gate 5b's FAIL stands [yes].
6. Q16 formula on the X0 basis as written in §3 [yes].
7. `_hgas` renewable Q3 rows judged only against an X0 build range; without one, reported (CT still judged) [yes].
8. If A1 and A2 both fail, report and let the owner choose (n = 24 or keep the restriction); no tolerance edits [yes].
9. Cost bar: feature-on X(N) ≤ 1.2× baseline at equal N and ≤ 0.6× X(24) [yes].
10. Run GenX itself (pinned release, Julia + HiGHS) in a GitHub Actions workflow as the reference; inputs used as data, no code copied [yes].
11. GenX comparison on shared 72-h periods with matched options (§4); native-TDR comparison reported only [yes].
12. GenX tolerances from benchmarks.md plus energy by tech-zone ≤ 1% of annual load [yes].
13. Carry classification in §5 [yes].
14. Work order A → C6-1 → C6-3/C6-8 fix → B → C6-9 → trace → review [yes].
