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

**Market Monitor Table 12-1 (read 2026-12-28 in the owner's live session; State of the Market 2023, Section 12, printed page 672, row DOM; `market_monitor_table_12_1.csv`).**
The table's footnote says summer installed capacity; the report's prose says nameplate for wind and solar. First attempt, builder's numbers:

| | case MW | Table 12-1 MW | difference | band | |
|---|---|---|---|---|---|
| total | 30,021 | 28,127.5 | +6.7 % | ±5 % | **miss** |
| combined cycle | 9,053 | 9,138.0 | −0.9 % | ±10 % | pass |
| gas CT | 3,897 | 3,835.3 | +1.6 % | ±10 % | pass |
| coal | 2,534 | 2,473.2 | +2.4 % | ±10 % | pass |
| nuclear | 3,568 | 3,581.3 | −0.4 % | ±10 % | pass |
| solar | 5,288 | 4,089.2 | +29.3 % | ±10 % | **miss** |

- Coal confirms **Virginia City Hybrid is out** of the zone (with it coal would be about +27 %).
- Solar explains the total: EIA has 1,199 MW more solar than the Market Monitor; without solar the total is +2.9 %. EIA counts every plant of 1 MW and more, including
  plants on distribution systems (1,955 MW of the solar is in North Carolina; 1,503 MW is in plants of 20 MW or less). A second attempt is open for G13-6: decide which EIA solar plants the Market Monitor counts.
- Wind 587.0 equals the table exactly; pumped storage 3,015 against 3,003; hydro 626 against 586.
