# P29 — performance baseline on the cloud workspace (Gate 5b §8, DRAFT, reported only)

Branch `prep`, 2026-12-02, builder role (scheduled run; `G5b-3` was claimed by another run). **Reported only:** gate-5b §8
judges timings on GitHub Actions; these numbers are the local baseline. No `src/capex/` edit. Raw per-run records:
`reports/drafts/perf-baseline-5b/*.json`; tool: `scripts/perf_probe.py` (`probe`, `table`, `machine`).

## Machine record
2 vCPU Intel Xeon @ 2.10 GHz, 7.84 GB RAM, Linux 6.18 x86_64 (glibc 2.39), Python 3.13.18, HiGHS 1.16.0 (highspy), threads 1
except S1p. Not GitHub Actions.

## Method
`rts_gmlc_x` (P15 redesign, as on `gate-5b`) staged exactly as `scripts/gate5_fullyear.py` X(n): F-0.5 variant,
`ts.mode: clustered`, `ts.n_periods: n`. One fresh process per (n, solver, repeat); median of 3 (1 when wall > 5 min, as §8).
Stages timed in-process: load (case read + validation), ts (aggregation inside `load_case`, timed by wrapping
`capex.ts.apply`), LP build (`build_lp`), solve (HiGHS `getRunTime`), audit (`health_report`), write (output tables).
Peak RSS = `VmHWM` after each stage (table shows the max). The solve copies `capex.solver.HighsSolver` (same default options
merge) only to read HiGHS iteration counts. Solver options (gate-5b §8 labels; **S2 = model default**, presolve off,
DECISIONS 25/81(5)): S1 dual simplex + presolve on; S1p S1 + `parallel: on`, threads 2; S3 IPM + crossover; S4 IPM, no
crossover (no basis: audit skipped, timing only); S5 PDLP (report only, audit skipped). X0 not run locally (Actions: 20 min).

## Results
| case | n | solver | rows | cols | nnz | k | load s | ts s | build s | solve s | audit s | write s | wall s | peak RSS MB | simplex it | ipm it | xover it | objective | status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| rts_gmlc_x | 4 | S2 | 50358 | 50084 | 145024 | 3 | 0.56 | 0.24 | 0.01 | 8.98 | 0.28 | 1.77 | 12.6 | 330 | 45127 | 0 | 0 | 1.643025e+03 | Optimal |
| rts_gmlc_x | 8 | S2 | 99606 | 99644 | 286582 | 3 | 0.61 | 0.24 | 0.02 | 40.48 | 0.37 | 2.20 | 44.7 | 408 | 92036 | 0 | 0 | 1.677190e+03 | Optimal |
| rts_gmlc_x | 12 | S1 | 148854 | 149204 | 428493 | 3 | 0.58 | 0.24 | 0.02 | 10.48 | 0.44 | 2.35 | 14.9 | 473 | 38107 | 0 | 0 | 1.663372e+03 | Optimal |
| rts_gmlc_x | 12 | S2 | 148854 | 149204 | 428493 | 3 | 0.58 | 0.26 | 0.02 | 32.01 | 0.44 | 2.47 | 36.8 | 532 | 132650 | 0 | 0 | 1.663372e+03 | Optimal |
| rts_gmlc_x | 12 | S1p | 148854 | 149204 | 428493 | 3 | 0.60 | 0.24 | 0.02 | 10.59 | 0.47 | 2.31 | 14.8 | 472 | 38107 | 0 | 0 | 1.663372e+03 | Optimal |
| rts_gmlc_x | 12 | S3 | 148854 | 149204 | 428493 | 3 | 0.59 | 0.24 | 0.02 | 13.42 | 0.48 | 2.49 | 18.0 | 471 | 0 | 52 | 5506 | 1.663372e+03 | Optimal |
| rts_gmlc_x | 12 | S4 | 148854 | 149204 | 428493 | 3 | 0.66 | 0.26 | 0.02 | 13.16 | – | – | 14.9 | 278 | 0 | 49 | 0 | 1.663372e+03 | Optimal |
| rts_gmlc_x | 12 | S5 | 148854 | 149204 | 428493 | 1 | 0.61 | 0.25 | 0.02 | 92.91 | – | – | 94.5 | 266 | 0 | 0 | 0 | 1.663372e+03 | Optimal |
| rts_gmlc_x | 16 | S2 | 198102 | 198764 | 569926 | 3 | 0.65 | 0.25 | 0.03 | 34.85 | 0.50 | 2.66 | 39.9 | 626 | 182014 | 0 | 0 | 1.660643e+03 | Optimal |
| rts_gmlc_x | 24 | S1 | 296598 | 297884 | 854871 | 3 | 0.64 | 0.25 | 0.05 | 49.84 | 0.65 | 3.21 | 55.6 | 648 | 98066 | 0 | 0 | 1.670567e+03 | Optimal |
| rts_gmlc_x | 24 | S2 | 296598 | 297884 | 854871 | 3 | 0.61 | 0.25 | 0.05 | 97.42 | 0.66 | 3.46 | 103.3 | 816 | 287865 | 0 | 0 | 1.670567e+03 | Optimal |
| rts_gmlc_x | 24 | S1p | 296598 | 297884 | 854871 | 3 | 0.62 | 0.26 | 0.05 | 49.99 | 0.64 | 3.30 | 55.8 | 651 | 98066 | 0 | 0 | 1.670567e+03 | Optimal |
| rts_gmlc_x | 24 | S3 | 296598 | 297884 | 854871 | 3 | 0.69 | 0.26 | 0.05 | 47.90 | 0.65 | 3.35 | 53.8 | 652 | 0 | 60 | 11660 | 1.670567e+03 | Optimal |
| rts_gmlc_x | 24 | S4 | 296598 | 297884 | 854871 | 3 | 0.61 | 0.25 | 0.04 | 50.16 | – | – | 51.9 | 408 | 0 | 58 | 0 | 1.670567e+03 | Optimal |
| rts_gmlc_x | 32 | S2 | 395094 | 397004 | 1137984 | 3 | 0.65 | 0.25 | 0.06 | 150.28 | 0.85 | 3.86 | 156.9 | 896 | 374324 | 0 | 0 | 1.666924e+03 | Optimal |
| rts_gmlc_x | 48 | S2 | 592086 | 595244 | 1706357 | 1 | 0.68 | 0.26 | 0.10 | 358.91 | 1.18 | 5.31 | 367.5 | 1269 | 582530 | 0 | 0 | 1.668340e+03 | Optimal |

Objectives agree across all solvers to ≤ 4e-9 relative (S4 1663.372189 vs 1663.372185 at n = 12). Every audited run ends
health `warn` from `ts.fit` only (fit tolerances at small n; no `fail`). S2 X(12) builds match the P15 record exactly
(CC r1 975.4 MW, CT r1 755.0 + r3 1,118.1 MW). Presolve/crossover times were not in the HiGHS log lines the probe parses
(left blank); PDLP iteration count not exposed by this highspy build (shows 0).

## Findings
1. **Scaling (S2, periods):** fit t = a·nnz^b over n = 4…48 gives **b = 1.37**; over n ≥ 12 only, **b = 1.84 > 1.5 → flag**
   (§8 warn). Simplex iterations scale ~linearly (b = 1.04), so the super-linearity is cost per iteration. Timing is not
   monotone in n (X8 40.5 s > X12 32.0 s > X16 34.9 s).
2. **LP build is not the bottleneck:** build 0.01–0.10 s vs solve 9–359 s at every n; load + ts ≈ 0.85 s, write 1.8–5.3 s
   (write > build; audit 0.3–1.2 s). No "build > solve" flag.
3. **Solver matrix:** S1 (presolve on) is **3.05× faster** than S2 at n = 12 (10.5 vs 32.0 s) and **1.95×** at n = 24
   (49.8 vs 97.4 s) — passes the §8 ≥ 1.5× screen on this machine; S3 2.4×/2.0×; S1p = S1 (parallel adds nothing on 2 vCPU);
   S4 no faster than S3 (crossover cheap here); S5 PDLP 2.9× slower than S2. A default change still needs Actions medians,
   C1–C9 (G5b-4a) and builds inside the default's build ranges (G5b-4b) — owner decides.
4. **Build degeneracy (matters for §8's build-range rule and G5b-4b):** at equal objective the **zonal split of builds
   differs by solver** while tech totals do not: n = 12 all give CC 975.4 MW + CT 1,873.0 MW, but S2 puts CT in r1/r3, S1 in
   r2, S3 spreads CC and CT over all three zones; n = 24 likewise (S1/S2/S3 differ by zone). So build ranges per tech-zone
   will be wide on `rts_gmlc_x`; comparing builds by zone across solvers or n (Q3/Q15) needs the range, not the point.
5. **Memory:** peak RSS 330 MB (n = 4) → 1,269 MB (n = 48), far below the 4 GB §8 target.
6. **Targets (local, not judged):** X(n\*=12) S2 32 s ≤ 60 s; X(24) 97 s and X(48) 359 s would exceed 60 s if n\* moved up in
   the re-sweep — relevant for the G5b-6 n = 8/12/16/24 decision.

## For later items
P30 reuses `scripts/perf_probe.py probe <case>` on `_rep{2,4,7}`, `_tr{2,4,8}` and `_nodal` (needs G5b-2b cases on `prep` or
run from `gate-5b`). G5b-4c (`solver.*` passthrough) and G5b-6c can call the same tool on Actions.
