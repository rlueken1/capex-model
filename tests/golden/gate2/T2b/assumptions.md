# Assumptions book: T2b

- run_id: 6d7fa210108647bb9dff1acb133d9218
- fingerprint: cf7eafd4bb9060831a029370f5a4d47253f5138590887de3d070a0f96ef9c9be
- case: T2b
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

resource_id component  dollar_year_in  deflator_factor  fom   I   r   n  kappa  pff  crf  ann   cfix         basis
        bat         P            2024              1.0  0.0 NaN NaN NaN    NaN  NaN  NaN  NaN    0.0 cfix_override
        bat         E            2024              1.0  0.0 NaN NaN NaN    NaN  NaN  NaN  NaN 3000.0 cfix_override

## Counts

                      item      value
                     zones   1.000000
                   periods   1.000000
                     links   0.000000
     resources_thermal_vre   2.000000
         resources_storage   1.000000
                candidates   1.000000
            cfix_overrides   2.000000
availability_values_zeroed   0.000000
         weight_sum_blocks 121.666667

## Overrides and adjustments (cell-level provenance)

(none)
