# G9-8e: non-solver time of reserve runs (formulation 7.3.16 D)

**Local, not judged.** Shared cloud workspace, 2 cores, 8 GB, HiGHS 1.16.0, 2026-12-26. Runner `scripts/g9/res_run.py run`, defaults
(`--blocks auto`), full tables written. Before = commit ac265f4, after = the working tree of G9-8e. Runs were interleaved (before, after, before, after)
with no other job of this session running; both values are given.

## Seconds per stage, before → after (run 1 / run 2)

| stage | `rts_gmlc_res` full year S1 O2, 122 blocks | `rts_gmlc_x_lcstor_1z_res` 12 periods S1 O2 |
|---|---|---|
| load | 0.95 / 0.89 → 0.92 / 0.89 | 0.64 / 0.63 → 0.63 / 0.62 |
| ts | 0.00 → 0.00 | 0.16 / 0.16 → 0.09 / 0.09 |
| build | 0.37 / 0.35 → 0.36 / 0.35 | 0.03 → 0.03 |
| solve | 2.87 / 2.78 → 2.76 / 2.73 | 9.89 / 9.68 → 9.47 / 9.44 |
| audit | 4.24 / 4.18 → **1.44 / 1.47** | 1.25 / 1.24 → **0.42 / 0.43** |
| write (tables) | 6.93 / 6.90 → **2.00 / 2.00** | 0.67 / 0.67 → **0.32 / 0.32** |
| outside the stages, in the model process | 2.6 / 2.5 → 1.8 / 1.8 | 1.8 / 1.7 → 1.3 / 1.3 |
| model process, total (`wall_s`) | 18.0 / 17.6 → **9.3 / 9.2** | 14.4 / 14.1 → **12.0 / 12.0** |
| runner, total | 20.0 / 19.3 → **11.1 / 10.9** | 15.0 / 14.8 → **12.6 / 12.6** |

"Outside the stages" is `wall_s` less the stages: imports, the fingerprint and the JSON / Markdown files (not in the `write` stage) and
`basis.npz`. The solver code is unchanged; the small solve differences are noise. Peak RSS of the model process, full year: 1,029 / 1,041 MB
before, 1,041 MB after (one run of the final code; its stage times equal the table's).

An earlier pair of "before" runs, with other jobs on the machine, gave 33.8 / 29.5 s for the full-year run: compare only within a table.

## Where the time was (cProfile of the full-year run, seconds under the profiler, about 1.5 × real)

| before | s | what it was |
|---|---|---|
| `DataFrame.to_csv`, 30 tables | 10.5 | text of every cell; `duals_raw` and `reduced_costs` (1.4 M rows each) and `dispatch` (0.9 M) are nearly all of it |
| `fingerprint.canonical_table` | 5.2 | 3.4 M cells of the input tables formatted one by one (outside the `write` stage) |
| `pricesetter._components` | 3.5 | a sparse graph solved for each of 8,784 hours |
| `reserves.data` | 2.0 | the reserve tables read again 21 times (25 in the expansion run: 2.2 of its 4.2 s audit) |
| `pricesetter` record per zone-hour | 1.7 | 26,352 Python rows |
| `Block.frame` / `RaggedBlock.view` | 0.8 / 0.6 | index columns retyped per member; a running count per view |
| `read_source` (`ts.data_copy`) | 0.6 | a Python set over 0.75 M ids |

The reserve price-setter (`ReserveSetter`) itself took about 0.3 s: it was already array code and is unchanged.

## What was changed

- `src/capex/cells.py` (new): `write_csv` formats each distinct value of a column once, with `to_csv` itself, and looks it up for the rows. Used from
  5,000 rows; smaller tables still go through `to_csv`. Same bytes.
- `audit/fingerprint.py`: the canonical text uses the same lookup. Same hash.
- `audit/pricesetter.py`: islands are found once per distinct set of joined links; the text cells of a row are written once per signature (zone, classes,
  setters, links, rent set, reserve steps), costs, residuals and intervals are arrays.
- `audit/solved.py`, `reserves.py`, `reserve_setter.py`: the audit's own reading of the reserve tables is kept on the solve (`Solved.reserve_data`).
- `model.py`: `Block.frame` and `RaggedBlock.view` only (labels and reading of a solution); nothing that writes the LP.
- `ts/source.py`: `unique()` in place of a set.

## Identity

`python -m capex run` with the old and the new code, git state held fixed so that the fingerprints can be compared: every CSV, `health_report.md`,
`conditioning.json`, `periods_meta.json` byte-identical, `run.json` (fingerprint included) equal apart from run id, timestamp, times and memory,
and the hash of every main and window LP solved (matrix, costs, bounds) equal, on 60 cases: all toys T1–T9 that load (T7p_c stops at load with the same `prm.precheck` error before and after), pjm5bus, the genx_3zone
family with multi-year and myopic runs, `rts_gmlc_px`, `_px_cp`, `_px_res`, `_px_cp_res`, `rts_gmlc_res` (full year, monolithic), and staged:
`rts_gmlc_x_lcstor_1z_res` at 12 periods, `rts_gmlc_x_my_res` at 8 periods (multi-year with reserves), `rts_gmlc_x_nodal` at 4 periods (9,335 `CONGESTION_LOOP` bus-hours).
The runner outputs of the timing runs above (by blocks) are equal too, gzip contents and `summary.json` apart from timings.

Not compared: the full-year nodal cases (over 150 s each) and the RTS expansion cases at their own time structure.

## Left as it is

- **Tables the runner writes and then deletes** (`duals_raw`, `reduced_costs`, `binding`, `binding_bounds`): writing the first two still takes about 1.45 s
  of the 2.0 s write stage (timed alone). Not writing them needs an option of the model or of the runner.
- **Zero rows**: `duals_raw` + `reduced_costs` are 136 MB of the full-year output. Dropping zero rows, gzip or parquet change the canonical format; not done.
- Runner: gzip of the kept tables about 0.8 s and the summary about 0.6 s (profiled), unchanged.
- Remaining audit time is spread out (largest: building `duals_raw` and `reduced_costs`, then the pool identity check). In the expansion run the solve is now 79 % of the process time.
