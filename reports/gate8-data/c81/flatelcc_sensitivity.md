# C8-1 sensitivity: flat accreditation (ELCC, IRM, pool factor at 2030 values in every year)

Local runs on a 2-core cloud box at commit `a53185e` (clean tree), `scripts/g8/c81_run.py`, HiGHS 1.16.0, case periods
setting (N = 16, shoulder k = 4). Not Actions runs. `myopic` = `--switch my.foresight=myopic`, `my.regret` on.

Cases: `rts_gmlc_x_my_prm` (committed) and `rts_gmlc_x_my_prm_flatelcc` (assumed sensitivity, not a forecast; written by
`scripts/make_rts_gmlc_x_my.py`; peak, costs, load and fuel unchanged).

| Quantity | `_my_prm` | `_my_prm_flatelcc` |
|---|---|---|
| Z_PF, $ PV | 28,097,021,824 | 27,937,625,343 |
| Z_eval (myopic), $ PV | 28,332,322,626 | 27,947,148,597 |
| Regret, $ PV | 235,300,802 | 9,523,255 |
| Regret, % of Z_PF | 0.837 | 0.034 |
| Wind built 2025, myopic, MW | 1,844.0 | 0.0 |
| Wind built 2025, perfect, MW | 0.0 | 0.0 |
| Gas CT built 2025, myopic / perfect, MW | 0.0 / 2,780.5 | 3,947.7 / 3,978.1 |
| Gas CC built 2025, myopic / perfect, MW | 4,961.3 / 3,728.5 | 2,531.5 / 2,505.4 |
| Stranded value, myopic 2025 vintage, $ | 689,808,413 (CC 394,969,287; wind 294,839,126) | 261,705,067 (CC 103,545,178; CT 158,159,890) |
| Health, `perfect` (pass / warn / fail) | 46 / 1 / 0 | 46 / 1 / 0 |
| Health, `myopic` chain (pass / warn / fail) | 51 / 1 / 0 | 51 / 1 / 0 |
| Health, `myopic` windows incl. pf and eval (pass / warn / fail) | 261 / 6 / 0 | 261 / 6 / 0 |
| Solve wall time, perfect / myopic run, s | 224 / 268 | 257 / 351 |

Wall times are per run (a `myopic` run solves six LPs) and include contention from another process on the box.
Stranded value is not regret; rows with a non-unique per-year rent are included (as in evidence section D).
