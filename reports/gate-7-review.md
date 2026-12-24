# Gate 7 review: multi-year core (perfect foresight) + `ra.prm` + Gate 6 carries

Item G7-12, 2026-12-24 UTC (scheduled burst). PM + markets reviewer (Opus, one session, read-only on code). Criteria:
`docs/gates/gate-7.md` (frozen, DECISIONS 102). Evidence: [gate-7-evidence.md](gate-7-evidence.md) A–D (incl. G7-9, G7-10a);
trace [gate-7-spec-trace.md](gate-7-spec-trace.md); DECISIONS 103–118. CI: green through `3bbdfb2` (run 51572801456) and `06713f7`;
**CI on the G7-11-fix1 head `50df768` (run 51575642887) was still running at review time** — condition for (8). Read in this
review: job logs of C7-2 run 51566029986 (`y2_ipm`, `y4_ipm`); `y6_ipm` still running, judge job not yet run.

## 1. Bottom line
- **Proved:** the multi-year LP is right. `single` builds a bit-identical LP to F-0.7 at RTS scale (A10); every toy matches its closed
  form; on `rts_gmlc_x_my` (+`_prm`) health, UNEXPLAINED = 0 every year, PV zero profit per vintage (≤ 3e-15), C1–C9, L1 and the
  year-collapse check (Z rel 6e-15) pass, solves ≤ 5.8 min, memory ≤ 3.14 GiB on every Gate 7 job. `ra.prm` binds as specified
  (UCAP = Req every year, class `PRM_MARGINAL_BUILD`), and the spec trace found one latent defect, fixed and tested (F7-11-1, DECISIONS 118).
- **Not met:** (i) **C7-2 time budget**: `pjm_scale_synth` N_y = 4 IPM solve **3,040 s (50.7 min) > 30 min [P]**; solve grows about
  N_y^2.1 (133 / 714 / 3,040 s at N_y 1 / 2 / 4) while nnz grows linearly (b = 1.000 over {2, 4}). (ii) **D7-2 Q20** fails on
  `_lcstor` (−0.214; same on `_lcstor_1z`), and on the `_x` alternate year (+0.201, reported). (iii) **D7-4 Q19** fails as worded
  (candidate 4 h batteries swap zones r1/r3; system MW within 1.3%). (iv) **D7-7** fails as worded under the presolve-on default
  (degenerate vertex; Z and MW by tech identical; 6/6 pass with presolve off).
- **Pending:** C7-2 verdict on N_y = 6 and the fitted b over {1, 2, 4, 6} arrives with the judge job of run 51566029986; it is a
  condition of decision (4).
- **Recommendation:** pass with findings. Keep `my.mode` default `single` and `ra.prm` default off; keep both DECISIONS 101(3)
  restrictions (scarcity revenue, storage value/MW); waive the C7-2 30-min bar for Gate 7 and make multi-year solve time a Gate 8 criterion.

## 2. Pass/fail against the criteria (gate-7.md)
| § | Criterion | Result | Evidence |
|---|---|---|---|
| 2 | T7a identity (`single` byte-identical; `multi` N = 1 same LP, Z bit-identical); A10 at RTS scale | **PASS** | A; trace check (2) |
| 2 | Toys T7b–e, g, h, i; health (a)–(f); M25–M27 caught; `pv_factor` static check | **PASS** (127 + 38 tests) | A |
| 3 | T7p-off/a/b/c, T7q, inert; M28/M29; precheck | **PASS** (31 tests) | B |
| 4 C7-1 | health, UNEXPLAINED = 0 / year, `capacity_price.unexplained` 0; PV zero profit; C1–C9, L1; collapse; size; ≤ 60 min | **PASS** both variants (collapse judged on Z + system totals, DECISIONS 110) | C |
| 4 C7-2 | health at N_y 1, 2; b ∈ [0.95, 1.10]; N_y = 4 ≤ 30 min; RSS ≤ 5 GiB | health **pass** (1, 2, and 4); b{2,4} = 1.000; **N_y = 4 50.7 min FAIL**; RSS 1.25 GiB pass; N_y = 6 + fit pending | job logs; perf ledger |
| 5 D7-1 | presolve on default; goldens refreshed once; Z rel 1e-9; ≥ 3 samples, > 1.2× = finding | **met with findings**: Z ≤ 2.9e-15 on 15 cases; `_tr4` 1.65×, `_tr8` 1.36× (1 sample); `_nodal` X(12) fixed (amdt 4) | D, DECISIONS 103, 113 |
| 5 D7-2 | Q20 ±15% on judged cases | **5/5 X0 cases pass; `_lcstor` fails (−0.214)** | D G7-9, G7-10a |
| 5 D7-3 | Q2/Q3/Q16/Q17r on `_x`, `_green_cp` × stress, alt year | **PASS** 4/4 | D G7-9 |
| 5 D7-4 | `_lcstor` X0 finishes; Q2–Q19 judged | X0 solved (2,268 s); Q2–Q18 **pass**; **Q19 FAIL** (zone swap) | D G7-10a |
| 5 D7-5 | `_hgas` k4/k0 ≤ 1.2× (3 samples) | **PASS** (0.87× / 1.09×); F6-A-1 closed | D G7-10a |
| 5 D7-6 | peak RSS ≤ 5.0 GiB | **PASS** (max 3.14 GiB) | D |
| 5 D7-7 | PRM-off X-family = Gate 6 baselines rel 1e-6; PRM-on run reported | **FAIL as worded** (5/6, presolve on); **PASS 6/6** presolve off; PRM-on: USE 0 | D |
| 6 | scoreboard unchanged; ledgers | Z and MW by tech unchanged (both switches off); FY-derived Q values move within limits (degenerate vertex); ledger rows `my.mode`, `ra.prm` written | ledgers |

## 3. Markets view (PJM RPM / capacity reviewer)
- **κ is a net-CONE-of-the-marginal-UCAP-MW price, not an RPM forecast.** 225 / 193 / 190 k$/MW-yr (615 / 528 / 521 $/MW-day UCAP)
  in 2025/30/35, set by gas CC/CT builds. That is above the recent BRA results (≈ $330/MW-day at the 2026/27–2027/28 cap), as it must be
  with a **vertical** requirement and assumed IRM/ELCC: all missing money moves into κ, energy prices fall to a ≈ $28/MWh mean with no
  VOLL hours. Present κ only as "cost of meeting an assumed reserve margin" until the VRR curve (Gate 16) and cited PJM IRM/ELCC.
- **PRM vs energy-only:** Z +25%, USE ~1,000 MWh/yr → 0. The energy-only fleet runs ~12–13 VOLL hours/yr, far looser than 1-in-10;
  the +25% is the price of the reliability standard, not model inefficiency. PRM alone closes adequacy on `_x` (D7-7), so it would
  **mask** a CT MW error: keep the PRM-off X-family regression as the build-accuracy test.
- **Storage and scarcity revenue are still not bankable.** Q20 −0.214 on `_lcstor` (also 1-zone) says representative periods
  under-price scarcity when cheap storage is present, by ~20%; the `_x` alternate year +0.201 says the base-year pass is fragile. This
  directly limits the client question `my.mode` was meant to answer ("storage value by year"). Q19's failure looks like a degenerate
  zone split (system MW within 1.3%); judging candidate storage by tech at system level is the right reading going forward.
- **Not yet exercised:** static class ELCC (no saturation; no storage was built under PRM, so the overstatement risk is untested);
  no economic retirement (Gate 12), so "retirement economics" in the ledger is empty; 2040 tail vintages are horizon-distorted
  (`perpetuity` re-mixes them); zone splits are not unique — report system totals by tech/vintage only.
- **Scale:** N_y = 4 at PJM-like size takes 51 min and grows ~N_y^2.1. A 20-zone PJM study with 4+ years will not fit the laptop-class
  budget without solver work (simplex/IPM settings, warm starts across years, or a lean candidate list; LP only, DECISIONS 77).

## 4. Findings and carries to Gate 8
| Id | Finding | Proposal |
|---|---|---|
| F7-R-1 | C7-2 N_y = 4 solve 50.7 min > 30 min; solve ~N_y^2.1 at linear nnz | waive for Gate 7 (owner); Gate 8 perf criterion: N_y = 4 stress ≤ 30 min or a root cause + ruling |
| F7-R-2 | Q20 fails on `_lcstor` (−0.214) and `_x` alt year (+0.201) | keep scarcity-revenue restriction; Q20 on storage-heavy and alternate-year cases a Gate 8 criterion |
| F7-R-3 | Q19 fails per resource on a degenerate zone swap | keep storage value/MW restriction; from Gate 8 judge candidate storage by tech at system level (existing per resource) |
| F7-R-4 | D7-7 fails as worded only because presolve picks another degenerate vertex | accept D7-7 on the presolve-off control; refresh X-family FY baselines under presolve on once (scripts/baselines, no code) |
| F7-R-5 | presolve on slower on `_tr4` 1.65×, `_tr8` 1.36× (1 sample) | keep presolve on as default (faster on 11 of 15 X(12) cases); allow per-case `presolve=off`; record |
| F7-R-6 | κ meaningful only with cited IRM/ELCC; vertical curve | `ra.prm` off by default; κ labelled "assumed requirement" on the dashboard |
| C7-P | C7-2 judge (N_y = 6, b over {1,2,4,6}) pending | next session reads the judge job, records it in the evidence file; condition of (4) |

## 5. Owner decision list (gate-7.md §9; recommendation in brackets)
1. T7a identity and A10 for both switches? **[yes]**
2. Toys T7a–e, g, h, i, T7p, T7q exact? **[yes]**
3. `rts_gmlc_x_my` (+`_prm`) health, per-vintage PV zero profit, UNEXPLAINED = 0 every year, collapse check? **[yes]**
4. Stress case within budget? **[no as worded: N_y = 4 50.7 min > 30 min; health, nnz and memory pass]**
   4b. Waive the 30-min bar for Gate 7 (F7-R-1) and carry multi-year solve time to Gate 8, provided the judge job confirms b ∈ [0.95, 1.10]
   and N_y = 6 health **[yes]**
5. D7-1..D7-7 met? **[D7-1, D7-3, D7-5, D7-6 yes; D7-4 route yes, Q19 no; D7-2 no; D7-7 yes on the presolve-off control]**
   5b. Lift DECISIONS 101(3) scarcity-revenue or storage-value/MW restrictions? **[no — both stay]**
6. Ledger rows accepted; defaults: `my.mode` default `single` (multi set per case) **[yes]**; `ra.prm` default off, on per case for capacity
   questions with the "assumed requirement" label until PJM IRM/ELCC are cited **[yes]**
7. F-0.8 + amendments 1–5 and DECISIONS 103–118 accepted? **[yes]**
8. Merge `gate-7` to `main`, mark DONE (pass with findings §4)? **[yes, once CI on the G7-11-fix1 head is green and the C7-2 judge result
   is recorded — owner decides]**

New questions:
9. Accept D7-7 on the presolve-off control and refresh the X-family FY baselines under presolve on once (F7-R-4)? **[yes]**
10. Keep presolve on as default despite `_tr4`/`_tr8` slowdowns, with per-case override (F7-R-5)? **[yes]**
11. From Gate 8, judge Q19 for candidate storage by tech at system level (F7-R-3)? **[yes]**
12. Carry Q20 on storage-heavy and alternate-year cases and the N_y = 4 solve-time bar as Gate 8 criteria (F7-R-1, F7-R-2)? **[yes]**
