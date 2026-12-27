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

## F. Carries — F7-R-2 re-judge (G9-11, 2026-12-27)

Source: Actions run 52170995802 (part `f7r2`, 25 jobs) with X0 from run 52154614220; judge run 52171721999, full verdict
`reports/gate9-data/reserves/f7r2_judge_run52171721999.md`. Q20i: ±1 MW of the peaker (`gas_ct`) in FY; C^fix 129,762 $/MW-yr; (a) distance ≤ 0.15, (b) width ≤ 0.30.

| case, X(16, 4) | off: range R+ to R− (width) | S1/O2: range (width) | (a) O2 | (b) O2 | S1/O8 width |
|---|---|---|---|---|---|
| `rts_gmlc_x_lcstor` | 102,041 to 141,638 (0.305, (b) fails) | 124,505 to 142,699 (0.140) | pass | pass | 0.022 |
| `rts_gmlc_x_lcstor_1z` | 102,041 to 141,638 (0.305, (b) fails) | 124,505 to 142,692 (0.140) | pass | pass | 0.021 |
| `rts_gmlc_x` alternate year | 151,804 to 171,646 (0.153; (a) 0.170 fails) | 165,807 to 184,177 (0.142) | **0.278 FAIL** | pass | 0.025 |

**Answer required: yes, the range is narrower with the ORDC on** — width 0.305 → 0.140 (O2) → 0.02 (O8) on `_lcstor`; what is left sits in a few tied hours whose
upper price is VOLL (alternate year: two hours carry 97–100 % of the width; with O2 they are reserve-priced hours, 951 to 10,000 $/MWh).
**Restriction verdict at the frozen setting X(16, 4): scarcity revenue stays restricted** — (a) and (b) pass with O2 on both `_lcstor` cases and criterion 8 holds, but the
alternate year fails (a) (the X(16, 4) fleet is 35 MW short of peakers, rent +27.8 % above cost) and Q21 (+17.5 %). **Storage value/MW: not lifted** (battery ±1 MW test not run; carried).

**Second attempt at Q21 (alternate year, shoulder settings, S1/O2):** every other setting tested passes Q21 and Q20i (a), (b):

| setting (N, k, hours) | Q21 | Q20i (a) distance | (b) width | `gas_ct` MW X / X0 |
|---|---|---|---|---|
| (16, 4, 100) frozen | +17.5 % FAIL | 0.278 FAIL | 0.142 | 2,137 / 2,172 |
| (16, 6, 150) | +1.1 % pass | 0 pass | 0.142 | 2,240 / 2,172 |
| (16, 6, 200), (16, 8, 150), (16, 8, 200) | 0.0 % pass | 0 pass | 0.142–0.144 | 2,239 / 2,166 / 2,162 |
| (20, 6 or 8, 150 or 200) | 0.0 % pass | 0 pass | 0.142 | 2,172–2,188 |

With any of these settings on the alternate year the lifting rule would give "lifted". The frozen criterion names X(16, 4), so **Q21 stays a failure on the alternate year after
two attempts** and goes to the review as a documented failure with one question: judge the alternate year at k = 8, 150 h (the Gate 6 shoulder remedy with a larger k)?
Not independently checked: V_FY equals V_X0 to the dollar under six settings (the same priced hours at the same step prices is the likely reason).
