# Gate 13 judge (C13-1 to C13-4)

Inputs besides the committed files: eia860, eia923, eia930, run_out.

## C13-1: PASS

| quantity | case value | reference | difference | band | result | note |
|---|---|---|---|---|---|---|
| plants without an in/out decision and a written reason | 0 | 0 |  | = 0 | PASS |  |
| PJM-area plants of VA, NC, WV absent from the zone map | 0 | 0 |  | = 0 | PASS | EIA-860 balancing authority PJM, a unit operable in 2023 |
| plants of VA, NC, WV with blank balancing authority, not in the zone map | 0 | - |  |  | INFO |  |
| in-zone 2023 generators missing from fleet.csv | 0 | 0 |  | = 0 | PASS | of 822 in EIA-860; |
| generators in fleet.csv that EIA-860 does not have (or listed twice) | 0 | 0 |  | = 0 | PASS |  |
| in-zone 2023 generators missing from resources.csv | 0 | 0 |  | = 0 | PASS | of 822 in EIA-860; |
| generators in resources.csv that EIA-860 does not have (or listed twice) | 0 | 0 |  | = 0 | PASS |  |
| units with in-service date blank or not EIA-860's | 0 | 0 |  | = 0 | PASS |  |
| 2023 retirements with retirement date blank or not EIA-860's | 0 | 0 |  | = 0 | PASS | of 39 retired units |
| units whose year-end flag differs from EIA-860 | 0 | 0 |  | = 0 | PASS |  |
| units whose case MW differs from EIA-860 by > 0.05 MW | 0 | 0 |  | = 0 | PASS | sum of differences 0.0 MW; summer MW, nameplate for wind and solar |
| plants whose grid_voltage_kv in fleet.csv differs from EIA-860 | 0 | 0 |  | = 0 | PASS |  |
| attempt 1 (all units): zone total, MW | 30,021.4 | 28,127.5 | +6.73% | ±5% | FAIL (not the verdict) | case MW; class and year-end status re-derived from EIA-860 |
| attempt 1 (all units): Combined Cycle, MW | 9,053.4 | 9,138.0 | -0.93% | ±10% | PASS (not the verdict) | case MW; class and year-end status re-derived from EIA-860 |
| attempt 1 (all units): CT - Natural Gas, MW | 3,896.9 | 3,835.3 | +1.61% | ±10% | PASS (not the verdict) | case MW; class and year-end status re-derived from EIA-860 |
| attempt 1 (all units): Steam - Coal, MW | 2,533.5 | 2,473.2 | +2.44% | ±10% | PASS (not the verdict) | case MW; class and year-end status re-derived from EIA-860 |
| attempt 1 (all units): Nuclear, MW | 3,568.0 | 3,581.3 | -0.37% | ±10% | PASS (not the verdict) | case MW; class and year-end status re-derived from EIA-860 |
| attempt 1 (all units): Solar, MW | 5,288.4 | 4,089.2 | +29.33% | ±10% | FAIL (not the verdict) | case MW; class and year-end status re-derived from EIA-860 |
| attempt 2 (>= 69 kV): zone total, MW | 27,918.0 | 28,127.5 | -0.74% | ±5% | PASS | case MW; class and year-end status re-derived from EIA-860; voltage from the EIA-860 plant file, field Grid Voltage (kV) |
| attempt 2 (>= 69 kV): Combined Cycle, MW | 9,053.4 | 9,138.0 | -0.93% | ±10% | PASS | case MW; class and year-end status re-derived from EIA-860; voltage from the EIA-860 plant file, field Grid Voltage (kV) |
| attempt 2 (>= 69 kV): CT - Natural Gas, MW | 3,896.9 | 3,835.3 | +1.61% | ±10% | PASS | case MW; class and year-end status re-derived from EIA-860; voltage from the EIA-860 plant file, field Grid Voltage (kV) |
| attempt 2 (>= 69 kV): Steam - Coal, MW | 2,533.5 | 2,473.2 | +2.44% | ±10% | PASS | case MW; class and year-end status re-derived from EIA-860; voltage from the EIA-860 plant file, field Grid Voltage (kV) |
| attempt 2 (>= 69 kV): Nuclear, MW | 3,568.0 | 3,581.3 | -0.37% | ±10% | PASS | case MW; class and year-end status re-derived from EIA-860; voltage from the EIA-860 plant file, field Grid Voltage (kV) |
| attempt 2 (>= 69 kV): Solar, MW | 3,768.6 | 4,089.2 | -7.84% | ±10% | PASS | case MW; class and year-end status re-derived from EIA-860; voltage from the EIA-860 plant file, field Grid Voltage (kV) |
| attempt 2 at other voltage limits |  | - |  |  | INFO | ≥ 34 kV: total +4.8%, solar +24.8%; ≥ 46 kV: total -0.7%, solar -7.8%; ≥ 100 kV: total -1.8%, solar -10.1%; ≥ 138 kV: total -10.0%, solar -45.6% |
| attempt 2 leaves out, MW | 2,103.4 | - |  |  | INFO | 580 units; battery 71, ct_oil 27, ct_other 13, hydro 12, ic 216, solar 1520, steam_gas 19, steam_other 214, wind 12 |
| of that, plants with no voltage reported, MW | 0 | - |  |  | INFO |  |

## C13-2: PASS

| quantity | case value | reference | difference | band | result | note |
|---|---|---|---|---|---|---|
| blank provenance cells (heat rate, VOM, FOM, storage parameters) | 0 | 0 |  | = 0 | PASS |  |
| cells resting on the row default (EIA-860) instead of their own provenance | 0 | - |  |  | INFO |  |
| units labelled observed whose heat rate is not EIA-923's within 1 % | 0 | 0 |  | = 0 | PASS | of 470; |
| units estimated although EIA-923 has a value inside 6-20 | 0 | - |  |  | INFO |  |
| share of year-end fossil MW with an observed heat rate | 0.9922 | - |  | ≥ 0.8 | PASS | re-derived: label level 1-2, value inside 6-20 and within 1 % of EIA-923 fuel / net generation |
| level-3 back-test, median absolute error (re-derived) | 0.08047 | - |  | ≤ 0.1 | PASS | national class median without the plant itself, 69 plant x prime-mover groups |
| same, each generator counted once | 0.04059 | - |  |  | INFO | 470 generators |
| same, by class (median error) |  | - |  |  | INFO | coal 7.3% (n=4), combined_cycle 6.7% (n=12), ct_gas 6.6% (n=7), ct_oil 6.5% (n=8), ct_other 45.5% (n=2), ic 8.4% (n=26), nuclear 0.0% (n=2), steam_gas 5.9% (n=2), steam_other 12.0% (n=6) |
| units carrying a level-3 estimate | 106 | - |  |  | INFO | diesel 83, steam_other 14, steam_gas 5, ct_oil 3, ct_gas 1 |
| level-3 back-test, median absolute error (builder's rows) | 0.08044 | - |  | ≤ 0.1 | PASS (not the verdict) | 69 rows; builder file, not re-derived |
| run is of this case | pjm_dom_2023 | pjm_dom_2023 |  | = pjm_dom_2023 | PASS | commit e0a620281, fingerprint 326ee62e186e |
| weighted hours of the year in the run | 8,760.0 | 8,760.0 |  | = 8760.0 | PASS |  |
| hours of the case's full blocks not modelled as themselves | 0 | 0 |  | = 0 | PASS | 8712 hours in full blocks, 8712 in the run |
| remainder hours represented by another block | 48 | - |  |  | INFO | p122: not dispatched on their own data (formulation 1.2); finding for Gate 14 |
| unserved energy, GWh (reported, not judged) | 0 | - |  |  | INFO | 0.00% of load, 0 hours |
| run health | pass | pass |  | = pass | PASS |  |
| price-setter shares by class (reported) |  | - |  |  | INFO | MARGINAL_UNIT 58.3%, STORAGE_CH 23.6%, STORAGE_DIS 18.1% |
| price-setter shares by technology (reported) |  | - |  |  | INFO | combined_cycle 37.5%, pumped_storage 23.9%, battery,pumped_storage 16.0%, ct_gas 10.8%, coal 6.2%, steam_other 3.6%, battery 1.8%, steam_gas 0.3% |
| UNEXPLAINED zone-hours | 0 | 0 |  | = 0 | PASS | counted from price_setter.csv; the larger of that and health.csv |
| assumptions book written | True | True |  | = True | PASS |  |

## C13-3: FAIL

| quantity | case value | reference | difference | band | result | note |
|---|---|---|---|---|---|---|
| load hours with a value | 8760 | 8760 |  | = 8760 | PASS |  |
| load hours filled (no value at the source) | 49 | - |  | ≤ 24 | FAIL | counted from EIA-930 PJM/DOM: 49 empty, 0 reported but replaced; aligned on clock time |
| annual energy, TWh | 116.3 | - |  | ±2% | NOT JUDGED | no row in load_second_source.csv |
| annual peak, MW | 22,050.0 | 21,993.0 | +0.26% | ±3% | PASS | second source pjm_load_forecast; page number not confirmed |
| solar: worst month (Oct), GWh | 682.6 | 685.7 | -0.46% | ±2% | PASS | 12 of 12 months inside; year 8108.2 vs 8128.9 GWh; 183 mapped plants |
| solar: sum of absolute plant-month differences, share of the year | 0.002546 | - |  |  | INFO | shows errors that cancel in the zone sum |
| solar: plants with no 2023 generation in EIA-923, MW | 351.1 | - |  |  | INFO | 10 plants, 31.3 GWh in the case |
| solar: worst month with those plants counted | +5.5% | - |  |  | INFO | Dec; 11 of 12 months inside ±2 % |
| wind: worst month (Jun), GWh | 87.6 | 87.6 | +0.00% | ±2% | PASS | 12 of 12 months inside; year 1433.7 vs 1433.7 GWh; 4 mapped plants |
| wind: sum of absolute plant-month differences, share of the year | 8.78e-06 | - |  |  | INFO | shows errors that cancel in the zone sum |
| wind: plants with no 2023 generation in EIA-923, MW | 0 | - |  |  | INFO | 0 plants, 0.0 GWh in the case |
| hydro: worst month (Sep), GWh | 27.09 | 27.16 | -0.25% | ±2% | PASS | 12 of 12 months inside; year 600.2 vs 600.4 GWh; 7 mapped plants |
| hydro: sum of absolute plant-month differences, share of the year | 0.0003396 | - |  |  | INFO | shows errors that cancel in the zone sum |
| hydro: plants with no 2023 generation in EIA-923, MW | 3 | - |  |  | INFO | 2 plants, 1.7 GWh in the case |
| hydro: worst month with those plants counted | +0.3% | - |  |  | INFO | Apr; 12 of 12 months inside ±2 % |

## C13-4: PASS

| quantity | case value | reference | difference | band | result | note |
|---|---|---|---|---|---|---|
| daily gas values of 2023 | 365 | 365 |  | = 365 | PASS |  |
| annual mean gas price, $/MMBtu | 3.81 | 3.698 | +3.02% | ±10% | PASS | re-derived from 15 in-zone plants that publish cost; close to circular: after DECISIONS 172 the series is scaled to the same receipts |
| hours where the model's gas price is not the daily value | 0 | 0 |  | = 0 | PASS |  |
| fuels used by a unit without a 2023 price with provenance | 0 | 0 |  | = 0 | PASS |  |
| fuel hubs in use whose price is an assumption | 3 | - |  |  | INFO | dom_lfg, dom_msw, dom_wood |

`GATE13 JUDGE: C13-1=PASS C13-2=PASS C13-3=FAIL C13-4=PASS`
