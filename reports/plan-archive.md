# PLAN archive — moved out of PLAN.md on 2026-12-09 (owner, DECISIONS 87); content unchanged

## From PLAN.md lines 57–257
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


## Finished/dropped prep items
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
- [-] P32 (dropped 2026-12-01: gate twin on `gate-5b`) Builder [Sonnet], branch `prep`: draft `.github/workflows/gate5b-expansion.yml` (`workflow_dispatch` only, `contents:
  read`, 60-min jobs, artifacts) for X0/FY/re-sweep per X-family case using today's CLI; certificate/ledger steps left as named
  TODO hooks for G5b-4. Needs P22, P23, P24 done.


## Old "Next" notes (2026-12-04 … 2026-12-06)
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

## Gate 5b "Next" notes (archived 2026-12-11, DECISIONS 93)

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

## Gate 6 "Next" notes (archived 2026-12-23, DECISIONS 101)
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

## Gate 7 "Next" notes (archived 2026-12-24, DECISIONS 120)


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
