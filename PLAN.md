# PLAN

STATUS: IN_PROGRESS
CURRENT GATE: 5b (Capacity expansion validation + performance) — criteria approved 2026-12-01 (DECISIONS 79, `docs/gates/gate-5b.md`); branch `gate-5b` (from `gate-5`)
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

## Weekend work items — one per session
- [x] W1 (Fri) Formulation lead [Opus], branch `gate-0`: `docs/formulation.md` only — toy scope with dual interpretations and price-setter logic; dollar-year/real-terms rules and one annualization function (WACC, life); variable/cost scaling plan; Gate 5–10 extensions sketched (rep-period clustering features incl. fuel price, forced extreme periods, inter-period SOC, reserves, transmission, UC, policy, build limits, retirements).
- [x] W2 (Sat) Formulation lead [Sonnet], branch `gate-0`: `docs/data-schema.md` (provenance fields, dollar-year field), `docs/data-sources.md` (complete registry incl. RTS-GMLC, PJM 5-bus, GenX examples, daily hub gas), `docs/benchmarks.md` (DA LMP first; IMM marginal-fuel; literature error targets; futures comparison; test-ladder targets), `docs/client-questions.md` (10–15), `docs/gates/gate-1.md`. Write `reports/gate-0-review.md` ending in a yes/no decision list.
- [x] W3 (Sun) Builder [Sonnet], branch `gate-1` (from `gate-0`; weekend exception: may start before Gate 0 sign-off): toy LP in `src/capex/` + `capex.audit` (balance residuals, duals, binding constraints, objective decomposition, price-setter report, conditioning check, run fingerprint). Then set STATUS: AWAITING_OWNER_REVIEW.

Gate 1 items — start only after owner sign-off on Gate 0 (each one session, branch `gate-1`):
- [x] W4a Verifier [Sonnet]: if decision 16 = yes, fix CI install line first; then `tests/test_known_answers.py`
  (T1–T4 per gate-1.md §2, expected values from closed forms), `tests/test_econ.py`, load-validation tests. Run; CI result.
- [x] W4a-fix Builder [Sonnet]: CI run 18 (numpy 2.5.5 on runner vs 2.5.3 local): `model.py:36 Block.idx` → `np.ravel_multi_index` gets empty *object*-dtype index arrays → `TypeError: only int indices permitted`; 9 tests fail (T1, T3a, T3b, T4 + 5 builder smoke). Cast index arrays to int64; pin/record numpy in fingerprint. Do not edit verifier tests. CI must go green.
- [x] W4b Verifier [Sonnet]: `tests/test_health*.py` — every §3 health check, dual-sign adapter, scaled/unscaled,
  50 seeded random instances vs `scipy linprog(highs)`, fingerprint determinism (2 processes), 6 audit mutations.
- [x] W4b-fix1 Formulation lead [Opus], branch `gate-1`, no subagents, **spec only, no code**: (a) add an SOC-row
  recomputation health check (rebuild `st_soc` residuals from case η^c, η^d, σ; catches M4) to formulation §8.6 and
  gate-1.md §3; (b) confirm §4 STORAGE_DIS residual = π−VOM−v/η_d; (c) data-schema §3: `fuel` optional for VRE
  (zero-fuel when no `mc_override`); (d) T2c: x^E=0 duals are degenerate → gate-1.md §2/§3 test T2c unscaling on
  primal + π only and "rent ≤ cost". One DECISIONS entry (31). Deliverable: spec diff + DECISIONS 31.
- [x] W4b-fix2 Builder [Sonnet], branch `gate-1`: implement W4b-fix1 (a)–(c) in `capex.audit` / loader; builder smoke
  tests only; do not edit verifier tests. Done when the M4 mutation test passes and the STORAGE_DIS and VRE xfails
  XPASS. Expect CI red on strict XPASS until W4b-v (planned, not a failure).
- [x] W4b-v Verifier [Sonnet], branch `gate-1`: from the amended spec only — remove fixed xfail markers; rewrite T2c
  tests to gate-1.md as amended; add a direct test of the new SOC check (positive + negative case). Full pytest +
  CI must be green (0 fail, 0 xfail left without a DECISIONS reference).
- [x] W4c Verifier [Sonnet], branch `gate-1`: full pytest run + CI; `reports/gate-1-evidence.md` (all 8 parts of
  gate-1.md §5) and pass/fail table in `reports/gate-1-review.md`. Failures → spec-or-code decision in DECISIONS, never tolerance edits.
- [x] W5 Formulation lead [Opus], branch `gate-1`: line-by-line code-vs-spec trace (§2–§6), dual conventions,
  price-setter logic; section in gate-1-review.md. Any builder fix found here becomes its own item.
- [x] W5-fix1 Builder [Sonnet], branch `gate-1`: price-setter (`audit/pricesetter.py:record`) — an hour whose first
  matched class fails its price check must get primary_class=UNEXPLAINED and count as UNEXPLAINED in
  `price_setter_summary` (W5 finding F1). Builder smoke tests only; do not edit verifier tests.
- [x] W5-fix1-test Verifier [Sonnet], branch `gate-1`: from the spec, a fixture where the first matched class fails its
  price check; assert primary_class and summary show UNEXPLAINED (F1). Full pytest + CI green.
- [x] W5-spec1 Formulation lead [Opus], branch `gate-1`, spec only: §6.2 wording — infeasibility scaled vs unscaled
  (text vs table) and the "RHS ratio / any finite bound" row; ratify the code's reading; fold in §5.2 "ANN ≥ I/n" only
  holds for PFF ≥ 1 (F2, F6). One DECISIONS entry.
- [x] W6 PM [Sonnet] + markets reviewer [Opus] + consulting reviewer [Opus] (2 subagents), branch `gate-1`: economic
  sense of T1–T4 and audit readability; PM writes the 7-item owner decision list (gate-1.md §6); STATUS: AWAITING_OWNER_REVIEW.

Owner answered decision 8 = yes on 2026-11-26 (DECISIONS 33) — do these in order:
- [x] W6-spec1 Formulation lead [Opus], branch `gate-1`, spec only: §4 CAPACITY_RENT hour attributed to the INVESTMENT_MARGIN
  unit, else the highest-MC at-cap unit, full list in a separate column (M1); data-schema `rents` per-column units (C1); §10 T2a
  typo 60·0.9 (M6). One DECISIONS entry.
- [x] W6-fix1 Builder [Sonnet], branch `gate-1`: implement M1; flag x = 0 candidate rents `non-unique (bound)` (M2);
  assumptions-book header (run_id, fingerprint, base $ year, "toy case, illustrative only") (C2). Builder smoke tests only.
- [x] W6-spec2 Formulation lead [Opus], branch `gate-1`, spec only: resolve the conflict W6-fix1 found — gate-1.md §3 needs
  byte-identical canonical outputs across runs, but data-sources.md/§8.11 put the per-run random `run_id` in `assumptions.md`.
  Rec: canonical outputs = every output file except `run.json` and the `run_id` line of `assumptions.md`. One DECISIONS entry.
  (CI red on 4 fingerprint-determinism tests until W6-fix1-test; planned, not a regression.)
- [x] W6-fix1-test Verifier [Sonnet], branch `gate-1`: tests for M1, M2, C2 from the amended spec; update the byte-identity
  test to canonical outputs per formulation §8.10 (amendment 4, DECISIONS 36); full pytest + CI green.
- [x] W7a PM [Sonnet], branch `gate-1`: confirm W6-spec1/fix1/fix1-test done and CI green on the final gate-1 commit;
  merge-readiness note `reports/gate-1-merge-readiness.md`. Done 2026-11-26: all done, CI run 58 green on 7c7837f, 460 pass
  locally; one trivial CLAUDE.md conflict vs `main` (take gate-1's version). Merge NOT done: the scheduled-run prompt says
  runs never merge to main or mark a gate done, which overrides DECISIONS 33 item 7 for unattended runs.
- [x] W7b OWNER ACTION: merged `gate-1` into `main` 2026-11-26 (owner instruction); Gate 1 DONE; `gate-2` created from `main` with prep P1–P10 merged in
  (or tell runs they may, by changing the scheduled-task prompt). Then the PM scrum plans Gate 2 items.

## Gate 2 work items — branch `gate-2` (criteria: docs/gates/gate-2.md, approved 2026-11-26, DECISIONS 38)
One per session, strictly in order; claim before work (CLAUDE.md).
- [x] G2-1 Builder [Sonnet]: CI criteria C1–C4, C8–C9 — `requirements-ci.txt` (exact pins), `ubuntu-24.04`, version block,
  junit XML + log artifacts, runtime report, pytest-socket (no network in tests). Builder smoke checks only.
- [x] G2-2 Builder [Sonnet]: CI criteria C5–C7 — `xfail_strict`, marker-reason checker script, health-run job over T1–T4 with
  output artifacts, two-job fingerprint comparison with different PYTHONHASHSEED.
- [x] G2-2-fix Verifier [Sonnet]: `tests/draft/test_pjm5bus.py:118` is a strict xfail with no `Gate <n>`/`DECISIONS <n>` in its
  reason and drafts must be skips (C5) → make it a skip citing `Gate 3` (keep the 14,957.28 vs .29 note). CI `test` job is red on
  the C5 marker step until then (planned, not a regression). Run `scripts/check_markers.py` + full pytest; CI green.
- [x] G2-3 Builder [Sonnet]: data-download workflow D1–D8 end to end for `pjm5` (pinned MATPOWER case5.m) using the P4 draft;
  consumer-side verify script. EIA/ATB steps stay declared-but-disabled.
- [x] G2-4 Builder [Sonnet]: carried code findings F3, F4, F5, P1-a (gate-2.md §4). No verifier tests here.
- [x] G2-5 Verifier [Sonnet]: tests from the spec for F3, F4, F5, P1-a and for the C5 checker (a marker without a reason fails).
- [x] G2-6 Formulation lead [Opus]: P1-b decision (keep or exclude `sources.csv` from case manifests) + DECISIONS entry; refresh
  gate-2.md header to "approved".
- [x] G2-7 Verifier [Sonnet]: `reports/gate-2-evidence.md` (§5 parts 1–8). Done 2026-11-26: C1–C9 pass on CI #107; parts 3–4
  (Actions dispatches) blocked by V2-1 — `data-download.yml` is invalid YAML (line 79), so GitHub has no dispatch trigger.
- [x] G2-7a Builder [Sonnet]: fix V2-1 — line 79 of `.github/workflows/data-download.yml` as a block scalar (`run: |`); add a
  `ci.yml` step that parses every `.github/workflows/*.yml` (PyYAML `safe_load`) and fails on error. No verifier tests here.
  Then copy **only** that fixed file onto `main` (commit "copy fixed data-download.yml to main (DECISIONS 41)"; owner-approved
  2026-11-26, DECISIONS 41 — the one exception to "never touch main"; no other file, no merge) and confirm the dispatch API accepts it.
- [x] G2-7b Verifier [Sonnet]: unblocked — fixed data-download.yml copied to `main` 2026-11-26 (9671c02, owner live approval; workflow registered as `data-download`, active). Dispatch `data-download.yml` (ref `gate-2`,
  `source_id=pjm5`) twice (D5 equal hashes) and once from a throwaway branch with a corrupted manifest hash (D3 fails,
  nothing uploaded; delete the branch after); fill gate-2-evidence.md §3–§4 and the D table.
- [x] G2-8 PM [Sonnet] + markets reviewer [Sonnet] (1 subagent): `reports/gate-2-review.md` pass/fail table and owner yes/no
  list; STATUS: AWAITING_OWNER_REVIEW.

## Gate 3 work items — branch `gate-3` (criteria: docs/gates/gate-3.md, approved 2026-11-27, DECISIONS 47)
One per session, strictly in order; claim before work (CLAUDE.md). Default network model stays `transport` (pipe-and-bubble).
- [x] G3-1 Formulation lead [Opus]: W-spec — complete formulation §7.4a (`kvl`, `ref_angle`, PTDF + islands, μ sign under `dcpf`,
  `CONGESTION_LOOP` with α weights and `DEGENERATE` sub-tag), data-schema `links.csv` validation; DECISIONS entry; version → F-0.3. Spec only.
- [x] G3-2 Verifier [Sonnet]: tests from the amended spec only — promote `tests/draft/test_pjm5bus.py` (P5a–P5f, §4 checks, M7–M10;
  14,957.28 → .29 fix in gate-3.md §2) and K2 (case5.m hash = manifest). Expected red until G3-3/G3-4 (strict xfail citing Gate 3).
- [x] G3-3 Builder [Sonnet]: `tx.model=dcpf` angle + PTDF forms, `pjm5` case in `cases/pjm5bus/` with provenance, fixed-fleet run,
  price-setter `CONGESTION_LOOP`, new health checks. Do not edit verifier tests. CI green.
- [x] G3-4 Builder [Sonnet]: carried K1 (print provenance.json + hashes in data-download log) and K3 (bump Actions off Node 20). No verifier tests here.
- [x] G3-3-fix Builder [Sonnet] (verifier if the test is wrong): CI red on `gate-3` since G3-3 (run 141 onward; G3-4 run 45952295488 same): 14 fails `tests/test_pjm5bus.py` transport fingerprint T1–T7 (`solver.version` / packages block vs `tests/golden/gate2`), and run 142 `compare` job shows health.csv/health_report.md differing across seeds for T1/T2b/T2c/T3a/T4. Make CI green without editing verifier tests unless the verifier rules the test wrong.
- [x] G3-3-fix2 Formulation lead [Opus] (spec ruling) + verifier test change in the same item: CI still red after G3-3-fix (run 146, 45958546989: 10 fail / 618 pass, e.g. `test_transport_explicit_key_changes_only_the_tx_model_component[T4]`). Cause seen in the log: canonical `health.csv` differs from `tests/golden/gate2` only in last-ulp float noise (e.g. strong_duality 1.8e-16 vs 0.0, dual_infeasibility 5.3e-15 vs 0.0) — golden made locally (Py 3.13), CI on Py 3.12/other CPU. Passes locally (7/7). §7.4a.9 demands byte identity of canonical outputs across environments, which float noise breaks. Rule on it (e.g. tolerance on health `value` column when env differs, or rounding diagnostic values in canonical output, or golden regenerated in CI) + DECISIONS entry; verifier adjusts the test. CI must go green before G3-5 (found by G3-5 run 2026-11-27, claim released).
- [x] G3-5 Verifier [Sonnet]: `reports/gate-3-evidence.md` (gate-3.md §5), incl. a `pjm5` dispatch for K1/K3 and the performance-ledger row `tx.model`.
- [x] G3-6 Formulation lead [Opus]: code-vs-spec trace of §7.4a and dual/sign conventions; findings become fix items. Done 2026-11-27: `reports/gate-3-spec-trace.md` (15 findings, 0 blockers), F-0.3 amendment 2 + DECISIONS 51.
- [x] G3-6-fix1 Formulation lead [Sonnet] (mechanical doc alignment): align `docs/data-schema.md` with formulation F-0.3 amendment 2 (DECISIONS 51): `switches` row (key not implemented = load error; list `scaling`), `tolerances` row (unknown key = load error), `run.json` `formulation_version` = case's declared version (fingerprint = code's), `price_setter` list-cell order and `island_id` per formulation §4 "List cells". Docs only.
- [x] G3-6-fix2 Builder [Sonnet] (+ verifier subagent for one test line, as G3-3-fix2): `reports/gate-3-spec-trace.md` F3-1/F3-2/F3-8/F3-10 — (1) `capex.FORMULATION_VERSION = "F-0.3"` (verifier edits `tests/test_health_fingerprint.py:217` to F-0.3 in the same item; §7.4a.9 golden identity must stay green); (2) loader: `switches` allowlist `tx.model, tx.dcpf_form, tx.ref_bus, scaling`, any other key, an unknown `tolerances` key or a non-string `tx.ref_bus` → `DataError`; (3) `audit/loopsetter.py`: `VOLL_BLACKOUT` not in 𝓜_i, blackout bound π ≥ VOLL in case (c); (4) `congestion_rent` per island-hour (§7.4a.6). T1–T4 golden and pjm5 outputs unchanged apart from fingerprints.
- [x] G3-6-fix3 Verifier [Sonnet]: tests from formulation F-0.3 amendment 2 (not from the code): loader rejects `tx.dcpf_formm`, `tx.losses: true`, `reserves.enabled: false`, an unknown tolerance key, `tx.ref_bus: 3` with `DataError`; fingerprint `formulation_version` = F-0.3 and `run.json` = case version; `price_setter` list cells (P5a A: `setter_ids` `solitude,brighton`, `setter_zone` `C,E`, `island_id` 1; T4 transport `island_id` 0); `congestion_rent` evaluated per island on the islands fixture; `CONGESTION_LOOP` cases (b) and (c) from the §7.4a.7 formulas (min-norm α sums to 1 and reproduces π; interval incl. ±∞; `DEGENERATE`, `price_lo/hi`, no `price_setter_loop` rows in (c)); a total-blackout bus is never in 𝓜_i.
- [x] G3-6-fix4 Formulation lead [Opus] (spec ruling, small): `tx.ref_bus: []` (empty list) — load error or default reference rule? §7.4a.1 ("zone id, or list of zone ids, ≤ 1 per island") and data-schema rule 11 are silent. Amend §7.4a.1 + data-schema rule 11 + DECISIONS entry. Spec only. Found by G3-6-fix3 (strict xfail `SPEC-GAP: empty tx.ref_bus list` in `tests/test_g3_fix3.py`, written as "must raise DataError"; verifier adjusts it if the ruling is "default"). Done 2026-11-27: ruling = `DataError` (F-0.3 amendment 3, DECISIONS 53); test stays as written.
- [x] G3-6-fix5 Builder [Sonnet] (+ verifier subagent to remove the two G3-6-fix3 strict xfails): (1) §7.4a.2 an isolated node is its own island — pjm5 minus `bc` and `cd` crashes the audit route: `src/capex/audit/network.py:118` `angles_from_injection` `ValueError: cannot reshape array of size 0` on the empty reduced block (`test_isolated_node_is_its_own_island_and_runs`); (2) implement the G3-6-fix4 ruling on empty `tx.ref_bus`. T1–T4 golden and pjm5 outputs unchanged. CI green. Done 2026-11-27.
- [x] G3-7 PM [Sonnet] + markets reviewer [Opus] (1 subagent): `reports/gate-3-review.md` pass/fail table and owner yes/no list;
  STATUS: AWAITING_OWNER_REVIEW.

## Gate 4 work items — branch `gate-4` (criteria: docs/gates/gate-4.md, approved 2026-11-27, DECISIONS 55)
One per session, in order (gate-4.md §10; builder ≠ verifier).
- [x] G4-1 Formulation lead [Opus]: W-spec S1–S5 into formulation.md (F-0.4), data-schema, benchmarks §6; DECISIONS
  entries (S1–S4 and the heat-rate choice).
- [x] G4-2 Data lead [Sonnet]: K4–K6. Converter variants `rts_gmlc_px`, `rts_gmlc_px_cp`, `rts_gmlc_nodal`(`_px`) (73 buses,
  branch x/Cont Rating, DC1 `dc` ±100, load = area series × bus.csv `MW Load` share — check vs PLEXOS participation).
  Sets `audit_profile: standard`; provenance on every new value.
- [x] G4-3 Verifier [Sonnet]: tests §4 (H1–N1, M13–M16) and the §5 comparison harness (F0/C0 route from case CSVs +
  reference tables), from the spec, before the code exists (strict xfail).
- [x] G4-4 Builder [Sonnet]: S1–S4 in `src/capex/`, performance-ledger writer. No judging tests.
- [x] G4-4v Verifier [Sonnet], branch `gate-4`: after G4-4 — remove the strict xfails that now pass (keep C1/G1 as
  they are until G4-6a), align tests with any spec ruling G4-4 needed; check_markers ok; CI green on `gate-4`. If G4-4
  hit a SPEC-GAP it could not settle, a formulation-lead [Opus] ruling item goes in before this one. Tick as done with
  no change if G4-4 already left CI green with no XPASS.
- [x] G4-5 Builder [Sonnet], branch `gate-4`: Actions workflow for R4-F/R4-NF (dispatch only, separate from CI, 30-min
  limit, artifact upload); CI runs the window cases. Proof: one dispatched run green. No judging tests.
- [x] G4-6a Verifier [Sonnet], branch `gate-4`: window runs R4-Z/R4-C/R4-N/R4-NS; §5 metrics F0, C0–C2, G1–G2, L1–L2,
  P1, U0 vs PLEXOS; turn the C1/G1 strict xfails into real outcomes (pass/fail as measured, not loosened); evidence
  file §9 parts for these runs.
- [x] G4-6b Verifier [Sonnet], branch `gate-4`: dispatch the G4-5 job for R4-F/R4-NF; health + performance-ledger rows
  (window ≤ 60 s, full year ≤ 5 min / 4 GB) and complexity-ledger rows `tx.dc_links`, `tx.model` (RTS); finish
  `reports/gate-4-evidence.md`; refresh the dashboard Model results tab (`scripts/export_dashboard.py`).
- [x] G4-7 Formulation lead [Opus], branch `gate-4`: code-vs-spec trace `reports/gate-4-spec-trace.md` (incl. A1–A10
  and closing the 8 G4-3 SPEC-GAPs); findings become fix items. Done 2026-11-28: 10 findings (1 blocker F4-1), DECISIONS 60, F-0.4 amendment 1.
- [x] G4-7-fix1 Builder [Sonnet], branch `gate-4` (F4-1, DECISIONS 60(a)): in `capex/audit/loopsetter.py::_members`, drop
  `TIE_AT_BOUND` setters with |π(bus) − mc| > `loop.TIE_EPS` = 1e-7 from 𝓜_i; no other change. Re-run R4-N, R4-NX, R4-NS health
  (R4-NX `loop_alpha` must pass); pjm5 identity must hold. No judging tests. Done 2026-11-28: `loop.TIE_EPS`; R4-N/NX/NS 31/31 pass (loop_alpha 2.0e-11/9.6e-12/2.3e-12).
- [x] G4-7-fix1b Verifier [Sonnet], branch `gate-4` (F4-1): from formulation §7.4a.7 — pjm5 dcpf fixture with one unit at a bound,
  mc 0.005 above the congested-hour bus price: `loop_alpha` passes and the unit is not in CONGESTION_LOOP `setter_ids`; plus an
  R4-NX window health test (`CAPEX_GATE4_FULL`-gated). Done 2026-11-28: `tests/test_g4_fix1b.py` 7 pass + R4-NX gated pass (31.9 s).
- [x] G4-7-fix2 Verifier [Sonnet], branch `gate-4` (F4-2): `tests/golden/gate3/pjm5bus/{angle,ptdf}/` + `SOURCE.txt` generated from
  `main` f3acf4d; test the §7.4a.9 identity (mask `run_id`/`fingerprint` lines, drop the `loop_interval` row).
- [x] G4-7-fix3 Verifier [Sonnet], branch `gate-4` (F4-4): performance-ledger rows for T1–T4 and pjm5 transport/angle/PTDF with
  previous-gate values from gate-3-evidence §8 (T1–T4: size identity, previous time "n/a"). Done 2026-11-28: 10 rows, `tests/test_g4_ledger_rows.py` 21 pass.
- [x] G4-8 PM [Sonnet] + markets reviewer [Opus] (1 subagent), branch `gate-4`: `reports/gate-4-review.md` with the
  UC/reserve gap narrative (C1, G1, L1, U0) and the §11 decision list; STATUS → AWAITING_OWNER_REVIEW. Also carry from
  G4-7: F4-10 S2b route (candidate fixture / hook-level test / accept strict xfail); F4-3 (provenance_cells.csv → assumptions book)
  and F4-5 (solver-status enum) as Gate 5 items; optional R4-C sizing of the secant heat rate (DECISIONS 57) for G1.

- [x] G4-9 Verifier [Sonnet], branch `gate-4` (DECISIONS 61(1)): fixed-commitment diagnostic — rerun R4-C in the independent
  scipy harness (`tests/g4lib.py`/`tests/rts_compare.py`, no capex import) with PLEXOS commitment fixed (g ∈ [Pmin·u^PX, Pmax·u^PX],
  u^PX from the reference dispatch); report C1 and G1 (coal, gas CC) in `reports/gate-4-evidence.md` §15. No `src/capex/` change.
  If C1 ≲ 2% and coal/gas CC ≤ 3 pp: confirmed. If not: write it under "Needs owner", Gate 4 stays open, skip G4-10.
- [x] G4-10 Verifier [Sonnet], branch `gate-4` (DECISIONS 61(1)): only after G4-9 confirms — the 6 C1/G1 ids → `xfail(strict=True,
  reason="DECISIONS 61: explained UC gap")`, thresholds unchanged; add a non-judging regression pin (C1 7.1 ± 0.5 pp; coal, gas CC
  ± 0.5 pp); check_markers ok; CI green on `gate-4`.
- [x] G4-11 Builder [Sonnet], branch `gate-4` (DECISIONS 61(6)): `gate4-fullyear.yml` — r4nf and r4nf-tests jobs run on
  `workflow_dispatch` only (not on push); R4-F jobs unchanged. Also copy the file to `main` only in the live merge. Proof: CI green.
- [x] G4-12 OWNER ACTION (live session, DECISIONS 61(10)): after G4-9…G4-11 and CI green, merge `gate-4` → `main`, mark Gate 4 DONE,
  create `gate-5` from `gate-4`. Scheduled runs never do this item; on reaching it they set STATUS: AWAITING_OWNER_REVIEW.

## Gate 5 work items — branch `gate-5` (criteria: docs/gates/gate-5.md, approved 2026-11-28, DECISIONS 63)
One item per session, in order; builder ≠ verifier. Details and pass rules: gate-5.md §7, §8, §10.
- [x] G5-1 Formulation lead [Opus], W-spec: gate5 spec draft (§7.1–§7.2, §8) + architecture-spec §A and §C into formulation.md
  as **F-0.5** (edits E1–E5, P11 §D E1–E2; E3 only `pdc.csv`/`daily_spread.csv`); §2.4 heat-rate rule (note a); `net_of_btm` rule
  (note c); benchmarks.md price-series text, M1.3 → info, regression ε, `lmp_components` (note d); F4-8 deviations; one DECISIONS entry.
- [x] G5-2 Builder [Sonnet]: F4-3 provenance cells + assumptions book, golden refresh of `assumptions.md` (T1–T4, pjm5) in the same
  commit with `SOURCE.txt`; F4-5 solver-status enum. No judging tests.
- [x] G5-3 Data lead [Sonnet]: daily-gas fixture, synthetic T6 cases (365-day, forced, calendar), `rts_gmlc_x` with provenance,
  F4-9 converter rule (heat-rate cells byte-identical), `net_of_btm` on every case's `load_meta.csv`.
- [x] G5-4 Verifier [Sonnet]: T5a–g/T6a–i tests, M11–M17, S2b candidate fixture (fallback hook-level test), F4-5 test, note (c)
  loader test, Q1–Q15 harness with independent PDC/W1 code — all strict xfail before the code exists.
- [x] G5-5 Builder [Sonnet]: `capex.ts` (aggregation, forced periods, weights, rescale, fit report, outputs, audit hook 12); `net_of_btm` loader rule + non-bool → `DataError` (DECISIONS 68).
- [x] G5-6 Builder [Sonnet]: `storage.inter_period` rows, duals, link checks (transport and dcpf); `capex.scoreboard` (PDC, monthly,
  daily spreads, must-run watch).
- [x] G5-7 Builder [Sonnet]: `gate5-fullyear.yml` (R0, R0c, X0, FY, sweep; `workflow_dispatch` only, 60-min jobs, artifacts); CI runs
  toys, RS, C(n*), X(n*). Owner copies the file to `main` in a live session (as DECISIONS 59(2)) → "Needs owner".
- [x] G5-8 Verifier [Sonnet] (UNBLOCKED 2026-11-29 11:35 ET: workflow on `main`, dispatched as Actions run 46284648516 — wait until it completes, then download its gate5-* artifacts; was blocked per DECISIONS 72; until then runs take prep P14): run §2, evidence file `reports/gate-5-evidence.md`, ledger rows, chosen n*; HR-S report.
- [x] G5-8a Builder [Sonnet] (DECISIONS 73(1),(4)): fix the `_wcorr` constant-series guard in `src/capex/ts/fit.py` (relative variance
  tolerance, not `va > 0`); `ts.n_periods` code default 12 with `clustered`; re-run C48 locally and record its corrected corr_max_abs in
  `reports/gate-5-evidence.md`. No judging tests.
- [x] G5-8b Verifier [Sonnet], branch `gate-5` (DECISIONS 73(5)): T6i — change the `T6_calendar` fixture or n so the vacuity guard
  0 < on-peak mismatch share < 1 holds, then remove the strict xfail if it passes; add one test from the spec for the `_wcorr` fix
  (near-constant series → corr not reported as 2.0). Tests only, no `src/capex/` edits. Done when pytest + CI green.
- [x] G5-8c Builder [Sonnet] + verifier subagent [Sonnet] (pin edits only), branch `gate-5` (DECISIONS 64(8); open G5-5 note):
  `capex.FORMULATION_VERSION` F-0.4 → F-0.5; the verifier subagent updates the F-0.4 pins in `tests/test_g3_fix3.py` (3 asserts) and
  `tests/test_health_fingerprint.py:217` in the same commit. Every fingerprint changes once; canonical outputs of T1–T4, pjm5 and
  the Gate 4 runs stay byte-identical apart from fingerprints (A10). No new feature, so no new case. `src/capex/` changes, so every
  case goes code-stale: run `scripts/export_dashboard.py` (cheap cases first within its 1500 s budget; heavy RTS cases left stale
  catch up next session), commit `reports/dashboard/`, repoint the datasets. pytest + CI green.
- [x] G5-9 Formulation lead [Opus], branch `gate-5`, no subagents: code-vs-spec trace `reports/gate-5-spec-trace.md` of `capex.ts`,
  `storage.inter_period`, `capex.scoreboard` and the F-0.5 loader rules, incl. A1–A10 per new block (closes the evidence row
  deferred by G5-8). Findings become fix items G5-9-fixN (builder [Sonnet], then verifier [Sonnet] tests), each naming the case
  under `cases/` that shows the fix on the Model results tab; blockers stop G5-10. Spec-only output, no code.
- [x] G5-9-fix1 Builder [Sonnet] + verifier subagent [Sonnet] (tests from `reports/gate-5-spec-trace.md` §2 and the amended
  spec, not from the builder's code), branch `gate-5` (DECISIONS 78): F5-1 `soc_chron.csv` and `storage.link_bounds` for
  t <= h_j only (remainder block stops at h_r); F5-2 DataError for a `ts.forced.fuel_hub` with no `fuel_prices` rows or no
  mapped thermal unit; F5-3 must-run watch uses the case's `tol_q`. Case: new `cases/T6_365day_ld` (`T6_365day` + one
  `long_duration` storage, `storage.inter_period: all`) shows a remainder year with linked storage on the Model results tab.
  Canonical outputs of every existing case unchanged. pytest + CI green; dashboard export.
- [x] G5-10 PM [Sonnet] + markets reviewer [Opus] (1 subagent), branch `gate-5`: `reports/gate-5-review.md` — pass/fail table
  vs gate-5.md §2–§9, price shape and storage plausibility, the vacuous Q3/Q15 (sign-off without P15, DECISIONS 74(1)) and
  not-judged Q11/Q12 stated plainly; decision list per gate-5.md §11, plus: P15 status, and approval of the Gate 5b criteria if
  P16 is done (DECISIONS 76); then STATUS: AWAITING_OWNER_REVIEW. Consulting reviewer not needed (storage revenue < 0.1% floor).
  Needs G5-9 and all G5-9-fixN done (G5-9-fix1).
- [x] G5-11 OWNER ACTION (live session): merge `gate-5` → `main`, mark Gate 5 DONE, create `gate-5b` from `gate-5` (Gate 5b comes before Gate 6, DECISIONS 76), approve the P16 criteria (done 2026-12-01, DECISIONS 79; copy `docs/gates/gate-5b.md` from `prep` to `gate-5b`). Scheduled runs never do this item.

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
- [ ] G5b-7-fix2b Verifier [Sonnet], branch `gate-5b`, no subagents: slow tests (`CAPEX_RUN_SLOW=1`, one case per pytest call) —
  F5b-1b-4 `_ret`, `_lcstor` X(12) in `test_certs.py`; F5b-1b-5 I1, I2, I3, I5, I7, P1, P3, P5 at X(12) of `_x`, `_hgas`, `_lcstor`
  (P5 reported, not judged). Append results to evidence part 1b. No `src/capex/` or case change. Cases: `rts_gmlc_x`, `_hgas`, `_ret`, `_lcstor`.
- [ ] G5b-6c0 Verifier [Haiku], branch `gate-5b`, no subagents (mechanical): move the hand-added tables below the main table of
  `reports/performance-ledger.md` to `reports/performance-ledger-notes.md` (content unchanged, link left in place) so `read_ledger`
  parses the file; prove it with one `capex ledger` round-trip on `cases/T1` that leaves existing rows byte-identical. No `src/capex/` change.
- [ ] G5b-6b Verifier [Sonnet], branch `gate-5b` (needs the G5b-5 Actions run, d100): §7 Q2–Q19 per X-family case and n = 8/12/16/24
  vs X0/FY; n\* recommendation; Q17 `green_cp` warning (d97) judged; evidence part 2. Cases: X-family.
- [ ] G5b-6c Verifier [Sonnet], branch `gate-5b` (needs the same run and 6c0): §8 runtime study (scaling fits b, solver matrix, machine
  records, `build_range` aux-LP times; R-1 optimal-face ranges only if the owner says yes) + ledger rows; §9 health/price-setter/
  scoreboard rows; evidence complete. Cases: `rts_gmlc_x`, `_rep*`, `_tr*`, `_nodal` (Actions only, d95).
- [ ] G5b-8 PM [Sonnet] + markets reviewer [Opus] (1 subagent), branch `gate-5b`: `reports/gate-5b-review.md` (build plausibility,
  decision list §11) → STATUS: AWAITING_OWNER_REVIEW.

## Prep while awaiting owner review (owner-approved 2026-11-25) — branch `prep`, never merged without owner sign-off
Use when STATUS is AWAITING_OWNER_REVIEW, or when the next gate item is already claimed by another run (owner, 2026-11-26). One item per session, in order. Drafts and raw data only:
no changes to `src/capex/`, no gate branch edits except ticking these boxes and the session log.
- [x] P1 Data lead [Sonnet]: fetch RTS-GMLC (github.com/GridMod/RTS-GMLC) into `cases/raw/rts_gmlc/` (or record
  the pinned commit + file list if too large); add registry rows with provenance per docs/data-sources.md. No model code.
- [x] P2 Formulation lead [Opus]: draft `docs/gates/gate-2.md` (CI + data-download workflow) and `docs/gates/gate-3.md`
  (PJM 5-bus: DC power flow per §7.4a, expected LMPs/congestion with sources and tolerances). Marked DRAFT for owner.
- [x] P3 Data lead [Sonnet]: PJM 5-bus case data into `cases/raw/pjm5bus/` from a published source available offline or
  on GitHub (e.g. a MATPOWER/PowerModels case file); provenance; note any source that needs owner download.
- [x] P4 Builder [Sonnet]: draft `.github/workflows/data-download.yml` (EIA-860/923, NREL ATB) as `workflow_dispatch`
  only, not scheduled; caches to artifacts; never commits raw data. Draft for Gate 2 review.
- [x] P5 Data lead [Sonnet]: convert the P1 RTS-GMLC raw data into the model's input schema (docs/data-schema.md) under
  `cases/rts_gmlc/` with provenance; loader smoke check only. Needs P1 done.
- [x] P6 Verifier [Sonnet]: draft `tests/draft/test_pjm5bus.py` from the P2 Gate 3 draft (expected LMPs/congestion),
  marked skip until Gate 3. Needs P2 done.
- [x] P7 Formulation lead [Opus]: detail §7.1 representative-period selection (clustering features incl. daily fuel
  price, forced peak/scarcity/extreme periods, weights, inter-period SOC linking) into a Gate 5 spec draft.
- [x] P8 Markets reviewer [Sonnet]: notes on PJM RPM mechanics for Gate 14 (VRR curve parameters, Net CONE, ELCC
  classes, BRA timing) as `docs/drafts/pjm-rpm-notes.md`, every number cited or marked "verify".
- [x] P9 Consulting reviewer [Sonnet]: outline of the Gate 15 storage value study (`docs/drafts/storage-study-outline.md`):
  client questions, outputs, charts, sanity ranges.
- [x] P10 Data lead [Sonnet]: EIA-860/923 field mapping to data-schema.md (`docs/drafts/eia-mapping.md`), incl. the
  estimation hierarchy for missing heat rates, min gen, ramp, outage rates.
- [x] P11 Formulation lead [Opus], branch `prep`, spec draft only (`docs/drafts/architecture-spec.md`): DECISIONS 44–45 in spec form —
  §0 feature-block contract (switch, vars, labelled rows, audit hooks, price-setter class, ablation identity test); `ra.prm`
  row (ELCC × capacity ≥ peak × (1+IRM), dual = capacity shadow price, price-setter class) for Gate 7; the weighted
  rep-period PDC construction (each modeled hour counts w_p hours) and its mapping to benchmarks.md M1.4/M1.5.
- [x] P12 Formulation lead [Opus], branch `prep`: draft `docs/gates/gate-4.md` (RTS-GMLC fixed-fleet dispatch vs PLEXOS
  reference, first performance-ledger rows). Needs P11 done. Must include (DECISIONS 54(10), gate-3-review §4 a–c): storage
  under `dcpf` (close F3-9/F3-13), RTS-GMLC HVDC link 113–316 (§7.4a excludes DC links mixed with lines), UC/reserve gaps vs
  the PLEXOS reference (compare cost and mix, label LMP gaps as expected); also carried F3-3, F3-12 (DECISIONS 52).


- [x] P13 Formulation lead [Opus], branch `prep`: revise the P7 DRAFT `docs/gates/gate-5.md` on `prep` (with
  `docs/drafts/gate5-rep-periods-spec.md`), folding in the Gate 5 carry list and markets forward notes (a)–(e) from
  `reports/gate-4-review.md` §4–§5 (DECISIONS 61(11)), and the work items to close them; owner questions at the end. Stays DRAFT. Needs P12 done.
- [x] P14 Formulation lead [Opus], branch `prep`: draft `docs/gates/gate-12a.md` (must-run min-gen proxy, DECISIONS 62): the linear rule
  (per-unit floor g ≥ f·Pmax·avail for must-run classes, f from observed/estimated Pmin per data-sources.md), switch `uc.mingen_proxy` default off,
  labelled rows + price-setter class, RTS-GMLC R4-C targets vs the G4-9 fixed-commitment result, ablation identity, how Gate 11 UC replaces it.
  Owner questions at the end. Stays DRAFT. Needs P13 done.
- [x] P15 Data lead [Sonnet], branch `prep` (DECISIONS 73(2), 76): redesign `cases/rts_gmlc_x` (case data only, on `prep`) so the expansion
  case builds candidates (e.g. retire part of the fleet or raise load growth, from cited public sources, with provenance), with a local
  X(12) check that Z_inv > 0 and new MW > 0 in at least two techs; record built MW by tech/zone as the session's top finding. Dashboard:
  the tab tracks the gate branch, so P15 does not repoint datasets; the case reaches the tab when it lands on `gate-5b`. Record the
  Actions re-dispatch of X0/X(n)/FY as "Needs owner". Needs G5-8 done (ticked). Scrum 2026-11-30: moved ahead of P16 so P16 can use it.
- [x] P16 Formulation lead [Opus], branch `prep` (DECISIONS 76): draft `docs/gates/gate-5b.md` — capacity expansion validation +
  performance criteria for the new Gate 5b (scope in the gate table row 5b): cases with expected builds, known-answer expansion toys with
  hand-derived builds, optimality certificates, invariance/perturbation tests, independent build cross-check, X(n)-vs-X0 build error,
  runtime/efficiency study design (what is measured, on which machine, targets), and a §12 owner yes/no list. Builds are
  linear (continuous, no integers; DECISIONS 77): criteria test LP builds only. Draft only; owner approves
  at the Gate 5 → 5b boundary. Takes P15's case design as input if P15 is done, otherwise specifies what P15 must deliver. Names every 5b case under `cases/`.

### Gate 5b pre-staging (scrum 2026-12-01) — branch `prep`; criteria approved (DECISIONS 79), so none pre-empts an owner decision
**Update 2026-12-01 (G5-11 done, `gate-5b` open):** P17–P28 and P32 are dropped — their gate twins (G5b-1…G5b-5) now run first on
`gate-5b`, so runs never claim them. Still claimable while a gate item is claimed: **P29, P31** (no prerequisite), then **P30**
(needs P29 and G5b-2b; use the `gate-5b` cases).
Rules for P17–P32: work from `docs/gates/gate-5b.md` (on `prep`) only; no `src/capex/` edits; values in gate-5b.md are the
spec — a mismatch is a finding (record it, do not change the spec or the code). Case data and tests live on `prep` and reach
the tab when G5b-2/3 land them on `gate-5b` (P15 rule: no dashboard export or repoint from `prep`). Builder ≠ verifier: the
verifier never reads the data lead's build notes, only the spec and case CSVs. Any item may be claimed in any order once its
"Needs" items are ticked.
- [-] P17 (dropped 2026-12-01: gate twin on `gate-5b`) Formulation lead [Opus], branch `prep`: F-0.6 patch draft `docs/drafts/f06-spec-patch.md` — exact text for formulation
  §3 (C1–C9, `build_cert.csv` columns, `audit.build_range`, L1), §10 (T5b toys, rule S), benchmarks.md Q16–Q19, M18–M22; G5b-1
  then only applies it. No case (spec).
- [-] P18 (dropped 2026-12-01: gate twin on `gate-5b`) Data lead [Sonnet], branch `prep`: `cases/T5b_screen`, `cases/T5b_arb`, `cases/T5b_arb_b` from gate-5b §3 (provenance
  method `assumed`, basis "gate-5b §3"); local solve vs the §3 values (Z, builds, block prices) in `reports/drafts/p18-toys.md`.
- [-] P19 (dropped 2026-12-01: gate twin on `gate-5b`) Data lead [Sonnet], branch `prep`: `cases/T5b_vres`, `T5b_vres_b`, `T5b_2zone`, `T5b_2zone_b` (link 60 / 200 MW), same
  check in `reports/drafts/p19-toys.md`.
- [-] P20 (dropped 2026-12-01: gate twin on `gate-5b`) Verifier [Sonnet], branch `prep`: `tests/gate5b/test_toys.py` from gate-5b §3 only — Z, builds, block prices, uniqueness
  for every T5b case; a failing known answer is reported as a model finding, not edited. Needs P18, P19 done.
- [-] P21 (dropped 2026-12-01: gate twin on `gate-5b`) Verifier [Sonnet], branch `prep`: `tests/xcheck/` — independent `highspy` LP (IPM + crossover, asserts no `capex`
  import) from formulation §2/§7.2; passes on T1–T4 and all T5b toys (gate-5b §6). Needs P18, P19 done.
- [-] P22 (dropped 2026-12-01: gate twin on `gate-5b`) Data lead [Sonnet], branch `prep`: `cases/rts_gmlc_x_hgas` and `cases/rts_gmlc_x_lcstor` (4/6/8/10 h candidates) via
  `scripts/convert_rts_gmlc.py`; run the §2 [A]-knob screen (local X(12); step gas +1.00 / capex −10 pp until the guard holds);
  record final knob, builds by tech-zone in `reports/drafts/p22-xfamily.md`.
- [-] P23 (dropped 2026-12-01: gate twin on `gate-5b`) Data lead [Sonnet], branch `prep`: `cases/rts_gmlc_x_ret` (retired coal MW listed), `_green`, `_green_cp` (one zone, CC + CT
  only); local X(12) builds and the `_ret` replacement ratio in `reports/drafts/p23-xfamily.md`.
- [-] P24 (dropped 2026-12-01: gate twin on `gate-5b`) Data lead [Sonnet], branch `prep`: `cases/rts_gmlc_x_nodal` (73 bus, `dcpf`) and generator `scripts/gen_xfamily.py` for
  `_rep{2,4,7}` (500 MW chain links) and `_tr{2,4,8}` cost tranches; generated cases committed; LP sizes listed.
- [-] P25 (dropped 2026-12-01: gate twin on `gate-5b`) Verifier [Sonnet], branch `prep`: `tests/gate5b/test_certs.py` — §4 C2–C6, C9 recomputed from case CSVs + unscaled duals
  with its own annuity function, on all T5b toys; C1/C7 (need HiGHS dual objective) and `build_cert.csv` checks strict xfail
  until G5b-4a. Needs P18, P19 done.
- [-] P26 (dropped 2026-12-01: gate twin on `gate-5b`) Verifier [Sonnet], branch `prep`: rule S (own screening-curve code on the weighted LDC) for `rts_gmlc_x_green_cp` and
  the Q3g non-vacuity guard on every X-family case → `tests/gate5b/test_rule_s.py`. Needs P22, P23 done.
- [-] P27 (dropped 2026-12-01: gate twin on `gate-5b`) Verifier [Sonnet], branch `prep`: §5 invariance/perturbation harness I1–I7, P1–P5 (`tests/gate5b/test_invariance.py`,
  case transforms in the test) on all T5b toys; X(12) runs marked slow. Needs P18, P19 done.
- [-] P28 (dropped 2026-12-01: gate twin on `gate-5b`) Verifier [Sonnet], branch `prep`: §9.5 mutations M18–M22 (strict xfail where the check needs G5b-4a) and L1 linearity
  (empty integrality vector on every case) → `tests/gate5b/test_mutations.py`. Needs P18, P19 done.
- [x] P29 Builder [Sonnet], branch `prep`: performance baseline on this cloud workspace (reported only; judged timings are Actions):
  `scripts/perf_probe.py` (no `src/capex/` edit) on `rts_gmlc_x` X(n), n = 4/8/12/16/24/32/48 — rows/cols/nnz, stage times, peak
  RSS, machine record, and solver options S1–S4 via highspy options if reachable → `reports/drafts/perf-baseline-5b.md`.
- [ ] P30 Builder [Sonnet], branch `prep`: same probe on `_rep{2,4,7}` and `_tr{2,4,8}` (n = 12) and `_nodal` (n ≤ 12); fit
  t = a·nnz^b per dimension; flag b > 1.5 and LP build > solve. Needs P29 and G5b-2b done; uses the `gate-5b` cases.
- [ ] P31 Data lead [Sonnet], branch `prep`: provenance clean-up — cite (WebSearch, free public sources) every "recalled — verify"
  value: P15 X7–X9 knobs, the `_hgas` 2022 Henry Hub mean, GitHub runner sizes; script lists blank/`verify` provenance cells over
  every `cases/*/`; values unchanged (a cited value > 10% off → "Needs owner") → `reports/drafts/provenance-audit-5b.md`.
- [-] P32 (dropped 2026-12-01: gate twin on `gate-5b`) Builder [Sonnet], branch `prep`: draft `.github/workflows/gate5b-expansion.yml` (`workflow_dispatch` only, `contents:
  read`, 60-min jobs, artifacts) for X0/FY/re-sweep per X-family case using today's CLI; certificate/ledger steps left as named
  TODO hooks for G5b-4. Needs P22, P23, P24 done.

## Next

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

**Scrum 2026-12-06 (PM):** G5b-7 done; queue is 7-fix1 → 7-fix2a → 7-fix2b → 6c0, then 6b/6c wait for d100 (workflow still not on
`main`; no `gate5b-expansion` run yet). Results check: only `T5b_vres` not fresh — re-solved, still fails health (30 UNEXPLAINED,
fixed by 7-fix1); every other case unchanged, no upload. CI green on 576859a. Gate ~62%. **Next: G5b-7-fix1.**

G5b-7 done 2026-12-06 (formulation lead, Opus): `reports/gate-5b-spec-trace.md` — no blocker in the F-0.6 certificate/range/L1/solver/
perf/scoreboard code; F-0.6 amendment 1 (DECISIONS 85): storage at a power bound joins TIE_AT_BOUND / CAPACITY_RENT (all 30 `T5b_vres`
UNEXPLAINED hours are a store at P with π = v/η exactly; answers d94's technical part), plus clarifications ratifying DECISIONS 82–84.
`fix_fleet` int TypeError reproduced (pandas 3.0.5). Fix items G5b-7-fix1 (builder) and G5b-7-fix2 (verifier) added. Owner: R-1 (optimal-face
build ranges if 6c needs them) [yes]; d100 still blocks 6b/6c. **Next: G5b-7-fix1.**

G5b-6a2 done 2026-12-06 (verifier Sonnet): evidence part 1b — X(12) of `rts_gmlc_x`/`_hgas`/`_ret`/`_lcstor`: C1–C7, C9 pass on all four,
health no fail (0 UNEXPLAINED), 23/23 slow tests pass, xcheck Z ≤1e-15 rel. For G5b-7: F5b-1b-2 per-zone build split non-unique (tech totals unique);
F5b-1b-4 no cert test params for `_ret`/`_lcstor`; F5b-1b-5 X(12) I/P battery runs only I4/I6/P2/P4; `_lcstor` solve 169 s here (target 60 s, Actions judges). **Next: G5b-7.**

G5b-6a1 done 2026-12-05 (verifier Sonnet): `reports/gate-5b-evidence.md` part 1a — toys 7/7, C1–C9 pass on all 8 cases, I/P pass,
rule S match; only `T5b_vres` health fails (30 UNEXPLAINED hours, d94). For G5b-7: `green_cp` breakeven 1,888.7 h (spec) vs 1,889.74 h (data);
P5 direction miss on `T5b_arb` (50→45 MW at load ×1.1). Workspace needs `pip install highspy pyyaml` + `PYTHONPATH=src`. **Next: G5b-6a2.**

**Scrum 2026-12-04 (PM):** G5b-6a's run died at the usage limit (no commit); split into G5b-6a1/6a2 and moved G5b-7 before
G5b-6b so the gate keeps moving while the owner's Actions dispatch (d100) is pending. Next: G5b-6a1. Prep P30/P31 stay claimable
when a gate item is claimed. Dashboard results: export run this scrum (see `reports/scrum-2026-12-04.md`).

G5b-5 done 2026-12-04 on `gate-5b` (builder subagent Sonnet): `.github/workflows/gate5b-expansion.yml` (`workflow_dispatch` only, `contents: read`;
jobs setup/x0/xn/fy/scaling/solver/collect; inputs `part`, `cases`, `n_values`, `n_star`, `x0_ranges`), driver `scripts/gate5b_run.py`
(fresh process per solve, median of 3, machine block, `<label>.record.json`), CI job `gate5b-light` (T5b toys + X(12) certificates of
`rts_gmlc_x`, `_hgas`, `_ret`; ~2 min locally). actionlint clean. Next: G5b-6a.
**Needs owner:** copy `gate5b-expansion.yml` to `main` and dispatch it on `gate-5b` (`part` input lets you run pieces); full run is >100 jobs,
some hours long — check Actions minutes first (G5b-6b needs the run).
**For G5b-6a/6c/7:** (1) gate-5b §8 calls S1 "presolve on (default)" but the model default is presolve off (formulation §4); the workflow uses
S2 (presolve off) as baseline — spec wording to fix in G5b-7. (2) `_lcstor` X(12) solves in ~215 s locally vs the ≤ 60 s target; not in CI light;
confirm on Actions. (3) `tests/xcheck` X(12) ~6 min per case, kept out of CI light — run in G5b-6a. (4) `scripts/gate5_fullyear.py fix_fleet`
raises TypeError on integer `k0_mw` columns (toys only; X-family floats unaffected).
(5) Not yet in the dispatch workflow: the 23-test slow suite (`CAPEX_RUN_SLOW=1`, open d99) and generating rep/tr/nodal cases in the workflow (open d96) — add when the owner answers.
Carried from G5b-4c: change `threads` only across fresh processes; `reports/performance-ledger.md` hand-added tables break `read_ledger`
(pre-existing) — move them before `capex ledger` writes (G5b-6c); presolve/crossover times parse the HiGHS 1.16 log (null on other versions).
Carried from G5b-4b: **for G5b-6c** time the `build_range` aux LPs (8–15× the main solve at X(12), DECISIONS 83(6)); **for G5b-7**
status string `Optimal` vs spec `optimal`; **for G5b-6a/G5b-7** `T5b_vres` fails health (30 UNEXPLAINED price-setter zone-hours).
