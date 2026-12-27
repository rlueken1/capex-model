# Formulation spec — capex-model

Version: **F-0.10** (Gate 9, G9-3, 2026-12-25, DECISIONS 146, 148, 149; the code constant stays `F-0.9` until the build item G9-5; F-0.9 was Gate 8, G8-2, 2026-12-24, DECISIONS 121–122; F-0.8 was G7-2, 2026-12-24, DECISIONS 104; F-0.7 was G6-1, 2026-12-12, DECISIONS 95; F-0.6 was G5b-1, 2026-12-01, DECISIONS 81; F-0.5 was G5-1, DECISIONS 64; F-0.4 was G4-1, DECISIONS
56–57; F-0.3 was G3-1, DECISIONS 48; F-0.2 was the Gate 0 patch W3, 2026-11-22; F-0.1 was W1).
Status: F-0.5 + amendment 1 accepted at the Gate 5 sign-off (DECISIONS 80); the F-0.6 additions are judged at the Gate 5b
review (criteria `docs/gates/gate-5b.md`, approved DECISIONS 79).
F-0.10 changes (gate-9.md §2–§4, approved DECISIONS 148; findings F9-0-1..7 and F9-3-1..10): one new block, default off, no integer variable.
**§7.3 `reserves.*`**: upward reserve products sharing headroom with energy, cumulative ramp and storage-energy rows, a stepped demand curve (ORDC) with an
unbounded deepest step, sub-switch `reserves.online_proxy`; §4 class `RESERVE_ORDC` and a reserve price-setter report; mutations M36–M42; toys T9a–j. Also §4.1 price ranges (M8-7).
An F-0.10 case with `reserves.enabled` off or absent has the LP and every canonical output of the same case declared F-0.9, except the `price_lo`/`price_hi` cells of
`TIE_AT_BOUND` hours in `price_setter` (F-0.10 amendment 1, §4) and, where the case holds identical resources in one zone, the pooled resources of amendment 2 (§7.3.16 A;
with `pool.identical: off`, or with no two identical resources, nothing else differs); an F-0.9 case stays F-0.9 (A10).
**F-0.10 amendment 2** (G9-8a, 2026-12-26, DECISIONS 157, 160; runtime measures, version string stays `F-0.10`): **§7.3.16** — (A) `pool.identical` (default **on** in F-0.10
cases; the key does not exist below F-0.10): identical resources of one zone become one LP resource, exact; (B) `reserves.tiebreak_eps` (default 0.01 \$/MW per h, graded by
provider; 0 = F-0.10 as built): a tie-break cost on awards, reported apart from every judged cost ($Z^{net}$), reserve class `TIEBREAK`, priced-hour threshold $\theta_\lambda$;
(C) `reserves.ramp_form` (default `bound`): a `res_ramp` limit with one award column and no build column is a column bound, its dual read from the reduced cost;
toys T9k–T9n, mutations M43–M46, health `pool.identity`, `reserves.tiebreak`. Judged Gate 9 runs are spin only (gate-9.md amendment 2).
F-0.10 amendment 1 (G9-2-fix1, 2026-12-25, finding F9-2-1, DECISIONS 154): audit only, LP unchanged — §4 "`TIE_AT_BOUND` interval" (a tie hour reports
its price interval); §4.1 says where the three means are printed.
F-0.9 changes (gate-8.md §2–§4, approved DECISIONS 122; spec findings F8-0-1..F8-0-5 resolved here): **three blocks inside `my.*`,
all default off; no integer or binary variable in any window (DECISIONS 77).** (1) §7.0.11 **foresight** `my.foresight` ∈
{`perfect`, `myopic`, `rolling`} with `my.foresight_window` and `my.regret`: a loop of Gate 7 LPs over year windows, truncated at the
window end, earlier vintages as fixed cost-0 build columns (F8-0-1), chain total vs evaluation LP and regret (F8-0-2), health
`my.chain`, `my.regret_sign`, `my.fingerprint`, `my.window_feasible`, outputs `foresight_chain.csv`, `regret.csv`, `stranded.csv`,
mutations M30–M32. (2) §7.0.12 **per-year periods** `my.ts = per_year` and the optional table `load_hourly_by_year.csv` (F8-0-4):
the `ts` transform once per model year on the year's load and exogenous fleet, `periods_by_year.csv`, health `my.ts_year`,
mutations M33–M34. (3) §7.0.5 **`perpetuity` made consistent** (F8-0-5): a vintage alive at the start of $y_N$ pays its annuity for
ever; mutation M35. (4) §0 contract rows, §8 hook 18, §10 toys T7f, T8b–T8g; data-schema §3.8, §5, §6 rule 14; benchmarks row G8.
(5) Renumbering: F-0.8 amendments 1 and 2 moved from §7.0.11/§7.0.12 to **§7.0.13/§7.0.14** (text unchanged) so that the new blocks
carry the section numbers gate-8.md names. (6) Versioning: every new key, value and table requires case `formulation_version:
F-0.9`; F-0.9 is a superset of F-0.8. An F-0.8 case is untouched (LP and canonical outputs byte-identical, incl. `perpetuity`, which
keeps its F-0.8 coefficients there); an F-0.9 case with `my.foresight = perfect`, `my.ts = shared`, `my.eoh = truncate` and no
`load_hourly_by_year` table has the LP and every canonical output of the same case declared F-0.8 (A10).
F-0.9 amendment 3 (G9-F10, G9-F11, DECISIONS 145; outputs and audit only): **§7.0.17** — `unrecovered.csv` (was `stranded.csv`) with its
summary table, `ts_fit_by_year.csv` and health row `ts.fit_year`.
F-0.9 amendment 2 (G8-11-fix1, DECISIONS 138–139; outputs, audit and wording only): **§7.0.16** — stop threshold, chain top-level
files, `my.regret_runs`, storage stranded value, worst-row ranking, undiscounted columns under `perpetuity`, `load.csv` validation.
F-0.9 amendment 1 (G8-2a, DECISIONS 129–131; wording only, LP, schema string and version unchanged): **§7.0.15** — the open points of
the G8-3 tests (F8-3-1..10), the G8-4 build (F8-4-1..12) and the G8-5 tests (F8-5-1..7): which fixed columns exist (ragged build
block), window audit of fixed columns, chain tables by decision-window rows, fingerprint encoding, `skipped` rows under
`my.regret: off`, a stopped chain returns with a health fail, M33 judged on the periods, hourly outputs keep `period` and a trailing
`year`, bit-exactness of the hourly-table path. Builder findings F8-2a-1..3 listed there.
F-0.8 amendment 4 (G7-8f, DECISIONS 113; audit only, LP, schema and version unchanged): §7.4a.7 binding set $\mathcal K_i$ uses
$\lvert\mu_l\rvert>\varepsilon_\mu=10^{-7}$ instead of $tol_\pi$.
F-0.8 amendment 5 (G7-11, DECISIONS 117; wording only): §7.9.7 — storage ELCC class is upstream data; candidate-$K^0$ double credit
under `multi` confirmed (fix item G7-11-fix1).
F-0.8 changes (DECISIONS 104; gate-7.md §2–§3, approved DECISIONS 102): **two feature blocks, both default off.**
(1) §7.0 **multi-year expansion** `my.*` (perfect foresight, shared periods, truncated tail): model years with discounted year
multipliers $\omega_k$ (`capex.econ.pv_factor`, base year undiscounted, F7-0-1), build columns per vintage, survival by technical life,
capacity-by-year columns with accounting rows `cap_acc[r,y]` when $N\ge2$ (F7-0-3), per-year rows and duals, PV zero profit per
vintage, health family `my` (a)–(f) + `my.omega_ratio`, mutations M25–M27. (2) §7.9 **planning reserve margin** `ra.prm`
(architecture-spec §B as approved): one hard row `prm[y]` per year, ELCC class × ICAP, `prm.precheck`, annual capacity price-setter
`capacity_price.csv`, mutations M28–M29. (3) §0 contract rows, §8 hooks 16–17, §10 toys T7a–e, g, h, i, T7p, T7q; data-schema §3.7
and §5; benchmarks Q20 (D7-2). (4) Spec findings resolved here (DECISIONS 104): F7-2-1 the architecture-spec mutation names M11/M12
were already taken (§7.2, §7.1) → M28/M29; F7-2-2 `cap_acc` columns only for $N\ge2$, so `multi` with $N=1$ is the Gate 6 matrix;
F7-2-3 T7h realised with the wind fleet by year (shared periods carry no per-year availability); F7-2-4 FOM by vintage, constant over
life; an override is the whole annual fixed cost; F7-2-5 one load factor per zone-year (energy and peak alike); F7-2-6 `K` columns
free so the `cap_acc` dual equals the PV rent exactly. (5) Versioning: `my.*` and `ra.prm` require case `formulation_version:
F-0.8`; F-0.8 is a superset of F-0.7, and with `my.mode = single` and `ra.prm` off an F-0.8 case is A10-identical to F-0.7.
F-0.7 changes (DECISIONS 95; gate-6.md §2–§3, approved DECISIONS 94): **one data-transform block, the LP form is unchanged**
(no new variable, row, bound or objective term; builds stay continuous, DECISIONS 77). (1) §7.1.3a **peak-shoulder periods**
`ts.shoulder` (A1): the $H$ highest system net-load hours are covered greedily by up to $k$ extra forced blocks ($w=1$,
`forced_reason = shoulder`), counted inside `ts.n_periods`; switch `ts.shoulder.k` default 0 = off; A2 (tail weight fit) is
sketched as contingent, not part of F-0.7. (2) §7.1.8 fit metric `nl_tail_err_h`; §7.1.9 `periods_meta.json` shoulder entry
(both only with $k>0$). (3) §8 hook 13: health check `ts.shoulder`, mutation hooks M23–M24. (4) §10 toy T6s. (5) §0 contract
row for the block. (6) Versioning (§7.1.11): `ts.shoulder.*` keys require case `formulation_version: F-0.7`; F-0.7 is a superset
of F-0.6, and an F-0.7 case with $k=0$ has the LP and every canonical output of the same case declared F-0.6 (A10). Cases
declaring F-0.6 or earlier are untouched; only the fingerprint changes once (code version, as DECISIONS 64(8)).
F-0.7 amendments (LP, schema and version unchanged): **1** build-range solve route (§3.1, DECISIONS 97); **2** `congestion_rent`
scale (§3.1, DECISIONS 99); **3** G6-10 spec trace wording (§7.1.3a block; §3.1 build-range items 4–6 and ties at zero; benchmarks Q17r terms; DECISIONS 100).
F-0.6 changes (DECISIONS 81; gate-5b.md §4, §3, §8, §9): **audit and tooling only — the LP is unchanged** (no new variable,
row, bound or objective term; builds stay continuous, DECISIONS 77). (1) §3.1 **build certificates** C1–C7, C9 on every
F-0.6 run (`build_cert.csv`, health family `build`; C8 is a cross-run evidence check), recomputed from case data with the
audit's own annuity code; (2) §3.1 **build ranges** — audit-only switch `audit.build_range` (default off, auxiliary LPs
after the audit, `build_range.csv`); (3) §3.1 **L1 linearity** (no integer column in any LP); (4) §4 solver-option rule for
the Gate 5b solver matrix (runs without a basis are timing records); (5) §8 hooks 14 (build) and 15 (performance record:
machine, stage times and peak RSS, iterations) and mutation hooks M18–M22; (6) §10 expansion toys `T5b_*` and rule S. Every
F-0.5 input is valid in an F-0.6 case. Cases declaring F-0.5 or earlier are untouched: their LP and every canonical output
stay byte-identical (A10); only the run fingerprint changes once, because it carries the code's version (as at F-0.5,
DECISIONS 64(8)).
**F-0.6 amendment 1** (G5b-7 spec trace, DECISIONS 85, `reports/gate-5b-spec-trace.md`; LP unchanged, version string stays
F-0.6): (a) §4 storage at a power bound joins `TIE_AT_BOUND` and the `CAPACITY_RENT` at-cap set in F-0.6 cases (code follows
in G5b-7-fix1; closes the 30 `T5b_vres` UNEXPLAINED hours, owner question d94); (b) §3.1 clarifications ratifying the G5b-4
builder choices (DECISIONS 82–84): effective rent, C3 on the dual point, C9 primal leg, C6 at-max term, build-range cap row,
auxiliary-solve placement, status strings; (c) §4 timing-record and hook-15 clock wording; (d) §10 rule S breakevens from
case data. Earlier versions untouched (A10).
F-0.5 changes (DECISIONS 64; gate-5.md §1, §7, §8; drafts `docs/drafts/gate5-rep-periods-spec.md` and
`docs/drafts/architecture-spec.md` §A, §C): (1) new §0 **feature-block contract** A1–A10 with the accepted deviations
(F4-8 for `tx.dc_links`; `storage.inter_period` default `flagged`); (2) §7.1 **representative periods** in full — blocks,
features, z-score, forced periods ($w=1$), Ward + medoid (no seed), weights, remainder to the nearest non-forced period
(§1.2), rescale, fit report, outputs; §7.1.10 the **weighted rep-period PDC**, monthly means, daily spreads, period-selection
check, must-run watch, `lmp_components`; (3) §7.2 **inter-period storage** (`soc_b`, `st_link*`, `st_imax/imin`) incl. its
`dcpf` use and the S2 water value; (4) §8 hook 13 and seven health checks, mutation hooks M11–M17; (5) §2.4 heat-rate
convention for all cases (note a, F4-9); §1.4 `net_of_btm` rule (note c); (6) §7 sketch headings renumbered to DECISIONS 43.
With `ts.mode` absent/`full_blocks` and no linked storage, the LP and every canonical output are those of F-0.4; every
F-0.5 input requires case `formulation_version: F-0.5` (§7.1.11), so T1–T4, `pjm5` and the Gate 4 RTS cases are unchanged
(A10). `ra.prm` (architecture-spec §B) is not part of F-0.5; it waits for Gate 7 (its toy is renamed T7p there).
F-0.5 amendment 1 (G5-9 spec trace, 2026-12-01, DECISIONS 78; `reports/gate-5-spec-trace.md` §3): clarifications only —
period ids and the T6a identity (§7.1.5), $k_c$ above the pool and an unknown `fuel_hub` (§7.1.3), ζ over surviving series
(§7.1.2), $e^{chr}$ for $t\le h_j$ (§7.2), the `ts` health rows in the `full_blocks` identity and linking on non-block period
sets (§7.1.11), check tolerances (§8.13), interval sub-tags in the price sample (§7.1.10 C2).
F-0.4 changes (DECISIONS 56; gate-4.md §3 S1–S4): (S1) §7.4a.12 controllable DC links inside `dcpf` — `links.link_type`
∈ {`ac`, `dc`}, switch `tx.dc_links` ∈ {`controllable` (default), `exclude`}; islands from AC lines only; per-component
congestion rent and price-setter; (S2) §7.4a.7 storage rows in the case-(c) interval LP at the solved water value and a
solver-status enum with check `price_setter.loop_interval` (closes F3-9, F3-13); (S3) §3 "Audit profile" — top-level
`audit_profile` ∈ {`exact` (default), `standard`} for the four MW/MWh recomputation checks (closes F3-3); (S4) §6.1
general unscaling rule, applied to $\theta$ reduced costs and `ref_angle` (closes F3-12). DECISIONS 57: §2.4 heat rate
from a piecewise fuel curve = secant incremental rate, no no-load term. With no `dc` row and no `audit_profile` key, the
LP and every canonical output are those of F-0.3 (T1–T4, `pjm5` golden identity), except one new health row under
`dcpf` (`price_setter.loop_interval`, removed before the golden compare, §7.4a.9).
F-0.4 amendment 1 (G4-7 spec trace, 2026-11-28, DECISIONS 60): audit rules only, LP unchanged — §7.4a.7 a `TIE_AT_BOUND`
unit joins $\mathcal M_i$ only at an exact tie ($\lvert\pi_m-c_m\rvert\le\varepsilon_{tie}=10^{-7}$ \$/MWh; fixes the R4-NX
`price_setter.loop_alpha` fail); resource-bound rows of the interval LP are exact (only S2 rows are relaxed); a failed
interval side gives `primary_class` `UNEXPLAINED` per §4 Step 2; `loop_interval` counts failed sides; §7.4a.10 names the
M13/M16 hooks; new §7.4a.13 resolves the G4-3 `SPEC-GAP` notes (incl. when case (c) is reachable, for S2b).
F-0.3 changes (DECISIONS 48): §7.4a DC power flow option completed — `tx.model ∈ {transport (default), dcpf}`, angle form
(`kvl`, `ref_angle`) and PTDF form (`bal_sys`, `ptdf_flow`), islands and reference bus, $\mu$ sign and LMP decomposition
(energy + congestion, loss 0), congestion-rent identity, network health checks, price-setter `CONGESTION_LOOP` with
weights $\alpha$ and `DEGENERATE` sub-tag, outputs, `transport` identity rule, mutation hooks M7–M10. Under `transport`
(the default) the LP and every output are unchanged from F-0.2.
F-0.3 amendment 1 (G3-3-fix2, 2026-11-27, DECISIONS 50): comparison rule only — §8.10a: the `value` field of
`health.csv` and `health_report.md` is compared at an absolute-or-relative 1e-12 tolerance when two runs are compared;
every other byte of every canonical output stays byte-identical. LP, outputs, fingerprint inputs and thresholds unchanged.
F-0.3 amendment 2 (G3-6 trace, 2026-11-27, DECISIONS 51): wording/rules only, LP unchanged — §7.4a.1 unknown switch and
tolerance keys are load errors; §7.4a.6 `congestion_rent` per island-hour, non-toy MW split deferred to Gate 4; §7.4a.7
line tolerances, $\mathcal M_i$ needs the price check and excludes `BLACKOUT` (a bound in case (c)); §4 list-cell formats
(the Gate-2 code's, ratified); §8.10 fingerprint carries the code's version; §8.12 congestion rent read from `flows`.
F-0.3 amendment 3 (G3-6-fix4, 2026-11-27, DECISIONS 53): load rule only — §7.4a.1 an empty `tx.ref_bus` list is a
`DataError`; the default reference rule is asked for only by omitting the key.
F-0.2 changes (DECISIONS 25): daily fuel price $\phi_{f,p,t}$; DECISIONS 22–24 applied (ATB-style PFF default,
block-average price scoring, 2024\$ / ORDC backcast scarcity); `VOLL` class covers total blackout; tolerances,
$Z^0$, $FOM^P/FOM^E$, weight range, remainder-day rule and basic-solution requirement made consistent;
DC power-flow option sketched for Gate 3 (§7.4a).
F-0.2 amendment 1 (W4b-fix1, 2026-11-25, DECISIONS 31): SOC-row recomputation health check (§3 check 8, §8.6);
storage price-setter `setter_cost`/`residual` defined per class (§4 Outputs); dual-degenerate storage duals at
zero storage capacity (§3 check 7, T2c in §10). The LP itself is unchanged, so the version string stays `F-0.2`.
F-0.2 amendment 2 (W5-spec1, 2026-11-26, DECISIONS 32): wording only — §6.2 states that infeasibilities are
measured on the scaled LP and splits the "RHS ratio / any finite bound" row into a ratio metric and a magnitude
metric (the code's reading, ratified); §5.2 `ANN ≥ I/n` check limited to PFF ≥ 1. LP and thresholds unchanged.
F-0.2 amendment 3 (W6-spec1, 2026-11-26, DECISIONS 35): reporting only — §4 `CAPACITY_RENT` hours are attributed to
the `INVESTMENT_MARGIN` unit(s), else to the highest-MC unit in the rent set, with the full rent set in `rent_ids`;
§8.5 rents of $x=0$ candidates flagged `non-unique (bound)`; §8.11 assumptions-book run header and toy banner;
§10 T2a typo ($v = 60\cdot0.9$). LP, duals, price checks and thresholds unchanged.
F-0.2 amendment 4 (W6-spec2, 2026-11-26, DECISIONS 36): reporting only — §8.10 defines **canonical outputs** (every
output file except `run.json`, with the single `- run_id:` line of `assumptions.md` removed) as the object of the
byte-identity check; output tables carry no `run_id` column. LP, fingerprint inputs and thresholds unchanged.
Scope of authority: code in `src/capex/` implements this file. Any deviation changes this
file in the same commit and is logged in `DECISIONS.md`. Constraint/variable labels in
`code font` are the identifiers used in code, audit output and tests.

Contents
0. Feature-block contract (F-0.5)
1. Conventions
2. Gate 1 toy model (full spec)
3. Dual interpretations and verifier checks (§3.1 build certificates, build ranges, linearity — F-0.6)
4. Price-setter algorithm (§4.1 price ranges — F-0.10)
5. Dollar-year, real terms, single annualization function
6. Scaling plan and numerical conditioning check
7. Gate 5–16 extensions (§7.0–§7.3, §7.4a, §7.9 full spec; §7.3 reserves — F-0.10, §7.3.16 pooling, tie-break cost and ramp bounds — F-0.10 amendment 2; §7.0.11–§7.0.12 foresight and per-year periods — F-0.9; §7.0.15 F-0.9 amendment 1)
8. Audit hooks
9. Known accuracy risks / open questions
10. Known-answer toy cases (T1–T4; T5b expansion toys and rule S — F-0.6; T7 — F-0.8; T8 — F-0.9; T9 — F-0.10; T9k–T9n — F-0.10 amendment 2)

---

## 0. Feature-block contract (F-0.5; architecture-spec §A, DECISIONS 63(12), 64)

Every modelling feature after Gate 1 is **one block**. A block is accepted into a gate only if it supplies all ten
items below; the gate's spec trace and review check the list item by item for every new block. The Gate 1 core
(`x, xP, xE, g, ch, dis, soc, flow, use`; `bal, gen_max, st_*`) is block 0 and is always on. `tx.model = dcpf`
(§7.4a, Gate 3) is the reference implementation (A1–A9; A10 is its §7.4a.9 transport identity).

| # | Item | Rule |
|---|---|---|
| A1 | **Switch** | One config key `<family>.<name>` in `case.yaml → switches`, added to the loader allowlist (`capex.data.SWITCH_KEYS`) in the same commit. Its **off value is the default** unless a DECISIONS entry says otherwise. Unknown keys and values stay load errors (F-0.3 amendment 2). Sub-switches (`uc.ramps`, `ts.features.load`) are valid only when the parent is on (or, for `ts.*` sub-keys, when `ts.mode = clustered`); otherwise a `DataError`. |
| A2 | **Inputs** | Each input table/column the block reads is listed in data-schema.md with provenance columns (`source_id, vintage, method, basis, confidence`). Required **only when on**; when on, a missing value is a load error (never a silent default; data-sources.md estimation hierarchy applies upstream). When off, the block's tables are **not read and not hashed**; their presence is noted only in `run.json` (non-canonical), so an off block cannot change any canonical output. |
| A3 | **Variables** | Column families with label, index dims, bounds, unit (I/O and scaled), as §2.1. Columns are **appended after all earlier blocks' columns** in the fixed block-registry order (gate order), so switching a block off leaves every earlier block's offsets unchanged. |
| A4 | **Rows** | Row families with label, dims, sense, RHS, unit; appended after earlier rows, same rule. Each row family declares its **weight divisor** $W$: hourly rows $W=w_p$ (× $\omega_y$ from Gate 7), annual rows and per-real-block rows $W=1$ (× $\omega_y$). A block touches earlier blocks only through three **coupling hooks**: (H1) an injection term in `bal`/`bal_sys` (or a reserve requirement row from Gate 9), (H2) a term in a capacity expression $K_r,P_r,E_r$, (H3) an objective term. A block may also **replace** a block-0 row family for the resources it covers (declared, e.g. §7.2 replaces cyclic `st_soc`/`st_emax` for linked storage); any other cross-block coefficient is a spec violation. |
| A5 | **Objective** | Each cost term with its weight ($w_p$, $\omega_y$) and its line in the objective decomposition (§8.4); the decomposition still sums to $Z$ within $10^{-9}$ rel. |
| A6 | **Duals** | One row per row/bound family in the §3 table: raw sign (minimization), economic quantity, conversion ($y\cdot S/W$), unit, and the stationarity relation it changes. Strong duality and complementary slackness (§3 checks 2–4) cover the block's rows automatically; the block lists any new RHS terms. |
| A7 | **Health checks** | At least one **recompute-from-case-data** check (§3 check 8 principle: recompute the block's rows from the loaded case data and the unscaled primal, never from matrix coefficients), with `check_id`, family, warn/fail thresholds, toy/random tolerance and its `audit_profile` behaviour (§3). Plus any identity the block's duals must satisfy. |
| A8 | **Price-setter** | Either a new hourly class (name, condition, price check, setter cost, residual, position in the §4 class order) or the explicit statement "**no hourly class; hourly classes unchanged**" with the reason; plus, for annual rows, an annual setter report. `UNEXPLAINED` must stay 0. |
| A9 | **Audit, outputs, mutation** | Output tables (data-schema §5 entry, key columns, sort order), audit hook entry (§8), and at least one **mutation hook** `M<n>` (a deliberate code defect that A7 or A10 must catch; the verifier writes the test). |
| A10 | **Ablation identity test** | With the switch **off**, on every case of the previous gate's golden set (T1–T4, `pjm5`; RTS-GMLC window results and the G4-10 pin from Gate 5): canonical outputs identical to the stored golden outputs under the §8.10a rule, with fingerprint, `formulation_version` and git fields masked (the §7.4a.9 procedure, generalised). Golden sets are refreshed **only at a gate boundary, from approved code** (DECISIONS 63(13)); the one Gate 5 refresh is the F4-3 `assumptions.md` change (G5-2). Optional **inert test**: block on, parameters chosen so it cannot bind → objective equal within $10^{-9}$ rel and weighted block-average prices equal within $tol_\pi$ (vertex identity not required). |

Bookkeeping that is part of acceptance but not of the LP: one `reports/complexity-ledger.md` row per switch value
(Δ error, Δ size, Δ time, Δ client answers; keep / default-off / simplify / drop) and one
`reports/performance-ledger.md` row (rows, cols, nnz, solve time, peak memory vs previous gate; > 2× growth needs a
reason). The fingerprint covers all switches (§8.10), so no new fingerprint field is needed per block.
Code shape (non-normative): one module per block exposing `enabled(case)`, `layout`, `matrix_parts`, `costs`, `bounds`,
`hooks` (H1–H3), `duals`, `health`, `price_setter`, `outputs`; `build_lp` loops over the registry in gate order. Existing
Gate 3/4 code is refactored into this shape only if A10 stays green; it is not required.

**Accepted deviations (recorded at adoption; DECISIONS 64).**
- **F4-8, `tx.dc_links` (§7.4a.12)** — (A2) DC rows live in `links.csv`, so under `exclude` they are still read and
  hashed; only `run.json` `excluded_links` records the drop. (A3) DC-link columns sit inside the `flow` family, so
  `exclude` shifts later column offsets. Canonical outputs are keyed by ids, so nothing observable changes; no code change.
- **A1 default of `storage.inter_period` = `flagged`** (§7.2), not `off`: a resource is linked only if the data flag it
  `long_duration = true`, so `flagged` equals `off` on every case without such a resource (all cases to date, including
  RTS-GMLC whose pumped storage is 3 h, spec risk R3). Under a case `formulation_version` below `F-0.5` the switch does
  not exist and linking is off.
- **A4 replacement rows:** §7.2 (`st_soc` non-cyclic, `st_link_hi` replacing `st_emax` for linked storage) and §7.1
  (period data replaced by the representative block's data) are declared replacements, not hooks.

- **A1 default of `pool.identical` = `on`** (§7.3.16 A; owner, DECISIONS 157: "always pool identical units within a location"), not `off`. The transform is exact
  and is the identity on a case without two identical resources in one zone (every toy, `pjm5bus` and the GenX cases). Under a case `formulation_version` below
  `F-0.10` the switch does not exist and nothing is pooled, so every earlier golden is untouched (A10).
- **A1 defaults of `reserves.tiebreak_eps` = 0.01 and `reserves.ramp_form` = `bound`** (§7.3.16 B, C; DECISIONS 157, 160): sub-keys of `reserves.enabled`; the values
  `0` and `row` give the F-0.10 LP as built.

**Gate 5 blocks against the contract** (the G5-9 spec trace checks code against this list):
| Item | `ts.*` (§7.1) | `storage.inter_period` (§7.2) |
|---|---|---|
| A1 | `ts.mode` default `full_blocks` (= off); sub-keys valid only with `clustered` | default `flagged` (deviation above) |
| A2 | reads the full-year source case (periods, `load`, `availability`, `fuel_prices`, resources $K^0$, `tech`); no new input table; `block_map.csv` is an output | `resources.long_duration` (exists since S-0.1) |
| A3 | no LP columns (data transform before the LP) | `soc_hi`, `soc_lo`, `soc_b` appended after block-0 and network columns |
| A4 | none (replaces period data, `periods.csv` weights) | `st_imax`, `st_imin` ($W=w_p$), `st_link`, `st_link_hi`, `st_link_lo` ($W=1$: one row per real block) |
| A5 | none (weights $w_p$ in the existing terms) | none |
| A6 | §3 conversions with the new $w_p$ | §7.2 dual table |
| A7 | `ts.weights`, `ts.assignment`, `ts.data_copy` (recompute from the source case), `ts.fit` | `storage.link_recompute` (follows `audit_profile`), `storage.link_bounds`, `storage.link_duals` |
| A8 | no hourly class; classes unchanged (weights enter only through $\pi=y/w_p$ and the $w_p$-weighted shares) | no hourly class; `STORAGE_DIS`/`STORAGE_CH` use the linked $v=-y/w_p$; §7.4a.7 S2 rows take the same $v$ |
| A9 | hook 13; outputs data-schema §5; mutations M12, M13′, M15, M17 | hook 6 additions; `storage_link.csv`; mutations M11, M14 |
| A10 | `full_blocks` = Gate 4 behaviour; T6a (`clustered`, $n=J$, forced off) byte-identity | `off` (and `flagged` with no flagged resource) = Gate 4 LP; T5d |

**Gate 6 block against the contract** (F-0.7; the G6-10 spec trace checks code against this list):
| Item | `ts.shoulder` (§7.1.3a) |
|---|---|
| A1 | `ts.shoulder.k` (int ≥ 0, default 0 = off), sub-key `ts.shoulder.hours` (int ≥ 1, default 100); valid only with `ts.mode = clustered`; `ts.shoulder.hours` with $k=0$ is a `DataError` (sub-switch rule); F-0.7 inputs |
| A2 | no new input table; reads what §7.1.3 reads (system load, VRE availability, $K^0$) |
| A3–A5 | none (data transform before the LP; shoulder periods are ordinary forced periods) |
| A6 | §3 conversions with $w_p=1$ for shoulder periods (as every forced period, $\pi=y$) |
| A7 | `ts.shoulder` (recompute $T^*$, the greedy selection, $k_{eff}$ and coverage from the source case; §8 hook 13); `ts.weights`, `ts.assignment`, `ts.data_copy` cover $w=1$, self-mapping and no rescale |
| A8 | no hourly class; classes unchanged (shoulder periods only change which hours are modelled) |
| A9 | hook 13 additions (`periods_meta.json` `shoulder`, `ts_fit.csv` `nl_tail_err_h`, `periods.csv` reason `shoulder`); mutations M23, M24 |
| A10 | $k=0$: `periods.csv`, `block_map.csv`, LP fingerprint and every canonical output byte-identical to the same case at F-0.6 / Gate 5b (version and git fields masked) on every X-family case, C(n\*) and T6a–i |

**Gate 7 blocks against the contract** (F-0.8; the G7-11 spec trace checks code against this list):
| Item | `my.*` (§7.0) | `ra.prm` (§7.9) |
|---|---|---|
| A1 | `my.mode` default `single`; sub-keys `my.years`, `my.tail_years`, `my.discount_rate`, `my.eoh`, `my.foresight`, `my.ts` valid only with `multi`; F-0.8 inputs | `ra.prm` default `off`; F-0.8 input |
| A2 | `existing_by_year.csv`, `load_by_year.csv`, `fuel_by_year.csv`, `candidate_by_vintage.csv`; `resources.tech_life_yr` | `elcc.csv`, `ra_requirement.csv`; `resources.elcc_class` |
| A3 | build columns per vintage (replace `x`, `xP`, `xE` in place); `K`, `P`, `E` per candidate-year (free, $N\ge2$) | none |
| A4 | every row family indexed by $y$ ($W=\omega_yw_p$ hourly); `cap_acc[r,y]` ($W=\omega_y$; H2 via the year columns) | `prm[y]` ($\ge$, $W=\omega_y$; H2: reads the capacity expressions) |
| A5 | $c_{r,v}$ (PVA, $\Omega$); hourly terms × $\omega_k$; objective by year (`pv_cost_by_year.csv`) | none |
| A6 | §7.0.6 (per-year $\pi$, $\mu$; `cap_acc` = PV rent) | §7.9.3 ($\kappa_y=S\tilde y/\omega_y$) |
| A7 | `my.weights`, `my.omega`, `my.capacity`, `my.zero_profit`, `my.decomposition`, `storage.no_interyear`, `my.omega_ratio` | `prm.precheck`, `prm.recompute`, `prm.zero_profit`, `capacity_price.unexplained` |
| A8 | no hourly class; §4 per year, `UNEXPLAINED` = 0 every year | no hourly class; annual `capacity_price.csv` classes |
| A9 | hook 16; `builds.csv`, `capacity_by_year.csv`, `existing_by_year.csv`, `pv_cost_by_year.csv`, `year` keys; M25–M27 | hook 17; `capacity_price.csv`, `capacity_mix.csv`, rents `ucap_mw`/`cap_rev`; M28, M29 |
| A10 | `single` = F-0.7 goldens (T7a); `multi` $N=1$ = same matrix, $Z$ bit-identical | off = F-0.7 goldens; inert test `T7p_inert` |

**Gate 8 blocks against the contract** (F-0.9; the G8-11 spec trace checks code against this list):
| Item | `my.foresight` (§7.0.11) | `my.ts = per_year` + `load_hourly_by_year` (§7.0.12) | `my.eoh = perpetuity` (§7.0.5) |
|---|---|---|---|
| A1 | `my.foresight` default `perfect` (= off); `my.foresight_window` (int ≥ 1) required with `rolling`, a `DataError` otherwise; `my.regret` default `on`, valid only with `myopic`/`rolling` (default-on sub-switch, recorded in the F-0.9 DECISIONS entry); F-0.9 inputs | `my.ts` default `shared` (= off); `per_year` needs `ts.mode = clustered`; the hourly table has no key: listing it in `tables` turns it on (data-driven, as `links.link_type`); F-0.9 inputs | `my.eoh` default `truncate` (= off); the F-0.9 rule applies only to a case declaring F-0.9 |
| A2 | none new (reads what `multi` reads) | `load_hourly_by_year.csv` (optional; replaces `load_by_year.csv`); `per_year` reads `existing_by_year` for the features | none |
| A3 | no new family; earlier vintages are the same build columns with bounds $\hat x\le x\le\hat x$, cost 0 | none (the period index and its data are per year; LP shape as `shared`) | none |
| A4 | no new family; rows only for the window's years; `cap_acc` form in every window when $N\ge2$ | none new; `st_link` uses the year's `block_map` | none |
| A5 | window coefficients $c^{(j)}_{r,v}$ (truncated at the window end); chain total $Z^{chain}$ at the case coefficients | $\omega_kw_{y_k,p}$ in the existing terms | $\text{PVA}_{r,v}=\text{DF}(v)(1+\rho)/\rho$ for vintages alive at $y_N$ |
| A6 | §7.0.6 per window; year $y$ reports the duals of its decision window; fixed column: reduced cost = $-$ window PV rent | §7.0.6 with $w_{y,p}$ | §7.0.6 with the new $c_{r,v}$ |
| A7 | `my.chain` (g1), `my.regret_sign` (g2), `my.fingerprint` (g3), `my.window_feasible`; every Gate 7 check per window | `my.ts_year`; `ts.weights`, `ts.assignment`, `ts.data_copy`, `ts.shoulder`, `ts.fit` and `my.weights` per year | `my.omega` (b), `my.zero_profit` (d) with the new closed form |
| A8 | no hourly class; §4 per window-year, `UNEXPLAINED` = 0 in every year of every window | no hourly class; classes unchanged | no hourly class |
| A9 | hook 18; `foresight_chain.csv`, `regret.csv`, `unrecovered.csv`, `windows/`; M30–M32 | hook 18; `periods_by_year.csv`, `year` key on the hook-13 files; M33, M34 | M35 |
| A10 | `perfect` = F-0.8 LP and outputs (T7a carry); `rolling` with $k\ge N$ = one window, LP byte-identical (T8c) | `shared` without the table = F-0.8; `per_year` on identical year data = `shared` LP byte-identical (T8e) | `truncate` = F-0.8; an F-0.8 case under `perpetuity` keeps the F-0.8 coefficients |

**Gate 9 block against the contract** (F-0.10; the G9-16 spec trace checks code against this list):
| Item | `reserves.enabled` (§7.3) | `reserves.online_proxy` (§7.3.13) |
|---|---|---|
| A1 | default `off`; F-0.10 input; selectors `reserves.products`, `reserves.curve` (data choice) | default `off`; valid only with `reserves.enabled: on` |
| A2 | `reserve_products`, `reserve_areas`, `reserve_requirements` (+`_meta`), `reserve_eligibility`, `ordc_curve` | `reserve_eligibility.min_load_frac` |
| A3 | `res_q`, `res_short` | none |
| A4 | `res_req`, `res_ramp`, `res_st_head`, `res_st_soc` ($W=\omega_yw_p$); **declared replacement:** `res_head` for `gen_max` of eligible thermal/VRE | `res_online` |
| A5 | $Z^{res}$, component `reserve_shortage` | none |
| A6 | §7.3.7 ($\lambda$, $\lambda^{eff}$, $\mu$, $\rho^{rr}$, $\mu^h$, $\psi$) | $\nu$ |
| A7 | `reserves.*` checks (§7.3.10) | `reserves.online` |
| A8 | hourly class `RESERVE_ORDC`; report `reserve_price_setter` | reserve class `ONLINE` |
| A9 | hook 19; four tables; M36–M42 | in the same tables; T9f |
| A10 | T9j (a) identity, (b) inert | off = `reserves.enabled` alone |

**F-0.10 amendment 2 against the contract** (§7.3.16; the G9-16 spec trace checks code against this list):
| Item | `pool.identical` (A) | `reserves.tiebreak_eps` (B) | `reserves.ramp_form` (C) |
|---|---|---|---|
| A1 | `on` (default) \| `off`; F-0.10 input; deviation above | number ≥ 0 (default 0.01); only with `reserves.enabled: on` | `bound` (default) \| `row`; only with `reserves.enabled: on` |
| A2 | no new table; reads what the active blocks read | none | none |
| A3 | none new: fewer resources, so fewer columns of every per-resource family | none new; cost on `res_q` | upper bound on some `res_q` columns |
| A4 | none new: fewer rows of every per-resource family | none | those `res_ramp` rows are not written |
| A5 | none ($Z^0$ and every coefficient are sums or copies) | $Z^{tb}$, component `reserve_tiebreak` | none |
| A6 | unchanged per MW; shared-row duals have the same optimal set | $\varepsilon_{r,k}$ in the $q$ stationarity; $\lambda^{net}$ | $\rho^{rr}$ = reduced cost of the bound |
| A7 | `pool.identity` (partition and pooled data recomputed from the case tables) | `reserves.tiebreak` | `reserves.ramp` leg (ii) |
| A8 | no hourly class; a pool is one setter | reserve class `TIEBREAK`; energy classes unchanged | no class; "ramp slack" read on the primal |
| A9 | hook 20; `pool_members.csv`; M43, M44 | hook 19; `objective`, `rents`, `reserve_price_setter`; M45 | hook 19; `duals_raw` label kept; M46 |
| A10 | off = unpooled LP; on = off in $Z$ (T9k, T9l; Gate 8 golden set re-declared F-0.10); no pool ⇒ byte identity | 0 = F-0.10 as built (LP byte-identical); T9m | `row` = F-0.10 as built; T9n: same $Z$, prices, rents |

---

## 1. Conventions

### 1.1 Units (I/O boundary)
| Quantity | Unit at I/O | Internal (scaled, §6) |
|---|---|---|
| power, capacity, flow | MW | GW |
| energy, storage capacity | MWh | GWh |
| variable cost, price | $/MWh (base-year real $) | M$/GWh |
| fixed cost (annualized) | $/MW-yr, $/MWh-yr | M$/GW-yr, M$/GWh-yr |
| overnight capex | $/MW, $/MWh | (never enters LP directly) |
| objective | $ /yr (base-year real) | M$/yr |

All inputs and outputs are in I/O units; scaling happens only in the model builder and is
undone by the audit layer. Time step $\Delta t = 1$ h everywhere (power × 1 h = energy), so
$\Delta t$ is omitted from equations; code must still assert it.

### 1.2 Time indexing and weights
- Model year $y$ with $D_y \in \{365, 366\}$ days, $H_y = 24 D_y$ h.
- Representative periods $p \in \mathcal P$, each a 3-day block; hours $t \in \mathcal T = \{1,\dots,72\}$.
- Cyclic predecessor within a period: $t^- = t-1$ for $t>1$, $1^- = 72$.
- Period weight $w_p$ = number of 3-day blocks of the year that period $p$ represents
  $= (\text{days represented by } p)/3$. Every modeled hour $(p,t)$ stands for $w_p$ real hours.
- **Weight identity (validated on load, tol $10^{-9}$):** $\sum_{p} 72\, w_p = H_y$, i.e. $\sum_p w_p = D_y/3$.
  **Window exception (F-0.4, DECISIONS 58):** when every period has `rep_kind = full_block` and $w_p=1$ (each period is a
  real 3-day block that represents only itself, e.g. the PLEXOS reference window p063–p067 of Gate 4), the identity is
  relaxed to $\sum_p w_p\le D_y/3$; the run then covers those blocks only (no annual scaling).
- **Weight floor:** $w_p \ge 1$ (a period represents at least itself). This is what keeps
  $w_p \cdot \text{VOLL}$ from interacting with tiny weights (§6). Violations are a load error.
- Remainder days ($D_y \bmod 3 \in \{1,2\}$) form one truncated final block of $1$ or $2$ days. It is
  assigned to the period whose first $24(D_y \bmod 3)$ hours are nearest in feature space, and that
  period's weight grows by $1/3$ or $2/3$ (single rule; under `ts.mode = clustered` the candidates are the **non-forced**
  periods only, §7.1.5, F-0.5).
- Weight range: $w_p \ge 1$, no upper bound. Typical PJM runs ($8$–$40$ periods) have $w_p \in [1, 40]$;
  the single-period toys of §10 have $w = 121.\overline6$. Scaling (§6) is checked for $w_p \le 122$.
- Annual sum of an hourly quantity $q$: $\sum_p w_p \sum_t q_{p,t}$ (units: MW·h = MWh).

### 1.3 Sign conventions
- Injections into a zone are positive. Storage: charge $c \ge 0$ withdraws, discharge $d\ge0$ injects.
- Flow $f_l$ is signed: positive in the direction $o(l) \to e(l)$ (origin → end).
- Objective is **minimized** total annual system cost.
- **Canonical dual convention:** for every row $i$, $y_i := \partial Z^*/\partial b_i$ (sensitivity of
  the optimal objective to the row's right-hand side). For minimization, an equality has
  free $y$, a binding $\le$ row has $y \le 0$, a binding $\ge$ row has $y\ge0$. HiGHS
  (`highspy`, `getSolution().row_dual`) returns exactly this for minimization;
  column duals are reduced costs $s_j = c_j - \sum_i a_{ij} y_i$ ($s_j \ge0$ at lower bound,
  $\le 0$ at upper bound). Every solver adapter must return duals in this convention;
  the adapter test (verifier) checks it on a 2-variable LP with one binding row of each type.
- Economic duals (prices, rents) reported by audit are defined in §3 with explicit sign flips
  so that every reported price/rent is $\ge 0$ in normal operation.

### 1.4 Notation
| Symbol | Meaning | Unit |
|---|---|---|
| $z \in \mathcal Z$ | zones | – |
| $l \in \mathcal L$ | transport links, origin $o(l)$, end $e(l)$ (under `dcpf`: AC lines $\mathcal L^{AC}$ and DC links $\mathcal L^{DC}$, §7.4a.12) | – |
| $r \in \mathcal R = \mathcal R^{TH}\cup\mathcal R^{VRE}\cup\mathcal R^{ST}$ | resources (thermal, variable renewable, storage); zone $z(r)$ | – |
| $\mathcal R_z$ | resources in zone $z$ | – |
| $K^0_r$ | existing capacity (storage: $P^0_r$ power, $E^0_r$ energy) | MW, MWh |
| $X^{max}_r$ | max new build ($+\infty$ allowed; storage: $X^{P,max}, X^{E,max}$) | MW, MWh |
| $A_{r,p,t}\in[0,1]$ | availability (thermal: $1-$derate/outage; VRE: capacity factor) | – |
| $MC_{r,p,t}$ | marginal cost $= HR_r\,\phi_{f(r),p,t} + VOM_r$ (+ adders, §7) | $/MWh |
| $HR_r$, $\phi_{f,p,t}$ | heat rate (incremental; from a piecewise fuel curve by the §2.4 rule); fuel price, hourly-indexed; real data are daily, so $\phi$ is constant on hours $1$–$24$, $25$–$48$, $49$–$72$ of a block (the three gas days of the medoid) | MMBtu/MWh, $/MMBtu |
| $VOM_r$ | variable O&M (storage: per MWh discharged) | $/MWh |
| $C^{fix}_r$ | annualized fixed cost of new capacity $=\text{ANN}(I_r,\ldots)+FOM_r$ (§5) | $/MW-yr |
| $C^{P}_r, C^{E}_r$ | storage annualized fixed cost, power / energy part | $/MW-yr, $/MWh-yr |
| $FOM_r$ | fixed O&M | $/MW-yr |
| $FOM^P_r, FOM^E_r$ | storage fixed O&M, power / energy part | $/MW-yr, $/MWh-yr |
| $\eta^c_r,\eta^d_r$ | charge / discharge efficiency (RTE $=\eta^c\eta^d$) | – |
| $\sigma_r$ | self-discharge per hour | 1/h |
| $\underline\delta_r,\overline\delta_r$ | min / max duration of new storage $E/P$ | h |
| $D_{z,p,t}$ | demand as supplied; `load_meta.net_of_btm` says whether behind-the-meter solar is already netted out. **Rule (F-0.5, DECISIONS 63(14)):** if `net_of_btm = true` for a zone, a `solar_rtpv` resource in that zone is a `DataError` (no double count); net-load features (§7.1.2) use $D$ as given. Applies to every case version (no existing case violates it; RTS-GMLC: `false`, RTPV is a resource) | MW |
| $\text{VOLL}$ | value of lost load | $/MWh |
| $F^+_l, F^-_l$ | NTC in positive / negative direction ($\ge 0$) | MW |

---

## 2. Gate 1 toy model (full spec)

Single model year, one or few zones, lossless NTC transport, thermal + VRE + storage,
existing and new capacity, unserved energy, curtailment, intra-period cyclic SOC. No
reserves, UC, policy, retirements, capacity market.

**Data rule.** A resource is either *existing* ($K^0_r>0$, $X^{max}_r=0$) or *candidate*
($K^0_r = 0$, $X^{max}_r>0$). The math allows both on one resource, but Gate 1 data keeps
them separate so zero-profit tests are clean.

### 2.1 Decision variables
| Label | Symbol | Index | Bounds | Unit |
|---|---|---|---|---|
| `x` | $x_r$ | $r \in \mathcal R^{TH}\cup\mathcal R^{VRE}$ | $0 \le x_r \le X^{max}_r$ | MW |
| `xP` | $x^P_r$ | $r\in\mathcal R^{ST}$ | $0 \le x^P_r \le X^{P,max}_r$ | MW |
| `xE` | $x^E_r$ | $r\in\mathcal R^{ST}$ | $0 \le x^E_r \le X^{E,max}_r$ | MWh |
| `g` | $g_{r,p,t}$ | $r \in \mathcal R^{TH}\cup\mathcal R^{VRE}$ | $\ge 0$ | MW |
| `ch` | $c_{r,p,t}$ | $r\in\mathcal R^{ST}$ | $\ge 0$ | MW |
| `dis` | $d_{r,p,t}$ | $r\in\mathcal R^{ST}$ | $\ge 0$ | MW |
| `soc` | $e_{r,p,t}$ | $r\in\mathcal R^{ST}$ (end-of-hour) | $\ge 0$ | MWh |
| `flow` | $f_{l,p,t}$ | $l\in\mathcal L$ | $-F^-_l \le f \le F^+_l$ | MW |
| `use` | $u_{z,p,t}$ | $z\in\mathcal Z$ | $0 \le u \le D_{z,p,t}$ | MW |

Bound labels (for column duals): `x_ub`, `xP_ub`, `xE_ub`, `flow_ub`, `flow_lb`, `use_ub`.
Curtailment is not a variable: $\text{curt}_{r,p,t} = A_{r,p,t}(K^0_r+x_r) - g_{r,p,t}$ for $r\in\mathcal R^{VRE}$ (reported).

### 2.2 Constraints
Capacity expressions: $K_r = K^0_r + x_r$; $P_r = P^0_r + x^P_r$; $E_r = E^0_r + x^E_r$.

**`bal[z,p,t]`** — energy balance (equality; RHS = demand)
$$\sum_{r\in\mathcal R_z\setminus\mathcal R^{ST}} g_{r,p,t} + \sum_{r\in\mathcal R_z\cap\mathcal R^{ST}} (d_{r,p,t}-c_{r,p,t}) + \sum_{l:e(l)=z} f_{l,p,t} - \sum_{l:o(l)=z} f_{l,p,t} + u_{z,p,t} = D_{z,p,t}$$

**`gen_max[r,p,t]`**, $r\in\mathcal R^{TH}\cup\mathcal R^{VRE}$:
$\; g_{r,p,t} - A_{r,p,t}\,x_r \le A_{r,p,t}K^0_r$

**`st_pwr[r,p,t]`** (single inverter; LP relaxation of "not both at full power"):
$\; c_{r,p,t} + d_{r,p,t} - x^P_r \le P^0_r$

**`st_soc[r,p,t]`** (cyclic within period via $t^-$):
$\; e_{r,p,t} - (1-\sigma_r)\,e_{r,p,t^-} - \eta^c_r c_{r,p,t} + d_{r,p,t}/\eta^d_r = 0$

**`st_emax[r,p,t]`**: $\; e_{r,p,t} - x^E_r \le E^0_r$

**`st_dur_lo[r]`**, **`st_dur_hi[r]`** (candidate storage only; omitted if bound absent):
$\; x^E_r - \underline\delta_r x^P_r \ge 0,\qquad x^E_r - \overline\delta_r x^P_r \le 0$

Gate 1 writes `gen_max`, `st_pwr`, `st_emax` as rows even for existing-only resources
(toy size is irrelevant). A later optimization may turn them into column bounds when
$X^{max}=0$, but audit must still report their duals under the same label.

Note: with all $MC\ge0$ and VRE curtailable, prices are $\ge 0$, so simultaneous
charge/discharge is never strictly profitable; it can appear at $\pi=0$ (degenerate).
Audit reports hours with $\min(c,d) > tol_q$ (`simul_chdis`); not an error in Gate 1.

### 2.3 Objective (annual, base-year real $)
$$\min Z = \underbrace{\sum_{r\in\mathcal R^{TH}\cup\mathcal R^{VRE}} C^{fix}_r x_r + \sum_{r\in\mathcal R^{ST}}(C^P_r x^P_r + C^E_r x^E_r)}_{Z^{inv}}
+ \underbrace{\sum_p w_p \sum_t\Big[\sum_{r} MC_{r,p,t}\,g_{r,p,t} + \sum_{r\in\mathcal R^{ST}} VOM_r d_{r,p,t}\Big]}_{Z^{var}}
+ \underbrace{\sum_p w_p\sum_t\sum_z \text{VOLL}\,u_{z,p,t}}_{Z^{use}} + Z^0$$
$Z^0 = \sum_r FOM_r K^0_r + \sum_{r\in\mathcal R^{ST}} (FOM^P_r P^0_r + FOM^E_r E^0_r)$ is a constant
(existing FOM, no retirement in Gate 1); it is added to the reported total and to the objective
decomposition (§8.4), but is **not** in the LP and **not** in the strong-duality check (§3 check 2).
Sunk capex of existing units is excluded.

### 2.4 Heat rate from a piecewise fuel curve (F-0.4, DECISIONS 57)
The LP has one linear fuel cost per resource, $HR_r\,\phi\,g$. When the source gives a piecewise-linear fuel curve
(RTS-GMLC `gen.csv`: breakpoints $P_0<\dots<P_N$ MW $=$ `Output_pct_k`$\times$PMax, $F_0=$ `HR_avg_0`$\cdot P_0$,
$F_k=F_{k-1}+$ `HR_incr_k`$\cdot(P_k-P_{k-1})$, MMBtu/h after BTU/kWh ÷ 1000), the data layer maps it to
$$HR_r=\begin{cases}\dfrac{F_N-F_0}{P_N-P_0} & F_N>F_0\quad\text{(secant incremental rate over the operating range)}\\[4pt]
\dfrac{F_N}{P_N} & \text{otherwise (flat or degenerate curve, e.g. RTS nuclear: all `HR\_incr` = 0)}\end{cases}\quad[\text{MMBtu/MWh}]$$
**No no-load term:** the intercept of the secant line, $NL_r=F_0-HR_rP_0$ (MMBtu/h), is carried as data (`x_noload_mmbtu_h`)
for the UC gate (Gate 11, DECISIONS 43; §7.5 cost $NL\,n$) and never enters the LP before it. Dual meaning: at a
`MARGINAL_UNIT`, $\pi=MC_r=HR_r\phi+VOM_r$ is the unit's average incremental cost over $[P_0,P_N]$. Provenance of the
cell: `derived`, est_level 1, basis = this formula. Where only an average heat rate is known (EIA-923/860), $HR_r$ is that
value under the data-sources.md hierarchy; this rule applies only when a curve is given.
**Convention for all cases (F-0.5, gate-5.md §8 note a; DECISIONS 64).** One heat-rate convention everywhere, PJM included:
$HR_r$ is the **incremental (secant) rate over the operating range** $[P_0,P_N]$ whenever two or more points of the fuel curve
are known (a curve, or Pmin and full-load average rates: $F_0=HR^{avg}_{min}P_0$, $F_N=HR^{avg}_{full}P_N$); the full-load
average $F_N/P_N$ only when $F_N\le F_0$ or only one average rate is known. The selection test is $F_N\le F_0$ on the
curve itself — never fuel type (F4-9: the RTS converter's `Fuel == Nuclear or secant ≤ 0` test is replaced by this rule,
with every `rts_gmlc*` heat-rate cell byte-identical). Each run's assumptions book names the convention and counts cells
by branch (`heat_rate_convention: secant_incremental`, n secant / n average). The price-setter benchmark (IMM marginal
fuel, M5) is read against this convention; HR-S (gate-5.md §7) sizes the alternative on R4-C, report only.
⚠ Accuracy: (a) $Z^{var}$ omits $\phi\,NL_r$ per online hour — the gate-4.md C2 "cost-basis gap" (4.9% in the PLEXOS
window), reported, not judged; (b) PLEXOS prices step across segments (`HR_incr_1..3`) inside a unit's range, ours stay at
the secant, so hourly prices are flatter and units of one tech may swap merit order where segment rates cross;
(c) a unit with MC below the price is never held at a partial output by a segment boundary.

---

## 3. Dual interpretations and verifier checks

Let $S = 10^3$ be the dual unscaling factor (§6: $k_P/k_C$). Raw duals $\tilde y$ come from
the scaled LP; $y = S\,\tilde y$ is in $/(unit of row RHS) per year.

| Row / bound | Raw sign (min) | Economic quantity | Conversion | Unit |
|---|---|---|---|---|
| `bal[z,p,t]` | free, normally $\ge0$ | energy price (LMP) $\pi_{z,p,t}$ | $\pi = y/w_p$ | $/MWh |
| `gen_max[r,p,t]` | $\le 0$ | capacity scarcity rent per available MW in that hour | $\rho_{r,p,t} = -y/w_p$ | $/MWh |
| (annual) | | capacity rent $R_r=\sum_p w_p\sum_t A_{r,p,t}\rho_{r,p,t}$ | | $/MW-yr |
| `st_pwr[r,p,t]` | $\le 0$ | storage power rent | $\rho^P = -y/w_p$; $R^P_r = \sum w_p\rho^P$ | $/MWh; $/MW-yr |
| `st_emax[r,p,t]` | $\le 0$ | storage energy rent | $\rho^E = -y/w_p$; $R^E_r=\sum w_p \rho^E$ | $/MWh; $/MWh-yr |
| `st_soc[r,p,t]` | free, normally $\le0$ | marginal value of stored energy ("water value") | $v_{r,p,t} = -y/w_p$ | $/MWh stored |
| `st_dur_lo` / `st_dur_hi` | $\ge0$ / $\le0$ | rent transfer between power and energy builds | $y$ | $/MWh-yr |
| `flow_ub`/`flow_lb` (col) | $s\le0$ / $s\ge0$ | congestion rent $\pi_{e(l)}-\pi_{o(l)}$ | $\mu_{l,p,t} = -s/w_p$ | $/MWh |
| `x_ub` (col) | $s\le0$ | value of relaxing build limit $R_r - C^{fix}_r$ | $-s$ | $/MW-yr |
| `use_ub` (col) | $s \le 0$ | blackout rent $\pi - \text{VOLL}$ (only if $u=D$) | $-s/w_p$ | $/MWh |

Stationarity relations used by tests and by §4 (from $s_j = c_j - \sum_i a_{ij}y_i$):
- $g$: $w_p MC - y^{bal} - y^{gen}=s_g$ → if $g>0$ and not at cap: $\pi = MC$; if at cap: $\pi = MC + \rho$.
- $d$: $w_p VOM - y^{bal} - y^{soc}/\eta^d - y^{pwr} = s_d$ → interior $d$, slack `st_pwr`: $\pi = VOM + v/\eta^d$.
- $c$: $y^{bal} + \eta^c y^{soc} - y^{pwr} = s_c$ → interior $c$: $\pi = \eta^c v$.
- $e$: $-y^{soc}_t + (1-\sigma) y^{soc}_{t^+} - y^{emax}_t = s_e$ → $0<e<E$: $v_t = (1-\sigma)v_{t^+}$.
- $f$ (lossless): $-y^{bal}_{e(l)} + y^{bal}_{o(l)} = s_f$ → interior flow: $\pi_{o}=\pi_{e}$.
- $x$: $C^{fix} - \sum_{p,t} A\,(-y^{gen}) = s_x$ → $s_x = C^{fix}_r - R_r$.
- Under `tx.model = dcpf` the rows `kvl`, `ref_angle`, `bal_sys`, `ptdf_flow` and the $f$/$\theta$ stationarity are in §7.4a.5.
- Linked storage (F-0.5, §7.2): `st_soc` is non-cyclic, `st_emax` is replaced by `st_link_hi`; the rows `st_imax/imin`,
  `st_link`, `st_link_hi/lo` and their stationarity are in the §7.2 dual table. Checks 5–6 then take $R^E_r=\sum_j\rho^E_{r,j}$.

- Reserves (F-0.10, §7.3): `res_head` replaces `gen_max` for eligible resources; new rows, stationarity and the rent definitions $R$, $R^P$ are in §7.3.7.
**Verifier checks (Gate 1 health checks; tolerances in `docs/gates/gate-1.md`):**
1. `bal` residual $|\text{LHS}-D|$, measured in **unscaled MW**, every $(z,p,t)$: threshold set by the case's audit
   profile (below): `exact` $\le 10^{-6}$ MW (Gate 1 toy and random cases, every test system); `standard` the §6.2
   warn/fail pair ($10^{-3}$ / $10^{-1}$ MW).
2. Strong duality on the LP objective (i.e. excluding the constant $Z^0$): $|Z^{primal}-Z^{dual}|/|Z| \le 10^{-7}$, where
   $Z^{dual}=\sum_i b_i y_i + \sum_j (\text{bound}_j \cdot s_j)$ over active bounds.
3. Complementary slackness on every row and bound: $|y_i \cdot \text{slack}_i| \le tol$.
4. Dual sign feasibility per the table (raw signs).
5. **Zero-profit** for each candidate with $0 < x_r < X^{max}_r$: $|R_r - C^{fix}_r| \le 10^{-6} C^{fix}_r$;
   at $x_r = 0$: $R_r \le C^{fix}_r$; at $x_r = X^{max}_r$: $R_r \ge C^{fix}_r$.
   Storage: reduced costs recomputed from duals, $s_{xP} = C^P - R^P + \underline\delta y^{lo} + \overline\delta y^{hi}$ and
   $s_{xE} = C^E - R^E - y^{lo} - y^{hi}$, must equal the solver's column duals; with fixed duration
   $\delta$ the combined test is $(C^P+\delta C^E) - (R^P+\delta R^E)$ $=0$ / $\ge0$ / $\le0$ for interior / at 0 / at max.
6. **Revenue identity** (any resource, from complementary slackness):
   $\sum_p w_p \sum_t (\pi - MC)\,g = R_r K_r$; storage:
   $\sum_p w_p\sum_t[\pi(d-c) - VOM\,d] = R^P_r P_r + R^E_r E_r$ (+ $\sigma$ terms are zero by construction).
   Hence for interior candidates, market revenue minus variable cost = annualized fixed cost.
7. Hourly duals may be **non-unique** (dual degeneracy) in blocks of hours with identical
   data or at capacity (see T1). Tests on prices compare weighted averages over such blocks,
   or check the price lies in the interval allowed by the price-setter class (§4), never a
   single hourly value unless the case is constructed to make it unique.
   **Storage duals at zero storage capacity** ($P_r = E_r = 0$, e.g. T2c) are dual-degenerate: $c=d=e=0$ in every
   hour, so $v$, $\rho^P$, $\rho^E$ are pinned only by dual feasibility (§10 T2c gives the interval). For such a
   storage, tests compare primal values, $\pi$ and generator $\rho$ only, and check its rents against the interval
   (at $x=0$: rent $\le$ cost, never "$<$"); $v$, $\rho^P$, $\rho^E$ are reported, not compared across scalings or
   solver settings. On random instances, storage duals are excluded from the scaling comparison for the same reason.
8. **SOC-row recomputation** (`storage.soc_recompute`, every solve with storage). From the **case data** — the
   loaded $\eta^c_r$, $\eta^d_r$, $\sigma_r$, never the coefficients of the assembled matrix — and the unscaled
   primal, recompute for every $(r,p,t)$, with the same cyclic $t^-$ as `st_soc` (linked storage, F-0.5: the non-cyclic `st_soc` of §7.2 with $e_{r,p,0}=0$, plus the
   chronological check `storage.link_recompute`, §8.13):
   $\;r^{soc}_{r,p,t} = e_{r,p,t} - (1-\sigma_r)e_{r,p,t^-} - \eta^c_r c_{r,p,t} + d_{r,p,t}/\eta^d_r$ (MWh).
   Pass by audit profile (below): `exact` $\max|r^{soc}| \le 10^{-6}$ MWh; `standard` the §6.2 `bal` thresholds
   applied in MWh (warn $10^{-3}$, fail $10^{-1}$). Reason: checks 1–7 prove the solved LP is self-consistent, not
   that it encodes the case; a wrong `st_soc` coefficient (e.g. $\eta^c$ and $\eta^d$ swapped, audit mutation M4)
   leaves duality, CS and rent identities intact. Same principle as check 1, which recomputes `bal` from $D$.

**Audit profile** (F-0.4, S3; closes F3-3). Top-level `case.yaml` key `audit_profile` ∈ {`exact`, `standard`}; **absent
means `exact`**, any other value is a `DataError`. It sets the thresholds of exactly four recomputation checks, all
measured in unscaled MW or MWh: `balance` (check 1), `storage.soc_recompute` (check 8), `kvl.recompute` and
`ptdf.recompute` (§7.4a.6).
| Profile | Pass | Warn | Fail | Use |
|---|---|---|---|---|
| `exact` | $\le 10^{-6}$ (or the `bal_residual_mw` / `kvl_residual_mw` key where one exists) | – | $>$ pass | test systems: T1–T4, `pjm5`, random, fixtures |
| `standard` | $\le 10^{-3}$ | $>10^{-3}$ | $>10^{-1}$ | non-toy cases (RTS-GMLC from Gate 4; PJM). $10^{-1}$ MW is $10^{-5}$ of the 8.2 GW RTS peak |
Every other threshold (duality, CS, dual sign, conditioning §6.2, rent and price checks) is the same in both profiles.
Under `standard` the keys `bal_residual_mw` and `kvl_residual_mw` are not fields of the run's tolerance set, so giving
one is a `DataError` (§7.4a.1 rule; one source per threshold). Output: under `standard` the four rows carry
`tolerance` = the warn threshold and `detail` gains the suffix `; audit_profile=standard warn>0.001 fail>0.1` (format of
the conditioning rows); under an explicit `exact` the suffix is `; audit_profile=exact`; with the key **absent** the rows are
byte-identical to F-0.3. The key enters the fingerprint config only when present (absent stays absent, §7.4a.9), so
T1–T4 and `pjm5` keep their outputs; it is an F-0.4 input (requires `formulation_version: F-0.4`, §7.4a.9).

### 3.1 Build certificates, build ranges and linearity (F-0.6; gate-5b.md §4, §9; DECISIONS 77, 79, 81)
Checks 1–8 show that the solved LP is self-consistent. A self-consistent LP passes zero-profit by construction, so the
certificates recompute **both sides from case data** (the principle of check 8): the cost side $C^{data}_r$ from
`resources.csv`/`finance.csv` (or `cfix_override`) with the audit's **own** annuity code — the §5.2 formulas re-coded in
`capex.audit.build_cert`, which never imports `capex.econ` — and the rent side from unscaled duals times availability
$A_{r,p,t}$ read from the case's period tables (after `ts` aggregation and rescale, §7.1.6), never from matrix
coefficients. With `reserves.enabled: on` the rents, C5 and C6 take the §7.3.7 forms (reserve revenue, ramp rent, ORDC step rent). Emitted for every case declaring `formulation_version: F-0.6`; absent for earlier versions (A10).

**Columns judged.** Every candidate column: $x_r$ ($r\in\mathcal R^{TH}\cup\mathcal R^{VRE}$, unit \$/MW-yr), and for
candidate storage $x^P_r$ (\$/MW-yr) and $x^E_r$ (\$/MWh-yr) separately, or — when $\underline\delta_r=\overline\delta_r=\delta$
— the combined column $x^P_r+\delta x^E_r$ in \$/MW-yr (check 5's combined test). Status from the unscaled primal, with
$\epsilon_x=10^{-3}$ MW (MWh): `at_zero` $x\le\epsilon_x$; `at_max` $x\ge X^{max}-\epsilon_x$; `interior` otherwise.
*Ties at zero (F-0.7 amendment 3, DECISIONS 100; G6-9a `rts_gmlc_x_pre15`).* An `at_zero` candidate whose effective rent equals
its cost within the C2 tolerance (reduced cost 0) is a dual-degenerate **tie**: C3 holds with equality, and another optimum may
build it at the same $Z$. A negative control ("$Z^{inv}=0$ with every reduced cost $\ge0$", gate-5b.md §2) is a statement about the
optimum found: it passes on $Z^{inv}=0$ and C3, and the evidence names each tie candidate. Whether any optimum builds a tie
candidate is answered only by its build range (`audit.build_range`), never by the point.
Rents: $R_r=\sum_pw_p\sum_tA_{r,p,t}\rho_{r,p,t}$ (gen); $R^P_r$, $R^E_r$ per §3 (linked storage: $R^E_r=\sum_j\rho^E_{r,j}$
from `st_link_hi`, §7.2).

| Id | Certificate | Rule | Pass |
|---|---|---|---|
| C1 | strong duality (check 2) **and** the solver's own dual objective | $\lvert Z^{dual}_{solver}-Z^{primal}\rvert/\lvert Z\rvert$, both on the LP objective (no $Z^0$); the solver's own gap: HiGHS `info.primal_dual_objective_error` (relative, so no unscaling; the highspy binding of `getDualObjectiveValue` returns no value). An adapter that exposes none writes `info: not exposed` | rel $\le10^{-7}$ |
| C2 | zero-profit, interior | $\lvert R-C^{data}\rvert/C^{data}$ per judged column | $\le10^{-6}$ `exact`; $\le10^{-5}$ `standard` |
| C3 | rent vs cost at a bound | `at_zero`: $R\le C^{data}(1+10^{-6})$; `at_max`: $R\ge C^{data}(1-10^{-6})$; storage at $P=E=0$ is dual-degenerate (check 7): the interval is tested, never a point | as stated |
| C4 | cost recompute | $\lvert C^{data}-C^{LP}\rvert/C^{data}$, $C^{LP}$ = the column's objective coefficient unscaled by $k_C$ and the column scale (§6.1) | rel $\le10^{-9}$ |
| C5 | revenue identity (check 6) from case data | per candidate: $\sum_pw_p\sum_t(\pi-MC^{data})g = R\,K$; storage $\sum w[\pi(d-c)-VOM\,d]=R^PP+R^EE$; $MC^{data}=HR\,\phi+VOM$ from case tables | rel $\le10^{-6}$ of $\max(1,\lvert R\,K\rvert)$ |
| C6 | money closure (Schweppe et al. 1988) | $\sum_{z,p,t}w_p\pi D = Z^{LP} + \sum_{r\,exist}(R_rK^0_r + R^P_rP^0_r+R^E_rE^0_r) + \sum_{r\,\text{at\_max}}(R_r-C^{data}_r)X^{max}_r + CR + BR$; $CR=\sum w\sum_l\mu f$ (congestion rent, §7.4a.5 under `dcpf`), $BR=\sum w(\pi-\text{VOLL})u$ (blackout rent, nonzero only where $u=D$); each term written to `build_cert_summary.csv` | rel $\le10^{-7}$ |
| C7 | solver status and infeasibility | status `Optimal`; HiGHS `max_primal_infeasibility`, `max_dual_infeasibility` (scaled, the units the tolerances act on, §6.2) recorded | $\le10^{-7}$ each |
| C8 | full-chronology dominance (cross-run; verifier evidence, not a health row) | $Z_{FY(n^*)}\ge Z_{X0}(1-10^{-7})$ | no violation |
| C9 | reduced-cost recompute | $s^{recomp}=C^{data}-R$ (storage: check 5's formulas with the duration duals) vs the solver's column dual $s^{solver}$ unscaled | abs $\le10^{-6}C^{data}$ |

**Output `build_cert.csv`** (one row per judged column): `resource_id`, `zone`, `tech`, `column` (`x`\|`xP`\|`xE`\|`xP+dxE`),
`x`, `x_max`, `status`, `c_data`, `c_lp`, `rent`, `s_solver`, `s_recomp`, `rel_gap` (C2 interior, else C3 margin), `pass`
(all of C2/C3/C4/C9 for the row). **`build_cert_summary.csv`**: one row per run-level term of C1, C6, C7 (`term`, `value`,
`unit`). **Health rows** (family `build`; hard fail): `build.dual_objective` (C1), `build.zero_profit_data` (C2),
`build.bound_rent` (C3), `build.cost_recompute` (C4), `build.revenue_identity_data` (C5), `build.money_closure` (C6),
`build.solver_infeas` (C7), `build.reduced_cost` (C9), `build.linear` (L1). A run with no candidate column writes the
column-level rows as `pass` with detail `no candidates`.

**L1 linearity (DECISIONS 77).** Every LP handed to a solver has no integer column: the adapter passes no integrality
vector, and `build.linear` checks the HiGHS model's `integrality_` is empty (or all continuous) on every F-0.6 run. Any
integer or binary column anywhere is a `ModelError` raised before the solve, whatever the case version.

**Build ranges — switch `audit.build_range`** (F-0.6 input; values `off` (default, key absent) \| `on` \| a non-empty list
of tech names; audit-only, not a feature block, so no complexity-ledger row). Where builds are non-unique (e.g. P15
batteries at 0 with zero reduced cost), compare ranges, not points. After the main audit, per tech group $k$ (`resources.tech`;
all techs with a candidate column under `on`, the listed ones otherwise; storage gets a `mw` and a `mwh` group), solve two
auxiliary LPs on the same constraints: $\min$ and $\max\sum_{r\in k}x_r$ subject to one added row
$c^\top x\le Z^{LP*}(1+\varepsilon)$, $\varepsilon=10^{-6}$ (LP objective, scaled units, no $Z^0$). Same solver and options; the
main run's outputs are written before, and never changed by, the auxiliary solves. **Output `build_range.csv`**: `tech`,
`measure` (`mw`\|`mwh`), `x_star`, `x_min`, `x_max`, `width`, `unique` (width $\le10^{-3}\sum_r x^*_r$ over all candidate
MW), `status_min`, `status_max`, `z_star`, `eps`. A non-optimal auxiliary status writes NaN bounds and the health row
`build.range_solve` (warn). The key enters the fingerprint config only when present (absent stays absent, §7.4a.9), so with
it absent every output is byte-identical to the same case without it. Use (gate-5b §4): toys and X(n\*) of each X-family
case; on X0 only for techs failing Q3.

**F-0.6 amendment 1 — §3.1 clarifications (G5b-7, DECISIONS 85; ratify DECISIONS 82–83, code already conforms unless noted).**
1. *Effective rent.* For candidate storage judged as separate `xP`/`xE` columns with a one-sided or unequal duration bound,
   the duration duals carry rent between power and energy, so C2/C3 judge the **effective rent** $R^{eff}=C^{data}-s^{recomp}$
   (check 5's formulas with the `st_dur_*` duals); $R^{eff}=R$ for generators, the combined column and storage without
   duration rows. Column `rent` stays the raw $R^P$ / $R^E$. `rel_gap` is $\lvert R^{eff}-C\rvert/C$ (`interior`),
   $(R^{eff}-C)/C$ (`at_zero`) and $(C-R^{eff})/C$ (`at_max`), so a positive margin above $10^{-6}$ fails C3.
2. *C3 on the solver's dual point.* "The interval is tested, never a point" means no **unique** rent is asserted. Testing the
   solver's own dual point is sufficient and exact: at an optimal basis the reduced cost is dual-feasible ($s\ge-tol$), so the
   point passes whenever the interval condition holds, and a failure means the dual is not optimal.
3. *C9 primal leg.* `build.reduced_cost` also checks $x^E-\overline\delta x^P\le0$ and $\underline\delta x^P-x^E\le0$ on the
   primal (relative to $\max(1,x^E)$), because dropping the `st_dur_*` rows (M22) leaves the dual recompute consistent.
4. *C6 at-max term* is written $-s^{recomp}X^{max}=(R^{eff}-C)X^{max}$; π in C5/C6 is the audit's unscaled economic price.
5. *Build-range cap row* is $c^\top x\le Z^{*}+\varepsilon\lvert Z^{*}\rvert$ (valid for $Z^*<0$). The auxiliary solves run
   inside the audit after every main hook and before any output is written; the main canonical tables are identical with
   and without the key, except that `health.csv`/`health_report.md` gain the one row `build.range_solve`. YAML `true`/`false`
   read as `on`/`off`. A listed tech with no candidate column is a `DataError` **at load** (code follows in G5b-7-fix1; it is a
   `ModelError` after the solve today, which wastes an X0 solve).
6. *Scope of a range.* A range is per tech **over all zones**. It does not bound per-zone placement, which is degenerate when
   candidate costs are equal across zones and the network does not bind on price (F5b-1b-2: equal zone prices, tech totals
   unique, zone split 685–1,125 MW apart between two optimal solvers). Per tech-zone builds are reported, never judged as
   points; the gate-5b §6 per tech-zone comparison uses the verifier's own per tech-zone range.
7. *Status strings.* Written statuses (`run.json` `status`, C7, `status_min`/`status_max`) are the adapter's values `Optimal`,
   `Infeasible`, `Unbounded`, `Primal infeasible or unbounded`, `Other`; the upper-case names of §7.4a.7's status map
   (`OPTIMAL`, …) name the same map entries. No other spelling is valid.

**F-0.7 amendment 1 — build-range solve route (G6-5, C6-1, DECISIONS 97; audit-only, no LP, output-schema or version change).**
The auxiliary LPs, their cap row, $\varepsilon$, the groups (one per tech and measure, summed over all zones; item 6 above) and
`build_range.csv` are unchanged. Only how the extremes are reached changes ("same solver and options" above is replaced by 1–3):
1. *Bound-implied extremes.* $x^*$ lies on the capped face, so when every column of group $k$ sits at its lower bound
   ($|x^*_r-\underline x_r|\le10^{-9}\max(1,|\underline x_r|)$, scaled units) $x^{min}_k=\sum_r\underline x_r$ exactly, and the
   same with upper bounds for $x^{max}_k$. That extreme is written without a solve, status `Optimal`.
2. *Warm start.* The remaining extremes are solved in order (groups sorted by (tech, measure), min before max) on **one**
   HiGHS instance holding the capped LP: only the objective changes between solves. When the main solve left a valid basis,
   the first solve starts from it (cap row basic) and each later one from the previous optimal basis, by **primal simplex**
   (`simplex_strategy=4`, presolve off; the case's other options kept); without a valid basis each solve uses the case options.
   Adapters other than HiGHS solve each extreme cold (route of item 5 above).
3. *Cap.* Each auxiliary solve has HiGHS `time_limit` $=\max(30\text{ s},\,2\,t_{main})$ ($t_{main}$ = main solve seconds). A capped
   solve ends `Other`: NaN bound, health `build.range_solve` warn with "at the time limit" counted in its detail (the recorded
   time-out of gate-6.md §5 C6-1; Q3 is then a point test for that tech).
`build.range_solve` detail: "*g* group(s), 2 extremes each: *a* solved, *b* bound-implied, *c* at the time limit[; non-optimal:
tech/measure, …]". Every extreme of an LP-optimal face is unique as a value, so ranges agree with the cold route within solver
tolerance; the vertex reached may differ (not an output).
*Amendment 3 (G6-10, DECISIONS 100) adds to amendment 1:* (4) `unique` is `False` whenever either bound is NaN (a capped or
non-optimal extreme); (5) `assumptions.md` also records the `audit.build_range` key, so it joins `health.csv`/`health_report.md`
in F-0.6 amendment 1 item 5's list of outputs that differ with and without the key; (6) the cap is never below 30 s in a run, so
a zero time limit (HiGHS ends `Other` at once) arises only in a direct adapter call.

**F-0.7 amendment 2 — `congestion_rent` scale (G6-6, C6-3, DECISIONS 99; audit-only, no LP, output-schema or version change).**
The §7.4a.6 `congestion_rent` residual is divided by the gross size of the identity's terms in the rent component-hour,
$\max(1,\sum_{n\in C}\lvert\pi\,\text{inj}\rvert,\sum_{l\in C}\lvert\mu f\rvert)$, instead of $\max(1,\lvert\sum\mu f\rvert)$. Reason:
`rts_gmlc_x_nodal` X(4) (73 buses, dcpf) failed on an uncongested hour where $\sum\mu f=4\cdot10^{-8}$ \$/h and
$\sum\pi(-\text{inj})=-3.8\cdot10^{-7}$ \$/h, a cancellation of terms totalling $6.1\cdot10^5$ \$/h (relative round-off $6\cdot10^{-13}$).
Tolerance key and default (`congestion_rent_rel` = 1e-7) unchanged; a value can only fall, so no passing case changes status.

---

## 4. Price-setter algorithm

Run on every solve, per $(z,p,t)$, using unscaled primal and economic duals. Requires a
**basic (vertex) solution**. Solver config therefore forces it: HiGHS `solver=simplex`,
`simplex_strategy=1` (dual), `presolve=on` by default since Gate 7 (D7-1, DECISIONS 101(6), 102(2), 103; was `off` through Gate 6,
DECISIONS 25). Presolve changes which degenerate vertex is returned, never $Z$, prices of non-degenerate hours or health: with it on,
T3a's Peaker reduced cost reads 0 instead of 40,500 (the Peaker is unbuilt and dual-degenerate; rent ≤ cost holds with equality),
and T2a/T2b pick another optimal storage schedule. A test that judges one particular degenerate vertex (T3a's 40,500, the T5b_vres
store-at-bound ties of F5b-1a-1, the F-0.5 identity of that case, scaled-vs-unscaled dual equality on a degenerate toy) sets
`presolve=off` explicitly; every other test and every case runs the default. If IPM is chosen, `run_crossover=on` is mandatory. The
adapter reports `basis_valid`; audit rejects a solution without a valid basis (IPM without
crossover makes every unit look marginal). Solver choice and options enter the fingerprint (§8.10).
**Solver options (F-0.6, gate-5b.md §8 solver matrix).** `case.yaml` `solver: {name, options}` merges `options` over
the defaults above (dual simplex, presolve on, crossover on, `parallel` off, 1 thread); every option enters the
fingerprint. An F-0.6 case may set only `solver`, `simplex_strategy`, `presolve`, `run_crossover`, `parallel`, `threads`,
`ipm_optimality_tolerance`, `primal_feasibility_tolerance`, `dual_feasibility_tolerance` (a YAML boolean for `presolve`,
`run_crossover` or `parallel` — an unquoted `off`/`on` — is read as the string "off"/"on"; an option value HiGHS rejects is a
`SolverError`, never a silent fall-back to the HiGHS default; G7-1, DECISIONS 103; any other key is a `DataError`;
earlier versions keep the pass-through). **Reading of gate-5b §8:** its matrix labels S1 "dual simplex, presolve on
(default)", but the model default was presolve **off** (DECISIONS 25) through Gate 6. So S2 (presolve off) was the default
and the baseline of the solver matrix and the scaling runs of Gates 5b–6; S1 (presolve on) was a candidate change judged by the §8 rule
(≥ 1.5× on every run, C1–C9 pass, UNEXPLAINED = 0, builds inside the default's ranges) and adopted only by the owner. The owner
adopted it for Gate 7 (DECISIONS 101(6)) after the goldens/health rerun (D7-1, `reports/g7-1-presolve-rerun.md`). A run that ends without a valid basis (IPM with
`run_crossover=off`, `solver=pdlp`) is a **timing record**: `run.json` `valid=false`; balance, strong duality, C1, C4, C7
and conditioning run; basis-dependent checks (price-setter, CS, C2/C3/C9, zero-profit) write `skipped: no basis`; never
judged against build or price tolerances. (Amendment 1, DECISIONS 84(1)–(2) ratified: the skipped rows are `basis_valid`,
`price_setter.basis`, `comp_slack`, `zero_profit`, C2, C3, C9, status `skipped`, NaN value; `dual_sign`,
`revenue_identity`, `storage_reduced_costs`, C5 and C6 still run and are reported, never judged, on a timing record. Only the
keys of `solver.options` are validated; `random_seed` is a fixed default, not a case option.)

Tolerances: $tol_q = \max(10^{-3}\text{ MW}, 10^{-6} K_r)$; $tol_\pi = \max(0.01\ \$/\text{MWh}, 10^{-5}|\pi|)$.
"Interior" means strictly inside bounds by more than $tol_q$.

Under `tx.model = dcpf`, Step 0 and the candidate domain of Step 1 are replaced by §7.4a.7 (electrical islands,
bus-local classes, `CONGESTION_LOOP`); the class conditions, price checks and Outputs below are unchanged.

**Step 0 — price islands.** Build graph on zones; connect $o(l), e(l)$ if
$|\pi_{o(l)}-\pi_{e(l)}| \le tol_\pi$. Connected components are islands $\mathcal I$. Check: every
link with $|\Delta\pi| > tol_\pi$ is at the bound in the low→high price direction and
$|\mu_l - \Delta\pi| \le tol_\pi$; else flag `LINK_INCONSISTENT`.

**Step 1 — candidates in the island** (all zones $z' \in \mathcal I(z)$), in this order; every
match is recorded, the first class matched is the *primary* class:

| Class | Condition | Price check |
|---|---|---|
| `VOLL` | $u_{z',p,t} > tol_q$ and $u < D - tol_q$ | $\lvert\pi-\text{VOLL}\rvert\le tol_\pi$ |
| `VOLL` / sub-tag `BLACKOUT` | $u_{z',p,t} \ge D - tol_q$, $D>tol_q$ (`use_ub` binding; total blackout) | $\pi \ge \text{VOLL} - tol_\pi$ and $\lvert \pi - \text{VOLL} - \mu^{use}\rvert \le tol_\pi$, $\mu^{use}=-s_{use}/w_p$ |
| `MARGINAL_UNIT` | $r$ with $tol_q < g < A K - tol_q$ | $\lvert\pi - MC_r\rvert \le tol_\pi$ |
| `STORAGE_DIS` | $d$ interior, `st_pwr` slack | $\lvert\pi - VOM - v/\eta^d\rvert \le tol_\pi$ |
| `STORAGE_CH` | $c$ interior, `st_pwr` slack | $\lvert\pi - \eta^c v\rvert\le tol_\pi$ |
| `TIE_AT_BOUND` | $r$ at a bound with $\lvert MC_r-\pi\rvert\le tol_\pi$ | (same) |
| `CAPACITY_RENT` | none of the above; every resource in the island with $MC<\pi - tol_\pi$ is at cap; at least one resource at cap with $\rho>tol_\pi$ | $\max MC_{\text{at cap}} - tol_\pi \le \pi \le \min(\text{VOLL}, \min MC_{\text{with room}}) + tol_\pi$ |

`CAPACITY_RENT` attribution (amendment 3). Let the **rent set** $S$ be the at-cap resources in
the island with $\rho>tol_\pi$; it is reported in full in column `rent_ids` (sorted ids; empty
for every other class). The **setters** (`setter_ids`, and the hour's attribution in the
summary) are a subset of $S$:
1. if some $r\in S$ has an interior build ($0<x_r<X^{max}_r$, i.e. `build_status` = `interior`),
   the setters are all such $r$; sub-tag `INVESTMENT_MARGIN` (the price recovers their capex,
   cf. T1, T3b);
2. else the setter is the $r\in S$ with the largest $MC_r$ (all $r\in S$ with
   $MC_r \ge \max_S MC - tol_\pi$ on a tie); sub-tag `DEGENERATE` (price is not unique: any
   value in the check interval is optimal; reported with the interval).
Reason: on a real fleet almost every unit is at cap in a scarcity hour, so attributing the hour
to all of $S$ would count nuclear and coal as price-setters in the marginal-fuel shares. The
class's condition and price check are unchanged. Units attributed outside zone $z$ get
the flag `IMPORT` plus the list of binding links on the island boundary (`CONGESTED`).

**Storage at a power bound (F-0.6 amendment 1, DECISIONS 85; F-0.6 cases only, earlier versions unchanged by A10).**
`STORAGE_DIS`/`STORAGE_CH` need `st_pwr` slack, and `TIE_AT_BOUND`/`CAPACITY_RENT` read only generators, so a store that
discharges at its full power $P_r=P^0_r+x^P_r$ in a price-setting hour matched no class (`T5b_vres`: 30 of 72 hours, each
with $d=P$ and $\pi=v/\eta^d$ exactly — a tie, not an error; finding F5b-1a-1). Define the storage costs
$k^{dis}_{r,p,t}=VOM_r+v_{r,p,t}/\eta^d_r$ and $k^{ch}_{r,p,t}=\eta^c_r v_{r,p,t}$ and "at power bound"
$c+d\ge P_r-tol_q$ ($tol_q$ on $P_r$). Then, in an F-0.6 case:
- `TIE_AT_BOUND` also matches storage $r$ at power bound with $d>tol_q$ and $\lvert\pi-k^{dis}\rvert\le tol_\pi$ (setter
  cost $k^{dis}$), or with $c>tol_q$ and $\lvert\pi-k^{ch}\rvert\le tol_\pi$ (setter cost $k^{ch}$).
- `CAPACITY_RENT`: storage at power bound with $d>tol_q$ is **at cap** with cost $k^{dis}$ and power rent
  $\rho^P_{r,p,t}=\pi-k^{dis}$ (the stationarity of $d$ with `st_pwr` binding). It enters `lo` ($\max$ cost at cap), the
  rent set $S$ when $\rho^P>tol_\pi$, and the setters by rule 1 when $x^P_r$ is interior (`INVESTMENT_MARGIN`), else by rule 2
  with its cost $k^{dis}$. Storage never counts as a resource **with room**: an idle or part-loaded store is bounded by its
  state of charge, not by spare capacity, so it neither violates the class condition nor enters `hi`.
- Pools: generators first, then storage, each in `resources.csv` order (List cells). `setter_tech`/`setter_fuel` of a store
  are its `tech` and `storage`, as for `STORAGE_DIS`.
No new class and no change to the class order; A8 unchanged ("no hourly class"). Expected effect: `T5b_vres` UNEXPLAINED
30 → 0 with unchanged prices; other F-0.6 cases with storage may list a store in `all_classes`/`setter_ids` of hours that
already matched, and an hour's `primary_class` may change wherever the newly matched store class comes earlier in the §4
class order than the class it had before — e.g. on `T5b_vres` 24 hours move `CAPACITY_RENT`(pv) → `TIE_AT_BOUND`(store)
besides the 30 `UNEXPLAINED` hours (G5b-8 wording fix, DECISIONS 92; pinned by `tests/gate5b/test_fix2a.py`). Prices never change.

**Step 2 — unexplained.** If no class matches, or the matched class fails its price check,
the zone-hour is `UNEXPLAINED`. Health check: count of `UNEXPLAINED` must be 0.

**Outputs** per $(z,p,t)$: primary class, setter resource id(s), tech/fuel, setter zone,
$\pi$, setter cost, residual $\pi - \text{cost}$, island id, binding links. **Setter cost** is the
cost term of the class's price check, so `residual` is within $tol_\pi$ of 0 for every explained hour except
`BLACKOUT` and `CAPACITY_RENT`: `MARGINAL_UNIT`/`TIE_AT_BOUND` $MC_r$; `STORAGE_DIS` $VOM_r + v_{r,p,t}/\eta^d_r$
(not $VOM_r$ alone); `STORAGE_CH` $\eta^c_r v_{r,p,t}$; `VOLL` VOLL; `BLACKOUT` VOLL (residual $=\mu^{use}\ge0$);
`CAPACITY_RENT` the interval's lower end $\max MC_{\text{at cap}}$ (residual = scarcity rent), with the interval
reported in `price_lo`/`price_hi` (this does not change with the setter subset). Several setters (other
classes): mean of their costs.

**`TIE_AT_BOUND` interval (F-0.10 amendment 1, G9-2-fix1, finding F9-2-1; F-0.10 cases only, earlier versions unchanged by A10).**
A tie hour is a kink of the hour's supply curve: no unit is interior, so the price is not unique (load exactly 100 MW on a 100 MW
unit at 20 \$/MWh followed by one at 80: every $\pi\in[20,80]$ is optimal). In an F-0.10 case a zone-hour whose primary class is
`TIE_AT_BOUND` writes in `price_lo`/`price_hi` the same interval as the `CAPACITY_RENT` price check, over the hour's island:
$lo=\max MC_{\text{at cap}}$, $hi=\min(\text{VOLL},\min MC_{\text{with room}})$, "at cap", "with room" and storage as in the
`CAPACITY_RENT` row and "Storage at a power bound" (with reserves on, the §7.3.9 reading and reserve terms). The tie unit itself is
at cap (it enters $lo$) or at zero with room (it enters $hi$), so its cost lies in the interval. Rules:
1. Both cells are written only if both ends are finite and $lo-tol_\pi\le\pi\le hi+tol_\pi$; otherwise both stay empty and the
   hour counts as unique (§4.1 takes the solver price). $lo=hi$ is written as it is (a unique price).
2. `setter_cost` stays $MC_r$ (residual within $tol_\pi$ of 0), `flags` gain nothing (no `DEGENERATE`), so the scoreboard C2
   midpoint rule (benchmarks, "Degenerate hours") and every other class are unchanged; only §4.1 reads the new cells.
3. Under `tx.model = dcpf` (§7.4a.7) the interval is written only in uncongested component-hours, where the component is the
   island; a bus-local tie in a congested component-hour keeps empty cells (its price is tied to other buses through the network,
   so a bus interval would be too wide).
4. Other classes keep their cells: `MARGINAL_UNIT`, `STORAGE_DIS`/`STORAGE_CH` (given $v$) and `VOLL` have a unique price;
   `BLACKOUT` keeps the VOLL reading; `RESERVE_ORDC` energy hours keep §7.3.9; `CONGESTION_LOOP` keeps §7.4a.7.
The interval is an hour-by-hour outer bound like every §4.1 end (an interior build's rent ties its kink hours together). Further column `rent_ids` (the `CAPACITY_RENT` rent set $S$, else empty). Aggregate: share of
weighted hours ($\sum w_p$) by marginal fuel/tech per zone — the IMM comparison metric.
Ties between several marginal units split the hour equally among them; a `CAPACITY_RENT` hour is split
equally among its setters only (not among all of `rent_ids`).
**List cells** (amendment 2 of F-0.3; ratifies the Gate-2 code, which `transport` byte identity freezes): items joined by
`,` with no spaces. `setter_ids`: local classes in the row order of the class's pool (generators, or storage, in
`resources.csv` order; unserved energy as `unserved:<zone>` in `zones.csv` order); `CONGESTION_LOOP`: grouped by bus in
`zones.csv` order, by id within a bus (= row order of `price_setter_loop`). `setter_tech`, `setter_fuel`, `setter_zone`,
`rent_ids`: distinct values, sorted lexicographically. `binding_links`: `links.csv` row order. `all_classes`: evaluation
order, total blackout written `VOLL:BLACKOUT`. `flags`: `UNEXPLAINED`, then `DEGENERATE` or `INVESTMENT_MARGIN`, `BLACKOUT`,
`IMPORT`, `CONGESTED`, `LINK_INCONSISTENT`. `island_id` (integer): `transport` — 0-based label of the hour's price island
(connected-component label, per hour); `dcpf` — $k$ of electrical island `i`$k$ (§7.4a.2).

**Reserves on (F-0.10):** §7.3.9 adds the class `RESERVE_ORDC` between `TIE_AT_BOUND` and `CAPACITY_RENT`, reads "at cap" and "with room" with priced
awards, and widens the `CAPACITY_RENT` interval by the reserve value of a freed MW. Off: this section unchanged.

Later classes (inserted before `CAPACITY_RENT`, by gate): `LOSS_HURDLE` (G10: island test becomes
$\pi_e = \pi_o(1+\lambda_l)+h_l$), `UC_COMMIT` / `RAMP` (G11: unit with interior commitment, or
binding ramp row whose dual explains $\pi - MC$), `POLICY` (G12: $MC$ includes REC/CO$_2$ terms).

### 4.1 Price ranges in non-unique hours (F-0.10; carry M8-7, gate-9.md §7; reporting only)
Hours whose price is not unique carry an interval in `price_setter` (`price_lo` < `price_hi`), and the solver returns one point of it. Every run therefore
reports, next to each mean price, the annual mean at three points, per zone (and model year):
$$\bar\pi^{x}_z=\frac{\sum_pw_p\sum_t\pi^x_{z,p,t}}{\sum_pw_p\,\lvert\mathcal T\rvert},\quad x\in\{lo,\,solver,\,hi\},\qquad \pi^{lo},\pi^{hi}=\text{the interval ends where }\texttt{price\_lo}<\texttt{price\_hi},\ \text{else }\pi .$$
- Written to `run.json` key `price_range` (non-canonical, so A10 holds): per zone (year) `mean_lo`, `mean_solver`, `mean_hi`, `hours_nonunique` (weighted h/yr); with reserves on the
  same for each (product, area) from `reserve_price_setter`. An infinite end is written as `null` and counted. **Where the means are printed** (F-0.10 amendment 1): only `run.json` carries them; no canonical file
  (CSV, `health_report.md`) does, so A10 holds. Every reader that shows a mean energy or reserve price from a run — the gate judge and evidence tables
  (G9-9 on) and the results-tab export (`scripts/export_dashboard.py`) — prints `mean_lo` / `mean_hi` beside it from `run.json`, or says that the run has no `price_range` record.
- Shape (G9-2): `price_range` is a list of records, one per zone (per `year` and zone in a multi-year run), from the run's `price_setter` table
  (empty without one). The (product, area) records follow with `reserve_price_setter` (G9-6).
- ⚠ The ends are hour-by-hour bounds taken together. They need not be one dual solution: with an interior build the annual rent fixes the **sum** over its kink hours. Read the range as an outer bound.
- Test: on the GenX plain example the ME range contains both 31.40 and 34.21 \$/MWh. If its non-unique hour has no interval in `price_setter`, that is a finding, not a reason to widen the rule.

---

## 5. Dollar-year, real terms, single annualization function

### 5.1 Real-terms rules
- Every cost input carries `dollar_year` (and the provenance fields of `docs/data-sources.md`).
  A cost without a dollar year is a load error.
- Model base dollar year $B$ (config, e.g. 2024). Conversion:
  $C^{(B)} = C^{(y)} \cdot \text{DEF}(B)/\text{DEF}(y)$, deflator series **BEA GDP implicit price
  deflator, annual (NIPA Table 1.1.9)**, `source_id = bea_gdpdef`, vintage recorded. Sub-annual
  series (daily gas, hourly LMPs used as benchmarks) are deflated with the annual value of
  their calendar year (monthly interpolation optional, switch `deflate.monthly`).
- All model costs, prices and outputs are real $B$. Nominal values exist only at the
  ingestion boundary and in reports that explicitly label them nominal (e.g. futures comparison).
- Discount/financing rates are **real**. If a nominal rate $i$ is supplied with inflation $\pi^e$:
  $r = (1+i)/(1+\pi^e) - 1$ (Fisher). Conversion happens once, in the same module as §5.2.
- One deflation function `capex.econ.to_base_dollars(value, dollar_year)` and one
  annualization function (below). No other code path deflates or annualizes; the verifier
  adds a static check that no `(1 + r) **`-style annuity math appears outside `capex/econ.py`.

### 5.2 `capex.econ.annualize`
Inputs: overnight cost $I$ (base $ per MW or per MWh), real WACC $r$, economic life $n$ (yr),
optional construction spend profile $(\phi_1,\dots,\phi_L)$, $\sum\phi_k=1$, $\phi_k$ = share spent in
year $k$ before COD ($k=L$ is the last year), optional multiplicative project-finance factor
$\text{PFF}$ (DECISIONS 22: ATB-style is the default, below).

$$\text{CRF}(r,n) = \begin{cases} \dfrac{r(1+r)^n}{(1+r)^n-1} & r \ne 0\\[4pt] 1/n & r=0 \end{cases}
\qquad
\text{IDC factor } \kappa = \sum_{k=1}^{L}\phi_k(1+r)^{L-k+0.5}\ \ (\kappa=1 \text{ if no profile})$$
$$\text{ANN}(I) = I\cdot \kappa\cdot \text{PFF}\cdot \text{CRF}(r,n)\qquad[\$/\text{MW-yr}]$$
Mid-year spending convention.

**Project finance factor (DECISIONS 22).** `finance.mode ∈ {atb_pff (default), simple_crf}` per finance class
(`finance.csv`). `simple_crf`: $\text{PFF}=1$. `atb_pff` (NREL ATB method): 
$$\text{PFF} = \frac{1 - T\cdot \text{PVD}}{1-T},\qquad \text{PVD} = \sum_{k=1}^{M} \frac{m_k}{(1+i)^{k}},$$
$T$ = combined federal+state tax rate, $m_k$ = MACRS depreciation shares for class life $M$ ($\sum m_k = 1$;
half-year convention tables, $M+1$ entries), $i$ = nominal WACC $= f_d\, i_d (1-T) + (1-f_d)\, i_e$; the real WACC for the CRF is
$r = (1+i)/(1+\pi^e)-1$ (Fisher, §5.1). If a class supplies `pff` directly, that value is used and recorded
as `method=assumed`. Both modes are tested; toys use `cfix_override` so neither affects T1–T4. Edge cases: $|r| < 10^{-9}$ uses the $r=0$ branch; require
$n \ge 1$, $r > -1$, $\phi_k\ge0$; raise otherwise. Output is checked: $\text{ANN}\ge I/n$ when $r\ge0$ **and** $\text{PFF}\ge1$ (then $\kappa\ge1$ and
$\text{CRF}\ge1/n$, so the bound holds). The `atb_pff` formula gives $\text{PFF}\ge1$ whenever $\text{PVD}\le1$, i.e. for any
nominal WACC $i\ge0$; only a directly supplied `pff` < 1 (`method=assumed`) can fall below it, and then the check is
skipped, not failed (DECISIONS 32).

Use: $C^{fix}_r = \text{ANN}(I_r) + FOM_r$ (FOM added *after* annualization, never annualized);
storage $C^P_r = \text{ANN}(I^P_r)+FOM^P_r$, $C^E_r = \text{ANN}(I^E_r)+FOM^E_r$; transmission
expansion (G8) and sustaining capex for going-forward costs (G10) use the same function.
The assumptions book prints $I, r, n, \kappa, \text{PFF}, \text{CRF}, C^{fix}$ per resource.

---

## 6. Scaling plan and numerical conditioning check

### 6.1 Scaling
Power scale $k_P = 10^{-3}$ (MW→GW), cost scale $k_C = 10^{-6}$ ($→M$). Scaled variables
$\tilde x = k_P x$; scaled objective $\tilde Z = k_C Z$; scaled cost coefficients $\tilde c = c\,k_C/k_P = 10^{-3}c$
(so $/MWh → M$/GWh and $/MW-yr → M$/GW-yr share the factor). Raw duals unscale with
$S = k_P/k_C = 10^3$ (§3). Optional extra objective factor $s_{obj}$ (default 1) is divided out too.

**Unscaling rule (F-0.4, S4; closes F3-12).** Every column $j$ has a scale $k_j$ ($\tilde x_j=k_jx_j$) and every row $i$ a
scale $k_i$ (the scaled row is $k_i\times$ the I/O row); $\tilde Z=k_Cs_{obj}Z$. Then
$$x_j=\tilde x_j/k_j,\quad s_j=\tilde s_j\,\frac{k_j}{k_Cs_{obj}},\qquad \text{activity}_i=\tilde a_i/k_i,\ \text{slack}_i=\widetilde{\text{slack}}_i/k_i,\quad y_i=\tilde y_i\,\frac{k_i}{k_Cs_{obj}}.$$
MW/MWh columns and rows have $k=k_P$ (factor $S/s_{obj}$, as §3). The angle columns `theta` and the rows `ref_angle` have
$k=k_\theta=1$ (rad, unscaled, §7.4a.2): $\theta$ reduced cost $=\tilde s_\theta/(k_Cs_{obj})$ (\$/rad-yr), `ref_angle`
activity and slack in rad, dual $\tilde y/(k_Cs_{obj})$. All four are 0 at every optimum, so no output changes; the rule
makes them correct in `duals_raw` when a mutation or a non-optimal basis makes them nonzero. Implementation of "no output
changes": `duals_raw` lists `theta` reduced-cost rows (label `theta`, $\$$/rad-yr) only where nonzero; `ref_angle` rows are
listed as every row family is (activity/slack in rad).

Typical scaled magnitudes (PJM-size, $w_p\in[1,40]$; toys $w\le122$, same bounds hold within $\times4$):
| Item | Range |
|---|---|
| matrix: balance/flow/storage coefficients, $\eta$, $1/\eta$, $A$ | $10^{-3}$ … $1.2$ |
| matrix: DC power flow $k_P b_l$ (GW/rad, $\theta$ unscaled) or PTDF (dimensionless) (§7.4a.2, Gate 3+) | $10^{-3}$ … $10^{2}$ (`pjm5`: 3.3–15.6) |
| matrix: duration coefficients $\overline\delta$ (≤ 1000 h for seasonal) | up to $10^3$ |
| objective: $w_p MC$ | $10^{-4}$ … $10$ |
| objective: $w_p\text{VOLL}$ (VOLL ≤ 10 000 $/MWh) | ≤ $4\times10^2$ |
| objective: $C^{fix}$ | $10^{1}$ … $10^{3}$ |
| RHS: demand, existing capacity (GW) | $10^{-3}$ … $2\times10^2$ |

Rules: (a) weights live in the objective only, never in rows; $w_p\ge1$ (§1.2).
(b) Availability/CF values $< 10^{-3}$ are set to 0 at build and counted in the assumptions
book. (c) No big-M: unlimited bounds are $+\infty$, never $10^9$. (d) VOLL enters only the
objective (and later the price-setter check), never a row. (e) Zero-cost VRE is not perturbed
(perturbations corrupt price-setter attribution). The one perturbation in the model is the reserve tie-break cost of §7.3.16 B (owner, DECISIONS 157): it sits on awards
only, never on energy, is reported apart from every cost, and moves an energy price by less than $tol_\pi/2$.

### 6.2 Conditioning check (`capex.audit.conditioning`, every solve)
Reports on the scaled LP: rows, cols, nnz; min/max $|a_{ij}|$ over nonzeros and ratio;
min/max nonzero $|c_j|$, $|b_i|$, finite $|\text{bounds}|$ and ratios; count of coefficients below
$10^{-6}$; after solve: max primal and dual infeasibility (scaled: the units the solver's tolerances act on),
max `bal` residual (unscaled MW), solver status, iteration count, whether crossover ran.
| Metric | Warn | Fail |
|---|---|---|
| matrix ratio $\max|a|/\min|a|$ | $>10^6$ | $>10^9$ |
| objective ratio | $>10^8$ | $>10^{11}$ |
| RHS ratio $\max|b|/\min|b|$ (nonzero finite row bounds) | $>10^6$ | $>10^9$ |
| largest finite variable bound $\max|l_j|,|u_j|$ (absolute, scaled units) | $>10^5$ | $>10^7$ |
| max primal or dual infeasibility (scaled) | $>10^{-7}$ | $>10^{-5}$ |
| max `bal` residual (unscaled MW; Gate 1 toys require $\le10^{-6}$, §3) | $>10^{-3}$ | $>10^{-1}$ |
A **fail** marks the run invalid in the fingerprint; a warn is listed in the health report.
Definitions (DECISIONS 32). Ratios and minima use nonzero finite magnitudes only; $\pm\infty$ bounds are skipped. The bound
metric is a magnitude, not a ratio: it flags big-M-style bounds (rule (c)); the smallest nonzero bound is reported only.
Primal infeasibility = max violation of scaled row and column bounds; dual infeasibility = max of the scaled stationarity
residual $|c - A^\top y - s|$ and any dual-sign violation. Scaled is used because the solver's feasibility tolerances
($10^{-7}$) act there; the unscaled physical check is the `bal` residual row. Note: a $10^{9}$ MW bound is $10^{6}$ scaled
and only warns; rule (c) still forbids it, and the builder must not rely on this check to catch it.

---

## 7. Gate 5–16 extensions (§7.0–§7.3, §7.4a and §7.9 full spec; the rest sketch)

Each sketch item: equations at sketch level, ablation switch (config key), accuracy risk (⚠). Gate numbers are those of
DECISIONS 43 (renumbered at F-0.5; the sketches were written under the old numbers 7–14).

### 7.0 Multi-year expansion (Gate 7 core, full spec F-0.8, DECISIONS 104; Gate 8 foresight, per-year periods, perpetuity, F-0.9) — `my.*`
Settled inputs: DECISIONS 43, 75(3) (design `docs/drafts/multi-year-design.md` O1–O12), 102 (gate-7.md approved; F7-0-1..3).
Nothing here changes the LP when `my.mode = single` (§7.0.10). Builds stay continuous (DECISIONS 77). §7.0.1–§7.0.10 describe
perfect foresight with shared periods (the default); §7.0.11 (foresight modes) and §7.0.12 (per-year periods) are the Gate 8
variants of the same LP builder, and §7.0.5 carries the F-0.9 `perpetuity` rule.

#### 7.0.1 Switches
| Key | Values (default) | Meaning |
|---|---|---|
| `my.mode` | `single` \| `multi` (`single`) | `single` = the Gate 6 LP (off state) |
| `my.years` | list of int, strictly increasing, $N\ge1$ | model years $y_1<\dots<y_N$; required with `multi` |
| `my.tail_years` | int ≥ 1 (default $\Delta_{N-1}$; default 1 when $N=1$) | span $\Delta_N$ of the last model year |
| `my.discount_rate` | float in $(-1,1)$, real (required with `multi`) | $\rho$; a nominal value is not accepted (convert upstream, §5.1) |
| `my.eoh` | `truncate` \| `perpetuity` (`truncate`) | end-of-horizon rule (§7.0.5); `perpetuity` with $\rho\le0$ is a `DataError`; the coefficient rule depends on the case version (F-0.8 rule in an F-0.8 case, F8-0-5 rule in an F-0.9 case) |
| `my.foresight` | `perfect` \| `myopic` \| `rolling` (`perfect`) | §7.0.11; `myopic` and `rolling` are F-0.9 values |
| `my.foresight_window` | int $k\ge1$; required with `rolling`, a `DataError` with `perfect` or `myopic` (F-0.9) | look-ahead in model years, incl. the decided year; `myopic` ≡ `rolling`, $k=1$ |
| `my.regret` | `on` \| `off` (`on`); valid only with `myopic`/`rolling` (F-0.9) | `on`: also solve the perfect-foresight LP and the evaluation LP (regret, g1 leg iv, g2); `off`: windows only (§7.0.11 item 4) |
| `my.ts` | `shared` \| `per_year` (`shared`) | `shared`: one period set for every year (§7.0.4); `per_year` (F-0.9): §7.0.12, needs `ts.mode = clustered` |
Every `my.*` key other than `my.mode` is a `DataError` unless `my.mode = multi` (sub-switch rule, A1). All `my.*` keys require
case `formulation_version: F-0.8` or `F-0.9` (§7.1.11 rule; `DataError` naming the key otherwise); the keys and values marked F-0.9
and the table `load_hourly_by_year` (§7.0.12) require `F-0.9`. Explicit `my.foresight: perfect` and `my.ts: shared` stay valid in an
F-0.8 case.

#### 7.0.2 Years, spans, discounting (F7-0-1)
- Spans $\Delta_k=y_{k+1}-y_k$ ($k<N$), $\Delta_N$ = `my.tail_years`; $S_k=\{y_k,\dots,y_k+\Delta_k-1\}$; horizon end $T^{end}=y_N+\Delta_N-1$.
- Discount factor of calendar year $\tau$ (base year undiscounted; owner q3, DECISIONS 102(3)): $\text{DF}(\tau)=(1+\rho)^{-(\tau-y_1)}$.
- **`capex.econ.pv_factor(rho, start, span, base)`** $=\sum_{\tau=start}^{start+span-1}(1+\rho)^{-(\tau-base)}$, evaluated as an explicit
  left-to-right sum over $\tau$ starting from 0.0 (so `pv_factor(rho, y1, 1, y1)` is exactly 1.0). It lives in `capex/econ.py` next to
  `annualize`; the static "no annuity math elsewhere" check (§5.1) covers it. No other module computes a discount factor.
- Year multiplier $\omega_k=$ `pv_factor`$(\rho,y_k,\Delta_k,y_1)$; closed form (used only by check (b)):
  $\omega_k=\text{DF}(y_k)\,\frac{1-(1+\rho)^{-\Delta_k}}{1-(1+\rho)^{-1}}$, and $\omega_k=\Delta_k$ at $\rho=0$.
- Under `perpetuity` the last multiplier is $\omega_N=\text{DF}(y_N)(1+\rho)/\rho$ and $T^{end}=\infty$ (§7.0.5); it is evaluated as
  `pv_factor`$(\rho,y_N,1,y_1)\cdot(1+\rho)/\rho$, and `my.tail_years` is not used.
- $\rho$ (system time preference) is separate from each technology's financing WACC $r$ inside `annualize` (§5.2, DECISIONS 22).

#### 7.0.3 Variables, survival, capacity by year (F7-0-3)
- Build columns per vintage $v\in\mathcal Y$: `x[r,v]` ($r\in\mathcal R^{TH}\cup\mathcal R^{VRE}$), `xP[r,v]`, `xE[r,v]` ($r\in\mathcal R^{ST}$),
  $0\le x_{r,v}\le X^{max}_{r,v}$ (MW, MWh) from `candidate_by_vintage.csv`. A build in $v$ is online from the start of $v$.
  Column order: each single-year build column is replaced in place by its $N$ vintage columns in year order.
- Survival: $s_{r,v,y}=1$ if $v\le y<v+L_r$, else 0. $L_r$ = technical life (`resources.tech_life_yr`, default $=n_r$ = `life_yr`).
  Start-of-span rule: a unit alive at the start of $y_k$ counts for the whole span $S_k$ (design O12, ⚠ lumpy when $L_r$ is not a
  multiple of the spans).
- **Capacity-by-year columns (only when $N\ge2$; F7-2-2).** For each candidate resource and year: `K[r,y]` (TH, VRE), `P[r,y]`, `E[r,y]`
  (ST), **free** (no bounds; F7-2-6), objective coefficient 0, appended after all block-0 and earlier-block columns, and one
  accounting row per column:
  $$\texttt{cap\_acc[r,y]}:\quad K_{r,y}-\sum_{v\le y}s_{r,v,y}\,x_{r,v}=K^0_{r,y}\qquad(\text{same for }P,E\text{ with }x^P,x^E,P^0,E^0)$$
  Weight divisor $W=\omega_y$ (an annual row). Every row of every block that uses the capacity expression of a candidate
  ($K^0_r+x_r$, $P^0_r+x^P_r$, $E^0_r+x^E_r$ — `gen_max`, `st_pwr`, `st_emax`, the §7.2 `st_link_hi`/`st_imax` rows, later H2 users)
  uses the year's column instead: e.g. `gen_max[r,y,p,t]`: $g_{r,y,p,t}-A_{r,p,t}K_{r,y}\le0$. Existing-only resources get no column:
  their rows keep $A\,K^0_{r,y}$ on the RHS. `st_dur_lo/hi[r,v]` stay on the build columns, one pair per vintage.
- **$N=1$ (inline form).** With one model year no `K/P/E` column and no `cap_acc` row is created; rows use $K^0_{r,y_1}+x_{r,y_1}$ as in
  Gate 6, so the matrix equals the single-year matrix (T7a).
- Size: columns $\le N\times$ single-year $+\;N|\mathcal R^{cand}|$, rows $\le N\times$ single-year $+\;N|\mathcal R^{cand}|$, nnz $\le
  N\times$ single-year $+\;|\mathcal R^{cand}|N(N+3)/2$, where $|\mathcal R^{cand}|$ counts build columns of the single-year LP
  (`x`, `xP`, `xE`). These are the gate-7.md §4 C7-1 bound 4 numbers.
- Dispatch is per resource, not per vintage (design O8): HR, VOM, η, availability are the same for every vintage.

#### 7.0.4 Per-year rows and data (shared periods)
Every Gate 1–6 row family gets the index $y$ (labels `bal[z,y,p,t]`, `gen_max[r,y,p,t]`, …; dual table §3 per year). With
`my.ts = shared` the period set, weights $w_p$, `block_map` and availability $A_{r,p,t}$ are those of the case for every year
(the `ts.*` transform runs once). Year data change only through:
- demand $D_{z,y,p,t}=\lambda_{z,y}\,D_{z,p,t}$ (`load_by_year.csv`; one factor scales energy and peak alike, F7-2-5); F-0.9: or per-year
  hourly values from the optional `load_hourly_by_year.csv` sampled on the shared periods (§7.0.12 item 4);
- fuel $\phi_{f,y,p,t}=\gamma_{f,y}\,\phi_{f,p,t}$ (`fuel_by_year.csv`), so $MC_{r,y,p,t}=HR_r\phi_{f,y,p,t}+VOM_r$; `mc_override` stays
  constant over years;
- existing capacity $K^0_{r,y},P^0_{r,y},E^0_{r,y}$ (`existing_by_year.csv`; announced and age retirements already applied; VRE
  fleet by year enters here);
- candidate cost and bound by vintage (`candidate_by_vintage.csv`).
Storage is year-cyclic per year (§7.2 `st_link` with $B_{r,y,J+1}=B_{r,y,1}$; cyclic `st_soc` per period and year); **no row
couples state across years** (design O7, check (f)). Network rows (`flow`, §7.4a) are per year with the same link data.

#### 7.0.5 Objective (present value to $y_1$, base-year real \$)
$$\min Z=\sum_{r,v}c_{r,v}\,x_{r,v}+\sum_k\omega_k\big(Z^{var}_{y_k}+Z^{use}_{y_k}\big)\quad\big[+\textstyle\sum_k\omega_k Z^0_{y_k}\ \text{constant}\big]$$
- Investment and FOM coefficient of a build column (storage: $x^P$ with the P part, $x^E$ with the E part):
  $c_{r,v}=a_{r,v}\cdot\text{PVA}_{r,v}+FOM_{r,v}\cdot\Omega_{r,v}$, with
  $\text{PVA}_{r,v}=$ `pv_factor`$(\rho,v,\min(n_r,T^{end}-v+1),y_1)$ (annuity years inside the horizon) and $\Omega_{r,v}=\sum_k\omega_k s_{r,v,y_k}$.
  $a_{r,v}=\text{ANN}(I_{r,v})$ by the single annualization function (§5.2) with the vintage's overnight cost; $FOM_{r,v}$ is the vintage's
  FOM, constant over its life (F7-2-4). With a `cfix_override` for $(r,v)$: $a_{r,v}$ = the override, paid for $n_r$ years, and the
  FOM term is 0 (as in §5.2, the override is the whole annual fixed cost). Deflator factors apply as §5.1.
- With `reserves.enabled: on` (F-0.10) $Z^{res}_{y_k}$ joins the operating terms $Z^{var}_{y_k}+Z^{use}_{y_k}$ here and in every §7.0.11 total (§7.3.6).
- Hourly coefficients: $(\omega_k w_p)\cdot MC_{r,y_k,p,t}$, $(\omega_k w_p)\cdot VOM_r$, $(\omega_k w_p)\cdot\text{VOLL}$ (the product $\omega_kw_p$ is
  formed first). $Z^0_{y}=\sum_rFOM_rK^0_{r,y}+\sum_{ST}(FOM^P_rP^0_{r,y}+FOM^E_rE^0_{r,y})$ (existing units' resources.csv FOM).
- `truncate` (default): annuities after $T^{end}$ are not counted (implicit salvage; design O5).
- `perpetuity`, **F-0.9 rule (F8-0-5, DECISIONS 122(3))**: the last span runs to infinity with $\omega_N$ of §7.0.2, and
  $$\text{PVA}_{r,v}=\begin{cases}\text{DF}(v)\,(1+\rho)/\rho&\text{if }s_{r,v,y_N}=1\ \text{(alive at the start of }y_N\text{: annuity paid for ever from }v)\\
  \texttt{pv\_factor}(\rho,v,n_r,y_1)&\text{if }s_{r,v,y_N}=0\ \text{(dead before }y_N\text{: its full }n_r\text{ annuities, as F-0.8)}\end{cases}$$
  The first case is evaluated as `pv_factor`$(\rho,v,1,y_1)\cdot(1+\rho)/\rho$ (the expression used for $\omega_N$). $\Omega_{r,v}$ is unchanged
  ($\sum_k\omega_ks_{r,v,y_k}$ with the infinite $\omega_N$), and a `cfix_override` is likewise paid for ever. Reading: by the start-of-span
  rule a vintage alive at $y_N$ serves the whole infinite last span, so it is charged as perpetual like-for-like replacement at its own
  annuity; service and cost now have the same length, and with $N=1$ the LP is the single-year LP times $(1+\rho)/\rho$ (T8g).
  ⚠ With $L_r\ne n_r$ this is the single-year convention (one annuity per year of service), not a replacement-chain present value
  $\texttt{pv\_factor}(\rho,v,n_r,y_1)/(1-(1+\rho)^{-L_r})$; the two agree when $L_r=n_r$ (the default).
  **F-0.8 rule (kept only for a case declaring `formulation_version: F-0.8`, so that such a case is byte-identical, A10):** every
  vintage pays $n_r$ annuities ($\text{PVA}$ with span $n_r$). It gives vintages alive at $y_N$ infinite service for finite cost
  (F8-0-5); F-0.8 `perpetuity` results (Gate 7 evidence sensitivity rows) are superseded and must not be quoted.
  `perpetuity` stays an option; the default is `truncate` (gate-8.md §4).
- ⚠ Builds in the last model year are distorted by the horizon end: results are reported to $y_{N-1}$ (design O3).
- With $N=1$, $\Delta_1=1$: $\omega_1=\text{PVA}=\Omega=1.0$ exactly, so every coefficient equals the Gate 6 coefficient bit for bit
  ($a+FOM$, or the override; $w_p\,MC$) for any $\rho$ (T7a).

#### 7.0.6 Duals per year, rents, PV zero profit per vintage
- Every hourly row: economic value $=S\,y/(\omega_kw_p)$ (\$/MWh real, undiscounted, in year $y_k$): $\pi_{z,y,p,t}$, $\mu$ of `gen_max`,
  the storage rows. Annual rows (`cap_acc`, `prm`, later `rps`): divide by $\omega_k$ only.
- Annual energy rent of a resource in year $y$: $R_{r,y}=\sum_pw_p\sum_tA_{r,p,t}\,\mu_{r,y,p,t}$ (\$/MW-yr; storage $R^P_{r,y}$, $R^E_{r,y}$ as §3).
- `cap_acc[r,y]` (equality, raw $y^{acc}$): because $K_{r,y}$ is free with cost 0, its reduced cost is 0 and
  $-S\,y^{acc}_{r,y}=\omega_y R_{r,y}$ (PV rent of year $y$; economic $\psi_{r,y}=-S\,y^{acc}/\omega_y=R_{r,y}$).
- Stationarity of a build column: $s_{x_{r,v}}=c_{r,v}-\sum_y s_{r,v,y}\,\omega_yR_{r,y}$ [$-\sum_y s_{r,v,y}\omega_y\varepsilon_{c(r),y}\kappa_y$ with `ra.prm`].
  **PV zero profit per vintage:** $0<x_{r,v}<X^{max}_{r,v}$ ⇒ $\sum_k\omega_ks_{r,v,y_k}(R_{r,y_k}[+\varepsilon\kappa_{y_k}])=c_{r,v}$; at 0: $\le$; at
  $X^{max}$: $\ge$. It does not hold year by year (design §1.9); per-year rents of a vintage are unique only where a later vintage
  is interior in that year, so per-year capacity rents are scored on averages (DECISIONS 23).
- Build certificates (§3.1) apply per build column $(r,v)$: `c_data` $=c_{r,v}$ recomputed from case data, `rent` = the PV rent sum
  above; `build_cert.csv` gains key column `vintage` under `multi`.

#### 7.0.7 Health checks (family `my`; every `multi` solve; tolerances per `audit_profile` where not stated)
| check_id | Recompute (from case data, never from matrix coefficients) | Fail |
|---|---|---|
| `my.weights` (a) | per year: $\sum_pw_p=D/3$ (or the window rule) and the hourly objective coefficient of `use` $=\omega_kw_p\text{VOLL}$ | rel $>10^{-9}$ |
| `my.omega` (b) | $\omega_k$ and every $\text{PVA}_{r,v}$, $\Omega_{r,v}$ by the geometric closed form, vs the values used (`builds.csv`) | rel $>10^{-12}$ |
| `my.capacity` (c) | $K^0_{r,y}+\sum_v s_{r,v,y}x_{r,v}$ from `builds.csv` and the case lives $L_r$ (own survival code) vs `capacity_by_year.csv` and the `K` column values | abs $>tol_q$ (exact: $10^{-6}$ MW) |
| `my.zero_profit` (d) | PV zero profit per vintage (§7.0.6) with $R$ from the hourly $\mu$ (not from $y^{acc}$) and $c_{r,v}$ recomputed from case data with the check's own closed-form PVA/$\Omega$ (never via `pv_factor`); plus $\lvert -S y^{acc}_{r,y}-\omega_yR_{r,y}\rvert$ | rel $>10^{-6}$ of $c_{r,v}$ |
| `my.decomposition` (e) | objective by year, undiscounted and PV (`pv_cost_by_year.csv`), sums to $Z$ (+ $\sum\omega Z^0$) | rel $>10^{-9}$ |
| `storage.no_interyear` (f) | structural: no row has nonzeros on dispatch/SOC columns of two different years; only `cap_acc` and `st_dur` touch build columns | any |
| `my.omega_ratio` | $\max_k\omega_k/\min_k\omega_k$ (also in `conditioning.json`) | warn $>10^2$, never fail |
Every Gate 1–6 check runs per year (balance, duality, CS, zero profit via (d), storage, conditioning); strong duality uses the
whole multi-year LP. **Price-setter (§4) runs per year** on $\pi_{z,y,p,t}$, unchanged; `UNEXPLAINED` is counted per year and must be
0 in every year; no new hourly class.

#### 7.0.8 Inputs and outputs (data-schema §3.7, §5)
Inputs (required with `multi`, read and hashed only then; a missing row is a `DataError`): `existing_by_year.csv` (every resource ×
year), `load_by_year.csv` (every zone × year; F-0.9: or `load_hourly_by_year.csv` instead, exactly one of the two, §7.0.12 item 4), `fuel_by_year.csv` (every fuel hub × year), `candidate_by_vintage.csv` (every candidate ×
vintage; replaces the resources.csv cost and $X^{max}$ columns of candidates); `resources.tech_life_yr` optional (default `life_yr`);
`life_yr` required for every candidate (also with an override).
A candidate resource (`existing = false`) must have `k0_mw = 0` and `e0_mwh` 0 or blank in every `existing_by_year` row, as
resources.csv already requires for a single year; otherwise a `DataError` names the resource and year (F7-11-1, DECISIONS 118).
Outputs (only with `multi`): `builds.csv`, `capacity_by_year.csv`, `existing_by_year.csv` (the loaded $K^0$ table, echoed),
`pv_cost_by_year.csv`; the hourly tables (`dispatch`, `zone_hourly`, `flows`, `storage`, `price_setter`, `curtail_unserved`) and
`rents`, `capacity` gain key column `year`; `objective` gains `year`, `pv_usd`.

#### 7.0.9 Mutation hooks (verifier writes the tests; each must fail the named check)
- **M25** survival off by one year ($s=1$ for $y\le v+L_r$): `my.capacity` (c) fails (T7c).
- **M26** $\omega_y$ multiplies the build terms of `cap_acc` ($K-\omega_y\sum s\,x=K^0$): `my.capacity` (c) fails (T7b, $\rho>0$).
- **M27** PVA without the vintage offset (every vintage discounted from $y_1$): `my.omega` (b) and `my.zero_profit` (d) fail (T7b).

#### 7.0.10 Identity, versioning (A10)
`my.mode = single` (or `my.*` absent): the LP, fingerprint (masking `my.*` keys and version fields) and every canonical output equal
the same case at F-0.7, on every Gate 6 golden and X-family case at (16, 4). `multi` with $N=1$, $\Delta_1=1$, any $\rho$, year tables
that restate the case data (factors 1.0, $K^0_{r,y}$ = `k0_mw`, vintage cost = resources.csv cost): same matrix, bounds, RHS and
objective coefficients bit for bit, and $Z$ bit-identical (outputs differ only by the `year` columns). F-0.8 is a superset of
F-0.7; the code's version string moves to F-0.8 with the G7-4a build (fingerprints change once, DECISIONS 64(8)).
F-0.9 is a superset of F-0.8: an F-0.9 case with `my.foresight = perfect`, `my.ts = shared`, `my.eoh = truncate` (defaults or explicit)
and no `load_hourly_by_year` table has the LP and every canonical output of the same case declared F-0.8 (version and fingerprint
masked); F-0.8 cases are untouched, including `perpetuity` (§7.0.5). Identity rules of the new blocks: §7.0.11 item 11, §7.0.12 item 8.


#### 7.0.11 Foresight modes (Gate 8; F-0.9, DECISIONS 121–122; gate-8.md §2) — `my.foresight`
`perfect` (default) is §7.0.1–§7.0.10 unchanged. `myopic` and `rolling` solve a **chain of Gate 7 LPs over year windows** with the
same builder and the same rows; nothing is added to the LP form, and every window is a continuous LP (DECISIONS 77). Knowledge inside a
window is perfect (deterministic data; no forecast error is modelled). Sequential-myopic practice: ReEDS; Poncelet et al. (2016);
Heuberger et al. (2018) — verify.

**1. Windows.** $k$ = `my.foresight_window` (`myopic`: $k=1$). Number of windows $J^*=\max(1,N-k+1)$. Window $j=1..J^*$ covers
$W_j=\{y_j,\dots,y_{m_j}\}$, $m_j=\min(j+k-1,N)$. The **decided set** is $\mathcal D_j=\{y_j\}$ for $j<J^*$ and $\mathcal D_{J^*}=W_{J^*}$ (the last
window contains $y_N$, so nothing new is learnt after it: all its vintages are final and the chain stops; F8-2-1). $j(y)$ = the window
that decides year $y$: $j(y_m)=\min(m,J^*)$. With $k\ge N$ there is one window and the run is `perfect` (item 11, T8c).

**2. Window LP$_j$** = the §7.0.2–§7.0.6 LP with every enabled block (network, §7.2 linking, `ra.prm`), built on the years $W_j$:
- (a) *Years.* Rows, dispatch columns and capacity-by-year columns exist only for $y\in W_j$.
- (b) *Discounting* stays on the case base year $y_1$: every year of $W_j$ keeps its case multiplier $\omega_k$ (the last window year keeps
  its case span $\Delta_{m_j}$), so each hourly coefficient $\omega_kw_p\,MC$, $\omega_kw_p\text{VOLL}$ equals the perfect-foresight coefficient bit for bit.
- (c) *Horizon end.* $j<J^*$: $T^{end}_j=y_{m_j+1}-1$ (end of the last span in the window) with `truncate`, whatever `my.eoh` is. $j=J^*$:
  the case $T^{end}$ and the case `my.eoh`.
- (d) *Free build columns* $v\in W_j$: bounds $[0,X^{max}_{r,v}]$ (case data) and cost
  $c^{(j)}_{r,v}=a_{r,v}\,\text{PVA}^{(j)}_{r,v}+FOM_{r,v}\,\Omega^{(j)}_{r,v}$, $\text{PVA}^{(j)}_{r,v}=$ `pv_factor`$(\rho,v,\min(n_r,T^{end}_j-v+1),y_1)$,
  $\Omega^{(j)}_{r,v}=\sum_{y_k\in W_j}\omega_ks_{r,v,y_k}$ (window $J^*$ under `perpetuity`: the §7.0.5 rule). In window $J^*$, $c^{(J^*)}=c^{case}$.
- (e) *Fixed build columns (F8-0-1)* — every earlier vintage $v<y_j$ that is alive in some year of $W_j$ ($\exists y\in W_j$: $s_{r,v,y}=1$)
  keeps its build column with bounds $\hat x_{r,v}\le x\le\hat x_{r,v}$ and **objective coefficient 0** (sunk; its cost enters the chain total,
  item 4, not the LP). $\hat x_{r,v}$ = the unscaled primal value of the column in LP$_{j(v)}$, clipped to $[0,X^{max}_{r,v}]$, carried as
  float64 without rounding. A vintage dead before $y_j$ gets no column (per resource: the build block is ragged, §7.0.15 item 2). $\hat x$ is **never folded into $K^0$** (a candidate with
  $K^0\ne0$ is the F7-11-1 double count, a `DataError`, §7.0.8); survival and `cap_acc` are unchanged.
- (f) *Capacity form.* When the case has $N\ge2$, every window (also a one-year window) uses the `cap_acc` form of §7.0.3: the fixed
  and free build columns of a resource meet only in `cap_acc[r,y]`, $K_{r,y}-\sum_{v\le y}s_{r,v,y}x_{r,v}=K^0_{r,y}$. `st_dur_lo/hi[r,v]` rows
  exist for free vintages only. Column and row order: §7.0.3 restricted to $W_j$, fixed columns in their vintage position.
- (g) Solver options, scaling, presolve and the audit are those of the case for every window.
After LP$_j$ the columns of the vintages in $\mathcal D_j$ are fixed at $\hat x$; the free columns of later vintages in $W_j$ are provisional
and are decided again in window $j+1$ with their case bounds.

**3. Reported results (the chain).** Year $y$ takes dispatch, flows, storage, prices $\pi$, rents, $\kappa_y$ and price-setter classes from
LP$_{j(y)}$; builds are $\hat x$. Look-ahead years of a window ($y\in W_j\setminus\mathcal D_j$) are provisional and are written only under `windows/`.

**4. Accounting and regret (F8-0-2).** All totals in PV to $y_1$, without the constant $\sum_k\omega_kZ^0_{y_k}$.
- (i) **Chain total** $Z^{chain}=\sum_{m=1}^{N}\Big[\sum_rc^{case}_{r,y_m}\hat x_{r,y_m}+\omega_m\big(Z^{var}_{y_m}+Z^{use}_{y_m}\big)^{(j(y_m))}\Big]$, with
  $c^{case}_{r,v}$ the §7.0.5 coefficient at the **case** $T^{end}$ and `my.eoh` (not the window's) and the operating terms of year $y_m$
  taken from its decision window (storage: $x^P$, $x^E$ terms alike).
- (ii) **Evaluation LP** = the perfect-foresight LP of the case with every build column fixed, $\hat x\le x\le\hat x$, costs $c^{case}$ kept;
  optimum $Z^{eval}$.
- (iii) **Perfect-foresight LP**, optimum $Z^{PF}$; **regret** $\mathcal R=Z^{eval}-Z^{PF}\ge0$ ($\hat x$ is feasible in the PF LP).
- Once builds are fixed the years are separable (no inter-year storage, check (f); `prm[y]` and every other row are per year), so the
  year-$y_m$ dispatch of LP$_{j(y_m)}$ is optimal for the evaluation LP and (i) = (ii) in exact arithmetic.
- `my.regret = off` (large cases, e.g. the F7-R-1 timing run): (ii) and (iii) are not solved; `regret.csv` carries $Z^{chain}$ only, g1
  leg (iv) and g2 are written with status `skipped` (never `pass`), and the run is not a regret result. Solves per run: $J^*$ (+2 when on).

**5. Window cost convention (F8-0-3; no separate myopic rule).** With `truncate` at the window end a window charges the annuities that
fall inside it against the operating savings inside it. For a one-year window with $n_r\ge\Delta_j$: $c^{(j)}_{r,y_j}=\omega_j(a+FOM)$ against
$\omega_j\times$ annual saving — the annual "annuity vs annual saving" comparison of sequential-myopic models, at any $\rho$. A vintage whose
economic life ends inside the window pays only its $n_r$ annuities, as in Gate 7. T7f and T8b confirm the convention.

**6. `ra.prm` under foresight.** `prm[y]` exists for $y\in W_j$ with the fixed vintages credited through `K`/`P` (item 2f); $\kappa_y$ is read
from LP$_{j(y)}$, and the annual setters of year $y$ are the interior **free** columns of that window alive in $y$ (§7.9.4; fixed columns
never set $\kappa$). Because earlier vintages are fixed below $X^{max}$, a later window can be infeasible although the case-level
`prm.precheck` passed. Before LP$_j$ is built the precheck is repeated with $\hat x$:
$\sum_r\varepsilon_{c(r),y}\big(K^0_{r,y}+\sum_{v<y_j}s\,\hat x_{r,v}+\sum_{v\in W_j,v\le y}s\,X^{max}_{r,v}\big)\ge\mathrm{Req}_y$ for every $y\in W_j$; a deficit stops the run with
health fail `my.window_feasible` (window, year, deficit MW), keeping the finished windows' outputs. `bal` is always feasible (`use`).

**7. Duals, zero profit, unrecovered cost.**
- Each window is audited with its own duals: §7.0.6 per year of $W_j$, and **PV zero profit per free vintage against the window
  coefficient** $c^{(j)}_{r,v}$ over the window's years. A fixed column has both bounds active: no zero-profit condition (as §7.0.14
  item 2); its reduced cost is $0-\sum_{y_k\in W_j}s_{r,v,y_k}\omega_kR_{r,y_k}[-\dots\varepsilon\kappa]$, minus the window PV rent. Build certificates
  (§3.1) per window: `c_data` $=c^{(j)}_{r,v}$ for free columns and **0 for fixed columns**; C1–C9 and L1 on every window LP.
- **Unrecovered cost** of a decided build $(r,v)$, over the case horizon under the chain duals:
  $\text{net}_{r,v}=\sum_k\omega_ks_{r,v,y_k}\big(R_{r,y_k}[+\varepsilon\kappa_{y_k}]\big)^{(j(y_k))}-c^{case}_{r,v}$ (\$ per MW or MWh; storage with the effective-rent
  terms of §7.0.14 item 1, the `st_dur` duals taken from the decision window $j(v)$); `unrecovered_usd` $=\max(0,-\text{net}_{r,v})\,\hat x_{r,v}$.
  Under `perfect` an interior build has net 0; a negative net is investment cost the chain's prices never repay. A report, not a
  check: per-year rents are pinned only where a free vintage is interior (§7.0.6). `rent_note = non-unique` is set when, in some
  year the vintage is alive, the resource is at its capacity limit in at least one hour ($g=A\,K$ within $tol_q$, $K>0$; storage: power
  or energy limit) and no free build column of that resource is interior in that year's decision window; such rows are not judged.

**8. Health checks (every `myopic`/`rolling` run; family `my`; in addition to §7.0.7 per window).**
| check_id | Rule | Fail |
|---|---|---|
| every Gate 1–7 check | on each window LP with the window coefficients: §7.0.7 (a)–(f), per-vintage PV zero profit (item 7), C1–C9, L1 (empty integrality vector), `prm.*`, conditioning; price-setter per year of every window | as defined; `UNEXPLAINED` = 0 in every year of every window. One `health.csv` row per `check_id` = worst window (detail names window and year) |
| `my.chain` (g1) | recomputed from the stored window solutions and case data: (i) in every window the bounds of each fixed column equal $\hat x_{r,v}$ of LP$_{j(v)}$ **exactly** (bitwise), fixed columns exist exactly for the vintages of item 2e, and their objective coefficient is 0; (ii) every free column carries the case bounds $[0,X^{max}_{r,v}]$; (iii) the window objective $Z_j$ equals its own recompute $\sum_{v\in W_j}c^{(j)}x+\sum_{y_k\in W_j}\omega_k(Z^{var}+Z^{use})$ with $c^{(j)}$ from the check's closed form, within $10^{-9}\max(1,\lvert Z_j\rvert)$; (iv) $\lvert Z^{chain}-Z^{eval}\rvert\le10^{-7}Z^{PF}$ | any of (i)–(iv); (iv) `skipped` under `my.regret = off` |
| `my.regret_sign` (g2) | $\mathcal R\ge-10^{-7}Z^{PF}$ | hard fail (the PF LP is optimal over a set that contains $\hat x$, so a negative regret is a bug); `skipped` under `my.regret = off` |
| `my.fingerprint` (g3) | $J^*$ window fingerprints present and pairwise different; the chain fingerprint recomputed from them equals `run.json` `fingerprint` | any |
| `my.window_feasible` | item 6 precheck for every window | deficit $>tol_q$ |
Tolerance (iv) is $10^{-7}$ relative to $Z^{PF}$ because three separately solved LPs are compared (gate-8.md §2 [P]); toys use rel $10^{-9}$.

**9. Outputs (data-schema §5).** Top level of `outputs/<run_id>/` = the chain: every Gate 7 table with the item-3 content
(`builds.csv`: $x=\hat x$, `c_pv_usd` and `pva` at the case coefficients, `pv_rent_usd` = the chain PV rent of item 7, `status` and
`zero_profit_gap_rel` from the decision window; `capacity_by_year.csv` from $\hat x$; `pv_cost_by_year.csv` and `objective` = the chain
accounting of item 4(i), total $Z^{chain}$), plus
- `foresight_chain.csv` — one row per window: years, horizon end, decided and fixed vintages, LP size, window objective, chain term;
- `regret.csv` — $Z^{PF}$, $Z^{chain}$, $Z^{eval}$, $\mathcal R$ by model year (undiscounted and PV, allocated as `pv_cost_by_year`) and in total;
  regret by year may be negative, only the total is sign-checked;
- `unrecovered.csv` — item 7, one row per decided build column;
- `windows/w01 … wJ*/` — the full Gate 7 output set of each window LP (window coefficients, provisional years included);
  `windows/pf/` (the `perfect` run's output set) and `windows/eval/` (`objective`, `pv_cost_by_year`, `health`) when `my.regret = on`.
Per-window solve times, sizes and iterations go to `run.json` `windows[]` (non-canonical, §8 hook 15).

**10. Mutation hooks (verifier writes the tests; each must fail the named check or toy).**
- **M30** window end not truncated ($c^{(j)}:=c^{case}$ in every window): T7f and T8b myopic fail (the chain builds T, regret 0), and
  `my.zero_profit`/C4 fail against the check's window closed form.
- **M31** a fixed vintage keeps its cost (objective coefficient $c^{case}$ instead of 0): `my.chain` legs (i) and (iii) fail
  (the argmin is unchanged, so only the accounting legs can see it).
- **M32** vintage $y_{j+1}$ fixed after window $j$ instead of $y_j$: `my.chain` legs (i) and (ii) fail (rolling, $k\ge2$, T8b).

**11. Identity, versioning, fingerprint (A10; g3).**
- `my.foresight = perfect` (or absent): no window loop; LP, fingerprint and every canonical output equal F-0.8 (T7a carry). None of the
  item-9 files or item-8 rows is written.
- `rolling` with $k\ge N$ (T8c): one window whose LP is the perfect-foresight LP **byte for byte** (matrix, bounds, costs, labels), $Z$
  bit-identical; no PF or evaluation solve: $Z^{PF}=Z^{eval}=Z^{chain}:=$ the window objective and $\mathcal R=0$ exactly. Every Gate 7 canonical
  output equals the `perfect` run with the `my.foresight*`/`my.regret` config keys and fingerprint masked; the item-9 files and item-8
  rows are extra. `rolling` with $k=1$ equals `myopic` under the same mask.
- Window fingerprint$_j$ = SHA-256 over the §8.10 inputs of the case, the window index $j$, $W_j$, $T^{end}_j$ and the fixed vector (sorted
  `resource_id, column, vintage`, `repr` of $\hat x$). Chain fingerprint = SHA-256 over the window fingerprints in order (then the PF and
  evaluation fingerprints when solved) = `run.json` `fingerprint`; `run.json` also lists `window_fingerprints` and `input_fingerprint`
  (the §8.10 hash of inputs and code alone). ⚠ Later windows depend on earlier solutions, so the chain fingerprint is a function of
  the solved path, not of the inputs alone: equal chain fingerprints ⇒ byte-identical canonical outputs, but a tie in an early window
  can give two machines different chains from one `input_fingerprint` (report both; `audit.build_range` per window shows the tie).
- The `myopic`/`rolling` values, `my.foresight_window`, `my.regret` require case `formulation_version: F-0.9`. The code's version
  string moves to F-0.9 with the G8-4 build (fingerprints change once, DECISIONS 64(8)).

**12. Accuracy flags.** ⚠ Myopic chains are path-dependent: near-ties in an early window (two techs within the LP tolerance) change
every later window; read builds by tech with the per-window build ranges. ⚠ `myopic` is the opposite bound to `perfect`, not a forecast of
developer behaviour (real developers hold expectations; `rolling` $k$ is the only knob, there is no forecast-error model). ⚠ Window
truncation values an asset at its book annuity at the window end; with falling costs or rising fuel this understates (overstates) the
value of early (late) entry inside the window. ⚠ Prices and $\kappa$ of year $y$ come from LP$_{j(y)}$, where zero profit holds against
$c^{(j)}$, not $c^{case}$: chain rents do not satisfy PV zero profit over the case horizon (`unrecovered.csv` is that gap, by design).
⚠ A hard `prm` with finite $X^{max}$ can make a myopic chain infeasible (item 6). The backcast scoreboard does not use these modes.

#### 7.0.12 Per-year representative periods and per-year hourly load (Gate 8; F-0.9, DECISIONS 121–122; gate-8.md §3) — `my.ts`
`shared` (default) is §7.0.4. `per_year` runs the §7.1 transform **once per model year, before any LP** (data transform, no new LP
family, A3–A5), so that forced peak, scarcity and shoulder periods follow the year's net load (design §1.7 ⚠; risk R1 for the
exogenous part). It requires `ts.mode = clustered` (`DataError` otherwise: with `full_blocks` every year already has every block).

**1. Year source data** (full blocks $j$, hours $h$; one weather year = the case `model_year` calendar for every model year):
- load $D_{z,y,j,h}=\lambda_{z,y}D_{z,j,h}$, or the hourly table value (item 4);
- availability $A_{r,j,h}$ (the case series, same every year) and fuel $\phi_{f,y,j,d}=\gamma_{f,y}\phi_{f,j,d}$;
- **exogenous fleet of the year**: $K^0_{r,y}$, $P^0_{r,y}$ from `existing_by_year.csv` wherever §7.1.2, §7.1.3 and §7.1.3a read $K^0_r$, $P^0_r$
  (net load $NL_{z,y,j,h}=D_{z,y,j,h}-\sum_{r\in\mathcal R^{VRE}_z}A_{r,j,h}K^0_{r,y}$, the weights $\kappa_r$, `min_margin`, the default `fuel_hub`).
  Candidate builds are endogenous and not known before the solve: they never enter the features (⚠ R1 stays for built VRE).

**2. Transform per year.** For each $y\in\mathcal Y$ apply §7.1.2–§7.1.6 and §7.1.3a to the year source data with the case's `ts.*` settings
(same `ts.n_periods`, features, forced rules, `ts.shoulder.k`/`hours`, rescale switches; `events` dates are weather-year dates and
apply to every year). Result per year: forced set $\mathcal F_y$, periods $\mathcal P_y$ with ids `p001…` in representative-block order,
$\mathrm{rep}_y$, weights $w_{y,p}$, rescale factors $s_{q,y}$, period data $D_{z,y,p,t}$, $A_{r,y,p,t}$, $\phi_{f,y,p,t}$. $|\mathcal P_y|=$ `ts.n_periods` in every year
($k_{c,y}=$ `ts.n_periods` $-n_{F,y}$ may differ), so rows, columns and labels are those of `shared`; only coefficients and RHS change.
`ts.too_many_forced` and the other §7.1 load errors name the year.

**3. LP.** §7.0.3–§7.0.6 with $w_{y,p}$, $A_{r,y,p,t}$, $D_{z,y,p,t}$ in place of the shared values: hourly objective coefficients
$(\omega_kw_{y_k,p})\cdot MC$, weight divisor $W=\omega_kw_{y_k,p}$, $\pi_{z,y,p,t}=S\,y/(\omega_kw_{y,p})$, $R_{r,y}=\sum_pw_{y,p}\sum_tA_{r,y,p,t}\mu_{r,y,p,t}$. Linked storage
(§7.2) uses the year's $\mathrm{rep}_y$ (`block_map` of year $y$), year-cyclic as before; no inter-year state. The price sample, PDC and
chronological reconstruction (§7.1.10) are per year with the year's weights and map. Under §7.0.11 the transform is done once for all
years before the first window. `ra.prm` data are unchanged.

**4. Optional per-year hourly load `load_hourly_by_year.csv` (F8-0-4).** Listed in `case.yaml` `tables` ⇒ on (no switch key; valid only
with `my.mode = multi` and F-0.9). It gives $D_{z,y,j,h}$ for every zone × model year × source period × hour on the source case's periods
(the $J$ full blocks and, if $r_y>0$, the remainder period). It **replaces** `load_by_year.csv`: listing both is a `DataError` (two sources
for one parameter); `multi` needs exactly one of them. `load.csv` stays required (it defines the shared periods and the calendar).
- `my.ts = per_year`: the table is the year load of item 1.
- `my.ts = shared`: the case-level periods, `block_map` and weights (from `load.csv` and the resources.csv fleet, §7.0.4) are kept for
  every year and sample each year's hours on the same days: $D_{z,y,p,t}=s_{z,y}\cdot D_{z,y,\mathrm{rep\,block}(p),t}$ for non-forced periods and
  $D_{z,y,\mathrm{rep\,block}(p),t}$ for forced periods, with the §7.1.6 load factor **per year** on the shared periods,
  $s_{z,y}=(T_{z,y}-F_{z,y})/C_{z,y}$ ($T$ = the year's annual sum, $F$, $C$ = the weighted sums over forced / non-forced shared periods; snap
  and $C=0$ rules of §7.1.6; 1 when `ts.rescale.load` is off or `ts.mode = full_blocks`). Availability and fuel keep the shared values.
- Absent ⇒ the F-0.8 path exactly ($\lambda_{z,y}D_{z,p,t}$ on the rescaled case periods).
`ra_requirement.peak_mw` stays its own input (test systems: the maximum hourly system load of the year's table, `derived`).

**5. Health checks.** Per year, one `health.csv` row per `check_id` = worst year (§7.0.13 item 5): `ts.weights`, `ts.assignment`,
`ts.data_copy` (source = the year source data of item 1; under `shared` with the hourly table: the year's table and $s_{z,y}$),
`ts.shoulder`, `ts.fit`; `my.weights` (a) with $w_{y,p}$. New, hard fail, only under `per_year`:
| check_id | Recompute (audit's own selection code, from case data) | Fail |
|---|---|---|
| `my.ts_year` | for every year: system load and net load from the item-1 year data ($D_{z,y}$, $K^0_{r,y}$), their arg-max blocks, and — with `ts.shoulder.k` $>0$ — the §7.1.3a greedy list; the periods of `periods_by_year.csv` with reasons `peak_load`, `peak_net_load`, `shoulder` must be exactly these blocks in that year, and $\sum_pw_{y,p}=D_y/3$ | any mismatch |

**6. Outputs.** `periods_by_year.csv` (data-schema §2.1 columns with leading key `year`) replaces `periods.csv`; `block_map.csv`,
`ts_fit.csv`, `ts_rescale.csv` gain the leading key column `year`; `periods_meta.json` holds one object per year under `by_year`.
Hourly tables keep their Gate 7 header (period key `period`, `year` as the last column; §7.0.15 item 13); a period id is read
through the year's rows of `periods_by_year.csv`. Under `shared` with the hourly table only
`ts_rescale.csv` gains `year` (load series). The fingerprint carries the SHA-256 of `periods_by_year.csv` and the per-year `block_map`.

**7. Mutation hooks.** **M33** the transform of every year fed with the first year's load and fleet (per-year code path, shared
data): `my.ts_year` and T8f fail (T8f through its 2026 periods, not through $Z$: §7.0.15 item 11). **M34** under `shared` with the hourly table, $s_{z,y}$ replaced by the case-level $s_z$: `ts.data_copy`
and the T8f `shared` value fail.

**8. Identity, versioning (A10).** `my.ts = shared` (or absent) and no hourly table: F-0.8 LP and outputs. `per_year` when every
year's source data are identical to the case's (factors 1.0, $K^0_{r,y}$ = `k0_mw`; `rts_gmlc_x_my_collapse`): every year selects the
shared periods, and the LP is byte-identical to `shared` (T8e; outputs differ by the item-6 files). `per_year` and the table require
`formulation_version: F-0.9`.

**9. Accuracy flags.** ⚠ Per-year periods make year-to-year differences partly a sampling effect (different medoid days per year):
compare years through `ts_fit.csv` per year, and judge against the full-chronology reference (benchmarks G8), not by build smoothness.
⚠ One weather year for all model years (R11): the moving peak comes only from load shape and the exogenous fleet. ⚠ Endogenous VRE
moves the net-load peak further than the features see (R1); `per_year` is kept as default only by the benchmarks G8 rule.

#### 7.0.13 F-0.8 amendment 1 (G7-3 verifier questions, DECISIONS 105; wording only, LP unchanged; was §7.0.11 until F-0.9)
1. `candidate_by_vintage.csv` key is `resource_id, build_year` (the build year = vintage $v$ ∈ `my.years`); `vintage` stays the
   provenance field (data release), as in every table. Output tables (`builds.csv`) keep the key name `vintage`.
2. `fuel_by_year.csv` must be present under `multi`; with no fuel hub in `fuel_prices` it is header-only.
3. Case `model_year` under `multi` is the weather/data year of the shared periods: it fixes $D_y$ (365/366) and the `load_meta`
   year for every model year; it need not be in `my.years` (T7h: `model_year: 2024`, $D=366$, years 2025–2026).
4. `builds.csv` `pv_rent_usd` is per MW (MWh for `xE`): $\sum_k\omega_ks_{r,v,y_k}(R_{r,y_k}[+\varepsilon\kappa_{y_k}])$, the left side of the PV identity.
5. Health under `multi`: one `health.csv` row per `check_id` (value = worst over years; detail names the worst year); per-year
   Gate 1–6 checks follow the same rule; `UNEXPLAINED` is also reported per year in the price-setter summary.

#### 7.0.14 F-0.8 amendment 2 (G7-4b build; audit and outputs only, LP unchanged; was §7.0.12 until F-0.9)
1. *Effective rent.* For storage, check (d), `builds.zero_profit_gap_rel`, the status of a column fixed at 0 and C2/C3/C9 use
   the PV rent plus what the duals of the vintage rows `st_dur_lo/hi[r,v]` carry ($R^{eff}$, F-0.6 amendment 1 item 1):
   $R^{eff}_{P}=\mathrm{PV}(R^P)-\underline\delta\,y^{lo}-\overline\delta\,y^{hi}$, $R^{eff}_{E}=\mathrm{PV}(R^E)+y^{lo}+y^{hi}$ (raw duals, already
   present values). `pv_rent_usd` stays the raw PV rent.
2. *Fixed-at-0 vintages* ($X^{max}_{r,v}=0$): both bounds are active and the reduced cost has no sign, so check (d) and the gap
   impose no condition; `status` is `at_max` when $R^{eff}>c_{r,v}$, else `at_zero`.
3. *Certificates.* C5 is the worst year. C6 in present value: $\sum_k\omega_k\sum w\pi D=Z^{LP}+\sum_k\omega_k(\text{existing rents}+CR+BR)_k
   +\sum_{\text{at\_max }(r,v)}(R^{eff}_{r,v}-c_{r,v})X^{max}_{r,v}$. C1, C7, L1 on the whole LP.
4. *Build ranges* (`audit.build_range`): groups are (tech, measure, vintage); `build_range.csv` gains column `vintage`.
5. *Warning row* `my.tech_life_span` (family `my`, status `warn`, never fail), written only when a candidate's `tech_life_yr` is
   not a multiple of every span (data-schema §6 rule 13).
6. *`rents` and `capacity` of year $y_k$* keep the single-year columns (equal to them at $N=1$). `cfix` = $a+FOM$ of vintage
   $y_k$ (storage: P $+\delta$ E); `fixed_cost` = annuities and FOM every alive build pays in $y_k$, plus existing FOM; `profit`
   and `excess_rent` follow; `build_status` and `at_xmax` are those of vintage $y_k$; `x_reduced_cost_usd_mw_yr` = the vintage
   column's PV reduced cost $/\,\Omega_{r,y_k}$; `zero_profit_ok` = every vintage of the resource passes the §7.0.6 PV test
   (zero profit does not hold year by year, so `excess_rent` is a report, not a test).
7. *Audit discounting.* The closed-form discount factors of checks (b) and (d) live in the allow-listed `capex.audit.build_cert`
   (§3.1): "no other module computes a discount factor" (§7.0.2) is a rule for model code.

#### 7.0.15 F-0.9 amendment 1 (G8-2a, DECISIONS 129–131; wording only: no LP, schema-string or version change)
Resolves the open points of the G8-3 tests (F8-3-n), the G8-4 build (F8-4-n, as built in `capex.multiyear.foresight`, `chain`,
`chain_io`, `chain_health`) and the G8-5 tests (F8-5-n). Where this section and §7.0.11/§7.0.12 differ, this section rules.
Items 1–10: `my.foresight`; items 11–14: `my.ts`, the hourly table.

**1. Committed switch state of the toys (F8-3-1).** `cases/T7f` is committed with `my.foresight: myopic`, `cases/T8b` with
`my.foresight: rolling`, `my.foresight_window: 2`; `my.regret` is absent (= `on`) in both. Every other mode of a toy is a test
fixture (a staged copy with the switches edited), as §10 T8 says for T8c–T8g. Golden numbers are quoted per mode, never per directory.

**2. Which fixed columns exist (F8-3-2, F8-3-3, F8-4-1).** The §7.0.11 item 2e rule is applied **per (resource, column family,
vintage)**: a build column of an earlier vintage $v<y_j$ exists in LP$_j$ iff that vintage of that resource is alive in at least one
year of $W_j$. The value of $\hat x$ plays no part: a vintage decided at 0, and a vintage with $X^{max}_{r,v}=0$, keeps its column,
fixed at 0 (T8b: window 2 of `rolling` 2 has two fixed columns, G@2025 and Nw@2025, both at 0; window 2 of `myopic` has G@2025 at
100 and Nw@2025 at 0; window 3 has G@2025, G@2026, Nw@2026). The build block of a window is therefore **ragged**: its vintage axis is
(earlier vintages with at least one live candidate column, ascending; then the years of $W_j$), and a (resource, vintage) pair that
is dead in every window year has no column and no label (T@2025, $L=1$, is absent from windows 2 and 3 while G@2025 is present).
Free vintages $v\in W_j$ always form the full resource × $W_j$ block. `n_fixed_cols`/`n_free_cols` of `foresight_chain.csv` count
these columns over `x`, `xP`, `xE`. `my.chain` leg (i) checks the column set in both directions (missing and extra).

**3. A fixed column in the window's audit and outputs (F8-4-2, F8-4-3).** The window audit treats a fixed column as a vintage with
$X^{max}_{r,v}=\hat x_{r,v}$ **and cost 0**: in `windows/wNN/builds.csv` it shows `x` = `x_max` = $\hat x$, `c_pv_usd` = 0, `pva` = 0
(`omega_life` = $\Omega^{(j)}$, `ann_usd` as the case), `status` by the §7.0.14 item 2 rule (`at_max` when $R^{eff}>0$, else
`at_zero`; never `interior`), no zero-profit condition; build certificates `c_data` = 0. In the LP the column carries
$\hat x\le x\le\hat x$ (both bounds, scaled by $k_P$); leg (i) compares the scaled bounds with $\hat x\,k_P$ bitwise. Consequently the
**window objective $Z_j$ and the window's `objective`/`pv_cost_by_year` exclude every sunk annuity and sunk new-build FOM**: they hold
the free vintages at $c^{(j)}$ and the operating cost of $W_j$ only (plus the window's constant $\sum_{y_k\in W_j}\omega_kZ^0_{y_k}$ where the
Gate 7 tables carry it). $Z_j$ is not a cost of the system in $W_j$ and windows must not be summed; the system cost is $Z^{chain}$
(§7.0.11 item 4i), whose term per window is `z_chain_term_usd`.

**4. Top-level (chain) tables: decision-window rows (F8-4-4).** For $J^*>1$ every Gate 7 table at the top level is assembled by one
rule: (a) a table with a `year` key takes, from each window, the rows of its decided years $\mathcal D_j$; a table keyed by `vintage`
only takes the rows of the decided vintages (`year` rules where a row has both); (b) a table with neither key is listed per window
with a leading column `window` (`build_cert_summary.csv`); (c) case echoes — `annualization.csv`, `existing_by_year.csv` and the `ts`
outputs (`periods*.csv`, `block_map.csv`, `ts_fit.csv`, `ts_rescale.csv`) — are written once (equal in every window); (d) `builds.csv`,
`objective.csv`, `pv_cost_by_year.csv` are the §7.0.11 item 9 chain accounting (`x`, `pva`, `omega_life`, `c_pv_usd` at the case
values; `pv_rent_usd` = the **raw** chain PV rent; `x_max`, `status`, `zero_profit_gap_rel` as the decision window wrote them, i.e.
against $c^{(j)}$); (e) `health.csv`: one row per `check_id` = worst window (worst status, then largest value; the detail ends
`; worst window wNN`), then the four `my.*` chain rows. `run.json`: `rows`, `cols`, `nnz`, `status`, `scaling` are those of the last
window; `solve_time_s` sums every solve of the run (PF and evaluation included); `stage_s` `build`/`solve`/`audit` sum the windows only.
A single window ($k\ge N$) writes the window's own tables unchanged (item 11 of §7.0.11).

**5. `run.json` `windows[]` (F8-3-10).** Exactly one record per **solved** window, in order: length $J^*$ for a finished chain (1 for
$k\ge N$), the number of finished windows for a stopped chain (item 8). Record: `window`, `years`, `decided`, `rows`, `cols`, `nnz`,
`status`, `solve_time_s`, `stage_s`, `iterations`, `z_window_usd`, `health`. `window_fingerprints` has the same length and order.
None of the three keys (`windows`, `window_fingerprints`, `input_fingerprint`) is written under `perfect`.

**6. Fingerprint encoding (F8-3-4, F8-4-7).** $h(\cdot)$ = SHA-256 hex digest of the UTF-8 bytes of the JSON array of its
arguments, written with sorted keys and Python's default separators (`json.dumps(parts, sort_keys=True, default=str)`).
- `input_fingerprint` = the §8.10 run fingerprint taken at window 1 (case tables, config, tolerances, window-1 scaling constants,
  code version and commit, solver and options, packages, seed).
- window fingerprint$_j=h(\texttt{input\_fingerprint},\ j,\ [y: y\in W_j],\ \mathrm{repr}(T^{end}_j),\ F_j)$, with $T^{end}_j$ the integer year
  (`inf` under `perpetuity` in window $J^*$) and $F_j$ the fixed vector: the list of `[resource_id, column, vintage, repr(x̂)]` over
  every fixed column of item 2 (zeros included), `column` ∈ {`x`, `xP`, `xE`}, sorted by that 4-tuple; `repr` of the float64 (so
  equal fingerprints ⇒ bitwise equal $\hat x$; $-0.0$ is normalised to $0.0$).
- PF fingerprint $=h(\texttt{input\_fingerprint},\texttt{"pf"})$; evaluation fingerprint $=h(\texttt{input\_fingerprint},\texttt{"eval"},F^{eval})$, $F^{eval}$ =
  the same list over **every** candidate build column × case vintage at $\hat x$.
- chain fingerprint (`run.json` `fingerprint`) $=h([\text{fp}_1,\dots,\text{fp}_{J}],\ E)$, $E=[\ ]$ or $[\text{fp}^{PF},\text{fp}^{eval}]$ when the two LPs were solved
  (`my.regret: on` and $J^*>1$). So `on` and `off` runs of one case have different chain fingerprints (and different
  `input_fingerprint`, the config differs) but byte-identical chain tables (`builds`, `foresight_chain`, `unrecovered`, hourly tables).
- `my.fingerprint` recomputes the chain fingerprint by its own code from `window_fingerprints` and, for $E$, from $\hat x$ re-read
  from the stored window solutions. Window fingerprints are pairwise different by construction ($j$ is hashed); the check guards
  against an empty or repeated entry.

**7. `my.regret: off` (F8-3-5/6, F8-4-5).** `my.regret_sign` reads `skipped`. `my.chain` reads **`skipped`** when legs (i)–(iii)
pass (leg (iv) cannot be judged), and `fail` when any of (i)–(iii) fails; it never reads `pass` under `off`. Its `value` is the
number of failed legs. `skipped` rows do not fail the run (`run.json` `health` is the worst of the other rows), but a run with a
skipped g1/g2 is not gate evidence for C8-1. `regret.csv` keeps its columns; the `z_pf_*`, `z_eval_*`, `regret_*` cells are blank;
`windows/pf` and `windows/eval` are absent; solves = $J^*$.
*Switch spelling (F8-3-9):* YAML 1.1 reads an unquoted `on`/`off` as a boolean. The loader accepts the strings `on`/`off` and the
booleans `true` (= on) / `false` for `my.regret`; anything else is a `DataError` naming the key. Committed cases write the quoted
form (`my.regret: 'off'`, as `ra.prm: 'on'`): the config is hashed as written, so the quoted and unquoted spellings give different
`input_fingerprint`s for the same LP chain.

**8. A stopped chain returns, it does not raise (F8-3-7/8, F8-4-6).** When the §7.0.11 item 6 precheck finds a deficit $>tol_q$ before
LP$_j$, the run **ends normally** (no exception; `DataError` stays reserved for load-time faults): `health.csv` holds the rows of
the finished windows and `my.window_feasible` = `fail` (value = the deficit in MW UCAP, detail = window, year, deficit),
`run.json` has `health: fail` and `status: "stopped: my.window_feasible, window j"`. Outputs kept: `windows/w01 … w(j−1)` complete,
and at the top level `foresight_chain.csv` (finished windows with `z_chain_term_usd` blank, plus a last row for window $j$ with
`status = infeasible: prm <year>` and blank LP columns), `health.csv`, `health_report.md`, `run.json`, `assumptions.md`,
`conditioning.json`, `periods_meta.json`. No chain
table (`builds`, hourly tables, `regret`, `unrecovered`) is written and no PF or evaluation LP is solved: a partial chain is not a
result. LP$_j$ is not built. Window 1 cannot stop: its precheck is the case-level `prm.precheck` restricted to $W_1$, which is a
`DataError` at load. Without `ra.prm` the row passes with value 0 ("no reserve margin row").
**Builder findings (as built at `4efe8b2`; the rule above is the target):** **F8-2a-1** a stopped run with two or more finished
windows writes each window's health rows, i.e. several rows per `check_id`; rule: one row per `check_id` = worst finished window
(item 4e). **F8-2a-2** the stopped `foresight_chain.csv` writes its integer columns as floats (`2025.0`, `219.0`) because of the
blank row; rule: integers, blank where unknown. **F8-2a-3** the stopped `run.json` carries `z_total_usd_yr` = the last finished
window's $Z_j$; rule: `null` (no chain total exists).

**9. Unrecovered cost and `rent_note` (F8-4-8, F8-4-9).**
- `unrecovered.csv` has one row per decided build column with $\hat x>0$ (not for zeros).
- `pv_rent_chain_usd` is the **effective** chain rent for storage: $\sum_k\omega_ks_{r,v,y_k}R^{(j(y_k))}_{r,y_k}[+\varepsilon\kappa]$ plus the `st_dur` term of §7.0.14 item 1
  ($-\underline\delta y^{lo}-\overline\delta y^{hi}$ for `xP`, $+y^{lo}+y^{hi}$ for `xE`) read from the vintage's decision window $j(v)$, where
  that vintage is a free column and the rows exist. For thermal and VRE it equals the raw rent. `builds.csv` `pv_rent_usd` stays raw
  (§7.0.13 item 4), so the two columns differ for storage by the duration term.
- **Pinning rule.** The rent of resource $r$ in year $y$ is *pinned* iff some **free** build column of $r$ that is alive in $y$ is
  `interior` in LP$_{j(y)}$ (for `xE`, the `xP` columns of the same resource are tested: power and energy of a vintage are tied by
  `st_dur`). $r$ is *at its limit* in $y$ iff in LP$_{j(y)}$, in at least one hour, $\lvert g-A\,K\rvert\le\max(tol_q^{abs},tol_q^{rel}K)$ with
  $A\,K$ above that slack (storage: $\max(ch,dis)$ against $P$ for `xP`, `soc` against $E$ for `xE`). `rent_note = non-unique` iff, in
  some year the vintage is alive, $r$ is at its limit and not pinned. Such a row still carries the vertex's numbers (T8b myopic,
  Nw@2026: the 2027 price may be anywhere in [0, 30]; the returned vertex has 0, hence `unrecovered_usd` 5.0 M\$, the upper end of the
  interval [0, 5.0 M\$] that optimal duals allow); it is reported,
  never judged, and totals of `unrecovered_usd` must be quoted as "of which non-unique: …".
- ⚠ Backcast/readout: with fixed fleets most late-year rents are unpinned (no free interior column once a tech stops being
  built), so unrecovered cost by tech is an interval, not a number, exactly where it is largest.

**10. Mutation injection (F8-3-5).** The spec names faults M30–M32, not a hook. The G8-3 tests inject them at the solver entry
(the labelled LP of each solve is edited in place); the build exposes the three rule points as functions (`cost_horizon` M30,
`sunk_cost` M31, `fixed_after` M32). Either seam is valid; a mutation test must carry a vacuity guard (the fault changed at least
one coefficient or bound). M32 note: the mutation changes what later windows fix, not the reported $\hat x$ of $\mathcal D_j$.

**11. M33 on T8f is judged on the periods, not on $Z$ (F8-5-1).** T8f swaps the peak block between the two years, so feeding 2026 with
the 2025 data gives the same optimum ($Z=71{,}232{,}000$ either way). M33 must fail (a) `my.ts_year` (2026: the audit's own arg-max
block is b90, the run's forced period is b40) and (b) the T8f assertion on the 2026 rows of `periods_by_year.csv`
(`p002` = block 90, `forced_reason` `peak_load|peak_net_load`). The $Z$ value of T8f separates `per_year` from `shared`
(68,206,330.58) and M34, not M33. General rule: `my.ts_year` is the detector of a wrong per-year selection; objective values are
not (a symmetric data change leaves $Z$ unchanged).

**12. `my.ts` output layouts (F8-5-3..5).** `periods_by_year.csv` = `year` + the data-schema §2.1 columns in their order, sorted by
(`year`, `period_id`); `periods.csv` is **not** written under `per_year`. `block_map.csv`, `ts_fit.csv`, `ts_rescale.csv`: `year` is
the **first** column. `periods_meta.json`: a `by_year` object keyed by the year as a string, each value the single-year meta object.
Under `shared` with the hourly table: `periods.csv` and a year-less `block_map.csv` stay, only `ts_rescale.csv` gains the leading
`year` (load series per year; availability and fuel rows repeat). The fingerprint component is the SHA-256 of the bytes of
`periods_by_year.csv` as written (the rule of today's `periods_sha256`), plus the per-year `block_map` hash.

**13. Hourly outputs: one rule (F8-5-4, F8-5-6).** Every hourly output table (`dispatch`, `zone_hourly`, `flows`, `storage`,
`price_setter`, `curtail_unserved`) keeps the header its Gate 7 `multi` file has today, under every `my.ts` and `my.foresight`
value: the period key keeps its Gate 1–7 name (**`period`** in `zone_hourly`, `dispatch`, `flows`; `period_id` in `price_setter`;
data-schema §7 "key-column names") and **`year` is the last column**. Under `per_year` the pair (`year`, period) is the key: the
same id (`p002`) names different source blocks in different years and is resolved through `periods_by_year.csv`/`block_map.csv` of
that year. The **`ts` tables** (item 12) are new or re-keyed files and put `year` first. No rename in this gate: it would break
the A10 byte identities (T7a carry, T8c, T8e). Tests read the period key by whichever of the two names the file has.

**14. Bit-exactness of the hourly-table path (F8-5-2, F8-5-7).** An hourly table equal to $\lambda_yD_{z,j,h}$ gives the **bit-identical** LP of
the scalar `load_by_year` case only when the two orders of floating-point operations agree: (a) every $\lambda_{z,y}$ is a power of two
(scaling by it is exact and commutes with the §7.1.6 factor: $s_{z,y}=s_z$ and $s(\lambda D)=\lambda(sD)$ bit for bit), or (b) no load rescale
is applied (`ts.mode = full_blocks`, an unclustered case, or `ts.rescale.load` off), provided the table holds the shortest
round-trip decimal of the float64 product. Otherwise the two LPs agree only to rounding (RHS rel $\le10^{-12}$, $Z$ rel $10^{-9}$) and
are **not** an A10 identity: the scalar path computes $\lambda\cdot(s_zD)$, the table path $s_{z,y}\cdot(\lambda D)$ with $s_{z,y}$ from the year's own
sums. The A10 identities of §7.0.12 item 8 are unaffected (T8e: factors exactly 1.0, a byte-identical LP; judged in the fast tier
on the built LP without a solve, the solved run belongs to the Actions runs). The "F-0.9 `shared`, no table = F-0.8 LP" identity
holds from the first build that accepts F-0.9 (G8-4), independent of G8-6.

#### 7.0.16 F-0.9 amendment 2 (G8-11-fix1, DECISIONS 138–139; outputs, audit and wording only: no LP, schema-string or version change)

Closes the findings of the Gate 8 spec trace (`reports/gate-8-spec-trace.md`, ids F8-11-A/B/C-n). Nothing here changes an LP coefficient, a
bound, a row, or any output of a run with `my.foresight = perfect` (A10); items 1–7 apply to chains (`myopic`, `rolling`) only.

1. **Stop threshold of a window (A-1; §7.0.11 item 6).** A window is stopped (the chain returns as in §7.0.15 item 8, `my.window_feasible`
   = `fail`, the finished windows written) when the UCAP deficit of the fixed fleet with no free accredited candidate exceeds
   $\varepsilon_{stop}$ = 1e-6 MW (the solver's primal feasibility tolerance 1e-9 divided by the power scale $k_P$ = 1e-3). `tol_q_abs_mw`
   (1e-3 MW) stays the scale of the health row's reported value only. A deficit in (1e-6, 1e-3] MW therefore stops the chain; it never
   reaches the solver and never raises `SolverError`.
2. **Top-level `periods_meta.json` of a chain (A-2).** It describes the whole case (every model year), as the top-level `ts` CSV tables
   do, not the last window; under `my.ts = per_year` it has one entry per model year.
3. **Top-level `run.json` `stage_s` of a chain (A-3).** Each entry (`build`, `presolve`, `solve`, `crossover`, …) is the sum over the
   decision windows; the PF and evaluation LPs are not included (their times are in `windows/pf`, `windows/eval`).
4. **Health row `my.regret_runs` (A-4; §7.0.11 item 8).** A chain's `health.csv` has one more row, `my.regret_runs`: value = the number of
   `fail` rows in the health reports of the perfect-foresight LP (`windows/pf`) and the evaluation LP (`windows/eval`); `pass` if 0, `fail`
   otherwise; `skipped` under `my.regret: off`. A `fail` gives a nonzero CLI exit code like any other failing health row and, in addition,
   marks the chain fingerprint `-INVALID` (`run.json` `valid` false), because the regret and unrecovered-cost tables rest on those two LPs. Other
   failing chain rows (`my.chain`, `my.regret_sign`, `my.fingerprint`, …) keep the general rule: health `fail` and a nonzero exit code;
   `valid` stays the fingerprint flag of §8.10 (conditioning, basis, window fingerprints) and is not a health summary (corrected
   2026-12-25, G8-11-fix4: the first wording said "`valid` false … like any other failing row", which no run does). Runs with `my.foresight = perfect` do not have the row. A stopped chain has no `my.regret_runs` row (no PF or
   evaluation LP is solved); a single-window chain has it as `pass`, value 0. A deficit above $\varepsilon_{stop}$ already in the first window
   leaves no finished window: the run raises `DataError` from the PRM precheck (item 1 applies from the second window on).
5. **Unrecovered cost of a storage vintage (A-5; §7.0.15 item 9).** For a storage resource the power and energy columns of one vintage are
   one asset: `unrecovered_usd` = $\max\bigl(0,\,-(\text{net}_P\,\hat x^P+\text{net}_E\,\hat x^E)\bigr)$, written on the `xP` row; the `xE` row's
   `unrecovered_usd` is blank. (The duration duals only move value between the two columns.) Non-storage rows are unchanged.
6. **Worst-window ranking (A-6; §7.0.15 item 4e).** The worst row over windows (and over years) is chosen by
   `fail` > `warn` > `skipped` > `pass`; a `skipped` row is never hidden by another window's `pass`.
7. **Undiscounted columns under `perpetuity` (A-7, C-1, C-2; data-schema §5).** With an infinite last span, undiscounted level columns
   (`pv_cost_by_year.undiscounted_usd`, `regret.csv` `z_*_undisc_usd`) are `inf` for $y_N$ and for `total` where the component is nonzero;
   `regret_undisc_usd` is **blank** for $y_N$ and for `total` (never a partial sum). Only PV columns are comparable across `my.eoh` values.
8. **`load.csv` under `per_year` with the hourly table (B-4; §7.0.12).** `load.csv` is validated at load time with the same rules as
   under `shared` (complete hours, no negative value): a malformed file raises `DataError` before any LP is built.
9. **`ts.shoulder_short` (B-6).** Under `per_year` the info row names the **shortest** year (smallest $k_{eff}$), ties to the earliest.
10. **Wording.** (a) (A-8) A chain's `objective`, `pv_cost_by_year` total and `z_total_usd_yr` include the constant $\sum_k\omega_kZ^0$
    (Gate 7 convention); `z_chain_usd` does not. `windows/pf/run.json` `fingerprint` is the chain's `input_fingerprint`. The top-level
    `conditioning.json` of a chain is the worst window's. (b) (B-3, F8-6-9) The per-year scoreboard sample of §7.0.12 item 3 is built when
    the scoreboard first scores a multi-year run; until then `scoreboard.read_sample` rejects a `per_year` run with an error. (c) (B-7)
    §7.0.12 item 1: candidate **capacity** never enters the features; candidate availability enters only through the §7.1.2
    $\kappa_r=1$ rule (a zone-group with no existing capacity in that year). (d) (B-8) §7.0.15 item 14(b): bit-identity holds when
    every value survives the loader's decimal parser exactly (e.g. ≤ 15 significant digits). (e) (C-3) the $N=1$ identities of §7.0.5 and
    §7.0.10 hold under `truncate`; under `perpetuity` the factor is $(1+\rho)/\rho$ (T8g). (f) (B-5) Under `shared` with
    `load_hourly_by_year`, `ts.fit` and `ts.shoulder` judge the case-level `load.csv` only; they are not evidence of fit in later years
    (C8-2 is; from amendment 3 the per-year fit is reported by `ts_fit_by_year.csv` and `ts.fit_year`, §7.0.17 item 5). (g) (B-2) Medoid choice under `per_year` is judged only through `ts_fit` and C8-2; `my.ts_year` does not re-derive
    $s_{q,y}$ or every feature block (open: review note). **Closed by G9-2 (gate-9.md §7, audit only):** under `per_year`,
    `ts.data_copy` also fails when a written $s_{q,y}$ (load, vre, fuel) differs from the audit's re-derivation (rel $10^{-12}$), and
    `my.ts_year` also fails when the forced blocks and reasons (every §7.1.3 rule and §7.1.3a) or any block's representative block differ
    from the audit's own §7.1.2–§7.1.5 selection on the year source data (`capex.audit.ts_select`). A passing row is unchanged.

#### 7.0.17 F-0.9 amendment 3 (G9-F10, G9-F11, DECISIONS 145; outputs and audit only: no LP, schema-string or version change)

Closes `reports/gate-8-review.md` M8-6/K8-3/A-10 (items 1–4) and M8-9/B-5 (items 5–8).

1. **Name.** The quantity of §7.0.11 item 7 is the **unrecovered cost of new builds**: file `unrecovered.csv`, column `unrecovered_usd`;
   definition, storage netting (§7.0.16 item 5) and row set unchanged. Runs write only the new names (no alias, no `stranded.csv`).
   Gate 8 artifacts keep the old names; a reader of stored artifacts (the C8-1 judge) accepts either. It covers **new vintages only**:
   existing plants are not in it, so it is not a stranded-asset estimate for the fleet.
2. **New columns of `unrecovered.csv`**, after the existing ones (`rent_note` stays, per column, §7.0.15 item 9). All three are per **asset**:
   for storage they stand on the `xP` row and are blank on the `xE` row, like `unrecovered_usd`.
   - `net_usd` = $\text{net}\,\hat x$, storage $\text{net}_P\hat x^P+\text{net}_E\hat x^E$; signed (positive = over-recovery), so `unrecovered_usd` $=\max(0,-$`net_usd`$)$.
   - `cost_usd` = $c^{case}\hat x$, storage $c^{case}_P\hat x^P+c^{case}_E\hat x^E$: the PV cost charged inside the case horizon, not the overnight cost.
   - `non_unique` = `true` iff `rent_note` is `non-unique` on the row; for storage, on the `xP` **or** the `xE` row; else `false`.
3. **`unrecovered_summary.csv`** (written with `unrecovered.csv`), key `vintage,tech`: one row per (vintage, tech) present, per (vintage, `total`),
   per (`total`, tech), and one (`total`, `total`) row, always present (zeros without builds). Columns, sums over the assets of the group:
   `unrecovered_usd`; `unrecovered_non_unique_usd` (the part with `non_unique` true); `non_unique_pct` = 100 × their ratio (blank if
   `unrecovered_usd` = 0); `net_usd`; `cost_usd`; `unrecovered_pct` = 100 × `unrecovered_usd`/`cost_usd` (blank if `cost_usd` = 0). The clip
   is per asset, before summing: over-recovery of one asset never offsets another in `unrecovered_usd`, only in `net_usd`.
4. **Quoting rule.** Any unrecovered figure in a report, dashboard or client text carries its non-unique share. ⚠ `net_usd` of a non-unique
   asset is equally one vertex's number. Both files belong to chains only; a stopped chain writes neither (§7.0.15 item 8).
5. **`ts_fit_by_year.csv`.** Written iff `my.ts = shared`, `load_hourly_by_year` is listed and `ts.mode = clustered` (`full_blocks` has no fit
   report). Columns `year,series,metric,value`: every §7.1.8 series and metric, for each $y\in\mathcal Y$, with
   - actual = the year source data of §7.0.12 item 1: the table's $D_{z,y,j,h}$, case availability, $\phi_{f,y}$, fleet $K^0_{r,y}$ (net load, $\kappa_r$);
   - model = the shared periods, map and weights $w_p$ with the data the LP uses in year $y$: load with $s_{z,y}$ (§7.0.12 item 4), the shared
     rescaled availability and fuel; `energy_err_pre` takes the same periods before any rescale.
   A ratio with denominator 0 is blank and not judged. Candidate builds are not in it (R1). A chain writes it once, for all case years.
6. **Health row `ts.fit_year`** (family `ts`), present iff item 5's file is. Value = the largest over years of statistic/limit, tolerance 1;
   `warn` if value > 1, else `pass`, never `fail`; `detail` names the worst year, series, statistic, its value and limit. Judged, in
   absolute value: the `ts.fit` statistics at the `ts.fit` limits (§8 hook 13) — `system_net_load` `dc_w1_rel` 0.03, `energy_err_pre` of any
   series 0.05, `corr_max_abs` 0.10, $s_{z,y}-1$ 0.05 — **and `system_net_load` `peak_err` at 0.03**. `ts.fit` has no peak limit, and the B-5
   miss (5.1 %) is a peak error, so its limits alone need not catch it; 0.03 is assumed (that of `dc_w1_rel`). The clipping residual
   does not depend on the year and stays in `ts.fit`. In a chain each window judges its own years; the top level is the worst window.
7. **Identity (A10).** `ts.fit`, `ts_fit.csv` and every other output are unchanged. A run without the table, or with `per_year` or
   `full_blocks`, has neither the file nor the row; a run with them gains exactly one file and one health row, same LP. Items 1–3 change
   chain outputs only and leave `perfect` runs byte-identical.
8. **Study step (required).** A study whose load shape or existing VRE fleet changes between model years and that uses `shared` must
   re-dispatch the final builds on the full chronology (the C8-2 evaluation LP: `full_blocks`, builds fixed, every model year; the years
   decouple, so they may be solved one by one) and report unserved energy (MWh) by year next to the expansion LP's own figure. ⚠ A `pass`
   of `ts.fit_year` does not replace it: the fit does not see built VRE or storage (Gate 8: LP 1,311 MWh, full chronology 23,171 MWh in 2040).

9. **Build clarifications (G9-F10/F11, recorded 2026-12-25).** (a) `non_unique` is written `true` / `false`. (b) `ts.fit_year` `detail`
   names the statistic with the largest statistic/limit ratio, which need not be the peak error (on `rts_gmlc_x_my_shift_1z`: 2040
   `corr_max_abs` 0.283 against 0.10, ratio 2.83; the 2040 net-load `peak_err` is −5.13 %, ratio 1.71); every statistic by year is in
   `ts_fit_by_year.csv`. (c) In a chain, each window folder and `windows/pf` hold the file for their own years, the top level stacks
   each case year once; `windows/eval` has the row without the file; a stopped chain has the row but no top-level file. (d) Fuel prices
   are compared in base-year dollars. (e) The C8-1 judge keeps its check label "J12 stranded value" for stored Gate 8 artifacts.

### 7.1 Representative periods (Gate 5; full spec F-0.5, DECISIONS 63, 64) — `ts.*`
Settled inputs: DECISIONS 3 (weighted 3-day periods, forced peak/scarcity periods, inter-period linking, no 8760
capex), 18 (fuel price as a clustering feature, forced extreme events), 23 (block-average scoring), 25/29 (daily fuel
price $\phi_{f,p,t}$), 26 (simplest first), 45 (weighted rep-period PDC is the price check), 63 (Gate 5 criteria).
Nothing here changes the LP when `ts.mode = full_blocks` and no storage is linked (§7.1.11).

#### 7.1.1 Blocks (the candidate pool)
- Year $y$, $D_y$ days, $H_y=24D_y$. Fixed calendar grid starting 1 Jan 00:00 local standard time (the hour
  convention of the case's series).
- Full blocks $j\in\mathcal J=\{1,\dots,J\}$, $J=\lfloor D_y/3\rfloor$; block $j$ = days $3j-2\dots3j$, hours $t=1..72$.
  Remainder $r_y=D_y\bmod3$; if $r_y>0$ there is one truncated block $\bar J=J+1$ of $h_r=24r_y$ hours.
  $\bar{\mathcal J}=\mathcal J\cup\{\bar J\}$ if $r_y>0$, else $\mathcal J$.
- Block fraction $\omega_j=1$ for $j\in\mathcal J$, $\omega_{\bar J}=r_y/3$. Identity $\sum_{j\in\bar{\mathcal J}}\omega_j=D_y/3$.
  Block length $h_j=72$, $h_{\bar J}=h_r$.
- Block boundaries are never shifted to fit events (keeps `block_map` trivial; risk R4).
- **Input contract.** Aggregation reads a **full-year source case**: $J$ periods with `rep_kind = full_block`
  ($w=1$, `source_start_date` = first day of block $j$, in block order) plus, if $r_y>0$, one period
  `rep_kind = remainder` carrying $t=1..h_r$ only. A `remainder` period is consumed by the aggregator (and by
  `full_blocks` via the §1.2 rule) and never passed to the LP as its own period. The §1.2 window exception does not
  apply: `clustered` needs the full identity $\sum w=D_y/3$, else `DataError` `ts.source_not_full_year`.
  RTS-GMLC 2020: $D=366$, $J=122$, $r_y=0$.

#### 7.1.2 Feature vector per block
Groups $g\in\mathcal G=\{$load, wind, solar, net_load, fuel$\}$, group weight $\omega_g\ge0$ (`ts.features.<g>`, default 1;
0 = group off). Per zone $z$ and hour $h=1..72$ of block $j$:
| Group | Series $x_{g,z,j,h}$ | Unit |
|---|---|---|
| load | $D_{z,j,h}$ | MW |
| wind | $\mathrm{CF}^{wind}_{z,j,h}=\sum_r\kappa_rA_{r,j,h}/\sum_r\kappa_r$ over $r\in\mathcal R^{VRE}_z$ with `tech` ∈ {`wind`, `offshore_wind`} | – |
| solar | same over `tech` ∈ {`solar_pv`, `solar_rtpv`, `csp`} | – |
| net_load | $NL_{z,j,h}=D_{z,j,h}-\sum_{r\in\mathcal R^{VRE}_z}A_{r,j,h}K^0_r$ (all VRE as typed in the case, incl. hydro typed VRE) | MW |
| fuel | per fuel hub $f$ used by a thermal resource: the 3 daily prices $\phi_{f,j,d}$, $d=1,2,3$ (hour $24(d-1)+1$ of the block; not 72 repeats) | $/MMBtu |
$\kappa_r=K^0_r$ if the zone-group has existing capacity, else $\kappa_r=1$ over its candidates; a zone with no resource
of the group has no coordinate for it. Net load uses the **existing** fleet $K^0$ (risk R1).
Fuel enters only if daily prices vary (DECISIONS 29); a case with one price per year has zero variance and the group
drops out by the rule below (RTS-GMLC: all fuel series dropped, risk R5).

**Normalisation (z-score per series, whole year).** For each series $(g,z)$ (fuel: $(f)$): $\mu,s$ = mean and population
standard deviation over all full-block values ($J\cdot72$ hours; fuel $J\cdot3$ days). If $s\le10^{-9}\max(1,|\mu|)$ the
series is **dropped** (info `ts.feature_dropped`, listed in `periods_meta.json`). Coordinate value
$\tilde x=(x-\mu)/s\cdot\sqrt{\omega_g\,\zeta_{g,z}/n_g}$ with $n_g=72$ (hourly) or 3 (fuel), so each group contributes on
average $\omega_g$ to a squared distance regardless of its length or zone count.

**Multi-zone.** Zones are concatenated coordinates (one clustering for all zones, so one medoid keeps cross-zone
correlation). Zone weights $\zeta_{g,z}$, $\sum_z\zeta_{g,z}=1$ per group, `ts.zone_weighting`: `energy` (default) — load,
net_load: zone share of annual load energy; wind, solar: zone share of $\sum\kappa_r$ of the group; fuel $1/|\text{hubs}|$.
`equal` — $1/|\mathcal Z_g|$. A dropped series (below) takes no weight: ζ is renormalised over the group's surviving
series (amendment 1). Feature matrix $X\in\mathbb R^{J\times F}$, float64, columns in a fixed order (group order
above, then zone id in `zones.csv` order, then hour; fuel by hub id sorted).

#### 7.1.3 Forced periods — `ts.forced.*`
Selected on the full year **before** clustering, from system (sum over zones, coincident) series on full blocks:
| Switch (default) | Rule: block $j^*$ = | `forced_reason` |
|---|---|---|
| `peak_load` (on) | $\arg\max_j\max_h\sum_zD_{z,j,h}$ | `peak_load` |
| `peak_net_load` (on) | $\arg\max_j\max_h\sum_zNL_{z,j,h}$ | `peak_net_load` |
| `min_vre` (on) | $\arg\min_j\sum_h\sum_z\sum_{g\in\{wind,solar\}}\mathrm{CF}^g_{z,j,h}\sum_r\kappa_r$ (72-h VRE energy drought); skipped if the case has no wind/solar | `min_renewable` |
| `max_fuel_price` (on) | $\arg\max_j\frac13\sum_d\phi_{f^*,j,d}$, $f^*$ = `ts.forced.fuel_hub` (default: hub with the largest mapped thermal $K^0$, tie → smallest id); skipped (info `ts.forced_skipped`) if that series was dropped | `max_fuel_price` |
| `min_margin` (off) | $\arg\min_j\min_h[\sum_{r\in\mathcal R^{TH}\cup\mathcal R^{VRE}}A_{r,j,h}K^0_r+\sum_{r\in\mathcal R^{ST}}P^0_r-\sum_zD_{z,j,h}]$; equals peak net load while $A^{TH}\equiv1$, so on only once outages exist (Gate 14) | `min_margin` |
| `events` ([]) | list of `{name, start, end}` dates: **every** full block overlapping [start, end]; an event touching the remainder block is a `DataError` | `event:<name>` |
Ties: earliest block. A block picked by several rules is forced once, reasons joined with `|` in the table order above.
$\mathcal F$ = forced set, $n_F=|\mathcal F|$. `DataError` `ts.too_many_forced` unless $k_c=$ `ts.n_periods` $-n_F\ge1$;
`DataError` also if $k_c$ exceeds the pool $|\mathcal J\setminus\mathcal F|$. A `ts.forced.fuel_hub` that has no `fuel_prices` rows or
no mapped thermal unit is a `DataError` (unknown value, A1); `ts.forced_skipped` is only for a real hub whose series was
dropped as constant (amendment 1).
Example: Winter Storm Elliott (2022-12-23..25, days 357–359) spans blocks 119 and 120 → 2 forced periods.
**Weight rule for extremes:** a forced block is removed from the pool, becomes its own period with $w_p=1$ **exactly**
(it represents only itself), is never rescaled (§7.1.6) and never receives the remainder (tsam "append"-type extreme
periods, not "new cluster centre", which inflates the extreme's weight; Kotzur et al. 2018a; tsam docs — verify names).

#### 7.1.3a Peak-shoulder periods — `ts.shoulder.*` (F-0.7; gate-6.md §2 A1, DECISIONS 94, 95)
Why: on the energy-only X-family the peaker is paid by the ~13 weighted hours of highest net load; X(12) kept the single peak
block exact ($w=1$) but averaged the rest of the top of the net-load duration curve into medoids, so it under-built CT by ~14%
(gate-5b-review §1). This step keeps the blocks that hold those hours as forced periods, so the top-$H$ hours are modelled exactly.
Runs after §7.1.3 (the forced set $\mathcal F$ incl. `events`) and before §7.1.4, only if $k=$ `ts.shoulder.k` $>0$.
1. **Hours.** System net load $NL_{j,h}=\sum_zNL_{z,j,h}$ over **full blocks** $j\in\mathcal J$, $h=1..72$ (§7.1.2 definition: existing
   fleet $K^0$; the remainder block is excluded, as in §7.1.3). Order all $J\cdot72$ hours by $NL$ descending, ties by
   $(j,h)$ ascending; $T^*$ = the first $H$ = `ts.shoulder.hours` hours ($H>J\cdot72$ is a `DataError`). $L^*=NL$ of the
   $H$-th hour (reported).
2. **Covered.** $c_j=|T^*\cap\{(j,h)\}|$. Hours of $T^*$ in blocks already in $\mathcal F$ are covered.
3. **Greedy.** For $i=1..k$: among $j\in\mathcal J\setminus\mathcal F$ with $c_j>0$, pick the largest $c_j$; tie → larger
   $\max_hNL_{j,h}$; tie → smaller $j$. Add $j$ to $\mathcal F$ with `forced_reason = shoulder`. If no block with $c_j>0$ is left,
   stop and emit info `ts.shoulder_short` (value $k_{eff}<k$). Since $c_j$ of an unselected block never changes (blocks are
   disjoint), the greedy order is simply: unforced blocks with $c_j>0$ sorted by $(-c_j,-\max_hNL_{j,h},j)$, first $k$ taken.
4. **Weights and budget.** Shoulder blocks are forced periods under the §7.1.3 weight rule ($w_p=1$ exactly, never rescaled,
   never take the remainder). $n_F=|\mathcal F|$ includes them, so $k_c=$ `ts.n_periods` $-n_F$; `ts.too_many_forced` and the
   pool-size `DataError` of §7.1.3 apply unchanged. A block already forced for another reason is never a shoulder block, so
   `forced_reason` is never joined with `shoulder`.
5. **Coverage** $=\big(\sum_{j\in\mathcal F}c_j\big)/H$ (all forced blocks, incl. peak/event ones), in $[0,1]$.
Deterministic (no seed); selection is preprocessing, no MILP (DECISIONS 77); periods are then ordered by representative
block index as §7.1.5, so shoulder periods interleave with medoids by date.
Known limits: (L1) $NL$ uses the existing fleet, so on greenfield cases (`_green`, `_green_cp`, $K^0=0$) $T^*$ is the top of
**load**, not of the built fleet's net load (same as risk R1); (L2) only full 3-day blocks are kept, so each shoulder period also
brings 71 non-top hours at $w=1$ — the medoid weights still carry the rest of the year, and §7.1.6 rescales non-forced periods
to the remaining energy; (L3) the hours $H+1\dots$ stay averaged.

**F-0.7 amendment 3 — `ts.shoulder` wording (G6-10 spec trace, DECISIONS 100, `reports/gate-6-spec-trace.md`; LP, schema and
version unchanged; item 4 fixed by G6-10-fix1, 2026-12-23: `capex.audit.ts._audit_select`).**
1. *`periods_meta.json` `shoulder` keys* (§7.1.9): `hours` ($H$), `l_star` ($L^*$), `k`, `k_eff`, `coverage`, and `blocks` = list in
   greedy order of `{block` (1-based $j$), `c_j`, `max_nl}`. Only with $k>0$.
2. *`ts.shoulder_short`* is written twice: an `infos` entry of `periods_meta.json` (`code`, `k`, `k_eff`, `why`) and a health row
   (family `ts`, status `pass` — information, never warn or fail — value $k_{eff}$, tolerance $k$).
3. *Budget.* $k$ is never reduced to fit `ts.n_periods`: if $n_F$ (shoulder blocks included) leaves $k_c<1$ the run stops with
   `ts.too_many_forced` (T6s: `ts.n_periods` = 4, $k=3$).
4. *Independent recompute.* The `ts.shoulder` check (§8 hook 13) recomputes $T^*$, $c_j$, the greedy list, $k_{eff}$ and coverage with
   the **audit's own code**: it must not call the production selection (`capex.ts.shoulder.select`). It may share the source reader
   and the system-net-load sum (`read_source`, `read_fleet`, `system_net_load`), as the other hook-13 checks do. Reason: M23 is a
   code-level fault; a check that calls the same selection function passes it (G6-10 reproduced this on T6s, $k=1$: b80 picked,
   `ts.shoulder` pass). The check also compares each shoulder period's system net load with its source block's (tol $10^{-12}$, the
   `ts.data_copy` tolerance), which the code already does.
5. *M23/M24 hooks.* M23 = the ranking key of the shoulder selection in `capex.ts.shoulder` (code level). M24 = the §7.1.6 rescale
   applied to shoulder periods. Verifier tests may emulate either at `capex.run.load_case` (period data replaced or scaled), but
   M23 must also be caught in its code-level form (item 4).
6. *A10 with an explicit `ts.shoulder.k: 0`.* Canonical outputs, LP, `periods.csv`, `block_map.csv` and the fingerprint's `ts`
   component (resolved config, no `shoulder` entry at $k=0$) equal the F-0.6 run. The fingerprint's `config` component is the
   case manifest **as written** (§8.10), so an explicit `ts.shoulder.k: 0`, like any explicitly written default, changes that
   component and the digest. Identity tests compare with version/git fields masked and an explicit off value dropped.
7. *Named sets.* "X-family" = `rts_gmlc_x`, `_ret`, `_hgas`, `_green`, `_green_cp`, `_lcstor`; "C(n\*)" = `rts_gmlc` (Gate 5's
   clustered case) at its own `ts.n_periods`.

**A2 — tail weight fit (contingent; not in F-0.7).** Built only if A1 fails gate-6.md §3 at $N=12$ and 16 (DECISIONS 94(1)).
Sketch: refit non-forced weights by a small LP, $\min\sum_\ell\lvert\sum_pw_pc_{p,\ell}-H_\ell\rvert$ over levels $\ell$ (the $T^*$ levels
and a decile grid), $c_{p,\ell}=|\{t:NL_{p,t}\ge\ell\}|$, $H_\ell$ actual hours, s.t. $\sum w=D_y/3$, forced $w=1$, $w_p\ge1$,
$\lvert w_p-w^0_p\rvert\le0.5\,w^0_p$. It breaks $w_p=\sum_{\mathrm{rep}(j)=p}\omega_j$ (`ts.weights`), so its spec patch must first define
how `block_map` chronology, §7.2 linking and the C4 day counts use refit weights.

#### 7.1.4 Clustering — `ts.method = ward_medoid` (only value)
Pool $\mathcal J\setminus\mathcal F$, rows of $X$. Agglomerative hierarchical clustering with Ward's criterion (Ward 1963),
cut at $k_c$ clusters; representative = medoid.
1. Start: each pool block is a cluster, id = its block index. Squared Euclidean distances by explicit element-wise
   differences and `sum` along the feature axis (no matmul/BLAS, so the summation order does not depend on threads).
2. Merge cost $\Delta(A,B)=\frac{|A||B|}{|A|+|B|}\lVert c_A-c_B\rVert^2$ ($c$ = centroid), updated by Lance–Williams. Merge
   the pair with the smallest $\Delta$; **tie** (exact float equality) → smallest $(\min A,\min B)$ lexicographically
   ($\min A$ = smallest block index in $A$); the new cluster's id is $\min(A\cup B)$. Repeat until $k_c$ clusters.
3. Medoid of cluster $C$: $m_C=\arg\min_{i\in C}\sum_{i'\in C}\lVert\tilde x_i-\tilde x_{i'}\rVert^2$; tie → earliest block.
4. API (unit-testable without a case): `capex.ts.ward_medoid(X, k) -> (labels, medoids)`, labels = cluster id per row.
   A verifier may cross-check partitions against `scipy.cluster.hierarchy.linkage(X, "ward")` on tie-free data.
No random number is used, so there is **no seed**: the fingerprint records `seed: none` with the full `ts.*` config; the
manifest key `seed` (data-schema §1.1) is not read by `ts`. Same inputs + code + package versions ⇒ byte-identical
`periods.csv`, `block_map.csv`.
Why (DECISIONS 26, 63(1)): deterministic without initialisation; nested in $k$ (the $k$ and $k+1$ partitions differ by
one split, so `n_periods` sweeps are monotone); trivial cost at $J\le122$; medoids are real blocks, keeping intra-block
chronology and cross-zone and weather–fuel co-movement (Kotzur et al. 2018a; Nahmmacher et al. 2016 use Ward for
representative days; Teichgraeber & Brandt 2019 favour medoid representatives — verify wording). GenX
(`TimeDomainReduction`) and PyPSA via tsam use similar pipelines; ReEDS uses clustered representative days (verify
current docs). k-means/k-medoids are not built (seeds or MILP); a later gate may add one with a ledger row.

#### 7.1.5 Periods, assignment, weights
- Periods $\mathcal P=\mathcal F\cup\{m_C\}$, ordered by representative block index, ids `p001..` in that order;
  `rep_kind` = `forced` or `medoid`; `source_start_date` = first day of the representative block;
  `cluster_size_blocks` = number of full blocks mapped to it.
- Assignment $\mathrm{rep}:\bar{\mathcal J}\to\mathcal P$: forced block → itself; pool block → its cluster's medoid period;
  remainder block $\bar J$ → the **non-forced** period whose representative's first $h_r$ hours (and first $r_y$ fuel days)
  are nearest in the same scaled feature space (coordinates truncated, same scale factors; tie → earliest). This is the
  §1.2 rule with the candidate set restricted to non-forced periods (DECISIONS 63(9)).
- Weights $w_p=\sum_{j:\mathrm{rep}(j)=p}\omega_j$. Then $\sum_pw_p=D_y/3$ by construction (load check tol $10^{-9}$ still
  applied), $w_p\ge1$, forced $w_p=1$, $w_p\le J+1$ (§6 scaling range $w\le122$ holds for $D_y\le366$).
- Period data = the representative block's 72 hours of $D$, $A$ and $\phi$ ($\phi_{f,p,t}=\phi_{f,\text{rep block},\lceil t/24\rceil}$,
  §1.4), then rescaled (§7.1.6). Resource and network data are unchanged.
- `ts.mode = full_blocks`: $\mathcal P=\mathcal J$, $\mathrm{rep}(j)=j$, remainder by the §1.2 rule (any period), no
  rescale — Gate 4 behaviour.
- **Identity (T6a):** `clustered` with $n_{periods}=J$ and every forced rule off gives singleton clusters, so periods,
  weights, `block_map` and all period data tables equal `full_blocks` (rescale snaps to 1 by the §7.1.6 rule); only
  `rep_kind` (`medoid`) and `cluster_size_blocks` differ in `periods.csv`, and the LP is identical. Clustered period ids are
  always `p001…` in representative-block order, so the identity assumes the source names its full blocks `p001…pJ`
  (every F-0.5 case does; amendment 1).

#### 7.1.6 Annual totals — `ts.rescale.{load, vre, fuel}` (default all on; `clustered` only)
Medoids do not preserve annual sums. For each series $q$ (load per zone; availability per resource $r\in\mathcal R^{VRE}$ as
$A_r$; fuel per hub) let $T_q$ = actual annual sum over all $H_y$ hours (fuel: time-weighted over $D_y$ days),
$F_q=\sum_{p\in\mathcal F}w_p\sum_tq_{p,t}$, $C_q=\sum_{p\notin\mathcal F}w_p\sum_tq_{p,t}$ (the remainder's share is inside
$w_p$; its truncated hours are counted as the period's full 72 h, §1.2). Factor $s_q=(T_q-F_q)/C_q$; if
$|s_q-1|\le10^{-12}$ set $s_q=1$; if $C_q=0$ set $s_q=1$. Apply to non-forced periods: $q\leftarrow s_qq$; availability then
clipped $A\leftarrow\min(1,A)$ (no iteration; the clipped energy is reported as `rescale_residual`). Forced periods are
never rescaled. Output `ts_rescale.csv` (series, $s_q$, residual). Effect: weighted annual load energy and fuel mean exact;
VRE energy exact up to clipping. Thermal $A$ is not rescaled (all 1 until Gate 14).

#### 7.1.7 Objective and prices under weights (unchanged form)
Objective = §2.3 with these $w_p$; investment terms annual and unweighted. Every per-hour dual converts with the §3 table
($\pi=y/w_p$ etc.); a forced period has $\pi=y$. **Chronological reconstruction** for scoring and linking:
$\hat q_{z,j,t}=q_{z,\mathrm{rep}(j),t}$ for every block, $t\le h_j$; each reconstructed hour carries the calendar of the
**real** block $j$ (`block_start_date` + $t-1$ h), not the representative's dates. Price-setter shares (§4) are weighted by
$w_p$ — identical to weighting the reconstruction by $\omega_j$.

#### 7.1.8 Fit report (`ts_fit.csv`, every aggregation; computed on data before the solve)
For each series $q$ in {load, wind, solar, net_load per zone; system load; system net load; fuel per hub}: model
distribution = values $q_{p,t}$ (after rescale) with weight $w_p$; actual = all $H_y$ hours.
| Metric | Definition |
|---|---|
| `energy_err_pre` | $(\sum_pw_p\sum_tq^{\text{pre-rescale}}_{p,t}-T_q)/T_q$ |
| `peak_err` | $(\max_{p,t}q_{p,t}-\max q)/\max q$; `trough_err` likewise with min |
| `dc_w1_rel` | Wasserstein-1 between actual and weighted model distribution / mean$\lvert q\rvert$ (duration-curve area error; exact step-function merge as §7.1.10) |
| `dc_nrmse` | RMSE of the two quantile functions at $u=0.005,0.015,\dots,0.995$ / mean$\lvert q\rvert$ |
| `ramp_dc_w1_rel` | `dc_w1_rel` of 1-h ramps $q_t-q_{t-1}$, $t=2..72$ (system net load; reported) |
| `profile_nrmse` | $\sqrt{\sum_j\omega_j\sum_h(q_{j,h}-\hat q_{j,h})^2/\sum_j\omega_jh_j}$ / mean$\lvert q\rvert$ |
| `nl_tail_err_h` | (F-0.7, only with `ts.shoulder.k` $>0$; system net load only) for rank $r\in\{1,13,50,100,H\}$ (distinct, $\le H_y$): level $L_r$ = $r$-th largest actual hourly value over all $H_y$ hours; value $=\sum_pw_p|\{t:NL_{p,t}\ge L_r\}|-|\{\text{actual hours}\ge L_r\}|$ (weighted model hours minus actual hours, h/yr; post-rescale model data); one row per $r$, series `system_net_load`, metric `nl_tail_err_h@<r>` (the `series,metric,value` schema is unchanged) |
| `corr_max_abs` | max over series pairs of $\lvert\rho^{model}-\rho^{actual}\rvert$, Pearson, model $w_p$-weighted; hourly series of this table (fuel at daily resolution, paired with daily means) |

#### 7.1.9 Outputs
`periods.csv` (data-schema §2.1 incl. `forced_reason`, `cluster_size_blocks`), `block_map.csv` (§2.2: `block_j`,
`block_start_date`, `period_id`, `weight_fraction` $=\omega_j$, `hours` $=h_j$), `ts_fit.csv`, `ts_rescale.csv`,
`periods_meta.json` (config, feature columns and dropped series, $\mu,s$ per series, $\zeta$, forced selections with their
values (F-0.7 with $k>0$: a `shoulder` object — $H$, $L^*$, $k$, $k_{eff}$, coverage, and per shoulder block $j$, $c_j$,
$\max_hNL_{j,h}$), merge history as a linkage table from $|\text{pool}|$ down to $k_c$, its SHA-256). Written for every F-0.5 case
(`full_blocks`: trivial map, no fit/rescale files); never for an earlier-version case (§7.1.11).

#### 7.1.10 Weighted rep-period price sample, PDC, monthly and daily metrics (architecture-spec §C, DECISIONS 45, 63(11))
DECISIONS 45: prices come from the weighted rep-period run; the full-year fixed-fleet dispatch is only a check of
period selection (C6 below). One function, `capex.scoreboard`, computes every metric here from audit outputs only.
- **C1 Sample.** Location $z$ (zone; "system" = load-weighted over zones, $\pi^{sys}_{p,t}=\sum_zD_{z,p,t}\pi_{z,p,t}/\sum_zD_{z,p,t}$).
  Model sample = multiset $\{(\pi_{z,p,t},w_p)\}$ over $p$, $t=1..72$; total weight $\sum_p72w_p=H_y$, so each modeled
  hour counts $w_p$ real hours. $\hat F(x)=\frac1{H_y}\sum_pw_p|\{t:\pi_{z,p,t}\le x\}|$; $\hat Q(u)=\inf\{x:\hat F(x)\ge u\}$
  (left-continuous, no interpolation). Reference $F,Q$ alike from a reference run (R0, X0, FY: its own weights) or the
  $H_y$ actual DA LMPs (real 2024\$, benchmarks §2). The reconstruction (§7.1.7) has the same distribution; the PDC uses
  the weighted sample, calendar metrics the reconstruction.
- **C2 PDC distance.** $W_1=\int_0^1|\hat Q-Q|\,du$, **exact** by merging the two step functions on the union of their
  breakpoints (no binning); `w1_rel` $=W_1/\overline{\pi^{ref}}$. Trimmed $W_1^{[0,0.95]}=\int_0^{0.95}|\hat Q-Q|\,du$, same
  normaliser. Signed quantile errors at $u\in\{0.05,0.25,0.50,0.75,0.95,0.99\}$; weighted shares of hours with $\pi>100$
  and $\pi\le0$. **Degenerate hours:** where §4 gives an interval (`CAPACITY_RENT`/`DEGENERATE`: [`price_lo`,
  `price_hi`], `price_hi` capped at VOLL — every `CAPACITY_RENT` hour, sub-tag `DEGENERATE` or `INVESTMENT_MARGIN`, and a
  non-unique `dcpf` loop hour (§7.4a.7); `BLACKOUT`: VOLL) the sample uses the midpoint and every metric row that
  includes such an hour carries `degenerate_midpoint = true`; lower/upper envelope PDCs (all such hours at `price_lo` /
  `price_hi`) are reported with their $W_1$. Until Gate 9 the upper tail is not judged: the trimmed distance is the
  enforced form; full $W_1$, p95, p99, share $>\$100$ and $\le\$0$ are `baseline`.
- **C3 Monthly on/off-peak means.** Mean of $\hat\pi_{z,j,t}$ over reconstructed hours in (month $m$, block $b$) by the
  real calendar (PJM on-peak definition, benchmarks §2; RTS-GMLC uses the same clock rule on its own calendar, no
  holidays); the remainder counts its $h_r$ hours once. `onpeak_mismatch_share` = share of reconstructed on-peak hours
  whose representative hour was itself off-peak (reported; day-type feature only as a later ledger item, DECISIONS 63(11)).
- **C4 Daily spreads.** Day $k\in\{1,2,3\}$ of period $p$ has $\Delta_{z,p,k}=\max-\min$ of $\pi_{z,p,t}$ over hours
  $24(k-1)+1..24k$, standing for $n_{p,k}=|\{j\in\mathcal J:\mathrm{rep}(j)=p\}|+\mathbf 1[\mathrm{rep}(\bar J)=p\wedge k\le r_y]$ real
  days; $\sum_kn_{p,k}=3w_p$, $\sum_{p,k}n_{p,k}=D_y$. Distribution (M4): $\{(\Delta_{p,k},n_{p,k})\}$. Monthly mean (M1.5):
  each real day of block $j$ gets $\Delta_{\mathrm{rep}(j),k}$ and its own month. Rows carry `degenerate_midpoint` as C2.
- **C5 Hourly correlation (M1.3)** from the reconstruction is `info` only (its chronology is synthetic).
- **C6 Period-selection check.** Same case and fleet (the rep-period run's built capacities fixed, $X^{max}=0$),
  `ts.mode = full_blocks`, same `storage.inter_period`: reference $F^{fy}$. Report $W_1(\hat F,F^{fy})/\overline{\pi^{fy}}$
  (aggregation error) next to $W_1(\hat F,F)$ and $W_1(F^{fy},F)$ when actuals exist. No client output is taken from it.
- **C7 Outputs** (written by `capex.scoreboard` under `reports/scoreboard/<run_id>/`, not into `outputs/<run_id>/`, so
  canonical run outputs are unchanged): `pdc.csv` (`location, year, curve` ∈ {`model`, `model_lo`, `model_hi`,
  `reference`}, `u, price` at $u=0.0005,0.0015,\dots,0.9995$ — for plotting; metrics are exact, not from this grid);
  `daily_spread.csv` (`location, period_id, day_k, n_days, spread_usd_mwh, degenerate_midpoint`);
  `must_run_watch.csv` (below); scoreboard rows (benchmarks §8) with `block`, `degenerate_midpoint`, `curve_basis` ∈
  {`weighted_rep`, `fullyear`} and `lmp_components` = `energy+congestion` (no loss component, §7.4a: loss 0).
- **Must-run watch** (report only; DECISIONS 63(19); Gate 12a baseline). Per run: weighted hours with system
  $\pi\le\$0.01$; per tech in {`nuclear`, `coal`, `gas_cc`} with `x_pmin_mw` $P^{min}_r$ given: share of weighted unit-hours
  with $g_{r,p,t}<P^{min}_r-tol_q$ (including $g=0$) and energy below Pmin $\sum_pw_p\sum_t(P^{min}_r-g_{r,p,t})^+$ (MWh/yr).
- **Multi-year (C8, Gate 7+):** per model year with its own periods; a PDC is compared with actuals only for backcast years.

#### 7.1.11 Switches, versioning, identity
| Key | Values (default) | Off state |
|---|---|---|
| `ts.mode` | `full_blocks` \| `clustered` | `full_blocks` |
| `ts.n_periods` | int ≥ 1 incl. forced (default 12 with `clustered`: the Gate 5 sweep result, DECISIONS 63(8), 73(1)) | – |
| `ts.method` | `ward_medoid` | – |
| `ts.features.{load,wind,solar,net_load,fuel}` | float ≥ 0 (1 each) | 0 |
| `ts.zone_weighting` | `energy` \| `equal` (`energy`) | `equal` |
| `ts.forced.{peak_load,peak_net_load,min_vre,max_fuel_price}` | bool (true) | false |
| `ts.forced.min_margin` | bool (false) | – |
| `ts.forced.events`, `ts.forced.fuel_hub` | list of `{name,start,end}` ([]), hub id (auto) | [] |
| `ts.rescale.{load,vre,fuel}` | bool (true) | false |
| `storage.inter_period` | `off` \| `flagged` \| `all` (`flagged`) | `off` |
| `ts.shoulder.k` | int ≥ 0 (0) — F-0.7, §7.1.3a | 0 |
| `ts.shoulder.hours` | int ≥ 1 (100); valid only with `ts.shoulder.k` > 0 — F-0.7 | – |
**F-0.7:** the two `ts.shoulder.*` keys require case `formulation_version: F-0.7` (`DataError` otherwise, naming the key); F-0.7
is a superset of F-0.6 and F-0.5. With $k=0$ (or the keys absent) an F-0.7 case is A10-identical to the same case at F-0.6.
Every other key above is an **F-0.5 input**: it requires case `formulation_version: F-0.5` (`DataError` otherwise, naming the
key), as are `rep_kind = remainder` rows. `ts.*` sub-keys other than `ts.mode` are a `DataError` unless
`ts.mode = clustered`. With `ts.mode` absent or `full_blocks` and no linked storage, the LP and every canonical output
of an F-0.5 case equal those of the same case declared F-0.4, apart from the hook-13 files (§7.1.9) and the `ts` family
rows of `health.csv`/`health_report.md` (amendment 1). On a non-block period set (`single`, a window) the trivial
`block_map` has one row per period, so a linked storage links those periods in listed order, year-cyclic (allowed; for one
period it equals cyclic storage with a free start level). F-0.4-and-earlier
cases are untouched: T1–T4 (`F-0.2`), `pjm5` (`F-0.3`) and the Gate 4 RTS cases (`F-0.4`) keep their goldens (A10).

### 7.2 Inter-period storage (Gate 5; full spec F-0.5) — `storage.inter_period ∈ {off, flagged, all}` (default `flagged`)
Linked set $\mathcal R^{LD}$: `off` → ∅; `flagged` → storage with `long_duration = true` (`resources.csv`); `all` → $\mathcal R^{ST}$.
Unlinked storage keeps the Gate 1 cyclic rows (`st_soc` with $t^-$, `st_emax`) unchanged.
Method: superposition of an intra-period trajectory and a chronological boundary state (Kotzur et al. 2018b; same idea
in Gabrielli et al. 2018; "system states" linking of Tejada-Arango et al. 2018 not adopted).

**Variables** ($r\in\mathcal R^{LD}$; appended after block-0 and network columns, §0 A3; scaled as `soc`, GWh)
| Label | Symbol | Index | Bounds | Unit |
|---|---|---|---|---|
| `soc` (reused) | $e_{r,p,t}$ = intra-period SOC change since the start of the period | $p$, $t=1..72$ | **free** | MWh |
| `soc_hi` | $\overline e_{r,p}$ | $p$ | $\ge0$ | MWh |
| `soc_lo` | $\underline e_{r,p}$ | $p$ | $\le0$ | MWh |
| `soc_b` | $B_{r,j}$ = SOC at the start of block $j$ | $j\in\bar{\mathcal J}$ | $\ge0$ | MWh |
The bounds on `soc_hi`/`soc_lo` encode $e_{r,p,0}=0$ inside the envelope.

**Constraints**
- `st_soc[r,p,t]` (non-cyclic start): $e_{r,p,t}-(1-\sigma_r)e_{r,p,t-1}-\eta^c_rc_{r,p,t}+d_{r,p,t}/\eta^d_r=0$, $e_{r,p,0}\equiv0$.
- `st_imax[r,p,t]`: $e_{r,p,t}-\overline e_{r,p}\le0$; `st_imin[r,p,t]`: $e_{r,p,t}-\underline e_{r,p}\ge0$.
- `st_link[r,j]`, $j\in\bar{\mathcal J}$: $B_{r,j^+}-(1-\sigma_r)^{h_j}B_{r,j}-e_{r,\mathrm{rep}(j),h_j}=0$, $j^+=j+1$, cyclic year
  $(\max\bar{\mathcal J})^+=1$.
- `st_link_hi[r,j]`: $B_{r,j}+\overline e_{r,\mathrm{rep}(j)}-x^E_r\le E^0_r$.
- `st_link_lo[r,j]`: $(1-\sigma_r)^{72}B_{r,j}+\underline e_{r,\mathrm{rep}(j)}\ge0$.
- `st_pwr`, `st_dur_*` unchanged; `st_emax` is **not** written for linked storage (replaced by `st_link_hi`).
Chronological SOC $e^{chr}_{r,j,t}=(1-\sigma_r)^tB_{r,j}+e_{r,\mathrm{rep}(j),t}$, $t=1..h_j$ (exact superposition; the
remainder block has $h_r$ real hours, so `soc_chron.csv` and `storage.link_bounds` stop at $h_r$ there, amendment 1). With $\sigma_r=0$ the envelope
rows are exact ($0\le e^{chr}\le E_r$ ⇔ the two link rows); with $\sigma_r>0$ they are conservative (sufficient, slightly
tighter; risk R8). The remainder block uses its period's full envelope (conservative) and $e$ at $h_r$; its objective
weight still covers all 72 h of its period (§1.2 mismatch, risk R7; absent in RTS-GMLC 2020). No objective terms.
Size per linked resource: $|\bar{\mathcal J}|$ cols + $3|\bar{\mathcal J}|$ rows + $2|\mathcal P|$ cols + $144|\mathcal P|$ rows.
Conditioning (§6.2): new coefficients are 1 and $(1-\sigma)^{h}$ ($\ge(1-\sigma)^{72}$); a `warn` from them is explained in
the evidence, not a reason to rescale.

**Identities.** `ts.mode = full_blocks`, $r_y=0$, `inter_period = all` is an exact chronological full-year dispatch (storage
carried across all block boundaries, year-cyclic) — the Gate 5 reference run R0. `inter_period = off` with any `ts.mode` is
exactly Gate 1 storage (T5d).

**Network (F-0.4 adaptation).** `st_link*`, `st_imax/imin` have no network coefficients, so under `tx.model = dcpf` (angle or
PTDF form) they are written unchanged and linking adds no network term (T5g). The §7.4a.7 S2 storage rows of the case-(c)
interval LP take the linked water value $v_{r,p,t}=-y^{soc}_{r,p,t}/w_p$ (the definition is unchanged; only the row it is
read from is the non-cyclic `st_soc`).

**Duals** (extend the §3 table; canonical convention)
| Row | Raw sign | Economic quantity | Conversion | Unit |
|---|---|---|---|---|
| `st_soc[r,p,t]` (linked) | free | water value, $w_p$-weighted mean over the blocks $p$ represents | $v=-y/w_p$ | $/MWh |
| `st_link[r,j]` | free, normally $\le0$ | inter-period water value of 1 MWh carried into block $j^+$ | $V_{r,j}=-y$ (**no** $/w$: one row per real block) | $/MWh |
| `st_link_hi[r,j]` | $\le0$ | energy-capacity rent in block $j$ | $\rho^E_{r,j}=-y$; $R^E_r=\sum_j\rho^E_{r,j}$ | $/MWh-yr |
| `st_link_lo[r,j]` | $\ge0$ | value of relaxing the empty limit | $y$ | $/MWh |
| `st_imax` / `st_imin` | $\le0$ / $\ge0$ | pass envelope rents to the link rows | stationarity of `soc_hi`: $\sum_ty^{imax}_{r,p,t}=\sum_{j:\mathrm{rep}(j)=p}y^{hi}_{r,j}$ when $\overline e>0$; `soc_lo` alike with $y^{imin}$, $y^{lo}$ | – |
Stationarity of $d$, $c$ is unchanged, so `STORAGE_DIS` ($\pi=VOM+v/\eta^d$) and `STORAGE_CH` ($\pi=\eta^cv$) apply as
written in §4 with this $v$ (A8: no new class). Zero profit (§3 check 5) and the storage revenue identity (§3 check 6)
hold with $R^E$ from `st_link_hi` (the `st_link_lo` RHS is 0, so it adds no rent term).
Outputs: `storage.parquet` keeps `soc_mwh` = $e$ (intra-period) for linked storage, with `cyclic_closure_residual` empty;
new `storage_link.csv` (`resource_id, block_j, soc_start_mwh` $B$, `link_value_usd_mwh` $V$, `rent_en_usd_mwh` $\rho^E$,
`link_residual_mwh`) and the chronological SOC `soc_chron.csv` (`resource_id, block_j, t, soc_mwh` $e^{chr}$); both only
when $\mathcal R^{LD}\neq\emptyset$.

### 7.3 Operating reserves and shortage pricing (Gate 9; full spec F-0.10, gate-9.md §2–§3, DECISIONS 146, 148, 149) — `reserves.*`
Reserve awards share capacity with energy, and a stepped demand curve (operating reserve demand curve, ORDC) prices their shortage
(co-optimised scarcity pricing: Hogan 2013). Upward products only; every variable is continuous (DECISIONS 77). Off ⇒ the F-0.9 LP
exactly (A10). Works with `my.mode` `single` and `multi`, every `my.foresight` and `my.ts` value, every `ts.mode`, and `ra.prm`.
The index $y$ is written only where it matters; under `single` drop it and set $\omega=1$.
**Not in this gate:** commitment-dependent capability (§7.5, Gate 11), downward products, reserve offers above zero, deployment energy,
sharing or deliverability between areas (Gate 10), linked storage as provider (F9-0-5), `tx.model = dcpf` (F9-3-7), PJM parameters.

#### 7.3.1 Switches and loader rules
| Key | Values (default) | Rule |
|---|---|---|
| `reserves.enabled` | `off` \| `on` (`off`) | parent switch; F-0.10 input. YAML booleans are read as `on`/`off` (as `my.regret`, §7.0.15 item 7); committed cases write the quoted string |
| `reserves.online_proxy` | `off` \| `on` (`off`) | §7.3.13; the key is a `DataError` unless `reserves.enabled: on` (sub-switch rule, A1). |
| `reserves.products` | list of `product_id` (absent = every row of `reserve_products`) | selects the product set (S1 = `[spin_up]`, S3 = all three) from one set of tables. Rows of other products are ignored in every table. Empty list or unknown id: `DataError`. Valid only with the parent on |
| `reserves.curve` | a `curve_id` of `ordc_curve` (absent = the only one in the file) | selects O2 or O8. Required when the file holds more than one `curve_id`. Valid only with the parent on |
| `reserves.tiebreak_eps` | number $\varepsilon_0\ge0$, \$/MW per h (`0.01`) | **amendment 2**, §7.3.16 B: graded tie-break cost on awards; `0` = no cost term (F-0.10 as built). Valid only with the parent on |
| `reserves.ramp_form` | `bound` \| `row` (`bound`) | **amendment 2**, §7.3.16 C: a single-column `res_ramp` limit of a resource without build column is a column bound; `row` = F-0.10 as built. Valid only with the parent on |
| `pool.identical` | `on` \| `off` (`on`) | **amendment 2**, §7.3.16 A: not a `reserves.*` key (it acts with reserves on or off); F-0.10 input, absent = `on` |
- `reserves.products` and `reserves.curve` select data and add no model behaviour (F9-3-11); they enter the fingerprint as written.
- Any `reserves.*` key needs case `formulation_version: F-0.10` (`DataError` naming the key otherwise, also for an explicit `off`).
  Versions are ordered by their integer part after the dot (F-0.10 comes after F-0.9); code tests membership in a list, never a string
  comparison ("F-0.10" < "F-0.9" as text). F-0.10 is a superset of F-0.9: every earlier key and table is accepted unchanged.
- **There is no `reserves.ordc` key** (the earlier sketch had one): a hard requirement can make the LP infeasible, and equals one step
  with a high penalty. The curve is data and always present when reserves are on.
- A2: on ⇒ `reserve_products`, `reserve_areas`, `reserve_requirements`, `reserve_requirements_meta`, `reserve_eligibility` and `ordc_curve`
  are required (data-schema §3.9). Off ⇒ none is read, validated or hashed,
  even when listed in `case.yaml`; `run.json` (non-canonical) names those ignored.
- `DataError` at load (each names the row): a required table or key row missing (requirements: every source period and hour; eligibility: every
  resource × selected product, eligible or not); a product with `direction` other than `up`; unknown product, zone or `resource_id`; two areas of one
  product sharing a zone; `nests_into` cyclic; a nested area that straddles (item "areas" of §7.3.2); steps not numbered $1..S$; penalties
  not strictly increasing with depth (**F9-0-6**: the LP would fill the cheap step first whatever the order); a negative width; `unbounded` not 1 on step $S$ and 0 elsewhere; the VOLL
  order rule (**F9-0-7**, below); an eligible resource without `ramp_frac_min` $>0$, or with different values over products; an
  eligible storage resource that is linked under the case's `storage.inter_period` (**F9-0-5**: the energy row would need the
  chronological minimum SOC); `tx.model: dcpf`.
- **VOLL order rule (F9-0-7), load time:** $\max_{k',a}\sum_kN_{k'k}P_{k,S}<\text{VOLL}-\max_{r,y,p,t}MC_{r,y,p,t}$ (base dollars; the max over thermal
  resources; the sum over the requirement rows an award of $k'$ in $a$ counts toward). Then no thermal unit keeps reserve while load is shed in
  its zone. It does **not** order storage (F9-3-1, §7.3.8).

#### 7.3.2 Sets and parameters
| Symbol | Meaning | Unit | Source (data-schema §3.9) |
|---|---|---|---|
| $k\in\mathcal K$ | reserve products, in `reserve_products.csv` row order | – | `product_id` |
| $\tau_k>0$; $\sigma_k\ge0$ | response time; sustain duration. Two different things (**F9-0-2**): $\tau_k$ limits ramping, $\sigma_k$ the energy storage must hold. ($\sigma_k$ is not the self-discharge $\sigma_r$) | min; h | `response_time_min`; `sustain_h` |
| $N_{k'k}\in\{0,1\}$ | an award of $k'$ counts toward requirement $k$; $N_{kk}=1$; the loader takes the transitive closure of `nests_into` | – | `nests_into` |
| $a\in\mathcal A_k$; $\mathcal Z_a$ | requirement areas of $k$; zones of $a$. **Areas:** areas of one product are disjoint; if $N_{k'k}=1$, each area of $k'$ lies inside one area of $k$ or meets none. $a_k(a')$ = the area of $k$ containing $a'$ | – | `reserve_areas.csv` ($\mathcal Z_a$); $\mathcal A_k$ = the areas with a requirement row for $k$ |
| $\mathcal E$ | eligible pairs $(r,k)$: the eligibility table says yes **and** $z(r)$ is in an area of $k$ (written $a_k(r)$) | – | `reserve_eligibility.csv` |
| $rr_r$ | ramp rate per MW of capacity | 1/min | `ramp_frac_min` |
| $R_{k,a,y,p,t}$ | requirement, below | MW | `reserve_requirements.csv` |
| $s=1..S_{k,a}$ | ORDC step, 1 = shallowest (cheapest), $S$ = deepest | – | `ordc_curve.csv` |
| $\Delta_{k,a,s,y,p,t}=\alpha_{k,a,s}R_{k,a,y,p,t}$, $\alpha\ge0$ | step width | MW | `width_req_frac` |
| $\bar R_{k,a,y,p,t}=\sum_s\Delta_{k,a,s,y,p,t}$ | top of the demand curve (requirement plus extension) | MW | derived |
| $P_{k,a,s}>0$ | penalty, strictly increasing in $s$, deflated to base dollars (§5.1) | \$/MWh | `penalty_usd_mwh`, `dollar_year` |

**Requirement.** $\;R_{k,a,y,p,t}=f_{k,a,p,t}\sum_{z\in\mathcal Z_a}D_{z,y,p,t}+m_{k,a,p,t}$ (`load_frac`, `requirement_mw`)
- $D$ is the demand **on the RHS of `bal`**: after `ts` rescaling ($s_z$), after $\lambda_{z,y}$ or the hourly table, and with the year's
  own periods under `my.ts = per_year`. The load-fraction part therefore follows load growth and annual rescaling (F9-0-4; M42).
  Unserved energy does not lower it.
- $f$ and $m$ are given on the **source** periods (one row per hour) and sampled as availability is: period $p$ takes the
  hours of its representative block (`block_map`; under `per_year` the year's map). They are **never rescaled** and are the same in every
  model year. ⚠ An MW series does not grow with load; use the load fraction where growth matters.
- $R$, $\bar R$ are MW in one modelled hour and are **not** multiplied by $w_p$ or $\omega_y$; the weights are in the objective only (§6.1 rule a).
- `ts` features, forced periods and clustering do not read reserve data.

#### 7.3.3 The demand curve (gate-9.md §3)
Piecewise linear and convex because penalties rise with depth, so it needs no integer. Two test curves, both `assumed`:
| Curve | Steps ($P$ \$/MWh, width) | Use |
|---|---|---|
| **O2** (default) | spin: $s=1$: 300 on $0.10R$; $s=2$: 850 on $1.0R$ ($\bar R=1.1R$). `reg_up`: 900 on $1.0R$. `flex_up`: 250 on $1.0R$ | every judged run |
| **O8** (sensitivity, spin only) | $s=1..8$, width $0.25R$ each ($\bar R=2R$): 304, 521, 846, 1303, 1908, 2660, 3538, 4503. Rule: VOLL $\times\Pr(\text{loss}>\text{remaining reserve})$ at the midpoint of the step, normal error with mean 0 and standard deviation $R$; step $s$ has midpoint $(2-0.25(s-\tfrac12))R$ | F7-R-2 study |
The curve is not PJM's. PJM steps and requirements enter at the PJM gates with sources.

#### 7.3.4 Variables (appended after all earlier blocks' columns, A3; scale $k_P$)
| Label | Symbol | Index | Bounds | Unit |
|---|---|---|---|---|
| `res_q` | $q_{r,k,y,p,t}$ award | $(r,k)\in\mathcal E$, every hour | $[0,\infty)$; **amendment 2:** $[0,\,rr_r\tau_kK^0_{r,y}]$ where §7.3.16 C writes the ramp limit as a bound | MW |
| `res_short` | $\delta_{k,a,s,y,p,t}$ shortfall on step $s$ | $k$, $a\in\mathcal A_k$, $s$, every hour | $[0,\Delta_{k,a,s,y,p,t}]$ for $s<S$; **$[0,\infty)$ for $s=S$** | MW |
Order: all `res_q` ($r$ in `resources.csv` order with generators before storage, $k$ in product order, then $y,p,t$), then all `res_short` ($k$, $a$ in table
order, $s$, $y,p,t$). An award never appears in `bal`: reserves carry no energy.
**Why the deepest step has no upper bound (F9-0-1).** When load is shed (and no store holds reserve), all awards are 0 and $\sum_s\delta_s=\bar R$. If every step is bounded, the
row holds with every $\delta_s$ at its bound and its dual can be anything from $P_S$ to VOLL − MC (T9b, last block: a bounded step returned
9,950 instead of 850). Unbounded, $\delta_S$ is interior, so $\lambda=P_S$. The optimum $Z$ is the same because $q\ge0$ already limits $\delta$.

#### 7.3.5 Rows (hourly, $W=\omega_yw_p$, scale $k_P$; written for every $y,p,t$)
$K_r$, $P_r$ below are the capacity expressions of §2.2 (candidates: $K^0_r+x_r$ inline, or the year column $K_{r,y}$, $P_{r,y}$ of §7.0.3; the
capacity term moves to the left side, as in `gen_max`). $\mathcal K_r=\{k:(r,k)\in\mathcal E\}$.
| Row | Algebra | Written for |
|---|---|---|
| `res_req[k,a]` | $\displaystyle\sum_{k'}N_{k'k}\sum_{r:(r,k')\in\mathcal E,\,z(r)\in\mathcal Z_a}q_{r,k'}+\sum_s\delta_{k,a,s}\ \ge\ \bar R_{k,a}$ | every $k$, $a\in\mathcal A_k$, also where $\bar R=0$ |
| `res_head[r]` | $\displaystyle g_r+\sum_{k\in\mathcal K_r}q_{r,k}-A_{r}K_r\le0$ | thermal and VRE with $\mathcal K_r\ne\emptyset$. **Declared replacement** (A4) of `gen_max[r]`: same row position, new label; `gen_max[r]` is not written |
| `res_ramp[r,k]` | $\displaystyle\sum_{k'\in\mathcal K_r:\ \tau_{k'}\le\tau_k}q_{r,k'}-rr_r\tau_kK_r\le0$ (storage: $P_r$ for $K_r$) | one row per **distinct** $\tau$ among $\mathcal K_r$, labelled by the first product with it; omitted when it cannot bind: $rr_r\tau_k\ge1$ (thermal, VRE), $rr_r\tau_k\ge2$ (storage). **Amendment 2 (§7.3.16 C):** under `reserves.ramp_form: bound` a limit with one award column on a resource without build column is the upper bound of that column, not a row |
| `res_st_head[r]` | $\displaystyle d_r-c_r+\sum_{k\in\mathcal K_r}q_{r,k}-P_r\le0$ | storage with $\mathcal K_r\ne\emptyset$; `st_pwr` and `st_emax` stay |
| `res_st_soc[r]` | $\displaystyle\sum_{k\in\mathcal K_r}\frac{\sigma_k}{\eta^d_r}q_{r,k}-e_r\le0$ ($e$ = SOC at the end of the hour) | same storage |
Row order after all earlier rows: `res_req`, `res_ramp`, `res_st_head`, `res_st_soc` (then `res_online`, §7.3.13).
- **Cumulative ramp (F9-0-3).** One limit per product would let the same MW/min serve regulation and spin at once. The cumulative form is
  exact for simultaneous deployment (T9g). The limit uses $K_r$, not $A_rK_r$; `res_head` carries the availability.
- **Storage swing (F9-3-4).** A charging store can offer up to $P+c\le2P$ (stop charging, then discharge), so its ramp row is redundant
  only from $rr\tau\ge2$. The energy row is written on the full award even when part of it is a charging stop: conservative.
- **Sustain (F9-0-2).** With $\sigma_k=1$ h (all products, `assumed`) a store holds 1 h of energy per MW sold, divided by $\eta^d$ (M41).
- **Size per hour:** columns $|\mathcal E|+\sum_{k,a}S_{k,a}$; rows $\sum_k|\mathcal A_k|$ + ramp rows + $2\times$ eligible storage.

#### 7.3.6 Objective
$$Z\ \mathrel{+}=\ Z^{res}=\sum_y\omega_y\sum_pw_p\sum_t\sum_{k,a,s}P_{k,a,s}\,\delta_{k,a,s,y,p,t}$$
Coefficient of `res_short`: $(\omega_yw_p)\cdot P_{k,a,s}$, the product $\omega_yw_p$ formed first (§7.0.5), × $k_C/k_P$. Awards cost 0 (**amendment 2:** $\varepsilon_{r,k}$ per MW and hour when
`reserves.tiebreak_eps` > 0, the term $Z^{tb}$ of §7.3.16 B, reported apart). Decomposition line (§8.4, A5):
component `reserve_shortage`, `id` = `<product>@<area>`. Under `multi`, `pv_cost_by_year.csv` gets component `res`; in the foresight accounting
(§7.0.11 item 4) $Z^{res}_y$ joins $Z^{var}_y+Z^{use}_y$ in $Z^{chain}$, $Z_j$ and the evaluation LP.

#### 7.3.7 Duals, stationarity, rents, certificates
Raw duals follow §1.3; economic value $=S\,\tilde y/(\omega_yw_p)$ with the sign that makes it $\ge0$.
| Row / bound | Raw sign | Economic quantity | Conversion | Unit |
|---|---|---|---|---|
| `res_req[k,a]` | $\ge0$ | $\lambda_{k,a}$, marginal value of requirement $k$ in $a$ | $S\tilde y/(\omega w)$ | \$/MW per h |
| (derived) | | **clearing price** of an award of $k'$ in $a'$: $\lambda^{eff}_{k',a'}=\sum_kN_{k'k}\lambda_{k,a_k(a')}$ (a product without an area over $a'$ adds 0) | | \$/MW per h |
| `res_head[r]` | $\le0$ | $\mu_r$, capacity rent from energy **or** reserve; takes the place of $\rho_{r}$ of `gen_max` in every formula of §3 and §7.0.6 | $-S\tilde y/(\omega w)$ | \$/MWh |
| `res_ramp[r,k]` | $\le0$ | $\rho^{rr}_{r,\tau_k}$, value of faster ramping | same | \$/MW per h |
| `res_st_head[r]` | $\le0$ | $\mu^h_r$, power rent from reserve | same | \$/MWh |
| `res_st_soc[r]` | $\le0$ | $\psi_r$, value of energy held for reserve | same | \$/MWh stored |
| `res_short` upper bound ($s<S$) | $s\le0$ | step rent $\lambda_{k,a}-P_{k,a,s}$ | $-\tilde s$ as `flow_ub` | \$/MW per h |

**Amendment 2 (§7.3.16 B, C).** With a tie-break cost every $\lambda^{eff}_k$ in the two $q$ lines below, in the revenue identity and in §7.3.9 / §7.3.13 reads
$\lambda^{net}_{r,k}=\lambda^{eff}_k-\varepsilon_{r,k}$; rents, zero profit, C2–C6 and strong duality keep their form. A ramp limit written as a bound has
$\rho^{rr}_{r,\tau_k}=\max(0,-S\tilde s/(\omega w))$, $\tilde s$ the reduced cost of the `res_q` column, reported under the label `res_ramp`.

**Stationarity** ($\Rightarrow$ holds with equality for a positive variable; the inequality for a variable at 0):
- $g$: $\pi\le MC_r+\mu_r$ (= if $g>0$).
- $q_{r,k}$, thermal/VRE: $\lambda^{eff}_k\le\mu_r+\sum_{\tau\ge\tau_k}\rho^{rr}_{r,\tau}$ (= if $q>0$).
- $q_{r,k}$, storage: $\lambda^{eff}_k\le\mu^h_r+(\sigma_k/\eta^d_r)\psi_r+\sum_{\tau\ge\tau_k}\rho^{rr}_{r,\tau}$ (= if $q>0$).
- $d$: $\pi\le VOM+v/\eta^d+\rho^P+\mu^h$; $c$: $\pi\ge\eta^cv-\rho^P+\mu^h$ (= if positive), $\rho^P$ the `st_pwr` rent of §3.
- $e$ (water value): $v_t+\rho^E_t-\psi_t\ge(1-\sigma_r)v_{t^+}$ (= if $e_t>0$): energy held in an hour also earns $\psi_t$ there.
- $\delta_s$: 0 ⇒ $\lambda\le P_s$; interior ⇒ $\lambda=P_s$; at $\Delta_s$ ($s<S$) ⇒ $\lambda\ge P_s$. Hence **$\lambda_{k,a}\le P_{k,a,S}$ always**.

**Annual rents** (replace the §3 definitions for eligible resources; per year $y$, $\omega$ outside as §7.0.6):
$$R_r=\sum_pw_p\sum_t\Big(A_r\mu_r+\sum_{\tau}rr_r\tau\,\rho^{rr}_{r,\tau}\Big),\quad R^P_r=\sum_pw_p\sum_t\Big(\rho^P_r+\mu^h_r+\sum_\tau rr_r\tau\,\rho^{rr}_{r,\tau}\Big),\quad R^E_r\text{ unchanged}.$$
($\psi$ reaches $R^E$ through $v$ and `st_emax`.) Every use of $R$, $R^P$, $R^E$ takes these: §3 checks 5–6, §3.1, §7.0.6 (`cap_acc`: $-S\tilde y^{acc}=\omega_yR_{r,y}$),
§7.0.11 item 7, §7.9.3. "$g=A\,K$" in the pinning rule of §7.0.15 item 9 reads "`res_head` binding"; storage limits also include `res_st_head`.
- **Zero profit** of an interior build: $C^{fix}=R$ (storage §3 check 5 with the new $R^P$): annualised cost is recovered from energy rent, reserve rent
  and shortage rent together. A unit is never paid twice for one MW: $\mu$ prices the shared MW once.
- **Revenue identity** (check 6, C5): thermal/VRE $\sum w\big[(\pi-MC)g+\sum_k\lambda^{eff}_kq_{r,k}\big]=R_rK_r$; storage
  $\sum w\big[\pi(d-c)-VOM\,d+\sum_k\lambda^{eff}_kq_{r,k}\big]=R^P_rP_r+R^E_rE_r$ (unlinked storage; the $\psi$ terms cancel).
- **C2, C3, C9** use the new $R$, $R^P$; C4 and L1 are unchanged. ⚠ With `ra.prm`, $\varepsilon\kappa$ is added as in §7.9.6.
- **C6 money closure:** what load pays for energy plus the value of the reserve curve equals cost plus rents:
  $$\sum w\pi D+\sum w\lambda\bar R=Z^{LP}+[\text{existing rents}]+[\text{at-max terms}]+CR+BR+SR,\qquad SR=\sum w\sum_{k,a}\sum_{s<S}\max(0,\lambda_{k,a}-P_{k,a,s})\,\delta_{k,a,s}.$$
  $Z^{LP}$ contains $Z^{res}$. Two new lines in `build_cert_summary.csv`: `c6_reserve_value` ($\sum w\lambda\bar R$), `c6_ordc_step_rent` ($SR$). Under `multi`
  every sum carries $\omega_y$ (§7.0.14 item 3).
- **Strong duality** new RHS terms: $\bar R\cdot y^{req}$, $\Delta_s\cdot s^{short}$ ($s<S$), $A K^0y^{head}$, $rr\tau K^0y^{ramp}$, $P^0y^{st\_head}$ (0 on the RHS where the capacity is a column).

**Two payment totals; do not mix them (F9-3-6).** *Reserve payment* $=\sum w\sum_{k,a}\lambda_{k,a}\sum_{k'}N_{k'k}\sum_rq_{r,k'}$ is what providers receive.
*Reserve value* $=\sum w\lambda\bar R$ is price times the top of the curve; Q21 uses this one (gate-9.md §6 item 7). They differ by $\sum w\lambda\sum_s\delta_s$.

#### 7.3.8 Interactions
- **Unserved energy.** Under the VOLL order rule thermal reserve is released before load is shed; then $\pi=$ VOLL and $\lambda=P_S$ (T9b).
- **⚠ Storage may keep reserve while load is shed (F9-3-1, found here).** The rule compares one hour. A store that discharges 1 MWh saves
  $\eta^d\,$VOLL once, but the same MWh backs $\eta^d/\sigma_k$ MW of reserve in **every** remaining hour of the shortage. The LP therefore holds the
  energy when the shortage lasts longer than about $\sigma_k\text{VOLL}/P_S$ hours without cheap recharging: 11.8 h at 850 \$/MWh. Checked with a scratch LP
  (T9b plus a 15 MW / 15 MWh store, $\eta=0.9$): 5 MW is shed for 16 h while the store holds 13.5 MW of reserve. This is the optimum of the approved
  formulation, not a defect; it is reported in `reserves.voll_order` and goes to the owner.
- **`ra.prm`.** `prm[y]` does not change (reserve awards do not reduce UCAP). $\kappa=(C^{fix}-R)/\varepsilon$ with the new $R$: reserve rent lowers the
  capacity price (T9h: 60,000 → 15,000). ⚠ The split between $\kappa$ and scarcity rent depends on the assumed curve; report both together.
- **Rep periods.** Hours with $\lambda>0$ are few and sit in forced and shoulder periods with $w_p=1$. ⚠ The main sampling risk; judged by Q21.
- **Multi-year.** All rows and columns are per year; no reserve row links years or periods (`storage.no_interyear` covers them).
- **Foresight.** Each window LP has the block for its years. Fixed build columns enter through `cap_acc` only, so `res_head`, `res_ramp` and `res_st_head`
  need no special case; fixed columns keep cost 0 and have no zero-profit condition. $\lambda_y$ comes from the decision window $j(y)$.
- **Build ranges** (`audit.build_range`) and the evaluation LP keep the block on.

#### 7.3.9 Price-setter (replaces the §4 class conditions when reserves are on)
Two reports: `price_setter` for $\pi$ and `reserve_price_setter` for $\lambda$. `UNEXPLAINED` = 0 in **both**, every hour, year and window. With reserves off, or for
resources and islands without a priced award, the rules below reduce to §4.

**Priced awards (F9-3-2).** Where $\lambda^{eff}_k\le tol_\pi$ an award is free and its size is arbitrary: the solver may fill a unit's whole
headroom with it, and awards may exceed the requirement (`res_req` is $\ge$). Only $\hat q_r=\sum_{k:\lambda^{eff}_k>tol_\pi}q_{r,k}$ counts as using
capacity. In every §4 class and in the storage rules, "at cap" means $g+\hat q_r\ge A_rK_r-tol_q$ and "with room" the opposite; for storage "at power
bound" means $c+d\ge P-tol_q$ **or** $d-c+\hat q\ge P-tol_q$, and "`st_pwr` slack" in `STORAGE_DIS`/`STORAGE_CH` means neither.
$tol_\pi$ applied to $\lambda$ is $\max(0.01,10^{-5}\lvert\lambda\rvert)$.
**Amendment 2 (§7.3.16 B.5):** with a tie-break cost an award is priced when its **net** price $\lambda^{net}_{r,k}=\lambda^{eff}_k-\varepsilon_{r,k}>tol_\pi$; the reserve class
`TIEBREAK` follows `ZERO`; an hour is a **priced hour** of $(k,a)$ when $\lambda_{k,a}>\theta_\lambda=tol_\pi+1.5\,\varepsilon_0$ (0.025 at the default; $tol_\pi$ with $\varepsilon_0=0$).

**Energy class `RESERVE_ORDC`** (after `TIE_AT_BOUND`, before `CAPACITY_RENT`). *Member:* a resource $r$ of the island and a product $k$ with $q_{r,k}>tol_q$,
$\lambda^{eff}_k>tol_\pi$, headroom binding, every ramp row with $\tau\ge\tau_k$ slack, and
| State of $r$ | Price check, within $tol_\pi$ |
|---|---|
| thermal/VRE, $g>tol_q$ | $\pi=MC_r+\lambda^{eff}_k$ |
| storage, $d>tol_q$, `st_pwr` slack | $\pi=VOM_r+v_r/\eta^d_r+\lambda^{eff}_k-(\sigma_k/\eta^d_r)\psi_r$ |
| storage, $c>tol_q$, `st_pwr` slack | $\pi=\eta^c_rv_r+\lambda^{eff}_k-(\sigma_k/\eta^d_r)\psi_r$ |
Meaning: one more MW of load makes $r$ generate 1 MW more and hold 1 MW less reserve. The $\psi$ term is part of the check: without it the check fails in
every hour in which the energy row binds. Setter cost = the right side. The class **also needs every $\lambda$ in $\lambda^{eff}_k$ to be explained** by the procedure
below. Flag `SHORTAGE` if one of them is `ORDC_STEP`, else `OPP_COST`; column `reserve_steps` lists `<product>@<area>:<s>`.

**Reserve classes**, per $(k,a,y,p,t)$, first match wins:
| Class | Condition | Check / setter cost |
|---|---|---|
| `ZERO` | $\lambda_{k,a}\le tol_\pi$ | 0; no setter |
| `ORDC_STEP` | some $\delta_s>tol_q$ with $s=S$ or $\delta_s<\Delta_s-tol_q$ | $\lambda=P_s$; `step_s` = $s$ |
| `OPP_COST`, basis `energy` | provider $r$, $(r,k')\in\mathcal E$, $N_{k'k}=1$, in $a$, $q_{r,k'}>tol_q$, headroom binding, ramp rows $\tau\ge\tau_{k'}$ slack, and $g>tol_q$ (storage: $d$ or $c>tol_q$, `st_pwr` slack, $\psi\le tol_\pi$); $\pi_{z(r)}$ explained | $\lambda^{eff}_{k'}=\pi-MC_r$ (storage: $\pi-VOM-v/\eta^d$, or $\pi-\eta^cv$) |
| `OPP_COST`, basis `product` | provider $r$ holds $q_{r,k'}>tol_q$ and $q_{r,j}>tol_q$, $j\ne k'$, $N_{k'k}=1$; every ramp row with $\min(\tau_{k'},\tau_j)\le\tau<\max(\tau_{k'},\tau_j)$ slack; storage: $\sigma_{k'}=\sigma_j$ or $\psi\le tol_\pi$; $\lambda^{eff}_j$ explained | $\lambda^{eff}_{k'}=\lambda^{eff}_j$ (1 MW moves between products; T9g) |
| `STORAGE_ENERGY` | storage $r$, $q_{r,k'}>tol_q$, $\psi_r>tol_\pi$, ramp slack; headroom slack, or $d$/$c>tol_q$ with $\pi$ explained | $\lambda^{eff}_{k'}=(\sigma_{k'}/\eta^d)\psi$ [$+$ the `energy` value]; $\psi$ is taken as solved, as $v$ is in §4 |
| `ONLINE` | §7.3.13 only | |
| `KINK` | none of the above | $\lambda\in[\lambda^{lo}-tol_\pi,\lambda^{hi}+tol_\pi]$: $\lambda^{lo}$ = largest $P_s$ among full steps ($s<S$, $\Delta_s>tol_q$, $\delta_s\ge\Delta_s-tol_q$), else 0; $\lambda^{hi}$ = smallest $P_s$ among steps with $\delta_s\le tol_q$ and ($\Delta_s>tol_q$ or $s=S$) |
| `UNEXPLAINED` | the check fails | |
A check on $\lambda^{eff}_{k'}$ explains $\lambda_{k,a}$ only when every other $\lambda$ in $\lambda^{eff}_{k'}$ is explained; setter cost = the right side minus those.

**Procedure (per hour).** (0) Explained at the start: islands with a class from `VOLL` to `TIE_AT_BOUND`; $\lambda$'s that are `ZERO` or `ORDC_STEP`. (1) Repeat until nothing changes: an
unexplained island with a member whose $\lambda$'s are all explained becomes `RESERVE_ORDC`; an unexplained $\lambda$ whose condition holds with explained inputs
becomes `OPP_COST` or `STORAGE_ENERGY`. Each round uses only what earlier rounds explained; at most (islands + requirement rows) rounds.
(2) What is left is tested as `KINK` ($\lambda$) and `CAPACITY_RENT` (energy), else `UNEXPLAINED`. `all_classes` lists only classes matched by this order.
- **Circular pairs (F9-3-3).** "Energy explained by reserve and that reserve by the same unit's energy" is never accepted as `RESERVE_ORDC` or
  `OPP_COST`, because step (1) needs an explained input. It remains for step (2), where it must pass an interval test. This is the normal result of an
  expansion that sizes the fleet to a step edge ($g+q=K$, no shortfall; fixture T9e_k), so reading gate-9.md §2.6 as "every circular pair is `UNEXPLAINED`"
  would make `UNEXPLAINED` = 0 unreachable. The report marks these hours as non-unique.
- **`CAPACITY_RENT` interval.** With $\lambda^{lo}=\lambda^{hi}=\lambda$ for explained $\lambda$'s and the `KINK` ends otherwise (applied term by term in $\lambda^{eff}$):
  $\text{lo}=\max$ over units with $g>tol_q$ at cap of $MC_r+\max(0,\max_k\lambda^{eff,lo}_k)$, $k$ over eligible products with slack ramp rows $\tau\ge\tau_k$
  (a freed MW goes to reserve); storage at power bound with $d>tol_q$ ($c>tol_q$): $k^{dis}$ ($k^{ch}$) of §4.
  $\text{hi}=\min\big(\text{VOLL},\ MC_r$ of units with room, $MC_r+\min_{k:q_{r,k}>tol_q}\lambda^{eff,hi}_k$ of units at cap with a priced award$\big)$.
  Condition: at least one resource at cap with $\mu_r>tol_\pi$ (storage: $\rho^P+\mu^h>tol_\pi$), and $\pi\in[\text{lo}-tol_\pi,\text{hi}+tol_\pi]$. Rent set, `INVESTMENT_MARGIN`, `DEGENERATE` as §4.
- **Attribution.** A `RESERVE_ORDC` hour is split equally among its member resources in the technology shares; the setter ids carry no product.
- **Checked before writing (2026-12-25, scratch code, not committed):** the procedure gives the T9 classes of §10 and 0 `UNEXPLAINED` in both reports on 400 random one-zone LPs (1–3 products with and
  without nesting, ramp limits, storage, one candidate); C6 and zero profit with the §7.3.7 rents close within $10^{-14}$ rel. Not covered: several zones or areas, VRE, several years, the proxy.
- **What a reader may conclude:** `ORDC_STEP` prices are as good as the assumed curve; `OPP_COST` prices come from the fuel stack; `KINK` prices are one point of an interval.

#### 7.3.10 Health checks (family `reserves`; only when on; one row per `check_id`, worst year/window, §7.0.13 item 5)
Recomputed from **case tables** and the unscaled primal, never from matrix coefficients (A7), except the legs marked *as built*. MW and MWh tolerances
follow `audit_profile` (§3): `exact` $\le10^{-6}$; `standard` warn $>10^{-3}$, fail $>10^{-1}$.
| check_id | Rule | Fail |
|---|---|---|
| `reserves.balance` | (i) $\max(0,\bar R^{data}-\sum N q-\sum_s\delta_s)$; (ii) *as built:* $\lvert\bar R^{LP}-\bar R^{data}\rvert$ of the `res_req` RHS; (iii) $\delta_s\le\Delta_s^{data}$, $s<S$; (iv) where $\lambda>tol_\pi$ also the surplus $\sum Nq+\sum\delta-\bar R$. $\bar R^{data}$ from $f$, $m$, $\alpha$ and the demand after `ts`/year scaling | profile, MW |
| `reserves.headroom` | $\max(0,g+\sum_kq-A K)$; storage $\max(0,d-c+\sum_kq-P)$; $K$, $P$ from `capacity` (`capacity_by_year`) | profile, MW |
| `reserves.ramp` | $\max\big(0,\sum_{\tau_{k'}\le\tau}q_{r,k'}-rr\,\tau K\big)$ for **every** $\tau$, also where the row was omitted (storage omitted rows included) | profile, MW |
| `reserves.storage_soc` | $\max(0,\sum_k\sigma_kq_k/\eta^d-e)$ | profile, MWh |
| `reserves.eligibility` | the set of `res_q` columns equals $\mathcal E$ resolved again from the tables; none for linked storage | any difference |
| `reserves.ordc_order` | (i) $\delta_s>tol_q$ ⇒ every shallower step full within $tol_q$; (ii) $\delta_s$ interior ⇒ $\lvert\lambda-P_s\rvert\le tol_\pi$; (iii) $\lambda\le P_S+tol_\pi$ in every hour; (iv) *as built:* the upper bound of every $\delta_S$ column is $+\infty$ | count of violations > 0 |
| `reserves.duals` | the §7.3.7 relations for $q$ and, on providers, $g$, $d$, $c$: residual of the equality where the variable $>tol_q$, violation of the inequality elsewhere | $>tol_\pi$ |
| `reserves.money` | per $(k',a')$ and year: $\sum w\lambda^{eff}\sum_rq_{r,k'}$ from `reserve_awards` × `reserve_prices`; their total equals $\sum_{k,a}\sum w\lambda\sum Nq$ and $\sum_r$ `reserve_rev` of `rents` | rel $>10^{-9}$ of $\max(1,\text{total})$ |
| `reserves.voll_order` | hours with a thermal or VRE award $>tol_q$ priced above $tol_\pi$ in a zone with $u>tol_q$. Detail: weighted hours in which **storage** holds a priced award while its zone sheds load (F9-3-1; information) | $>0$ |
| `reserves.price_setter` | `UNEXPLAINED` rows in `reserve_price_setter` | $>0$ |
| `reserves.nonvacuous` | info row, never warns or fails: weighted hours per year with some $\lambda_{k,a}>\theta_\lambda$ (**amendment 2**, §7.3.16 B.5; $\theta_\lambda=tol_\pi$ when $\varepsilon_0=0$, as built); detail: hours and MWh by step. `status` `pass`; detail starts `vacuous` when the value is 0 | – |
| `reserves.tiebreak` | **amendment 2**, only with $\varepsilon_0>0$ (§7.3.16 B.8): grades recomputed from the tables against the `res_q` costs (*as built*), $Z^{tb}$ recomputed, loader limits | rel $>10^{-12}$ / $10^{-9}$ |
`reserves.ramp` gains leg (ii) (**amendment 2**, §7.3.16 C): $\rho^{rr}_{r,\tau}>tol_\pi$ only where $\sum_{\tau_{k'}\le\tau}q_{r,k'}\ge rr\,\tau K-tol_q$ with $K$ from the case tables (a bound or row written with the wrong capacity fails here).
Existing checks extend without new ids: `strong_duality`, `comp_slack`, `dual_sign`, `zero_profit`, `revenue_identity`, `decomposition`, `build.*`, `my.*`,
`prm.zero_profit`, `price_setter` (energy). The `audit_profile` list of §3 grows by `reserves.balance`, `.headroom`, `.ramp`, `.storage_soc`.

#### 7.3.11 Outputs and mutation hooks (A9)
Tables (data-schema §5; written only when on; year key as §7.0.15 item 13): `reserve_prices`, `reserve_awards`, `reserve_shortage.csv`, `reserve_price_setter`; `rents` gains
`reserve_rev`, `rent_ramp_usd_mw_yr`; `price_setter` gains `reserve_steps`; `objective` the component `reserve_shortage`. The approved name `energy_rev` is the
existing column `energy_revenue`; it is not written twice (F9-3-8). **Amendment 2** (§7.3.16): `rents` gains `reserve_tiebreak_cost`; `objective` the component `reserve_tiebreak`;
`reserve_price_setter` the class `TIEBREAK`; `duals_raw` keeps the label `res_ramp` for a bound; `pool_members.csv` and pool ids (§7.3.16 A.6); mutations M43–M46 (§7.3.16 E). `assumptions.md` lists products, areas, eligibility counts by technology, curves with provenance and the VOLL-order margin.
Mutations (LP only, case data untouched; verifier writes the tests, each with a vacuity guard as §7.0.15 item 10):
| Id | Defect | Must fail | Seen on |
|---|---|---|---|
| **M36** | award missing from `res_head` | `reserves.headroom` | T9a: $g+q=110>100$ |
| **M37** | deepest step bounded at $\Delta_S$ | `reserves.ordc_order` (iv) always; (iii) when the vertex shows it. $Z$ does not change | T9b: $\lambda=9{,}950$ in the last block |
| **M38** | shortage cost without $w_p$ | `decomposition`, `reserves.ordc_order` (ii) | T9b: $Z=162{,}106{,}500$, $\lambda=2.47$ |
| **M39** | $N$ transposed | `reserves.balance` (i). $Z$ and prices do **not** change on T9c, so no toy value sees it | T9c, load 95 |
| **M40** | ramp per product instead of cumulative | `reserves.ramp`; T9g value | T9g: 12 MW > 10 MW, $Z=8{,}760{,}000$ |
| **M41** | $\eta^d$ missing in `res_st_soc` | `reserves.storage_soc`; T9d value | T9d: $q=15$, needs 16.67 MWh, $Z=17{,}082{,}000$ |
| **M42** | load-fraction requirement on the unscaled load | `reserves.balance` (ii) | T9a_lf (year factor); any clustered case with $s_z\ne1$ |

#### 7.3.12 Identity and versioning (A10)
- `reserves.enabled` off or absent: LP, fingerprint inputs other than the version string, and every canonical output equal those of the same case declared F-0.9
  (T9j a), except the `price_lo`/`price_hi` cells of `TIE_AT_BOUND` hours (§4, F-0.10 amendment 1). An F-0.9 case stays F-0.9: nothing in it changes when the code moves to F-0.10, apart from the code version in the fingerprint (once, DECISIONS 64(8)).
- **Inert test** (T9j b): on, with $\bar R=0$ everywhere: $Z$ equal within $10^{-9}$ rel, weighted block-average $\pi$ within $tol_\pi$; every reserve payment 0. $\lambda$ itself may be
  positive in an hour where every eligible MW is used (`KINK`), and is not tested.
- The code constant moves to `F-0.10` with the build item G9-5, not with this text.
- **Amendment 2 (§7.3.16).** The code constant stays `F-0.10`. Reserves off: the first item holds as written when `pool.identical` is `off` or the case has no two identical
  resources in a zone; otherwise the pooled run equals the unpooled one in $Z$ and in every unique price, not in bytes (§7.3.16 A.7). Reserves on:
  `reserves.tiebreak_eps: 0` with `reserves.ramp_form: row` and `pool.identical: off` is the F-0.10 LP as built, byte for byte. Cases below F-0.10 are untouched.

#### 7.3.13 Sub-switch `reserves.online_proxy` (specified now, built in G9-12/G9-13; default `off`)
Without commitment an idle unit can offer "spinning" reserve. The proxy adds one row per eligible **thermal** resource with minimum-load share $m_r\in(0,1]$ (`reserve_eligibility.min_load_frac`):
$$\texttt{res\_online[r,p,t]}:\quad\sum_{k\in\mathcal K_r}q_{r,k}-h_r\,g_r\le0,\qquad h_r=\tfrac1{m_r}-1,\quad W=\omega_yw_p.$$
- **Derivation.** With online capacity $n\in[0,K]$, $m\,n\le g$ and $g+\sum q\le n$, some $n$ exists iff $g+\sum q\le\min(K,g/m)$: the row is the exact projection of continuous
  commitment without start or no-load cost, so it needs no commitment variable (relaxation idea: Palmintier & Webster 2014).
- **Data:** `min_load_frac` is required for every eligible thermal resource when on (0 = no row, recorded); a missing value is a `DataError`. Off ⇒ the column is not read into the LP.
- **Dual:** $\nu_r=-S\tilde y/(\omega w)\ge0$, the cost of being online to hold reserve. Stationarity: $\pi=MC+\mu-h\nu$ ($g>0$); $\lambda^{eff}_k=\mu+\nu+\sum\rho^{rr}$ ($q>0$). With both, and ramp slack,
  $\pi=MC+\lambda^{eff}_k-\nu/m$. The row has RHS 0: no term in rents, strong duality or C6; the revenue identity is unchanged.
- **Price-setter.** `MARGINAL_UNIT` needs $h\nu\le tol_\pi$ (the unit's price term is $MC+\mu-h\nu$; corrected in G9-13, 2026-12-27: "$\nu\le tol_\pi$" vetoed true marginal units with small $h\nu$ and every unit with $m=1$, $h=0$). `RESERVE_ORDC` also accepts a unit with $g,q_k>tol_q$, headroom slack and `res_online` binding: $\pi=MC-h\lambda^{eff}_k$. If headroom **and** `res_online`
  bind with $\mu,\nu>tol_\pi$, the unit pins neither price alone and is not a member. Reserve class **`ONLINE`** (after `STORAGE_ENERGY`): provider with $g,q>tol_q$, `res_online` binding, headroom and ramp slack, $\pi$ explained:
  $\lambda^{eff}_k=(MC-\pi)\,m/(1-m)$ ($m<1$; T9f: 20). `OPP_COST`/`energy` needs $\nu\le tol_\pi$. In the `CAPACITY_RENT` interval a unit with `res_online` binding contributes $MC-h\lambda^{eff,hi}$ to lo.
- **Check** `reserves.online` (profile, MW): $\max(0,\sum q-h g)$ from case data. $Z$ with the proxy $\ge$ $Z$ without.
- `uc.enabled: on` with the proxy on will be a `DataError` (Gate 11 replaces it). ⚠ Fractional units remain, so reserve prices stay below a real unit commitment.

#### 7.3.14 Findings settled in this spec (beyond F9-0-1..7)
| Id | Finding | Ruling |
|---|---|---|
| **F9-3-1** | gate-9.md §2.5 says "reserves run out first, then load is shed". True for thermal, false for storage in long shortages (§7.3.8) | LP unchanged; `reserves.voll_order` fails for thermal only and reports storage hours. **Owner informed** |
| **F9-3-2** | awards at $\lambda=0$ are arbitrary and can fill headroom, which would hide marginal units | classes count priced awards only; tests never assert an award where $\lambda=0$ |
| **F9-3-3** | "circular pair is `UNEXPLAINED`" taken literally makes the approved `UNEXPLAINED` = 0 unreachable at step edges | explained-input procedure, then interval test (`KINK` + `CAPACITY_RENT`). Criterion unchanged. **Owner informed** |
| **F9-3-4** | the ramp row of a store is not redundant at $rr\tau\ge1$, because it can swing $2P$ | omit from 2 |
| **F9-3-5** | T9i has $\rho=0$, $\omega=1$: it cannot see a missing $\omega_y$; T9c cannot see M39 by value | fixtures T9i_r and T9a_lf added; M39 judged by `reserves.balance` |
| **F9-3-6** | gate-9.md calls both $\sum w\lambda\bar R$ (Q21) and $\sum w\lambda\sum Nq$ (`reserves.money`) "reserve payment" | two names, both reported; Q21 keeps its approved formula |
| **F9-3-7** | no Gate 9 toy or run uses `dcpf` with reserves, and the `CONGESTION_LOOP` interval LP would need new rows | `DataError` until a gate needs it |
| **F9-3-8** | approved column `energy_rev` duplicates `rents.energy_revenue` | keep the existing name |
| **F9-3-9** | areas differ by product (spin per zone, regulation system-wide), so the sketched `zones.reserve_area` cannot hold them | table `reserve_areas.csv` (area × zone); `zones.reserve_area` is not read. Table layout follows the G9-7 data set (`cases/raw/rts_gmlc_reserves`) |
| **F9-3-10** | "every run reports price ranges" (M8-7) would change canonical outputs with reserves off | written to `run.json`, which is not canonical (§4.1) |
| **F9-3-11** | gate-9.md §2.1 names two switches, but every run needs S1 or S3 and O2 or O8 from the same files | selector sub-keys `reserves.products`, `reserves.curve`: data choice only, no new model feature |

#### 7.3.15 Accuracy flags (stated before any result)
⚠ Idle units hold spin unless the proxy is on: reserve prices too low, storage's arbitrage share too high. ⚠ The curves are assumed, not PJM's. ⚠ Perfect foresight inside a period lets storage keep energy exactly
for the shortage hours: scarcity and reserve revenue overstated. ⚠ No deliverability inside an area. ⚠ No downward products. ⚠ Steps narrow the price kink of a sized fleet and do not remove it. ⚠ One
settlement (day-ahead); real-time shortage pricing is not represented.

#### 7.3.16 F-0.10 amendment 2 — pooling of identical resources, tie-break cost on awards, ramp limits as bounds (G9-8a, 2026-12-26; DECISIONS 157, 160)
Why: with reserves on the solve is 3–4 × slower and the one-zone expansion case did not finish (DECISIONS 153, 155). Two causes: `res_head` keeps one two-column row per
eligible unit and hour, and awards cost nothing, so every non-scarce hour has many tied optima. The owner ordered four measures (DECISIONS 157); three are formulation
(A, B, C below), the fourth (spin only in judged runs) is gate-9.md amendment 2. Nothing here adds an integer (DECISIONS 77). **A and C do not change the optimum; B changes
it by the stated $\varepsilon$ and by nothing else.** Each measure has its own switch so that G9-8b can time them one at a time (complexity ledger).
| Key | Values (default) | Off value reproduces | Needs |
|---|---|---|---|
| `pool.identical` | `on` \| `off` (`on`) | the unpooled LP | case `formulation_version: F-0.10`; below it the key is a `DataError` and nothing is pooled |
| `reserves.tiebreak_eps` | $\varepsilon_0\ge0$ (`0.01`) | `0`: F-0.10 as built | `reserves.enabled: on` |
| `reserves.ramp_form` | `bound` \| `row` (`bound`) | `row`: F-0.10 as built | `reserves.enabled: on` |
YAML booleans for `pool.identical` are read as `on`/`off` (§7.3.1). The keys enter the fingerprint as written; an absent key is absent there.

**A. Pooling — `pool.identical`**

*A.1 Rule.* Before the LP is built, the resources of the case are partitioned into classes of **identical** resources (A.2). A class with $n\ge2$ members becomes one
resource, the **pool** (A.3); a class with one member is that resource, unchanged. The LP, the audit and every output see pools as resources. Thermal, VRE and storage
pool; existing resources and candidates pool. The transform is data only: no variable, row or cost is new.

*A.2 Identity.* Two resources are identical when **every value the active blocks read for them is equal**:
1. `resources.csv`: every column except `resource_id`, the provenance fields P and the carry-along columns prefixed `x_` (data-schema §6 rule 1). This covers `zone` (the bus
   under `tx.model = dcpf`, where zones are buses), `type`, `tech`, `fuel`, `status`, `k0_mw`, `e0_mwh`, `xmax_mw`, `xmax_mwh`, heat rate, VOM, `mc_override`, FOM, capex, the
   $C^{fix}$ overrides, `life_yr`, `tech_life_yr`, `finance_class`, `construction_profile_id`, efficiencies, self-discharge, duration bounds, `long_duration`, `elcc_class`,
   `dollar_year`, **and any column a later gate adds** (emissions, policy flags, limits): a new column is in the key unless its spec says otherwise.
2. the resource's whole `availability` series on the source periods (before `ts`);
3. under `my.mode = multi`: its `existing_by_year` rows (every year) and `candidate_by_vintage` rows (every build year, every value column);
4. with reserves on: for every selected product its `eligible` flag and `ramp_frac_min`, and `min_load_frac` under `reserves.online_proxy`.
A table of a block that is off is not read (A2) and is not in the key, so the classes may be coarser with reserves off. Not in the key: ids, P, `provenance_cells`, series
metadata, `x_` columns, informational columns. The fuel price series needs no entry: it is keyed by `fuel` through `fuel_map`.
**Equality is exact, never a tolerance:** numbers are compared as parsed 64-bit floats (`100` equals `100.0`; 20 and 20.000001 differ), strings and flags as read,
blank equals blank, series element by element. A near-identical unit stays its own resource (T9k); that costs speed, never accuracy. The classes are a property of the
case data and the active blocks; they do not depend on `ts.*`, the model year, the foresight window or the solver.
The owner's reading names $K^0$ in the list (DECISIONS 157), so it is in the key; exactness does not need it (A.4).

*A.3 The pool.* Sums over members, in `resources.csv` order: $K^0$, $P^0$, $E^0$ (per year under `multi`), $X^{max}$, $X^{P,max}$, $X^{E,max}$ (per vintage; $\infty$ stays $\infty$),
and the constant $Z^0$ part $FOM\cdot K^0$. Everything else is per MW or dimensionless and is **carried over** from the first member (equal for all by A.2): $MC$, $A$, heat
rate, $C^{fix}$, $C^P$, $C^E$, FOM per MW, $\eta$, $\sigma_r$, duration bounds, lives, $rr_r$, `min_load_frac`, eligibility, ELCC class, zone, tech, fuel, flags. Quantities the LP forms
from capacity scale with the sum: headroom $A K$, ramp limit $rr\,\tau K$, UCAP $\varepsilon_cK$. Member share $s_m=K^0_m/K^0_{pool}$ ($X^{max}$ shares for a candidate) $=1/n$.

*A.4 Why it is exact.* Let the members $m$ of a class have hourly variables $v_m$ ($g$, $q_k$, $c$, $d$, $e$, link SOC) and capacity $K_m$ (data, or build columns). Every row
that contains $v_m$ or $K_m$ is of one of two kinds. *Shared rows* (`bal`, `bal_sys`/`ptdf_flow`/`kvl` through the bus injection, `res_req`, `prm`) carry all members with the same
coefficient, so they see only $\sum_mv_m$, $\sum_mK_m$. *Own rows* (`gen_max`/`res_head`, `res_ramp`, `res_online`, `st_pwr`, `st_soc`, `st_emax`, `st_dur_*`, `res_st_head`, `res_st_soc`,
`st_link*`, `st_imax/imin`, `cap_acc`, the build bounds) are linear and homogeneous of degree one in $(v_m,K_m)$ with the same coefficients for every member. Costs are equal per unit.
(i) A feasible unpooled point sums to a feasible pooled point of the same cost. (ii) A feasible pooled point $(v,K)$ **disaggregates pro rata**, $v_m=s_mv$, $K_m=s_mK$, to a
feasible unpooled point of the same cost: own rows scale by $s_m$, shared rows are unchanged. Hence **$Z$ is equal**, and the pro-rata image of a pooled optimum is an unpooled optimum.
(iii) Duals: copying the pooled dual of an own row to that row of every member gives an unpooled dual-feasible point with the same dual objective, hence optimal; conversely
the $s_m$-weighted mean of member duals is pooled-optimal. So the **sets of optimal duals of shared rows are equal**: prices, reserve prices and capacity prices, and their
ranges (§4.1), are those of the unpooled LP; rents per MW are equal for all members. None of this uses $K_m$ equal across members.
What may differ from an unpooled run is only the choice inside an optimal face: the unpooled solver returns a vertex (of three identical units asked for 250 MW, two run at 100 and
one at 50, and that one is named price-setter); the pool reports 250 MW and itself. Checked on 300 random one-zone LPs (2–4 unit types with 1–3 identical units, ramp limits,
two-step curve; scratch code, 2026-12-26): $Z$ equal within $10^{-9}$ rel and energy prices equal in every one. Identical units as one cluster is the error-free case of
unit clustering (Palmintier & Webster 2014).

*A.5 What does not pool; hooks.* (a) Resources that differ in any key value. (b) Nothing is excluded by type today, because every per-resource row of F-0.10 is homogeneous
(A.4 list). (c) **Rule for later blocks:** a block that adds a row or column per resource states in its spec whether the row is homogeneous of degree one in the
resource's variables and capacity. If not, its resources are excluded from pooling while the block is on. Gate 11 (`uc.enabled`) must restate pooling: a continuous
commitment count per cluster is homogeneous, per-unit start-up states are not; its inputs (`x_pmin_mw`, `x_noload_mmbtu_h`, minimum times) are `x_` columns today and enter
the key when they become real columns. Gate 12 retirement and build-limit rows: same rule. Until such a spec exists, a new per-resource block with pooling on is a `DataError`.
(d) "Wider pooling" (dropping $K^0$ from the key, tolerances, cross-zone) is not part of this amendment (DECISIONS 158).

*A.6 Names and outputs.* Pool id = `<resource_id of the first member>__x<n>` ($n$ = members; e.g. `113_ct_1__x4`). A pool takes the first member's position in the resource
order. With pooling on, a case `resource_id` matching `__x[0-9]+$` is a `DataError` (reserved). Pool ids may exceed the 48-character limit of case ids.
- **Every output keyed by a resource carries the pool id** in its `resource_id` column or list cell: `dispatch`, `capacity`, `capacity_by_year`, `existing_by_year` (echo, summed),
  `builds`, `build_cert`, `rents`, `storage`, `storage_link`, `soc_chron`, `duals_raw` indices, `binding`, `reserve_awards`, `unrecovered`, `must_run_watch`, and the list cells
  `setter_ids`, `rent_ids` of `price_setter`, `reserve_price_setter`, `capacity_price`, `price_setter_loop`. Quantities are the pool's (MW, MWh, \$/yr of all members together); per-MW
  values and prices are as they are.
- **`pool_members.csv`** (key `pool_id,resource_id`; columns `n_members`, `share`, `zone`, `tech`, `status`, `k0_mw`, `e0_mwh`, `xmax_mw`, `xmax_mwh` of the member): one row per member of
  every pool with $n\ge2$, in resource order. Written, with the health row `pool.identity`, **only when such a pool exists**; a case without one has no trace of the switch in
  its canonical outputs. `run.json` (non-canonical) always holds `pool`: switch in effect, resources before and after, eligible providers before and after.
- **Member values are not written.** A reader that needs one applies the pro-rata rule: extensive columns (MW, MWh, \$/yr) × `share`; intensive ones (\$/MWh, \$/MW-yr, flags,
  classes, statuses) unchanged. This is an optimal member solution by A.4 (ii), not the vertex an unpooled solve would return.
- **Price-setter.** A marginal pool is named by its pool id and counts as **one** setter; `setter_tech`, `setter_fuel`, `setter_zone` are the members' common values. An hour split
  among several setters is split equally among setters as before, so with a pool in a tie the technology shares can differ from an unpooled run (there the split depends on
  which members the vertex leaves interior). Both are valid readings of a non-unique marginal unit; prices are equal.
- **Assumptions book and provenance.** Inputs stay per member: `resolved_provenance`, `assumptions_cells` and the input tables of `assumptions.md` are unchanged. `assumptions.md`
  gains a section "Pools" (pool id, members, summed capacity; counts before and after). The fingerprint inputs are unchanged (case tables and switches as written).
- Tools that pass resource ids from one run to another (`--fixed-fleet`, `--pk-from`, the Q20i ±1 MW runs) read `pool_members.csv` when the id is a pool.

*A.7 Health and identity.* Health family `pool`, check **`pool.identity`** (A7; emitted only when a pool has $n\ge2$): with the audit's own code, (i) the classes recomputed from the case
tables equal the transform's; (ii) every summed value of A.3 equals the sum over members, and every carried LP input of the pool (the $MC$ and $A$ arrays of every period and year, costs,
efficiencies, $rr$, eligibility, classes) equals, bit for bit, the value built from the tables for each member alone; (iii) no reserved id. Value = number of violations; fail $>0$.
**Ablation identity test (A10; verifier, from this text):**
- *No pool* (every toy before T9k, `pjm5bus`, the GenX cases): `on` against `off` — LP and canonical outputs byte-identical.
- *With pools* (T9k, T9l; the RTS cases of the Gate 8 golden set re-declared F-0.10 in the test): `on` against `off`, with `reserves.tiebreak_eps: 0` where reserves are on
  (grades differ between the two resource lists, B.7): (a) $Z$ equal within $10^{-9}$ rel; (b) energy, reserve and capacity prices equal within $tol_\pi$ in every hour whose price is
  unique in both runs (no interval in `price_setter` / `reserve_price_setter`); (c) **certificate, no comparison of vertices:** the pooled primal expanded pro rata is feasible in the
  unpooled LP and the pooled duals copied to the members are dual feasible there (scaled violations $\le10^{-9}$), with primal and dual objectives equal to $Z$ within $10^{-9}$ rel.
  Not required to match: member dispatch and awards, basis statuses, which of several tied units is named setter, the split of a tied hour by technology.
- Cases declared below F-0.10 are not pooled; their goldens stay byte-identical (the existing A10 tests).
**Why the switch is version-gated (finding F9-8a-1).** Member-level outputs cannot reproduce an earlier golden: the stored unpooled solution is a vertex with an uneven
member split, the pro-rata image is not a vertex. Byte identity of earlier-version cases with pooling on is therefore impossible wherever a case holds identical units
(all RTS cases), and goldens are refreshed only at a gate boundary (DECISIONS 63(13)). So "default on, every case" is read as **every case declaring F-0.10**, as amendment 1 was
gated (DECISIONS 154); the canonical-output rule (§8.10) is unchanged. At the Gate 9 boundary the owner may re-declare cases and refresh goldens.

*A.8 Order of transforms.* Load and validate (unpooled) → `ts` on the **unpooled** data (period selection stays bit-identical with pooling on or off; under `my.ts = per_year` for
every year) → pooling → LP → audit and outputs on the pooled case. One partition per run: the same in every year and every foresight window. The transform also accepts, as
an internal argument (not a case key), any partition that **refines** the classes; every refinement is exact by A.4. G9-8d needs this: a warm start from another LP (reserves
off, or a ±1 MW re-solve whose changed unit left its class) can reuse a basis only when both LPs use the same partition.

**B. Tie-break cost on awards — `reserves.tiebreak_eps` ($\varepsilon_0$, \$/MW per h; default 0.01)**

*B.1 Rule and loader.* Each award column gets a small cost $\varepsilon_{r,k}\in[\varepsilon_0,1.5\,\varepsilon_0)$, graded by provider (B.2). A uniform cost would only stop awards above the
requirement; the grade also orders providers that are otherwise tied. $\varepsilon_0=0$: no term is written and the LP is F-0.10 as built. $\varepsilon$ is a model parameter, not a
market cost: `method` `assumed`, no dollar-year conversion, listed in the assumptions book. `DataError`: not a finite number $\ge0$; $\varepsilon_0>tol_\pi^{abs}$ (the case's absolute price
tolerance, 0.01 \$/MWh by default — the grade spread must stay below $tol_\pi/2$, B.5); $1.5\,\varepsilon_0>10^{-3}\min_{k,a}P_{k,a,1}$ (an award must always be cheaper than the shallowest
shortage step); the key without `reserves.enabled: on`.

*B.2 Grade (deterministic, defined by table order).* For product $k$ and area $a\in\mathcal A_k$, list the eligible pairs $(r,k)$ with $z(r)\in\mathcal Z_a$ in `res_q` column order (LP
resources, i.e. pools, in resource order, generators before storage). $n_{r,k}$ = 0-based position in that list, $N_{k,a}$ its length, $\kappa_k$ = 0-based index of $k$ among the
selected products, $\lvert\mathcal K\rvert$ their number:
$$\varepsilon_{r,k}=\varepsilon_0\Big(1+\frac12\cdot\frac{n_{r,k}+\kappa_k/\lvert\mathcal K\rvert}{N_{k,a}}\Big)\ \in[\varepsilon_0,\ 1.5\,\varepsilon_0),\qquad\bar\varepsilon:=1.5\,\varepsilon_0 .$$
The same in every hour, period, year and window (so a block-by-block solve, G9-8c, has the same costs as the monolithic LP). Within a requirement row no two providers share a
grade; the $\kappa$ term separates a unit's own products. Three providers, one product: 0.01, 0.011667, 0.013333.

*B.3 Objective and reported cost.*
$$Z\ \mathrel{+}=\ Z^{tb}=\sum_y\omega_y\sum_pw_p\sum_t\sum_{(r,k)\in\mathcal E}\varepsilon_{r,k}\,q_{r,k,y,p,t},\qquad Z^{net}:=Z-Z^{tb}.$$
Coefficient of `res_q`: $(\omega_yw_p)\,\varepsilon_{r,k}\cdot k_C/k_P$. Decomposition component **`reserve_tiebreak`**, `id` = `<product>@<area>`; it is inside the `total` row, so the decomposition,
strong duality and C6 close on $Z$ as before. `pv_cost_by_year` component `res_tb`; in the foresight accounting $Z^{tb}_y$ travels with $Z^{res}_y$.
**$Z^{tb}$ is not a system cost. Every cost compared between runs or quoted to a reader is $Z^{net}$** (`total` minus `reserve_tiebreak`): the C9-1 order, $Z_{on}\ge Z_{off}$, Q2, Q16,
Q16tot, regret, C1; Q20i's $Z^{op}$ (variable + unserved + reserve shortage) never contained it.
**How far the answer can move.** Let $Z^*_0$ be the optimum with $\varepsilon_0=0$. The $\varepsilon$-optimum is feasible for that LP, and some $\varepsilon_0=0$ optimum holds no more awards than
the curve tops, so
$$Z^*_0\ \le\ Z^{net}\ \le\ Z^*_0+B^{tb},\qquad B^{tb}=\bar\varepsilon\sum_y\omega_y\sum_pw_p\sum_t\sum_{k,a}\bar R_{k,a,y,p,t}-Z^{tb}\ \ge0 .$$
Both sides come from the run itself; `reserves.tiebreak` reports $Z^{tb}$ and $B^{tb}$. $Z_{off}\le Z^{net}_{on}$ therefore holds exactly. $Z^{net}=Z^*_0$ whenever no real cost
difference is smaller than the grade spread: moving 1 MW of award from provider $r$ to $r'$ saves at most $\bar\varepsilon-\varepsilon_0=0.005$ \$/MW per h, so dispatch can change only
between units whose costs differ by less than 0.005 \$/MWh (small-perturbation selection among optima: Mangasarian & Meyer 1979; Bertsimas & Tsitsiklis 1997 §5.4).
On `rts_gmlc_res` ($\sum w\bar R=1.24$ TWh-equivalent MW·h, 3.3 % of load; $Z=400.8$ M\$) $Z^{tb}$ lies between $3.1$ and $4.7\times10^{-5}Z$ and $B^{tb}$ below $1.6\times10^{-5}Z$ (from the case data, not a run).
On the 300 random LPs of A.4: $Z^*_0\le Z^{net}\le Z^*_0+B^{tb}$ in every one, and $Z^{net}=Z^*_0$ within $10^{-7}$ rel in every one.

*B.4 Duals, rents, certificates.* **Net price** of an award: $\lambda^{net}_{r,k}=\lambda^{eff}_k-\varepsilon_{r,k}$. Stationarity of $q$ (replaces the two lines of §7.3.7):
thermal/VRE $\lambda^{net}_{r,k}\le\mu_r+\sum_{\tau\ge\tau_k}\rho^{rr}_{r,\tau}$; storage $\lambda^{net}_{r,k}\le\mu^h_r+(\sigma_k/\eta^d_r)\psi_r+\sum_{\tau\ge\tau_k}\rho^{rr}_{r,\tau}$ (= if $q>0$). Under the proxy $\lambda^{net}_{r,k}=\mu+\nu+\sum\rho^{rr}$.
- **Reserve prices** $\lambda$, $\lambda^{eff}$ and the reserve payment $\sum w\lambda^{eff}q$ are the LP duals, unchanged in definition. A provider's margin is $\lambda^{net}q$.
- **Rents** $R$, $R^P$, $R^E$: formulas of §7.3.7 unchanged (they are sums of $\mu$, $\rho$). **Revenue identity:** thermal/VRE $\sum w[(\pi-MC)g+\sum_k\lambda^{net}_{r,k}q_{r,k}]=R_rK_r$;
  storage alike. `rents` gains `reserve_tiebreak_cost` ($\sum w\,\varepsilon q$, \$/yr); `reserve_rev` stays the payment; `profit` subtracts the new column.
- **Zero profit** $C^{fix}=R$, C2, C3, C9, $\kappa$: unchanged in form. **C6** and **strong duality:** unchanged in form, no new term ($Z^{LP}$ contains $Z^{tb}$).
  `reserves.money` adds: $\sum_r$ `reserve_tiebreak_cost` $=Z^{tb}$ per year.
- Checked (scratch, the 300 LPs): the revenue identity with $\lambda^{net}$ closes within $2\times10^{-10}$ rel on every unit, ramp duals read from bounds.

*B.5 Price-setter and the priced hour.*
- **Blanket rule.** In every check of §7.3.9 and §7.3.13 that uses the clearing price of an award of provider $r$, read $\lambda^{net}_{r,k}$ for $\lambda^{eff}_k$: `RESERVE_ORDC` $\pi=MC_r+\lambda^{net}_{r,k}$
  (storage rows alike; proxy $\pi=MC-h\lambda^{net}$); `OPP_COST`/`energy` $\lambda^{net}_{r,k'}=\pi-MC_r$; `product` $\lambda^{net}_{r,k'}=\lambda^{net}_{r,j}$; `STORAGE_ENERGY` $\lambda^{net}=(\sigma/\eta^d)\psi$ [+ energy value];
  `ONLINE` $\lambda^{net}=(MC-\pi)m/(1-m)$; the `CAPACITY_RENT` interval terms. Setter cost of a reserve row: $\varepsilon_{r,k'}$ moves to the right side.
- **Priced award:** $q_{r,k}>tol_q$ and $\lambda^{net}_{r,k}>tol_\pi$ (was $\lambda^{eff}_k>tol_\pi$). An unpriced award leaves the unit "with room"; then $\mu_r\le\lambda^{net}\le tol_\pi$, so
  `MARGINAL_UNIT` passes as before. The grade spread is below $tol_\pi/2$ (B.1): where $\lambda$ is the grade of a provider with free headroom, every award is unpriced, energy
  prices differ from the $\varepsilon_0=0$ ones by less than 0.005 \$/MWh and the energy classes are unchanged.
- **Reserve class `TIEBREAK`** (after `ZERO`, before `ORDC_STEP`; only with $\varepsilon_0>0$). Condition: $\lambda_{k,a}\le\theta_\lambda$ and some award counting toward the row has
  $q_{r,k'}>tol_q$ and $\lvert\lambda^{net}_{r,k'}\rvert\le tol_\pi$ with every other $\lambda$ in $\lambda^{eff}_{k'}$ explained. Setter: among those awards the one with the largest $\varepsilon$
  (the last provider in grade order); setter cost $\varepsilon_{r,k'}$; `price_lo` = `price_hi` = `price` (a kink between two grades is narrower than $\varepsilon_0/2$ and is not reported as a range).
  Meaning: the requirement is met from idle headroom; the price is the model's tie-break cost, **not** a market value. `ZERO` remains for $\lambda\le tol_\pi$ (no requirement, or $\varepsilon_0=0$).
  In the procedure a `TIEBREAK` row is explained at step (0) when its award has no other requirement in $\lambda^{eff}$, else in step (1). Where a real opportunity cost of at
  most $tol_\pi$ sits on top of the grade, another unit's award can be priced and that unit may be a `RESERVE_ORDC` member (flag `OPP_COST`) against a `TIEBREAK` price: its check
  $\pi=MC_r+\lambda^{net}_{r,k}$ holds, and the hour is still not a priced hour.
- **Priced hour** of $(k,a)$: $\lambda_{k,a}>\theta_\lambda:=tol_\pi+\bar\varepsilon$ = **0.025 \$/MW per h** at the defaults ($0.01$ with $\varepsilon_0=0$, as built). It sits above the largest grade by
  $tol_\pi$. Used by `reserves.nonvacuous`, the gate criteria "hours with $\lambda>0$" and Q21 (benchmarks §6.1). The smallest real reserve price of the test curves is 250.

*B.6 Size against the scaling of §6.* Scaled coefficient $\omega w\,\varepsilon\cdot10^{-3}$: $1.0$–$1.5\times10^{-5}$ at $w=\omega=1$ (full chronology), i.e. 100–150 × the solver's dual feasibility
tolerance $10^{-7}$ (§6.2); up to $6\times10^{-4}$ at $w=40$. It becomes the smallest cost in the LP (the smallest before was $8\times10^{-3}$ in the presolved one-zone LP, `reports/gate9-data/reserves/timing_study.md`), so the objective ratio
of §6.2 grows by about $10^3$: $2\times10^7$ on a fixed fleet, up to $10^8$ (the warn line) where a scaled $C^{fix}$ reaches $10^3$. A warn there is reported, not a fail.
Grade step between neighbours $\varepsilon_0/(2N_{k,a})$: $3.8\times10^{-7}$ scaled for $N=13$ (RTS, three areas), $1.6\times10^{-7}$ for $N=32$ (one zone), both at $w=1$.
⚠ Above about 50 providers in one area at $w=1$ neighbouring grades differ by less than the tolerance and the solver may treat them as tied; the result is still an optimum within
tolerance, but the tie-break weakens. The spread cannot be widened without leaving $tol_\pi/2$. Against costs: $\bar\varepsilon=0.015$ is $6\times10^{-5}$ of the lowest step (250 \$/MWh).
The runtime gain is not measured here; G9-8b times each switch.

*B.7 Interactions.* **Pooling:** grades are assigned to the pooled resource list, so `pool.identical` on and off give different $\varepsilon$ and $Z^{tb}$; pooling identity is tested at
$\varepsilon_0=0$ or on $Z^{net}$ within $B^{tb}$. **F9-3-2** (awards at a zero price are arbitrary) no longer applies with $\varepsilon_0>0$: awards never exceed what the rows need, and the split
inside a row is unique where headroom is free (T9m); tests may assert it there. **Inert test** T9j (b) and the toys T9a–T9j are defined at $\varepsilon_0=0$ (their case files state it).
**`reserves.voll_order`, `reserves.balance`, `reserves.ordc_order`:** unchanged. **Price ranges (§4.1):** `TIEBREAK` rows are unique.

*B.8 Health `reserves.tiebreak`* (only with $\varepsilon_0>0$). (i) *as built:* the cost of every `res_q` column equals $\omega w\,\varepsilon^{data}_{r,k}k_C/k_P$ within $10^{-12}$ rel, $\varepsilon^{data}$ from B.2 with the audit's own
code; (ii) $\sum\omega w\,\varepsilon^{data}q$ equals the `reserve_tiebreak` total within $10^{-9}$ rel; (iii) the B.1 limits. Value = worst relative difference; detail: $Z^{tb}$, $B^{tb}$ and both as
shares of $Z$. `reserves.duals` uses $\lambda^{net}$.

**C. Ramp limits as column bounds — `reserves.ramp_form` (default `bound`)**
- **Rule.** A `res_ramp[r,k]` limit is written as the **upper bound of its `res_q` column** when (a) exactly one award column is in it (one product of $r$ has $\tau\le\tau_k$) and (b) $r$ has no
  build column in it: $X^{max}_r=0$ (storage $X^{P,max}_r=0$), so that $K_r=K^0_{r,y}$ is data. Bound: $q_{r,k,y,p,t}\le rr_r\tau_kK^0_{r,y}$ (storage $P^0$; the pooled capacity for a pool). The row is not
  written. **Every other ramp limit stays a row:** a candidate (its capacity is a build or `cap_acc` column, also a fixed column of a foresight window), and a cumulative limit over two
  or more products. The omission rule ($rr\tau\ge1$, storage 2) is unchanged. `row`: every limit is a row, as built.
- **Same LP.** The feasible set, $Z$ and the optimal duals are those of the row form (T9n; 300 random LPs: $Z$ and $\lambda$ equal). Only the returned vertex may differ.
- **Dual.** For a bound, $\rho^{rr}_{r,\tau_k}=\max(0,-S\tilde s/(\omega_yw_p))$ with $\tilde s$ the reduced cost of the column (§1.3: $\le0$ at an upper bound). It is the same number the row dual gave
  ($\rho^{rr}=\lambda^{net}-\mu$ from the $q$ stationarity), so rents, `rent_ramp_usd_mw_yr`, the revenue identity and C2–C6 are unchanged in value. **Strong duality:** the term
  $rr\,\tau K^0y^{ramp}$ becomes the bound term $u\,\tilde s$ of the column, same value. `duals_raw` lists it under the label **`res_ramp`** with the row's index, `dual` = reduced cost,
  `slack` = $u-q$ (§2.2: a bound reports under the row's label). A column fixed at 0 by $K^0_{r,y}=0$ has a reduced cost of either sign; the $\max$ gives $\rho^{rr}=0$ when it is positive.
- **Reading "ramp slack".** Every condition of §7.3.9 that asks for a slack ramp row reads the primal: $\sum q<rr\,\tau K-tol_q$, for a bound and a row alike.
- **More than one upper limit on a column.** The bound is the **minimum** of the single-column limits that apply. Today the ramp limit is the only one (`res_head`, `res_st_head`, `res_st_soc`
  and `res_online` have two or more columns and stay rows, each with its own dual). If a later block adds one, the reduced cost belongs to the limit that equals the minimum; on an exact
  tie to the ramp limit first, then in block order, and the price-setter treats only that limit as binding.
- `reserves.ramp` checks every limit from case data as before, and leg (ii) of §7.3.10 ties a positive $\rho^{rr}$ to a limit that binds on the data.

**D. Later items stay possible.** G9-8c (block-by-block solves): pools, grades and bounds are data, the same in every block. G9-8d (warm start): the partition argument of A.8.
G9-8e (audit and writing): fewer resources, and no member-level tables to write.
**D.1 Block-by-block solve of a fixed-fleet run (G9-8c, runner `scripts/g9/blocks.py`, DECISIONS 158, 162; no model switch, LP unchanged).** Separability is read from the LP alone:
a column with equal bounds is a constant; the run is solved by blocks only when no row joins two (year, period) blocks through non-constant columns. Otherwise it is solved
monolithically and the log names the coupling rows. "No linked storage has capacity" (PLAN G9-8c) therefore reads "no linked-storage row is in the LP": a `long_duration` storage
present with zero capacity (multi-year cases only) keeps its `st_link*` rows and falls back. Rows of constants only (a PRM row on a fixed fleet) do not couple; they are checked for
feasibility and carry dual 0. "Z and outputs equal" means: $Z$ within $10^{-9}$ relative, outputs that are unique at the optimum equal, and the stitched primal and dual solution
certified optimal in the full LP (the rule of A.7 (c)); tied dispatch, storage state and price-setter names in tied hours may differ.

**D.2 Warm start from a stored basis (G9-8d, DECISIONS 158 (2), 163; a solver option, no model switch, LP unchanged).** A run may start its main solve from the basis of an
earlier run. The LP that is solved is the LP of §2–§7 unchanged, so every audit, certificate and health check applies as written and decides the run; the stored basis is a
starting point, never a result. Two uses are judged: reserves on from the reserves-off twin, and a ±1 MW re-solve (Q20i) from its base run.

1. *Stored basis.* After a main solve that ends optimal with a valid basis, the basis can be stored: for every row family and every column family of the LP (the labels of §8,
   `Block.name`) its dimension names, its index ids per dimension and one status per element (HiGHS codes: 0 at lower, 1 basic, 2 at upper, 3 free at zero, 4 nonbasic), with the
   source run's case id and scaling constants. File `basis.npz` (module `capex.warm`: `store(lp, sol) → StoredBasis`, `save(path, stored)`, `load(path) → StoredBasis`).
2. *Fitting to another LP* (`capex.warm.fit(stored, lp) → Fitted` with `col_status`, `row_status` and the counts of item 6). Statuses are matched by **family label and index
   tuple**, never by position: an element of the target LP whose family exists in the source with the same dimension names and whose index tuple (ids) exists there takes the
   stored status. Every other element takes the default: a column is nonbasic at its lower bound (at its upper bound when the lower is infinite; free at zero when both are), a
   row is basic. A stored status that the target bounds do not allow (at lower with an infinite lower bound, at upper with an infinite upper bound) is replaced by the default.
   Nothing else is required of the two LPs: they may differ in families (reserves off against on), in ids (a pool that the ±1 MW change split or merged, F9-8a-10 — the
   refinement argument of A.8 is **not** needed and is not used), in bounds, costs and right-hand sides. The fitted basis need not have one basic variable per row; the solver
   completes or repairs it. The fit is refused (cold start, item 5) only when the scaling constants differ.
   **Twin labels (amended in the same item after the build, DECISIONS 163).** With reserves on, the capacity row of an eligible unit-hour carries the label `res_head`
   instead of `gen_max` (§7.3.5): one row per unit-hour under either label. An element of `res_head` not found in the source under its own label takes the stored status of
   `gen_max` at the same index tuple, and the reverse; the element's own label wins where both exist. Such an element counts as matched. No other pair of labels is twinned. The rule holds for row families only.
   Without this rule the binding capacity limits of every eligible unit are lost and the warm solve is no faster than the cold one (measured below).
3. *Solve.* The fitted basis is handed to HiGHS before the run (`setBasis`); the case's solver options are **not** changed (dual simplex by default; HiGHS itself skips presolve
   when it starts from a basis). `make_solver(config, warm=stored)` / `HighsSolver(options, warm=stored)`; an adapter without a basis route (`scipy`) ignores it and records
   `fallback: "adapter"`. Only the main solve of a single-LP run is warm-started: the windows of a foresight chain, the regret and evaluation LPs and the build-range solves of
   §3.1 are as before.
4. *By blocks (D.1).* When the run is solved block by block, each block is handed the part of the fitted basis that belongs to its rows and columns; constants and rows without
   a free column are dropped. A basis stored from a monolithic run can start a run by blocks and the reverse (the stitched basis of D.1 is a stored basis like any other).
5. *Never an error.* A missing or unreadable file, a refused fit, a basis HiGHS rejects, or a warm solve that does not end optimal: the solve is repeated cold with the case
   options, and the record of item 6 says why (`fallback`). A warm start cannot make a run fail that would pass cold.
6. *Record.* `run.json` gains `warm_start` **only when a warm start was asked for** (a run without one is byte-identical to the run before this rule, commit hash apart):
   `source_case_id`, `cols`, `cols_matched`, `rows`, `rows_matched`, `used` (true when the reported solution comes from the warm solve), `fallback` (null or the reason),
   `simplex_iterations`. The run fingerprint is **not** changed by a warm start: inputs, switches, code and solver options are the same, and the fingerprint names the LP and how
   it is posed, not the vertex the solver reached (*ruling for the gate review*).
7. *"Results identical"* is the rule of D.1 and A.7 (c): $Z$ (and $Z^{net}$) within $10^{-9}$ relative of the cold run, every output that is unique at the optimum equal
   (prices outside tied hours, builds where the build range is a point, costs by component, reserve prices of priced hours), status `Optimal`, a valid basis, and every health
   check with the cold run's status. Tied dispatch, storage state, the price inside a non-unique hour (it stays inside the cold run's `price_lo`..`price_hi`) and price-setter
   names in tied hours may differ, as between two solvers.
8. *Runner* (`scripts/g9/res_run.py`; nothing else calls it yet): `run` always writes `DIR/basis.npz` after an optimal solve with a valid basis; `--warm-from RUN_OUT` reads
   `RUN_OUT/basis.npz`. `summary.json` carries the `warm_start` record and the TIMING block prints `warm` (source, matched share, iterations, or the fallback reason).
   Workflow part `warm`: per judged pair the cold run and the warm run on the same machine, compared as in item 7; times in `reports/gate9-data/reserves/warm_timing.md`.
9. *Tests (verifier, from this text; own reference values).* W1 self-start: a toy re-solved from its own stored basis ends optimal in 0 simplex iterations with the same $Z$,
   `cols_matched = cols`, `rows_matched = rows`. W2 on from off: T9a, T9b, T9d, T9k (reserves on) started from the same toy with `reserves.enabled: off` reach the closed-form
   values of §10; the off families are fully matched, `res_head` elements take the `gen_max` status of the off run (twin labels), every other `res_*` element takes the default. W3 ±1 MW: a toy with one capacity changed by ±1 MW started from its base run reaches the
   re-solved cold $Z$ within $10^{-9}$. W4 a hostile basis (statuses drawn at random, families renamed, ids permuted, a file of another toy) still ends at the cold $Z$ with every
   health check as cold — by repair or by the cold fallback. W5 fit rules: defaults by bound type, disallowed statuses replaced, permuted ids matched by id not position,
   differing scaling refused. W6 no warm start asked: `run.json` has no `warm_start` key and outputs equal the committed goldens. W7 by blocks: a separable toy started from a
   monolithic basis and the reverse, 1 and 2 workers. W8 round trip `save` / `load` bit-identical. Mutation M47: the fit matched by position instead of by id on a permuted
   family — caught by W5; vacuity guard: the permutation changes at least one status.
10. *Interface (so tests can be written from this text).* `capex.warm`: `Family(dims: tuple[str, ...], ids: tuple[tuple, ...], status: int8 array, flat in C order)`;
   `StoredBasis(cols: dict[str, Family], rows: dict[str, Family], source_case_id: str | None, scaling: dict)`; `store(lp, sol, case_id="")`; `save(path, stored)`; `load(path)`;
   `fit(stored, lp) → Fitted(col_status, row_status, cols, cols_matched, rows, rows_matched)` (int8 arrays of the LP's size), raising `WarmRefused` when the scaling differs.
   `capex.solver`: `make_solver(config, warm=None)`, `HighsSolver(options=None, warm=None)`, `Solution.warm` (the record of item 6 as a dict, `None` when no warm start was
   asked). `capex.run`: `solve_case(case, …, warm=None)`, `run_case(case_dir, out_dir, warm=None)`. Runner: `blocks.BlockSolver(config, mode, jobs, warm=None)`.

11. *Build readings (G9-8d, DECISIONS 163; each is the rule from now on).* (a) `Family.status` covers the full index grid of the family, −1 where a ragged or split family
   has no member. (b) "Matched" counts the target elements whose index tuple was found in the source (own label or twin), also when the stored status is then replaced by
   the default. (c) `warm` may be a `StoredBasis` or a file path; a missing or unreadable file is a fallback with `source_case_id` null; `store` with the default `case_id`
   gives `source_case_id` null. A `Family` whose status array does not fit its ids is an error where it is constructed; in a file it makes the file unreadable (fallback).
   (d) `solve_time_s` of a warm run includes reading and fitting the basis and any discarded warm attempt; `simplex_iterations` of the record are those of the reported
   solution (the cold solve after a fallback). (e) By blocks each block falls back on its own; `used` is true only when every block used its warm start, and `fallback` then
   names the first reason. (f) A foresight chain asked for a warm start warm-starts nothing and records `fallback: "foresight chain"`. (g) `solve_case` given both a solver
   and `warm` is an error (the warm start belongs to the solver). (h) T9k has no reserves, so its W2 test is a self-start; T9l (a pool with reserves) is the pooled W2 case.

Measurements (local, 2 cores, not judged; `reports/gate9-data/reserves/warm_timing.md`). `rts_gmlc_x_lcstor_1z_res` at 12 periods, S1 from off: cold 37,561 simplex iterations,
14.8 s; label-and-id rule **without** twin labels 44,514 iterations, 28.9 s (slower); with twin labels 4,778 iterations, 1.3 s. `rts_gmlc_res` full year monolithic: 185,235 →
36,419 iterations, 55.2 → 6.4 s with twin labels (no gain without). ±1 MW on FY(12): 227,273 → 100 iterations, 38.7 → 2.3 s. $Z$ equal to 4.5e-16 in every pair. Primal
simplex from the same basis (`simplex_strategy: 4`) was 8× slower in the formulation lead's probe, hence item 3. The first draft of this paragraph quoted the 4,778 figure for
the rule without twin labels: the probe had copied the `gen_max` span by position, which holds the `res_head` rows (found by the builder).

**E. Mutation hooks** (LP or transform only, case data untouched; verifier writes the tests, each with a vacuity guard):
| Id | Defect | Must fail | Seen on |
|---|---|---|---|
| **M43** | pool key ignores a cost column or uses a tolerance (a near-identical unit is pooled) | `pool.identity` (i); T9k value | T9k: $Z=63{,}948{,}000$, $\pi_2=20$ instead of 20.01 |
| **M44** | pooled $K^0$ not summed (first member's value) | `pool.identity` (ii); T9k value | T9k: 200 MW of capacity missing, unserved energy, $Z=5{,}035{,}548{,}760$ |
| **M45** | uniform $\varepsilon_0$, no grade | `reserves.tiebreak` (i), (ii) | T9m: $Z=76{,}973{,}244$, $\lambda=0.01/0.01/850$ |
| **M46** | ramp bound of a pool written with one member's capacity | `reserves.ramp` (ii); T9n value | T9n: $q=10$, $Z=201{,}480{,}000$ |

**F. Findings settled here**
| Id | Finding | Ruling |
|---|---|---|
| **F9-8a-1** | member outputs by pro-rata split cannot be byte-identical to an unpooled golden (vertex against non-vertex) | pooling is an F-0.10 switch, default on there; earlier versions untouched; outputs at pool level with `pool_members.csv`. **Owner to confirm** |
| **F9-8a-2** | DECISIONS 157 counted 155 → 97 and 146 → 90 resources on static columns; with the availability profile it names, the counts are 155 → 105 (`rts_gmlc_res`) and 146 → 104 (`_lcstor_1z_res`): PV and rooftop PV units of equal size have different profiles. Spin-eligible 72 → 39 and 57 → 32 are confirmed | counts recorded; no rule change |
| **F9-8a-3** | no pool exists outside the RTS cases, and none among candidates or storage on present data | pooling is the identity on every toy, `pjm5bus` and GenX case |
| **F9-8a-4** | equal $K^0$ is not needed for exactness; dropping it would pool nothing more on the RTS data | kept in the key (DECISIONS 157); wider pooling stays deferred |
| **F9-8a-5** | a tie-break cost cannot be invisible: $Z$ carries $Z^{tb}$ (3–5 $\times10^{-5}Z$ on RTS, above the $10^{-7}$ and $10^{-9}$ test tolerances) and dispatch may move between units closer than 0.005 \$/MWh | $Z^{net}$ is the judged cost; bound $B^{tb}$ reported; toys T9a–j at $\varepsilon_0=0$ |
| **F9-8a-6** | the grade spread is capped by $tol_\pi/2$, so the step shrinks with the number of providers and falls below solver tolerance above about 50 per area at $w=1$ | stated (B.6); gain to be measured in G9-8b |
| **F9-8a-7** | Q21 ($\sum w\lambda\bar R$) and the non-vacuity count would include tie-break prices | both count priced hours only ($\lambda>\theta_\lambda$). **Owner to confirm** (metric wording) |
| **F9-8a-8** | §6.1 (e) forbids cost perturbations because they corrupt price-setter attribution | allowed here by the owner for awards only; class `TIEBREAK` names the hours; energy classes unchanged within $tol_\pi/2$ |
| **F9-8a-9** | with a pool in a tied hour the technology split of the price-setter share differs from an unpooled run | accepted; prices equal; not part of the identity test |
| **F9-8a-10** | a basis cannot be reused between LPs with different partitions (reserves off against on) | refinement argument (A.8) for G9-8d |

**G. Build readings (G9-8b, 2026-12-26, DECISIONS 161; wording only — the LP of A–C is unchanged).** Points the builder and the verifier met; each is the rule from now on.
| Id | Clause | Reading |
|---|---|---|
| **B9-8b-1** | B.5 | the lowest grade equals $tol_\pi$ (0.01), so an hour at $\lambda=0.01$ sits on the `ZERO`/`TIEBREAK` edge; either class is accepted there and neither is a priced hour ($\theta_\lambda=0.025$) |
| **B9-8b-2** | B.5 | with nested products the `TIEBREAK` setter cost is $\varepsilon$ plus the general rule's other-product terms (the other $\lambda$ subtracted); with one product it is $\varepsilon$ |
| **B9-8b-3** | C | `duals_raw` writes $\min(0,\text{reduced cost})$ under `res_ramp`, as for every bound family; $\rho^{rr}$ is its negative. A positive reduced cost belongs to the lower bound |
| **B9-8b-4** | B.3 | quoted regret (`regret.csv`, `run.json` `regret_usd`) is on $Z^{net}$; the sign and chain checks `my.regret_sign`, `my.chain` use $Z$, the objective the LPs minimise |
| **B9-8b-5** | B.8 | `reserves.tiebreak` judges component costs at $10^{-12}$ and the total at $10^{-9}$ (relative); the row shows $10^{-9}$, the detail both. The detail text is free except that it states $Z^{tb}$ and $B^{tb}$ |
| **B9-8b-6** | B.8, M45 | leg (ii) fails when the grade function is mutated; a mutation of the LP costs alone is caught by leg (i) and `decomposition` |
| **B9-8b-7** | A.7, A.8 | with a finer partition passed in (A.8), check (i) asks that every part lies inside one identity class, not that the parts equal the classes |
| **B9-8b-8** | A.2 | a resource without an availability series and one with an explicit all-1 series are different (no pool); likewise a blank cell and an explicit 0 in a key column: equality is on the parsed cell, blank ≠ 0 |
| **B9-8b-9** | A.6 | `annualization.csv` carries pool ids; the assumptions book keeps one row per member. With reserves off the provider count in `run.json` `pool` is 0 |
| **B9-8b-10** | B.7 | `voll_order` reads "priced award" on the net price $\lambda-\varepsilon$ |
| **B9-8b-11** | A.7, B.8 | `pool.identity` and `reserves.tiebreak` are written once per solved LP, after the other rows (not per model year) |
| **B9-8b-12** | A.1 | no case key forces pooling below F-0.10. Tools may call the transform directly (`scripts/g9/pool_identity.py`), which is how "pooling on = off" is shown on earlier-version cases; their runs and goldens stay unpooled |
| **B9-8b-13** | B.2 | the loader limits apply to the default too: a reserves-on case with `tol_pi_abs` < 0.01 or a first-step penalty < 15 \$/MWh that does not set `reserves.tiebreak_eps` stops with the `DataError` naming that key (intended: the case must choose its $\varepsilon_0$) |
| **B9-8b-14** | B.6 | **measured: the tie-break cost does not speed up the full-year fixed-fleet solve; it slows it** (`rts_gmlc_res`, local: solve 29.5 s as built, 164 s with $\varepsilon$ alone; 16.4 s with pooling + bounds, 45.2 s with all three). The default stays 0.01 as the owner asked (DECISIONS 157) until the Actions timing is read; **owner question** (DECISIONS 161) |

### 7.4 Zonal transmission + expansion (Gate 10) — switches `tx.losses`, `tx.hurdle`, `tx.expansion`, `tx.interfaces`
Split $f = f^+ - f^-$, $f^\pm \ge 0$. Losses: receiving end gets $(1-\lambda_l)f^\pm$. Hurdle cost $w_p h_l (f^++f^-)$.
Expansion $y_l\ge0$, cost $\text{ANN}(I_l)+FOM_l$: `flow_ub`: $f^+ \le F^+_l + y_l$, $f^- \le F^-_l + y_l$ (rows when expandable).
Interfaces: `iface[i,p,t]`: $\sum_l \beta_{i,l}(f^+_l-f^-_l)\le \bar F_i$ (PJM transfer interfaces).
⚠ Transport ignores loop flow; intra-zonal congestion (large in PJM) is invisible at zonal resolution.

### 7.4a DC power flow option (Gate 3; full spec F-0.3, DECISIONS 48) — switch `tx.model ∈ {transport (default), dcpf}`
DECISIONS 29/47: `transport` is and stays the default everywhere; `dcpf` is an option. Lossless, linear (Schweppe et al.
1988; Stott, Jardim & Alsaç 2009). Each node $n$ is a row of `zones.csv` (a bus in `pjm5`, a zone in zonal runs); each
`links.csv` row is an AC line $l$, or (F-0.4) a controllable DC link when `link_type = dc` (§7.4a.12). No losses, phase
shifters, angle limits or contingencies in this gate. A fixed-fleet run is the existing data rule ($X^{max}=0$ on every resource); no new mode.

#### 7.4a.1 Switches (`case.yaml` → `switches`)
| Key | Values | Default (key absent) | Meaning |
|---|---|---|---|
| `tx.model` | `transport` \| `dcpf` | `transport` | network model; any other value is a load error |
| `tx.dcpf_form` | `angle` \| `ptdf` | `angle` | LP form under `dcpf` (identical optimum, §7.4a.4) |
| `tx.ref_bus` | zone id, or non-empty list of zone ids (≤ 1 per island) | per island: first zone of the island in `zones.csv` row order | reference bus $n_0(i)$ |
| `tx.dc_links` (F-0.4) | `controllable` \| `exclude` | `controllable` | treatment of `link_type = dc` rows under `dcpf` (§7.4a.12); a load error under `transport` |

`tx.dcpf_form` and `tx.ref_bus` are ignored under `transport` (they still enter the fingerprint as config). The builder
never writes a default into `case.config`: an absent key stays absent (needed for §7.4a.9).
**Keys (amendment 2):** a `switches` key the code does not implement is a load error (`DataError` naming the key),
whatever its value — this includes keys data-schema reserves for later gates (`tx.losses`, `reserves.enabled`, …), which
become valid in their own gate. Implemented at Gate 3: `tx.model`, `tx.dcpf_form`, `tx.ref_bus`, `scaling` (bool, default
true = §6.1 scaling on); added at Gate 4: `tx.dc_links` (valid only with `tx.model: dcpf`; under `transport` or with
`tx.model` absent it is a `DataError`, block contract A1 sub-switch rule). `audit_profile` (§3) is a top-level key, not a switch. `tx.ref_bus` must be a string or a list of strings. **Empty `tx.ref_bus` (amendment 3):** `[]` is a `DataError` ("names no zone; omit the key for the default"), as is any entry that is not a zone id (incl. `""`). A non-empty list may leave islands unnamed; those take the default. Reason: absent and `[]` would be two configs (two fingerprints, §7.4a.9) for one LP, and an empty list is more likely a script's empty selection than a request for the default. A `tolerances` key that is not a field of the
run's tolerance set (Gate 1 keys; plus the §7.4a.6 keys only under `dcpf`) is likewise a `DataError`, never a Python
`TypeError`. Reason: a typo (`tx.dcpf_formm`) or a not-yet-built feature (`tx.losses: true`) must not run silently as the default.

#### 7.4a.2 Sets, parameters, units, islands
| Symbol | Meaning | Unit / source |
|---|---|---|
| $\mathcal N$, $\mathcal L$ | nodes (`zones.csv`), lines (`links.csv`); $o(l)$, $e(l)$ = `zone_from`, `zone_to` | – |
| $a_{l,n}$ | incidence: $+1$ if $n=o(l)$, $-1$ if $n=e(l)$, else 0 | – |
| $b_l$ | susceptance $= \texttt{base\_mva}_l/\texttt{reactance\_pu}_l$ | MW/rad |
| $F_l$ | AC rating $=$ `ntc_fwd_mw` $=$ `ntc_rev_mw` (must be equal under `dcpf`); blank $\Rightarrow +\infty$. DC links: $F^+_k$, $F^-_k$, may differ (§7.4a.12) | MW |
| $\mathcal I$, $i(n)$, $i(l)$ | electrical islands = connected components of the graph $(\mathcal N,\mathcal L^{AC})$ (F-0.4: AC lines only; a DC link never joins islands electrically), from case data only (static, not per hour; an isolated node is its own island). Ids `i1, i2, …` ordered by the smallest `zones.csv` row index of their nodes | – |
| $n_0(i)$ | reference bus of island $i$ (§7.4a.1) | – |
| $\text{inj}_{n,p,t}$ | net injection $\sum_{r\in\mathcal R_n\setminus\mathcal R^{ST}} g + \sum_{r\in\mathcal R_n\cap\mathcal R^{ST}}(d-c) + u_n - D_n$ (resources only; excludes DC flows, "residual" injection of §7.4a.12) | MW |
| $\text{inj}^{AC}_{n,p,t}$ | injection into the AC network $=\text{inj}_n+\sum_{k\in\mathcal L^{DC}:e(k)=n}f_k-\sum_{k:o(k)=n}f_k$ ($=\text{inj}_n$ with no DC link) | MW |
| $H_{l,n}$ | PTDF $=\partial f_l/\partial\,\text{inj}_n$ with the balancing withdrawal at $n_0(i(n))$; $H_{l,n}=0$ if $i(l)\ne i(n)$ and $H_{l,n_0}=0$ | – (MW/MW) |

**PTDF construction** (per island, AC lines only; Wood, Wollenberg & Sheblé 2014): $B^i=\sum_{l\in i} b_l\,a_l a_l^\top$ ($|i|\times|i|$, MW/rad);
delete row/column $n_0(i)$, $X^i = (B^i_{red})^{-1}$ padded with a zero row/column at $n_0$; $H = \mathrm{diag}(b)\,A\,X$
(rows of $A$ are $a_l^\top$). Entries $|H_{l,n}|\le10^{-10}$ are set to exactly 0 (inversion noise); no other truncation.
**Scaling (§6.1):** flows in GW as before; angles $\theta$ in rad, **unscaled** ($k_\theta=1$); `kvl` coefficient
$\tilde b_l = k_P b_l$ (GW/rad; $=0.1/x_l$ at 100 MVA: 3.3–15.6 for `pjm5`); $H$ is dimensionless and unscaled. Per-unit
values never appear inside the LP; `base_mva` is used only to form $b_l$. `kvl`, `bal_sys`, `ptdf_flow` are MW rows (duals
unscale with $S$, §3); `ref_angle` is a rad row whose dual is identically 0 at an optimum; it and the $\theta$ reduced
costs are still unscaled by the §6.1 rule with $k=1$ (F-0.4, S4).

#### 7.4a.3 Angle form (`tx.dcpf_form = angle`)
New column `theta[zone,p,t]` ($\theta_{n,p,t}$, free, rad). `bal`, `flow` and all Gate 1 rows unchanged; `flow` bounds
$-F_l \le f_{l,p,t}\le F_l$ (column bounds `flow_lb`/`flow_ub`; infinite when unlimited). New rows (equalities):
- **`kvl[l,p,t]`**, $l\in\mathcal L^{AC}$: $\; f_{l,p,t} - b_l\,(\theta_{o(l),p,t}-\theta_{e(l),p,t}) = 0$ (a DC link has no `kvl` row, §7.4a.12)
- **`ref_angle[i,p,t]`**: $\; \theta_{n_0(i),p,t} = 0$ — always a **row** (never a column bound), exactly one per island-hour.
Size per hour: $|\mathcal N|$ extra columns, $|\mathcal L^{AC}| + |\mathcal I|$ extra rows, $3|\mathcal L^{AC}|+|\mathcal I|$ extra nonzeros.

#### 7.4a.4 PTDF form (`tx.dcpf_form = ptdf`)
No `bal` rows and no `theta` columns; `flow` columns and their bounds are kept (so $\mu$ is read exactly as in the angle
form and **no ranged rows are written**: gate-3.md §4 "Ranged rows" is satisfied vacuously; F5 is not exercised). Rows:
- **`bal_sys[i,p,t]`**: $\; \sum_{n\in i}\big(\sum_{r\in\mathcal R_n\setminus\mathcal R^{ST}} g + \sum_{r\in\mathcal R_n\cap\mathcal R^{ST}}(d-c) + u_n\big) = \sum_{n\in i} D_{n,p,t}$
- **`ptdf_flow[l,p,t]`**, $l\in\mathcal L^{AC}$: $\; f_{l,p,t} - \sum_{n\in i(l)} H_{l,n}\big(\sum g + \sum(d-c) + u_n\big) = -\sum_{n\in i(l)} H_{l,n} D_{n,p,t}$
- (F-0.4) DC flows enter both rows as injections at their end buses (hook H1, §7.4a.12).
Both forms define the same feasible set in $(g,c,d,u,f)$ (KVL ⇔ $f=H\,\text{inj}$ given island balance), hence the same
optimum; LMPs agree wherever duals are unique. Size per hour: rows $|\mathcal L|+|\mathcal I|$, nonzeros $\approx|\mathcal L|\cdot$(injection
columns per island): dense, so `angle` is the default; `ptdf` is for checks and, later, for small zonal networks.

#### 7.4a.5 Duals, signs, LMP decomposition, congestion rent
Extension of the §3 table (raw signs for minimization, §1.3; $y=S\tilde y$):
| Row / bound | Raw sign | Economic quantity | Conversion | Unit |
|---|---|---|---|---|
| `bal[n,p,t]` (angle) | free, normally $\ge0$ | nodal LMP $\pi_n$ | $\pi=y/w_p$ | $/MWh |
| `kvl[l,p,t]` | free | loop price of line $l$: $\pi_{o}-\pi_{e}+\mu_l$ | $y/w_p$ | $/MWh |
| `ref_angle[i,p,t]` | free, **$=0$** at any optimum (sum of $\theta$-stationarity over the island) | none | – | – |
| `bal_sys[i,p,t]` (ptdf) | free, normally $\ge0$ | energy price $\lambda_i$ (= LMP at $n_0(i)$) | $\lambda=y/w_p$ | $/MWh |
| `ptdf_flow[l,p,t]` (ptdf) | free | $=\mu_l$ ($f$ has zero cost: $s_f=-y$) | $y/w_p$ | $/MWh |
| `flow_ub` / `flow_lb` (col) | $s\le0$ / $s\ge0$ | line shadow price $\mu_l$, **signed**: $>0$ at the forward ($o\to e$) rating, $<0$ at the reverse rating, so $\mu_l f_l\ge0$ | $\mu=-s/w_p$ (as §3) | $/MWh |

Stationarity (from $s_j=c_j-\sum_i a_{ij}y_i$): angle $f$: $s_f = y^{bal}_{o}-y^{bal}_{e}-y^{kvl}_l$; angle $\theta_n$:
$\sum_l b_l a_{l,n}y^{kvl}_l - [n=n_0]\,y^{ref}=0$; PTDF $f$: $s_f=-y^{pf}_l$; PTDF $g$ at bus $n$:
$s_g = w_p MC - y^{sys}_i + \sum_l H_{l,n}y^{pf}_l - y^{gen}$. Under `transport`, $\mu_l=\pi_e-\pi_o$ (§3) is the special case
of the same formula (two buses, one line). **$\mu$ uses one convention in both models and both forms; the dual-sign
adapter (§1.3) is unchanged.**

**LMP.** Angle: $\pi_n = y^{bal}_n/w_p$. PTDF: $\pi_n = (y^{sys}_i - \sum_l H^{LP}_{l,n}y^{pf}_l)/w_p$, with $H^{LP}$ read from the
assembled matrix (coefficients of column `use[n]`, which carries the injection pattern of node $n$), so $\pi_n$ is the LP's
own price of a unit injection at $n$, never recomputed from case data. Either way $\pi_n=\partial Z^*/\partial D_n\,/w_p$.

**Decomposition** (lossless; Schweppe et al. 1988; Litvinov, Zheng, Rosenwald & Shamsollahi 2004):
$$\pi_n = \underbrace{\lambda_{i(n)}}_{\text{energy}} + \underbrace{\Big(-\sum_{l} H_{l,n}\,\mu_l\Big)}_{\text{congestion}} + \underbrace{0}_{\text{loss}},\qquad \lambda_i := \pi_{n_0(i)}$$
with $H$ from **case data** (audit route, §7.4a.6). **Reference dependence:** moving $n_0$ to $n'$ gives $H'=H-H_{\cdot,n'}\mathbf 1^\top$,
$\lambda'=\pi_{n'}$ and every congestion component shifts by the same constant $+\sum_l H_{l,n'}\mu_l$; $\pi$, $\mu$, flows,
dispatch and the loop weights $\alpha$ (§7.4a.7) are unchanged. Components are therefore reported only together with
the reference bus; totals are reference-free (cf. Cheng & Overbye 2005 for reference-independent variants; not adopted).

**Congestion rent identity** (per island-hour): from $\pi=\lambda\mathbf 1-H^\top\mu$, $\sum_{n\in i}\text{inj}_n=0$ and $f=H\,\text{inj}$:
$$\sum_n \pi_{n,p,t}\,(-\text{inj}_{n,p,t}) = \sum_l \mu_{l,p,t}\,f_{l,p,t}\quad(\$/\text{h};\ \ge0).$$
Annual merchandising surplus $=\sum_p w_p\sum_t\sum_l\mu f$ (T4 is the two-bus transport case of the same identity).
With DC links (F-0.4) the identity holds per **rent component** and gains $\sum_k\mu_kf_k$ (§7.4a.12).

#### 7.4a.6 Health checks under `dcpf` (emitted only when `tx.model = dcpf`)
Recomputations use the **case data** route of `capex.audit.network` (§7.4a.10), never the LP matrix (same principle as
`storage.soc_recompute`, §3 check 8). Family `network` unless noted. Tolerances are new keys of case.yaml `tolerances`,
present only under `dcpf` (so the `tolerances` fingerprint component is unchanged under `transport`).
| `check_id` | Value | Pass (tolerance key, default) |
|---|---|---|
| `kvl.recompute` | $\max_{l\in\mathcal L^{AC},p,t}\lvert f - b_l^{case}(\theta_o-\theta_e)\rvert$ MW (DC links skipped), $\theta$ from output `angles` (angle form: LP $\theta$; PTDF form: recomputed, see `angles`) | audit profile (§3): `exact` ≤ `kvl_residual_mw` = 1e-6; `standard` warn > 1e-3, fail > 1e-1 |
| `ptdf.recompute` | $\max_{l\in\mathcal L^{AC}}\lvert f - f^{rc}\rvert$ MW; $f^{rc}$: solve $B^i_{red}\theta=\text{inj}^{AC}$ (case $b$, solved inj **plus the solved DC flows at their end buses**, `numpy.linalg.solve`, no PTDF matrix), $f^{rc}_l=b_l(\theta_o-\theta_e)$ | as `kvl.recompute` |
| `lmp.decomposition` | $\max_{n,p,t}\lvert \pi_n - (\lambda_{i(n)} - \sum_l H^{case}_{l,n}\mu_l)\rvert$ \$/MWh | ≤ `lmp_decomposition_usd_mwh` = 1e-6 |
| `congestion_rent` | $\max_{C,p,t}\lvert\sum_{n\in C}\pi(-\text{inj})-\sum_{l\in C}\mu f\rvert / \max(1,\sum_{n\in C}\lvert\pi\,\text{inj}\rvert,\sum_{l\in C}\lvert\mu f\rvert)$ per **rent component** $C$-hour (F-0.4, §7.4a.12; $l$ over AC lines and DC links of $C$; with no DC link $C$ = island, amendment 2: residuals of two components must not cancel; F-0.7 amdt 2, DECISIONS 99: the denominator is the gross size of the terms, so an uncongested hour, $\sum\mu f\approx0$, is judged against round-off of $\sum\lvert\pi\,\text{inj}\rvert$, not against 1 \$/h) | ≤ `congestion_rent_rel` = 1e-7 |
| `dcpf.line_duals` | (F-0.4: AC lines and DC links; at a rating the sign is that of the active bound, $\mu\ge0$ forward, $\le0$ reverse) max of $\lvert\mu_l\rvert$ over line-hours with $\lvert f\rvert < F_l - $ `binding_slack` (all hours of unlimited lines) and of $\max(0,-\mu_l\,\mathrm{sgn} f_l)$ at a rating | ≤ `line_dual_usd_mwh` = 1e-6 |
| `dcpf.islands` | count of violations: per island-hour exactly one **active** reference row — angle: a `ref_angle` row with lo = hi = 0 whose only nonzero is on $\theta_{n_0(i)}$, and $\lvert\theta_{n_0}\rvert\le10^{-9}$; PTDF: one `bal_sys` row with lo = hi $=\sum_{n\in i}D$; island count from case data. `detail` = e.g. `2 islands: i1 ref A; i2 ref C` | = 0 |
| `price_setter.loop_alpha` (family `price_setter`) | max over `CONGESTION_LOOP` bus-hours with weights of $\max(\lvert\sum_m\alpha_{n,m}-1\rvert, \lvert\pi_n-\sum_m\alpha_{n,m}c_m\rvert)$ | ≤ `loop_alpha` = 1e-6 |
| `price_setter.loop_interval` (F-0.4, S2; family `price_setter`) | count over case-(c) bus-hours of: interval solves that end in a failed status (§7.4a.7 status map, incl. a solved point that violates a row), plus bus-hours with $\pi_n\notin[\text{lo}-tol_\pi,\text{hi}+tol_\pi]$ (count unit: §7.4a.7, amendment 1). `detail` notes `storage rows conditional on solved v` when any storage row was used | = 0 (no tolerance key) |

MW-check thresholds (F-0.4, S3, closes F3-3): `kvl.recompute` and `ptdf.recompute` follow the case's **audit profile** (§3,
after check 8), as `balance` and `storage.soc_recompute` do; every Gate 3 case is `exact` (key absent). The row
`price_setter.loop_interval` is written only under `dcpf`; on a case with no case-(c) bus-hour its value is 0 and its
detail empty. It is new in F-0.4, so P5a–P5f golden comparisons skip this one row (it does not exist in the Gate 3 golden).
Gate 1 checks under `dcpf`: `balance` = nodal KCL recomputed from the primal ($\text{inj}_n - \sum_l a_{l,n}f_l$, both
forms; `zone_hourly.bal_residual_mw` likewise); `strong_duality`, `comp_slack`, `dual_sign` cover the new families with the
signs above; `price_setter.link_inconsistent` is reported with value 0 and detail `n/a under dcpf (see lmp.decomposition,
dcpf.line_duals)` **when the run has no DC link** (bytes as F-0.3). With DC links (F-0.4) it is evaluated on the DC links
only, by the §4 Step 0 rule (a DC link-hour with $\lvert\pi_{e(k)}-\pi_{o(k)}\rvert>tol_\pi$ must sit at the limit in the
low→high price direction with $\lvert\mu_k-(\pi_{e(k)}-\pi_{o(k)})\rvert\le tol_\pi$); value = count of flagged DC link-hours,
detail `DC links only under dcpf (AC lines: see lmp.decomposition, dcpf.line_duals)`. Conditioning (§6.2) unchanged;
`pjm5` must give no `warn`.

#### 7.4a.7 Price-setter under `dcpf` (replaces §4 Step 0 for congested islands)
Loop flow makes $\Delta\pi\ne0$ on unconstrained lines, so §4's price islands do not apply. Per island-hour $(i,p,t)$:
**congested** iff some line of $i$ has $\lvert\mu_l\rvert>tol_\pi$. (Amendment 2:) a line's $tol_\pi$ is the larger §4 $tol_\pi$ of
its two end buses; a line has no $K_r$, so its $tol_q$ is `tol_q_abs_mw` ($10^{-3}$ MW).
- **Uncongested island-hour:** §4 Steps 1–2 unchanged with island := electrical island $i$ (all its LMPs are equal).
- **Congested island-hour**, per bus $n$, first match wins (all matches recorded): (1) the local classes of §4 in order
  (`VOLL`, `BLACKOUT`, `MARGINAL_UNIT`, `STORAGE_DIS`, `STORAGE_CH`, `TIE_AT_BOUND`), evaluated on resources and unserved
  energy **at bus $n$ only**; (2) `CONGESTION_LOOP` (below); (3) `CAPACITY_RENT` with island := $\{n\}$; (4) `UNEXPLAINED`.

**`CONGESTION_LOOP`.** Marginal set $\mathcal M_i$: every resource (or unserved energy) at any bus of $i$ that meets a
local class condition (1) at its own bus **and passes that class's price check** (amendment 2), with cost $c_m$ = that
class's setter cost (§4 Outputs; `TIE_AT_BOUND` units included, which handles primal degeneracy). **F-0.4 amendment 1:
a `TIE_AT_BOUND` unit joins $\mathcal M_i$ only at an exact tie**, $\lvert\pi_{m}-c_m\rvert\le\varepsilon_{tie}$ with
$\varepsilon_{tie}=10^{-7}$ \$/MWh (a fixed constant like the SVD cutoff, not a tolerance key). Reason: interior units,
partial unserved energy and storage that passes its class check satisfy $\pi_m=c_m$ by stationarity (to solver
precision), but `TIE_AT_BOUND` is a §4 label with the $tol_\pi$ band; a unit at a bound with $0<\lvert\pi_m-c_m\rvert\le
tol_\pi$ has a nonzero reduced cost, is not marginal, and its row would make $\Phi z=c_{\mathcal B}$ inconsistent (R4-NX,
p063 t66–67: `321_cc_1` at 0 MW, $c_m-\pi_m=3.6\times10^{-3}$, case (b) least squares gave
$\lvert\pi_n-\sum\alpha c\rvert=2.4\times10^{-3}$ > `loop_alpha`). Such a unit keeps its bus-local `TIE_AT_BOUND` class and
enters case (c) only as a bound row. **`BLACKOUT` is excluded** (amendment 2): at a total-blackout bus $\pi_m=\text{VOLL}+\mu^{use}_m$ is not a known cost; it enters case (c) as a
bound $\pi_m\ge\text{VOLL}$. Binding set $\mathcal K_i$: AC lines of $i$ with $\lvert f\rvert\ge F_l-tol_q$ and
$\lvert\mu_l\rvert>\varepsilon_\mu$, $\varepsilon_\mu=10^{-7}$ \$/MWh (**F-0.8 amendment 4**, DECISIONS 113; was $tol_\pi$: a line
at its limit with $0<\lvert\mu_l\rvert\le tol_\pi$ was left out of $\phi$, so $\pi_n=\lambda-\sum_{\mathcal K}H_{l,n}\mu_l$ failed by up to
$\lvert H\mu\rvert$ — `rts_gmlc_x_nodal` X(12) p009 t21, `ac_c11` $\mu=6.3\times10^{-3}$, `loop_alpha` 7.7e-3 and one `UNEXPLAINED` bus-hour;
$\varepsilon_\mu$ is a fixed constant like $\varepsilon_{tie}$, not a tolerance key). The **congested** test above keeps $tol_\pi$; `binding_links`
of every row of a congested component-hour is this $\mathcal K_i$ (plus DC links per §7.4a.12). Marginal buses $\mathcal B$ = distinct buses of $\mathcal M_i$, $c_b$ = mean of $c_m$ at $b$. With
$\phi_n := [\,1,\ -H_{\mathcal K,n}^\top\,]$ ($1\times(1+|\mathcal K|)$, any reference bus) and $\Phi$ the matrix with rows $\phi_b$, $b\in\mathcal B$:
the marginal units impose $\Phi\,[\lambda;\mu_{\mathcal K}] = c_{\mathcal B}$, and
$$\alpha_n^\top = \phi_n\,\Phi^{+}\quad(\text{Moore–Penrose; } =\phi_n\Phi^{-1}\text{ when square}),\qquad \pi_n = \sum_{b\in\mathcal B}\alpha_{n,b}c_b,$$
$\alpha_{n,b}$ split equally among the units at $b$ gives $\alpha_{n,m}$. $r=\operatorname{rank}\Phi$ by SVD (singular values
$\le10^{-9}\sigma_{max}$ count as 0). Three cases:
| Case | Condition | Weights | Price check | Sub-tag |
|---|---|---|---|---|
| (a) unique | $\lvert\mathcal B\rvert = \lvert\mathcal K\rvert+1 = r$ | $\alpha_n=\phi_n\Phi^{-1}$ | $\lvert\pi_n-\sum\alpha c\rvert\le tol_\pi$ | – |
| (b) weights non-unique | $r=\lvert\mathcal K\rvert+1<\lvert\mathcal B\rvert$ | min-norm $\phi_n\Phi^+$ | same | `DEGENERATE` (`price_lo`=`price_hi`) |
| (c) not computable | $r<\lvert\mathcal K\rvert+1$ (some $\mu$ not pinned by marginal costs) | none | $\pi_n\in[\text{lo}-tol_\pi,\text{hi}+tol_\pi]$ | `DEGENERATE` with interval |

In (a)–(b) $\Phi$ has full column rank, so $\alpha_n^\top\Phi=\phi_n$; its first column gives **$\sum_m\alpha_{n,m}=1$**. Weights are
**not** convex: $\alpha$ may be $<0$ or $>1$. They are **reference-bus invariant** ($\phi$ changes by a column operation).
For $n\in\mathcal B$, (a) gives $\alpha_n=e_n$, consistent with `MARGINAL_UNIT`. Interval in (c): min and max of
$\lambda-\sum_{l\in\mathcal K}H_{l,n}\mu_l$ over $(\lambda,\mu_{\mathcal K})$ subject to $\Phi[\lambda;\mu]=c_{\mathcal B}$, $\mu_l\,\mathrm{sgn}f_l\ge0$, and for every
resource at a bound at bus $m$ of $i$: $\pi_m(\lambda,\mu)\ge c_r$ at its upper bound, $\le c_r$ at zero (unserved at 0
with $D>0$: $\le$ VOLL; unserved at $D$: $\ge$ VOLL) — a tiny LP solved through the solver adapter; unbounded sides are
$\pm\infty$. (F-0.4 amendment 1:) these resource and unserved-energy rows are **exact** (not relaxed): they hold at the
solved point by dual feasibility of the basic optimum, to the solver's dual tolerance ($\ll tol_\pi$); only the S2 storage
rows below carry the $tol_\pi$ relaxation, because $v$ enters them through the `st_soc` dual chain. Case (c) is not expected in Gate 3 (no candidates, no storage); P5a–P5e are case (a). (The Gate 3 limit
"storage at a bound adds no row" of amendment 2 is replaced by S2 below.)

**Storage rows in the interval LP (F-0.4, S2; closes F3-9).** Each storage unit $r$ at bus $m$ of the island that is
**not** in $\mathcal M_i$ and has $P_r>tol_q$ adds one inequality, using the §4 setter costs at the **solved** water value
$v_{r,p,t}$ (§3): $c^d_r=VOM_r+v_{r,p,t}/\eta^d_r$, $c^c_r=\eta^c_rv_{r,p,t}$. States are read from the unscaled primal:
| State | Condition | Row | From stationarity (§3) |
|---|---|---|---|
| idle | $c\le tol_q$ and $d\le tol_q$ | $c^c_r-tol_\pi\le\pi_m(\lambda,\mu)\le c^d_r+tol_\pi$ (two-sided) | $s_c\ge0$, $s_d\ge0$, `st_pwr` slack ($\rho^P=0$) |
| discharging at the `st_pwr` limit | $d\ge P_r-tol_q$ | $\pi_m(\lambda,\mu)\ge c^d_r-tol_\pi$ | $\pi=c^d+\rho^P$, $\rho^P\ge0$ |
| charging at the `st_pwr` limit | $c\ge P_r-tol_q$ | $\pi_m(\lambda,\mu)\le c^c_r+tol_\pi$ | $\pi=c^c-\rho^P$ |
| any other state (interior but failing its class check; simultaneous $c,d>tol_q$ below the limit) | – | no row | (interval only wider) |
$\pi_m(\lambda,\mu)=\lambda_{i(m)}-\sum_{l\in\mathcal K}H_{l,m}\mu_l$ as above. Storage at $P_r\le tol_q$ is dual-degenerate (§3 check 7)
and adds no row. The interval is therefore **conditional on $v$** (the solved `st_soc` duals are taken as given, not
re-optimised), which `detail` of `price_setter.loop_interval` states. It is narrower than the F-0.3 interval and no longer
"only wider", but it cannot give a false fail: the solved $(\lambda,\mu_{\mathcal K})$ satisfies every row by stationarity of
$c$, $d$ (up to the $tol_\pi$ relaxation). Storage that meets `STORAGE_DIS`/`STORAGE_CH` and passes its price check is in
$\mathcal M_i$ as in F-0.3 and adds no S2 row.

**Interval-LP solves and status (F-0.4, closes F3-13).** The min and the max are two LPs through the solver adapter. First
the solved point $(\lambda_i,\mu_{\mathcal K})$ (λ = LMP at $n_0(i)$, μ from `flows`) is checked against every row at $tol_\pi$;
a violation counts as one failed solve (it means the case-(c) system is mis-built, e.g. mutation M13). The adapter maps
the solver status to an enum, per side:
| Adapter status | Side value |
|---|---|
| `OPTIMAL` | the objective value |
| `UNBOUNDED`, `UNBOUNDED_OR_INFEASIBLE` | $-\infty$ (min) / $+\infty$ (max) — the LP is feasible (the solved point passed), so the second status can only mean unbounded |
| anything else (`INFEASIBLE`, time/iteration limit, error), or a side value that is NaN after the map | failed solve: counted in `price_setter.loop_interval`; side value written as the empty cell, never NaN; the bus-hour fails the `CONGESTION_LOOP` price check, so (amendment 1, §4 Step 2) `primary_class` = `UNEXPLAINED`, `flags` ⊇ `UNEXPLAINED`, `all_classes` still lists `CONGESTION_LOOP` |
A bus-hour with $\pi_n\notin[\text{lo}-tol_\pi,\text{hi}+tol_\pi]$ is `UNEXPLAINED` (§4 Step 2) and also counted.
(Amendment 1) Count unit: each case-(c) bus-hour adds its number of failed sides (0, 1 or 2; a solved point that violates
a row fails both sides of every bus-hour of that component-hour), plus 1 if both sides are valid and $\pi_n$ is outside.
Only pass (= 0) vs fail is judged; the count is diagnostic.

**DC links (F-0.4):** with `dc` rows the island-hour above becomes the **price component**-hour and $\phi_n$ gains one
λ-column per island of the component; see §7.4a.12 (with no DC link it is exactly the text above).

Outputs per `CONGESTION_LOOP` row of `price_setter` (list order per §4 "List cells"): `setter_ids` = ids of $\mathcal M_i$;
`setter_zone` = buses $\mathcal B$; `setter_cost` = $\sum\alpha c$ (case (c): `price_lo`); `residual` = $\pi-$`setter_cost`; `binding_links` =
$\mathcal K_i$; `flags` ⊇ `CONGESTED` (+ `IMPORT`, since $n\notin\mathcal B$; + `DEGENERATE` in (b), (c)); `price_lo`/`price_hi` =
setter_cost in (a)–(b), the interval in (c); weights in table `price_setter_loop` (§7.4a.8). Local-class rows in a
congested island also carry `binding_links` = $\mathcal K_i$ and `CONGESTED`. `price_setter_summary` splits a loop
bus-hour equally among $\mathcal M_i$ (count-based, as ties in §4); $\alpha$-weighted fuel contributions are read from
`price_setter_loop`. **Example (P5a, from the independent route):** $\mathcal M=\{$solitude (C, 30), brighton (E, 10)$\}$,
$\mathcal K=\{$`de`$\}$, case (a); $(\alpha_{\cdot,\text{solitude}},\alpha_{\cdot,\text{brighton}})$ = A (0.348868, 0.651132), B (0.819223, 0.180777),
D (1.497137, −0.497137), the same for every reference bus.

#### 7.4a.8 Outputs (only under `dcpf`; key columns as the Gate-2 code writes the mirrored table)
| Table | Key | Columns |
|---|---|---|
| `zone_hourly` (extended) | `zone, period, t` | Gate 1 columns + `lmp_energy_usd_mwh` ($\lambda_{i(n)}$), `lmp_congestion_usd_mwh` ($-\sum_l H_{l,n}\mu_l$), `lmp_loss_usd_mwh` (0), `island_id`, `ref_zone` |
| `flows` (unchanged columns) | `link, period, t` | `flow_mw` ($f$, + = `zone_from`→`zone_to`), `congestion_rent_usd_mwh` (= $\mu_l$, signed as §7.4a.5), `at_bound` |
| `angles` (new) | `zone, period, t` | `theta_rad`, `island_id`, `is_ref`; PTDF form: $\theta$ recomputed by the audit route (`theta_source` = `recomputed`; angle form `lp`) |
| `price_setter_loop` (new) | `zone, period_id, t, resource_id` | `alpha` (–), `cost_usd_mwh` ($c_m$), `setter_zone`, `case` (`unique` \| `weights_nonunique`); no rows for case (c) |
| `islands` (new) | `zone` | `island_id`, `ref_zone` |
| `health` | `check_id` | rows of §7.4a.6; `family` adds `network` |

#### 7.4a.9 Equivalence under `transport` and versioning
With `tx.model` absent or `transport`: the LP (rows, columns, matrix, bounds, costs), every output table, column and
health check are those of F-0.2; `reactance_pu`/`base_mva` are type-checked only and never used. **Identity test (Gate 1
fingerprint identity):** for T1–T4, canonical outputs (§8.10) are byte-identical (§8.10a) to golden Gate-2 outputs after deleting
from `assumptions.md` the lines starting `- run_id: ` and `- fingerprint: `; fingerprint components are equal except
`formulation_version`, `git_commit`, `dirty_diff_hash`, environment entries (`python`, `packages`, `solver.version`) if the
environment differs, and — only when the key is written explicitly — `config.switches["tx.model"]`. Golden files:
`tests/golden/gate2/<case>/` (canonical outputs + `components.json`), generated once by the verifier from `main` at the
Gate-2 merge commit, recorded in `tests/golden/gate2/SOURCE.txt`. The loader accepts case `formulation_version` ∈
{`F-0.2`, `F-0.3`, `F-0.4`, `F-0.5`} (each a superset of the previous); `tx.model = dcpf` requires `F-0.3`, `F-0.4` or `F-0.5`. **F-0.4
inputs** — a `link_type` column in `links.csv`, the switch `tx.dc_links`, the top-level key `audit_profile` — require
`F-0.4` or `F-0.5` (`DataError` below that, naming the input). T1–T4 `case.yaml` stay `F-0.2`, `pjm5` stays `F-0.3`; the code's
`capex.FORMULATION_VERSION` becomes `F-0.4`, so every fingerprint changes once (as DECISIONS 52(2)) while canonical
outputs stay identical. Gate 4 golden identity for `pjm5` (P5a–P5f, and H1d) compares against the Gate 3 outputs by the
§8.10a rule after removing the one health row new in F-0.4 (`price_setter.loop_interval`, §7.4a.6).
**F-0.5 (DECISIONS 64):** the loader also accepts `F-0.5`; the F-0.5 inputs of §7.1.11 (`ts.*`, `storage.inter_period`,
`rep_kind = remainder`) require it. `capex.FORMULATION_VERSION` becomes `F-0.5` in the builder commit that first accepts an
F-0.5 case, so every fingerprint changes once again while canonical outputs of F-0.2–F-0.4 cases stay identical (A10).

#### 7.4a.10 Audit hooks and mutation points (M7–M10)
Builder-side network code lives in `capex/network.py`: `susceptance_mw_rad(case) -> ndarray (L,)`, `islands(case)`,
`ptdf(case, islands) -> ndarray (L,N)`. The audit's case-data route lives in `capex/audit/network.py` and **must not import
`capex.network`** (verifier static check, as §5.1). Mutations inject faults into the LP or the adapter only; each must
make at least one check FAIL (not raise), with a control run and a vacuity guard as in Gate 1:
| ID | Hook | Fault | Expected to fail (any of) |
|---|---|---|---|
| M7 | patch `capex.network.susceptance_mw_rad` | $b_{ab}\leftarrow b_{ab}/1.01$ (reactance ×1.01; LP only, both forms) | `kvl.recompute`, `ptdf.recompute` |
| M8 | wrap `capex.run.build_lp` | negate both $\theta$ coefficients of `kvl[ab,p1,t1]` in `lp.a` | `kvl.recompute`, `ptdf.recompute` |
| M9 | wrap `capex.run.build_lp` | set `row_lo`/`row_hi` of `ref_angle[i1,p1,t1]` to $-\infty/+\infty$ (row dropped; angles free) | `dcpf.islands` |
| M10 | wrap `capex.solver.HighsSolver.solve` | negate `col_dual` of `flow[de,p1,t1]` (guard: nonzero) | `dual_sign`, `dcpf.line_duals`, `lmp.decomposition`, `congestion_rent` |

`ab` carries ≈250 MW in P5a, so M7/M8 move its residual far above 1e-6 MW.

F-0.4 mutation points (gate-4.md §4; M11/M12 are reserved for `ra.prm`):
| ID | Hook | Fault | Expected to fail (any of) |
|---|---|---|---|
| M13 | patch the S2 row builder `capex.audit.loopsetter._storage_bounds` (returns `list[capex.audit.loop.Bound]`), or wrap `capex.audit.loop.interval` downstream of it | flip the sense of one storage row (≥ ↔ ≤) | `price_setter.loop_interval` |
| M14 | wrap `capex.run.build_lp` | give DC link $k$ a `kvl` row with $x=0.01$ pu | `price_setter.link_inconsistent` (DC) |
| M15 | wrap `capex.run.build_lp` (PTDF form) | drop the $-(H_{l,e(k)}-H_{l,o(k)})f_k$ terms from `ptdf_flow` | `ptdf.recompute` |
| M16 | patch the adapter status map `capex.audit.loop.side_value(status, objective, sense)`, or wrap `capex.audit.loop.interval` and replace its $\pm\infty$ sides by NaN (equivalent) | map `UNBOUNDED_OR_INFEASIBLE` to NaN | `price_setter.loop_interval` (never a silent `UNEXPLAINED`) |
(Amendment 1: hook names as the G4-4 code; a hook that moves must keep these names or the spec changes in the same commit.)

#### 7.4a.11 Resolutions of the `SPEC-GAP` notes in `tests/draft/test_pjm5bus.py`
| Gap | Resolution |
|---|---|
| config keys | `switches`: `tx.model`, `tx.dcpf_form` (`angle`\|`ptdf`), `tx.ref_bus` (zone id); per-hour load factors are not a key: write `load.csv` `demand_mw` per `t` |
| `pjm5` links rating / ids | `ntc_fwd_mw` = `ntc_rev_mw` = rating, blank = unlimited; ids: zones `A`–`E`; links `ab, ad, ae, bc, cd, de` (from→to as case5); resources `alta, park_city, solitude, sundance, brighton` (Li & Bo names recorded in `basis`) |
| bus LMP table | `zone_hourly`, key `zone, period, t`, column `lmp_usd_mwh` |
| line flows + μ | `flows`, key `link, period, t`, `flow_mw`, μ in `congestion_rent_usd_mwh` (signed; D–E: $f=-240$, $\mu\approx-62.32$) |
| dispatch | `dispatch`, key `resource, period, t`, column `g_mw` |
| μ sign | $\mu=-s_f/w$; $\mu f\ge0$; $\pi_n=\lambda_{ref}-\sum_l H_{l,n}\mu_l$ (§7.4a.5) |
| energy / congestion components | `zone_hourly.lmp_energy_usd_mwh`, `lmp_congestion_usd_mwh` (+ `lmp_loss_usd_mwh` = 0) |
| bus angles | table `angles`, column `theta_rad` |
| check ids | `kvl.recompute`, `ptdf.recompute`, `lmp.decomposition`, `congestion_rent`, `dcpf.line_duals`, `dcpf.islands`, `price_setter.loop_alpha` |
| α exposure | long table `price_setter_loop` (`alpha` per `resource_id`), not a dict column |
| setter column (P5d) | `price_setter.setter_ids` (= `solitude`) |
| $tol_\pi$ for α | class check uses §4 $tol_\pi$; `price_setter.loop_alpha` asserts ≤ 1e-6 (so the draft's 1e-6 is spec) |
| $D_y$ | `pjm5` `model_year: 2025` ⇒ $D_y=365$, $w=121.\overline6$; annual $Z$ = hourly cost × 24 × 365 |
| islands fixture | `pjm5` minus links `ad, bc, de`: islands {A,B,E} (ref A) and {C,D} (ref C); `dcpf.islands` pass with 2 `ref_angle` rows per hour; LMP 10 (brighton `MARGINAL_UNIT`) and 40 (sundance `MARGINAL_UNIT`, solitude at 520); 25,800 \$/h |
| ranged rows under PTDF | none written (flow limits stay column bounds); test asserts no row with $-\infty<$lo$<$hi$<\infty$ |
| Gate-1 identity | §7.4a.9 (canonical outputs vs `tests/golden/gate2/`, masked fields) |
| mutation hooks / M9 | §7.4a.10; M9 must be caught by `dcpf.islands` (fail), not by an exception |
| expected classes (P5e) | derive with the §7.4a.7 order: local classes incl. `TIE_AT_BOUND` before `CONGESTION_LOOP`; uncongested hours use the island rule |

⚠ Accuracy: DC flow ignores losses (≈2–3 % of load in PJM; no loss component until a loss gate), reactive power and
voltage limits; for zonal runs, zone-to-zone "reactances" are equivalents and loop flows between zones are only
indicative. Zonal PJM runs keep `transport` unless Gate 10 (zonal transmission) shows `dcpf` improves the scoreboard
(complexity-ledger row `tx.model`).

#### 7.4a.12 Controllable DC links (F-0.4, S1; DECISIONS 55(3), 56) — sub-switch `tx.dc_links`
Block shape follows the draft feature-block contract (docs/drafts/architecture-spec.md §A, A1–A10) as a checklist only;
that contract is not adopted by this section.
- **Switch (A1).** `tx.dc_links` ∈ {`controllable`, `exclude`}, valid only under `tx.model: dcpf` (load error otherwise).
  **Absent = `controllable`** — a deviation from A1's "off is default" (owner, DECISIONS 55(3)): the block is activated by
  data (`dc` rows), it is inert on every earlier case (none has a `dc` row), and silently dropping links the user supplied
  would contradict the strict-input rule (DECISIONS 51(a)). `exclude` is the ablation: after validation the loader drops
  every `dc` row (and its `provenance_cells` overrides) before anything downstream (LP, audit, outputs, assumptions
  book), so the run equals the same case without those rows; the dropped ids are listed in `run.json` `excluded_links`
  (non-canonical). Under `transport`, `link_type` is validated but ignored: a `dc` row is an ordinary transport link and
  transport outputs are identical to the same case with `link_type` blank.
- **Inputs (A2).** `links.csv` `link_type` ∈ {`ac`, `dc`}, blank or column absent = `ac` (data-schema §3.2, rule 11).
  A `dc` row has blank `reactance_pu` and `base_mva`; `ntc_fwd_mw` $=F^+_k$ and `ntc_rev_mw` $=F^-_k$ may differ; each is
  $>0$ or blank ($=+\infty$); 0 in either direction is a `DataError` (delete the row to open the link). Losses are not
  modelled: a source resistance (RTS-GMLC DC1 `R Line`) is ignored and the assumptions book says so.
- **Sets.** $\mathcal L=\mathcal L^{AC}\cup\mathcal L^{DC}$, $k\in\mathcal L^{DC}$ with $o(k)$, $e(k)$. Islands $\mathcal I$ are the
  components of $(\mathcal N,\mathcal L^{AC})$ (§7.4a.2); a DC link may join two islands or lie inside one (RTS 113–316).
  **Rent components** $\mathcal C$: components of the graph (islands, all DC links). **Price components** $\mathcal C^\pi_{p,t}$:
  components of (islands, DC links strictly inside their limits, i.e. $-F^-_k+tol_q<f_k<F^+_k-tol_q$), per hour.
- **Variables (A3).** None new: $k$ is a `flow` column, $-F^-_k\le f_{k,p,t}\le F^+_k$ (bounds `flow_lb`/`flow_ub`), zero cost.
- **Rows (A4), hook H1 only.** Angle form: `bal` carries $+f_k$ at $e(k)$ and $-f_k$ at $o(k)$ exactly as a transport
  link; **no `kvl` row**. PTDF form: `bal_sys[i]` gains $\sum_{k:e(k)\in i}f_k-\sum_{k:o(k)\in i}f_k$, and `ptdf_flow[l]`
  ($l\in\mathcal L^{AC}$) gains $-(H_{l,e(k)}-H_{l,o(k)})f_k$ ($H_{l,n}=0$ for $n\notin i(l)$). Size: $|\mathcal L^{DC}|$ columns
  per hour, no rows; PTDF nonzeros $\le|\mathcal L^{DC}|(2+2|\mathcal L^{AC}|)$ per hour. Both forms keep the same feasible set.
- **Objective (A5).** No term (lossless, no hurdle until Gate 10).
- **Duals (A6).** Stationarity of $f_k$: angle $s_f=y^{bal}_{o(k)}-y^{bal}_{e(k)}$; PTDF the same in terms of $\pi$. Hence
  $\mu_k:=-s_f/w_p=\pi_{e(k)}-\pi_{o(k)}$, signed as §7.4a.5 ($>0$ at $F^+$, $<0$ at $F^-$, $\mu_kf_k\ge0$), nonzero only at
  a limit; output in `flows.congestion_rent_usd_mwh`. The decomposition $\pi_n=\lambda_{i(n)}-\sum_{l\in\mathcal L^{AC}}H_{l,n}\mu_l$ is
  unchanged ($\mu_k$ does not enter it; it shows up as $\lambda_i\ne\lambda_{i'}$ across a binding inter-island link, or as
  AC congestion components inside an island).
- **Congestion rent.** Per rent component $C$ and hour, with inj the resource injection (excludes DC flows):
  $$\sum_{n\in C}\pi_n(-\text{inj}_n)=\sum_{l\in\mathcal L^{AC}\cap C}\mu_lf_l+\sum_{k\in\mathcal L^{DC}\cap C}\mu_kf_k\qquad(\$/\text{h}),$$
  from $\sum_{n\in i}\text{inj}^{AC}_n=0$ per island and $\mu_k=\pi_{e(k)}-\pi_{o(k)}$. With no DC link it is the F-0.3 identity.
- **Health checks (A7).** Case-data recomputation: `ptdf.recompute` adds the solved DC flows to the injections;
  `kvl.recompute` skips DC links; `congestion_rent` per rent component; `dcpf.line_duals` covers DC links;
  `price_setter.link_inconsistent` is evaluated on DC links (§7.4a.6). `balance` (nodal KCL) includes DC flows like
  any link.
- **Price-setter (A8).** No new class. Per **price component**-hour $(C^\pi,p,t)$: congested iff some AC line of $C^\pi$
  has $\lvert\mu_l\rvert>tol_\pi$. Uncongested: §4 Steps 1–2 with island := $C^\pi$ (all its LMPs are equal). Congested:
  §7.4a.7 with unknowns one $\lambda_i$ per island of $C^\pi$ and $\mu_{\mathcal K}$ (binding AC lines of $C^\pi$),
  $\phi_n=[\,e^\top_{i(n)},\ -H^\top_{\mathcal K,n}\,]$ ($e_{i}$ = unit vector over the islands of $C^\pi$), and
  $\hat\Phi$ = rows $\phi_b$, $b\in\mathcal B$ (RHS $c_b$), plus rows $\phi_{e(k)}-\phi_{o(k)}$ (RHS 0) for each free DC link
  $k\in\mathcal D^{free}$ of $C^\pi$. Cases (a)/(b)/(c) compare $|\mathcal B|+|\mathcal D^{free}|$ (rows) and $r=\operatorname{rank}\hat\Phi$ with
  #islands$(C^\pi)+|\mathcal K|$ (columns); $\alpha_n^\top=\phi_n\hat\Phi^{+}$ and $\pi_n=\sum_b\alpha_{n,b}c_b$ (free-DC rows have RHS 0,
  so their weights carry no cost and are not written to `price_setter_loop`). Summing the island columns gives
  $\sum_b\alpha_{n,b}=1$, so `price_setter.loop_alpha` is unchanged. The case-(c) interval LP adds the free-DC equalities;
  a DC link at a limit is not a row (it separates price components). `binding_links` = $\mathcal K$ plus every DC link at a
  limit with $\lvert\mu_k\rvert>tol_\pi$ and an end in $C^\pi$ (`links.csv` order); such a link adds flag `CONGESTED`.
- **Outputs, audit, mutation (A9).** No new table: DC links appear in `flows` like any link (`at_bound` per $F^\pm_k$);
  `islands`/`angles` unchanged (AC islands). Audit hook §8.12 reads rent per rent component. Mutations M14, M15 (§7.4a.10).
- **Identity (A10).** No `dc` row, or `exclude`: LP and canonical outputs as F-0.3 (H1d vs P5a golden, §7.4a.9 rule).
- ⚠ Accuracy: lossless (≈1–3% loss on long HVDC is ignored), no ramp or setpoint-schedule limits; a merchant link
  dispatched on price spreads is the right analogue for PJM controllable ties (verify per tie), not for scheduled
  interchange, which is a fixed injection (`imports.csv`, Gate 12).

#### 7.4a.13 Resolutions of the G4-3 `SPEC-GAP` notes (F-0.4 amendment 1, DECISIONS 60; gate-4.md §4 tests)
gate-4.md stays frozen; where a §4 row is worded so it cannot test what it names, the test below is the reading of it.
| Gap (test file note) | Resolution |
|---|---|
| 1 S2 relaxation only on storage rows | Correct reading: resource/unserved bound rows exact, S2 rows relaxed by $tol_\pi$, solved-point pre-check and final $\pi$ test at $tol_\pi$ (§7.4a.7, amendment 1) |
| 2 U1 θ label | `duals_raw` label `theta` (\$/rad-yr), rows only where nonzero (§6.1, DECISIONS 58); `ref_angle` rows as every row family. U1 reads label `theta` and the `ref_angle` slack |
| 3 S2b case (c) not reachable | In a **basic** optimum every hourly price is pinned by basic columns. Case (c) arises only if a pinning column is outside $\mathcal M_i$: (i) an interior build $x$ (annual zero-profit row; `INVESTMENT_MARGIN`), (ii) storage `ch`/`dis` basic but failing its class condition (at the `st_pwr` limit with a degenerate basic slack; basic at 0 while idle; simultaneous $c,d>0$), (iii) a degenerate basic `use` at 0 or $D$. A fixed fleet with no storage cannot reach it, whatever the vertex. Constructive S2b fixture: `pjm5` (congested) + one candidate with $0<x<x^{max}$ in the congested island, run so the candidate sits at its cap with $\rho>tol_\pi$ in some hour, + storage at bus D at a bound in that hour. A hook-level test of `_storage_bounds` + `capex.audit.loop.interval` against the independent interval LP on a hand-built rank-deficient system is an equivalent test of the S2 row semantics. Which one Gate 4 requires is an owner ruling (G4-8) |
| 4 H1b no binding AC line | H1b = (i) the stated ±500 MW case: one price everywhere, UNEXPLAINED 0; plus (ii) a free DC link inside the congested `pjm5` island (C–D), where the free-DC row enters $\hat\Phi$ and α. (ii) is what "the free-DC row enters α" means |
| 5 H1c "free: one price" | The free variant needs a DC rating ≥ 510 MW and `ab` unlimited (400 MW congests island {A,B,E}); the fixture's values are the reading of H1c |
| 6 H1d no Gate-3 `pjm5` golden | Golden = canonical outputs of `cases/pjm5bus` (angle and PTDF form) from `main` at the Gate-3 merge (F-0.3 code), stored once under `tests/golden/gate3/pjm5bus/{angle,ptdf}/` with `SOURCE.txt`, compared by the §7.4a.9 rule (mask `run_id`/`fingerprint` lines, drop the `price_setter.loop_interval` row). Until it exists, H1d's same-code comparison plus the published P5a numbers stands |
| 7 A1 injection mechanism | Synthetic residuals are injected at the adapter output: wrap `capex.solver.HighsSolver.solve` (the M10 hook) and shift one primal entry by δ (scaling off, so δ is MW). Every audit check reads only the unscaled primal, so this is the defined route |
| 8 M13/M16 hook names (mutation file, its "SPEC-GAP-3") | Named in §7.4a.10 (amendment 1) |

### 7.5 Clustered linear UC (Gate 11) — switches `uc.enabled`, `uc.min_updown`, `uc.ramps`
Palmintier & Webster (2014, 2016): per cluster $r$ of identical units of size $\bar P_r$, commitment
$n_{r,p,t}\in[0, K_r/\bar P_r]$ continuous, starts $s$, shutdowns $s'$:
- `uc_state`: $n_t - n_{t^-} = s_t - s'_t$; `uc_gmin/gmax`: $P^{min}_r n_t \le g_t \le A\bar P_r n_t$; `uc_cap`: $n_t \le K_r/\bar P_r$
- `uc_minup`: $\sum_{\tau=t-UT+1}^{t} s_\tau \le n_t$; `uc_mindn`: $\sum_{\tau=t-DT+1}^{t} s'_\tau \le K_r/\bar P_r - n_t$
- `uc_rampup/dn`: $g_t - g_{t^-} \le RU(n_t - s_t) + \max(P^{min},RU)s_t - P^{min}s'_t$ (and symmetric)
- cost $w_p(SC\,s_t + NL\,n_t)$. Price-setter `UC_COMMIT`: interior $n$ → $\pi = MC + NL/\bar P$ (block marginal); `RAMP` when ramp row binds.
⚠ LP relaxation understates cycling cost and min-gen inflexibility (off-peak/negative prices too high/rare);
PJM's fast-start pricing makes LP-relaxation prices a reasonable but not exact analogue.

### 7.6 Policy (Gate 12) — switches `policy.rps`, `policy.ces`, `policy.rggi`, `policy.federal_credits`
- `rps[s]` (state $s$, tier): $\sum_{r\in\text{Elig}_s}\sum_p w_p\sum_t \theta_{r,s}g_{r,p,t} + a_s \ge \kappa_s \sum_p w_p\sum_t\sum_z \beta_{s,z}D_{z,p,t}$,
  ACP slack $a_s\ge0$ at cost $P^{ACP}_s$; dual = REC price ($/MWh). $\theta$ = delivery/eligibility share, $\beta$ = state load share of zone.
- RGGI: backcast mode uses observed allowance prices as adders $MC \mathrel{+}= ER_r\,P^{CO2}_{s(r),y}$ for units in participating
  states in that year (membership by year, e.g. VA exit); forward mode optionally a cap row `co2_cap[s]` with dual = allowance price.
- Federal credits under current law: PTC as negative $MC$ term ($\Rightarrow$ negative prices possible; price-setter must allow $\pi<0$);
  ITC reduces $I$ before `annualize`. Eligibility/phase-out by tech and in-service year encoded by data lead (post-2025 law changes).
⚠ Leakage between RGGI and non-RGGI PJM states is modeled only through zonal resolution.

### 7.7 Build limits and retirements (Gate 12) — switches `build.limits`, `retire.economic`
- `build_lim[g,z]`: $\sum_{r\in \text{tech } g, z} x_r \le B_{g,z,y}$ (queue/interconnection reality; dual = value of one more MW of headroom).
- Economic retirement: $K_r = K^0_r - \text{ret}_r + x_r$, $0\le \text{ret}_r\le K^0_r - K^{keep}_r$; objective adds $GFC_r(K^0_r-\text{ret}_r)$,
  $GFC$ = going-forward cost (FOM + sustaining capex via `annualize`); retire iff rent $< GFC$.
- Announced retirements: $K^0_r=0$ from the retirement date; RMR units: $\text{ret}_r$ upper bound 0.
⚠ Single-year steady-state economics plus missing capacity revenue retire too much: `retire.economic` must stay
off until RPM (Gate 16) exists; backcasts always fix retirements.

### 7.8 Pointer (Gate 14/16)
Offer adders $MC^{offer} = MC + \alpha_{tech,season}$ (calibrated, documented, switch `calib.adders`). RPM: piecewise VRR
demand curve as stepped benefit segments with ELCC-accredited supply $\sum_r \text{ELCC}_r K_r$; dual = capacity price ($/MW-day after conversion).


### 7.9 Planning reserve margin (Gate 7; full spec F-0.8, DECISIONS 104; architecture-spec §B as approved, DECISIONS 75(1)) — `ra.prm`
Switch `ra.prm ∈ {off (default), on}`; requires case `formulation_version: F-0.8`. Off ⇒ the LP without this block exactly (A10).
Works with `my.mode` `single` (one year $y$ = case `model_year`) and `multi` (each $y\in\mathcal Y$).
**Scope (simplest first):** one PRM area per model year = the whole system; hard row, **no shortfall slack** (a priced slack is a
demand curve, Gate 16 VRR); no capacity imports, FRR, nested LDAs or endogenous ELCC.

#### 7.9.1 Parameters
| Symbol | Meaning | Source (data-schema §3.7) |
|---|---|---|
| $c(r)$ | ELCC class (`resources.elcc_class`) | required for every resource when on |
| $\varepsilon_{c,y}\in[0,1]$ | class rating, share of ICAP | `elcc.csv` (`class, year, elcc_frac` + P); a missing (class, year) is a `DataError` |
| $\hat D_y$, $m_y$, $\bar\varepsilon_y$ | forecast coincident peak (MW), IRM, pool UCAP factor (default 1) | `ra_requirement.csv` (`year, peak_mw, irm_frac, pool_ucap_frac` + P) |
| $\mathrm{Req}_y=\hat D_y(1+m_y)\bar\varepsilon_y$ | requirement, MW UCAP | PJM: forecast peak × FPR (DECISIONS 75(1) O1) |
ICAP basis: TH = $K$ (summer net), VRE = nameplate $K$, ST = discharge power $P$. $\varepsilon$ already carries outage and weather risk
and is independent of the dispatch availability $A$. Test systems: $\hat D_y$ = max hourly system load of the **full-year input
data** (× $\lambda_{z,y}$ per zone under `multi`), `method = derived`; classes and IRM `assumed` (basis `docs/drafts/pjm-rpm-notes.md` §3, flagged).
**Storage duration class:** existing storage class from $E^0/P^0$ rounded **down** to the nearest class (4/6/8/10 h; DECISIONS 75(1) O2);
candidate storage must have fixed duration $\underline\delta_r=\overline\delta_r$ (one candidate per class; O3); a free $E/P$ ratio with `ra.prm`
on is a `DataError`.

#### 7.9.2 Row `prm[y]` ($\ge$; RHS MW UCAP; one per year; $W=\omega_y$, $\omega=1$ single-year; scaled as every MW row)
- `single` (and `multi` with $N=1$, inline form):
  $\sum_{r\notin ST}\varepsilon_{c(r),y}x_r+\sum_{r\in ST}\varepsilon_{c(r),y}x^P_r\;\ge\;\mathrm{Req}_y-\sum_{r\notin ST}\varepsilon_{c(r),y}K^0_{r,y}-\sum_{r\in ST}\varepsilon_{c(r),y}P^0_{r,y}$.
- `multi`, $N\ge2$: candidates enter through their year columns, $\sum_{r\in cand,\notin ST}\varepsilon K_{r,y}+\sum_{r\in cand,ST}\varepsilon P_{r,y}\ge\mathrm{Req}_y-$
  (existing-only resources' $\varepsilon K^0_{r,y}$, $\varepsilon P^0_{r,y}$).
No new column; $N$ rows, $\le|\mathcal R^{cand}|N$ nonzeros. Coefficients $\varepsilon\in[0,1]$ add no magnitude to §6.2.

#### 7.9.3 Dual, stationarity, zero profit
| Row | Raw sign | Economic | Conversion | Unit |
|---|---|---|---|---|
| `prm[y]` | $\ge0$ | capacity price per accredited MW, $\kappa_y$ | $\kappa_y=S\,\tilde y/\omega_y$ | \$/MW-yr UCAP; also $\kappa_y/D_y$ \$/MW-day |
Single-year: $s_{x_r}=C^{fix}_r-R_r-\varepsilon_{c(r)}\kappa$; $s_{x^P_r}=C^P_r-R^P_r-\varepsilon\kappa+\underline\delta_ry^{lo}+\overline\delta_ry^{hi}$; $s_{x^E}$ unchanged.
Zero profit (§3 check 5): interior $\lvert R_r+\varepsilon\kappa-C^{fix}_r\rvert\le10^{-6}C^{fix}_r$ (fixed-duration storage: $C^P+\delta C^E=R^P+\delta R^E+\varepsilon\kappa$);
at 0: $\le$; at $X^{max}$: $\ge$. Multi-year: §7.0.6 with $\sum_k\omega_ks_{r,v,y_k}\varepsilon_{c(r),y_k}\kappa_{y_k}$ added to the rent side.
Strong duality: the row adds $\mathrm{RHS}\cdot y$ (RHS includes the existing-fleet credit). Rents table (§8.5) gains `ucap_mw`
($\varepsilon K$ or $\varepsilon P$), `cap_rev` ($\varepsilon\kappa K$, \$/yr; existing units too) and `profit` includes `cap_rev`. Economic reading:
$\kappa$ = net CONE of the marginal accredited MW, $(C^{fix}_r-R_r)/\varepsilon_{c(r)}$ for any interior candidate.

#### 7.9.4 Price-setter
**No hourly class; hourly classes unchanged** (the row has no hourly index). With `prm` binding, `CAPACITY_RENT/INVESTMENT_MARGIN`
hours recover capex net of $\varepsilon\kappa$; the report header says so when `ra.prm` is on.
**Annual capacity price-setter** `capacity_price.csv` (one row per area-year), classes in order (architecture-spec §B5 as approved):
`PRM_SLACK` (UCAP − Req $>tol_q$; check $\kappa\le tol_\kappa$) → `PRM_MARGINAL_BUILD` (binding; candidate(s) interior by $tol_q$ with $\varepsilon>0$;
$\lvert\kappa-(C^{fix}_r-R_r)/\varepsilon\rvert\le tol_\kappa$ for each; sub-tag `DEGENERATE` with $[\kappa^{lo},\kappa^{hi}]$ when every setter with $R_r>0$
earns it only in `CAPACITY_RENT`/`DEGENERATE` hours and no setter has $R_r=0$ with no at-cap hour) → `PRM_DEGENERATE` (binding, none of
the above; $\kappa^{lo}=\max(0,\max_{x_r=X^{max}}(C^{fix}_r-R_r)/\varepsilon)$, $\kappa^{hi}=\min_{x_r=0,\varepsilon>0}(C^{fix}_r-R_r)/\varepsilon$) → `UNEXPLAINED`.
(`PRM_MARGINAL_RETIRE` is Gate 12.) $tol_\kappa=\max(1\ \$/\text{MW-yr},10^{-6}\kappa)$. Under `multi`, the setters of year $y$ are the
interior build columns $(r,v)$ alive in $y$ with $\varepsilon>0$, and the price check is that column's PV identity (§7.0.6 with $\kappa$) within
$10^{-6}c_{r,v}$; for a vintage alive only in $y$ (e.g. T7q) it reads $\lvert\kappa_y-(c_{r,v}/\omega_y-R_{r,y})/\varepsilon\rvert\le tol_\kappa$.
Columns: `area, year, kappa_mw_yr, kappa_mw_day, class, setter_ids, kappa_lo, kappa_hi, req_mw, ucap_mw, slack_mw`.
`capacity_mix.csv`: `area, year, class, icap_mw, ucap_mw`.

#### 7.9.5 Health checks, mutation hooks, identity
- `prm.precheck` (load time, case data only): $\sum_r\varepsilon(K^0_{r,y}+\sum_{v\le y}s\,X^{max}_{r,v})\ge\mathrm{Req}_y$ per year (unbounded
  candidates pass); fail = `DataError` naming year and deficit in MW.
- `prm.recompute`: from case data ($\varepsilon$ via `elcc_class` × `elcc.csv`, $\hat D,m,\bar\varepsilon$, $K^0,P^0$) and the unscaled primal
  (`capacity_by_year` or $x$): UCAP − Req $\ge-tol_q$ and $\kappa\,(\mathrm{UCAP}-\mathrm{Req})\le$ the CS tolerance.
- `prm.zero_profit`: §7.9.3 identity (folds into §3 check 5 / `my.zero_profit`).
- `capacity_price.unexplained` = 0.
- **M28** (architecture-spec "M11"; renumbered, F7-2-1) storage accredited on $E$ instead of $P$, or $\varepsilon$ of the wrong year:
  `prm.recompute` fails. **M29** (architecture-spec "M12") RHS omits the existing-fleet credit: `prm.recompute` and zero profit fail.
- A10: off ⇒ identity with the F-0.7 goldens (and with `my.mode` either value). Inert test: Req at or below the UCAP of the
  energy-only optimum → `PRM_SLACK`, $Z$ = off within $10^{-9}$ rel, block-average prices within $tol_\pi$.
- Foresight modes (F-0.9): `prm[y]` per window, $\kappa_y$ from the decision window, per-window precheck `my.window_feasible` — §7.0.11 item 6.
- ⚠ Exogenous class ELCC ignores the portfolio effect (class builds can overshoot); a hard row makes $\kappa$ jump between 0 and
  net CONE (RPM-like prices need Gate 16).

#### 7.9.6 F-0.8 amendment 3 (G7-6 build, DECISIONS 109; audit, outputs and loader wording only, LP as §7.9.2)
- `prm.zero_profit` (F7-5-1): $\kappa_y$ is taken as 0 in any year whose data-recomputed UCAP − Req $> tol_q$ (under `multi` inside the
  PV identity), so an RHS edit (M29) that leaves stationarity intact still fails zero profit.
- `prm.recompute` value $=\max(\text{shortfall}/tol_q,\ |\kappa\cdot\text{slack}|\,k_C s_{obj}/\max(1,|\tilde Z|)/tol_{cs})\le1$; one per year under `multi`
  (health row = worst year).
- Off (F7-5-2): `elcc.csv` and `ra_requirement.csv` are not read (no hash check); `resources.elcc_class` is accepted and ignored by the LP
  (it still enters the fingerprint and provenance cells if present).
- Rents (§3.1): `rent_cap`, `rent_pwr`, `rent_en` stay energy rents; `excess_rent`, build-certificate rent/`s_recomp` and
  `builds.pv_rent_usd` include $\varepsilon\kappa$. C6 gains `c6_capacity_rev_new_usd_yr` $=-\kappa\sum_{cand}\varepsilon x$.
- Price-setter (§7.9.4, F7-5-3): sub-tag written `CLASS:DEGENERATE`; `setter_ids` `;`-joined (under `multi` `id@vintage`); an ambiguous
  hour has primary class `CAPACITY_RENT` or flag `DEGENERATE`, never a sub-tag without a basis; UCAP − Req $<-tol_q$ is UNEXPLAINED.
- Open (gate review): under `multi`, $N\ge2$, a candidate with nonzero $K^0$ in `existing_by_year` would be credited twice (K column and
  RHS); the same pattern may exist in `gen_max`. No case has it; a loader rule "candidate $K^0=0$" is proposed.

#### 7.9.7 F-0.8 amendment 5 (G7-11 spec trace, DECISIONS 117; wording only, no code, LP, schema or version change)
1. *Storage ELCC class (§7.9.1).* The duration rule ("existing storage class from $E^0/P^0$ rounded down to 4/6/8/10 h") is a
   data-preparation rule applied upstream when `resources.elcc_class` is filled; the loader reads `elcc_class` and does not derive
   or check it. A unit shorter than the smallest class (RTS-GMLC `313_storage_1`, 3 h) takes a case-defined class with
   `method = assumed` in `elcc.csv` (as `rts_gmlc_x_my_prm`).
2. *Candidate $K^0$ under `multi` (§7.9.6 open item).* Confirmed by the G7-11 trace (F7-11-1): with $N\ge2$ the code keeps a
   candidate's $K^0_{r,y}$ both in `cap_acc` and in the RHS of the hourly capacity rows (`gen_max`, `st_pwr`, `st_emax`) and of
   `prm[y]`, whereas §7.0.3 / §7.9.2 credit it once; no health check sees it. No case has it. The fix item G7-11-fix1 adds, in one
   commit with its spec line in §7.0.8, the loader rule "candidate rows of `existing_by_year` need `k0_mw = 0` and `e0_mwh` 0 or
   blank" (as resources.csv already requires for a single year).

---

## 8. Audit hooks (`capex.audit` must expose)
1. **Balance residuals** per `bal[z,p,t]`, max/abs-sum.
2. **All duals** raw and economic (§3) with labels, plus column reduced costs.
3. **Binding-constraint report**: per label family, count/share of binding rows (slack $\le tol$) weighted by $w_p$; list of binding bounds (`x_ub`, `flow_*`, `use_ub`).
4. **Objective decomposition**: $Z^{inv}$ by resource, $Z^{var}$ by resource and fuel, $Z^{use}$ by zone, $Z^0$; must sum to $Z$ within $10^{-9}$ relative.
5. **Revenue/rent table** per resource: energy revenue, variable cost, rents $R$, $C^{fix}$, profit; zero-profit flags (§3 check 5–6).
   Column units in data-schema §5 (`rents`). Column `rent_note` = `non-unique (bound)` for every candidate with
   `build_status` = `at_zero` (amendment 3): its column is at the lower bound, so $R$, $R^P$, $R^E$ and `excess_rent`
   are one vertex of a dual interval (cf. T2c, T3a) and must not be read as the cost cut needed to build; empty otherwise.
6. **Storage**: SOC trajectories, cyclic closure residual, **SOC-row recomputation residual** from case data
   (§3 check 8, health check `storage.soc_recompute`), `simul_chdis` hours, water values.
7. **Price-setter report** (§4) and `UNEXPLAINED` count; marginal fuel shares per zone.
8. **Curtailment** and **unserved energy** by zone/period, weighted annual totals.
9. **Conditioning report** (§6.2).
10. **Run fingerprint**: SHA-256 over (canonical input tables: sorted, fixed float repr; config incl. all switches; formulation version string `F-x.y` of the **code** (`capex.FORMULATION_VERSION`, the version of this file the code implements — `F-0.3` from Gate 3, `F-0.4` from Gate 4, `F-0.5` from Gate 5; `run.json` `formulation_version` is the case's declared version, amendment 2 of F-0.3); git commit + dirty-diff hash; solver name, version, all options; Python and package versions; for F-0.5 cases the `ts.*`/`storage.inter_period` config, aggregation code version and `seed: none`, hook 13); stored with run id, timestamps, solve time, model size. Same fingerprint ⇒ byte-identical **canonical outputs**
    expected (amendment 4). Canonical outputs = every file written to `outputs/<run_id>/` except `run.json`, with
    `assumptions.md` compared after deleting its one line that starts `- run_id: `. Per-run values (run_id,
    timestamps, solve time) may appear only in those two places; every other file, including `health_report.md`,
    `conditioning.json` and all tables, must be a pure function of the fingerprint inputs. Output tables do not
    repeat `run_id` as a column; it is read from `run.json` or the directory name when runs are stacked.
10a. **Comparison rule for health values** (amendment 1 of F-0.3, DECISIONS 50). Wherever two runs' canonical outputs are
    compared (the §7.4a.9 golden identity test, the Gate-2 C7 two-job compare, any later golden test), "byte-identical"
    means: every file byte-identical, **except** the `value` field of `health.csv` and the value cell (3rd column) of the
    check table in `health_report.md` (cells split on the first four `|`; `detail` may contain `|`). These two are parsed as floats and are equal when
    $|a-b|\le 10^{-12}$ **or** $|a-b|\le 10^{-12}\max(|a|,|b|)$; non-finite values must match exactly. Everything else in
    those two files — row set, row order, `check_id`, `family`, `status`, `tolerance`, `detail`, header, line endings —
    stays byte-identical, so a status flip or any change of a decision output (dispatch, capacity, flows, duals, prices,
    objective, rents, price-setter) is still a failure. Why: health values are residuals of quantities that are exactly
    0 (or exact ratios) in exact arithmetic; they are formed with BLAS/SIMD reductions (e.g. `numpy.dot` for primal and
    dual objectives in `strong_duality`) whose summation order depends on the CPU kernel selected at run time, which is
    not, and should not be, a fingerprint input. Observed (CI run 148): `strong_duality` 1.74e-16 vs 0.0 on T1/T2b/T2c/
    T3a/T4 between machines with identical Python, package and solver versions; nothing else differed. $10^{-12}$ is
    three orders below the tightest health tolerance ($10^{-9}$) and four above the observed noise. If any other field or
    file ever differs across machines, that is a finding for the formulation lead, not a reason to widen this rule.
    **Derived price-setter files** (DECISIONS 88, folded in by DECISIONS 92): in `price_setter.csv`, `price_setter_loop.csv`
    and `angles.csv` (ptdf recomputes angles from flows) the numeric cells are compared at abs-or-rel $10^{-9}$, because they
    are recomputed from duals/flows with the same BLAS-order noise (observed ≤ 7.1e-15 rel, `pjm5bus`); header, row set, row
    order and every non-numeric cell (classes, setter ids, flags, island ids) stay exact. Every other file stays byte-identical.
11. **Assumptions book** (from data layer): provenance mix by parameter, dollar-year conversions, annualization table.
   Starts with the run header of data-sources.md "Assumptions book format" item 1 (run_id and fingerprint equal to
   `run.json`, case, base dollar year); for a case with no input cell whose `method` is observed, derived or estimated,
   the header adds the banner line "Toy case: all inputs assumed; numbers are illustrative, not PJM estimates."
   (amendment 3).
12. **Network (`tx.model = dcpf` only, §7.4a.6–8):** islands and reference buses, bus angles, LMP decomposition
   (energy / congestion / loss = 0) per bus-hour, congestion rent per hour and annual (read from `flows`, per rent
   component when DC links exist, §7.4a.12: $\sum_l\mu f$ per hour, $\sum_p w_p\sum_t\sum_l\mu f$ per year; no separate table, amendment 2), `kvl.recompute` /
   `ptdf.recompute` residuals from case data, line-dual complementary slackness, `CONGESTION_LOOP` weights $\alpha$.

13. **Time-series aggregation and linked storage (F-0.5, §7.1–§7.2; gate-5.md "hook 12" = this hook 13, because 12 is
   the network hook).** `periods.csv`, `block_map.csv`, `ts_fit.csv`, `ts_rescale.csv`, `periods_meta.json`, the
   forced-period table (block, reason, value), dropped features (§7.1.9). Additions to earlier hooks: **6** for linked
   storage $B_{r,j}$, $e^{chr}_{r,j,t}$ (full-year chronological SOC), $V_{r,j}$, link closure residual, equivalent full cycles
   per year $=\sum_pw_p\sum_td/E_r$ (`storage_link.csv`, `soc_chron.csv`); **7** chronological reconstruction of class and
   $\pi$ by `block_map` (scoreboard input, §7.1.10); **10** fingerprint config carries the `ts.*` and
   `storage.inter_period` values in effect (defaults written out), aggregation code version, `seed: none` and the
   SHA-256 of `periods.csv`, `block_map.csv` — for F-0.5 cases only (earlier versions: absent stays absent, §7.4a.9).

   **Health checks (F-0.5)** — family `ts` for the first four, `storage` for the rest:
   | Check | Rule |
   |---|---|
   | `ts.weights` | $\lvert\sum_pw_p-D_y/3\rvert\le10^{-9}$; $w_p\ge1$; forced $w_p=1$ exactly; $w_p=\sum_{\mathrm{rep}(j)=p}\omega_j$ recomputed from `block_map`; hard fail |
   | `ts.assignment` | every $j\in\bar{\mathcal J}$ mapped once; each representative block maps to its own period; forced blocks map to themselves; remainder not on a forced period; hard fail |
   | `ts.data_copy` | every period's pre-rescale $D$, $A$, $\phi$ equal the source case's representative block bit-for-bit, and post-rescale values equal $s_q\times$ pre (then clipped); hard fail |
   | `ts.fit` | warn if system net load `dc_w1_rel` > 0.03, `energy_err_pre` > 0.05, `corr_max_abs` > 0.10, any $\lvert s_q-1\rvert$ > 0.05, or clipping residual > 0.5% of the series energy (warn only, never fail) |
   | `storage.link_recompute` | from **case data** $\eta^c,\eta^d,\sigma$ (never matrix coefficients) and the unscaled primal: the `st_soc` rows (non-cyclic) and the chronological recursion over all $H_y$ hours from $B_{r,1}$, compared with $e^{chr}$ and every $B_{r,j}$ (incl. year closure); thresholds by `audit_profile` as `storage.soc_recompute` (§3 check 8: `exact` ≤ 1e-6 MWh; `standard` warn 1e-3, fail 1e-1) |
   | `storage.link_bounds` | $-tol\le e^{chr}_{r,j,t}\le E_r+tol$ for all $(j,t)$, $tol$ = the same profile thresholds in MWh |
   | `storage.link_duals` | the `soc_hi`/`soc_lo` stationarity identities (§7.2), rel $10^{-7}$ of $\max(1,\lvert\sum y\rvert)$ |
   For linked storage `storage.soc_recompute` (§3 check 8) is evaluated on the non-cyclic form ($e_{r,p,0}=0$).
   "Exactly" and "bit-for-bit" above are checked at tolerances: forced $w_p=1$ within $10^{-9}$, `ts.data_copy` within
   $10^{-12}$ relative to $\max(1,\lvert\text{value}\rvert)$ (both are 0 in practice; amendment 1).
   **Mutation hooks (verifier tests, gate-5.md §5):** M11 `st_link` written with $(1-\sigma)$ instead of $(1-\sigma)^{h_j}$ in the LP
   only; M12 two `block_map` rows swapped after the solve; M13′ one forced period given $w=2$ with another cluster's weight
   reduced by 1; M14 one `st_link_hi` row dropped; M15 one period's data taken from the wrong block; M17 `pdc.csv`/W1
   computed with unweighted hours. Each must make at least one check (or T6h) fail.
   **F-0.7 (`ts.shoulder`, §7.1.3a):** health check `ts.shoulder` (family `ts`, only with $k>0$, hard fail): from the **source case**
   data, recompute $NL$, $T^*$, $c_j$, the greedy list and $k_{eff}$; the periods with reason `shoulder` must be exactly that list,
   each $w_p=1$ (tol $10^{-9}$), `rep_kind = forced`, mapped only to itself in `block_map`; coverage equal within $10^{-12}$. Info
   `ts.shoulder_short` when $k_{eff}<k$ (amendment 3 items 2, 4: own selection code, info row). Mutation hooks (gate-6.md §3; verifier tests; amendment 3 item 5): **M23** selection by largest $\max_hNL$
   instead of largest $c_j$ (code only) — must fail `ts.shoulder` on T6s; **M24** shoulder periods treated as non-forced in
   §7.1.6 (rescaled) — must fail `ts.data_copy` on a case with $s_q\ne1$ (e.g. `rts_gmlc_x` at $N=12$, $k=4$).

14. **Build certificates and ranges (F-0.6, §3.1).** `build_cert.csv`, `build_cert_summary.csv`, the `build` health
   family (C1–C7, C9, L1) on every F-0.6 run; `build_range.csv` and `build.range_solve` only with `audit.build_range`.
   **Mutation hooks (verifier tests, gate-5b.md §9.5)** — each must make at least one listed check fail:
   | Id | Hook | Mutation (LP only, case data untouched) | Must fail |
   |---|---|---|---|
   | M18 | wrap the objective-vector assembly in `capex.model` | one candidate's $C^{fix}$ × 1.01 | `build.cost_recompute` (C4) |
   | M19 | same | annuity at the nominal WACC $i$ instead of the real $r$ for one finance class | `build.cost_recompute` (C4) |
   | M20 | wrap the `gen_max` coefficient assembly | one candidate VRE's $A_{r,p,t}$ set to 1 in every hour | `build.zero_profit_data` (C2) or `build.revenue_identity_data` (C5) |
   | M21 | same as M18 | $Z^{inv}$ coefficients × $\sum_pw_p/(D_y/3)$ (annual vs weighted bookkeeping) | invariance I6 (verifier test), and C4 |
   | M22 | wrap the row builder | drop the `st_dur_*` rows of one candidate storage (`T5b_vres` variant with a duration bound) | `build.reduced_cost` (C9) |
15. **Performance record (F-0.6; gate-5b.md §8; DECISIONS 44(d), 47).** Every run writes to `run.json` (non-canonical, never
   in the fingerprint): `machine` (`nproc`, CPU model from `/proc/cpuinfo`, `MemTotal` MB, OS image, Python and HiGHS
   versions, `threads`), `stage_s` (`load`, `ts`, `build`, `solve` = HiGHS `run_time`, `presolve` and `crossover` from the
   log where reported, `audit`, `write`), `iterations` (`simplex`, `ipm`, `crossover`), `stage_rss_mb` (`VmHWM` read after each
   stage; `iterations` is a map and replaces the earlier integer; `presolve` is the time of the last presolve pass in the HiGHS log (1 s
   resolution), `crossover` the IPX runtime minus its last interior-point iteration time, both null where the log shows none).
   `python -m capex ledger` writes these as performance-ledger columns (`machine`, stage times, iterations, method,
   presolve, crossover, threads, per-stage peak RSS) next to the existing ones. Reading `VmHWM` on a non-Linux host writes
   NaN, never an error. (Amendment 1, DECISIONS 84(3)–(4) ratified: `solve` is the adapter's own wall clock around
   `Highs.run()`, the same value as `solve_time_s`, not HiGHS `run_time`; `ts` is timed inside `load_case` and subtracted from
   `load`; `write` times the output tables only; `stage_rss_mb` has `load`, `build`, `solve`, `audit`, `write`.)

16. **Multi-year (F-0.8, §7.0; `my.mode = multi` only).** `builds.csv`, `capacity_by_year.csv`, `existing_by_year.csv`,
   `pv_cost_by_year.csv`; health family `my` (§7.0.7) incl. `storage.no_interyear`; `my.omega_ratio` in `conditioning.json`;
   price-setter and `UNEXPLAINED` count per year; mutation hooks M25–M27 (§7.0.9).
17. **Planning reserve margin (F-0.8, §7.9; `ra.prm = on` only).** `capacity_price.csv`, `capacity_mix.csv`, rents `ucap_mw`,
   `cap_rev`; health `prm.precheck` (load), `prm.recompute`, `prm.zero_profit`, `capacity_price.unexplained`; mutation hooks M28, M29.
18. **Foresight, per-year periods, perpetuity (F-0.9, §7.0.11, §7.0.12, §7.0.5).** Under `my.foresight` ∈ {`myopic`, `rolling`}:
   `foresight_chain.csv`, `regret.csv`, `unrecovered.csv`, `windows/` (per-window output sets, `pf/`, `eval/`); health `my.chain`,
   `my.regret_sign`, `my.fingerprint`, `my.window_feasible`, and every hook 1–17 item per window; `run.json` `windows[]`,
   `window_fingerprints`, `input_fingerprint`; mutation hooks M30–M32; wording of every item: §7.0.15. Under `my.ts = per_year`: `periods_by_year.csv`, `year` key on
   `block_map.csv`, `ts_fit.csv`, `ts_rescale.csv`, `periods_meta.json` `by_year`; health `my.ts_year` and the `ts` family per year;
   mutation hooks M33, M34. `perpetuity` (F-0.9 case): checks (b) and (d) use the §7.0.5 F-0.9 closed form; mutation hook **M35**
   (a vintage alive at $y_N$ charged $n_r$ annuities, the F-0.8 rule, in an F-0.9 case) must fail `my.omega` (b) and T8g.
19. **Reserves (F-0.10, §7.3; `reserves.enabled = on` only).** `reserve_prices`, `reserve_awards`, `reserve_shortage.csv`, `reserve_price_setter`; `rents`
   `reserve_rev`, `rent_ramp_usd_mw_yr`; `objective` component `reserve_shortage`; `build_cert_summary.csv` lines `c6_reserve_value`, `c6_ordc_step_rent`; health family
   `reserves` (§7.3.10): `reserves.balance`, `.headroom`, `.ramp`, `.storage_soc`, `.eligibility`, `.ordc_order`, `.duals`, `.money`, `.voll_order`, `.price_setter`,
   `.nonvacuous` (info), and `.online` under the proxy; mutation hooks **M36–M42** (§7.3.11). Hook 7 gains the reserve report; every run writes
   `run.json` `price_range` (§4.1). Per window and per year under §7.0.11. **Amendment 2:** `reserves.tiebreak` (health), `rents.reserve_tiebreak_cost`, `objective`
   component `reserve_tiebreak`, class `TIEBREAK`, bound duals under the label `res_ramp`, mutation hooks M45, M46 (§7.3.16 B, C, E).
20. **Pools (F-0.10 amendment 2, §7.3.16 A; `pool.identical = on` in an F-0.10 case).** `pool_members.csv` (only when a pool has two or more members), `run.json` `pool`
   (switch in effect, resources before and after, eligible providers before and after), health `pool.identity`, the "Pools" section of `assumptions.md`,
   mutation hooks M43, M44. Every audit hook 1–19 runs on the pooled case; provenance stays per member.

---

## 9. Known accuracy risks / open questions (owner)
- **Q1 Financing — resolved (DECISIONS 22):** ATB-style PFF default, simple CRF optional (§5.2).
- **Q2 Degenerate prices — resolved (DECISIONS 23):** capex-mode prices scored on block/monthly averages until G9 (old G7); from F-0.5 the weighted rep-period PDC (§7.1.10) with the upper tail `baseline` until Gate 9.
- **Q3 Base dollar year — resolved (DECISIONS 24):** 2024\$, BEA GDP implicit price deflator.
- **Q4 Scarcity pricing — resolved (DECISIONS 24):** PJM backcasts use PJM's reserve shortage (ORDC) curve (Gate 9);
  VOLL is only the unserved-energy backstop (Gate 1 toys keep a single VOLL).
- **Q5 Leap years and remainder days.** Single fractional-block rule (§1.2) adopted in F-0.2; revisit only if G5
  validation shows a bias.
- **Q6 Storage inverter.** `st_pwr` uses $c+d\le P$ (single inverter). OK for batteries; pumped hydro may need separate pump/turbine ratings.
- Risk: lossless transport and no intra-zonal congestion bias east/west spreads low until G8.
- Risk: no min-gen/UC until Gate 11 (must-run proxy Gate 12a) → off-peak prices too high, nuclear/coal cycling absent.
- Risk (F-0.4, §2.4): secant heat rate with no no-load term → variable cost understated by the no-load fuel (RTS window:
  4.9%), flatter intra-unit price steps. Revisit at the UC gate, where $NL_r$ enters.
- Risk (F-0.4, §7.4a.7 S2): the storage interval is conditional on the solved water value; a different optimal $v$
  could give a different interval. Reported, not judged.
- **Gate 5 risks (F-0.5, §7.1–§7.2):** R1 net-load features and forced rules use the existing fleet; with large new VRE the
  critical periods move (later fix: re-select once with the built fleet, ledger row). R2 medoids under-represent
  within-cluster tails; rescaling compresses shapes (`dc_*`, `peak_err`). R3 unlinked storage wraps within 72 h: flag
  storage above ~12 h `long_duration`. R4 the fixed calendar grid splits events (Elliott → 2 forced periods). R5 RTS-GMLC
  fuel prices are constant, so the fuel feature and `max_fuel_price` are tested on a fixture and scored at Gate 14.
  R6 forced periods count against `n_periods`. R7 remainder block under linking (non-leap years). R8 $\sigma>0$ linking is
  conservative. R9 3-day blocks blur weekday/weekend (`onpeak_mismatch_share`) and weekly pumped-hydro cycles.
  R10 prices at capacity non-unique before Gate 9 (midpoint + envelopes, upper tail `baseline`). R11 one weather year
  (Pfenninger 2017). R12 no thermal outages in features until Gate 14.
- **Gate 5b risks (F-0.6, §3.1, §10):** E1 energy-only pricing: CT and part of CC revenue come from ~12 weighted VOLL hours
  in $w=1$ forced peak periods, so CT builds track peak-period selection, not $n$ (gate-5b §7). E2 builds are sensitive to
  the stylised `assumed/low` costs and to VOLL until ATB costs and PRM/ORDC (Gates 7, 9). E3 interior builds make prices
  `INVESTMENT_MARGIN`/non-unique in degenerate hours; compare build ranges and envelopes, not points. E4 certificates trust
  the case tables as data: a wrong `finance.csv` passes C2/C4 consistently (that is a data-provenance question, not an LP one).

- **Gate 8 risks (F-0.9, §7.0.11–§7.0.12, §7.0.5):** Y1 myopic chains are path-dependent and tie-sensitive; a chain fingerprint
  follows the solved path. Y2 no forecast-error model: `myopic`/`rolling` bracket foresight, they do not predict developers. Y3 chain
  prices satisfy zero profit against window costs only; per-year rents of fixed vintages are non-unique where no free vintage is
  interior (`unrecovered.csv` flags them). Y4 per-year periods mix real year-to-year change with sampling noise; one weather year for all
  model years. Y5 `perpetuity` charges one annuity per service year (exact replacement value only when $L_r=n_r$); the last model
  year still absorbs the end effect under `truncate` (results reported to $y_{N-1}$). Y6 a hard `prm` with finite $X^{max}$ can stop
  a myopic chain (`my.window_feasible`).
- **Gate 9 risks (F-0.10, §7.3.15):** V1 idle units hold spin without the proxy. V2 assumed curves drive scarcity rent and storage value. V3 storage can hold reserve while
  load is shed in shortages longer than about VOLL$/P_S$ hours (F9-3-1). V4 shortage hours come from a few weight-1 periods. V5 fleets sized to a step edge still
  have non-unique prices (`KINK`), so scarcity rent is judged as a range (benchmarks Q20i).

---

## 10. Known-answer toy cases
Gate 5 toys T5a–g (seasonal storage) and T6a–i (aggregation, PDC, calendar) are specified in `docs/gates/gate-5.md` §3
(values from an independent chronological LP); they test §7.1–§7.2 and are not repeated here.
All cases: one zone, one period, $D_y = 365$, $w = 365/3 = 121.\overline{6}$ (each modeled hour = $121.\overline 6$ h;
12 h ⇒ 1460 h/yr), $A=1$, $\sigma=0$, $Z^0 = 0$, no links unless stated. Numbers verified with HiGHS (dual simplex).

### T1 — screening curve, two new thermals + VOLL
Demand: $t=1..36$: 80 MW; $t=37..60$: 120 MW; $t=61..72$: 150 MW (annual durations: 150 MW for 1460 h,
≥120 MW for 4380 h, ≥80 MW for 8760 h). Candidates: Base $C^{fix}=150\,000$ $/MW-yr, $MC=20$; Peaker $C^{fix}=60\,000$, $MC=80$; VOLL $=10\,000$.
Screening: Base/Peaker breakeven at $(150-60)\cdot10^3/(80-20)=1500$ h; Peaker/USE at $60\,000/9\,920 = 6.05$ h.
**Answer:** $x_{Base}=120$, $x_{Peak}=30$ MW, $u=0$. $Z = 18.0+1.8+17.52+3.504 = 40.824$ M$.
Prices (block averages; hourly values within a block are **not unique**):
- off-peak block: $\pi=20$ (`MARGINAL_UNIT` Base);
- peak block: Peaker zero-profit $1460(\bar\pi_{pk}-80)=60\,000\Rightarrow\bar\pi_{pk}=121.096$ (`CAPACITY_RENT/INVESTMENT_MARGIN`);
- mid block: Base zero-profit $1460(\bar\pi_{pk}-20)+2920(\bar\pi_{mid}-20)=150\,000\Rightarrow \bar\pi_{mid}=20+2400/2920=20.822$.
Checks: $\sum w D\pi = Z$ (strong duality); hourly $\pi\in[20,80]$ in mid hours and $\ge 80$ in peak hours.

### T2 — storage arbitrage, two prices
Existing: G1 100 MW $MC=20$; G2 200 MW $MC=60$. Demand $t=1..36$: 50 MW, $t=37..72$: 150 MW.
Storage $\eta^c=\eta^d=0.9$, $VOM=0$, duration 4 h.
- **T2a** existing storage $P^0=10$ MW, $E^0=40$ MWh. Prices 20 / 60 (G1 / G2 marginal). Per period: charge
  $40/0.9 = 44.4\overline4$ MWh, discharge $36$ MWh (hourly schedule not unique). Water value $v = 20/0.9 = 22.2\overline2$ during
  charging, $v = 60\cdot0.9 = 54$ during discharging ($\pi = v/\eta^d$); $R^E = w(54-22.2\overline2) = 3\,866.30$ $/MWh-yr, $R^P = 0$.
  Net revenue $= w(60\cdot36-20\cdot44.4\overline4) = 154\,651.85$ $/yr $= R^E E^0$. $Z = 26\,125\,348.15$ $ (vs 26 280 000 without storage).
- **T2b** candidate storage, $C^P=0$, $C^E=3\,000$, $\underline\delta=\overline\delta=4$, $X^{P,max}=10$, $X^{E,max}=40$: builds 10 MW/40 MWh
  (at bound); combined excess rent $(R^P+4R^E)-(C^P+4C^E) = 4(3\,866.30-3\,000)=3\,465.19$ $/MW-yr $\ge 0$; $Z=26\,280\,000-154\,651.85+120\,000 = 26\,245\,348.15$.
- **T2c** same with $C^E=5\,000$: builds 0; $Z = 26\,280\,000$; prices 20 / 60 (unique, G1 / G2 marginal).
  Storage duals are **dual-degenerate** (§3 check 7): with $P=E=0$, dual feasibility of $c,d,e$ at 0 gives
  $\eta^d(\pi_t-\rho^P_t)\le v_t\le(\pi_t+\rho^P_t)/\eta^c$ and $v_{t^+}-v_t\le\rho^E_t$ (cyclic), so with
  $\rho^P=0$ $v\in[18,22.\overline2]$ in low hours, $[54,66.\overline6]$ in high hours, and $\sum_t\rho^E_t\ge 54-22.\overline2$ per
  period. Hence combined rent $R^P+4R^E\in[4\cdot3\,866.30,\;4\cdot5\,000] = [15\,465.19,\;20\,000]$ $/MW-yr: the lower
  end is the T2a arbitrage value (using $\rho^P>0$ costs more than it saves), the upper end is reduced cost
  $\ge 0$ at $x=0$. Any point is optimal; HiGHS returns 4 380 (scaled) or 5 000 (unscaled) for $R^E$. Tests assert
  the interval (rent $\le$ cost, not $<$), not a point.

### T3 — VOLL-bound
Existing G 100 MW $MC=30$; demand 80 MW except $t=48$: 120 MW; VOLL $=1\,000$; candidate Peaker $MC=100$.
- **T3a** $C^{fix}=150\,000$: breakeven vs USE $150\,000/900=166.7$ h $> 121.\overline6$ h ⇒ $x=0$, $u_{48}=20$ MW,
  $\pi_{48}=1000$ (`VOLL`), other hours $\pi=30$. G rent $=w(1000-30)=118\,016.67$ $/MW-yr; Peaker reduced cost
  $150\,000 - w\cdot900 = 40\,500$. $Z = 23\,530\,333.33$.
- **T3b** $C^{fix}=100\,000$ ($111.1$ h $<121.\overline6$ h): $x=20$, $u=0$, $\pi_{48} = 100 + 100\,000/w = 921.92$
  (`CAPACITY_RENT/INVESTMENT_MARGIN`, unique: single hour). $Z = 23\,340\,333.33$.

### T4 — two zones, binding link
Zone A: G_A existing 1000 MW $MC=20$, $D_A=50$; zone B: G_B 1000 MW $MC=50$, $D_B=100$ (all hours);
link A→B $F^+=F^-=50$. **Answer:** $f=50$ (at `flow_ub`), $g_A=100$, $g_B=50$; $\pi_A=20$, $\pi_B=50$, $\mu=30$ $/MWh;
two islands, B's setter `MARGINAL_UNIT` G_B, A's G_A; congestion rent $= w\cdot72\cdot50\cdot30 = 13\,140\,000$ $/yr;
$Z = 39\,420\,000$.

### T5b — expansion toys (F-0.6; gate-5b.md §3, approved DECISIONS 79)
Full derivations are in gate-5b.md §3 (values reproduced by an independent `scipy.optimize.linprog(highs)` script); the
answers are restated here as the spec the code is judged against. Conventions as above (one period, 72 h, $w=365/3$,
$A=1$ except PV, $\sigma=0$, VOM 0, $Z^0=0$), `audit_profile: exact`, `cfix_override` costs; `formulation_version: F-0.6`
(declared F-0.5 until the code implements F-0.6; the answers do not depend on it, only the certificates do).
Variant (b) of each toy is its own case directory with suffix `_b`. Tolerances: $Z$ and builds rel $10^{-7}$; block-average
prices abs $10^{-4}$ \$/MWh; hourly prices only where unique. Every interior candidate passes C2 ($R=C$ exactly). (The Gate 5
id "T5b" for blocked seasonal storage, gate-5.md §3, is unrelated; Gate 5b toys always carry a suffix.)

| Case | Data | Answer |
|---|---|---|
| `T5b_screen` | demand 1 h @230, 5 h @200, 18 h @160, 24 h @120, 24 h @80 MW; candidates Base 300k \$/MW-yr MC 10, Mid 150k MC 30, Peak 80k MC 70; VOLL 500 | Base 80, Mid 80, Peak 40 MW; USE 30 MW in the 230-MW hour; $Z=60\,589\,000$; block prices 500 (unique, `VOLL`), 115.5068, 48.6301, 30 (unique, Mid interior), 21.3699 |
| `T5b_arb` | demand 36 h @50, 36 h @150; existing G1 100 MW MC 20, G2 200 MW MC 60; candidate storage $\eta^c=\eta^d=0.9$, $C^P=10\,000$, $C^E=1\,000$, no duration bound | $x^P=50$, $x^E=1\,620$; $Z=22\,136\,600$; high-hour $\pi=60$; low-hour mean $\pi=38.9196$ |
| `T5b_arb_b` | as `T5b_arb`, $C^E=4\,000$ | $x=0$; $Z=26\,280\,000$; rent ≤ cost (C3); breakeven $C^{E*}=3\,557.65$ |
| `T5b_vres` | demand 100 MW flat; PV $A=1$ in hours 7–18 of each day else 0, $C=40\,000$; existing gas 200 MW MC 50; storage $\eta=1$, $C^P=20\,000$, $C^E=5\,000$ | PV 200 MW, storage 100 MW / 1 200 MWh, gas 0; $Z=16\,000\,000$; mean $\pi_{day}=9.1324$, $\pi_{night}=27.3973$ |
| `T5b_vres_b` | as `T5b_vres`, $C^E=15\,000$ | PV 100 MW, storage 0; $Z=25\,900\,000$; $\pi_{night}=50$; breakeven $C^{E*}=13\,250$ |
| `T5b_2zone` | A: demand 50 flat; B: 100 MW for 66 h, 160 MW for 6 h; candidates A_base 100k MC 20, B_base 100k MC 30, B_peak 40k MC 80; VOLL 10 000; link A–B 60 MW | A_base 110, B_base 40, B_peak 60 MW; flow 60 all hours; $Z=50\,688\,000$; $\bar\pi_A=31.4155$, B off-peak 32.9265, B peak 134.7945; $\sum_{p,t}w\mu=87\,600$ \$/MW-yr |
| `T5b_2zone_b` | as `T5b_2zone`, link 200 MW | A_base 150, B_base 0, B_peak 60 MW; $Z=47\,184\,000$; $\sum w\mu=0$; $Z_a-Z_b=3\,504\,000=40\times87\,600$ |

M22 uses a `T5b_vres` variant with a duration bound (verifier fixture, not a case directory).

### T6s — peak-shoulder selection (F-0.7, §7.1.3a; verifier's own code, no LP value judged)
Full-year source case, one zone, $D_y=366$ ($J=122$, no remainder), no VRE (so $NL$ = load, wind/solar groups absent), one
existing thermal and USE so the LP is feasible; constant fuel price (fuel group dropped, `max_fuel_price` skipped); `min_vre`
skipped (no VRE). Load 100 MW in every hour except (block $j$, hours $h$, MW): (50, 40, 200); (60, 37–41, 180); (61, 37–39, 170);
(70, 37–40, 175); (80, 37–38, 190). `ts.mode = clustered`, `ts.shoulder.hours` $=12$.
- $T^*$: 200 (b50, 1 h), 190 (b80, 2 h), 180 (b60, 5 h), 175 (b70, 4 h) = 12 h; $L^*=175$. $\mathcal F$ before shoulder = {b50}
  (`peak_load|peak_net_load`), covering 1 h. Uncovered $c$: b60 5, b70 4, b80 2 (b61 not in $T^*$).
- $k=2$: shoulder {b60, b70}, coverage 10/12. $k=3$: {b60, b70, b80}, coverage 1. $k=4$: same three, $k_{eff}=3$, info
  `ts.shoulder_short`. With `ts.n_periods` = 6 and $k=3$: $n_F=4$, $k_c=2$ → clusters {117 flat blocks} (medoid b1, $w=117$) and
  {b61} ($w=1$); every $s_q=1$, so the weighted model equals the actual year: `nl_tail_err_h` = 0 at every rank and system load
  `dc_w1_rel` = 0. `ts.n_periods` = 4, $k=3$ → `ts.too_many_forced`.
- **T6s-b (tie):** as above but (70, 37–41, 180) and `ts.shoulder.hours` $=13$: $T^*$ = 200, 190×2, 180×10 (all of b60 and b70),
  $L^*=180$; $c$: b60 5, b70 5, b80 2 → tie on $c$ and on $\max NL$ (180) → $k=1$ picks b60 (smaller $j$), $k=2$ adds b70.
- **M23** (select by $\max NL$): $k=1$ picks b80 instead of b60 → `ts.shoulder` must fail.
- **Identity:** $k=0$ → `periods.csv`, `block_map.csv` equal the F-0.6 run of the same case byte for byte.

### T7 — multi-year and PRM toys (F-0.8, §7.0, §7.9; gate-7.md §2–§3, DECISIONS 102, 104)
The verifier derives every value with its own closed form (not `capex` code); numbers below are the spec's own derivation
(Python, 2026-12-24) for cross-checking. Conventions as above unless stated: one zone, one period of 72 h, flat load,
$D_y=365$, $w=365/3$ (each hour = $121.\overline6$ h, 8,760 h/yr), $A=1$, $\sigma=0$, VOM 0, FOM 0, VOLL 10,000, no links,
`audit_profile: exact`, `formulation_version: F-0.8`, candidate costs by `cfix_override` in `candidate_by_vintage.csv`
(= annuity $a$, paid $n$ years; the single-year `T7p_*` cases put it in `resources.csv`), `life_yr` = `tech_life_yr` = $n$ unless stated, provenance `assumed / low`. One case directory each
(`cases/T7b` … `cases/T7i`, `cases/T7p_off`, `cases/T7p_a`, `cases/T7p_b`, `cases/T7p_c`, `cases/T7p_inert`, `cases/T7q`); variants that
only fix bounds or $\rho$ are verifier fixtures, not directories. T7a has no directory (it runs over the goldens, §7.0.10).
Tolerances: gate-7.md §2 table ($Z$ rel $10^{-9}$, rents rel $10^{-6}$, T7e rel $10^{-12}$).

| Case | Data | Answer |
|---|---|---|
| T7a | every Gate 6 golden and X-family case at (16, 4), `my.mode: single`; plus `multi`, `my.years: [model_year]`, tail 1, $\rho\in\{0, 0.07\}$, year tables restating the case | §7.0.10: byte identity (single); same matrix/coefficients, $Z$ bit-identical (multi $N=1$) |
| `T7b` | years 2025, 2030, 2035, tail 5 ($T^{end}=2039$), $\rho=5\%$; load factor 1.0, 1.2, 1.4 on 100 MW; existing gas 100 MW (all years), `mc_override` 30; candidate peaker MC 30, $a=60{,}000$ every vintage, $n=L=20$, $X^{max}=\infty$ | $x_{2025}=0$, $x_{2030}=x_{2035}=20$; $\omega=(4.5459505, 3.5618712, 2.7908193)$; $Z=\sum_k\omega_k\,262{,}800\,D_k+20a\,\text{PVA}_{2030}+20a\,\text{PVA}_{2035}=345{,}446{,}782.53$; $R_{2030}=R_{2035}=a$ (block price $30+a/8760=36.8493$); $R_{2025}\in[0,a]$ reported; PV zero profit per vintage |
| `T7c` | years 2025, 2030, 2035, tail 5, $\rho=5\%$; load 100 flat all years; no existing; candidate MC 30, $a=60{,}000$, $n=L=5$ | $x_v=100$ every vintage; $K_y=100$; $Z=351{,}808{,}129.55$; check (c) passes; M25 fails (c) |
| `T7d` | years 2025, 2030, 2035, tail 5; load factor 1.0, 1.2, 1.2 on 100 MW; existing gas 100 MW MC 30; candidate MC 30, $n=L=20$, $a_{2025}=100{,}000$, $a_{2030}=a_{2025}(1+\omega_1/(\omega_2+\omega_3))$ at $\rho^*=5\%$ $=171{,}559.4526$ (stored at full double precision), $X^{max}_{2035}=0$; $\rho=5\%$ | tie: fixtures `early` ($X^{max}_{2030}=0$) and `late` ($X^{max}_{2025}=0$) give the same $Z$ (rel $10^{-9}$); at $\rho=5.5\%$ late (20 MW in 2030) and at $4.5\%$ early (20 MW in 2025) are the unique optimum |
| `T7e` | years 2025, 2035, 2045, tail 10 ($T^{end}=2054$), $\rho=7\%$; load 100, existing gas 100 MW MC 30; candidate by `capex_usd_mw` $I=10^6$, `finance_class` `simple_crf` $r=7\%$, PFF 1, no construction profile, $n=L=20$ | `builds.csv` coefficient $c_{r,v}$: 2025 $=(1+\rho)I\,\text{DF}=1{,}070{,}000$; 2035 $=543{,}933.7426$; 2045 (truncated) $=(1+\rho)I\,\text{DF}(2045)-\text{PV(annuities 2055–2064)}=183{,}318.5022$ (untruncated 276,508.3330) |
| `T7g` | `T7b` at $\rho=7\%$; solved with scaling on and off | builds as T7b; $Z=305{,}102{,}206.02$; $\pi=S\,y/(\omega w)$: block price 2030/2035 $=36.8493$; checks (a)–(f) pass both ways; M26, M27 fail (c) / (b),(d) |
| `T7h` | years 2025, 2026, tail 1, $\rho=0$; `model_year: 2024` so $D_y=366$ (amendment 1), one period, $w=122$; load 100; wind (MC 0, $A=1$) existing $K^0=150$ in 2025, 50 in 2026 (the T5a A/B blocks as fleet by year, F7-2-3); gas 100 MW MC 50; storage existing $P^0=100$, $E^0=1{,}800$, $\eta=1$, `long_duration`, `storage.inter_period: all` | $Z=0+21{,}960{,}000$ = sum of the two single-year optima; $\pi=0$ (2025), 50 (2026); `storage.no_interyear` passes |
| `T7i` | T1 data (§10 T1) for years 2025, 2026, 2027, tail 1, $\rho=0$, $n=L=1$, factors 1.0 | each vintage Base 120, Peaker 30; $Z=3\times40.824$ M $=122{,}472{,}000$; per-year block prices = T1's |
| `T7p_off` | $D=100$; candidates Base $a=100{,}050$, MC 20, class `base` $\varepsilon=0.9$; Peaker $a=50{,}000$, MC 60, class `peak` $\varepsilon=0.8$; `ra.prm` off | $x_{base}=100$, $x_{peak}=0$; $Z=27{,}525{,}000$; mean price $20+100{,}050/8760=31.4212$ |
| `T7p_a` | as off, `ra.prm` on, $\hat D=100$, $m=0.15$, $\bar\varepsilon=1$ (Req 115) | $x_{base}=100$, $x_{peak}=31.25$ ($g=0$); $\kappa=62{,}500$ (171.23 \$/MW-day), `PRM_MARGINAL_BUILD` (peaker, base); mean price 25.00; $Z=29{,}087{,}500$ |
| `T7p_b` | as a, $\varepsilon_{base}=1$, $m=0$ (Req 100) | peaker 0; `PRM_MARGINAL_BUILD` + `DEGENERATE`, $\kappa\in[0,62{,}500]$; $R_{base}=100{,}050-\kappa$; $Z=27{,}525{,}000$ |
| `T7p_c` | as a, $X^{max}$ peaker 10, base 100 | `prm.precheck` `DataError`, deficit 17 MW |
| `T7p_inert` | as a, $m=0$, $\bar\varepsilon=0.8$ (Req 80 < UCAP 90 of the energy optimum) | `PRM_SLACK`, $\kappa=0$; $Z=27{,}525{,}000$ = off within $10^{-9}$; prices = off within $tol_\pi$ |
| `T7q` | T7p_a over years 2025, 2026, tail 1, $\rho=0$, $n=L=1$; load factor 1.0, 1.1; Req 115, 126.5 | $\kappa_y=62{,}500$ both years; $x_{peak}=31.25$, $34.375$; $x_{base}=100$, $110$; $Z=29{,}087{,}500+31{,}996{,}250=61{,}083{,}750$ |

### T8 — foresight, per-year periods and perpetuity toys (F-0.9, §7.0.11, §7.0.12, §7.0.5; gate-8.md §2–§4, DECISIONS 121–122)
Conventions as T7 (one zone, one period of 72 h, flat load, $D_y=365$, $w=365/3$, 8,760 h/yr, $A=1$, VOM 0, FOM 0, VOLL 10,000, no
existing units unless stated, candidate costs by `cfix_override` in `candidate_by_vintage.csv` = annuity $a$ per MW-yr, `life_yr` =
`tech_life_yr` = $n=L$, MC by `mc_override`, $X^{max}=\infty$ unless stated, provenance `assumed / low`, `audit_profile: exact`),
`formulation_version: F-0.9`. Numbers are the spec's own derivation (independent `scipy.optimize.linprog` window loop, 2026-12-24);
the verifier derives them again with its own closed form. Tolerances: $Z$ rel $10^{-9}$, builds rel $10^{-9}$, rents rel $10^{-6}$,
identities exact. Case directories: `cases/T7f`, `cases/T8b`, `cases/T8f`; T8c, T8d, T8e, T8g are fixtures over existing cases
(staged with `formulation_version: F-0.9` and the stated switches). Annual energy cost of 100 MW at MC 30: $100\cdot8760\cdot30=26.28$ M\$.

| Case | Data | Answer |
|---|---|---|
| `T7f` myopic vs perfect | years 2025, 2026, tail 1, $\rho=0$, $D=100$. G: $a=60{,}000$ (both vintages), $n=L=2$, MC 30. T: $a=80{,}000$, $n=L=1$, MC 30. N: $a=50{,}000$, $n=L=1$, MC 0, $X^{max}_{2025}=0$ (buildable only in 2026) | **perfect:** $x_{T,2025}=100$, $x_{N,2026}=100$, all else 0; $Z^{PF}=8.0+26.28+5.0=39.28$ M\$; block prices $30+80{,}000/8760=39.1324$ (2025), $50{,}000/8760=5.7078$ (2026). **myopic** ($J^*=2$): window 1 = {2025}, $T^{end}_1=2025$, $c^{(1)}_G=60{,}000$ (1 of 2 annuities) $<c^{(1)}_T=80{,}000$ → $x_{G,2025}=100$, $Z_1=32.28$ M\$, price 36.8493; window 2 = {2026}: G fixed at 100 with cost 0, $x_{N,2026}=100$, $Z_2=5.0$ M\$, price 5.7078, G idle. $Z^{chain}=Z^{eval}=12.0+26.28+5.0=43.28$ M\$ ($c^{case}_{G,2025}=120{,}000$); $\mathcal R=4.0$ M\$. `unrecovered.csv`: G@2025 PV rent 60,000, cost 120,000, net $-60{,}000$ \$/MW, `unrecovered_usd` 6.0 M\$; N@2026 net 0. `rolling` $k=2$ ≡ perfect (T8c) |
| `T8b` rolling look-ahead | years 2025, 2026, 2027, tail 1, $\rho=0$, $D=100$. G: $a=60{,}000$, $n=L=3$, MC 30. T: $a=80{,}000$, $n=L=1$, MC 30. Nw: $a=50{,}000$, $n=L=2$, MC 0, $X^{max}_{2025}=0$ | **perfect:** $x_{T,2025}=100$, $x_{Nw,2026}=100$, nothing in 2027; $Z^{PF}=8.0+26.28+10.0=44.28$ M\$. **rolling** $k=2$ ($J^*=2$): window 1 = {2025, 2026}, $T^{end}_1=2026$: $c^{(1)}_{G,2025}=120{,}000$, $c^{(1)}_{T,2025}=80{,}000$, $c^{(1)}_{Nw,2026}=50{,}000$ → T 100 decided (Nw 100 provisional), $Z_1=39.28$ M\$; window 2 = {2026, 2027} (final, case $T^{end}$): T dead (no column), G@2025 and Nw@2025 fixed at 0 (two fixed columns, §7.0.15 item 2), $x_{Nw,2026}=100$, $Z_2=10.0$ M\$; $Z^{chain}=Z^{eval}=44.28$ M\$, $\mathcal R=0$. **myopic** ($J^*=3$): window 1 → G 100 ($Z_1=32.28$ M\$); window 2 → Nw 100 at $c^{(2)}=50{,}000$ ($Z_2=5.0$ M\$); window 3: no build, $Z_3=0$; $Z^{chain}=Z^{eval}=18.0+26.28+10.0=54.28$ M\$; $\mathcal R=10.0$ M\$. `unrecovered.csv` G@2025: rent 60,000 (2025 only; idle 2026–2027), cost 180,000, `unrecovered_usd` 12.0 M\$; Nw@2026: `rent_note = non-unique` (2027 price anywhere in [0, 30]), not judged |
| T8c rolling identity (fixture) | `my.foresight: rolling`, `my.foresight_window` $=N$ and $N+1$, on every Gate 7 `multi` toy (`T7b`–`T7i`, `T7q`), `T7f`, `T8b` and `rts_gmlc_x_my` | one window; LP byte-identical to `perfect` (matrix, bounds, costs, labels), $Z$ bit-identical, $\mathcal R=0$ exactly, Gate 7 canonical outputs equal under the §7.0.11 item 11 mask |
| T8d myopic PRM (fixture) | `T7q` with `my.foresight: myopic` | years separable ($n=L=1$): windows 1, 2 give $Z_1=29{,}087{,}500$, $Z_2=31{,}996{,}250$; builds as T7q ($x_{peak}=31.25$, $34.375$; $x_{base}=100$, $110$); $\kappa_y=62{,}500$ both years, `PRM_MARGINAL_BUILD`; $Z^{chain}=Z^{eval}=Z^{PF}=61{,}083{,}750$, $\mathcal R=0$ (within $10^{-9}$ rel); `my.window_feasible` passes |
| T7a carry (fixture) | every F-0.8 case and golden, unchanged; and the same staged F-0.9 with explicit `my.foresight: perfect`, `my.ts: shared`, `my.eoh: truncate` | LP and canonical outputs byte-identical to F-0.8 (version, fingerprint and the three keys masked) |
| T8e per-year identity (fixture) | `rts_gmlc_x_my_collapse` (identical data every year) with `my.ts: per_year` | every year: `periods_by_year` rows = the shared `periods.csv` rows, same `block_map`; LP byte-identical to `shared`; $Z$ bit-identical |
| `T8f` per-year weights | full-year source case, `model_year: 2024` ($D_y=366$, $J=122$, no remainder), one zone, no VRE (NL = load), no fuel hub; years 2025, 2026, tail 1, $\rho=0$; candidates per vintage Base $a=150{,}000$, MC 20, Peaker $a=60{,}000$, MC 80, $n=L=1$; `ts.mode: clustered`, `ts.n_periods: 2`, forced rules default, `ts.shoulder.k: 0`. Load via `load_hourly_by_year.csv` (no `load_by_year`): 100 MW in every hour except 150 MW in hours 37–48 of block 40 in **2025** and of block 90 in **2026** (blocks 40 and 90 swapped); `load.csv` = the 2025 series | **`per_year`:** 2025 periods `p001` = b1 (medoid, $w=121$), `p002` = b40 (forced `peak_load\|peak_net_load`, $w=1$); 2026: `p001` = b1 ($w=121$), `p002` = b90 (forced); every $s_{q,y}=1$; $\sum_pw_{y,p}=122$ per year; each vintage Base 100, Peaker 50, USE 0; $Z_y=15.0+3.0+17.568+0.048=35.616$ M\$, $Z=71{,}232{,}000$ = sum of the two single-year optima. **`shared`** (periods of `load.csv`: b1, b40 in both years): 2025 as above; 2026 misses the moved peak: $s_{z,2026}=871{,}800/871{,}200$, Base $100\,s=100.0688705$ MW, Peaker 0, $Z_{2026}=32{,}590{,}330.58$, $Z=68{,}206{,}330.58$ (the model serves a year whose 50 MW × 12 h peak it never sees). M33 → `my.ts_year` fails in 2026; M34 → `ts.data_copy` fails |
| T8g perpetuity steady state (fixture) | any single-year golden (`T1`, `T5b_screen`, `T7p_off`) as `my.mode: multi`, `my.years: [model_year]`, `my.eoh: perpetuity`, $\rho=5\%$, year tables restating the case | builds = the single-year builds (rel $10^{-9}$); $Z=\frac{1+\rho}{\rho}Z_{single}=21\,Z_{single}$: `T1` 857,304,000; `T7p_off` 578,025,000. M35 → fails |
| `T7c` under `perpetuity` (fixture, F-0.9) | `T7c` with `my.eoh: perpetuity` ($\rho=5\%$, $n=L=5$) | $x_v=100$ every vintage; vintages 2025, 2030 dead before $y_N$: $\text{PVA}=\omega_1,\omega_2=4.5459505, 3.5618712$; vintage 2035: $c=\text{DF}(2035)\frac{1+\rho}{\rho}a=12.8921783\cdot60{,}000=773{,}530.6995$ (rel $10^{-12}$; the F-0.8 rule gave 167,449.1559); $Z=21\cdot100\cdot(60{,}000+262{,}800)=677{,}880{,}000$ |

### T9 — reserve and shortage-pricing toys (F-0.10, §7.3; gate-9.md §4, DECISIONS 148)
Conventions: one zone `A`, one period of 72 h, $D_y=365$, $w=365/3$, so $n$ identical hours stand for $n\cdot365/3$ h/yr; $A=1$, $\sigma_r=0$, VOM 0, FOM 0, $Z^0=0$, VOLL 10,000, no
links, `audit_profile: exact`, `formulation_version: F-0.10`, MC by `mc_override`. Units **A**: MC 20, 100 MW; **B**: MC 50, 100 MW (thermal, existing). One product `spin` ($\tau=10$ min, $\sigma=1$ h), one
area = zone A, `ramp_frac_min` 1 (no ramp row) unless stated; penalties in \$/MWh of 2024. Provenance `assumed / low`. "h/yr" values are annual.
**All values below were reproduced on 2026-12-25 by a scratch LP** (highspy, dual simplex, scaled as §6.1, 72 explicit hours; not committed), T9i and T9j included; the verifier derives them again with its own
closed form. Tolerances: $Z$ rel $10^{-9}$, $K$ rel $10^{-9}$, prices abs $10^{-6}$ (T9e, T9h, T9e_k: block averages abs $10^{-4}$), $\kappa$ rel $10^{-9}$. Awards are asserted only where $\lambda>0$ (F9-3-2).

| Case | Data | Answer |
|---|---|---|
| `T9a` opportunity cost | load 90 flat; requirement 20 MW, one step 1000 (`width_req_frac` 1); only A eligible | $g_A=80$, $q_A=20$, $g_B=10$; $\pi=50$ (`MARGINAL_UNIT` B), $\lambda=50-20=30$ (`OPP_COST`/`energy`, A); $Z=(80\cdot20+10\cdot50)\,8760=18{,}396{,}000$. Reserves off: $15{,}768{,}000$, $\pi=20$ |
| `T9b` ORDC steps | A, B eligible; requirement 20 MW; steps 300 on $0.5R$, 850 on $1.0R$ ($\bar R=30$: 10 MW + 20 MW); loads 150 / 175 / 190 / 205, 18 h each (2,190 h/yr) | free capacity 50 / 25 / 10 / 0: shortfall 0 / 5 / 20 / 30; unserved 5 MW in the last block; $\pi=50/350/900/10{,}000$; $\lambda=0/300/850/850$; hourly cost 4,500 / 7,250 / 18,000 / 77,000; $Z=106{,}750\cdot2190=233{,}782{,}500$. Energy classes `MARGINAL_UNIT`, `RESERVE_ORDC` + `SHORTAGE` (setter B) twice, `VOLL`; reserve `ZERO`, `ORDC_STEP` 1, 2, 2. $SR=(850-300)\cdot10\cdot4380=24{,}090{,}000$ |
| `T9c` nesting | B only; `sync` 10 MW, one step 850; `primary` 15 MW, one step 850; `sync` nests into `primary`; loads 80 / 88 / 95, 24 h each (2,920 h/yr) | shortfall sync 0/0/5, primary 0/3/10; $\pi=50/900/1750$; $\lambda_{primary}=0/850/850$; $\lambda_{sync}=0/0/850$, so the sync **clearing price** $\lambda^{eff}=0/850/1700$; $Z=(4{,}000+6{,}950+17{,}500)\,2920=83{,}074{,}000$ |
| `T9d` storage | T9a with requirement 30, plus existing storage $P^0=15$, $E^0=15$, $\eta^c=\eta^d=0.9$, eligible | $e=15$, $q_{st}=0.9\cdot15=13.5$, $q_A=16.5$, $g_B=6.5$, $c=d=0$; $\pi=50$, $\lambda=30$, $\psi=30\cdot0.9=27$; $Z=(83.5\cdot20+6.5\cdot50)\,8760=17{,}476{,}200$; without storage $21{,}024{,}000$; $R^P=0$, $R^E=27\cdot8760=236{,}520$ \$/MWh-yr (= the $Z$ change for 1 MWh less) |
| `T9e` expansion | candidate Peaker, $a=60{,}000$, MC 50, $X^{max}=\infty$, eligible; no existing unit; requirement 20, one step 1000. Two periods: `p1` $w=1$ with 5 h @110, 40 h @100, 27 h @80 MW; `p2` $w=(8760-72)/72=120.\overline6$, 80 MW flat | **on:** $K=110$, unserved 0; $\pi_{100}=1050$ (unique), $\pi_{110}=50+(60{,}000-40\cdot1000)/5=4050$ (block mean; `CAPACITY_RENT`/`INVESTMENT_MARGIN`, interval [1050, 10,000]); $\lambda=1000$ in both; $Z=6{,}600{,}000+35{,}087{,}500+500{,}000=42{,}187{,}500$. **off:** $K=100$, unserved 10 MW × 5 h = 50 MWh, $\pi_{100}=306.25$ (block mean), $Z=41{,}585{,}000$ |
| `T9e_k` step edge (fixture; F9-3-3) | T9e on, $a=44{,}000$ | $K=120$; load 100: $g+q=K$, shortfall 0, $\lambda$ non-unique in [0, 1000] with block mean $(44{,}000-5\cdot1000)/40=975$, $\pi$ mean 1025: hours with $\lambda>0$ are `KINK` and `CAPACITY_RENT`/`INVESTMENT_MARGIN`; load 110: $\pi=1050$, $\lambda=1000$; $Z=40{,}417{,}500$; `UNEXPLAINED` = 0 in both reports |
| `T9f` online proxy (tests with G9-12) | A 100 MW **not** eligible; B 50 MW, `min_load_frac` 0.4, eligible; load 80; requirement 15, one step 1000 | **off:** $g_A=80$, $\lambda=0$, 1,600 \$/h, $Z=14{,}016{,}000$. **on:** $g_B=10$, $q_B=15$, $g_A=70$, $\pi=20$, $\nu=\lambda=(50-20)\cdot0.4/0.6=20$ (`ONLINE`), 1,900 \$/h, $Z=16{,}644{,}000$ |
| `T9g` cumulative ramp | one unit 100 MW, MC 20, `ramp_frac_min` 0.01; load 50; `reg` 4 MW ($\tau=5$), `spin` 8 MW ($\tau=10$), one step 500 each, no nesting | 10-minute capability 10 MW against 12: total shortfall 2 MW (its split is not unique); both $\lambda=500$; $\pi=20$; $Z=(1{,}000+1{,}000)\,8760=17{,}520{,}000$. Per-product ramp (M40): 0 short, $8{,}760{,}000$ |
| `T9h` with `ra.prm` | T9e with `ra.prm: on`, Req 115 MW UCAP (`peak_mw` 115, `irm_frac` 0), ELCC 1 | $K=115$; $\kappa=60{,}000$ with reserves off ($Z=41{,}987{,}500$); on: shortfall 15 (110) and 5 (100), $\lambda=1000$ in 45 h, $\kappa=60{,}000-45\cdot1000=15{,}000$, $Z=6{,}900{,}000+35{,}087{,}500+275{,}000=42{,}262{,}500$ |
| `T9i` multi-year | T9b with `my.mode: multi`, years 2025, 2026, tail 1, $\rho=0$, all factors 1.0 | years separate (no builds): $Z=2\cdot233{,}782{,}500=467{,}565{,}000$; $\pi$, $\lambda$ of T9b in each year |
| T9i_r (fixture; F9-3-5) | T9i with $\rho=7\%$ | $\omega=(1,1/1.07)$; $Z=233{,}782{,}500\,(1+1/1.07)=452{,}270{,}817.757$; prices of T9b in **both** years (undiscounted). Sees a missing $\omega_y$ |
| T9a_lf (fixture; M42) | T9a with `load_frac` 0.2, `requirement_mw` 0; years 2025, 2026, tail 1, $\rho=0$, load factors 1.0, 1.1 | $R=18$, $19.8$; $g_B=8$, $18.8$; $\pi=50$, $\lambda=30$; $Z=17{,}870{,}400+22{,}285{,}440=40{,}155{,}840$ (M42: $39{,}682{,}800$) |
| T9j inert, identity (fixtures) | (a) the Gate 8 golden set declared F-0.10, `reserves.enabled` absent and `off`. (b) T9b with `load_frac` and `requirement_mw` 0, so $\bar R=0$ | (a) LP and canonical outputs byte-identical to F-0.9 (version and fingerprint masked); no LP value to derive. (b) $Z=73{,}750\cdot2190=161{,}512{,}500$ = off, $\pi=50/50/50/10{,}000$; reserve payments 0; $\lambda$ not tested |
Committed switch state: directories `T9a`–`T9e`, `T9g`–`T9i` with reserves on (`T9f` with the proxy item); every "off" value is a staged copy with the switch changed.

**F-0.10 amendment 2 toys (§7.3.16; G9-8a, DECISIONS 160).** Conventions of T9; lower-case ids. **Every value below was reproduced on 2026-12-26 by a scratch LP** (highspy 1.16.0, dual
simplex, presolve on and off, scaled as §6.1, one column set per load block weighted by its hours per year; not committed), pooled and unpooled, bound and row form; the verifier derives them again.
Tolerances as T9. T9a–T9j above are defined with `reserves.tiebreak_eps: 0` (their case files state the key from G9-8b on); `pool.identical` is the identity on them, and
`reserves.ramp_form` changes no value (T9g: the 5-minute limit becomes a bound on `reg`, slack at $q=4<5$; the cumulative 10-minute limit stays a row; same $Z$, $\lambda$, shortfall).
| Case | Data | Answer |
|---|---|---|
| `T9k` pooling identity (reserves off) | `a1`, `a2`, `a3`: MC 20, 100 MW, identical in every column; `a4`: 100 MW, MC **20.01** (near-identical, must not pool); `b`: MC 50, 100 MW; loads 250 / 320 / 450, 24 h each (2,920 h/yr) | classes $\{a1,a2,a3\}$, $\{a4\}$, $\{b\}$; pool `a1__x3`, 300 MW. $g_{pool}=250/300/300$, $g_{a4}=0/20/100$, $g_b=0/0/50$; $\pi=20/20.01/50$ (`MARGINAL_UNIT`: `a1__x3`, `a4`, `b`); $Z=2920\,(5{,}000+6{,}400.2+10{,}501)=63{,}951{,}504$, the same with `pool.identical: off`. Pool rent $2920\,(0+0.01+30)=87{,}629.2$ \$/MW-yr, `a4` $87{,}570.8$; pool profit $26{,}288{,}760$ \$/yr $=R\cdot300$. Pro-rata members (share 1/3): $g=83.\overline3/100/100$ each, profit $8{,}762{,}920$ each. `pool_members.csv`: three rows. Unpooled, the block-1 split is a vertex (e.g. 50/100/100): not compared. M43: $Z=63{,}948{,}000$ |
| `T9l` pooling with reserves | `a1`, `a2`: MC 20, 100 MW, eligible, identical; `b`: MC 50, 100 MW, not eligible; load 180 flat; requirement 30, one step 1000; `ramp_frac_min` 1 | pool `a1__x2`, 200 MW. **$\varepsilon_0=0$:** $g=170$, $q=30$, $g_b=10$; $\pi=50$, $\lambda=30$ (`OPP_COST`/`energy`, setter `a1__x2`); $Z=3{,}900\cdot8760=34{,}164{,}000$, equal with pooling off; pool rent $262{,}800$ \$/MW-yr, `reserve_rev` $7{,}884{,}000$; members pro rata $g=85$, $q=15$ (an unpooled solve returns e.g. $q=(0,30)$: not compared). **Default $\varepsilon_0=0.01$:** one provider, $\varepsilon=0.01$; same dispatch; $\lambda=30.01$, $\lambda^{net}=30$, $\pi=50$; $Z^{tb}=0.01\cdot30\cdot8760=2{,}628$, $Z=34{,}166{,}628$, $Z^{net}=34{,}164{,}000$. (Pooling off with $\varepsilon$: grades 0.01, 0.0125; `a1` carries all 30 MW, so the same $Z$ here) |
| `T9m` graded tie-break | `c1` MC 20, `c2` MC 22, `c3` MC 24, 100 MW each, all eligible (not identical: no pool); requirement 20; steps 300 on $0.5R$, 850 on $1.0R$ ($\bar R=30$); loads 150 / 250 / 290, 24 h each (2,920 h/yr) | grades 0.01, 0.011667, 0.013333 ($N=3$). **$\varepsilon_0=0$:** $\pi=22/24/874$, $\lambda=0/0/850$, $Z=2920\cdot26{,}360=76{,}971{,}200$; in block 1 **any** $q_{c2}\in[0,50]$, $q_{c3}\in[0,100]$ with $q_{c2}+q_{c3}\ge30$ is optimal (block 2: any $q_{c3}\in[30,50]$). **Default $\varepsilon_0$:** block 1 $q_{c2}=30$ **unique**, $\lambda=\varepsilon_{c2}=0.011667$ (`TIEBREAK`, setter `c2`), $\pi=22$; block 2 $q_{c3}=30$, $\lambda=\varepsilon_{c3}=0.013333$ (`TIEBREAK`), $\pi=24$; block 3 (scarce) $q_{c3}=10$, shortfall 20 (10 on each step), $\lambda=850$ (`ORDC_STEP` 2), $\pi=24+850-\varepsilon_{c3}=873.986667$ (`RESERVE_ORDC`/`SHORTAGE`). $Z^{tb}=2920\,(0.35+0.4+0.1\overline3)=2{,}579.33$; $Z=76{,}973{,}779.33$; $Z^{net}=76{,}971{,}200=Z^*_0$; $B^{tb}=0.015\cdot2920\cdot90-Z^{tb}=1{,}362.67$. Priced hours ($\lambda>0.025$): block 3 only, 2,920 h/yr. A **uniform** cost of 0.01 leaves block 1 non-unique ($q_{c2}\in[0,30]$, $q_{c2}+q_{c3}=30$): the grade is what makes the split unique (ranges of the optimal face computed with a second scratch LP). M45 (uniform 0.01): $Z=76{,}973{,}244$ |
| `T9n` ramp limit as a bound | T9l with `ramp_frac_min` 0.01 on `a1`, `a2` ($\tau=10$: 10 MW each, 20 MW for the pool), load 150, $\varepsilon_0=0$ | `bound`: upper bound 20 on the pool's `res_q`, no `res_ramp` row; $q=20$, shortfall 10, $g=150$ (headroom slack); $\pi=20$, $\lambda=1000$ (`ORDC_STEP`), $\rho^{rr}=1000$ from the reduced cost; $Z=(3{,}000+10{,}000)\,8760=113{,}880{,}000$; `rent_ramp_usd_mw_yr` $=0.1\cdot1000\cdot8760=876{,}000=R$; revenue identity $1000\cdot20\cdot8760=R\cdot200$. **`row`: the same $Z$, $\pi$, $\lambda$, $\rho^{rr}$, rents.** Pooling off: bounds 10 and 10, $\rho^{rr}=1000$ on both, same $Z$. M46 (bound 10 on the pool): $q=10$, $Z=201{,}480{,}000$ |
Committed switch state (G9-8b): `T9k` (reserves off), `T9l` and `T9n` with `reserves.tiebreak_eps: 0`, `T9m` with the default; every other value is a staged copy with one switch changed.

### Rule S — screening curve on the weighted load-duration curve (`rts_gmlc_x_green_cp`; verifier's own code)
For a single node with no existing units and only thermal candidates (no storage, no VRE), the LP separates by hour, so
the optimum follows the screening curve (Stoft 2002, ch. 3). Sort the run's own modelled hours by load and give each hour
its weight $w_p$ to form the weighted load-duration curve $L(\tau)$ ($\tau$ = weighted hours per year). For candidates sorted
by rising MC with fixed costs $C_1>C_2>\dots$, the breakeven duration between $i$ and $i+1$ is
$\tau_i=(C_i-C_{i+1})/(MC_{i+1}-MC_i)$ and between the last and USE $\tau_n=C_n/(\text{VOLL}-MC_n)$. Builds: $x_1=L(\tau_1)$,
$x_i=L(\tau_i)-L(\tau_{i-1})$, USE above $L(\tau_n)$. Judged on X0 and every X(n), each against **its own** weighted curve
(rel $10^{-6}$). A level whose duration lies within 0.5 h of a breakeven is flagged non-unique and compared by $Z$ only.
For `rts_gmlc_x` costs (CC/CT, gate-5b §2): $\tau_{CC/CT}=1\,888.7$ h, $\tau_{CT/USE}=13.03$ h.
(Amendment 1: these figures use the rounded gas price 3.89 \$/MMBtu and are illustrations, not tolerances. Rule S computes
every breakeven from the run's own case data — `rts_gmlc_x_green_cp` carries 3.88722 \$/MMBtu, MC 27.8782 / 43.3173 \$/MWh,
so $\tau_{CC/CT}=1\,889.74$ h; F5b-1a-4.)

### References
- Kotzur, L., Markewitz, P., Robinius, M., Stolten, D. (2018a). Impact of different time series aggregation methods on optimal energy system design. *Renewable Energy* 117.
- Kotzur, L., Markewitz, P., Robinius, M., Stolten, D. (2018b). Time series aggregation for energy system design: modeling seasonal storage. *Applied Energy* 213.
- Ward, J. H. (1963). Hierarchical grouping to optimize an objective function. *J. Am. Stat. Assoc.* 58(301).
- Nahmmacher, P., Schmid, E., Hirth, L., Knopf, B. (2016). Carpe diem: A novel approach to select representative days for long-term power system modeling. *Energy* 112.
- Teichgraeber, H., Brandt, A. R. (2019). Clustering methods to find representative periods for the optimization of energy systems: An initial framework and comparison. *Applied Energy* 239.
- Poncelet, K., Höschle, H., Delarue, E., Virag, A., D'haeseleer, W. (2017). Selecting representative days for capturing the implications of integrating intermittent renewables in generation expansion planning problems. *IEEE Trans. Power Syst.* 32(3).
- Gabrielli, P., Gazzani, M., Martelli, E., Mazzotti, M. (2018). Optimal design of multi-energy systems with seasonal storage. *Applied Energy* 219.
- Tejada-Arango, D. A., Domeshek, M., Wogrin, S., Centeno, E. (2018). Enhanced representative days and system states modeling for energy storage investment analysis. *IEEE Trans. Power Syst.* 33(6).
- Pfenninger, S. (2017). Dealing with multiple decades of hourly wind and solar data in energy models. *Applied Energy* 197.
- GenX documentation (Time Domain Reduction); tsam documentation (extreme periods); ReEDS documentation (representative periods) — verify current versions.
- Hoffmann, M., Kotzur, L., Stolten, D., Robinius, M. (2020). A review on time series aggregation methods for energy system models. *Energies* 13(3).
- Palmintier, B., Webster, M. (2014). Heterogeneous unit clustering for efficient operational flexibility modeling. *IEEE Trans. Power Syst.* 29(3).
- Palmintier, B., Webster, M. (2016). Impact of operational flexibility on electricity generation planning with renewable and carbon targets. *IEEE Trans. Sustain. Energy* 7(2).
- NREL Annual Technology Baseline (financing/CRF methodology); BEA NIPA Table 1.1.9 (GDP implicit price deflator).
- Schweppe, F.C., Caramanis, M.C., Tabors, R.D., Bohn, R.E. (1988). *Spot Pricing of Electricity.* Kluwer.
- Stott, B., Jardim, J., Alsaç, O. (2009). DC power flow revisited. *IEEE Trans. Power Syst.* 24(3).
- Litvinov, E., Zheng, T., Rosenwald, G., Shamsollahi, P. (2004). Marginal loss modeling in LMP calculation. *IEEE Trans. Power Syst.* 19(2).
- Cheng, X., Overbye, T.J. (2006). An energy reference bus independent LMP decomposition algorithm. *IEEE Trans. Power Syst.* 21(3).
- Wood, A.J., Wollenberg, B.F., Sheblé, G.B. (2014). *Power Generation, Operation, and Control*, 3rd ed. Wiley (PTDF/sensitivity factors).
- Li, F., Bo, R. (2010). Small test systems for power system economic studies. *IEEE PES General Meeting* (PJM 5-bus).
- Zimmerman, R.D., Murillo-Sánchez, C.E., Thomas, R.J. (2011). MATPOWER: steady-state operations, planning, and analysis tools for power systems research and education. *IEEE Trans. Power Syst.* 26(1) (DC lines as paired injections, `toggle_dcline`; verify).
- Brown, T., Hörsch, J., Schlachtberger, D. (2018). PyPSA: Python for Power System Analysis. *J. Open Research Software* 6(1) (`Link` vs `Line`).
- Stoft, S. (2002). *Power System Economics.* IEEE Press / Wiley (ch. 3, screening curves).
- Bertsimas, D., Tsitsiklis, J.N. (1997). *Introduction to Linear Optimization.* Athena Scientific (§5.4, dependence on the cost vector).
- Mangasarian, O.L., Meyer, R.R. (1979). Nonlinear perturbation of linear programs. *SIAM J. Control Optim.* 17(6) (a small enough cost perturbation selects among the optima of the unperturbed LP; verify).
- Hogan, W.W. (2013). Electricity scarcity pricing through operating reserves. *Economics of Energy & Environmental Policy* 2(2) (verify).
- Barrows, C. et al. (2020). The IEEE Reliability Test System: a proposed 2019 update. *IEEE Trans. Power Syst.* 35(1) (RTS-GMLC fuel curves; verify).
- Poncelet, K., Delarue, E., Six, D., D'haeseleer, W. (2016). Myopic optimization models for simulation of investment decisions in the electric power sector. *13th Int. Conf. on the European Energy Market (EEM)* (verify).
- Heuberger, C.F., Staffell, I., Shah, N., Mac Dowell, N. (2018). Impact of myopic decision-making and disruptive events in power systems planning. *Nature Energy* 3 (verify).
- Lara, C.L., Mallapragada, D.S., Papageorgiou, D.J., Venkatesh, A., Grossmann, I.E. (2018). Deterministic electric power infrastructure planning: mixed-integer programming model and nested decomposition algorithm. *Eur. J. Oper. Res.* 271(3) (dual dynamic programming as used by GenX multi-stage; verify).
- NREL ReEDS documentation (sequential "myopic" solve windows; verify current version).
