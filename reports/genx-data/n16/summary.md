# GenX cross-check run (G6-7b) -- Actions run 50567123509, commit 807efbf7fa2c2a491d7bea890af8cc7ef453d81b

Matched options per docs/gates/gate-6.md section 4 and cases/genx_3zone/genx_matched_options.csv; GenX reads OUR
periods and weights (genx_inputs/crosscheck_manifest.json). Numbers listed only; judged in G6-8.

## GenX run info
```
julia 1.10.14
wall_s 6.7 (includes model build and output writing)
JuMP 1.33.0
HiGHS_jll 1.16.1+0
HiGHS 1.29.1
MathOptInterface 1.56.1
```

## GenX results (results/)

### status.csv
```
 Status    Solve      Objval
OPTIMAL 3.011563 4629.532251
```

### costs.csv
```
              Costs        Total                Zone1                Zone2                Zone3
             cTotal 4.629532e+09  2.926780396392465e9 1.6796689200138376e9  2.308293440317857e7
               cFix 1.927236e+09        1.193356929e9  7.110870222887249e8 2.2791788999999993e7
               cVar 3.967347e+08  2.415581759246959e8 1.5515598478078723e8    20516.63375199177
              cFuel 2.305400e+09 1.4918652914677694e9  8.134259129443254e8   108383.10386069817
               cNSE 1.622457e+05                  0.0                  0.0    162245.6655658855
             cStart 0.000000e+00                  0.0                  0.0                  0.0
          cUnmetRsv 0.000000e+00                    -                    -                    -
        cNetworkExp 0.000000e+00                    -                    -                    -
cUnmetPolicyPenalty 0.000000e+00                    -                    -                    -
               cCO2 0.000000e+00                  0.0                  0.0                  0.0
```

### capacity.csv
```
                     Resource  Zone  Retrofit_Id  StartCap  RetCap  RetroCap       NewCap       EndCap  CapacityConstraintDual  StartEnergyCap  RetEnergyCap  NewEnergyCap  EndEnergyCap  StartChargeCap  RetChargeCap  NewChargeCap  EndChargeCap
MA_natural_gas_combined_cycle   1.0          NaN       0.0     0.0       0.0 15767.000000 15767.000000                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
CT_natural_gas_combined_cycle   2.0          NaN       0.0     0.0       0.0  6360.592534  6360.592534                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
ME_natural_gas_combined_cycle   3.0          NaN       0.0     0.0       0.0   279.000000   279.000000                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
                  MA_solar_pv   1.0          NaN       0.0     0.0       0.0    -0.000000     0.000000                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
              CT_onshore_wind   2.0          NaN       0.0     0.0       0.0  1662.471024  1662.471024                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
                  CT_solar_pv   2.0          NaN       0.0     0.0       0.0    -0.000000     0.000000                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
              ME_onshore_wind   3.0          NaN       0.0     0.0       0.0    -0.000000     0.000000                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
                   MA_battery   1.0          NaN       0.0     0.0       0.0    -0.000000     0.000000                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
                   CT_battery   2.0          NaN       0.0     0.0       0.0    -0.000000     0.000000                     0.0             0.0           0.0          -0.0           0.0             0.0           0.0           0.0           0.0
                   ME_battery   3.0          NaN       0.0     0.0       0.0    -0.000000     0.000000                     0.0             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
                        Total   NaN          NaN       0.0     0.0       0.0 24069.063558 24069.063558                     NaN             0.0           0.0           0.0           0.0             0.0           0.0           0.0           0.0
```

### nse.csv
```
  Segment   1  1.1      1.2    Total
     Zone 1.0  2.0 3.000000 0.000000
AnnualSum 0.0  0.0 3.244913 3.244913
       t1 0.0  0.0 0.000000 0.000000
       t2 0.0  0.0 0.000000 0.000000
       t3 0.0  0.0 0.000000 0.000000
       t4 0.0  0.0 0.000000 0.000000
       t5 0.0  0.0 0.000000 0.000000
       t6 0.0  0.0 0.000000 0.000000
       t7 0.0  0.0 0.000000 0.000000
       t8 0.0  0.0 0.000000 0.000000
       t9 0.0  0.0 0.000000 0.000000
      t10 0.0  0.0 0.000000 0.000000
      t11 0.0  0.0 0.000000 0.000000
      t12 0.0  0.0 0.000000 0.000000
      t13 0.0  0.0 0.000000 0.000000
      t14 0.0  0.0 0.000000 0.000000
      t15 0.0  0.0 0.000000 0.000000
      t16 0.0  0.0 0.000000 0.000000
      t17 0.0  0.0 0.000000 0.000000
      t18 0.0  0.0 0.000000 0.000000
      t19 0.0  0.0 0.000000 0.000000
      t20 0.0  0.0 0.000000 0.000000
      t21 0.0  0.0 0.000000 0.000000
      t22 0.0  0.0 0.000000 0.000000
      t23 0.0  0.0 0.000000 0.000000
      t24 0.0  0.0 0.000000 0.000000
      t25 0.0  0.0 0.000000 0.000000
      t26 0.0  0.0 0.000000 0.000000
      t27 0.0  0.0 0.000000 0.000000
      t28 0.0  0.0 0.000000 0.000000
      t29 0.0  0.0 0.000000 0.000000
      t30 0.0  0.0 0.000000 0.000000
      t31 0.0  0.0 0.000000 0.000000
      t32 0.0  0.0 0.000000 0.000000
      t33 0.0  0.0 0.000000 0.000000
      t34 0.0  0.0 0.000000 0.000000
      t35 0.0  0.0 0.000000 0.000000
      t36 0.0  0.0 0.000000 0.000000
      t37 0.0  0.0 0.000000 0.000000
      t38 0.0  0.0 0.000000 0.000000
```

Files: ChargingCost.csv, EnergyRevenue.csv, FuelConsumption_plant_MMBTU.csv, FuelConsumption_total_MMBTU.csv, Fuel_cost_plant.csv, NetRevenue.csv, RegSubsidyRevenue.csv, SubsidyRevenue.csv, capacity.csv, capacityfactor.csv, charge.csv, costs.csv, curtailment.csv, emissions.csv, emissions_plant.csv, flow.csv, nse.csv, power.csv, power_balance.csv, prices.csv, reliability.csv, status.csv, storage.csv, storagebal_duals.csv, time_weights.csv, tlosses.csv

## Ours (same case, same N)

### objective.csv
```
component                            id    fuel  value_usd_yr
    Z_inv ma_natural_gas_combined_cycle     NaN  1.193357e+09
    Z_inv ct_natural_gas_combined_cycle     NaN  4.776678e+08
    Z_inv me_natural_gas_combined_cycle     NaN  2.279179e+07
    Z_inv                   ma_solar_pv     NaN  0.000000e+00
    Z_inv               ct_onshore_wind     NaN  2.334192e+08
    Z_inv                   ct_solar_pv     NaN  0.000000e+00
    Z_inv               me_onshore_wind     NaN -0.000000e+00
    Z_inv                    ma_battery     NaN -0.000000e+00
    Z_inv                    ct_battery     NaN -0.000000e+00
    Z_inv                    me_battery     NaN -0.000000e+00
    Z_var ma_natural_gas_combined_cycle   ma_ng  1.733423e+09
    Z_var ct_natural_gas_combined_cycle   ct_ng  9.679858e+08
    Z_var me_natural_gas_combined_cycle   me_ng  1.288997e+05
    Z_var                   ma_solar_pv    none  0.000000e+00
    Z_var               ct_onshore_wind    none  5.961416e+05
    Z_var                   ct_solar_pv    none  0.000000e+00
    Z_var               me_onshore_wind    none  0.000000e+00
    Z_var                    ma_battery storage -2.183587e-10
    Z_var                    ct_battery storage  4.412121e-11
    Z_var                    me_battery storage  0.000000e+00
    Z_use                            ma     NaN  0.000000e+00
    Z_use                            ct     NaN  0.000000e+00
    Z_use                            me     NaN  1.622457e+05
       Z0 ma_natural_gas_combined_cycle     NaN  0.000000e+00
       Z0 ct_natural_gas_combined_cycle     NaN  0.000000e+00
       Z0 me_natural_gas_combined_cycle     NaN  0.000000e+00
       Z0                   ma_solar_pv     NaN  0.000000e+00
       Z0               ct_onshore_wind     NaN  0.000000e+00
       Z0                   ct_solar_pv     NaN  0.000000e+00
       Z0               me_onshore_wind     NaN  0.000000e+00
       Z0                    ma_battery     NaN  0.000000e+00
       Z0                    ct_battery     NaN  0.000000e+00
       Z0                    me_battery     NaN  0.000000e+00
    total                           NaN     NaN  4.629532e+09
```

### capacity.csv
```
                  resource_id  existing_mw       new_mw  existing_mwh  new_mwh  at_xmax  x_reduced_cost_usd_mw_yr
ma_natural_gas_combined_cycle          0.0 15767.000000           NaN      NaN    False                  0.000000
ct_natural_gas_combined_cycle          0.0  6360.592534           NaN      NaN    False                  0.000000
me_natural_gas_combined_cycle          0.0   279.000000           NaN      NaN    False                  0.000000
                  ma_solar_pv          0.0     0.000000           NaN      NaN    False              49151.416438
              ct_onshore_wind          0.0  1662.471024           NaN      NaN    False                  0.000000
                  ct_solar_pv          0.0     0.000000           NaN      NaN    False              49557.818875
              me_onshore_wind          0.0    -0.000000           NaN      NaN    False                  0.000000
                   ma_battery          0.0    -0.000000           0.0     -0.0    False                  0.000000
                   ct_battery          0.0    -0.000000           0.0     -0.0    False                  0.000000
                   me_battery          0.0    -0.000000           0.0     -0.0    False                  0.000000
```

