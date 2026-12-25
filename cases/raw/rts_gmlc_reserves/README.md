# cases/raw/rts_gmlc_reserves: RTS-GMLC reserve inputs (Gate 9, G9-7)

Written by `scripts/make_rts_gmlc_reserves.py`; do not edit by hand. Test system, internal use only (DECISIONS 34). Staged here
because the F-0.9 loader rejects unknown table names: the `*_res` case variants (builder) list these files in `case.yaml`
(and `sources: sources.csv` from this folder; `data/common/sources.csv` is hash-pinned and not edited). Table and column names are
provisional until the F-0.10 data-schema; rename them in `TABLES` in the generator.

## Tables
| File | Key | Columns beyond provenance |
|---|---|---|
| `reserve_products.csv` | product_id | direction, response_time_min, sustain_h, nests_into, area_scope, in_set_s1, in_set_s3 |
| `reserve_areas.csv` | reserve_area, zone | - |
| `reserve_requirements.csv.gz` | product_id, reserve_area, period_id, t | load_frac, requirement_mw. R = load_frac x case load of the area's zones + requirement_mw |
| `reserve_requirements_meta.csv` | product_id, reserve_area | load_frac (provenance per series, as load_meta.csv) |
| `ordc_curve.csv` | curve_id, product_id, reserve_area, step_s | width_req_frac (x R), penalty_usd_mwh, unbounded, dollar_year; step 1 = shallow |
| `reserve_eligibility_<case>.csv` | resource_id, product_id | zone, tech, status, k0_mw, eligible, eligible_source_list, response_time_min, ramp_frac_min, capability_frac, capability_mw, capability_10min_mw, min_load_frac |
| `provenance_cells.csv` | table, row_key, column | cell overrides of reserve_products (sustain_h, nests_into, set membership) |

Which set: the top-level `areas`, `requirements`, `ordc` for the 3-zone cases; `1z/` for the copper-plate cases (`rts_gmlc_px_cp`,
`rts_gmlc_x_lcstor_1z`). Products are common. Eligibility: one file per `resources.csv`; `rts_gmlc_x` also serves `rts_gmlc_x_my`
and the alternate-year variant (which must resample the reg_up and flex_up series with the same day map as its load).
Capability: `capability_frac` = min(ramp_frac_min x response time, 1) for eligible rows; `capability_mw` = frac x k0_mw (blank for
candidates, whose capacity is a variable). `capability_10min_mw` uses 10 minutes for every product.

## Observed, derived, assumed
- **Observed** (`reserves.csv`, DAY_AHEAD reserve files): response times; area and system scope; eligible subcategories; hourly
  reg_up (29 / 62.6 / 119 MW min / mean / max) and flex_up (3 / 64.9 / 144 MW).
- **Derived:** spin = 3.000 % of area load (matches the hourly regional files within 0.0005 MW, all 8784 h, all areas); unit ramp
  fraction (gen.csv MW/min over PMax) and min-load fraction; candidate CT / CC / wind / PV ramp = that of existing units of the tech
  (CT 0.067/min, CC 0.0117/min); pooled spin area of the copper-plate variants.
- **Assumed** (source_id `rts_gmlc_reserves_assumed`, confidence low unless noted): curves O2 and O8; sustain 1 h; candidate
  batteries eligible at ramp 1/min; wind, PV and CSP **not** eligible although the source lists them (`eligible_source_list` = 1
  keeps the sensitivity possible); linked long-duration storage (LDES) not eligible (F9-0-5); product sets S1 and S3; no nesting.
- **Not used:** Reg_Down, Flex_Down (gate-9.md section 1); the single MW values of `reserves.csv` (e.g. Reg_Up 72 vs hourly mean 62.6).

## Reference-data gap
The vendored PLEXOS day-ahead results (336 h, 2020-07-05..18) hold **no reserve awards, prices or shortfalls**. On `noTX`, the
10-minute headroom of the committed eligible thermal units (min of ramp x 10 and PMax - output) plus unused PV and wind is below the
system spin requirement in **38 of 336 h** (worst -214.9 MW; reproduced in `tests/test_g9_7_reserve_data.py`). So no reserve result
is judged against PLEXOS (gate-9.md section 5).

## Provenance
`source_id = rts_gmlc` (commit 3ece0d3, see `../rts_gmlc/PROVENANCE.md`; licence unverified) or `rts_gmlc_reserves_assumed`
(registry row in `docs/data-sources.md` and `sources.csv` here). ORDC shape and levels are recalled from PJM, not sourced: verify
before any PJM gate. No PJM value is in this folder.
