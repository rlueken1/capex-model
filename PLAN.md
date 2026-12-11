# PLAN

STATUS: IN_PROGRESS
CURRENT GATE: 6 (rep-period peak-shoulder remedy + GenX cross-check) — criteria to be drafted (G6-0) and approved by the owner; branch `gate-6` (from `gate-5b`)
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
| 6 | GenX cross-check | same inputs as a GenX example (e.g. 3-zone) → compare cost, capacity, prices; differences explained |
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

## Gate 5b work items — branch `gate-5b` (from `gate-5` after G5-11), criteria: `docs/gates/gate-5b.md` (P16, approved 2026-12-01, DECISIONS 79)
Criteria approved 2026-12-01 (DECISIONS 79). Written by scrum 2026-12-01. `gate-5b` created 2026-12-01 (G5-11 done); items are claimable in order. One item per session, in order; builder ≠ verifier; builds stay linear (continuous
MW/MWh, no integer or binary variables; DECISIONS 77); every item that adds or changes a case or `src/capex/` runs the dashboard export
(DECISIONS 77(2)). Items are written from the spec on `gate-5b` (prep twins P17–P28, P32 were dropped when `gate-5b` opened).
- [x] G5b-1 Formulation lead [Opus], branch `gate-5b`: apply F-0.6 (gate-5b §10: formulation §3 C1–C9, `build_cert.csv`,
  `audit.build_range`; §10 T5b toys + rule S; benchmarks Q16–Q19; L1) directly from gate-5b.md (P17 dropped); one DECISIONS entry (81). Spec only, no case.
- [x] G5b-2a Data lead [Sonnet], branch `gate-5b`: write (formulation §10 T5b; declared `F-0.5` until G5b-4a) the toys `cases/T5b_screen`, `T5b_arb(_b)`, `T5b_vres(_b)`, `T5b_2zone(_b)`
  and the P15 `cases/rts_gmlc_x`; local solve matches gate-5b §3; `rts_gmlc` byte-identical; dashboard export.
- [x] G5b-2b Data lead [Sonnet], branch `gate-5b`: the X-family (`rts_gmlc_x_hgas/_lcstor/_ret/_green/_green_cp/_nodal`,
  generated `_rep{2,4,7}`/`_tr{2,4,8}`) with frozen [A] knob values in `assumptions.csv`; dashboard export.
- [x] G5b-3 Verifier [Sonnet], branch `gate-5b`: `tests/gate5b/` and `tests/xcheck/`: §3 toys,
  §4 recompute, §5 I/P, §6 xcheck, rule S, M18–M22, L1; strict xfail only where G5b-4 code is missing. Cases: all T5b toys,
  `rts_gmlc_x_green_cp`. pytest + CI green.
- [x] G5b-4a Builder [Sonnet] + verifier subagent [Sonnet] (pin edits only), branch `gate-5b`: `build_cert.csv` + C1–C9 audit rows
  (incl. HiGHS dual objective and max infeasibilities), L1 `ModelError`, loader accepts `F-0.6`; `capex.FORMULATION_VERSION` F-0.5 →
  F-0.6 with the verifier updating version pins in the same commit (DECISIONS 81(8)); switch the `T5b_*` and X-family `case.yaml`
  declarations to `F-0.6` so their certificates appear on the tab. Case `cases/T5b_screen` (all runs write it). G5b-3 strict xfails for C1–C9 flip to pass; dashboard export.
- [x] G5b-4b Builder [Sonnet], branch `gate-5b`: `audit.build_range` (default off, 2 LPs per tech group) → `build_range.csv`;
  off-switch identity on T1–T4, pjm5, C(12). Case `cases/rts_gmlc_x` (non-unique battery builds); dashboard export.
- [x] G5b-4c Builder [Sonnet], branch `gate-5b`: `solver.*` option passthrough (method/presolve/crossover/threads/parallel),
  ledger writer columns (machine, stage times, iterations, stage RSS), scoreboard `ref_source_id`/`gate` fields (forward note A);
  defaults byte-identical. Case `cases/rts_gmlc_x`; dashboard export.
- [x] G5b-5 Builder [Sonnet], branch `gate-5b`: `gate5b-expansion.yml` (`workflow_dispatch` only: X0/FY/re-sweep per
  X-family case, scaling + solver matrix) and CI light job (toys + X(12) certificates, ≤ 10 min). Owner copies the workflow to
  `main` and dispatches it → "Needs owner".
**Re-plan (scrum 2026-12-04):** the G5b-6a run (claimed 18:43Z) hit the usage limit at 21:33Z with no commit; claim released
and the item split in two. G5b-7 moves ahead of G5b-6b because 6b/6c need the owner's Actions run (d100) and the trace does not;
order is now 6a1 → 6a2 → 7 → 7-fixN → 6b → 6c → 8. No new LP feature in this gate (gate-5b §1); builds stay linear (DECISIONS 77).
- [x] G5b-6a1 Verifier [Sonnet], branch `gate-5b`, no subagents: §3 toys + §4 certificates (C1–C9 from `build_cert.csv`) + §5 I/P
  table on all `T5b_*` toys and `rts_gmlc_x_green_cp` (rule S) → `reports/gate-5b-evidence.md` part 1a. Fast tests only (no
  `CAPEX_RUN_SLOW`). Record `T5b_vres` health fail (30 UNEXPLAINED hours, d94) as a finding. Cases: `T5b_*`, `rts_gmlc_x_green_cp`.
- [x] G5b-6a2 Verifier [Sonnet], branch `gate-5b`, no subagents: X(12) of `rts_gmlc_x`, `_hgas`, `_ret`, `_lcstor`: §4 certificates,
  §5 I/P on X(12) of `rts_gmlc_x`/`_hgas`/`_lcstor`, §6 xcheck table (`CAPEX_RUN_SLOW=1`, one case per pytest call; ~6 min each,
  `_lcstor` ~215 s solve) → evidence part 1b. Cases: those four.
- [x] G5b-7 Formulation lead [Opus], branch `gate-5b`, no subagents: `reports/gate-5b-spec-trace.md` incl. the carried points
  (§8 S1 presolve wording, `Optimal` vs `optimal`, DECISIONS 82–84 flags, `fix_fleet` int `k0_mw` TypeError); findings → G5b-7-fixN
  (builder, then verifier tests), each naming its case.
- [x] G5b-7-fix1 Builder [Sonnet], branch `gate-5b`: per `reports/gate-5b-spec-trace.md` §7 — F5b-7-1 storage at a power bound in
  `TIE_AT_BOUND`/`CAPACITY_RENT` (formulation §4, F-0.6 cases only), F5b-7-2 `fix_fleet` float cast, F5b-7-3 unknown `audit.build_range`
  tech → `DataError` at load. Builder smoke tests only (strict xfail on `T5b_vres` will XPASS until fix2). F-0.5-and-earlier outputs
  byte-identical. Case `cases/T5b_vres` (UNEXPLAINED 30 → 0); dashboard export.
**Re-plan (scrum 2026-12-06):** G5b-7-fix2 split in two (fast tests vs ~30–60 min of slow X(12) solves, so a usage cut loses less);
new G5b-6c0 pulls the ledger hand-table fix out of 6c because it needs no Actions data. Order: 7-fix1 → 7-fix2a → 7-fix2b → 6c0 →
6b → 6c → 8. 6b/6c still wait for d100. No new LP feature; builds stay linear (DECISIONS 77).
**Re-plan (scrum 2026-12-07):** order unchanged (2a → 2b → 6c0 → 6b → 6c → 8). Fix2a note: CI on 683357c fails only on the expected
strict-xfail XPASS (`T5b_vres`); `test_g4_pjm5_golden[angle|ptdf]` pass on CI (workspace-only failure, not a fix2a task). If d100 is still
not done when 6c0 lands, runs fall back to prep P30 → P31, then log "skipped: nothing claimable". No new LP feature; builds stay linear (DECISIONS 77).
- [x] G5b-7-fix2a Verifier [Sonnet], branch `gate-5b`, no subagents: fast tests from the trace §7 and amended spec only — drop the
  `T5b_vres` xfail; storage tie/rent classification (positive cases + an F-0.5 identity case); `fix_fleet` on integer `k0_mw` columns;
  unknown `audit.build_range` tech → `DataError` before any solve. Fast pytest + CI green. Case `cases/T5b_vres` (health pass on the tab).
**Re-plan (scrum 2026-12-09):** xn re-run 48288057156 (no ranges) finished green, so G5b-6b is unblocked (builds from that run, X0/FY/
solver/scaling from 48217635751). CI `test` went red on 2a4159b from `test_g4_pjm5_golden[angle|ptdf]` with no code change and the same
highspy 1.16.0 as the green fdb90d0 run → machine-dependent golden; new G5b-ci1. Fix2a's spec-wording finding gets its own small item
G5b-7-fix3. Order: 7-fix2b (+ follow-on ci1) → 5c (+ follow-on 6c0) → 7-fix2c → 6b → 6c → 7-fix3 → 8. No new LP feature; builds stay
linear (DECISIONS 77).
- [x] G5b-7-fix2b Verifier [Sonnet], branch `gate-5b`, no subagents: **write** the slow tests (marker `slow`) —
  F5b-1b-4 `_ret`, `_lcstor` X(12) in `test_certs.py`; F5b-1b-5 I1, I2, I3, I5, I7, P1, P3, P5 at X(12) of `_x`, `_hgas`, `_lcstor`
  (P5 reported, not judged). **No X(12) solve in the session (DECISIONS 87):** smoke each with `CAPEX_RUN_SLOW=1 CAPEX_SLOW_N=4`
  (one case per call), push, dispatch `gate5b-expansion.yml` `part=slow` on `gate-5b`, and stop. No `src/capex/` or case change.
  Cases: `rts_gmlc_x`, `_hgas`, `_ret`, `_lcstor`.
- [x] G5b-ci1 Verifier [Sonnet], branch `gate-5b`, no subagents (follow-on eligible; no `src/capex/` change): make
  `tests/test_g4_pjm5_golden.py` machine-independent. It fails in the workspace always and on CI run 48288034727 (2a4159b; workflow-only
  diff, highspy 1.16.0 as on green 48219993382): `angle/price_setter.csv` and `ptdf/angles.csv` bytes differ. Diff the two files against
  the Gate-3 golden; if objective, dispatch and LMPs match to 1e-6 and only degenerate ties differ (tie setter choice, angles in a zero-flow
  island), compare those two files by value/canonical form at 1e-6 and keep bytes for the rest; else it is a real bug → finding for the
  builder. One DECISIONS line. Case `cases/pjm5bus`. Fast pytest + CI green.
**Re-plan (owner live 2026-12-11, DECISIONS 89): cut Gate 5b to the core.** Two items left: 6b (folds in fix2c) → 8 (folds in fix3).
5c, 6c0 and 6c move to Gate 6 as carry-forward items (below), not gate-5b blockers. No new LP feature; builds stay linear (DECISIONS 77).
- [x] G5b-6b Verifier [Sonnet], branch `gate-5b` (data on Actions: `xn` 48288057156, `x0`/`fy`/solver/scaling 48217635751, `slow`
  48682633444): **first** (was fix2c) read the `gate5b-slow-*` junit/log artifacts of 48682633444 and append the pass/fail table to
  evidence part 1b (a failure → finding for G5b-8). **Then** §7 Q2–Q19 per X-family case and n = 8/12/16/24 vs X0/FY; n\* recommendation;
  Q17 `green_cp` warning (d97) judged; evidence part 2. Q3 judged against the X0 **point** build; techs whose X0 build is non-unique
  (where `build_range.csv` exists) are flagged "range pending (Gate 6 carry C6-1)", not failed; `_lcstor` vs X0 → "X0 lost, Gate 6 carry".
  Download only the artifacts needed. One session; if it runs long, the fix2c table + Q2/Q3 at n = 12 come first. Cases: X-family.
- [x] G5b-8 Formulation lead [Opus] (main session) + markets reviewer [Opus] (1 subagent), branch `gate-5b`: **first** (was fix3) reword
  formulation §4 amendment 1 to match the class order (`T5b_vres`: 24 h CAPACITY_RENT(pv) → TIE_AT_BOUND(store), pinned in
  `tests/gate5b/test_fix2a.py`), §5 I5 to "every unordered table", and fold DECISIONS 88 into §8.10a; one DECISIONS line. **Then**, as PM,
  `reports/gate-5b-review.md`: build plausibility, a short §8 runtime table from data already on Actions (no new runs), the Gate 6 carry
  list, decision list §11 → STATUS: AWAITING_OWNER_REVIEW.

**Gate 6 carry-forward from 5b (DECISIONS 89; the PM puts them into the Gate 6 plan):**
- C6-1 (was G5b-5c) Builder: speed up `audit.build_range` (warm start from the main basis; optimal face per DECISIONS 86/d101 if still
  > 5× the main solve); then Actions `part=xn` with ranges at n = 12 and `part=x0` for `_lcstor` → Q3 on build ranges.
- C6-2 (was G5b-6c0) Verifier [Haiku]: move the hand tables out of `reports/performance-ledger.md` so `read_ledger` parses it.
- C6-3 (was G5b-6c) Verifier: full §8 runtime study (scaling fits, solver matrix, build-range times before/after C6-1, ledger rows,
  `_nodal` n=4 health fail on Actions).

## Prep while awaiting owner review (owner-approved 2026-11-25) — branch `prep`, never merged without owner sign-off
Use when STATUS is AWAITING_OWNER_REVIEW, or when the next gate item is already claimed by another run (owner, 2026-11-26). One item per session, in order. Drafts and raw data only:
no changes to `src/capex/`, no gate branch edits except ticking these boxes and the session log.
(Finished and dropped prep items: `reports/plan-archive.md`.)
- [ ] P30 Builder [Sonnet], branch `prep`: same probe on `_rep{2,4,7}` and `_tr{2,4,8}` (n = 12) and `_nodal` (n ≤ 12); fit
  t = a·nnz^b per dimension; flag b > 1.5 and LP build > solve. Needs P29 and G5b-2b done; uses the `gate-5b` cases.
- [ ] P31 Data lead [Sonnet], branch `prep`: provenance clean-up — cite (WebSearch, free public sources) every "recalled — verify"
  value: P15 X7–X9 knobs, the `_hgas` 2022 Henry Hub mean, GitHub runner sizes; script lists blank/`verify` provenance cells over
  every `cases/*/`; values unchanged (a cited value > 10% off → "Needs owner") → `reports/drafts/provenance-audit-5b.md`.

## Next

**G5b-8 done 2026-12-11 (owner live "run them now"): STATUS: AWAITING_OWNER_REVIEW.** `reports/gate-5b-review.md` (markets reviewer
Opus): LP proven correct (toys, C1–C9, xcheck, 66/66 slow); build accuracy at n = 12 FAILED (Q3 4/5, Q16 4/5, Q17 5/5) — near-peak
hours averaged away → peaking capacity under-built. Recommendation: close as a recorded failure, X(n) for prices/total cost only, fix
(near-peak block forcing / tail-weighted weights, linear) as first Gate 6 feature before Gate 7. Owner decides questions 1–16.
Sessions now do prep (P30, P31) or skip until sign-off.

G5b-6b done 2026-12-11 (owner live "run them now"; verifier subagent Sonnet; data via new `gate5b-summary.yml`, DECISIONS 91):
slow run 66/66 pass. **X(12) does not reproduce X0 builds:** Q2 (cost) passes on all cases (≤ 0.92%), Q15/Q18 (prices) pass, but Q3 fails
on `_x`/`_ret` (gas_ct −14%), `_hgas` (CT −35%, PV/wind off), `_green` (PV −63%); full-year dispatch of the X(12) fleet costs 2–6% more
(Q16 > 1%) and has 5–13× X0's unserved energy (Q17) — firm capacity under-built. No n ≤ 24 passes all; n* = 12 not supported. Findings
F5b-6b-1..11 in evidence Part 2. **Next: G5b-8 review.**

**Owner live 2026-12-11 (DECISIONS 89):** Gate 5b cut to the core: G5b-6b (with fix2c) → G5b-8 (with fix3) → owner review.
5c/6c0/6c become Gate 6 carry items C6-1..3. **Next: G5b-6b.**

G5b-ci1 done 2026-12-11 (verifier, main session): the pjm5 golden failure was last-ulp float noise (≤ 7.1e-15 rel) in
`price_setter.csv`, `price_setter_loop.csv`, ptdf `angles.csv`; no tie/setter change, objective/dispatch/LMPs byte-identical.
Those three files are now compared by value at 1e-9 (DECISIONS 88), all others by bytes; non-vacuity test added. Test file passes
in the workspace (6/6). **For G5b-7-fix3:** optionally add the DECISIONS 88 value rule to §8.10a. **Next: G5b-5c (follow-on G5b-6c0).**

G5b-7-fix2b done 2026-12-11 (verifier Sonnet): `test_certs.py` gains X(12) `slow` params for `_ret`, `_lcstor` (16 tests); new
`tests/gate5b/test_invariance_x12.py` (24 `slow` tests: I1, I2, I3×2, I5, I7, P1, P3, P5 on `_x`, `_hgas`, `_lcstor`; P5 reported only).
Smoke at `CAPEX_SLOW_N=4`, one case per call: all pass (P5 direction holds on all three). Fast tier 1354 pass, 2 known pjm5 golden fails.
`part=slow` dispatched on `gate-5b` (run 48682633444) → G5b-7-fix2c reads it. Est. `_lcstor` job ~90 min at X(12) (workflow timeout 300 min, ok).
**For formulation lead (G5b-7-fix3, spec wording):** §5 I5 "rows of every table shuffled" cannot hold for `periods` in clustered runs
(row order = chronology → `DataError ts.source_not_full_year`); test shuffles every other table; reword to "every unordered table".
Verifier choices: I7 on the in-memory Case (as I6); P1 scales capex+FOM together; X(12)-scaled tolerances in P3/I2. **Next: G5b-ci1 (follow-on eligible), then G5b-5c.**

**Scrum 2026-12-09 (PM):** no work session on Wednesdays; xn re-run 48288057156 green
(24 jobs, `gate5b-all` 50 MB) → 6b unblocked. CI red on 2a4159b only from the machine-dependent pjm5 golden (new G5b-ci1). Results check:
all cases fresh; no health fail on the tab. Gate ~70%. **Next: G5b-7-fix2b (follow-on G5b-ci1).**

**Actions run 48217635751 (full, 2026-12-09):** 42 jobs ok, 7 failed, 14 cancelled. OK: X0 timed on 5 of 6 cases (`rts_gmlc_x` X0 1,896 s,
health pass), fy, solver matrix, non-nodal scaling. Lost: every `xn` job with build ranges (60-min timeout), every X0-with-ranges step
(140 min), `_lcstor` X0 timed, nodal scaling n=4/8 (n=4 exits 1 with **health fail**, solve 301 s → finding for G5b-6c), n=12 timeout.
Cause: build-range aux LPs. Fix: workflow input `xn_ranges` (default off) and re-dispatch `part=xn` without ranges (done 2026-12-09)
so G5b-6b has builds; new G5b-5c speeds up ranges for Q3. Order: 7-fix2b → 5c → 6c0 → 7-fix2c → 6b → 6c → 8.

**Owner live 2026-12-09 (DECISIONS 87): faster runs.** Test tiers: fast (local, ~4 min, was ~7), `ci` (> 10 s, GitHub CI only),
`slow` (X(12), only in `gate5b-expansion.yml` `part=slow`, one job per case; sessions may dispatch it). G5b-7-fix2b now writes and
smokes the slow tests at n = 4 and dispatches them; new G5b-7-fix2c reads the results. A session may take one small follow-on item
(CLAUDE.md). Scrums cut to Wed + Sun. Finished items moved to `reports/plan-archive.md`. Order: 7-fix2b → 6c0 → 7-fix2c → 6b → 6c → 8
(fix2c may run after 6b if its run is not done).

**Owner live 2026-12-09 (DECISIONS 86):** d100 done — `gate5b-expansion.yml` on `main` (96ec042), full run dispatched on `gate-5b`
(Actions run 48217635751, `part=all`). d94–d99, d101 answered yes per recommendation. G5b-6b/6c are unblocked once the run's
`gate5b-all` artifact exists (if any job failed, 6b/6c use the parts that finished and log the rest). Order unchanged: 7-fix2b → 6c0 → 6b → 6c → 8.

G5b-7-fix2a done 2026-12-08 (verifier Sonnet): `tests/gate5b/test_fix2a.py` (12 tests, all pass) + `T5b_vres` strict xfail dropped in
`test_toys.py` (toy health now plain for all 7 toys; `T5b_vres` health passes, 0 UNEXPLAINED). Covers F5b-7-1 (store at power bound →
TIE_AT_BOUND/CAPACITY_RENT; F-0.5 re-declaration keeps 30 UNEXPLAINED; T2a–c identity), F5b-7-2 (`fix_fleet` on int64 `k0_mw`), F5b-7-3
(unknown `build_range` tech → `DataError` before solve). Fast suite 1365 pass / 2 fail (known workspace-only pjm5 golden) / 31 xfail.
**For formulation lead (spec wording, not a bug):** §4 amendment 1 says shares move "from UNEXPLAINED only", but on `T5b_vres` 24 more hours
move CAPACITY_RENT(pv) → TIE_AT_BOUND(store) by the §4 class order; reword the sentence or confirm (pinned by a test). No `src/capex/`/case
change → no results refresh. **Next: G5b-7-fix2b.**

**Scrum 2026-12-07 (PM):** G5b-7-fix1 landed (T5b_vres health passes, 0 UNEXPLAINED). CI red on 683357c only from the expected strict-xfail
XPASS — fix2a turns it green. Results check: `rts_gmlc_px_cp` was code-stale (fix1 budget) — re-solved this scrum; all else fresh.
d100 (copy + dispatch `gate5b-expansion.yml`) still not done: no workflow on `main`, no run. Gate ~65%. **Next: G5b-7-fix2a.**

G5b-7-fix1 done 2026-12-07 (builder Sonnet): storage at its power bound now joins `TIE_AT_BOUND`/`CAPACITY_RENT` (F-0.6 cases only);
`T5b_vres` UNEXPLAINED 30 → 0 (battery is the tie setter in 83% of weighted hours), health passes. `fix_fleet` float cast; unknown
`audit.build_range` tech → `DataError` at load. T1/T2a/T3a/T4/pjm5bus/T6_forced outputs byte-identical. Strict xfail on `T5b_vres` now
XPASSes (CI red until fix2a, expected). Pre-existing: `test_g4_pjm5_golden[angle|ptdf]` fail on the parent commit too (workspace) — fix2a to check on CI.
**Next: G5b-7-fix2a.**

**Carried notes (still open for G5b-6c):**
**For G5b-6a/6c/7:** (1) gate-5b §8 calls S1 "presolve on (default)" but the model default is presolve off (formulation §4); the workflow uses
S2 (presolve off) as baseline — spec wording to fix in G5b-7. (2) `_lcstor` X(12) solves in ~215 s locally vs the ≤ 60 s target; not in CI light;
confirm on Actions. (3) `tests/xcheck` X(12) ~6 min per case, kept out of CI light — run in G5b-6a. (4) `scripts/gate5_fullyear.py fix_fleet`
raises TypeError on integer `k0_mw` columns (toys only; X-family floats unaffected).
(5) Not yet in the dispatch workflow: the 23-test slow suite (`CAPEX_RUN_SLOW=1`, open d99) and generating rep/tr/nodal cases in the workflow (open d96) — add when the owner answers.
Carried from G5b-4c: change `threads` only across fresh processes; `reports/performance-ledger.md` hand-added tables break `read_ledger`
(pre-existing) — move them before `capex ledger` writes (G5b-6c); presolve/crossover times parse the HiGHS 1.16 log (null on other versions).
Carried from G5b-4b: **for G5b-6c** time the `build_range` aux LPs (8–15× the main solve at X(12), DECISIONS 83(6)); **for G5b-7**
status string `Optimal` vs spec `optimal`; **for G5b-6a/G5b-7** `T5b_vres` fails health (30 UNEXPLAINED price-setter zone-hours).
