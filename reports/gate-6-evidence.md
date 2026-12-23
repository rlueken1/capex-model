# Gate 6 evidence

Criteria: `docs/gates/gate-6.md` (frozen, DECISIONS 94). Spec: formulation F-0.7 §7.1.3a `ts.shoulder` (DECISIONS 95).

## Part A — peak-shoulder remedy (`ts.shoulder` A1)

Verifier: G6-4, branch `gate-6`, 2026-12-13 (scheduled session). All solves are GitHub Actions (`gate5b-expansion.yml`,
ubuntu-24.04, 4 vCPU AMD EPYC 9V45, HiGHS 1.16.0, threads 1). All Q-numbers are read from `reports/gate5b-data/<case>.k<k>.q.txt`,
written inside Actions by `gate5b-summary.yml` (scripts `scripts/gate5b/g5b6b_q.py`, unchanged since G6-2; `assemble_roots.py --k`
added this session so k > 0 labels are read). X0 (full chronology, k-independent) is the Gate 5b X0 of runs 48217635751/48288057156.
Baseline (feature off) = gate-6.md §3 table (Gate 5b evidence Part 2 + addendum).

### A.1 Tuning sweep (gate-6.md §3.1) — `_x` and `_green_cp`, k ∈ {2,4,6} × N ∈ {12,16}

Runs: fy N=12 49142115434, fy N=16 49142117416 (X(N) + FY(N) per k), xn 49142113471 (X(N) only, duplicate), summary 49142930846
(commit 3433a07; the k=2 files were later overwritten by the judged summary, identical X(12) lines; N=16 k=2 lines are in 3433a07).

| case | N | k | Q2 | Q3 | Q16 | USE_FY MWh | Q17r ratio | Q15 | Q18 | X(N) solve s |
|---|---|---|---|---|---|---|---|---|---|---|
| `_x` | 12 | 0 (baseline) | P | **F** (CT) | **3.37% F** | 10,744 | **2.87 F** | P | P | 27.3 |
| `_x` | 12 | 2 | 0.54% P | P (CC Δ10/100, CT Δ70/217) | 0.24% P | 2,362 | 0.51 P | P | P | 15.1 |
| `_x` | 12 | 4 | 0.62% P | **F** (CC Δ107.3 > 100.3) | 0.008% P | 921.6 | 0.000 P | P | P | 35.3 |
| `_x` | 12 | 6 | 0.002% P | P (CC Δ100.15 / 100.30) | 0.007% P | 921.6 | 0.000 P | P | P | 82.0 |
| `_x` | 16 | 2 | 0.11% P | P | 0.24% P | 2,362 | 0.51 P | P | P | 15.1 |
| `_x` | 16 | 4 | 0.25% P | P | 0.0003% P | 921.6 | 0.000 P | P | P | 29.6 |
| `_x` | 16 | 6 | 0.89% P | P | 0.0002% P | 921.6 | 0.000 P | P | P | 29.5 |
| `_green_cp` | 12 | 0 (baseline) | P | P | 0.64% P | 7,313 | **1.07 F** | P | P | 0.01 |
| `_green_cp` | 12 | 2 | 0.20% P | P | 0.08% P | 3,618 | 0.27 P | P | P | 0.01 |
| `_green_cp` | 12 | 4 | 0.005% P | P | 0.001% P | 2,422 | 0.000 P | P | P | 0.01 |
| `_green_cp` | 12 | 6 | 0.02% P | P | 0.002% P | 2,422 | 0.000 P | P | P | 0.01 |
| `_green_cp` | 16 | 2 | 0.18% P | P | 0.08% P | 3,618 | 0.27 P | P | P | 0.01 |
| `_green_cp` | 16 | 4 | 0.03% P | P | ~0 P | 2,422 | 0.000 P | P | P | 0.01 |
| `_green_cp` | 16 | 6 | 0.01% P | P | ~0 P | 2,422 | 0.000 P | P | P | 0.01 |

USE_X0: `_x` 920.5 MWh, `_green_cp` 2,421.9 MWh. USE_FY depends only on the total firm MW built (CC + CT = 3,173 MW at k ≥ 4 on
`_x`, = X0), which is why it repeats across N at equal k. **Freeze (DECISIONS 96): (N, k) = (12, 2)**, the smallest pair that passes
on both tuning cases. k = 2 is the smallest pass, not the best fit: k ≥ 4 reproduces the X0 firm total exactly (Q16 ~1e-4, USE_FY =
USE_X0), but (12, 4) misses Q3 on `_x` CC by 7 MW. Sequencing: the judged run below was dispatched at 17:52Z, the DECISIONS 96 commit
followed minutes later; the pair was fixed from this table before any judged output existed.

### A.2 Judged runs at (N, k) = (12, 2) (gate-6.md §3.2) — fy run 49143232862, summary run 49144066623 (commit 0c50e34)

| case | Q2 | Q3 | Q15 | Q16 (baseline n=12) | Q17r ratio (baseline) | USE_FY − USE_X0 MWh | Q18 | verdict |
|---|---|---|---|---|---|---|---|---|
| `_x` | 0.54% P | P | 0.0013 P | 0.24% P (3.37% F) | 0.51 P (2.87 F) | 1,442 | P | **PASS** |
| `_ret` | 0.50% P | P | 0.0011 P | 0.22% P (3.09% F) | 0.51 P (2.87 F) | 1,442 | P | **PASS** |
| `_hgas` | 0.59% P | **F**: CT 588.9 vs X0 754.4 MW (Δ165.5 > 75.4); solar_pv 441 vs 97 MW (reported, no X0 range, C6-1) | 0.0028 P | 0.25% P (2.16% F) | **2.34 F** (5.82 F) | 2,301 vs limit 984 | P | **FAIL** (Q3 CT, Q17r) |
| `_green` | 0.12% P | P | 0.0034 P | 0.02% P (6.21% F) | 0.03 P (4.89 F) | 137 | P | **PASS** |
| `_green_cp` | 0.20% P | P | 0.0008 P | 0.08% P (0.64% P) | 0.27 P (1.07 F) | 1,196 | P | **PASS** |
| `_lcstor` | — | — (no X0, C6-1 / G6-5) | 0.0027 P | — | — | — | — | Q15 only; Q19 not judgeable |

**No regression (§3.3):** at N = 12 every case's Q16 and USE_FY improve on its baseline row; Q15/Q18 pass everywhere.
**Health:** every X(12) run `warn` (the known `ts.fit` pre-fit warning, Gate 5b F5b-1b-3), every FY run `pass`; no fail.
**Rule S (§3.4)** on `_green_cp` and C1–C9 / L1 / UNEXPLAINED with the feature on: not yet read (needs the run folders; next session).

**Cost (§3.5), X(12) solve s with k = 2 vs baseline X(12) (fy job) and 0.6 × X(24) baseline, single sample each:**

| case | k=2 | baseline X(12) | ×1.2 limit | 0.6 × X(24) | verdict |
|---|---|---|---|---|---|
| `_x` | 10.2 (15.1 in the tuning run) | 27.3 | 32.7 | 40.5 | P |
| `_ret` | 8.6 | 25.6 | 30.7 | 35.2 | P |
| `_hgas` | **74.0** | 23.7 (xn job 15.3) | 28.4 | 49.4 | **F** (one sample; resample below) |
| `_green` | 3.0 | 4.9 | 5.9 | 8.8 | P |
| `_green_cp` | 0.01 | 0.01 | — | — | P |
| `_lcstor` | 60.1 | 142.7 | 171.3 | 233.9 | P |

### A.3 Verdict at the frozen point

A1 at (12, 2) passes on 4 of 5 X0-judgeable cases and fails on `_hgas` (Q3 CT −165 MW, i.e. 22% under X0; Q17r 2.34×; cost 3.1× on
one sample). Q16 passes on all five (worst 0.25%), against 3 of 5 at the baseline. By gate-6.md §3 no tolerance or case changes and the
frozen pair is not re-chosen after seeing judged results, so **Part A fails as judged** and goes to the owner (A2 build per §3, or an
owner ruling). `_hgas` diagnostics at k ∈ {2,4,6} × N ∈ {12,16} (information only, not judged): see A.4; the `_hgas` cost
miss is confirmed by a second sample (76.8 s).

### A.4 `_hgas` diagnostics (information only, not judged; fy runs 49144389268 N=12, 49144392439 N=16; summary 49145192480, commit a708429)

| N | k | Q2 | CT x vs X0 754.4 (Q3 limit 75.4) | solar_pv x vs X0 97.1 (limit 65.4) | Q16 | Q17r ratio | X(N) solve s (baseline X12 23.7 / X16 42.2, X24 82.4) |
|---|---|---|---|---|---|---|---|
| 12 | 2 | 0.59% | 588.9 **F** | 441.1 (reported) | 0.25% | **2.34 F** | 74.0, resample 76.8 |
| 16 | 2 | 0.20% | 664.8 **F** | 416.6 (reported) | 0.28% | **2.53 F** | 34.3 |
| 12 | 4 | 0.78% | 718.1 P | 105.9 P | 0.001% | 0.015 P | 54.7 |
| 16 | 4 | 0.39% | 807.3 P | 105.9 P | 0.001% | 0.015 P | 150.2 |
| 12 | 6 | 0.21% | 916.0 **F** (CT over-build) | 105.9 P | 0.010% | 0.015 P | 89.4 |
| 16 | 6 | 1.08% | 769.3 P | 105.9 P | 0.0004% | 0.015 P | 126.7 |

Reading: the `_hgas` miss at k = 2 **is** a shoulder effect, not the entry-margin effect the Gate 5b review assumed (§3): with k ≥ 4
both the CT shortfall and the solar_pv over-build vanish and USE_FY returns to USE_X0 + 14 MWh. The only pair that passes the
accuracy rows on all three cases seen so far (`_x`, `_green_cp`, `_hgas`) is **(16, 4)** (also (16, 6)); (12, 4) misses `_x` CC Q3 by
7 MW, (12, 6) over-builds `_hgas` CT. Cost is the open problem: `_hgas` X(N) solves 2–3.6× slower with the feature on (X(16) k=4
150 s vs 42 s), so §3.5 fails on `_hgas` at every k > 0 seen, while `_x`/`_ret`/`_green`/`_lcstor` get faster.

### A.5 Owner question (blocking G6-4b / re-judging)

Part A failed as judged at the frozen (12, 2). Options: **(a)** re-freeze at (16, 4) by owner ruling and re-judge all six cases
(accuracy passes on all three cases run; `_hgas` cost fails §3.5 and would be recorded as a finding for the solver/C6-1 work);
**(b)** keep (12, 2) as judged FAIL and build A2 (weight fit, G6-4b); **(c)** both: re-judge at (16, 4) now, A2 only if that fails.
Recommendation: (a) — the rule's "smallest pass" picked a k the evidence now shows is too thin; k = 4 fixes every accuracy row.
Remaining Part A reads (next session): Rule S on `_green_cp` and C1–C9 / L1 / UNEXPLAINED with the feature on; complexity-ledger row.

### A.6 Re-judge at the re-frozen (N, k) = (16, 4) (DECISIONS 98; G6-4r, 2026-12-15/16, scheduled)

Runs on `gate-6`: fy (X(16) + FY(16), k = 4, all six) **49676351384**; xn (X(16), k = 4, all six) **49676355053**; summary
**49679889848** (runs `49676351384 49676355053 49195210269 …`, n_star 16, k 4) → `reports/gate5b-data/<case>.k4.q.txt` and the new
`<case>.k4.health.txt` (per-run digest, `scripts/gate5b/health_digest.py`, added to `gate5b-summary.yml` this session).
X0 = Gate 5b runs 48217635751/48288057156; X0r (build ranges) = run 49195210269. Baseline = gate-6.md §3 table, n = 16 column.

| case | Q2 | Q3 (Δ / limit, MW) | Q15 | Q16 (baseline n=16) | Q17r: USE_FY − USE_X0 vs ΔK·h* (baseline ratio) | Q18 | verdict |
|---|---|---|---|---|---|---|---|
| `_x` | 0.25% P | P: CC 19.7/100.3, CT 19.6/217.0 | 0.0035 P | 0.0003% P (3.26% F) | 1.1 vs 2,825 MWh, ratio 0.000 P (2.82 F) | P | **PASS** |
| `_ret` | 0.23% P | P: CC 19.9/170.3, CT 19.8/217.0 | 0.0032 P | 0.0006% P (3.08% F) | 1.1 vs 2,825, 0.000 P (2.86 F) | P | **PASS** |
| `_hgas` | 0.39% P | P: CC 54.1/241.8, **CT 807.3 vs 754.4 (52.8/75.4)**, solar_pv 105.9 vs 97.1 (8.9/65.4) | 0.0020 P | 0.0013% P (2.42% F) | 14.4 vs 984, 0.015 P (6.25 F) | P | **PASS** |
| `_green` | 0.016% P | P: CC 69.6/774.4, CT 70.5/307.0, PV 1.5/244.9 | 0.0045 P | 0.0036% P (0.35% P) | −1.5 vs 4,001, 0.000 P (0.80 P) | P | **PASS** |
| `_green_cp` | 0.025% P | P: CC 3.8/812.2, CT 3.8/338.7 | 0.0002 P | ~0 P (0.91% P) | 0.0 vs 4,414, 0.000 P (1.30 F) | P | **PASS** |
| `_lcstor` | — | — (no X0: C6-1 time-out, run 49195210269 X0 job failed after 3.85 h) | 0.0042 P | — | — | — | Q15 only; Q19 not judgeable (reported) |

Q3 is judged against the X0 point build; X0r build ranges are non-unique for gas_cc/gas_ct/solar_pv/wind/ldes (`range_pending`)
because each X0r capped 6 aux solves (`build.range_solve` warn, value 6: the C6-1 time-out record), so the point test used here is
the stricter one. `_hgas` solar_pv now passes even against the point value (it failed at (12, 2) by +344 MW).

**No regression (§3.3):** every case's Q16 and Q17r ratio at N = 16 improve on its n = 16 baseline (USE_FY = USE_X0 within 14 MWh on
all five); Q15/Q18 pass everywhere. **Rule S (§3.4):** exact on `_green_cp` X(16) k = 4 — own screening code on the run's own weighted
LDC (new test `tests/gate5b/test_rule_s.py::test_rule_s_x16_with_shoulder_k4`): builds CC 8,118.14 / CT 3,390.75 MW equal to the curve
within 1e-12, Z rel 7e-16 (CT breakeven within 0.5 h of an LDC step → flagged non-unique, judged by Z; builds agree anyway).
**C1–C9, L1, UNEXPLAINED (§3.4):** from the health digests — every X(16) k = 4 and FY(16) k = 4 run (six cases, fy and xn jobs)
has all 10 C-family rows pass, `build.linear` pass, `price_setter.unexplained` pass (value 0); the only non-pass check on any
judged run is the known `ts.fit` pre-fit warn on X(N) (Gate 5b F5b-1b-3). No fail anywhere.

**Cost (§3.5) [P], X(16) solve s, k = 4 vs k = 0 (single Actions samples; fy-job basis as in A.2, xn job as second sample):**

| case | k=4 fy job | k=0 fy job (48784472764) | ratio | k=4 xn job vs k=0 xn (48288057156/48217635751) | 0.6 × X(24) (48784499039) | verdict |
|---|---|---|---|---|---|---|
| `_x` | 33.5 | 29.5 | 1.14 | 34.5 vs 30.2 (1.14) | 40.6 | P |
| `_ret` | 31.2 | 27.0 | 1.16 | 38.6 vs 21.9 (1.76) | 35.2 | P on fy basis, xn sample F (noise) |
| `_hgas` | **225.0** | 42.2 | **5.33** | **100.9 vs 34.8 (2.90)** | 49.4 | **F** (finding, DECISIONS 98(3)) |
| `_green` | 7.9 | 10.7 | 0.74 | 8.1 vs 9.0 (0.90) | 8.8 | P |
| `_green_cp` | 0.0 | 0.0 | — | 0.0 vs 0.0 | 0.0 | P |
| `_lcstor` | 190.6 | 151.7 | **1.26** | 211.0 vs 225.1 (0.94) | 233.9 | F on fy basis, xn sample P (noise) |

LP size is unchanged by the feature at equal N (shoulder blocks replace clustered ones inside `ts.n_periods`): `_x` X(16) 198,102 rows /
198,764 cols / 571,411 nnz vs 569,926 nnz at k = 0 (+1,485, +0.26%); peak RSS 536 vs 535 MB. Single-sample timings on shared runners
spread by up to ~2× for the same LP (`_x` X(12) k=0 27.3 s vs 14.6 s in two jobs), so only `_hgas` (both samples ≥ 2.9×) is a clear miss.

**Verdict at (16, 4): Part A passes every accuracy row (§3.2), no-regression (§3.3) and rule S / certificates (§3.4) on all five
X0-judgeable cases; A2 is not needed (DECISIONS 98(2)).** §3.5 cost fails on `_hgas` (5.3× / 2.9×), recorded as finding
**F6-A-1** for the G6-11 review (owner ruled it is not a reason to change (N, k)); `_lcstor`/`_ret` cost is within timing noise and
reported. `_lcstor` stays reported only (no X0). Dashboard: new case `cases/rts_gmlc_x_shoulder` (`_x` at (16, 4)) shows the
feature on: built 3,173 MW (gas_ct 2,190, gas_cc 983 MW) = the X0 firm total; USE 912 MWh by design (X0 920 MWh).

**X-family baselines at (16, 4)** (for G6-9 and later no-regression checks): the A.6 table above is the judged baseline row set at the
frozen point (files `reports/gate5b-data/<case>.k4.q.txt`, commit of summary run 49679889848). Per-run `scoreboard.csv` rows are not
pulled by `gate5b-summary.yml`; G6-9 adds them from the same run folders when it writes the scoreboard tables.

### A.7 Identity, T6s, coverage, tail error (G6-11 review addendum, 2026-12-23; markets-review findings (a), (b), (e))

- **`k = 0` identity and T6s (judged, §2 / §3.6):** `tests/test_g6_shoulder.py` (verifier, G6-2, from F-0.7 only) — T6s selection, coverage,
  weights, exact weighted year, T6s-b tie rule, `k = 0` byte-identity on T6s vs F-0.6, M23/M24: 54 passed locally with
  `tests/test_g6_10_fix1.py` (code-level M23 on T6s k = 1, 2 fails `ts.shoulder`); the X-family X(4) / C(n\*) identity tests are `ci` tier
  and pass in CI run 51218531267 (head c7c23a0, after fix1); the X(12) identity is `slow`.
- **Coverage (§2 A1.4):** 0.60 on `_x`, `_ret`, `_hgas` (blocks 69/71/75/76), 0.57 on `_green`, `_green_cp` (69/70/75/76) — spec trace check (2), equal to `ref_select`.
- **`nl_tail_err_h` (§2 A1.4), `rts_gmlc_x_shoulder` X(16) k = 4, re-solved in this review** (local, 43 s, head a4c7701): ranks 1 / 13 / 50 / 100 →
  0 / −1 / −12 / −40 h (weighted minus actual hours above that NL level; L\* = 9,071.85 MW). The sample is exact at the peak and at h\* ≈ 13 h,
  and under-counts hours deeper in the shoulder, which the CT economics do not need (h\* = 13.03 h).
- **Health after G6-10-fix1 (finding (e)):** the A.6 `ts.shoulder` rows came from the pre-fix check; that run is re-checked here with the
  independent check: `ts.shoulder` pass, recomputed blocks equal, 0 fail of 40 checks (`ts.fit` warn only). The other A.6 selections equal
  `ref_select` (spec trace), so no A.6 number changes.
- **In-sample flag (finding (d)):** `_x`, `_green_cp` are tuning cases; `_hgas` informed the (16, 4) re-freeze (A.4–A.5); `_ret` is near-identical
  to `_x`. Out-of-sample: `_green`, and GenX B.4 (N = 26).
- **Labels (findings (f), (h)):** the A.6 dashboard line "USE 912 MWh" is the X(16) sample USE (FY USE is the A.6 Q17r column); the A.6 Q17r
  column shows USE_FY − USE_X0 against ΔK·h\*, which is the gate-6.md §3 test rearranged.

## Part B — GenX three-zone cross-check (G6-8, verifier, 2026-12-19, scheduled)

**Runs and versions.** GenX reference: Actions run 50364175543 (workflow `genx-crosscheck.yml`, repo commit 30e43a3), GenX.jl v0.4.5
(commit c1000b9), Julia 1.10.14, JuMP 1.33.0, HiGHS 1.29.1 (HiGHS_jll 1.16.1), IPM + crossover, tolerances 1e-7; GenX solve 2.0 s. Ours: `cases/genx_3zone`,
F-0.7, HiGHS 1.16.0 (workspace re-solve with highspy 1.16.1 gives the same numbers), simplex, `audit.build_range = on` (about 5 s in total).
Matched options (`cases/genx_3zone/genx_matched_options.csv`; manifest `genx_inputs/crosscheck_manifest.json`): same 16 x 72 h periods and
weights (our `periods.csv` is identical to the committed `ours/periods.csv`; GenX hour weights equal our `weight_blocks` and sum to 8760),
TDR off, cyclic storage within period, no UC / expansion / losses / policies / reserves / retirement, one NSE segment at VOLL 50 000, daily fuel prices,
GenX's own `Inv_Cost + Fixed_OM` as annualised cost. Files: `scripts/genx_crosscheck/compare.py` (CLI; hour mapping t_genx -> (period, hour) from the
manifest; resource map from `resources.x_genx_name`; zone 1/2/3 = ma/ct/me), `reports/genx-data/n16/comparison.csv` (53 rows: metric, location, ours,
genx, diff, tolerance, status, note), `tests/test_g6_8_genx_compare.py` (12 tests, about 5 s, fast tier).

**Results (system peak load 23 770 MW; annual load 117 304 609 MWh).**

| Criterion (benchmarks.md / gate-6.md §4) | Tolerance | Ours | GenX | Difference | Status |
|---|---|---|---|---|---|
| Objective | rel 1e-3 (4.63e6 $) | 4 629 532 250.8 $/yr | 4 629 532 250.8 $/yr (status.csv Objval 4629.532251 M$) | 1.5e-5 $ (rel 3e-15) | PASS |
| Capacity per tech-zone (10 resources) | 1% of peak = 237.7 MW | MA CC 15 767.0; CT CC 6 360.593; ME CC 279.0; CT wind 1 662.471; solar, ME wind, batteries 0 | identical | max 4.1e-12 MW | PASS (10 of 10) |
| Non-unique techs vs our build range | GenX tech total inside range +/- 237.7 MW | gas_cc [22 406.2, 22 408.7], wind [1 659.9, 1 663.5], solar [0, 0.09], battery [0, 0.93] MW (all `unique`, all statuses Optimal) | gas_cc 22 406.59, wind 1 662.47, 0, 0 | inside every range | PASS |
| Annual mean zonal price, time-weighted | rel 1e-2 | MA 34.2602, CT 31.1917, ME 35.0198 $/MWh | identical | <= 1.4e-14 $/MWh | PASS |
| Annual mean zonal price, load-weighted | rel 1e-2 | MA 40.7505, CT 37.6464, ME 42.0896 $/MWh | identical | <= 2.1e-14 $/MWh | PASS |
| Energy by tech-zone [P] | 1% of annual load = 1.173e6 MWh | MA CC 68.04 TWh, CT CC 43.29 TWh, ME CC 4 559 MWh, CT wind 5.96 TWh, others 0 | identical | max 9e-8 MWh | PASS (10 of 10 and total) |
| Reported: cost components (cFix / cVar / cFuel / cNSE, $) | fail line 0.5% of objective = 2.31e7 | 1 927 235 740 / 396 734 677 / 2 305 399 588 / 162 246 | same | <= 4.3e-6 $ | PASS (our VOM/fuel split of `Z_var`: fuel-less resources are all VOM, gas VOM = resources.csv `vom_usd_mwh` x energy) |
| Reported: NSE (ME) | 1% of load [P] | 3.2449 MWh (MA, CT 0) | 3.2449 MWh | 3e-12 MWh | PASS |
| Reported: net annual flows | 1% of load | ma_ct -25.691 TWh, ma_me +11.242 TWh | same | <= 4e-9 MWh | PASS |

Hourly check: all 3 x 1152 zone-hour prices agree to 2.4e-10 $/MWh (0 hours above 1e-6 relative), also per-link hourly flows through the annual sums. GenX
`prices.csv` is dual/omega in $/MWh, already per MWh, and is compared hour by hour on our (period, hour) grid.

**Differences larger than tolerance: none**, so there is nothing to explain line by line and the unexplained share of the objective is 0 (fail line 0.5%).
Non-unique and degenerate builds: the CT CC (6 360.59 MW) versus CT wind (1 662.47 MW) split, and the zero builds (solar in MA and CT, ME wind, all three
batteries; our reduced costs 49 151 and 49 558 $/MW-yr for solar, 0 for ME wind and batteries), coincide to 1e-11 MW in both models. Our build
ranges are tight (gas_cc width 2.5 MW, wind 3.5 MW, solar and battery < 1 MW; all `unique`), so the comparison is a point comparison here, and no price
degeneracy appears (no hour differs).

**Reading and limits (for the owner).** (1) The agreement is at solver-noise level because GenX consumed our periods, weights, availability, demand and
fuel prices (converter-written GenX inputs; changes listed in the manifest), so this validates the formulation and model assembly (costs, balance, transport links,
VOLL, dual sign convention), not the data conversion or the time aggregation. (2) The tests include a perturbation check (1% objective, +1000 MW wind, +5% CT price)
that must fail, so the zero differences are not an artefact of a lenient comparison. (3) The native-TDR comparison (reported only, gate-6.md §4) is in B.4. (4) The energy criterion
stays **[P]**; with these numbers it would hold at 1e-9 of load.

**Verdict Part B: PASS.** Objective, capacity per tech-zone (point and build range), annual mean zonal price (both weightings) and energy by tech-zone
all pass with no difference above tolerance; nothing unexplained.

### B.4 Native-TDR comparison (G6-7c, data lead, 2026-12-21 UTC, scheduled) — reported, not judged

**Run.** Actions run 50709607294 (`genx-crosscheck.yml`, `tdr=native`; GenX v0.4.5, commit 634b4a4). GenX read the example's full 8,760 h and
clustered it with the example's own TDR settings (k-means, 168-h periods, extreme periods, RNG seed 0): 11 weeks = 1,848 h. Ours: `ts.mode=clustered`,
N = 26 x 72 h = 1,872 h (nearest whole period), `ts.shoulder` off. All other options as in the matched run. Both fleets, plus ours with `ts.shoulder` on (k = 4), were
then dispatched over all 8,760 h with the fleet fixed (the check DECISIONS 3 allows). Files: `reports/genx-data/tdr/` (`summary.md` has every metric).

| fleet picked by | gas CC MW | CT wind MW | battery MW | sample cost M$/yr | full-year cost M$/yr | full-year unserved MWh |
|---|---|---|---|---|---|---|
| ours, shoulder off | 22,406.6 | 1,662.5 | 0 | 4,643.1 | 4,953.7 | 6,296 |
| GenX native TDR | 23,407.9 | 271.5 | 0 | 4,581.2 | 4,657.3 | 355 |
| **ours, shoulder on (k = 4)** | 23,452.8 | 216.4 | 139.8 | 4,650.4 | **4,647.7** | **0** |

**Aggregation-method difference.** On matched periods the two models are identical (above), so these gaps come from the choice of periods.
1. Sample objective: ours +1.35%. Mean zonal prices agree within 0.5% time-weighted and 1.4% load-weighted. Builds differ far more: ours has 1,001 MW less gas CC and 1,391 MW more CT wind.
2. GenX's sample carries 2.2% less annual load (114.70 vs 117.30 TWh): GenX does not rescale load when a peak-load period is kept as an extreme period. Its CT wind
   capacity factor is 0.353 against 0.413 for the year. Ours rescales load, availability and fuel price to the annual means. GenX's sample cost is therefore 1.6% below its own fleet's full-year cost.
3. Our sample with the shoulder off is too thin near the peak: 7 weighted hours above 95% of peak load, against 27 in the year and 11 in GenX's sample. Its fleet
   sheds 6,296 MWh over the year (315 M$ at the 50,000 $/MWh VOLL) and costs 6.4% more than GenX's.
4. `ts.shoulder` removes that gap: no unserved energy, full-year cost 6.2% below shoulder-off and 0.2% below GenX's fleet, and sample cost within 0.06% of full-year cost.

**Limits.** One system, one GenX seed; GenX's k-means start is random and seed sensitivity was not run. How much of the wind gap comes from the wind sample and how much from the peak
hours was not isolated. No full-chronology optimum was solved (the DECISIONS 3 exception covers the X-family only), so "cheaper" compares these three fleets, not a distance from the optimum.
The matched PASS above is a statement about formulation; it does not mean the 16-period, shoulder-off fleet is adequate over the full year (it is the same fleet as row 1).
**For G6-11:** this is evidence from outside the RTS family for turning `ts.shoulder` on for X(n) runs.

**Repair.** The 2026-12-20 workflow re-run (50567123509) had deleted `reports/genx-data/n16/comparison.csv`, because `summarize.py` cleared its whole report folder. File restored from
807efbf; the script now clears only its own subfolders (`tests/test_g6_7c_genx_tdr.py`). The matched re-run in 50709607294 left the file in place.

## Part C — carry items C6-1..C6-9 (gate-6.md §5)

### C.1 First half (G6-9a, verifier, 2026-12-19, scheduled session) — C6-9 criteria

**C6-9a Negative control (criterion; gate-5b.md §2): new case `cases/rts_gmlc_x_pre15`.** `rts_gmlc_x` inputs restored
byte-identical from git `c1ccc5b` (G5-3, before P15): load × 1.15 without the 2,500 MW flat block, the 21 X8 steam units
(1,701 MW) back in the fleet, same 17 candidates and costs; only `case_id`, `formulation_version: F-0.7` and table paths differ
(assumption row N1). Fast tests `tests/test_g6_9a_pre15.py` prove the restore is exact (resources = today's + exactly the X8 ids;
load = today's − a flat per-zone block summing to 2,500 MW; shared tables identical). Judged by `scripts/gate5b/g6_negctl.py`
(N1 $Z^{inv}\le10^{-6}|Z|$, N2 every candidate x ≤ 1e-6, N3 rent ≤ cost (1+1e-6), N4 no health fail) and by the `ci` tests.

| run | where | $Z^{inv}$ | built | min (cost − rent)/cost over 17 columns | health | verdict |
|---|---|---|---|---|---|---|
| X(12) | local (2 vCPU, solve 13.6 s; 166,998 × 167,369, nnz 482,925) | 0 $/yr (Z 536.0 M$/yr) | none | 0.0 (`x_r2_ldes_100h`) | warn (`ts.fit` only); C1–C9, L1, UNEXPLAINED pass | **PASS** |
| X(12) | Actions run 50520549589 job 155884746249 (solve 10.6 s) | 0 $/yr (Z 536.0 M$/yr) | none | 0 | warn (`ts.fit` only); C1–C9, L1, UNEXPLAINED pass | **PASS** |
| **X0** | Actions run 50520549589 job 155884746309 (solve 1,231.8 s; 1,724,238 × 1,698,053, nnz 4,958,769) | 0 $/yr (Z 533.5 M$/yr) | none | 1.95e-15 | **pass** (38/0/0); C1–C9, L1, UNEXPLAINED pass | **PASS** (G6-9b) |

Note (information): `x_r2_ldes_100h` sits at zero with reduced cost exactly 0 (solver xP and xE reduced costs 0; rent = cost to
1e-15) — a dual-degenerate tie, so the criterion "reduced cost ≥ 0" holds with equality there; every other candidate has margin
≥ 11.7% (r1 battery). Gas CT rent is 0 (no scarcity hours at X(12)), gas CC rent 1,029 $/MW-yr (0.6% of cost). For G6-10 (spec
trace): the negative control is a property of the solution found; with a zero-reduced-cost column an alternative optimum could
build r2 LDES at equal Z. X0 will show whether the tie persists at full chronology.

**C6-9b `_hgas` gas burn ≤ base (criterion; gate-5b.md §2, theorem P2 of §5).** `scripts/gate5b/g6_gas_burn.py`, run inside
Actions by `gate5b-summary.yml` (run 50520551350 on G6-4r runs 49676351384 fy / 49676355053 xn and X0/X0r run 49195210269):
burn = Σ_gas Σ_p w_p Σ_t g·HR (MMBtu/yr), HR = the LP's heat rate (equal in both cases; only the gas price differs, constant
3.887 vs 7.00 $/MMBtu, so P2 applies exactly where the LP structure is equal). File `reports/gate5b-data/gas_burn.k4.txt`.

| run (k = 4 where clustered) | base `rts_gmlc_x` MMBtu/yr | `_hgas` MMBtu/yr | ratio | same periods | verdict |
|---|---|---|---|---|---|
| **X0** (judged) | 265,430,924.5 | 250,174,827.6 | 0.9425 | yes | **PASS** |
| X0r | 265,430,924.5 | 250,174,827.6 | 0.9425 | yes | PASS |
| X(16) | 266,867,058.3 | 251,701,334.3 | 0.9432 | yes (fuel price is constant, clustering identical) | reported ≤ base |
| FY(16) | 265,655,217.1 | 250,392,715.9 | 0.9425 | yes | reported ≤ base |

The 2026-12-19 summary run also rewrote `<case>.k4.q.txt` / `.health.txt` from only the three runs it was given (dropping the
FY12/X12 rows of the earlier tuning runs); those files were restored to the G6-4r version (summary run 49679889848) and the
run's inventory kept as `reports/gate5b-data/gas_burn.k4.inventory.md`. No Q-number changed.

**C6-9c `rep`/`tr` certificates (criterion; read in G6-9b).** New `gate5b-expansion.yml` `part=cert` (not part of `all`): one
full solve each, outputs kept, of `rts_gmlc_x_rep{2,4,7}` and `_tr{2,4,8}` at X(12) plus `rts_gmlc_x_pre15` at X(12) and X0; each
job prints `health_digest.py` (C1–C9, L1, UNEXPLAINED) and, for pre15, `g6_negctl.py` to its log and step summary.
**Run 50520549589** (dispatched 17:59Z). G6-9b reads it by dispatching `gate5b-summary.yml` with `runs` = 50520549589 (new step
writes `reports/gate5b-data/cert.health.txt`) or from the job logs.

The r2 LDES tie (above) is gone at X0: min (cost − rent)/cost = 1.95e-15 — still a numerical zero, so at full chronology too some
candidate sits exactly at its break-even with nothing built; no alternative optimum builds anything at positive margin. Noted for G6-10.

### C.2 Second half (G6-9b, verifier, 2026-12-20, scheduled session; main session, one Sonnet subagent for C6-3)

**C6-9c `rep`/`tr` certificates (criterion).** Actions run **50520549589** (`part=cert`, commit of 2026-12-19, F-0.7, HiGHS 1.16.0,
4-vCPU runner), each job's `health_digest.py` read from its log and re-collected by summary run **50658862342** into
`reports/gate5b-data/cert.health.txt`:

| run | job | rows × cols, nnz | solve s | checks pass/warn/fail | C1–C9 (10 rows) | L1 | UNEXPLAINED | verdict |
|---|---|---|---|---|---|---|---|---|
| rep2 X(12) (6 zones) | 155884746171 | 297,708 × 299,272, 858,714 | 79.4 | 38/1/0 | all pass | pass | 0 | **PASS** |
| rep4 X(12) (12 zones) | 155884746237 | 595,416 × 599,408, 1,719,156 | 267.7 | 38/1/0 | all pass | pass | 0 | **PASS** |
| rep7 X(12) (21 zones) | 155884746276 | 1,041,978 × 1,049,612, 3,009,819 | 853.9 | 38/1/0 | all pass | pass | 0 | **PASS** |
| tr2 X(12) (×2 candidates) | 155884746289 | 177,612 × 174,721, 520,589 | 36.4 | 38/1/0 | all pass | pass | 0 | **PASS** |
| tr4 X(12) | 155884746211 | 235,128 × 225,755, 704,781 | 111.0 | 38/1/0 | all pass | pass | 0 | **PASS** |
| tr8 X(12) | 155884746635 | 350,160 × 327,823, 1,073,165 | 494.2 | 38/1/0 | all pass | pass | 0 | **PASS** |

The one warn on every clustered run is `ts.fit` (12-period fit; expected, as on every X(12) run). **C6-9 criteria: all three met**
(negative control X(12) + X0, `_hgas` gas burn, `rep`/`tr` certificates).

**C6-9d X-family scoreboard baselines at (N, k) = (16, 4)** (written, `status=baseline`, `gate=6`; benchmarks §8 forward note A).
New step in `gate5b-summary.yml` (input `baselines=true`) runs `scripts/gate5b/g6_baselines.py`: `capex.scoreboard.run(X16, ref=X0,
gate="6")` per case, rows to `reports/scoreboard/<run_id>/scoreboard.csv` and appended once to `reports/scoreboard/history.csv`
(never overwritten; a re-run does not re-append). Summary run **50658862342** (runs: G6-4r fy 49676351384 / xn 49676355053, X0/X0r
49195210269, tuning + Gate 5b runs as listed in its inventory). Table `reports/gate5b-data/baselines.k4.md`:

| case | X(16) k = 4 run_id | rows | ref_source_id (X0) | M1.4 system (trimmed W1 / mean vs X0) |
|---|---|---|---|---|
| `rts_gmlc_x` | 2cb001d43ad44de29f378d01e2474289 | 229 | 9986633641364937801cc10b5aeedbad | 0.00346 |
| `_hgas` | 1c3d436fd3654a6ba8342e75ee7ee5bf | 229 | 2d931881e9db477896d23e9cf064f3f0 | 0.00203 |
| `_ret` | 74cb9c2f88104d37a46c96bf2a84de7e | 229 | b6c7574b4a684babb559f36c9d69a524 | 0.00314 |
| `_green` | de75a9e895264ea18c54c9129d0b4c37 | 229 | 977843fd428f491f93579c3ef8358234 | 0.00023 |
| `_green_cp` | 6acdb9bd230c472f9986ff94698cee3c | 58 | 38d9a842a0904087bb2f2b059a67d276 | 7.6e-05 (location `rts`, copper plate) |
| `_lcstor` | d1c0e3184c5b493cbb376a6e8b45df5b | 169 | none — no X0 (C6-1 time-out) | n/a (distance rows need a reference) |

`_x` M1.4 equals the `W1_trim(X, X0)/mean` the Q18 line of `rts_gmlc_x.k4.q.txt` prints for X(16) (0.003463), an independent check of the
scoreboard path against the verifier's Q-script. Smoke of the script locally on `T6_calendar` X(4) vs X0 (with and without X0; re-run
does not re-append). These are the first Gate 6 RTS baselines; the Gate 5 C(n\*) rows are unchanged (feature default off).

**C6-1 `_lcstor` X0 time-out (recorded; criterion met as "a recorded time-out").** Run 49195210269 job 151339462857 (2026-12-14
01:58:23–05:49:19 UTC, 3.85 h): the X0 step hit its 90-min limit (03:29:04 UTC) and the X0r step its 140-min limit (05:49:17 UTC); same
in Gate 5b run 48217635751 job 148009511669. So `_lcstor` has no X0: Q2/Q3/Q16/Q17r/Q19 for `_lcstor` stay **reported, not judged**
(gate-6.md §5), its baseline rows carry no `ref_source_id`, and Q3 on the other five is a range test where X0r finished (below).

**C6-7 `_hgas` renewable n-instability and ranges (reported).** Feature off (Gate 5b, `rts_gmlc_x_hgas.q.txt`): new MW by n

| tech | X(8) | X(12) | X(16) | X(24) | X0 |
|---|---|---|---|---|---|
| gas CC | 2,424.9 | 2,270.5 | 2,306.4 | 2,407.3 | 2,418.5 |
| gas CT | 369.3 | 487.0 | 459.7 | 616.2 | 754.4 |
| solar PV | 664.2 | 706.5 | 416.9 | 200.9 | 97.1 |
| wind | 0 | 317.6 | 258.9 | 0 | 0 |

With `ts.shoulder` k = 4 (`rts_gmlc_x_hgas.k4.q.txt`): X(12) CC 2,453.5 / CT 718.1 / PV 105.9, X(16) 2,364.3 / 807.3 / 105.9, no wind —
the renewable instability (PV 200–700 MW, wind 0–318 MW across n) disappears and PV sits at ~X0's 97 MW. Reading: without the
shoulder the under-represented peak was "bought" partly with daytime PV and wind; with it the peak goes to CT, as at X0. X0r build
ranges (run 49195210269, F-0.7 amdt 1 capped aux LPs): gas CC [2,402.3, NaN] around x\* 2,418.5; gas CT, solar PV, wind upper/lower
mostly NaN = aux solve hit its cap (max(30 s, 2× main)), so `unique = False` is "not proven unique", not "proven non-unique";
battery [0, 0.03] MW, LDES [0, NaN]. Per-zone non-uniqueness is therefore not resolved by the model's ranges (they are per tech over all
zones, DECISIONS 97(4)); a per-zone range needs the verifier's own LP and is left for G6-11 to decide (reported item, no criterion).

**C6-8 P5 values (criterion).** Slow run **50189432145** (`part=slow`, 2026-12-18; all three jobs success): P5 lines in each job log and
step summary — `_x` new MW 2,848.4 → 3,976.0 at load × 1.1; `_hgas` 3,781.7 → 5,216.6; `_lcstor` 2,894.6 → 3,976.0; direction holds on all
three (20 passed, 53 skipped per job; 27 / 42 / 96 min). The values are present and readable without the artifact (the session cannot open
artifact blobs; junit is xunit1 with `record_property`, DECISIONS 99(3)). **Met.**

**C6-2 ledger hand tables (reported; done).** The Gate 4/5 hand notes and the Gate 5 hand table moved from
`reports/performance-ledger.md` to `reports/performance-ledger-notes.md`; `capex.ledger.read_ledger` now parses the ledger (18 machine
rows; before: `ValueError: invalid literal for int() ... 'rows'`). Test `tests/test_g4_ledger_rows.py` reads the moved note from the
notes file and gains `test_ledger_parses_after_c6_2`.

**C6-3 §8 runtime study (reported; DECISIONS 89).** Full tables in `reports/gate6-data/c63-runtime.md` (Sonnet verifier subagent, from the
job logs of runs 48217635751, 49195210269, 50520549589; every number carries its job id; two values spot-checked by the main session).
Headlines:
- Machines: every Actions job 4 vCPU / ~16 GB, HiGHS 1.16.0, Python 3.12.16, Ubuntu 24.04.5 (= GitHub's public-repo standard runner);
  CPU model varies across jobs (seven AMD/Intel models), which adds noise to cross-job fits.
- Scaling t = a·nnz^b (solve, model default): periods n4–48 b = 1.34; with X0 1.57; zones (rep2/4/7) 1.99 (F-0.7 cert run 1.89);
  candidates (tr2/4/8) **3.41** (cert run 3.60); nodal transport 1.67. b > 1.5 (warn) on every dimension but periods n ≤ 48.
- Solver matrix: the code default is **presolve off** (`solver.py`, formulation §4) — gate-5b.md §8 calls "S1 presolve on" the default;
  wording mismatch for G6-10. Presolve on vs the code default: 2.77× / 2.36× / 1.50× / 1.66× / 1.43× faster (x12, hgas12, lcstor12, x24,
  rep7) — misses the ≥ 1.5×-on-every-run rule on rep7 (and lcstor12 by rounding); IPM±crossover slower; parallel = no change; PDLP slower and
  failed twice. No option qualifies by rule; owner question for G6-11.
- Targets: X(12) ≤ 60 s met on five cases, **`_lcstor` 118.9 s (79.4 s with presolve) missed**; X0 ≤ 60 min met on five (max `_ret` 2,447 s),
  `_lcstor` time-out; rep7 853.9–898 s vs 225 s (non-blocking warn); peak RSS 4,059 MiB on `_hgas` X0r (≤ 4 GB passes only if read as GiB);
  CI wall, LP build vs solve, per-stage splits, iteration counts: not in logs (not measured).
- C6-1 effect: X0r (ranges) finished after the fix on `_x` 5,721 s, `_ret` 4,961 s, `_hgas` 6,653 s, `_green` 1,002 s, `_green_cp` 5.3 s
  (before: 140-min step time-out on all but `_green_cp`). Correction: gate-5b-review §5 says range jobs "timed out at 60 min"; the X0r step
  limit was 140 min (60 min applied to `xn` jobs).

**Part C status.** Criteria C6-1 (recorded time-out), C6-3 health fail (G6-6), C6-8, C6-9 (negative control, gas burn, `rep`/`tr`
certificates): **met**. Reported: C6-2 done, C6-3 study, C6-7, X-family baselines written. Findings for G6-11: (i) `_lcstor` X(12) and X0
miss the §8 time targets (X0 never finishes) — `_lcstor` remains unjudged; (ii) candidates scale with b ≈ 3.4–3.6 (tr8 494 s);
(iii) presolve-on default question; (iv) RSS GiB/GB reading.

