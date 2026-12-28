# pjm_dom_2023 — raw tables (Gate 13)

Built by `python scripts/g13/make_fleet.py <extracted eia8602023.zip>` from EIA-860 2023 (source `eia860`, pinned in
`data/manifests/eia860.csv`; U.S. Government public domain, cite EIA). The loader-format case `cases/pjm_dom_2023` comes with G13-3 and G13-4.

- `zone_map.csv` — every plant in VA, NC, WV with balancing authority PJM (or Dominion named as transmission owner): `decision` in / out, the `rule`
  (`transmission_owner`, `hand_owner`, `hand_county`, `hand_plant`, `balancing_authority`) and a written `reason`. No plant is unassigned (the script fails otherwise).
- `fleet.csv` — every generator of an in-zone plant that was operable at any time in 2023 (EIA sheet "Operable", in service by 2023, plus units retired in 2023),
  with `in_service`, `retired`, `planned_retirement` (YYYY-MM) and `operable_2023_12_31`. `class` is the unit type used to compare with the Market Monitor;
  `compare_mw` is summer capacity, nameplate for wind and solar (gate-13.md section 3).
- `fleet_summary.csv` — MW operable on 31 Dec 2023 by class: the model side of the C13-1 comparison.

Not here yet: the Market Monitor's Table 12-1 (State of the Market 2023), the other side of C13-1. See PLAN.md "Needs owner".

Added by G13-6 (2026-12-28):
- `fleet.csv` columns `grid_voltage_kv` (EIA-860 plant file, "Grid Voltage (kV)") and `transmission_connected` (1 at 69 kV and above); `fleet_summary.csv`
  column `compare_mw_transmission`. Second attempt of C13-1: the Market Monitor's table is compared with the transmission-connected units of every class.
- `load_second_source.csv` — second source of the C13-3 load check (`energy_twh`, `peak_mw`), one row per quantity that has one.
