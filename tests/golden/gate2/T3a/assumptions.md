# Assumptions book: T3a

- run_id: 520dcd6d4abd41a688d24bb1ab3e9a42
- fingerprint: 3792272acc364a255a4d60501a3b8571744887f3649022adc5eb6a5b072025f5
- case: T3a
- base dollar year: 2024
Toy case: all inputs assumed; numbers are illustrative, not PJM estimates.

## Provenance mix by parameter family

  family share_of  observed  derived  estimated  assumed
     VOM    cells       0.0      0.0        0.0      1.0
capacity    cells       0.0      0.0        0.0      1.0
   capex    cells       0.0      0.0        0.0      1.0
    load    cells       0.0      0.0        0.0      1.0
   other    cells       0.0      0.0        0.0      1.0
     VOM       MW       0.0      0.0        0.0      1.0
capacity       MW       0.0      0.0        0.0      1.0
   other       MW       0.0      0.0        0.0      1.0

## Dollar-year conversions to base 2024$

 dollar_year  factor
        2024     1.0

## Annualization table (formulation 5.2)

resource_id component  dollar_year_in  deflator_factor  fom   I   r   n  kappa  pff  crf  ann     cfix         basis
     peaker       cap            2024              1.0  0.0 NaN NaN NaN    NaN  NaN  NaN  NaN 150000.0 cfix_override

## Counts

                      item      value
                     zones   1.000000
                   periods   1.000000
                     links   0.000000
     resources_thermal_vre   2.000000
         resources_storage   0.000000
                candidates   1.000000
            cfix_overrides   1.000000
availability_values_zeroed   0.000000
         weight_sum_blocks 121.666667

## Overrides and adjustments (cell-level provenance)

(none)
