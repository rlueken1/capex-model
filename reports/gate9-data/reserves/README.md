# Gate 9 reserve runs (G9-8)

Workflow `.github/workflows/gate9-reserves.yml`, runner `scripts/g9/res_run.py`. A push to `gate-9` that changes `trigger.txt`
starts a run. Line 1 of `trigger.txt`: `smoke`, `all`, `c912`, `f7r2 <run_id>`, `judge <run_id>[,<run_id>...]` or `f7r2-judge <run_id>,<run_id>`.

| Part | Runs | Expected duration |
|---|---|---|
| `smoke` | 4 jobs: `rts_gmlc_x_lcstor_1z` at X(16, 4), off and S1/O2; `rts_gmlc` full year, off and S1/O2 | unknown, the first smoke run measures it (`rts_gmlc_res` took 65 s once on the work box, DECISIONS; job limit 120 min) |
| `all` | 34 jobs: C9-1, C9-2, C9-3 (incl. the `_x` alternate year) and F7-R-2 runs, C9-4; S1 expansion and multi-year jobs start from their off twin (G9-10) (list: `python scripts/g9/res_run.py matrix all`) | unknown, the first smoke run measures it; X0 jobs may use their 350 min |
| `c912` | the 12 C9-1 and C9-2 jobs of `all` (fixed fleets, no X0) | about 10 min |
| `warm` | 5 jobs: a run cold, then warm from the stored basis of its source run, compared in the job log (G9-8d, `warm_timing.md`) | 5 to 30 min per job |
| `f7r2 <all run>` | 25 jobs (G9-11, `scripts/g9/f7r2.py`): Q20i, FY and FY ±1 MW of the peaker. 9 base runs on the X(16, 4) and FY(16) artifacts of the named `all` run; the `_x` alternate year at `ts.shoulder` k 6, 8 x hours 150, 200 x N 16, 20, off and S1/O2, X and FY solved in the job. pk and C^fix from the X0 artifact (O8: the S1/O2 X0) | 2 to 5 min per job |
| `f7r2-judge <f7r2 run>,<all run>` | `scripts/g9/f7r2.py judge`: Q20i (a) and (b), narrower with the ORDC, hours that carry the width, Q21 per shoulder setting, restriction verdict | a few min |
| `judge` | `scripts/g9/res_judge.py` on C9-1 / C9-2 over the listed runs; artifact `g9-res-judge`; red on FAIL or NOT RUN | a few min |

**The evidence runs (`all`) must wait for item G9-2-fix1**: Q20i reads the price intervals of the price-setter.

**Storage rule (owner, DECISIONS 156):** X0 and FY of the X-family use mode `x0` = `full_blocks` with `storage.inter_period = flagged`
(batteries cyclic per block, co-optimised for energy and reserves; only `long_duration` storage linked), reserves on and off. The three
X-family `_res` cases now load. R0 of C9-2 keeps `all`.

Not in `all` (no case or code yet): S3 + `online_proxy`; the VRE-eligible sensitivity; the ±1 MW test on battery power and energy.

## C9-1 / C9-2 evidence (G9-9)

Runs `51833868721` (part `c912`, 12 jobs), judge run `51835213115`; verdict `judge_run51833868721.md` (copied from the judge job log).
Health and every judged C9-1 / C9-2 line PASS; reserves never bind (lambda > 0 in 0 h), so C9-2 is **vacuous** and Z_off = Z_S1 = Z_S3.
Not run: S3 + proxy, VRE-eligible sensitivity. Sessions cannot download artifacts (the storage host is blocked); job logs work.

## Reading results

    gh api "repos/{owner}/{repo}/actions/workflows/gate9-reserves.yml/runs?per_page=5"
    gh api repos/{owner}/{repo}/actions/runs/<run_id>/jobs --jq '.jobs[] | [.id, .name, .conclusion] | @tsv'
    gh api repos/{owner}/{repo}/actions/jobs/<job_id>/logs          # job log: the one-line result and the collect table
    gh api repos/{owner}/{repo}/actions/runs/<run_id>/artifacts

The `collect` job prints the table (also artifact `g9-res-collect`). Each run artifact `g9-res-<job name>` holds, per run
(`<mode>/`, and `fy/` for FY): `summary.json` (also written on a crash or time-out), `run.log`, `case.staged.yaml` and `run/` with
`run.json`, `health_report.md`, `setter_shares.md` and every output CSV gzipped except `duals_raw`, `reduced_costs`, `binding`,
`binding_bounds` (`summary.json` `files` lists what was kept and dropped). Performance-ledger rows are not written by this workflow.
