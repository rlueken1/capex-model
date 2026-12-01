# Assumptions book: pjm5bus

- run_id: f3ed3e9d231943919cc63ad470b5678d
- fingerprint: 55887070bac1319a3c99c385d2144eec845ea409ff34916c9193bf27ddccceff
- case: pjm5bus
- base dollar year: 2024

## Provenance mix by parameter family

  family share_of  observed  derived  estimated  assumed
     VOM    cells     1.000      0.0        0.0    0.000
capacity    cells     1.000      0.0        0.0    0.000
    load    cells     1.000      0.0        0.0    0.000
   other    cells     0.842      0.0        0.0    0.158
     VOM       MW     1.000      0.0        0.0    0.000
capacity       MW     1.000      0.0        0.0    0.000
   other       MW     0.800      0.0        0.0    0.200

## Dollar-year conversions to base 2024$

 dollar_year  factor
        2024     1.0

## Annualization table (formulation 5.2)

(none)

## Counts

                      item      value
                     zones   5.000000
                   periods   1.000000
                     links   6.000000
     resources_thermal_vre   5.000000
         resources_storage   0.000000
                candidates   0.000000
            cfix_overrides   0.000000
availability_values_zeroed   0.000000
         weight_sum_blocks 121.666667

## Overrides and adjustments (cell-level provenance)

- links.ab.base_mva: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.ab.ntc_fwd_mw: observed, high, pjm5: case5.m rateA; a rating of 0 means unlimited in MATPOWER and is written as a blank cell (unlimited, data-schema 3.2)
- links.ab.ntc_rev_mw: observed, high, pjm5: case5.m rateA; a rating of 0 means unlimited in MATPOWER and is written as a blank cell (unlimited, data-schema 3.2)
- links.ab.reactance_pu: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.ad.base_mva: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.ad.reactance_pu: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.ae.base_mva: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.ae.reactance_pu: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.bc.base_mva: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.bc.reactance_pu: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.cd.base_mva: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.cd.reactance_pu: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.de.base_mva: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- links.de.ntc_fwd_mw: observed, high, pjm5: case5.m rateA; a rating of 0 means unlimited in MATPOWER and is written as a blank cell (unlimited, data-schema 3.2)
- links.de.ntc_rev_mw: observed, high, pjm5: case5.m rateA; a rating of 0 means unlimited in MATPOWER and is written as a blank cell (unlimited, data-schema 3.2)
- links.de.reactance_pu: observed, high, pjm5: case5.m branch x and mpc.baseMVA = 100; resistance, charging and angle limits are not used by the lossless DC model
- resources.alta.dollar_year: assumed, low, pjm5: case5.m costs are unitless $/MWh; read as base-year 2024 $ so the deflator factor is 1 (gate-3.md section 2)
- resources.brighton.dollar_year: assumed, low, pjm5: case5.m costs are unitless $/MWh; read as base-year 2024 $ so the deflator factor is 1 (gate-3.md section 2)
- resources.park_city.dollar_year: assumed, low, pjm5: case5.m costs are unitless $/MWh; read as base-year 2024 $ so the deflator factor is 1 (gate-3.md section 2)
- resources.solitude.dollar_year: assumed, low, pjm5: case5.m costs are unitless $/MWh; read as base-year 2024 $ so the deflator factor is 1 (gate-3.md section 2)
- resources.sundance.dollar_year: assumed, low, pjm5: case5.m costs are unitless $/MWh; read as base-year 2024 $ so the deflator factor is 1 (gate-3.md section 2)
