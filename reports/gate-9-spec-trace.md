# Gate 9 code-vs-spec trace: F-0.10 `reserves.*` (§7.3.1–§7.3.13) and amendment 2 (§7.3.16)

Item G9-16 (formulation lead; main session Fable, two read-only formulation-lead subagents on Opus). Code traced at `gate-9` `705aaa5`
against `docs/formulation.md` §0 (contract A1–A10), §7.3.1–§7.3.13, §7.3.16 A–C and D.2. Out of scope: D.1 (block-by-block runner, a script
with its own identity tests). This item changes no file under `src/capex/`.

**Bottom line.** The code builds the F-0.10 LP: every row, bound and objective coefficient traced matches the spec, and an independent
rebuild of the reserve rows from the case tables agrees with `build_lp` on the eight T9 toys and two RTS reserve cases.
**167 clauses: 148 MATCH, 8 MISMATCH, 11 GAP. No finding moves an LP optimum, a price or a health verdict of a judged Gate 9 run**, so by
DECISIONS 166–167 all are carried, none is a fix item. One (B-1) must be closed before `online_proxy` is used in an expansion run.

| Block | Clauses | MATCH | MISMATCH | GAP |
|---|---|---|---|---|
| A. `reserves.enabled` core (§7.3.1–§7.3.12) | 57 | 50 | 3 | 4 |
| B. `reserves.online_proxy` (§7.3.13) | 21 | 17 | 1 | 3 |
| B. `pool.identical` (§7.3.16 A) | 24 | 21 | 1 | 2 |
| B. `reserves.tiebreak_eps` (§7.3.16 B) | 27 | 26 | 1 | 0 |
| B. `reserves.ramp_form` (§7.3.16 C) | 15 | 13 | 1 | 1 |
| B. warm start (§7.3.16 D.2) | 23 | 21 | 1 | 1 |

## Contract A1–A10 (M = MATCH; ids = findings below)

| Item | `reserves.enabled` | `online_proxy` | `pool.identical` | `tiebreak_eps` | `ramp_form` | warm start |
|---|---|---|---|---|---|---|
| A1 switch, default | M (off) | M (off) | M (on, F-0.10 cases) | M (0.01) | M (`bound`) | n/a (solver option) |
| A2 inputs | M; A-4 | M | M | M | M | M |
| A3 variables | M | M (none) | M | M (none) | M; B-9, B-10 | n/a |
| A4 rows | M (`res_req`, `res_head`, `res_ramp`, `res_st_head`, `res_st_soc`) | M (`res_online`: q − (1/m − 1) g ≤ 0) | M; B-7 | M | M | n/a |
| A5 objective | M | M (none) | M | M (`reserve_tiebreak`, Z^net, B^tb) | M | n/a |
| A6 duals | M; A-2, A-3 | M (ν) | M | M (net price λ − ε) | M | n/a |
| A7 health | M (11 checks); A-5 | M (`reserves.online`) | M; B-6 | M | M | M; B-11 |
| A8 price-setter | M; A-1, A-6 | M (`ONLINE`); **B-1**, B-2, B-3 | M | M; B-8 | M | n/a |
| A9 outputs, mutation | M (M36–M42) | outputs M; B-4 | M (M43, M44); B-5 | M (M45) | M (M46) | M (M47); B-12 |
| A10 off identity | M on toys (RTS identity: G9-5, G9-8b) | M | M | M | M | M |

## Findings (all carried; "RTS" = effect on the judged Gate 9 runs)

| # | Kind | Clause → code | What differs | RTS |
|---|---|---|---|---|
| **B-1** | GAP | §7.3.9 step 2 + §7.3.13 → `audit/pricesetter.py:235, 475` | An hour whose energy price is set by `res_online`-bound units while the reserve is at a `KINK` has no class in the spec; the code reports `UNEXPLAINED` and health fails (14 of 150 random toys) | none (0 `UNEXPLAINED` on the four proxy runs); likely in an expansion run with the proxy |
| B-2 | GAP | §7.3.13 → `audit/reserve_setter.py:190, 254` | Unit exactly at g = mK with headroom and `res_online` both tight and one multiplier 0: correct price rejected (seen once) | none |
| B-3 | MISMATCH | §7.3.13 "hν ≤ tol_π" → `reserve_setter.py:84` | tolerance scaled on ν, not π | none |
| B-4 | GAP | A9 | proxy has no numbered mutation (an equivalent test exists) | none |
| B-5 | MISMATCH | §7.3.16 A.6 → `run.py:100` | `run.json` `pool` written only for F-0.10 cases (as data-schema says) | wording |
| B-6 | GAP | §7.3.16 A.7 (ii) → `audit/pools.py:87` | `pool.identity` compares with the loader's unpooled arrays, not a rebuild from tables | none |
| B-7 | GAP | §7.3.16 A.5c | no guard "new per-resource block with pooling on = `DataError`" | none; needed at Gate 11 |
| B-8 | MISMATCH | §7.3.16 B.5 → `reserve_setter.py:97` | `ORDC_STEP` assigned before `TIEBREAK` (overlap impossible at the loader's penalty floor) | none |
| B-9 | MISMATCH | §7.3.16 C (b) → `reserves/lp.py:52` | tests `status != candidate`, spec tests X^max = 0 | none (same Z) |
| B-10 | GAP | §7.3.16 C | "minimum of several single-column limits" not coded (only one limit exists) | none |
| B-11 | GAP | D.2 items 5, 7 → `solver.py:167` | a warm solve ending optimal without a valid basis is kept; the run then loses `valid` | not seen |
| B-12 | MISMATCH | D.2 item 10 → `warm.py:51` | extra field `source_case_id` | wording |
| A-1 | MISMATCH | §7.3.9 `CAPACITY_RENT` → `audit/pricesetter.py:134, 192` | charging stores at the power bound are not in the rent set; the spec's lower end k^ch is itself doubtful (narrow the spec) | none seen (1–3 store-hours, never in such an hour) |
| A-2 | MISMATCH | §7.3.7 → `multiyear/chain.py:243` | at-limit test not extended to `res_head` / `res_st_head`: the `non-unique` label of unrecovered cost can be missed | label only |
| A-3 | GAP | §7.3.7 with §7.9.4 → `audit/prm.py:93` | `DEGENERATE` sub-tag ignores μ^h for storage | sub-tag only |
| A-4 | GAP | §7.3.1 → `reserves/data.py:59` | loader checks unselected products too (stricter than the text) | none |
| A-5 | MISMATCH | §7.3.10 `reserves.money` → `audit/reserves.py:370` | compared on yearly totals, not per product and area | none (single product judged) |
| A-6 | GAP | §7.3.9 `STORAGE_ENERGY` → `reserve_setter.py:187` | `st_pwr` slack not tested | none |
| A-7 | GAP | tests | no toy with an eligible VRE unit or candidate store as provider | none (no VRE eligible on RTS) |

## Checks run (scratchpad only)
`test_g9_4_reserves.py` 174 passed; `test_g9_12_online_proxy.py` 39; `test_g9_8b_amendment2.py` 277 (fast); `test_g9_8d_warm.py` 120 (fast).
Independent rebuild of every `res_*`, `gen_max`, `res_head` row and `res_short` cost from the CSV tables against `build_lp`: no difference on
T9a–T9e, T9g–T9i (both switch settings), `rts_gmlc_x_my_prm_res` (3 products, 4 years, 6,720 items) and `rts_gmlc_x_lcstor_1z_res` (900 items).
45 random toys × 4 variants: pooled + bound = unpooled + row in Z (4e-14), Z*₀ ≤ Z^net ≤ Z*₀ + B^tb, no health failure.
Reduced solves with full audit of five RTS reserve cases: no failing check, no `UNEXPLAINED`.

**Not checked:** full-size RTS runs (the Actions evidence covers them); LP coefficients outside the sampled hours; `per_year`, `rolling` and
`audit.build_range` with reserves; the proxy in an expansion, a foresight chain, with VRE or several areas; warm start by blocks; input values against sources.
