# P30 — scaling probe on `_rep{2,4,7}`, `_tr{2,4,8}`, `_nodal` (Gate 5b §8 / Gate 6 C6-3, DRAFT, reported only)

Branch `prep`, 2026-12-23, builder role (scheduled run; STATUS AWAITING_OWNER_REVIEW on `gate-6`). **Reported only:** judged
timings are GitHub Actions (`reports/gate-6-evidence.md` C.2, C6-3). No `src/capex/` edit. Code and cases: `gate-6` at 88a761e
(F-0.7). Tool: `scripts/perf_probe.py` (P29) with two additions: `probe --set KEY=VALUE` (extra case switch, here
`tx.model=transport`; the tag goes into the record and file name) and `fit DIR --solver S` (t = a·nnz^b per dimension, flags);
a signal-killed child is now recorded as an error instead of crashing the parent. `scripts/perf_sizes_p30.py` gives rows/cols/nnz,
load and build time (no solve) for runs that timed out. Raw records: `reports/drafts/perf-scaling-p30/*.json`.

## Machine and method
Same cloud workspace class as P29: 2 vCPU Intel Xeon @ 2.10 GHz, 7.8 GB, HiGHS 1.16.0, Python 3.13, threads 1. X(12) staged as
`scripts/gate5_fullyear.py` (`ts.mode clustered`, `ts.n_periods 12`); nodal at n = 4/8/12. **One solve per point** (not median of
3: session budget), each in a fresh process, **330 s time-out** (CLAUDE.md: no solve over ~5 min in a session). Solvers: S2 = code
default (presolve off), S1 = presolve on (gate-5b §8 scaling solver). Nodal ran S1 only (S2 nodal X4 > 330 s).

## Results (local)
| run | rows × cols | nnz | build s | load+ts s | S2 solve s (it) | S1 solve s (it) | S1 speed-up | peak RSS MB (S2/S1) | health |
|---|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x X(12) (base) | 148,854 × 149,204 | 428,493 | 0.03 | 1.2 | 44.2 (132,650) | 13.4 (38,107) | 3.31× | 506 / 472 | warn (ts.fit) |
| rep2 X(12), 6 zones | 297,708 × 299,272 | 858,714 | 0.07 | 2.4 | 163.8 (294,208) | 62.4 (78,696) | 2.62× | 950 / 747 | warn (ts.fit) |
| rep4 X(12), 12 zones | 595,416 × 599,408 | 1,719,156 | 0.12 | 4.4 | > 330 | > 330 | – | – | – |
| rep7 X(12), 21 zones | 1,041,978 × 1,049,612 | 3,009,819 | 0.21 | 9.5 | > 330 | not run | – | – | – |
| tr2 X(12) | 177,612 × 174,721 | 520,589 | 0.03 | 1.3 | 61.1 (178,810) | 57.8 (55,974) | 1.06× | 590 / 527 | warn (ts.fit) |
| tr4 X(12) | 235,128 × 225,755 | 704,781 | 0.06 | 1.4 | 198.8 (256,548) | **> 330** | **< 0.60×** | 694 / – | warn (ts.fit) |
| tr8 X(12) | 350,160 × 327,823 | 1,073,165 | 0.07 | 1.6 | > 330 | not run | – | – | – |
| nodal dcpf X(4), 73 zones | 141,168 × 162,415 | 451,853 | 0.03 | 5.7 | > 330 | 124.4 (81,986) | > 2.7× | – / 575 | warn (ts.fit) |
| nodal dcpf X(8) | 282,288 × 324,559 | 903,448 | 0.06 | 5.5 | – | > 330 | – | – | – |
| nodal dcpf X(12) | 423,408 × 486,703 | 1,355,068 | 0.09 | 5.9 | – | not run | – | – | – |
| nodal transport X(4) | 106,320 × 141,391 | 347,885 | 0.02 | 4.7 | – | 54.0 (132,762) | – | – / 506 | warn (ts.fit) |
| nodal transport X(8) | ≈ 2× X(4) | ≈ 696,000 (interp.) | – | – | – | > 330 | – | – | – |
| nodal transport X(12) | 318,864 × 423,631 | 1,043,164 | 0.07 | 6.1 | – | not run | – | – | – |

"not run": a smaller run of the same family had already timed out. Rows/cols/nnz of every `rep`/`tr` run equal the Actions cert run
(evidence C.2) exactly. Objectives S1 = S2 on every pair (e.g. rep2 3,326.744; base 1,663.372, same simplex iteration count as P29,
132,650, so the base being 38 % slower than P29's 32.0 s is machine speed, not the LP). No health `fail`; the one warn is `ts.fit`.

## Scaling fits t = a·nnz^b (solve time)
| dimension | points used | b local (S2) | b local (S1) | b Actions (S2, C6-3) | flag b > 1.5 |
|---|---|---|---|---|---|
| periods (`rts_gmlc_x`, n 4–48; P29) | 7 | 1.37 (1.84 for n ≥ 12) | – | 1.34 (1.57 with X0) | warn for n ≥ 12 (local) |
| zones (base, rep2; rep4 > 330 s) | 2 (+1 bound) | **1.88** (rep4 bound ≥ 1.45) | **2.22** | 1.99 (cert run 1.89) | **warn** |
| candidates (base, tr2, tr4; tr8 > 330 s) | 3 (+1 bound) | **3.10** (tr8 bound ≥ 2.19) | 7.5 (2 pts; tr4 > 330 s) | 3.41 (cert run 3.60) | **warn** |
| nodal dcpf, n 4 → 8 | 1 (+1 bound) | – | ≥ 1.41 (bound) | not run (`_nodal` transport only) | likely, not proven |
| nodal transport, n 4 → 8 | 1 (+1 bound) | – | ≥ ≈ 2.6 (bound, interp. nnz) | 1.67 | **warn** (both) |

Bounds: b ≥ ln(330 / t_small) / ln(nnz_big / nnz_small) from a time-out. Two- or three-point fits on one machine with one solve each
are rough; Actions (4 vCPU, 3 points per dimension) stays the judged number.

## Findings
1. **b > 1.5 on every non-period dimension** (zones, candidates, nodal), consistent with Actions C6-3. Candidates are the worst
   (b ≈ 3.1 local, 3.4–3.6 Actions): doubling candidates ×2 (tr2, +21 % nnz) costs +38 % solve, ×4 (+64 % nnz) costs 4.5×.
   Simplex iterations grow faster than nnz on `tr` (132,650 → 256,548 for +64 % nnz); cost per iteration grows too.
2. **LP build is never the bottleneck:** build 0.02–0.21 s vs solve 13–330+ s everywhere; no "build > solve" flag. Load + `ts`
   (case read + aggregation) is the larger pre-solve stage: 9.5 s on rep7 and 4–6 s on the 73-zone nodal case (aggregation 3–4 s,
   ~12× the 3-zone base). Audit 5 s on nodal dcpf X(4). Write 3–6 s. All small beside the solve.
3. **New for the open presolve-default question (gate-6 review §5):** presolve on (S1) is 3.3× / 2.6× faster on base / rep2 but only
   **1.06× on tr2 and slower on tr4 (> 330 s vs 199 s with presolve off)**. Actions C6-3 measured the presolve matrix on
   x12/hgas12/lcstor12/x24/rep7 only, not on `tr`. On this machine S1 fails the §8 "≥ 1.5× on every run" rule on tr2 and tr4 as well
   as rep7 (Actions). Worth one Actions S1 run on `tr4`/`tr8` before any default change.
4. **Network formulation:** at equal n = 4, nodal dcpf solves 2.3× slower than nodal transport (124 vs 54 s, 30 % more nnz), and the
   nodal X(4) dcpf LP (452k nnz) takes 9× the time of the 3-zone base X(12) LP (428k nnz) — structure, not size, drives it. Nodal
   n ≥ 8 does not finish in 5.5 min here; nodal X(12) is an Actions-only run.
5. **Build degeneracy** (P29 finding 4) recurs: equal objective, different zone/tranche split between S1 and S2 on rep2
   (CC c1/c2 516/1,435 vs 1,151/800 MW) and tr2 (CT 873 MW in r3 vs r2). Build comparisons across solvers need ranges.
6. **Memory:** peak RSS ≤ 950 MB on every finished run (rep2 S2), far under 4 GB; timed-out runs not measured.
7. Zones (rep7, 3.0 M nnz) projected locally from b = 1.88: ≈ 44 · 7.0^1.88 ≈ 1,700 s S2 on this machine, vs 854 s measured on
   Actions — the 225 s `rep7` warn target (gate-5b §8) is missed either way.

## Not done / limits
One solve per point (not 3); local time-outs at 330 s leave only bounds for rep4/rep7/tr8/nodal n ≥ 8; nodal S2 not measured
(X4 > 330 s); periods dimension not re-run (P29 values). No owner question blocks the next gate item; finding 3 is input to the
pending presolve-default decision.
