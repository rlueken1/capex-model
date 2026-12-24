# cases/genx_3zone_ms_myopic

Myopic twin of `cases/genx_3zone_ms` (G8-7; gate-8.md section 6). Written by `scripts/convert_genx_multistage.py`; do not edit by hand.
Every table is the one of `../genx_3zone_ms` (hash-pinned) except `candidate_by_vintage.csv`: `cfix_override` = GenX `Inv_Cost + Fixed_OM` per MW-yr as-is in every vintage, because GenX's myopic mode keeps annual costs (no discounting, OPEX multiplier 1) while its DDP mode uses truncated overnight costs (`reports/genx-data/multistage/conventions.md` rows 1-6).
`my.foresight: myopic` needs formulation F-0.9 code (G8-4): **the case loads only after G8-4 and G8-6 (`load_hourly_by_year`)**.

Per-stage objective mapping for the judge (G8-9): GenX stage objective = AIC x new MW + FOM x all MW + variable cost (annual $); ours = window objective / omega_j + sum over earlier vintages of GenX FOM x fixed MW (our fixed columns cost 0, gate-8.md F8-0-1).
Test system, internal use only; GenX files used as data only (DECISIONS 1).
