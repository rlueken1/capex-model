# Gate 5b review: capacity expansion validation (RTS-GMLC X-family)

Item G5b-8, 2026-12-11 UTC. Markets reviewer [Opus, subagent, read-only]. Criteria: `docs/gates/gate-5b.md` (frozen, DECISIONS 79;
2026-12-11 note, DECISIONS 89). Evidence: [gate-5b-evidence.md](gate-5b-evidence.md) Parts 1a, 1b, 2; Actions summaries
`reports/gate5b-data/*.q.txt` (runs 48288057156, 48217635751, summary 48751358762); slow run 48682633444; trace
[gate-5b-spec-trace.md](gate-5b-spec-trace.md); DECISIONS 76–92. No solves run for this review; arithmetic below is mine, from those files.

## 1. Bottom line
- **Proved:** the expansion LP is right. Seven known-answer toys (44/44 values), the screening-curve rule S at RTS scale, certificates
  C1–C9 (zero-profit to ~1e-14), an independent LP (Z to 1e-15) and invariance/perturbation (slow suite 66/66) all pass. Builds are linear.
- **Disproved:** that 12 weighted 3-day periods give the right *fleet*. Cost (Q2, ≤ 0.92%) and the body of the price curve (Q15, Q18)
  pass, but X(12) builds ~14% too little gas CT (`_x`, `_ret`); dispatched over the real year its fleet sheds 3–13× X0's energy (Q17 fails 5/5)
  and costs 0.6–6.2% more than the optimum (Q16 fails 4/5). Q3 fails 4/5 (`_green_cp` passes). No n ≤ 24 passes everything.
- **Diagnosis — I agree, with one correction.** The peak is not missed (it is a forced w = 1 period). What is lost is the **shoulder**
  of the net-load duration curve: hours ~2–50 that sit on other hot days are averaged into medoids. On `_green_cp` this is proven, not just
  consistent: X(n) builds equal the screening curve on *its own* weighted LDC to 1e-16, so the CT gap is purely the weighted LDC sitting
  ~197 MW low at 13 h. Every Q16 failure is the bill for that: extra USE × VOLL exceeds the regret on all cases (it is 1.3–2.1× the regret, offset by saved CT capex).
- **Recommendation:** close Gate 5b as **"LP correct; build accuracy at n = 12 FAILED (documented, not waived)"**, restrict X(n) to price
  and total-cost questions until a peak-shoulder remedy passes the same §7 metrics, and fix it before Gate 7 (multi-year) and well before Gate 13.

## 2. Pass/fail against the criteria
| § | Criterion | Result | Evidence |
|---|---|---|---|
| 2 | Q3g non-vacuity on every judged case | **PASS** (5/5; 2–3 techs ≥ 2%) | Part 2 table |
| 2 | Case expectations: `_ret` Δfirm ∈ [0.8, 1.1]×700 MW; `_green` USE ≤ 13.03 h; `_hgas` wind+PV > 0, Z ≥ Z_base | **PASS** (Δ = 700 MW = 1.00×; 12 h; PV 97 MW; 2,477 > 1,675 M$) | q.txt files; Part 2 |
| 2 | `_hgas` gas burn ≤ base; pre-P15 negative control Z_inv = 0; `_lcstor` battery > 0 at X0 | **not evidenced** (X0 of `_lcstor` lost) | — |
| 3 | T5b toys + rule S | **PASS** 44/44; rule S X0 and n = 8–24 | Part 1a §3, rule S |
| 4 | C1–C9, L1 on every run | **PASS** on toys, `green_cp`, 4× X(12); C8 holds on all FY12; `_nodal`/`rep`/`tr` **not evidenced** | Part 1a §4, 1b §4, slow run |
| 5 | I1–I7, P1–P5 | **PASS** (toys; X(12) `_x`/`_hgas`/`_lcstor` 19 tests each); P5 one reported violation (`T5b_arb`, explained) | 1a §5, slow table |
| 6 | Independent LP cross-check | **PASS** (Z ≤ 1.9e-15; builds in range) | 1b §6 |
| 7 | Q2 cost ≤ 2% | **PASS** all cases, all n | Part 2 |
| 7 | Q3 builds | **FAIL** 4/5 at n = 12 (`green_cp` pass); `_lcstor` unjudgeable | Part 2 |
| 7 | Q15 / Q18 price shape | **PASS** (Q15 is trimmed: top 5%, i.e. scarcity, not tested; untrimmed W1/mean 0.29–0.61) | Part 2 |
| 7 | Q16 regret ≤ 1% | **FAIL** 4/5 (2.2–6.2%) | Part 2 |
| 7 | Q17 USE ≤ 1.25 USE_X0 | **FAIL** 5/5, at every n where FY exists | Part 2 |
| 7 | Q19 storage per resource | **not judged** (`_lcstor` X0 lost) | Part 2 |
| 7 | Re-sweep: n\* rule | **no n ≤ 24 passes**; n\* = 12 not supported | Part 2 "n\*" |
| 8 | Runtime study | **reported, not judged** (DECISIONS 89) — §5 below | — |
| 9.1–9.2 | Health, UNEXPLAINED = 0 | **PASS** on judged runs (`T5b_vres` 30 → 0 after G5b-7-fix1); `_nodal` n = 4 **health fail** on Actions (open, C6-3) | 1a, 1b, PLAN |
| 9.3 | Scoreboard X-family baselines | **not evidenced** | — |
| 9.4–9.5 | No feature rows; identity; M18–M22 | **PASS** (fast tier 1,357/0; mutations caught) | 1a pytest; session log |

## 3. Build plausibility (markets view)
- **X0 mixes are economically sensible** for stylised `assumed/low` costs: `_x` adds CC 1,003 + CT 2,170 MW to a peak-short fleet; `_ret`
  replaces 700 MW of coal with exactly 700 MW of extra CC (CT unchanged) — textbook; `_hgas` ($7) shifts to CC (higher fuel price raises the
  value of heat rate) and PV only just enters (unbuilt PV/wind R/C 0.86–0.94); `_green` 63/25/12% CC/CT/PV, no wind or storage. Nothing here
  is a PJM forecast.
- **The CT miss is the classic rep-period bias.** Kotzur et al. (2018), Teichgraeber & Brandt (2019) and Poncelet et al. (2017), as cited in the
  spec, report that clustered periods smooth the load-duration tail and under-size peaking capacity unless extremes are added and weighted
  carefully; the last two judge designs by full-year operation, as Q16 does (I have not re-read the papers for this review). Here
  `_x` and `_ret` build the *same* CT (1,873 MW) and get the *same* FY USE (10,744 MWh): CT is pinned by period selection alone, as §7's
  accuracy-risk note predicted. The clustered cost Z(X(n)) sits below Z_X0 at n ≥ 12 — the usual optimistic bias.
- **Not the same problem:** `_hgas` (PV 7× X0, wind 318 MW vs 0) and `_green` (PV −63%) are VRE energy-value effects on techs at the entry
  margin (knife-edge, possibly non-unique). They cost little: the Q16 regret is explained by USE, not by the renewable mix. Need X0 ranges (C6-1).
- **Q17 is mis-scaled against Q3.** At X0 the marginal firm MW sees 13.03 h of shortage, so on `_x` Q17's slack (295 MWh) breaks at a firm
  shortfall of ~23 MW (0.7% of new MW) while Q3 allows 217 MW. The failure is real (51 vs 11 shortage hours), but the threshold needs a rethink.
- **PJM practice:** X0 itself sheds load 11–13 h/yr — economic under energy-only VOLL $10k, but far looser than PJM's 1-in-10 LOLE standard.
  In PJM, CT quantity is set by RPM (CT is the Net CONE reference resource), not by energy scarcity. So `ra.prm` (Gate 7) will set CT MW from the
  forced peak and **mask** this bias in MW; the bias then moves to the capacity price via the E&AS offset (scarcity revenue still under-counted)
  and to storage/VRE value. A masked bias is still a bias.

## 4. Remedy options (all linear; DECISIONS 77)
| Option | Cost / risk | Gate |
|---|---|---|
| (a) Peak-shoulder preservation: force the top-k net-load blocks (k ≈ 3–5, w = 1) and/or fit period weights to the net-LDC tail (LP/NNLS, no MILP selection) | small `ts` feature + ablation switch; +3–5 periods (~1.3× solve); risk: over-weights extremes if weights are not refit | Gate 6 first feature block (criteria not yet frozen) or a short Gate 5c; **before Gate 7** |
| (b) n = 24 | no code; ~3× solve (local 78 s vs 24 s on `_x`), compounding with 4 model years and PJM zones; clears Q3 on 4 cases but `green_cp`/`green` still fail Q17 at 24, `_hgas` fails Q3 | decision now; FY(24) run in Gate 6 |
| (c) PRM / capacity constraint | PJM-faithful, planned (`ra.prm`); hides the MW error, not the price/revenue error | Gate 7; keep an energy-only (PRM off) X-family regression |
| (d) Accept n = 12 for price-body and total-cost questions only | zero cost; no build MW, adequacy, scarcity-revenue or storage-value results until (a) passes | now, as a recorded restriction |

## 5. §8 runtime — reported, not judged (DECISIONS 89)
| Item | Value | Source |
|---|---|---|
| X0 `rts_gmlc_x` (Actions) | 1,896 s (target ≤ 60 min) | PLAN, run 48217635751 |
| X(12) X-family (workspace, 2 cores) | 23.5–36.4 s; `_lcstor` 168.7 s (concurrent) | Part 1b |
| X(24) vs X(12) `_x` (workspace) | 78 s vs 24 s | Part 2 n\* |
| Build-range aux LP at X(12) | 223–415 s each; ~70× main solve; every range job timed out | DECISIONS 83(6); PLAN |
| `_nodal` n = 4 (Actions) | solve 301 s, health fail; n = 12 timed out | PLAN |
| Slow suite per case (Actions) | 26 / 42 / 6 / 93 min (`_x`, `_hgas`, `_ret`, `_lcstor`) | slow table |
| FY per case (Actions, estimate) | ~200 s; `_lcstor` ~330 s | F5b-6b-10 |
| Solver matrix, scaling fits, CI wall, RSS | ran on Actions, not summarised in repo | C6-3 |

## 6. Gate 6 carry list
C6-1 build-range speed-up, then X0 ranges and `_lcstor` X0 (Q3 on ranges, Q19). C6-2 ledger hand tables. C6-3 full §8 study incl.
`_nodal` health fail. New: **C6-4** FY at n = 16, 24 for all X-family cases (F5b-6b-10). **C6-5** peak-shoulder remedy, option (a), judged on
§7 Q3/Q16/Q17 (F5b-6b-2, -5). **C6-6** Q16 formula sentence in §7 (F5b-6b-6) and Q17 threshold rework for the owner. **C6-7** `_hgas`
renewable n-instability and per-zone non-uniqueness reported as ranges (F5b-6b-4, F5b-1b-2). **C6-8** P5 values lost under xunit2 (F5b-6b-7).
**C6-9** missing §2/§9.3 evidence: `_hgas` gas burn, pre-P15 negative control, X-family scoreboard baselines, `rep`/`tr` certificates.

## 7. Owner decision list (§11; recommendation in brackets)
1. T5b toys and rule S pass? **[yes]**
2. C1–C9, L1, UNEXPLAINED = 0, M18–M22 caught? **[yes on every judged run; `_nodal`/`rep`/`tr` → C6-3/C6-9]**
3. I1–I7, P1–P5 pass (P5 explained)? **[yes]**
4. xcheck agrees? **[yes]**
5. Q2, Q3, Q15–Q19 at n\*; keep or adopt n\*? **[no — Q3, Q16, Q17 fail and stay recorded as FAIL; no n adopted; 12 stays a provisional default]**
6. Blocking performance targets met; solver default? **[not judged (DECISIONS 89); keep the default until C6-3]**
7. Ledger rows and scoreboard baselines accepted? **[no — defer to Gate 6; baselines depend on n\* and the remedy]**
8. Defaults and Gate 5 results unchanged? **[yes — F-0.6 is audit-only]**
9. F-0.6 and its DECISIONS entries (81, 85, 92) accepted? **[yes]**
10. Merge `gate-5b` to `main`, mark DONE? **[yes, as "done with documented failure" — the code is correct; the failure is a time-aggregation
    design limit that needs a feature, and holding 5b open re-creates the open scope DECISIONS 89 cut. Note this departs from "add a feature
    only after the simpler model passes its gate", so it is your call.]**

New questions:
11. Restrict X(n) results to price-body and total-cost questions (no build MW, adequacy, scarcity revenue, storage value) until C6-5 passes? **[yes]**
12. Remedy (a) as the first feature block of Gate 6 (vs a separate Gate 5c), required before Gate 7? **[yes, Gate 6]**
13. Run FY at n = 16 and 24 (C6-4; Actions only, no code) to see whether n = 24 fixes Q16? **[yes]**
14. Move n\* to 24 now? **[no — 3× cost, still fails Q17 on both greenfield cases and Q3 on `_hgas`]**
15. Rework Q17 at Gate 6 criteria (mis-scaled vs Q3: ~23 MW firm shortfall breaks it), keeping the Gate 5b verdict as FAIL? **[yes]**
16. When `ra.prm` arrives (Gate 7), keep a PRM-off X-family regression so the PRM does not hide the tail bias? **[yes]**
