# Gate 5 review: representative periods, inter-period storage, renewables (RTS-GMLC)

Item G5-10, 2026-12-01 UTC. PM (main session) + markets reviewer [Opus, 1 subagent, read-only]. Criteria: `docs/gates/gate-5.md`
(approved, DECISIONS 63, frozen). Evidence: [gate-5-evidence.md](gate-5-evidence.md) (G5-8, addenda G5-8a/8b); trace:
[gate-5-spec-trace.md](gate-5-spec-trace.md) (G5-9, no blocker); fixes G5-8a, G5-8b, G5-8c, G5-9-fix1 (DECISIONS 73, 78);
ledgers: [complexity-ledger.md](complexity-ledger.md), [performance-ledger.md](performance-ledger.md). Consulting reviewer not
convened: storage revenue is below the 0.1% floor (gate-5.md §10).

## 1. Final commit and CI
- Last code/test change on `gate-5`: `e741a42` (G5-9-fix1). CI run [46620755047](https://github.com/rlueken1/capex-model/actions/runs/46620755047)
  **green** (test, health-run ×2, gate5-light C12/X12, compare). Local: 1029 pass / 6 skip / 31 xfail; the 2 pjm5 golden ids fail only
  on Python 3.13 (last-digit float noise; CI on 3.12 passes them). Remaining xfails: Gate 4 UC-gap set (6, DECISIONS 61), S2b (1), the
  Gate 5 Part-2 comparison set (needs the run folders; 43/43 pass with them, evidence §19).
- Full-year workflow: Actions run [46284648516](https://github.com/rlueken1/capex-model/actions/runs/46284648516), all 13 jobs green;
  X0 solve 1,194 s (< 60 min, no thermal aggregation). Artifacts were not downloadable from the cloud workspace, so all 20 runs were
  re-solved locally; objectives match CI to ≤ 1.2e-9 (evidence §1).

## 2. Pass/fail table (gate-5.md §11 items 1–9)
| # | Criterion | Verifier / trace | PM / markets | Note |
|---|---|---|---|---|
| 1 | T5a–g, T6a–i known answers | pass (T6i after G5-8b) | agree | T5 Z rel ≤ 9e-16; T5f +0.52% inside [0, 1%] |
| 2 | Health, UNEXPLAINED = 0, M11–M17 caught | pass on 62 runs; 6/6 mutations caught | agree | `ts.fit` warns all explained (evidence §9) |
| 3 | §4 at n\* = 12 | 23 PASS, 0 FAIL; **Q3, Q15 vacuous**; **Q11, Q12 not judged** | agree, **with the caveats in §3** | n\* = 12 adopted (DECISIONS 73(1)) |
| 4 | `storage.inter_period = flagged` default | ledger row: no RTS metric moves; T5 toys need linking | agree | see §4 item 2 |
| 5 | Complexity ledger verdicts (20 Gate 5 rows) | proposed | agree | fuel feature/rule/rescale not measurable on RTS → Gate 14 |
| 6 | Defaults unchanged (T1–T4, pjm5, Gate 4 results and pin, R0c = R4-F) | pass (R0c = R4-F to the dollar) | agree | sizes identical, time 0.74–1.50× |
| 7 | §7 carry items | F4-3, F4-5, F4-9, HR-S pass; F4-8 accepted deviation; **S2b on its fallback** (hook-level tests pass, strict xfail stays) | agree | as DECISIONS 63(15) allows |
| 8 | §8 forward notes (a)–(e) | (a)(b)(d) spec text (G5-1); (c) loader rule + 6 tests; (e) must-run watch | agree | |
| 9 | F-0.5 + amendment 1 | trace: both blocks pass A1–A10 | agree | DECISIONS 64, 78 |
| — | Scoreboard no-regression | first RTS rows written, `status = baseline` | agree | nothing earlier to regress against |
| — | Performance budgets [P] | C12 8 s, X12 15 s (≤ 60), R0 135 s (≤ 5 min), X0 20.3 min (≤ 60) | agree | Gate 5 rows added to the performance ledger this item |

## 3. Stated plainly (DECISIONS 74(1))
- **Q3 and Q15 pass only because `rts_gmlc_x` builds nothing.** X0 and every X(n) have Z_inv = 0 (peak 9,421 MW vs 14,550 MW installed,
  max LMP $33.8/MWh, no reserves or capacity requirement), so FY = X0 to the dollar. Gate 5 proves **nothing** about expansion:
  not that clustered builds match full-chronology builds, not that the chosen periods suit a built fleet, not zero-profit of interior
  builds, not LDES value on a real case (toys only). That is Gate 5b's job (DECISIONS 76); P15 (redesigned case) and P16 (criteria) are
  **not done yet**, so Gate 5b criteria are not on this list for approval.
- **Q11/Q12 are not judged:** the only RTS storage (50 MW / 150 MWh) earns 0.097% (R0) / 0.050% (X0) of Z^var, under the 0.1% floor.
  Reported: C12 revenue −4.1%, cycles **+19.3%**; X12 −13.5%, −12.4%. Without the floor n\* would be 24 (DECISIONS 73(3) keeps 12).
- **What Gate 5 does prove:** at n = 12 the clustered LP reproduces the model's own full-year LP (cost 0.22%, PDC trimmed W1 1.05%,
  monthly on/off-peak 2.9%, marginal fuel 1.7 pp) with a 10× smaller LP (3 s vs 124 s on Actions). These are aggregation errors,
  not backcasts against market prices.

## 4. Markets reviewer (Opus) — verdict **yes, conditional; nothing blocking**, no defect that changes a Gate 5 number
1. **Price shape** adequate for annual energy value, monthly on/off-peak and marginal-fuel questions within scope (energy + congestion,
   no losses, no reserves/UC). Weaker than the score looks: RTS prices are $0–34 with no scarcity (envelopes coincide; 1% W1 ≈ $0.23/MWh).
   **Low tail is the weak spot:** q05 error +$8.02/MWh on C12 (+$3.30 X12), zero-price hours 4.2% vs 5.2% (R0) — matters for storage
   charging cost, VRE capture price, curtailment. `onpeak_mismatch_share` 0.130 (C12) / 0.103 (X12) is above the 10% watch, but Q8 passes,
   so the frozen rule takes no action. X fidelity weaker (Q9 X12 −6.8% / r 0.912).
2. **Storage:** `flagged` default acceptable (cyclic rep-period SOC is standard for ≤ 4 h; linking moved R0 Z by 0.00025%). The 0.1% floor is
   right as frozen but is a system-share test that any single PJM battery will fall under — it must not excuse storage metrics at Gate 15.
   Before Gate 15 relies on n = 12: (a) judge Q11/Q12 **per resource without the floor** on a case where storage matters (P15/Gate 5b);
   (b) linked vs unlinked per duration class 4/6/8/10 h (DECISIONS 75) to set the `flagged` threshold on evidence; (c) add a TB4-type spread
   next to max–min; (d) judge low-tail error (q05, share ≤ $0).
3. **n\* = 12:** accept, conditionally. Not a plateau (8 and 16 fail Q14; Q14 X 0.089 of 0.10; Q9 bias swings 6.5 pp over ±1 step), but the
   binding metric is input correlation, and output metrics are smooth from n = 8. **Condition:** Gate 5b re-runs the 8/12/16/24 sweep on the
   redesigned expansion case and judges Q3/Q15 there; n\* may move (owner decides). Until then client headlines on storage or builds carry an
   n = 24 sensitivity run.
4. **Gate 5b must show:** nonzero interior builds of several techs; Q3 per tech at n\*; non-vacuous Q15 **plus zero unserved energy when FY(n\*)
   dispatches the X(n\*) fleet**; rent = cost per interior build from rep-period prices; envelopes that differ, degenerate hours handled; 2(a)–(d).
5. **Must-run watch:** split "off (g = 0)" from "on, 0 < g < Pmin" for Gate 12a; nuclear below Pmin 8.6% of hours is unrealistic → pin it.
   Gate 13/14: VRE MC = 0 cannot give negative LMPs (PTC wind) — compare share ≤ $0 with PJM DA and report negative-price magnitude as
   "not modelled"; re-check q05 after Gate 12a.
- **Forward notes:** (A) scoreboard leaves `ref_source_id`, `ref_vintage`, `gate` empty (`src/capex/scoreboard/rows.py:18`): fill with the
  reference run_id now, PJM source/vintage by Gate 14 (provenance rule). (B) Gate 14 marginal-fuel benchmark = IMM **real-time** shares,
  counting basis aligned. (C) model `system` price is load-weighted → compare with IMM load-weighted LMP, not Western Hub. (D) PJM on-peak
  HE08–HE23 weekdays excl. NERC holidays (carried to Gate 13, DECISIONS 78(4)); re-test a day-type feature if mismatch stays > 10% on PJM.
  (E) Gate 9: re-judge Q7 on full W1 and the upper tail with ORDC; expect a larger error at n = 12 (scarcity sits in w = 1 forced periods).

## 5. PM checks
- **Secrets** (271 commits on `gate-5` history): no token/key/private-key patterns, no `.env`/credential files. **Pass.**
- **Raw data:** no `download/`/`data/raw/` paths committed; `.git` 20 MB (vendored test systems + `reports/gate-5-data` extracts). **Pass.**
- **Housekeeping done here:** performance-ledger Gate 5 rows (were left for the PM, evidence §19); `docs/gates/README.md` pointer to the
  formulation §0 feature-block contract (architecture-spec §D E4, left for the PM by DECISIONS 64).
- **Cost:** 14 gate items incl. 4 fix items (G5-8a/8b/8c, G5-9-fix1); CI ≈ 2.5–3 min/run; one full-year dispatch (≈ 20 min wall, 13 jobs).
- **Open after sign-off (not Gate 5 work):** P15 `rts_gmlc_x` redesign + Actions re-dispatch of X0/X(n)/FY (on `prep`, owner dispatches);
  P16 Gate 5b criteria; forward notes (A)–(E) and items 2(a)–(d), 4 above as Gate 5b/later inputs.

## Owner decision list (gate-5.md §11; recommendation in bold)
1. T5a–g and T6a–i pass within tolerance? **Yes.**
2. All health checks pass on every run, UNEXPLAINED = 0, mutations M11, M12, M13′, M14, M15, M17 caught? **Yes.**
3. §4 met at n\* = 12 (0 FAIL; Q3/Q15 vacuous, Q11/Q12 not judged) — keep 12 as the default, **with the markets condition** that Gate 5b
   re-sweeps n = 8/12/16/24 on the redesigned expansion case and may move it? **Yes.**
4. `storage.inter_period = flagged` default, with the per-duration-class linking test (§4 item 2b) added to Gate 5b/15 criteria? **Yes.**
5. Complexity-ledger verdicts: keep `clustered` (n = 12), all four features, all forced rules, rescale, `energy` zone weighting, `flagged`,
   scoreboard; fuel feature / max-fuel rule / fuel rescale decided at Gate 14? **Yes.**
6. Defaults unchanged (T1–T4, pjm5, Gate 4 results and pin, R0c = R4-F)? **Yes.**
7. Carry items closed — F4-3, F4-5, F4-9, HR-S (report; secant rule kept), F4-8 as accepted deviation, S2b on its fallback (strict xfail stays)?
   **Yes.**
8. Forward-note actions (a)–(e) done? **Yes.**
9. F-0.5 with amendment 1 (DECISIONS 64, 78) accepted? **Yes.**
10. Sign off Gate 5 knowing it proves nothing about expansion (Q3/Q15 vacuous), and adopt the markets items §4 2(a)–(d), 4 and forward notes
    (A)–(E) as inputs to the P16 Gate 5b criteria draft and later gates? **Yes.**
11. Merge `gate-5` to `main`, mark Gate 5 DONE, create `gate-5b` from `gate-5` (G5-11, live session)? **Yes.** Gate 5b criteria approval
    waits for P16 (not done yet). If no: Gate 5 stays open; prep P15/P16 continue.
