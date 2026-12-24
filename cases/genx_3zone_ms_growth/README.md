# cases/genx_3zone_ms_growth -- GenX multi-stage three-zone example, converted (G8-7)

**ASSUMED GROWTH VARIANT (internal test data; not GenX data, not a forecast).** Every GenX number is kept; two assumed stage paths are added to both models: stage demand = [1.0, 1.15, 1.3] x the stage-1 demand (uniform; `load_by_year.csv`) and Inv_Cost multipliers by stage {'gas_cc': [1.0, 1.0, 1.0], 'wind': [1.0, 0.9, 0.85], 'solar_pv': [1.0, 0.8, 0.7], 'battery': [1.0, 0.75, 0.65]} (`stage_cost_multipliers.csv`; FOM unchanged). The stage table below is the example's own demand, shown for the record and NOT used here. Reported next to the plain case `cases/genx_3zone_ms`; whether it is judged is an owner decision.

Written by `python scripts/convert_genx_multistage.py GENX_CLONE` (deterministic; run in `genx-multistage.yml`, part `convert`); do not edit by hand.
Purpose: the GenX multi-stage cross-check of Gate 8 (`docs/gates/gate-8.md` section 6). Conventions: `reports/genx-data/multistage/conventions.md`.

## Source
GenX.jl `v0.4.5`, commit `c1000b9ce47d9c2bb616bf6914b7664f1bced6d0`, `example_systems/6_three_zones_w_multistage` (GPL-2.0; inputs used as data only, DECISIONS 1). Files and sha256: `source_files.csv`. Built on `cases/genx_3zone` (zones, links, periods, base load, availability, gas prices referenced and hash-pinned) after the value checks in `conversion_checks.txt`.

## Stages
3 stages, lengths [10, 10, 10] years, system discount rate 0.045 -> `my.years` [2021, 2031, 2041] (calendar labels assumed), `my.tail_years` 10, `my.discount_rate` 0.045, `my.eoh` truncate, shared periods (16 x 72 h).
Resource costs and parameters are identical in every stage; the stages differ only in the CO2 cap (dropped: no policies) and in demand:

| stage | year | zone | TWh | peak MW | energy / base | hourly ratio range | scalar multiple |
|---|---|---|---|---|---|---|---|
| 1 | 2021 | ma | 82.494 | 16,717 | 1.000000 | 1.0000-1.0000 | True |
| 1 | 2021 | ct | 23.564 | 4,774 | 1.000000 | 1.0000-1.0000 | True |
| 1 | 2021 | me | 11.246 | 2,279 | 1.000000 | 1.0000-1.0000 | True |
| 2 | 2031 | ma | 82.494 | 16,717 | 1.000000 | 1.0000-1.0000 | True |
| 2 | 2031 | ct | 23.564 | 4,774 | 1.000000 | 1.0000-1.0000 | True |
| 2 | 2031 | me | 11.246 | 2,279 | 1.000000 | 1.0000-1.0000 | True |
| 3 | 2041 | ma | 82.494 | 16,717 | 1.000000 | 1.0000-1.0001 | False |
| 3 | 2041 | ct | 23.564 | 4,774 | 1.000000 | 1.0000-1.0000 | True |
| 3 | 2041 | me | 11.246 | 2,279 | 1.000000 | 1.0000-1.0000 | True |

Every stage demand is one factor per zone times the base load: `load_by_year.csv` carries it; the case is F-0.8.
Formulation version `F-0.8`.

## Cost by vintage (FLAGGED override)
`candidate_by_vintage.csv` `cfix_override_*` = ( DF_v x OCC_v + FOM x Omega_v ) / PVA_v: GenX's DDP present-value cost of a stage build (overnight cost truncated at the horizon, discounted at the technology WACC, + FOM on every stage alive) expressed as our annual override. Factors per row: `vintage_cost_audit.csv`. `life_yr` = GenX Capital_Recovery_Period (20); `tech_life_yr` = horizon (30): no retirement, because GenX's lifetime retirement exists only for `Can_Retire = 1` and the matched setting is 0.
The myopic twin `cases/genx_3zone_ms_growth_myopic` uses GenX's annual costs as-is.

## Matched options
`genx_matched_options.csv` (Gate 6 rows + multi-stage rows). Everything dropped or approximated in `cases/genx_3zone/README.md` applies here too.

Test system, internal use only.
