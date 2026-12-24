# GenX multi-stage run, perfect (G8-7) -- Actions run 51668418356, commit 69e34043a4e4a0ab5ce985921872b73872bbfb2e

Matched settings per docs/gates/gate-8.md section 6 and cases/genx_3zone_ms/genx_matched_options.csv; GenX reads OUR shared
periods in every stage (genx_inputs/crosscheck_manifest.json). Numbers listed only; judged in G8-9.

## GenX run info
```
julia 1.10.14
wall_s 107.5 (includes model build and output writing)
JuMP 1.33.0
HiGHS_jll 1.16.1+0
HiGHS 1.29.1
MathOptInterface 1.56.1
```
stage demand rule: load_by_year factor x shared-period demand (formulation 7.0.4)

(stage 1: could not read a result table: [Errno 2] No such file or directory: '/home/runner/work/_temp/gxcase/results/results_p1/power_balance_duals.csv')
(stage 2: could not read a result table: [Errno 2] No such file or directory: '/home/runner/work/_temp/gxcase/results/results_p2/power_balance_duals.csv')
(stage 3: could not read a result table: [Errno 2] No such file or directory: '/home/runner/work/_temp/gxcase/results/results_p3/power_balance_duals.csv')
## GenX objective by stage (costs.csv, $; cTotal first)
```
       cost            1            2            3
     cTotal 5.738658e+09 3.867277e+09 4.168881e+09
       cFix 2.508889e+10 5.961979e+09 8.997942e+09
       cVar 3.970735e+08 4.596869e+08 4.563288e+08
      cFuel 2.307418e+09 2.685105e+09 2.624371e+09
       cNSE 0.000000e+00 1.462500e+06 0.000000e+00
     cStart 0.000000e+00 0.000000e+00 0.000000e+00
cNetworkExp 0.000000e+00 0.000000e+00 0.000000e+00
```

## GenX end capacity by stage (MW)
```
                     Resource  Zone            1            2            3
MA_natural_gas_combined_cycle   1.0 15767.000000 18791.462821 20336.653345
CT_natural_gas_combined_cycle   2.0  6382.909067  6567.796245  6567.796245
ME_natural_gas_combined_cycle   3.0   279.000000   605.900000   605.900000
                  MA_solar_pv   1.0     0.000000     0.000000     0.000000
              CT_onshore_wind   2.0  1635.259358  1635.259358  3156.170367
                  CT_solar_pv   2.0     0.000000     0.000000     0.000000
              ME_onshore_wind   3.0     0.000000     0.000000  3293.088427
                   MA_battery   1.0     0.000000     0.000000     0.000000
                   CT_battery   2.0     0.000000     0.000000     0.000000
                   ME_battery   3.0     0.000000     0.000000    97.329395
```

## GenX end energy capacity by stage (MWh)
```
  Resource  Zone         3
ME_battery   3.0 105.79282
```

## DDP bounds (4 iterations; GenX objective units, and x 1e+06 = $)
```
 Iteration_Number   Seconds  Upper_Bound  Lower_Bound  Relative_Gap  upper_bound_usd  lower_bound_usd
              1.0 19.791158 82493.847504 82128.369014      0.004450     8.249385e+10     8.212837e+10
              2.0 23.775192 82493.847504 82309.125266      0.002244     8.249385e+10     8.230913e+10
              3.0 23.851288 82342.520952 82325.174647      0.000211     8.234252e+10     8.232517e+10
              4.0 20.372056 82342.520952 82335.303902      0.000088     8.234252e+10     8.233530e+10
```

final: lower 82335303901.914749 $, upper 82342520952.372253 $, relative gap 8.765e-05

### costs_multi_stage.csv
```
              Costs  TotalCosts_p1  TotalCosts_p2  TotalCosts_p3
               cFix   2.508889e+10   3.839083e+09   3.730933e+09
               cVar   3.283317e+09   2.447605e+09   1.564567e+09
              cFuel   2.307418e+09   1.729014e+09   1.088177e+09
               cNSE   0.000000e+00   7.787086e+06   0.000000e+00
             cStart   0.000000e+00   0.000000e+00   0.000000e+00
          cUnmetRsv   0.000000e+00   0.000000e+00   0.000000e+00
        cNetworkExp   0.000000e+00   0.000000e+00   0.000000e+00
cUnmetPolicyPenalty   0.000000e+00   0.000000e+00   0.000000e+00
               cCO2   0.000000e+00   0.000000e+00   0.000000e+00
```

### capacities_multi_stage.csv
```
                     Resource  Zone  StartCap_p1    EndCap_p1    EndCap_p2    EndCap_p3
MA_natural_gas_combined_cycle   1.0         -0.0 15767.000000 18791.462821 20336.653345
CT_natural_gas_combined_cycle   2.0         -0.0  6382.909067  6567.796245  6567.796245
ME_natural_gas_combined_cycle   3.0         -0.0   279.000000   605.900000   605.900000
                  MA_solar_pv   1.0         -0.0     0.000000     0.000000     0.000000
              CT_onshore_wind   2.0         -0.0  1635.259358  1635.259358  3156.170367
                  CT_solar_pv   2.0         -0.0     0.000000     0.000000     0.000000
              ME_onshore_wind   3.0         -0.0     0.000000     0.000000  3293.088427
                   MA_battery   1.0         -0.0     0.000000     0.000000     0.000000
                   CT_battery   2.0         -0.0     0.000000     0.000000     0.000000
                   ME_battery   3.0         -0.0     0.000000     0.000000    97.329395
                        Total   NaN         -0.0 24064.168425 27600.418425 34056.937778
```

Files: capacities_charge_multi_stage.csv, capacities_energy_multi_stage.csv, capacities_multi_stage.csv, costs_multi_stage.csv, stats_multi_stage.csv

## Ours (same case; listed only)

### pv_cost_by_year.csv
```
  year component  undiscounted_usd       pv_usd    omega
2021.0       inv      2.038404e+10 1.685514e+10 8.268790
2021.0       fom      0.000000e+00 0.000000e+00 8.268790
2021.0       var      2.704492e+10 2.236288e+10 8.268790
2021.0       use      0.000000e+00 0.000000e+00 8.268790
2021.0        z0      0.000000e+00 0.000000e+00 8.268790
2031.0       inv      2.309929e+10 1.229922e+10 5.324503
2031.0       fom      0.000000e+00 0.000000e+00 5.324503
2031.0       var      3.144848e+10 1.674475e+10 5.324503
2031.0       use      1.462500e+07 7.787086e+06 5.324503
2031.0        z0      0.000000e+00 0.000000e+00 5.324503
2041.0       inv      1.024217e+10 3.511625e+09 3.428595
2041.0       fom      0.000000e+00 0.000000e+00 3.428595
2041.0       var      3.078544e+10 1.055508e+10 3.428595
2041.0       use      0.000000e+00 0.000000e+00 3.428595
2041.0        z0      0.000000e+00 0.000000e+00 3.428595
   NaN     total      1.430190e+11 8.233648e+10      NaN
```

### capacity_by_year.csv
```
                  resource_id  year column  existing          new        total alive_vintages
ma_natural_gas_combined_cycle  2021      x       0.0 15767.000000 15767.000000           2021
ma_natural_gas_combined_cycle  2031      x       0.0 18812.394844 18812.394844      2021 2031
ma_natural_gas_combined_cycle  2041      x       0.0 20344.168352 20344.168352 2021 2031 2041
ct_natural_gas_combined_cycle  2021      x       0.0  6382.909067  6382.909067           2021
ct_natural_gas_combined_cycle  2031      x       0.0  6546.864222  6546.864222      2021 2031
ct_natural_gas_combined_cycle  2041      x       0.0  6546.864222  6546.864222      2021 2031
me_natural_gas_combined_cycle  2021      x       0.0   279.000000   279.000000           2021
me_natural_gas_combined_cycle  2031      x       0.0   605.900000   605.900000      2021 2031
me_natural_gas_combined_cycle  2041      x       0.0   605.900000   605.900000      2021 2031
                  ma_solar_pv  2021      x       0.0    -0.000000    -0.000000            NaN
                  ma_solar_pv  2031      x       0.0    -0.000000    -0.000000            NaN
                  ma_solar_pv  2041      x       0.0    -0.000000    -0.000000            NaN
              ct_onshore_wind  2021      x       0.0  1635.259358  1635.259358           2021
              ct_onshore_wind  2031      x       0.0  1635.259358  1635.259358           2021
              ct_onshore_wind  2041      x       0.0  3181.693831  3181.693831      2021 2041
                  ct_solar_pv  2021      x       0.0    -0.000000    -0.000000            NaN
                  ct_solar_pv  2031      x       0.0    -0.000000    -0.000000            NaN
                  ct_solar_pv  2041      x       0.0    -0.000000    -0.000000            NaN
              me_onshore_wind  2021      x       0.0    -0.000000    -0.000000            NaN
              me_onshore_wind  2031      x       0.0    -0.000000    -0.000000            NaN
              me_onshore_wind  2041      x       0.0  3293.088427  3293.088427           2041
                   ma_battery  2021     xP       0.0    -0.000000    -0.000000            NaN
                   ma_battery  2031     xP       0.0    -0.000000    -0.000000            NaN
                   ma_battery  2041     xP       0.0    -0.000000    -0.000000            NaN
                   ct_battery  2021     xP       0.0    -0.000000    -0.000000            NaN
                   ct_battery  2031     xP       0.0    -0.000000    -0.000000            NaN
                   ct_battery  2041     xP       0.0    -0.000000    -0.000000            NaN
                   me_battery  2021     xP       0.0    -0.000000    -0.000000            NaN
                   me_battery  2031     xP       0.0    -0.000000    -0.000000            NaN
                   me_battery  2041     xP       0.0    89.814387    89.814387           2041
                   ma_battery  2021     xE       0.0    -0.000000    -0.000000            NaN
                   ma_battery  2031     xE       0.0    -0.000000    -0.000000            NaN
                   ma_battery  2041     xE       0.0    -0.000000    -0.000000            NaN
                   ct_battery  2021     xE       0.0    -0.000000    -0.000000            NaN
                   ct_battery  2031     xE       0.0    -0.000000    -0.000000            NaN
                   ct_battery  2041     xE       0.0    -0.000000    -0.000000            NaN
                   me_battery  2021     xE       0.0    -0.000000    -0.000000            NaN
                   me_battery  2031     xE       0.0    -0.000000    -0.000000            NaN
                   me_battery  2041     xE       0.0    97.624334    97.624334           2041
```

our Z (sum of pv_usd) = 164672962013.715851 $

