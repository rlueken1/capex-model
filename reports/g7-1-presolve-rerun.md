# G7-1 — presolve on as solver default: goldens/health re-solve (D7-1)

Date 2026-12-23 (scheduled run). Builder (main session) + verifier subagent [Sonnet]. Branch `gate-7`. DECISIONS 101(6), 102(2), 103.

## What changed
- `src/capex/solver.py`: `DEFAULT_HIGHS_OPTIONS["presolve"]` "off" → **"on"**. Spec: formulation §4 (price-setter paragraph and
  "Solver options").
- **Finding (fixed here, DECISIONS 90):** HiGHS rejects a Python boolean for its string options (`setOptionValue("presolve", False)`
  returns kError) and silently keeps its own default "choose". `gate5b_run.py --option presolve=off` and an unquoted YAML `presolve: off`
  both arrive as booleans, so an explicit "off" was ignored. Now booleans for `presolve`/`run_crossover`/`parallel` map to "on"/"off"
  and any rejected option raises `SolverError`. Effect on history: Gate 5b/6 "S1 presolve on" runs passed `True` → HiGHS "choose",
  which runs presolve, so P30 and the S1 timings still measured presolve on; S2 (no option) was a real "off". No case sets presolve.
- Vertex-specific tests pin `presolve=off` (spec §4): T3a known answer 40,500, T3a scaled-vs-unscaled duals, T5b_vres fix2a fixture.

## Golden re-solve before refresh (old golden = gate-6 code, presolve off; new = presolve on)
Command: `PYTHONPATH=src python scripts/g7/golden_rerun.py OUT` (compare rule `scripts/g7/presolve_compare.py`).
All 9 golden runs **pass**: Z rel ≤ 2e-16, health statuses unchanged, no fail, UNEXPLAINED = 0 unchanged.

Per-file explanation of the differing canonical files:
| case | file(s) | explanation |
|---|---|---|
| all | components.json, conditioning.json, health_report.md, health.csv value noise | fingerprint now records presolve "on"; conditioning stats of the presolved solve; strong-duality noise 1.7e-16 → 0 |
| T2a, T2b | dispatch.csv, storage.csv, duals_raw.csv (slack), reduced_costs.csv (value) | alternative optimal storage schedule (same Z, same prices): the hourly storage schedule of these toys is not unique (already noted in `test_dual_unscaling`) |
| T3a | capacity.csv `x_reduced_cost`, reduced_costs.csv, duals_raw.csv, rents.csv | degenerate dual vertex: unbuilt Peaker reduced cost 40,500 → 0 (rent = cost at the bound; prices and zone_hourly unchanged) — the case formulation §4 always named |
| pjm5bus angle/ptdf | health.csv | only the F-0.4 row `price_setter.loop_interval` (pass) is new vs the Gate-3 golden; dropped again on refresh as the test expects |

Then refreshed once (`--refresh`), SOURCE.txt of both sets records it. This is the gate-boundary refresh (DECISIONS 63(13), 102(2)).

Raw comparison (before refresh):

### G7-1 golden re-solve (presolve on) vs stored goldens

### gate2/T1: PASS
Z A 81648000.000000, B 81648000.000000, rel 0.00e+00; health changed: none; fails in B: none
| file | kind | difference |
|---|---|---|
| components.json | meta | 7 line(s) differ |
| health_report.md | meta | 1 line(s) differ |

### gate2/T2a: PASS
Z A 52250696.296296, B 52250696.296296, rel 1.43e-16; health changed: none; fails in B: none
| file | kind | difference |
|---|---|---|
| components.json | meta | 7 line(s) differ |
| conditioning.json | meta | 2 line(s) differ |
| dispatch.csv | primal | 3 column(s) differ (discharge_mw, g_mw, soc_mwh); max |diff| 11.1111 |
| duals_raw.csv | dual | 1 column(s) differ (slack); max |diff| 11.1111 |
| health_report.md | meta | 6 line(s) differ |
| reduced_costs.csv | dual | 1 column(s) differ (value); max |diff| 11.1111 |
| storage.csv | primal | 2 column(s) differ (discharge_mw, soc_mwh); max |diff| 11.1111 |

### gate2/T2b: PASS
Z A 52490696.296296, B 52490696.296296, rel 1.42e-16; health changed: none; fails in B: none
| file | kind | difference |
|---|---|---|
| components.json | meta | 7 line(s) differ |
| conditioning.json | meta | 2 line(s) differ |
| dispatch.csv | primal | 3 column(s) differ (discharge_mw, g_mw, soc_mwh); max |diff| 11.1111 |
| duals_raw.csv | dual | 1 column(s) differ (slack); max |diff| 11.1111 |
| health_report.md | meta | 6 line(s) differ |
| reduced_costs.csv | dual | 1 column(s) differ (value); max |diff| 11.1111 |
| storage.csv | primal | 2 column(s) differ (discharge_mw, soc_mwh); max |diff| 11.1111 |

### gate2/T2c: PASS
Z A 52560000.000000, B 52560000.000000, rel 0.00e+00; health changed: none; fails in B: none
| file | kind | difference |
|---|---|---|
| components.json | meta | 7 line(s) differ |
| conditioning.json | meta | 2 line(s) differ |
| health_report.md | meta | 3 line(s) differ |

### gate2/T3a: PASS
Z A 47060666.666667, B 47060666.666667, rel 0.00e+00; health changed: none; fails in B: none
| file | kind | difference |
|---|---|---|
| capacity.csv | primal | 1 column(s) differ (x_reduced_cost_usd_mw_yr); max |diff| 40500 |
| components.json | meta | 7 line(s) differ |
| conditioning.json | meta | 1 line(s) differ |
| duals_raw.csv | dual | 1 column(s) differ (dual); max |diff| 40500 |
| health_report.md | meta | 1 line(s) differ |
| reduced_costs.csv | dual | 1 column(s) differ (reduced_cost); max |diff| 40500 |
| rents.csv | dual | 2 column(s) differ (excess_rent, rent_cap_usd_mw_yr); max |diff| 40500 |

### gate2/T3b: PASS
Z A 46680666.666667, B 46680666.666667, rel 0.00e+00; health changed: none; fails in B: none
| file | kind | difference |
|---|---|---|
| components.json | meta | 7 line(s) differ |
| conditioning.json | meta | 1 line(s) differ |

### gate2/T4: PASS
Z A 78840000.000000, B 78840000.000000, rel 0.00e+00; health changed: none; fails in B: none
| file | kind | difference |
|---|---|---|
| components.json | meta | 7 line(s) differ |
| conditioning.json | meta | 2 line(s) differ |
| health_report.md | meta | 3 line(s) differ |

### gate3/pjm5bus/angle: PASS
Z A 306247794.132676, B 306247794.132676, rel 0.00e+00; health changed: none; fails in B: none; rows new in B (pass): ['price_setter.loop_interval']
| file | kind | difference |
|---|---|---|
| conditioning.json | meta | 2 line(s) differ |
| health.csv | meta | rows 30 vs 31 |
| health_report.md | meta | 17 line(s) differ |

### gate3/pjm5bus/ptdf: PASS
Z A 306247794.132675, B 306247794.132676, rel 1.95e-16; health changed: none; fails in B: none; rows new in B (pass): ['price_setter.loop_interval']
| file | kind | difference |
|---|---|---|
| conditioning.json | meta | 3 line(s) differ |
| health.csv | meta | rows 30 vs 31 |
| health_report.md | meta | 16 line(s) differ |

## X-family re-solve and `_tr4`/`_tr8` timings (Actions)
New part `presolve` in `.github/workflows/gate5b-expansion.yml`: per X-family case (x, green, green_cp, hgas, ret, lcstor, shoulder,
pre15, rep2/4/7, nodal, tr2/4/8) at X(12), presolve on (default) then presolve=off in the same job, judged by `presolve_compare.py`
(Z rel 1e-9, health unchanged, canonical files equal or listed); tr2/tr4/tr8 with 3 fresh-process solves per config. Dispatched
from this session (run id in the session log); **a later item reads the artifacts** (`gate5b-presolve-*`): slowdown > 1.2× on
`_tr4`/`_tr8` or any Z/health change = finding.

## Tests
Verifier: new `tests/test_g7_1_presolve.py` (defaults; on vs off on T1–T4 Z/health/UNEXPLAINED; T5b toys; T3a both vertices; YAML
boolean honoured; rejected value raises; SOURCE records). Fast tier 1497 passed, 0 failed, 105 skipped, 29 xfailed.
