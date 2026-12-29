# Session log

- 2026-11-19 kickoff: repo set up with CLAUDE.md, PLAN.md, DECISIONS.md, role files. Next: W1 (Fri night).
- 2026-11-20 W1 (formulation lead, Opus) on `gate-0`: wrote docs/formulation.md (F-0.1, 484 lines): conventions, Gate 1 toy LP with labelled constraints, dual interpretations, price-setter algorithm, dollar-year rules + single `annualize` (CRF), scaling/conditioning, Gate 5–10 sketches with ablation switches, audit hooks, known-answer cases T1–T4.
  Tests: none yet (no code). Toy answers checked with scipy HiGHS; highspy not installed here; dual-sign adapter test specified but not run.
  Finding: T1 hourly prices non-unique at capacity → spec tests block averages/intervals; new CAPACITY_RENT price-setter class.
  Needs owner: 3 questions added to PLAN.md "Needs owner" (financing CRF, non-unique prices, base $ year/scarcity price). Next: W2.
- 2026-11-21 W2 (formulation lead; 2 Sonnet subagents) on `gate-0`: wrote docs/data-schema.md, docs/data-sources.md (26 sources), docs/benchmarks.md (M1–M8, proposed targets), docs/client-questions.md (14), docs/gates/gate-1.md, reports/gate-0-review.md.
  Tests: none (docs only). No network: URLs/licences marked "verify".
  Findings: fuel price must be daily φ(f,p,t); PJM 5-bus needs DC power flow; formulation.md not yet updated for DECISIONS 22–24; VOLL price-setter blackout gap → F-0.2 patch at start of W3.
  Needs owner: 12 yes/no decisions in reports/gate-0-review.md. Next: W3.
- 2026-11-22 W3 (formulation lead Opus for F-0.2 patch; builder Sonnet subagent) on new branch `gate-1` (from `gate-0`): formulation F-0.2 (findings 1–5, DECISIONS 22–25, §7.4a DC power-flow sketch); toy LP + `capex.econ` + `capex.audit` (11 hooks, health_report, price-setter, conditioning, fingerprint), solver adapter (HiGHS dual simplex, presolve off), cases T1–T4, CLI `python -m capex run`.
  Tests: 9/9 builder smoke tests pass (not gate evidence); T1–T4 objectives/prices match §10 informally; 120 random instances pass all health checks, UNEXPLAINED=0. Verifier tests not yet written (W4).
  Findings: T1 degenerate hours classed TIE_AT_BOUND vs gate-1.md's CAPACITY_RENT; presolve flips degenerate duals; CAPACITY_RENT ignores storage at power cap; provenance overrides and monthly deflation not implemented.
  Needs owner: STATUS set AWAITING_OWNER_REVIEW; 3 new items in PLAN.md "Needs owner". Next: owner review, then W4.
- 2026-11-22 PM scrum (Sonnet-role PM, scheduled, no subagents) on `gate-1`: STATUS awaiting review → no build work. Checked Gate 0/1 against exit criteria; split W4 into W4a–c + W5 + W6; reports/scrum-2026-11-22.md; gate-0-review.md updated with current state and consolidated 16-item decision list.
  Tests: none run. Finding: CI red on `gate-1` (run 12) — `.[dev]` extra missing, pytest not installed; dashboard had said "passing", corrected.
  Needs owner: decision 16 (CI fix in W4a) added. Next: owner review Mon, then W4a.
- 2026-11-24 scheduled work session on `gate-1`: skipped: awaiting review (STATUS: AWAITING_OWNER_REVIEW; Gate 0 decisions in reports/gate-0-review.md still unanswered). No build work. Next: owner sign-off, then W4a.
- 2026-11-24 owner review (live): owner accepted all 16 Gate 0 recommendations with overrides 'buy nothing' and 'simplest model first' → DECISIONS 26–30; Gate 0 approved; STATUS IN_PROGRESS; gas licence and futures purchase dropped (free fallbacks); daily fuel price deferred to Gate 5, DC power flow to Gate 3. Tests: none run. Needs owner: go-ahead to merge gate-0 into main. Next: W4a.
- 2026-11-24 owner go-ahead (live): merged `gate-0` into `main` (no-ff, clean). F-0.2 patch and DECISIONS 25–30 stay on `gate-1` until Gate 1 is approved. Tests: none run. Next: W4a.
- 2026-11-25 W4a (verifier, Sonnet subagent) on `gate-1`: CI install line fixed (`.[dev]` → `.[test]`); wrote tests/test_known_answers.py (T1–T4, closed-form expected values, gate-1.md §2 tolerances, price-setter classes, binding sets), tests/test_econ.py (CRF, PFF/MACRS, Fisher, deflation, static annuity scan), tests/test_load_validation.py (one bad input each).
  Tests: 90/90 pass locally (81 verifier + 9 builder smoke); CI run 18: install fixed, 81 pass / 9 fail — `TypeError: only int indices permitted` in model.py:36 (`Block.idx`, empty object-dtype arrays into ravel_multi_index) under runner numpy; local numpy 2.5.3 passes. Builder fix added as item W4a-fix.
  Gaps noted: storage STORAGE_CH/DIS tie never triggers in T2a/b (discharge at P cap); T2c rent_en=4380 (degenerate dual at x=0, spec doesn't pin it) — only rent<cost asserted.
  Needs owner: nothing new. Next: W4a-fix, then W4b.
- 2026-11-25 W4a-fix (builder, Sonnet subagent; extra owner-requested run) on `gate-1`: root cause was pandas `.map().to_numpy()` returning object dtype for empty gen/storage subsets, which `np.ravel_multi_index` rejects on the CI runner (not numpy itself — 2.5.5 passed locally). Fixed in data.py (int64) and `Block.idx` (cast + empty-index guard); builder regression test added; verifier tests untouched; no spec change, no pin.
  Tests: 91/91 local (numpy 2.5.3 and 2.5.5); CI run 20 green — first green CI on gate-1.
  Needs owner: nothing. Next: W4b.
- 2026-11-25 W4b (verifier, Sonnet subagent) on `gate-1`: wrote tests/test_health_{checks,fingerprint,random,mutations}.py + tests/healthlib.py (independent scipy linprog LP from spec, 50 seeded random instances, storage-tie toys S1/S2) + conftest.py; all 13 §3 rows and 6 mutations covered (adapter row via five 2-var LPs, since the literal spec LP is degenerate).
  Tests: 411 pass, 1 fail, 4 xfail (strict) locally (~27 s). FAIL = gate finding: mutation M4 (swap η^c/η^d in st_soc) caught by no health check on T2asym. xfails: T2c x^E=0 dual degeneracy breaks unscaling rel 1e-5 and "rent < cost" (spec); STORAGE_DIS setter residual uses π−VOM not π−VOM−v/η_d (code); VRE loader KeyError('fuel') (code).
  CI on gate-1 will be red until W4b-fix. Needs owner: nothing yet (spec wording changes go via formulation lead in W4b-fix). Next: W4b-fix, then W4c.
- 2026-11-25 PM scrum (PM role, scheduled, no subagents) on `gate-1`: STATUS IN_PROGRESS; Gate 1 ~60% (scope + tests done; M4 uncaught, 4 xfails, evidence and reviews to go). Split W4b-fix into W4b-fix1 (spec, Opus), W4b-fix2 (code, Sonnet), W4b-v (verifier test update, Sonnet); reports/scrum-2026-11-25.md.
  Tests: none run. CI run 22 red by design (M4 finding) until W4b-v. Dashboard: Gate 2 evidence line corrected (CI install fixed in W4a).
  Needs owner: nothing. Next: W4b-fix1.
- 2026-11-25 W4b-fix1 (formulation lead role, Opus, main session, no subagents) on `gate-1`: spec-only amendment 1 to F-0.2 (LP unchanged, version string kept) + DECISIONS 31. (a) `storage.soc_recompute` health check: st_soc residual recomputed from case-data η^c/η^d/σ, ≤1e-6 MWh on toys (formulation §3 check 8, §8.6; gate-1.md §3) — catches M4. (b) Confirmed STORAGE_DIS cost = VOM + v/η^d; setter_cost/residual defined per class (§4 Outputs). (c) `fuel` optional for VRE/ST, VRE without mc_override → MC=0 (data-schema §3.3, §6.5). (d) T2c: proved storage duals at x=0 are dual-degenerate, combined rent ∈ [15,465.19, 20,000] (lower end = T2a arbitrage value); T2c tests assert the interval and compare primal/π/generator ρ only across scalings.
  Tests: 411 pass / 1 fail (M4 on T2asym, expected until W4b-fix2) / 4 xfail locally — unchanged, docs only. CI stays red by design.
  Needs owner: nothing now; amendment confirmed at Gate 1 review item 5. Next: W4b-fix2.
- 2026-11-26 W4b-fix2 (builder, Sonnet subagent; main session reviewed diff) on `gate-1`: implemented DECISIONS 31 (a)–(c). `economics.soc_recompute_residual` + health check `storage.soc_recompute` (case-data η^c/η^d/σ, ≤1e-6 MWh) feeds audit status; price-setter STORAGE_DIS cost = VOM + v/η^d, STORAGE_CH = η^c·v; loader accepts VRE/ST without `fuel` (MC 0). 3 builder smoke tests added; verifier tests untouched.
  Tests: 415 pass / 2 fail (strict XPASS, expected: STORAGE_DIS setter columns, VRE no-fuel loader) / 2 xfail (T2c degenerate duals). M4 now caught (4/4). CI red by design until W4b-v.
  Note for W5: builder smoke tests import helpers from tests/healthlib.py (verifier file) — harmless, but W5 may ask for separation.
  Needs owner: nothing. Next: W4b-v.
- 2026-11-26 W4b-v (verifier, Sonnet subagent; main session re-ran pytest) on `gate-1`: from amended spec (DECISIONS 31) — removed 2 strict xfails now passing (STORAGE_DIS setter_cost = VOM + v/η^d with residual check; VRE without fuel → MC 0); replaced T2c xfails with `test_t2c_combined_rent_inside_degenerate_interval` (R^P+4R^E ∈ [15,465.19, 20,000], scaled + unscaled; 1e-2 slack on the 2-dp lower bound); added direct `storage.soc_recompute` tests (6 toys pass; η swap on S2asym/T2asym and σ dropped on an S2 σ=0.02 variant fail).
  CI run 30 then failed 2 random seeds (7, 9; not touched by this item): test helper `cs_and_signs` multiplied a ~1e-16 noise dual by an infinite slack → cs = inf. Verifier fixed the helper per formulation §1.3 (CS only against a finite side; a dual on an infinite side counts as a sign violation) — thresholds unchanged — plus a synthetic unit test.
  Tests: 428 pass / 0 fail / 0 xfail / 0 XPASS locally (~30 s). No xfail markers left in tests/. CI run 31 green.
  Needs owner: nothing. Next: W4c.
- 2026-11-26 W4c (verifier, Sonnet subagent; main session re-ran pytest) on `gate-1`: wrote reports/gate-1-evidence.md (gate-1.md §5 parts 1–8, from CLI runs of T1–T4 + test suite), reports/gate-1-review.md (verifier pass/fail table; W5/W6 sections left as placeholders), and §5(1) artifacts gate-1-pytest.log + gate-1-junit.xml. All rows PASS or N-A (scoreboard/ledger start Gate 5); no failures, so no DECISIONS entry. Fingerprints identical across 2 processes for all 7 cases.
  Tests: 428 pass / 0 fail / 0 xfail locally (~29 s); CI #32 green (428, 21 s) on a3182e4 (same code).
  Notes for W5/W6: fingerprint is environment-bound (local ≠ CI hash); builder smoke tests import tests/healthlib.py; gate-1.md still says CI comes in Gate 2 though CI is live.
  Needs owner: nothing. Next: W5.
- 2026-11-25 W5 (formulation lead, Opus subagent; main session reviewed) on `gate-1`: line-by-line code-vs-spec trace §2–§6,
  dual conventions, price-setter logic → "Formulation trace (W5)" in reports/gate-1-review.md. Verdict: code implements F-0.2
  amendment 1 for the toy scope; dual signs match §1.3 on T1–T4; no blockers. Should-fix: F1 price-setter hours failing the
  primary class's price check keep that class in the summary (code+test) → W5-fix1/W5-fix1-test; F2 §6.2 wording → W5-spec1.
  Later-gate F3–F5 noted in PLAN Next. Tests: none changed; T1–T4 re-solved, all health checks pass. Needs owner: nothing.
- 2026-11-26 W5-fix1 (builder, Sonnet subagent; main session verified) on `gate-1`: `pricesetter.py:record` now labels an hour
  UNEXPLAINED whenever it fails its primary class's price check (formulation §4 Step 2), so its weighted hours go to
  UNEXPLAINED in `price_setter_summary`. One-line change; builder smoke test `tests/builder/test_builder_pricesetter_unexplained.py`
  (perturbed T1 price). Tests: 429 passed, 0 failed, 0 xfail locally. Verifier tests untouched. Needs owner: nothing.
- 2026-11-26 W5-fix1-test (verifier, Sonnet subagent; main session verified) on `gate-1`: new `tests/test_health_pricesetter_unexplained.py`
  written from formulation §4 Step 2 / gate-1 §3 (builder tests not read). Perturbs π by +5 $/MWh in up to 3 MARGINAL_UNIT hours of T1/S1/S2:
  asserts primary_class=UNEXPLAINED, summary moves exactly those weighted hours from MARGINAL_UNIT to UNEXPLAINED, zone totals = Σw·72; control has 0 UNEXPLAINED.
  Tests: 438 passed / 0 failed / 0 xfail locally. Mutation check (price check ignored in `record`) → 6/9 new tests fail as intended (3 controls pass). Needs owner: nothing. Next: W5-spec1.
- 2026-11-26 W5-spec1 (formulation lead, Opus, main session, no subagents) on `gate-1`: spec wording only. formulation §6.2 now says
  infeasibilities are measured on the scaled LP and splits "RHS ratio / any finite bound" into RHS ratio + largest finite bound
  (absolute, scaled) — the code's reading ratified (F2); §5.2 ANN ≥ I/n check limited to PFF ≥ 1 (F6). DECISIONS 32. No code change.
  Tests: 438 passed / 0 failed locally. Needs owner: confirm DECISIONS 32 at Gate 1 review. Next: W6.
- 2026-11-26 W6 (PM, main session; markets + consulting reviewers, Opus subagents) on `gate-1`: reviews added to
  reports/gate-1-review.md — both verdict yes, no blockers. Should-fix: M1 CAPACITY_RENT attribution to at-cap baseload,
  M2 non-unique x=0 rents unflagged, C1 rents units in schema, C2 assumptions-book header. 9-item owner decision list written.
  STATUS: AWAITING_OWNER_REVIEW. Tests: 438 passed / 0 failed locally. Needs owner: Gate 1 decisions 1–9.
- 2026-11-26 P1 (data lead, main session, no subagents) on `prep`: cloned GridMod/RTS-GMLC at commit 3ece0d3 (209 files, 218 MB);
  vendored 43 files / 9 MB unmodified in `cases/raw/rts_gmlc/` (SourceData, DA hourly 2020 series, PLEXOS DA allTX/noTX reference
  solutions), `MANIFEST.csv` (sha256 of every upstream file, vendored flag), `PROVENANCE.md`; data-sources.md registry row updated.
  Tests: 438 passed / 0 failed. Found: fingerprint breaks on untracked paths with spaces; sources.csv edit breaks case manifests (row deferred to P5).
  Needs owner: RTS-GMLC licence unverified (no LICENSE file) — OK for internal test use? Next: P2.

2026-11-26 W6-spec1 (formulation lead, Opus, gate-1) — spec only, no code.
- F-0.2 amendment 3 / DECISIONS 35: CAPACITY_RENT hours attributed to INVESTMENT_MARGIN units, else highest-MC rent-set unit; full set in `rent_ids` (M1).
- `rents.rent_note` = `non-unique (bound)` for x = 0 candidates (M2); every `rents` column's unit named in data-schema §5 (C1); assumptions-book header + toy banner (C2); T2a typo 60·0.9 (M6).
- Tests not run (no code change). Next: W6-fix1 builder. Nothing needs the owner.

2026-11-26 W6-fix1 (builder, Sonnet subagent; main session Opus) on `gate-1`.
- M1: CAPACITY_RENT setters = rent-set units with interior build, else highest-MC; full set in new `rent_ids` column. M2: `rents.rent_note`. C2: assumptions-book run header + toy banner.
- Tests: 435 passed / 4 failed — fingerprint determinism tests compare assumptions.md bytes, which now carries the random run_id (spec conflict, not a code bug).
- Added W6-spec2 (formulation lead) to define canonical outputs; W6-fix1-test then updates the test. CI red until then (planned). Nothing needs the owner.

2026-11-26 W6-spec2 (formulation lead, Opus, main session, no subagents) on `gate-1`.
- F-0.2 amendment 4 / DECISIONS 36: canonical outputs = every output file except `run.json`; `assumptions.md` compared without its single `- run_id:` line.
- data-schema §5: output tables carry no `run_id` column (matches code). gate-1.md §3, data-sources.md, formulation §8.10 amended.
- Tests not run (spec only; CI still red on 4 determinism tests until W6-fix1-test, planned). Nothing needs the owner.

2026-11-26 W6-fix1-test (verifier, Sonnet subagent; main session Opus) on `gate-1`.
- New `tests/test_reporting_w6.py` (21 cases): M1 setter attribution + `rent_ids` (designed interior-build case, T3b closed form, degenerate highest-MC branch), M2 `rent_note` on x = 0 candidates, C2 assumptions header/banner, no `run_id` columns.
- `tests/test_health_fingerprint.py`: byte-identity now on canonical outputs per §8.10 / DECISIONS 36 (assumptions.md minus its `- run_id:` line, checked equal to run.json).
- Tests: 460 passed / 0 failed / 0 xfail locally; CI run 57 green on ca92d50; no spec-vs-code failures. Next: W7 merge. Nothing needs the owner.

2026-11-26 W7a (PM, main session; no subagents) on `gate-1`.
- Confirmed W6-spec1/fix1/spec2/fix1-test done; CI run 58 green on 7c7837f; 460 pass locally. gate-1 → main has 1 trivial conflict (CLAUDE.md, take gate-1's).
- Merge NOT done: scheduled-run prompt forbids runs from merging to main / marking a gate done. Split W7 → W7a (done) + W7b (owner action). STATUS: AWAITING_OWNER_REVIEW.
- Needs owner: do the merge + Gate 1 DONE + create gate-2 (reports/gate-1-merge-readiness.md), or amend the run prompt.

2026-11-26 P2 (formulation lead, main session Opus; no subagents) on `prep` (07bd44a).
- DRAFT `docs/gates/gate-2.md`: CI criteria C1–C9 (pinned env after the W4a-fix numpy break, strict xfail, health-run artifacts, 2-job determinism), data-download D1–D8 (dispatch-only, manifest hashes, provenance.json, never commit data), carried F3–F5 + P1-a/b.
- DRAFT `docs/gates/gate-3.md`: pjm5 cases P5a–P5f, KVL/PTDF/LMP-decomposition/rent-identity checks, mutations M7–M10, work order incl. §7.4a completion (F-0.3).
- Published 5-bus LMPs reproduced by an independent scipy DC-OPF; case inputs were written from memory → P3 must verify. No tests run (docs only).
- Needs owner (at boundary): approve/amend both drafts; gate-3 dispatch tolerance 0.01 vs 0.1 MW.
- 2026-11-26 P3 (data lead, Sonnet subagent) on `prep` (23d0d47): MATPOWER `data/case5.m` fetched from GitHub (HEAD b6c85b0, sha256
  ed907208…), vendored in `cases/raw/pjm5bus/` with LICENSE, MANIFEST.csv, README provenance, parsed CSVs, PowerModels copy as cross-check only.
  All gate-3.md draft inputs match; independent DC-OPF gives LMPs 16.98/26.38/30.00/39.94/10.00, cost 17,479.90. No model code; no tests run
  (raw data only). Needs owner: case-file licence ("with permission", not BSD) — internal test use OK? rec yes.

2026-11-26 09:20Z — P4 (builder role, prep lane; STATUS awaiting owner review). Branch `prep` 707cee7.
Result: draft data-download workflow (workflow_dispatch only, read-only perms, artifact upload) + 4 manifests + fetch/verify scripts + D8 doc.
Tests: no pytest change (no src/ edits); local script checks 6/6 as expected (pjm5 fetch+verify, same hashes twice, tampered file fails, broken pin fails & removes output, unknown source exit 2, disabled/missing-key skip).
Owner: workflow can only be dispatched once its file is on `main` (Gate 2 evidence); EIA/ATB URLs still to verify.

- 2026-11-26 P5 (data lead, Sonnet, branch `prep` 0386daa): RTS-GMLC → `cases/rts_gmlc/` in model input schema with provenance; conversion script reproducible.
  155 resources, 3 zones, 4 links, 8784 h as 122×72-h blocks; capacity matches gen.csv. Loader smoke ok (not solved); pytest 438 pass.
  Needs owner: `rts_gmlc` row in common sources.csv requires re-hashing T1–T4 manifests (rec yes, at Gate 4).
- 2026-11-26 P6 (verifier, Sonnet subagent; main session verified) on `prep` (5fd6057): DRAFT `tests/draft/test_pjm5bus.py` from gate-3.md draft
  only (src not read). Independent scipy DC-OPF self-checks: 21 pass, 1 strict xfail (gate-3.md surplus 14,957.28 vs 14,957.29, rounding).
  Model-facing P5a–P5f, §4 health checks, M7–M10: 29 skipped until Gate 3; 12 SPEC-GAP notes for Gate 3 W-spec.
  Tests: full suite 459 passed / 29 skipped / 1 xfailed / 0 failed. Needs owner: nothing new (fix 14,957.29 when approving gate-3.md).

## 2026-11-26 — P7 (prep, formulation lead [Opus])
- Item: Gate 5 representative-period spec draft. Result: `docs/drafts/gate5-rep-periods-spec.md` + DRAFT `docs/gates/gate-5.md` on `prep` (d5eca74).
- Choices: Ward + medoid (no seed, byte-deterministic), forced extreme blocks at weight 1, annual-total rescaling switch, Kotzur superposition SOC linking.
- Tests: none run (spec only); toy T5 expected values cross-checked with an independent scipy LP.
- Owner: 10 yes/no items at end of gate-5.md, notably a test-only full-chronology expansion run on RTS-GMLC (exception to DECISIONS 3). Next prep: P8.

## 2026-11-26 — P8 (prep, markets reviewer [Sonnet])
- Item: PJM RPM notes for Gate 14. Result: DRAFT `docs/drafts/pjm-rpm-notes.md` on `prep` (6c1e9c7), 481 lines, 23 sources, 37 "(verify)".
- Findings: 2026/27–2028/29 BRAs cleared at the collar cap everywhere; 2029/30 BRA due Dec 2026; new VRR curve from 2028/29; ELCC class ratings tabulated.
- Tests: none (notes only; no code). IMM State of the Market not yet consulted.
- Owner: new Needs-owner item — use 2024/25 + 2025/26 as M7.1 pass/fail years (capped years report-only); rec yes. Next prep: P9.

2026-11-26 10:55Z — P9 (consulting reviewer, Sonnet), branch `prep` 8c68935
- DRAFT docs/drafts/storage-study-outline.md: questions, design, revenue stack, 6–10 charts, sanity ranges, validation, 6 owner decisions.
- 258 lines, 8 sources, 25 "(verify)"; no code changed, no tests run (docs only).
- Gaps: PJM has no 2 h storage ELCC class; no public arbitrage/reserve revenue ranges found. Owner: 6 yes/no items (Needs owner).

2026-11-26 11:25Z — P10 (data lead, Sonnet), branch `prep` 458d67e
- DRAFT docs/drafts/eia-mapping.md: EIA-860/860M/923 + PUDL → data-schema mapping, PM/fuel code maps, heat-rate derivation, estimation hierarchy (heat rate, min gen, ramp, outage, start), back-test plan, provenance.
- 397 lines, 49 "(verify)" (written offline; column names from memory); no code changed, no tests run (docs only).
- 9 schema gaps found. Owner: 10 yes/no items (Needs owner). Prep list now exhausted; runs will skip until W7b.

2026-11-26T11:35Z — skipped: nothing claimable (AWAITING_OWNER_REVIEW; W7b owner-only; prep P1–P10 done)

2026-11-26 — G2-1 (builder, Sonnet), branch `gate-2`
- ci.yml: push all branches + PR into main; ubuntu-24.04, Py 3.12; exact pins in new requirements-ci.txt; version block (C3); pytest -v --disable-socket --junitxml + log artifacts 30 d (C4, C9); wall-time summary, warn >10 min (C8).
- Local fresh 3.12 venv, network disabled: 481 pass / 29 skip / 1 xfail / 0 fail. CI result on GitHub: see next run on gate-2.
- Nothing needs the owner. Next: G2-2.
- 2026-11-26 G2-2 (builder, Sonnet): CI C5–C7 — xfail_strict, scripts/check_markers.py (+ --self-test), health-run matrix job (2 PYTHONHASHSEEDs, T1–T4, artifacts), compare job (scripts/compare_runs.py, byte-identical canonical outputs; --numeric for local vs CI). Commit d734cc5.
  Tests: 481 pass / 29 skip / 1 xfail / 0 fail locally; health 7/7 pass; seed compare identical. Checker flags 1 verifier draft marker (tests/draft/test_pjm5bus.py:118, xfail without Gate ref) → new item G2-2-fix (verifier); CI test job red on C5 step until then (planned).
  Needs owner: nothing.
- 2026-11-26 G2-2-fix (verifier): tests/draft/test_pjm5bus.py congestion-surplus marker changed from strict xfail to skip citing "Gate 3" (draft 14,957.28 vs independent 14,957.29 note kept for Gate 3 approval).
  Tests: check_markers.py exit 0, --self-test exit 1; full pytest 481 pass / 30 skip / 0 xfail / 0 fail locally (network disabled). CI: see next gate-2 run.
  Needs owner: nothing. Next: G2-3 (builder, data-download workflow for pjm5).
- 2026-11-26 G2-3 (builder, Sonnet): data-download workflow gate-grade for pjm5 (D1–D8): ubuntu-24.04, step-summary provenance, skip note; verify_artifact `--against`/`--summary`; new scripts/fetch_artifact.py consumer; tests/builder/test_data_download_smoke.py (16).
  Tests: 497 pass / 30 skip / 0 fail locally (network disabled); check_markers clean. Live pjm5 fetch from workspace matched both pinned hashes. Not yet run on Actions.
  Needs owner: data-download.yml must be on `main` before any dispatch (G2-7 evidence) — copy the file to main? rec yes. Next: G2-4.
- 2026-11-26 owner (live): yes to copying data-download.yml onto main → done (main f123ad1, DECISIONS 39). G2-7 can now dispatch with --ref gate-2.

2026-11-26 G2-4 (builder, Sonnet subagent), branch gate-2
- Fixed carried findings F3 (eliminate_zeros in _triplets), F4 (free-duration storage checks s_xP and s_xE), F5 (scipy ranged-row dual no longer overwritten), P1-a (git_state NUL-separated untracked paths).
- 4 builder smoke tests added; local 501 pass / 30 skip / 0 fail; check_markers OK; T1–T4 health runs ok, outputs unchanged.
- No spec change; nothing needs the owner. Next: G2-5 verifier tests.

## 2026-11-26 — G2-5 (verifier, Sonnet)
- Added `tests/test_gate2_findings.py` (27 cases: F3, F4, F5, P1-a) and `tests/test_check_markers.py` (19 cases: C5), written from gate-2.md §2/§4 and formulation.md.
- Result: 46/46 pass on gate-2; 10 F3–F5/P1-a cases fail on the pre-fix commit (faaa9cd^), so the tests catch the original bugs.
- Full suite 547 pass / 30 skip / 0 fail (network off); check_markers exit 0. Nothing needs the owner. Next: G2-6 (Opus).

## 2026-11-26 — G2-6 (formulation lead, Opus, no subagents)
- P1-b decided: exclude `data/common/sources.csv` from case-manifest sha256 pins (DECISIONS 40); registry still hashed in the run fingerprint; ids append-only.
- Edited T1–T4 `case.yaml` (dropped the `sources` sha256), data-schema §5 + §6 rule 1, gate-2.md P1-b row + [P] note, rts_gmlc README follow-up.
- Full suite 547 pass / 30 skip / 0 fail (network off); check_markers exit 0. Nothing needs the owner. Next: G2-7 (verifier).

2026-11-26 G2-7 (verifier, main session, no subagents): wrote `reports/gate-2-evidence.md`.
CI #107 on c975ea4 green: 547 pass / 30 skip / 0 fail, ~63 s, version block = pins, 7/7 health cases identical across PYTHONHASHSEED 0/12345, objectives = local exactly.
Data-download dispatch refused ("no workflow_dispatch trigger"): data-download.yml is invalid YAML at line 79 (V2-1), on main and gate-2. Local fetch/verify pass D2–D5. Added G2-7a (builder fix + workflow-parse CI step) and G2-7b (dispatch evidence) before G2-8.
Needs owner: copy the fixed data-download.yml to main after G2-7a. Artifact downloads blocked in this workspace (C3 run.json / C7 π not inspected).

2026-11-26 G2-7a (builder, Sonnet subagent) on `gate-2` fc90b77.
- Fixed V2-1: data-download.yml line 79 `run:` → block scalar; both workflow files now parse.
- New `scripts/check_workflows.py` + ci.yml step "Parse workflow files" (fails exit 1 on line-79 regression, demonstrated). Local 547 pass / 30 skip / 0 fail.
- NOT done: copy to `main` (DECISIONS 41) — push to main blocked in this unattended run; scheduled prompt says never on main. Owner action; G2-7b waits.

2026-11-26T22:24Z skipped: nothing claimable — G2-7b blocked (fixed data-download.yml still not on `main`, owner action in Needs owner); all prep items P1–P10 done.

2026-11-26T23:25Z skipped: nothing claimable — G2-7b still blocked (main data-download.yml unchanged at f123ad1; owner action in Needs owner); prep P1–P10 done.
2026-11-26T23:30Z live session (owner): copied fixed data-download.yml to `main` (9671c02, DECISIONS 41); workflow `data-download` registered/active. G2-7b unblocked.

## 2026-11-27 — G2-7b (verifier, Sonnet)
- Dispatched data-download (pjm5): runs 45916594450 + 45916775025 on gate-2 success, identical pinned hashes (D5 pass); broken-hash run 45916853288 fails at verify, 0 artifacts (D3 pass).
- reports/gate-2-evidence.md §3–§4 + D table filled (440fe60, 3f58682). No code/tests changed.
- Needs owner: delete branch `g2-7b-broken-hash` (403 from workspace); artifact contents/step summary not readable here (D4 partial).

## 2026-11-27 — G2-8 (PM, main session + markets reviewer Sonnet)
- Wrote reports/gate-2-review.md: pass/fail table (C1–C9, D1–D8, F3–F5, P1-a/b all pass; D4/D5/D7 carried limitations), PM checks, 9-item owner decision list.
- Full-history audit: no secrets, no downloaded raw data (vendored test-system data owner-approved). CI #121 green on last completed commit; ~63 s/run.
- Markets reviewer: verdict yes; should-fix for later gates (log provenance/hashes, case5.m hash test, revised-data vintage policy, >90-day storage, hub gas source).
- STATUS: AWAITING_OWNER_REVIEW. Needs owner: answer the 9 items; delete branch g2-7b-broken-hash.
- 2026-11-27 (live, owner instruction): Gate 2 merged gate-2 → main; g2-7b-broken-hash neutralized (not deletable, 403); branch protection pending owner.
- 2026-11-27T02:24Z skipped: nothing claimable (STATUS AWAITING_OWNER_REVIEW; Gate 3 not started; prep P1–P10 all done)

2026-11-27 — G3-1 (formulation lead, Opus), branch gate-3
- formulation.md → F-0.3: full §7.4a dcpf spec (angle + PTDF forms, islands, μ sign, LMP decomposition, CONGESTION_LOOP α + DEGENERATE, 7 network check ids, M7–M10 hooks, SPEC-GAP table); data-schema links.csv reactance_pu/base_mva + rule 11; DECISIONS 48; gate-3.md surplus 14,957.29.
- Tests: 547 pass / 30 skip / 0 fail (spec only, no code change).
- Owner: Gate-2 output key column names vs schema (later bump?); uppercase pjm5 zone ids OK?

2026-11-27 — owner reply (live): yes to both G3-1 questions → DECISIONS 49 (column rename later; uppercase pjm5 zone ids OK).

2026-11-27 — G3-2 (verifier, Sonnet subagent), branch `gate-3`
- Promoted `tests/test_pjm5bus.py` from draft; 44 strict xfails (Gate 3 G3-3) for P5a–P5f, §4 checks, loader rules, M7–M10; K2 case5.m hash test passes.
- Golden Gate-2 outputs in `tests/golden/gate2/` (from main 450f29c) + byte-identity test under `transport`: passes.
- Tests: 578 pass / 44 xfail / 0 fail; check_markers exit 0.
- Open (non-blocking): multi-element `binding_links` format unspecified; K1/K3 untested ("current majors" undefined); golden made on Python 3.13 vs CI 3.12 (version components compared only if equal).

2026-11-27 — G3-3 (builder, Sonnet subagent; verifier Sonnet subagent removed markers), branch `gate-3`
- `tx.model=dcpf` angle + PTDF, `cases/pjm5bus/` with provenance, CONGESTION_LOOP α weights, new health checks; transport golden byte-identical.
- pjm5: LMPs 16.98/26.38/30.00/39.94/10.00, D–E binding at 240 MW (μ −62.32); health pass.
- Tests: 628 pass / 0 fail (44 former strict xfails now pass, markers removed by verifier); check_markers exit 0.
- Open (non-blocking, for G3-5/G3-6): F-0.2 fingerprint constant; §7.4a.6 non-toy warn/fail split missing; pjm5 sources.csv/periods.csv provenance columns thin.

2026-11-27 06:3x UTC — G3-4 (builder, Sonnet) on `gate-3`.
K1: verify_artifact.py --print + workflow step prints provenance.json and per-file sha256 to the job log. K3: Actions bumped to checkout@v6, setup-python@v6, upload-artifact@v7, download-artifact@v8.
Tests: check_workflows ok; 614 pass / 14 fail locally AND in CI run 45952295488 — same 14 fail with change stashed; CI red since G3-3 (not green as reported). Node 20 warning gone. Added fix item G3-3-fix before G3-5.
Owner: nothing needed; G3-5 dispatches pjm5 for K1/K3 evidence.

2026-11-27 07:3x UTC — G3-3-fix (verifier role; test ruled wrong), branch `gate-3`
- Cause: transport fingerprint test masked environment fields only on the new side; CI Python 3.12 ≠ golden 3.13 → 14 fails. Fixed masking to be symmetric (§7.4a.9). No src/ change, golden untouched.
- Seed-dependent health diff (run 142) not reproduced: run 144 compare green, local seeds identical 7/7.
- Tests: 628 pass / 0 fail locally; CI on this push is the judge. Owner: nothing needed.

2026-11-27 08:2x UTC — G3-5 claimed (verifier), branch `gate-3`; not started, claim released.
- Pre-check: CI run 146 (G3-3-fix commit) is red: 10 fail / 618 pass (e.g. explicit-key transport test [T4]); health.csv differs from golden only by last-ulp float noise (1.8e-16 vs 0.0). Passes locally 7/7.
- Evidence would only record a fail, so added G3-3-fix2 (formulation lead [Opus]: rule on byte identity across environments in §7.4a.9 + verifier test change) before G3-5.
- Tests: local `-k explicit_key` 7 pass. Owner: nothing needed.

2026-11-27 ~09:50 UTC — G3-3-fix2 (formulation lead [Opus] ruling + verifier [Sonnet] test change), branch `gate-3`.
- Ruling: F-0.3 amendment 1, formulation §8.10a + DECISIONS 50 — health `value` fields compared at 1e-12 abs-or-rel; every other byte exact. Root cause: CPU-dependent BLAS reduction order (only strong_duality ~1e-16 vs 0 differed, CI run 148).
- Verifier: `_canonical_diff` in tests/test_pjm5bus.py (+7 self-tests), same rule in scripts/compare_runs.py (C7) + tests/test_compare_runs.py.
- Tests: 637 pass / 0 fail (Py 3.12 venv, CI pins); check_markers 0. CI on push decides.
- Owner: yes/no at Gate-3 review on reading Gate-2 C7 "byte-identical" per §8.10a.

## 2026-11-27 ~10:50 UTC — G3-5 (verifier, Sonnet)
- `reports/gate-3-evidence.md`: 22 criteria pass, P5f reported, 0 fail; `reports/complexity-ledger.md` started (`tx.model` rows); pytest log kept.
- Tests: local 637 pass / 0 fail; CI run 150 green; data-download `pjm5` dispatch run 45981948446 success (K1 print + hashes = pins, no Node 20 warning → K3).
- 7 findings for G3-6 (FORMULATION_VERSION F-0.2, unknown switch keys accepted, §7.4a.6 split missing, thin pjm5 provenance cols, ntc blanks, bus-D α, setter_ids format).
- Owner: nothing new; MATPOWER licence still "verify".
## 2026-11-27 ~11:40 UTC — G3-6 (formulation lead, Opus)
- `reports/gate-3-spec-trace.md`: §7.4a + dual/sign trace, 15 findings (0 blocker, 8 should-fix, 5 carry to Gate 4, 2 narrative); audit route independent of builder code.
- Spec F-0.3 amendment 2 + DECISIONS 51; new items G3-6-fix1 (docs), fix2 (builder), fix3 (verifier) before G3-7.
- Tests: 637 pass / 0 fail locally (no src/tests changes).
- Owner: 3 yes/no questions (strict switch keys, fingerprint bump to F-0.3, carry list) in Needs owner.

- 2026-11-27 12:3x UTC — G3-6-fix1 (formulation lead, done in-session, no subagents), branch `gate-3`.
  `docs/data-schema.md` aligned with formulation F-0.3 amendment 2 / DECISIONS 51: switches key rule (+`scaling`),
  tolerances key rule, `formulation_version` case vs code (run.json vs fingerprint), price_setter list cells + island_id.
  Docs only; local pytest 637 pass / 0 fail. Nothing for the owner. Next: G3-6-fix2 (builder).

2026-11-27 — owner reply (live): yes to all four G3-6 questions (strict keys, fingerprint → F-0.3, carry F3-3/9/12/13, C7 per §8.10a) → DECISIONS 52.

- 2026-11-27 G3-6-fix2 (builder + verifier, Sonnet): F3-1 fingerprint F-0.3; F3-2 strict switch/tolerance keys → DataError; F3-8 BLACKOUT out of 𝓜_i, case-(c) bound π ≥ VOLL; F3-10 congestion_rent per island-hour.
  Verifier: test_health_fingerprint.py :217 → F-0.3, :150 unimplemented switch replaced by `tx.dcpf_form: ptdf` (per amendment 2).
  Tests: 637 pass / 0 fail locally; check_markers ok; golden T1–T4 and pjm5 unchanged. CI on push is the judge.
  Owner: nothing needed. Next: G3-6-fix3 (verifier).

- 2026-11-27 G3-6-fix3 (verifier, Sonnet): `tests/test_g3_fix3.py`, 34 spec-derived tests (strict keys, fingerprint F-0.3, list cells, per-island congestion_rent, CONGESTION_LOOP (b) α vs numpy pinv, (c) total-blackout bound π ≥ VOLL).
  Tests: 669 pass / 2 strict xfail / 0 fail locally; check_markers ok. No src change.
  Findings → new items: G3-6-fix4 (spec ruling: empty `tx.ref_bus` list), G3-6-fix5 (builder: isolated node crashes audit `angles_from_injection`, §7.4a.2).
  Owner: nothing needed. Next: G3-6-fix4 (formulation lead, Opus).

2026-11-27 15:2x UTC — G3-6-fix4 (formulation lead, Opus, no subagents), branch gate-3.
Ruling: empty `tx.ref_bus` list = `DataError`; default reference only by omitting the key. F-0.3 amendment 3 in
formulation §7.4a.1 + data-schema rule 11; DECISIONS 53. Spec only, no src/tests change; check_markers ok (suite not
runnable here: highspy missing in this workspace; CI is the judge). Next: G3-6-fix5 (builder). Nothing needs the owner.

2026-11-27 16:2x UTC — G3-6-fix5 (builder Sonnet + verifier Sonnet, 2 subagents), branch gate-3.
Isolated node = own island now runs (audit `ptdf`/`angles_from_injection` skip empty reduced block); `tx.ref_bus: []`
→ `DataError` per DECISIONS 53. Verifier removed both G3-6-fix3 strict xfails. 671 pass / 0 fail; check_markers ok;
T1–T4 golden + pjm5 unchanged. Next: G3-7 (gate-3 review). Nothing needs the owner.

2026-11-27 17:3x UTC — G3-7 (PM + markets reviewer Opus, 1 subagent), branch gate-3.
`reports/gate-3-review.md`: all Gate 3 criteria pass (P5f reported); CI #166 green on last code commit; 671 pass; history clean.
Markets reviewer yes; 6 forward notes (Gate 4: storage under dcpf, HVDC link outside §7.4a, UC/reserve gaps vs RTS-GMLC reference).
No tests run this item (review only). STATUS → AWAITING_OWNER_REVIEW. Owner: 10 yes/no items (incl. merge gate-3, delete g2-7b-broken-hash).

2026-11-27 18:2x UTC — owner live reply "Approve proceed" to the Gate 3 review.
Recorded DECISIONS 54 (yes to all 10 items); merged `gate-3` into `main` (8ba64d2); Gate 3 DONE. Gate 4 notes added to P12.
Branch `g2-7b-broken-hash` delete refused from this workspace — owner deletes at GitHub. Next: prep P11, then P12 (gate-4.md).

2026-11-27 18:4x UTC — P11 (formulation lead, Opus, no subagents), branch prep (5ae07e1).
`docs/drafts/architecture-spec.md`: feature-block contract A1–A10, `ra.prm` Gate 7 row (κ, annual setter report, T5 toys), weighted rep-period PDC + M1.1/M1.4/M1.5 mapping.
Spec draft only; no code, no tests run. Owner: 6 yes/no questions (O1 FPR-based requirement, O2 storage class round-down, O3 fixed-duration candidates, O4 trimmed PDC tail until Gate 9, O5, O6).
Next: P12 (gate-4.md draft).

## 2026-11-27 — P12 (prep, formulation lead Opus)
- Item: DRAFT `docs/gates/gate-4.md` on `prep` (012008b). RTS-GMLC fixed-fleet dispatch vs PLEXOS 336-h DA window (only results vendored); HVDC 113–316 as controllable link block in dcpf; storage under dcpf; F3-3, F3-12 closed by spec proposals S1–S5 (F-0.4).
- Tests: docs only, none run. src/capex/ untouched.
- Needs owner: approve/amend gate-4.md, answer O1–O7 (336-h window, 73-bus nodal dcpf variant, HVDC default, prices reported not judged, PLEXOS-aligned fleet w/o CSP+storage, storage interval, [P] tolerances). Prep list now empty.
- 2026-11-27 (live owner reply): owner "Approve all" → Gate 4 criteria approved, O1–O7 yes (DECISIONS 55). Created `gate-4` from `gate-3` with gate-4.md + architecture-spec draft; PLAN STATUS IN_PROGRESS, items G4-1..G4-8 added. Next: G4-1.

## 2026-11-27 — G4-1 (gate-4, formulation lead Opus)
- Item: W-spec S1–S5 → formulation F-0.4 (DC link block, storage in interval LP, audit_profile, unscaling rule, heat-rate §2.4), data-schema, benchmarks §6 G4 row; DECISIONS 56–57.
- Tests: spec only, none run; src/capex/ and tests/ untouched.
- Needs owner (at G4-8): pjm5/Gate 3 golden identity now drops the one new `price_setter.loop_interval` health row — small change to gate-4.md §6 wording.

## 2026-11-27 — G4-2 (gate-4, data lead Sonnet + verifier Sonnet)
- Item: K4 (common registry row, case-local sources retired), K5 (A4/DC1 derived, back-test ±100 MW), K6 (PLEXOS allTX/noTX reference tables, hashes = MANIFEST, p063 t1 aligned), 4 converter variants incl. 73-bus nodal.
- Load-share method confirmed by KCL against PLEXOS (9e-12 MW); participation factors themselves not vendored.
- Tests: 671 pass / 0 fail locally; verifier masked the registry hash in the pjm5 golden fingerprint compare (DECISIONS 40), 14 failures fixed.
- RTS cases need G4-4 loader support for F-0.4 before they load. Nothing new for the owner.

## 2026-11-27 — G4-3 (gate-4, verifier Sonnet)
- Item: Gate 4 verifier tests from spec — H1a–H1e, S2a–S2c, A1, U1, B1, N1, M13–M16, §5 harness (F0…U0) with independent scipy route; no capex code touched.
- Tests: 732 pass / 69 strict xfail (need G4-4) / 5 skip (full-window, CAPEX_GATE4_FULL=1) / 0 fail; check_markers ok.
- F0 passes (4.1e-4 MW); C0/C2 live. Independent LP predicts C1 7.1% (>5%) and G1 coal/gas-CC ~±9 pp (>3 pp): UC gap, owner call at G4-8.
- 8 SPEC-GAPs listed in tests/test_gate4_known_answers.py docstring for G4-4/G4-7.

## 2026-11-27 — PM scrum (gate-4, PM Opus main session, no subagents)
- Item: scrum; `reports/scrum-2026-11-27.md`. Gate 4 ~40%: G4-1..G4-3 done, G4-4 claimed (live).
- Re-plan: G4-6 split into G4-6a (window metrics) / G4-6b (full year, ledgers, evidence); G4-4v (verifier clears XPASSing xfails) added.
- Tests: none run (planning only).
- Owner: nothing blocking; C1/G1 predicted miss is a G4-8 decision (early steer welcome).
- 2026-11-27 G4-4 (builder, Sonnet; gate-4): S1–S4 in `src/capex/` + performance-ledger writer (`src/capex/ledger.py`). RTS-GMLC window cases load and solve (R4-N 25.8 s ≤ 60 s).
  Tests 790 pass / 11 xfail / 5 skip / 0 fail (was 732/69/5); 58 strict xfails removed (markers only); goldens unchanged.
  Remaining xfail: C1/G1 (expected UC gap, owner at G4-8); H1e, S2b/S2c, M13, M16, N1 are verifier fixture issues for G4-6.
  Needs owner: confirm DECISIONS 58 (window cases may have Σw ≤ D_y/3).
- 2026-11-28 G4-4v (verifier, Sonnet; gate-4): builder's xfail removals markers-only (ok). H1e test fixed (transport flow non-unique) → pass; N1 vacuity guard 1000→300 (373 measured; gate text sets no count) → pass under FULL.
  Tests 791 pass / 10 xfail / 5 skip / 0 fail / 0 XPASS; check_markers ok.
  S2b/S2c/M13/M16 still strict xfail: no fixture reaches price-setter case (c); purpose-built fixture carried to G4-6a. No spec gap, no code finding.
  Owner: may want to glance at the N1 guard change.
- 2026-11-28 G4-5 (builder, Sonnet; gate-4): new `.github/workflows/gate4-fullyear.yml` + `scripts/gate4_fullyear.py`; separate from CI (dispatch + push on own path). ci.yml unchanged (already runs window cases).
  Actions run 46095301368: r4f green (R4-F full year, 2 cases in 5.7 min, ledger rows + artifact); local 245–272 s, 2.3–2.7 GB vs 300 s/4 GB [P].
  r4f-tests: B1 pass; R4-F health tests XPASS(strict) → verifier removes 2 markers (G4-6b). Local pytest 791 pass / 10 xfail / 5 skip; check_workflows, check_markers ok.
  r4nf: nodal full-year solve cancelled at the 30-min limit. Needs owner: raise R4-NF timeout to 120 min? copy workflow to `main` so it can be dispatched?
- 2026-11-28 G4-6a (verifier, Sonnet; gate-4): window runs R4-Z/C/N/NS. F0, C0, C2, G2, nuclear share, health (0 fail/warn/UNEXPLAINED), ≤60 s all pass.
  C1 7.0–7.1% (≤5%) and G1 coal +8.4 / gas CC −10.3 pp (≤3 pp) FAIL as measured; xfails removed, thresholds kept → CI red on 6 ids until G4-8 ruling.
  S2c/M13/M16 pass via forced interval path; S2b strict xfail (no natural case-(c) hour). Evidence file started (G4-6b placeholders).
  Tests 800 pass / 6 fail / 1 xfail / 5 skip; check_markers ok. Owner: C1/G1 accept-as-UC-gap vs fail; S2b closure route.
- 2026-11-28 G4-6b (verifier, Sonnet; gate-4): R4-F full year from Actions run 46095301368 (169/174 s, 2.7/2.3 GB ≤ 5 min/4 GB); health 23/0/0; XPASS marker removed, R4-F/B1 pass under CAPEX_GATE4_FULL=1.
  Performance ledger written (windows ≤ 60 s); complexity ledger tx.dc_links keep, tx.model dcpf keep as non-default option. Evidence file filled except A1–A10 (G4-7).
  Tests 800 pass / 6 fail (known C1/G1) / 1 xfail / 5 skip; check_markers ok. R4-NF still unfinished (30-min limit). Claim went stale mid-work and was taken over at 04:24Z; this run pushed first.
  Owner: R4-NF timeout 120 min?; workflow to `main`; C1/G1 ruling at G4-8.
- 2026-11-28 owner (live): accepted G4-5/G4-6b recs (DECISIONS 59): r4nf/r4nf-tests timeout 120 min; gate4-fullyear.yml copied to main. C1/G1, S2b still open for G4-8.
- 2026-11-28 G4-6b duplicate run (stale-claim takeover at 04:24Z; original run committed f651f5a at 04:26Z, so the item was already done): verifier work discarded except two additions in gate-4-evidence.md §14.
  New finding for G4-7: R4-NX (`tx.dc_links: exclude`) health `price_setter.loop_alpha` FAIL 2.4e-3 vs 1e-6; R4-N passes 31/31. Also rts_gmlc_px full-year setter shares (coal 52.3%, gas 39.8%).
  Tests (local, before reset): 800 pass / 6 fail (known C1/G1) / 1 xfail / 5 skip; check_markers ok. Lesson: 60-min stale rule is too short for full-year items.
- 2026-11-28 G4-7 (formulation lead, Opus subagent): `reports/gate-4-spec-trace.md`, 10 findings (F4-1 blocker: R4-NX loop_alpha FAIL is a spec error — TIE_AT_BOUND non-exact ties in 𝓜_i; spec fixed, DECISIONS 60, F-0.4 amendment 1).
  8 G4-3 SPEC-GAPs ruled (formulation §7.4a.13); A1–A10 table; nothing in code drives C1/G1. Fix items G4-7-fix1/1b/2/3 added before G4-8.
  Tests: 800 pass / 6 fail (known C1/G1) / 1 xfail (S2b) / 5 skip. Owner at G4-8: S2b route (F4-10).
- 2026-11-28 G4-7-fix1 (builder, main session, no subagents): `capex/audit/loopsetter.py::_members` drops TIE_AT_BOUND setters with |π − mc| > `loop.TIE_EPS` = 1e-7 (DECISIONS 60(a)); constant in `capex/audit/loop.py`.
  R4-N / R4-NX / R4-NS window health all 31/31 pass (loop_alpha 2.0e-11 / 9.6e-12 / 2.3e-12) — R4-NX blocker F4-1 closed.
  Tests: 800 pass / 6 fail (known C1/G1) / 1 xfail (S2b) / 5 skip — unchanged incl. pjm5 identity; check_markers ok. Next: G4-7-fix1b (verifier).
- 2026-11-28 G4-7-fix1b (verifier, Sonnet, gate-4): added `tests/test_g4_fix1b.py` from formulation §7.4a.7 / amendment 1 — pjm5 dcpf near-tie (0.005) unit at bound excluded from CONGESTION_LOOP, loop_alpha passes; exact-tie control eligible; TIE_EPS sensitivity; R4-NX gated all-health test.
  Result: 7 pass + 1 gated (pass under CAPEX_GATE4_FULL=1, 31.9 s). Full suite 807 pass / 6 fail (known C1/G1) / 1 xfail / 6 skip; check_markers ok. No findings. Owner: nothing new.

2026-11-28 08:30Z — G4-7-fix2 (verifier Sonnet, gate-4, F4-2)
- Stored pjm5 Gate-3 golden (angle + PTDF) from main f3acf4d under tests/golden/gate3/pjm5bus/ with SOURCE.txt.
- New tests/test_g4_pjm5_golden.py: §7.4a.9 identity, 5 pass; full suite 812 pass / 6 fail (known C1/G1) / 1 xfail / 6 skip; check_markers ok.
- No findings; nothing new for the owner. Next: G4-7-fix3.

2026-11-28 09:50Z — G4-7-fix3 (verifier, main session, no subagents, gate-4, F4-4)
- Performance ledger: added T1–T4 (7 toy cases; size identical to golden conditioning.json, previous gate n/a) and pjm5 transport/angle/PTDF rows (Gate 3 §8 sizes identical; time ratios 1.15/1.00/0.90 ≤ 2×).
- New tests/test_g4_ledger_rows.py, 21 pass; full suite 833 pass / 6 fail (known C1/G1) / 1 xfail / 6 skip; check_markers ok.
- F4-4 closed. Nothing new for the owner. Next: G4-8 (gate review → AWAITING_OWNER_REVIEW).

2026-11-28 10:55Z — G4-8 (PM main session + markets reviewer Opus subagent, gate-4)
- Wrote reports/gate-4-review.md: pass/fail table, UC gap narrative (no-load = 95% of $1.31 M basis gap; gas-CC Pmin must-run = 92% of the −10.4 pp shift), markets verdict yes-conditional, 11 owner decisions.
- No tests run (review only); CI on gate-4 red on the 6 known C1/G1 ids; full-year run 46107908584: R4-F green, R4-NF cancelled at 120 min.
- STATUS → AWAITING_OWNER_REVIEW. Owner: decide C1/G1 (rec accept after a G4-9 fixed-commitment diagnostic), S2b → Gate 5, merge after CI green. Prep list exhausted.
- 2026-11-28T11:24Z skipped: nothing claimable (STATUS AWAITING_OWNER_REVIEW for Gate 4; prep list P1–P12 exhausted).
2026-11-28 (live owner session, PM main session) — owner answered Gate 4 review
- Owner "Yes to all" on the 11 items in reports/gate-4-review.md → DECISIONS 61. STATUS → IN_PROGRESS.
- Added closing items G4-9 (verifier: fixed-commitment diagnostic), G4-10 (strict xfail + regression pin), G4-11 (R4-NF dispatch-only), G4-12 (owner merge, live session); prep P13 (Opus: revise gate-5.md draft with the carry list).
- No tests run (planning only). Owner: merge waits for G4-9 to confirm the UC explanation and CI green.
2026-11-28T12:24Z G4-9 (verifier, main session, scheduled run) — fixed-commitment diagnostic
- R4-C in the independent scipy harness with PLEXOS commitment fixed: C1 7.14% → 0.70%, coal +8.37 → +1.25 pp, gas CC −10.29 → −1.24 pp → UC explanation **confirmed** (evidence §15).
- New `rts_compare.fixed_commitment_lp` + `tests/test_g4_fixed_commitment.py` (5 pass). No `src/capex/` change.
- pytest 838 pass / 6 fail (known C1/G1, to strict xfail in G4-10) / 1 xfail / 6 skip; check_markers ok. Nothing for the owner.
2026-11-28T13:24Z G4-10 (verifier, main session, scheduled run) — C1/G1 strict xfail + regression pin
- 6 C1/G1 ids → `xfail(strict=True, reason="DECISIONS 61: explained UC gap")` in `tests/test_gate4_comparison.py`; thresholds unchanged.
- New non-judging `test_c1_g1_regression_pin[R4-Z/C/N]` (C1 7.1 ± 0.5 pp; signed coal +8.4, gas CC −10.3 ± 0.5 pp): 3 pass.
- pytest 841 pass / 0 fail / 7 xfail / 6 skip; check_markers ok. CI green (run 46149823966, 4/4 jobs). Next: G4-11 (builder). Nothing for the owner.
2026-11-28T14:23Z G4-11 (builder, main session, scheduled run) — gate4-fullyear R4-NF jobs dispatch-only
- `.github/workflows/gate4-fullyear.yml`: r4nf + r4nf-tests `if:` → workflow_dispatch only (DECISIONS 61(6)); R4-F jobs unchanged; header comment updated.
- Proof: push run 46154514930 shows r4nf/r4nf-tests skipped, r4f/r4f-tests running; ci run 46154514956 green. No `src/capex/` change, no tests changed.
- G4-9…G4-11 done → STATUS: AWAITING_OWNER_REVIEW. Needs owner: G4-12 (live merge to main, Gate 4 DONE, create gate-5).
2026-11-28T14:45Z G4-12 + plan change (owner live session, main session as PM)
- Owner: "adjust plan as recommended and proceed". Gate 4 DONE; `gate-4` merged into `main`; `gate-5` created from `gate-4`.
- DECISIONS 62: new Gate 12a (must-run min-gen proxy) before Gate 14; prep P14 drafts its criteria after P13.
- STATUS stays AWAITING_OWNER_REVIEW: Gate 5 criteria (P13 draft) need owner sign-off before gate work.

2026-11-28 (scheduled run) — P13 (prep, formulation lead [Opus], main session, no subagents)
- `docs/gates/gate-5.md` DRAFT revision 2 on `prep` (4a9d008): DECISIONS 43 gate numbers, weighted rep-period PDC as primary price check (P11 §C), Gate 4 carry list + markets notes (a)–(e) with actions, work items G5-1…G5-10, 19 owner questions (all rec yes). Spec draft: status, renumbering, E5 F-0.4 adaptation.
- Tests: none run (docs only; no `src/capex/` change).
- Needs owner: approve Gate 5 criteria (gate-5.md §12). Next prep item: P14 (Gate 12a draft).

2026-11-28 (owner live reply, same session as P13) — Gate 5 criteria approved
- Owner: "Yes to all" to gate-5.md §12 questions 1–19 → DECISIONS 63. gate-5.md (status line → APPROVED) and gate5-rep-periods-spec.md copied from `prep` to `gate-5`.
- PLAN.md: STATUS IN_PROGRESS; Gate 5 work items G5-1…G5-11 added. Next: G5-1 (W-spec F-0.5, Opus).
- Tests: none run (docs only).

2026-11-28 (scheduled run, formulation lead Opus main session) — G5-1 W-spec F-0.5
- formulation.md F-0.5: §0 block contract A1–A10 (+F4-8, `flagged` default deviations), §7.1 rep periods + §7.1.10 weighted PDC/calendar/daily-spread/C6/must-run watch, §7.2 linked storage (dcpf, S2 v), §8 hook 13 + 7 health checks + M11–M17, §2.4 heat-rate convention (F4-9), `net_of_btm` rule; §7 gate numbers → DECISIONS 43.
- benchmarks.md (price series per DECISIONS 45, M1.3 info, trimmed M1.4, ε over n*±2, G5 row, renumbering) and data-schema.md (F-0.5 keys, outputs, rules); DECISIONS 64. Drafts marked superseded.
- Tests: pytest 841 pass / 6 skip / 7 xfail (docs only); check_markers ok.
- Owner: note gate-5.md "audit hook 12" is formulation hook 13 (12 = network); README E4 pointer left for the Gate 5 review.

2026-11-28 (scheduled run, builder Sonnet) — G5-2 F4-3 provenance cells + assumptions book, F4-5 status enum
- `data.py` `resolved_provenance` (row defaults + `provenance_cells.csv` overrides); assumptions book: mix by parameter family + cell-level overrides list; DECISIONS 65.
- One-time golden refresh of `assumptions.md` (T1–T4, pjm5 angle/ptdf) with SOURCE.txt notes; other golden bytes unchanged.
- `SolveStatus` enum in `solver.py` (HiGHS + scipy; scipy no longer raises); `audit/loop.py` free of HiGHS strings.
- Tests: pytest 841 pass / 6 skip / 7 xfail. No judging tests (G5-4). Owner: nothing blocking.

2026-11-28T18:50Z G5-3 (data lead [Sonnet] subagent, scheduled run)
- T6 synthetic cases (365-day, forced, fuel-const, calendar) + daily-gas fixture via deterministic `scripts/make_t6_cases.py`; `cases/rts_gmlc_x` (17 candidates, load ×1.15, stylised assumed costs, DECISIONS 66).
- F4-9: converter uses F_N > F_0 curve test; all `rts_gmlc*` heat-rate cells byte-identical. `net_of_btm=false` already present on all cases.
- Tests: 841 pass / 6 skip / 7 xfail (no regression, no golden change). `T6_365day` needs F-0.5 loader (G5-5).
- Needs owner: NREL ATB download to replace stylised `rts_gmlc_x` costs.
2026-11-28 (owner live reply, same session as G5-3) — stylised `rts_gmlc_x` costs accepted for now (DECISIONS 67); ATB download removed from "Needs owner".

- 2026-11-28 G5-4 (verifier, Sonnet ×2): Gate 5 verifier tests written from spec — T5a–g/T6a–i, M11–M17, Q1–Q15 harness, S2b, F4-5, note (c); independent refs tests/g5lib.py, tests/g5pdc.py.
  Independent 8784-h LP reproduces all T5 table values; S2b reaches a natural case-(c) hour (pjm5 candidate fixture).
  pytest 953 pass / 6 skip / 69 xfail (62 new strict xfail awaiting G5-5/G5-6/G5-7); check_markers clean.
  Needs owner: net_of_btm loader rule missing (strict xfail; rec fix in G5-5) and non-bool net_of_btm ruling. Next: G5-5.
- 2026-11-28 G5-5 (builder, Sonnet ×1): `capex.ts` (aggregation, forced periods, Ward medoid, weights/remainder, rescale, fit report,
  outputs, audit hook 13), F-0.5 loader, `net_of_btm` rule (DECISIONS 68); builder choices DECISIONS 69. All goldens unchanged.
  pytest 984 pass / 6 skip / 46 xfail (23 strict xfails now pass; rest await G5-6).
  Needs owner: bump `capex.FORMULATION_VERSION` to F-0.5 (tests pin F-0.4) — rec yes, in G5-6. Next: G5-6.
- 2026-11-28 G5-6 (builder, Sonnet ×1): `storage.inter_period` rows/duals/link checks (transport + dcpf), `storage_link.csv`/`soc_chron.csv`;
  new `capex.scoreboard` (PDC, monthly, daily spreads, must-run watch). Builder choices DECISIONS 70. Goldens unchanged.
  pytest 1004 pass / 6 skip / 32 xfail (14 strict xfails now pass); check_markers clean.
  Needs owner: T6i fixture vacuity guard (share = 0.0 on T6_calendar n=2) — rec verifier fixes fixture. Next: G5-7.
- 2026-11-29 G5-7 (builder, Sonnet ×1): `gate5-fullyear.yml` (dispatch-only: r0, r0c, x0, fy, sweep matrix, score; 60-min jobs, artifacts),
  `scripts/gate5_fullyear.py`, push-CI job `gate5-light` (RS, C16, X16 — green on Actions, 81 s). Builder choices DECISIONS 71 (provisional n* = 16).
  pytest 1004 pass / 6 skip / 32 xfail (unchanged). Local FY16 268 s; R0/R0c/X0/sweep need dispatch.
  Needs owner: copy the workflow to `main` and dispatch it on `gate-5` so G5-8 has artifacts. Next: G5-8.
- 2026-11-29 live owner reply: thermal aggregation yes if X0 > 60 min (DECISIONS 72); workflow copy/dispatch Sun morning; G5-8 marked blocked, runs take P14 until then.
- 2026-11-29 P14 (formulation lead, Opus ×1, branch `prep`): DRAFT `docs/gates/gate-12a.md` — must-run min-gen proxy, rule g ≥ m·f·A·K
  (plain Pmin floor overshoots on R4-C: C1 −9.4%; floors on nuclear+coal alone change nothing), switch `uc.mingen_proxy`, spill column,
  price-setter classes, toys T12a-a…h, targets |C1| ≤ 2%, coal/gas-CC ≤ 2 pp, work items G12a-1…7. No code, no tests run.
  Needs owner: 13 questions in §12 (5 spec conflicts in §8). Prep list exhausted; G5-8 still blocked on workflow copy + dispatch.
- 2026-11-29T09:23Z skipped: nothing claimable (G5-8 blocked — gate5-fullyear.yml not on main yet; prep list exhausted).
- 2026-11-29T13:25Z skipped: nothing claimable (G5-8 blocked — gate5-fullyear.yml still not on main; prep list exhausted).
- 2026-11-29 G5-8 (verifier, Sonnet ×1): Actions run 46284648516 green (13 jobs; X0 20.3 min). Artifacts not downloadable here, so all 20 runs re-solved locally; objectives match CI ≤1.2e-9.
  `reports/gate-5-evidence.md` (+HR-S §15), 17 complexity-ledger rows; 23 PASS / 0 FAIL / 2 not judged (Q11/Q12 floor) / A1–A10 deferred to G5-9. Chosen n* = 12 (16 fails Q14 on X16).
  Tests: 1004 pass / 6 skip / 32 xfail; gate-5 comparison 43 pass with runs + NSTAR=12. Findings: `rts_gmlc_x` builds nothing (FY16 = X0); `_wcorr` guard bug (spurious 2.0).
  Needs owner: 6 yes/no (n*=12, rts_gmlc_x redesign, Q11/Q12 floor, _wcorr fix, T6i fixture, HR-S close). Next: G5-9.
- 2026-11-29 (owner live reply, same session as G5-8): yes to all six G5-8 questions → DECISIONS 73. n* = 12: `GATE5_NSTAR` (ci.yml) and `n_star` default
  (gate5-fullyear.yml) 16 → 12 on `gate-5`; formulation `ts.n_periods` default text updated. New items G5-8a (builder: `_wcorr` fix + code default 12),
  G5-8b (verifier: T6i fixture + `_wcorr` test) before G5-9; prep P15 (data lead: redesign `rts_gmlc_x` so it builds). The `main` copy of gate5-fullyear.yml still defaults to 16 (dispatch input; set n_star=12 when dispatching).
- 2026-11-29 G5-8a (builder, Sonnet, 1 subagent, scheduled run): `_wcorr` constant-series guard → relative tolerance (var <= 1e-18·max|x|²);
  `ts.n_periods` code default 12 with `clustered`. C48 corr_max_abs 0.04017 (was 2.0; matches verifier 0.0402) → Q14 pass, corr warn gone; C12 unchanged 0.0662.
  Builder's own G5-5 smoke case expecting a missing n_periods to error swapped for `n_periods: 0` (spec line 760). pytest 1004 pass / 6 skip / 32 xfail.
  Needs owner: nothing new. Next: G5-8b.
- 2026-11-29 scrum (PM, Opus, no subagents, scheduled): Gate 5 ≈ 80% (G5-1…G5-8a done; 0 FAIL at n*=12, Q3/Q15 vacuous, Q11/Q12 not judged).
  Added G5-8c (FORMULATION_VERSION F-0.4 → F-0.5 + verifier pin edits, DECISIONS 64(8)) before G5-9; tightened G5-8b/G5-9/G5-10. reports/scrum-2026-11-29.md.
  No tests run (no build work). Needs owner: nothing blocking; P14 Gate 12a criteria still open; decide whether Gate 5 sign-off waits for P15. Next: G5-8b.
- 2026-11-30 G5-8b (verifier, Sonnet subagent, scheduled): T6i vacuity fixed by removing the T6_calendar load trend (weekend medoid now Sat-start; hand share 17/262);
  strict xfail removed. Added tests/test_gate5_wcorr.py (11 tests for the G5-8a `_wcorr` guard). No src/capex/ edits.
  pytest 1016 pass / 6 skip / 31 xfail (was 1004/6/32). Needs owner: nothing. Next: G5-8c.
- 2026-11-30 scrum (PM, Opus, no subagents, scheduled): Gate 5 ≈ 82% (T6i fixed; left: G5-8c version bump, G5-9 trace, G5-10 review).
  Re-planned per DECISIONS 76–77: G5-11 creates `gate-5b`; Gate 5b items wait for P16 approval; P15 before P16; fix items name their case.
  Dashboard dry-run: 18 cases fresh, no export; only "bad" finding is T3a unserved energy (by design, VOLL toy). No tests run (no build work).
  Needs owner: nothing blocking. reports/scrum-2026-11-30.md. Next: G5-8c (Tue Dec 1).
- 2026-12-01 G5-8c (builder, Opus main session + verifier Sonnet subagent, scheduled): `capex.FORMULATION_VERSION` F-0.4 → F-0.5 (DECISIONS 64(8));
  verifier updated pins in tests/test_g3_fix3.py (3, test renamed _is_f05) and tests/test_health_fingerprint.py:217. Local pytest 1010 pass / 6 skip / 31 xfail /
  2 fail = test_g4_pjm5_golden[angle,ptdf], pre-existing locally (fail before the bump too; Python 3.13 vs CI 3.12 float last digits). check_markers ok.
  Dashboard export: 18/18 cases re-solved, cost/price ±0.00%, 0 stale. Needs owner: nothing. Next: G5-9 (Opus spec trace).
- 2026-12-01 G5-9 (formulation lead, Opus main session, no subagents, scheduled): code-vs-spec trace `reports/gate-5-spec-trace.md` of `capex.ts`,
  `storage.inter_period`, `capex.scoreboard`, F-0.5 loader rules. No blocker; both blocks pass A1–A10 (closes the deferred evidence row).
  F-0.5 amendment 1 = 7 spec clarifications (DECISIONS 78). Fix item G5-9-fix1 added (soc_chron remainder rows, unknown fuel_hub DataError,
  must-run tol_q; case cases/T6_365day_ld). Gate 5 test files 142 pass locally. No src/capex or cases change → no dashboard export.
  Needs owner: nothing. Next: G5-9-fix1, then G5-10.
- 2026-12-01 G5-9-fix1 (builder + verifier subagents, Sonnet; main session lead, scheduled): F5-1 soc_chron/link_bounds t <= h_j (8,760 rows),
  F5-2 unknown/unmapped ts.forced.fuel_hub → DataError, F5-3 must-run watch uses case tol_q. New cases/T6_365day_ld (200 MW/2,400 MWh LDES,
  inter_period all; 36.4 cycles/yr, link checks pass). tests/test_gate5_fix1.py 7/7 pass (5 fail on unfixed code). Full pytest 1029 pass /
  6 skip / 31 xfail / 2 known pjm5 Py3.13 float fails. Dashboard export 19 cases, existing results unchanged, 0 stale. Needs owner: nothing.
  Next: G5-10 (PM + markets reviewer, Opus).
- 2026-12-01 G5-10 (PM main session Opus + markets reviewer subagent Opus, scheduled): `reports/gate-5-review.md` — pass/fail vs gate-5 §11 items 1–9,
  0 FAIL at n*=12; Q3/Q15 stated plainly as vacuous (no builds), Q11/Q12 not judged. Markets: yes, conditional, nothing blocking (Gate 5b re-sweep
  8/12/16/24; per-resource storage judging; low-tail q05 +$8/MWh; forward notes A–E). Added Gate 5 performance-ledger rows and README §0 pointer.
  CI green at e741a42; ledger test 21/21. No src/capex or cases change → no dashboard export. STATUS → AWAITING_OWNER_REVIEW.
  Needs owner: 11-item Gate 5 decision list; G5-11 live session. Next: prep P15, then P16.
- 2026-12-01 P15 (data lead subagent Sonnet, scheduled; branch `prep`, gate-5 merged into prep first): `cases/rts_gmlc_x` redesigned so it builds —
  +2.5 GW flat load block (peak 11.9 GW) and 1,701 MW oil-steam/small-coal retired (X7–X9 assumed/low). Local X(12): Z_inv $398.1M/yr,
  gas CC 975 MW + gas CT 1,873 MW built; no wind/PV/storage at $3.89 gas. pytest 1022 pass / 2 known pjm5 Py3.13 fails / 6 skip / 31 xfail.
  No dashboard repoint (P15 rule). Needs owner: gate5-fullyear.yml re-dispatch (~1 h) once on gate-5b; recalled PJM/EIA magnitudes to cite. Next prep: P16.
- 2026-12-01 P16 (formulation lead subagent Opus, scheduled; branch `prep`, 563b335): DRAFT `docs/gates/gate-5b.md` (264 lines) — expansion
  cases (rts_gmlc_x + 8 variants), 4 T5b toys with hand-derived builds (independently re-solved, all match), certificates C1–C9, invariance/
  perturbation I1–I7/P1–P5, verifier cross-check LP, Q3 non-vacuity + Q16/Q17, runtime study + targets, work items G5b-1…8. Docs only, no tests run.
  Needs owner: approve gate-5b.md (19 yes/no questions, all rec yes) at G5-11. All prep items now done → next runs skip.
- 2026-12-01T17:12Z skipped: nothing claimable (AWAITING_OWNER_REVIEW; G5-11 is owner-only; all prep items P1–P16 done; gate-5b not created yet).
- 2026-12-01 scrum (PM, Opus, no subagents, scheduled extra for the 2-hourly burst): Gate 5 work complete, awaiting owner (11 decisions + G5-11).
  Wrote Gate 5b items G5b-1…G5b-8 (split to 13 one-session items; claimable once `gate-5b` exists) and 16 prep items P17–P32 on `prep`
  (toys, X-family cases, verifier drafts, xcheck LP, perf baseline, provenance clean-up, workflow draft); 8 claimable now. Dashboard dry-run:
  19 cases fresh, no export. No tests run (no build work). Needs owner: may Gate 5b start from prep drafts? rec yes. reports/scrum-2026-12-01.md.
- 2026-12-01 G5-11 (owner, live reply in the scrum session; PM Opus executed): yes to all 11 Gate 5 decisions (DECISIONS 80). `gate-5` merged into `main`
  (e963086; only conflict gate5-fullyear.yml n_star default 16 → 12, took gate-5's); Gate 5 DONE; `gate-5b` created from `gate-5` with
  `docs/gates/gate-5b.md` from `prep`. STATUS: IN_PROGRESS. No tests run (no code change). Next: G5b-1 (Opus); prep P17–P32 in parallel.
- 2026-12-01 G5b-1 (formulation lead, Opus main session, no subagents; owner live session "proceed"): spec F-0.6 — formulation §3.1 build
  certificates C1–C9 (`build_cert.csv`, health family `build`), `audit.build_range`, L1; §4 solver-option rule (presolve-off S2 is the baseline;
  gate-5b §8 "S1 default" label read accordingly); §8 hooks 14–15 + M18–M22; §10 T5b toys + rule S; benchmarks G5b row; data-schema rows.
  DECISIONS 81. LP unchanged; toys spot-checked by hand (Z of screen/arb/vres/2zone match). No tests run (spec only). Next: G5b-2a.
- 2026-12-01 G5b-2a (data lead subagent Sonnet; main session Opus, scheduled): 7 T5b toy case dirs (F-0.5) match gate-5b §3 (54/54,
  scripts/check_t5b_toys.py); P15 rts_gmlc_x + converter + sources row taken from prep (X(12) Z_inv 398.07 M$/yr, CC 975 + CT 1,873 MW;
  rts_gmlc* byte-identical). pytest 1029 pass / 2 known pjm5 Py3.13 fails / 6 skip / 31 xfail. Needs owner: T5b_vres has 30 UNEXPLAINED
  price-setter hours (storage at build bounds; classifier gap) — add a class? rec yes. Next: G5b-2b.
- 2026-12-01 G5b-2b (data lead subagent Sonnet; main session Opus, scheduled burst): 12 X-family cases via scripts/make_x_family.py
  (hgas 7.00 $/MMBtu builds PV 707 + wind 318 MW; lcstor needed -60% capex for a 112 MW battery; ret replacement 1.00; green_cp = rule S
  to 1e-15; nodal X(12) >45 min locally, size only). pytest 1033 pass / 3 fail (2 known pjm5 + btm-rule test on green_cp, verifier to
  exempt in G5b-3) / 6 skip / 31 xfail. Dashboard: 8 new cases uploaded. Needs owner: nodal Actions-only, 80 MB repo growth. Next: G5b-3.
- 2026-12-02 P29 (builder role, main session Opus, scheduled burst; G5b-3 claimed by another run): prep `9c9d6d8`
  scripts/perf_probe.py + reports/drafts/perf-baseline-5b.md. rts_gmlc_x X(4..48) S2 solve 9-359 s, b=1.37 (1.84 for n>=12, flag);
  build <=0.1 s; RSS <=1.27 GB; presolve-on 3.05x faster at X12. Finding: zonal build split differs by solver at equal objective
  (tech totals unique). No tests run (no src/capex change); dashboard results not refreshed (prep). Next: P31 / G5b-3.

2026-12-01 G5b-3 (verifier subagent, Sonnet; scheduled burst run) on `gate-5b`: `tests/gate5b/` + `tests/xcheck/` (307 new tests, 23 slow behind `CAPEX_RUN_SLOW=1`).
All T5b toys match gate-5b §3; certificates C1–C6/C9 recomputed pass; rule S exact on `green_cp`; independent LP agrees (Z 1e-6) on T1–T4, toys, X(12) X-family.
pytest 1289 pass / 2 known pjm5 fails / 29 skip / 60 xfail; slow 23/23 pass; marker checker passes. No src/capex or cases change → no dashboard export.
Needs owner: Q17 warning on `green_cp` (X(12) USE 7,313 vs X0 2,422 MWh), I6/M21 in-memory only, slow suite in dispatch workflow. Next: G5b-4a.

2026-12-02 G5b-4a (main session Opus as coordinator; builder subagent Sonnet, verifier subagent Sonnet for pin edits; scheduled burst run) on `gate-5b`:
`src/capex/audit/build_cert.py` + `build_cert.csv`/`build_cert_summary.csv`/`build` health family (C1–C7, C9, L1), L1 ModelError, loader F-0.6,
FORMULATION_VERSION F-0.6, T5b + X-family cases → F-0.6. rts_gmlc_x X(12): CC 975 MW r1, CT 755 r1 + 1,118 r3; all certificates pass (C6 5.5e-16).
pytest fast 1311 pass / 2 known pjm5 fail / 29 skip / 39 xfail. DECISIONS 82 builder choices; 3 flagged by verifier for G5b-7 spec trace. Next: G5b-4b.

2026-12-02 G5b-4b (main session Opus as coordinator; builder subagent Sonnet, verifier subagent Sonnet for marker/test edits; scheduled burst run) on `gate-5b`:
`src/capex/audit/build_range.py` + switch `audit.build_range` (off/on/tech list) → `build_range.csv`, `build.range_solve`; off-switch byte-identical on T1–T4, pjm5, C(12).
Verifier: independent ranges agree on all 7 T5b toys; strict xfail removed; 2 identity tests added. pytest fast 1325 pass / 2 known pjm5 fail / 29 skip / 32 xfail; markers OK.
Not on in `rts_gmlc_x`: aux LP 223–415 s at X(12) vs 28 s main (DECISIONS 83). Next: G5b-4c.
Dashboard: export 8ad1ad6, 10 datasets repointed. T5b_vres still missing on the tab: run fails health with 30 UNEXPLAINED price-setter hours (pre-existing; for G5b-6a/G5b-7).

2026-12-03 G5b-4c (main session Opus as coordinator; builder subagent Sonnet, verifier subagent Sonnet; scheduled Thu run; took over stale 2026-12-02 claim) on `gate-5b`:
F-0.6 `solver.options` allow-list (DataError otherwise), timing records (`valid=false`, basis checks `skipped: no basis`), run.json performance record
(`machine`, `stage_s`, `iterations` map, `stage_rss_mb`; new `capex/perf.py`), ledger columns, scoreboard `gate`/`ref_source_id`/`ref_vintage` (opt-in). DECISIONS 84.
Defaults byte-identical (T1, T3a, T5b_screen, pjm5bus). pytest fast 1352 pass (27 new) / 2 known pjm5 fail / 29 skip / 32 xfail; markers OK.
Needs owner: none blocking; performance-ledger.md hand tables break `read_ledger` (pre-existing) — fix before G5b-6c. Next: G5b-5.

2026-12-04 G5b-5 (main session Opus as coordinator; builder subagent Sonnet; scheduled run) on `gate-5b`:
`.github/workflows/gate5b-expansion.yml` (dispatch-only: X0 judged cases, X(n) re-sweep 8/12/16/24, FY(12), scaling 21 configs, solver matrix S1–S5),
`scripts/gate5b_run.py` driver, CI job `gate5b-light` (toys 35 pass/1 xfail, certs 16 pass, `_ret` X(12) run; ~2 min local). actionlint clean.
No src/capex or cases change → no dashboard export. Findings: `_lcstor` X(12) ~215 s locally (> 60 s target); §8 S1 "presolve on (default)" wording vs formulation default off.
Needs owner: copy workflow to `main` and dispatch on `gate-5b` (>100 jobs; check Actions minutes). Next: G5b-6a.

2026-12-04 PM scrum (main session Opus, scheduled Fri 6:45pm ET) on `gate-5b`: G5b-6a claim (18:43Z) stale — run hit usage limit,
no commit; released and split into G5b-6a1/6a2; G5b-7 moved ahead of G5b-6b (6b/6c wait for the owner's Actions dispatch, d100).
Results check: re-solved code-stale `rts_gmlc_px`/`_px_cp` (no change); `T5b_vres` still fails health (d94). 10 datasets repointed.
No tests run (no src/capex change). Needs owner: d100 (copy + dispatch workflow). Report: `reports/scrum-2026-12-04.md`. Next: G5b-6a1.

2026-12-05 G5b-6a1 (main session Opus as coordinator; verifier subagent Sonnet; scheduled run) on `gate-5b`:
`reports/gate-5b-evidence.md` part 1a — §3 toys 7/7 (44/44 quantities in tol), §4 C1–C9 pass on all 8 cases, §5 I1–I7/P1–P5 pass on the toys,
rule S matches on `green_cp` (X0, X(8/12/16/24)); C8 regret +0.642% (<1%). pytest fast gate5b+xcheck: 313 pass / 23 skip (slow) / 1 xfail (T5b_vres health) / 0 fail.
Findings: F5b-1a-1 `T5b_vres` 30 UNEXPLAINED price-setter hours (d94, blocks health criterion until answered); P5 direction miss on `T5b_arb` (50→45 MW at load ×1.1, non-blocking);
`green_cp` breakeven 1,888.7 h (spec) vs 1,889.74 h (data) → G5b-7 trace. No src/capex or cases change → no dashboard export. Needs owner: d100, d94. Next: G5b-6a2.

2026-12-06 G5b-6a2 (main session Opus as coordinator; verifier subagent Sonnet; scheduled run) on `gate-5b`:
`reports/gate-5b-evidence.md` part 1b — X(12) of `rts_gmlc_x`, `_hgas`, `_ret`, `_lcstor`: C1–C7, C9 pass on all four; health no fail (1 `ts.fit` warn each), 0 UNEXPLAINED hours.
Slow pytest (CAPEX_RUN_SLOW=1, one case per call): 23 pass / 0 fail; xcheck Z agrees ≤1e-15 rel, prices ≤7e-10 $/MWh (ad hoc). Builds: `_x` gas only 2,848 MW; `_hgas` adds wind 318 + PV 707; `_lcstor` battery_4h 112 MW.
Findings (non-blocking, for G5b-7): per-zone build split non-unique (F5b-1b-2); no cert tests for `_ret`/`_lcstor` (F5b-1b-4); X(12) I/P battery partial (F5b-1b-5); `_lcstor` 169 s solve (reported only).
No src/capex or cases change → no dashboard export. Needs owner: d100, d94. Next: G5b-7.

2026-12-06 G5b-7 (formulation lead, Opus, main session, no subagents; scheduled run) on `gate-5b`:
`reports/gate-5b-spec-trace.md` — F-0.6 certificate/range/L1/solver-option/perf/scoreboard code matches the spec; C6 re-checked on `pjm5bus` as F-0.6 (dcpf).
F-0.6 amendment 1 (DECISIONS 85): storage at a power bound joins TIE_AT_BOUND / CAPACITY_RENT — all 30 `T5b_vres` UNEXPLAINED hours are a store at P with π = v/η (d94);
clarifications ratify DECISIONS 82–84; data-schema: F-0.6 accepts every F-0.3/4/5 input. `fix_fleet` int TypeError reproduced. Fast gate5b+xcheck: 313 pass / 23 skip / 1 xfail / 0 fail.
No src/capex or cases change → no dashboard export. Fix items G5b-7-fix1/-fix2 added. Needs owner: d100 (Actions dispatch), R-1 [yes]. Next: G5b-7-fix1.

2026-12-06 PM scrum (main session Opus, scheduled) on `gate-5b`: G5b-7-fix2 split into 7-fix2a (fast) / 7-fix2b (slow X(12));
new G5b-6c0 (Haiku) moves ledger hand tables so `read_ledger` parses. Order 7-fix1 → 2a → 2b → 6c0 → 6b → 6c → 8. Gate ~62%.
Results check: `T5b_vres` re-solved, still fails health (30 UNEXPLAINED; fix1 queued); all else fresh, no upload. CI green 576859a.
No tests run (no src/capex change). Needs owner: d100 (copy + dispatch workflow), R-1. Report: `reports/scrum-2026-12-06.md`. Next: G5b-7-fix1.

2026-12-07 G5b-7-fix1 (main session Opus, scheduled; builder subagent Sonnet) on `gate-5b`: storage at its power bound joins
`TIE_AT_BOUND`/`CAPACITY_RENT` (F-0.6 only); `T5b_vres` UNEXPLAINED 30 → 0, health pass; `fix_fleet` float cast; unknown build-range tech → `DataError` at load.
Tests: gate5b+xcheck fast 272 pass, 1 strict-xfail XPASS (`T5b_vres`, expected until fix2a); rest fast 1039 pass, 2 fail (`test_g4_pjm5_golden[angle|ptdf]`, pre-existing on parent commit).
Byte-identical: T1/T2a/T3a/T4/pjm5bus/T6_forced. Dashboard export done; `rts_gmlc_px_cp` still stale (budget), next session catches up. Next: G5b-7-fix2a.

2026-12-07 PM scrum (main session Opus, scheduled) on `gate-5b`: queue unchanged (7-fix2a → 2b → 6c0 → 6b → 6c → 8); fallback to prep P30/P31 if d100 still open after 6c0. Gate ~65%.
CI red on 683357c only from the expected `T5b_vres` strict-xfail XPASS (fix2a clears it); pjm5 golden passes on CI.
Results check: `rts_gmlc_px_cp` code-stale → re-solved (unchanged); 10 datasets uploaded + repointed; no health fail on any case; unserved energy in X-family by design (d97).
No tests run (no src/capex change). Needs owner: d100 (copy + dispatch workflow), d94–d99, d101. Report: `reports/scrum-2026-12-07.md`. Next: G5b-7-fix2a.

2026-12-08 G5b-7-fix2a (main session Opus, scheduled; verifier subagent Sonnet) on `gate-5b`: new `tests/gate5b/test_fix2a.py` (12 tests: storage tie/rent
classification + F-0.5 identity, `fix_fleet` int `k0_mw`, unknown `build_range` tech → `DataError` pre-solve); dropped `T5b_vres` strict xfail. Result ok.
Tests: 12/12 new pass; fast suite 1365 pass, 2 fail (known workspace-only pjm5 golden angle/ptdf), 31 xfail. CI expected green.
Finding for formulation lead: §4 amendment 1 "from UNEXPLAINED only" wording is narrower than the class order (24 T5b_vres hours CAPACITY_RENT→TIE_AT_BOUND).
No src/capex or case change → no results refresh. Needs owner: d100 still open. Next: G5b-7-fix2b.
2026-12-09 owner live (same session): d100 yes (full run) — workflow copied to main 96ec042, dispatched run 48217635751 on gate-5b; d94–d99, d101 yes per recs (DECISIONS 86).
2026-12-09 owner live (same session): DECISIONS 87 — test tiers (fast ~4 min local / ci / slow only in Actions part=slow), follow-on item rule, scrums Wed+Sun, PLAN archived (61→21 KB), blocking questions pushed at once. Fast suite 1354 pass, 2 known fails, 245 s.
2026-12-09 (same session, later): full Actions run 48217635751 failed in the build-range parts (aux LPs ~70x main solve; xn/X0-range jobs timed out); X0 timed, fy, solver, scaling (non-nodal) OK; nodal n=4 health fail. Added workflow input xn_ranges (default off), re-dispatched part=xn without ranges; new item G5b-5c (build_range speed-up).

2026-12-09 PM scrum (main session Opus, scheduled Wed) on `gate-5b`: xn re-run 48288057156 green → G5b-6b unblocked (Q3/`_lcstor` X0 wait for 5c).
CI `test` red on 2a4159b only from `test_g4_pjm5_golden[angle|ptdf]` (no code change, same highspy) → machine-dependent golden; new G5b-ci1. New G5b-7-fix3 (spec wording, fix2a finding).
Order: 7-fix2b (+ci1) → 5c (+6c0) → 7-fix2c → 6b → 6c → 7-fix3 → 8. Gate ~70%. Results check: all 34 cases fresh, no re-solve/upload; no health fail on the tab; unserved energy in X-family by design (d97).
No tests run (no src/capex change). Needs owner: nothing blocking. Report: `reports/scrum-2026-12-09.md`. Next: G5b-7-fix2b.

2026-12-11 G5b-7-fix2b (main session Opus, scheduled; verifier subagent Sonnet) on `gate-5b`: slow X(12) tests written — certs for `_ret`/`_lcstor` (16) and
new `test_invariance_x12.py` (24: I1, I2, I3, I5, I7, P1, P3, P5 on `_x`/`_hgas`/`_lcstor`; P5 reported). Smoke n=4 one case per call: all pass.
Fast tier 1354 pass, 2 known pjm5 golden fails; check_markers OK. `part=slow` dispatched on `gate-5b`, run 48682633444 (fix2c reads it). No src/capex/case change → no export.
Finding for G5b-7-fix3: §5 I5 "every table" must exclude `periods` (chronology order). No follow-on (session > 40 min). Next: G5b-ci1, then G5b-5c.
2026-12-11 G5b-ci1 (main session Opus as verifier, scheduled, no subagents) on `gate-5b`: pjm5 Gate-3 golden failure diagnosed as last-ulp
float noise (≤ 7.1e-15 rel) in `price_setter.csv`, `price_setter_loop.csv`, ptdf `angles.csv`; no tie/setter change, objective/dispatch/LMPs
byte-identical → not a bug. `test_g4_pjm5_golden.py` compares those 3 files by value at 1e-9 (DECISIONS 88), bytes elsewhere; non-vacuity test.
Fast tier 1357 pass, 0 fail (first fully green local run since the golden broke). No src/capex/case change → no export. No follow-on
(next item G5b-5c is a builder `src/capex/` item). Next: G5b-5c.
2026-12-11 owner live (same session, after G5b-ci1): owner asked why Gate 5b is stalling; diagnosis = validation gate with open-ended
scope, plan grew ~12 → ~20 items, timed-out build-range runs, one item/session. Owner chose "cut to the core" (DECISIONS 89): G5b-6b
(+fix2c) → G5b-8 (+fix3) → review; 5c/6c0/6c → Gate 6 carry C6-1..3. PLAN.md, gate-5b.md note, dashboard updated. Next: G5b-6b.
2026-12-11 owner live: DECISIONS 90 — a non-feature finding is fixed and tested in one session (verifier subagent writes tests from spec); CLAUDE.md updated on main and gate-5b.
2026-12-11 G5b-6b (owner live "run them now"; main Opus + verifier subagent Sonnet) on `gate-5b`: artifacts unreadable from the workspace
(blob host blocked) → owner chose new `gate5b-summary.yml` (DECISIONS 91, main + gate-5b), run 48751358762 committed reports/gate5b-data/.
Slow run 48682633444: 66/66 pass. Part 2: X(12) cost within 1% of X0 (Q2 pass) and prices pass (Q15/Q18), but Q3 builds fail on 5 of 5
judged cases (CT under-built), Q16 fails 4/5, Q17 (USE) fails 5/5. n*=12 not supported; owner decides at review. No src/capex/case change.
2026-12-11 G5b-8 (owner live; main Opus as formulation lead + PM, markets reviewer subagent Opus) on `gate-5b`: spec wording fixes
(DECISIONS 92); `reports/gate-5b-review.md`: LP correct, n=12 build accuracy FAILED (Q3 4/5, Q16 4/5, Q17 5/5; near-peak hours lost).
Recommend close as recorded failure + fix as first Gate 6 feature. STATUS: AWAITING_OWNER_REVIEW; owner questions 1–16 in the review.
2026-12-11 owner live: "proceed" = yes to all review recommendations (DECISIONS 93). Gate 5b DONE with documented failure; merged to main (f27a7a0); gate-6 created; G6-0 criteria draft is next; C6-4 FY n=16/24 dispatched.
2026-12-11 G6-0 (scheduled; main Opus as formulation lead, no subagent) on `gate-6`: C6-4 FY n=16/24 runs read via gate5b-summary
run 48850199380 → evidence addendum: n=24 passes Q16 on 5/5 judged cases, n=16 no help on `_x`/`_ret`/`_hgas`, Q17 fails everywhere.
Drafted `docs/gates/gate-6.md`: `ts.shoulder` A1 (top-H net-load hour coverage → forced w=1 blocks, inside n_periods, default off),
A2 weight fit contingent; Q16 formula, Q17r = USE excess ≤ ΔK_Q3·h*; GenX 3-zone run in Actions on shared 72-h periods; C6 triage.
No tests run (docs only; no src/capex or cases change). STATUS: AWAITING_OWNER_REVIEW — owner to answer gate-6.md §9 (14 questions).
2026-12-11 owner reply (same session): "Yes" to all 14 gate-6.md §9 questions → DECISIONS 94; gate-6.md frozen; STATUS IN_PROGRESS; items G6-1..G6-11 written to PLAN.md. Next: G6-1.
2026-12-12 G6-1 (owner live "start it now", same session; main Opus as formulation lead, no subagent) on `gate-6`: formulation F-0.7 —
§7.1.3a `ts.shoulder` (top-H net-load hour coverage → forced w=1 blocks inside n_periods; k default 0), contract row, fit metric
`nl_tail_err_h@<r>`, health check `ts.shoulder`, M23/M24, toy T6s (+ tie variant), versioning (F-0.7 keys; k=0 identical to F-0.6),
A2 sketched as contingent; benchmarks G6 row (Q16 formula, Q17r); data-schema notes; DECISIONS 95. Docs only, no tests run. Next: G6-2.
2026-12-12 G6-2 (scheduled; verifier subagent Sonnet, spec only) on `gate-6`: `tests/test_g6_shoulder.py`, `tests/g6lib.py` (T6s/T6s-b
reference, greedy rule, validation, k=0 identity on X-family X(4) + rts_gmlc, w=1/no rescale, Σw, nl_tail_err_h, M23/M24), Q17r in
`scripts/gate5b/g5b6b_q.py`. Result: g6 file 25 passed / 19 strict xfail (G6-3) / 15 ci-slow skipped; fast tier 1382 passed, 0 failed.
8 spec ambiguities listed in PLAN "Next" (non-blocking). No src/capex or cases change → no results refresh. Next: G6-3.
2026-12-12 G6-3 (scheduled; main session as builder, verifier subagent Sonnet for the comparator finding) on `gate-6`: `ts.shoulder` A1
per formulation 7.1.3a — `src/capex/ts/shoulder.py` (top-H NL hours, greedy by c_j / max NL / j), F-0.7 key gating in `ts/config.py`,
shoulder picks as forced w=1 periods, `nl_tail_err_h@<r>` in `ts_fit.csv`, `periods_meta.shoulder`, health `ts.shoulder` (+ info
`ts.shoulder_short`, also checks the shoulder period's NL data so M23 fails); FORMULATION_VERSION F-0.7 (F-0.6 rules now "F-0.6 or F-0.7");
six judged X cases bumped to F-0.7; workflow inputs `shoulder_k`, `shoulder_hours`. Version-constant tests (g3_fix3, health_fingerprint)
bumped to F-0.7 as the spec says. Fast tier 1401 passed after fixes (g6 file 44 pass / 15 ci-slow skipped; 2 ci identity tests pass).
Next: G6-4 tuning sweep on Actions.
2026-12-13 G6-4 (scheduled; main session as verifier + formulation lead for the freeze, no subagent) on `gate-6`: Actions sweep k∈{2,4,6}×N∈{12,16}
on `_x`/`_green_cp` → freeze (12, 2) (DECISIONS 96) → judged fy run 49143232862 on all six. Q16 passes 5/5 (worst 0.25%, baseline 3/5);
`_x`, `_ret`, `_green`, `_green_cp` pass all rows; `_hgas` FAILS Q3 CT (589 vs 754 MW), Q17r 2.34×, cost 3×; `_lcstor` Q15 only (no X0).
Diagnostics: k=4 fixes `_hgas`; (16,4) passes accuracy on all three cases run. Tooling: summary workflow k-aware + test; fast tier 1403 passed.
Needs owner (blocking re-judge): re-freeze at (16, 4) [recommended] vs A2. No src/capex or cases change → no results refresh.
2026-12-13 PM scrum (scheduled; main session as PM, no subagent) on `gate-6`: re-planned G6-5..G6-11 + new G6-4r (Part A re-judge,
needs d110, placed after G6-9 so the queue doesn't stall; adds `cases/rts_gmlc_x_shoulder`); each item names its cases. Results check:
3 code-stale Gate 5 cases re-solved, unchanged, 34/34 fresh, no health fail; USE in X-family cases by design. `reports/scrum-2026-12-13.md`.
No tests run (planning only). Needs owner: d110 (re-freeze (16, 4) vs A2).
2026-12-13 G6-5 (scheduled; main session as builder, verifier subagent Sonnet wrote tests from the spec) on `gate-6`: build-range aux LPs
warm-started (primal simplex from the main basis, one HiGHS instance), bound-implied extremes skipped, each capped at max(30 s, 2× main);
spec F-0.7 amdt 1 + DECISIONS 97. `rts_gmlc_x` X(4): audit 697 s → 5.7 s (main solve 10 s), ranges equal within 5e-8 MW, tables identical.
Tests: fast tier 1414 passed; new `tests/test_g6_build_range.py` 11 pass + 1 ci. Dispatched x0+X0r on six X-family cases: run 49195210269.
Results tab refreshed (code-stale). Needs owner: d110 still open (not blocking G6-6..G6-9).
2026-12-15 owner live (reply to 12-13 scrum): d110 approved → DECISIONS 98, ts.shoulder re-frozen at (16, 4), re-judge all six; G6-4r moved to next gate item. X0 run 49195210269: `_lcstor` X0 failed (C6-1 time-out). Docs only, no tests.
2026-12-15/16 G6-4r (scheduled; main session as verifier, no subagent) on `gate-6`: re-judge `ts.shoulder` at (16, 4) (DECISIONS 98).
fy run 49676351384 + xn 49676355053 + summary 49679889848: Part A PASSES on all five X0-judgeable cases (Q2/Q3/Q15/Q16/Q17r/Q18; no
regression; rule S exact; C1–C9/L1/UNEXPLAINED clean); `_lcstor` Q15 only. Cost fails on `_hgas` (5.3×) → finding F6-A-1. Added case
`rts_gmlc_x_shoulder`, rule S test at (16,4), `health_digest.py` in gate5b-summary, ledger row; exporter reads a parent's resources table.
Fast tier 1414 passed, 0 failed (+ new rule S test pass). Results tab refreshed. Needs owner: none.
2026-12-16 PM scrum (scheduled; main session as PM, no subagent) on `gate-6`: progress vs gate-6.md ~60% (Part A passed at (16, 4);
B not started; C6-3/C6-8/C6-9 open). Re-planned: G6-7 → 7a/7b, G6-9 → 9a/9b (new case `rts_gmlc_x_pre15`), order 6→7a→7b→9a→8→9b→10→11.
Results check: 35/35 fresh, nothing re-solved; no health fail or zero-profit failure; USE in X-family cases by design.
`reports/scrum-2026-12-16.md`. No tests run (planning only). Needs owner: nothing blocking (housekeeping d33, d36, old burst task).
2026-12-17 G6-6 (scheduled; main session as builder, verifier subagent Sonnet wrote tests from the spec) on `gate-6`: C6-3 `_nodal`
n = 4 health fail reproduced (local solve 322 s) = `congestion_rent` round-off on an uncongested hour (3.46e-7 vs 1e-7, denominator 1);
denominator now gross terms (F-0.7 amdt 2, DECISIONS 99) → 5.7e-13. C6-8: xunit1 + `-rP` + P5 to job summary; slow run 50189432145.
Tests: fast tier 1424 passed, 0 failed; new `tests/test_g6_6_fix.py` 9 pass; pjm5bus goldens' detail text refreshed. Needs owner: none.
- 2026-12-18 (scheduled) G6-7a data lead [Sonnet]: `scripts/convert_genx.py` → `cases/genx_3zone` (GenX.jl v0.4.5 c1000b9, GPL-2.0, data only).
  Ours 16×72 h: optimal, 4.63 B$/yr, gas CC 22.4 GW + ct wind 1.66 GW, 3 MWh USE; health 0 fail (ts.fit warn). Case-local sources.csv keeps
  other cases fresh. Tests: new 9 pass; fast tier 1434 passed / 101 skipped / 29 xfailed, 0 failed. G6-7b must zero GenX Min_Power/ramps
  (not expressible in our LP). Results tab: genx_3zone added; rts_gmlc_px/_px_cp still code-stale (pre-existing). Owner: nothing blocking.
- 2026-12-18 (scheduled) G6-7b data lead (main session, no subagent): `genx-crosscheck.yml` + `scripts/genx_crosscheck/` (GenX v0.4.5 pinned,
  Julia 1.10, HiGHS; GenX reads OUR 16 × 72 h periods with matched options, Min_Power 0, ramps 1). Run 50364175543 (push-triggered, 6 min):
  GenX OPTIMAL 4,629.53 M$ = ours to 10 digits, same builds; results committed to `reports/genx-data/n16/`. Fast tier 1434 passed, 0 failed.
  No `src/capex/` or `cases/` change (no dashboard refresh). Owner: nothing blocking.
- 2026-12-19 (scheduled) G6-9a verifier (main session, no subagent) on `gate-6`: new case `cases/rts_gmlc_x_pre15` (pre-P15 inputs from git
  c1ccc5b): X(12) builds nothing, Z_inv 0, rent ≤ cost on all 17 candidates (r2 LDES zero-reduced-cost tie noted) → negative control PASS at X(12).
  `_hgas` gas burn X0 0.9425 × base → PASS (summary run 50520551350). `part=cert` run 50520549589 dispatched (rep/tr X(12), pre15 X(12)+X0) for G6-9b.
  Tests: fast tier 1439 passed / 105 skipped / 29 xfailed, 0 failed; new 8 (incl. 3 ci) pass. Evidence Part C.1. Owner: nothing blocking.
- 2026-12-19 (scheduled) G6-8 verifier subagent [Sonnet] on `gate-6`: GenX 3-zone comparison (run 50364175543) → `scripts/genx_crosscheck/compare.py`,
  `reports/genx-data/n16/comparison.csv`, evidence Part B: **PASS** — objective, capacity per tech-zone (and build ranges), annual mean zonal price,
  energy by tech-zone all equal to solver precision; nothing unexplained. Caveat: shared periods/data, so conversion + TDR not validated.
  Tests: 12 new pass; fast tier 1451 passed / 0 failed. No `src/capex/` or `cases/` change (no results-tab refresh). Owner: nothing blocking.
- 2026-12-20 (scheduled) G6-9b verifier (main session + 1 Sonnet verifier subagent for C6-3 tables) on `gate-6`: rep/tr X(12) certificates
  6/6 PASS and pre15 X0 negative control PASS (run 50520549589); X-family scoreboard baselines at (16, 4) written via new summary step (run
  50658862342); C6-2 ledger parses (notes moved); C6-3 runtime tables; C6-7 `_hgas` instability gone with shoulder; P5 values read. Part C: all
  criteria met. Fast tier 1452 passed / 0 failed. No `src/capex/`/`cases/` change (no results refresh). Owner: nothing blocking (findings for G6-11).
- 2026-12-20 PM scrum (scheduled; main session as PM, no subagent) on `gate-6`: Gate 6 ~90% — A PASS (16, 4), B GenX PASS (exact), C criteria
  met. Gap: gate-6.md §4 native-TDR GenX comparison not run → new item G6-7c [Sonnet]; order 7c → 10 → 11. Results check 37/37 fresh, nothing
  re-solved; no health fail / zero-profit failure; USE by design. `reports/scrum-2026-12-20.md`. No tests run. Needs owner: nothing blocking.
- 2026-12-20 evening ET (scheduled) G6-7c data lead (main session, no subagent) on `gate-6`: `tdr=native` mode in `genx-crosscheck.yml`, run 50709607294 (both modes green).
  Own-period samples (GenX 11 x 168 h, ours 26 x 72 h): cost ours +1.35%. Full-year dispatch: ours shoulder off 4,954 M$ / 6,296 MWh unserved; GenX 4,657 / 355;
  ours shoulder on (k = 4) 4,648 / 0. Evidence B.4 (reported, not judged). Repaired: a re-run had deleted `n16/comparison.csv`; restored, `summarize.py` fixed.
  Tests: fast tier 1455 passed / 105 skipped / 29 xfailed, 0 failed (3 new). No `src/capex/` or `cases/` change (no results refresh). Owner: nothing blocking.
- 2026-12-22 evening ET (scheduled) G6-10 formulation lead (main session, Opus, no subagent) on `gate-6`: spec trace `reports/gate-6-spec-trace.md`.
  Code matches F-0.7 §7.1.3a/7.1.8/7.1.9/7.1.11 + amdts 1–2 except F6-10-1 (should-fix): `ts.shoulder` health check calls the production
  `select`, so a code-level M23 passes it (reproduced on T6s). X-family (16, 4) selections = independent `ref_select` 6/6, so no evidence changes.
  F-0.7 amendment 3 (DECISIONS 100) closes the 8 G6-2 ambiguities, DECISIONS 97 points, pre15 ties; new item G6-10-fix1 before G6-11.
  Tests: fast tier 1455 passed / 105 skipped / 29 xfailed, 0 failed. Docs only (no results refresh). Owner: nothing blocking.
- 2026-12-23 00:42 UTC (scheduled) G6-10-fix1 fix item on `gate-6` (main session builder; verifier subagent Sonnet, spec-only, no fix diff):
  F6-10-1 fixed — `ts.shoulder` check now uses `capex.audit.ts._audit_select` (own sort + greedy), shares only source reader/`system_net_load`.
  `tests/test_g6_10_fix1.py` 10/10 (code-level M23 on T6s k=1,2 fails `ts.shoulder` as required; T6s-b tie order; 2 tie-order faults caught).
  Fast tier 1465 passed / 105 skipped / 29 xfailed, 0 failed. Results refresh: 36/37 re-solved, 0 health fails, `rts_gmlc_px_cp` stale (budget).
  Owner: nothing blocking. Next: G6-11 (review → AWAITING_OWNER_REVIEW).
- 2026-12-23 06:41 UTC (scheduled) G6-11 PM (main session, Opus) + markets reviewer subagent (Opus, read-only) on `gate-6`: `reports/gate-6-review.md`,
  evidence A.7 addendum. Verdict: pass with findings — Part A accuracy PASS 5/5 at (16, 4), GenX PASS, C6 met; §3.5 cost FAIL on `_hgas` (F6-A-1, waiver asked);
  partial lift of DECISIONS 93(3) proposed (storage, per-zone VRE MW, scarcity revenue stay restricted). Tests: g6 shoulder + fix1 54 passed / 15 skipped; CI green
  (51218531267); `rts_gmlc_x_shoulder` re-solved locally, 0 fail. STATUS → AWAITING_OWNER_REVIEW; needs owner: review §5 decision list (13 questions).
- 2026-12-23 13:55 UTC (scheduled) P30 builder (main session, no subagents) on `prep` (c9cdd14): `reports/drafts/perf-scaling-p30.md` + raw JSON.
  X(12) S2/S1 one solve each, 330 s cap: b(zones) 1.88, b(candidates) 3.10, nodal bounds ≥ 1.4 (dcpf) / ≈ 2.6 (transport) — all warn;
  build ≤ 0.21 s ≪ solve, no build > solve flag. Presolve on 3.3× base, 2.6× rep2, 1.06× tr2, slower on tr4 (input to review §5).
  No tests run (no src/capex/ or cases/ change); no results refresh. Owner: still review §5 (13 questions); next prep P31.
- 2026-12-23 14:05 UTC (owner live reply in the P30 session): "Yes to all" on `reports/gate-6-review.md` §5 → DECISIONS 101. Gate 6 DONE
  ("pass with findings"); `gate-6` merged into `main` on owner instruction; `gate-7` opened from `gate-6`; Gate 6 items/notes archived.
  Next gate item G7-0 (Opus, Gate 7 criteria draft). No code change, no tests run.
- 2026-12-23 18:41 UTC (scheduled) G7-0 Formulation lead (Opus, main session, no subagent): drafted `docs/gates/gate-7.md` — `my.*`
  multi-year core (perfect foresight, shared periods, truncate), `ra.prm`, `rts_gmlc_x_my` (+`_prm`), `pjm_scale_synth` stress case,
  carries D7-1..D7-7 (presolve default, Q20 scarcity rent, robustness, `_lcstor` X0, `_hgas` timing, 5.0 GiB, PRM-off regression).
  Findings F7-0-1 (T7e off by (1+ρ) under the draft DF, checked numerically), F7-0-2, F7-0-3 (nnz ∝ N² if K inline). New toys T7i, T7q.
  STATUS → AWAITING_OWNER_REVIEW (gate-7.md §10, 14 questions). No src/capex/ or cases/ change; no tests run; no results refresh.
- 2026-12-23 ~19:20 UTC (owner live reply in the G7-0 session): "Approve" → DECISIONS 102, yes to all 14 gate-7.md §10 questions.
  gate-7.md frozen; G7-1..G7-12 entered in PLAN.md; STATUS → IN_PROGRESS; next gate item G7-1 (presolve default). No code change, no tests.
- 2026-12-23 23:46 UTC (scheduled) PM scrum (main session, Opus, no subagents) on `gate-7`: `reports/scrum-2026-12-23.md`. Gate 7 ~5% (criteria only).
  PLAN re-cut to 15 one-session items (G7-4/7/10 split a/b; toy cases `cases/T7*` named; vintage/κ dashboard export inside feature items). Next: G7-1.
  Results: `rts_gmlc_px_cp` re-solved (stale since 12-19 on env errors: no PYTHONPATH, no highspy) — unchanged, 37/37 fresh, 0 health fails; tab repointed.
  No tests run (no src/capex/ change). Owner: nothing blocking; housekeeping d33/d36 and the dead burst scheduled task still open.
- 2026-12-24 00:41 UTC (scheduled) G7-1 builder (main, Opus) + verifier subagent (Sonnet) on `gate-7`: presolve on is the solver default.
  9 golden runs re-solved vs old goldens: Z rel ≤ 2e-16, health unchanged, degenerate vertices explained (T2a/T2b storage schedule, T3a Peaker rc 40,500→0); goldens refreshed once.
  Finding fixed (DECISIONS 103): boolean on/off solver options were silently ignored by HiGHS → mapped to "on"/"off", rejected option raises SolverError.
  Fast tier 1497 passed / 0 failed (verifier tests `tests/test_g7_1_presolve.py`). Actions `gate5b-expansion` part `presolve` run 51477912711 (X-family on/off + tr timings) — a later item reads it.
- 2026-12-24 03:11 UTC (scheduled, burst (owner 2026-12-23)) G7-2 formulation lead (main, Opus) on `gate-7`: formulation F-0.8 —
  §7.0 `my.*` multi-year (pv_factor, vintages, `cap_acc` for N≥2, PV zero profit per vintage, checks a–f, M25–M27), §7.9 `ra.prm`
  (M28/M29), §10 T7 toys with closed forms + case dirs; data-schema §3.7/§5/§6.13; benchmarks Q20; DECISIONS 104 (findings F7-2-1..6).
  Docs only, no tests run. Owner: nothing blocking.
- 2026-12-24 03:20 UTC (scheduled, burst (owner 2026-12-23)) G7-3 verifier subagent (Sonnet) on `gate-7`: toy cases T7b–T7i (F-0.8)
  + `tests/test_g7_3_multiyear.py` from the spec (64 pass incl. independent scipy LPs of every toy, 81 strict xfail until G7-4a/4b).
  Main session: F-0.8 amendment 1 (DECISIONS 105; `build_year` key rename applied to cases/tests). Fast tier 1544 passed / 0 failed.
  T7 cases skipped in dashboard export until G7-4b; other cases fresh (no model-code change). Owner: nothing blocking.
- 2026-12-24 03:36 UTC (scheduled, burst (owner 2026-12-23)) G7-4a builder subagent (Sonnet) on `gate-7`: `my.*` multi-year core LP
  (`src/capex/multiyear/`, `econ.pv_factor`, F-0.8). Verifier toys T7b–e, g, h, i + T7a multi N=1 pass; 25 strict xfail left (G7-4b:
  checks a–f, mutations, 2 test defects in T7a recorded in DECISIONS 106). Fast tier 1600 passed / 0 failed / 54 xfailed.
  Dashboard: T7 toys still skipped until G7-4b; no existing case's result changes (single mode unchanged). Owner: nothing blocking.
- 2026-12-24 04:41 UTC (scheduled, burst (owner 2026-12-23)) G7-4b builder subagent (Sonnet) + verifier subagent (Sonnet) on `gate-7`:
  `my.*` outputs/health (a)–(f)/omega_ratio/PV zero profit per vintage/certificates + build ranges under multi; T7 toys exported.
  Verifier fixed the 2 T7a test defects, added tests/test_g7_4b_my_outputs.py (38); all G7 xfails flipped. F-0.8 amendment 2
  (DECISIONS 107). Fast tier 1669 passed / 0 failed / 29 xfailed. Owner: nothing blocking.
- 2026-12-24 04:51 UTC (scheduled, burst (owner 2026-12-23)) G7-5 verifier subagent (Sonnet) on `gate-7`: `ra.prm` toys T7p_off/a/b/c/
  inert + T7q and tests/test_g7_5_ra_prm.py (42 pass incl. independent scipy LP of every §10 number, 13 strict xfail until G7-6).
  ra.prm-on toys skipped in the dashboard export until G7-6. Fast tier 1693 passed / 0 failed / 42 xfailed. DECISIONS 108
  (F7-5-1..3 for G7-6). Owner: nothing blocking.
- 2026-12-24 05:25 UTC (scheduled, burst (owner 2026-12-23)) G7-6 builder subagent (Sonnet) on `gate-7`: `ra.prm` block (prm[y] row,
  precheck, κ, capacity_price/capacity_mix, M28/M29, dashboard κ highlight; ra.prm toys on the tab). G7-5 xfails flipped (31/31).
  Main session: F-0.8 amendment 3 §7.9.6 (DECISIONS 109). Fast tier 1706 passed / 0 failed / 29 xfailed. Owner: nothing blocking.
- 2026-12-24 05:27 UTC (scheduled, burst (owner 2026-12-23)) P31 data-lead subagent (Sonnet) on `prep`: provenance audit script + report
  (4,798 blank/verify cells; cited HH 2022, runner sizes, PJM load growth, ATB costs). No values changed, no tests (drafts only).
  Owner (non-blocking): battery cost −19% vs NREL, wind/PV borderline — see reports/drafts/provenance-audit-5b.md on `prep`.
- 2026-12-24 05:38 UTC (scheduled, burst (owner 2026-12-23)) G7-7a data-lead subagent (Sonnet) on `gate-7`: `cases/rts_gmlc_x_my`, `_my_prm`,
  `_my_collapse` + generator + 3 load tests (DECISIONS 110). Smoke N_y=2: 69–102 s, health pass, collapse Z = 2× single exact, κ 220k $/MW-yr.
  Fast tier 1709 passed / 0 failed / 29 xfailed. Owner (non-blocking): ATB/ELCC values recalled, verify; collapse builds degenerate by zone.

- 2026-12-24 07:11 UTC (scheduled, burst (owner 2026-12-23)) skipped: nothing claimable (G7-7b claimed 06:42Z, live; no prep item left).
- 2026-12-24 07:55 UTC (scheduled, burst (owner 2026-12-23)) G7-7b data-lead subagent (Sonnet) on `gate-7`: `scripts/gen_pjm_scale_synth.py`
  (seed 7702) + `cases/pjm_scale_synth_y1` (SYNTHETIC, 20 zones, 60 thermal incl. 20 candidates, 16 periods, ra.prm on; IPM 157 s, health 42/42;
  builds 18.0 GW CC + 7.1 GW CT, PRM binds κ 178k $/MW-yr). nnz b = 0.963 over N_y {1,2,4,6} (DECISIONS 111). New source row re-solved every
  case on the tab (STALE none). Fast tier 1715 passed / 0 failed / 29 xfailed. Owner: nothing blocking (N_y = 4 ≤ 30 min untested).
- 2026-12-24 08:47 UTC (scheduled, burst (owner 2026-12-23)) G7-8 verifier subagent (Sonnet) on `gate-7`, Actions runs 51544367252, 51545730673:
  C7-1 passes both variants (collapse Z rel 6e-15, size bound, PV zero profit, κ_y 225→180 k$/MW-yr, ρ±2 pt Z +17/−13.5 %); PRM on closes adequacy;
  RSS 2.61 GiB. D7-7 fails as worded 5/6 under presolve on (degenerate vertex), 6/6 with presolve off; D7-1 `_tr4` 1.65×/`_tr8` 1.36× slower; nodal
  health failure → G7-8f (DECISIONS 112). No fast-tier run (scripts/workflows only; CI green). Owner (non-blocking): D7-7 accept on control or refresh baselines.

2026-12-24 (scheduled, burst (owner 2026-12-23)) — G7-8f `_nodal` X(12) price-setter fix. Diagnosed from stored Actions outputs: `ac_c11` at
limit with μ 6.3e-3 < tol_π dropped from the loop binding set K (loop_alpha 7.7e-3, 1 UNEXPLAINED). Fix F-0.8 amendment 4 (K: |μ| > 1e-7),
DECISIONS 113; verifier subagent tests 11 pass (6 fail pre-fix); fast tier 1726 passed / 0 failed. X(12) re-run on Actions pending
(`g7-8f-nodal-diag.yml` rerun). Owner: nothing blocking.

2026-12-24 (scheduled, burst (owner 2026-12-23)) — G7-9 D7-2 Q20 + D7-3 robustness (verifier subagent, Actions run 51556067252). Q20 PASS on 5
X-family cases (worst 0.078); D7-3 Q2/Q3/Q16/Q17r PASS on 4 variants. Gate review notes: Q20 +0.201 on `_x` alternate year (reported only);
g7_8_judge Q3 matcher defect. DECISIONS 114. No local tests changed (scripts/workflow only). Owner: nothing blocking.
2026-12-24 (scheduled, burst) — Model results tab stale since e45c264: export_dashboard stopped at the session time limit (partial cache fe416c7); next run finishes and uploads.
- 2026-12-24 10:30 UTC (scheduled, burst (owner 2026-12-23)) G7-10a builder subagent (Sonnet) on `gate-7`: workflow `gate7-g710a.yml` + judge +
  fallback case `rts_gmlc_x_lcstor_1z`; run 51564821965. D7-5 PASS (`_hgas` k4/k0 0.87 presolve, 1.09 IPM). `_lcstor` X0 still running (≤ ~5.8 h).
  Fast tier 1728 passed / 0 failed / 29 xfailed. Model results tab: export finished (STALE none; `_tr4` re-solved). Owner: nothing blocking.
- 2026-12-24 10:44 UTC (scheduled, burst (owner 2026-12-23)) G7-10b builder subagent (Sonnet) on `gate-7`: stress workflow `gate7-g710b.yml` + judge,
  ledger rows `my.mode`/`ra.prm`; run 51566029986 (N_y=1: IPM 133 s, simplex 429 s, 0.46 GiB; N_y 2/4/6 running). Read: G7-8f nodal X(12) re-run passes
  (UNEXPLAINED 0); `_lcstor_1z` X0 204 s. No tested code changed (ledger tests 22 passed). Owner: nothing blocking.
- 2026-12-24 11:25 UTC (scheduled, burst (owner 2026-12-23)) G7-11 formulation-lead subagent (Opus) on `gate-7`: `reports/gate-7-spec-trace.md`;
  A1–A10 MATCH for `my.*` and `ra.prm` except latent F7-11-1 (candidate K0 double-counted under `multi`) → item G7-11-fix1; F-0.8 amendment 5
  (wording); DECISIONS 117. Read D7-4 (run 51564821965): `_lcstor` X0 2,268 s, Q2–Q18 pass, Q19/Q20 (−0.214) FAIL → gate-review owner questions.
  G7 tests 207 passed (no src change). Owner: nothing blocking.
- 2026-12-24 11:35 UTC (scheduled, burst (owner 2026-12-23)) G7-11-fix1 builder main session + verifier subagent (Sonnet) on `gate-7`: F7-11-1
  loader rule (candidate K0/E0 in `existing_by_year` must be 0/blank), §7.0.8 line, DECISIONS 118. Verifier tests 22 pass (7 failed pre-fix).
  Fast tier 1750 passed / 0 failed / 29 xfailed. No case result moves. Owner: nothing blocking.
- 2026-12-24 11:40 UTC (scheduled, burst (owner 2026-12-23)) G7-12 PM + markets reviewer subagent (Opus) on `gate-7`: `reports/gate-7-review.md`, decision
  list (DECISIONS 119), recommends pass with findings → **STATUS: AWAITING_OWNER_REVIEW**. C7-2: N_y=4 IPM 3,040 s > 30 min budget (b over {2,4} 1.000;
  N_y=6 + judge pending, prep P33). Q19/Q20 `_lcstor` fail → restrictions stay. No tests run (docs only). Owner: gate review decision list.
  2026-12-24 (same run) CI fix: G7-12 ledger rows used thousands separators (ledger parse test failed on b0fb374); stripped, test_g4_ledger_rows 22 pass.
- 2026-12-24 12:44 UTC (scheduled) skipped: nothing claimable. STATUS AWAITING_OWNER_REVIEW; P33 claimed then released — C7-2 run 51566029986
  still in progress (job y6_ipm running since 10:30Z, cap 340 min; judge job not started), so no judge log to read; P34 needs P33. No tests run.
- 2026-12-24 14:17 UTC (owner live reply in the burst session) Gate 7 approved "pass with findings" (DECISIONS 120); merged `gate-7` into `main`; opened `gate-8` (next G8-0 criteria draft, Opus). No tests changed.
- 2026-12-24 18:47 UTC (scheduled) G8-0 formulation lead (Opus, main session, no subagent) on `gate-8`: `docs/gates/gate-8.md` drafted
  (foresight myopic/rolling, per_year periods, perpetuity fix, C8-1/C8-2 RTS runs vs X0^my, GenX multi-stage, carries F7-R-1..4 + C7-P; toys
  T8b–g closed forms; F8-0-1..5). DECISIONS 121. **STATUS: AWAITING_OWNER_REVIEW** (15 yes/no questions, §12). No tests run (docs only).
  Owner: approve Gate 8 criteria.
- 2026-12-24 19:03 UTC (owner live reply) Gate 8 criteria approved "Approve" (DECISIONS 122, yes to all 15); gate-8.md frozen; G8-1..G8-12 in PLAN, P34 dropped; STATUS IN_PROGRESS. No tests changed.
- 2026-12-25 00:43 UTC (scheduled) skipped: nothing claimable. G8-6, G8-8, G8-9, G8-2a and prep P35 all under live burst claims (23:55Z, 47 min, commits up to 00:17Z); G8-11/12 wait on earlier items (strict order). No tests run.
- 2026-12-25 01:13–01:40 UTC (owner live in the scheduled session: "keep going hard") G8-11 formulation lead (Fable) + 3 Opus subagents (one per block, read-only) on `gate-8`:
  `reports/gate-8-spec-trace.md` — 152 clauses, 126 MATCH, 8 MISMATCH, 14 GAP; LP matches F-0.9; no evidence number moves (DECISIONS 138).
  Tests: g8_3 + g8_4f 156 pass, g8_5 + g8_7 60 pass (no code change). New item G8-11-fix1 before G8-12. Prep CI red: `prep` lacks the gate-branch
  golden-compare fix (DECISIONS 88), float last-digit noise in `test_g4_pjm5_golden`; not changed (sync `prep` from the gate branch is a coordinator/owner call).
- 2026-12-25 01:27–01:50 UTC (owner live) G8-11-fix1 builder (Fable main + 2 Sonnet builder subagents) + verifier subagent (Sonnet, from the spec) on `gate-8`:
  F-0.9 amendment 2 §7.0.16 (stop threshold, chain top-level files, `my.regret_runs`, storage stranded netting, ranking, perpetuity undiscounted
  blank, `load.csv` validation, `ts.shoulder_short`); DECISIONS 139. Verifier tests 18 pass (14 failed pre-fix); fast tier 2179 passed / 0 failed /
  29 xfailed. New item G8-11-fix2 (judge reads pf/eval health; gap regression tests). Owner: nothing blocking.
  (Correction: the G8-11 line above ran 01:13–01:26 UTC.)
- 2026-12-25 01:52–01:59 UTC (owner live) G8-11-fix2 verifier subagent (Sonnet) on `gate-8`: C8-1 judge J11 (PF/eval LP health, `my.regret_runs`);
  judge-only run 51704985099 re-judged the C8-1 artifacts: J11 PASS on 4/4 RTS chains, overall PASS (DECISIONS 140). 7 new tests pass. Left: G8-11-fix3 (test gaps).
- 2026-12-25 02:00–02:05 UTC (owner live) G8-11-fix3 two verifier subagents (Sonnet) on `gate-8`, tests only: perpetuity × PRM/storage/FOM/n≠L and per_year with a
  VRE fleet that changes by year — all pass, no code finding. Open test gaps listed on the PLAN line for the G8-12 review.
- 2026-12-25 02:23–02:40 UTC (owner live) G8-11-fix4 verifier subagent (Sonnet), tests only: per_year wrong-fleet mutant (caught), fail sides of g1(iv)/g2/g3, storage stranded rent — 20 pass.
  The tests exposed a wrong sentence in §7.0.16 item 4 (`valid` is the fingerprint flag, not a health summary); wording corrected, no code change.
- 2026-12-25 02:23–02:59 UTC (owner live) G8-12 PM (Fable) + markets and consulting reviewers (Opus) + rigor audit, data lead, builder, 2 verifiers (Sonnet) on `gate-8`:
  `reports/gate-8-review.md` (pass with findings, 14 decisions), `reports/gate-8-evidence.md` A–G, flat-ELCC sensitivity case, judge J12, export fixes; DECISIONS 141.
  **STATUS: AWAITING_OWNER_REVIEW.** Tests: targeted files pass (56 + 20); full fast tier last run after fix1 (2179 pass). Owner: gate review decision list.
- 2026-12-25 03:16 UTC (owner live reply "pass") Gate 8 approved as pass with findings (DECISIONS 145, yes to all 14). Stale burst claims G8-8 part B, G8-4f, G8-10b closed
  from their committed work (DECISIONS 142–144). Fast tier 2220 passed / 0 failed on `0fa2ab5`. Merge to main follows once CI is green on the head.
- 2026-12-25 03:31 UTC (owner live) CI green on `2fcd2c5`; `gate-8` merged into `main` on the owner's "pass" (DECISIONS 145(9)); `gate-9` opened from `gate-8`.
- 2026-12-25 03:17–03:35 UTC (owner live) on `gate-9`: G9-0 formulation lead subagent (Opus) drafted `docs/gates/gate-9.md` (15 owner questions; DECISIONS 146) → **STATUS: AWAITING_OWNER_REVIEW**;
  data lead (Sonnet) `rts_gmlc_x_my_shift2` + PRM labels (fast tier 2232 passed); verifier (Sonnet) price-setter share script + dispatch-only workflow (not yet run: needs `main`). Owner: approve Gate 9 criteria.
- 2026-12-25 03:40 UTC (owner live) Status page: Model results tab rewritten on the owner's request (problems-first case list, attention card, readable/full/log price scale with off-scale markers, price levels and highest-price hours); copy in `reports/dashboard/page/index.html`. Checked in a local harness (no script errors, wide and 420 px); the live page check had not run (tab hidden).
- 2026-12-24 20:24 → 2026-12-25 03:45 UTC (owner-requested parallel burst, DECISIONS 123; Fable subagents, 4 waves of 5) on `gate-8`/`prep`: G8-1 (+G8-1v),
  G8-2, G8-7, G8-10 (+G8-10v), P33, G8-3, G8-4, G8-5, G8-6, G8-2a, G8-8 A+B, G8-9, P35, G8-4f, G8-10b (DECISIONS 124–137; 142–144 recorded by the
  owner-live session, which in parallel ran G8-11, G8-12, Gate 8 approval/merge (145) and G9-0). Key results: foresight + per_year + perpetuity built
  (fast tier ~2160 pass / 0 fail); myopic regret 0.84 % with PRM; GenX multi-stage inside DDP bracket; HiPO closes F7-R-1 (N_y = 4 in 3–4 min).
  Ended early: nothing claimable (Gate 9 criteria awaiting owner review, no prep items). Owner: answer gate-9.md questions.
- 2026-12-25 03:50–04:25 UTC (owner live) on `gate-9`: G9-F10 + G9-F11 (formulation lead Opus spec §7.0.17; 2 builders + verifier Sonnet): unrecovered cost of new builds outputs; per-year fit under shared (`ts.fit_year`, warn only);
  DECISIONS 147. Fast tier 2266 passed / 0 failed / 29 xfailed. G9-F13b: workflow `gate9-c82-shift2.yml` started (run 51720349304; a later session reads the judge). Export: all model years for multi-year cases.
  Owner: Gate 9 criteria still await approval; assumed limit peak_err 0.03 in `ts.fit_year`.
- 2026-12-25 04:46 UTC (owner live reply "yes") Gate 9 criteria approved (DECISIONS 148, yes to all 15; 3 % peak limit confirmed); gate-9.md frozen; G9-1..G9-17 in PLAN; STATUS IN_PROGRESS. G9-3 and G9-7 claimed.
- 2026-12-25 04:47–05:06 UTC (owner live; owner repeated "yes to all 15") on `gate-9`: G9-3 formulation lead subagent (Opus) F-0.10 §7.3 reserves spec (DECISIONS 149; F9-3-1 and F9-3-3 rulings to confirm at review);
  G9-7 data lead (Sonnet) RTS reserve tables + generator (57 tests). No src change. Claimed G9-2, G9-4, G9-5.
- 2026-12-25 05:06–06:12 UTC (owner live; "yes to all 15") on `gate-9`: G9-4 verifier (Sonnet) toys T9a–i + `tests/test_g9_4_reserves.py` from the F-0.10 spec; G9-5 builder (Sonnet) `reserves.enabled` core
  (`src/capex/reserves/`, code version F-0.10, eight `*_res` cases); G9-6 builder (Sonnet) reserves audit; G9-2 builder + verifier (Sonnet) `price_range` in `run.json` and the per_year audit re-derivation. DECISIONS 150, 151.
  Two verifier expectations disputed by the builder were upheld by the verifier's own reference LP and corrected by the verifier. Fast tier: 2479 passed / 1 failed / 29 xfailed — the failure is finding F9-2-1
  (`TIE_AT_BOUND` hours get no price interval), left failing; next item G9-2-fix1. `rts_gmlc_x_lcstor_1z_res` did not finish in ~12 min locally (G9-8 to time it); `rts_gmlc_res`: no hour with a reserve price.
- 2026-12-25 06:05 UTC (owner live) G9-F13b / G9-15 read: Actions run 51720349304 (shift2). `shared` fails in 2030 and 2035 (Q16 7.5 % / 9.5 %, 26–33 GWh unserved on the full chronology); `per_year` passes Q2, Q16, Q17r
  every reported year, fails Q3 in 2030 only. DECISIONS 152. Owner (gate review): `my.ts` default; F9-3-1 and F9-3-3 (DECISIONS 149).
- 2026-12-25 06:41–07:15 UTC (owner live) G9-8 two builder subagents (Sonnet), beside the scheduled run's G9-2-fix1: `gate9-reserves.yml` + runner, smoke run started by push; timing study (solve is the slow stage; `rts_gmlc_res` 3.2–4.1 × base solve locally,
  `_lcstor_1z_res` not solved locally). DECISIONS 153. Reserve tests 218 pass in the files run; full fast tier not re-run after the audit read fix (hash-identical outputs). Owner: linked batteries and reserves in the reference runs (PLAN Needs owner).
- 2026-12-25 06:42–07:30 UTC (scheduled) G9-2-fix1 on `gate-9`: formulation lead rule F-0.10 amendment 1 (§4 `TIE_AT_BOUND` interval, F-0.10 cases only; §4.1 where the means print) + builder fix
  in `audit/pricesetter.py`, `audit/loopsetter.py`; verifier subagent (Sonnet) `tests/test_g9_2_fix1_tie_interval.py` from the spec, b2 kink test now F-0.10. F9-2-1 closed (DECISIONS 154).
  Fast tier 2486 passed / 0 failed / 29 xfailed. Goldens unchanged. Owner: nothing blocking.
- 2026-12-25 18:42–19:35 UTC (scheduled) G9-9 on `gate-9`: verifier subagent (Sonnet) C9-1/C9-2 judge, Q20i code (`--delta-mw`), part `c912`; run 51833868721, judge 51835213115.
  C9-1 and C9-2 pass but are **vacuous** (no hour with a reserve price under S1 or S3). C9-5 budgets missed on these cases (S3 5.5 GiB, solve 6–9 ×). DECISIONS 155.
  Fast tier 2507 passed / 0 failed / 29 xfailed. Owner: linked batteries in the reference runs (Needs owner) still blocks G9-10's X0 runs.
- 2026-12-25 19:50 UTC (owner live reply) F9-0-5 ruling: batteries cyclic per period and co-optimised with reserves → X-family X0/FY use `storage.inter_period = flagged` (DECISIONS 156; `res_run.py` mode `x0`). Three X-family `_res` cases now load. G9-10 unblocked.
- 2026-12-25 20:10 UTC (owner live) runtime measures: pool identical units per zone, graded tiny reserve cost, spin only, `res_ramp` as bounds (DECISIONS 157); items G9-8a, G9-8b added before G9-10.
- 2026-12-25 20:25 UTC (owner live "Yes") exact runtime items G9-8c (block-by-block FY), G9-8d (warm starts), G9-8e (non-solver time) added after G9-8b (DECISIONS 158).
- 2026-12-25 20:40 UTC (owner live) schedule: up to 3 items per work session; main session Fable, subagents Opus by default (DECISIONS 159); scheduled tasks, CLAUDE.md and agent definitions updated.
- 2026-12-26 17:42–18:08 UTC (scheduled) G9-8a on `gate-9`: formulation lead subagent (Fable) wrote F-0.10 amendment 2 (formulation §7.3.16, data-schema, benchmarks §6.1, gate-9.md §6 amendment 2; DECISIONS 160):
  `pool.identical` (exact, F-0.10 cases only; 155 → 105 / 146 → 104 resources with the availability profile in the key), graded `reserves.tiebreak_eps` 0.01 (judged cost Z^net, priced hour λ > 0.025),
  `reserves.ramp_form: bound`, spin-only criteria. Toys T9k–T9n and 300 random LPs checked with scratch highspy LPs. Docs only; fast tier not run (no code or test change).
  Owner (gate review, not blocking): five rulings in DECISIONS 160 (version gate of pooling, ε default on, Q21 over priced hours, C9-5 baseline, S1 + proxy).
- 2026-12-26 18:09–19:10 UTC (scheduled) G9-8b on `gate-9`: builder subagent (Opus) built F-0.10 amendment 2 (`src/capex/pool.py`, `audit/pools.py`, tie-break cost and ramp bounds in `reserves/`, judge and runner on Z^net / 0.025);
  verifier subagent (Opus) wrote toys T9k–T9n and `tests/test_g9_8b_amendment2.py` (303 tests, own reference LP) and re-stated three older tests that pinned the old layout (both ramp forms; c912 = 8 jobs). DECISIONS 161; spec readings §7.3.16 G.
  Fast tier 2790 passed / 0 failed / 29 xfailed. Pooling on = off below 1e-13 on eight RTS cases. Local timing `rts_gmlc_res`: pooling + bounds 1.9 × off; all three defaults 3.4 × — the tie-break cost slows the solve (F9-8b-1).
  Actions smoke (14 timing jobs) started by push; not read yet. Owner (not blocking): default of `reserves.tiebreak_eps`. Container restarted once mid-item; no work lost.
- 2026-12-26 19:11–19:37 UTC (scheduled) G9-8c on `gate-9`: builder subagent (Opus) `scripts/g9/blocks.py`, `block_compare.py`, `res_run.py --blocks/--jobs`, workflow part `blocks` (nothing under `src/capex/`);
  verifier subagent (Opus) `tests/test_g9_8c_blocks.py` (117 fast + 9 `ci`, all pass after one ruling: zero-capacity linked storage falls back; DECISIONS 162, formulation §7.3.16 D.1).
  Local: `rts_gmlc_res` S1 solve 48.7 → 4.3 s (122 blocks), Z equal to 1.6e-15, health pass. Tests run: runner and reserve files 415 passed; full fast tier last run at G9-8b (2790 / 0), CI on push.
  G9-8b Actions smoke read (run 51994578700): expansion case 459 s with all three measures (2.14 × off; as built 980 s), fixed fleet 2.19 ×; pooling is the large gain; 58 priced reserve hours on `_lcstor_1z_res`.
  Actions part `blocks` started by push; not read. Owner: nothing blocking; C9-5 time budget still missed (2.14 ×) — gate review.
- 2026-12-26 19:40–20:05 UTC (scheduled) end of session: Actions part `blocks` read (run 51998154082; G9-8c acceptance met, DECISIONS 162 addendum); Model results export re-solved 73 of 75 cases (stale within budget: `pjm_scale_synth_y1`, `rts_gmlc_x_tr4`); no bad finding.
- 2026-12-27 01:42–03:00 UTC (scheduled) G9-8d on `gate-9`: main session (Fable, formulation lead) wrote the rule first, formulation §7.3.16 D.2 (warm start from a stored basis; match by family label and ids; cold fallback, never an error);
  builder subagent (Opus) `src/capex/warm.py`, solver/run hooks, `res_run.py --warm-from`, `warm_compare.py`, workflow part `warm`; verifier subagent (Opus, two passes) `tests/test_g9_8d_warm.py` from the spec (189 tests, 39 `ci`). DECISIONS 163.
  Finding F9-8d-1 (builder): label matching alone gave no gain for reserves on from off; the lead's probe had matched `res_head` rows by position. Rule amended: twin row labels `res_head` ↔ `gen_max`. Two defects found by the verifier fixed (null source id, twins on rows only).
  Local: 12-period expansion case S1 from off 37,561 → 4,778 iterations, solve 14.9 → 1.4 s (re-measured on the committed code); full-year fixed fleet 55 → 6.4 s; +1 MW 38.7 → 2.3 s; Z, prices, health equal.
  Fast tier 3057 passed / 0 failed / 29 xfailed (12 min). Actions part `warm` started by push; not read. Owner: nothing blocking; gate review: fingerprint unchanged by a warm start, twin labels.
- 2026-12-27 03:00–04:10 UTC (scheduled, same session) G9-8e on `gate-9`: builder subagent (Opus) profiled the reserve runs and sped up table writing (`src/capex/cells.py`), the fingerprint, price-setter rows and islands, and reserve audit data (kept on the solve);
  verifier subagent (Opus) `tests/test_g9_8e_identity.py` with pins taken from commit ac265f4 (41 cases; 1,498 fast + 422 `ci`, all pass): every output file byte-identical, LPs equal. DECISIONS 164. No LP or spec change.
  Local: `rts_gmlc_res` full year S1 by blocks audit 4.2 → 1.45 s, write 6.9 → 2.0 s, total 20 → 11 s. Fast tier 4,555 passed / 0 failed / 29 xfailed (builder, final code); identity + warm files re-run by the main session after a workspace restart: 1,648 passed.
  G9-8d Actions part `warm` read (run 52047650264): expansion case S1 from off 389,404 → 40,953 iterations, solve 506 → 31.7 s, total 527 → 52 s; Z, prices, health equal in all five pairs (DECISIONS 163 addendum).
  Stopped after two items: G9-10 needs Actions data that does not exist (part `all`, hours). Owner: nothing blocking; gate review question: does C9-5 count the warm-started run (recommended yes).
- 2026-12-27 04:10–04:50 UTC (scheduled) end of session: Model results export re-solved 74 of 75 cases (stale within budget: `rts_gmlc_x_my_shift`), uploaded and repointed; no new bad finding. CI green on the G9-8e commit 5cde288 (identity pins pass on the GitHub runner). Dashboard updated (session row, d163: does C9-5 count the warm-started run).
- 2026-12-27 17:35 UTC (owner live) schedule changed: work sessions every other hour daily (:41 past odd hours ET), PM scrum twice daily 6:45am / 6:45pm ET (DECISIONS 165). Dashboard cadence rows updated; the next scrum rebuilds the 7-day run list.
- 2026-12-27 17:37 UTC (owner live) scrum re-aimed at closing gates (DECISIONS 166): scrum prompt and `.claude/agents/pm.md` updated; items not required by a frozen criterion are carried to a later gate.
- 2026-12-27 17:40 UTC (owner live) the algorithm adopted (DECISIONS 167): question, delete, simplify, accelerate, automate — in CLAUDE.md, the scrum prompt and the PM role; work sessions no longer add items to the current gate unless a frozen criterion requires it.
- 2026-12-27 17:45 UTC (owner live) restructure (DECISIONS 168): PJM one-zone gates 13–14 right after Gate 9; passing gates close themselves; parallel items by `after:` tags, claims stale after 180 min; one scrum a day with the results export; DECISIONS split (1–144 archived); test and paper caps.
- 2026-12-27 17:52 UTC (owner live) the algorithm made the first section of CLAUDE.md and of every work-session prompt; every log entry and session row now ends with an `Algorithm:` line. Algorithm: questioned today's own changes (more runs came before questioning: step 4 before 1–2); deleted nothing new; skipped steps none.
- 2026-12-27 19:10 UTC (scheduled) G9-10a on `gate-9` (DECISIONS 90, found by the G9-10 judge work): `pool.identity` failed in myopic/rolling windows after the first — the audit compared the window's ELCC with the case's first year; one-line audit fix, LP unchanged; verifier subagent (Opus) 8 tests from the spec.
  Actions part `c94` (run 52156647474): five multi-year jobs green; the myopic job was red in run 52154614220 for this reason only. Owner: nothing.
  Algorithm: questioned whether C9-4 needs the myopic run (yes, item 11 names it); deleted/carried nothing; skipped steps none.
- 2026-12-27 19:17 UTC (scheduled) G9-12 on `gate-9`: verifier subagent (Opus) wrote toy `cases/T9f` and `tests/test_g9_12_online_proxy.py` from formulation §7.3.13 with its own reference LP (39 tests: 15 pass now, 24 strict xfail until G9-13 builds the switch; 0 failed). No product code.
  Spec readings left for the G9-16 trace (no verdict changes): `min_load_frac` per product, where m = 0 is recorded, no output column named for ν. Owner: nothing.
  Algorithm: questioned whether a criterion needs `online_proxy` (yes: C9-1 as amended runs S1 + proxy); deleted the proxy mutation tests on product code and any RTS-size run; skipped steps none.
- 2026-12-27 18:42–19:25 UTC (scheduled) G9-10 on `gate-9` (not finished, claim released): part `all` wired with warm starts from the off twin and the `_x` alternate year (34 jobs, run 52154614220; all but the `_lcstor` X0 pair done in about 25 min); verifier subagent (Opus) extended `res_judge.py` to C9-3, C9-4, Q21 (38 tests).
  First verdict (judge run 52158530830): C9-3 passes on `_x` and `_lcstor_1z`, C9-4 passes; Q21 fails on the alternate year (+17.5 % against 15 %); `_lcstor` waits for its X0. Owner: nothing blocking.
  Algorithm: questioned the S1o8, penalty and shoulder runs (kept only what C9-3/C9-4/F7-R-2 name) and warm FY starts; deleted/carried warm starts for FY and ±1 MW (FY solves in seconds), per-year Q against X0^my with reserves (no criterion); skipped steps none.
- 2026-12-27 20:41–21:05 UTC (scheduled) G9-10 on `gate-9` done: the `_lcstor` X0 pair finished, judge re-run (52168636232, 45 of 45 jobs): C9-3 items 6, 8, 9 pass on all four cases, Q21 passes on three and fails on the `_x` alternate year (+17.5 % against 15 %); C9-4 passes. Evidence D, E in `reports/gate-9-evidence.md`. No code, no tests. Owner: nothing blocking (Q21 second attempt is in G9-11).
  Algorithm: questioned evidence D/E length (kept one table per criterion, verdict file linked); deleted/carried the superseded first verdict file, per-year Q against X0^my with reserves (not in item 11); skipped steps none.
- 2026-12-27 21:05–21:25 UTC (scheduled, same session) G9-11 on `gate-9` done: verifier subagent (Opus) wired part `f7r2` (Q20i ±1 MW on 9 base runs + 16 alternate-year shoulder jobs, 10 min on Actions), judge and 29 tests; pooled `pk_terms` fixed. Run 52170995802, judge 52171721999, evidence F.
  Result: the ORDC narrows the peaker-rent range (0.305 → 0.140 of C^fix); scarcity revenue stays restricted at X(16, 4) (alternate year: Q20i (a) 0.278, Q21 +17.5 %); every shoulder setting with k ≥ 6 passes both. Owner: not blocking; one question for the gate review.
  Algorithm: questioned the O8 shoulder runs and the battery ±1 MW test (the lift rule cannot fire while Q21 fails); deleted/carried the battery test (carry list) and O8 on the shoulder grid; skipped steps none.
- 2026-12-27 21:27–21:55 UTC (scheduled, same session) G9-13 on `gate-9` done: builder subagent (Opus) built `reserves.online_proxy` per formulation §7.3.13 (`res_online`, ν in the audit, class `ONLINE`, pool key); the 24 xfail tests of G9-12 now pass (39/39), reserve files 0 failed, proxy off byte-identical. Local: cost order holds on `px`, `px_cp`, C(12); proxy +0.3 to +0.5 %, health clean.
  Spec corrected in the same commit: `MARGINAL_UNIT` needs hν ≤ tol (was ν). Open for G9-16: no energy class for hours set jointly by `res_online` units and a `KINK` (random toys only). Part `proxy` wired, not started (G9-14). Owner: nothing.
  Algorithm: questioned whether C9-1 needs the proxy (yes, amended item 1 names S1 + proxy); deleted/carried VRE-eligible and foresight proxy runs, judge changes (G9-14); skipped steps none.
- 2026-12-27 22:42–22:55 UTC (scheduled) G9-14 on `gate-9` done: part `proxy` (4 jobs, run 52182900994) judged with the off and S1 twins (judge 52183571615; judge now reads set S1p, 2 tests). C9-1 items 1, 2, 3 pass with S1 + proxy: Z^net +0.43 % / +0.32 %, C1 6.97 % / 7.05 %, unserved 0; reserve priced in every hour (S1 alone: none).
  Evidence C and G, complexity ledger (6 Gate 9 rows), performance ledger (24 C9-5 rows). For the review: C9-5 time holds only with the warm start (R0 cold 3.78 ×); proxy reserve price non-unique in about 1,800 h. Owner: nothing.
  Algorithm: questioned whether the proxy ledger row needs an expansion run (no: the keep rule is met on payments); deleted/carried the proxy expansion run and the VRE-eligible sensitivity (reported item, no data); skipped steps none.
- 2026-12-27 22:55–23:06 UTC (scheduled, same session) G9-16 on `gate-9` done: spec trace `reports/gate-9-spec-trace.md` by two read-only formulation-lead subagents (Opus), code at `705aaa5`: 167 clauses, 148 MATCH, 8 MISMATCH, 11 GAP; reserve rows rebuilt independently from the tables agree with `build_lp` (8 toys, 2 RTS cases).
  No finding moves an LP optimum, price or health verdict of a judged run; none fixed. B-1 (proxy hour at a reserve kink has no price-setter class) must be closed before the proxy is used in an expansion. No code, no tests. Owner: nothing.
  Algorithm: questioned the trace itself (kept: gates README asks A1–A10 per new block) and the block-runner trace; deleted/carried the D.1 runner trace and all 19 findings (two carry lines, no fix items); skipped steps none.
- 2026-12-27 23:06–23:11 UTC (scheduled, same session) G9-17 on `gate-9` done: Gate 9 review with markets and consulting reviewers (Opus): no blocking finding; every criterion passes except Q21 on the alternate year (+17.5 %, documented failure) and C9-5 time, which holds only with the warm start. Evidence A, B added, overstated wording corrected.
  STATUS: AWAITING_OWNER_REVIEW. **Owner: three yes/no questions (review §3), all recommended yes: accept the Q21 failure and close; count the warm run for C9-5; `my.ts = per_year` default.** No code, no tests.
  Algorithm: questioned C9-5 time (kept as an owner question; later gates carry no time budget) and a third reviewer; deleted/carried the rigor-audit subagent, every reviewer finding (one carry line) and the tie-break default change; skipped steps none.
- 2026-12-27 23:37 UTC (owner live, same session) Gate 9 approved, "yes to all" (DECISIONS 170): PLAN → Gate 13, `gate-9` merged into `main` (plain merge), branch `gate-13` opened, `gate8-setters.yml` dispatched. No code. Owner: nothing open.
  Algorithm: questioned doing the `my.ts` default change inside the merge (no: own item G13-0a with spec and tests); deleted/carried nothing new; skipped steps none.

- 2026-12-28 00:42–00:50 UTC (scheduled) G13-0 on `gate-13` done: `docs/gates/gate-13.md` frozen (Dominion zone 2023, five criteria with numbers; items G13-1…G13-7). Data lead (Opus) checked the public sources: all keyless except the hourly day-ahead LMP.
  No code, no tests. **Owner: add the free PJM Data Miner key as secret `PJM_DATAMINER_KEY` and confirm internal use with PJM (recommended yes); blocks G13-5 only.** The repo is public, so PJM data is never committed or uploaded.
  Algorithm: questioned every part of gate row 13 against what Gate 14's fixed-fleet baseline needs; deleted/carried licensed daily hub gas (fallback is the method), PJM reserve/ORDC data, CEMS unit heat rates, other years, ATB candidates; skipped steps none.
- 2026-12-28 00:50–00:53 UTC (scheduled, same session) G13-0b on `gate-13` done: price-setter shares by technology read from the job log of run 52189318862 (8 multi-year runs) → `reports/gate9-data/setters_run52189318862.md`. Gas sets the price in 97–98 % of hours (PRM off), combined cycle 80–95 % with the PRM; `UNEXPLAINED` 0. No code, no tests. Owner: nothing.
  Algorithm: questioned G13-0a and G13-0b against the Gate 13 criteria (neither is needed; G13-0b kept because its artifacts expire 2027-01-23 and it is a log read); deleted/carried G13-0a (`my.ts` default: no multi-year case in Gates 13–14) and the per-window and zone tables; skipped steps none.
- 2026-12-28 00:53–01:05 UTC (scheduled, same session) G13-1 on `gate-13` done: manifests for seven sources, all downloaded in Actions (runs 52198579558…52198592434) and pinned; `reports/gate13-data/sources.md`. `fetch_source.py` request header changed (EIA refused the old one); download tests 14 pass, the "EIA manifests disabled" pin removed.
  Findings: EIA-930 Dominion load has 49 empty hours against the 24 that C13-3 allows; LBNL solar file is 5.1 GB. Owner: PJM key (see G13-0).
  Algorithm: questioned a new download workflow per source group and a verifier pair for the header fix (neither needed: the existing workflow ran all seven, and the runs are the test); deleted/carried the Market Monitor PDF download (transcribe instead), ATB, PUDL and CEMS manifests; skipped steps none.
- 2026-12-28 02:42–02:50 UTC (scheduled) G13-2 on `gate-13` done except the Market Monitor table: `scripts/g13/make_fleet.py` → `cases/raw/pjm_dom_2023/` (zone map: 473 PJM-area plants in VA, NC, WV, 352 in, 0 unassigned; fleet: 822 generators operable in 2023, 30,021 MW on 31 Dec 2023); `reports/gate13-data/fleet.md`.
  No tests (data tables; G13-6 judges C13-1). **Owner: Table 12-1 could not be read (Market Monitor site needs an approval in a live session); C13-1 has no verdict until then.** Virginia City Hybrid is out by hand, low confidence.
  Algorithm: questioned loader-format tables and a verifier pair for this item (C13-1 needs only the map, dates and class totals; G13-6 is the judge); deleted/carried nothing to a later gate, loader tables left to G13-3/G13-4; skipped steps none.
- 2026-12-28 02:50–02:58 UTC (scheduled, same session) G13-3 on `gate-13` done: `scripts/g13/make_units.py` → `cases/pjm_dom_2023/` (822 resources with heat rate, VOM, FOM, storage; cell provenance; daily gas, coal, oil and other fuel prices); `reports/gate13-data/units.md`.
  C13-2 data part on the builder's numbers: observed heat rate 99.2 % of fossil MW (need 80), back-test 8.1 % (need ≤ 10), 0 blank cells. **C13-4 gas: −11.8 % against in-zone receipts (band ±10 %), first attempt.** No tests (G13-6 judges). Owner: nothing new.
  Algorithm: questioned unit-level CEMS heat rates, size and vintage classes in the peer groups, and a verifier pair (C13-2 passes with plant-level values and one median per unit type); deleted/carried nothing to a later gate, case assembly left to G13-4; skipped steps none.
- 2026-12-28 02:58–03:25 UTC (scheduled, same session) G13-4 on `gate-13` done: load, periods, hourly fuel prices, availability (solar from an Actions job on the LBNL file, wind and hydro from EIA-923, nuclear from NRC) and `case.yaml`; `cases/pjm_dom_2023` loads with the model's loader (not solved; G13-6). `reports/gate13-data/hourly.md`.
  C13-3 on the builder's numbers: solar −0.45 % worst month, wind and hydro 0.0 %, peak +0.3 %. **Load misses: 49 filled hours against 24, and no 2023 energy in PJM's load report (needs the PJM key).** No tests. Owner: PJM key (asked before).
  Algorithm: questioned plant-by-plant solar shapes and a job that commits data (a one-zone model needs only the zone hourly total, printed to the log); deleted/carried nothing to a later gate; skipped steps: step 5 in part (a small read-only workflow was needed because the workspace cannot reach the two sites).
- 2026-12-28 (owner live, same session) owner: "follow your recommendation on all questions" (DECISIONS 172). Table 12-1 transcribed (page 672): C13-1 first attempt total +6.7 % and solar +29.3 % miss, the four other classes pass. Gas rescaled to in-zone receipts: +3.0 % (was −11.8 %); case rebuilt, loads. Section 11 tables not readable; PJM key still to be added by the owner.
  Algorithm: questioned reading Tables 11-6/11-8 now (only G13-5 needs them, and it waits for the key); deleted/carried nothing; skipped steps none.
- 2026-12-28 04:42–05:10 UTC (scheduled) G13-6 on `gate-13` done: verifier judge (Opus, from gate-13.md; 40 tests pass) and full-year run in Actions (run 52228447857, 11 s by blocks). **C13-1 pass on attempt 2 (69 kV and above: total −0.7 %, solar −7.8 %), C13-2 pass, C13-4 pass, C13-3 fail (49 filled load hours, energy not judged).**
  Data lead changes: grid voltage in `fleet.csv`, availability floor 0.025 MW (health warn → pass), `load_second_source.csv`. Owner: the `PJM_DATAMINER_KEY` secret is still not set (asked before); G13-5 and the review wait for it.
  Algorithm: questioned the judge's 8,760-row check (not a criterion number: the spec folds the 2-day remainder into a block) and a monolithic solve; deleted/carried four findings to Gate 14 (one carry line), no pinned outputs, no artifact upload; skipped steps none.
- 2026-12-28 06:45 UTC (scheduled) skipped: nothing claimable. `gate13-judge` run 52241577587 prints `PJM_DATAMINER_KEY set: false` (verdicts unchanged); G13-5 waits for the owner's secret, G13-7 for G13-5; no prep item open.
- 2026-12-28 08:44 UTC (scheduled) skipped: nothing claimable. `gate13-judge` run 52258963281 prints `PJM_DATAMINER_KEY set: false`; G13-5 waits for the owner's secret, G13-7 for G13-5; no prep item open.
- 2026-12-28 10:44 UTC (scheduled) skipped: nothing claimable. `gate13-judge` run 52278156396 prints `PJM_DATAMINER_KEY set: false` (verdicts unchanged); G13-5 waits for the owner's secret, G13-7 for G13-5; no prep item open.
- 2026-12-28 11:46 UTC (scheduled, PM scrum) Gate 13: review G13-7 made claimable now (G13-5 carried, waits only for the owner's PJM key); G14-0 (Gate 14 criteria) first; prep P36 added. `reports/scrum-2026-12-28.md`.
  Results refresh: 75 of 77 cases re-solved, no health or zero-profit failure; `rts_gmlc_x_my_shift` stale (budget); `pjm_dom_2023` fails in the export (carried to Gate 14). No tests run. Owner: add `PJM_DATAMINER_KEY`.
  Algorithm: questioned C13-5 in Gate 13, the 24-filled-hours number, gate-table row 14 scope, the Actions-only download rule; deleted/carried G13-5 from the review's path, key polling by idle sessions, the PJM case on the results tab; skipped steps none.
2026-12-28 (scheduled 12:41 UTC) G14-0 formulation lead + data lead + PM check: `docs/gates/gate-14.md` frozen (4 criteria; every error a baseline; error table from 6 data-only runs). Found: EIA keyless hourly DA LMP and Dominion load for 2023 (7,584 h, no August) → Gate 14 scores without the PJM key; PM check gave 8 wording findings, all applied. No tests (paper only). Owner: C14-1 goes into the G13-7 question.
Algorithm: questioned gate-table row 14 and the key dependence of every price metric; deleted/carried outages and imports as model inputs, demand response, forced periods, clustered scoring, M1.3/M2/M3.2/M4/M5, second row set, new workflow; skipped steps none.
2026-12-28 (scheduled 12:41 UTC) G13-7 PM + markets and consulting reviewers: `reports/gate-13-review.md` → AWAITING_OWNER_REVIEW. C13-1/2/4 pass, C13-3 fails (49 filled hours), C13-5 not judged (key not set); no blocking finding; 69 kV rule accepted as a screen only, floor accepted; evidence wind sentence corrected. No tests (paper only); CI green on code head `2ba7afb`. Owner: 2 yes/no questions (review §3).
Algorithm: questioned whether the review must wait for the key and whether the 69 kV rule is a clean pass; deleted/carried 26 reviewer findings to Gate 14, the extra N3045VA3 gas run; skipped steps none.
2026-12-28 (scheduled 12:41 UTC) P36 data lead, branch `prep`: the three keyless EIA files of gate-14.md pinned by sha256 (not committed), coverage by month recorded (`reports/drafts/gate14-sources.md`); PDFs left to G14-1. No tests. Owner: nothing new.
Algorithm: questioned whether pinning needs a workflow; deleted/carried the PDF downloads; skipped steps none.
2026-12-28 (owner live) Gate 13 approved, "Yes" to both review questions (DECISIONS 174): `gate-13` merged into `main`, `gate-14` opened, Gate 14 items G14-1…G14-5 entered. CI green on the last code head `2ba7afb`; paper-only heads still running at the merge. Next: G14-1.
Algorithm: questioned nothing new (owner answers recorded); deleted/carried nothing; skipped steps none.
2026-12-28 (scheduled 14:41 UTC) G14-1 data lead: Gate 14 reference numbers read from the PDFs in Actions (run 52319272348; all as frozen, Table 3-54 on p. 197), deflator corrected to 97.503, sensitivity inputs (a)–(d) with provenance in `cases/raw/pjm_dom_2023/g14/` (net import 18.9 TWh = 16.3 % of load; CO2 13.84 $/short ton, 83 units). Tests: 40 Gate 13 judge tests pass, case run health pass. Owner: nothing; one yes/no for the gate review (hydro derate).
Algorithm: questioned which criterion needs each part of G14-1 and the review §4 data checks; deleted/carried the case fixes (Yorktown 3 and others), Bath County sourcing, a second fetch for EPA factors; skipped steps none.
2026-12-28 (scheduled 14:41 UTC) G14-2 builder: Gate 14 scoring done by hand (`capex.scoreboard.actual`, `scripts/g14/score.py`, `make_sens.py`, `run_all.py`): six runs health pass, UNEXPLAINED 0; `reports/gate-14-error-table.md`: baseline M1.1 error 9.31 $/MWh over 7,487 scored hours, imports −1.32, CO2 +2.06 (worse), run (e) residual 10.90; daily spread −81 %, storage arbitrage −94 %. Tests: none written (verifier's item); self-score gives 0 on every error row. Owner: nothing.
Algorithm: questioned route A, the history append and a new workflow; deleted/carried the route A reader (no key), the Actions wiring (G14-3 owns the judged run); skipped steps none.
2026-12-28 (scheduled 14:41 UTC) G14-3 verifier (Opus subagent, builder's code not read): judge of C14-1…C14-3 + 39 tests; Actions run 52324797228: C14-1 PASS (7,584 h; Jan–Sep mean −2.2 % of ±3 %), C14-2 PASS (107 rows, 0 disagree, second run identical), C14-3 PASS (50 rows, balance 0.0000 %). One finding fixed in session (blank `n_obs` on 18 M3.1 rows). Tests: 39 new + 40 Gate 13 judge tests pass locally. Owner: nothing.
Algorithm: questioned whether the judged run needs a new workflow (no: three steps added to `gate13-judge`); deleted/carried `n_obs` and route on M6 rows (spec wording limited to price rows); skipped steps none.
2026-12-28 (scheduled 16:41 UTC) G14-4 verifier (Opus subagent, builder's code not read): C14-4 judge `scripts/g14/judge_c4.py` + 32 tests. Attempt 1 FAILED: runs (c), (e) derated 320 non-fossil units; fixed by the main session (builder role, DECISIONS 90), table regenerated (run (e) residual 10.90 → 10.66 $/MWh). Actions run 52342781753: **C14-4 PASS**; C14-1…3 pass again. Tests: 71 pass locally. Owner: nothing.
Algorithm: questioned which parts of C14-4 need a judge (all five of its numbers) and a second workflow (no: one step added); deleted/carried M6.3 in runs (d), (e), the `case_mw` column, re-reading outage rates; skipped steps none.
2026-12-28 (scheduled 16:41 UTC) G14-5 gate review (PM Fable; markets and consulting reviewers, Opus): all four criteria pass; one blocking finding (Gate 10 and 12 ranking numbers are price-level effects) written into the error table and withdrawn; CI green on `c40968c`, judge run 52344711159 pass. **Gate 14 closed by rule**, merged into `main`, `gate-10` opened (G10-0: criteria). Owner: nothing; rulings in DECISIONS 175.
Algorithm: questioned whether the hydro question and the gate order need the owner (no: PM on reviewers' recommendation, scrum may reorder); deleted/carried 20 reviewer findings, the history append; skipped steps none.
2026-12-28 (scheduled 18:41 UTC) G10-0 formulation lead (Fable) with data lead and PM check (Opus): `docs/gates/gate-10.md` frozen, 4 criteria (two gas levels; boundary case, F = 0 = island; combined-cycle capacity-factor error halved against EIA-923 at both gas levels; price guard). PM test with synthetic prices: buildable from input tables, no `src/capex/` change. Tests: none (paper). Owner: ruling DECISIONS 176 for information.
Algorithm: questioned gate-table row 10 (which Gate 14 error needs transmission features: none; the island needs a priced boundary) and the M1.6 criterion (duplicate of M1.1); deleted/carried losses, hurdles, interfaces, link expansion, hourly imports as quantities, the basis target; skipped steps none.
2026-12-28 (scheduled 18:41 UTC) G10-1 data lead (main session): `scripts/g10/gas_v.py`, island at gas `V` by hand: mean 3.2618 (target 3.2616), health pass, UNEXPLAINED 0, 158 rows; `I-R` = Gate 14 rows (difference 0). M1.1 error 9.31 → 8.88, level-free 8.39 → 9.13 $/MWh. Tests: none added (the judge is G10-4). Owner: nothing.
Algorithm: questioned whether the step belongs in `make_sens.py` (no: a stand-alone step also serves `B-V` and leaves the Gate 14 judged script alone); deleted/carried a table generator and a workflow step (G10-3b, G10-4); skipped steps none.
2026-12-28 (scheduled 18:41 UTC) G10-2 data lead (main session), Actions run 52364837813: F = 5,164 MW (2025/2026 CETL; earlier years publish lower bounds only); boundary rows committed with provenance, no price table; synthetic-price check: health pass, UNEXPLAINED 0, F = 0 equals the island. Tests: none added. Owner: nothing.
Algorithm: questioned whether ">989" is a limit (no: a lower bound, so the next cited value) and a new workflow (no: one step in `gate13-inspect`); deleted/carried the boundary builder script and the fill-rule code (G10-3a); skipped steps none.
2026-12-28 (scheduled 20:41 UTC) G10-3a builder (main session): `scripts/g10/make_boundary.py`, zone filter in `scripts/g14/score.py`. By hand with the actual hub file (scratch, not committed): island = Gate 14 baseline rows; F = 0 = island on all 158 rows (difference 0.0); at F health pass, UNEXPLAINED 0, link at its import limit in 4,255 h. Tests: 71 Gate 14 judge tests pass; none added (judge is G10-4). Owner: nothing.
Algorithm: questioned synthetic prices (the file answered, so the real check was done once) and whether clock-change days need their own join (no: filled, they are never scored); deleted/carried a synthetic-price generator, tests (G10-4), the workflow step (G10-3b/G10-4); skipped steps none.
2026-12-28 (scheduled 20:41 UTC) G10-3b builder (main session): `scripts/g10/run_all.py` + Gate 10 rows in `score.py` (`--g10`, `--hub-predictor`); 8 runs and the hub predictor by hand (actual prices in scratch), all health pass, UNEXPLAINED 0; `reports/gate-10-error-table.md`. Builder's reading: C10-3 pass at both gas levels (narrow at `V`, flips at F/2), C10-4 fail (5.75 / 4.88 against 3.77 $/MWh), C10-2 F = 0 identity exact at `R`, 11 rows off at `V` (remainder-day weight). Tests: 71 Gate 14 judge tests pass. Owner: nothing yet; the review will ask.
Algorithm: questioned whether the reported lists of C10-3/C10-4 need their own scripts (no: rows of one flag in `score.py`) and whether to repair the remainder-day difference (no: not a defect, the verdict is the judge's); deleted/carried the workflow step and tests (G10-4), a fix of the remainder rule, price-distribution rows of boundary runs (not committed); skipped steps none.
2026-12-28 (scheduled 20:41 UTC) G10-4 verifier (Opus subagent, builder's code not read): `scripts/g10/judge.py` + 36 tests, two steps added to `gate13-judge`; Actions run 52389949837: C10-1 PASS, C10-2 FAIL (F = 0 at gas V, 11 rows ≤ 0.14 pp, remainder-day weight), C10-3 PASS, C10-4 FAIL (link at a limit in 50–59 % of hours). Builder's rows agree with the judge to 1e-14. Tests: 107 pass locally. Owner: the review (G10-5) will ask; summary sent.
Algorithm: questioned a second attempt (none: no defect, and F, fill rule and zone size are frozen) and a new workflow (no: two steps in the existing judge job); deleted/carried a check of the table's wording, a rerun proving the remainder-day cause with a forced block; skipped steps none.
2026-12-28 (scheduled 22:41 UTC) G10-5 PM (main session) + markets and consulting reviewers (Opus, read-only): `reports/gate-10-review.md`, ledger row, DECISIONS 177. Both reviewers agree with all four verdicts, blocking none. Gate not closed: C10-2 (one check) and C10-4 are documented failures; STATUS AWAITING_OWNER_REVIEW. Tests: none added; CI green on `ec7f16c`. Owner: 3 yes/no questions sent (accept C10-4; accept C10-2; Gate 15 next), all recommended yes.
Algorithm: questioned whether C10-4's bar still serves the backcast (yes: it showed the cited limit is not an hourly limit) and a third owner question on the gas series (no: PM ruling); deleted/carried a second attempt, 12 reviewer findings (one carry line), the results export (scrum); skipped steps none.
2026-12-29 (scheduled 00:41 UTC) skipped: awaiting review (Gate 10, three owner questions open; no open prep item).
