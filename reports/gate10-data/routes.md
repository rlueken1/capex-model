# Gate 10 data routes (data lead, 2026-12-28; research only)

[C] = checked on 2026-12-28 (file, command or HTTP status). [R] = recalled, or a PDF read by text extract only: check against the page before use.

## 1. Gas level
- Both series are in `reports/gate13-data/units.json` (key `gas`: `monthly_receipts_cost`, `monthly_n3045va3`) [C]. No switch rebuilds the case on N3045VA3; smallest change is a step in
  `scripts/g14/make_sens.py` that scales `dom_gas` by the month ratio (also `fuel_prices_daily.csv` and the meta row).
- 2023, nominal $/MMBtu, January to December [C]: case (receipts) 5.58, 6.21, 4.31, 3.98, 3.35, 2.71, 2.68, 2.39, 2.86, 3.55, 4.39, 3.88 (day-weighted mean 3.81);
  N3045VA3 4.84, 5.22, 3.86, 3.41, 2.74, 2.41, 2.44, 2.17, 2.44, 2.66, 3.62, 3.50 (3.26); Henry Hub 2.53. Daily shape of both: Henry Hub, 249 trading days.
- Why they differ (EIA-923 fuel receipts, pinned copy) [C]: all in-zone gas receipts are in Virginia (387 TBtu, 22 plants) and only 2 TBtu of Virginia receipts are out of zone, so it is not geography.
  The receipts series covers the 15 plants that publish cost, all regulated, 65 % of in-zone receipts; 90 % of that volume is firm supply and delivery (3.75; interruptible 3.17).
  Unregulated plants (136 TBtu) have cost withheld. If N3045VA3 covers them [R], they average about 2.20 (inference).
- Better proxy for dispatch cost on provenance: N3045VA3 (wider coverage). Both are average delivered costs, not spot prices. Counter-evidence: interruptible gas cost 8.86 in January and 7.97 in February.
- Keyless daily Transco Zone 5, Zone 6 non-NY or Eastern Gas South: not found [C].

## 2. Hub price (EIA wholesale-markets folder)
- 2023 files answering 200 [C]: day-ahead and real-time prices for hubs and zones, actual load, `pjm_gen_all_hr` (PJM system generation by fuel, no zones). No interchange or forecast file.
- Day-ahead hubs 2023: 7,584 rows, Western Hub present in all; 1,176 hours missing (49 days: late July–5 September, mid-September, 1 December) [C]. Present-hour mean, nominal: Western Hub 33.07, Dominion Hub 33.29 $/MWh.
- The PM's download the same day got a 403: read the file in Actions.

## 3. Hourly net imports of the zone
- No keyless series [C]: EIA-930 sub-region files hold demand only; interchange is PJM against its neighbours.
- EPA hourly emissions data: hosts refused from the workspace [C]; download without a key plausible, not proven. It would cover at most 54.3 of 97.33 TWh (56 %) of in-zone net generation;
  nuclear status another 30 %; 14 % (solar, wind, hydro, waste, Bath County) would be modelled. Recommended: carry.

## 4. Link limit
- No 2023 number for the Dominion area: it has no row in the 2023/2024 planning-parameters PDF (Table 2, 14 areas) [C]; 2024/2025 not opened. The spreadsheets may hold a row [R]. `pjm.com` is refused from the workspace: Actions only.
- First published value: CETL **5,164 MW**, 2025/2026 base residual auction planning parameters, Table 2, p. 4 [R: text extract].
- Scale: derived 2023 net import averages 2,160 MW, highest month 3,225 MW.

## 5. Market Monitor material in the repo
- Only price components: Dominion day-ahead congestion 5.17 $/MWh (Table 11-6, p. 622), Western Hub 2.53 (Table 11-8, p. 623). Nothing by constraint or interface.
