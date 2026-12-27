G9-F13b: `gate9-c82-shift2.yml` runs `my.ts` shared and per_year X(16,4) plus evaluation LPs and the decomposition
X0^my on `rts_gmlc_x_my_shift2` and `_shift2_1z`, the monolithic HiPO X0^my on `_1z`, then the judge. About 1-2 h.
Read: `gh api repos/rlueken1/capex-model/actions/workflows/gate9-c82-shift2.yml/runs`, then the `judge` job log
(verdict tables; `C82B64` lines hold the JSON). Re-judge: set trigger.txt line 1 to `judge <run_id>` and push to gate-9.
