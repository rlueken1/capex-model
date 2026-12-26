# G9-8c: full-year runs solved block by block

Local measurements, 2 cores, 7 GB, HiGHS 1.16.0, dual simplex, 1 thread per solve, 2 worker processes, 2026-12-26.
`scripts/g9/res_run.py run ... --blocks off` (monolithic) against `--blocks auto` (122 blocks of 3 days), compared with
`scripts/g9/block_compare.py`. "solve" by blocks is the wall time of the whole route: partition, worker start, all block solves, stitching.
FY(12) = builds of the case's own 12-period run fixed, full chronology, `storage.inter_period: flagged`.

| run | rows | solve s, monolithic | solve s, blocks | solve ratio | total s, monolithic | total s, blocks | total ratio |
|---|---|---|---|---|---|---|---|
| `rts_gmlc_res`, reserves off | 966,240 | 5.9 | 3.1 | 1.9 | 20.0 | 19.1 | 1.05 |
| `rts_gmlc_res`, S1 defaults | 992,592 | 48.7 | 4.3 | 11.2 | 70.3 | 24.7 | 2.9 |
| `rts_gmlc_x_lcstor_1z` FY(12) (not pooled) | 1,247,328 | 8.2 | 4.1 | 2.0 | 24.4 | 17.5 | 1.4 |
| `rts_gmlc_x_lcstor_1z_res` FY(12), reserves off | 878,400 | 4.9 | 3.0 | 1.6 | 17.1 | 14.7 | 1.2 |
| `rts_gmlc_x_lcstor_1z_res` FY(12), S1 defaults | 904,752 | 45.7 | 4.3 | 10.6 | 67.4 | 22.5 | 3.0 |

DECISIONS 161 measured 5.4 / 19.0 (off) and 45.2 / 65.1 (S1 defaults) for the monolithic `rts_gmlc_res`. With reserves on, solving the
blocks one after another takes 4.1 s in all: the gain comes mostly from the smaller LPs, not from the second core. S1 against off, both by
blocks: solve 1.4 x, total 1.3 x (monolithic: 8.2 x and 3.5 x). A second set of runs, made while another job used the machine, gave
52.7 s against 11.2 s (S1) and 7.1 s against 6.0 s (off): the numbers move with the load. The largest process drops from 2.1 to 1.0 GB (S1);
each worker peaks at about 135 MB on top of that. What is left of the total is audit (6 s) and writing (the largest part).

## Equality

| run | Z relative difference | largest energy price difference, $/MWh | largest reserve price difference | generation share by technology | health, both | UNEXPLAINED, both |
|---|---|---|---|---|---|---|
| `rts_gmlc_res`, off | 1.5e-16 | 3.6e-15 | - | 0 | 36 pass | 0 |
| `rts_gmlc_res`, S1 | 1.5e-16 | 3.6e-15 | 0 | 0 | 48 pass | 0 |
| `rts_gmlc_x_lcstor_1z` FY(12) | 1.6e-15 | 1.1e-14 | - | 2.1e-05 | 35 pass | 0 |
| `rts_gmlc_x_lcstor_1z_res` FY(12), off | 6.9e-16 | 1.1e-14 | - | 2.1e-05 | 36 pass | 0 |
| `rts_gmlc_x_lcstor_1z_res` FY(12), S1 | 3.5e-16 | 1.1e-14 | 4.2e-15 | 9.6e-06 | 48 pass | 0 |

Hourly dispatch is not unique (units and storage tied in cost), so some hours differ between the two solutions. Every stitched
solution was checked against the full LP: primal infeasibility at most 2e-14, dual infeasibility at most 2e-15 (scaled units),
relative gap between primal and dual objective at most 1e-13. It is therefore an optimum of the same LP. What follows the vertex differs
too: price-setter names in tied hours (class changed in 21 to 84 zone-hours), water values and storage state in tied hours, flows on a
loop, and the split of cost and revenue between tied units (at most about 1.1e5 $/yr per unit, the same in both columns).

## When it does not apply

| run | solved as | reason printed |
|---|---|---|
| `rts_gmlc_x_lcstor_1z` FY(12) with 100 MW / 10,000 MWh `ldes_100h` written into the fleet | monolithic | rows st_link, st_link_hi, st_link_lo through columns soc_b couple 122 periods |
| `rts_gmlc` mode `full` (R0 of C9-2, `storage.inter_period: all`) | monolithic | the same rows (the existing battery is linked) |
| any run with free builds | monolithic | rows gen_max, ... through columns x, xP, xE ... |

The 12-period runs of `_lcstor_1z` and `_lcstor_1z_res` build no `ldes_100h`; X(16) was not run here, and a fleet that builds it stays monolithic.
## Actions (run 51998154082, commit e7b2177, 4 workers, read from the job logs)

| run | solve s, monolithic | solve s, blocks | total s, monolithic | total s, blocks | peak RSS MB | Z relative difference | prices that differ |
|---|---|---|---|---|---|---|---|
| `rts_gmlc_res`, reserves off | 5.29 | 3.98 | 22.7 | 20.4 | 1,646 → 765 | 1.5e-16 | 0 of 26,352 |
| `rts_gmlc_res`, S1 defaults | 31.1 | 3.26 | 47.8 | 19.4 | 2,037 → 948 | 1.5e-16 | 0 of 26,352 (energy and reserve) |
| `rts_gmlc_x_lcstor_1z_res` FY(12), reserves off | 4.07 | 3.49 | 19.3 | 17.8 | 1,659 → 689 | 5.2e-16 | 0 of 8,784 |
| `rts_gmlc_x_lcstor_1z_res` FY(12), S1 defaults | 29.2 | 3.24 | 43.3 | 17.0 | 1,952 → 809 | 3.5e-16 | 0 of 8,784 (energy and reserve) |

Every pair: "solved as monolithic | blocks, 122 blocks, 4 workers"; health counts equal (48 / 36 pass). The FY(12) S1 run has 90 priced reserve hours.
