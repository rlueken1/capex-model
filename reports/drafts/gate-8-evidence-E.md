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
| `genx_3zone_ms_growth` (assumed growth; DECISIONS 126 ruling) | myopic, per stage | 84 pass / 0 fail | **PASS** | 51685994333 |
| `genx_3zone_ms_growth` | perfect (DDP bracket) | 2 pass / 0 fail; 86 reported rows, 0 outside the myopic tolerances | **PASS** | same |
| `genx_3zone_ms_growth` | cross-evaluation + regret | 6 pass / 0 fail | **PASS** | same |
| `genx_3zone_ms` (the example as published) | myopic | PLACEHOLDER_EXAMPLE_MYOPIC | PLACEHOLDER | PLACEHOLDER_EXAMPLE_RUN |
| `genx_3zone_ms` | perfect (DDP bracket) | PLACEHOLDER_EXAMPLE_PERFECT | PLACEHOLDER | same |
| `genx_3zone_ms` | cross-evaluation + regret | PLACEHOLDER_EXAMPLE_CROSS | PLACEHOLDER | same |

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

PLACEHOLDER_EXAMPLE_SECTION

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
7. The judge was run in the session (22 s) and reproduced on Actions; no solve exceeded 10 s.
8. Judge self-test (not committed): four seeded errors in a copy of the GenX results (stage objective ×1.002, +400 MW wind,
   DDP bounds ×1.0001, +2,000 MW gas in the DDP path) all turn the verdict to FAIL (rows A objective, A capacity, B bracket, C1,
   C3, C4).

## E.6 Findings for other roles

- Formulation lead / data lead: add conventions row 17 — "Storage duration bounds: GenX on a stage's total capacity, ours per
  vintage (§7.0.3). **L**." (GenX's rule is inferred from its result and proven by the section D solve, not read from the GenX
  source in this session; the data lead should name the source line.) Effect on the growth variant:
  myopic stage 3 +2.4e-5; GenX build paths that add energy or power alone to an earlier vintage are infeasible in our LP."
  No code or spec change is proposed: per-vintage rows are the spec.
- No converter issue found: every stage demand, ω and cost coefficient checked by the judge agrees with GenX.
