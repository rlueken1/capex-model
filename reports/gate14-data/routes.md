# Gate 14 data routes (data lead, 2026-12-28; research only, nothing committed)

[C] = opened today (PDFs through the fetch tool's text extraction, some from its stored copy; EIA files downloaded). [R] = recalled or unverified.
Before freezing a target, check transcribed PDF numbers against the page image.

**Main finding: 2023 hourly DA LMP for the Dominion zone and Western Hub is available WITHOUT the PJM key, from EIA, for 7,584 of 8,760 hours.**
August is wholly missing, so this does not meet C13-5 (8,760 h, 0 missing). The key is still needed for a full year.
## Routes
| Need | Source, table, page | Key | Tag | Workspace host |
|---|---|---|---|---|
| Hourly DA LMP, zones, with energy / congestion / loss | `https://www.eia.gov/electricity/wholesalemarkets/csv/pjm_lmp_da_hr_zones_2023.csv`, columns `Dominion Energy LMP`, `(Energy)`, `(Congestion)`, `(Loss)`; 3 title lines, then header; 6,296,248 bytes | no | [C] | 200 |
| Hourly DA LMP, hubs | same folder, `pjm_lmp_da_hr_hubs_2023.csv`, `Western Hub LMP`, `Dominion Hub LMP` | no | [C] | 200 |
| Hourly RT LMP (M2, M3.2) | `pjm_lmp_rt_hr_zones_2023.csv`, `pjm_lmp_rt_hr_hubs_2023.csv` | no | [C] | 200 |
| Hourly DOM load, second source | `pjm_load_act_hr_2023.csv` | no | [C] | 200 |
| Annual DOM DA LMP and components | Market Monitor SOM 2023 sec. 11, Table 11-6, p. 622: `https://www.monitoringanalytics.com/reports/PJM_State_of_the_Market/2023/2023-som-pjm-sec11.pdf` | no | [C] | refused: Actions only |
| Jan-Sep DOM DA LMP | Market Monitor 2023 Q3 report sec. 3, Table 3-54, p. 198: `.../2023/2023q3-som-pjm-sec3.pdf` | no | [C] | Actions only |
| Marginal fuel (M5) | same Q3 report, Tables 3-69 (real-time, p. 209) and 3-71 (day-ahead, p. 211) | no | [C] Jan-Sep only | Actions only |
| CO2 price | RGGI auction releases (below) | no | [C] | Actions only |
| Outage rates | Market Monitor sec. 5, Tables 5-34 (p. 347), 5-33 (p. 346): `.../2023/2023-som-pjm-sec5.pdf`; PJM class averages 2019-2023: `https://www.pjm.com/-/media/DotCom/planning/res-adeq/res-reports/2019-2023-pjm-generating-unit-class-average-values.pdf` | no | [C] | Actions only |
| Full-year hourly DA LMP, metered load | PJM Data Miner 2 | yes | see note 6 | Actions only |

"Actions only" = this workspace's proxy refused the host (403 on connect). Not tested from Actions.
**Not opened:** the 2023 ANNUAL sec. 3 PDF (`2023-som-pjm-sec3.pdf`): the fetch permission timed out. Full-year zonal DA and marginal-fuel table
numbers below are therefore Q3-report numbers; annual numbering differs or is unknown [R]. Owner or an Actions job should open it.
## 1. Prices
- Table 11-6, DOM, load-weighted, 2023: **LMP 37.82 = energy 31.88 + congestion 5.17 + loss 0.77** $/MWh (2022: 90.84 = 75.80 + 13.33 + 1.71).
- Table 3-54, DOM, Jan-Sep 2023: simple average 35.12, load-weighted 37.41. Western Hub Jan-Sep 31.97 (Table 3-34, p. 176).
- Table 11-8 (p. 623), hub DA average 2023: Western Hub 33.07 = 30.31 + 2.53 + 0.23; Dominion Hub 33.52 = 30.31 + 2.92 + 0.29. Page does not say simple or weighted.
- Monthly on/off-peak: Table 3-38 is real-time and PJM-wide only. No free monthly ZONAL DA table was found in what was opened. The EIA files fill that need.
- EIA file coverage, DA: 7,584 h. Missing 1,176 h: Jul 24 (1 h)-Sep 5, Sep 15 (1 h)-Sep 20, Dec 1. RT: 7,392 h, similar gap.
  Full: Jan-Jun, Oct, Nov. Partial: Jul 576 h, Sep 480 h, Dec 720 h. None: Aug.
- Our check of the EIA file (own calculation): components sum to LMP exactly; no blanks or duplicate hours; Western Hub present-hour mean 33.07 equals the published
  full-year 33.07 by coincidence (energy part 30.19 vs 30.31; Jan-Sep 31.76 vs 31.97 published): do not cite it as validation.
  DOM simple mean over present hours 35.73; weighted with our case load 37.23 (published full year 37.82).
  Closing the gap needs missing hours to average 41.12 load-weighted, and 36.15 simple (Jan-Sep). Plausible for summer; consistent, not proof.
- Status risk: EIA's portal pages (`pjm.php`, `data.php`) now redirect to `/electricity/`; the CSVs still answer but no live page linking them was found.
  They could vanish: pin early. sha256 zones `bc0a2ad2f660...`, hubs `2a79138281c8...` (full values in the scratch run; recompute at pinning).
- Terms: file says "EIA collected from PJM". Whether PJM's terms follow the data is unresolved: until settled keep it uncommitted, aggregates only, as C13-5 does.
## 2. Marginal fuel (M5), PJM-wide, no zonal table found
- Real-time, Jan-Sep 2023, share of RT marginal units (Table 3-69): gas CC 71.16, gas CT 10.24, coal 9.26, wind 4.75, gas steam 1.78, gas RICE 1.15, oil CT 0.52, nuclear 0.51 %. Text: gas 84.3 %, coal 9.3 %.
- Day-ahead (Table 3-71) is dominated by virtuals (up-to-congestion 53.83, DEC 18.00, INC 14.68 %): unusable for M5. Use real-time.
- M5 compares a one-zone model with a PJM-wide figure on a different basis (marginal units, not hours): report, do not judge.
## 3. RGGI
- $/short ton: Mar 8 **12.50** (A59), Jun 7 **12.73** (A60), Sep 6 **13.85** (A61), Dec 6 **14.88** (A62) [C]. Simple mean 13.49 (calculated).
  URLs: `https://www.rggi.org/sites/default/files/Uploads/Auction-Materials/{59/PR031023_Auction59,60/PR060923_Auction60,61/PR090823_Auction61,62/PR120823_Auction62}.pdf`
- Virginia: repeal effective **Dec 31, 2023**; remaining obligations due by Mar 1, 2024 (9VAC5-140-6445, `https://register.dls.virginia.gov/details.aspx?id=10564`) [C].
  RGGI's 2023 monitor report: Virginia participated 2021-2023 (p. 5). So covered Virginia units owed allowances for all of 2023.
- Do not charge it to Mount Storm (WV) or the North Carolina plants: neither state took part in 2023 [R]. Unit-size threshold (25 MW) [R].
## 4. Forced outages, %
| Type | Market Monitor EFORd 2023 | EFOF 2023 | PJM class average 2019-2023 (weighted EFORd) |
|---|---|---|---|
| Coal | 11.5 | 7.9 | fossil steam all 14.784 (0-199 MW 17.267; 200-799 15.383; 800+ 12.212) |
| Combined cycle | 3.7 | 2.9 | 4.023 |
| Combustion turbine | 5.0 | 2.3 | 6.167 (0-19 MW 19.363; 20-49 10.085; 50+ 4.687) |
| Nuclear | 0.8 | 0.7 | 1.102 |
| Hydro | 4.6 | 3.3 | 7.391; pumped 4.693 |
| Diesel | 14.0 | 12.1 | utility 8.021; landfill 18.704 |
- Use the 2023 column for the backcast (same year), class averages only for size classes. Both PJM-wide, not Dominion. Planned (EPOF) and maintenance (EMOF) are in Table 5-33.
- EFORd is a demand-hour rate; for a flat hourly derate EFOF + EMOF + EPOF is the consistent set. Nuclear already uses NRC daily status: do not derate twice.
## 5. Net imports
- No published hourly or monthly Dominion figure found. EIA-930 SUBREGION files hold demand only [C, header]; interchange and generation are at PJM level [R].
- Fallback stands: monthly load minus EIA-923 in-zone net generation. It inherits zone-map, loss, and plant-ownership error: label `derived`, low confidence, not a pass/fail target.
## 6. Data Miner 2
- `da_hrl_lmps`: `datetime_beginning_utc`, `datetime_beginning_ept`, `pnode_id`, `pnode_name`, `voltage`, `equipment`, `type`, `zone`, `system_energy_price_da`, `total_lmp_da`, `congestion_price_da`, `marginal_loss_price_da`, `row_is_current`, `version_nbr` [C, gridstatus source].
- Archive (older than 731 days, so all 2023): filter only on date, `type`, `row_is_current`, `version_nbr`; one UTC calendar year per request; no custom sort [C, PJM historic data guide]. Agrees with gate-13.md section 3. So: `type=ZONE` and `type=HUB`, then pick by name.
- `hrl_load_metered`: hourly net energy for load by service territory, with a verified flag [C, description]. Fields `nerc_region`, `mkt_region`, `zone`, `load_area`, `mw`, `is_verified` [R]; archive rule not covered by the guide.
- Identifiers: DOM zone 34964545, WESTERN HUB 51288 [R; not found on any opened page]. Match on `pnode_name` + `type`, not on the id.
## 7. What can be scored without the key
| Metric | Without key |
|---|---|
| M1.1 monthly on/off-peak, M3.1 | 9 good months (Jan-Jun, Oct-Dec; Dec lacks 1 day); Jul, Sep partial, Aug none |
| M1.2 annual bias | load-weighted total and components vs Table 11-6 (full year); on/off-peak split only over present hours |
| M1.3, M1.4, M1.5, M4 | over present hours only; mask the model to the same hours; label "7,584 h"; summer peak under-sampled |
| M1.6 basis | same mask; present-hour mean DOM minus Western Hub +2.66 $/MWh |
| M2, M3.2 | RT over 7,392 h |
| M5 | Jan-Sep, PJM-wide, report only |
| M6 | EIA-923, full year |
| M8.1 | on complete present days only; not an annual $/kW-yr |
**Two traps for the builder**
1. Clock: `cases/pjm_dom_2023/load.csv` is in local prevailing time (`load_meta.csv`). Joined on local hour it correlates 0.998 with the EIA portal load; joined on a running UTC index it is one hour off in summer. Join on local (EPT) hour; handle the 23- and 25-hour days explicitly.
2. The EIA portal load has 256 zero hours (11 days) besides its gaps: treat zeros as missing. On the rest it totals 0.993 of our case load.
## Needs owner
- PJM Data Miner key (already asked): still required for August and a complete year; no longer blocks a first partial scoreboard.
- Annual 2023 sec. 3 PDF: open it for the full-year zonal DA and marginal-fuel tables.
