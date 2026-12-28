# Gate 13 fleet and zone map (G13-2, 2026-12-28) — C13-1, model side

Source: EIA-860 2023 final (pinned). Script `scripts/g13/make_fleet.py`; tables in `cases/raw/pjm_dom_2023/`.

**Zone map:** 473 plants in VA, NC, WV are PJM-area. 352 are in the Dominion zone (301 by transmission owner Virginia Electric & Power, 51 by hand:
municipal systems and co-operatives by location, north-east North Carolina); 121 are out (Appalachian Power, FirstEnergy, the Eastern Shore, two plants
whose balancing authority is Duke). 0 unassigned. By hand, as gate-13.md asks: Mount Storm in; **Virginia City Hybrid out** (EIA names Appalachian Power as
its transmission owner; low confidence — in or out moves coal by about 600 MW, more than the ±10 % band, so the Market Monitor's coal number settles it).

**Fleet:** 822 generators operable at some time in 2023; 783 on 31 Dec 2023; 39 retired in 2023 (Chesterfield 5 and 6, coal, 1,006 MW; Yorktown 3, 790 MW; small diesels).
No missing in-service date or capacity.

| class, operable 31 Dec 2023 | units | MW compared (summer; nameplate for wind, solar) |
|---|---|---|
| combined cycle | 46 | 9,053 |
| gas CT | 32 | 3,897 |
| coal | 7 | 2,534 |
| nuclear | 4 | 3,568 |
| solar | 199 | 5,288 |
| pumped storage | 6 | 3,015 |
| hydro | 32 | 626 |
| wind | 5 | 587 |
| oil CT, other CT, diesel, steam gas, steam other, battery | 452 | 1,453 |
| **total** | **783** | **30,021** |

**Not done: the Market Monitor's Table 12-1.** `monitoringanalytics.com` cannot be read from a scheduled session (the page fetch needs an approval nobody was
there to give; the workspace shell is not allowed to fetch it either). C13-1 has no verdict until the Dominion row of that table is transcribed.
Things the comparison should watch: EIA counts every plant of 1 MW and more, including solar on distribution systems (the Market Monitor may count less solar);
whether pumped storage and units out of service are in the Market Monitor's total.
