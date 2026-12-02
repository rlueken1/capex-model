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
- [~] G5b-4a (claimed 2026-12-02T01:35Z, builder done) Builder [Sonnet] + verifier subagent [Sonnet] (pin edits only), branch `gate-5b`: `build_cert.csv` + C1–C9 audit rows
  (incl. HiGHS dual objective and max infeasibilities), L1 `ModelError`, loader accepts `F-0.6`; `capex.FORMULATION_VERSION` F-0.5 →
  F-0.6 with the verifier updating version pins in the same commit (DECISIONS 81(8)); switch the `T5b_*` and X-family `case.yaml`
  declarations to `F-0.6` so their certificates appear on the tab. Case `cases/T5b_screen` (all runs write it). G5b-3 strict xfails for C1–C9 flip to pass; dashboard export.
- [ ] G5b-4b Builder [Sonnet], branch `gate-5b`: `audit.build_range` (default off, 2 LPs per tech group) → `build_range.csv`;
  off-switch identity on T1–T4, pjm5, C(12). Case `cases/rts_gmlc_x` (non-unique battery builds); dashboard export.
- [ ] G5b-4c Builder [Sonnet], branch `gate-5b`: `solver.*` option passthrough (method/presolve/crossover/threads/parallel),
  ledger writer columns (machine, stage times, iterations, stage RSS), scoreboard `ref_source_id`/`gate` fields (forward note A);
  defaults byte-identical. Case `cases/rts_gmlc_x`; dashboard export.
- [ ] G5b-5 Builder [Sonnet], branch `gate-5b`: `gate5b-expansion.yml` (`workflow_dispatch` only: X0/FY/re-sweep per
  X-family case, scaling + solver matrix) and CI light job (toys + X(12) certificates, ≤ 10 min). Owner copies the workflow to
  `main` and dispatches it → "Needs owner".
- [ ] G5b-6a Verifier [Sonnet], branch `gate-5b`: run §3–§6 (toys, `green_cp`, X(12) of `rts_gmlc_x`/`_hgas`/`_ret`/`_lcstor`):
  certificates, I/P table, xcheck table → `reports/gate-5b-evidence.md` part 1.
- [ ] G5b-6b Verifier [Sonnet], branch `gate-5b` (needs the G5b-5 Actions run): §7 Q2–Q19 per X-family case and n = 8/12/16/24
  vs X0/FY; n\* recommendation; evidence part 2.
- [ ] G5b-6c Verifier [Sonnet], branch `gate-5b`: §8 runtime study (scaling fits b, solver matrix, machine records) + ledger rows;
  §9 health/price-setter/scoreboard rows; evidence complete.
- [ ] G5b-7 Formulation lead [Opus], branch `gate-5b`, no subagents: `reports/gate-5b-spec-trace.md`; findings → G5b-7-fixN
  (builder, then verifier tests), each naming its case.
- [ ] G5b-8 PM + markets reviewer [Opus] (1 subagent), branch `gate-5b`: `reports/gate-5b-review.md` (build plausibility,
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

G5b-3 done 2026-12-01 on `gate-5b` (verifier subagent, Sonnet): `tests/gate5b/` (toys 36, certs 104, invariance 92, rule S 7,
mutations 30) + `tests/xcheck/` (independent highspy LP, no `capex` import; 38). All 7 T5b toys match gate-5b §3 (Z, builds, block
prices, uniqueness); C1–C6, C9 recomputed pass on toys, `green_cp`, X(12) of `rts_gmlc_x`/`_hgas`; rule S exact on `green_cp` X0/X(8,12,16,24);
xcheck Z to 1e-6 on T1–T4, toys, X(12) of `_x/_hgas/_ret/_lcstor`. Strict xfails wait for G5b-4a (`build_cert.csv`, `build.*` rows,
capex-side M18–M22, `build_range.csv`). New `slow` marker: 23 tests skipped unless `CAPEX_RUN_SLOW=1` (~55 min; G5b-5 workflow must set it).
Greenfield cases exempt from the btm RTPV rule. pytest 1289 pass / 2 known pjm5 / 29 skip / 60 xfail. **Finding:** Q17 would fail on
`green_cp` (full-year USE of the X(12) fleet 7,313 MWh vs X0 2,422, limit 3,093) — judged in G5b-6. Note for builder (G5b-4a): C9 needs
a primal duration leg (M22 is invisible to a dual recompute); C2/C3 on fixed-duration storage use the combined xP+dxE column.
Next: **G5b-4a** (builder + verifier pins: build_cert, F-0.6).

P29 done 2026-12-02 on `prep` (9c9d6d8; builder role, main session, no subagents; G5b-3 was claimed): `scripts/perf_probe.py` +
`reports/drafts/perf-baseline-5b.md` — `rts_gmlc_x` X(n), n = 4…48, S2 (default) solve 9.0 / 40.5 / 32.0 / 34.9 / 97 / 150 / 359 s;
b = 1.37 overall, **1.84 for n ≥ 12 (> 1.5 flag)**; LP build ≤ 0.1 s (never > solve); peak RSS ≤ 1.27 GB. Presolve on (S1)
3.05× faster at n = 12, 1.95× at n = 24 (local screen only). **Zonal build split is degenerate**: same objective and tech totals
(n = 12: CC 975 + CT 1,873 MW) but different zones per solver — build ranges (G5b-4b) needed before comparing builds by zone.
Next prep while a gate item is claimed: **P31**, then **P30**. Gate: **G5b-3**.

G5b-2b done 2026-12-01 on `gate-5b` (data lead subagent, Sonnet): 12 X-family case dirs from new `scripts/make_x_family.py`
(deterministic; existing cases byte-identical), all F-0.5. Frozen knobs: `_hgas` gas 7.00 $/MMBtu (first screen passed);
`_lcstor` battery capex **−60%** (−30/−40/−50% built no battery; −60% builds 112 MW 4 h; 6/8/10 h classes not built).
X(12): hgas PV 707 + wind 318 + CC 2,271 + CT 487 MW; ret retires 123_steam_3 + 223_steam_3 (700 MW), replacement 1.00;
green CC 7,922 + CT 2,720 + PV 529; green_cp matches rule S to 1e-15 (breakevens at the case gas 3.887: 1,889.7 h / 13.03 h);
rep2/tr2/tr4/tr8 solve (tr8 675 s); rep4/rep7 load-checked only; **`_nodal` X(12) did not finish in 45 min locally** (size only).
UNEXPLAINED = 0 on every solved case. pytest 1033 pass / 3 fail (2 known pjm5 + new `test_gate5_carry` btm rule on
`_green_cp`, which has no RTPV by design → verifier exempts greenfield in G5b-3) / 6 skip / 31 xfail. Dashboard: 8 new cases.
Next: **G5b-3** (verifier: tests/gate5b + xcheck; also exempt greenfield cases from the btm-rule test).

G5b-2a done 2026-12-01 on `gate-5b` (data lead subagent, Sonnet): 7 toy dirs `cases/T5b_screen`, `T5b_arb(_b)`, `T5b_vres(_b)`,
`T5b_2zone(_b)` (declared F-0.5; generator `scripts/make_t5b_cases.py`, smoke check `scripts/check_t5b_toys.py` 54/54 vs gate-5b §3).
P15 `cases/rts_gmlc_x` + converter + sources row brought from `prep`: X(12) Z_inv 398.07 M$/yr, CC 975 + CT 1,873 MW (= P15);
converter reproduces it; `rts_gmlc*` byte-identical. pytest 1029 pass / 2 known pjm5 Py3.13 fails / 6 skip / 31 xfail.
**Finding:** `T5b_vres` (a) has 30 UNEXPLAINED price-setter zone-hours (storage at power+energy bounds, water-value + ρ^P hours;
no hourly class) → `capex run` exits non-zero; numbers all match. gate-5b §9 needs UNEXPLAINED = 0 on toys → "Needs owner".
Next: **G5b-2b** (data lead: X-family cases).

G5b-1 done 2026-12-01 on `gate-5b` (formulation lead, Opus main session, no subagents; owner live session): **F-0.6** — formulation
§3.1 build certificates C1–C9 (`build_cert.csv`, health family `build`), `audit.build_range`, L1 linearity; §4 solver-option
rule (S2 presolve-off is the real default, gate-5b §8 S1 label read accordingly); §8 hooks 14–15, M18–M22; §10 T5b toys + rule S;
benchmarks G5b row Q16–Q19 + forward note A; data-schema rows (DECISIONS 81). LP unchanged; spec only, no tests run.
Next: **G5b-2a** (data lead: T5b toy cases + P15 `rts_gmlc_x`). Cases declare `F-0.5` (loadable today; no F-0.6 input needed);
G5b-4a switches them to `F-0.6` together with the code version bump, so the loader, CI and dashboard never meet an unknown version.

G5-11 done 2026-12-01 (owner, live session): yes to all 11 Gate 5 decisions (DECISIONS 80); `gate-5` merged into `main`; Gate 5 DONE;
`gate-5b` created from `gate-5` with `docs/gates/gate-5b.md` from `prep`. STATUS: IN_PROGRESS. Next gate item: **G5b-1** (formulation
lead, Opus). While a gate item is claimed, overlapping runs take prep P29, P31, then P30 (P17–P28, P32 dropped as gate twins).

Scrum 2026-12-01 (PM, extra, for the 2-hourly burst to Thu Dec 3 7am ET): Gate 5 work complete, awaiting owner (11 decisions +
G5-11). Gate 5b criteria approved (DECISIONS 79), so G5b-1…G5b-8 are written above (claimable once G5-11 creates `gate-5b`).
16 new prep items **P17–P32** pre-stage Gate 5b on `prep`: claimable now without prerequisites: P17, P18, P19, P22, P23, P24, P29,
P31; the rest unlock as those finish. Next run: **P17** (Opus spec patch) or **P18** (toys). See reports/scrum-2026-12-01.md.

P16 done 2026-12-01 on `prep` (563b335; formulation lead subagent, Opus): DRAFT `docs/gates/gate-5b.md` (264 lines) — cases `rts_gmlc_x` + `_hgas/_ret/_green/_green_cp/_lcstor/_nodal/_rep{k}/_tr{m}`; toys `T5b_screen/_arb/_vres/_2zone` with hand-derived builds (checked by an independent scipy/HiGHS script); certificates C1–C9 recomputed from case CSVs (zero-profit 1e-6/1e-5, duality 1e-7); Q3 non-vacuity guard (≥2 techs, each ≥2% MW), Q16 regret ≤1%, Q17 unserved no worse than X0; perf blocking CI ≤10 min, X(n*) ≤60 s, X0 ≤60 min, mem ≤4 GB; work items G5b-1…8; 19 owner questions (all rec yes). Risk: ~12 VOLL hours in weight-1 forced peak periods drive the CT build. All prep items done. Next: owner (G5-11, live session: merge gate-5, approve gate-5b.md); scheduled runs log 'skipped: nothing claimable'.

P15 done 2026-12-01 on `prep` (data lead subagent, Sonnet; `prep` now has `gate-5` merged in): `cases/rts_gmlc_x` redesigned — flat 2.5 GW data-centre-like load block on top of load x1.15 (peak 11.9 GW) and 21 oil-steam/small-coal units retired (1,701 MW); X7–X9 `assumed`/low. Local X(12): Z_inv $398.1M/yr; built gas CC 975 MW (r1) + gas CT 1,873 MW (r1 755, r3 1,118); no wind/PV/storage at $3.89/MMBtu gas (~30% short of cost); 12 weighted VOLL hours, 3,257 MWh unserved. Record `reports/p15-rts-gmlc-x-redesign.md`. Needs owner: Actions re-dispatch of `gate5-fullyear.yml` (X0/X(n)/FY, ~1 h) on the redesigned case once it lands on `gate-5b`. Dashboard datasets not repointed (P15 rule: the tab tracks the gate branch). Next prep: **P16** (formulation lead, Opus, gate-5b.md draft, uses P15's case).

G5-10 done 2026-12-01 on `gate-5` (PM main session + markets reviewer subagent, Opus): `reports/gate-5-review.md` — 0 FAIL at n* = 12; Q3/Q15 vacuous (`rts_gmlc_x` builds nothing: Gate 5 proves nothing about expansion), Q11/Q12 not judged (storage < 0.1% floor). Markets verdict **yes, conditional, nothing blocking**: Gate 5b re-sweeps n = 8/12/16/24 on the redesigned expansion case; storage judged per resource without the floor before Gate 15; low-tail price error (q05 +$8/MWh on C12) to be judged; forward notes (A)–(E). Performance-ledger Gate 5 rows and README §0 pointer added. **STATUS: AWAITING_OWNER_REVIEW** — 11-item decision list at the end of the review. Next: owner (G5-11, live session); scheduled runs take prep **P15**, then **P16**.

G5-9-fix1 done 2026-12-01 on `gate-5` (builder + verifier subagents, Sonnet): F5-1 `soc_chron.csv`/`link_bounds` use t <= h_j only (8,760 rows on a 365-day year); F5-2 unknown or unmapped `ts.forced.fuel_hub` → DataError; F5-3 must-run watch uses the case `tol_q`. New `cases/T6_365day_ld` (200 MW / 2,400 MWh long-duration storage, `inter_period: all`; 36.4 cycles/yr, link checks pass). Verifier `tests/test_gate5_fix1.py` 7 tests (5 fail on the unfixed code, all pass now). Full pytest 1029 pass / 6 skip / 31 xfail / 2 known pjm5 Py3.13 float fails. Dashboard: 19 cases, existing results unchanged. Next: **G5-10** (PM + markets reviewer, Opus).

G5-9 done 2026-12-01 on `gate-5` (formulation lead, Opus, no subagents): `reports/gate-5-spec-trace.md` — **no blocker**; both Gate 5 blocks pass A1–A10 (closes the deferred evidence row). F-0.5 amendment 1 (7 spec clarifications, DECISIONS 78). 2 should-fix + 1 nit → **G5-9-fix1** (remainder rows in `soc_chron.csv`, unknown `ts.forced.fuel_hub` silently skipped, must-run `tol_q`; case `cases/T6_365day_ld`). Carries: BLACKOUT sample value → Gate 9, NERC holidays → Gate 13. No Gate 5 evidence number changes. Next: **G5-9-fix1**, then **G5-10**.

G5-8c done 2026-12-01 on `gate-5` (builder + verifier subagent, Sonnet): `capex.FORMULATION_VERSION` = F-0.5; verifier updated the 4 fingerprint pins. Full local pytest 1010 pass / 6 skip / 31 xfail; the 2 pjm5 golden-identity tests fail locally before and after the bump (Python 3.13 last-digit float noise in price_setter.csv; CI on 3.12 is the judge). Dashboard: all 18 cases re-solved, results unchanged (cost/price ±0.00%), 0 stale. Next: **G5-9** (formulation lead, Opus spec trace).

Scrum 2026-11-30 (PM): Gate 5 ≈ 82%; no gate work since G5-8b (the Nov 26–29 burst schedule ended; normal cadence resumed). Order:
**G5-8c** (Tue) → **G5-9** (Opus trace) → G5-9-fixN if any → **G5-10** (review, then AWAITING_OWNER_REVIEW). Prep **P15** then **P16**
take later runs. Gate 5b items get written after the owner approves P16. Model results tab fresh (18 cases, 0 stale). See reports/scrum-2026-11-30.md.

G5-8b done 2026-11-30 on `gate-5` (verifier, Sonnet, 1 subagent): T6i passes, strict xfail removed (T6_calendar trend dropped so the n=2 weekend medoid is a Sat-start block; hand share 17/262 = 0.0649); new `tests/test_gate5_wcorr.py` (11 tests, near-constant → corr NaN, never 2.0). pytest 1016 pass / 6 skip / 31 xfail. Next: **G5-8c** (builder + verifier pins, F-0.5 bump), then G5-9.

Scrum 2026-11-29 (PM): Gate 5 ≈ 80%. Order: **G5-8b** (verifier) → **G5-8c** (builder + verifier pins, F-0.5 version bump) → G5-9 (Opus trace) → G5-10 (review, then AWAITING_OWNER_REVIEW). Prep P15 (`rts_gmlc_x` redesign) is claimable now in parallel on `prep`. See reports/scrum-2026-11-29.md.

G5-8a done 2026-11-29 on `gate-5` (builder, Sonnet, 1 subagent): `_wcorr` constant guard is now relative (weighted var <= 1e-18·max|x|², `CONSTANT_REL_VAR`); `ts.n_periods` defaults to 12 under `clustered` (`DEFAULT_N_PERIODS`). C48 re-run: corr_max_abs 0.04017 (was spurious 2.0; verifier independent 0.0402), Q14 passes, ts.fit `corr` warn cleared; C12 unchanged 0.0662. Builder smoke case `{ts.mode: clustered}` (old 'n_periods required' rule) changed to `ts.n_periods: 0`. pytest 1004 pass / 6 skip / 32 xfail. Next: **G5-8b** (verifier, Sonnet), then G5-9.

G5-8 done 2026-11-29 on `gate-5` (verifier, Sonnet, 1 subagent): Actions run 46284648516 all 13 jobs green (X0 20.3 min < 60); artifacts not downloadable from the cloud workspace, so all 20 runs were re-solved locally — objectives match CI to ≤1.2e-9. `reports/gate-5-evidence.md` (HR-S §15, perf §16), 17 ledger rows, `reports/gate-5-data/`, `reports/gate-5-figs/`. Tally 23 PASS / 0 FAIL / 2 not judged (Q11/Q12 below 0.1% floor) / 1 deferred (A1–A10 → G5-9). **Chosen n* = 12** (16 fails Q14 on X16). pytest 1004 pass / 6 skip / 32 xfail; comparison file 43 pass with runs + NSTAR=12. Owner said yes to all six G5-8 questions (DECISIONS 73). Next: **G5-8a** (builder, Sonnet), then G5-8b, G5-9.

## Needs owner
- 2026-12-01 G5b-3 (verifier): (1) Q17 warning — `rts_gmlc_x_green_cp` X(12) fleet has 3× the X0 unserved energy under full-year dispatch (7,313 vs 2,422 MWh; Q17 limit 3,093); formally judged in G5b-6, likely the n* re-sweep. (2) gate-5b §5 I6 ("all w_p × 2") and M21 cannot be written as case data (loader requires Σw = D_y/3); tested in memory instead — accept? rec yes. (3) 23 slow tests (~55 min) run only with `CAPEX_RUN_SLOW=1`, in the G5b-5 dispatch workflow, not blocking CI — accept? rec yes. Non-blocking.
- 2026-12-01 G5b-2b (data lead): (1) `_nodal` (73 bus, dcpf, 423k×487k LP) X(12) did not finish in 45 min on the cloud workspace; gate-5b §8 scales nodal at n ≤ 12 on Actions. Keep it in the Actions scaling study only (no local/dashboard runs)? rec yes. (2) The 12 new case dirs add ~80 MB (rep7 25 MB, nodal 18 MB, rep4 15 MB; mostly copied availability). Keep committed, or generate `_rep`/`_tr`/`_nodal` inside the G5b-5 workflow from `scripts/make_x_family.py`? rec generate in the workflow (G5b-5), keep committed until then. (3) `_lcstor` needed −60% battery capex (not −30%) before any battery builds — per the approved stepping rule; noted for the G5b-8 plausibility review. Non-blocking.
- 2026-12-01 G5b-2a (data lead): `T5b_vres` (storage built at both power and energy bounds) gives 30 UNEXPLAINED price-setter zone-hours (prices 13.70/22.60/32.19 = storage water value + ρ^P), so its run fails health although every gate-5b §3 number matches; gate-5b §9 requires UNEXPLAINED = 0 on toys. Add a price-setter class for storage-water-value hours on build-bound storage (formulation §4/A8 spec change by the formulation lead, code in G5b-4a or a fix item)? rec yes. Non-blocking for G5b-2b/G5b-3.
- (withdrawn 2026-12-01: `gate-5b` opened before any draft existed; gate items are written from the spec) 2026-12-01 scrum (PM): (1) when `gate-5b` exists, may G5b-1…G5b-3 start from the `prep` drafts P17–P32 (copied file by file and
  re-checked inside the gate item) instead of rewriting them? rec yes. Non-blocking: prep work continues either way.
- (answered 2026-12-01, yes to all 19, DECISIONS 79) 2026-12-01 P16: approve `docs/gates/gate-5b.md` criteria (§12).
- (answered 2026-12-01, yes to all 11, DECISIONS 80; G5-11 done) 2026-12-01 G5-10 (PM + markets reviewer, Opus): **Gate 5 review** — `reports/gate-5-review.md`, 11 yes/no decisions (all rec yes): T5/T6, health/mutations, n* = 12 kept with a Gate 5b re-sweep condition, `flagged` default, ledger verdicts, defaults unchanged, carry items (S2b on fallback), forward notes, F-0.5 + amendment 1, sign off knowing Q3/Q15 are vacuous and feed the markets items into P16, then G5-11 merge + create `gate-5b`. Gate 5b criteria not ready (P16 not done).
- (answered 2026-11-30, owner took the rec: do not wait — G5-10 states it plainly; P15 + re-dispatch follow on `prep`; DECISIONS 74(1)) 2026-11-29 scrum (PM): Q3/Q15 pass only because `rts_gmlc_x` builds nothing. Sign off Gate 5 on that (P15 redesign + Actions re-dispatch follow on `prep`), or wait for P15 and a re-run before G5-10? rec: do not wait; G5-10 states it plainly and P15 results join the Gate 6 work. Non-blocking for G5-8b…G5-9.
- (answered 2026-11-29, yes to all six, DECISIONS 73) 2026-11-29 G5-8 (verifier; details reports/gate-5-evidence.md "Needs owner"): (1) adopt n_periods = 12 as default (16 fails Q14 on X16 0.120 > 0.10); ci.yml `GATE5_NSTAR` and workflow `n_star` change 16 → 12? rec yes. (2) `rts_gmlc_x` builds nothing (Z_inv = 0 in X0 and all X(n), so FY16 = X0 exactly): accept Q3/Q15 as vacuous and open a follow-up item to redesign `rts_gmlc_x` so candidates get built? rec yes. (3) keep n* = 12 although Q11/Q12 would fail it without the 0.1% storage-revenue floor (alternative 24)? rec yes. (4) builder item to fix the `_wcorr` constant-series guard in `src/capex/ts/fit.py` (spurious corr 2.0 on C48; n* unaffected)? rec yes. (5) verifier item to replace the T6i fixture (strict xfail kept until then)? rec yes. (6) close HR-S as report only, secant heat-rate rule unchanged (DECISIONS 57)? rec yes. Can be folded into the G5-10 decision list.
- (answered 2026-11-30, yes on 1–12, no on 13; Gate 12a criteria approved, DECISIONS 74(2)) 2026-11-29 P14: approve the Gate 12a criteria draft — branch `prep`, `docs/gates/gate-12a.md` §12, 13 yes/no questions (rec yes on 1–12, no on 13): two-parameter floor g ≥ m·f·A·K (plain Pmin floor overshoots: C1 −9.4%); must-run = nuclear/coal/gas CC; m from PLEXOS commitment share (cross-fit) on RTS, CEMS on PJM; R4-C targets |C1| ≤ 2.0%, coal/gas-CC share gaps ≤ 2.0 pp, mean-price guard, drop C0; spill at 0.01 $/MWh; `mingen.csv` table; proxy on for Gate 14 if it passes. No rush (needed before Gate 14). Prep list is now exhausted.
- (answered 2026-11-29, DONE 11:35 ET in a live session on owner instruction: `gate5-fullyear.yml` copied to `main` (ac05be0) and dispatched with ref `gate-5`, run=all, n_values=4,8,12,16,24,32,48,61, n_star=16 — Actions run 46284648516; G5-8 may start once that run completes and its artifacts exist) 2026-11-29 G5-7 (builder): copy `.github/workflows/gate5-fullyear.yml` from `gate-5` to `main` (inert unless dispatched, `contents: read`; as DECISIONS 59(2)), then dispatch it with ref `gate-5` (run=all). G5-8 needs its R0/R0c/X0/FY/sweep artifacts. X0 wall time is unmeasured; if it exceeds 60 min, gate-5 §2 thermal aggregation applies — yes/no?
- (answered 2026-11-29, yes, DECISIONS 73(5): item G5-8b) 2026-11-28 G5-6 (builder): `test_t6i_calendar_mapping_monthly_means_and_onpeak_mismatch` stays strict xfail — its own vacuity guard needs 0 < on-peak mismatch share < 1, but on `T6_calendar` with n_periods=2 the clusters split exactly weekday vs weekend blocks, so the share is 0.0 (the test's independent reconstruction agrees; scoreboard monthly means match the hand values to 3e-16). Rec: verifier changes the fixture or n (e.g. in G5-8) — yes/no?
- (scheduled as G5-8c by scrum 2026-11-29, per DECISIONS 64(8)) 2026-11-28 G5-5 (builder): `capex.FORMULATION_VERSION` still `F-0.4` although formulation §7.4a.9 says it becomes `F-0.5` with Gate 5 code; `tests/test_g3_fix3.py` (3 asserts) and `tests/test_health_fingerprint.py:217` pin `F-0.4` and the builder may not edit assertions. Rec: verifier updates those pins and the bump lands in G5-6 (fingerprints of all runs change once) — yes/no?
- (answered 2026-11-28, yes to both, DECISIONS 68) 2026-11-28 G5-4 (verifier): (1) **`net_of_btm` rule not implemented** — `net_of_btm=true` with a `solar_rtpv` resource in the same zone loads without `DataError` (spec: gate-5 §8(c), data-schema 2.3, formulation 1.4, DECISIONS 63(14), 64(6)); tests are strict xfail. Rec: builder adds the check in G5-5 (small loader change) — yes/no? (2) a non-boolean `net_of_btm` (e.g. "maybe") is accepted; rule it a `DataError`? rec yes.
- (answered 2026-11-28, yes to all 19, DECISIONS 63) 2026-11-28 P13: approve the Gate 5 criteria draft — branch `prep`, `docs/gates/gate-5.md` revision 2, §12 owner questions 1–19 (all rec yes; new 11–19: weighted PDC as primary price check, block contract §A, golden refresh for F4-3, `net_of_btm` rule, S2b fixture with hook-level fallback, F4-5 now, `gate5-fullyear.yml` dispatch-only, HR-S sizing, must-run watch). On approval: copy it to `gate-5`, PM writes G5-1…G5-10 into PLAN.md.
- (answered 2026-11-28, yes to all 11, DECISIONS 61) 2026-11-28 G4-8: Gate 4 review — 11 yes/no decisions in reports/gate-4-review.md (all rec yes; item 1 conditional on a G4-9 fixed-commitment diagnostic; merge after CI green). Supersedes the open G4-3/G4-4/G4-6a C1/G1 and S2b questions below. Prep list is exhausted, so runs will log "skipped" until you answer or add prep items (rec: P13 formulation lead [Opus] draft docs/gates/gate-5.md).
- (answered 2026-11-28, DECISIONS 59) 2026-11-28 G4-6b: ledger keeps local rows; complexity verdicts tx.dc_links keep (controllable), tx.model dcpf option / transport default — accepted for G4-8.
- (closed by Gate 4 sign-off, DECISIONS 61–62) 2026-11-28 G4-6a (verifier): (1) C1 (7.0–7.1% vs ≤5%) and G1 (coal +8.4 pp, gas CC −10.3 pp vs ≤3 pp) fail as measured on R4-Z/C/N; xfails removed, thresholds unchanged, so **CI on `gate-4` is red on these 6 test ids** until you rule at G4-8 (accept as explained UC/Pmin gap per U0 — 39% of gas-CC energy is committed-at-Pmin above price — or keep as fail). (2) S2b stays strict xfail: ~300 variants give no natural price-setter case-(c) hour; S2c/M13/M16 now pass via a forced interval path. Close Gate 4 on that evidence, or add a hand-built rank-deficient unit test? Details: reports/gate-4-evidence.md.
- (answered 2026-11-28, yes to both, DECISIONS 59: timeouts 120 min; file copied to `main`) 2026-11-28 G4-5 (builder): (1) R4-NF (`rts_gmlc_nodal`, ≈3.7 M cols, dcpf full year) did not finish within the 30-min job limit on Actions (run 46095301368). It is report-only (gate-4.md §8). Raise only the r4nf/r4nf-tests timeouts to 120 min (job limit max 360), or record "did not finish in 30 min" as its ledger row? rec: raise to 120 min. (2) GitHub dispatches `gate4-fullyear.yml` only once the file is on `main`; until then it runs only when the file itself changes on a branch. Copy the file to `main` (inert unless dispatched, `contents: read`) so G4-6b can dispatch it? rec yes (owner action, as DECISIONS 39).
- (closed by Gate 4 sign-off, DECISIONS 61–62) 2026-11-27 G4-4 (builder): (1) spec gap resolved minimally, please confirm: window runs (p063–p067, 5 blocks of w=1) failed the §1.2 weight identity (Σw = D_y/3 = 122); the loader now accepts Σw ≤ D_y/3 when every period is `full_block` with w=1 (formulation §1.2, DECISIONS 58). Alternative: a `case.yaml` window key. (2) verifier-test issues, not code: `test_h1e_transport_dc_row_is_an_ordinary_link` asserts dc_be flow = −50 under transport, but all LMPs are 30 there so the flow is non-unique (the solver returns +50); `test_s2b…`, `test_s2c…`, M13, M16 need an hour in case (c) but the b_s2b fixture solves to case (a) (brighton interior at 341.9 MW, π 10/30; M = {C,E}, no interval LP is called), so their vacuity guards fail; the S2 code path was exercised by forcing `loop.classify` to INTERVAL (rows, ±inf map, loop_interval, `conditional on solved v` detail all behave). Needs a fixture with a degenerate dual vertex (G4-6). (3) formulation S4 names no `duals_raw` label for θ; implemented as label `theta` listed only where nonzero (keeps pjm5 `duals_raw.csv` byte-identical). (4) C1 (7.1%/7.1%/7.0% vs ≤5%) and G1 (coal +8.3 pp, gas CC −10.2 pp) fail as predicted; tests left xfail.
- (closed by Gate 4 sign-off, DECISIONS 61–62) 2026-11-27 G4-3: the verifier's independent zonal LP predicts Gate 4 [P] targets C1 (cost gap 7.1% vs ≤5%) and G1 (coal +8.4 pp, gas CC −10.4 pp vs ≤3 pp) will fail on RTS-GMLC, driven by PLEXOS UC (Pmin must-run) and HR curves. Decide at G4-8: accept as explained UC gap (report, not judge) or keep as fail? No action needed now.
- (answered 2026-11-27, yes to all four incl. DECISIONS 50 C7 rule, DECISIONS 52) 2026-11-27 G3-6 (reports/gate-3-spec-trace.md): (1) strict switch keys — reject a later-gate key even at its default-off value (e.g. `reserves.enabled: false`)? rec yes. (2) OK that every run fingerprint (T1–T4 too) changes once as formulation_version goes F-0.2 → F-0.3? rec yes. (3) carry F3-3, F3-9, F3-12, F3-13 to Gate 4? rec yes. Still open: DECISIONS 50 C7 health-value rule.
- (answered 2026-11-27, yes without the UC row, DECISIONS 47) 2026-11-27 design review: confirm the [P] performance targets (PJM single node 1 year ≤ 2 min; PJM zonal 4 model years ≤ 30 min; with UC on ≤ 60 min)? rec yes.
- (answered 2026-11-30, yes to all O3–O12, DECISIONS 75(3)) 2026-11-27 multi-year design (docs/drafts/multi-year-design.md §6): O3–O12, all rec yes — 5-year model-year steps + 1 tail year, annuities truncated at horizon end (no salvage term); one real system discount rate (±2 pt sensitivity) separate from tech WACC; same rep periods every year in Gate 7 (re-cluster option in Gate 8); no inter-year storage; cost varies by vintage, performance does not; perfect foresight default; Gates 7–8 judged on toys/health/GenX, not scoreboard; add free source `pjm_ltlf` (PJM load forecast); technical life = economic life. Can be answered at the Gate 6 → 7 boundary.
- (answered 2026-11-27, yes, DECISIONS 47) 2026-11-27 Gate 3: approve docs/gates/gate-3.md draft (open: dispatch tolerance 0.01 vs 0.1 MW, rec 0.01; keep P5e load scan, rec yes). Also still open: delete `g2-7b-broken-hash` (neutralized), enable branch protection on `main` requiring `ci`.
- (answered 2026-11-27, yes to all, DECISIONS 42) 2026-11-27 G2-8: Gate 2 review — 9 yes/no decisions in reports/gate-2-review.md (all rec yes; delete `g2-7b-broken-hash` before merging; enable branch protection on `main`).
- (owner to do on GitHub; cloud delete blocked again 2026-11-30) 2026-11-27 G2-7b: please delete throwaway branch `g2-7b-broken-hash` (origin, 6894418; only corrupts the case5.m hash in `data/manifests/pjm5.csv`) — deletion returned HTTP 403 from the cloud workspace. Never merge it. Optional: glance at artifact `data-pjm5-default-45916594450` provenance.json (not readable from here) to close D4 fully.
- (answered 2026-11-26, done: copied to `main` at 9671c02 in a live session on owner instruction) 2026-11-26 G2-7a: fixed `.github/workflows/data-download.yml` is on `gate-2` (fc90b77) but could not be copied to `main` — the unattended run's push to `main` was blocked, and the scheduled prompt forbids working on main (conflicts with DECISIONS 41). Please either copy it yourself (`git checkout origin/gate-2 -- .github/workflows/data-download.yml` on main, commit "copy fixed data-download.yml to main (DECISIONS 41)", push) or amend the scheduled prompt to allow exactly this. G2-7b waits on it. rec: copy it yourself.
- (answered 2026-11-26, yes, DECISIONS 41: the G2-7a run copies the fixed file to `main`) 2026-11-26 G2-7: `.github/workflows/data-download.yml` on `main` (f123ad1) is invalid YAML (line 79, `: ` inside an unquoted `run:`), so GitHub never registered its dispatch trigger and logs a failed run on every push. After G2-7a fixes it on `gate-2`, OK to copy the fixed file onto `main` again (same scope as DECISIONS 39), so G2-7b can run the D3/D5 dispatches? rec yes (owner action, or allow a run to do it).
- (answered 2026-11-26, yes, DECISIONS 39; done: file on `main` at f123ad1) 2026-11-26 G2-3: GitHub dispatches a workflow only if its file is on the default branch; `main` lacks `.github/workflows/data-download.yml`, so G2-7 cannot run the D3/D5 evidence dispatches. OK to copy just that one file (dispatch-only, `contents: read`, inert until dispatched) onto `main` now, then `gh workflow run data-download.yml --ref gate-2 -f source_id=pjm5`? rec yes (owner action, or allow a run to do it).
- (answered 2026-11-26, DECISIONS 37–38: yes to all) P3, P5, P8, P9, P10 items and W7a (owner: merge gate-1 now); Gate 2 criteria approved.
- (answered 2026-11-26, yes) 2026-11-26 P10: EIA mapping draft (docs/drafts/eia-mapping.md §end) has 10 yes/no items, all rec yes — e.g. summer net capacity as k0_mw; PUDL preferred over raw EIA; hand-built PJM TO→zone map; 860 Minimum Load accepted only after CEMS cross-check; run pin_mode=record eia860/eia923 workflows to clear verify list. Also: prep list is exhausted — add prep items or do W7b.
- (answered 2026-11-26, yes) 2026-11-26 P9: storage study outline (docs/drafts/storage-study-outline.md §end) has 6 yes/no items, all rec yes — e.g. headline = perfect-foresight value × haircut; capacity shown collar on and off; extend M8.1 to 2/4/6/8 h; 2 h ELCC assumed (no PJM class). Review at Gate 15.
- (answered 2026-11-26, yes) 2026-11-26 P8: 2026/27–2028/29 BRAs all cleared at the collar cap, so M7.1 (≤$25 or ≤20%) would pass trivially. Use 2024/25 and 2025/26 as the pass/fail M7.1 years and report capped years only vs PJM's uncollared simulation + MW shortfall? rec yes. (Also: model year y ↔ delivery year June y–May y+1; details in docs/drafts/pjm-rpm-notes.md.)
- (answered 2026-11-26, yes) 2026-11-26 P5: `data/common/sources.csv` lacks an `rts_gmlc` row; adding it changes the sha256 pinned in T1–T4 manifests. P5 uses a case-local sources copy. OK to append the row + re-hash T* manifests in one commit (at Gate 4)? rec yes. Also: heat-rate choice (secant incremental, no no-load) wants a DECISIONS entry at Gate 4.
- (answered 2026-11-26, yes) 2026-11-26 P3: MATPOWER's LICENSE excludes case files from BSD-3 (`case5.m` is "distributed with permission"). OK to use it as an internal test system (vendored, cited Li & Bo 2010 + MATPOWER, not in client deliverables) as with RTS-GMLC (DECISIONS 34)? rec yes.
- (answered 2026-11-26, yes) 2026-11-26 W7a: gate-1 is merge-ready. The scheduled-task prompt says runs must never merge to main or mark a gate done, so W7's merge (pre-approved in DECISIONS 33 item 7) was not executed. Either (a) merge `gate-1` → `main` yourself (resolve CLAUDE.md by taking gate-1's version), mark Gate 1 DONE, create `gate-2`; or (b) amend the scheduled prompt to allow it and re-open W7b for a run. rec (a). Details: reports/gate-1-merge-readiness.md.
- (answered 2026-11-26, DECISIONS 34: yes) 2026-11-26 P1: RTS-GMLC has no LICENSE file and no terms in README. OK to use it as an internal test system (vendored subset in repo, cited, not in client deliverables) until terms are confirmed? rec yes.
- (answered 2026-11-26, DECISIONS 33: yes to all) 2026-11-26 W6: Gate 1 review — 9 yes/no decisions in reports/gate-1-review.md (all rec yes; merge after W6 fixes + green CI).
- (answered 2026-11-24) — all Gate 0 review items 1–16; see DECISIONS.md 26–30.
- (answered 2026-11-24) — merge `gate-0` into `main`: yes, done.
- (answered) 2026-11-21 W2: Gate 0 review decision list (12 yes/no items) in reports/gate-0-review.md — for Monday review.
- (answered) 2026-11-22 W3: confirm F-0.2 spec patch (DECISIONS 25, incl. HiGHS presolve=off default)? rec yes.
- (answered) 2026-11-22 W3: gate-1.md expects CAPACITY_RENT for all T1 mid/peak hours, but degenerate hourly duals make some
  hours TIE_AT_BOUND (price = an at-cap unit's MC). Amend gate-1.md so T1 mid/peak accept CAPACITY_RENT *or*
  TIE_AT_BOUND (block averages still exact)? rec yes.
- (answered) 2026-11-22 W3: deflator table is a 2024-only placeholder (index 100, method=assumed) until the data lead loads BEA
  NIPA 1.1.9 — fine for Gate 1 (toys are 2024$)? rec yes.
- (answered) 2026-11-22 scrum: CI red on `gate-1` (`.[dev]` extra missing; pytest not installed). Let the verifier fix the
  install line at the start of W4a so Gate 1 evidence can come from CI? rec yes.
- (answered) — 2026-11-20 owner answered W1's 3 questions; see DECISIONS.md 22–24.
