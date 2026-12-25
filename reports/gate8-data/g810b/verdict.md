# G8-10b verifier verdict: HiPO vs IPX on `pjm_scale_synth` (run 51698756876, gate-8 @54def71)

Verifier output of `scripts/g8/g810b_compare.py` on the raw job summaries in this folder (read directly; zone and tech from
`cases/pjm_scale_synth_y1/resources.csv`). Criteria: gate-8.md section 7 F7-R-1 (N_y = 4 solve <= 30 min on the Actions
runner with a per-case HiGHS option set that keeps every health check and C1-C9) and DECISIONS 137 (Z rel <= 1e-9;
build differences only where the LP is degenerate; C1-C9 on each run). Thresholds are the spec numbers.

## Verdict

| check | result |
|---|---|
| F7-R-1: N_y = 4 HiPO solve <= 30 min, health and C1-C9 kept | **PASS** (212 s and 250 s on two runners; 42/42 health, 9/9 certificate checks, 320/320 certificate rows) |
| N_y = 6 HiPO (reported, not part of the criterion) | PASS against the same limit (737 s = 12.3 min; 42/42; 480/480 rows; peak 3.61 GiB < 4.0 warn) |
| HiPO = IPX optimum, N_y = 1 | **PASS**: Z rel 0, same vertex (builds max rel 2e-16), price hash equal |
| HiPO = IPX optimum, N_y = 2 | **PASS**: Z rel 0, same vertex (builds max rel 2e-15), price hash equal |
| HiPO = IPX optimum, N_y = 4, 6 | **NOT RUN** in this workflow (no IPX job at N_y = 4 or 6) |

No degenerate-vertex difference appeared: at N_y = 1 and 2 both solvers end on the same vertex after crossover, so no
explanation file was needed and none was used.

## What is and is not shown

- HiPO really ran (not an alias of IPX): interior-point iterations differ (N_y = 1: 96 vs 89; N_y = 2: 131 vs 106) and
  solve time is 2.8x and 3.5x lower (43 vs 122 s; 191 vs 671 s), on the same CPU model.
- N_y = 4 and 6 optimality rests on each HiPO run's own evidence, which does not need IPX: strong duality (C1 rel gap
  1e-15 and 4e-15), money closure (C6 rel 1e-15 and 3e-15), every per-column certificate row, all health checks.
  The N_y = 4 repeat on another CPU gives the identical Z, builds and price hash.
- Not shown here: builds and prices of HiPO vs IPX at N_y = 4 (DECISIONS 137 has Z rel 1.5e-12 from the P35 probe only).
  To close it: one IPX job at N_y = 4 (about 55-70 min, over the 30 min limit by design), then
  `python scripts/g8/g810b_compare.py y4_hipo_run<R>.json y4_ipx_run<R>.json`.
- Health rows: 42 per run here; DECISIONS 137 quotes 43/43 for the probe. The row sets of the HiPO and IPX runs in this
  run are the same; the 42 vs 43 difference against the probe is not explained by this verdict.
- Runners differ between jobs (Intel Xeon 6975P-C, AMD EPYC 9V74); times are per runner, margin to the limit is > 7x at N_y = 4.

## F7-R-1 rows (`--single`)

- pjm_scale_synth_y4 N_y = 4 hipo: solve 212 s (3.5 min) (limit 30 min), health 42/42, C1-C9 11/11 -> **PASS**
- pjm_scale_synth_y4 N_y = 4 hipo: solve 250 s (4.2 min) (limit 30 min), health 42/42, C1-C9 11/11 -> **PASS**
- pjm_scale_synth_y6 N_y = 6 hipo: solve 737 s (12.3 min) (limit 30 min), health 42/42, C1-C9 11/11 -> **PASS**

## HiPO vs IPX

### pjm_scale_synth_y1 N_y = 1: hipo (a) vs ipx (b) -> **PASS**

| run | solver | Z | solve s | health | C1-C9 |
|---|---|---|---|---|---|
| a 51698756876/y1_hipo | hipo | 1.338778692e+11 | 43 | 42/42 ok | 11/11 pass |
| b 51698756876/y1_ipx | ipx | 1.338778692e+11 | 122 | 42/42 ok | 11/11 pass |

- Z rel diff: 0.000e+00 (limit 1e-09)
- builds max rel diff: resource x vintage 2.124e-16, tech system-wide 0.000e+00 (limit 1e-06)
- price hash equal: yes
- note: same vertex: builds by resource x vintage within 1e-06 (max rel 2.12e-16)

### pjm_scale_synth_y2 N_y = 2: hipo (a) vs ipx (b) -> **PASS**

| run | solver | Z | solve s | health | C1-C9 |
|---|---|---|---|---|---|
| a 51698756876/y2_hipo | hipo | 2.391758784e+11 | 191 | 42/42 ok | 11/11 pass |
| b 51698756876/y2_ipx | ipx | 2.391758784e+11 | 671 | 42/42 ok | 11/11 pass |

- Z rel diff: 0.000e+00 (limit 1e-09)
- builds max rel diff: resource x vintage 1.570e-15, tech system-wide 0.000e+00 (limit 1e-06)
- price hash equal: yes
- note: same vertex: builds by resource x vintage within 1e-06 (max rel 1.57e-15)

## N_y = 4 HiPO repeat (same solver, two runners; reproducibility only)

### pjm_scale_synth_y4 N_y = 4: hipo (a) vs hipo (b) -> **PASS**

| run | solver | Z | solve s | health | C1-C9 |
|---|---|---|---|---|---|
| a 51698756876/y4_hipo | hipo | 3.897234778e+11 | 212 | 42/42 ok | 11/11 pass |
| b 51698756876/y4_hipo_rep | hipo | 3.897234778e+11 | 250 | 42/42 ok | 11/11 pass |

- Z rel diff: 0.000e+00 (limit 1e-09)
- builds max rel diff: resource x vintage 0.000e+00, tech system-wide 0.000e+00 (limit 1e-06)
- price hash equal: yes
- note: both runs report solver = hipo: not a HiPO vs IPX comparison
- note: same vertex: builds by resource x vintage within 1e-06 (max rel 0.00e+00)
