# reports/gate8-data/g810b — G8-10b HiPO stress runs (data only)

`pjm_scale_synth` (SYNTHETIC, all data assumed) through `capex run` on GitHub Actions, workflow
`.github/workflows/gate8-g810b.yml`. One file per job, copied from the job log (the workspace cannot download artifacts).

- `y<N>_<solver>_run<RUN>.json` — the `G810B_SUMMARY` line of `scripts/g8/g810b_summary.py`: options, machine, size, Z,
  solve / wall / stage times, iterations, peak RSS, every health row, `build_cert_summary` terms (C1–C9), builds by
  resource × vintage × column, objective by component and year, LMP summary (weighted mean by zone and year, sha256 of the
  LMP column at 2, 4 and 6 decimals), and `f7r1_row` (the G8-10 judge's `stress_row`, unchanged).
- `compare/y<N>_<solver>_run<RUN>.json` — the `G810B_COMPARE` line: the same run re-keyed to the input format of the
  verifier's `scripts/g8/g810b_compare.py` (written from the second run on; the first run's summaries carry no zone / tech).
- `compare/verdict_run<RUN>.md` — output of that script in job `compare` of the same run.
- `summary.csv` — one row per job and run.

`hipo` jobs use the case's own option (`solver: hipo`, crossover on); `ipx` jobs override it with `--option solver=ipx`
(the solver `solver: ipm` meant before `highspy-extras` was installed). `crossover` in `stage_s` is blank under HiPO by design.
