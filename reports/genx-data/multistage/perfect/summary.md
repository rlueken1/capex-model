# GenX multi-stage run, perfect (G8-7) -- Actions run 51669965284, commit 309977d234c7953c0e902cef239ba70e78e11473

Matched settings per docs/gates/gate-8.md section 6 and cases/genx_3zone_ms/genx_matched_options.csv; GenX reads OUR shared
periods in every stage (genx_inputs/crosscheck_manifest.json). Numbers listed only; judged in G8-9.

## GenX run info
```
julia 1.10.14
wall_s 180.5 (includes model build and output writing)
JuMP 1.33.0
HiGHS_jll 1.16.1+0
HiGHS 1.29.1
MathOptInterface 1.56.1
```
stage demand rule: formulation F-0.9 7.0.12 item 4 (my.ts = shared), computed in make_genx_ms_case.py: stage hours of load_hourly_by_year at the shared representative blocks, non-forced periods x s_{z,y} (capex.ts.profiles.factors), forced periods as they are

## GenX objective by stage (costs.csv, $; cTotal first)
```
       cost            1            2            3
     cTotal 5.740035e+09 3.002660e+09 3.002660e+09
       cFix 2.511500e+10 2.480218e+09 2.480218e+09
       cVar 3.968366e+08 3.968366e+08 3.968366e+08
      cFuel 2.305837e+09 2.305837e+09 2.305837e+09
       cNSE 3.724328e+04 3.724328e+04 3.724328e+04
     cStart 0.000000e+00 0.000000e+00 0.000000e+00
cNetworkExp 0.000000e+00 0.000000e+00 0.000000e+00
```

## GenX end capacity by stage (MW)
```
                     Resource  Zone            1            2            3
MA_natural_gas_combined_cycle   1.0 15780.171474 15780.171474 15780.171474
CT_natural_gas_combined_cycle   2.0  6367.868682  6367.868682  6367.868682
ME_natural_gas_combined_cycle   3.0   275.127855   275.127855   275.127855
                  MA_solar_pv   1.0     0.000000     0.000000     0.000000
              CT_onshore_wind   2.0  1637.538214  1637.538214  1637.538214
                  CT_solar_pv   2.0     0.000000     0.000000     0.000000
              ME_onshore_wind   3.0    14.609384    14.609384    14.609384
                   MA_battery   1.0     0.000000     0.000000     0.000000
                   CT_battery   2.0     0.000000     0.000000     0.000000
                   ME_battery   3.0     0.000000     0.000000     0.000000
```

## GenX time-weighted mean price by stage and zone ($/MWh; from the power-balance duals saved by run_genx_ms.jl, divided by the stage's objective multiplier: 1 myopic, DF x OPEXMULT in DDP; conventions.md row 11)
```
 stage  year zone  mean_price_usd_mwh  max_price_usd_mwh  hours  objective_multiplier  dual_scale
     1  2021   z1           33.059427       46330.114678 8760.0              8.268790      1000.0
     1  2021   z2           30.260110       46330.114678 8760.0              8.268790      1000.0
     1  2021   z3           33.538929       50000.000000 8760.0              8.268790      1000.0
     2  2031   z1           26.922746        5722.582185 8760.0              5.324503      1000.0
     2  2031   z2           24.123428        5722.582185 8760.0              5.324503      1000.0
     2  2031   z3           32.037811       50000.000000 8760.0              5.324503      1000.0
     3  2041   z1           30.368322       20814.205202 8760.0              3.428595      1000.0
     3  2041   z2           27.569004       20814.205202 8760.0              3.428595      1000.0
     3  2041   z3           33.760599       50000.000000 8760.0              3.428595      1000.0
```

## DDP bounds (9 iterations; GenX objective units, and x 1e+06 = $)
```
 Iteration_Number   Seconds  Upper_Bound  Lower_Bound  Relative_Gap  upper_bound_usd  lower_bound_usd
              1.0 16.925756 73896.590692 73133.525215      0.010434     7.389659e+10     7.313353e+10
              2.0 17.652304 73896.590692 73330.834959      0.007715     7.389659e+10     7.333083e+10
              3.0 20.265599 73896.590692 73451.151321      0.006064     7.389659e+10     7.345115e+10
              4.0 20.000323 73859.300130 73715.213359      0.001955     7.385930e+10     7.371521e+10
              5.0 16.453350 73787.213667 73730.915431      0.000764     7.378721e+10     7.373092e+10
              6.0 15.888532 73787.213667 73737.021646      0.000681     7.378721e+10     7.373702e+10
              7.0 16.315099 73764.538600 73739.838606      0.000335     7.376454e+10     7.373984e+10
              8.0 17.084292 73763.777284 73741.102564      0.000307     7.376378e+10     7.374110e+10
              9.0 19.128799 73745.198109 73742.098267      0.000042     7.374520e+10     7.374210e+10
```

final: lower 73742098266.802368 $, upper 73745198108.851395 $, relative gap 4.204e-05

### costs_multi_stage.csv
```
              Costs  TotalCosts_p1  TotalCosts_p2  TotalCosts_p3
               cFix   2.511500e+10   1.597081e+09   1.028405e+09
               cVar   3.281359e+09   2.112958e+09   1.360592e+09
              cFuel   2.305837e+09   1.484792e+09   9.560989e+08
               cNSE   3.079569e+05   1.983020e+05   1.276921e+05
             cStart   0.000000e+00   0.000000e+00   0.000000e+00
          cUnmetRsv   0.000000e+00   0.000000e+00   0.000000e+00
        cNetworkExp   0.000000e+00   0.000000e+00   0.000000e+00
cUnmetPolicyPenalty   0.000000e+00   0.000000e+00   0.000000e+00
               cCO2   0.000000e+00   0.000000e+00   0.000000e+00
```

### capacities_multi_stage.csv
```
                     Resource  Zone  StartCap_p1    EndCap_p1    EndCap_p2    EndCap_p3
MA_natural_gas_combined_cycle   1.0         -0.0 15780.171474 15780.171474 15780.171474
CT_natural_gas_combined_cycle   2.0         -0.0  6367.868682  6367.868682  6367.868682
ME_natural_gas_combined_cycle   3.0         -0.0   275.127855   275.127855   275.127855
                  MA_solar_pv   1.0         -0.0     0.000000     0.000000     0.000000
              CT_onshore_wind   2.0         -0.0  1637.538214  1637.538214  1637.538214
                  CT_solar_pv   2.0         -0.0     0.000000     0.000000     0.000000
              ME_onshore_wind   3.0         -0.0    14.609384    14.609384    14.609384
                   MA_battery   1.0         -0.0     0.000000     0.000000     0.000000
                   CT_battery   2.0         -0.0     0.000000     0.000000     0.000000
                   ME_battery   3.0         -0.0     0.000000     0.000000     0.000000
                        Total   NaN         -0.0 24075.315610 24075.315610 24075.315610
```

Files: capacities_charge_multi_stage.csv, capacities_energy_multi_stage.csv, capacities_multi_stage.csv, costs_multi_stage.csv, stats_multi_stage.csv

## Ours
not run here (the case does not load with the code on this commit, or no --ours given)

