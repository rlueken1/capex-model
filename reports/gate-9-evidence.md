# Gate 9 evidence: reserves + shortage pricing

Sections per gate-9.md §9. Written so far: D and E (G9-10, 2026-12-27). A–C, F, G are added by their items and assembled at G9-17.
Source for D and E: judge run 52168636232 over Actions runs 52154614220 (part `all`) and 52156647474 (part `c94`), full verdict
`reports/gate9-data/reserves/judge_run52168636232.md` (45 of 45 jobs usable; health pass and UNEXPLAINED = 0 on all 39 judged runs).
Settings of every judged run: S1 (spin), curve O2, pooling on, tie-break 0.01, ramp bounds; costs are Z^net; priced hour = λ > 0.025 (amendment 2).

## D. C9-3 expansion — X(16, 4) and FY(16) against X0, reserves on in all three

| case | Q2 cost (≤ 2 %) | Q3 largest gap MW (limit) | Q16 (≤ 1 %) | Q17r MWh (limit) | Q18 | Q19 by tech (≤ 10 %) | **Q21 V_FY vs V_X0 (≤ 15 %)** | priced h/yr in X0 (≥ 10) | Z_off ≤ Z^net_S1 |
|---|---|---|---|---|---|---|---|---|---|
| `rts_gmlc_x` | 0.19 % | 20 (100) | 0.007 % | 30.6 (2,840) | pass | reported (existing storage only) | **+4.1 % pass** | 52, steps 1–2 | pass ×3 |
| `rts_gmlc_x_lcstor` | 0.20 % | 18 (95) | 0.0003 % | 7.2 (2,415) | pass | 3.2 % pass | **0.0 % pass** | 60, steps 1–2 | pass ×3 |
| `rts_gmlc_x_lcstor_1z` | 0.45 % | 19 (95) | 0.0002 % | 7.2 (2,419) | pass | 8.9 % pass | **0.0 % pass** | 58, steps 1–2 | pass ×3 |
| `rts_gmlc_x` alternate year | 0.16 % | 35 (217) | 0.096 % | 609.6 (2,827) | pass | reported (10.3 % cycles, existing storage; same off) | **+17.5 % FAIL** (gap 3.28 M$ against 2.81 M$) | 66, steps 1–2 | pass ×3 |

**Verdict C9-3: items 6, 8, 9 pass on all four cases; item 7 (Q21) passes on three and fails on the alternate year** (first attempt; second attempt
under G9-11 with the shoulder settings, else a documented failure at the review, DECISIONS 166 (3)). Why it misses: X(16) builds 35 MW less
`gas_ct` than X0 in the alternate year, so on the full chronology its fleet is short of spin in more hours (80 against 66 priced h/yr).

Off → on (item 10; X0 unless said): reserves cost +0.48 % (`_x`: 1,675.4 → 1,683.5 M$/yr); new firm MW +11.8 (`_x`), +56.5 (alternate year),
about 0 on the two `_lcstor` cases, where the reserve is met by +4 MW of new `battery_4h` instead (the judge flags "to be explained": the expected
"more firm MW" does not appear because storage is the cheaper provider; Z_on ≥ Z_off holds). Unserved energy falls in every case (e.g. 920 → 784 MWh).
Peaker rent moves from "energy at MC" hours to reserve-shortage hours (`gas_ct` X0 `_x`: 87,106 + 42,656 VOLL → 92,445 shortage + 37,069 VOLL $/MW-yr);
new storage earns about 5,200 $/MW-yr from reserves against 105,000 from arbitrage. Shortfall by step: step 1 about 1,580 MWh, step 2 about 8,800 MWh a year.
Penalty sensitivity on `_lcstor_1z` X(16): × 0.5 / × 1 / × 2 → Z^net 1,681.6 / 1,685.1 / 1,691.3 M$/yr, `battery_4h` 387 / 390 / 446 MW, priced 47 / 47 / 40 h.

## E. C9-4 multi-year — S1 against off

| case | health, UNEXPLAINED = 0 per year | PV zero profit incl. reserve rent | PV cost on vs off | priced h/yr 2025…2040 | κ on − off |
|---|---|---|---|---|---|
| `rts_gmlc_x_my` | pass | pass (4.0e-15, 7 built) | +0.43 % | 41, 48, 48, 51 | no capacity row |
| `rts_gmlc_x_my_prm` | pass | pass (4.6e-16, 8 built) | 0.00 % | 0, 0, 0, 0 | ≤ 0.1 $/MW-yr |
| `_my_prm`, myopic | pass | pass per window | regret 0.837 % of Z_PF | — | g1, g2, g3 pass |

**Verdict C9-4: pass.** Builds by vintage (`_x_my`, S1 − off): `gas_ct` +1 / +15 / +39 / −45 MW (2025…2040), `gas_cc` −10 in 2040, `solar_pv` +25 / +4;
`_my_prm` builds are unchanged — **with the planning reserve margin on, spin is never short, so reserves are never priced** (κ does not rise; nothing to explain).
Not run, and not asked by item 11: per-year Q-metrics against an X0^my with reserves.
