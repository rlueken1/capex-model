# P35 — HiPO probe on `pjm_scale_synth` N_y = 4 (reported only)

Date 2026-12-25 UTC. Builder (Fable), branch `prep`. Workflow `.github/workflows/p35-hipo-probe.yml`, scripts `scripts/p35/`.
Runs **51684977364** and **51688317289** (the second repeats the first and adds the end-to-end `capex run` jobs).
Question (DECISIONS 127(1)): does HiGHS's HiPO interior-point solver solve the N_y = 4 LP faster than the 42.6 min IPX best,
and under the 30 min F7-R-1 bar?

## Verdict

**Yes.** HiPO + crossover solves the LP in 3.6–5.0 min on every runner tried, against 54.6–71.4 min for IPX on the same
machine and the same file (12–14x faster). Through the unchanged gate-8 `capex run`, with only the option `solver=hipo`,
the solve took **218 s (threads 1)** and **175 s (threads 4)**, status Optimal, health **pass** on all 43 rows, and
`z_total_usd_yr` = 389,723,477,830.0044, the same printed value as the G8-10 IPX runs. The 30 min bar is met with a margin
of about 8x on this case. No source build is needed: the HiPO dependencies are a published free wheel, `highspy-extras`.

## What was run

- LP: gate-8 `capex` build of `pjm_scale_synth_y4` (generated at run time), 830,004 rows, 950,208 columns, 2,494,068
  nonzeros; presolved 593,876 x 898,320. Written to MPS without a solve (`scripts/p35/export_mps.py`), same sha256 in all
  four jobs (`5c6a60bf…5002`). gate-8 was at `201505d` in the first run and `2ac731d` in the second.
- Binary: HiGHS **v1.16.1** (`ae2dc9e`) built from source with
  `cmake -DHIPO=ON -DFAST_BUILD=ON -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release` and `libopenblas-dev` from apt.
  `HIPO=ON` needs `FAST_BUILD=ON` and a BLAS; METIS, AMD and RCM come with the HiGHS source at this release (no separate
  METIS install was needed). Options: presolve on, feasibility tolerances 1e-9, seed 0; threads default unless stated.
- Reference Z (scaled LP objective): 292,532.8550395519 from run 51662232300 `profile_y4_ipm`. The binary prints 11
  significant digits, so its match is resolved to 3e-11 relative; the `capex run` rows compare all printed digits.

## Times (one sample per cell; github-hosted ubuntu-24.04, 4 vCPU, 16 GB)

| Run / job | CPU | Solve | Wall | IPM it. | Crossover it. | Objective vs Z (rel) | Status | Peak RSS |
|---|---|---|---:|---:|---:|---:|---|---:|
| 51684977364 same_runner | Xeon 8370C | HiPO, crossover on | 298 s | 113 | 135,481 | 1.5e-12 | Optimal | 2.47 GiB |
| | | IPX, crossover on (control) | 4,284 s | 117 | 129,129 | 1.5e-12 | Optimal | 1.07 GiB |
| 51688317289 same_runner | Xeon 8573C | HiPO, crossover on | 278 s | 113 | 135,481 | 1.5e-12 | Optimal | 2.47 GiB |
| | | IPX, crossover on (control) | 3,275 s | 117 | 129,129 | 1.5e-12 | Optimal | 1.07 GiB |
| 51684977364 hipo_variants | Xeon 6975P-C | HiPO, crossover off | 242 s | 117 | none | 1.06e-9 | Optimal | 2.46 GiB |
| | | HiPO, crossover on, threads 1 | 240 s | 113 | 135,481 | 1.5e-12 | Optimal | 2.13 GiB |
| | | HiPO, crossover on | 244 s | 113 | 135,481 | 1.5e-12 | Optimal | 2.47 GiB |
| 51688317289 hipo_variants | EPYC 9V74 | HiPO, crossover off | 214 s | 117 | none | 1.06e-9 | Optimal | 2.46 GiB |
| | | HiPO, crossover on, threads 1 | 217 s | 113 | 135,481 | 1.5e-12 | Optimal | 2.13 GiB |
| | | HiPO, crossover on | 231 s | 113 | 135,481 | 1.5e-12 | Optimal | 2.47 GiB |
| 51688317289 capex_run_hipo | EPYC 9V74 | `capex run`, highspy 1.16.0 + extras, threads 1 | 218 s solve | 113 | 135,481 | Z_total identical | Optimal, health pass | 2.28 GiB |
| 51688317289 capex_run_hipo_par4 | EPYC 9V45 | same, parallel on, threads 4 | 175 s solve | 113 | 135,481 | Z_total identical | Optimal, health pass | 2.74 GiB |

Readings:
- HiPO takes about the same number of iterations as IPX (112 + 1 against 117); the gain is time per iteration (about 2 s
  against 28–37 s). HiPO log: augmented system chosen ("AS preferred (NE failed)"), analyse 10 s, fill-in 5.07, factor
  2.3e7 nonzeros.
- Crossover costs nothing measurable (HiPO on 240–298 s, off 214–242 s) and is needed: without it the objective is 1.06e-9
  off (just outside the 1e-9 bar) and there is no basis, which the `basis_valid` health check requires.
- Threads make little difference at this size (HiPO used 2 of 4 by default; threads 1 is as fast on the binary).
- Memory is 2.3x IPX (2.5 against 1.1 GiB), far inside the 16 GB runner.
- The IPX control on the v1.16.1 binary was slower (54.6 and 71.4 min) than the G8-10 highspy 1.16.0 runs (33.0–54.3 min).
  That is within the runner spread already recorded (±25 %) plus a different CPU; it does not change the verdict.

## Wiring `capex` would need (not done here; no `src/` change)

1. `requirements-ci.txt`: add `highspy-extras==1.16.0` (wheel `manylinux_2_28_x86_64`, 7.1 MB, licence Apache-2.0 AND
   BSD-3-Clause, no further dependencies). `pip install "highspy[extras]==1.16.0"` resolves to it. The plain 1.16.0 and
   1.16.1 wheels reject `solver=hipo` ("features unavailable: amd, blas, metis, qdldl, rcm"), which is what DECISIONS 127
   saw. A `pip install` of the HiGHS source with `HIPO=ON` passed as a CMake define did not enable HiPO either.
2. Case or command line: `solver.options.solver: hipo`, `run_crossover: on`. `solver` is already an F-0.6 key and the
   value passes straight through `capex.solver`; nothing else changed in the two `capex run` jobs.

## Not checked — for the gate item that adopts this

- **Same vertex?** HiPO's crossover does 135,481 pushes against IPX's 129,129, so the basis it ends on may differ. Z_total
  and the health report agree, but `capacity.csv` and prices were not compared (this session cannot download Actions
  artifacts, and the probe uploads none). If the LP has alternative optima the builds could differ at equal cost.
- **C1–C9 / the G8-10 judge** were not run on the HiPO output; only the health report was read.
- **`solver=ipm` changes meaning once the extras are installed.** On the HiPO-enabled binary, `solver=ipm` ran HiPO, not
  IPX (2-row test LP). Not tested on the wheel + extras, but if it behaves the same, every case that sets `solver: ipm`
  (including the committed `pjm_scale_synth_y1`) would silently switch solver when `highspy-extras` is added to the
  environment. Pin such cases to `ipx` or `hipo` explicitly in the same change.
- **Stage timers.** `capex` reported `crossover` 7.55 s and 5.7 s from the HiPO log; its log parser was written for IPX
  output, so treat that field as unverified under HiPO.
- **Other cases and sizes.** One LP only. N_y = 6 (IPX 9,403 s, DECISIONS 128), the nodal and X-family cases, and
  non-Linux platforms (wheel availability) were not tried.
- One sample per cell; no repeat on the same machine.

## Recommendation

Adopt HiPO as the interior-point solver for the large multi-year cases in a gate item of its own: add the pinned
`highspy-extras`, set `solver: hipo` on `pjm_scale_synth`, re-run the G8-10 stress job and judge at N_y = 4 and 6, and have
the verifier compare builds and prices against the IPX run. That would close the F7-R-1 carry (DECISIONS 127(1)) well
before Gate 20. Owner decision needed only on adding the dependency (free, open source; DECISIONS 26 is respected).
