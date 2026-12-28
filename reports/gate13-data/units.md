# Gate 13 unit characteristics and fuel prices (G13-3, 2026-12-28) — C13-2 data part, C13-4

Script `scripts/g13/make_units.py`; tables in `cases/pjm_dom_2023/` (`resources.csv`, `provenance_cells.csv`, `fuel_map.csv`, `fuel_prices_daily.csv`,
`fuel_prices_meta.csv`, `sources.csv`); numbers in `units.json`, back-test rows in `heat_rate_backtest.csv`. G13-6 judges; these are the builder's own numbers.

**C13-2, data part — expected to pass.**
- 822 resources (576 thermal, 236 wind/solar/hydro, 10 storage), one per EIA generator. Blank cells in heat rate, VOM, FOM, storage energy and efficiency: 0. The loader's provenance rule finds 0 bad rows.
- Heat rate observed at plant level (EIA-923 2023 fuel for electricity / net generation, inside 6–20 MMBtu/MWh): **99.2 % of fossil MW** operable at year end, 94.8 % counting
  the units retired in May 2023 (Yorktown 3 did not run). Need ≥ 80 %. Medians: combined cycle 7.49, gas CT 12.18, coal 11.02, nuclear 10.45.
- Level 3 (106 units, mostly small diesels and paper-mill steam units): national median of the unit type. Back-test on the 69 in-zone plant groups with an observed value,
  own plant left out: **median absolute error 8.1 %** (fossil only 7.6 %; MW-weighted mean 6.0 %). Need ≤ 10 %. Weak spot: 2 small biogas turbines (44 %).
- VOM and FOM: level 4, EIA / Sargent & Lundy (January 2024) Table 1-2, 2023 $, new-unit values used for existing units, confidence low. The table was read through an
  automated extract and the cells were not checked against the PDF. No case exists for oil CTs, diesels, gas steam, biomass and pumped storage: the nearest case is used.
- Storage: battery energy observed (EIA-860); Bath County 24,000 MWh and 79 % round trip are recalled values, confidence low.

**C13-4 — gas, second attempt (owner ruling, DECISIONS 172): expected to pass, but the check is now close to circular.**
- First attempt (criterion method: Henry Hub daily scaled to EIA N3045VA3): annual mean 3.26 against receipts 3.70 $/MMBtu, **−11.8 %**, outside ±10 %. Every month of the
  Virginia state series was below the in-zone receipts cost (January 4.84 against 5.58).
- Second attempt, now in the case: each month scaled to the receipts-weighted cost of the 15 in-zone plants that publish cost. 365 values, annual mean **3.81 $/MMBtu, +3.0 %**
  against 3.70 (the difference is day-weighting against volume-weighting); range 2.22–7.00. The series is fitted to the number it is checked against, so this check no longer tests the method.
- Coal 4.22 and distillate 19.73 $/MMBtu from in-zone receipts (constant over the year). Nuclear 0.60 (recalled EIA figure), wood 2.50, waste and biogas 0: assumed, confidence low. Fuels with no price: 0.

**Left for G13-4 (case assembly):** hourly `fuel_prices.csv` from the daily file once the periods exist; `case.yaml`, `zones.csv`, `finance.csv`; availability 0 before `x_in_service`
and after `x_retired` for units that entered or left during 2023.
