# cases/rts_gmlc_x_my_shift2_1z

`rts_gmlc_x_my_shift2` on one copper-plate zone `rts` (size fallback for a full-chronology reference). Written by `scripts/make_rts_gmlc_x_my_shift2.py`: no links, hourly load summed, identical thermal and storage candidates merged per tech, VRE candidates kept per source zone; merged values `derived`.

**SYNTHETIC TEST SHAPE (assumed), internal test data, not a forecast.** Sibling of `rts_gmlc_x_my_shift`, whose net-load peak moves only in the tail year 2040. Changes against `rts_gmlc_x_my` (same years, rho 0.07, candidate costs, flat fuel):
1. `existing_by_year.csv`: existing wind and solar x 1.5 in 2030, x 2.0 in 2035 and 2040 (as in `_shift`).
2. `load_hourly_by_year.csv.gz`: non-heating hours +1 %/yr; heating-season (December, January, February) hours x 1.20 (2030), x 1.30 (2035), x 1.38 (2040) of the 2025 base; hours 7-9 and 18-21 of those days a further x 1.20 from 2030.

Peaks by year (`peak_by_year.csv`, derived; net load = load minus existing wind, solar and CSP at the year's MW; dates on the 2020 source calendar):

```
year                           2025        2030        2035        2040
annual_twh                  65.2642     71.9319     76.2178     80.3233
load_peak_mw                11920.6     12528.7     13167.8     13839.5
load_peak_date           2020-08-26  2020-08-26  2020-08-26  2020-08-26
load_peak_hour                   15          15          15          15
load_peak_season             summer      summer      summer      summer
net_load_peak_mw            10683.0     11658.1     12607.9     13386.7
net_load_peak_date       2020-07-26  2020-12-21  2020-12-22  2020-12-22
net_load_peak_hour               18          19          19          19
net_load_peak_season         summer      winter      winter      winter
summer_net_load_peak_mw     10683.0     11128.6     11642.4     12241.6
winter_net_load_peak_mw      8099.8     11658.1     12607.9     13386.7
```

Setting: ts.shoulder on, N = 16, k = 4, `my.ts` default `shared` (formulation F-0.9).
F7-0-2: no age retirement. Test system, internal use only (DECISIONS 34).
