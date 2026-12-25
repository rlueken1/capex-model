# Gate 8 evidence, section G: gate rigor (draft)

Rules: `docs/gates/README.md`. Status of the four items below.

| item | status |
|---|---|
| G.1 price-setter share by marginal technology (C8-1) | **NOT AVAILABLE** (only UNEXPLAINED counts are in committed files and job logs) |
| G.2 PF and evaluation LP health (J11) | **PASS** 4/4 RTS chains |
| G.3 ablation identity tests | **PASS** 49 passed, 0 failed |
| G.4 scoreboard no-regression | **PASS** (file comparison; model and scorer not re-run) |

## G.1 Price-setter share of hours by marginal technology

The README requires the share of hours by marginal fuel/tech per zone. **This table is not available for the C8-1 runs.**

- What exists: judge check J2 (UNEXPLAINED zone-hours = 0 for every window-year and chain year on `rts_gmlc_x_my` and `_my_prm`;
  `reports/gate8-data/c81/judge_rts_run51685381910.md`) and the health rows `price_setter.unexplained`, `.link_inconsistent`,
  `.shares_sum_to_one` (pass) in the job logs. The synthetic timing runs rest on the health row only.
- What is missing: the content of `price_setter_summary.csv` (`zone, tech, fuel, class, share_weighted_hours, weighted_hours`;
  data-schema). Neither `reports/gate8-data/c81/` nor the job logs of run 51685381910 print it, and artifact zips cannot be
  downloaded from this workspace.
- Where it is: artifacts of run 51685381910, `g88-c81-rts-{my,prm}-{perfect,myopic,rolling2}` (for example `rts-my-perfect` ID
  17809067349), expiring 2027-01-23.
- Step that would emit it: in `.github/workflows/gate8-c81.yml`, job `judge` (matrix part `rts`), after "Judge C8-1", then a
  judge-only dispatch on source run 51685381910 (as run 51704985099 was):

```yaml
      - name: Price-setter shares
        run: |
          find "$RUNNER_TEMP/a" -name price_setter_summary.csv | sort | while read -r f; do echo "== ${f#"$RUNNER_TEMP"/a/}"; cat "$f"; done
```

The IMM marginal-resource comparison does not apply to these test systems (RTS-GMLC, synthetic).

## G.2 J11: PF and evaluation LP health (judge-only run 51704985099, job `judge_rts`, on the artifacts of run 51685381910)

| run | `windows/pf` rows (fail) | `windows/eval` rows (fail) | verdict |
|---|---|---|---|
| `c81.my.myopic` | 44 (0) | 31 (0) | PASS |
| `c81.my.rolling2` | 44 (0) | 31 (0) | PASS |
| `c81.prm.myopic` | 47 (0) | 32 (0) | PASS |
| `c81.prm.rolling2` | 47 (0) | 32 (0) | PASS |

Overall C8-1 verdict in that run: all six runs PASS (11 checks on each chain run, 6 on each perfect run). The artifacts predate F-0.9
amendment 2, so the `my.regret_runs` health row is absent ("pre-amendment-2 artifact"); it is first written by the next solve run.
`pjm_scale_synth` chains ran with `my.regret: off`, so J11 does not apply (DECISIONS 140).

## G.3 Ablation-identity tests (contract A10)

Run in this drafting session at `a28c2a4`:
`PYTHONPATH=src python -m pytest -q tests/test_g8_3_foresight.py tests/test_g8_5_per_year_perpetuity.py -k "a10 or t8c or t8e or explicit or f09_declared"`
gave **49 passed, 135 deselected** (136 s).

| switch at default | tests |
|---|---|
| `my.foresight: perfect` | `test_a10_f09_perfect_equals_f08`, `test_a10_f08_explicit_defaults_equal_the_committed_case`, `test_t8c_rolling_k_ge_n_is_perfect_byte_for_byte`, `test_t8c_rolling_k_ge_n_rts_gmlc_x_my_lp_identity` |
| `my.ts: shared` | `test_explicit_shared_and_perfect_stay_valid_and_unchanged_in_an_f08_case`, `test_f09_declared_shared_case_without_hourly_table_is_the_f08_lp`, `test_t8e_small_identical_years_per_year_lp_and_z_equal_shared`, `test_t8e_collapse_per_year_lp_is_byte_identical_to_shared` |
| `my.eoh: truncate` | `test_a10_f08_explicit_defaults_equal_the_committed_case`, `test_a10_f09_perfect_equals_f08`; `test_a10_f08_perpetuity_case_keeps_the_f08_coefficients` covers F-0.8 `perpetuity` |

Identity here is against the F-0.8 (Gate 7) formulation on the current code.

## G.4 Scoreboard no-regression

Source: the Gate 8 rigor audit (read-only, at `31328f5`); not repeated here.

- `git diff origin/main -- reports/gate-5-data reports/scoreboard`: additions only; `gate-5-data` unchanged; main's `history.csv`
  (1,143 gate-6 rows) is a byte prefix of the current file.
- gate-8 vs gate-6 rows: 1,143 matched keys, 60 new (`_lcstor` gained X0); 847 M1.1/M1.2/M1.5/M5/M6 rows, 0 worse by more than 1 %;
  max abs rel change 1.2e-10.
- `pytest tests/test_g8_1_baselines.py -k scoreboard`: 2 passed, 1 skipped (history commit absent in that shallow clone).
- Not done: no re-run of the model or the scorer; the RTS full-year Gate 5 C(n*) rows were not recomputed.

The only baseline change in Gate 8 is the F7-R-4 refresh (section F.4), labelled as such.
