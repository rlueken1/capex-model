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

**C13-4 — gas misses the band on the first attempt.**
- Daily gas (`dom_gas`): 365 values, Henry Hub daily scaled month by month to EIA N3045VA3 (÷ 1.043 MMBtu/Mcf). Annual mean **3.26 $/MMBtu**; range 1.97–5.88.
- Receipts-weighted 2023 gas cost of the 15 in-zone plants that publish cost (EIA-923 page 5): **3.70 $/MMBtu**. Difference **−11.8 %** against the ±10 % band
  (−13.5 % if the daily series is weighted by the same monthly volumes). Every month's Virginia price is below the in-zone receipts cost (January 4.84 against 5.58):
  the plants that publish cost are Dominion's regulated plants, the state series also covers merchant plants whose cost is withheld.
  The method is fixed by the criterion, so a second attempt would need the review's yes: scale each month to the in-zone receipts cost instead of N3045VA3.
- Coal 4.22 and distillate 19.73 $/MMBtu from in-zone receipts (constant over the year). Nuclear 0.60 (recalled EIA figure), wood 2.50, waste and biogas 0: assumed, confidence low. Fuels with no price: 0.

**Left for G13-4 (case assembly):** hourly `fuel_prices.csv` from the daily file once the periods exist; `case.yaml`, `zones.csv`, `finance.csv`; availability 0 before `x_in_service`
and after `x_retired` for units that entered or left during 2023.
