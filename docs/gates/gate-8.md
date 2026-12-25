# Gate 8 — Foresight modes + per-year periods + GenX multi-stage + Gate 7 carry: exit criteria

Status: **APPROVED by owner 2026-12-24 (DECISIONS 122, "Approve": yes to all 15 §12 questions as recommended). Frozen** —
criteria do not move (docs/gates/README.md). Drafted in G8-0 (formulation lead, Opus, 2026-12-24, scheduled). Branch `gate-8` (from `gate-7`, DECISIONS 120(6)). Spec base: F-0.8 + amendments 1–5;
the Gate 8 blocks land as **F-0.9** (G8-2). Inputs: PLAN gate row 8, `docs/drafts/multi-year-design.md` §1.6–§1.7, §1.10(g), §3 T7f,
§4 (O1–O12 approved, DECISIONS 43, 75(3)), formulation §7.0, Gate 7 carries (DECISIONS 120(2)–(5)). `docs/drafts/gate-8-outline.md`
(prep P34) was not written before this item; this draft replaces it (P34 dropped, owner q15). Tags: **[P]** proposed tolerance, owner
confirms; **[D]** derived here; **[A]** assumed. All new cases are internal test data with `assumed / low` growth and cost paths
(DECISIONS 26, 34, 67), except the GenX inputs (`observed`, test system). Builds stay linear: continuous MW/MWh, no integer or binary
variables anywhere, in every window of every mode (DECISIONS 77).

Why this gate exists: perfect foresight (Gate 7) builds "just in time" with full knowledge of cost declines and load growth, so it
builds later and leaner than real developers (design accuracy flag 2). Clients ask "what if the market does not see 2035 coming?"
(stranded-asset and regret questions), and every forward PJM study runs on one weather year with a moving net-load peak (design §1.7
⚠, the main accuracy risk of shared periods). Gate 8 adds the two smallest variants of the working Gate 7 core that answer these —
a foresight loop over the same LP builder and per-year re-clustering — plus the GenX multi-stage cross-check, which needs both
foresight modes to exist.

## 1. Scope
In: (A) feature block `my.foresight` (§2); (B) feature block `my.ts = per_year` with per-year hourly data (§3); (C) `my.eoh =
perpetuity` made consistent and judged as an option (§4); (D) cases: foresight and periods runs on RTS-GMLC multi-year, a
full-chronology multi-year reference (§5); (E) GenX multi-stage three-zone cross-check (§6); (F) Gate 7 carries F7-R-1..F7-R-4 and
C7-P (§7).
Out: inter-year storage, banking (Gate 12); reserves/ORDC (9); tx expansion (10); UC (11); economic retirement, build limits, RPS/RGGI
(12); VRR, endogenous ELCC by year (16); uncertainty/stochastic foresight (not planned); PJM data (13+). Backcast scoreboard is **not**
expected to move (design O10): all three switches default to the Gate 7 behaviour and the scoreboard must stay unchanged.

**Order (simplest first, DECISIONS 26):** F7-R-4 baseline refresh (non-feature, before any baseline is used) → F-0.9 spec →
`my.foresight` tests, build, toys → `my.ts = per_year` + `perpetuity` tests, build, toys → RTS-GMLC foresight and periods runs →
GenX multi-stage → carries F7-R-1..R-3 → trace → review. `per_year` code starts only after the foresight toys pass.

## 2. (A) Feature block `my.foresight` (design §1.6, §1.10(g); F-0.9 §7.0.11; contract A1–A10)
Switch `my.foresight ∈ {perfect (default), myopic, rolling}` with `my.foresight_window` $k\ge1$ (required with `rolling`; `myopic` ≡
`rolling`, $k=1$). Valid only with `my.mode = multi`.
**Method.** For $j=1..N$: window $W_j=\{y_j,\dots,y_{\min(j+k-1,N)}\}$ is one Gate 7 LP over those years (same builder, same rows),
with the horizon end $T^{end}_j$ = end of the last span in $W_j$ (`truncate` inside every window; the last window uses the case $T^{end}$
and the case `my.eoh`). After window $j$ the vintage-$y_j$ builds $\hat x_{\cdot,y_j}$ are fixed; dispatch, prices and κ of year $y_j$
are those of window $j$. Knowledge inside a window is perfect (deterministic data; no forecast error modelled).

**Spec items F-0.9 must fix (found in this draft):**
- **F8-0-1 fixed earlier vintages [D].** Do **not** fold $\hat x$ into $K^0$: a candidate with $K^0\ne0$ is exactly the F7-11-1 double
  count (DECISIONS 117–118, now a `DataError`). **Recommendation:** in window $j$, every earlier vintage $v<y_j$ keeps its build column
  with bounds $\hat x\le x\le\hat x$ and cost 0 (sunk; its PV cost goes into the reported chain total, not the LP). `cap_acc` and the
  survival logic are unchanged, and the fixed column's reduced cost reports the vintage's remaining PV rent minus 0 (stranded value
  report). Owner q3.
- **F8-0-2 chain accounting and regret [D].** Two independent totals: (i) chain sum $Z^{chain}=\sum_j\big[\sum_r c^{case}_{r,y_j}\hat
  x_{r,y_j}+\omega_j(Z^{var}_{y_j}+Z^{use}_{y_j})^{(W_j)}\big]$ with $c^{case}$ at the case $T^{end}$ (not the window's); (ii) evaluation
  LP = the perfect-foresight LP with every build column fixed at $\hat x$. Years are separable once builds are fixed (no inter-year
  storage, design O7; `prm[y]` is per year), so (i) = (ii). Regret $\mathcal R=Z^{eval}-Z^{PF}\ge0$. Owner q4.
- **F8-0-3 myopic window convention [D].** With `truncate` at the window end, a myopic window charges $\Delta_j$ annuities against
  $\Delta_j$ years of operating savings: the same argmin as the annual "annuity vs annual saving" comparison (ReEDS sequential practice)
  when $n_r\ge\Delta_j$. So no separate myopic cost rule is needed; T7f below confirms it. A vintage whose life ends inside a window
  pays only its live annuities, as in Gate 7.

**Health checks (every rolling/myopic run; extends §7.0.7):** every Gate 7 check per window (incl. per-vintage PV zero profit
against the **window** coefficients, certificates C1–C9, L1 empty integrality vector, UNEXPLAINED = 0 every year of every window);
(g1) `my.chain`: fixed columns equal the window solutions exactly, and $|Z^{chain}-Z^{eval}|\le10^{-7}Z^{PF}$ [P] (two LPs, IPM);
(g2) `my.regret_sign`: $\mathcal R\ge-10^{-7}Z^{PF}$, else hard fail (PF is optimal, so negative regret is a bug); (g3) one fingerprint per
window plus a chain fingerprint. Outputs: `foresight_chain.csv` (window, years, fixed vintages, $Z$ per window), `regret.csv`
($Z^{PF}$, $Z^{chain}$, $Z^{eval}$, $\mathcal R$, by year undiscounted and PV), `stranded.csv` (per fixed vintage: PV rent over the case
horizon under the chain dispatch minus its PV cost). Mutation hooks (F-0.9 names them): window end not truncated; fixed vintage
keeps its cost; vintage $y_{j+1}$ fixed instead of $y_j$ — each must fail g1, g2 or a toy.

**Known-answer toys (verifier's own closed forms; one zone, flat load, $w=121.\overline6$, $H=8760$, VOLL 10,000, FOM 0, $\rho=0$, $\Delta=1$):**
| Id | Setup | Must reproduce | Tol |
|---|---|---|---|
| T7f myopic vs perfect | design §3: $N=2$, $D=100$; G $a$=60k, $L=n=2$, MC 30; T 80k, $L=n=1$, MC 30; N only $v=2$, 50k, MC 0 | PF: T then N, $Z_{PF}=39.28$ M\$ [D]; myopic: G then N, $Z^{eval}=43.28$ M\$; $\mathcal R=4.0$ M\$ | rel $10^{-9}$ |
| **T8b rolling look-ahead** (new) | $N=3$, $D=100$; G 60k, $L=n=3$, MC 30; T 80k, $L=n=1$, MC 30; Nw from $v=2$, 50k, $L=n=2$, MC 0 | PF = rolling(2): T, Nw, –; $Z=44.28$ M\$ [D]; myopic: G, Nw, –; $Z^{eval}=54.28$ M\$, $\mathcal R=10.0$ M\$ [D] | rel $10^{-9}$ |
| **T8c rolling identity** (new) | rolling with $k\ge N$ on every Gate 7 toy and `rts_gmlc_x_my` | one window, LP byte-identical to `perfect` (fingerprint masks `my.foresight*`), $Z$ bit-identical, $\mathcal R=0$ | exact |
| **T8d myopic PRM** (new) | T7q under myopic | $\kappa_y=62{,}500$ both years, builds as T7q (separable years ⇒ $\mathcal R=0$) | rel $10^{-9}$ |
| T7a carry | `my.foresight = perfect` (default) | Gate 7 LPs byte-identical (A10) | exact |

## 3. (B) Feature block `my.ts = per_year` (design §1.7; F-0.9 §7.0.12)
Switch `my.ts ∈ {shared (default), per_year}`. `per_year` runs the Gate 5/6 `ts` transform once per model year: features = that year's
load and net load at the year's **exogenous** fleet ($K^0_{r,y}$ VRE only; endogenous builds are not known before the solve), same
`ts.n_periods`, forced periods (peak, scarcity, `ts.shoulder` $H$, $k$) and weight rules per year; per-year `block_map`, weights
$w_{y,p}$, availability. Every row is already per year (§7.0.4), so only the period index set changes.
- **F8-0-4 per-year hourly data [D].** With RTS-GMLC's one weather year, uniform load growth (`load_by_year` scalar $\lambda_{z,y}$) and
  a constant fleet (F7-0-2), net-load shapes hardly change by year, so `per_year` would be nearly vacuous. And the GenX stages may not
  be scalar multiples of one profile. **Recommendation:** optional `load_hourly_by_year.csv` (exogenous VRE additions need no new table:
  they are already in $K^0_{r,y}$) — when given, $D_{z,y,h}$ is read per hour instead of $\lambda_{z,y}D_{z,h}$; under `shared`
  the shared `block_map` samples each year's hours (same days), under `per_year` each year clusters its own hours. Absent ⇒ F-0.8
  behaviour exactly. Owner q6.
- Outputs `periods_by_year.csv`, `ts_fit.csv` per year; health `my.weights` per year (already), `ts.shoulder` per year.
**Toys:** **T8e per-year identity** (new): `per_year` on `rts_gmlc_x_my_collapse` (identical data every year) selects the shared periods
in every year → LP byte-identical to `shared` (exact). **T8f per-year weights** (new): a 2-year toy whose $y_2$ load is the $y_1$ load with
two 3-day blocks swapped in rank: per-year forced peak moves to the new block, weight identity per year, $Z$ = sum of the two single-year
optima (rel $10^{-9}$).

## 4. (C) `my.eoh = perpetuity` judged as an option (F-0.9 §7.0.5 fix)
- **F8-0-5 perpetuity consistency [D].** F-0.8 runs the last span to infinity but charges each vintage only $n_r$ annuities, while the
  start-of-span rule keeps any vintage alive at $y_N$ for the whole (infinite) span: last-year builds and older live vintages get infinite
  service for finite cost. **Recommendation:** under `perpetuity`, a vintage alive at the start of $y_N$ pays its annuity forever from $v$
  (perpetual like-for-like replacement, $\text{PVA}_{r,v}=\text{DF}(v)(1+\rho)/\rho$); vintages dead before $y_N$ unchanged. Owner q7.
- **T8g steady state** (new): `perpetuity` with $N=1$ on any single-year golden: builds = single-year builds (rel $10^{-9}$), $Z=\frac{1+\rho}{\rho}Z_{single}$
  (rel $10^{-9}$). T7c under `perpetuity`: $x_v=100$ each vintage, last vintage cost $\text{DF}(y_N)(1+\rho)/\rho\cdot a$ (rel $10^{-12}$).
- Judged for the ledger only: on `rts_gmlc_x_my`, builds in reported years $y_1..y_{N-1}$ under `perpetuity` vs `truncate` (MW by tech,
  system level) — the size of the end effect the tail year must absorb (design O3). Default stays `truncate` unless the review says otherwise.

## 5. (D) RTS-GMLC multi-year runs
**C8-1 foresight** on `rts_gmlc_x_my` and `_my_prm` (Gate 7 cases unchanged): `perfect`, `myopic`, `rolling` $k=2$. Judged: every §2 check;
UNEXPLAINED = 0 every year; regret ≥ 0 and reported by year; solve time per window. Reported: builds by vintage and tech, κ per year,
stranded value per vintage, and myopic − perfect build timing (MW by tech and year) — the client answer "how much earlier/later and at
what cost".
**C8-2 periods** on two cases: `rts_gmlc_x_my` (uniform growth, control) and new **`rts_gmlc_x_my_shift`** [A] (G8-7): same years, ρ, costs,
plus exogenous VRE additions in $K^0_{r,y}$ (existing wind and solar ×1.5 in 2030, ×2.0 in 2035 [A]) and winter-weighted growth through
`load_hourly_by_year.csv` (heating-season hours +3 %/yr, others +1 %/yr [A]) so the net-load peak moves. Three runs each at the Gate 6
setting (N = 16, k = 4): `shared`, `per_year`, and the full-chronology reference **X0^my** (`ts.mode = full_blocks`, all years).
Judged per reported year $y_1..y_{N-1}$, against X0^my, with the Gate 6 thresholds (benchmarks G5b/G6 rows): Q2 ($Z$), Q3 (new MW by tech,
system level, per vintage), Q16 regret on the X0^my basis (fix X(n) builds in the X0^my LP), Q17r (USE per year).
- Gate pass needs `shared` **or** `per_year` to pass Q2/Q3/Q16/Q17r on both cases. If `shared` fails on `_shift` and `per_year` passes,
  that is the finding that sets the default (owner question at review).
- Ledger (keep rule): `per_year` earns default-on if it cuts Q16 regret by ≥ 20 % [P] vs `shared` at equal N on `_shift`, or turns a
  failing Q into a pass; otherwise it stays an option.
- **X0^my size route:** Actions, presolve on, IPM + crossover, one 340-min job; on time-out, a `_shift_1z` copper-plate variant (built as
  `rts_gmlc_x_lcstor_1z`, DECISIONS 115(2)) is the judged reference and the 3-zone run is recorded as a time-out (owner q9).
Performance: rows/cols/nnz and time for `shared`/`per_year`/X0^my and for myopic/rolling/perfect at N_y = 4.

## 6. (E) GenX multi-stage three-zone cross-check (benchmarks "GenX cross-check (G6)" extended per stage)
- **Inputs:** the GenX multi-stage three-zone example at the Gate 6 pin (`v0.4.5`, commit `c1000b9`) — the data lead confirms the
  directory (expected `example_systems/6_three_zones_w_multistage`) and records stage lengths, WACC, discount rate, lifetimes, capital
  recovery periods and retirement settings. If no multi-stage example exists at the pin, the fallback is `cases/genx_3zone` run by
  GenX in multi-stage mode with stage inputs we write as data (load growth, cost by stage [A], recorded in `genx_matched_options.csv`)
  — owner q11. Converted by an extension of `scripts/convert_genx.py`; GenX files used as data only (DECISIONS 1); run in a new
  `workflow_dispatch` workflow `genx-multistage.yml` (Julia, pinned GenX, HiGHS), summaries into `reports/genx-data/multistage/`.
- **Convention table first (G8-7):** for each GenX multi-stage rule (stage discounting and OPEX multiplier timing, investment
  annuity over capital recovery period vs our $\text{PVA}$ truncation, lifetime retirement vs our survival, endogenous retirement) —
  matched by our switches, matched by a GenX setting, or a listed difference. Matched options as Gate 6 §4 plus: shared periods
  (`my.ts = shared`, GenX same periods every stage), endogenous retirement off in GenX (`Can_Retire = 0`), $\rho$ = GenX discount rate,
  annualised costs per stage as `cfix_override` per vintage.
- **Judged, myopic (GenX myopic is a sequence of exact LPs):** per stage — objective rel ≤ $10^{-3}$, capacity per tech-zone ≤ 1 % of
  stage peak load, annual mean zonal price rel ≤ $10^{-2}$, energy by tech-zone ≤ 1 % of stage load (Gate 6 tolerances).
- **Judged, perfect (GenX uses dual dynamic programming, DDP):** GenX convergence tolerance set to $10^{-4}$ [P] in the matched settings;
  our $Z^{PF}$ lies inside GenX's final [lower, upper] bound bracket widened by rel $10^{-6}$; capacity by stage and prices reported,
  differences explained (DDP builds need not be unique inside the gap).
- **Cross-evaluation (convention-independent, new):** GenX's builds fixed in our LP (same mode): $Z^{ours}(\hat x^{GenX})-Z^{ours*}\le10^{-3}Z^{ours*}$ [P],
  and regret $\mathcal R^{ours}$ vs $\mathcal R^{GenX}$ within $10^{-3}Z^{PF}$ + the DDP gap [P]. Every larger difference explained line
  by line; unexplained > 0.5 % of objective = fail (benchmarks G6 rule).

## 7. (F) Gate 7 carries (DECISIONS 120)
| Item | Source | Gate 8 criterion |
|---|---|---|
| F7-R-4 X-family FY baselines under presolve on | 120(4), 112(3) | **first item** (non-feature, DECISIONS 90): all six X-family cases at (16, 4), FY and X0 re-solved with the presolve-on default once; Q2/Q3/Q15/Q16/Q17r/Q18/Q20 recorded as the new accepted baselines with the degenerate zone split noted per file; no other change in that commit |
| F7-R-1 N_y = 4 stress solve | 120(2) | `pjm_scale_synth` N_y = 4 solve ≤ 30 min on the Actions runner [P, owner-set in Gate 7] with any per-case solver setting (HiGHS options only: IPM with/without crossover, presolve, `ipm_optimality_tolerance`, simplex strategy) that keeps every health check and C1–C9; **or** a root-cause record (IPM iterations, crossover share, factor fill and time per N_y; explains solve ∝ N_y^2.1 at linear nnz) + owner ruling. Myopic N_y = 4 time reported alongside (not a substitute: different answer) |
| F7-R-2 Q20 storage-heavy + alternate year | 120(4), 114(3), 117(5) | Q20 $\lvert R^{FY}_{pk}-C^{fix}_{pk}\rvert/C^{fix}_{pk}\le0.15$ [P, Gate 7 value] judged on `_lcstor`, `_lcstor_1z` and the `_x` alternate-year variant at (16, 4). No new feature this gate: on a fail, a diagnosis (FY peaker rent by hour class — hours covered by a forced/shoulder period vs not, storage-shifted hours) and a proposed remedy item for a later gate; the DECISIONS 101(3) restrictions stay until all pass |
| F7-R-3 Q19 by tech, system level | 120(4), 117(6) | Q19 for **candidate** storage judged per tech summed over zones: revenue per MW and cycles within 10 % (Gate 5b value); existing storage stays per resource. Re-judged on `_lcstor` (Gate 7 FAIL was a degenerate r1/r3 swap) and every X-family case |
| C7-P C7-2 judge | 120(5) | the C7-2 judge (run 51566029986: N_y = 6 health, fitted b over {1,2,4,6} and {2,4,6}) recorded by prep P33 before the Gate 8 review; b outside [0.95, 1.10] or an N_y = 6 health fail is a Gate 8 finding |

## 8. Health, price-setter, scoreboard, ledgers
All Gate 1–7 checks keep their thresholds on every run and every window (C1–C9, L1, UNEXPLAINED = 0 every year). Scoreboard: Gate 5
C(n\*) and Gate 6/7 X-family baseline rows unchanged (all switches default off) — the F7-R-4 refresh is the only baseline change and is
labelled. **Complexity ledger:** rows `my.foresight` (Δ Z, regret, Δ build timing, solve time vs perfect; questions: stranded assets,
build timing under limited foresight), `my.ts` (Δ Q2/Q3/Q16/Q17r vs X0^my, Δ size/time; question: forward prices and adequacy with a
moving net-load peak), `my.eoh` (Δ builds in reported years; question: end effects). **Performance ledger:** §5 rows, GenX multi-stage
run, F7-R-1 study; memory ≤ 5.0 GiB per job (warn 4.0; DECISIONS 102(10)).

## 9. Evidence
`reports/gate-8-evidence.md`: A (T7f, T8b–d, chain/regret checks, mutations), B (T8e, T8f, C8-2 tables), C (T8g, eoh ledger), D (C8-1
tables), E (convention table, myopic/perfect/cross-evaluation tables), F (one subsection per carry), ledgers.

## 10. Work items (one per session; builder ≠ verifier; non-feature findings fixed + tested in one session, DECISIONS 90)
- **G8-1** Builder [Sonnet] + verifier subagent, Actions (F7-R-4, not a feature): X-family FY/X0 re-solve under presolve on, baselines refreshed.
- **G8-2** Formulation lead [Opus]: F-0.9 — §7.0.11 foresight (F8-0-1..3, checks g1–g3, outputs), §7.0.12 `per_year` (F8-0-4), §7.0.5
  perpetuity (F8-0-5), toys T7f, T8b–T8g; data-schema (`load_hourly_by_year.csv`, `periods_by_year.csv`, `foresight_chain.csv`,
  `regret.csv`, `stranded.csv`); benchmarks rows G8 (C8-2 vs X0^my, GenX per stage, cross-evaluation, Q19 by tech); DECISIONS entry.
- **G8-3** Verifier [Sonnet]: foresight tests (T7f, T8b–d, g1–g3, mutations); strict xfail until code exists.
- **G8-4** Builder [Sonnet]: `my.foresight` in `src/capex/` (window loop, fixed columns, chain/eval/regret, outputs); fast tier green.
- **G8-5** Verifier [Sonnet]: `per_year` + `perpetuity` tests (T8e–g, mutations).
- **G8-6** Builder [Sonnet]: `my.ts = per_year`, `load_hourly_by_year`, perpetuity fix in `src/capex/`.
- **G8-7** Data lead [Sonnet]: `rts_gmlc_x_my_shift` (+`_1z`), GenX multi-stage converter, convention table, `genx-multistage.yml`.
- **G8-8** Verifier [Sonnet], Actions: C8-1 foresight runs + C8-2 periods vs X0^my; `my.eoh` ledger rows; evidence A–D.
- **G8-9** Verifier [Sonnet], Actions: GenX multi-stage judge (myopic, perfect bracket, cross-evaluation); evidence E.
- **G8-10** Builder [Sonnet], Actions: F7-R-1 stress study, F7-R-2 Q20 re-judge (+ diagnosis), F7-R-3 Q19 by tech; performance ledger.
- **G8-11** Formulation lead [Opus]: spec trace `reports/gate-8-spec-trace.md` (A1–A10 for the three blocks).
- **G8-12** PM + markets reviewer [Opus]: `reports/gate-8-review.md`, decision list §11 → AWAITING_OWNER_REVIEW.

## 11. Review and sign-off — decision list
(1) T7a/T8c/T8e identities and A10 for all three switches? (2) toys T7f, T8b–T8g exact? (3) C8-1 chain/regret checks, UNEXPLAINED = 0
every window-year? (4) C8-2: shared or per_year passes vs X0^my on both cases; `my.ts` default? (5) GenX multi-stage within tolerance,
every difference explained? (6) F7-R-1..R-4, C7-P met; lift DECISIONS 101(3) restrictions where F7-R-2/R-3 pass? (7) ledger rows; defaults
of `my.foresight`, `my.ts`, `my.eoh`? (8) F-0.9 + DECISIONS accepted? (9) merge `gate-8` to `main`, mark DONE?

## 12. Owner questions (for approval of this draft; yes/no, recommendation in brackets)
1. Scope = `my.foresight` (myopic, rolling) + `my.ts = per_year` (+ per-year hourly load) + `perpetuity` fix + RTS multi-year foresight/periods runs + GenX multi-stage + carries F7-R-1..R-4, C7-P; no new accuracy feature for Q20 this gate [yes].
2. F7-R-4 FY baseline refresh under presolve on is the **first** item and the only baseline change [yes — every later comparison then uses one default].
3. F8-0-1: earlier vintages enter a window as fixed build columns with cost 0, never folded into $K^0$ [yes — avoids the F7-11-1 double count].
4. F8-0-2: regret = PF LP with builds fixed at the chain values minus $Z^{PF}$, cross-checked against the chain sum at rel $10^{-7}$; negative regret is a hard fail [yes].
5. Toys T8b (rolling(2) = PF, myopic regret 10.0 M\$), T8c (rolling $k\ge N$ ≡ perfect), T8d (myopic PRM) added to T7f [yes — cheap, exact].
6. F8-0-4: optional `load_hourly_by_year.csv` so per-year periods (and GenX stages) can carry shape change; absent = F-0.8 exactly [yes — without it `per_year` is nearly vacuous on RTS-GMLC].
7. F8-0-5: under `perpetuity`, vintages alive at $y_N$ pay their annuity forever (like-for-like replacement); toy T8g [yes — F-0.8 gives them infinite service for finite cost].
8. New case `rts_gmlc_x_my_shift`: existing VRE ×1.5 (2030) / ×2.0 (2035), heating-season load +3 %/yr vs +1 %/yr other hours, all `assumed` [yes].
9. Full-chronology multi-year reference X0^my on Actions in one 340-min job; on time-out the `_shift_1z` copper-plate variant is judged [yes].
10. `per_year` becomes default only if it cuts Q16 regret ≥ 20 % vs `shared` on `_shift` or turns a failing Q into a pass [yes].
11. GenX multi-stage: the pinned v0.4.5 multi-stage three-zone example; if absent, `genx_3zone` run by GenX in multi-stage mode with our assumed stage data [yes].
12. GenX tolerances: myopic per stage as Gate 6; perfect judged by our Z inside GenX's DDP bound bracket (GenX tolerance $10^{-4}$); cross-evaluation $\le10^{-3}Z$ [yes].
13. F7-R-1: solver-option tuning only (no model change) to reach ≤ 30 min at N_y = 4; else root cause + your ruling [yes].
14. F7-R-2: Q20 at 0.15 re-judged; a fail yields a diagnosis and a later-gate remedy proposal, restrictions stay [yes].
15. Drop prep P34 (Gate 8 outline): superseded by this draft [yes]. Work order §10 (G8-1 … G8-12) [yes].
