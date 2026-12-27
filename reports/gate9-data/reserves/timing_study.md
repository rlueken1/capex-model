# G9-8 part A: reserves timing study

All numbers are **local 2-core measurements** (7 GB box, HiGHS 1.16.0, 1 thread unless said, one heavy job at a time).
Actions timing decides the gate criterion (gate-9.md C9-5: S1 <= 2 x time and <= 1.6 x size, memory <= 5 GiB).
`_res` here is the S1 set (spin_up, curve O2). S3 was not measured.

## Finding

The solve is the slow stage. LP build is about 1 s. The cause is in the LP as formulated, not in the Python assembly:
with reserves on, the `g_max` row of an eligible unit becomes `res_head` (`g + q - avail x <= avail K0`). For a unit with
`x` fixed at 0 the `gen_max` row is a singleton that presolve turns into a bound; `g + q <= avail K0` cannot be removed.
`res_q` also has zero cost, so where reserve is not scarce there are many tied optima (dual simplex iterations 57k -> 194k).

A second, smaller cause was in our code (audit) and is fixed, see below.

## LP sizes

| case | rows | cols | nnz | presolved rows / cols / nnz |
|---|---|---|---|---|
| rts_gmlc | 1,405,440 | 1,440,732 | 3,975,461 | not recorded |
| rts_gmlc_res | 1,958,832 | 2,125,884 | 6,347,141 | not recorded |
| rts_gmlc_x_lcstor_1z | 1,405,816 | 1,397,174 | 4,004,969 | 208,136 / 445,438 / 968,966 |
| rts_gmlc_x_lcstor_1z_res | 1,845,016 | 1,915,430 | 5,919,881 | 733,024 / 1,163,574 / 2,919,786 |

Ratios rows / cols / nnz: rts_gmlc 1.39 / 1.48 / 1.60; lcstor_1z 1.31 / 1.37 / 1.48.
Presolved (lcstor_1z): 3.5 x rows, 2.6 x cols, 3.0 x nnz. Matrix range of the presolved `_res` LP is [1e-3, 1], costs
[8e-3, 2e2]: no scaling problem seen. No free columns added by the block.

`_res` lcstor_1z rows of the block: res_head 465,552 (replaces gen_max), res_ramp 360,144, res_st_head 35,136,
res_st_soc 35,136, res_req 8,784. Columns: res_q 500,688, res_short 17,568.

## Stage times (s), S1

| case | load | build | solve | audit | write | sum | peak RSS MB |
|---|---|---|---|---|---|---|---|
| rts_gmlc, run 1 | 0.9 | 0.3 | 6.5 | 2.1 | 8.5 | 18.3 | 2368 |
| rts_gmlc_res, run 1, before the fix | 0.9 | 1.4 | 26.8 | 9.5 | 10.8 | 49.4 | 3451 |
| rts_gmlc, run 2 | 0.8 | 0.3 | 7.7 | 2.1 | 9.5 | 20.4 | 2370 |
| rts_gmlc_res, run 2, after the fix | 0.8 | 1.4 | 24.7 | 4.6 | 10.8 | 42.3 | 3454 |
| rts_gmlc_x_lcstor_1z | 0.8 | 0.2 | 191.8 | 1.6 | 7.5 | 201.9 | 2843 |
| rts_gmlc_x_lcstor_1z_res | 0.9 | 1.0 | not finished | - | - | - | - |

## Ratios against the S1 budget (2 x)

| case | solve | total (stage sum) | memory |
|---|---|---|---|
| rts_gmlc_res / rts_gmlc | 3.2 to 4.1 | 2.1 after the fix (2.7 before) | 3.5 GB, within 5 GiB |
| lcstor_1z_res / lcstor_1z | not measured (no optimum) | above 2: the earlier end-to-end run was killed at about 12 min against 202 s for the base (> 3.5 x) | not measured |

Both miss the 2 x time budget locally. nnz of rts_gmlc_res is 1.60 x, at the 1.6 x size budget.

## Solver settings tried

| case | setting | cap (s) | result |
|---|---|---|---|
| rts_gmlc_res | dual simplex (default) | 250 | optimal, 24.7 s, Z = 400788145.4665044 |
| rts_gmlc_res | hipo + crossover | 100 (IPM + crossover ran to 93 s) | optimal, 93.1 s, Z = 400788145.4665043 (agrees, rel. 3e-16) |
| rts_gmlc_res | ipx + crossover | 100 | not optimal in 100 s (16 IPM iterations) |
| lcstor_1z_res | ipx | 600, stopped by me at about 300 | 10 IPM iterations at 288 s, gap 96; no chance within the cap |
| lcstor_1z_res | hipo, 2 threads, parallel on | 480, stopped by me at about 215 s of solve | stalls, "Resetting to iteration 0" twice, falls back to IPX |
| lcstor_1z_res | dual simplex (default) | 380, stopped by me at 219 s | phase 2, 176,745 iterations, objective 1,084 (scaled; base optimum 1,669), primal infeasibilities 52,124 |

Presolve off and primal simplex were not tried. No setting finished lcstor_1z_res locally (the earlier 12-minute kill agrees).
**Recommendation:** keep dual simplex (the default) for `_res` cases; neither IPM route helps. Run the heavy `_res`
cases on Actions with the long job limit, as gate-9.md C9-5 already plans.

## Code fix (audit only; LP and outputs unchanged)

`capex.audit.reserves.data()` is called about 15 times per audit. It read the hourly requirements with one pandas label
lookup per (period, hour) and rebuilt `set(req["reserve_area"])` over every row once per area. Both are now vectorized.
`data()` went from 0.55 s to 0.10 s per call; the rts_gmlc_res audit from 9.5 s to 4.6 s.

Identity check (T9a, T9b, T9d, T9i, rts_gmlc_res, before vs after): hash of the built LP (matrix, costs, bounds, block
order and ids), of every `audit.reserves.data` array, and of every output CSV and conditioning.json: all identical.

## Proposals (not done)

1. Cache `audit.reserves.data()` once per solve: about 1.3 s more on rts_gmlc_res.
2. `res_ramp` with `x` fixed at 0 is a singleton row (presolve already removes it): writing it as a bound would save
   build time and memory only. It changes the matrix, so it needs the spec owner.
3. The solve cost comes from `res_head` and `res_q` themselves. Options that change the LP (for example aggregating
   awards of units with identical cost and availability, or a tiny award cost to break ties) are formulation changes
   with no measured gain yet; not recommended without a test.
4. `audit/pricesetter.py:_components` (2.7 s, one `connected_components` call per hour) is the next audit cost. It is
   not reserve code and also runs with reserves off.
