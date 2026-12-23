# Gate 6 review: peak-shoulder remedy + GenX cross-check + Gate 5b carry

Item G6-11, 2026-12-23 UTC (scheduled). PM (main session, Opus) + markets reviewer [Opus, one subagent, read-only]. Criteria:
`docs/gates/gate-6.md` (frozen, DECISIONS 94; (N, k) re-frozen at (16, 4) by owner, DECISIONS 98). Evidence:
[gate-6-evidence.md](gate-6-evidence.md) A.6, A.7 (added in this review), B, B.4, C.1–C.2; trace [gate-6-spec-trace.md](gate-6-spec-trace.md);
DECISIONS 93–100. CI on `gate-6` head c7c23a0 (run 51218531267) green. Checks re-run in this review: `tests/test_g6_shoulder.py` +
`tests/test_g6_10_fix1.py` 54 passed / 15 skipped (ci/slow tier, green in CI); `rts_gmlc_x_shoulder` X(16) k = 4 re-solved locally (43 s,
0 fail, `ts.shoulder` pass with the independent check of G6-10-fix1).

## 1. Bottom line
- **Proved:** the Gate 5b failure is fixed on the X-family. At (16, 4) all five X0-judgeable cases pass Q2, Q3, Q15, Q16, Q17r and Q18
  (Q16 regret 2.4–3.3% → ≤ 0.004%; FY unserved energy = X0's within 14 MWh; CT within 53 MW of X0), with no regression, rule S exact,
  C1–C9 / L1 / UNEXPLAINED = 0 everywhere. The mechanism is the right one: the firm total returns to X0 and the `_hgas` renewable swing
  vanishes (C6-7). GenX matched run is exact (objective rel 3e-15); its native-TDR run shows the same tail bias outside the RTS family,
  and the shoulder fixes it there too (0 unserved MWh, lowest full-year cost of three fleets).
- **Not met:** §3.5 cost bar on `_hgas` (X(16) solve 5.3× / 2.9× baseline; F6-A-1). Strictly, Part A therefore fails §3 rule 5; DECISIONS 98(3)
  kept (N, k) but did not waive the rule. **An explicit owner waiver is needed** (q2b).
- **Limits (markets reviewer):** `_hgas` is in-sample (its (12, 2) failure chose (16, 4)) and `_ret` is a near-clone of `_x`, so the clean
  hold-outs are `_green` and GenX B.4 (at N = 26). The response to k is not monotone ((12, 6) over-builds `_hgas` CT). One weather year,
  ~4 hot-week blocks; greenfield cases build no wind or storage, so limit L1 (NL = load) is untested where VRE shifts the shoulder.
  No metric judges the top-5% price tail (Q15 trimmed, Q18 is low tail), so **scarcity revenue is still unproven**.
- **Recommendation:** pass with findings. Turn `ts.shoulder` on at (16, 4) for X(n); lift DECISIONS 93(3) **in part** (thermal build MW,
  total cost, VOLL-relative adequacy), keep storage value/MW, per-zone VRE MW and scarcity revenue restricted; carry the rest to Gate 7.

## 2. Pass/fail against the criteria (gate-6.md)
| § | Criterion | Result | Evidence |
|---|---|---|---|
| 2 | `k = 0` identity (byte-identical, X-family + C(n\*) + T6) | **PASS** (fast + ci tier; CI green) | A.7; `test_g6_shoulder.py` identity tests |
| 3.6 | Toy T6s / T6s-b exact; M23 (code-level, after fix1) and M24 caught | **PASS** | A.7; `test_g6_10_fix1.py` 10/10 |
| 3.1 | Tuning, freeze | (12, 2) frozen, failed `_hgas` as judged; owner re-froze (16, 4) seeing those results (DECISIONS 98) — recorded override | A.1–A.5 |
| 3.2 | Q2, Q3, Q15, Q16, Q17r, Q18 at (16, 4) | **PASS** 5/5 judged; `_lcstor` Q15 only (no X0) | A.6 |
| 3.3 | No regression vs n = 16 baseline | **PASS** | A.6 |
| 3.4 | Rule S on `_green_cp`; C1–C9, L1, UNEXPLAINED | **PASS** (1e-12) | A.6 |
| 3.5 | Cost ≤ 1.2× baseline, ≤ 0.6× X(24) | **FAIL `_hgas`** (225 s vs 42 s; 4.5× slower than X(24)'s budget line); others pass or noise (1 sample) | A.6, F6-A-1 |
| 2 A1.4 | coverage and `nl_tail_err_h` reported | **reported** (coverage 0.60 / 0.57; `_x` tail err 0 / −1 / −12 / −40 h at ranks 1/13/50/100) | A.7 |
| 4 | GenX matched: objective, capacity, price, energy | **PASS** to solver precision; nothing unexplained | B |
| 4 | Native-TDR (reported) | done: sample cost +1.35%, builds differ ~1 GW CC / 1.4 GW wind; shoulder-on fleet best over the year | B.4 |
| 5 | C6-1 ranges or recorded time-out; C6-3 `_nodal` fix; C6-8; C6-9 (neg. control, gas burn, rep/tr certs, baselines) | **met** (`_lcstor` X0 = recorded time-out) | C.1–C.2 |
| 6 | Health, L1, UNEXPLAINED on every run; ledgers | **PASS**; complexity row `ts.shoulder` written; performance hand tables (C6-2/C6-3) | C.2, ledgers |
| — | Spec trace | F6-10-1 found and fixed (G6-10-fix1); F-0.7 amdts 1–3 | trace, DECISIONS 97–100 |

## 3. Markets view (subagent, summarised)
- Built mixes plausible for stylised `assumed/low` costs; not a PJM forecast. At k ≥ 4 X(16) builds `_x` CC/CT 983/2,190 MW vs X0 1,003/2,170.
- GenX B.4 tells a market reader that **sample cost is flat (±1.4%) while builds are not**: ~1 GW CC and 1.4 GW wind move with the period
  method. Caveats: one GenX seed; GenX does not rescale load (−2.2% energy, wind CF 0.353 vs 0.413); B.4 used N = 26; three fleets compared, no optimum.
- Matched GenX validates formulation and assembly, not the converter (both read converter-written inputs): one totals spot-check of converted vs
  original example is worth adding (Gate 7 carry, small).
- Energy-only adequacy here (X0 sheds ~11–13 h/yr) is far looser than PJM's 1-in-10 LOLE; present it only as "relative to X0", never as LOLE.
- With `ra.prm` (Gate 7) the CT MW error would be masked; keep the PRM-off X-family regression **with the shoulder on** (DECISIONS 93(8)).

## 4. Findings and carries to Gate 7
| Id | Finding | Proposal |
|---|---|---|
| F6-A-1 | `_hgas` X(16) k = 4 solve 101–225 s vs 35–42 s baseline (same LP size, +0.26% nnz); single samples elsewhere (`_ret` 1.76×, `_lcstor` 1.26×) dismissed as noise | waive §3.5 for Gate 6 by owner ruling; Gate 7 perf item: ≥ 3 samples per point, presolve-on/IPM on `_hgas` |
| F6-R-1 | no upper-tail price metric (Q15 trimmed at 0.95, Q18 low tail) | Gate 7 criterion: FY scarcity rent per MW (or untrimmed top-5% W1) on X-family; until then scarcity revenue stays restricted |
| F6-R-2 | robustness of (16, 4): one weather year, no load scaling with shoulder on (P5 at k = 0) | Gate 7: one perturbed-load and one other-year run with the shoulder on; re-validate on the first PJM case before client MW |
| C6-1 | `_lcstor` X0 never finishes (3.85 h) → Q19 / storage value unjudged | Gate 7 criterion (longer runner limit, presolve/IPM, or reduced-zone `_lcstor`) |
| C6-3 | candidate scaling b ≈ 3.4–3.6 (3 points, mixed CPUs) | carry; keep the PJM candidate list lean until studied |
| S-1 | presolve on: 1.43–2.77× faster on every run, misses the ≥ 1.5× rule on rep7 | decide direction now (on), switch in Gate 7 after goldens/health/price-setter rerun; owner ruling, rule not edited |
| P-1 | peak RSS 4,059 MiB (= 4.26 GB) on `_hgas` X0r audit job | record as at-limit; state Gate 7 target in GiB |
| L1 | greenfield NL = load; untested with high VRE | Gate 7/12 case with wind + storage build to exercise it |

## 5. Owner decision list (gate-6.md §8; recommendation in brackets)
1. `k = 0` identity and T6s pass? **[yes]**
2. Remedy passes §3 at the frozen (16, 4) on every judged case? **[yes on accuracy, no-regression, rule S, certificates]**
   2b. Waive §3.5 cost for `_hgas` (F6-A-1) and carry it to Gate 7 performance work? **[yes]**
3. Turn `ts.shoulder` on at (16, 4) for X(n) runs (N ≥ 16) **[yes]**; lift DECISIONS 93(3) **in part** — allow thermal build MW, total cost
   and VOLL-relative adequacy; keep storage value/MW, per-zone VRE MW and scarcity revenue restricted until C6-1 X0 and F6-R-1 pass **[yes]**
4. GenX within tolerance, every difference explained? **[yes]** (native-TDR reported)
5. C6 criteria met (`_lcstor` as a recorded time-out)? **[yes]**
6. Health, L1, UNEXPLAINED = 0 everywhere? **[yes]**
7. Ledger rows (`ts.shoulder`, C6-2/C6-3 tables) and X-family baselines at (16, 4) accepted? **[yes]**
8. F-0.7 + amendments 1–3 and DECISIONS 95–100 accepted? **[yes]**
9. Merge `gate-6` to `main`, mark DONE (pass with findings §4)? **[yes]**

New questions:
10. Carry F6-R-1 (upper-tail/scarcity-rent metric), F6-R-2 (robustness), C6-1 `_lcstor` X0 and F6-A-1 as Gate 7 criteria? **[yes]**
11. Presolve on as the solver default, switched in Gate 7 after a goldens/health rerun (owner ruling; the §8 rule is not edited)? **[yes]**
12. Peak-memory target stated in GiB from Gate 7, 4,059 MiB recorded as at-limit? **[yes]**
13. Keep the PRM-off X-family regression with `ts.shoulder` on when `ra.prm` lands? **[yes]**
