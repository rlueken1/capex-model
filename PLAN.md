# PLAN

STATUS: AWAITING_OWNER_REVIEW
CURRENT GATE: 10 (priced imports for the one-zone backcast; data only, no model feature) — criteria frozen 2026-12-28 (`docs/gates/gate-10.md`, DECISIONS 176; the scrum may still reorder the gates after it); branch `gate-10` (from `gate-14`). **The live PLAN.md is on `gate-10`.**
GATE 10: review done 2026-12-28 (`reports/gate-10-review.md`, DECISIONS 177): C10-1, C10-3 pass; C10-2 (one check), C10-4 fail as documented failures; no blocking finding; CI green on `ec7f16c`. **Awaiting the owner: 3 yes/no questions.**
GATE 14: closed by rule (DECISIONS 168, 175) 2026-12-28: all four criteria pass, no blocking finding open, CI green on `c40968c`; review `reports/gate-14-review.md`; merged into `main` 2026-12-28 (scheduled run)
GATE 13: approved by owner 2026-12-28 as "pass with one documented failure" (DECISIONS 174, yes to both: C13-3 49 filled load hours; C13-5 not judged, moved to C14-1); merged into `main` 2026-12-28 (owner live, DECISIONS 171)
GATE 9: approved by owner 2026-12-27 as "pass with one documented failure" (DECISIONS 170, yes to all 3: Q21 fails on the alternate year at X(16, 4)); merged into `main` 2026-12-27 on owner instruction (live session)
GATE 8: approved by owner 2026-12-25 as "pass with findings" (DECISIONS 145, yes to all 14); merged into `main` 2026-12-25 on owner instruction (live session)
GATE 7: approved by owner 2026-12-24 as "pass with findings" (DECISIONS 120, all 12 as recommended); merged into `main` 2026-12-24 on owner instruction (live session)
GATE 6: approved by owner 2026-12-23 as "pass with findings" (DECISIONS 101, yes to all 13); merged into `main` 2026-12-23 on owner instruction (live session)
GATE 5b: approved by owner 2026-12-11 as "done with documented failure" (DECISIONS 93: LP correct; n=12 build accuracy FAILED, Q3/Q16/Q17); merged into `main` 2026-12-11 on owner instruction (live session)
GATE 5: approved by owner 2026-12-01 (DECISIONS 80, yes to all 11); merged into `main` 2026-12-01 on owner instruction (live session)
GATE 4: approved by owner 2026-11-28 (DECISIONS 61, 62); merged into `main` 2026-11-28 on owner instruction (live session)
GATE 3: approved by owner 2026-11-27 (DECISIONS 54); merged into `main` 2026-11-27 (8ba64d2) on owner instruction (live session)
GATE 2: approved by owner 2026-11-27 (DECISIONS 42); merged into `main` 2026-11-27 on owner instruction (live session)
GATE 1: approved by owner 2026-11-26 (DECISIONS 33, 37); merged into `main` 2026-11-26 on owner instruction
GATE 0: approved by owner 2026-11-24 (DECISIONS 26–30); merged into `main` 2026-11-24 on owner go-ahead

## Gates (criteria in docs/gates/; a gate that passes closes itself, the owner rules on failures — DECISIONS 168)
**Order from here (owner, 2026-12-27, DECISIONS 168): finish Gate 9 → Gate 13 (PJM one-zone data slice) → Gate 14 (scoreboard v0, fixed-fleet backcast with the
model as it stands) → then Gates 10, 11, 12, 12a in the order the backcast errors call for (the scrum proposes the order with the error table), → 15 onward.**
Gate numbers are unchanged. "12a before 14" (DECISIONS 62) no longer holds: Gate 14 gives the baseline that 12a must improve.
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

## Gate 8 work items — branch `gate-8` (from `gate-7`, 2026-12-24, DECISIONS 120)
Scope: PLAN gate table row 8 (myopic/rolling foresight with T7f and a regret report; per-year re-clustering vs shared periods vs
full-chronology multi-year RTS-GMLC; GenX multi-stage 3-zone cross-check; ledger rows `my.foresight`, `my.ts`, `my.eoh`) plus the Gate 7
carries (DECISIONS 120(4)): F7-R-1 N_y = 4 stress solve ≤ 30 min or root cause + ruling; F7-R-2 Q20 on storage-heavy and alternate-year
cases; F7-R-3 Q19 for candidate storage by tech at system level; F7-R-4 X-family FY baselines refreshed under presolve on once; C7-P C7-2
judge (N_y = 6, b) read. Rules: builds linear (DECISIONS 77); a non-feature finding is fixed and tested in one session (DECISIONS 90);
every feature has a switch, ablation identity test and complexity-ledger row. Criteria approved (DECISIONS 122); items per gate-8.md §10, strictly in order.
- [x] G8-0 Formulation lead [Opus], branch `gate-8`, ≤ 1 subagent: draft `docs/gates/gate-8.md` from gate row 8,
  `docs/drafts/multi-year-design.md` and (if done) `docs/drafts/gate-8-outline.md` (P34): foresight modes (myopic, rolling; T7f closed
  form; regret vs perfect foresight), `my.ts=per_year` vs shared vs full-chronology, `my.eoh`, GenX multi-stage cross-check, and the
  carries F7-R-1..R-4 + C7-P with tolerances; work items G8-1…; decision list → STATUS: AWAITING_OWNER_REVIEW (criteria approval) and
  push the questions to Roger. Done 2026-12-24: `docs/gates/gate-8.md` drafted (F8-0-1..5, toys T8b–g, 15 owner questions; DECISIONS 121).
- [x] G8-1 Builder [Sonnet] + verifier subagent [Sonnet], branch `gate-8`, Actions (F7-R-4, not a feature; gate-8.md §7): all six
  X-family cases at (16, 4), FY and X0 re-solved under the presolve-on default once; Q2/Q3/Q15/Q16/Q17r/Q18/Q20 recorded as the new
  accepted baselines, degenerate zone split noted per file; no other change in that commit.
  Done 2026-12-24 burst: baselines `12e5966` (DECISIONS 124); verifier tests in G8-1v.
- [x] G8-2 Formulation lead [Opus], branch `gate-8`: F-0.9 — §7.0.11 foresight (F8-0-1..3, checks g1–g3, outputs), §7.0.12 `per_year`
  (F8-0-4), §7.0.5 perpetuity (F8-0-5), toys T7f, T8b–T8g; data-schema (`load_hourly_by_year.csv`, `periods_by_year.csv`,
  `foresight_chain.csv`, `regret.csv`, `stranded.csv`); benchmarks rows G8 (C8-2 vs X0^my, GenX per stage, cross-evaluation, Q19 by tech); DECISIONS.
  Done 2026-12-24 burst: F-0.9 `4563886` (DECISIONS 125).
- [x] G8-3 Verifier [Sonnet], branch `gate-8`: foresight tests from F-0.9 (T7f, T8b–d, g1–g3, mutations); strict xfail until code exists. Done: `220dad9` (DECISIONS 129).
- [x] G8-4 Builder [Sonnet], branch `gate-8`: `my.foresight` in `src/capex/` (window loop, fixed cost-0 columns, chain/eval/regret, outputs); fast tier green. Done: `4efe8b2` (DECISIONS 130).
- [x] G8-5 Verifier [Sonnet], branch `gate-8`: `per_year` + `perpetuity` tests (T8e–g, mutations); strict xfail until code exists. Done: `0d005b1` (DECISIONS 131).
- [x] G8-1v Verifier [Fable]: tests judging the F7-R-4 baseline files (DECISIONS 90 pair of G8-1). Done: `8c6c7ce`, 94 pass (DECISIONS 132).
- [x] G8-10v Verifier [Fable]: tests for `q19_by_tech` from the F7-R-3 criterion (pair of G8-10). Done: `d6534eb`, 20 pass (DECISIONS 132).
- [x] G8-6 Builder [Sonnet], branch `gate-8`: `my.ts = per_year`, `load_hourly_by_year`, perpetuity fix in `src/capex/`. Needs G8-4 toys passing. Done: `abd289e` (DECISIONS 133).
- [x] G8-7 Data lead [Sonnet], branch `gate-8`: `rts_gmlc_x_my_shift` (+`_shift_1z`), GenX multi-stage converter (confirm example dir at v0.4.5
  or q11 fallback), convention table, `genx-multistage.yml`.
  Done 2026-12-24 burst: shift cases, `genx_3zone_ms*`, conventions.md (DECISIONS 126).
- [x] G8-8 Verifier, branch `gate-8`, Actions: C8-1 foresight (part A, DECISIONS 136) + C8-2 shared/per_year vs X0^my, `my.eoh` ledger rows, evidence A–D (part B, burst `f5afaf3`…`3e3e789`; stale claim closed by the owner-live session 2026-12-25, DECISIONS 142).
- [x] G8-9 Verifier [Sonnet], branch `gate-8`, Actions: GenX multi-stage judge (myopic per stage, perfect DDP bracket, cross-evaluation); evidence E. Done: `c1073f3`…`fb494c7` (DECISIONS 134).
- [x] G8-10 Builder [Sonnet], branch `gate-8`, Actions: F7-R-1 stress solve study (solver options only), F7-R-2 Q20 re-judge (+ diagnosis), F7-R-3 Q19 by tech; performance ledger.
  Done 2026-12-24 burst: F7-R-1/R-2 not met (root cause + ruling), F7-R-3 pass (DECISIONS 127); verifier tests in G8-10v.
- [x] G8-2a Formulation lead [Fable]: F-0.9 amendment 1 — wording for F8-3-n, F8-4-n, F8-5-n (DECISIONS 129–131). Done: `34a83bd` (DECISIONS 135).
- [x] G8-4f Builder + verifier (DECISIONS 90): stopped-chain fixes F8-2a-1..3 + fixed-column label. Done by the burst session (`4ac2472`, `e787e37`, `1b05143`; 22 tests pass); stale claim closed by the owner-live session 2026-12-25 (DECISIONS 143).
- [x] G8-10b Builder + verifier (non-feature, solver option): HiPO on `pjm_scale_synth`; F7-R-1 PASS at N_y = 4 (212 / 250 s); HiPO = IPX at N_y = 1, 2; N_y = 4 pair not run. Done by the burst session (`54def71`…`bbb07a6`); stale claim closed by the owner-live session 2026-12-25 (DECISIONS 144).
- [x] G8-11 Formulation lead [Fable + 3 Opus subagents], branch `gate-8`: spec trace `reports/gate-8-spec-trace.md` (A1–A10 for the three blocks). Done 2026-12-25 owner-live: 152 clauses, 126 MATCH, 8 MISMATCH, 14 GAP; LP matches F-0.9, no evidence number moves (DECISIONS 138).
- [x] G8-11-fix1 Builder [Fable main + 2 Sonnet builders] + verifier subagent [Sonnet] (DECISIONS 90), branch `gate-8`: F-0.9 amendment 2 (§7.0.16) — trace findings A-1..A-7, C-1, B-4, B-6 fixed; wording A-8, B-3, B-5, B-7, B-8, C-2, C-3. Done 2026-12-25 owner-live: `c657743`-family commits, verifier `tests/test_g8_11_fix1.py` 18 pass (14 failed pre-fix); fast tier 2179 passed / 0 failed (DECISIONS 139).
- [x] G8-11-fix2 Verifier [Sonnet], branch `gate-8`, Actions: C8-1 judge check J11 (PF and evaluation LP health, `my.regret_runs`); C8-1 artifacts re-judged (run 51704985099): J11 PASS on all four RTS chains (0 fail of 44/31 rows PRM off, 47/32 PRM on); synthetic n/a (regret off). Gap tests: perpetuity × myopic (T7f, T8b), `per_year` × myopic (T8f). Done 2026-12-25 owner-live (DECISIONS 140).
- [x] G8-11-fix3 Verifier [2 Sonnet subagents], branch `gate-8` (tests only): `test_g8_11_fix3_perpetuity.py` (perpetuity × PRM T7q, storage T2b, FOM > 0 with n/L 5/5, 10/5, 3/15) and `test_g8_11_fix3_per_year.py` (two-year `T6_365day_ld` toy, VRE fleet changes by year; periods follow each year's fleet). All pass, no code finding. Done 2026-12-25 owner-live. Still open (review note for G8-12): wrong-fleet seeded mutant, storage chain closed-form stranded rent, fail sides of g1(iv)/g2/g3.
- [x] G8-11-fix4 Verifier [Sonnet], tests only: `test_g8_11_fix4_gaps.py` — `per_year` first-year-fleet mutant caught by `my.ts_year`; fail sides of g1(iv)/g2/g3 (health `fail`, nonzero exit); storage-chain stranded rent closed form. 20 pass. §7.0.16 item 4 wording corrected (`valid` is the fingerprint flag). Done 2026-12-25 owner-live.
- [x] G8-12 PM [Fable] + markets and consulting reviewers [Opus] + rigor audit [Sonnet], branch `gate-8`: `reports/gate-8-review.md` (pass with findings; 14 yes/no decisions), `reports/gate-8-evidence.md` assembled A–G → **AWAITING_OWNER_REVIEW**. Done 2026-12-25 owner-live (DECISIONS 141). Conditions for the merge: CI green on head; burst session ticks G8-8, G8-4f, G8-10b.

## Gate 9 work items — branch `gate-9` (from `gate-8`, 2026-12-25, DECISIONS 145)
Scope: PLAN gate table row 9 (reserves + ORDC-style shortage pricing on RTS-GMLC; ledger) plus the Gate 8 carries (F7-R-2 / Q20, DECISIONS
101(3) restrictions, M8-7 price ranges) and the approved follow-ups DECISIONS 145 (10)–(14). Items G9-1… are listed in gate-9.md and enter
this list when the owner approves the criteria.
- [x] G9-0 Formulation lead [Opus], branch `gate-9`: `docs/gates/gate-9.md` drafted (products: 10-min spin per area, then + regulation-up
  + flex-up; two-step ORDC as bounded slack, deepest step unbounded; toys T9*; 15 owner questions, all recommended yes) →
  STATUS: AWAITING_OWNER_REVIEW (criteria approval). Done 2026-12-25 owner-live (DECISIONS 146).
- [x] G9-F13 Data lead [Sonnet]: `rts_gmlc_x_my_shift2` (+`_shift2_1z`): net-load peak moves to winter from 2030 (inside the reported years);
  PRM cases labelled "mixed-vintage ELCC/IRM" (DECISIONS 145 (12), (13)). Done 2026-12-25; fast tier 2232 passed.
- [x] G9-F14 Verifier [Sonnet]: `scripts/g8/setter_shares.py` + test + `gate8-setters.yml` (dispatch-only; price-setter share by technology
  for multi-year runs, DECISIONS 145 (14)). Done 2026-12-25. **Not yet run**: a dispatch-only workflow must be on `main` first (next merge), then
  dispatch with `judge_run=51685381910` (artifacts expire 2027-01-23).
- [x] G9-F10 Formulation lead [Opus] + builder [Sonnet] + verifier [Sonnet] (DECISIONS 145 (10)): `unrecovered.csv` (was `stranded.csv`) with `net_usd`, `cost_usd`, `non_unique`; `unrecovered_summary.csv`; F-0.9 amendment 3 §7.0.17 items 1–4. Done 2026-12-25 owner-live (DECISIONS 147).
- [x] G9-F11 Formulation lead [Opus] + builder [Sonnet] + verifier [Sonnet] (DECISIONS 145 (11)): `ts_fit_by_year.csv` and warn-only health row `ts.fit_year` under `shared` + `load_hourly_by_year`; §7.0.17 items 5–8. Done 2026-12-25 owner-live (DECISIONS 147). `_shift_1z`: warn, 2040 net-load peak −5.13 %.
- [x] G9-F13b (= G9-15) Verifier [Sonnet], Actions run 51720349304: shared vs per_year vs X0^my on `rts_gmlc_x_my_shift2` (+`_1z`). Done 2026-12-25 (DECISIONS 152; `reports/gate9-data/c82s2/judge_run51720349304.md`): **`shared` fails in 2030 and 2035 (Q16 7.5 % / 9.5 %; 26–33 GWh unserved on the full chronology against 1.8–2.0); `per_year` passes Q2, Q16, Q17r every reported year and fails only Q3 in 2030.** `my.ts` default = question (7) of the Gate 9 review.
Criteria approved (DECISIONS 148); items per gate-9.md §10, in order (G9-7 data may run beside the spec and tests):
- [x] G9-1 reporting carries (decisions 10, 11, 12, 14): done as G9-F10, G9-F11, G9-F13, G9-F14 above (DECISIONS 146, 147). Left under G9-8: dispatch `gate8-setters.yml` once it is on `main`.
- [x] G9-2 Builder [Sonnet] + verifier [Sonnet] (audit, no feature): `run.json` `price_range` (mean price at the low, solver and high ends of non-unique hours; energy, and reserve records from G9-6) and the per_year audit re-derivation (trace B-2: mutants b, c, d caught). Done 2026-12-25 owner-live (DECISIONS 151). **Finding F9-2-1, verifier test left failing in CI:** an hour whose load exactly equals a capacity step is classed `TIE_AT_BOUND` with no `price_lo`/`price_hi`, so its non-unique price is not counted → G9-2-fix1.
- [x] G9-2-fix1 Formulation lead [Opus] (rule) + builder [Sonnet] (DECISIONS 90; the judging test exists and fails until fixed: `tests/test_g9_2_price_range_b2.py::test_kinked_hour_gives_the_hand_interval[between_units]`): give `TIE_AT_BOUND` hours (and any other class whose price is non-unique) their `price_lo`/`price_hi` in `price_setter` — spec rule in §4/§4.1 first; also say in §4.1 where "the summary" prints the three means. Done 2026-12-25 scheduled run: F-0.10 amendment 1, F-0.10 cases only (DECISIONS 154); fast tier 2486 passed / 0 failed.
- [x] G9-3 Formulation lead [Opus]: F-0.10 — §7.3 `reserves.*` in full (rows `res_req`, `res_head`, `res_ramp`, `res_st_head`, `res_st_soc`, `res_online`; keys `reserves.enabled`, `.online_proxy`, `.products`, `.curve`), class `RESERVE_ORDC`, toys T9a–j (checked by scratch LP except the T9j(a) byte identity), schema, benchmarks Q20i/Q21. Done 2026-12-25 owner-live (DECISIONS 149; findings F9-3-1..11).
- [x] G9-4 Verifier [Sonnet]: toys `cases/T9a`–`T9e`, `T9g`–`T9i` (+ fixtures in `tests/g9_toys.py`) and `tests/test_g9_4_reserves.py` from the F-0.10 spec, with the verifier's own reference LP. Done 2026-12-25 owner-live: 172 tests pass on the built code; two expectations corrected by the verifier after its own LP (B9-6-1, B9-6-2; DECISIONS 150). Not covered: T9f (`online_proxy`, G9-12), the T9j(a) golden set, multi-zone behaviour.
- [x] G9-5 Builder [Sonnet]: `reserves.enabled` core — `src/capex/reserves/` (loader, variables, rows `res_req`, `res_head`, `res_ramp`, `res_st_head`, `res_st_soc`, objective, reserve prices); code version F-0.10; eight `cases/*_res` (generator `scripts/make_rts_gmlc_res_cases.py`, default S1 + O2). Done 2026-12-25 owner-live (DECISIONS 150); reserves-off LP and outputs unchanged on six cases.
- [x] G9-6 Builder [Sonnet]: `reserves.enabled` audit — `src/capex/audit/{reserves,reserve_setter}.py`, class `RESERVE_ORDC`, rents and certificates with reserve revenue, outputs, reserve price ranges. Done 2026-12-25 owner-live (DECISIONS 150): all G9-4 tests pass; smoke `rts_gmlc_res` 65 s, health clean, **no hour with a reserve price** (spin never binds on the fixed fleet without `online_proxy`).
- [x] G9-7 Data lead [Sonnet]: `cases/raw/rts_gmlc_reserves/` (requirements, eligibility and capability, ORDC O2/O8, provenance), generator `scripts/make_rts_gmlc_reserves.py`, 57 tests. Done 2026-12-25 owner-live. The loader rejects unknown tables, so the `*_res` case folders are created with the builder item (G9-5/G9-8).
- [x] G9-8 Builder [2 Sonnet subagents]: `gate9-reserves.yml` + `scripts/g9/res_run.py` (parts `smoke`, `all` = 37 jobs, `judge` placeholder); timing study `reports/gate9-data/reserves/timing_study.md`. Done 2026-12-25 owner-live (DECISIONS 153); smoke run started by push (4 jobs: `rts_gmlc_x_lcstor_1z` and `rts_gmlc`, each off and S1/O2). **Findings:** the solve is the slow stage (`res_head` rows cannot be presolved into bounds; 1-zone presolved rows 208k → 733k): `rts_gmlc_res` solve 3.2–4.1 × the base locally (budget 2 ×), `_lcstor_1z_res` not solved locally under simplex, IPX or HiPO. **Left for G9-9/G9-10:** read the smoke run; start part `all` only after G9-2-fix1; alternate-year `_res` variant, S3 + proxy and VRE-eligible sensitivity entries are not in the matrix yet; which `_res` cases the results tab shows.
- [x] G9-9 Verifier [Sonnet], Actions: judge script and C9-1, C9-2; Q20i code. Done 2026-12-25 scheduled run (DECISIONS 155): `scripts/g9/res_judge.py`, `scripts/g9/q20i.py`, `res_run.py --delta-mw/--pk-from`, part `c912`; evidence run 51833868721, judge 51835213115 (`reports/gate9-data/reserves/judge_run51833868721.md`). **C9-1 and C9-2 pass but are vacuous: no hour with λ>0 under S1 or S3; Z_off = Z_S1 = Z_S3.** C9-5 budgets missed on these cases (S3 RSS 5.07–5.54 GiB > 5.0; S3 solve 6–9 × off > 4 ×; S1 solve 2.8–3.6 × > 2 ×). Not run: S3 + proxy (G9-13/14), VRE-eligible sensitivity (no VRE capability data).
- [x] G9-8a Formulation lead [Opus] (owner, DECISIONS 157): spec F-0.10 amendment 2 — exact pooling of identical units per zone (default on, all
  cases; identity rules, output naming), graded reserve tie-break cost ε, `res_ramp` as bounds where single-column, spin-only gate criteria
  (gate-9.md §6 amendment); toys for pooling identity and ε.
  Done 2026-12-26 scheduled run (DECISIONS 160): formulation §7.3.16 — `pool.identical` (F-0.10 cases; 155 → 105 and 146 → 104 resources), `reserves.tiebreak_eps` 0.01 graded
  (judged cost Z^net; priced hour λ > 0.025), `reserves.ramp_form: bound`; gate-9.md §6 amendment 2 (spin only); toys T9k–T9n checked by scratch LP. Five rulings for the gate review.
- [x] G9-8b Builder [Sonnet] + verifier subagent [Sonnet] (tests from the spec): implement G9-8a; Z identical with pooling on vs off on the Gate 8
  golden set; re-time `rts_gmlc_res` and `_lcstor_1z_res` on Actions (smoke) against DECISIONS 153.
  Done 2026-12-26 scheduled run (DECISIONS 161): `src/capex/pool.py`, tie-break cost, ramp bounds; verifier `tests/test_g9_8b_amendment2.py` (303 tests); fast tier 2790 passed / 0 failed.
  Pooling on = off: Z equal below 1e-13 on eight RTS cases (155 → 105 resources). Local timing `rts_gmlc_res` full year: pooling + bounds 1.9 × off (inside budget);
  **with the tie-break cost 3.4 × (ε alone slows the solve 29.5 → 164 s), finding F9-8b-1.** Actions timing run (part `smoke`, 14 jobs) started by this push: **read it under G9-8c/G9-10**.
- [x] G9-8c Builder [Sonnet] + verifier subagent [Sonnet] (owner, DECISIONS 158; runner only, no `src/capex/` feature): `scripts/g9/res_run.py` solves a
  fixed-fleet full-year run block by block in parallel when no linked storage has capacity (else monolithic); Z and outputs equal to the monolithic
  run on `rts_gmlc_x_lcstor_1z` FY within 1e-9; timing recorded.
  Done 2026-12-26 scheduled run (DECISIONS 162): `scripts/g9/blocks.py`, `--blocks auto|off`; verifier `tests/test_g9_8c_blocks.py` (117 + 9 `ci` pass). Local: `rts_gmlc_res` S1 solve 48.7 → 4.3 s,
  total 70.3 → 24.7 s; `_lcstor_1z` FY(12) 8.2 → 4.1 s; Z equal to 1.6e-15. Falls back with linked storage, `inter_period: all` (C9-2 R0) or free builds. Actions part `blocks` read (run 51998154082): all four pairs solved by 122 blocks, Z rel ≤ 5.2e-16, no price differs; S1 solve 31 → 3.3 s and 29 → 3.2 s.
  G9-8b smoke read (run 51994578700): expansion case all three measures 459 s = 2.14 × off (as built 980 s); fixed fleet 2.19 ×; 58 priced reserve hours on `_lcstor_1z_res`.
- [x] G9-8d Formulation lead [Opus] (rule) + builder [Sonnet] + verifier subagent [Sonnet] (DECISIONS 158): warm start from a stored basis (on from off;
  ±1 MW from base) as a solver option, results identical; timing recorded.
  Done 2026-12-27 scheduled run (DECISIONS 163): formulation §7.3.16 D.2; `src/capex/warm.py`, `res_run.py --warm-from` (`basis.npz` always written), workflow part `warm`; verifier
  `tests/test_g9_8d_warm.py` (189 tests pass). Local: 12-period expansion case S1 from off 37,561 → 4,778 iterations (solve 14.8 → 1.3 s); fixed fleet full year 55 → 6.4 s; +1 MW 38.7 → 2.3 s; Z equal to 4.5e-16.
  **Finding F9-8d-1:** matching by label alone gave no gain (capacity rows are `res_head` with reserves on); twin row labels `res_head` ↔ `gen_max` added to the rule. Actions part `warm` started by the push: **read it under G9-8e/G9-10**; G9-10/G9-11 runs must pass `--warm-from` to gain.
- [x] G9-8e Builder [Sonnet] + verifier subagent [Sonnet] (DECISIONS 158; no LP change): reserve audit data once per run, vectorised price-setter
  components, compact writing of large tables; canonical outputs hash-identical; stage times before/after.
  Done 2026-12-27 scheduled run (DECISIONS 164): `src/capex/cells.py` (fast identical CSV writer), fingerprint, price-setter rows and islands, reserve audit data kept on the solve.
  Local `rts_gmlc_res` full year S1 by blocks: audit 4.2 → 1.45 s, write 6.9 → 2.0 s, total 20 → 11 s. Verifier `tests/test_g9_8e_identity.py` (pins from `ac265f4`, 41 cases, 1,920 tests pass): every output byte-identical, LPs equal.
  Not built (change what is written): skip the dual tables the runner deletes; compress or thin the dual tables.
  G9-8d Actions part `warm` read (run 52047650264, DECISIONS 163 addendum): expansion case S1 from off solve 506 → 31.7 s, total 527 → 52 s (0.21 × the off run); results equal.
Tags (DECISIONS 168): `after: <ids>` = prerequisites; no tag = needs every earlier item ticked. The scrum sets the tags and carries what no criterion needs.
- [x] G9-10 Verifier [Sonnet], Actions: C9-3, C9-4, Q21; evidence D, E. `after: none` Done 2026-12-27 scheduled run: judge run 52168636232 (all 45 jobs in), `reports/gate-9-evidence.md` D, E.
  **C9-3 items 6, 8, 9 pass on all four cases; Q21 passes on three (+4.1 %, 0.0 %, 0.0 %) and fails on the `_x` alternate year (+17.5 % against 15 %); C9-4 passes** (reserves never priced with the PRM on).
- [x] G9-10a Builder + verifier subagent (DECISIONS 90; C9-4 myopic evidence): `pool.identity` false alarm in myopic windows after the first (window ELCC compared with the case's first year). Done 2026-12-27 scheduled run: `src/capex/audit/pools.py` compares with the window's own first year; verifier `tests/test_g9_10a_pool_windows.py` (8 tests, catch the old code; also `rolling`).
  Actions part `c94` run 52156647474: all five multi-year jobs green, myopic health pass.
- [x] G9-11 Verifier [Sonnet], Actions: F7-R-2 re-judge (Q20i, O2/O8, shoulder settings); restriction verdict. `after: G9-10` Done 2026-12-27 scheduled run: part `f7r2` (run 52170995802), judge 52171721999, evidence F; `scripts/g9/f7r2.py`, 29 tests.
  **Range narrower with the ORDC: yes (width 0.305 → 0.140 on `_lcstor`). Scarcity revenue stays restricted at X(16, 4): the alternate year fails Q20i (a) (0.278) and Q21 (+17.5 %); with shoulder k ≥ 6 it passes both (Q21 0–1 %)** → review question.
- [x] G9-12 Verifier [Sonnet]: `online_proxy` tests (T9f, identity). Done 2026-12-27 scheduled run: `cases/T9f` (reference LP agrees with the spec: Z 16,644,000, λ = ν = 20), `tests/test_g9_12_online_proxy.py` (39 tests: 15 pass now, 24 strict xfail until G9-13).
  For G9-13: set `BUILT = True` there, drop the `proxy_not_built` row in `test_g9_4_reserves.py`, accept an explicit `off`, add `min_load_frac` to the pool key (§7.3.16 A.2 item 4).
- [x] G9-13 Builder [Sonnet]: `online_proxy`. `after: none` Done 2026-12-27 scheduled run: `res_online` rows, ν in the audit, reserve class `ONLINE`, set `S1p` + workflow part `proxy` (4 jobs, not started); all 39 G9-12 tests pass, off = byte-identical.
  Local: Z_off ≤ Z_S1 ≤ Z_S1+proxy on `px`, `px_cp`, C(12) (proxy +0.3 to +0.5 %; reserve priced in every hour; health 49/49). For G9-16: §7.3.13 `MARGINAL_UNIT` reads hν ≤ tol (corrected); gap — hours set jointly by `res_online` units and a `KINK` have no energy class (19 of 250 random toys, none on RTS).
- [x] G9-14 Verifier [Sonnet], Actions: proxy runs, ledger rows. `after: G9-12, G9-13` Done 2026-12-27 scheduled run: part `proxy` run 52182900994, judge 52183571615, evidence C and G; ledger rows written. **C9-1 items 1, 2, 3 pass with S1 + proxy** (cost +0.3 to +0.5 %, reserve priced in every hour, 1.9–2.5 M$/yr); keep rule met.
  For G9-17: C9-5 size and memory pass, time passes only if the warm-started run counts (R0 cold 3.78 ×); proxy reserve price non-unique in about 1,800 h; proxy C(12) Q12 storage cycles 20 % (not judged).
- G9-15 = G9-F13b above (done, DECISIONS 152).
- [x] G9-16 Formulation lead [Opus]: spec trace `reports/gate-9-spec-trace.md` (A1–A10). `after: G9-13` Done 2026-12-27 scheduled run: 167 clauses, 148 MATCH, 8 MISMATCH, 11 GAP; **the LP matches F-0.10 (rows rebuilt independently from the tables), no finding moves a judged result**; all 19 findings carried.
- [x] G9-17 PM + markets and consulting reviewers [Opus]: `reports/gate-9-review.md` (pass with one documented failure; no blocking finding; 3 owner questions) → **AWAITING_OWNER_REVIEW**. Done 2026-12-27 scheduled run (DECISIONS 169).
  On yes to question 1: merge `gate-9` to `main`, open `gate-13`, then dispatch `gate8-setters.yml` (`judge_run=51685381910`, before 2027-01-23).

## Gate 13 work items — branch `gate-13` (from `gate-9`, 2026-12-27, DECISIONS 170)
Scope: PLAN gate table row 13 (PJM one-zone data slice, e.g. Dominion 2023; daily hub gas; fleet with provenance and the estimation hierarchy). At most 5 criteria, each tied to a client question or a backcast number (DECISIONS 168).
- [x] G13-0 Formulation lead [Fable] + data lead [Opus]: `docs/gates/gate-13.md` frozen 2026-12-28 (Dominion zone 2023; C13-1 fleet vs Market Monitor capacity, C13-2 characteristics + the case runs, C13-3 hourly series, C13-4 fuel prices, C13-5 actual DA LMP). `after: none`
  Keyless public sources found for everything except the day-ahead LMP (free PJM key: Needs owner).
- G13-0a carried 2026-12-28 (no Gate 13 criterion needs it; see "Carried to a later gate").
- [x] G13-0b Verifier, Actions (DECISIONS 145 (14), review K9-12): `gate8-setters.yml` run 52189318862 read 2026-12-28 → `reports/gate9-data/setters_run52189318862.md`. `after: none`
  RTS multi-year: gas sets the price in 97–98 % of hours without the reserve margin (unserved 0.1 %); with it combined cycle 80–95 %, no unserved hours; `UNEXPLAINED` 0 everywhere.
- [x] G13-1 Data lead, Actions: seven sources downloaded and pinned (EIA-860, EIA-923, EIA-930 sub-region, Henry Hub daily, N3045VA3, NRC status, LBNL solar 5.1 GB); `reports/gate13-data/sources.md`. `after: G13-0`
  For G13-4: the EIA-930 Dominion series has 49 empty hours (C13-3 allows 24 filled). `eia.gov` is reachable from the workspace; the old request header was refused (fixed).
- [x] G13-2 Data lead: zone map and fleet tables of `cases/pjm_dom_2023` (C13-1); Market Monitor Table 12-1 transcribed with page numbers. `after: G13-1` Done 2026-12-28: `cases/raw/pjm_dom_2023/` (zone map 473 plants, 0 unassigned; fleet 822 generators, 30,021 MW at year end), `reports/gate13-data/fleet.md`.
  Table 12-1 transcribed 2026-12-28 (owner live; page 672). **First attempt of C13-1: total +6.7 % (band ±5 %) and solar +29.3 % (band ±10 %) miss; combined cycle −0.9 %, gas CT +1.6 %, coal +2.4 %, nuclear −0.4 % pass.**
- [x] G13-3 Data lead: unit characteristics by the estimation hierarchy with back-test; fuel prices (C13-2 data part, C13-4). `after: G13-2` Done 2026-12-28: `cases/pjm_dom_2023/` resources and fuel prices, `reports/gate13-data/units.md`. Heat rate observed for 99 % of fossil MW, back-test 8.1 %, 0 blank cells.
  Gas, second attempt (owner, DECISIONS 172; scaled to in-zone receipts): annual mean 3.81 against 3.70 $/MMBtu, +3.0 % (first attempt −11.8 %). G13-4 assembles the case files (hourly fuel prices, `case.yaml`, in-year entry and retirement).
- [x] G13-4 Data lead: hourly load, solar, wind, hydro, nuclear availability (C13-3). `after: G13-2` Done 2026-12-28: the case is complete and loads; `reports/gate13-data/hourly.md`. Solar worst month −0.45 %, wind and hydro 0.0 %, peak +0.3 % against PJM's report.
  **Load: 49 filled hours against 24 allowed (EIA-930 is empty on the two clock-change days), and no second source for 2023 energy without the PJM key.**
- G13-5 carried into the review as "not judged" 2026-12-28 (scrum; see "Carried to a later gate"): it waits only for the owner's `PJM_DATAMINER_KEY` secret and no longer holds G13-7.
- [x] G13-6 Verifier, Actions: judge `scripts/g13/judge.py` (40 tests), full-year run, `reports/gate-13-evidence.md`. `after: G13-3, G13-4` Done 2026-12-28, Actions run 52228447857: **C13-1 pass on the second attempt (units at 69 kV and above; total −0.7 %, solar −7.8 %), C13-2 pass (health pass, `UNEXPLAINED` 0), C13-4 pass; C13-3 fails on load (49 filled hours; energy not judged)** until G13-5 reads PJM metered load.
  For G13-7: accept or reject the 69 kV comparison rule and the 0.025 MW availability floor (evidence, "What the review must accept"). The run prints `PJM_DATAMINER_KEY set: false`: G13-5 still waits for the owner.
- [x] G14-0 Formulation lead [Fable] + data lead [Opus subagent]: `docs/gates/gate-14.md` frozen 2026-12-28, checked by the PM (4 criteria: C14-1 actual prices and load, C14-2 price rows, C14-3 generation rows, C14-4 error table by candidate gate from 6 data-only runs). `after: none`
  **EIA publishes the 2023 hourly day-ahead prices and Dominion load without a key (7,584 of 8,760 h, August absent): Gate 14 can be scored without the PJM key.** C14-1 is subject to the owner's answer at G13-7. Routes: `reports/gate14-data/routes.md`.
- [x] G13-7 PM [Fable] + markets and consulting reviewers [Opus]: `reports/gate-13-review.md` → **AWAITING_OWNER_REVIEW**, 2 yes/no questions (close with C13-5 moved to Gate 14; accept 49 filled load hours). `after: G13-6`
  C13-1, C13-2, C13-4 pass, C13-3 fails on one number, C13-5 not judged; no blocking finding. PM rulings: 69 kV rule accepted as a screen only, 0.025 MW floor accepted.

## Gate 14 work items — branch `gate-14` (from `gate-13`, 2026-12-28, DECISIONS 174)
Scope and criteria: `docs/gates/gate-14.md` (frozen; C14-1 actual prices and load, C14-2 price rows, C14-3 generation rows, C14-4 error table by candidate gate). Every error is a baseline; no model feature. Gate 13 reviewer findings to take in: `reports/gate-13-review.md` §4.
- [x] G14-1 Data lead: reference numbers checked against the PDF pages in Actions run 52319272348 (all as frozen; Table 3-54 is on p. 197); deflator 97.503 (was a recalled 97.64); inputs (a)–(d) in `cases/raw/pjm_dom_2023/g14/`, 0 blank provenance cells; net import 18.9 TWh (16.3 % of load); CO2 adder 6.1 $/MWh at a combined cycle.
  Report `reports/gate14-data/inputs.md` (one yes/no for the review: hydro derate in run (c)). `after: none`
- [x] G14-2 Builder: `capex.scoreboard.actual` (rows of benchmarks §8.1), `scripts/g14/score.py` (route B reader, mask, local-hour join), `make_sens.py`, `run_all.py` (six runs + `reports/gate-14-error-table.md`); done by hand: six runs health pass, UNEXPLAINED 0, 158 rows each in `reports/scoreboard/g14/`.
  Baseline M1.1 error 9.31 $/MWh; imports −1.32, CO2 +2.06 (worse), residual in run (e) 10.90. Route A reader carried; the Actions run is G14-3's (one command: `run_all.py`). `after: G14-1`
- [x] G14-3 Verifier: judge `scripts/g14/judge.py` (own recomputation, 39 tests), Actions run 52324797228: **C14-1 PASS** (Jan–Sep mean −2.2 % of ±3 %), **C14-2 PASS** (0 of 107 rows missing, 0 disagree, second run identical), **C14-3 PASS**.
  One builder fix on the way (`n_obs` on M3.1 rows). `reports/gate-14-evidence.md`. `after: G14-2`
- [x] G14-4 Verifier: `scripts/g14/judge_c4.py` (own recomputation of all six runs, their input changes and every table number; 32 tests), Actions run 52342781753: **C14-4 PASS** (attempt 2).
  Attempt 1 failed: runs (c), (e) also derated 320 landfill-gas, waste and wood units; fixed in session (DECISIONS 90), run (e) residual 10.90 → 10.66 $/MWh. `reports/gate-14-evidence.md`. `after: G14-2, G14-3`
- [x] G14-5 PM [Fable] + markets and consulting reviewers [Opus]: `reports/gate-14-review.md`: four criteria pass; one blocking finding (the Gate 10 and 12 numbers are price-level effects) taken into the table and withdrawn; **closed by rule**, merged into `main`, `gate-10` opened.
  Reviewers: Gate 10 first on structure (16 % of load imported, 4.92 $/MWh congestion), 11 then 12a, 12 last; gas price level settled first. `after: G14-4`

## Gate 10 work items — branch `gate-10` (from `gate-14`, 2026-12-28, DECISIONS 175)
- [x] G10-0 Formulation lead [Fable] with the data lead, checked by the PM: `docs/gates/gate-10.md` frozen 2026-12-28 (4 criteria: C10-1 two gas levels, C10-2 boundary case with F = 0 = island, C10-3 who runs against EIA-923, C10-4 price guard). `after: none`
  The rest of PJM is a second zone at the actual hourly Western Hub price behind one link (limit = cited PJM transfer limit, never fitted); input tables only. Routes: `reports/gate10-data/routes.md`.
Scope and criteria: `docs/gates/gate-10.md` (frozen). Hub prices and hourly prices of boundary runs are never committed. No change in `src/capex/`.
- [x] G10-1 Data lead: gas level `V` as `scripts/g10/gas_v.py` (any copy of the case; mean 3.2618 against 3.2616 $/MMBtu); island at `V` run and scored by hand: health pass, `UNEXPLAINED` 0, 158 rows; `I-R` equals the Gate 14 baseline (C10-1 by hand). `after: none`
  M1.1 error 9.31 → 8.88 $/MWh, with the mean error removed 8.39 → 9.13; combined-cycle error +28.9 → +30.3 pp. `reports/gate10-data/gas.md`.
- [x] G10-2 Data lead, Actions run 52364837813: **F = 5,164 MW** (Dominion CETL, 2025/2026 planning parameters, Table 2 p. 4 and workbook C57; the 2023/2024 and 2024/2025 workbooks publish only "more than 989" and "more than 3,231.5", not a limit). `after: none`
  Boundary rows in `cases/raw/pjm_dom_2023/g10/` (load 11,000 MW, market resource 22,000 MW; no price table); checked with synthetic prices: health pass, F = 0 equals the island. `reports/gate10-data/boundary.md`.
- [x] G10-3a Builder: `scripts/g10/make_boundary.py` (hub prices read in the job; 1,224 filled hours), `score.py` scores zone `dom` only; by hand with the actual prices: F = 0 gives all 158 island rows, difference 0.0 (C10-2). `after: G10-2`
  At F: health pass, `UNEXPLAINED` 0, net import 17.3 TWh; the link is at its import limit in 4,255 hours. `reports/gate10-data/boundary.md` §4.
- [x] G10-3b Builder: `scripts/g10/run_all.py` (8 runs + hub predictor, `reports/gate-10-error-table.md`, rows in `reports/scoreboard/g10/`), by hand once, 11 min. Builder's reading: **C10-3 pass** (CC error +31.4 → +5.0 pp at `R`, +33.3 → +16.0 at `V`, bar 16.7; flips at F/2); **C10-4 fail** (M1.1 5.75 / 4.88 against bar 3.77: the link is at its limit in more than half of the hours). `after: G10-1, G10-3a`
  **C10-2 at gas `V`: 11 generation rows of F = 0 differ from the island (≤ 0.14 pp)**: the remainder days 30–31 December go to another block when the hub price is a feature; same LP, same dispatch per block. No defect to fix in `scripts/`; for the judge and the review.
- [x] G10-4 Verifier (Opus, builder's code not read): `scripts/g10/judge.py` + 36 tests; Actions run 52389949837: **C10-1 PASS, C10-2 FAIL** (F = 0 at gas `V`: 11 of 179 rows off by ≤ 0.14 pp, remainder-day weight), **C10-3 PASS** (margin 0.65 pp at `V`; flips at F/2), **C10-4 FAIL** (5.76 / 4.88 against 3.77 $/MWh). `after: G10-3b`
  No defect found and no second attempt allowed to change F: both go to the review as documented failures. `reports/gate-10-evidence.md`.
- [x] G10-5 PM (Fable) + markets and consulting reviewers (Opus): `reports/gate-10-review.md`; both agree with all four verdicts, blocking none; **not closed: C10-2 and C10-4 are documented failures, 3 questions to the owner**. `after: G10-4`
  PM rulings: gas series stays `R` with `V` beside; boundary kept default off (ledger row); all findings carried.

## Needs owner
- **Gate 10 review, waits for the owner (sent 2026-12-28; `reports/gate-10-review.md` §3; recommendation yes to all):** (1) accept C10-4 (link at its limit half the year; M1.1 5.76 / 4.88 against 3.77 $/MWh) as a documented failure and close Gate 10? (2) accept the one failed check of C10-2 (remainder-day weight, 11 rows ≤ 0.14 pp) as a documented failure? (3) next gate 15 (PJM single node) before 11 and 12a?
- **Taken as recommended, owner may overrule (DECISIONS 173, 176; sent 2026-12-28):** Gate 10 is a data-only gate (priced boundary at the Western Hub price); losses, hurdles, interfaces and link expansion go to Gate 20.
- **Only the owner can do this (asked 2026-12-28, yes given, DECISIONS 172):** add the repository secret `PJM_DATAMINER_KEY` (free PJM account) and send PJM the internal-use confirmation. It no longer holds the Gate 13 review (scrum 2026-12-28); Gate 14 closed without it (route B); it is needed for August and the full-year re-score.
- Section 11 of the Market Monitor report (Tables 11-6, 11-8, for C13-5) is read with the key item.

## Carried to a later gate (DECISIONS 166–168; one line each, restorable)
- Gate 10 reviewer findings M10-1..M10-6, K10-1..K10-6 (`reports/gate-10-review.md` §5: monthly imports, hourly limit instead of the emergency limit, neighbouring-zone prices, spot-like gas shape, remainder-day carrier block, seasonal outages, coal under-run, storage throughput; `docs/client-questions.md` gate numbers): no Gate 10 verdict moves. Restore in the gates listed there (G10-5, 2026-12-28).
- G10-0 (2026-12-28), gate-table row 10 cut: `tx.losses`, `tx.hurdle`, `tx.interfaces`, `tx.expansion` (link builds) not built; no Gate 14 error or client question before Gate 20 needs them. Restore in Gate 20 (PJM zonal) or the first study that asks build against transmit.
- G10-0 (2026-12-28): hourly net imports imposed as quantities (EPA hourly data + nuclear status + modelled rest; covers 56 % at most). Restore if Gates 11 / 12a must be judged on one-zone prices before Gate 15. Daily spot gas index: no keyless source.
- Gate 14 reviewer findings M14-1..M14-10, K14-1..K14-10 (`reports/gate-14-review.md` §4: gas series, hourly priced imports, Bath County, hydro double count, seasonal outages, upper tail, summer, Mount Storm, client-questions wording): no Gate 14 verdict moves. Restore in the gates listed there (G14-5, 2026-12-28).
- G14-5 (2026-12-28): Gate 14 baseline rows not appended to `reports/scoreboard/history.csv`. Restore with the full-year re-score (PJM key) or Gate 15's regression rule.
- G14-4 (2026-12-28): M6.3 in runs (d), (e) keeps the removed solar plants in the EIA-923 total (builder −18.87 / +2.50 TWh, judge −21.33 / +0.05; reported row, the table prints the baseline only); `sens_c_outages.csv` `case_mw` still counts the non-fossil units of three classes; outage rates not re-read from the page by the judge. No verdict moves. Restore in the Gate 15 case rebuild.
- G14-2 (2026-12-28): route A actuals reader (PJM Data Miner `da_hrl_lmps`, `hrl_load_metered`) not built: it cannot be run without the key and route B closes the gate. Restore as Gate 15's first item, or at once when a job log prints `PJM_DATAMINER_KEY set: true` (`scripts/g14/score.py` `read_route_b` is the shape to copy). Rows are not appended to `reports/scoreboard/history.csv` until the judged Actions run.
- G14-1 (2026-12-28): Yorktown 3 can run January–May in the case though EIA-923 shows zero 2023 generation; combustion-turbine variable cost, flat within-month hydro, the `load_meta.csv` label of the 49 filled hours, Bath County's 24,000 MWh and 79 % not sourced; EPA fuel CO2 factors recalled. No Gate 14 verdict moves. Restore in the Gate 15 case rebuild (`reports/gate14-data/inputs.md` §4).
- Gate 13 reviewer findings M13-1..M13-11, K13-1..K13-15 (`reports/gate-13-review.md` §4: gas level 3.81 against 3.26 $/MMBtu, Bath County and the daily spread, 2,103 MW below 69 kV, Roanoke Rapids hydro, CT variable cost, Yorktown 3, load provenance flag, wording): no Gate 13 verdict moves. Restore in Gate 14 items G14-1 and the error-table text (G13-7, 2026-12-28).
- G13-5 PJM Data Miner pull inside an Actions job (never committed or uploaded), the C13-5 check, metered load as the second source of C13-3 (data lead, Actions): waits only for the owner's secret. Restore as the first item of the current gate the moment a `gate13-judge` log prints `PJM_DATAMINER_KEY set: true` (scrum 2026-12-28).
- Results tab does not show `pjm_dom_2023` (scrum 2026-12-28): `export_dashboard.py` runs the case as one LP and the run fails in the workspace with no error text; the gate's `scripts/g13/run_case.py` solves it by blocks in 11 s. Restore in Gate 14 if its criteria need the case on the tab (a lighter variant in `scripts/dashboard_cases.yaml` or the block runner).
- Deleted (scrum 2026-12-28): idle sessions re-dispatching `gate13-judge` every two hours to read the key flag (three runs, 06:42–10:42 UTC). The review session reads it once. Restore: never; the owner's "key is in" message or the next scrum triggers the check.
- Gate 13 judge findings (G13-6, 2026-12-28; `reports/gate-13-evidence.md`): 1,520 MW of distribution-connected solar may be both in the fleet and netted from metered load; 30–31 December are represented by 24–26 December; 10 new solar plants without EIA-923 generation; weak back-test classes. Restore in Gate 14 (scoreboard settings).
- F7-R-2 battery ±1 MW test (power and energy) for lifting storage value/MW (gate-9.md §7, third bullet): not run; the restriction stays. Restore when the scarcity restriction lifts (G9-11, 2026-12-27).
- G9-16 trace findings A-1..A-7, B-2..B-12 (audit labels, tolerances, wording, test gaps; `reports/gate-9-spec-trace.md`): no judged result moves. Restore with the gate that next touches reserves or storage rents (G9-16, 2026-12-27).
- G9-16 B-1: no price-setter class for an hour set by `res_online` units at a reserve `KINK` (health fails; 0 h on the RTS fixed-fleet proxy runs). Restore before `online_proxy` is used in an expansion run, or drop with the proxy at Gate 11.
- G13-0a `my.ts` default `per_year` for new multi-year cases, existing cases pinned to `shared`, spec line first (owner decision, DECISIONS 170 (3); formulation lead rule + builder + verifier subagent, DECISIONS 90): Gates 13–14 are single-year and add no multi-year case. Restore before the next new multi-year case is made (2026-12-28).
- Gate 13 scope left out by G13-0 (gate-13.md §1): PJM reserve requirement and ORDC data (M9-6, M9-8, K9-8) → the gate that scores reserve prices; CEMS unit-level heat rates → if Gate 14 M6.2 points at heat rates; years 2022/2024 and ATB candidates → Gates 15–19 (G13-0, 2026-12-28).
- Gate 9 reviewer findings M9-1..M9-10, K9-1..K9-12 (`reports/gate-9-review.md` §5: PJM requirement and ORDC data, price series, price cap, shoulder setting k and hours apart, cost split): Gates 13–17 as listed there (G9-17, 2026-12-27).

## Prep while awaiting owner review (owner-approved 2026-11-25) — branch `prep`, never merged without owner sign-off
Use when STATUS is AWAITING_OWNER_REVIEW, or when the next gate item is already claimed by another run (owner, 2026-11-26). One item per session, in order. Drafts and raw data only:
no changes to `src/capex/`, no gate branch edits except ticking these boxes and the session log.
(Finished and dropped prep items: `reports/plan-archive.md`.)
- [x] P30 Builder [Sonnet], branch `prep`: same probe on `_rep{2,4,7}` and `_tr{2,4,8}` (n = 12) and `_nodal` (n ≤ 12); fit
  t = a·nnz^b per dimension; flag b > 1.5 and LP build > solve. Needs P29 and G5b-2b done; uses the `gate-5b` cases.
- [x] P31 Data lead [Sonnet], branch `prep`: provenance clean-up — cite (WebSearch, free public sources) every "recalled — verify"
  value: P15 X7–X9 knobs, the `_hgas` 2022 Henry Hub mean, GitHub runner sizes; script lists blank/`verify` provenance cells over
  every `cases/*/`; values unchanged (a cited value > 10% off → "Needs owner") → `reports/drafts/provenance-audit-5b.md`.
- [x] P33 Verifier [Haiku], branch `prep`: read the judge job of C7-2 run 51566029986 (`gh api .../runs/51566029986/jobs`, then the
  judge log): record N_y = 6 solve / health / RSS, fitted b over {1,2,4,6} and {2,4,6}, and the C7-2 verdict as a draft addendum
  `reports/drafts/g7-c72-judge.md` (numbers only from the log; no gate-branch edits except this tick). Condition of gate-7 review item (4).
- [x] P34 dropped 2026-12-24 (owner q15, DECISIONS 122): superseded by `docs/gates/gate-8.md`.
- [x] P35 Builder [Sonnet], branch `prep`: probe a HiPO-enabled HiGHS build (from source in Actions) on `pjm_scale_synth` N_y = 4; report time vs IPX 42.6 min (DECISIONS 127(1)).
- [x] P36 Data lead, branch `prep`: three EIA files (hourly day-ahead prices for zones and hubs, hourly load) pinned by hash, not committed; coverage by month in `reports/drafts/gate14-sources.md`. Market Monitor and RGGI numbers are transcribed in G14-1 (PDFs, hosts refused here).

## Next

**2026-12-28 (scheduled, 22:41 UTC) G10-5 done: Gate 10 review written, STATUS AWAITING_OWNER_REVIEW.** No gate work until the owner answers the three questions (`reports/gate-10-review.md` §3). On "yes" in a live session: record the answers in DECISIONS.md, merge `gate-10` into `main`, open `gate-15` (or `gate-11` if he says no to question 3) and draft its criteria (DECISIONS 171). Prep list: no open item, so scheduled runs skip.

**2026-12-28 (scheduled, 20:41 UTC) G10-4 done: C10-1 and C10-3 pass, C10-2 and C10-4 fail in Actions.** Next claimable: **G10-5** (gate review, PM Fable + two reviewers). It cannot close by rule: it ends in AWAITING_OWNER_REVIEW with at most 3 yes/no questions (accept C10-4 and C10-2 as documented failures; what the next gate should be, given that the link binds half the year).

**2026-12-28 (scheduled, 20:41 UTC) G10-3b done: all runs and the error table by one command.** Next claimable: **G10-4** (verifier: `scripts/g10/judge.py` from gate-10.md, ≤ 40 tests, one step in `gate13-judge`, dispatch on `gate-10`). Expect C10-4 to fail and C10-2 to fail at gas `V` on the remainder-day weight; neither is fixed by changing F, the fill rule or the size of `pjm_rest` (frozen), so the review (G10-5) will most likely end in AWAITING_OWNER_REVIEW.

**2026-12-28 (scheduled, 20:41 UTC) G10-3a done: boundary builder and zone filter; F = 0 equals the island exactly.** Next claimable: **G10-3b** (runs `B-R`, `B-V`, hub predictor, nine-month M6.2, F/2 and 2F, error table by one command).

**2026-12-28 (scheduled, 18:41 UTC) G10-2 done: F fixed at 5,164 MW, boundary rows committed.** Next claimable: **G10-3a** (builder: `scripts/g10/make_boundary.py` from the rows of `cases/raw/pjm_dom_2023/g10/`, hub prices read in the job, zone filter in scoring, F = 0 identity); the verifier's tests for G10-4 may start beside it.

**2026-12-28 (scheduled, 18:41 UTC) G10-1 done: gas level `V` built and scored on the island.** Next claimable: **G10-2** (transfer limit in Actions, boundary rows), then G10-3a. G10-3b applies `gas_v.py` to the boundary case for `B-V`.

**2026-12-28 (scheduled, 18:41 UTC) G10-0 done: Gate 10 criteria frozen.** Claimable side by side: **G10-1** (gas level `V`, in the repo) and **G10-2** (transfer limit from PJM's documents in Actions; boundary rows). For the scrum: behind a price boundary Gates 11 / 12a show in generation, not price (gate-10.md §1).

**2026-12-28 (scheduled, 16:41 UTC) G14-5 done: Gate 14 closed by rule, merged into `main`; `gate-10` opened.** Next claimable: **G10-0** (criteria for Gate 10, frozen without owner approval; the scrum may reorder Gates 10, 11, 12a, 12 first).

**2026-12-28 (scheduled, 16:41 UTC) G14-4 done: C14-4 passes in Actions (second attempt).** All four criteria pass. Next claimable: **G14-5** (gate review; closes by rule if no reviewer blocks and CI is green).

**2026-12-28 (scheduled, 14:41 UTC) G14-3 done: C14-1, C14-2, C14-3 pass in Actions.** Next claimable: **G14-4** (verifier judges the six runs and the error table, C14-4; the same Actions job already runs them — `gate13-judge`, dispatch on `gate-14`), then **G14-5** (gate review; closes by rule if C14-4 passes).

**2026-12-28 (scheduled, 14:41 UTC) G14-2 done.** Next claimable: **G14-3** (verifier: judge from gate-14.md and benchmarks §8.1, own recomputation; Actions run of `scripts/g14/run_all.py` — `gate13-judge.yml` takes no script argument, so the judge item adds the two steps there: download the three EIA files inside the job, run, judge).

**2026-12-28 (scheduled, 14:41 UTC) G14-1 done.** Next claimable: **G14-2** (builder: `scripts/g14/score.py`, `make_sens.py`, error table; inputs in `cases/raw/pjm_dom_2023/g14/`). G14-3's tests may start beside it.

**2026-12-28 Gate 13 approved (owner live, DECISIONS 174, "Yes" = yes to both questions of gate-13-review.md §3):** `gate-13` merged into `main`; branch `gate-14` opened from `gate-13`. **Next claimable: G14-1** (data lead: reference numbers, sensitivity inputs). The PJM key is needed only for August and a full-year re-score.

**2026-12-28 (scheduled, 12:41 UTC) G13-7 done: Gate 13 review → STATUS: AWAITING_OWNER_REVIEW.** Owner answers `reports/gate-13-review.md` §3 (two questions, both recommended yes). No gate work until then; prep P36 is done (EIA files pinned); no prep item is open.

**2026-12-28 (scheduled, 12:41 UTC) G14-0 done: Gate 14 criteria frozen.** A keyless EIA copy of the hourly prices and load exists (7,584 h), so Gate 14 no longer waits for the PJM key; cut from gate-table row 14: outages and imports as model inputs (one data-only run each), demand response, forced periods, clustered scoring, M2/M4/M5. Next claimable: G13-7 (review); prep P36 is open.

**2026-12-28 (scrum, 11:46 UTC) Gate 13 goes to its review now; nothing waits for the key.** Claimable, in this order: **G14-0** (Gate 14 criteria, frozen without owner approval), then **G13-7** (review; with the key still missing it ends in AWAITING_OWNER_REVIEW with at most 3 questions). While the owner's answer is out: prep P36. Report: `reports/scrum-2026-12-28.md`.

**2026-12-28 (scheduled, 05:10 UTC) G13-6 done: C13-1, C13-2, C13-4 pass; C13-3 fails on load until PJM metered load is in.** Nothing else is claimable: G13-5 waits for the owner's `PJM_DATAMINER_KEY` secret (the judge run prints whether it is set; re-dispatch `gate13-judge` to check), G13-7 (review) needs G13-5.

**2026-12-28 (owner live) owner answers recorded (DECISIONS 172).** Table 12-1 is in; gas rescaled to in-zone receipts (+3.0 %). Next claimable: G13-6 (judge; one second attempt is open for C13-1: EIA counts 1,199 MW more solar than the Market Monitor, mostly small plants on distribution systems). G13-5 waits for the PJM key. Still open for the review: C13-3 load (49 filled hours, no energy second source).

**2026-12-28 (scheduled) G13-4 done: `cases/pjm_dom_2023` is complete and loads.** Next claimable: G13-6 (verifier: judging script, full-year run in Actions, evidence). G13-5 waits for the PJM key. Open for the review: C13-1 (Table 12-1, Needs owner), C13-3 load (49 filled hours; energy second source), C13-4 gas (−11.8 %).

**2026-12-28 (scheduled) G13-3 done.** Next claimable: G13-4 (hourly series and case assembly; solar and nuclear files need an Actions job). For the review (G13-7): C13-4 gas −11.8 % — documented failure, or a second attempt scaled to the in-zone receipts cost (recommended: second attempt, it uses only EIA-923 data already in the case).

**2026-12-28 (scheduled, 02:41 UTC) G13-2 done except Table 12-1 (Needs owner).** Fleet and zone map of the Dominion zone are in `cases/raw/pjm_dom_2023/`. Next claimable: G13-3 (unit characteristics, fuel prices) and G13-4 (hourly series), side by side.

**2026-12-28 (scheduled, 00:41 UTC) G13-0 done: Gate 13 criteria frozen.** Same session: G13-0b read, G13-0a carried, **G13-1 done (all sources downloaded and pinned).** Next claimable: G13-2 (zone map and fleet; EIA files can be read in the workspace), then G13-3 and G13-4 side by side. Owner: PJM Data Miner key for G13-5.

**2026-12-27 Gate 9 approved (owner live, DECISIONS 170, "Yes to all" = yes to the 3 questions of gate-9-review.md §3):** `gate-9` merged into `main`; branch `gate-13` opened from `gate-9`. **Next claimable: G13-0** (Gate 13 criteria), G13-0a (`my.ts` default), G13-0b (read the price-setter share run).

**2026-12-27 (scheduled, 23:11 UTC) G9-17 done: Gate 9 review → STATUS: AWAITING_OWNER_REVIEW.** Owner answers `reports/gate-9-review.md` §3: (1) accept the Q21 documented failure and close Gate 9 [yes]; (2) count the warm-started run for C9-5 time [yes]; (3) `my.ts = per_year` default for new multi-year cases [yes]. No gate work until then; no prep item is open.

**2026-12-27 (scheduled, 23:06 UTC) G9-16 done: spec trace, LP matches F-0.10, findings carried.** Next claimable: G9-17 (gate review; every other item is ticked or carried).

**2026-12-27 (scheduled, 22:55 UTC) G9-14 done: C9-1 passes with S1 + `online_proxy`; Gate 9 ledger rows written.** Next claimable: G9-16 (spec trace), then the review G9-17.

**2026-12-27 (scheduled, 21:50 UTC) G9-13 done: `reserves.online_proxy` built.** Next claimable: G9-14 (verifier: proxy runs on Actions, C9-1 order with the proxy, ledger rows) and G9-16 (spec trace); then the review G9-17.

**2026-12-27 (scheduled, 21:20 UTC) G9-11 done.** F7-R-2: the ORDC narrows the peaker-rent range (yes); restrictions stay at the frozen X(16, 4) because of the alternate year, which passes Q21 and Q20i at every larger shoulder setting. **For G9-17 (one of the ≤ 3 owner questions): Q21 documented failure on the alternate year at (16, 4) — accept, or judge that case at k = 8, 150 h (recommended: accept the failure for Gate 9 and take k = 8 into Gate 14's settings).** Next claimable: G9-13 (builder, `online_proxy`).

**2026-12-27 (scheduled, 20:41 UTC) G9-10 done.** C9-3 and C9-4 judged on complete data: everything passes except Q21 on the alternate year (+17.5 %). Next claimable: G9-11 (F7-R-2 re-judge; also the second Q21 attempt on the shoulder settings), G9-13 (builder, `online_proxy`).

**2026-12-27 (scheduled) G9-10 first verdict, G9-10a and G9-12 done.** Part `all` now takes about 25 min except the `_lcstor` X0 pair (warm starts from the off twin). C9-3 passes on `_x` and `_lcstor_1z`, C9-4 passes; **Q21 fails on the `_x` alternate year (+17.5 %)** — second attempt under G9-11 (shoulder settings), else a documented failure at the review. Next claimable: G9-10 (re-judge once `_lcstor` X0 is in), G9-13 (builder, `online_proxy`; not the session of G9-12). For the review: item 9 on FY(16) compares two different fleets, so it is not implied by the LP (it passed on all four cases).

**2026-12-27 (owner live) restructure (DECISIONS 165–168):** work sessions every two hours; one scrum a day (6:45am ET) that applies the algorithm, tags independent items `after:`, carries what no criterion needs and refreshes the results tab; gates that pass close themselves; after Gate 9 come Gates 13 and 14 (PJM one-zone backcast). **For the next scrum: test G9-10…G9-17 against gate-9.md's frozen criteria, tag what can run side by side (G9-12 `online_proxy` tests do not depend on G9-10), question C9-5 (time budget) and whether the `online_proxy` items are needed to close Gate 9.** Next claimable item: G9-10 (dispatch part `all` first, with `--warm-from`).

**2026-12-27 (scheduled) G9-8e done (DECISIONS 164): audit and writing of reserve runs about 3 × faster, outputs byte-identical. G9-8d Actions run read: the expansion case with reserves takes 52 s from its off twin against 527 s cold.** Next gate item: G9-10 (C9-3, C9-4, Q21; evidence D, E) — **needs Actions data that does not exist yet**: first wire `--warm-from` (on from off; FY and ±1 MW from their base) into the `all` jobs of `res_run.py matrix`, then dispatch part `all` (X0 jobs up to about 6 h), judge in a later session. For the gate review: whether C9-5 counts the warm-started run (recommended yes); fingerprint unchanged by a warm start; twin labels; the five rulings of DECISIONS 160.

**2026-12-27 (scheduled) G9-8d done (DECISIONS 163): warm start from a stored basis; reserves on from off about 8–11 × faster in the solve locally, ±1 MW re-solves about 17 ×; results equal.** Next gate item: G9-8e (non-solver time). Open: read Actions part `warm` (the judged expansion pair, cold about 460 s); wire `--warm-from` into the G9-10/G9-11 jobs. For the gate review: fingerprint unchanged by a warm start; twin labels.

**2026-12-26 (scheduled) G9-8c done (DECISIONS 162): fixed-fleet full-year runs solve block by block (exact; S1 total 70 → 25 s locally). G9-8b Actions timing read: pooling is the large gain; all three measures 2.14 × off on the expansion case (as built 4.5 ×), still above the 2 × budget; ε default kept.** Next gate item: G9-8d (warm start; spec rule first). The Actions `blocks` run is read (acceptance met; DECISIONS 162 addendum). Nothing blocks; for the gate review: the five rulings of DECISIONS 160 and the C9-5 time budget.

**2026-12-26 (scheduled) G9-8b done (DECISIONS 161): amendment 2 built and tested; pooling pays (solve −40 %), the tie-break cost slows the full-year solve about 3 × (F9-8b-1).** Next gate item: G9-8c (block-by-block full-year runner). Open: read the `gate9-reserves` smoke run started by the G9-8b push (job logs print a TIMING block); owner question (not blocking, dashboard d161): keep `reserves.tiebreak_eps` 0.01 by default or default 0 — recommendation default 0 if Actions confirms.

**2026-12-26 (scheduled) G9-8a done (DECISIONS 160): F-0.10 amendment 2 specified (pooling, graded tie-break cost, ramp bounds, spin-only criteria).** Next gate item: G9-8b (build + verifier tests; the committed T9a–T9i case files need `reserves.tiebreak_eps: 0`; `res_judge.py` must use Z^net and the 0.025 priced-hour threshold; time each switch alone on Actions). For the gate review (not blocking): pooling gated to F-0.10 cases, ε on by default, Q21 over priced hours, C9-5 ratio against the pooled off run, proxy run = S1 + proxy.

**2026-12-25 (scheduled) G9-9 done (DECISIONS 155): C9-1/C9-2 judge; pass, vacuous (reserves never bind on the RTS fixed fleet).** Next gate item: G9-10 (C9-3, C9-4, Q21) — its X0 runs still need the owner's ruling on linked batteries (Needs owner above). Note: sessions cannot download Actions artifacts (storage host blocked); judges must print their verdict to the job log.

**Answered 2026-12-25 (owner live, DECISIONS 156):** X-family X0 / FY runs use `storage.inter_period = flagged` — batteries cyclic per 3-day block, co-optimised for energy and reserves; only long-duration storage stays linked. G9-10's reference runs are unblocked (`res_run.py` mode `x0`).

**2026-12-25 (scheduled) G9-2-fix1 done (DECISIONS 154): tie hours report their price interval in F-0.10 cases.** Next gate item: G9-9 (judge prints `mean_lo`/`mean_hi`; §4.1).

**2026-12-25 (owner-live) G9-2 … G9-7 done; reserves core and audit are built (F-0.10).** **Next gate item: G9-2-fix1** (price interval for
`TIE_AT_BOUND` hours; its judging test fails in CI until fixed), then G9-8 (Actions workflow; time the `_res` cases first). Owner to
confirm at the gate review: F9-3-1, F9-3-3 (DECISIONS 149) and the `my.ts` default in the light of DECISIONS 152.

**2026-12-25 Gate 9 criteria approved (owner live, DECISIONS 148, "yes" = yes to all 15 of gate-9.md §12; the assumed 3 % net-load peak limit of
`ts.fit_year` confirmed).** `gate-9.md` frozen. **Next gate item: G9-3** (F-0.10 spec, Opus); G9-7 (RTS reserve data) may run beside it.

**2026-12-25 G9-0 done (owner-live): `docs/gates/gate-9.md` drafted → STATUS: AWAITING_OWNER_REVIEW.** Owner answers its 15 questions (all
recommended yes). While waiting: G9-F10, G9-F11, G9-F13b (approved follow-ups) may run; they add no Gate 9 feature.

**2026-12-25 Gate 8 approved (owner live, DECISIONS 145, "pass" = yes to all 14 of gate-8-review.md §5):** `gate-8` merged into `main`;
branch `gate-9` opened from `gate-8`. **Next gate item: G9-0** (Gate 9 criteria draft → AWAITING_OWNER_REVIEW). Approved follow-ups
(DECISIONS 145 (10)–(14)) are the first Gate 9 items.

**2026-12-25 G8-12 done (owner-live): Gate 8 review → STATUS: AWAITING_OWNER_REVIEW.** `reports/gate-8-review.md` recommends pass with
findings; 14 yes/no decisions (§5). Main calls: C8-2 reference (decomposition vs `_shift_1z` fallback), `my.ts` default `shared`, GenX
price rows, F7-R-2 carry. Burst-session items G8-8 part B, G8-4f, G8-10b are committed but unticked: their ticks are a merge condition.

**2026-12-24 Gate 8 criteria approved (owner live, DECISIONS 122, "Approve" = yes to all 15 of gate-8.md §12).** `gate-8.md` frozen.
**Next gate item: G8-1** (F7-R-4 X-family FY/X0 baseline refresh under presolve on, Actions). Prep: P33 (C7-2 judge read) still open.

**2026-12-24 G8-0 done (scheduled): `docs/gates/gate-8.md` drafted → STATUS: AWAITING_OWNER_REVIEW.** Owner answers §12 q1–q15 (all
recommended yes). Spec findings F8-0-1 (fixed vintages as cost-0 fixed columns, not K0), F8-0-2 (regret via fixed-build PF LP),
F8-0-3 (myopic truncation = annual comparison), F8-0-4 (optional per-year hourly load), F8-0-5 (perpetuity: vintages alive at y_N pay
forever). Once approved, G8-1 (F7-R-4 FY baseline refresh) is next. Prep while waiting: P33 (C7-2 judge read; the run's judge job has
completed). P34 superseded by gate-8.md (drop pending owner q15).

**2026-12-24 Gate 7 approved (owner live, DECISIONS 120, "pass with findings", all 12 review items as recommended; merge now):**
`gate-7` merged into `main`; branch `gate-8` opened from `gate-7`. **Next gate item: G8-0** (Opus, Gate 8 criteria draft →
AWAITING_OWNER_REVIEW). Gate 7 items and notes: `reports/plan-archive.md`. Prep P33 (C7-2 judge read; now a post-merge check: b outside
[0.95, 1.10] or N_y = 6 health fail = Gate 8 finding) and P34 still open (run when a gate item is claimed or STATUS is AWAITING_OWNER_REVIEW). Done: `prep` `0680957` (DECISIONS 137).
