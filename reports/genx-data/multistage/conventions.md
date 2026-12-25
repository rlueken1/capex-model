# GenX multi-stage conventions vs ours (G8-7; gate-8.md section 6 "convention table first")

GenX.jl `v0.4.5`, commit `c1000b9`. Example found: **`example_systems/6_three_zones_w_multistage`** (the only directory with a
`multi_stage_settings.yml`; `examples.txt`, run 51661618764). The q11 fallback is not needed.
Read from the pinned source in the workflow log (`src/multi_stage/*.jl`, `src/model/core/discharge/investment_discharge.jl`,
`src/case_runners/case_runner.jl`); file and function are named per row. GenX code is read and run, never copied (DECISIONS 1).

## What the example is (`source/6_three_zones_w_multistage/`, `source_files.csv`)
| Item | Value | File |
|---|---|---|
| Stages | 3, lengths 10, 10, 10 years | `settings/multi_stage_settings.yml` |
| System discount rate (`WACC`) | 0.045 | same |
| Mode / DDP tolerance in the example | `Myopic: 1`; `ConvergenceTolerance: 0.01` | same |
| Technology WACC | gas CC 0.039, solar 0.017, wind 0.024, battery 0.027 | `inputs_p*/resources/Resource_multistage_data.csv` |
| Capital recovery period / lifetime | 20 / 20 years, every resource | same |
| Minimum retirements | 0 | same |
| Resources | the ten of `1_three_zones`, same costs in every stage, existing 0, `Can_Retire` 1 | `Thermal.csv`, `Vre.csv`, `Storage.csv` (byte-identical across stages) |
| What changes by stage | CO2 cap (rate-based, 1.0 → 0.5 → 0.05 t/MWh). Demand: stages 1 and 2 are the `1_three_zones` file; the stage-3 file differs from it in **one hour of one zone by 1 MW** (MA; `stage_summary.csv`), i.e. the three stage demands are the same | `policies/CO2_cap.csv`, `system/Demand_data.csv` |
| Same in every stage | VRE profiles (= `1_three_zones` file), gas prices, network | `system/` |
| Example settings we change | `UCommit 2`, `NetworkExpansion 1`, `CO2Cap 2`, `TimeDomainReduction 1`, `ParameterScale 1` | `settings/genx_settings.yml` |

## Convention table
Status: **S** = matched by our switches; **G** = matched by a GenX setting; **D** = matched by data we derive (a real convention
difference, neutralised and recorded); **L** = listed difference (stays; the judge must allow for it).

| # | GenX multi-stage rule (source) | Ours (formulation) | Status | How it is matched |
|---|---|---|---|---|
| 1 | Stage p has length L_p years and one representative year; builds of stage p are available from its start (`case_runner.jl`, `configure_multi_stage_inputs.jl`) | model years y_k, spans Δ_k, build online from the start of v (§7.0.2, §7.0.3) | **S** | `my.years` = stage starts (2021, 2031, 2041; calendar labels assumed), `my.tail_years` = 10 |
| 2 | Stage discount factor DF_p = (1+WACC)^-(years before stage p), applied to the whole stage objective in DDP (`initialize_cost_to_go`) | DF(τ) = (1+ρ)^-(τ−y_1) (§7.0.2) | **S** | `my.discount_rate` = 0.045 |
| 3 | OPEX multiplier OPEXMULT_p = Σ_{l=1..L_p} (1+WACC)^-(l−1): variable cost, unserved energy and FOM of every year of the stage, first year undiscounted (`configure_multi_stage_inputs`) | year multiplier ω_k = `pv_factor`(ρ, y_k, Δ_k, y_1) = DF(y_k)·Σ_{l=1..Δ_k}(1+ρ)^-(l−1) | **S** | identity: ω_k = DF_p·OPEXMULT_p (8.2688, 5.3245, 3.4286 here) |
| 4 | **Investment cost, DDP:** the input is an annualised cost AIC; GenX turns it into an overnight cost truncated at the horizon, OCC_p = AIC·Σ_{i=1..min(CRP, H_p)} (1+WACC_tech)^-i (payments at year end, discounted at the **technology** WACC; H_p = years from the stage start to the horizon end), paid once at the stage start (`compute_overnight_capital_cost`) | annuity a paid at the start of each of min(n, T_end−v+1) years, discounted at the **system** ρ: a·PVA (§7.0.5, `truncate`; ρ and technology WACC are separate, DECISIONS 22) | **D** | same truncation rule (n = CRP = 20: 20, 20, 10 payment years); the discounting of the payment stream differs, so `cfix_override` per vintage is derived: (DF_v·OCC_v + FOM·Ω_v)/PVA_v (`cases/genx_3zone_ms/vintage_cost_audit.csv`). Size of the effect: override / (AIC+FOM) = gas CC 1.042 / 1.008 / 0.988, solar 1.241 / 1.196 / 1.085, wind 1.187 / 1.109 / 1.044, battery 1.151 / 1.100 / 1.038 by vintage |
| 5 | FOM: FOM·OPEXMULT_p on all capacity in every stage it exists (`investment_discharge.jl`, FOM pre-multiplied in `configure_multi_stage_inputs`) | with an override the FOM term is 0 and the override is paid n years (§7.0.5) | **D** | FOM·Ω_v (every stage alive) is inside the derived override of row 4 |
| 6 | **Lifetime retirement:** capacity built in stage r must be retired before stage p when the stages r+1..p cover its `Lifetime` (`get_retirement_stage`, constraint `cLifetimeRet` in `endogenous_retirement.jl`). The constraint exists **only for `Can_Retire = 1` resources** (set `RET_CAP`) | survival s = 1 while v ≤ y < v+L_r, start-of-span rule (§7.0.3); same result as GenX when the life is a multiple of the stage length (20-year unit: stages p, p+1) | **G + D**, **L** | the gate's matched setting `Can_Retire = 0` (row 7) also removes lifetime retirement in GenX, so capacity lives to the horizon end on both sides: `tech_life_yr` = 30 (assumed), `life_yr` = 20. **Listed:** the example's 20-year lifetime is not exercised; our survival rule is covered by the Gate 7 toys only. Variant available, not judged: workflow input `can_retire = 1` |
| 7 | Endogenous (economic) retirement: `vRETCAP` ≤ existing capacity for `Can_Retire = 1`, saves FOM (`investment_discharge.jl`) | none before Gate 12 | **G** | `Can_Retire = 0` in every stage's resource files (`make_genx_ms_case.py`) |
| 8 | **Myopic** (`run_myopic_multistage`): stages solved once, in order; each stage minimises its own one-year objective with **annual** costs (no DF, OPEXMULT = 1, AIC not converted): AIC on the stage's new MW + FOM on all MW + variable cost; end capacity becomes the next stage's existing capacity | `my.foresight = myopic`: window = one model year, truncated at the window end, earlier vintages fixed at cost 0 (gate-8.md F8-0-1, F8-0-3): window cost = ω_j·(a·x + variable cost) when n ≥ Δ_j | **S + D** | same argmin with override = AIC + FOM as-is → twin case `cases/genx_3zone_ms_myopic`. Stage objective map for the judge: Z^GenX_p = Z^ours(W_p)/ω_p + Σ_{v<p} FOM·x̂_v. **Listed:** GenX itself uses two cost tables (annual in myopic, truncated overnight in DDP), so GenX's "myopic total" and "DDP total" are not on one basis; regret must be computed by fixing builds in one LP (our `genx_3zone_ms`), as gate-8.md section 6 "cross-evaluation" does |
| 9 | **Perfect foresight = dual dynamic programming** (`run_ddp`): forward and backward passes with Benders cuts on the capacity links; lower bound = stage-1 objective with cost-to-go, upper bound = Σ_p (stage objective − cost-to-go); stop at (UB−LB)/LB ≤ `ConvergenceTolerance`; one final forward pass | one LP over all years, exact (§7.0) | **G** | `ConvergenceTolerance` 1e-4 (example 0.01); judged: our Z inside [LB, UB] widened by 1e-6. With `ParameterScale: 1` the bounds in `stats_multi_stage.csv` are in million $ (`ddp_bounds.csv` adds the $ columns) |
| 10 | Horizon end: annuity payments after the last stage are not counted ("fully recoverable", `compute_overnight_capital_cost`) | `my.eoh = truncate` (default) | **S** | default; `perpetuity` has no GenX counterpart |
| 11 | Prices: GenX v0.4.5 writes **no `prices.csv`** (nor revenue tables) in multi-stage mode. The stage duals of a DDP stage belong to an objective scaled by DF_p·OPEXMULT_p (plus cost-to-go); of a myopic stage to the unscaled annual objective | π per year = dual / (ω_k·w_p) (§7.0.6) | **G** (runner), **L** | `scripts/genx_multistage/run_genx_ms.jl` wraps GenX's `write_outputs` and saves the power-balance duals per stage; price = dual × 1000 / (hours weight × M), M = 1 (myopic) or DF_p·OPEXMULT_p (DDP) (`prices_from_duals.csv`, `prices_by_stage.csv`). Checked: myopic stage 1 equals Gate 6's GenX `prices.csv` to 6e-11 $/MWh. **Listed:** DDP prices are duals of the last forward-pass stage problems, not of one LP; where the split of scarcity rent between stages is not unique (plain example: one vintage serves three identical stages) they differ from ours (see results) |
| 12 | Time: per-stage time-domain reduction (optionally on concatenated stages) | `my.ts = shared` | **G** | `TimeDomainReduction: 0`; GenX reads our 16 × 72 h periods and weights in every stage; stage demand on those periods by F-0.9 §7.0.12 item 4 (per-year load factor, forced periods unscaled) |
| 13 | Transmission expansion by stage, line cost converted like row 4 with the line's WACC and recovery period | none before Gate 10 | **G** | `NetworkExpansion: 0` |
| 14 | CO2 cap by stage | none before Gate 12 | **G**, **L** | `CO2Cap: 0`. **Listed (main finding):** the CO2 cap is the example's only real stage difference (demand differs by 1 MW in one hour, costs not at all). With the cap dropped and no retirement the three stages are identical: everything is built in stage 1, myopic = perfect, regret 0. The plain case therefore checks the discounting and cost conventions of rows 2–5 for vintage 1 only. The **growth variant** (below) adds assumed stage paths to both models so that vintages 2 and 3, build timing and foresight are exercised |
| 15 | `costs_multi_stage.csv`: GenX warns that its multi-stage cost table is approximate (`write_multi_stage_costs`) | – | **L** | not used for judging; objectives come from the per-stage `costs.csv` (myopic) and the DDP bounds (perfect) |
| 16 | Unit commitment, losses, reserves, minimum power, ramps, demand segments | as Gate 6 | **G** | the Gate 6 matched options (`cases/genx_3zone/genx_matched_options.csv`), unchanged |
| 17 | Storage energy/power duration bounds: applied to **total** capacity by stage (GenX's rule, inferred from its result and shown by the judge's diagnostic solve, not read from the GenX source; G8-9, DECISIONS 134(4)) | duration bounded **per vintage** (§7.0.3) | **L** | not matched. GenX builds outside our per-vintage rows are cross-evaluated with those rows left out, and the judge checks GenX's bounds on totals (`reports/drafts/gate-8-evidence-E.md` E.3 item 2). Effect 2.4e-5 (growth variant, myopic stage 3 objective) |

## Growth variant (ASSUMED stage data, both models; reported — judging it is an owner decision)
`cases/genx_3zone_ms_growth` (+ `_growth_myopic`): every GenX number of the example, plus stage demand = 1.0 / 1.15 / 1.30 × the
stage-1 demand (uniform; `load_by_year.csv`, so the perfect case is formulation F-0.8 and loads today) and investment-cost
multipliers by stage — gas CC 1 / 1 / 1, wind 1 / 0.90 / 0.85, solar 1 / 0.80 / 0.70, battery 1 / 0.75 / 0.65
(`stage_cost_multipliers.csv`; FOM unchanged). GenX's stage files get the same demand factor (through our period demand) and the same
`Inv_Cost` multipliers (`make_genx_ms_case.py`). All `assumed / low` with a banner; not GenX data, not a forecast. This is the
gate-8.md q11 idea (assumed stage data) applied on top of the existing example instead of `genx_3zone`. Results: `growth_myopic/`,
`growth_perfect/`.

## Our cases
- `cases/genx_3zone_ms` (perfect; rows 1–7, 9, 10, 12) and `cases/genx_3zone_ms_myopic` (row 8), written by
  `scripts/convert_genx_multistage.py` on top of `cases/genx_3zone` after value-by-value checks (`conversion_checks.txt`).
- GenX side: `scripts/genx_multistage/make_genx_ms_case.py` (settings in `genx_matched_options.csv`), run by
  `.github/workflows/genx-multistage.yml`, results in `myopic/` and `perfect/` next to this file.

## First results (run 51669965284, GenX side; listed, not judged — the judge is G8-9)
| Case | GenX | Ours (perfect foresight) |
|---|---|---|
| `genx_3zone_ms`, DDP (9 iterations, gap 4.2e-5) | bounds [73,742,098,267 ; 73,745,198,109] $ | Z = 73,744,184,473 $ — **inside**. Solved in the session on the case with `load_by_year` = 1 instead of the hourly table (the two differ by 1 MW in one hour; the committed case needs G8-6) |
| same, capacity | MA / CT / ME gas 15,780 / 6,368 / 275 MW, CT wind 1,638, ME wind 15, all in stage 1 | 15,767 / 6,383 / 279, CT wind 1,635 (largest difference 15 MW = 0.06 % of peak) |
| same, mean price MA by stage | 33.06 / 26.92 / 30.37 $/MWh | 33.34 / 31.49 / 33.59 — rent split between identical stages is not unique (row 11) |
| `genx_3zone_ms_growth`, DDP (4 iterations, gap 8.8e-5) | bounds [82,335,303,902 ; 82,342,520,952] $ | Z = 82,336,481,007 $ — **inside** (solved in the same Actions job, `growth_perfect/ours/`) |
| same, capacity by stage | MA gas 15,767 / 18,791 / 20,337; CT wind 1,635 / 1,635 / 3,156; ME wind 0 / 0 / 3,293 | 15,767 / 18,812 / 20,344; 1,635 / 1,635 / 3,182; 0 / 0 / 3,293 (largest difference 26 MW) |
| same, mean price MA / CT / ME | 2021: 31.20 / 28.13 / 31.96; 2031: 34.44 / 31.73 / 36.01; 2041: 34.15 / 30.48 / 34.07 | 31.20 / 28.13 / 31.96; 34.44 / 31.74 / 36.01; 34.15 / 30.50 / 34.07 (largest difference 0.07 %) |
| `genx_3zone_ms`, myopic | stage objectives 4.6295 / 3.0025 / 3.0025 bn $; all capacity in stage 1 = the Gate 6 single-stage GenX result exactly | needs `my.foresight` (G8-4) |
| `genx_3zone_ms_growth`, myopic | stage objectives 4.6295 / 3.6970 / 3.9049 bn $; wind 1,662 → 5,696 → 6,712 MW, battery 233 MW from stage 2 (builds wind earlier than DDP's 1,635 / 1,635 / 6,449) | needs G8-4 |

## Open points for G8-9 (judge)
1. Row 6: decide whether the judged run keeps `Can_Retire = 0` (gate text) or adds the lifetime-retirement variant.
2. Row 8: per-stage myopic objectives need the FOM term of earlier vintages added on our side; regret must be computed on one
   cost basis (fix the myopic builds in the perfect case's LP).
3. Row 11: on the plain example the DDP stage prices are not comparable stage by stage (non-unique rent split); compare the
   growth variant, or the load-weighted present-value price sum.
4. Row 14: owner decision whether the growth variant is judged (recommended: yes, next to the plain example).
5. The plain case `genx_3zone_ms` is formulation F-0.9 only because of the 1 MW / one hour demand difference in stage 3; it loads
   after G8-6. `genx_3zone_ms_growth` is F-0.8 and loads today.
