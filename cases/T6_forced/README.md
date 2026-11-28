# T6_forced (synthetic, G5-3)
Built to test gate-5.md T6d (forced periods) and T6f (fuel mapping). 2020 (366 d, J = 122, no remainder), one zone, existing fleet.
By construction (self-checked in the generator against the formulation 7.1.3 rules; blocks are 1-based):
- block 12 = days 34-36: 3-day gas spike 22 / 26 / 24 $/MMBtu on `gas_hub` (base ~2.7-4.3) -> `max_fuel_price`;
- block 40 = days 118-120: unique system load peak (hour t = 20 of day 119), wind 0.5 there so its net load stays lower -> `peak_load`;
- block 77 = days 229-231: unique net-load peak (day 230, t = 18-22, wind 0, no sun, load below block 40's peak) -> `peak_net_load`;
- block 95 = days 283-285: VRE drought, wind CF 0.02 and solar x 0.15 for all 72 h -> `min_renewable`.
Expected forced set {12, 40, 77, 95}. To test coinciding peaks, edit the load/wind in one block in a test copy. `fuel_prices_daily.csv` is the
daily-gas fixture; `fuel_prices.csv` repeats each day's price on its 24 hours. `formulation_version: F-0.4` so the current loader reads it;
a test copy sets F-0.5 and the `ts.*` switches once the loader accepts them. All values `assumed` (synthetic_t6).
