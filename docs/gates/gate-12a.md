# Gate 12a — Must-run min-gen proxy (linear output floors): exit criteria

Status: **APPROVED by owner 2026-11-30 (DECISIONS 74(2)): yes on §12 questions 1–12, no on 13.** Previously DRAFT; Drafted on `prep` as P14 (formulation lead, 2026-11-29, scheduled run) per DECISIONS 62(2).
Criteria are proposed ([P]) until the owner answers §12; they freeze at approval (docs/gates/README.md). Spec text in §2–§3
is the input to the G12a-1 W-spec item, which copies it into formulation.md under the formulation version current at that
time (written F-0.x below; verify at G12a-1). All numbers carry a repo source; "P14 sizing" = a scratch run of the
independent harness `tests/rts_compare.py` with the floors of §2 added (2026-11-29, not committed; the verifier reproduces
it in G12a-3/G12a-5 before any target is judged).

## 1. Scope and why
**Why.** On RTS-GMLC R4-C (copper plate, window p063–p067, 336 compared hours, vs PLEXOS DA noTX) the Gate 4 LP fails
C1 (7.14%) and G1 (coal +8.37 pp, gas CC −10.29 pp) (`reports/gate-4-evidence.md` §3–§4). U0 attributes it to PLEXOS
commitment: 171,190 MWh of gas-CC energy (38.8%) and 85,856 MWh of coal (15.0%) run at Pmin above the bus price (evidence
§5). G4-9 fixed the PLEXOS commitment in the scipy harness and the gaps closed to **C1 0.70%, coal +1.25 pp, gas CC
−1.24 pp** (evidence §15; `tests/test_g4_fixed_commitment.py`). DECISIONS 62: that gap would dominate the first PJM
backcast (Gate 14), so a must-run proxy is built as its own gated feature, simplest form first (DECISIONS 26).

**What the sizing taught (P14 sizing, R4-C, scipy harness).** A pure Pmin floor on every nuclear, coal and gas-CC unit
($g\ge f\,A\,K$, the GenX no-commit `Min_Power` form; GenX documentation, thermal without UC, verify) **overshoots**:
C1 −9.41%, gas CC +8.83 pp, coal −4.75 pp, 134 zero-price hours. Floors on nuclear and coal alone change nothing (C1 7.01%;
both already run above Pmin in the LP). The whole effect is gas CC commitment, and PLEXOS commits only 59.2% of gas-CC
capacity-hours in the window (coal 100%, nuclear 100%). So the rule needs a second parameter, the **must-run share**
$m$ (the fraction of available capacity that is committed). With per-class $m$ the gap closes: gas CC $m$ = 0.45 / 0.60 /
0.75 gives C1 3.05 / 0.62 / −2.52% and gas CC −3.67 / −0.72 / +2.60 pp. The result is steep in $m_{gas\_cc}$, so how $m$
is sourced (§2.4) is the main accuracy question of this gate, not the LP.

**In:** block `uc.mingen_proxy` (rows `mr_floor`, columns `mr_spill`), input table `mingen.csv`, price-setter classes
`MUST_RUN_FLOOR` and `MR_SPILL` and flag `MR_FLOOR`, health family `mingen`, outputs, audit hook, mutations, toy family
T12a, RTS-GMLC evidence vs PLEXOS and vs G4-9, complexity- and performance-ledger rows, a comparison with Gate 11 UC
(which exists by then, §7). **Out:** commitment variables, no-load and start costs, ramps, time-varying $m$ (seasonal or
diurnal), reserves provided by floored units, PJM data (Gates 13–14; this gate only fixes the sourcing rule).

## 2. The linear rule (spec form; W-spec input for formulation §7.5a)

### 2.1 Sets and parameters
| Symbol | Meaning | Unit | Source |
|---|---|---|---|
| $\mathcal R^{MR}\subseteq\mathcal R^{TH}$ | floored resources: thermal resources with a `mingen.csv` row and $m_r f_r>0$ | – | §2.3 |
| $f_r\in[0,1]$ | minimum stable output as a share of capacity (`pmin_frac`) | – | §2.4 |
| $m_r\in[0,1]$ | must-run share: fraction of available capacity held committed (`mustrun_frac`) | – | §2.4 |
| $A_{r,p,t}$, $K_r$ | availability, capacity expression $K^0_r+x_r$ (minus retirement from Gate 12) | –, MW | §1.4, §2.2 |
| $L_{r,p,t}=m_rf_rA_{r,p,t}K_r$ | floor (an expression in $x$ for candidates) | MW | – |
| $c^{sp}$ | spill cost, sub-key `uc.mingen_spill_usd_mwh` (default 0.01) | \$/MWh | §2.5 |
| $\mathcal Z^{MR}_{p,t}$ | zones (buses under `dcpf`) with $\sum_{r\in\mathcal R^{MR}_z} m_rf_rA_{r,p,t}(K^0_r+X^{max}_r)>tol_q$ | – | §2.5 |
Validation (load errors): $m_rf_r\le1$; $r\notin\mathcal R^{TH}$ with a row is a `DataError`.

### 2.2 Rows, columns, objective
**`mr_floor[r,p,t]`**, $r\in\mathcal R^{MR}$, written only where $m_rf_rA_{r,p,t}(K^0_r+X^{max}_r)>tol_q$ (so $A=0$, $m=0$ or
$f=0$ writes no row); sense $\ge$, weight divisor $W=w_p$:
$$g_{r,p,t}-m_rf_rA_{r,p,t}\,x_r\;\ge\;m_rf_rA_{r,p,t}\,K^0_r$$
(the H2 capacity expression; with Gate 12 retirement the retired MW enter with the same coefficient as $-x_r$).
**`mr_spill[z,p,t]`** $\ge0$ MW, $z\in\mathcal Z^{MR}_{p,t}$: term $-s_{z,p,t}$ in `bal[z,p,t]` (H1; under `dcpf` the bus
`bal` row), objective term $w_p\,c^{sp}\,s_{z,p,t}$ (H3; decomposition line $Z^{spill}$).
Size on R4-C: 27 floored units (1 nuclear, 16 coal, 10 gas CC; `cases/rts_gmlc_px_cp/resources.csv`) × 360 run hours =
+9,720 rows, +360 columns (one zone); full year 27 × 8,784 = 237,168 rows. Sparse: 1–2 nonzeros per row.

**Why rows, not column bounds.** For existing-only resources $L$ is a constant and a bound would do; rows keep one label
for duals across existing and candidate resources (the `gen_max` precedent, §2.2 of formulation) and let candidates and
retirements carry the floor through $K_r$. A new row family on block-0 columns is allowed under A4 (as `kvl` uses `flow`);
the block adds no coefficient to any earlier row except the H1 spill term.

### 2.3 Classes and data rule (`mingen.csv`, read and hashed only when the switch is on)
Columns: `resource_id, pmin_frac, mustrun_frac, source_id, vintage, method, basis, confidence, est_level` (provenance per
cell via `provenance_cells.csv` as for `resources.csv`). **Must-run classes by default: `nuclear`, `coal`, `gas_cc`** (tech
groups as `TECH_GROUP` in the RTS harness; PJM tech vocabulary verify at Gate 13). With the switch on, every thermal
resource of a default class must have a row (missing row or null cell = `DataError`, never a silent 0); rows for other
thermal techs (gas ST, oil ST) are allowed with their own provenance. $m_r=0$ is a valid, sourced value ("not must-run").
A separate table, not `resources.pmin_frac`: adding columns to `resources.csv` would change the provenance cells and the
assumptions book of every case and break A10 (data-schema "later columns" line moves `pmin_frac` here at G12a-1).

### 2.4 Sourcing $f$ and $m$ (data-sources.md hierarchy; every value with `source_id, vintage, method, basis, confidence`)
| Param | Level 1 (observed) | Level 2 (plant) | Level 3 (statistical) | Level 4 (literature/assumed) |
|---|---|---|---|---|
| $f$ | RTS: `x_pmin_mw / k0_mw` (published unit data; `method=derived`, `high`): coal 0.395–0.400, gas CC 0.479, nuclear 0.990. PJM: EIA-860 `Minimum Load (MW)` / summer capacity, bounds [0.05, 1.0], or CEMS 2nd–5th pct of online load (eia-mapping §4.2 levels 1/1b) | plant–prime-mover value allocated to units | peer group tech × size × vintage median of level 1 values | eia-mapping §4.2 L4 (Kumar et al. 2012 NREL/SR-5500-55433; Lew et al. 2013 NREL/TP-5500-55588; verify): coal 0.25–0.50, NGCC 0.40–0.50, nuclear 0.90–1.00 |
| $m$ | RTS: capacity-weighted PLEXOS DA commitment share of the class, **cross-fit** (§5.2; `method=derived`, `source_id=rts_gmlc`, `confidence=medium`). PJM: CEMS capacity-weighted online share (hours with gross load > 0) per unit, **calibration years only** (never the backcast or hold-out year) | plant online share | peer group median of level 1 | nuclear 1.0 (`assumed`, baseload, no cycling); coal / gas CC: **no level-4 default** — a level 1–3 value or an owner-approved `assumed` value is required |
**Accuracy flag.** $m$ is a commitment *outcome* in the source data, so using it in a backcast of the same period is
circular. The cross-fit (RTS) and the calibration-year rule (PJM, Gate 19 split per benchmarks.md) are the guard; any run
whose $m$ overlaps its scored period is labelled `in_sample` in `run.json` and its scoreboard rows are `info`, not judged.

### 2.5 Interactions
- **Availability / derates / outages:** the floor scales with $A$ (clustered reading: $A$ is the share of units online).
  For a single large unit a partial derate halves its floor; accepted (RTS thermal $A=1$, Gate 4 assumption A6; Gate 14
  outages make this live, ledger reports it).
- **Storage:** never floored; it may charge floored output (`STORAGE_CH` sets $\pi=\eta^cv$ as before). Linked storage
  (§7.2) and rows `st_link*` are untouched.
- **Rep periods (Gate 5):** `mr_floor` is an hourly row in every period incl. forced periods, $W=w_p$; under `clustered`,
  $A$ comes from the representative block; no `ts` feature change. Annual floor energy $\sum_pw_p\sum_tL_{r,p,t}$ is
  reported. Q7 rep-period fit must still hold with the proxy on (§5.3).
- **Infeasibility guard:** without spill, $\sum_rL>D$ + export + charge headroom makes `bal` infeasible. `mr_spill` dumps
  the surplus at $c^{sp}$, so $\pi=-c^{sp}$ in such hours; wind/PV curtailment (cost 0) is always used first because
  $c^{sp}>0$. A spill hour means the floors are over-specified: health warn, never silent (§4).
- **Negative and below-cost prices:** with the switch on, $\pi<MC_r$ for a running thermal unit is legal only through a
  binding floor ($\lambda>0$, flag `MR_FLOOR`); $\pi<-tol_\pi$ is legal only in an `MR_SPILL` hour. Anything else fails.
- **Gate 9 reserves, Gate 10 network, Gate 7 multi-year:** floored units provide no reserve credit (out of scope; a
  known understatement of reserve supply); floors are per bus under `dcpf`; per model year with year weights $\omega_y$.
- **Gate 11 UC:** `uc.mingen_proxy: true` together with `uc.enabled: true` is a `DataError` until §7 decides the mapping.

## 3. Switch, duals, price-setter, outputs (contract A1–A10)
**Switch (A1).** `uc.mingen_proxy`: bool, default `false` (off). Sub-key `uc.mingen_spill_usd_mwh` (float > 0, default
0.01) is valid only with the parent `true`, else `DataError`. Both keys enter `capex.data.SWITCH_KEYS` in the builder
commit; unknown keys/values stay load errors; both require case `formulation_version` ≥ F-0.x (`DataError` naming the key).
Off: `mingen.csv` not read, not hashed, noted only in `run.json`; no rows, columns or output files.

**Duals (A6).**
| Row / col | Raw sign (min) | Economic quantity | Conversion | Unit |
|---|---|---|---|---|
| `mr_floor[r,p,t]` | $\ge0$ | must-run loss per MWh at the floor ($g=L<AK$): $\lambda=MC_r-\pi$ | $\lambda=y/w_p$ | \$/MWh |
| (annual) | | must-run loss $\Lambda_r=\sum_pw_p\sum_t\lambda_{r,p,t}\,m_rf_rA_{r,p,t}$ (the make-whole a must-run MW would need) | | \$/MW-yr |
| `mr_spill` (col) | $s\ge0$ | $\pi+c^{sp}$; zero when spill $>0$ | $s/w_p$ | \$/MWh |
Stationarity: $g$: $w_pMC-y^{bal}-y^{gen}-y^{mr}=s_g$ ⇒ at the floor and below cap $\pi=MC-\lambda$. $x$:
$s_x=C^{fix}_r-R_r+\Lambda_r$. Hence §3 check 5 (zero profit) becomes $C^{fix}_r=R_r-\Lambda_r$ for interior candidates
and check 6 (revenue identity) becomes $\sum_pw_p\sum_t(\pi-MC)g=R_rK_r-\Lambda_rK_r$ for floored resources. New RHS terms
for strong duality: $m_rf_rA K^0_r$ on `mr_floor`.

**Price-setter (A8).** Amendment to §4 (applies whenever the switch is on; identical when off): "interior" for
`MARGINAL_UNIT`/`TIE_AT_BOUND` uses the lower bound $L_{r,p,t}$ instead of 0 ($L+tol_q<g<AK-tol_q$); otherwise a floored
unit at its floor would match `MARGINAL_UNIT` and fail the price check. New classes, in evaluation order:
| Class | Position | Condition | Price check | Setter, cost, residual |
|---|---|---|---|---|
| `MR_SPILL` | after `VOLL`, before `MARGINAL_UNIT` | $s_{z',p,t}>tol_q$ in the island | $\lvert\pi+c^{sp}\rvert\le tol_\pi$ | `spill:<zone>`; cost $-c^{sp}$; residual ≈ 0 |
| `MUST_RUN_FLOOR` | after `TIE_AT_BOUND`, before the later classes and `CAPACITY_RENT` | no earlier class; ≥ 1 `mr_floor` row in the island with $\lambda>tol_\pi$ | $\max(-c^{sp}, \max MC_{\text{at cap}})-tol_\pi\le\pi\le\min(\text{VOLL},\min MC_{\text{with room}})+tol_\pi$ (room = above own lower bound); sub-tag `DEGENERATE` with `price_lo/hi` | floored unit(s) at floor with the smallest $\lambda$ (ties split); cost $MC$; residual $=-\lambda\le0$ |
Flag `MR_FLOOR` on every zone-hour whose island has a binding floor ($\lambda>tol_\pi$), whatever the primary class (e.g.
wind `MARGINAL_UNIT` at $\pi=0$ while CC sits at its floor). Summary adds the weighted share of `MR_FLOOR` hours and of
**below-cost hours** (some running thermal unit with $MC>\pi+tol_\pi$). `UNEXPLAINED` must stay 0.

**Outputs (A9; only when on):** `mingen_floor.csv` (`resource_id, period_id, t, floor_mw, g_mw, binding, lambda_usd_mwh`;
sorted by resources.csv row order, period, t), `mingen_summary.csv` (per resource: weighted floor MWh, weighted binding
hours, $\Lambda_r$ \$/MW-yr, `in_sample`), `mingen_spill.csv` (`zone, period_id, t, spill_mw`, rows with spill > 0 only).
Audit hook: next free §8 number (14 if Gates 6–12 add none; verify). Mutations: next free ids, proposed **M18–M20** (§4).

## 4. Health checks and known-answer tests
All earlier checks keep their thresholds; `audit_profile: standard` on RTS cases, `exact` on toys.
| Check | Rule (warn / fail) |
|---|---|
| `mingen.floor_recompute` (A7) | from case data ($m,f,A,K^0$, built $x$) and the unscaled primal: $\max(L-g)^+$ ≤ §6.2 pair (exact: 1e-6 MW); row set = $\{RHS>tol_q\}$ exactly |
| `mingen.floor_duals` | $\lambda\ge-tol$; $\lvert\lambda(g-L)\rvert\le tol$ (CS); floored unit at floor, below cap: $\lvert\pi-(MC-\lambda)\rvert\le tol_\pi$ |
| `mingen.spill` | warn if $\sum w_p s>0$ (each spill hour explained in the evidence); fail if > 0.1% of weighted load [P] |
| `mingen.negative_price` | fail if any $\pi<-tol_\pi$ outside `MR_SPILL`; fail if any below-cost hour lacks `MR_FLOOR` |
| zero profit / revenue identity | with $\Lambda_r$ (§3); decomposition sums with $Z^{spill}$ (1e-9 rel) |
| price-setter | UNEXPLAINED = 0; classes and flag as §3 |
| must-run watch (§7.1.10) | reported on and off; the "share below Pmin" for floored units is bounded by $1-m_r$ by construction (sanity check) |

**Toys T12a** (verifier, from this spec; expected values derived by hand and by an independent `scipy.optimize.linprog`
route, never `capex` builders). One zone, one period, hours as listed, any weight $w$ (results scale by $w$), VOLL 10,000,
no storage unless stated, `exact` profile. Coal: $K=150$, MC 20, $f=0.4$. Gas CC: $K=100$, MC 30, $f=0.5$. Wind: avail. 30
MW, MC 0. $Z$ per unit weight; tolerance $Z$ rel 1e-9, MW 1e-6, \$/MWh $tol_\pi$.
| Case | Data | Must reproduce |
|---|---|---|
| T12a-a floors bind, VRE sets $\pi=0$ | $D=120$; $m_{coal}=1$, $m_{CC}=1$ (floors 60, 50) | coal 60, CC 50, wind 10 (curtail 20); $\pi=0$ `MARGINAL_UNIT` wind + `MR_FLOOR`; $\lambda_{coal}=20$, $\lambda_{CC}=30$; $Z=2{,}700$ (off: wind 30, coal 90, $\pi=20$, $Z=1{,}800$) |
| T12a-b partial share, below-cost CC | $D=130$; $m_{coal}=1$, $m_{CC}=0.6$ (floors 60, 30) | wind 30, CC 30, coal 70; $\pi=20$ coal `MARGINAL_UNIT` (setter coal only); $\lambda_{CC}=10$; CC net revenue $=-300=-\Lambda K$; $Z=2{,}300$ (off 2,000) |
| T12a-c inert | $D=130$; $m_{coal}=1$ (floor 60), $m_{CC}=0$ (no row) | wind 30, coal 100 interior, $\pi=20$; floor slack, $\lambda=0$; $Z=2{,}000$ = off within 1e-9, $\pi$ equal (A10 optional inert test) |
| T12a-d spill | $D=50$, coal only, $m=1$ (floor 60), no wind | coal 60, spill 10, $\pi=-0.01$ `MR_SPILL`; `mingen.spill` warn; $Z=1{,}200.1$ |
| T12a-e derate | T12a-b with coal $A=0.5$ | coal floor 30, cap 75; wind 30, CC 30, coal 70; $\pi=20$; `floor_recompute` uses $A$ (catches M18) |
| T12a-f zero floor | T12a-b with all $m=0$ | no `mr_floor` rows, no `mr_spill` columns; LP and canonical outputs byte-identical to the switch-off run (masked fields only) |
| T12a-g candidate | T12a-b plus a candidate CC ($C^{fix}$ chosen so the build is interior; verifier picks the value from the independent LP) | $C^{fix}=R-\Lambda$ within 1e-6 rel; revenue identity with $\Lambda$ |
| T12a-h storage | T12a-a plus storage $P=E=10$, $\eta=1$, two hours ($D$ 120, 200) | values from the independent LP; storage charges floored surplus in hour 1; `STORAGE_CH` or `MARGINAL_UNIT` consistent with §3 |
**Mutations** (verifier; at least one check must fail): M18 floor RHS built without $A$ (T12a-e, `floor_recompute`);
M19 sign of the `mr_floor` dual flipped at the adapter output (`dual_sign`, `floor_duals`); M20 price-setter interior test
with lower bound 0 instead of $L$ (T12a-b: CC enters `setter_ids` or the hour turns `UNEXPLAINED`).

## 5. RTS-GMLC evidence and targets
### 5.1 Runs
| Id | Case | Config | Role |
|---|---|---|---|
| R12-C | `rts_gmlc_px_cp`, window p063–p067 (as R4-C) | proxy on, $m$ cross-fit (§5.2) | **judged** vs PLEXOS noTX and vs G4-9 |
| R12-C0 | same | proxy on, $m$ = full-window share (in-sample oracle) | reported (upper bound of what $m$ can do) |
| R12-C1 | same | proxy on, $m=1$ all classes (GenX form) | reported (why $m$ exists) |
| R12-Z, R12-N | R4-Z, R4-N cases | proxy on, cross-fit $m$ | reported (network does not change the result, as Gate 4) |
| R12-U | R4-C | `uc.enabled` (Gate 11) on, proxy off | reported: proxy vs linear UC (§7) |
| R12-F | `rts_gmlc_px` full year | proxy on, $m$ from the window (both folds averaged) | report-only: price-setter shares, must-run watch, runtime |
| R12-X | `rts_gmlc_x` at the Gate 5 $n^*$ | proxy on vs off | reported: Δ builds, Δ PDC vs X0-on (client-answer row) |

### 5.2 Cross-fit rule for $m$ on RTS (the judged route)
R4-C has no storage and no inter-hour coupling (`rts_gmlc_px_cp` fleet: no ST resources), so hours are independent and a
two-fold split is exact. Fold 1 = compared hours 1–168, fold 2 = 169–336. $m^{(k)}_c$ = capacity-weighted PLEXOS
commitment share of class $c$ in fold $k$ (P14 sizing: gas CC 0.560 / 0.624, coal 1.000 / 1.000; nuclear 1.0). Run A uses
$m^{(1)}$ and is scored on fold-2 hours; run B uses $m^{(2)}$ and is scored on fold-1 hours; C1 and G1 are computed on the
union (sums of costs and energies). Per class, not per unit: per-unit shares would nearly replay $u^{PX}$ (overfit).

### 5.3 Criteria ([P]; computed by the verifier from run outputs and reference tables)
| Id | Metric | Free LP (R4-C) | G4-9 (commitment fixed) | Target R12-C | Gap closed |
|---|---|---|---|---|---|
| C1′ | $\lvert C1\rvert$ (signed C1 reported; floors can push $Z$ above $C^{PX}_{our}$) | 7.14% | 0.70% | **≤ 2.0%** | ≥ 72% |
| G1-coal | $\lvert$coal share − PLEXOS$\rvert$ | 8.37 pp | 1.25 pp | **≤ 2.0 pp** | ≥ 76% |
| G1-cc | $\lvert$gas CC share − PLEXOS$\rvert$ | 10.29 pp | 1.24 pp | **≤ 2.0 pp** | ≥ 81% |
| G1-other | every other tech | ≤ 1.33 pp | ≤ 0.32 pp | ≤ 3.0 pp (nuclear 0.5), as gate-4 G1 | – |
| G2 | unserved MWh | 0 | 0 | 0 | – |
| P0 | $\lvert$mean $\pi$ − 21.90$\rvert$ (PLEXOS mean) | 3.69 | 0.00 | ≤ 3.69 (not worse than free LP) | – |
| P2 | hours with $\pi\le0.01$ | 0 | – | reported vs PLEXOS ≈ 51 (gate-4 review §3) | – |
| F0′ | share of PLEXOS unit-hours below our floor | – | – | reported (diagnoses $m$) | – |
| C0 | $Z\le C^{PX}_{our}$ | pass | pass | **not applied** (floors are not implied by PLEXOS dispatch) | – |
| Q7 | C(n*) vs R0, both proxy on, trimmed $W_1^{[0,0.95]}$ | ≤ 0.05 (gate-5 §4) | – | ≤ 0.05 | – |
The 2.0% / 2.0 pp targets are the Gate 11 carry targets of DECISIONS 61(1), so the proxy is held to what UC must meet;
they sit within +1.3 pp (C1) and +0.75 pp (G1) of G4-9. P14 sizing puts the in-sample oracle at C1 0.77%, coal +0.80,
gas CC −0.88 pp, mean $\pi$ 19.52 (60 zero-price hours); the cross-fit result is expected between the $m$=0.56 and
$m$=0.62 points of the sweep (verify; not yet run). If R12-C fails, no threshold moves: the gate reports the miss and the
owner decides (§11 item 3). **Price-bias flag:** every proxy variant lowers the mean price below PLEXOS (19.4–19.5 vs 21.90
at $m\approx0.6$) because the LP has no no-load cost to lift prices; the PDC lower tail will be biased low at Gate 14.

### 5.4 Scoreboard no-regression
Switch off: every Gate 5+ scoreboard row (R0, C(n*), X0, X(n*)) and the G4-10 regression pin unchanged (A10). Switch on:
new rows with `features_on` containing `uc.mingen_proxy`, `status=baseline` (RTS) and `in_sample` per §2.4; ε rule of
benchmarks.md applies to later gates.

## 6. Ablation identity, complexity and performance ledgers
- **A10 off-identity:** switch off ⇒ canonical outputs byte-identical to the stored goldens of the previous gate boundary
  (T1–T4, `pjm5`, Gate 4 R4 results and pin, Gate 5 T5/T6 and RTS goldens, and every golden Gates 6–12 add), masked
  fields per §8.10a.
- **On with zero floors:** T12a-f and R4-C with all $m=0$ ⇒ no rows or columns, LP identical, canonical outputs identical
  apart from config/fingerprint fields and the three empty proxy files. **Inert:** T12a-c (floors slack) ⇒ $Z$ within 1e-9
  rel, prices within $tol_\pi$.
- **Complexity-ledger row** `uc.mingen_proxy` (R4-C, R4-F-size, `rts_gmlc_x`): Δ C1/G1/P0/P2 vs off and vs R12-U; Δ rows /
  cols / nnz (R4-C +9,720 / +360 / ≈ +10,080, verify); Δ solve time and memory; Δ client answers (off-peak and zero-price
  hours, nuclear/coal net revenue $\Lambda$, storage spread value, CC/battery builds in R12-X). Proposed verdict: **keep,
  default off**, on for Gate 14 backcast runs if §5.3 passes (owner question 11).
- **Performance ledger:** rows for R12-C, R12-F, R12-X; growth vs off > 2× needs a reason (not expected: +9,720 rows vs R4-Z's
  56,160 rows, `reports/gate-4-evidence.md` §11).

## 7. How Gate 11 UC relates to it, and retirement of the proxy
- **Order conflict (owner question 9).** In the gate table Gate 11 (linear UC) precedes 12a, so UC exists when 12a is built,
  yet the row says "superseded by Gate 11 UC when that lands". Read here as: UC stays default off until Gate 19 (DECISIONS
  46), so 12a is the cheap, default-candidate stand-in for Gates 14–18; "supersede" happens when `uc.enabled` becomes the
  backcast default. R12-U gives the direct comparison. Note: a continuous-commitment relaxation tends to commit just
  enough capacity to serve load ($n\approx g/\bar P$), so Pmin rarely binds unless min-up/down or no-load drive it
  (formulation §7.5 ⚠; Palmintier & Webster 2014, verify); R12-U may not close the gap on its own.
- **Mapping when UC is on.** $f_r=P^{min}_r/\bar P_r$ (same `pmin_frac`, one source, §2.3); $m_r$ becomes a commitment
  floor $n_{r,p,t}\ge m_rA_{r,p,t}K_r/\bar P_r$ (row `uc_nmin`), and the output floor follows from `uc_gmin`
  ($P^{min}n\le g$), equal to $L$. So the proxy is the UC block with $n$ fixed at its floor and no NL/SC cost. At the switch
  to UC default: `mr_floor` retired; `uc.mingen_proxy` kept as an ablation/fallback value for cases without unit sizes or
  commitment data (ledger decides); `mingen.csv` stays the Pmin and must-run source.

## 8. Spec conflicts found while drafting (resolved at G12a-1 unless the owner says otherwise)
1. Gate order 11 → 12 → 12a vs "superseded by Gate 11" (§7; question 9).
2. Formulation §4 `MARGINAL_UNIT` interior test uses lower bound 0; with floors it must use $L$ (§3 amendment).
3. `docs/drafts/eia-mapping.md` §4.2 note "Needed from G9 only (UC); at G1–G8 the column stays null" uses pre-DECISIONS-43
   numbers (old G9 = Gate 11) and is now needed at 12a; data-schema lists `pmin_frac` under resources "later columns" —
   moves to `mingen.csv` (question 8).
4. Gate 4 criterion C0 ($Z\le C^{PX}_{our}$) is not valid with floors (PLEXOS decommits below $m$); not applied (§5.3).
5. Mutation ids: M11/M12 reserved for `ra.prm` (formulation §7.4a.10); M13–M17 used at Gates 4–5; M18–M20 proposed, to be
   checked against Gates 6–12. Hook number likewise.
6. DECISIONS 61(1) "no min-gen proxy" is revised by DECISIONS 62(2) for later gates only — consistent, no change.

## 9. Evidence file `reports/gate-12a-evidence.md`
T12a expected vs obtained with margins; M18–M20 caught; §5.3 table for R12-C with fold detail (m values, per-fold C1/G1),
R12-C0/C1/Z/N/U/F/X tables; price-setter shares incl. `MR_FLOOR`, below-cost and `MR_SPILL` hours vs the Gate 4 R4-C
shares (coal 27.2% / gas 72.8%) and PLEXOS-inferred (coal 58.9%); must-run watch on/off; spill hours explained; `mingen.csv`
provenance table; ledger rows; fingerprints; runtimes; CI and Actions links.

## 10. Proposed work items (PM writes them into PLAN.md on `gate-12a`; builder ≠ verifier; one item per session)
- **G12a-1** Formulation lead [Opus], W-spec: §2–§3 into formulation.md (§7.5a, §3 dual rows, §4 amendment and classes,
  §8 hook, checks 5–6 with $\Lambda$), data-schema (`mingen.csv`, outputs, `pmin_frac` move), eia-mapping §4.2 note,
  benchmarks ladder row; version F-0.x; one DECISIONS entry; fix final mutation/hook numbers (§8 items 2, 3, 5).
- **G12a-2** Data lead [Sonnet]: `scripts/make_mingen.py` → `mingen.csv` for `rts_gmlc_px_cp`, `rts_gmlc_px`, `rts_gmlc`,
  `rts_gmlc_x` (fold-1, fold-2, full-window variants; $f$ from `x_pmin_mw`, $m$ from PLEXOS commitment) with provenance;
  T12a toy cases. No `src/capex/` change.
- **G12a-3** Verifier [Sonnet]: T12a tests, M18–M20, A10/zero-floor/inert tests, §5.3 harness in the independent scipy
  route (extends `tests/rts_compare.py`; reproduces the P14 sizing first), all strict xfail before the code exists.
- **G12a-4** Builder [Sonnet]: the block (rows, spill, duals, price-setter classes and flag, health family, outputs, hook,
  switch keys). No judging tests.
- **G12a-5** Verifier [Sonnet]: runs §5.1 (R12-F/X on Actions dispatch), evidence file, ledger rows.
- **G12a-6** Formulation lead [Opus]: spec trace `reports/gate-12a-spec-trace.md` incl. A1–A10 for the block.
- **G12a-7** PM + markets reviewer [Opus]: `reports/gate-12a-review.md`, price-bias and $m$-sourcing judgement, decision list.

## 11. Review and sign-off — decision list (format as gate-1.md §6)
(1) T12a pass, M18–M20 caught? (2) health all pass, UNEXPLAINED = 0, spill hours explained? (3) R12-C meets §5.3
(|C1| ≤ 2.0%, coal and gas CC ≤ 2.0 pp, P0 guard)? (4) off-identity, zero-floor identity and inert tests pass?
(5) ledger verdict (keep, default off; on for Gate 14 backcasts) accepted? (6) $m$ sourcing rule for PJM (§2.4) accepted
for Gate 13? (7) spec version and DECISIONS entry accepted? (8) merge `gate-12a` to `main`, mark DONE (live owner session)?

## 12. Owner questions (for approval of this draft; yes/no, recommendation in brackets)
1. Rule $g\ge m\,f\,A\,K$ with two parameters (Pmin share $f$, must-run share $m$) instead of a pure Pmin floor, which
   overshoots on R4-C (C1 −9.41%, gas CC +8.83 pp, P14 sizing) [yes].
2. Default must-run classes nuclear, coal, gas CC; other thermal techs only via explicit, sourced `mingen.csv` rows [yes].
3. RTS $m$ = per-class PLEXOS commitment share, judged by the two-fold cross-fit (§5.2); the in-sample oracle only reported [yes].
4. PJM $m$ = CEMS capacity-weighted online share from calibration years only; runs with overlapping $m$ labelled
   `in_sample` and not judged; no literature default for coal/gas CC [yes].
5. Targets on R12-C: |C1| ≤ 2.0%, coal and gas CC ≤ 2.0 pp (the DECISIONS 61 Gate 11 targets), other techs as gate-4 G1,
   mean-price guard P0 ≤ 3.69 $/MWh; C0 not applied [yes].
6. Floors apply to $K_r$ including candidates and (Gate 12) retirements, so new must-run capacity carries its floor [yes].
7. Over-floor guard = zonal spill at $c^{sp}$ = 0.01 \$/MWh (labelled `MR_SPILL`, health warn); no other negative prices [yes].
8. Separate table `mingen.csv` (read/hashed only when on) instead of `resources.pmin_frac`; Gate 11 reads Pmin from it [yes].
9. Gate 11 precedes 12a in the table; still build 12a (UC default off until ≥ Gate 19; linear UC may not close the gap),
   compare with UC in R12-U, and "supersede" = when UC becomes the backcast default [yes].
10. `uc.mingen_proxy` and `uc.enabled` both on is a `DataError` until the §7 mapping (`uc_nmin`) is built [yes].
11. If §5.3 passes, Gate 14 backcasts run with the proxy on as the primary run and off as the ablation [yes].
12. No seasonal/diurnal $m$ at this gate; the ledger reports the summer-window limitation and Gate 14 revisits it [yes].
13. Gate 12a may be scheduled out of numeric order (any time after Gate 5, before Gate 14) if the PM finds it useful; its
    criteria do not depend on Gates 6–12 except the R12-U comparison, dropped if Gate 11 is not done [no — keep order;
    simpler PLAN, and R12-U needs Gate 11].
