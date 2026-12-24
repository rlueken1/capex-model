# Assumptions book: T1

- run_id: a4f6f1f3015f4912918e1279a2a0d40d
- fingerprint: 7e8c847920a2f515e62b00f643d52752d7ecc7f648f6bf9ef7b6527ddfc31b8d
- case: T1
- base dollar year: 2024
Toy case: all inputs assumed; numbers are illustrative, not PJM estimates.

## Provenance mix by parameter family

  family share_of  observed  derived  estimated  assumed
     VOM    cells       0.0      0.0        0.0      1.0
capacity    cells       0.0      0.0        0.0      1.0
   capex    cells       0.0      0.0        0.0      1.0
    load    cells       0.0      0.0        0.0      1.0
   other    cells       0.0      0.0        0.0      1.0

## Dollar-year conversions to base 2024$

 dollar_year  factor
        2024     1.0

## Annualization table (formulation 5.2)

resource_id component  dollar_year_in  deflator_factor  fom   I   r   n  kappa  pff  crf  ann     cfix         basis
       base       cap            2024              1.0  0.0 NaN NaN NaN    NaN  NaN  NaN  NaN 150000.0 cfix_override
     peaker       cap            2024              1.0  0.0 NaN NaN NaN    NaN  NaN  NaN  NaN  60000.0 cfix_override

## Counts

                      item      value
                     zones   1.000000
                   periods   1.000000
                     links   0.000000
     resources_thermal_vre   2.000000
         resources_storage   0.000000
                candidates   2.000000
            cfix_overrides   2.000000
availability_values_zeroed   0.000000
         weight_sum_blocks 121.666667

## Overrides and adjustments (cell-level provenance)

(none)
