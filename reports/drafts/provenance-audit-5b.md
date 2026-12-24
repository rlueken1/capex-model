# P31 provenance audit (draft, 2026-12-24)

No data value was changed. All proposed text updates are proposals only.

## Method
- `python scripts/provenance_audit.py <repo> --out reports/drafts/provenance-audit-5b-cells.csv`, run on the `gate-7` checkout
  (working tree as of 2026-12-24; the main session had unrelated uncommitted edits to `scripts/` and `src/capex/audit/`).
- Flags: blank provenance fields (schema section 0); any cell or README/YAML line matching `verify|recall(ed)|from memory|not looked up`;
  load/availability/fuel series with no `_meta` row.
- Citations: web search and page fetch, free public sources, accessed 2026-12-24. Several pages were returned as stored copies.
- "% diff" = (cited - repo) / repo. Cost comparisons are not deflated unless stated (ATB 2024 figures are 2022$, repo is 2024$).

## Counts
4,798 findings: 4,572 `verify` and 226 blank, 0 `no_meta`.
By pattern: "from memory" 4,464, "not looked up" 56, "recalled" 41, "verify" 11 (first match per cell).
By file: `provenance_cells.csv` 3,930, `resources.csv` 558, `assumptions.csv` 254, `load_meta.csv` 42, `fuel_prices_meta.csv` 9, other 5.
Most `verify` hits repeat one set of stylised candidate-cost texts across the `rts_gmlc_x*` family.

| case | blank | verify |
|---|---|---|
| raw | 0 | 3 |
| rts_gmlc | 11 | 4 |
| rts_gmlc_nodal, _nodal_px, _px, _px_cp (each) | 12 | 0 |
| rts_gmlc_x | 11 | 127 |
| rts_gmlc_x_green | 11 | 124 |
| rts_gmlc_x_green_cp | 12 | 12 |
| rts_gmlc_x_hgas | 11 | 131 |
| rts_gmlc_x_lcstor | 11 | 193 |
| rts_gmlc_x_nodal | 11 | 602 |
| rts_gmlc_x_pre15 | 12 | 122 |
| rts_gmlc_x_rep2 / rep4 / rep7 | 11 | 252 / 502 / 877 |
| rts_gmlc_x_ret / _shoulder | 11 | 124 / 107 |
| rts_gmlc_x_tr2 / tr4 / tr8 | 11 | 200 / 398 / 794 |
| all other cases | 0 | 0 |

Blank cells (all in the RTS family):
- `assumptions.csv` G1-G5 (`status=gap`, 20 cases): method and confidence blank (100 + 100), G2 source_id blank (20).
- A13 (`audit_profile`, 4 nodal/px cases): source_id blank.
- est_level blank: N1 (`rts_gmlc_x_pre15`) and one `zones` row (`rts_gmlc_x_green_cp`, row `rts`).

## Citations
| item | repo value | cited value | % diff | source |
|---|---|---|---|---|
| `_hgas` HG1: 2022 Henry Hub mean | "about 6.4-6.5"; knob 7.00 $/MMBtu | 6.45 $/MMBtu | knob: -7.9% (text correct) | https://www.eia.gov/todayinenergy/detail.php?id=55119 |
| Runner, public repo (this repo is public) | 4 vCPU / 16 GB | 4 CPU / 16 GB / 14 GB SSD | 0% | https://docs.github.com/en/actions/reference/runners/github-hosted-runners |
| Runner, private repo | 2 vCPU / 7 GB | 2 CPU / 8 GB | RAM **+14.3%** | same |
| X7/load: peak growth "about +45%" (case: 11,921 / 8,192 MW = +45.5%) | +45% | PJM summer peak 154,144 (2025) to 220,224 (2040) = +42.9%; to 228,544 (2045) = +48.3% | -5% / +7% (on the growth) | https://insidelines.pjm.com/2025-long-term-load-forecast-report-predicts-significant-increase-in-electricity-demand/ |
| X7/load: energy growth "about +70%" (case weighted load: +73%) | 1.73x | 2.9%/yr for 20 years = 1.77x (computed); 10-year rate 4.8%/yr | +2% (on the multiplier) | https://www.pjm.com/-/media/library/reports-notices/load-forecast/2025-load-report.pdf |
| X7: 2,500 MW flat block | design knob | no external equivalent | n/a | keep `assumed`, low |
| X8: retire 1,701 MW oil/coal steam (11.7% of fleet) | design choice | no comparable value; EIA: 6.4 GW coal planned for 2026, almost 4% of the US coal fleet (direction only) | n/a | https://www.eia.gov/todayinenergy/detail.php?id=67427 |
| X9: gas 3.89 $/MMBtu | observed, RTS-GMLC table | not a recalled value | n/a | pinned `rts_gmlc` |
| Battery 4 h all-in (250 + 4 x 350) | 412.5 $/kWh | 334 $/kWh (2024$, bottom-up) | **-19.0%** | https://docs.nrel.gov/docs/fy25osti/93281.pdf |
| Battery energy / power components | 350 $/kWh / 250 $/kW | 241 $/kWh / 372 $/kW | **-31% / +49%** | same |
| Battery 4 h FOM (6 + 4 x 8) | 38 $/kW-yr | 4% of capacity cost per year, about 53 $/kW-yr (computed) | **+40%** | same |
| Battery RTE / life / VOM | 85% / 15 yr / 0 | 85% / 15 yr / 0 | 0% | same |
| Land wind capex / FOM | 1,700 $/kW / 30 $/kW-yr | about 1,480 / 32.5 (inferred from the page's 2030 values and % changes; 2022$) | **-12.9%** / +8% | https://atb.nlr.gov/electricity/2024/land-based_wind |
| Utility PV capex / FOM | 1,300 $/kW / 22 $/kW-yr | 1,430 $/kWac plus grid connection / 24 (2022$) | **+10.0% or more** / +9% | https://atb.nlr.gov/electricity/2024b/utility-scale_pv |
| LDES energy capex | 20 $/kWh | 20 $/kWh or less to cut system cost by 10% or more | 0% | https://www.nature.com/articles/s41560-021-00796-8 |

## Not cited (still unverified)
- Gas CC and CT capex, FOM, heat rate, VOM; LDES power capex, FOM, RTE; 7% real WACC; 1.15 load-shape factor (design choice).
  The ATB 2024 fossil page does not print the values (https://atb.nlr.gov/electricity/2024/fossil_energy_technologies).
- Blocked (permission request not answered; not retried):
  `https://www.eia.gov/outlooks/aeo/assumptions/pdf/elec_cost_perf.pdf`, `https://www.eia.gov/todayinenergy/detail.php?id=64604`.
- `license_class=verify` cells (RTS-GMLC licence) remain open; this audit did not address licensing.

## Needs owner
1. **Battery 4 h cost** is more than 10% from NREL's 2025 update (capex -19%, energy -31%, power +49%, FOM +40%). Keep the stylised
   knob (current recommendation until the ATB file replaces all candidate costs together) or adopt the NREL values with a golden rerun?
2. **Wind and PV capex** are borderline (-13%, +10% or more) before 2022$-to-2024$ escalation, which would narrow wind and widen PV.
   Resolve with the ATB data file, not from page text.
3. **Private-runner RAM** is 8 GB, not 7 GB (`docs/gates/gate-5b.md` section 8, and the basis of the 4 GB RSS target).
   No effect on judged timings, because the repo is public.
4. Files needed: NREL ATB 2024 data file; EIA AEO2025 `elec_cost_perf.pdf` (gas CC/CT).

## Proposed provenance text updates (not applied)
- HG1 basis (`scripts/make_x_family.py`): "2022 Henry Hub annual mean 6.45 $/MMBtu (EIA Today in Energy 55119, accessed 2026-12-24); knob 7.00, nominal 2022$ reference".
- X7 and `load_meta` basis (`scripts/convert_rts_gmlc.py`): "PJM 2025 Load Forecast Report: summer peak 154,144 MW (2025), 220,224 (2040), 228,544 (2045); net energy +2.9%/yr over 20 years"; drop "recalled, not looked up"; keep assumed/low.
- LDES basis: the source is Sepulveda et al. 2021, **Nature Energy** 6:506-516, not "Joule 5(8)" (also in `docs/data-sources.md` and `data/common/sources.csv`).
- Battery basis: cite NREL/TP-93281 (2025 update) and state that the stylised value is above it; correct "FOM ~2.3% of capex" context (NREL uses 4%).
- gate-5b.md section 8: "2 vCPU / 8 GB private".
- `assumptions.csv` gap rows G1-G5: set method=assumed, confidence=low; give G2 and A13 a source_id (generator change in the scripts).
