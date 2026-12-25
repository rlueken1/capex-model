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
