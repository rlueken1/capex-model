# T6_calendar (synthetic, G5-3)
Built to test gate-5.md T6i (calendar mapping, `onpeak_mismatch_share`, monthly on/off-peak means). 2020 (J = 122), load follows the real
calendar (2020-01-01 is a Wednesday): weekday days (Mon-Fri, no holidays) 1000 MW on-peak (HE08-HE23, t = 8..23) with an evening bump to
~1150 and 650 MW off-peak; weekend days 650-710 MW. Season, wind (0.30) and fuel are flat and solar has a fixed daily shape, so 3-day blocks
differ only by their weekend-day count (0, 1 or 2); with `n_periods = 2` a weekday-shaped medoid necessarily represents blocks that contain
weekend days, so the on-peak mismatch is non-zero and hand-countable from `periods.csv` `source_start_date` and the real calendar. A tiny
trend (+0.02 %/day) breaks exact ties. `formulation_version: F-0.4`; a test copy sets F-0.5 and `ts.*`. All values `assumed`.
