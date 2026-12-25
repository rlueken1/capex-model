# GenX multi-stage run, myopic (G8-7) -- Actions run 51669965284, commit 309977d234c7953c0e902cef239ba70e78e11473

Matched settings per docs/gates/gate-8.md section 6 and cases/genx_3zone_ms/genx_matched_options.csv; GenX reads OUR shared
periods in every stage (genx_inputs/crosscheck_manifest.json). Numbers listed only; judged in G8-9.

## GenX run info
```
julia 1.10.14
wall_s 20.5 (includes model build and output writing)
JuMP 1.33.0
HiGHS_jll 1.16.1+0
HiGHS 1.29.1
MathOptInterface 1.56.1
```
stage demand rule: load_by_year factor x shared-period demand (formulation 7.0.4)

## GenX objective by stage (costs.csv, $; cTotal first)
```
       cost            1            2            3
     cTotal 4.629532e+09 3.697036e+09 3.904891e+09
       cFix 1.927236e+09 9.866351e+08 8.523065e+08
       cVar 3.967347e+08 4.034009e+08 4.527431e+08
      cFuel 2.305400e+09 2.307000e+09 2.599842e+09
       cNSE 1.622457e+05 0.000000e+00 0.000000e+00
     cStart 0.000000e+00 0.000000e+00 0.000000e+00
cNetworkExp 0.000000e+00 0.000000e+00 0.000000e+00
```

## GenX end capacity by stage (MW)
```
                     Resource  Zone            1            2            3
MA_natural_gas_combined_cycle   1.0 15767.000000 17707.393858 20437.259898
CT_natural_gas_combined_cycle   2.0  6360.592534  6360.592534  6543.327592
ME_natural_gas_combined_cycle   3.0   279.000000   279.000000   320.120806
                  MA_solar_pv   1.0     0.000000     0.000000     0.000000
              CT_onshore_wind   2.0  1662.471024  2535.647628  3186.006222
                  CT_solar_pv   2.0     0.000000     0.000000     0.000000
              ME_onshore_wind   3.0     0.000000  3159.857722  3526.172273
                   MA_battery   1.0     0.000000     0.000000     0.000000
                   CT_battery   2.0     0.000000     0.000000     0.000000
                   ME_battery   3.0     0.000000   232.608195   232.608195
```

## GenX end energy capacity by stage (MWh)
```
  Resource  Zone          2          3
ME_battery   3.0 351.578675 505.225345
```

## GenX time-weighted mean price by stage and zone ($/MWh; from the power-balance duals saved by run_genx_ms.jl, divided by the stage's objective multiplier: 1 myopic, DF x OPEXMULT in DDP; conventions.md row 11)
```
 stage  year zone  mean_price_usd_mwh  max_price_usd_mwh  hours  objective_multiplier  dual_scale
     1  2021   z1           34.260222       50000.000000 8760.0                   1.0      1000.0
     1  2021   z2           31.191660       50000.000000 8760.0                   1.0      1000.0
     1  2021   z3           35.019835       50000.000000 8760.0                   1.0      1000.0
     2  2031   z1           34.260222       43971.721575 8760.0                   1.0      1000.0
     2  2031   z2           29.709446       27643.508973 8760.0                   1.0      1000.0
     2  2031   z3           34.181828       43971.721575 8760.0                   1.0      1000.0
     3  2041   z1           34.260222       21196.088078 8760.0                   1.0      1000.0
     3  2041   z2           31.191660       19861.308998 8760.0                   1.0      1000.0
     3  2041   z3           34.240400       21196.088078 8760.0                   1.0      1000.0
```

### costs_multi_stage.csv
```
              Costs  TotalCosts_p1  TotalCosts_p2  TotalCosts_p3
               cFix   1.927236e+09   9.866351e+08   8.523065e+08
               cVar   3.967347e+08   4.034009e+08   4.527431e+08
              cFuel   2.305400e+09   2.307000e+09   2.599842e+09
               cNSE   1.622457e+05   0.000000e+00   0.000000e+00
             cStart   0.000000e+00   0.000000e+00   0.000000e+00
          cUnmetRsv   0.000000e+00   0.000000e+00   0.000000e+00
        cNetworkExp   0.000000e+00   0.000000e+00   0.000000e+00
cUnmetPolicyPenalty   0.000000e+00   0.000000e+00   0.000000e+00
               cCO2   0.000000e+00   0.000000e+00   0.000000e+00
```

### capacities_multi_stage.csv
```
                     Resource  Zone  StartCap_p1    EndCap_p1    EndCap_p2    EndCap_p3
MA_natural_gas_combined_cycle   1.0         -0.0 15767.000000 17707.393858 20437.259898
CT_natural_gas_combined_cycle   2.0         -0.0  6360.592534  6360.592534  6543.327592
ME_natural_gas_combined_cycle   3.0         -0.0   279.000000   279.000000   320.120806
                  MA_solar_pv   1.0         -0.0     0.000000     0.000000     0.000000
              CT_onshore_wind   2.0         -0.0  1662.471024  2535.647628  3186.006222
                  CT_solar_pv   2.0         -0.0     0.000000     0.000000     0.000000
              ME_onshore_wind   3.0         -0.0     0.000000  3159.857722  3526.172273
                   MA_battery   1.0         -0.0     0.000000     0.000000     0.000000
                   CT_battery   2.0         -0.0     0.000000     0.000000     0.000000
                   ME_battery   3.0         -0.0     0.000000   232.608195   232.608195
                        Total   NaN         -0.0 24069.063558 30275.099938 34245.494986
```

Files: capacities_charge_multi_stage.csv, capacities_energy_multi_stage.csv, capacities_multi_stage.csv, costs_multi_stage.csv

## Ours
not run here (the case does not load with the code on this commit, or no --ours given)

