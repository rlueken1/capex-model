# cases/rts_gmlc_x_my_shift_1z

`rts_gmlc_x_my_shift` on one copper-plate zone `rts` (gate-8.md section 5 C8-2: the judged full-chronology reference if the three-zone X0^my run times out, owner q9). Written by `scripts/make_rts_gmlc_x_my_shift.py` with the merge rules of `scripts/g7/make_lcstor_1z.py` (DECISIONS 115(2)): no links, hourly load summed, identical thermal and storage candidates merged per tech, VRE candidates kept per source zone; merged values `derived`.

**ASSUMED, internal test data, not a forecast.** Changes against `rts_gmlc_x_my` (same years 2025/2030/2035 + tail 2040, rho 0.07, candidate costs by vintage, flat fuel):
1. `existing_by_year.csv`: existing wind and solar (tech `wind`, `solar_pv`, `solar_rtpv`) x 1.5 in 2030, x 2.0 in 2035 and 2040; CSP, hydro and all other units flat; candidate rows 0 (DECISIONS 118).
2. `load_hourly_by_year.csv.gz` (F-0.9 section 7.0.12 item 4; key `zone, year, period_id, t`; replaces `load_by_year.csv`): heating-season hours +3 %/yr, other hours +1 %/yr from the 2025 base (= `rts_gmlc_x` load). **Heating season = December, January, February** of the 2020 source calendar (date of the hour = block start date + day of block).

System load and net load (load minus existing wind, solar and CSP output at the year's MW) by year (`peak_by_year.csv`, derived; dates on the 2020 source calendar):

```
year                                           2025        2030        2035        2040
annual_twh                                  65.2642     70.2146     75.6758     81.7149
heating_season_energy_share                  0.2295      0.2472      0.2659      0.2855
load_peak_mw                                11920.6     12528.7     13167.8     13839.5
load_peak_date                           2020-08-26  2020-08-26  2020-08-26  2020-08-26
load_peak_hour                                   15          15          15          15
net_load_peak_mw                            10683.0     11128.6     11642.4     12591.4
net_load_peak_date                       2020-07-26  2020-07-26  2020-07-26  2020-12-22
net_load_peak_hour                               18          18          19          19
top100_net_load_hours_in_heating_season           0           0          11          53
```

**Finding for the review:** with these owner-approved rates the load peak stays in summer in every year; the net-load peak moves to winter only in the tail year 2040, and the reported years 2025-2035 see the winter share of the top-100 net-load hours grow (last row) rather than a moved peak hour.

**Formulation F-0.9: the loader accepts this case only after G8-6** (`load_hourly_by_year`). Setting: ts.shoulder on, N = 16, k = 4, `my.ts` default `shared`; G8-8 runs `shared`, `per_year` and the full-chronology reference X0^my.
F7-0-2: no age retirement. Test system, internal use only (DECISIONS 34).
