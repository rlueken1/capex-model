# Gate 10, G10-1: gas level `V` (data lead, 2026-12-28; by hand in the workspace, the judged run is G10-4's)

Step: `python scripts/g10/gas_v.py <case dir> <out dir>` (works on any copy of the case, so the boundary case can take it too; `scripts/g14/make_sens.py` is left as Gate 14 judged it).
`dom_gas` × (N3045VA3 / receipts cost) month by month; `fuel_prices.csv`, `fuel_prices_daily.csv`, the `dom_gas` meta row and the hashes change, nothing else (the six other fuels are identical).
Day-weighted 2023 mean of `V`: **3.2618 $/MMBtu nominal against 3.2616 (+0.01 %; C10-1 allows ±0.5 %)**. Case as it is (`R`): 3.8096.

| Run | Health | UNEXPLAINED h | Rows | M1.1 error $/MWh | M1.1, mean error removed | Bias all / on / off, relative | Capacity factor error, pp: CC / CT+steam / coal / nuclear |
|---|---|---|---|---|---|---|---|
| `I-R` (Gate 14 baseline) | pass | 0 | 158 | 9.31 | 8.39 | +6.2 % / −7.8 % / +24.5 % | +28.9 / −0.8 / −12.0 / −2.1 |
| `I-V` | pass | 0 | 158 | 8.88 | 9.13 | −5.4 % / −17.9 % / +10.8 % | +30.3 / −0.1 / −14.8 / −2.0 |

- `I-R` reproduces all 158 committed Gate 14 baseline rows with difference 0.
- Cheaper gas moves the price level down by about 12 % of the mean and changes little else: the daily spread (−81 % → −82 %), storage arbitrage (−94 %) and who runs are the island's, not the gas level's.
  With the mean error removed the M1.1 error is worse at `V` (9.13 against 8.39): on an island the gas level cannot be chosen from the price fit.
- Rows: `reports/scoreboard/g10/IR.csv`, `IV.csv` (metric rows only; written by `scripts/g10/run_all.py` since G10-3b). Actual prices were read in the scratch folder and not committed.
