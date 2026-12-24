# PLAN

STATUS: AWAITING_OWNER_REVIEW
CURRENT GATE: 7 (multi-year expansion core, perfect foresight) — criteria approved by owner 2026-12-23 (DECISIONS 102, `docs/gates/gate-7.md` frozen); branch `gate-7` (from `gate-6`)
GATE 6: approved by owner 2026-12-23 as "pass with findings" (DECISIONS 101, yes to all 13); merged into `main` 2026-12-23 on owner instruction (live session)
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

## Gate 7 work items — branch `gate-7` (from `gate-6`, 2026-12-23, DECISIONS 101)
Scope: PLAN gate table row 7 (multi-year core, perfect foresight; design `docs/drafts/multi-year-design.md`) plus the Gate 6 carries
(DECISIONS 101(5)–(8)). Rules: builds linear (DECISIONS 77); a non-feature finding is fixed and tested in one session (DECISIONS 90);
every feature has a switch, ablation identity test and complexity-ledger row. Items G7-1..G7-12 from gate-7.md §8 (approved DECISIONS 102); strictly in order.
- [x] G7-0 Formulation lead [Opus], branch `gate-7`, ≤ 1 subagent: draft `docs/gates/gate-7.md` from gate row 7 and
  `docs/drafts/multi-year-design.md` (model years, discounted year weights, vintages, lifetimes, horizon-end truncation; toys T7a–e, T7g, T7h;
  `my.mode=single` = Gate 6 LP identity; RTS-GMLC 3 model years + tail; `ra.prm` off = Gate 6 LP; PJM-scale stress case) and the carries:
  F6-R-1 upper-tail/scarcity-rent metric, F6-R-2 robustness, C6-1 `_lcstor` X0, F6-A-1 `_hgas` cost, presolve-on default switch after a
  goldens/health rerun (incl. `_tr4`/`_tr8` Actions timings, P30), GiB memory target, PRM-off X-family regression with `ts.shoulder` on;
  decision list for the owner → STATUS: AWAITING_OWNER_REVIEW (criteria approval) and push the questions to Roger.
Re-planned by scrum 2026-12-23 (smallest one-session items; same order and scope as gate-7.md §8 / DECISIONS 102(13); G7-4, G7-7, G7-10
split into a/b). Every feature item names the `cases/` toy or case that exercises it, so the Model results tab shows it.
- [x] G7-1 Builder [Sonnet] + verifier subagent [Sonnet], branch `gate-7` (D7-1, not a feature; DECISIONS 90): presolve on as solver
  default; re-solve every golden and X-family case ($Z$ rel 1e-9, health/C1–C9/UNEXPLAINED unchanged, canonical outputs equal or degenerate
  vertex explained per file); refresh goldens once (DECISIONS 102(2)); dispatch `_tr4`/`_tr8` Actions timings (≥ 3 samples, a later item
  reads them), > 1.2× = finding. Cases: existing goldens + X-family (no new case). Results refresh (code change) at end.
- [x] G7-2 Formulation lead [Opus], branch `gate-7`, no build: F-0.8 — §7.0 multi-year (F7-0-1..3, `cap_acc` column), §7.9 `ra.prm`, toys
  T7a–e, g, h, i, T7p, T7q with their `cases/` layout named (`cases/T7b` … `cases/T7i`, `cases/T7p_*`, `cases/T7q`); data-schema tables
  (gate-7.md §8); benchmarks Q20; mutation-hook names; DECISIONS entry.
- [x] G7-3 Verifier [Sonnet], branch `gate-7`: add toy cases `cases/T7b`, `T7c`, `T7d`, `T7e`, `T7g`, `T7h`, `T7i` (multi-year inputs per
  F-0.8, provenance `assumed`) + `my.*` tests from F-0.8 (closed forms, T7a identity, checks a–f, 3 mutations); strict xfail until code exists.
- [x] G7-4a Builder [Sonnet], branch `gate-7`: `my.*` core in `src/capex/` — `econ.pv_factor`, vintaged LP with $K_{r,y}$ columns and
  `cap_acc[r,y]` (F7-0-3), `my.mode=single` default untouched (T7a). Exit: T7a, T7b, T7c, T7d, T7e, T7h, T7i xfails flip to pass; fast tier green.
  Continuous builds only (DECISIONS 77).
- [x] G7-4b Builder [Sonnet], branch `gate-7`: `my.*` outputs (`builds.csv` by vintage, `capacity_by_year`, `existing_by_year`,
  `pv_cost_by_year`), health checks (a)–(f) + `my.omega_ratio`, per-year price-setter, mutation hooks; `export_dashboard.py` shows builds by
  vintage/year. Exit: T7g + check/mutation tests pass; toy cases on the Model results tab.
- [x] G7-5 Verifier [Sonnet], branch `gate-7`: add `cases/T7p_off`, `T7p_a`, `T7p_b`, `T7p_c`, `T7q`, `T7p_inert` + `ra.prm` tests (closed
  forms, inert, M11/M12, precheck); strict xfail. Needs G7-4a/4b `my.*` toys passing (DECISIONS 102(5)).
- [x] G7-6 Builder [Sonnet], branch `gate-7`: `ra.prm` in `src/capex/` (hard row `prm[y]`, precheck, ELCC × ICAP), `capacity_price.csv`,
  `export_dashboard.py` highlight for κ. Exit: G7-5 xfails flip; switch off = Gate 6 LP (A10).
- [x] G7-7a Data lead [Sonnet], branch `gate-7`: `cases/rts_gmlc_x_my`, `_my_prm`, `_my_collapse` (growth 0, ρ 0, L=n=1); ELCC/IRM and ATB
  trajectories with provenance (`assumed`, cited); F7-0-2 banner. Smoke: N_y = 2 fast check only (full runs are Actions, G7-8).
- [x] G7-7b Data lead [Sonnet], branch `gate-7`: `scripts/gen_pjm_scale_synth.py` (seed fixed) + `cases/pjm_scale_synth_y1` (smallest
  variant, on the tab); N_y ∈ {2,4,6} generated in Actions only.
- [x] G7-8 Verifier [Sonnet], Actions: C7-1 judged runs (both variants + collapse check, size bound) + ρ ± 2 pt + D7-7 PRM-off X-family
  regression; evidence A–C.
- [x] G7-8f Builder [Sonnet] + verifier subagent [Sonnet], branch `gate-7` (finding, DECISIONS 90/112, not a feature): `rts_gmlc_x_nodal`
  X(12) dcpf health fails (`price_setter.unexplained` 1.0, `loop_alpha` 0.00766, presolve on and off; presolve off also `revenue_identity`
  4.2e-06) — check whether it passed at Gate 6, root-cause, fix, judging tests from the spec; re-run on Actions (`gate5b-expansion.yml` part `presolve`, nodal only).
- [x] G7-9 Verifier [Sonnet], Actions: D7-2 Q20 on X-family; D7-3 robustness (`_x`, `_green_cp`; load ×1.05, alternate year).
- [x] G7-10a Builder [Sonnet], Actions: D7-4 `_lcstor` X0 (presolve → IPM → `_lcstor_1z` route), D7-5 `_hgas` timing (≥ 3 samples).
- [x] G7-10b Builder [Sonnet], Actions: C7-2 stress study (N_y 1,2,4,6; nnz fit; simplex vs IPM), D7-6 GiB memory on every Gate 7 job;
  performance + complexity ledger rows `my.mode`, `ra.prm`.
- [x] G7-11 Formulation lead [Opus]: spec trace `reports/gate-7-spec-trace.md` (A1–A10 for both blocks).
- [x] G7-11-fix1 Builder [Sonnet] + verifier subagent [Sonnet], branch `gate-7` (finding F7-11-1, DECISIONS 90/117, not a feature): loader
  rule — candidate rows of `existing_by_year` need `k0_mw = 0` and `e0_mwh` 0/blank (K0 double-counted under `multi`, N ≥ 2), §7.0.8 spec
  line same commit; verifier writes the T7c K0 = 50 toy as a load-error test from the spec. Fast tier green.
- [x] G7-12 PM + markets reviewer [Opus]: `reports/gate-7-review.md`, decision list gate-7.md §9 → AWAITING_OWNER_REVIEW.

## Prep while awaiting owner review (owner-approved 2026-11-25) — branch `prep`, never merged without owner sign-off
Use when STATUS is AWAITING_OWNER_REVIEW, or when the next gate item is already claimed by another run (owner, 2026-11-26). One item per session, in order. Drafts and raw data only:
no changes to `src/capex/`, no gate branch edits except ticking these boxes and the session log.
(Finished and dropped prep items: `reports/plan-archive.md`.)
- [x] P30 Builder [Sonnet], branch `prep`: same probe on `_rep{2,4,7}` and `_tr{2,4,8}` (n = 12) and `_nodal` (n ≤ 12); fit
  t = a·nnz^b per dimension; flag b > 1.5 and LP build > solve. Needs P29 and G5b-2b done; uses the `gate-5b` cases.
- [x] P31 Data lead [Sonnet], branch `prep`: provenance clean-up — cite (WebSearch, free public sources) every "recalled — verify"
  value: P15 X7–X9 knobs, the `_hgas` 2022 Henry Hub mean, GitHub runner sizes; script lists blank/`verify` provenance cells over
  every `cases/*/`; values unchanged (a cited value > 10% off → "Needs owner") → `reports/drafts/provenance-audit-5b.md`.
- [~] P33 Verifier [Haiku], branch `prep`: read the judge job of C7-2 run 51566029986 (`gh api .../runs/51566029986/jobs`, then the
  judge log): record N_y = 6 solve / health / RSS, fitted b over {1,2,4,6} and {2,4,6}, and the C7-2 verdict as a draft addendum
  `reports/drafts/g7-c72-judge.md` (numbers only from the log; no gate-branch edits except this tick). Condition of gate-7 review item (4). (claimed 2026-12-24T12:42Z)
- [ ] P34 Formulation lead [Opus], branch `prep`: Gate 8 criteria pre-draft outline `docs/drafts/gate-8-outline.md` (draft only, not
  `docs/gates/`): foresight modes, `my.ts=per_year`, GenX multi-stage; plus the Gate 7 carries F7-R-1 (N_y = 4 solve ≤ 30 min or root
  cause), F7-R-2 (Q20 storage-heavy + alternate year), F7-R-3 (Q19 by tech at system level), each with a proposed tolerance [P].
  Needs P33 done.

## Next

**2026-12-23 Gate 6 approved (owner live, DECISIONS 101, yes to all 13):** `gate-6` merged into `main`; branch `gate-7` opened from
`gate-6`. **Next gate item: G7-0** (Opus, Gate 7 criteria draft → AWAITING_OWNER_REVIEW). Gate 6 items and notes: `reports/plan-archive.md`.

**2026-12-23 G7-0 done (scheduled):** `docs/gates/gate-7.md` drafted → **STATUS: AWAITING_OWNER_REVIEW** (criteria approval, §10 q1–q14).
Three spec findings in the design draft, each with a recommendation: F7-0-1 discount convention (T7e off by (1+ρ)), F7-0-2 no
commissioning years in RTS-GMLC (no age retirement, assumed), F7-0-3 capacity-by-year column so LP size stays linear in N.
On approval: enter work items G7-1..G7-12 (gate-7.md §8) here and set IN_PROGRESS; first item G7-1 presolve-on default.
Until then runs do prep P31.

**2026-12-23 owner "Approve" (live, DECISIONS 102):** Gate 7 criteria frozen; STATUS IN_PROGRESS. **Next gate item: G7-1** (presolve-on
default + golden rerun). Prep P31 runs only when a gate item is claimed.
Prep P31 still open (runs when a gate item is claimed or STATUS is AWAITING_OWNER_REVIEW).

**2026-12-23 scrum (scheduled, PM):** Gate 7 just opened; only G7-0 done. Items re-cut into 15 one-session items (G7-4, G7-7, G7-10 split a/b;
toy cases named under `cases/`; dashboard export of vintage builds and κ assigned to the feature items). **Next gate item: G7-1.**
Report: `reports/scrum-2026-12-23.md`.

**2026-12-23 G7-1 done (scheduled):** presolve on is the solver default; all 9 golden runs re-solved (Z rel ≤ 2e-16, health unchanged,
degenerate vertices explained per file, `reports/g7-1-presolve-rerun.md`), goldens refreshed once. Finding fixed: boolean on/off solver
options were silently ignored by HiGHS (DECISIONS 103). X-family on/off re-solve + `_tr4`/`_tr8` timings dispatched on Actions
(`gate5b-expansion.yml` part `presolve`, run 51477912711); **G7-8 (or the next Actions-reading item) reads `gate5b-presolve-*`**
(> 1.2× slowdown or any Z/health change = finding). **Next gate item: G7-2** (Opus, F-0.8 multi-year + `ra.prm` spec).

**2026-12-24 G7-2 done (scheduled burst):** formulation **F-0.8** (§7.0 `my.*`, §7.9 `ra.prm`, §0 contract rows, §8 hooks 16–17, §10 T7
toys with closed-form values and case directories), data-schema §3.7/§5/§6 rule 13, benchmarks Q20; DECISIONS 104 (spec findings
F7-2-1..6: `ra.prm` mutations renumbered M28/M29; `cap_acc` only for $N\ge2$; T7h via wind fleet by year; FOM by vintage; one load
factor per zone-year; free `K` columns). **Next gate item: G7-3** (verifier: `cases/T7b`…`T7i` + `my.*` tests, strict xfail).

**2026-12-24 G7-3 done (scheduled burst):** `cases/T7b`, `T7c`, `T7d`, `T7e`, `T7g`, `T7h`, `T7i` + `tests/test_g7_3_multiyear.py`
(64 pass, 81 strict xfail until the `my.*` code exists). F-0.8 amendment 1 (formulation §7.0.11, DECISIONS 105): `candidate_by_vintage`
key `build_year`; `model_year` = weather year of the shared periods; one health row per check. T7 cases skipped by the dashboard
export until G7-4b. Interface names the tests expect (builds.csv `x, c_pv_usd, pva, omega_life`; LP blocks `x`, `K`, row `cap_acc`)
are listed in the test file header. **Next gate item: G7-4a** (builder: `my.*` core LP).

**2026-12-24 G7-4a done (scheduled burst):** `my.*` core in `src/capex/multiyear/` + `econ.pv_factor`, code version F-0.8; T7b–e, g, h, i
and T7a multi N = 1 (T1–T4) pass; fast tier green. **G7-4b must also** (DECISIONS 106): have its verifier subagent fix the two T7a
test defects (single-mode identity vs F-0.7, pjm5bus `toy_spec` source), add the `my` health checks incl. zero profit, certificates /
build ranges under `multi`, and review the per-year output columns dropped under `multi`. **Next gate item: G7-4b.**

**2026-12-24 G7-4b done (scheduled burst):** `my.*` outputs (builds by vintage, capacity/existing/pv_cost by year), health family `my`
(a)–(f) + `my.omega_ratio`, per-vintage PV zero profit, certificates and build ranges under `multi`, T7 toys on the Model results tab;
F-0.8 amendment 2 (§7.0.12, DECISIONS 107). All G7 xfails removed; fast tier 1669 passed / 0 failed. **Next gate item: G7-5**
(verifier: `ra.prm` toys `cases/T7p_*`, `T7q` + tests, strict xfail).

**2026-12-24 G7-5 done (scheduled burst):** `ra.prm` toys `cases/T7p_off`, `_a`, `_b`, `_c`, `_inert`, `T7q` + `tests/test_g7_5_ra_prm.py`
(42 pass, 13 strict xfail). G7-6 must answer F7-5-1..3 (DECISIONS 108: M29 zero-profit via recomputed slack; ELCC tables accepted
when off). **Next gate item: G7-6** (builder: `ra.prm` code; unskip the T7p toys in `scripts/dashboard_cases.yaml`).

**2026-12-24 G7-6 done (scheduled burst):** `ra.prm` built (row `prm[y]`, precheck, κ, `capacity_price.csv`/`capacity_mix.csv`, M28/M29,
κ highlighted on the Model results tab); all G7-5 xfails flipped; off = Gate 6 LP; fast tier 1706 passed / 0 failed. F-0.8 amendment 3
(§7.9.6, DECISIONS 109). Open for G7-11: possible double credit of a candidate's nonzero K0 under `multi`. **Next gate item: G7-7a**
(data lead: `cases/rts_gmlc_x_my`, `_my_prm`, `_my_collapse`).

**2026-12-24 P31 done (prep, scheduled burst; branch `prep` b387244):** `scripts/provenance_audit.py` + `reports/drafts/provenance-audit-5b.md`
(4,798 blank/verify cells, mostly repeated "from memory" rts_gmlc_x candidate-cost text). Citations: `_hgas` HH 2022 6.45 vs knob 7.00 (−7.9%);
runners public 4 CPU/16 GB ok, private 8 GB vs 7 GB in gate-5b.md. **Needs owner (non-blocking, gate review):** X-family battery 4 h cost
>10% off NREL ATB/cost report (334 vs 412.5 $/kWh, −19%; recommend keep until ATB replaces all costs); wind/PV ATB 2024 borderline (−13% / +10%);
LDES citation is Nature Energy, not Joule. No prep item left.

**2026-12-24 G7-7a done (scheduled burst):** `cases/rts_gmlc_x_my`, `_my_prm`, `_my_collapse` (generator `scripts/make_rts_gmlc_x_my.py`;
2025/30/35 + tail 2040, ρ 7 % real, load +1.5 %/yr, ATB-Moderate-shape multipliers recalled, PJM class ELCC/IRM 17.8 %→20 %; all `assumed/low`;
DECISIONS 110). Smoke N_y = 2 full size: 69–102 s, health pass; collapse Z = 2 × single-year Z exactly; κ 220k/189k $/MW-yr UCAP. Findings for
G7-8/G7-11: collapse builds degenerate across zones (judge Z + system totals by tech, not per-zone builds); F7-0-2 banner only in
`basis`/README (header banner needs `run_header` change). Cases skipped on the tab until the Actions run. **Next gate item: G7-7b**
(data lead: `scripts/gen_pjm_scale_synth.py` + `cases/pjm_scale_synth_y1`).


**2026-12-24 G7-7b done (scheduled burst):** `scripts/gen_pjm_scale_synth.py` (`--years 1|2|4|6`, seed 7702) + `cases/pjm_scale_synth_y1`
(SYNTHETIC, all `assumed/low`; 20 zones, 26 links, 40 existing + 20 gas candidate thermal clusters = 60, wind/solar/4 h battery candidate
per zone, 16 given periods, `my.mode=multi`, `ra.prm` on; DECISIONS 111). y1: 207k × 237k, 669k nnz, IPM + crossover 157 s (simplex > 5 min, so
the case sets `solver: ipm`), 533 MB, health 42/42. LP size N_y 2/4/6: 1.25M/2.49M/3.74M nnz; b = 0.963 over {1,2,4,6} (1.000 over {2,4,6};
N_y = 1 uses the single-year form). **For G7-8/G7-10b:** N_y = 4 ≤ 30 min untested; "60 thermal clusters" read as incl. the 20 candidates.
**Next gate item: G7-8** (verifier, Actions: C7-1 judged runs + ρ ± 2 pt + D7-7; also read `gate5b-presolve-*` from run 51477912711).

**2026-12-24 G7-8 done (scheduled burst):** C7-1 judged on Actions (runs 51544367252, 51545730673): both `rts_gmlc_x_my` variants pass health
(UNEXPLAINED = 0 every year), PV zero profit, C1–C9/L1, collapse (Z rel 6e-15, tech totals 4e-16), size bound, ≤ 5.8 min; κ_y 225/193/190/180
k$/MW-yr; ρ ±2 pt moves Z +17/−13.5 %, builds little. PRM on closes adequacy on `rts_gmlc_x` (FY USE 0). D7-6 peak RSS 2.61 GiB. **D7-7 fails
as worded on 5/6 X-family cases under presolve on** (degenerate vertex moves FY metrics; X(16) Z and MW by tech identical; all Q within limits),
passes 6/6 with presolve off → owner/gate-review question (DECISIONS 112). D7-1: `_tr4` 1.65×, `_tr8` 1.36× slower with presolve on (findings;
`_tr8` 1 sample only); `nodal` health failure → fix item **G7-8f**. Evidence `reports/gate-7-evidence.md` A–D. **Next gate item: G7-8f.**


**2026-12-24 G7-8f done (scheduled burst):** `_nodal` X(12) was never judged at Gate 6 (n = 4 only). Root cause from the stored Actions outputs
(no re-solve): line `ac_c11` at its limit with μ = 6.3e-3 < tol_π was left out of the loop binding set K, so π ≠ λ − Σ_K Hμ by 6.3e-3 →
`loop_alpha` 7.7e-3 and one UNEXPLAINED bus-hour (presolve on and off alike). Fix F-0.8 amendment 4 (K uses |μ| > 1e-7; DECISIONS 113);
verifier tests `tests/test_g7_8f_loop_binding.py` (11 pass, 6 fail pre-fix); fast tier 1726 passed / 0 failed. X(12) re-run dispatched
(`g7-8f-nodal-diag.yml` job `rerun`, ~75 min): **G7-9 (or the next Actions-reading item) reads its log** (health must pass; else a finding).
**Next gate item: G7-9** (verifier, Actions: D7-2 Q20 on X-family; D7-3 robustness).

**2026-12-24 G7-9 done (scheduled burst):** Actions run 51556067252 (`gate7-g79.yml`, judge `scripts/g7/g79_judge.py`). **D7-2 Q20 passes** on
`_x`, `_ret`, `_hgas`, `_green`, `_green_cp` (|R^FY_pk − C^fix_pk|/C ≤ 0.078, presolve on and off; `_lcstor` waits for D7-4 X0). **D7-3 passes**
(Q2, Q3, Q16, Q17r on `_x`/`_green_cp` × load stress / alternate year; health ok, UNEXPLAINED 0). For the gate review (DECISIONS 114): Q20 on
`_x` alternate year is +0.201 (reported, not a D7-3 criterion) before lifting the scarcity-revenue restriction; `g7_8_judge.py` `q_lines`
matched no Q3 rows (D7-7 Q3 covered by MW-by-tech only). **Next gate item: G7-10a** (`_lcstor` X0, `_hgas` timing on Actions);
also read the G7-8f nodal re-run log (`g7-8f-nodal-diag.yml` job `rerun`).

**2026-12-24 G7-10a done (scheduled burst):** workflow `gate7-g710a.yml` (push-triggered on its own file; dispatch 404s off `main`), judge
`scripts/g7/g710a_judge.py`, fallback case `cases/rts_gmlc_x_lcstor_1z` (copper plate, generator `scripts/g7/make_lcstor_1z.py`, `derived`;
skipped on the tab). Run **51564821965**: `xq` X(16,4) done (160 s, 2.2 GiB); **D7-5 passes** (`_hgas` median k4/k0 = 0.87 presolve, 1.09 IPM,
3 samples each, RSS ~0.5 GiB). `x0-full` / `x0-1z` still running (presolve ≤ 170 min, then IPM; ≤ ~5.8 h). **G7-10b (or the next
Actions-reading item) reads the judge job log** of run 51564821965 (D7-4 route + Q2/Q3/Q16/Q17r/Q19/Q20 on `_lcstor`, D7-6 RSS); also still
unread: G7-8f nodal re-run (run 51555571701, in progress at 10:26Z). Do not edit `gate7-g710a.yml` until the run ends (a push re-triggers it).
**Next gate item: G7-10b.**

**2026-12-24 G7-10b done (scheduled burst):** workflow `gate7-g710b.yml` (push-triggered) + judge `scripts/g7/g710b_judge.py`; ledger rows `my.mode`,
`ra.prm` (complexity) and G7 rows (performance; C7-2 cells "pending run 51566029986"). Run **51566029986**: N_y = 1 done (207k × 237k, 669k nnz,
health pass, Z equal ≤ 1e-11): IPM presolve on 133 s / 0.46 GiB, presolve off 181 s, simplex 429 s. N_y 2/4/6 running (caps 180/300/340 min).
Also read: **G7-8f nodal X(12) re-run passes** (run 51555571701: UNEXPLAINED 0, health warn = `ts.fit` only, 4,012 s, 1.0 GiB); **`_lcstor_1z`
X0 solved** with presolve in 204 s (2.97 GiB, health pass); full `_lcstor` X0 still running. **Next gate item: G7-11** (Opus spec trace); the
next session also reads the judge logs of runs 51564821965 (D7-4) and 51566029986 (C7-2, D7-6) and fills the "pending" ledger cells.

**2026-12-24 G7-11 done (scheduled burst):** `reports/gate-7-spec-trace.md` — both blocks MATCH A1–A10 except **F7-11-1** (latent A4 mismatch:
a candidate's nonzero K0 under `multi`, N ≥ 2, is counted twice, in `cap_acc`/K and on the capacity/`prm` RHS; no repo case has it, health
passes silently) → fix item **G7-11-fix1**. F-0.8 amendment 5 (§7.9.7 wording, storage class rule). Carried items closed (DECISIONS 117):
`_nodal` presolve-off revenue_identity = tolerance; `q_lines` defect confirmed (D7-7 verdict unchanged); banner ok; judge readings faithful.
D7-4 read (run 51564821965): `_lcstor` X0 solved (2,268 s); Q2–Q18 pass; **Q19 and Q20 (−0.214) fail** → gate-review owner questions, DECISIONS
101(3) restrictions stay. Still pending: C7-2 N_y 4/6 jobs of run 51566029986 (fill "pending" ledger cells). **Next gate item: G7-11-fix1**, then G7-12.

**2026-12-24 G7-11-fix1 done (scheduled burst):** loader rule in `multiyear/data.py::_existing` + formulation §7.0.8 line (DECISIONS 118):
candidate rows of `existing_by_year` need `k0_mw = 0`, `e0_mwh` 0/blank (DataError names resource and year). Verifier tests
`tests/test_g7_11_fix1_candidate_k0.py` 22 pass (7 failed pre-fix); fast tier 1750 passed / 0 failed. No case result moves. **Next gate item: G7-12**
(review → AWAITING_OWNER_REVIEW).

**2026-12-24 G7-12 done (scheduled burst):** review `reports/gate-7-review.md` (PM + markets reviewer, Opus; DECISIONS 119); STATUS
AWAITING_OWNER_REVIEW, no gate work until the owner answers. Recommendation: pass with findings. C7-2 logs read: N_y = 2 / 4 IPM solve
714 / 3,040 s (N_y = 4 **50.7 min > 30 min**), nnz b{2,4} = 1.000, RSS 1.25 GiB, health pass; N_y = 6 + fitted b pending the judge job
(prep P33). **Top 3 owner decisions:** (4b) waive the C7-2 30-min bar for Gate 7 and carry multi-year solve time to Gate 8 [yes];
(5b) keep the DECISIONS 101(3) scarcity-revenue and storage-value restrictions (Q20 `_lcstor` −0.214, Q19 zone swap) [yes, keep];
(8) merge `gate-7` to `main`, pass with findings, once CI on the G7-11-fix1 head is green and the C7-2 judge result is recorded [yes —
owner decides]. Defaults recommended: `my.mode` `single`, `ra.prm` off. Prep next: P33, then P34.
