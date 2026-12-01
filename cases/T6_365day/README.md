# T6_365day (synthetic, G5-3)
Built to test gate-5.md T6b (remainder) and T6e (rescale). 2021 has 365 days: J = 121 full 3-day blocks `p001..p121` plus one
`rep_kind = remainder` period `p122` (r_y = 2 days, h_r = 48 h, `weight_blocks` = 2/3, t = 1..48 only), so sum w = 365/3.
`formulation_version: F-0.5` because `remainder` is an F-0.5 input: **the current loader rejects this case** (version not accepted, and the
remainder period breaks the weight-floor and the t = 1..72 grid rules) until the G5-5 loader accepts F-0.5; it is the source-case format of
formulation 7.1.1. Wind storms (CF = 1 for 14 h) sit in blocks 10, 50, 100 so that rescaling can hit A = 1 (clipping residual).
Gas is daily-varying (seasonal + 6.7-day cycle), coal constant. One zone, existing fleet only. All values `assumed` (synthetic_t6).
Regenerate: `python scripts/make_t6_cases.py`.
