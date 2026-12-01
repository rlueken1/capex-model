# T6_365day_ld (synthetic, G5-9-fix1)
T6_365day (J = 121 full blocks + 2-day remainder, h_r = 48) plus one existing `long_duration` storage `ld_1` (200 MW / 2400 MWh, eta 0.92 each
way, self-discharge 0.0002/h) and `storage.inter_period: all`, so the Model results tab shows a remainder year with linked storage:
`soc_chron.csv` must have 8,760 rows per resource (e^chr only for t <= h_j) and `storage.link_bounds` judges those hours only. Every storage
value is `assumed` (synthetic_t6). Regenerate: `python scripts/make_t6_cases.py`.
