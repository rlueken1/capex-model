# G9-8d: warm start from a stored basis (formulation 7.3.16 D.2)

**Local, not judged.** Cloud workspace, 2 cores, 7 GB, HiGHS 1.16.0, dual simplex, 1 thread per solve, 2026-12-26. One run each; the
machine was shared with another job, so times move by tens of percent (iterations do not). `res_run.py run ... --warm-from`,
compared with `scripts/g9/warm_compare.py`. "solve" of a warm run includes reading and fitting the basis.

## The first draft of the rule (family label and index ids, no twin labels) — superseded

| pair | rows matched | iterations cold → warm | solve s cold → warm | total s cold → warm | Z relative difference |
|---|---|---|---|---|---|
| `rts_gmlc_x_lcstor_1z_res` 12 periods, S1 from off, monolithic | 78,136 of 111,832 (69.9 %) | 37,561 → 44,514 | 14.8 → 28.9 (**slower**) | 22.3 → 36.2 | 0 |
| `rts_gmlc_res` full year, S1 from off, monolithic | 623,664 of 992,592 (62.8 %) | 185,235 → 189,027 | 55.2 → 54.4 | 84.3 → 82.4 | 1.5e-16 |
| the same by blocks (122 blocks, 2 workers) | same | 184,080 → 172,145 | 8.1 → 8.3 | 36.5 → 32.9 | 4.5e-16 |
| `rts_gmlc_x_lcstor_1z_res` FY(12) S1, +1 MW from its base run, monolithic | 904,752 of 904,752 | 227,273 → 100 | 38.7 → 2.3 | 54.6 → 18.1 | 1.8e-16 |
| the same by blocks | same | 227,101 → 104 | 4.3 → 2.1 | 22.1 → 18.2 | 1.8e-16 |

The ±1 MW use works. **Reserves on from off gains nothing**, because no `res_head` row is matched: with reserves on, the `gen_max` rows
of eligible units are relabelled `res_head` (7.3.5), a label the off basis does not have. They become basic by default, so the
binding capacity limits of all eligible units are lost.

## With twin labels — the rule as amended and built (D.2 item 2, DECISIONS 163): `res_head` and `gen_max` as one row family when fitting

(Measured on the builder's scratch copy before the rule was adopted; the committed code is that copy.)

An element of `res_head` missing in the source takes the stored status of `gen_max` at the same index, and the reverse.

| pair | rows matched | iterations cold → warm | solve s cold → warm | total s cold → warm | Z relative difference |
|---|---|---|---|---|---|
| `rts_gmlc_x_lcstor_1z_res` 12 periods, S1 from off, monolithic | 102,328 of 111,832 (91.5 %) | 37,561 → 4,778 | 14.8 → 1.3 | 22.3 → 7.9 | 0 |
| `rts_gmlc_res` full year, S1 from off, monolithic | 966,240 of 992,592 (97.3 %) | 185,235 → 36,419 | 55.2 → 6.4 | 84.3 → 26.5 | 1.5e-16 |
| the same by blocks | same | 184,080 → 55,195 | 8.1 → 4.8 | 36.5 → 26.2 | 0 |

4,778 is the iteration count of the formulation lead's probe (D.2, first measurement). The probe did this without saying so: it copied
the whole `gen_max` row span of the off LP, which holds the `res_head` rows, and counted only the rows still named `gen_max`.

## Equality

In every pair of both tables: no energy or reserve price differs by more than 1e-6 $/MWh, in unique or in tied hours; health statuses
equal check by check; no UNEXPLAINED hour.

The judged run (free builds of `rts_gmlc_x_lcstor_1z_res` at its own time structure, about 460 s cold on Actions) was not run here;
it is in workflow part `warm`.

## Actions, part `warm` (run 52047650264, commit ac265f4; read from the job logs 2026-12-27) — the judged machine

Cold and warm run on the same runner; "source" is the run whose basis is used.

| pair | simplex iterations cold → warm | solve s cold → warm | total s cold → warm | warm total ÷ source total | Z^net relative difference |
|---|---|---|---|---|---|
| `rts_gmlc_x_lcstor_1z_res` expansion, own time structure, S1 from off (off: solve 234 s, total 249 s) | 389,404 → 40,953 | 506 → 31.7 | 527 → 52.0 | 0.21 | 1.4e-16 |
| `rts_gmlc_res` full year, S1 from off, monolithic (off: 4.07 / 18.1 s) | 185,235 → 36,419 | 35.7 → 5.17 | 56.2 → 25.6 | 1.41 | 1.5e-16 |
| the same by blocks, 4 workers (off: 2.95 / 16.1 s) | 184,080 → 55,195 | 3.78 → 3.10 | 22.2 → 21.4 | 1.33 | 0 |
| `rts_gmlc_x_lcstor_1z_res` FY(12) S1, +1 MW from its base run, monolithic | 227,273 → 100 | 40.5 → 2.59 | 61.7 → 23.4 | 0.38 | 0 |
| the same by blocks | 227,101 → 104 | 3.15 → 2.32 | 17.8 → 17.0 | 0.96 | 0 |

In all five pairs: no energy or reserve price differs in unique or tied hours (largest difference 4.4e-11 $/MWh), health equal check by
check (51 / 51 pass on the expansion case, 58 priced reserve hours both ways), warm start used, no fallback.
Reading: the expansion run with reserves, started from its reserves-off twin, takes 52 s against 527 s cold (0.21 × the off run's total;
cold it was 2.12 ×). By blocks the gain is small because the block solve is already about 3 s.
