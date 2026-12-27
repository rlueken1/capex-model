# Gate 9 evidence: reserves + shortage pricing

Sections per gate-9.md §9. All sections written (A, B and the corrections marked [review] added at G9-17, 2026-12-27).
Source for D and E: judge run 52168636232 over Actions runs 52154614220 (part `all`) and 52156647474 (part `c94`), full verdict
`reports/gate9-data/reserves/judge_run52168636232.md` (45 of 45 jobs usable; health pass and UNEXPLAINED = 0 on all 39 judged runs).
Settings of every judged run: S1 (spin), curve O2, pooling on, tie-break 0.01, ramp bounds; costs are Z^net; priced hour = λ > 0.025 (amendment 2).

## A. Identity, toys, mutations (G9-4, G9-5, G9-8b, G9-12, G9-13, G9-16)

- **Switch off = earlier LP and outputs:** reserves-off LP and outputs unchanged on six cases (G9-5); earlier-version outputs byte-identical on 40 case folders and LP hashes equal with the three
  amendment-2 switches off (G9-8b); `online_proxy: off` byte-identical (G9-13). Tests: `test_g9_4_reserves.py` (off = F-0.9 LP and outputs), `test_g9_8b_amendment2.py`, `test_g9_12_online_proxy.py`, `test_g9_8e_identity.py` (41 pinned cases).
- **Toys exact against the verifier's own LP:** T9a–T9e, T9g–T9i (174 tests), T9f proxy (Z 16,644,000, λ = ν = 20; 39 tests), T9k–T9n pooling, tie-break, ramp bound (303 tests). T9j(a) full golden byte set: covered by the 40-folder comparison, not by a stored test.
- **Mutations:** M36–M42 (core), M43–M46 (amendment 2), M47 (warm start) each caught by the named check; the proxy has an equivalent unnumbered test (trace B-4).
- **Spec trace:** `reports/gate-9-spec-trace.md` — 167 clauses, 148 MATCH; reserve rows rebuilt from the tables equal `build_lp`; no finding moves a judged result.
- **CI:** fast and `ci` tiers green on `1704452` (run 52183571595), the last commit that changes code under test; later commits are reports and one judge label.
- **Scoreboard no-regression:** `reports/scoreboard` is unchanged against `main`; the off runs reproduce the stored Gate 4 C1 (7.0968 % / 7.1360 % against 7.10 / 7.14). The scorer was not re-run (default stays off).

## B. Data and provenance (G9-7)

`cases/raw/rts_gmlc_reserves/` (requirements, eligibility and capability, curves O2 and O8, full provenance columns; generator `scripts/make_rts_gmlc_reserves.py`, 57 tests); eight `*_res` cases.
Deviations from the source, both assumed and labelled: PV, wind and CSP not eligible; candidate batteries eligible. **PLEXOS statement (gate-9.md §5): the vendored PLEXOS results hold no reserve awards,
prices or shortfalls, so no reserve result is judged against PLEXOS**; correctness rests on the toys, the health checks and our own full-chronology runs. Curve O2 is from memory, not PJM's.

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

**[review] Corrections to read with the table and text above (K9-1..K9-5, M9-1..M9-3; no verdict changes).**
- Q21 is the reserve *scarcity value* (price × the full curve quantity, including MW that were short), not what providers are paid. Alternate year: Q21 22.04 against 18.76 M$ (+17.5 %, FAIL);
  payment to providers 7.44 (FY) against 7.10 M$ (X0), +4.7 %.
- The +0.48 % cost is mostly shortage penalty (`_x` X0: 1,582 MWh × 300 + 8,843 MWh × 850 ≈ 8.0 M$ of the 8.15 M$), not resource cost.
- The storage build depends strongly on the curve: O2 → O8 at X(16, 4) moves new `battery_4h` 390 → 643 MW (`_lcstor`) and 390 → 657 MW (`_lcstor_1z`).
- New storage earns 110,464 $/MW-yr with reserves off and 110,465 on (zero profit): reserves moved about 5,200 out of arbitrage and added nothing per MW; the case assumes battery cost cut 60 %.
- The Q21 miss: X(16) builds 35 MW less `gas_ct` and 21 MW less `gas_cc` than X0 in the alternate year.
- Health wording: "no health failure" (clustered runs warn on `ts.fit`; two multi-year S1 runs also on `conditioning.objective_ratio`).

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

[review] The grid changes k and the shoulder hours together ((16, 4, 150) was not run), and on the alternate year the width hardly moves with the ORDC (0.153 → 0.142); the 0.305 → 0.140 narrowing is on the two `_lcstor` cases. Part of the "reserve shortage" peaker rent comes from tied hours priced above the top step (951 to 10,000 $/MWh).
With any of these settings on the alternate year the lifting rule would give "lifted". The frozen criterion names X(16, 4), so **Q21 stays a failure on the alternate year after
two attempts** and goes to the review as a documented failure with one question: judge the alternate year at k = 8, 150 h (the Gate 6 shoulder remedy with a larger k)?
Not independently checked: V_FY equals V_X0 to the dollar under six settings (the same priced hours at the same step prices is the likely reason).

## C. C9-1 and C9-2 fixed fleet — off, S1, S1 + `online_proxy` (G9-9, G9-14, 2026-12-27)

Source: part `proxy` run 52182900994 (4 jobs) with the off and S1 twins of run 52154614220; judge run 52183571615,
`reports/gate9-data/reserves/proxy_judge_run52183571615.md`. All runs: health pass, UNEXPLAINED = 0 (energy and reserve), unserved energy 0.

| case | item 1: Z_off ≤ Z^net_S1 ≤ Z^net_S1+proxy (M$/yr) | item 2: C1 (≤ stored) S1 / proxy | item 2: G1 worst margin, proxy | item 3 unserved | priced h/yr S1 / proxy | payment S1 / proxy |
|---|---|---|---|---|---|---|
| `rts_gmlc_px` | 413.385 = 413.385 ≤ 415.155 (+0.43 %) **pass** | 7.10 / 6.97 % (7.10) **pass** | gas_ct 1.60 pp (limit 1.69) **pass** | 0 **pass** | 0 / 8,784 | 13 k$ / 2.34 M$ |
| `rts_gmlc_px_cp` | 413.277 = 413.277 ≤ 414.593 (+0.32 %) **pass** | 7.14 / 7.05 % (7.14) **pass** | gas_ct 1.45 pp (limit 1.68) **pass** | 0 **pass** | 0 / 8,784 | 13 k$ / 1.93 M$ |

**Verdict C9-1: items 1, 2, 3 pass with S1 and with S1 + proxy.** Without the proxy the spin requirement costs nothing on the fixed fleet (idle units hold it; Z_S1 = Z_off);
with the proxy a unit must generate to hold spin, so the reserve is priced in every hour (mean 1.5–3.1 $/MW per h) and cost rises 0.3–0.5 %. Spin then comes from coal (73–81 MW),
CC (36 MW) and CT (24–32 MW). PLEXOS price comparison (label `expected gap: UC`), simple area mean, like for like [review, M9-4]: ours 25.57 against 21.79 $/MWh in the window (with the proxy); the spread differs more (PLEXOS q05 / q99 0 / 87, ours 22 / 29): missing commitment, which reserves do not fix. Not run: VRE-eligible sensitivity (no VRE capability data; reported item, no pass/fail).

**C9-2 (`rts_gmlc`, C(12) against R0): item 4 passes with S1** (Gate 5 Q-metrics at their thresholds) **and is vacuous** — no priced hour, prices equal to reserves off (W1 0).
With the proxy (shown, not judged): 12 of 13 Q-metrics inside their limits, Q12 storage cycles outside (20 % against 10 %); priced in 8,784 h, payment 2.50 M$/yr (R0) against 2.42 (C(12)), mean energy price 22.38 against 22.53 $/MWh off,
W1 to the reference price duration curve 0.22 $/MWh (1.0 % of the mean). **For the review:** with the proxy the reserve price is non-unique in about 1,800 h (mean between 1.3 and 64 $/MW per h; solver 1.5).

## G. Ledgers (G9-14)

Complexity ledger (`reports/complexity-ledger.md`, Gate 9 rows): `reserves.enabled` S1, `reserves.online_proxy`, O2 against O8, and one row each for `pool.identical`,
`reserves.ramp_form`, `reserves.tiebreak_eps`. Performance ledger: 24 rows `G9-C95-*` (off / S1 / proxy per case).

**C9-5 against the pooled off twin (S1; proxy shown):** size — rows × 1.01–1.12, cols × 1.29–1.41, nnz × 1.27–1.29 (budget 1.6: **pass**; proxy rows × 1.38, nnz × 1.53).
Memory — peak 2.6 GiB (budget 5.0: **pass**; proxy 2.4). Time (total, budget 2 ×) — fixed fleet solved by blocks 0.93–1.51 ×; expansion runs started from their off twin 0.04–0.35 ×;
**`rts_gmlc` R0 (linked storage, one LP) 3.78 × cold (61 s against 16 s), 1.41 × when started from the off run (run 52047650264); the expansion case cold 2.14 × (DECISIONS 162).**
So the time budget holds only if the warm-started run counts (review question of DECISIONS 163; recommended yes).
