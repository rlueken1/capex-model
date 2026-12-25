# Gate 8 review: foresight modes + per-year periods + perpetuity + GenX multi-stage + Gate 7 carries

Item G8-12, 2026-12-25 UTC (owner-live session). PM (Fable main session) with a markets reviewer and a consulting reviewer (Opus
subagents, read-only) and a verifier rigor audit (Sonnet). Criteria: `docs/gates/gate-8.md` (frozen, DECISIONS 122). Evidence:
[gate-8-evidence.md](gate-8-evidence.md) A–G; trace [gate-8-spec-trace.md](gate-8-spec-trace.md); DECISIONS 123–141. Reviewer
texts are summarized in §4 (ids M8-n markets, K8-n consulting). CI: green through `d2b9c37`; later heads were running at review
time — condition for (9). Open ticks at review time: G8-8 part B, G8-4f and G8-10b are committed by the burst session but not yet
ticked or closed in DECISIONS (G8-10b) — condition for (9).

## 1. Bottom line
- **Proved.** The three blocks implement F-0.9: spec trace 152 clauses, LP exact on every one; 8 output/audit mismatches fixed and
  tested (F-0.9 amendment 2, §7.0.16; DECISIONS 138–140). Defaults (`perfect`, `shared`, `truncate`) reproduce the Gate 7 LP and Z
  (22432140782.58) — A10. Toys T7f, T8b–T8g exact. **C8-1 foresight PASS 8/8** (every window check, UNEXPLAINED = 0 every
  window-year, Z_chain = Z_eval, regret ≥ 0; PF and evaluation LPs 0 failing health rows). **GenX multi-stage**: growth example
  passes fully; plain example passes objective, capacity, energy, bracket and cross-evaluation. Carries F7-R-1 (HiPO: N_y = 4 in
  212–250 s), F7-R-3, F7-R-4 and C7-P met.
- **Not met / open.** (i) **C8-2 depends on which reference decides.** On the three-zone cases (verifier's decomposition
  reference, gap ≤ 6.8e-7) `shared` passes both cases; on the gate's written fallback `_shift_1z` (monolithic IPX and HiPO) **both
  modes fail Q3** (2030 CT 101 / 116 vs 229 MW). `per_year` fails Q3 on `_shift` where `shared` passes. (ii) **GenX plain example**:
  two stage-3 mean-price rows outside 1e-2 (one zone-hour with a non-unique price; our dual interval contains GenX's value) —
  accepted as explained under owner delegation, needs your confirmation. (iii) **F7-R-2 (Q20)** not met, root cause documented;
  restrictions stay. (iv) HiPO vs IPX builds/prices at N_y = 4 on `pjm_scale_synth` not compared (same vertex shown at N_y = 1, 2 and
  on the 5.4 M-row `_shift_1z` LP).
- **What the numbers mean.** Myopic regret is 0.003 % with PRM off and **0.84 % (235 M$ PV) with PRM on — almost all of it one
  input: the assumed 2025→2030 accreditation step** (wind ELCC 0.41→0.34). With ELCC/IRM/pool factor held at 2030 values the regret
  is 9.5 M$ (0.034 %) and the 1,844 MW of 2025 wind disappears (`rts_gmlc_x_my_prm_flatelcc`, local run). It is not a general or
  PJM result. Stranded value of the 2025 vintage is 2.26 % (PRM off) and 5.55 % (PRM on) of its cost, **of which non-unique 1.03 %
  and 5.55 %**: under PRM the whole 690 M$ sits on rows whose rent is not unique, so it is not a bankable loss figure.
- **Recommendation: pass with findings.** Keep all three options, defaults `perfect` / `shared` / `truncate`. `per_year` stays an
  option and does not earn default-on despite meeting the keep rule as written (its whole gain is in the unjudged 2040 tail year;
  on reported years it is worse and fails Q3).

## 2. Pass/fail against the criteria (gate-8.md)
| § | Criterion | Result | Evidence |
|---|---|---|---|
| 2 | A10 / T8c / T8e identities for the three switches | **PASS** (49 ablation tests; staged F-0.9 Z = Gate 7 Z on Actions) | A, B.1, G |
| 2 | Toys T7f, T8b–T8d; checks g1–g3; mutations M30–M32 | **PASS** (134 + 22 + fix tests; fail sides added in G8-11-fix4) | A; trace |
| 3 | Toys T8e, T8f; M33, M34; hourly table = scalar | **PASS** (50 + 60 tests; wrong-fleet mutant caught) | B.1 |
| 4 | T8g, T7c perpetuity closed forms; M35; F-0.8 cases keep F-0.8 coefficients | **PASS** | C |
| 5 C8-1 | chains on `rts_gmlc_x_my`, `_my_prm` × perfect/myopic/rolling 2; `pjm_scale_synth` N_y = 4 timing | **PASS 8/8**; J11 0 failing rows; synthetic myopic 571 s, rolling 2 2898 s (> 30 min, regret off) | A, D; runs 51685381910, 51704985099 |
| 5 C8-2 | one of `shared` / `per_year` passes Q2/Q3/Q16/Q17r vs X0^my on control and shift case | **PASS with `shared` on the three-zone cases (decomposition reference); FAIL on the `_shift_1z` fallback (Q3)** — decision (4) | B.3; run 51711114785 |
| 5 | keep rule for `per_year` (Q16tot cut ≥ 20 %) | met as written (89.7 %), gain only in tail year 2040 — decision (4) | B.6 |
| 5 | `my.eoh` perpetuity vs truncate on `rts_gmlc_x_my` | reported: same total MW in reported years (4855.5), 90.2 MW CC/CT re-split | C |
| 6 | GenX multi-stage: myopic per stage, DDP bracket, cross-evaluation | growth **PASS**; plain: 2 price rows FAIL, explained — decision (5) | E; DECISIONS 134 |
| 7 F7-R-1 | N_y = 4 stress solve ≤ 30 min with all health and C1–C9 | **MET** with `solver: hipo` (212–250 s); IPX 55–71 min | F; `gate8-data/g810b/verdict.md` |
| 7 F7-R-2 | Q20 on storage-heavy and alternate-year cases | **NOT MET (documented)**: `_lcstor` kinked dual; alternate year +20.1 % ≈ 10 MW CT | F; `drafts/g8-q20-diagnosis.md` |
| 7 F7-R-3 | Q19 by candidate storage tech at system level | **MET** | F |
| 7 F7-R-4 | X-family FY/X0 baselines under presolve on | **MET** (`12e5966`, 94 tests) | F |
| 7 C7-P | C7-2 judge N_y = 6, fitted b | **MET** (b 0.9634, health pass) | F |
| 8 | ledger rows `my.foresight`, `my.ts`, `my.eoh`; performance-ledger rows | present | `complexity-ledger.md`, `performance-ledger.md` |
| README | evidence file; health incl. price-setter report; scoreboard no-regression; ablation switch per feature | evidence assembled; scoreboard clean; **price-setter share-by-technology table for the Gate 8 runs not produced** (G.1 names the workflow step) — finding R-1 | G |

## 3. Spec trace and fixes (G8-11, fix1–fix4)
LP exact; findings were outputs and edge handling. Fixed and tested: chain stop threshold (1e-6 MW), chain top-level files, new
health row `my.regret_runs`, storage stranded value netted over power and energy, worst-row ranking, undiscounted regret blank
under perpetuity, `load.csv` validated before the solve, `ts.shoulder_short`. Fast tier 2179 passed / 0 failed after fix1; 55 new
tests since. Left open by choice: per-year scoreboard sample (a feature; Gate 14), `my.ts_year` does not re-derive every feature
block (trace B-2; the seeded wrong-fleet mutant is caught).

## 4. Reviewer findings
**Should close before the merge (text and reporting only; no model change):**
- **M8-1 / K8-2** ELCC step explains the PRM regret — evidence now has the flat-ELCC run; D.3 text should say so. *Done in this review; the committed case is local-run evidence, not an Actions run.*
- **M8-6 / K8-3 / A-10** stranded value quoted with its non-unique share — judge check J12 added (numbers in §1). Consulting reviewer also asks to rename it "unrecovered cost of new builds" and show the net position — decision (10).
- **M8-9 / B-5** under `shared` with a per-year load table, `ts.fit` reads the base load only: reports peak error 0 while 2040 misses the net-load peak by 5.1 % (11,576 vs 12,202 MW), and the shared builds leave 23,171 MWh unserved in 2040 on the full chronology (the LP itself said 1,311) — decision (11).
- **K8-1** Model results tab showed GenX myopic regret 1.48 % / 1.25 % against 8e-6 / 0.48 % in evidence E: different cost basis (GenX annual-cost tables vs the judged DDP basis). Label fixed in the export. The builder flags that the twin cases' cost override drops FOM after year 20 — follows GenX's convention, but worth a look — note for Gate 12.
- **K8-4** small unserved energy with PRM off now shows as information (2,218 MWh in 2035 = 12 hours, 0.003 % of load; CT cost / VOLL ≈ 13 h: normal energy-only equilibrium). **K8-5** `rts_gmlc_x_my` and `_my_prm` added to the tab (12-period variant, 175 s / 104 s).
- **M8-2** PRM inputs mix PJM delivery years (2030+ requirement about 1.5 % low, 176 MW UCAP); label now, correct by Gate 16 — decision (12).

**Carry to a named gate:** M8-3 (`perfect` is a benchmark, not a BRA forecast; RPM studies need all three modes plus an ELCC-path
sensitivity — Gate 16). M8-4 (do not compare κ = 214–225 k$/MW-yr with capped BRA prices before the VRR curve — Gate 16). M8-5
(the chain stops on a UCAP deficit; real auctions cleared short at the cap; fixed vintages cannot retire — priced shortfall and
going-forward costs, Gates 12 and 16). K8-6 (6.5 GW of gas in 2025 on an 11.9 GW peak: no build limits — Gate 12). K8-7 (no
retirements; coal at 96–100 % capacity factor — Gate 12). M8-10 / B.11 (`_shift` moves the net-load peak only in the tail year, so
C8-2 cannot show a reported-year benefit of `per_year`; a case whose peak moves inside the reported years is the fair test — Gate 13
slice or a prep case). M8-12 (F7-R-2 carried, restrictions stay — Gate 9). C-4 (Gate 7 reports quote F-0.8 perpetuity rows that
F8-0-5 supersedes — one-line notes).

**Notes.** M8-7: on the GenX plain example the one non-unique hour moves the ME mean price from 31.40 to 34.21 $/MWh; our solver
returns the low end; report price ranges at kinked peak hours. M8-8: truncation gives late builds an implicit salvage (2040 builds
not reportable); perpetuity freezes 2040 conditions forever (36 % of PV weight vs 14 %). K8-9: capacity prices sit at CT gross
CONE ($492–615/MW-day UCAP), coherent for a vertical requirement. K8-10: zero storage is explainable (no ITC modelled); foresight
with storage is untested on RTS (toy tests only). R-1: price-setter share table for Gate 8 runs missing (rigor audit).

## 5. Decision list (yes/no; recommendation in brackets)
1. Accept the A10 identities and the T8c/T8e identities for the three switches? **[yes]**
2. Accept toys T7f, T8b–T8g as exact? **[yes]**
3. Accept C8-1 (8/8, PF and evaluation LP health clean) as passed? **[yes]**
4. C8-2: (a) accept the verifier's decomposition reference as X0^my for the three-zone cases, so the gate rule passes with
   `shared`, and record the `_shift_1z` Q3 failure (both modes) as a documented finding? **[yes]** (b) Keep `my.ts` default `shared`,
   `per_year` as an option, although the keep rule is met as written? **[yes]** (c) Accept the 9.5–10.3 GiB monolithic X0^my runs as a
   reference-run exception to the 5 GiB budget? **[yes]**
5. Confirm the coordinator ruling that the two GenX plain-example price rows are explained (judge CSV keeps FAIL)? **[yes]**
6. Carries: close F7-R-1 on HiPO (`solver: hipo` on `pjm_scale_synth` only; re-time on real PJM data at Gate 20), close F7-R-3,
   F7-R-4, C7-P; carry F7-R-2 to Gate 9 and keep both DECISIONS 101(3) restrictions (scarcity revenue, storage value/MW)? **[yes]**
7. Defaults: `my.foresight = perfect`, `my.ts = shared`, `my.eoh = truncate`; ledger rows accepted? **[yes]**
8. Accept F-0.9 with amendments 1–2 and DECISIONS 123–141? **[yes]**
9. Merge `gate-8` into `main` and mark Gate 8 DONE once CI is green on the head and the burst session has ticked G8-8, G8-4f and
   G8-10b? **[yes]**
10. Rename "stranded value" to "unrecovered cost of new builds" in outputs and always quote it with its non-unique share (a small
    output change, own item before Gate 9)? **[yes]**
11. Under `shared` with a per-year load table, write `ts_fit` per year (warn only), and require a full-chronology adequacy check of
    the final builds in any client study with a changing load or VRE shape? **[yes; build it as the first Gate 9 prep item]**
12. Label the PRM cases "mixed-vintage ELCC/IRM" now and require one delivery year per row by Gate 16? **[yes]**
13. Add a shift case whose net-load peak moves inside the reported years (the fair test of `per_year`) as a prep item? **[yes]**
14. Add the price-setter share-by-technology table for multi-year runs to the gate workflow output (README requirement missed
    here) before Gate 9's evidence? **[yes]**
