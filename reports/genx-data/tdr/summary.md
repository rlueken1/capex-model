# GenX native-TDR comparison (G6-7c) -- Actions run 50709607294, commit 634b4a4f2ae3855d96509e9023c8d2de3f669498

Reported, not judged (docs/gates/gate-6.md section 4). Same data and options as the matched run in `../n16/`; the only
difference is who picks the representative periods. `diff` = ours - GenX.

- **GenX sample:** 11 periods x 168 h = 1,848 h (k-means + extreme periods, example's own TDR settings, RNG seed 0); weights scaled to 8,760 h. Representative weeks x weeks represented: wk 4 x 4, wk 8 x 8, wk 12 x 4, wk 17 x 5, wk 20 x 6, wk 23 x 8, wk 29 x 1, wk 34 x 11, wk 46 x 3, wk 48 x 1, wk 51 x 1.
- **Our sample:** N = 26 periods x 72 h = 1,872 h (`ts.mode = clustered`, k-medoids + forced periods, `ts.shoulder` off).
- **Full-year check:** both fleets dispatched over all 8,760 h by our model (fixed fleet, storage cyclic in 72 h).
- **Health of our five solves:** ours 35 pass/1 warn/0 fail; fy_ours 35 pass/0 warn/0 fail; fy_genx 35 pass/0 warn/0 fail; shoulder 36 pass/1 warn/0 fail; fy_shoulder 35 pass/0 warn/0 fail.

| metric | location | ours | GenX | diff | diff % of GenX |
|---|---|---|---|---|---|
| objective_musd | system | 4,643.129 | 4,581.173 | 61.956 | +1.35% |
| fixed_cost_musd | system | 1,927.236 | 1,806.989 | 120.247 | +6.65% |
| annual_load_twh | system | 117.305 | 114.697 | 2.608 | +2.27% |
| peak_load_mw | system | 23,770.000 | 23,770.000 | 0.000 | +0.00% |
| unserved_mwh | system | 3.245 | 139.815 | -136.570 | -97.68% |
| build_mw | ma_natural_gas_combined_cycle | 15,767.000 | 15,667.000 | 100.000 | +0.64% |
| build_mw | ct_natural_gas_combined_cycle | 6,360.593 | 7,474.905 | -1,114.312 | -14.91% |
| build_mw | me_natural_gas_combined_cycle | 279.000 | 266.000 | 13.000 | +4.89% |
| build_mw | ma_solar_pv | 0.000 | -0.000 | 0.000 |  |
| build_mw | ct_onshore_wind | 1,662.471 | 271.504 | 1,390.967 | +512.32% |
| build_mw | ct_solar_pv | 0.000 | -0.000 | 0.000 |  |
| build_mw | me_onshore_wind | 0.000 | -0.000 | 0.000 |  |
| build_mw | ma_battery | -0.000 | -0.000 | 0.000 |  |
| build_mw | ct_battery | -0.000 | -0.000 | 0.000 |  |
| build_mw | me_battery | -0.000 | -0.000 | 0.000 |  |
| energy_twh | ma_natural_gas_combined_cycle | 68.015 | 65.814 | 2.201 | +3.34% |
| energy_twh | ct_natural_gas_combined_cycle | 43.369 | 48.038 | -4.669 | -9.72% |
| energy_twh | me_natural_gas_combined_cycle | 0.005 | 0.004 | 0.000 | +9.14% |
| energy_twh | ma_solar_pv | 0.000 | 0.000 | 0.000 |  |
| energy_twh | ct_onshore_wind | 5.916 | 0.840 | 5.075 | +604.11% |
| energy_twh | ct_solar_pv | 0.000 | 0.000 | 0.000 |  |
| energy_twh | me_onshore_wind | 0.000 | 0.000 | 0.000 |  |
| energy_twh | ma_battery | 0.000 | 0.000 | 0.000 |  |
| energy_twh | ct_battery | 0.000 | 0.000 | 0.000 |  |
| energy_twh | me_battery | 0.000 | 0.000 | 0.000 |  |
| price_time_wtd | ma | 34.260 | 34.219 | 0.042 | +0.12% |
| price_load_wtd | ma | 40.866 | 41.154 | -0.289 | -0.70% |
| price_time_wtd | ct | 31.192 | 31.343 | -0.151 | -0.48% |
| price_load_wtd | ct | 37.765 | 38.270 | -0.505 | -1.32% |
| price_time_wtd | me | 35.011 | 34.929 | 0.082 | +0.23% |
| price_load_wtd | me | 42.191 | 42.437 | -0.245 | -0.58% |
| full_year_cost_musd | system | 4,953.666 | 4,657.299 | 296.368 | +6.36% |
| full_year_unserved_mwh | system | 6,296.241 | 354.783 | 5,941.459 | +1674.68% |

## Both fleets on the full year, plus ours with `ts.shoulder` on (k = 4, same N)

| fleet picked by | gas CC MW | wind MW | solar MW | battery MW | sample cost M$ | full-year cost M$ | full-year unserved MWh |
|---|---|---|---|---|---|---|---|
| ours | 22,406.593 | 1,662.471 | 0.000 | 0.000 | 4,643.129 | 4,953.666 | 6,296.241 |
| GenX native | 23,407.905 | 271.504 | 0.000 | 0.000 | 4,581.173 | 4,657.299 | 354.783 |
| ours, shoulder on | 23,452.794 | 216.380 | 0.000 | 139.751 | 4,650.444 | 4,647.687 | 0.000 |

## What each sample says about the year

| quantity | location | full year | GenX sample | our sample |
|---|---|---|---|---|
| mean capacity factor | ma_solar_pv | 0.178 | 0.191 |  |
| mean capacity factor | ct_onshore_wind | 0.413 | 0.353 |  |
| mean capacity factor | ct_solar_pv | 0.183 | 0.196 |  |
| mean capacity factor | me_onshore_wind | 0.472 | 0.463 |  |
| mean gas price $/MMBtu | ma_ng | 2.970 | 2.965 |  |
| mean gas price $/MMBtu | ct_ng | 2.675 | 2.697 |  |
| mean gas price $/MMBtu | me_ng | 2.675 | 2.697 |  |
| mean system load MW | system | 13,390.937 | 13,093.264 | 13,390.937 |
| hours with load > 95% of peak | system | 27.000 | 11.030 | 7.000 |
| hours with load > 90% of peak | system | 66.000 | 23.063 | 17.000 |
| hours with load > 80% of peak | system | 306.000 | 117.321 | 406.000 |

Ours is blank where the sample is rescaled to the full-year mean by construction (availability, fuel price; see ours/ts_fit.csv).
