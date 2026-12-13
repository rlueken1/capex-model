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
