# Gate 7 — Multi-year expansion core (perfect foresight) + `ra.prm` + Gate 6 carry: exit criteria

Status: **APPROVED by owner 2026-12-23 (DECISIONS 102, "Approve": yes to all 14 §10 questions as recommended). Frozen** —
criteria do not move (docs/gates/README.md). Drafted in G7-0 (formulation lead, Opus, 2026-12-23). Branch `gate-7` (from `gate-6`, DECISIONS 101(9)). Spec base: F-0.7 +
amendments 1–3; the multi-year core and `ra.prm` land as **F-0.8** (G7-2). Inputs: PLAN gate row 7,
`docs/drafts/multi-year-design.md` (O1–O12 approved, DECISIONS 43, 75(3)), `docs/drafts/architecture-spec.md` §B (O1–O6
approved, DECISIONS 75(1)), Gate 6 carries (DECISIONS 101(2), (5)–(8)). Tags: **[P]** proposed tolerance, owner confirms;
**[D]** derived here; **[A]** assumed. All cases are internal test data with stylised `assumed / low` costs and growth paths
(DECISIONS 26, 34, 67). Builds stay linear: continuous MW/MWh, no integer or binary anywhere (DECISIONS 77).

Why this gate exists: every client question from Gate 17 on (storage value by year, build timing, capacity prices) needs
more than one model year; the single-year LP answers "what fleet at steady state" only. Gate 7 adds the smallest complete
multi-year model (vintages + real discounting + perfect foresight, design §4) and the planning reserve margin that makes
build and retirement decisions bankable before the Gate 16 VRR curve (DECISIONS 44(c)). Foresight modes, per-year periods
and the GenX multi-stage cross-check are Gate 8.

## 1. Scope
In: (A) feature block `my.*` (§2); (B) feature block `ra.prm` (§3); (C) RTS-GMLC multi-year case + synthetic PJM-scale stress
case (§4); (D) Gate 6 carries D7-1..D7-7 (§5).
Out: `my.foresight` other than `perfect`, `my.ts=per_year`, `my.eoh=perpetuity` as a judged mode, GenX multi-stage (Gate 8);
reserves/ORDC (9); tx expansion (10); UC (11); RPS/RGGI, build limits, economic retirement (12); nested LDAs, VRR curve,
endogenous ELCC (16); PJM data (13+). Backcast scoreboard is **not** expected to move (design O10): it must stay unchanged.

**Order (simplest first, DECISIONS 26):** D7-1 presolve default (a solver default, before any golden is used) → `my.*` spec,
tests, build, toys → `ra.prm` spec, tests, build, toys → RTS-GMLC multi-year runs → carries D7-2..D7-7 → stress case → trace →
review. `ra.prm` code starts only after the `my.*` toys pass.

## 2. (A) Feature block `my.*` (design §1; F-0.8 §7.0; contract A1–A10)
Switches: `my.mode ∈ {single (default), multi}`; `my.years` (list), `my.tail_years` (default $\Delta_{N-1}$),
`my.discount_rate` $\rho$ (real), `my.eoh ∈ {truncate (default), perpetuity (option, reported only)}`, `my.foresight = perfect`
(only value this gate), `my.ts = shared` (only value this gate). Data: `existing_by_year.csv` ($K^0_{r,y}$, $P^0$, $E^0$), per-year
cost and fuel paths, `tech_life` $L_r$ (default $=n_r$), all with provenance.

**Spec items F-0.8 must fix (found in this draft):**
- **F7-0-1 discount convention [D].** The design (§1.2) calls $\text{DF}(\tau)=(1+\rho)^{-(\tau-y_1)}$ "end-of-year", but that
  factor leaves the base year undiscounted (start-of-year). With it, the PV of the CRF annuities of a vintage is
  $(1+\rho)\,I\,\text{DF}(v)$, not $I\,\text{DF}(v)$ as T7e states (checked numerically: ratio 1.0700 at $\rho=r=7\%$, $n=20$).
  **Recommendation:** keep $\text{DF}(\tau)=(1+\rho)^{-(\tau-y_1)}$ for every annual cost (base year undiscounted, so T7a holds
  bit-identically for $N=1$, $\Delta=1$ at any $\rho$; the argmin is the same under either convention, only the PV date moves by
  one year) and restate T7e as $(1+\rho)\,I\,\text{DF}(v)$. Owner question q3.
- **F7-0-2 `existing_by_year` for RTS-GMLC [A].** RTS-GMLC has no commissioning years; $K^0_{r,y}=K^0_r$ (no age retirement) in
  `rts_gmlc_x_my`, `method = assumed`, banner in the assumptions book. End-of-life is judged on T7c only.
- **F7-0-3 capacity by year as a column [D].** The design writes $K_{r,y}$ as an inline expression. Substituted into every
  hourly row (`gen_max`, `st_pwr`, …), each vintage column then appears in all hours of every year it lives, so nnz grows as
  $|\mathcal R^{cand}|\,N^2 H/2$. **Recommendation:** under `multi`, one column $K_{r,y}$ (and $P$, $E$ for storage) per
  candidate-year with one accounting row `cap_acc[r,y]`: $K_{r,y}-\sum_{v\le y}s_{r,v,y}x_{r,v}=K^0_{r,y}$; hourly rows use $K_{r,y}$
  only. Same optimum and duals (the row is an identity); nnz linear in $N$ plus $|\mathcal R^{cand}|N(N+3)/2$. Under `single`
  nothing changes (T7a). Owner question q14.

**Known-answer toys (verifier's own closed forms, not `capex` code; one zone, flat load, $w=121.\overline6$, VOLL 10,000, FOM 0).**
Design §3 setups, with these fixes and additions:
| Id | Must reproduce | Tol |
|---|---|---|
| T7a identity | `my.mode=single` on every Gate 6 golden case and every X-family case at (16, 4): LP, fingerprint (masked `my.*`), canonical outputs byte-identical (A10); `multi` with $N=1$, $\Delta=1$, any $\rho$: $Z$ bit-identical, same LP | exact |
| T7b build timing | $x_0=0$, $x_5=x_{10}=20$; $Z$ closed form; $R_5=R_{10}=a$ per MW (pinned by vintage 10); $R_0\in[0,a]$ reported; PV zero profit per vintage | rel $10^{-9}$ ($Z$), $10^{-6}$ (rent) |
| T7c end-of-life rebuild | $x_v=100$ every vintage; $K_y=100$; capacity check (c) passes | exact / $10^{-9}$ |
| T7d discount tie | $a_1=100{,}000$, $a_2=a_1\big(1+\omega_1/(\omega_2+\omega_3)\big)$ at $\rho^*=5\%$ ($\approx171{,}559$ [D]); tie at $\rho^*$, unique late/early at $\rho^*\pm0.5$ pt | rel $10^{-9}$ |
| T7e PV equivalence | $\rho=r$, PFF $=\kappa=1$: coefficient on $x_{r,v}$ $=(1+\rho)\,I\,\text{DF}(v)$ (F7-0-1); truncated: that minus the PV of annuities after $T^{end}$ | rel $10^{-12}$ |
| T7g duals | T7b at $\rho=7\%$, scaled and unscaled: $\pi=S\,y/(\omega w)$ equals the per-year closed form; checks (a)–(f) pass | $tol_\pi$ |
| T7h no inter-year storage | 2-year case, Gate 5 T5a blocks A in $y_1$, B in $y_2$: $Z$ = sum of the two single-year optima | rel $10^{-9}$ |
| **T7i separable years** (new) | $N=3$, $\Delta=1$, $\rho=0$, $L=n=1$, same data each year: builds per vintage = single-year builds; $Z=3\,Z_{single}$; per-year prices = single-year prices | rel $10^{-9}$ |

**Health checks (every multi-year solve; design §1.10):** (a) weight identity per year; (b) $\omega$ from `pv_factor` vs closed
form, rel $10^{-12}$; (c) capacity accounting vs independent recompute from `builds.csv` + lives; (d) PV zero profit per vintage,
rel $10^{-6}$ (rent ≤ cost for unbuilt, ≥ at $X^{max}$); (e) objective decomposition by year, undiscounted and PV, sums to $Z$;
(f) `storage.no_interyear`; plus every Gate 1–6 check per year, price-setter per year with **UNEXPLAINED = 0 every year**, and
`my.omega_ratio` (warn > $10^2$). Mutation hooks (F-0.8 names them): survival off by one year; $\omega$ applied to a row;
DF without the vintage offset — each must fail (b), (c) or (d).
**Static check:** `pv_factor` lives in `capex/econ.py` next to `annualize`; the "no annuity math elsewhere" check covers it.

## 3. (B) Feature block `ra.prm` (architecture-spec §B as approved; F-0.8 §7.9)
One system area per model year, hard row `prm[y]`, ELCC class × ICAP (storage on $P$; candidate storage fixed duration, one
candidate per class), requirement $\hat D_y(1+m_y)\bar\varepsilon_y$, no slack, `prm.precheck` before the solve, annual capacity
price-setter `capacity_price.csv` (classes `PRM_SLACK`, `PRM_MARGINAL_BUILD` [`DEGENERATE`], `PRM_DEGENERATE`, `UNEXPLAINED`).
Multi-year: $x$ summed over vintages alive in $y$, $\kappa_y=S\tilde y/\omega_y$, PV zero profit per vintage includes
$\sum_k\omega_k s\,\varepsilon\kappa_{y_k}$. Switch off ⇒ Gate 6 LP exactly (A10). Mutation hooks M11, M12 as §B6.
Toy **T7p** (= architecture-spec §B7 "T5", renamed DECISIONS 64): T7p-off, T7p-a ($x_{peak}=31.25$, $\kappa=62{,}500$, mean price
25.00, $Z=29{,}087{,}500$), T7p-b (degenerate, $\kappa\in[0,62{,}500]$), T7p-c (precheck deficit 17 MW) — exact, rel $10^{-9}$.
**T7q (new, multi-year PRM):** T7p-a over $N=2$, $\Delta=1$, $\rho=0$, $L=n=1$, Req 115 then 126.5: $\kappa_y=62{,}500$ both years,
$x_{peak,2}=(126.5-0.9\cdot x_{base,2})/0.8$ with $x_{base,2}=110$ (flat load 110 in $y_2$) $=34.375$ MW [D];
$Z$ = sum of the two single-year closed forms. Inert test: $m_y$ with Req ≤ existing UCAP → `PRM_SLACK`, $Z$ = off within $10^{-9}$.
RTS-GMLC ELCC classes and IRM are `assumed` (basis: PJM class ratings in `docs/drafts/pjm-rpm-notes.md` §3, cited, flagged).

## 4. (C) Cases
**C7-1 `rts_gmlc_x_my`** — `rts_gmlc_x` at the Gate 6 setting (`ts.shoulder` on, N = 16, k = 4; shared periods), model years
2025, 2030, 2035 + tail 2040 (`truncate`, results reported to 2035, design O3), $\rho$ = the case's reference-class real WACC
(design O4), load +1.5 %/yr energy and peak [A], candidate capex on ATB Moderate trajectories mapped by tech [A, cited], fuel
flat real [A]. Variant **`_my_prm`** with `ra.prm` on (assumed IRM and classes). Judged, both variants:
1. Every health check of §2 and §3 passes; UNEXPLAINED = 0 every year; `capacity_price.unexplained` = 0.
2. PV zero profit per vintage rel $10^{-6}$; certificates C1–C9 and L1 (empty integrality vector) on the multi-year LP.
3. **Year-collapse check [D]:** with growth 0 %, flat costs, $\rho=0$, $L=n=1$, $\Delta=1$, the 4-year run equals 4 × X(16) of
   `rts_gmlc_x` (builds per vintage rel $10^{-6}$, $Z$ rel $10^{-9}$) — the RTS-scale form of T7i.
4. Size (F7-0-3): nnz ≤ $N$ × single-year nnz + $|\mathcal R^{cand}|\,N(N+3)/2$, rows/cols ≤ $N$ × single-year + $2|\mathcal R^{cand}|N$ [D]; solve on Actions ≤ 60 min [P].
Reported: builds by vintage and zone, $\kappa_y$, capacity mix, PDC per year, $\rho\pm2$ pt sensitivity (design O4), `perpetuity` tail.
**C7-2 `pjm_scale_synth`** (stress, generator script, seed fixed, data `assumed`): 20 zones, 60 thermal clusters + VRE and
storage candidates per zone, transport links, N = 16 periods; model years $N_y\in\{1,2,4,6\}$, `ra.prm` on. Judged: health
passes at $N_y=1,2$; fitted $nnz\propto N_y^{b}$ with $b\in[0.95,1.10]$ [P]; $N_y=4$ solve ≤ 30 min on the Actions runner
(DECISIONS 47 budget, laptop-class) [P]; peak RSS ≤ the §5 GiB target. $N_y=6$ reported. Simplex vs IPM, presolve on/off reported.

## 5. (D) Gate 6 carries (DECISIONS 101)
| Item | Source | Gate 7 criterion |
|---|---|---|
| D7-1 presolve on as solver default | 101(6), S-1 | first item: default switched; every golden and X-family case re-solved: $Z$ rel $10^{-9}$, health/C1–C9/UNEXPLAINED = 0 unchanged, canonical outputs equal or (degenerate vertex) explained per file; goldens refreshed once in that item from gate-6 code + this change only (owner q2); `_tr4`/`_tr8` Actions timings (≥ 3 samples) recorded, slowdown > 1.2× = finding |
| D7-2 F6-R-1 upper tail | 101(5) | new **Q20** on X-family at (16, 4): FY scarcity rent of the peaker $R^{FY(N)}_{pk}$ (energy rent per MW of the $pk$ tech of Q17r over the full-year dispatch) vs $C^{fix}_{pk}$: $\lvert R^{FY}_{pk}-C^{fix}_{pk}\rvert/C^{fix}_{pk}\le 0.15$ [P]; untrimmed top-5% $W_1^{[0.95,1]}/\bar\pi$ reported. Pass on all judged cases lifts the scarcity-revenue restriction (101(3)) |
| D7-3 F6-R-2 robustness | 101(5) | `_x` and `_green_cp` at (16, 4) under (i) load ×1.05 with top-100 hours ×1.10 linearly tapered [A] and (ii) an **alternate year** (RTS-GMLC ships one year: whole weeks resampled within their month, fixed seed, deterministic) [A]; Q2, Q3, Q16, Q17r pass |
| D7-4 C6-1 `_lcstor` X0 | 101(5) | X0 finishes on Actions (presolve on, then IPM + crossover; 6 h job limit) → Q2/Q3/Q16/Q17r/Q19 judged at (16, 4); else a reduced-zone `_lcstor_1z` X0 judged and the full case recorded as time-out (owner q9). Pass with D7-2 lifts storage value/MW restriction |
| D7-5 F6-A-1 `_hgas` solve time | 101(2) | ≥ 3 samples per point, presolve on and IPM: median X(16) k = 4 ≤ 1.2× median k = 0 at the same settings, or root cause recorded + owner ruling |
| D7-6 memory target in GiB | 101(7) | every Gate 7 job peak RSS ≤ **5.0 GiB** [P] (warn 4.0 GiB); 4,059 MiB on `_hgas` X0r recorded as at-limit; runner size cited by P31 |
| D7-7 PRM-off X-family regression | 93(8), 101(8) | with `ra.prm` built, all six X-family cases at (16, 4), PRM off: Gate 6 accepted baselines reproduced (Q2/Q3/Q15/Q16/Q17r/Q18 values rel $10^{-6}$, A10); one PRM-on X-family run reported (does PRM alone close adequacy?) |

## 6. Health, price-setter, scoreboard, ledgers
All Gate 1–6 checks keep their thresholds on every run (incl. C1–C9, L1, UNEXPLAINED = 0). Scoreboard: Gate 5 C(n\*) and Gate 6
X-family baseline rows unchanged (both features default off). **Complexity ledger:** rows `my.mode` (Δ size ≈ N×, Δ solve, client
questions: build timing, storage value by year, vintage economics) and `ra.prm` (Δ builds, Δ USE, κ, Δ solve; questions:
capacity price, adequacy, retirement economics). **Performance ledger:** single vs multi (N = 4) on `rts_gmlc_x`, PRM on/off,
stress case rows, presolve-default rows; memory in GiB.

## 7. Evidence
`reports/gate-7-evidence.md`: A (identity, toys, health, mutations), B (T7p/T7q, inert, M11/M12), C (C7-1 tables, collapse check,
ρ sensitivity; C7-2 scaling fit), D (one subsection per D7 item), ledgers.

## 8. Work items (one per session; builder ≠ verifier; non-feature findings fixed + tested in one session, DECISIONS 90)
- **G7-1** Builder [Sonnet] + verifier subagent (D7-1, not a feature): presolve-on default, golden/X-family rerun, refresh, `_tr4`/`_tr8` Actions timings.
- **G7-2** Formulation lead [Opus]: F-0.8 — §7.0 multi-year (with F7-0-1/F7-0-2), §7.9 `ra.prm`, toys T7a–e, g, h, i, T7p, T7q;
  data-schema (`builds.csv`, `capacity_by_year.csv`, `existing_by_year.csv`, `pv_cost_by_year.csv`, `elcc.csv`,
  `ra_requirement.csv`, `capacity_price.csv`, `capacity_mix.csv`); benchmarks Q20; DECISIONS entry.
- **G7-3** Verifier [Sonnet]: `my.*` tests from F-0.8 (toys, identity, checks a–f, mutations); strict xfail until code exists.
- **G7-4** Builder [Sonnet]: `my.*` in `src/capex/` (`econ.pv_factor`, vintaged LP, outputs, checks); fast tier green.
- **G7-5** Verifier [Sonnet]: `ra.prm` tests (T7p, T7q, inert, M11/M12, precheck).
- **G7-6** Builder [Sonnet]: `ra.prm` in `src/capex/`, `capacity_price.csv`, dashboard highlight for κ.
- **G7-7** Data lead [Sonnet]: `rts_gmlc_x_my` (+ `_prm`, collapse variant), ELCC/IRM provenance, `pjm_scale_synth` generator.
- **G7-8** Verifier [Sonnet], Actions: C7-1 judged runs + ρ sensitivity + D7-7; evidence A–C.
- **G7-9** Verifier [Sonnet], Actions: D7-2 Q20, D7-3 robustness.
- **G7-10** Builder [Sonnet], Actions: D7-4 `_lcstor` X0, D7-5 `_hgas` timing, C7-2 stress study, D7-6; performance ledger.
- **G7-11** Formulation lead [Opus]: spec trace `reports/gate-7-spec-trace.md` (A1–A10 for both blocks).
- **G7-12** PM + markets reviewer [Opus]: `reports/gate-7-review.md`, decision list §9 → AWAITING_OWNER_REVIEW.

## 9. Review and sign-off — decision list
(1) T7a identity and A10 for both switches? (2) toys T7a–e, g, h, i, T7p, T7q exact? (3) `rts_gmlc_x_my` (+ `_prm`) health,
per-vintage PV zero profit, UNEXPLAINED = 0 every year, collapse check? (4) stress case within budget? (5) D7-1..D7-7 met; lift
scarcity-revenue / storage-value restrictions (DECISIONS 101(3)) where D7-2/D7-4 pass? (6) ledger rows; `my.mode` and `ra.prm`
default off or on? (7) F-0.8 + DECISIONS accepted? (8) merge `gate-7` to `main`, mark DONE?

## 10. Owner questions (for approval of this draft; yes/no, recommendation in brackets)
1. Scope = `my.*` (perfect foresight, shared periods, truncate) + `ra.prm` + RTS multi-year + PJM-scale stress + carries D7-1..D7-7; Gate 8 keeps foresight modes, per-year periods, GenX multi-stage [yes].
2. D7-1 presolve-on default is the **first** item, and its golden refresh counts as the gate-boundary refresh (DECISIONS 63(13)), done once from gate-6 code + that change only [yes — every later identity test then compares against the new default].
3. F7-0-1: keep base-year-undiscounted $\text{DF}(\tau)=(1+\rho)^{-(\tau-y_1)}$ and restate T7e as $(1+\rho)\,I\,\text{DF}(v)$ [yes — same builds either way; keeps T7a bit-identical].
4. Add toys T7i (separable years) and T7q (multi-year PRM), and the RTS year-collapse check [yes — cheap, catch vintage/ω bookkeeping errors].
5. `ra.prm` starts only after the `my.*` toys pass; both default **off** this gate, defaults decided at review [yes].
6. `rts_gmlc_x_my`: 2025/30/35 + tail 2040, load +1.5 %/yr, ATB Moderate trajectories, flat real fuel, no age retirement (F7-0-2), all `assumed` and flagged [yes].
7. Q20 scarcity rent of the peaker over FY within ±15 % of $C^{fix}_{pk}$ as the F6-R-1 metric; top-5% W1 reported [yes — 15% chosen because rent is steep near VOLL; Q3's 10% MW band can move rent more].
8. F6-R-2 robustness on `_x` and `_green_cp`: load ×1.05 with tapered peak stretch, and an alternate year by within-month week resampling (RTS-GMLC has one year) [yes].
9. `_lcstor` X0 route: presolve on → IPM → reduced-zone `_lcstor_1z` if the 6 h job still times out [yes].
10. Memory target 5.0 GiB per job (warn 4.0) [yes].
11. Stress case budget: $N_y=4$ ≤ 30 min on the Actions runner, nnz growth exponent 0.95–1.10 [yes].
12. RTS multi-year solve budget ≤ 60 min on Actions (run as `slow`/Actions only, never in a session) [yes].
13. Work order §8 (G7-1 … G7-12) [yes].
14. F7-0-3: capacity-by-year column + accounting row `cap_acc[r,y]` under `multi` (not an inline expression), so LP size stays linear in N [yes].
