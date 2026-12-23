# PLAN

STATUS: AWAITING_OWNER_REVIEW
CURRENT GATE: 6 (rep-period peak-shoulder remedy + GenX cross-check) — criteria approved 2026-12-11 (DECISIONS 94, `docs/gates/gate-6.md`); branch `gate-6` (from `gate-5b`)
GATE 5b: approved by owner 2026-12-11 as "done with documented failure" (DECISIONS 93: LP correct; n=12 build accuracy FAILED, Q3/Q16/Q17); merged into `main` 2026-12-11 on owner instruction (live session)
GATE 5: approved by owner 2026-12-01 (DECISIONS 80, yes to all 11); merged into `main` 2026-12-01 on owner instruction (live session)
GATE 4: approved by owner 2026-11-28 (DECISIONS 61, 62); merged into `main` 2026-11-28 on owner instruction (live session)
GATE 3: approved by owner 2026-11-27 (DECISIONS 54); merged into `main` 2026-11-27 (8ba64d2) on owner instruction (live session)
GATE 2: approved by owner 2026-11-27 (DECISIONS 42); merged into `main` 2026-11-27 on owner instruction (live session)
GATE 1: approved by owner 2026-11-26 (DECISIONS 33, 37); merged into `main` 2026-11-26 on owner instruction
GATE 0: approved by owner 2026-11-24 (DECISIONS 26–30); merged into `main` 2026-11-24 on owner go-ahead

## Gates (each ends in owner sign-off; criteria in docs/gates/; rules in docs/gates/README.md)
Test ladder: analytic toys → PJM 5-bus → RTS-GMLC → GenX cross-check → one PJM zone →
PJM single node → PJM zonal. Features are proven on test systems before touching PJM data.

| # | Gate | Core exit evidence |
|---|------|--------------------|
| **A. Foundation** |||
| 0 | Formulation spec | formulation.md (incl. dollar-year/real-terms rules, single annualization function, scaling plan), data-schema.md, data-sources.md, benchmarks.md (DA LMP first, literature-based error targets, futures comparison), client-questions.md, gate-1 criteria |
| 1 | Toy model + audit layer | known-answer tests; health checks incl. price-setter report, numerical conditioning check, run fingerprint (inputs+code+solver hash) |
| 2 | CI | GitHub Actions tests on every push; data-download workflow skeleton |
| **B. Test systems** |||
| 3 | PJM 5-bus | known LMPs and congestion reproduced; price-setter report correct |
| 4 | RTS-GMLC dispatch | 3 regions, ~150 gens, fixed-fleet dispatch vs published reference results (one-off full-year check allowed, DECISIONS 3); first performance-ledger rows |
| 5 | Rep periods + storage + renewables | weighted 3-day periods (clustered on load, wind, solar, net load, fuel price; forced peak/scarcity/extreme periods), inter-period SOC; **weighted rep-period price duration curve vs full-year reference PDC** (primary price check, DECISIONS 45); complexity ledger |
| 5b | **Capacity expansion validation + performance** (owner 2026-11-30, DECISIONS 76) | non-vacuous expansion cases that build several techs (redesigned `rts_gmlc_x` P15 + greenfield/retirement/high-gas-price variants); analytic known-answer expansion toys (multi-tech screening curve, storage-only arbitrage build, VRE+storage, 2-zone build-vs-transmit); optimality certificates on every run (zero-profit for built candidates, rent ≤ cost for unbuilt, objective = primal = dual within tol); invariance + perturbation tests (split/merge candidates, unit scaling, zone relabel, ±10% cost monotonicity); independent cross-check of builds by the verifier's own LP; build error of X(n) vs full-chronology X0 (Q3/Q15 made real); builds are linear (continuous MW/MWh, no integers; DECISIONS 77); runtime/efficiency study: rows/cols/nnz, build vs solve time, memory, HiGHS simplex vs IPM/crossover/presolve, scaling with periods, zones (3 vs 73 nodal), candidates; performance ledger targets set against DECISIONS 44/47 |
| 6 | **Peak-shoulder remedy** (first, DECISIONS 93: fix the Gate 5b X(12) peaking under-build; linear `ts` block, X-family §7 re-judged) + GenX cross-check + Gate 5b carry C6-1..C6-9 | same inputs as a GenX example (e.g. 3-zone) → compare cost, capacity, prices; differences explained |
| **B2. Multi-year (owner 2026-11-27, DECISIONS 43; design: docs/drafts/multi-year-design.md)** |||
| 7 | Multi-year expansion core (perfect foresight) | model years with discounted year weights, vintages, lifetimes/end-of-life, horizon-end annuity truncation; toys T7a–e, T7g, T7h vs closed form; `my.mode=single` reproduces the Gate 6 LP exactly; RTS-GMLC 3 model years + 1 tail year passes all health checks incl. per-vintage PV zero profit, UNEXPLAINED=0 every year; ELCC-accredited planning reserve margin row (`ra.prm`, off = Gate 6 LP); synthetic PJM-scale stress case (size/time vs N years, performance budget); ledger rows `my.mode`, `ra.prm` |
| 8 | Foresight modes + per-year periods + GenX multi-stage | myopic/rolling (T7f closed form, regret report); per-year re-clustering vs shared periods vs full-chronology multi-year RTS-GMLC; GenX multi-stage 3-zone cross-check (cost, capacity by stage, prices) explained; ledger rows `my.foresight`, `my.ts`, `my.eoh` |
| 9 | Reserves + shortage pricing | ORDC-style; on RTS-GMLC; ledger |
| 10 | Zonal transmission + expansion | interfaces, congestion price-setters; on RTS-GMLC; ledger |
| 11 | Clustered linear UC | linearized only (continuous commitment, no binaries; DECISIONS 46): min gen, starts, ramps; switch `uc.enabled` **default off**; ledger reports its effect on builds and PDC fit; default-on considered no earlier than Gate 19 (calibration); on RTS-GMLC |
| 12 | Policy + build/retirement realism | state RPS/CES (NJ, MD, IL, VA), RGGI by state, federal credits under current law; annual build limits by tech/zone (queue reality); going-forward-cost retirements (allowed with `ra.prm` on); announced retirements/RMR fixed |
| 12a | Must-run min-gen proxy | simplest linear stand-in for must-run (nuclear, coal, CC Pmin floors / must-run share; no commitment variables); switch default off; on RTS-GMLC R4-C it must close most of the Gate 4 C1/G1 gap (targets set in the P14 draft; reference: 0.70% / 1.25 pp with PLEXOS commitment fixed); ablation + complexity-ledger row; must pass before Gate 14 (DECISIONS 62). Superseded by Gate 11 UC when that lands |
| **C. PJM** |||
| 13 | PJM one-zone data slice | e.g. Dominion, 2023; daily hub gas (Tetco M3, Transco Z6, Dominion South); fleet with provenance + estimation hierarchy |
| 14 | Scoreboard v0 (one zone) | fixed-fleet backcast; outages (seasonal maintenance, forced), imports/exports, nuclear/hydro/pumped storage, DR; extreme events (e.g. Winter Storm Elliott) as forced periods; baseline errors |
| 15 | PJM single node | PJM-wide copper-plate backcast; scoreboard |
| 16 | Capacity market | VRR curve replaces the PRM hard row; ELCC accreditation; vs RPM clearing prices |
| 17 | First client deliverable | storage value study (arbitrage, capacity, reserves vs build cost) |
| 18 | Full data pipeline | EIA-860/923, PUDL, CEMS, NEEDS, ATB, AEO, fuels, PJM load/LMP/RPM; versioned; assumptions book |
| 19 | Calibration + hold-out | 2022–24 calibrate/hold-out; regression rule; one-off full-year check of rep periods; forward runs vs West Hub futures |
| 20 | PJM zonal (multi-year) | PJM zones, 50+ clusters, multi-year horizon from Gates 7–8 at PJM scale; runtime targets (DECISIONS 44) |
| 21 | Local web UI | inputs, run, outputs, audit views, scenario manager |
| 22 | Continuous accuracy | scoreboard trend per version |

Architecture (DECISIONS 44–45, docs/design-review-2026-11-27.md): capacity expansion and prices both come from weighted
representative 3-day periods; the price check maps the weighted rep-period price duration curve (plus monthly means and
daily spreads) to the real-world PDC. Full-year fixed-fleet dispatch is only the one-off check of period selection.
Every feature is one block (switch, labelled rows, audit hooks, price-setter class). Every gate from 4 on reports
size/runtime in `reports/performance-ledger.md` against the budget.
Other RTOs/grids added later, one at a time. First use case: **storage value**.
Focus throughout: **benchmarking / backcast accuracy**. From Gate 5 on, every feature has
an ablation switch, a complexity-ledger row, and must hold or improve its benchmark.

## Finished work items
Weekend items, Gates 2–5 items, finished prep items and old "Next" notes: `reports/plan-archive.md` (moved 2026-12-09, DECISIONS 87).

## Gate 6 work items — branch `gate-6` (from `gate-5b`, 2026-12-11, DECISIONS 93)
Scope (DECISIONS 93): (A) **peak-shoulder remedy first** — the Gate 5b failure (X(12) under-builds peaking capacity: Q3/Q16/Q17 FAIL,
`reports/gate-5b-review.md` §1, §4) is fixed by a linear `ts` feature block, required before Gate 7; (B) GenX 3-zone cross-check;
(C) carry list C6-1..C6-9 (review §6). Until (A) passes, X(n) results answer price-body and total-cost questions only (DECISIONS 93(3)).
Rules: builds linear (DECISIONS 77); a non-feature finding is fixed and tested in one session (DECISIONS 90); every feature has a switch,
ablation identity test and complexity-ledger row.
- [x] G6-0 Formulation lead [Opus], branch `gate-6`, ≤ 1 subagent: **first** read the C6-4 full-year runs (FY at n = 16 and 24, Actions run
  id in "Next"; when done, dispatch `gate5b-summary.yml` on `gate-6` with `runs` = that id + `48288057156 48217635751` and read
  `reports/gate5b-data/`); add their Q16/Q17 rows to `reports/gate-5b-evidence.md` Part 2 as an addendum. **Then** draft
  `docs/gates/gate-6.md`: (A) the peak-shoulder block (review §4 (a): force top-k net-load blocks and/or fit period weights to the net-LDC
  tail by LP/NNLS; switch default off; spec patch F-0.7 plan), judged on the X-family §7 Q2/Q3/Q16 and a **reworked Q17** (C6-6, scaled
  to Q3), with the Gate 5b numbers as the baseline; (B) GenX 3-zone cross-check criteria; (C) which of C6-1..C6-9 are gate criteria vs
  reported; work items G6-1… with role/model/case; owner yes/no questions. → STATUS: AWAITING_OWNER_REVIEW (criteria approval).
  If the FY run is not done, draft without it and mark the addendum pending.
  **Done 2026-12-11:** addendum in `reports/gate-5b-evidence.md` (summary run 48850199380); draft `docs/gates/gate-6.md` (14 owner questions §9).

- [x] G6-1 Formulation lead [Opus], branch `gate-6`: F-0.7 spec patch — formulation §7.1.3a `ts.shoulder` A1 (gate-6.md §2), A2 sketched
  as contingent, A1–A10 contract, toy T6s, Q16/Q17r text in benchmarks.md; DECISIONS entry.
- [x] G6-2 Verifier [Sonnet], branch `gate-6`: tests from F-0.7 only (T6s, greedy rule, `k=0` identity byte-identical on X-family and
  Gate 5 C(n*), w = 1 / no rescale, Σw identity; Q17r in `scripts/gate5b/g5b6b_q.py`); strict xfail until the code exists.
- [x] G6-3 Builder [Sonnet], branch `gate-6`: `ts.shoulder` A1 in `src/capex/`, outputs (`periods_meta.json`, `nl_tail_err_h`), workflow
  switch inputs in `gate5b-expansion.yml`; fast tier green; dashboard refresh.
- [x] G6-4 Verifier [Sonnet], branch `gate-6`, Actions: tuning sweep k ∈ {2,4,6} × N ∈ {12,16} on `_x`, `_green_cp` (X(N)+FY(N)) →
  formulation lead freezes (N, k) in DECISIONS → judged runs on all X-family cases + summary; `reports/gate-6-evidence.md` part A.
  (G6-4b contingent: A2 spec → tests → build → judge, only if A1 fails at N = 12 and 16.)
  **Done 2026-12-13: Part A FAILS as judged at frozen (12, 2) on `_hgas` (Q3 CT, Q17r, cost); 4/5 pass. Owner question below.**
Re-planned by the PM scrum 2026-12-13 (`reports/scrum-2026-12-13.md`). Order unchanged except the Part A re-judge (G6-4r), which
was placed after G6-9 while d110 was open; owner answered 2026-12-15 (DECISIONS 98), so it moves back to first (Part A first, DECISIONS 93). Every item names the cases it runs or adds.
- [x] G6-5 Builder [Sonnet], branch `gate-6` (C6-1, criterion): build-range speed-up — warm-start the aux range LPs from the main
  solve's basis and cap them (one LP per candidate tech, not per tech-zone, unless the tech is non-unique); measure on `cases/T5b_vres_b`
  (known non-unique range) and `rts_gmlc_x` X(4) in the fast tier, target aux ≤ 5× main solve. Then dispatch `gate5b-expansion.yml`
  `part=x0` (with build ranges on) for `_x,_ret,_hgas,_green,_green_cp,_lcstor`; record run ids in "Next". No LP change (ranges are
  post-solve). Dashboard refresh if `src/capex/` changes.
  **Done 2026-12-13: warm-started + capped aux LPs (F-0.7 amdt 1, DECISIONS 97); `_x` X(4) audit 697 s → 5.7 s (main 10 s); X0r run 49195210269.**
- [x] G6-4r Verifier [Sonnet], branch `gate-6` (owner answered d110, DECISIONS 98: re-freeze **(N, k) = (16, 4)**): dispatch judged
  `xn`+`fy` at n = 16, `shoulder_k = 4` on all six X-family cases, then `gate5b-summary.yml` with that run + X0/X0r run 49195210269;
  judge §3.2 rows; read Rule S on `_green_cp`, C1–C9 / L1 / UNEXPLAINED with the feature on, complexity-ledger row `ts.shoulder`,
  X-family scoreboard baselines at (16, 4); add case `cases/rts_gmlc_x_shoulder` (`_x` at (16, 4)) so the tab shows the feature on;
  evidence A.6; `_hgas` cost miss recorded as a finding. **`_lcstor` X0 failed** in 49195210269 (job ran 3.85 h, failure): record it
  as the C6-1 time-out; `_lcstor` is reported, not judged, unless a later run yields X0. If the re-judge fails, A2 follows as G6-4b1 spec
  (formulation lead, Opus) → b2 tests → b3 build → b4 judge, each its own session.
  **Done 2026-12-16: Part A PASSES at (16, 4) on all five X0-judgeable cases (Q2/Q3/Q15/Q16/Q17r/Q18, no regression, rule S, C1–C9/L1/UNEXPLAINED);
  A2 not needed. `_hgas` cost 5.3× = finding F6-A-1. Evidence A.6; case `rts_gmlc_x_shoulder`.**
Re-planned by the PM scrum 2026-12-16 (`reports/scrum-2026-12-16.md`): Part A passed, so the rest is (C) criteria, (B) GenX, then
review. G6-7 and G6-9 split into one-session halves; order 6 → 7a → 7b → 9a → 8 → 9b → 10 → 11 so
every Actions run (GenX, certificates) finishes before the item that reads it. Every item names its cases; builds stay linear (DECISIONS 77).
- [x] G6-6 Fix item [Sonnet] builder + verifier subagent [Sonnet], branch `gate-6` (C6-3 `_nodal` n = 4 health fail + C6-8 P5 values lost
  under xunit2; DECISIONS 90; both **criteria**): reproduce the `_nodal` n = 4 failing check from the Actions artefact (case
  `cases/rts_gmlc_x_nodal`), fix, verifier writes the judging test from the spec without reading the fix diff; P5 values written to the
  slow-run junit artefact (smoke with `CAPEX_RUN_SLOW=1 CAPEX_SLOW_N=4`, dispatch `part=slow`, record the run id for G6-9b). One session.
  **Done 2026-12-17: `congestion_rent` round-off on an uncongested hour (3.46e-7 vs 1e-7, old denominator 1) → scaled by gross terms
  (F-0.7 amdt 2, DECISIONS 99; worst 5.7e-13); P5 junit kept (xunit1, `-rP`, job summary). Slow run 50189432145.**
- [x] G6-7a Data lead [Sonnet], branch `gate-6` (B): `scripts/convert_genx.py` → new case `cases/genx_3zone` (GenX `1_three_zones`, pinned
  tag + commit, licence recorded, provenance `observed`; annualisation override flagged per gate-6.md §4); our side solves it in the fast
  tier with a smoke test (case appears on the results tab; dashboard refresh). No `src/capex/` feature.
  **Done 2026-12-18: GenX.jl v0.4.5 (c1000b9), GPL-2.0, 10 greenfield candidates / 3 zones / 2 links; ours solves in 2 s (16×72 h): gas CC
  22.4 GW + ct wind 1.66 GW, 4.63 B$/yr; GenX-side settings for G6-7b in `cases/genx_3zone/genx_matched_options.csv`.**
- [x] G6-7b Data lead [Sonnet], branch `gate-6` (B): `.github/workflows/genx-crosscheck.yml` (Julia + GenX pinned, HiGHS, options matched
  per gate-6.md §4, shared 72-h periods, N as a workflow input); dispatch once on `cases/genx_3zone`, record the run id in "Next".
  **Done 2026-12-18: run 50364175543 (push-triggered; GenX v0.4.5, Julia 1.10.14, HiGHS 1.29.1/jll 1.16.1) on our 16 × 72 h periods: OPTIMAL,
  objective 4,629.532251 M$ = ours 4,629,532,250.8 $; builds equal to ours (CC 15,767/6,361/279, ct wind 1,662 MW). Results in `reports/genx-data/n16/`.**
- [x] G6-9a Verifier [Sonnet], branch `gate-6` (C6-9 **criteria**): pre-P15 negative control restored from git history as new case
  `cases/rts_gmlc_x_pre15` (Z^inv = 0, every reduced cost ≥ 0; on the tab); `_hgas` gas burn ≤ base from G6-4r runs 49676351384/49676355053;
  dispatch the `rep`/`tr` certificate runs on Actions (`rts_gmlc_x_rep{2,4,7}`, `_tr{2,4,8}`, run id in "Next"); evidence Part C
  (first half). Placed before G6-8 so the GenX run has time to finish.
  **Done 2026-12-19: `rts_gmlc_x_pre15` X(12) builds nothing (Z_inv 0, rent ≤ cost; r2 LDES a zero-reduced-cost tie); `_hgas` gas burn
  X0 0.9425 × base PASS; `part=cert` run 50520549589 (rep/tr X(12) + pre15 X12/X0). Evidence C.1.**
- [x] G6-8 Verifier [Sonnet], branch `gate-6` (B): read the G6-7b run; comparison script (objective, capacity per tech-zone, mean zonal
  price, energy) on `cases/genx_3zone`; `reports/gate-6-evidence.md` Part B with every difference explained.
  **Done 2026-12-19: Part B PASS — objective equal (4,629,532,250.8 $), all 10 builds within 4e-12 MW (build ranges tight, all unique),
  annual mean zonal price equal (hourly to 2.4e-10 $/MWh), energy by tech-zone equal; cost components equal. `scripts/genx_crosscheck/compare.py`.**
- [x] G6-9b Verifier [Sonnet], branch `gate-6` (`rep`/`tr` certificates read from the G6-9a run = **criterion**; the rest reported; no new
  case): X-family scoreboard baselines at (16, 4) (`status=baseline`,
  `gate=6`); C6-2 ledger hand tables; C6-3 §8 runtime tables; C6-7 `_hgas` n-instability and ranges from X0r run 49195210269; C6-1
  `_lcstor` X0 time-out recorded; G6-6 P5 values. Evidence Part C complete.
  **Done 2026-12-20: rep2/4/7 + tr2/4/8 X(12) certificates PASS (C1–C9, L1, UNEXPLAINED 0; run 50520549589); pre15 X0 negative control PASS;
  X-family baselines at (16, 4) in `reports/scoreboard/` (summary run 50658862342); C6-2 ledger parses; C6-3 tables `reports/gate6-data/c63-runtime.md`;
  C6-7, C6-8 (P5), `_lcstor` time-out recorded. Evidence C.2: every Part C criterion met.**
Re-planned by the PM scrum 2026-12-20 (`reports/scrum-2026-12-20.md`): A, B (judged) and C are met. One gap: the gate-6.md §4
**native-TDR comparison** ("reported, not judged") was never run; added as G6-7c (Sonnet, Actions) so its run is done before G6-11
reads it. Order 7c → 10 → 11. No item adds a `src/capex/` feature; builds stay linear (DECISIONS 77).
- [x] G6-7c Data lead [Sonnet], branch `gate-6` (B, reported only; may be a follow-on after G6-10 per DECISIONS 87): add workflow input
  `tdr=native` to `genx-crosscheck.yml` (GenX TDR on, its own rep periods of the example's default length, GenX's own weights; ours on
  `cases/genx_3zone` with `ts.mode=clustered` at the same total hours), dispatch once, commit `reports/genx-data/tdr/summary.md`
  (objective, builds per tech-zone, mean zonal price, energy) and a short "aggregation-method difference" note in evidence Part B.4.
  No `cases/` or `src/capex/` change (no results refresh); no tolerance judged. If GenX TDR fails in Actions, record the failure and stop.
  **Done 2026-12-21 UTC (run 50709607294, evidence B.4): sample cost ours +1.35%; full-year check of the fleets: ours shoulder off 4,954 M$ /
  6,296 MWh unserved, GenX 4,657 M$ / 355 MWh, ours shoulder on (k = 4) 4,648 M$ / 0 MWh. Next: G6-10.**
- [x] G6-10 Formulation lead [Opus], branch `gate-6`: spec trace `reports/gate-6-spec-trace.md` (incl. the 8 G6-2 ambiguities, F-0.7
  amdts 1–2, the gate-5b.md §8 "presolve on = default" vs code default off, zero-reduced-cost ties in `_pre15`); spec wording fixes only.
  **Done 2026-12-22: code matches F-0.7 + amdts 1–2 except F6-10-1 (`ts.shoulder` check calls the production `select`, so a code-level M23
  passes; X-family (16, 4) selections equal the independent reference, no evidence number changes). F-0.7 amdt 3 (DECISIONS 100) closes the
  8 G6-2 ambiguities, DECISIONS 97 points, pre15 ties; presolve label: no edit (owner question for G6-11).**
- [x] G6-10-fix1 Fix item [Sonnet] builder + verifier subagent [Sonnet], branch `gate-6` (F6-10-1; DECISIONS 90, one session; no new case):
  own selection code in `capex/audit/ts.py` (no call of `capex.ts.shoulder.select`; source reader and `system_net_load` may be shared,
  formulation F-0.7 amdt 3 (4)); verifier writes from amdt 3 (4)–(5) only, without reading the fix diff: code-level M23 (monkeypatch the
  production ranking key) must fail `ts.shoulder` on T6s k = 1, plus T6s-b tie order. Fast tier green; results refresh (audit code changed).
  **Done 2026-12-23: `capex.audit.ts._audit_select` (own sort + greedy, shares only `read_source`/`read_fleet`/`system_net_load`);
  verifier `tests/test_g6_10_fix1.py` 10/10 (code-level M23 on T6s k = 1, 2 now fails `ts.shoulder`; T6s-b tie order; 2 tie-order faults caught).**
- [x] G6-11 PM + markets reviewer [Opus] (≤ 1 subagent), branch `gate-6`: `reports/gate-6-review.md` (one page + decision list gate-6.md §8)
  incl. F6-A-1 `_hgas` cost 5.3×, `ts.shoulder` default on at (16, 4) for X(n) runs, DECISIONS 93(3) lift, `_lcstor` X0 time-out and
  candidate scaling b ≈ 3.4–3.6 (carry to Gate 7?), presolve default, RSS 4,059 MiB vs 4 GB runner, native-TDR result (G6-7c) →
  STATUS: AWAITING_OWNER_REVIEW and push the decision list to Roger.
  **Done 2026-12-23: `reports/gate-6-review.md` — pass with findings: accuracy/no-regression/rule S/certificates PASS at (16, 4), GenX PASS,
  C6 met; §3.5 cost fails on `_hgas` (F6-A-1, waiver asked). Decision list 13 questions; evidence A.7 added (identity, T6s, coverage, tail error).**

## Prep while awaiting owner review (owner-approved 2026-11-25) — branch `prep`, never merged without owner sign-off
Use when STATUS is AWAITING_OWNER_REVIEW, or when the next gate item is already claimed by another run (owner, 2026-11-26). One item per session, in order. Drafts and raw data only:
no changes to `src/capex/`, no gate branch edits except ticking these boxes and the session log.
(Finished and dropped prep items: `reports/plan-archive.md`.)
- [x] P30 Builder [Sonnet], branch `prep`: same probe on `_rep{2,4,7}` and `_tr{2,4,8}` (n = 12) and `_nodal` (n ≤ 12); fit
  t = a·nnz^b per dimension; flag b > 1.5 and LP build > solve. Needs P29 and G5b-2b done; uses the `gate-5b` cases.
- [ ] P31 Data lead [Sonnet], branch `prep`: provenance clean-up — cite (WebSearch, free public sources) every "recalled — verify"
  value: P15 X7–X9 knobs, the `_hgas` 2022 Henry Hub mean, GitHub runner sizes; script lists blank/`verify` provenance cells over
  every `cases/*/`; values unchanged (a cited value > 10% off → "Needs owner") → `reports/drafts/provenance-audit-5b.md`.

## Next

**2026-12-23 P30 done (scheduled, prep):** `reports/drafts/perf-scaling-p30.md` on `prep` (c9cdd14). Local X(12) probe: b > 1.5 on zones
(1.88), candidates (3.10) and nodal (bounds); LP build never > solve (≤ 0.21 s). New for review §5 presolve question: presolve on is 1.06× on
tr2 and slower on tr4 (> 330 s vs 199 s off). Still **no gate work until Roger answers §5**; prep P31 next.

**2026-12-23 G6-11 done (scheduled): STATUS AWAITING_OWNER_REVIEW.** `reports/gate-6-review.md` (markets reviewer Opus subagent): recommend
merge as "pass with findings"; waive §3.5 for `_hgas` (F6-A-1); `ts.shoulder` on at (16, 4) for X(n); lift DECISIONS 93(3) in part
(thermal MW, total cost, VOLL-relative adequacy; storage, per-zone VRE MW, scarcity revenue stay restricted); Gate 7 carries F6-R-1
(upper-tail/scarcity metric), F6-R-2 (robustness), `_lcstor` X0, presolve-on default, GiB memory target. **No gate work until Roger answers
§5 of the review**; prep items P30, P31 meanwhile.

**2026-12-23 G6-10-fix1 done (scheduled):** F6-10-1 fixed — `ts.shoulder` check uses its own selection; code-level M23 caught
(tests/test_g6_10_fix1.py, 10 pass). Fast tier 1465 passed / 0 failed. **Next gate item: G6-11** (PM + markets reviewer, Opus → AWAITING_OWNER_REVIEW).

**2026-12-22 G6-10 done (scheduled):** `reports/gate-6-spec-trace.md`. One code finding, F6-10-1: the `ts.shoulder` health check reuses the
production selection function, so a code-level M23 is not caught (reproduced on T6s). Judged periods are right (X-family (16, 4) = independent
reference, 6/6). Wording: F-0.7 amendment 3 (DECISIONS 100). **Next gate item: G6-10-fix1** (Sonnet, one session), then G6-11 (review →
AWAITING_OWNER_REVIEW). For G6-11: presolve-default question (gate-5b §8 label already read by F-0.6 amdt 1 §4), §7.1.3a limit L1 on greenfield.

**2026-12-20 PM scrum (scheduled):** Gate 6 ~90%: Part A PASS (16, 4), Part B GenX PASS (exact), Part C every criterion met. Added
G6-7c (native-TDR GenX run, reported only). Results tab 37/37 fresh, nothing re-solved, no health fail; USE only in X-family/T3a/T5b_screen
cases by design. G6-7c done 2026-12-21 UTC (evidence B.4). **Next gate item: G6-10** (Opus), G6-11 (review → AWAITING_OWNER_REVIEW, ~Thu Dec 24).

**2026-12-20 G6-9b done (scheduled):** Part C complete (`reports/gate-6-evidence.md` C.2). Criteria met: `rep`/`tr` certificates (6/6 pass,
only `ts.fit` warn), pre15 X0 negative control (Z_inv 0, min margin 1.95e-15), C6-8 P5 values in slow-run logs, C6-1 `_lcstor` recorded
time-out. Baselines: new `gate5b-summary.yml` input `baselines=true` → `scripts/gate5b/g6_baselines.py` → `reports/scoreboard/<run_id>/` +
`history.csv` (6 cases, gate 6, status baseline; `_lcstor` without ref). C6-2: hand tables → `reports/performance-ledger-notes.md`.
For **G6-10** (spec trace): gate-5b.md §8 calls presolve-on "default" but code default is presolve off; zero-reduced-cost ties in pre15
(X12 r2 LDES, X0 1.95e-15). For **G6-11**: `_lcstor` misses X(12) ≤ 60 s and X0 never finishes; candidate scaling b ≈ 3.4–3.6; presolve-on
default question (1.43–2.77× faster, misses the rule on rep7); RSS 4,059 MiB vs "4 GB". **Next gate item: G6-10.**

**2026-12-19 G6-8 done (scheduled):** verifier subagent wrote `scripts/genx_crosscheck/compare.py` (solves ours with build ranges, compares to `reports/genx-data/n16/genx_results/`) → `reports/genx-data/n16/comparison.csv` (53 rows, 0 fail) and tests `tests/test_g6_8_genx_compare.py` (12, 5 s, incl. a perturbation test that must fail). Peak 23,770 MW, load 117.3 TWh: objective diff 1.5e-5 $; capacity max 4e-12 MW; prices MA/CT/ME 34.26/31.19/35.02 $/MWh time-weighted (40.75/37.65/42.09 load-weighted) equal; energy diff 9e-8 MWh. Caveat in Part B: GenX read our periods, demand, availability and fuel prices, so this validates formulation + assembly, not conversion or time aggregation; the native-TDR comparison (reported, not judged, gate-6.md §4) is not yet run — G6-9b/G6-11 to decide whether to dispatch it. Fast tier 1451 passed / 0 failed. **Next gate item: G6-9b.**

**2026-12-19 G6-9a done (scheduled):** new case `cases/rts_gmlc_x_pre15` (git c1ccc5b inputs, F-0.7): X(12) local Z_inv = 0, all 17
candidates at zero, rent ≤ cost (`x_r2_ldes_100h` reduced cost exactly 0 = dual-degenerate tie, noted for G6-10), health only `ts.fit`
warn; tests `tests/test_g6_9a_pre15.py` (5 fast + 3 ci). `_hgas` gas burn via `scripts/gate5b/g6_gas_burn.py` inside `gate5b-summary.yml`
(run 50520551350): X0 250.17 vs 265.43 M MMBtu (0.9425) PASS; X16/FY16 also ≤ base. New `gate5b-expansion.yml` `part=cert` dispatched:
**run 50520549589** (rep2/4/7, tr2/4/8 at X(12), pre15 X(12) + X0; outputs kept). **G6-9b:** dispatch `gate5b-summary.yml` with
`runs=50520549589` (+ the k4 runs if it should not overwrite the k4 files: pass `runs="49676351384 49676355053 49195210269 49144392439
49142117416 49144389268 49142115434 48288057156 48217635751 50520549589"`, `shoulder_k=4`, `n_star=16`) → `reports/gate5b-data/cert.health.txt`;
judge C1–C9/L1/UNEXPLAINED on rep/tr and N1–N4 on pre15 X0. Caution: a summary run with fewer runs rewrites the k4 q/health files
with fewer rows (happened today; restored). **Next gate item: G6-8** (GenX comparison, run 50364175543).

**2026-12-18 G6-7b done (scheduled):** `.github/workflows/genx-crosscheck.yml` + `scripts/genx_crosscheck/` (`make_genx_case.py` writes the
GenX case from the example with every `genx_matched_options.csv` row, Min_Power 0, ramps 1, losses 0, one NSE segment, HiGHS IPM+crossover
at 1e-7, and OUR clustered periods/weights/series (rescaled, VRE < 1e-3 zeroed) as Rep_Periods = N, 72 h, Sub_Weights = w × 72; `run_genx.jl`;
`summarize.py` commits `reports/genx-data/n<N>/`: summary.md, all GenX result CSVs, generated GenX inputs + manifest with sha256, our
small outputs). Triggers: `workflow_dispatch` (input `n_periods`, default 16) and a push to `gate-6` touching the workflow or
`scripts/genx_crosscheck/` (a new workflow cannot be dispatched before it is registered; now registered, id 459614917). **Reference run
50364175543** (push): GenX OPTIMAL, objective 4,629.532251 M$ vs ours 4,629,532,250.8 $; NewCap equal to ours to the MW; NSE 3.24 MWh
(me) as ours. GenX hourly outputs: `genx_results/{power,prices,flow,charge,storage,nse}.csv` (GenX prices = dual / omega, $/MWh).
**Next gate item: G6-9a** (then G6-8 reads this run).

**2026-12-18 G6-7a done (scheduled):** `scripts/convert_genx.py` → `cases/genx_3zone` (GenX.jl tag v0.4.5, commit c1000b9ce47d, tag object
8c3d5a7; GPL-2.0 recorded; data only). Ours at 16 × 72 h: optimal 0.7 s, objective 4.6295 B$/yr; builds gas CC ma 15,767 / ct 6,361 / me 279 MW,
ct wind 1,663 MW, no solar or batteries; 3 MWh USE (me, one hour); health 35 pass / 1 warn (`ts.fit`, 16-period fit) / 0 fail, UNEXPLAINED 0.
Annualisation overridden by GenX Inv+FOM $/MW-yr (`cfix_override_*`, flagged). Not expressible here: GenX non-UC `Min_Power` and ramp
limits (applied by GenX even with UCommit 0) — **G6-7b must set Min_Power 0 and ramps 1** in its GenX copy, plus every row of
`cases/genx_3zone/genx_matched_options.csv` (UCommit 0, NetworkExpansion 0, losses 0, CO2Cap 0, MinCapReq 0, one NSE segment at 50,000,
our 16 periods with Timesteps_per_Rep_Period 72). Source registry for this case is case-local (`cases/genx_3zone/sources.csv`) so the
shared `data/common/sources.csv` stayed unchanged (it hashes into every case). Tests `tests/test_genx_3zone_case.py` (9, 3 s); fast tier
1434 passed. Results tab: `genx_3zone` added; `rts_gmlc_px`, `_px_cp` still code-stale from before (not re-run: 5–7 min solves).
**Next gate item: G6-7b.**

**2026-12-17 G6-6 done (scheduled):** `_nodal` n = 4 health fail reproduced locally (solve 322 s): only `congestion_rent` failed,
3.46e-7 > 1e-7 on uncongested hour p002 t18 (Σμf 4e-8 $/h, Σπ(−inj) −3.8e-7 from terms of 6.1e5 $/h) — round-off judged against
max(1,|Σμf|) = 1. Denominator now max(1, Σ|π·inj|, Σ|μf|) (formulation §7.4a.6, F-0.7 amdt 2, DECISIONS 99): worst 5.7e-13, pass.
C6-8: `junit_family = xunit1`, slow job `pytest -rP` + `P5` lines to the job summary (readable from the job log; artifact blobs are
not reachable from sessions). Slow run **50189432145** (`_x,_hgas,_lcstor`) → G6-9b reads P5 from its job logs
(`gh api repos/rlueken1/capex-model/actions/jobs/<id>/logs | grep "P5 "`). Verifier tests `tests/test_g6_6_fix.py` (9). **Next gate item: G6-7a.**

**2026-12-16 PM scrum:** G6-7 and G6-9 split (G6-7a/b, G6-9a/b); results tab 35/35 fresh, no health fail. **Next gate item: G6-6.**

**2026-12-16 G6-4r done (scheduled):** re-judge at (16, 4) — fy run 49676351384, xn 49676355053, summary 49679889848. All five
X0-judgeable cases pass every accuracy row (worst Q16 0.0036%, `_hgas` CT 807 vs 754 MW within 75; USE_FY = USE_X0 within 14 MWh);
rule S exact on `_green_cp`; C1–C9/L1/UNEXPLAINED clean on every run. Cost §3.5 fails on `_hgas` only (5.3×/2.9×; F6-A-1 for G6-11).
`gate5b-summary.yml` now writes `<case>.k<k>.health.txt`. New case `cases/rts_gmlc_x_shoulder` on the results tab. Complexity-ledger
row `ts.shoulder` written. Per-run scoreboard rows at (16, 4) left to G6-9. **Next gate item: G6-6** (`_nodal` n = 4 health fail + P5 junit fix).

**Owner live 2026-12-15: d110 approved (DECISIONS 98)** — re-freeze `ts.shoulder` at (16, 4), re-judge all six. G6-4r moved up to
the next gate item (before G6-6). X0/X0r run 49195210269: five cases OK, `_lcstor` X0 failed (3.85 h) → recorded C6-1 time-out.

**2026-12-13 G6-5 done (scheduled):** build ranges warm-start from the main basis by primal simplex on one HiGHS instance, skip
bound-implied extremes, cap each aux solve at max(30 s, 2× main) (formulation F-0.7 amdt 1, DECISIONS 97). `rts_gmlc_x` X(4): audit
697 s → 5.7 s, ranges equal within 5e-8 MW. Dispatched `gate5b-expansion.yml` `part=x0`, `x0_ranges=true` on all six X-family cases:
**run 49195210269** (X0 + X0r incl. `_lcstor`). A later session (G6-9 / G6-4r) reads it via `gate5b-summary.yml`; if X0r timed out in
a job, record it as the C6-1 time-out. Next gate item: G6-6.

**2026-12-13 PM scrum:** items re-planned (G6-4r moved after G6-9; cases named per item). Results tab: 3 code-stale
Gate 5 cases (`rts_gmlc`, `_px`, `_px_cp`) refreshed. d110 still open. Next gate item: G6-5.

**Answered 2026-12-15 (DECISIONS 98, option (a)) — was: Needs owner (blocking G6-4b / Part A re-judge; `reports/gate-6-evidence.md` A.5):** A1 frozen at (N, k) = (12, 2) (DECISIONS 96)
passes `_x`, `_ret`, `_green`, `_green_cp` but fails `_hgas` (Q3 CT 589 vs 754 MW, Q17r 2.34×, solve 3×). Diagnostics: k = 4 fixes every
`_hgas` accuracy row; (16, 4) is the only pair passing accuracy on `_x`, `_green_cp`, `_hgas`; `_hgas` cost fails at every k > 0.
Options (a) owner re-freezes at (16, 4) and all six are re-judged [recommended]; (b) keep FAIL and build A2 (G6-4b); (c) (a) then A2 if needed.

**2026-12-13 G6-4 done (scheduled):** sweep + freeze (DECISIONS 96) + judged runs + evidence Part A (A.1–A.5). Summary workflow is now
k-aware (`shoulder_k` input → `reports/gate5b-data/<case>.k<k>.q.txt`). Still to read for Part A: Rule S on `_green_cp`, C1–C9/L1/UNEXPLAINED
with the feature on, complexity-ledger row `ts.shoulder`. Next gate item: G6-5 (C6-1 build-range speed-up), independent of the owner answer.

**2026-12-12 G6-3 done (scheduled): `ts.shoulder` A1 built (`src/capex/ts/shoulder.py`, config F-0.7 gating, health check `ts.shoulder` +
info `ts.shoulder_short`, `nl_tail_err_h@<r>`, `periods_meta.shoulder`); code version F-0.7; six judged X-family cases bumped to F-0.7;
`gate5b-expansion.yml` inputs `shoulder_k` (comma list, matrix dim for xn/fy; labels/artifacts get `.k<k>`/`-k<k>` only for k > 0) and
`shoulder_hours`. G6-2 xfails lifted; verifier subagent fixed the k=0 identity comparator (nested version masking). Load-only smoke at N=12:
`_x` k=2/4/6 coverage 0.44/0.60/0.71, `_green_cp` 0.38/0.57/0.74. Next: G6-4 — dispatch `gate5b-expansion.yml` on `gate-6` with
`part=xn`, `cases=rts_gmlc_x,rts_gmlc_x_green_cp`, `n_values=12,16`, `shoulder_k=2,4,6`, then `part=fy` per N (n_star=12 and 16) with the same k list.
Complexity-ledger row for `ts.shoulder` still to write (G6-4 evidence).**

**2026-12-12 G6-2 done (scheduled): `tests/test_g6_shoulder.py` + `tests/g6lib.py` (25 pass, 19 strict xfail until G6-3, 15 ci/slow), Q17r in `g5b6b_q.py`. Spec ambiguities for the G6-3 builder / G6-10 trace: `periods_meta.shoulder` key names, M23/M24 hook (emulated via `capex.run.load_case` wrap), `ts.shoulder_short` location, Q17r C^fix_pk from outputs, X-family six = `_x,_ret,_hgas,_green,_green_cp,_lcstor`, C(n*) = `rts_gmlc`. Next: G6-3 (builder, Sonnet).**

**2026-12-12 G6-1 done (owner live "start it now"): formulation F-0.7 `ts.shoulder` §7.1.3a, T6s, M23–M24 (DECISIONS 95). Next: G6-2 (verifier tests from F-0.7, Sonnet).**

**Owner 2026-12-11: gate-6.md approved (DECISIONS 94).**

**2026-12-11 G6-0 done:** `docs/gates/gate-6.md` drafted; STATUS: AWAITING_OWNER_REVIEW (criteria approval, §9 questions 1–14).
C6-4 read: n = 24 passes Q16 on all five judged cases (0.25–0.59%); n = 16 does not help `_x`/`_ret`/`_hgas` (~3% regret);
Q17 as written fails everywhere; proposed Q17r (scaled to Q3) passes n = 24 on 3/5. **Next: owner approves gate-6.md; then G6-1
(F-0.7 spec, formulation lead Opus).** Proposed items G6-1..G6-11 are in gate-6.md §7; PM writes them here after approval.
Prep meanwhile: P30, P31.


**Owner live 2026-12-11 (DECISIONS 93):** Gate 5b approved as "done with documented failure"; merged into `main` (f27a7a0); `gate-6`
created from `gate-5b`. C6-4 dispatched: `gate5b-expansion.yml` `part=fy` at n_star = 16 and 24 on `gate-6`: n=16 run 48784472764, n=24 run 48784499039 (each FY job up to ~2 h). Gate 5b
items and notes archived in `reports/plan-archive.md`. (G6-0 done, see above.)
