# Gate 6 code-vs-spec trace: F-0.7 (`ts.shoulder`, amendments 1–2) and carried wording points

Item G6-10 (formulation lead, Opus, 2026-12-22, scheduled run, no subagent). Spec: `docs/formulation.md` F-0.7 (§0 Gate 6
contract rows A1–A10, §7.1.3a, §7.1.8 `nl_tail_err_h`, §7.1.9, §7.1.11 config keys, §8 hook 13 incl. M23/M24, §10 T6s; §3.1
amendments 1–2), `docs/benchmarks.md` G6 row (Q16, Q17r), `docs/gates/gate-6.md` (frozen, DECISIONS 94), DECISIONS 95–99. Code at
`gate-6` head `6034ac2` (`FORMULATION_VERSION = F-0.7`); this item changes no `src/capex/` file. Carried inputs: the 8 G6-2
ambiguities (PLAN 2026-12-12 note + `tests/test_g6_shoulder.py` header), DECISIONS 97's three spec-silent build-range points,
the gate-5b.md §8 "presolve on (default)" label, the `_pre15` zero-reduced-cost ties (evidence C.1).

Checks I ran (scratchpad, not committed): (1) **code-level M23** on T6s ($k=1$, $H=12$, `ts.n_periods`=6): monkeypatched
`capex.ts.shoulder.select` to rank by block max NL; (2) the six judged X-family cases loaded at the frozen $(N,k)=(16,4)$,
$H=100$, shoulder blocks and coverage compared with the verifier's independent reference `tests/g6lib.py::ref_select`;
(3) the fast tier (§5).

**Bottom line.** The shoulder selection, its outputs, config gating, the fit metric and both F-0.7 amendments implement the
spec (§1). One code finding: **F6-10-1** — the `ts.shoulder` health check recomputes the selection by calling the *same*
production function, so a code-level M23 passes it (reproduced: b80 picked instead of b60, check `pass`). It changes no
evidence number: on all six judged X-family cases at (16, 4) the selection equals the verifier's independent reference
(blocks 69/71/75/76, or 69/70/75/76 on the greenfield pair; coverage 0.60 / 0.57 exact), and T6s/T6s-b runs are tested
against that reference in the fast tier. It is a should-fix (gate-6.md §8 question 6 "health … everywhere" relies on the
check), fixed in one session as **G6-10-fix1** (DECISIONS 90) before the review. Every carried ambiguity is closed by wording
in **F-0.7 amendment 3** (DECISIONS 100; this commit): spec text only, LP/schema/version unchanged, no tolerance edited.

## 1. Trace table (F-0.7 contract and amendments)
| Spec clause | Code | Result | Note |
|---|---|---|---|
| A1 `ts.shoulder.k` int ≥ 0 default 0; `.hours` int ≥ 1 default 100; F-0.7 only (`DataError` naming the key) | ts/config.py:23-26, 115-132 | MATCH | bools rejected (`_int`) |
| A1 `.hours` with $k=0$ → `DataError` (sub-switch rule) | config.py:130-131 | MATCH | explicit `k: 0` alone is valid: amdt 3 (6) |
| A1 only with `ts.mode = clustered` | config.py:146-148 | MATCH | |
| A2 no new table; reads §7.1.3 inputs | shoulder.py:42-44 (`net_load` of §7.1.3) | MATCH | |
| §7.1.3a(1) system NL over **full** blocks, $K^0$ fleet, remainder excluded | shoulder.py:42-44 (`src.blocks(...)[0]`) | MATCH | |
| (1) order NL desc, ties $(j,h)$ asc; $T^*$ first $H$; $H>J\cdot72$ `DataError`; $L^*$ = NL of $H$-th hour | shoulder.py:49-53, 58 | MATCH | `lexsort((index, -NL))` = (j,h) row-major tie order |
| (2) $c_j$; hours in already-forced blocks covered | shoulder.py:54-56 | MATCH | |
| (3) greedy $(-c_j,-\max NL,j)$ over unforced blocks with $c_j>0$, first $k$; info when short | shoulder.py:57-58; aggregate.py:137-148 | MATCH | key names of the info: amdt 3 (2) |
| (4) $w=1$, never rescaled, counted in $n_F$; `ts.too_many_forced` unchanged; never joined with another reason | aggregate.py:144 (forced `Pick`s, same path as §7.1.3); plan.py:54-59 | MATCH | $k$ not reduced to fit: amdt 3 (3); M24 test covers no rescale |
| (5) coverage over **all** forced blocks | shoulder.py:57 (`j in forced or j in chosen`) | MATCH | |
| §7.1.5 periods ordered by representative block index | plan / aggregate (unchanged §7.1.5 path) | MATCH | shoulder periods interleave by date (T6s tests) |
| A6 §3 conversions $w_p=1$ | unchanged LP path | MATCH | no LP change (DECISIONS 95) |
| §7.1.8 `nl_tail_err_h@<r>`, $r\in\{1,13,50,100,H\}$ distinct ≤ $H_y$, post-rescale model, only $k>0$ | fit.py:120-131, 151-152; aggregate.py:167 | MATCH | |
| §7.1.9 `periods_meta.json` `shoulder` object, only $k>0$ | shoulder.py:33-36; aggregate.py:72-75 | MATCH | key names were unfixed → amdt 3 (1) |
| A7/§8.13 `ts.shoulder` hard fail: recompute $T^*$, $c_j$, greedy, $k_{eff}$, coverage from the **source case**; reason set exact; $w=1$ (1e-9); `forced`; self-mapped `block_map`; coverage 1e-12 | audit/ts.py:119-155 | **MISMATCH (independence)** | calls `shoulder_mod.select` (ts.py:10, 128): **F6-10-1**. Extra NL-copy test (ts.py:138-144) ratified, amdt 3 (4) |
| §8.13 info `ts.shoulder_short` | audit/ts.py:151-153 | MATCH | health row status `pass` + `periods_meta` `infos`: amdt 3 (2) |
| §8.13 M23 must fail `ts.shoulder` on T6s | — | **MISMATCH for the code-level form** | emulated M23 (wrong data under the recorded block) fails as required; code-level M23 passes: **F6-10-1** |
| §8.13 M24 must fail `ts.data_copy` | tests/test_g6_shoulder.py:557 | MATCH | |
| §7.1.11 / A10: $k=0$ (or absent) A10-identical to F-0.6 | config.py:64-73 (no `shoulder` in resolved config at $k=0$); outputs.py:31-36 | MATCH | `config` fingerprint component = manifest as written: amdt 3 (6) |
| §8.10 fingerprint: code version F-0.7, ts component | audit/fingerprint.py:73-83 | MATCH | |
| T6s / T6s-b / identity | tests/test_g6_shoulder.py (verifier reference `g6lib.ref_select`) | MATCH | fast tier (§5) |
| §3.1 amdt 1 (1) bound-implied extreme, 1e-9 × max(1,\|bound\|), scaled units | audit/build_range.py:22, 56-59 | MATCH | |
| amdt 1 (2) one HiGHS instance, min before max, groups sorted, warm basis, `simplex_strategy=4`, presolve off; cold for other adapters | build_range.py:40, 60-69, 79-88; solver.py:162-172 | MATCH | |
| amdt 1 (3) cap $\max(30\,s, 2t_{main})$, capped → `Other`, NaN, warn, counted | build_range.py:20-21, 62, 92; solver.py:170 | MATCH | silent points → amdt 3 §3.1 (4)–(6) |
| amdt 2 `congestion_rent` / max(1, Σ\|π inj\|, Σ\|μf\|) per rent component-hour | audit/network.py:163-176; report.py:138-139 | MATCH | |
| §4 solver defaults: presolve **off** (S2 baseline) | solver.py:22 | MATCH | gate-5b §8 label already read by F-0.6 amdt 1 §4 (line "Reading of gate-5b §8"); see §3 |
| benchmarks Q17r terms | scripts/gate5b/g5b6b_q.py:58-85 | MATCH (spec silent) | $C^{fix}_{pk}$, $MC_{pk}$, "firm" defined: amdt 3 (benchmarks) |

## 2. Finding → fix item
**F6-10-1 (should-fix; no evidence number changes) — `ts.shoulder` is not an independent recompute.** `audit/ts.py` imports
`capex.ts.shoulder` and calls `select(system_net_load(...), ...)`, the function that chose the periods. Any fault inside
`select` (ranking key, tie order, coverage sum, $L^*$) is reproduced by the check, so it passes. Reproduced on T6s with M23 in
code: production and check both pick b80 (coverage 0.25 vs the correct 0.5 with b60); `ts.shoulder` **pass**, 0 violations. The
verifier's M23 test passes only because its emulation puts block 80's *data* under the recorded block 60, which the check's
NL-copy comparison catches. Spec reading (amdt 3 (4)): the recompute must use the audit's own selection code; sharing the source
reader and the system-NL sum is allowed (every hook-13 check shares `read_source`; the network audit's "must not import" rule,
§7.4a, is the precedent for the selection itself). Mitigation already in place: T6s/T6s-b runs are compared with
`g6lib.ref_select`, and the X-family selections at (16, 4) equal it (bottom line), so Part A's judged periods are right.
**Fix (G6-10-fix1, builder [Sonnet] + verifier subagent [Sonnet], one session, DECISIONS 90):** an own ~20-line selection in
`capex/audit/ts.py` (no import of `capex.ts.shoulder` except constants); verifier writes, from amdt 3 (4)–(5) only, a code-level
M23 test (monkeypatch the production ranking key → `ts.shoulder` must fail on T6s $k=1$) and a tie-order test (T6s-b). Health
values on passing runs are unchanged (same count of violations, 0), so no case result moves; the results tab refresh will show
every case code-stale once (audit code changed).

## 3. Carried wording points (all closed by F-0.7 amendment 3, DECISIONS 100)
| # | Point (source) | Resolution |
|---|---|---|
| 1 | `periods_meta.json` `shoulder` key names (G6-2) | named as the code writes them: amdt 3 (1) |
| 2 | M23/M24 hook location (G6-2) | M23 = ranking key in `capex.ts.shoulder`, M24 = §7.1.6 rescale on shoulder periods; emulation at `load_case` allowed, but M23 must also be caught in code form: amdt 3 (5) + F6-10-1 |
| 3 | `ts.shoulder_short` location (G6-2) | both `periods_meta` `infos` and a health info row (status `pass`, value $k_{eff}$, tol $k$): amdt 3 (2) |
| 4 | Q17r $C^{fix}_{pk}$ from outputs (G6-2) | benchmarks G6 row: $C^{fix}_{pk}=Z^{inv}_{pk}/x_{X0,pk}$ (annualised investment + FOM, §5), $MC_{pk}=Z^{var}_{pk}$/weighted energy, firm = TH candidate built > 0 |
| 5 | "X-family six" (G6-2) | named: amdt 3 (7) |
| 6 | "C(n\*)" (G6-2) | `rts_gmlc` at its own `ts.n_periods`: amdt 3 (7) |
| 7 | `ts.n_periods` = $n_F$ with shoulder blocks (G6-2 test) | $k$ never reduced; `ts.too_many_forced`: amdt 3 (3) |
| 8 | explicit `ts.shoulder.k: 0` vs absent in the A10 identity (G6-2/G6-3 comparator) | outputs, LP, `ts` component identical; manifest-as-written `config` component differs, like any explicit default: amdt 3 (6) |
| 9 | build range `unique` with a NaN bound (DECISIONS 97) | `False`: §3.1 amdt 3 (4) |
| 10 | `assumptions.md` differs with `audit.build_range` (DECISIONS 97) | added to the "differs with the key" list: §3.1 amdt 3 (5) |
| 11 | zero time limit → `Other` at once (DECISIONS 97) | cannot arise in a run (cap ≥ 30 s): §3.1 amdt 3 (6) |
| 12 | gate-5b.md §8 "presolve on (default)" vs code off | **no edit**: F-0.6 amdt 1 §4 already reads the label as a slip (S2 = off = baseline; DECISIONS 81(5), 85); gate-5b.md stays frozen. Whether to make presolve on the default is an owner question for G6-11 (1.43–2.77× faster but misses the §8 rule on rep7) |
| 13 | zero-reduced-cost ties in `_pre15` (evidence C.1: X(12) `x_r2_ldes_100h` RC 0; X0 min margin 1.95e-15) | §3.1 "Ties at zero": a tie passes C3 with equality; the negative control is a property of the optimum found (passes on $Z^{inv}=0$ + C3, tie candidates named); only a build range can say whether another optimum builds them. The C.1/C.2 verdicts stand |

## 4. Not changed / for the review (G6-11)
- No tolerance, criterion, case or LP change; gate-6.md and gate-5b.md stay frozen.
- Known limits L1–L3 of §7.1.3a are as specified (greenfield NL = load; full blocks bring 71 non-top hours; hours $>H$ averaged);
  the review may weigh L1 against the greenfield results (`_green`, `_green_cp` pass Part A all the same).
- Results tab: unaffected by this item (docs only). G6-10-fix1 changes audit code, so its session refreshes the tab.

## 5. Tests
Fast tier on `gate-6` head before the docs edits (docs are not read by tests): see the session log line for the counts.
Scratch checks of this trace: code-level M23 on T6s → `ts.shoulder` pass (finding); base run → b60, pass; X-family at (16, 4)
→ 6/6 MATCH with `ref_select`.
