# DECISIONS (settled — append, don't rewrite)

2026-11-19 (owner + Claude, kickoff chat)
1. Own formulation, not built on PyPSA/GenX. Python. Literature informs, code is ours.
2. Solver: HiGHS default, solver-agnostic design (Gurobi optional later).
3. Time structure: weighted representative 3-day periods chosen by clustering on load,
   wind, solar, net load; always include peak and renewable-scarcity periods; weights =
   days represented. Inter-period storage linking for long-duration/seasonal storage.
   No 8760 capacity expansion. Backcasts use the same periods with fleet fixed; a one-off
   full-year fixed-fleet dispatch check validates the period selection.
4. Capacity market: PJM RPM modeled with a piecewise VRR demand curve and ELCC accreditation.
   Energy prices: shortage pricing (ORDC-style) and calibrated offer adders, all documented.
5. Benchmarking is the primary thread. Metrics: zone/month LMPs, on/off-peak spreads, RPM
   clearing prices, generation mix vs EIA-923, capacity factors, storage revenues vs IMM.
   Calibrate on some years, hold out others; no merge may worsen hold-out score.
6. First use case: storage value. UI: local web app, single user (owner) initially.
7. Team: 5 core roles (formulation lead, builder, verifier, data lead, PM incl. token
   economy) + 4 gate reviewers (markets PJM/NYISO, consulting, UI, client panel).
8. Budget: ~50% of owner's weekly Pro usage. Sessions run overnight ET. Sonnet default,
   Opus for spec and gate reviews. One deliverable per session.
9. Owner signs off every gate. No deadlines.

2026-11-19 (plan revision, owner approved)
10. 17 gates (0–16) replace the original 8; see PLAN.md. A crude PJM-wide 2023 backcast
    (Scoreboard v0, Gate 4) comes before added sophistication; from Gate 5 on, every feature
    must improve or hold the hold-out scoreboard.
11. Gate rigor framework: docs/gates/README.md. Criteria fixed before each gate starts.
12. Every solve reports the marginal price-setter per zone/hour from duals and dispatch;
    marginal fuel shares are benchmarked against IMM statistics.
13. Complexity value review: each feature has an ablation switch and a ledger row
    (accuracy gain vs compute cost); keep, default-off, or drop by judgment, owner decides.
14. CI and data downloads run in GitHub Actions.

2026-11-19 (owner)
15. NYISO gate removed. PJM only for now; other RTOs/grids added later, one at a time.
16. Data provenance is mandatory for every input value (docs/data-sources.md). Missing
    PJM unit characteristics are estimated from public data and literature with a
    documented hierarchy and back-testing; every run emits an assumptions book.

2026-11-19 (owner, expert review)
17. Test ladder before PJM: analytic toys → PJM 5-bus → RTS-GMLC (3 regions, ~150 gens,
    full year, published reference results) → GenX example cross-check → one PJM zone →
    PJM single node → PJM zonal. 21 gates (0–20), see PLAN.md.
18. Backcast accuracy drivers are first-class: daily hub-level gas prices (and fuel price as
    a clustering feature), forced extreme-event periods, outages, imports/exports,
    nuclear/hydro/pumped storage, DR.
19. Policy module (state RPS/CES, RGGI by state, federal credits under current law) and
    realism limits (annual build caps by tech/zone, going-forward-cost retirements,
    announced retirements/RMR fixed).
20. Engineering discipline: all costs carry a dollar year and are kept in real terms; one
    annualization function; numerical conditioning check in health checks; run fingerprint
    (inputs + code + solver settings hash) for exact reproducibility.
21. Benchmarking: day-ahead LMPs first; "good enough" targets set from literature before
    seeing results; forward runs compared with PJM West Hub futures.

2026-11-20 (owner, answering W1 questions)
22. Annualization: NREL ATB-style CRF including tax/depreciation (project finance factor)
    is the default; simple real-WACC CRF kept as an option. One `annualize` function.
23. Non-unique prices at capacity: score capex-mode prices on block/monthly averages until
    reserves/ORDC arrive at Gate 7; keep gate order.
24. Base dollar year 2024$, BEA GDP deflator. PJM backcast scarcity pricing uses PJM's
    reserve shortage pricing (ORDC) curve; VOLL only as unserved-energy backstop.

2026-11-22 (formulation lead, W3 — spec patch; owner confirms at Gate 0 review)
25. Formulation F-0.2 fixes Gate 0 review findings 1–5: fuel price $\phi_{f,p,t}$ (daily values within each
    3-day block); DECISIONS 22–24 written into §5.2/§9 (ATB-style PFF default with formula, simple CRF option);
    `VOLL` price-setter class covers total blackout (`BLACKOUT` sub-tag, `use_ub` rent); `bal` residual in
    unscaled MW (1e-6 for Gate 1 toys, §6.2 thresholds otherwise); $Z^0$ in reported total and decomposition
    but not in LP or duality check; $FOM^P/FOM^E$ defined; $w_p \ge 1$ with no upper bound; one remainder-day
    rule (§1.2); simplex (dual) forced, crossover mandatory with IPM, `basis_valid` checked. DC power flow
    option sketched as §7.4a (`tx.model`), pending owner decision on Gate 0 review item 3.
    Builder finding (W3): HiGHS `presolve=off` added to the default solver options (§4) so known-answer duals are
    reproducible; recorded in the run fingerprint.

2026-11-24 (owner, Gate 0 review — reports/gate-0-review.md items 1–16)
26. Owner accepts all recommendations in the 16-item list, with two overrides: (a) **buy nothing** — no data
    licences or paid services; (b) **simplest model first** — add complexity only in a later gate, and only
    after the simpler model solves properly (passes its gate). Gate 0 approved (item 1; F-0.2 confirmed, item 13).
27. Item 4 (gas licence): **no purchase**. Regional gas = EIA Henry Hub daily + public monthly basis
    (`gas_basis_fallback`, est_level 3). Accept the lower fuel-price confidence in backcasts.
28. Item 11 (futures): **no purchase**. Gate 17 compares with West Hub futures only if settles are freely
    available (public/delayed tables); otherwise that comparison is dropped and the gap logged. Never commit raw data.
29. Items 2, 3 under the simplicity rule: daily fuel price φ(f,p,t) is built at Gate 5 (rep periods), not before;
    Gate 1–4 toys/test systems keep one fuel price per case. DC power flow (§7.4a `tx.model`) is built at Gate 3
    only, as an option; transport/copper-plate stays the default.
30. Items 5–10, 14–16 accepted as recommended. Item 12: no extra Gate 0 reviewers (reviewers read Gate 1 in W6).
    Item 14: T1 mid/peak hours may be CAPACITY_RENT or TIE_AT_BOUND; block averages stay exact.

2026-11-25 (formulation lead, W4b-fix1 — spec amendment from W4b verifier findings; owner confirms at Gate 1 review item 5)
31. F-0.2 amendment 1 (LP unchanged; version string stays F-0.2). (a) New health check `storage.soc_recompute`
    (formulation §3 check 8, §8.6; gate-1.md §3): recompute the `st_soc` residual from case-data η^c, η^d, σ, ≤1e-6 MWh
    on toys. Reason: duality/CS/rent checks only prove the solved LP is self-consistent; mutation M4 (η swap) passed all
    of them. (b) Confirmed: STORAGE_DIS setter cost = VOM + v/η^d, STORAGE_CH = η^c v; `setter_cost`/`residual` now
    defined per class (§4 Outputs) — the code's π−VOM residual is a code bug. (c) `fuel` optional for VRE (and ST);
    VRE without `mc_override` has MC = 0 (data-schema §3.3, §6 rule 5). (d) T2c: storage duals at zero capacity are
    dual-degenerate; proven interval R^P+4R^E ∈ [15,465.19, 20,000] (§10); T2c tests assert the interval (rent ≤ cost,
    not <) and compare primal, π, generator ρ across scalings, not v/ρ^P/ρ^E. A degeneracy fact, not a tolerance edit.

2026-11-26 (formulation lead, W5-spec1 — spec wording from W5 findings F2, F6; owner confirms at Gate 1 review)
32. F-0.2 amendment 2 (wording only; LP, thresholds and code unchanged; version string stays F-0.2). (a) §6.2: primal
    and dual infeasibility are measured on the **scaled** LP (the solver's tolerances act there; `bal` gives the
    unscaled MW check). The text said "unscaled", the table "(scaled)"; the table and the code were right. (b) §6.2 row
    "RHS ratio / any finite bound" split into two metrics: RHS ratio max|b|/min|b| over nonzero finite row bounds
    (warn 1e6, fail 1e9) and largest finite variable bound, absolute in scaled units (warn 1e5, fail 1e7). This is the
    reading in `conditioning.py` (`rhs_ratio`, `bound_max`); its SPEC-AMBIGUITY note can be dropped at the next code
    touch. (c) §5.2: the ANN ≥ I/n output check applies only when r ≥ 0 and PFF ≥ 1 (ATB-style PFF ≥ 1 for any nominal
    WACC ≥ 0); a directly supplied pff < 1 skips it, as `econ.py:annualize` does.

2026-11-26 (owner, Gate 1 review — "yes to all" on reports/gate-1-review.md decisions 1–9, plus P1 licence question)
33. Gate 1 review answered yes to all 9 items: (1) T1–T4 within tolerance; (2) all health checks pass, UNEXPLAINED = 0;
    (3) fingerprint deterministic (environment-bound by design); (4) all audit mutations caught; (5) spec changes
    F-0.2 amendments 1–2 / DECISIONS 30–32 accepted; (6) local log in place of CI accepted (moot, CI green);
    (7) merge `gate-1` into `main` and mark Gate 1 DONE **after** item 8's fixes land and CI is green — this is the
    owner's advance approval for that merge, executed by item W7; (8) close M1, M2, C1, C2 first via W6-spec1, W6-fix1,
    W6-fix1-test; (9) carry later-gate findings (W5 F3–F5, F7, F8; markets M3–M5, M7; consulting C3–C8) into the draft
    criteria of the gates named (P2 and later gate drafts).
34. RTS-GMLC licence (P1): no LICENSE file upstream; owner approves use as an internal test system (subset vendored in
    `cases/raw/rts_gmlc/`, cited) and never in client deliverables until terms are confirmed.

2026-11-26 (formulation lead, W6-spec1 — spec from W6 findings M1, M2, M6, C1, C2; owner pre-approved by DECISIONS 33 item 8)
35. F-0.2 amendment 3 (reporting only; LP, duals, price checks and thresholds unchanged; version stays F-0.2). (a) M1, new rule:
    a `CAPACITY_RENT` hour's setters are the rent-set units (at cap, ρ > tol_π) with an interior build (`INVESTMENT_MARGIN`),
    else the rent-set unit(s) with the highest MC (`DEGENERATE`); only setters share the hour in the summary; the full rent
    set goes in new column `rent_ids`; `setter_cost` stays the interval lower end max MC at cap (formulation §4). Reason: on a
    real fleet nearly every unit is at cap in scarcity hours, so equal splitting would credit nuclear/coal as price-setters.
    (b) M2: `rents.rent_note` = `non-unique (bound)` for candidates with build_status `at_zero` (§8 item 5). (c) C1:
    data-schema §5 `rents` names the unit of every column ($/yr totals vs $/MW-yr, $/MWh-yr per unit). (d) C2: assumptions
    book starts with run_id/fingerprint (= run.json), case, base $ year, and a "Toy case: all inputs assumed…" banner when
    no input cell is observed/derived/estimated (§8 item 11; data-sources.md). (e) M6: §10 T2a typo, v = 60·0.9 = 54.

2026-11-26 (formulation lead, W6-spec2 — conflict found by W6-fix1; within DECISIONS 33 item 8 scope)
36. F-0.2 amendment 4 (reporting only; LP, fingerprint inputs and thresholds unchanged; version stays F-0.2). Canonical
    outputs, the object of gate-1.md §3 byte-identity, = every file in `outputs/<run_id>/` except `run.json`, with
    `assumptions.md` compared after removing its single `- run_id: ` line (which must exist once and equal `run.json`).
    Per-run values (run_id, timestamps, solve time) may appear only there; all other files are pure functions of the
    fingerprint inputs. data-schema §5 "every output table has `run_id`" replaced: tables carry no `run_id` column (the
    code already omits it); stacking readers take it from `run.json`. Reason: DECISIONS 35(d) put the random run_id in
    the assumptions book, which made byte-identity impossible as worded. Rejected: a deterministic run_id (two runs
    would share an id) and dropping run_id from the book (undoes C2). Verifier updates its test in W6-fix1-test.

2026-11-26 (owner)
37. Gate 1 approved; owner instructed the merge of `gate-1` into `main` (done 2026-11-26; CLAUDE.md conflict resolved
    with gate-1's version; 460 tests pass on main). `gate-2` created from `main`, prep branch P1–P10 merged into it.
38. Owner answered yes to every open recommendation: P3 (MATPOWER case5.m used as an internal test system, vendored and
    cited, not in client deliverables); P5 (append an `rts_gmlc` row to data/common/sources.csv and re-hash T1–T4
    manifests in one commit at Gate 4; heat-rate choice gets its DECISIONS entry at Gate 4); P8 (M7.1 pass/fail years are
    2024/25 and 2025/26; collar-capped years reported against PJM's uncollared simulation + MW shortfall); P9 (all 6
    storage-study outline items, applied at Gate 15); P10 (all 10 EIA-mapping items); Gate 2 criteria
    (docs/gates/gate-2.md) approved as drafted. Gate 3 and Gate 5 drafts stay DRAFT until their own boundary.

2026-11-26 (owner)
39. Owner answered yes to G2-3's question: `.github/workflows/data-download.yml` copied alone onto `main` (f123ad1) so GitHub
    can dispatch it (dispatch needs the file on the default branch). Dispatch-only, `contents: read`; a run with
    `--ref gate-2` uses gate-2's workflow and scripts. No other gate-2 work is on `main`; Gate 2 is not merged or done.

2026-11-26 (formulation lead, G2-6 — P1-b, delegated by approved gate-2.md §4)
40. P1-b: **exclude** the shared source registry `data/common/sources.csv` from per-file sha256 pinning in case manifests.
    T1–T4 `case.yaml` list `sources` without `sha256`; every other table (incl. shared `deflator.csv`) stays pinned.
    data-schema §5 and §6 rule 1 amended. Reason: the registry changes no number in the LP; it only gates provenance
    (`source_id` must exist, data-schema §6 rule 7) and, later, licence checks. Pinning it made every registry append
    (many coming at Gates 4, 16, 18) break every case until re-hashed — noise, not signal. Reproducibility is kept: the
    run fingerprint already hashes the registry as a canonical input table (formulation §8.10), so a registry edit still
    changes the fingerprint of every run that loads it. Rules: the registry is append-only for `source_id` (never delete
    or rename an id a case cites); rows may gain columns/fields. Rejected: keep pinning (re-hash churn across all cases per
    registry row); a case-local registry copy per case (drifts; the rts_gmlc copy is retired at Gate 4). Effect on
    DECISIONS 38 (P5): at Gate 4 append the `rts_gmlc` row and point rts_gmlc at the common file; no T* re-hash needed.
    Not an LP or formulation change (version stays F-0.2). T1–T4 fingerprints change once (manifest config component).
    Local: 547 pass / 30 skip / 0 fail; check_markers exit 0.

2026-11-26 (owner, live reply to G2-7's question)
41. Owner answered yes to G2-7's question (V2-1): once G2-7a fixes `.github/workflows/data-download.yml` on `gate-2`, the
    run doing G2-7a copies that one file alone onto `main` (as DECISIONS 39), so G2-7b can dispatch it. Only that
    file; no merge; Gate 2 stays not merged and not done.
42. Owner answered yes to all 9 Gate 2 review items (reports/gate-2-review.md, 2026-11-27): C1–C9 pass; D1–D8 pass with
    D4/D5/D7 as carried limitations; F3–F5, P1-a/b closed; pinned versions (requirements-ci.txt, ubuntu-24.04) are the
    supported environment; DECISIONS 38–41 and data-schema §5/§6.1 accepted; owner enables branch protection on `main`
    requiring `ci`; merge `gate-2` → `main` and mark Gate 2 DONE (owner later said to merge before the branch deletion; branch neutralized instead);
    markets items (a) log provenance/hashes and (b) case5.m hash test go into Gate 3 criteria, (c)–(f) are later-gate notes
    (Gate 4/11/16); bump Actions majors (Node 20 deprecation) in Gate 3.

2026-11-27 (owner, live session)
43. Gate restructure: multi-year optimization is a critical feature and gets its own gates, inserted right after Gate 6
    (GenX cross-check). The owner let the formulation lead set the split: **two gates** — 7 Multi-year expansion core
    (perfect foresight: model years, discounted year weights, vintages, lifetimes, horizon-end annuity truncation; toys +
    RTS-GMLC) and 8 Foresight modes + per-year periods + GenX multi-stage cross-check. Design draft:
    docs/drafts/multi-year-design.md (its O3–O12 stay open for the owner, due by the Gate 6 → 7 boundary). All gates
    renumbered, sequential. **Old → new map** (every gate number in entries 1–42, docs/drafts/* and reports/* before this
    date uses OLD numbers): 0–6 unchanged; 7→9 reserves/ORDC; 8→10 zonal transmission; 9→11 UC; 10→12 policy + build/
    retirement; 11→13 PJM one-zone slice; 12→14 scoreboard v0; 13→15 PJM single node; 14→16 capacity market;
    15→17 storage value study; 16→18 full data pipeline; 17→19 calibration + hold-out; 18→20 PJM zonal (multi-year
    now from Gates 7–8, applied at PJM scale); 19→21 local web UI; 20→22 continuous accuracy.
44. Design review (owner asked 2026-11-27 for a crisp, lightweight, best-practice design; docs/design-review-2026-11-27.md).
    Kept: one LP, block builder, 3-day rep periods, Kotzur SOC, clustered linear UC, ORDC, audit layer, test ladder.
    Changed, no new gates: (a) **one formulation, two modes** — plan (rep periods, multi-year, LP, investment duals) and
    operations (one year, full chronology, fixed fleet, rolling windows, optional UC); client hourly prices, spreads and
    storage revenue come from operations mode; Gate 4 builds operations mode (extends DECISIONS 3's "one-off" dispatch
    check into a mode; no 8760 *expansion* still holds); Gate 5 adds plan-vs-operations revenue reconciliation.
    (b) UC (Gate 11) is built in operations mode first; plan-mode UC optional, ledger sets the default.
    (c) ELCC-accredited planning reserve margin `ra.prm` enters at Gate 7; economic retirement (Gate 12) allowed with it
    on; Gate 16's VRR curve replaces the hard PRM row. (d) Performance budget from Gate 4: every gate reports size and
    runtime in `reports/performance-ledger.md`; Gate 7 adds a synthetic PJM-scale stress case; targets [P] pending owner.
    (e) Every feature is one block with a switch, labelled rows, audit hooks, a price-setter class and an off-identity test.
    Spec drafting: prep items P11 (architecture spec) and P12 (gate-4.md draft).
45. Owner reply to 44 (2026-11-27): **no operations mode.** Capacity expansion and prices both come from weighted
    representative 3-day periods (DECISIONS 3 unchanged). Primary price check: the weighted rep-period price duration
    curve (each modeled hour counts w_p real hours), plus monthly means and daily spreads from the same periods, mapped
    to the real-world PDC (benchmarks.md M1.4, M1.1, M1.5). Full-year fixed-fleet dispatch stays the one-off check of
    period selection only. Reverts 44(a) and 44(b): Gate 4 keeps its original scope; Gate 5 adds the PDC comparison
    instead of revenue reconciliation; UC (Gate 11) is in the expansion LP, switch default off unless the ledger shows it
    changes builds or PDC fit. 44(c) PRM at Gate 7, (d) performance budget, (e) block contract stand. Note: before
    Gate 9 (ORDC) prices at capacity-bound hours are non-unique, so the PDC upper tail is judged from Gate 9 on.
46. Owner (2026-11-27): full (integer/MIP) unit commitment is not used — the model stays an LP. The basis is
    **linearized clustered UC** (Palmintier & Webster; continuous commitment, formulation §7.5), built at Gate 11 with
    `uc.enabled` **default off**. The ledger reports its effect on builds and the PDC fit; switching it on by default is
    considered no earlier than Gate 19 (calibration + hold-out) and needs an owner decision.
47. Owner (2026-11-27): **Gate 3 criteria approved** (docs/gates/gate-3.md) with dispatch tolerance 0.01 MW and the P5e load
    scan kept; carried items K1–K3 added (DECISIONS 42). The default network model is and stays **`tx.model = transport`
    (pipe-and-bubble zonal transport)** everywhere, incl. PJM zonal; `dcpf` is an option only (reaffirms DECISIONS 29).
    **Runtime targets confirmed:** PJM single node, 1 year (~20 periods) ≤ 2 min; PJM zonal (~20 zones, 50+ clusters),
    4 model years ≤ 30 min — with or without linearized UC (no separate UC target: linearized UC is part of the zonal
    LP); CI ≤ 10 min. Branch `gate-3` created from `gate-2`.

2026-11-27 (formulation lead, G3-1 — W-spec, gate-3.md §6)
48. Formulation **F-0.3**: §7.4a DC power flow option completed (spec only; `transport` stays the default, DECISIONS 29/47).
    Switches `tx.model` (`transport`|`dcpf`), `tx.dcpf_form` (`angle` default|`ptdf`), `tx.ref_bus` (default: first zone of
    each island in `zones.csv` order). Angle form: free `theta` (rad, unscaled; `kvl` coefficient $k_P b_l$, $b_l$ =
    `base_mva`/`reactance_pu` MW/rad), rows `kvl` and one `ref_angle` **row** per island-hour (dual is 0 by construction).
    PTDF form: per-island PTDF from the reduced B matrix; rows `bal_sys` + `ptdf_flow` with `flow` columns **kept**, so flow
    limits stay column bounds (no ranged rows; F5 not exercised) and $\mu$ is read identically in both forms and in
    `transport`: $\mu=-s_f/w$, signed, $\mu f\ge0$. LMP decomposition $\pi_n=\lambda_{ref}-\sum_l H_{l,n}\mu_l$ (+ loss 0);
    components are reference-bus dependent, totals, $\mu$ and $\alpha$ are not. Congestion-rent identity per hour.
    Checks (dcpf only): `kvl.recompute`, `ptdf.recompute` (case-data route, no shared builder code), `lmp.decomposition`,
    `congestion_rent`, `dcpf.line_duals`, `dcpf.islands`, `price_setter.loop_alpha`. Price-setter: congested islands use
    bus-local classes, then `CONGESTION_LOOP` with $\alpha_n^\top=\phi_n\Phi^+$ over marginal buses and binding lines
    ($\sum\alpha=1$, not convex); `DEGENERATE` when weights are non-unique (min-norm) or not computable (interval from a
    tiny restricted dual LP). Outputs: `zone_hourly` LMP components, `angles`, `islands`, `price_setter_loop`; `flows`
    unchanged. Identity under `transport`: canonical outputs of T1–T4 byte-identical to golden Gate-2 outputs
    (`tests/golden/gate2/`) with fingerprint/version/git fields masked; loader accepts case `F-0.2` and `F-0.3`.
    data-schema `links.csv` validation (dcpf: x>0, base>0, symmetric rating, rating 0 an error, blank = unlimited).
    Mutation hooks M7–M10 named (§7.4a.10). gate-3.md §2 surplus corrected 14,957.28 → 14,957.29 (arithmetic only;
    gate-3.md is where the number is stated; criteria and tolerances unchanged). Rejected: `ref_angle` as a column bound
    (M9 would be invisible); PTDF limits as ranged rows (extra adapter risk, μ read from a different place); convex
    (non-negative) loop weights (wrong: P5a bus D has α = 1.497/−0.497).
49. Owner (2026-11-27, live reply to the G3-1 questions): (a) **yes** — the Gate-2 output key columns (`zone,period,t`,
    `link,period,t`, `resource,period,t`, `g_mw`) stay as they are through Gate 3 (transport byte-identity) and are
    reconciled with data-schema (`period_id`, `link_id`, `resource_id`) in a later schema bump; (b) **yes** — the
    `pjm5` test case keeps uppercase zone ids `A`–`E` (T4 precedent); real PJM data keeps lowercase ids.

2026-11-27 (formulation lead, G3-3-fix2 — spec ruling on cross-machine float noise)
50. Formulation F-0.3 **amendment 1** (comparison rule only; LP, outputs, fingerprint inputs and thresholds unchanged,
    version string stays `F-0.3`): new §8.10a. When two runs' canonical outputs are compared (§7.4a.9 golden identity,
    Gate-2 C7 two-job compare, later golden tests), the `value` field of `health.csv` and the value cell of the
    `health_report.md` check table are equal at $|a-b|\le10^{-12}$ absolute or relative; every other byte of every
    canonical output stays identical (row set/order, status, tolerance, detail; all decision outputs). Cause (CI run 148,
    job 140393434312): only `strong_duality` differed, 1.7e-16 vs 0.0 on T1/T2b/T2c/T3a/T4, between the golden machine
    and the CI runner. This workspace reproduces golden byte-identically on Py 3.13.18 and on Py 3.12.16 with the CI pins,
    so the difference is the machine, not Python: BLAS/SIMD reduction order is CPU-dependent and not a fingerprint input. Explains run 142's "seed"
    difference in `compare` (two runners). Rejected: (a) rounding health values in outputs — changes outputs, forces a
    golden regeneration (SOURCE.txt forbids it to make a test pass) and a src change; (b) regenerating golden in CI from
    the Gate-2 merge commit — doubles CI solves, weakens the fixed reference; (c) tolerance on all files — would hide
    real drift in decision outputs. Possible later hardening (not required): exactly rounded sums (`math.fsum`) for
    health diagnostics, which would make the values CPU-independent; it changes golden health values, so it needs its own
    item and owner yes. This narrows how Gate-2 C7 "byte-identical" is read (two health values only) → owner yes/no in
    the Gate-3 review.

2026-11-27 (formulation lead, G3-6 code-vs-spec trace, reports/gate-3-spec-trace.md)
51. Formulation F-0.3 **amendment 2** (rules/wording only; LP, duals, thresholds unchanged, version string stays `F-0.3`).
    (a) §7.4a.1: a `switches` key the code does not implement is a `DataError` whatever its value (incl. reserved
    later-gate keys); implemented at Gate 3: `tx.model`, `tx.dcpf_form`, `tx.ref_bus`, `scaling`; unknown `tolerances`
    keys and a non-string `tx.ref_bus` are `DataError`, not `TypeError` (G3-5 found `tx.dcpf_formm: ptdf` silently ran
    angle; this trace found `tx.losses: true` silently ignored). (b) §7.4a.6 `congestion_rent` per island-hour (was
    summed over islands per hour; residuals of two islands could cancel). Non-toy MW warn/fail split stays unbuilt for
    all four MW checks and is specified in Gate 4 (every Gate 3 case is a test system at 1e-6). (c) §7.4a.7: line
    $tol_\pi$ = max of the end buses' $tol_\pi$, line $tol_q$ = `tol_q_abs_mw` (the code's reading); $\mathcal M_i$ members
    must pass their class price check (code); `BLACKOUT` is **not** a marginal member (π = VOLL + μ^use is not a known
    cost; the F-0.3 text was wrong) and becomes a case-(c) bound π ≥ VOLL; storage bounds in case (c) deferred (interval
    only wider). (d) §4 "List cells": the Gate-2 code's join/order rules ratified (transport byte identity freezes them;
    "sorted" in §7.4a.7 for `setter_ids`/`binding_links` was not what the code writes); `island_id` integer, 0-based
    price island under `transport`, k of `ik` under `dcpf`. (e) §8.10: the fingerprint carries the **code's** version
    (`capex.FORMULATION_VERSION`, F-0.3 from Gate 3; §7.4a.9 already masks it in the golden test); `run.json` keeps the
    case's declared version. (f) §8.12: congestion rent per hour/year is read from `flows` (no table). Rejected: changing
    `setter_ids` to sorted order (breaks transport golden); keeping the fingerprint at F-0.2 (hides the formulation
    change; §7.4a.9 was written to let it differ). Code fixes: G3-6-fix2/fix3 in PLAN.md.
52. Owner (2026-11-27, live reply to the G3-6 questions, `reports/gate-3-spec-trace.md` §4): **yes to all four.**
    (1) Switch keys strict: a key the code does not implement is a `DataError` even at its default-off value (e.g.
    `reserves.enabled: false`), per DECISIONS 51(a). (2) Every run fingerprint, T1–T4 included, changes once as the code's
    `formulation_version` goes F-0.2 → F-0.3 (DECISIONS 51(e)); outputs stay byte-identical. (3) F3-3, F3-9, F3-12,
    F3-13 carried to Gate 4 (F3-9/F3-13 wait for the first `dcpf` case with storage if dcpf is not kept for Gate 4).
    (4) DECISIONS 50 / §8.10a accepted: Gate-2 C7 "byte-identical" reads with health `value` compared at 1e-12
    abs-or-rel, all other bytes exact. G3-7 records these as answered in the Gate 3 decision list.

2026-11-27 (formulation lead, G3-6-fix4 — spec ruling on an empty `tx.ref_bus` list)
53. Formulation F-0.3 **amendment 3** (load rule only; LP, outputs, fingerprint inputs unchanged, version string stays
    `F-0.3`): §7.4a.1 + data-schema rule 11 — `tx.ref_bus: []` is a `DataError` ("names no zone; omit the key for the
    default"); an entry that is not a zone id (incl. `""`) already was. The default reference rule (first zone of each
    island in `zones.csv` order) is asked for only by omitting the key; a non-empty list may still leave islands unnamed
    (they take the default). Reasons: (a) one spelling per meaning — absent and `[]` would be two `case.config` values,
    so two fingerprints (§7.4a.9 "absent stays absent") for the same LP; (b) consistent with the strict-key rule
    (DECISIONS 51(a)/52(1)): an empty list is more likely a script's empty selection than a request for the default.
    Rejected: `[]` = default (silent, and the fingerprint split). Effect: the strict xfail
    `test_loader_empty_ref_bus_list_is_rejected` in `tests/test_g3_fix3.py` is right as written (no verifier change);
    G3-6-fix5 builder makes the loader raise, verifier removes the xfail marker. Found by G3-6-fix3.

2026-11-27 (owner, live reply "Approve proceed" to reports/gate-3-review.md)
54. Owner answered **yes to all 10 Gate 3 review items**: (1) P5a–P5f within tolerance, LMPs matched at 0.01 (published row
    reproduced independently; Li & Bo table not read); (2) health checks, UNEXPLAINED = 0, CONGESTION_LOOP α correct; (3) M7–M10
    caught; (4) `transport` default and Gate 1 results unchanged; (5) §7.4a / F-0.3 amendments 1–3 accepted; (6) `pjm5` provenance
    accepted, licence `verify` = internal test use only, never shipped to clients; (7) `dcpf` kept as an option for Gate 4
    RTS-GMLC, `transport` stays default; (8) merge `gate-3` → `main`, Gate 3 DONE; (9) delete branch `g2-7b-broken-hash`;
    (10) markets notes (a)–(c) go into the Gate 4 criteria draft (P12), (d)–(f) are later-gate notes (PJM zonal gates).

2026-11-27 (owner, live reply "Approve all" to the P12 draft `docs/gates/gate-4.md`)
55. Owner **approved the Gate 4 criteria** (`docs/gates/gate-4.md`, drafted on `prep` as P12, copied to `gate-4` unchanged
    except its status line) and answered **yes to O1–O7**: (1) the 336-h PLEXOS DA window (p063–p067) is the Gate 4
    reference, full year for health/performance only; (2) a 73-bus nodal variant is the `dcpf` case; (3) S1 HVDC 113–316 as a
    controllable link, key absent = `controllable` (an A1 deviation), `exclude` = ablation; (4) LMPs reported, not judged,
    replacing benchmarks §6 "zonal price MAE ≤10%" for G4; (5) judge on the PLEXOS-aligned fleet (CSP, storage removed), storage
    checked by R4-NS and fixtures; (6) S2 storage interval conditional on the solved water value; (7) [P] tolerances C1 5%,
    G1 3 pp, budgets window ≤60 s, full year ≤5 min / 4 GB, R4-NF outside CI. Branch `gate-4` created from `gate-3`; the
    P11 architecture draft travels with it as an input (its own O1–O6 stay open). Spec changes S1–S5 land in G4-1 (F-0.4).

2026-11-27 (formulation lead, G4-1 W-spec, gate-4.md §3 S1–S5)
56. Formulation **F-0.4** (code `capex.FORMULATION_VERSION` F-0.3 → F-0.4; every fingerprint changes once, canonical outputs
    of T1–T4 and `pjm5` unchanged except one new `dcpf` health row, removed before the golden compare, §7.4a.9). Loader
    accepts F-0.2/F-0.3/F-0.4; the F-0.4 inputs (`links.link_type`, `tx.dc_links`, `audit_profile`) require `F-0.4`.
    (S1, §7.4a.12) Controllable DC link: `link_type` ∈ {`ac`, `dc`} (blank = `ac`); a `dc` row is a zero-cost `flow`
    column with bounds $-F^-\le f\le F^+$ (asymmetric allowed, 0 in either direction = `DataError`), injection pair in `bal`
    / `bal_sys` / `ptdf_flow` (hook H1), no `kvl` row; islands from AC lines only; $\mu_k=\pi_e-\pi_o$; rent identity per
    rent component (islands + all DC links); price-setter per price component (islands + DC links strictly inside limits)
    with free-DC rows in $\hat\Phi$; `link_inconsistent` evaluated on DC links. Switch `tx.dc_links` absent = `controllable`
    (owner's A1 deviation, DECISIONS 55(3)), `exclude` drops `dc` rows after validation (ids in `run.json`
    `excluded_links`); a `DataError` outside `dcpf`. Replaces §7.4a "no HVDC/transport links mixed with lines".
    (S2, §7.4a.7; closes F3-9/F3-13) Storage not in $\mathcal M_i$ adds idle / discharge-at-limit / charge-at-limit rows to
    the case-(c) interval LP at the solved $v$, relaxed by $tol_\pi$; solver status mapped to an enum (UNBOUNDED and
    UNBOUNDED_OR_INFEASIBLE → ±∞ after a feasibility pre-check of the solved point; anything else, or NaN, = failed solve);
    new check `price_setter.loop_interval` (count, pass 0). (S3, §3; closes F3-3) top-level `audit_profile` ∈ {`exact`
    (default), `standard`} for `balance`, `storage.soc_recompute`, `kvl.recompute`, `ptdf.recompute`; under `standard`
    the keys `bal_residual_mw`/`kvl_residual_mw` are `DataError`. (S4, §6.1; closes F3-12) general column/row unscaling
    rule; θ reduced cost and `ref_angle` use $k=1$. (S5) benchmarks §6 G4 row: 336-h window, LMPs reported.
    Details decided here (gate-4.md left them open): F-0.4 version gate on the new inputs (same pattern as dcpf ⇒ F-0.3);
    DC rating 0 in either direction is an error (no one-way links yet, avoids a link stuck at a bound at f = 0);
    `tx.dc_links` under `transport` is an error while `tx.dcpf_form`/`tx.ref_bus` stay "ignored" (F-0.3 behaviour kept,
    changing it would move fingerprints; harmonise if A1 is adopted); S2 rows relaxed by $tol_\pi$ so the solved point
    always passes; storage with $P\le tol_q$ and simultaneous charge/discharge add no row (interval only wider there);
    new health row kept even when vacuous (value 0) rather than emitted only when case (c) occurs.
    Rejected: S1 exclusion as default (drops a tie at its limit 96% of reference hours), a fixed 100 MW injection
    (reference reverses in 20 h), a DC link as an AC line with tiny reactance (wrong physics, conditioning); S2 full-dual
    interval with $v$ free (needs the whole storage dual system in the tiny LP; owner chose conditional, 55(6)); S3 a
    test-system flag inferred from provenance (`is_toy`) — implicit, and `pjm5` is observed data yet a test system.

2026-11-27 (formulation lead, G4-1 heat-rate choice; DECISIONS 38 P5 note)
57. Heat rate from a piecewise fuel curve (formulation §2.4): $HR_r$ = secant incremental rate $(F_N-F_0)/(P_N-P_0)$ over
    the operating range, or the full-load average $F_N/P_N$ when the curve is flat ($F_N\le F_0$, RTS nuclear); **no
    no-load term** before the UC gate (Gate 11); intercept kept as `x_noload_mmbtu_h`. Ratifies the RTS-GMLC converter
    (`cases/rts_gmlc/README.md`, cell provenance derived L1). Reasons: (a) the LP has one linear cost per unit and no
    commitment, so the price it can form is an incremental cost; the secant is the MW-width-weighted mean of the
    `HR_incr` segments, i.e. the best single incremental rate over the range; (b) zero new columns or rows; (c) the
    missing no-load cost is a separate, measured line (gate-4.md C2 basis gap, 4.9% in the window), not mixed into
    dispatch error. Rejected: full-load average heat rate (folds no-load fuel into MC, overstates marginal cost and
    prices, distorts merit order between units with different no-load shares); piecewise segments as separate columns
    (3× thermal columns; without Pmin/commitment the lowest segment is dispatchable from 0 MW, so the extra accuracy is
    spurious until UC); `HR_incr` of the last segment (overstates the price at partial load). Accuracy cost flagged in
    §2.4/§9: flatter intra-unit price steps; cost understated by no-load fuel.

2026-11-27 (builder, G4-4)
58. Window runs load (formulation §1.2 weight identity): when every period is `rep_kind = full_block` with $w_p=1$, the load
    check is $\sum_p w_p\le D_y/3$ instead of equality. Reason: the Gate 4 judged runs (R4-Z/C/N/NS, gate-4.md §2) and the
    B1 test restrict `rts_gmlc*` to p063–p067, which sums to 5 blocks, not 122; F-0.4 text required the identity with no
    exception, so those cases could not load. Every other case keeps the equality. Also (S4 implementation reading):
    `duals_raw` lists θ reduced-cost rows only where nonzero, so the pjm5 `duals_raw.csv` stays byte-identical; the
    `price_setter` cells `price_lo`/`price_hi` are `None` (empty in CSV) instead of NaN where no interval applies.

2026-11-28 (owner, live session: "Accept your recommendations on all questions", answering G4-5/G4-6b)
59. (1) R4-NF full-year jobs: `r4nf` and `r4nf-tests` timeouts raised 30 → 120 min in `gate4-fullyear.yml` (R4-F jobs
    stay at 30); R4-NF remains report-only (gate-4.md §8). (2) `gate4-fullyear.yml` copied to `main` (dispatch-only use,
    `contents: read`, inert unless dispatched or its own path changes; same scope as DECISIONS 39/41) so later items can
    `workflow_dispatch` it with `--ref gate-4`. (3) Performance ledger keeps the local rows, with the Actions R4-F numbers in
    its footnote and the evidence file. (4) G4-6b complexity verdicts accepted as proposals for the G4-8 review:
    `tx.dc_links` keep (default `controllable`); `tx.model=dcpf` keep as option, default `transport`. Still open (no
    recommendation was given): C1/G1 accept-as-UC-gap vs fail, and the S2b closure route — owner rules at G4-8.

2026-11-28 (formulation lead, G4-7 spec trace, reports/gate-4-spec-trace.md)
60. **F-0.4 amendment 1** (audit rules only; LP, fingerprint inputs and every canonical output of T1–T4 and `pjm5`
    unchanged; `capex.FORMULATION_VERSION` stays F-0.4). (a) §7.4a.7: a `TIE_AT_BOUND` unit joins $\mathcal M_i$ only at
    an exact tie $\lvert\pi_m-c_m\rvert\le\varepsilon_{tie}=10^{-7}$ \$/MWh (fixed constant). Cause of the R4-NX
    `price_setter.loop_alpha` fail (2.4e-3, evidence §14): `321_cc_1` at 0 MW with $c_m-\pi_m=3.6\times10^{-3}$ passed the
    $tol_\pi$ = 0.01 label check, entered $\Phi z=c_{\mathcal B}$ as a third row for two unknowns, and the min-norm
    weights could not satisfy an inconsistent system. A scratch run with the rule gives R4-NX 31/31 pass (loop_alpha
    9.6e-12) and leaves R4-N (2.0e-11) and R4-NS (2.3e-12) passing. (b) Resource-bound rows of the interval LP are exact;
    only S2 rows are relaxed. (c) A failed interval side gives `primary_class` `UNEXPLAINED` (§4 Step 2 wins over the
    F-0.4 wording "keeps class CONGESTION_LOOP"); `loop_interval` counts failed sides. (d) M13/M16 hooks named
    (`capex.audit.loopsetter._storage_bounds`, `capex.audit.loop.side_value`). (e) §7.4a.13 resolves the 8 G4-3 SPEC-GAPs,
    incl. the reachability condition for case (c) and a constructive S2b fixture (interior candidate build); whether
    Gate 4 needs S2b closed stays an owner ruling at G4-8 (DECISIONS 59).
    Rejected: loosening `loop_alpha` to $tol_\pi$ (would hide real α errors of the size M7–M10 produce on non-toy cases);
    using the solved bus price as $c_b$ (makes the check true by construction); dropping case (b) least squares for an
    LP fit (more code, same inconsistency). Accuracy cost: none; the dropped unit is not marginal (nonzero reduced cost).

2026-11-28 (owner, live session: "Yes to all", answering reports/gate-4-review.md decision list 1–11)
61. (1) C1/G1 fails on R4-Z/C/N are accepted as an **explained UC gap**, **conditional on G4-9**: the verifier reruns R4-C
    in the independent scipy harness with PLEXOS commitment fixed (g ∈ [Pmin·u^PX, Pmax·u^PX]); no `src/capex/` change.
    If C1 ≲ 2% and coal/gas-CC ≤ 3 pp, the 6 red test ids become `xfail(strict=True)` citing this entry (thresholds
    unchanged) plus a non-judging regression pin (C1 7.1 ± 0.5 pp; coal/gas CC ± 0.5 pp); targets carry to Gate 11 at
    2% / 2 pp. If the diagnostic does not confirm UC, Gate 4 stays open and the cause is sought in the data. No min-gen
    proxy in the model at this gate (DECISIONS 26). (2) L1/L2/P1/U0 reported with gap labels: accepted. (3) Health,
    UNEXPLAINED = 0, storage under dcpf (R4-NS, S2a/S2c): accepted. (4) H1a–e, A1, U1, B1, N1 and M13–M16: accepted.
    (5) Golden identity T1–T4 + pjm5 and F-0.4 with amendment 1 (DECISIONS 60): accepted. (6) Performance ledger
    accepted; R4-NF recorded as "did not finish in 120 min", report-only; the r4nf/r4nf-tests jobs leave the push trigger
    (dispatch only). (7) `tx.dc_links` keep, default `controllable`; `tx.model` dcpf as option, `transport` default.
    (8) K4–K6 and provenance accepted; cell-level assumptions book deferred to Gate 5 (F4-3). (9) S2b: strict xfail
    accepted; constructive candidate-build fixture carried to Gate 5. (10) Merge `gate-4` → `main` and mark Gate 4 DONE
    **after** G4-9 confirms and the xfail conversion turns CI green on `gate-4` (merge in a live owner session; scheduled
    runs never merge). (11) Gate 5 carry list (review §5: F4-3, F4-5, S2b fixture, F4-8/F4-9 notes, optional secant
    heat-rate sizing) and markets forward notes (a)–(e) are inputs to the Gate 5 criteria draft (prep P13).
62. (owner, live session 2026-11-28) (1) **Gate 4 DONE**: G4-9…G4-11 complete, CI green on `gate-4` (run 46154900942); `gate-4` merged into
    `main` (incl. `gate4-fullyear.yml`); `gate-5` created from `gate-4`. (2) **New Gate 12a — must-run min-gen proxy**, its own gated feature
    before the PJM scoreboard (Gate 14), because the Gate 4 UC gap (coal +8.4 / gas CC −10.3 pp on RTS-GMLC, 92% of it from Pmin
    commitment) would otherwise dominate the first PJM backcast. Simplest form first (DECISIONS 26): linear per-unit output floors for
    must-run classes, no commitment variables, switch default off, ablation + complexity-ledger row; proven on RTS-GMLC before PJM.
    Chosen over moving Gate 11 (linear UC) earlier because it is smaller; Gate 11 stays where it is and supersedes the proxy. This
    revises the "no min-gen proxy at this gate" note in DECISIONS 61(1) for later gates only. Criteria drafted in prep P14.

2026-11-28 (owner, live session: "Yes to all", answering docs/gates/gate-5.md §12 questions 1–19, prep P13)
63. **Gate 5 criteria approved** (`docs/gates/gate-5.md` revision 2, drafted on `prep` as P7/P13, copied to `gate-5`
    unchanged apart from the status line; spec draft `docs/drafts/gate5-rep-periods-spec.md` copied with it). Yes to:
    (1) Ward + medoid only, no seed; (2) forced-period defaults (peak load, peak net load, VRE drought, max fuel price on;
    `min_margin` off until Gate 14; forced $w=1$, never the remainder); (3) rescale load/VRE/fuel by default;
    (4) one full-chronology expansion reference X0 on RTS-GMLC as a test-only exception to DECISIONS 3, never on PJM;
    (5) build `rts_gmlc_x` (candidates gas CT/CC, wind, PV, 4-h battery, 100-h LDES; load × 1.15; ATB or `assumed` costs);
    (6) fuel feature tested on a synthetic daily-gas fixture, scored at Gate 14; (7) regression ε = max(1% rel, spread
    over `n_periods` $n^*\pm2$) replaces "5 clustering seeds"; (8) default `n_periods` by the §2 sweep rule;
    (9) remainder → nearest non-forced period; (10) §4 tolerances as proposed; (11) weighted rep-period PDC is the primary
    price check (Q7 trimmed $W_1^{[0,0.95]}$ ≤ 0.05 vs R0), upper tail `baseline` until Gate 9, `onpeak_mismatch_share`
    reported (closes architecture-spec O4, O5); (12) feature-block contract (architecture-spec §A) adopted at G5-1 with
    F4-8 as accepted deviations; `ra.prm` waits for Gate 7, its toy renamed T7p; (13) goldens refreshed only at gate
    boundaries from approved code (closes O6), first refresh = F4-3 `assumptions.md` at Gate 5 start (G5-2);
    (14) `net_of_btm = true` + `solar_rtpv` in the same zone is a `DataError`; (15) S2b: constructive candidate fixture,
    fallback hook-level test with S2b staying strict xfail; (16) F4-5 status enum in Gate 5 (G5-2); (17) full-year runs
    and the sweep only via `workflow_dispatch` in `gate5-fullyear.yml` (60-min jobs), file copied to `main` by the owner;
    (18) HR-S secant heat-rate sizing on R4-C, one report-only run; (19) must-run watch reported as Gate 12a's baseline.
    Work items G5-1…G5-10 (gate-5.md §10) entered in PLAN.md; STATUS → IN_PROGRESS. architecture-spec O1–O3 stay open (Gate 7).

2026-11-28 (G5-1 W-spec, formulation lead; scheduled run; implements DECISIONS 45, 63 — owner judges it at the Gate 5 review, gate-5.md §11 item 9)
64. **Formulation F-0.5** (`docs/formulation.md`; benchmarks.md and data-schema.md edited in the same commit). (1) New §0
    **feature-block contract** A1–A10 (architecture-spec §A) with accepted deviations: F4-8 (`tx.dc_links` DC rows read and
    hashed under `exclude`, DC columns inside `flow`); `storage.inter_period` default `flagged` (≡ `off` on every case
    without a `long_duration = true` resource, i.e. all cases to date); declared row-family replacements (A4) for linked
    storage and period data. (2) §7.1 **representative periods** = the approved draft (gate5-rep-periods-spec §7.1, edits
    E1–E2): Ward + medoid, no seed (`seed` manifest key not read by `ts`), forced $w=1$, remainder to the nearest non-forced
    period (§1.2 updated), rescale, fit report; `clustered` needs a full-year source case. §7.1.10 = architecture-spec §C
    (weighted rep-period PDC with exact $W_1$ and trimmed $W_1^{[0,0.95]}$, reconstruction calendar for monthly means,
    daily spreads with $n_{p,k}$, M1.3 info, period-selection check C6), plus the must-run watch (note e) and
    `lmp_components = energy+congestion` (note d). Scoreboard files go to `reports/scoreboard/<run_id>/`, not into run
    outputs, so canonical outputs are unchanged. (3) §7.2 **inter-period storage** = the draft, plus E5: rows unchanged
    under `dcpf`, §7.4a.7 S2 rows read $v$ from the non-cyclic `st_soc`, `storage.link_recompute` follows `audit_profile`;
    outputs `storage_link.csv`, `soc_chron.csv`. (4) §8 **hook 13** (gate-5.md calls it "hook 12"; 12 is already the
    network hook, so the number moves, content unchanged) and the seven health checks; mutation hooks M11–M17. (5) §2.4
    **heat-rate convention for all cases** (note a): secant incremental over the operating range whenever two points are
    known; full-load average only when $F_N\le F_0$ or one rate is known; test on the curve, not fuel type (F4-9).
    (6) §1.4/data-schema **`net_of_btm` rule** (note c; DECISIONS 63(14)), applied to every case version.
    (7) benchmarks.md: §2 price series per DECISIONS 45, M1.3 → `info`, trimmed M1.4 rule, §5 "until Gate 9",
    regression ε = max(1% rel, spread over $n^*\pm2$) (DECISIONS 63(7)), G5 ladder row = gate-5.md §4, scoreboard columns
    `curve_basis`, `lmp_components`; all gate numbers in benchmarks.md and the formulation §7 sketches renumbered to
    DECISIONS 43. (8) **Versioning:** every F-0.5 input (`ts.*`, `storage.inter_period`, `rep_kind = remainder`) requires
    case `formulation_version: F-0.5`; `capex.FORMULATION_VERSION` becomes `F-0.5` in the builder commit that first accepts
    an F-0.5 case (every fingerprint changes once; F-0.2–F-0.4 canonical outputs unchanged, A10). `ra.prm`
    (architecture-spec §B, O1–O3) is not in F-0.5; it waits for Gate 7, its toy renamed T7p. Not done here (not in the
    G5-1 list): architecture-spec §D E4 (a `docs/gates/README.md` pointer to §0) — left for the PM at the Gate 5 review.

65. **G5-2 builder choices** (F4-3, F4-5; no formulation change). (1) `resolved_provenance` is an in-memory `Case` field, one row
    per non-null value cell of the provenance tables; `link_type` is excluded (a format flag; the book must not depend on it,
    7.4a.12). The parquet file of data-sources.md is not written yet. (2) Book section 2 replaces the per-table mix by the
    per-family mix (observed/derived/estimated/assumed shares of cells, and of `k0_mw` for resource families; families
    capacity, heat rate, VOM, FOM, capex, fuel price, load, profiles, `other`; no outage cells exist yet); the est_level split
    is not shown. Section 7 lists every cell-level override as its own line. T1-T4/pjm5 `assumptions.md` goldens refreshed once
    (DECISIONS 63(13)); other golden bytes unchanged. (3) `SolveStatus` (OPTIMAL, INFEASIBLE, UNBOUNDED,
    UNBOUNDED_OR_INFEASIBLE, OTHER; str values equal the old HiGHS strings so `run.json` is unchanged); the scipy adapter returns
    its status instead of raising (`run.solve_case` still raises `SolverError` when not optimal).

66. **G5-3 data-lead choices** (no formulation change). (1) `rts_gmlc_x` is built by `scripts/convert_rts_gmlc.py` (reproducible): full
    `rts_gmlc` fleet + 17 candidates `x_<zone>_<tech>` (gas CT/CC, 4-h battery, 100-h LDES with `long_duration` in r1–r3; wind in r1, r3;
    PV in r1–r3; r2 has no existing wind), wind/PV on the capacity-weighted existing zone profile, `xmax = inf`, load × 1.15
    (peak 9,421 MW). **Costs are not NREL ATB:** the ATB file is not in the repo and the workspace has no network, so candidate
    costs are stylised 2024$ values of ATB-2024 / AEO2025 / Sepulveda-2021 order of magnitude, `method=assumed`, `confidence=low`,
    source_id `rts_gmlc_x_assumed`, one basis string per cost cell; real WACC 7 % simple CRF; ATB level-4 values replace them when the
    file is available (Needs owner). (2) F4-9 done: the converter tests `F_N > F_0` on the curve (≥ 2 points), not fuel type;
    every `rts_gmlc*` byte is identical after regeneration. (3) Synthetic T6 cases `T6_365day`, `T6_forced`, `T6_fuelconst`,
    `T6_calendar` (+ daily-gas fixture `fuel_prices_daily.csv`) from `scripts/make_t6_cases.py`, source_id `synthetic_t6`. `T6_forced`,
    `T6_fuelconst`, `T6_calendar` declare `formulation_version: F-0.4` so the current loader reads them (a test copy sets F-0.5 and
    `ts.*`); `T6_365day` declares F-0.5 (the `remainder` period is an F-0.5 input) and is rejected by the current loader until G5-5.
    (4) `net_of_btm` was already present (false) on every case's `load_meta.csv`; the loader reads it; no loader change.
67. **Owner, 2026-11-28 (live reply after G5-3): stylised `rts_gmlc_x` costs are OK for now.** The `assumed`/`low` candidate
    costs of DECISIONS 66(1) stand for Gate 5 work and evidence runs; the NREL ATB download is not a Gate 5 blocker and is no
    longer an open owner item. ATB level-4 costs replace them when the data is fetched for a later gate (latest by Gate 14, PJM).
68. **Owner, 2026-11-28 (live reply after G5-4): `net_of_btm` loader rule — yes to both.** (1) The builder adds the spec's rule in
    G5-5: `net_of_btm = true` with a `solar_rtpv` resource in the same zone is a `DataError` (gate-5 §8(c), data-schema 2.3,
    formulation 1.4, DECISIONS 63(14), 64(6)), for every formulation version; this supersedes "no loader change" in DECISIONS 66(4).
    (2) A non-boolean `net_of_btm` value is a `DataError`. The strict-xfail tests in `tests/test_gate5_carry.py` become passes.
69. **G5-5 builder choices** (spec-silent; data-schema §1/§5 and formulation §7.4a.9 lines updated, no LP change). (1) `capex.ts` package;
    `ward_medoid(X, k)` returns `(labels, {label: medoid row})`, deterministic, no seed. (2) Zone weights renormalised over the series
    left after dropping; an event that overlaps no block or lies outside the year, and `ts.n_periods` larger than the pool, are
    `DataError`. (3) `ts_fit.csv` series names `load:Z`, `wind:Z`, `solar:Z`, `net_load:Z`, `system_load`, `system_net_load`,
    `fuel:hub`, `corr`; `ts_rescale.csv` columns `series,s_q,residual,residual_rel`; `ts.feature_dropped`/`ts.forced_skipped` infos
    only in `periods_meta.json`. (4) `periods.csv`/`block_map.csv` written for every F-0.5 run; under `full_blocks` without remainder
    `block_map.weight_fraction` = $w_p$ (= 1). (5) `Case` gains `ts`, `block_map`, `phi`; `case.tables` stays the source tables, so
    the fingerprint `tables` component is equal for `full_blocks` and `clustered` (T6a); new fingerprint component `ts`.
    (6) Loader checks resources before periods (only multi-fault error order changes). (7) `capex.FORMULATION_VERSION` stays `F-0.4`
    pending the owner question in PLAN.md (tests pin it). (8) `storage.inter_period` accepted as a switch key only until G5-6.
70. **G5-6 builder choices** (spec-silent; no LP change with `inter_period=off`). (1) A linked set $R^{LD}$ exists only when `case.ts`
    is set (F-0.5); `off` → none, `flagged` → `long_duration`, `all` → every storage resource; `soc`, `st_soc`, `st_emax` keep their
    families, `st_emax` restricted to unlinked ids; rows identical under `transport` and `dcpf`. (2) `soc_b` dims (resource, block_j)
    over linked resources only. (3) `storage.link_duals`: an envelope is interior when > `tol_q_abs_mw`; at its bound only the residual
    sign is checked, relative to max(1, |Σy|). (4) `storage_link.csv` adds `equiv_cycles_yr` = Σ w·d / E_r; `soc_chron.csv` holds e^chr.
    (5) Scoreboard locations = zones, plus a load-weighted `system` row only when >1 zone; degenerate hours (DEGENERATE,
    INVESTMENT_MARGIN, BLACKOUT) enter every metric at the interval midpoint. (6) `scoreboard.run(run_dir, dest, reference_dir=None,
    case_dir=None)`; all rows `status=baseline`; M1.3 not computed (no actuals). (7) Must-run tol_q = `Tolerances().tol_q_abs_mw`.
    (8) `capex.FORMULATION_VERSION` stays `F-0.4` pending the owner question.
71. **G5-7 builder choices** (spec-silent; no `src/capex/` change). (1) Provisional n* = 16 (`GATE5_NSTAR` in `ci.yml`, `n_star`
    default in `gate5-fullyear.yml`); G5-8 replaces both with the chosen n*. (2) C(n)/X(n) leave `storage.inter_period` at the code
    default (`flagged`, gate-5 §2 "defaults"); R0, X0, RS, FY use `all`; R0c `off`. (3) `scripts/gate5_fullyear.py` stages each run
    as a temp F-0.5 variant (`case_id = <case>_<label>`); repo `case.yaml` files stay F-0.4. (4) RS reuses the Gate 4 window
    p063–p067 (as `tests/rts_compare.make_window_case`). (5) FY re-solves X(n*) in its own job (no artifact download), then fixes its
    builds as existing units (k0 = new_mw, e0 = new_mwh, xmax = 0; unbuilt candidates dropped). (6) Scoreboard references: C<n> vs R0,
    X<n> vs X0; R0c, RS, FY unreferenced. (7) Jobs fail only on health `fail`; `warn` passes. (8) §2 thermal aggregation for X0 > 60 min
    not implemented; applied only if Actions shows the overrun.
72. **Owner, 2026-11-29 (live reply after G5-7): thermal aggregation yes; workflow copy deferred.** (1) If X0 exceeds 60 min on
    Actions, aggregate thermal units by (zone, tech, MC rounded to $1/MWh) in both X0 and X(n), per gate-5 §2, and the evidence
    says so. (2) The owner copies `gate5-fullyear.yml` to `main` and dispatches it on the morning of 2026-11-29; G5-8 is blocked
    until then, and scheduled runs before that take prep item P14 instead (gate items stay in order; nothing later than G5-8 starts).
73. **Owner, 2026-11-29 (live reply after G5-8): yes to all six G5-8 questions** (`reports/gate-5-evidence.md` "Needs owner").
    (1) Default `ts.n_periods` = 12 (n* by the gate-5 rule; 16 fails Q14 on X16, 0.120 > 0.10; runner-up 24). `GATE5_NSTAR` in
    `ci.yml` and the `n_star` default in `gate5-fullyear.yml` on `gate-5` change 16 → 12 now; the code default lands with the builder
    item G5-8a (formulation §7.4a table updated). (2) Gate 5 is judged with Q3 and Q15 recorded as vacuous (`rts_gmlc_x` builds
    nothing: Z_inv = 0 in X0 and every X(n), so FY16 = X0); a follow-up item redesigns `rts_gmlc_x` so candidates get built, then the
    X runs are re-dispatched (~1 h of Actions). (3) n* = 12 stands although Q11/Q12 would fail it without the 0.1%-of-Z^var
    storage-revenue floor. (4) Builder item: fix the `_wcorr` constant-series guard in `src/capex/ts/fit.py` (float-noise variance
    ~1e-31 passes `va > 0`, giving a spurious corr_max_abs 2.0 on C48) and re-run C48. (5) Verifier item: replace the T6i fixture or
    period count so its vacuity guard 0 < share < 1 can hold; strict xfail stays until then (supersedes the G5-6 question).
    (6) HR-S closes as a report only; the secant heat-rate rule (DECISIONS 57) is unchanged.
74. **Owner, 2026-11-30 (live reply): takes the recommendations.** (1) Gate 5 is signed off without waiting for P15: G5-10's
    review states plainly that Q3/Q15 pass only because `rts_gmlc_x` builds nothing; the P15 redesign and its Actions
    re-dispatch follow on `prep` and report against Gate 5 afterwards. (2) Gate 12a criteria (`docs/gates/gate-12a.md` on
    `prep`, P14): yes on questions 1–12, no on 13; criteria approved and frozen as drafted with those answers. (3) The G4-3,
    G4-4 and G4-6a "Needs owner" entries were settled by the Gate 4 sign-off (DECISIONS 61–62) and are closed.
75. **Owner, 2026-11-30 (live reply): yes to all open recommendations.** (1) P11 architecture spec (`prep`) O1–O6 all yes:
    PJM reserve requirement stated as forecast peak × FPR; existing storage duration rounded down for its ELCC class;
    candidate storage has fixed duration (one candidate per 4/6/8/10 h class) when the reserve margin is on; PDC upper
    tail (p95+, hours > $100) reported only until ORDC, trimmed distance enforced before then; weekday/weekend mismatch
    of representative periods tracked; golden outputs for switch-off identity tests refreshed only at gate boundaries,
    from the approved branch. (2) DECISIONS 58 confirmed as built (loader accepts Σw ≤ D_y/3 when every period is a
    `full_block` with w = 1); no `case.yaml` window key. (3) Multi-year design (`docs/drafts/multi-year-design.md` §6)
    O3–O12 all yes as recommended. (4) Branch `g2-7b-broken-hash` deletion and branch protection on `main` stay owner
    actions on GitHub (the cloud workspace is refused both, 2026-11-30).
76. **Owner, 2026-11-30 (live): capacity expansion must be tested thoroughly soon — new Gate 5b, right after Gate 5 and
    before the GenX cross-check (Gate 6).** Reason recorded: `rts_gmlc_x` builds nothing (X0 peak 9,421 MW vs 14,550 MW
    installed, max LMP $33.83/MWh, no reserves or capacity requirement until Gates 9/16, so an energy-only LP earns no rent
    to cover any candidate's fixed cost; gate-5-evidence §8), which left Q3/Q15 vacuous. Gate 5b scope: correctness and
    optimality of builds (expected-build cases incl. P15, analytic expansion toys, zero-profit/rent ≤ cost certificates,
    invariance and perturbation tests, an independent LP cross-check of builds, X(n) vs X0 build error) and efficiency
    (runtime/size/memory scaling and solver-option study, feeding the performance ledger). Criteria drafted in prep P16,
    approved by the owner at the Gate 5 → 5b boundary. Existing gate numbers stay (same pattern as Gate 12a, DECISIONS 62).
77. **Owner, 2026-11-30 (live): build decisions are linear; the dashboard's Model results tab refreshes itself.**
    (1) Capacity expansion is an LP: every build variable (MW, MWh, transmission if ever added) is continuous with
    0 ≤ x ≤ X^max. No integer or binary variables anywhere (unit size, lumpy builds, commitment stay linearized per
    DECISIONS 46), to keep solve times low. A feature that would need integers is redesigned as a linear relaxation or
    goes to the owner first. Gate 5b tests the LP builds (zero-profit for interior builds is exact only because they are
    linear). (2) After any work item that adds or changes a case under `cases/`, or changes `src/capex/` (a new feature
    with its test cases), the session runs `scripts/export_dashboard.py` and publishes its datasets, per
    `docs/status-dashboard.md`. The export finds cases itself (every `cases/*/case.yaml`), re-solves only what changed
    (input and code hashes cached in `reports/dashboard/`), runs lighter variants for heavy cases listed in
    `scripts/dashboard_cases.yaml` (12 representative periods for `rts_gmlc_x` and the nodal cases), and writes ranked
    key findings per case (health, builds and cost recovery, binding constraint families, congestion, price extremes,
    price-setters, change since last export, LP size and solve time). Prep-only sessions (no `src/capex/` or `cases/`
    change) skip it.
78. **G5-9 spec trace (formulation lead, 2026-12-01; `reports/gate-5-spec-trace.md`).** (1) No blocker: `capex.ts`,
    `storage.inter_period`, `capex.scoreboard` and the F-0.5 loader rules implement F-0.5; both Gate 5 blocks pass A1–A10.
    (2) F-0.5 amendment 1 (clarifications, code already conforms unless noted): clustered ids `p001…` and the T6a identity
    assumption; $k_c$ > pool is a DataError; ζ renormalised over surviving series; $e^{chr}$ for $t\le h_j$ (code follows in
    G5-9-fix1); an unknown `ts.forced.fuel_hub` is a DataError (code follows in G5-9-fix1); the `full_blocks` identity
    excludes the `ts` health rows; linking on non-block period sets is allowed (listed order, cyclic); check tolerances for
    "exactly"/"bit-for-bit"; `INVESTMENT_MARGIN` and non-unique loop hours are interval hours in the price sample.
    (3) One fix item G5-9-fix1 (F5-1 remainder rows of `soc_chron.csv`/`link_bounds`, F5-2 unknown fuel hub, F5-3 case
    `tol_q` in the must-run watch; case `cases/T6_365day_ld`); G5-10 waits for it per PLAN. (4) Carries: BLACKOUT sample
    value at VOLL → Gate 9; NERC holiday calendar for PJM on-peak → Gate 13. No Gate 5 evidence number changes.

79. **Owner, 2026-12-01 (live reply after P16): approves the Gate 5b criteria — yes to all 19 questions** in
    `docs/gates/gate-5b.md` §12 (X-family cases incl. `_hgas` 7.00 $/MMBtu stepping, `_lcstor` −30% stepping, `_ret`
    [0.8, 1.1]× replacement; X0 full-chronology exception extended to the X-family only; toys + rule S; certificates C1–C9
    with C2 1e-6/1e-5; build ranges for non-unique builds; I1–I7/P1–P5; verifier's independent `highspy` LP; Q16 regret ≤ 1%
    and Q17 USE no worse than X0; Q18/Q19 on the X-family; n = 8/12/16/24 re-sweep; Actions-only judged timings; §8
    performance targets and solver-default rule; `rep{k}`/`tr{m}` scaling-only; no complexity-ledger feature rows; scoreboard
    note (A) filled in Gate 5b). The criteria are frozen as approved. Still open: the 11 Gate 5 decisions
    (`reports/gate-5-review.md`) and the rest of G5-11 (merge `gate-5` → `main`, Gate 5 DONE, create `gate-5b`, which carries
    `gate-5b.md` from `prep`).
80. **Owner, 2026-12-01 (live reply after scrum 2026-12-01): yes to all 11 Gate 5 decisions** in `reports/gate-5-review.md`.
    (1) T5/T6 pass; health checks, UNEXPLAINED = 0 and mutations caught. (2) n\* = 12 stays the default, on the markets condition
    that Gate 5b re-sweeps n = 8/12/16/24 on the redesigned expansion case and may move it. (3) `storage.inter_period = flagged` default;
    the per-duration-class linking test goes to Gate 5b/15. (4) Complexity-ledger verdicts as recommended; fuel feature decided at
    Gate 14. (5) Defaults unchanged; carry items closed (S2b stays on its fallback). (6) Forward notes (a)–(e) done; F-0.5 with
    amendment 1 accepted. (7) Gate 5 signed off knowing Q3/Q15 are vacuous; markets items and forward notes (A)–(E) feed Gate 5b.
    (8) G5-11 executed in this live session: `gate-5` merged into `main`, Gate 5 DONE, `gate-5b` created from `gate-5` carrying
    `docs/gates/gate-5b.md` from `prep`.
81. **G5b-1 spec F-0.6 (formulation lead, Opus, 2026-12-01; owner live session asked to proceed).** Audit and tooling only;
    the LP is unchanged. (1) formulation §3.1: certificates C1–C7, C9 on every case declaring `F-0.6` (`build_cert.csv`,
    `build_cert_summary.csv`, health family `build`), cost side recomputed by the audit's own annuity code (no `capex.econ`
    import), rent side from unscaled duals × case availability; C8 is a cross-run verifier check. (2) C6 money closure gains
    the term $\sum_{at\_max}(R-C)X^{max}$ (rent of a candidate held at its build limit), missing from gate-5b.md §4's wording;
    it is zero unless a build limit binds (P4 caps one). (3) Switch `audit.build_range` (off | on | tech list), audit-only,
    two auxiliary LPs per tech group with $c^\top x\le Z^*(1+10^{-6})$ after the audit; absent ⇒ byte-identical. (4) L1: any
    integer column is a `ModelError` before the solve (DECISIONS 77); `build.linear` health row on F-0.6 runs. (5) §4 solver
    options: F-0.6 cases accept a fixed option list; runs without a basis (IPM without crossover, PDLP) are timing records
    (`valid=false`, basis-dependent checks skipped). **Reading of gate-5b §8:** it labels S1 (presolve on) "default", but
    the model default is presolve off (DECISIONS 25), so S2 is the baseline and S1 a candidate change under the §8 rule —
    frozen criteria not edited. (6) §8 hook 14 (+ M18–M22) and hook 15 performance record in `run.json` (non-canonical) and
    ledger columns. (7) §10 T5b toys (variants as `_b` case dirs) and rule S. (8) benchmarks.md G5b row (Q16–Q19) and the
    forward-note-A rule for `ref_source_id`/`gate`; data-schema rows for the new outputs. Version: `capex.FORMULATION_VERSION`
    becomes F-0.6 in G5b-4a, with the verifier updating the version pins in the same commit (as G5-8c); fingerprints of all
    runs change once, canonical outputs of every F-0.5-and-earlier case stay byte-identical (A10).
82. **G5b-4a builder choices (builder, Sonnet, 2026-12-02; spec-silent points only).** (1) C1 solver side: the highspy 1.16
    binding of `getDualObjectiveValue` takes an out-parameter and returns only a status, so the adapter reads
    `info.primal_dual_objective_error` (HiGHS's own relative primal–dual objective gap) into `Solution.objective_gap`;
    `build_cert_summary.csv` carries it as `c1_rel_gap_solver` next to `c1_rel_gap_duals` (check 2); `build.dual_objective`
    judges the larger. An adapter without it (scipy) leaves `None` and the row says `info: ... not exposed`. §3.1 C1 reworded
    in the same change. (2) Columns with duration rows but unequal bounds (xP, xE separate) cannot be judged on R − C (the
    duration duals carry rent between P and E): C2/C3 use the effective rent R − (duration terms) = C − `s_recomp` (equal to R
    for generators, the combined column and storage without duration rows); `rent` stays the raw R^P / R^E. `rel_gap` is
    |R_eff − C|/C for `interior` and the signed violation margin for `at_zero` (R_eff − C)/C and `at_max` (C − R_eff)/C, so a
    positive margin above 1e-6 fails C3. (3) C9 adds the primal duration leg (xE − δ̄ xP ≤ 0, δ̲ xP − xE ≤ 0, relative to
    max(1, xE)) to `build.reduced_cost`, since dropping the `st_dur_*` rows (M22) is invisible to the dual recompute. (4) The
    at-max C6 term is written −s_recomp·X^max = (R_eff − C)X^max. (5) π in C5/C6 is the audit's economic price (`eco.pi`,
    unscaled duals), so the PTDF form needs no new access path. (6) `LP.integrality` (default `None` = all continuous) exists so
    L1 is testable: any non-zero entry is a `ModelError` in both adapters before the solve; the HiGHS adapter passes no
    integrality vector and records the vector the model held (`Solution.integrality`) for `build.linear`. (7) Loader: F-0.6
    joins every F-0.3/F-0.4/F-0.5 gate (`F05_FORMULATIONS`); `rts_gmlc_x` (P15) and the whole X-family and T5b toys declare
    F-0.6 (generators `convert_rts_gmlc.py`, `make_x_family.py`, `make_t5b_cases.py` updated). (8) Summary terms: `c1_*`,
    `c6_*` (money, Z^LP, existing, at-max, congestion, blackout, residual, relative residual), `c7_*`.
83. **G5b-4b builder choices (builder + verifier, Sonnet, 2026-12-02; spec-silent points only).** (1) YAML 1.1 reads bare
    `on`/`off` as booleans, so `audit.build_range` accepts `true`/`false` as `on`/`off`; any other non-list value is a
    `DataError`; `on` or a list needs F-0.6; a listed tech with no candidate column is a `ModelError`. (2) The auxiliary solves
    run inside `run_audit` after every main hook (not after `write_outputs`) so `build.range_solve` lands in `health.csv`; main
    tables are unchanged, `health.csv`/`health_report.md` gain that one row only when the key is set. (3) Cost cap row is
    `c'x ≤ Z + ε|Z|` (valid for negative Z). (4) `unique` uses Σx* over all candidate MW columns (gen `x` + storage `xP`) whatever
    techs are listed; NaN width ⇒ `unique=False`. (5) `z_star` is unscaled Z^LP in $/yr; `status_*` carry the adapter string
    (`Optimal`), the verifier compares case-insensitively. (6) Not switched on in `cases/rts_gmlc_x`: one auxiliary LP took
    223–415 s at X(12) (main solve 28 s, ~8–15×, likely the dense cost-cap row) and the case runs at X0 (~1,483 s main solve),
    so an export with the key would take hours. Ranges on X(n*) are run by G5b-6a as the spec says; aux-LP cost goes to the
    G5b-6c runtime study. At X(12), `battery_4h` MW range was [0, 0.017] — effectively unique at zero.
84. **G5b-4c builder choices (builder, Sonnet, 2026-12-03; spec-silent points only).** (1) Option validation: only the keys of
    `solver.options` are checked against the §4 list (the outer `name` is not), only on `F-0.6` cases; defaults such as `random_seed`
    still merge in and enter the fingerprint, so a case may not set `random_seed` itself. (2) Timing record: `valid=false` is the
    fingerprint's `valid` flag (so the fingerprint string ends `-INVALID`); the skipped rows are `basis_valid`, `price_setter.basis`,
    `comp_slack`, `zero_profit`, `build.zero_profit_data` (C2), `build.bound_rent` (C3), `build.reduced_cost` (C9), written with status
    `skipped`, NaN value and detail `skipped: no basis`; `dual_sign`, `revenue_identity`, `storage_reduced_costs`, C5 and C6 still run.
    (3) `stage_s.solve` is the adapter's own timer around `Highs.run()` (as `solve_time_s`), not a second clock. `presolve`/`crossover`:
    the HiGHS 1.16 log has no timer lines, so presolve is the time stamp (whole seconds) of the last presolve-pass line and crossover is
    the IPX `Runtime` minus the time of the last interior-point iteration; null where absent. The adapter now runs with
    `output_flag` on, console off, log to a temp file (results unchanged). (4) `ts` is timed inside `load_case` (`Case.ts_seconds`) and
    subtracted from `load`; `write` times the output tables only (run.json cannot time its own write); `stage_rss_mb` has `load`, `build`,
    `solve`, `audit`, `write`. (5) `run.json` `iterations` is now the map `{simplex, ipm, crossover}`; `conditioning.json` keeps its
    integer (simplex + ipm). (6) Ledger: new columns appended after `ratio` (`machine`, `load s`, `ts s`, `build s`, `presolve s`,
    `crossover s`, iteration counts, `presolve`, `threads`, RSS after load/build/solve); `audit`/`write` times are not measured by the
    ledger (it does not audit). Old rows read back with empty cells. The committed `reports/performance-ledger.md` has hand-added
    tables below the main one that `read_ledger` cannot parse (pre-existing), so `ledger` cannot rewrite that file until they are moved.
    (7) Scoreboard: `scoreboard.run(..., gate=)` sets `gate` and, with a `reference_dir`, `ref_source_id` and `ref_vintage` from that
    run's `run.json`; no `gate` keeps every existing caller's rows byte-identical (the `gate` column existed, always empty).
85. **G5b-7 spec trace (formulation lead, Opus, 2026-12-06; `reports/gate-5b-spec-trace.md`).** (1) No blocker in the F-0.6
    code: C1–C7, C9, L1, `audit.build_range`, §4 solver options, hooks 14/15 and scoreboard note A implement the spec; C6 checked
    independently on `pjm5bus` re-declared F-0.6 (dcpf congestion rent, residual 1e-16 rel). (2) F-0.6 amendment 1 (a): storage at
    its power bound joins `TIE_AT_BOUND` and the `CAPACITY_RENT` at-cap set (never the "with room" set), F-0.6 cases only (A10);
    no new class. All 30 `T5b_vres` UNEXPLAINED hours are a store at P with π = v/η^d exactly, so this answers the technical
    part of owner question d94 (recommendation yes; the owner may still veto at the G5b-8 review). (3) Amendment 1 (b)–(d):
    clarifications ratifying DECISIONS 82(2)–(5), 83(1)–(3), 83(5), 84(1)–(4) (effective rent, C3 on the dual point, C9 primal
    leg, C6 at-max term, cap row Z+ε|Z|, aux-solve placement, per-tech-over-zones range scope, status strings `Optimal`,
    timing-record rows, hook-15 clocks), rule S breakevens from case data (1,889.74 h on `green_cp`), data-schema: F-0.6
    accepts every F-0.3/4/5 input. The S1-presolve carry needed no text (DECISIONS 81(5)). (4) Fix items: G5b-7-fix1 builder
    (storage price-setter, `fix_fleet` int TypeError, unknown build-range tech → `DataError` at load; case `T5b_vres`),
    G5b-7-fix2 verifier (tests for those, plus F5b-1b-4 `_ret`/`_lcstor` certificate params and F5b-1b-5 remaining X(12) I/P).
    (5) Recommendation R-1 (owner): if G5b-6c shows build-range LPs too slow, allow an exact optimal-face formulation
    (complementary slackness with the solved dual) in place of the dense cost row. No evidence number changes.
86. **Owner, 2026-12-09 (live, in the G5b-7-fix2a session): d100 and the open Gate 5b questions.** (1) d100 yes, full run:
    `gate5b-expansion.yml` copied to `main` (96ec042) and dispatched on `gate-5b` with `part=all`
    (run 48217635751). G5b-6b/6c read its `gate5b-all` artifact. (2) Yes to the recommendation on d94 (no new class; storage joins
    TIE_AT_BOUND/CAPACITY_RENT per DECISIONS 85), d95 (`_nodal` Actions only), d96 (keep cases committed until the workflow
    generates rep/tr/nodal), d97 (judge `green_cp` Q17 in G5b-6b), d98 (I6/M21 on the in-memory case), d99 (slow suite only in
    the dispatch workflow, not blocking CI), d101 (optimal-face build-range LPs allowed only if G5b-6c shows them too slow; R-1).
87. **Owner, 2026-12-09 (live): run efficiency and test restructure** ("restructure the tests to avoid long solves"; yes to four
    process changes). (1) Test tiers in `tests/conftest.py`: unmarked = fast (every session, ~4 min on the 2-core workspace, was
    ~7 min); `ci` (~10–60 s each: R4-N/R4-NS nodal RTS runs, T5g dcpf, T6 365-day, M11, xcheck `green_cp`) skipped locally, run in
    GitHub CI (CI=true) or with `CAPEX_RUN_CI=1`; `slow` (X(12) X-family) never runs in a session — only in `gate5b-expansion.yml`
    `part=slow`, one job per case (`CAPEX_SLOW_CASE`), junit + log as artifacts. Sessions may dispatch `part=slow` themselves.
    `CAPEX_SLOW_N=4` lets a verifier smoke a slow test locally (X(12) value pins then may fail). No test assertion or threshold
    changed; only where tests run. (2) A session may do one small follow-on item (CLAUDE.md rule; < 40 min used, [Haiku]/[Sonnet],
    no owner/Actions wait, no new `src/capex/` feature). (3) PM scrum from 4/week to Wed + Sun 6:45pm ET. (4) Finished items and old
    notes moved to `reports/plan-archive.md` (PLAN.md 61 KB → ~21 KB). (5) A question that blocks the next gate item is pushed to
    the owner in the same session. (6) G5b-7-fix2b re-scoped (write + smoke + dispatch); G5b-7-fix2c added (read results).
    CLAUDE.md and `gate5b-expansion.yml` updated on `main` and `gate-5b`.
88. **Verifier, 2026-12-11 (G5b-ci1): `pjm5bus` Gate-3 golden compared by value in three derived files.** Diffing current
    `cases/pjm5bus` (angle, ptdf; highspy 1.16.0) against `tests/golden/gate3/pjm5bus` found no tie or setter change: objective,
    dispatch, flows and `zone_hourly` LMPs are byte-identical; only numeric cells of `price_setter.csv`, `price_setter_loop.csv`
    and (ptdf) `angles.csv` differ, by last-ulp noise (max 7.1e-15 rel; every class, setter id, flag and island cell equal).
    `tests/test_g4_pjm5_golden.py` now compares those three files by value (header, rows and non-numeric cells exact, numbers
    abs-or-rel 1e-9) and keeps 8.10a bytes for every other file; a non-vacuity test shows a 1e-6 price move, a setter-id or
    class change and a dropped row still fail. Not a bug, no code change. Test-side only; the formulation lead may fold it into
    §8.10a wording at G5b-7-fix3.
89. **Owner, 2026-12-11 (live): finish Gate 5b on the core question.** Asked why Gate 5b had run 10 days (15 items done, plan
    grew from ~12 to ~20 items through fix splits, timed-out build-range runs and one-item-per-session pacing), the owner chose
    "cut to the core": (1) remaining gate items are G5b-6b (folding in G5b-7-fix2c) and G5b-8 (folding in G5b-7-fix3 spec wording).
    (2) G5b-5c (build-range speed-up), G5b-6c0 (ledger hand tables) and G5b-6c (full §8 runtime study) move to Gate 6 as carry
    items C6-1..C6-3; gate-5b §8 is reported in the review from data already on Actions, not judged. (3) Q3 is judged against the
    X0 point build; non-unique X0 techs are flagged "range pending (C6-1)", `_lcstor` vs X0 is a carry. (4) A folded item counts
    as part of its host item's deliverable (not a second item under DECISIONS 87). Gate criteria otherwise unchanged.
90. **Owner, 2026-12-11 (live): one session per finding.** A finding that adds no new feature (bug fix, spec wording, test flake,
    data/provenance fix) is one item: the main session fixes it and a verifier subagent writes the judging tests from the spec
    in the same session, without reading the fix diff (builder ≠ verifier kept by role, not by session). The PM no longer splits
    such findings into fix / test / read-results items (Gate 5b's fix1/fix2a/2b/2c pattern). New features keep separate builder
    and verifier items. CLAUDE.md updated on `main` and `gate-5b`.
91. **Owner, 2026-12-11 (live): read Actions results inside Actions.** The cloud workspace cannot download Actions artifacts (proxy
    blocks `*.blob.core.windows.net`; G5b-6b finding F5b-6b-1), so of "allow the host / summarize in Actions / review with 2 of 6
    cases" the owner chose summarize in Actions: new `gate5b-summary.yml` (workflow_dispatch, on `main` and `gate-5b`) downloads the
    stored `gate5b-expansion` artifacts in Actions, runs the verifier's read-only §7 scripts (`scripts/gate5b/g5b6b_q.py`,
    `g5b6b_nconv.py`, `assemble_roots.py`) and commits small text results to `reports/gate5b-data/`. No solves in it.
92. **Formulation lead, 2026-12-11 (G5b-8, was G5b-7-fix3; owner live "run them now"): spec wording only, no LP or code change.**
    (1) Formulation §4 F-0.6 amendment 1: shares may move to the newly matched store class wherever it precedes the old class in
    the §4 order (e.g. `T5b_vres` 24 h CAPACITY_RENT(pv) → TIE_AT_BOUND(store)), not "from UNEXPLAINED only"; prices never change.
    (2) gate-5b §5 I5: "every unordered table" (`periods` row order is chronology). (3) §8.10a gains the DECISIONS 88 value rule
    for the three derived price-setter files.
93. **Owner, 2026-12-11 (live): Gate 5b approved as "done with documented failure" — "proceed" on the review's recommendations**
    (`reports/gate-5b-review.md` §7, all as recommended). (1) §11 q1–4, 8, 9 yes; q5 no: Q3, Q16, Q17 at n = 12 stay recorded as
    **FAIL**, no n\* adopted, 12 stays a provisional default; q6 not judged, solver default kept until C6-3; q7 ledger rows and
    scoreboard baselines deferred to Gate 6. (2) q10 yes: merge `gate-5b` → `main`, Gate 5b DONE with the documented failure (owner
    accepts the departure from "simpler model passes first", DECISIONS 26, because the LP is proven correct and the failure is a
    time-aggregation limit that needs a feature). (3) q11 yes: until C6-5 passes, X(n) results answer price-body and total-cost
    questions only — no build MW, adequacy, scarcity-revenue or storage-value conclusions. (4) q12 yes: the peak-shoulder remedy
    (review §4 option (a), linear) is the **first feature block of Gate 6**, required before Gate 7. (5) q13 yes: FY at n = 16 and 24
    on Actions (C6-4, dispatched in this session). (6) q14 no: n\* not moved to 24. (7) q15 yes: Q17 reworked in the Gate 6 criteria;
    Gate 5b verdict stays FAIL. (8) q16 yes: with `ra.prm` (Gate 7) keep a PRM-off X-family regression. (9) Gate 6 = remedy block +
    GenX cross-check + carry list C6-1..C6-9; branch `gate-6` from `gate-5b`; its criteria are drafted first (G6-0) and need owner approval.
94. **Owner, 2026-12-11 (live, reply to the G6-0 run): Gate 6 criteria approved — "Yes" to all 14 questions of `docs/gates/gate-6.md` §9**
    (all as recommended). `gate-6.md` is frozen. (1) Remedy A1 `ts.shoulder` (top-H net-load hour coverage → forced w = 1 blocks, inside
    `ts.n_periods`, default off) first; weight fit A2 only if A1 fails at N = 12 and 16. (2) H = 100; k tuned on `_x` + `_green_cp`
    from {2, 4, 6} at N ∈ {12, 16}, frozen here in DECISIONS before judged runs. (3) Pass bar §3 incl. Q16 on the X0 basis and the new
    **Q17r** ($USE_{FY}-USE_{X0}\le\Delta K\,h^*$), which replaces Q17 as the judged adequacy test from Gate 6 on (Gate 5b's FAIL stands);
    `_hgas` renewable Q3 rows judged only against an X0 build range. (4) If A1 and A2 fail: report, owner chooses; no tolerance edits.
    (5) Cost bar ≤ 1.2× baseline at equal N and ≤ 0.6× X(24). (6) GenX run itself (pinned release, Julia + HiGHS) in a GitHub Actions
    workflow, inputs as data only, compared on shared 72-h periods with matched options; tolerances from benchmarks.md plus energy by
    tech-zone ≤ 1% of annual load. (7) Carry classification §5. (8) Work order A → C6-1 → C6-3/C6-8 fix → B → C6-9 → trace → review.
95. **G6-1 (formulation lead, 2026-12-12; owner live "start it now"): formulation F-0.7 — `ts.shoulder` peak-shoulder periods**
    (gate-6.md §2 A1, DECISIONS 94). (1) New §7.1.3a: top-$H$ system net-load hours over full blocks ($H$ = `ts.shoulder.hours`,
    default 100, ties by $(j,h)$); unforced blocks with uncovered top hours sorted by (count desc, block max NL desc, block id asc),
    first $k$ = `ts.shoulder.k` become forced periods (`forced_reason = shoulder`, $w=1$, no rescale), counted inside
    `ts.n_periods`; info `ts.shoulder_short` when fewer qualify. Default $k=0$ = off. (2) Versioning: `ts.shoulder.*` require case
    `formulation_version: F-0.7` (superset of F-0.6); $k=0$ is A10-identical to F-0.6. The six judged X-family cases are bumped to
    F-0.7 in G6-3 (version line only), with that identity as a test. (3) Outputs only with $k>0$ (keeps A10 byte-identity):
    `ts_fit.csv` metric `nl_tail_err_h@<r>`, $r\in\{1,13,50,100,H\}$; `periods_meta.json` `shoulder` object. (4) Health check
    `ts.shoulder` (recompute selection from the source case, hard fail); mutations M23 (select by max NL), M24 (shoulder rescaled).
    (5) Toy T6s (selection, coverage, tie rule, exact weighted year). (6) A2 weight fit sketched only (contingent on A1 failing;
    must first resolve `ts.weights`/block-map consistency). (7) benchmarks.md row G6 with the Q16 X0-basis formula and Q17r.
    Known limit recorded: on greenfield cases NL = load (K0 = 0), as risk R1.
96. **G6-4 freeze (formulation lead, 2026-12-13, scheduled): `ts.shoulder` frozen at N = 12, k = 2 (H = 100)** per gate-6.md §3.1
    (smallest (N, k) passing on the tuning cases). Tuning sweep on `gate-6` (fy runs 49142115434 N=12, 49142117416 N=16; xn run
    49142113471; summary run 49142930846 → `reports/gate5b-data/<case>.k<k>.q.txt`; X0 from Gate 5b runs 48217635751/48288057156).
    At (12, 2): `_x` Q2 0.54%, Q3 pass (CC Δ10/100 MW, CT Δ70/217 MW), Q15 0.0013, Q16 0.24% (baseline 3.37% F), Q17r ratio 0.51
    (USE_FY 2,362 vs baseline 10,744 MWh), Q18 pass; `_green_cp` Q2 0.20%, Q3 pass, Q16 0.08% (baseline 0.64%), Q17r 0.27 (USE_FY
    3,618 vs baseline 7,313 MWh), Q18 pass. (12, 4) fails Q3 on `_x` (CC Δ107 > 100 MW); k = 4 and 6 bring Q16 to ~1e-4 and USE_FY to
    USE_X0 on both cases, so k = 2 is the smallest pass, not the best fit — recorded so the judged runs are read against that margin.
    No tolerance or case change. Judged runs: all X-family cases at (12, 2) (gate-6.md §3.2). Sequencing note: the judged `fy` run
    49143232862 was dispatched at 17:52Z, minutes before this entry was committed; the choice was fixed from the tuning table first
    and the run's inputs are exactly (12, 2), so nothing was chosen after seeing judged results.
97. **G6-5 build-range speed-up (builder, 2026-12-13, scheduled; C6-1): formulation F-0.7 amendment 1, §3.1 — audit-only,
    no LP, schema or version change.** (1) Bound-implied extremes (x\* at the group's summed column bound) are written without
    a solve. (2) The rest run on one HiGHS instance holding the capped LP, warm-started from the main basis and then from each
    previous optimum by primal simplex (presolve off); "same solver and options" no longer holds for the aux solves.
    (3) Each aux solve is capped at `time_limit` = max(30 s, 2 × main solve); a capped extreme is NaN / `Other` / warn, counted
    in the `build.range_solve` detail (the recorded time-out of gate-6 C6-1). (4) The item's "one LP per tech, not per
    tech-zone" needed no code: ranges were already one pair per (tech, measure) over all zones (F-0.6 amdt 1 item 6); per
    tech-zone ranges stay the verifier's own. Measured on `rts_gmlc_x` X(4) (local, 2 vCPU): audit 697 s → 5.7 s with main
    solve 10.0 s (aux < 0.6× main; target ≤ 5×), ranges equal to the cold route within 5e-8 MW, canonical tables
    byte-identical; `T5b_vres_b` within 1e-11. Verifier tests `tests/test_g6_build_range.py` (written from the spec only).
    Spec-silent points noted by the verifier for G6-10: `unique` is False when a bound is NaN; `assumptions.md` also differs
    with the key (not in the F-0.6 amdt 1 item 5 list); a zero time limit ends `Other` at once (HiGHS behaviour).
98. **Owner, 2026-12-15 (live, reply to the 12-13 scrum): d110 — "I approve your recommendation."** (1) `ts.shoulder` A1 is
    re-frozen at **N = 16, k = 4** (replaces the (12, 2) freeze of DECISIONS 96; owner override of gate-6.md §3.1 "smallest pair",
    made with the judged (12, 2) results in view and recorded as such). (2) All six X-family cases are re-judged at (16, 4) by the
    gate-6.md §3.2 rule (G6-4r); A2 is not built unless the re-judge fails. (3) The `_hgas` solve-time miss (§3.5 cost; fails at every
    k > 0) is recorded as a finding for the G6-11 review, not a reason to change (N, k). No tolerance or case change.

99. **G6-6 fix item (builder, 2026-12-17, scheduled; C6-3 `_nodal` health fail + C6-8; DECISIONS 90): formulation F-0.7
    amendment 2 — audit-only, no LP, schema or version change.** (1) Root cause of the `rts_gmlc_x_nodal` n = 4 health fail
    (Actions run 48217635751, reproduced locally: solve 322 s): `congestion_rent` = 3.46e-7 > 1e-7 on an uncongested hour
    (p002 t18: Σμf = 3.8e-8 $/h, Σπ(−inj) = −3.8e-7 $/h from terms totalling 6.1e5 $/h) — round-off, judged against the old
    denominator max(1, |Σμf|) = 1. 5 of 288 component-hours exceeded 1e-7; the run's other checks all passed (ts.fit warn only).
    (2) Denominator is now max(1, Σ|π·inj|, Σ|μf|) per rent component-hour (formulation §7.4a.6 row + amendment 2 note);
    worst residual on that run 5.7e-13. Tolerance 1e-7 kept; values can only fall, so no passing case changes status;
    pjm5bus goldens' health value/detail text refreshed. (3) C6-8: `junit_family = "xunit1"` in pyproject (record_property
    kept in the junit XML) and the `part=slow` job runs `pytest -rP` and copies the `P5 …` lines to the job summary, so P5
    values are readable from the job log without the artifact (artifact blobs are not reachable from a session).
    Verifier subagent wrote the judging tests from the spec without reading the fix diff.

100. **G6-10 spec trace (formulation lead, Opus, 2026-12-22, scheduled; `reports/gate-6-spec-trace.md`): formulation F-0.7
    amendment 3 — wording only, no LP, schema, version, tolerance or criterion change.** (1) Code implements F-0.7 §7.1.3a, §7.1.8,
    §7.1.9, §7.1.11 and amendments 1–2, except **F6-10-1** (should-fix): the `ts.shoulder` health check calls the production
    `capex.ts.shoulder.select`, so a code-level M23 passes it (reproduced on T6s k = 1: b80 picked, check pass). No evidence number
    changes: the six judged X-family selections at (16, 4) equal the verifier's independent `g6lib.ref_select`. Fixed in one
    session as G6-10-fix1 (DECISIONS 90) before G6-11. (2) Amendment 3 closes the 8 G6-2 ambiguities (`shoulder` key names;
    `ts.shoulder_short` as `infos` entry + health info row; k never reduced to fit the budget; independent recompute; M23/M24
    hooks; explicit `ts.shoulder.k: 0` changes only the manifest-as-written fingerprint component; X-family and C(n*) named;
    Q17r terms C^fix_pk = Z^inv_pk / x_pk incl. FOM, MC_pk = Z^var_pk / weighted energy, firm = built TH candidate), the three
    DECISIONS 97 build-range points, and §3.1 "ties at zero" (a zero-reduced-cost candidate at 0 passes C3 with equality; a
    negative control is a property of the optimum found; only a build range shows whether another optimum builds it).
    (3) gate-5b.md §8 "presolve on (default)": no edit, already read by F-0.6 amendment 1 §4; the default itself is a G6-11 owner
    question.

101. **Owner, 2026-12-23 (live reply after the P30 run): Gate 6 approved — "Yes to all" 13 questions of `reports/gate-6-review.md` §5**
    (all as recommended). (1) q1, q2, q4–q8 yes: `k = 0` identity and T6s pass; remedy passes §3 at (16, 4) on accuracy, no-regression,
    rule S and certificates; GenX within tolerance; C6 met (`_lcstor` as a recorded time-out); health/L1/UNEXPLAINED = 0; ledger rows and
    X-family baselines at (16, 4) accepted; F-0.7 + amendments 1–3 and DECISIONS 95–100 accepted. (2) q2b yes: §3.5 cost waived for `_hgas`
    (F6-A-1), carried to Gate 7 performance work. (3) q3 yes: `ts.shoulder` on at (16, 4) for X(n) runs (N ≥ 16); DECISIONS 93(3) lifted in
    part — thermal build MW, total cost and VOLL-relative adequacy may be reported; storage value/MW, per-zone VRE MW and scarcity revenue stay
    restricted until C6-1 X0 and F6-R-1 pass. (4) q9 yes: merge `gate-6` → `main`, Gate 6 DONE ("pass with findings", review §4).
    (5) q10 yes: F6-R-1 (upper-tail/scarcity-rent metric), F6-R-2 (robustness), C6-1 `_lcstor` X0 and F6-A-1 are Gate 7 criteria.
    (6) q11 yes: presolve on becomes the solver default, switched in Gate 7 after a goldens/health rerun (owner ruling; the gate-5b §8 rule is
    not edited). Note for that item: P30 (prep, `reports/drafts/perf-scaling-p30.md`) measured presolve on 1.06× on `_tr2` and slower on
    `_tr4` locally (> 330 s vs 199 s off), so the rerun includes `_tr4`/`_tr8` timings on Actions and records any slowdown. (7) q12 yes:
    peak-memory target stated in GiB from Gate 7; 4,059 MiB recorded as at-limit. (8) q13 yes: keep the PRM-off X-family regression with
    `ts.shoulder` on when `ra.prm` lands. (9) Gate 7 (multi-year core) opens on branch `gate-7` from `gate-6`; its criteria are drafted
    first (G7-0) and need owner approval.


102. **Owner, 2026-12-23 (live reply after the G7-0 run): Gate 7 criteria approved — "Approve"** = yes to all 14 questions of
    `docs/gates/gate-7.md` §10, all as recommended. `gate-7.md` is frozen. (1) Scope: `my.*` (perfect foresight, shared periods,
    truncate) + `ra.prm` + `rts_gmlc_x_my` (+`_prm`) + `pjm_scale_synth` + carries D7-1..D7-7; foresight modes, per-year periods and GenX
    multi-stage stay in Gate 8. (2) D7-1 presolve-on default is the first item; its golden refresh counts as the gate-boundary refresh
    (DECISIONS 63(13)), done once from gate-6 code + that change only. (3) F7-0-1: $\text{DF}(\tau)=(1+\rho)^{-(\tau-y_1)}$ (base year
    undiscounted) for every annual cost; T7e restated as $(1+\rho)\,I\,\text{DF}(v)$. (4) Toys T7i, T7q and the RTS year-collapse check added.
    (5) `ra.prm` code only after the `my.*` toys pass; both switches default off this gate. (6) `rts_gmlc_x_my` data as §4 C7-1, no age
    retirement (F7-0-2), all `assumed`. (7) Q20: $|R^{FY}_{pk}-C^{fix}_{pk}|/C^{fix}_{pk}\le0.15$; top-5% W1 reported. (8) Robustness: load ×1.05
    with tapered peak stretch, alternate year by within-month week resampling. (9) `_lcstor` X0 route presolve → IPM → `_lcstor_1z`.
    (10) Memory 5.0 GiB per job (warn 4.0). (11) Stress: $N_y=4$ ≤ 30 min on Actions, nnz exponent 0.95–1.10. (12) RTS multi-year ≤ 60 min,
    Actions only. (13) Work order G7-1 … G7-12 (gate-7.md §8). (14) F7-0-3: capacity-by-year column + `cap_acc[r,y]` row under `multi`.

103. **G7-1 presolve-on default (builder + verifier, 2026-12-23, scheduled; D7-1, DECISIONS 101(6), 102(2)).** (1) HiGHS `presolve`
    default "off" → "on" (formulation §4). All 9 golden runs re-solved before the refresh: Z rel ≤ 2e-16, health unchanged, no fail;
    differing files are degenerate vertices explained per file in `reports/g7-1-presolve-rerun.md` (T2a/T2b storage schedule, T3a
    unbuilt Peaker reduced cost 40,500 → 0). Goldens refreshed once (gate-boundary refresh). (2) Tests that judge one particular
    degenerate vertex pin `presolve=off` (T3a known answer, T3a scaled/unscaled duals, T5b_vres fix2a). (3) Finding fixed in the same
    item (DECISIONS 90): a boolean on/off option (unquoted YAML `off`, `gate5b_run.py --option presolve=off`) was rejected by HiGHS
    and silently replaced by its default "choose"; booleans now map to "on"/"off" and a rejected option raises `SolverError`.
    Earlier S1 "presolve on" timings (Gate 5b/6, P30) still measured presolve on. (4) X-family on/off re-solve and `_tr4`/`_tr8`
    timings (3 samples) run on Actions (`gate5b-expansion.yml` part `presolve`); a later item reads them (> 1.2× = finding). (5) CI finding, fixed the same session: the G6-5 ci test "aux ≤ 5× main solve" (DECISIONS 84 target) failed (4.2 s vs 0.7 s)
    because the main solve got ~3× faster with presolve on while the warm aux route stays presolve off; the test now pins presolve off
    for both runs (the basis the 5× target was set on). Local dashboard re-solve of all 37 cases: cost and prices unchanged, 0 health
    fails, most solves 0.0–0.8× the old time; `_tr4` 1.4× slower (one sample, workspace) — the Actions samples decide.

104. **G7-2 formulation F-0.8 (formulation lead, Opus, 2026-12-24, scheduled burst; gate-7.md §2–§3, §8; DECISIONS 102).**
    (1) `docs/formulation.md` → **F-0.8**: §7.0 multi-year `my.*` (perfect foresight, shared periods, `truncate` tail; `pv_factor` in
    `capex/econ.py` as an explicit left-to-right sum, base year undiscounted per F7-0-1; build columns per vintage; survival by
    `tech_life_yr`; capacity-by-year columns + `cap_acc[r,y]` per F7-0-3; per-year rows, duals $S\,y/(\omega w)$, PV zero profit per
    vintage; health family `my` (a)–(f) + `my.omega_ratio`; per-year price-setter, UNEXPLAINED = 0 every year); §7.9 `ra.prm`
    (architecture-spec §B as approved, DECISIONS 75(1)); §0 Gate 7 contract table; §8 hooks 16–17; §10 toys T7a–e, g, h, i, T7p
    (off, a, b, c, inert) and T7q with closed-form values and case directories `cases/T7b` … `cases/T7i`, `cases/T7p_*`, `cases/T7q`.
    data-schema §3.7 inputs (`existing_by_year`, `load_by_year`, `fuel_by_year`, `candidate_by_vintage`, `tech_life_yr`,
    `elcc_class`, `elcc`, `ra_requirement`), §5 outputs (`builds`, `capacity_by_year`, `existing_by_year`, `pv_cost_by_year`,
    `capacity_price`, `capacity_mix`, `year` keys), §6 rule 13. benchmarks.md Q20 (D7-2). Both switches default off; F-0.8 is a
    superset of F-0.7 (A10). (2) Spec findings resolved inside the approved scope (no criterion moves; gate-7.md stays frozen):
    **F7-2-1** the architecture-spec mutation names M11/M12 (gate-7.md §3) were already used by Gate 5 blocks → `ra.prm` hooks are
    **M28/M29**; `my.*` hooks are M25 (survival off by one), M26 (ω on `cap_acc` build terms), M27 (PVA without vintage offset).
    **F7-2-2** `K/P/E` columns and `cap_acc` rows only when $N\ge2$; with $N=1$ the inline Gate 6 form is kept so T7a's "multi
    with $N=1$: same LP" holds bit for bit. **F7-2-3** shared periods carry no per-year availability, so T7h's "T5a A blocks in
    $y_1$, B in $y_2$" is realised as the wind fleet by year (150 → 50 MW, `existing_by_year`). **F7-2-4** FOM is indexed by vintage
    (constant over the vintage life, ATB-style), not by year; a `cfix_override` is the whole annual fixed cost (annuity paid $n$
    years, FOM term 0), as §5.2 already treats it. **F7-2-5** load growth is one factor per zone-year (energy and peak alike, as
    C7-1's +1.5 %/yr needs); separate energy/peak growth waits for PJM data. **F7-2-6** `K` columns are free (no bound) so the
    `cap_acc` dual equals the PV rent $\omega_yR_{r,y}$ exactly. (3) Non-blocking; no owner question.

105. **G7-3 verifier toys + F-0.8 amendment 1 (2026-12-24, scheduled burst; verifier subagent Sonnet wrote cases and tests from
    the spec).** (1) Cases `cases/T7b`, `T7c`, `T7d`, `T7e`, `T7g`, `T7h`, `T7i` (F-0.8, `assumed/low`) and
    `tests/test_g7_3_multiyear.py`: 64 pass today (verifier closed forms agree with every §10 T7 number; an independent scipy LP
    built from the case files reproduces Z and builds; manifests/provenance), 81 strict xfail until G7-4a/4b (identity T7a on
    T1–T4 + pjm5bus, toys, checks a–f, M25–M27, `pv_factor`). X-family/RTS T7a identity left to Actions. (2) Formulation
    amendment 1 (§7.0.11; wording only, LP unchanged) answers the verifier's five questions: `candidate_by_vintage` key renamed
    `build_year` (it collided with the provenance field `vintage`; main session renamed it in the 7 cases and tests); header-only
    `fuel_by_year.csv` when no hub; case `model_year` = weather/data year of the shared periods (T7h uses 2024 for $D=366$);
    `builds.pv_rent_usd` per MW; one health row per check_id (worst year). Check (d) recomputes $c_{r,v}$ without `pv_factor`
    so M27 is caught. (3) The T7 cases are skipped by the dashboard export until G7-4b puts them on the tab.

106. **G7-4a `my.*` core built (builder subagent Sonnet, 2026-12-24, scheduled burst; formulation F-0.8 §7.0).** (1) New package
    `src/capex/multiyear/` (config, data, lp, audit) + `econ.pv_factor`; code version **F-0.8** (fingerprints change once). The
    multi-year LP is per-year copies of the single-year `build_lp` with vintage build columns, free K/P/E columns and `cap_acc`
    rows for N ≥ 2, inline form for N = 1. Toys T7b, c, d, e, g (objective/builds/rents), h, i and T7a `multi` N = 1 on T1–T4
    pass the verifier's tests; `single` leaves every golden unchanged (fast tier 1600 passed / 0 failed). (2) Two verifier-test
    defects found, left strict xfail for a verifier fix in G7-4b (builder ≠ verifier): T7a single-mode test stages F-0.2/F-0.3
    goldens at F-0.8 (adds F-0.5/F-0.6 outputs) instead of comparing with the same case at F-0.7 (§7.0.10); `restate_years`
    writes `source_id toy_spec` absent from the pjm5bus source registry. (3) Left for G7-4b: health family `my` (a)–(e) and
    `my.omega_ratio` (no zero-profit check runs under `multi` yet), build certificates and `audit.build_range` under `multi`,
    storage `pv_rent_usd`/gap, assumptions-book listing of the year tables, rule-13 warnings, `objective.csv` Z_inv under `multi`,
    and a check of the per-year `rents`/`capacity` columns dropped under `multi` against data-schema §5; `perpetuity` untested.

107. **G7-4b `my.*` outputs, health, certificates (builder subagent Sonnet + verifier subagent Sonnet, 2026-12-24, scheduled burst;
    formulation F-0.8 amendment 2, §7.0.12; audit and outputs only, LP unchanged).** (1) New `src/capex/multiyear/{cert,health,
    recompute,rents,tables}.py`: outputs `builds.csv` by vintage, `capacity_by_year`, `existing_by_year`, `pv_cost_by_year`; health
    family `my` (a)–(f) + `my.omega_ratio`; per-vintage PV zero profit; build certificates and `audit.build_range` under `multi`;
    `objective.csv` Z_inv filled; assumptions book lists the year tables; T7 toys on the Model results tab (builds by vintage/year,
    hourly/annual tables shown for $y_{N-1}$). (2) Amendment 2 (builder's spec calls, verifier judged from the spec): storage zero
    profit uses the effective rent (PV rent + `st_dur` duals), `pv_rent_usd` stays raw; $X^{max}=0$ vintages have no zero-profit
    condition (status at_max if rent > cost else at_zero); C6 money closure in present value, C5 worst year; `build_range` grouped
    by (tech, measure, vintage) with a `vintage` column (each range may spend the full $10^{-6}Z$ slack); new warn-only row
    `my.tech_life_span` (rule 13); under `multi` `rents.csv`/`capacity.csv` keep every single-year column (cfix, status, reduced
    cost from vintage $y_k$); the audit's closed-form discounting lives in allow-listed `build_cert.py` (§7.0.2 "no other module
    computes a discount factor" vs independent checks (b)/(d)). (3) Verifier: T7a single identity now compares the same golden at
    F-0.7 with F-0.8 `my.mode=single` (all 9 goldens); pjm5bus restate uses a registered source_id; new
    `tests/test_g7_4b_my_outputs.py` (38 tests). All G7 strict xfails flipped and removed; fast tier 1669 passed / 0 failed.
    (4) Open, non-blocking (gate review): C6 meaning of `cfix`/`fixed_cost`/`Z_inv value_usd_yr` when an annuity ends mid-span
    (toys have none).

108. **G7-5 `ra.prm` toys (verifier subagent Sonnet, 2026-12-24, scheduled burst; formulation F-0.8 §7.9, §10).** (1) Cases
    `cases/T7p_off`, `T7p_a`, `T7p_b`, `T7p_c`, `T7p_inert`, `T7q` (`assumed/low`) + `tests/test_g7_5_ra_prm.py`: 42 pass (verifier
    closed forms and an independent scipy LP agree with every §10 T7p/T7q number), 13 strict xfail until G7-6. Dashboard export
    skips the five `ra.prm`-on toys until G7-6 (T7p_c stays skipped: precheck `DataError` by design). (2) Questions for G7-6 (builder
    reports; formulation lead amends if needed, non-blocking): **F7-5-1** §7.9.5 says M29 must also fail zero profit, but an RHS edit
    leaves candidate stationarity intact — G7-6 must compute the check against data-recomputed slack (slack ⇒ κ = 0) or the spec is
    amended; kept as its own strict-xfail test. **F7-5-2** whether `elcc_class`/`elcc`/`ra_requirement` may be present with
    `ra.prm` off (test assumes yes: loader must accept and ignore them; today's loader rejects them). **F7-5-3** test assumptions: the
    `DEGENERATE` sub-tag appears in `capacity_price.class`; LP row block `prm`; M28 = E-vs-P accreditation only.

109. **G7-6 `ra.prm` built (builder subagent Sonnet, 2026-12-24, scheduled burst; formulation F-0.8 §7.9, amendment 3 §7.9.6).**
    (1) New `src/capex/prm.py`, `audit/prm.py`, `multiyear/prm.py`: row block `prm[y]` (ELCC × ICAP, storage on $P$), precheck
    `DataError`, $\kappa_y$, `capacity_price.csv`, `capacity_mix.csv`, rents `ucap_mw`, price-setter `PRM_MARGINAL_BUILD`/`PRM_SLACK`,
    M28/M29 hooks; `export_dashboard.py` highlights κ; ra.prm-on toys on the Model results tab (T7p_c stays skipped by design).
    Off = F-0.7 LP (A10; goldens unchanged). All 13 G7-5 strict xfails flipped (31/31 in `tests/test_g7_5_ra_prm.py`, no
    assertion changed); fast tier 1706 passed / 0 failed. (2) F7-5-1..3 answered as §7.9.6 (κ = 0 where recomputed slack > tol;
    off ignores ELCC inputs; `CLASS:DEGENERATE`). (3) Open, non-blocking: possible double credit of a candidate's nonzero $K^0$ under
    `multi` (no case has it) → gate review / spec trace G7-11.

110. **G7-7a `rts_gmlc_x_my` cases (data-lead subagent Sonnet, 2026-12-24, scheduled burst; gate-7.md §4 C7-1, DECISIONS 102(6)).**
    (1) `cases/rts_gmlc_x_my` (+`_prm`, `_my_collapse`) from `rts_gmlc_x` at the Gate 6 setting (ts.shoulder N = 16, k = 4), generated by
    `scripts/make_rts_gmlc_x_my.py`; source `rts_gmlc_x_my_assumed` (all `assumed/low`, recalled ATB 2024 Moderate shapes and PJM
    2026/27, 2028/29 class ELCCs, IRM 17.8 % → 20 %; verify when files are available). LDES trajectory and 3 h storage ELCC = 0.75 × 4 h are
    project assumptions. (2) Collapse variant: 2025–28, ρ 0, L = n = 1, each vintage's cost a `cfix_override` = single-year annual fixed
    cost; N_y = 2 smoke Z = 2 × single-year Z (rel 0.0). (3) Findings for G7-8/G7-11 (non-blocking): collapse builds are degenerate
    across zones (tech totals equal, zone split differs) — C7-1 item 3 "builds per vintage rel 1e-6" should be judged on Z and
    system totals by tech, or with a tie-break; the F7-0-2 banner sits in `basis`/README only until `run_header` gets a case banner.

111. **G7-7b `pjm_scale_synth` stress case (data-lead subagent Sonnet, 2026-12-24, scheduled burst; gate-7.md §4 C7-2).** (1)
    `scripts/gen_pjm_scale_synth.py` (seed 7702, `--years 1|2|4|6`) writes a SYNTHETIC, loosely PJM-shaped case (peak 147.8 GW,
    846 TWh; source `pjm_scale_synth_assumed`, all `assumed/low`): 20 zones, ring + 6 chords (26 links), 60 thermal clusters = 40
    existing + 20 gas candidates (CC/CT alternating by zone), one wind, solar and 4 h battery candidate per zone, 16 periods given
    with weights (no clustering), `ra.prm` on. Only `cases/pjm_scale_synth_y1` is committed; N_y = 2, 4, 6 are generated in Actions.
    (2) Default simplex did not finish in ~5 min on the 2-core box; the case sets `solver.options.solver: ipm` (crossover on), 157 s.
    (3) nnz fit b = 0.963 over {1,2,4,6} (N_y = 1 is the single-year inline form, which keeps existing units' fixed build columns;
    b = 1.000 over {2,4,6}) — G7-10b judges b on the Actions runs and should report both. (4) Open (gate review): whether "60
    thermal clusters" means 60 existing plus candidates; costs/ELCC/IRM reused from the recalled `rts_gmlc_x(_my)` values.

112. **G7-8 C7-1 / D7-7 / D7-1 judged on Actions (verifier subagent Sonnet, 2026-12-24, scheduled burst; gate-7.md §4–§5).** (1) C7-1 passes
    for `rts_gmlc_x_my` and `_my_prm` (health, UNEXPLAINED = 0 every year, `capacity_price.unexplained` 0, PV zero profit rel ~3e-15, C1–C9,
    L1, size bound 1.81M ≤ 2.29M nnz, solve ≤ 5.8 min); collapse judged on Z (rel 6e-15) and system totals by tech/vintage (DECISIONS 110),
    not per-zone builds. New workflows `gate7-multiyear.yml`, `gate7-d77-control.yml`; judge `scripts/g7_8_judge.py`. (2) Harness fix
    (scripts only): `stage_variant` in `scripts/gate5_fullyear.py` downgraded F-0.8 cases to F-0.5 when switches were overridden (also used by
    `export_dashboard.py`). (3) **D7-7 open for the owner (non-blocking, gate review):** PRM off with presolve on (G7-1 default) reproduces X(16)
    Z and MW by tech but not the FY-based Gate 6 values at rel 1e-6 on `_ret`, `_hgas`, `_green`, `_green_cp`, `_lcstor` (another degenerate
    zone split; all Q within limits); with presolve off 6/6 pass. Recommendation: accept D7-7 on the presolve-off control and refresh the
    X-family FY baselines under presolve on once at the gate review; note Q20 (G7-9) depends on the X(N) zone split. (4) D7-1 findings: presolve
    on is 1.65× slower on `_tr4` and 1.36× on `_tr8` (> 1.2×; `_tr8` has 1 sample per setting, driver stops repeating > 300 s); Z and MW
    unchanged on all 15 cases. (5) Finding → item G7-8f: `rts_gmlc_x_nodal` X(12) dcpf health fails (`price_setter.unexplained` 1.0,
    `loop_alpha` 0.00766) with presolve on and off.


113. **G7-8f `rts_gmlc_x_nodal` X(12) price-setter fix (builder main session + verifier subagent Sonnet, 2026-12-24, scheduled burst;
    finding of DECISIONS 112(5); DECISIONS 90): formulation F-0.8 amendment 4 — audit only, LP, schema and version unchanged.** (1) Did it
    pass at Gate 6? Not evidenced: Gate 6 judged `_nodal` at n = 4 only (G6-6, DECISIONS 99); X(12) timed out in Gate 5b and was first
    solved on Actions in G7-1 (run 51477912711). (2) Root cause, read from the stored outputs without re-solving (`scripts/g7/nodal_diag.py`,
    workflow `g7-8f-nodal-diag.yml`, run 51553752807): at p009 t21 line `ac_c11` is at its limit with μ = 6.28e-3 $/MWh < tol_π = 0.01, so
    §7.4a.7 left it out of the binding set K; π_n = λ − Σ_K H μ then misses by 6.3e-3 (1.8e-12 with the line in K). All CONGESTION_LOOP
    members were exact ties (|π_m − c_m| ≤ 7e-15); the failure is the same with presolve on and off. Effect: `loop_alpha` 7.7e-3 over 206
    case-(b) bus-hours and one UNEXPLAINED bus-hour (b303). (3) Fix: K = AC lines at limit with |μ| > ε_μ = 1e-7 $/MWh (fixed constant like
    ε_tie, `loop.MU_EPS`); the "congested" test keeps tol_π; `binding_links` shows the new K. (4) Verifier subagent wrote
    `tests/test_g7_8f_loop_binding.py` from the spec (4-bus toy, μ 20 and 6.25e-3, angle and PTDF forms; 6 of 11 fail on the pre-fix code).
    (5) Re-run X(12) on Actions (`g7-8f-nodal-diag.yml` job `rerun`, presolve on, ~75 min); a later session reads its log. (6) The
    `revenue_identity` 4.2e-6 fail with presolve off (DECISIONS 112(5)) is a different check and is not judged here: presolve on is the
    default and passes it; noted for G7-11.

114. **G7-9 D7-2 Q20 / D7-3 robustness judged on Actions (verifier subagent Sonnet, 2026-12-24, scheduled burst; gate-7.md §5; run
    51556067252).** (1) Q20 passes on the five X-family cases with an X0 (`_x`, `_ret`, `_hgas`, `_green`, `_green_cp`; pk = gas_ct; worst
    |R−C|/C 0.078, presolve on and off from stored G7-8 runs; R moves with the degenerate zone split, DECISIONS 112(3), verdict unchanged);
    `_lcstor` waits for D7-4. (2) D7-3: Q2, Q3, Q16, Q17r pass on `_x`, `_green_cp` × (i) load ×1.05 with top-100 hours tapered by rank from
    ×1.10 total toward ×1.05 and (ii) alternate year = 7-day chunks resampled with replacement within month, seed 1 (verifier readings
    of the [A] wording, generated at run time by `scripts/g7/make_robust_variant.py`). (3) For the gate review (non-blocking): Q20 on the
    `_x` alternate-year variant is +0.201 (> 0.15; reported, not a D7-3 criterion) — weigh before lifting the DECISIONS 101(3)
    scarcity-revenue restriction. (4) Judge defect: `scripts/g7_8_judge.py::q_lines` matches no Q3 table row, so D7-7 compared Q3 only through
    new MW by tech; for G7-11.

115. **G7-10a D7-4 / D7-5 on Actions (builder subagent Sonnet, 2026-12-24, scheduled burst; gate-7.md §5; run 51564821965).** (1) D7-5
    passes: `_hgas` X(16) median of 3 fresh-process solves, k = 4 vs k = 0: 13.89/16.05 s presolve on (0.87×), 16.83/15.51 s IPM (1.09×),
    both ≤ 1.2×; F6-A-1 closed. (2) D7-4 route: `_lcstor` X0 presolve on (step cap 170 min), then IPM + crossover in the same 6 h job; in
    parallel the fallback `cases/rts_gmlc_x_lcstor_1z` (one copper-plate zone, load summed, identical thermal/storage candidates merged per
    tech with limits summed, VRE candidates kept per source zone, existing units re-zoned; changed cells `derived`). "Time-out" therefore
    means ~170 min per route. Verdict pending (judge job of the run). (3) Judge readings for G7-11/gate review: Q3 is a point test (no X0
    build-range run); Q19 = per-resource storage revenue and cycles within 10 %, no floor (a storage resource built in only one run fails).

116. **G7-10b C7-2 stress study / D7-6 on Actions (builder subagent Sonnet, 2026-12-24, scheduled burst; gate-7.md §4–§5; run 51566029986).**
    (1) N_y ∈ {1,2,4,6} generated at run time, IPM + crossover presolve on (judged); simplex and IPM presolve off at N_y 1, 2 (reported).
    N_y = 1: IPM 133 s, presolve off 181 s, simplex 429 s, all health pass, RSS ≤ 0.55 GiB. Verdict pending (judge job). (2) Judge readings:
    C7-2 judged on the IPM jobs; health `warn` counts as pass; b judged over {1,2,4,6}, {2,4,6} reported; an N_y = 4 time-out is a FAIL.
    (3) Ledger rows `my.mode`, `ra.prm` added (complexity); G7 performance rows, runner "github-hosted ubuntu-24.04", 1 sample each.
    (4) Read in the same session: G7-8f nodal X(12) re-run (run 51555571701) passes the price-setter checks (UNEXPLAINED 0, health warn
    only `ts.fit`) — DECISIONS 113 fix confirmed at X(12); `_lcstor_1z` X0 solved with presolve on in 204 s (D7-4 fallback available).


117. **G7-11 Gate 7 spec trace (formulation lead Opus, 2026-12-24, scheduled burst; `reports/gate-7-spec-trace.md`): formulation
    F-0.8 amendment 5 (§7.9.7) — wording only, no code, LP, schema or version change.** (1) Contract A1–A10 traced for `my.*` (§7.0,
    amendments 1, 2, 4) and `ra.prm` (§7.9, amendment 3): MATCH on every row except A4 of both blocks (latent MISMATCH, item 2) and a
    wording GAP in `ra.prm` A2 (item 3). New evidence: `rts_gmlc_x` at (16, 4) builds a bit-identical LP (matrix, costs, bounds;
    198,102 × 198,764, nnz 571,411) at F-0.7 and at F-0.8 with `my.mode: single`, `ra.prm: off` (A10 at RTS scale). G7 fast tests 207
    passed. (2) **F7-11-1, real latent defect (DECISIONS 109(3) confirmed):** under `multi`, $N\ge2$, a candidate's $K^0_{r,y}$ is
    credited twice: in `cap_acc` (so in $K_{r,y}$) and in the RHS of `gen_max`/`st_pwr`/`st_emax` and `prm[y]`. Toy: `T7c` with
    candidate $K^0=50$ MW in every year builds 0 MW (right answer 50) and dispatches 100 MW on 50 MW reported, and every health row
    passes. No repo case has such a row, so no Gate 7 number moves. Non-feature fix **G7-11-fix1** (DECISIONS 90): loader rule
    "candidate rows of `existing_by_year` need `k0_mw = 0`, `e0_mwh` 0/blank" + §7.0.8 line in the same commit; verifier [Sonnet]
    writes the toy as a load-error test from the spec. (3) Amendment 5 (1): the §7.9.1 storage-duration class rule is upstream
    data preparation (loader reads `elcc_class`); a sub-4 h unit takes a case class flagged `assumed`. (4) Carried items closed:
    113(6) `_nodal` X(12) presolve-off C5/`revenue_identity` 4.2e-6 = solver tolerance (default passes, same Z and MW), accepted;
    114(4) `q_lines` Q3 regex confirmed broken (needs leading whitespace), no D7-7 impact (Q3 rows derive from X(16) and X0 MW by
    tech, both compared at rel 1e-6), scripts-only fix; 110(3) banner is in the assumptions book as `existing_by_year` table text,
    no A2 impact, accepted; 115(3) and 116(2) judge readings faithful to gate-5b/6/7 wording. (5) D7-4 (run 51564821965): `_lcstor`
    X0 solved (presolve on, 2,268 s, 3.14 GiB); Q3g/Q2/Q3/Q15/Q16/Q17r/Q18 pass; **Q19 FAIL** as worded (new 4 h batteries swap zone
    r1/r3 between X(16) and X0, system 382 vs 387 MW, energy 1,528 vs 1,549 MWh: plausibly a degenerate zone split) and **Q20 FAIL**
    (gas_ct −0.214, same −0.2135 on `_lcstor_1z`: a representative-period scarcity miss with cheap storage, not degeneracy). D7-5,
    D7-6 pass. So D7-2 does not pass on all judged cases: the DECISIONS 101(3) scarcity-revenue and storage-value restrictions stay.
    (6) For G7-12 (owner questions, non-blocking for the review itself): Q19 for candidate storage judged by tech at system level
    from Gate 8 on [recommend yes]; Q20 on storage-heavy systems carried to Gate 8 [recommend yes]; G7-11-fix1 before or as a
    condition of sign-off [recommend before].

118. **G7-11-fix1 candidate $K^0$ under `multi` (builder main session + verifier subagent Sonnet, 2026-12-24, scheduled burst; finding
    F7-11-1 of DECISIONS 117; DECISIONS 90): loader rule, LP, schema and version unchanged.** (1) Formulation §7.0.8 gains the rule: a
    candidate resource (`status ≠ existing`) needs `k0_mw = 0` and `e0_mwh` 0 or blank in every `existing_by_year` row, else a
    `DataError` naming resource and year (`multiyear/data.py::_existing`). The existing-storage check `e0_mwh` finite ≥ 0 now applies
    to existing storage only (a candidate may leave `e0_mwh` blank). (2) Verifier subagent wrote `tests/test_g7_11_fix1_candidate_k0.py`
    from the spec (22 tests: T7c peaker K0 50 every year / one year, T7h storage-candidate e0 > 0 / blank / 0, every committed `multi`
    case still loads, existing K0/E0 no false positive); 7 failed before the fix, 22 pass after. (3) No committed case changes (none had a
    candidate K0, DECISIONS 117), so no evidence number or dashboard result moves.

119. **G7-12 Gate 7 review (PM + markets reviewer Opus, 2026-12-24, scheduled burst; `reports/gate-7-review.md`).** STATUS →
    AWAITING_OWNER_REVIEW. Recommendation: **pass with findings**. (1) Read in this item: C7-2 run 51566029986 job logs — `pjm_scale_synth`
    IPM + crossover, presolve on: N_y = 2 nnz 1,246,854, solve 714 s, 0.75 GiB, health pass; N_y = 4 nnz 2,494,068 (b over {2,4} = 1.000),
    solve **3,040 s (50.7 min) > 30 min [P]**, 1.25 GiB, health pass; solve ≈ N_y^2.1 at linear nnz. N_y = 6 and the fitted b over
    {1,2,4,6} wait for the judge job (prep P33). Performance-ledger rows and complexity-ledger `my.mode` cells filled from those logs.
    (2) Owner decision list (gate-7.md §9; recommendation): (1) T7a identity / A10 both switches [yes]; (2) toys exact [yes]; (3) C7-1
    both variants incl. collapse [yes]; (4) stress within budget [no as worded — N_y = 4 50.7 min]; (4b) waive the 30-min bar for Gate 7,
    carry multi-year solve time to Gate 8, provided the judge confirms b ∈ [0.95, 1.10] and N_y = 6 health [yes]; (5) D7-1, D7-3, D7-5,
    D7-6 met; D7-4 route met, Q19 fails (degenerate zone swap); D7-2 fails (`_lcstor` Q20 −0.214, also 1-zone); D7-7 met on the
    presolve-off control; (5b) lift DECISIONS 101(3) scarcity-revenue or storage-value/MW restrictions [no — both stay]; (6) ledger rows
    accepted, `my.mode` default `single` (multi per case) [yes], `ra.prm` default off, on per case with an "assumed requirement" label until
    PJM IRM/ELCC are cited [yes]; (7) F-0.8 + amendments 1–5 and DECISIONS 103–118 [yes]; (8) merge `gate-7` to `main`, mark DONE, once CI on
    the G7-11-fix1 head is green and the C7-2 judge result is recorded [yes — owner decides]. New: (9) accept D7-7 on the presolve-off
    control and refresh X-family FY baselines under presolve on once [yes]; (10) keep presolve on as default despite `_tr4` 1.65× /
    `_tr8` 1.36×, per-case override allowed [yes]; (11) from Gate 8 judge Q19 for candidate storage by tech at system level [yes];
    (12) Q20 on storage-heavy and alternate-year cases and the N_y = 4 solve-time bar become Gate 8 criteria [yes]. (3) Markets reviewer:
    κ 225 / 193 / 190 k$/MW-yr (615 / 528 / 521 $/MW-day UCAP, 2025/30/35) is the net cost of the marginal UCAP MW under a vertical,
    assumed requirement — not an RPM forecast; PRM-on Z +25% with USE → 0; PRM masks CT MW errors, so the PRM-off regression stays the
    build-accuracy test. Prep items P33 (C7-2 judge read, Haiku) and P34 (Gate 8 outline draft, Opus) added. Gate not marked DONE.

120. **Owner, 2026-12-24 (live reply to the G7-12 run): Gate 7 approved — "Pass with findings"** (all 12 items of
    `reports/gate-7-review.md` §5 as recommended). (1) q1–q3, q6, q7 yes: T7a/A10 identity, toys, `rts_gmlc_x_my` (+`_prm`) checks
    accepted; ledger rows accepted; defaults `my.mode` = `single` (multi per case) and `ra.prm` off (on per case, κ labelled "assumed
    requirement" until PJM IRM/ELCC are cited); F-0.8 + amendments 1–5 and DECISIONS 103–118 accepted. (2) q4 no as worded, q4b yes: the
    C7-2 30-min bar is waived for Gate 7 (N_y = 4 took 50.7 min) and carried to Gate 8 (F7-R-1). (3) q5/q5b: D7-1, D7-3, D7-5, D7-6, D7-7
    (on the presolve-off control) met; D7-2 Q20 and D7-4 Q19 fail on `_lcstor`; the DECISIONS 101(3) scarcity-revenue and storage-value/MW
    restrictions stay. (4) q9–q12 yes: refresh X-family FY baselines under presolve on once (F7-R-4); presolve stays on by default with a
    per-case override (F7-R-5); from Gate 8 Q19 judges candidate storage by tech at system level (F7-R-3); Q20 on storage-heavy and
    alternate-year cases and the N_y = 4 solve-time bar are Gate 8 criteria (F7-R-1, F7-R-2). (5) q8 yes, **merge now** (owner chose this
    when asked, with CI green on `6fc0229` and the C7-2 N_y = 6 job still running): `gate-7` merged into `main`, Gate 7 DONE "pass with
    findings". The C7-2 judge (N_y = 6 health, b over {1,2,4,6}) becomes a post-merge check (prep P33); a failure is a Gate 8 finding, not a
    reopening of Gate 7. (6) Gate 8 (foresight modes + per-year periods + GenX multi-stage) opens on branch `gate-8` from `gate-7`; first
    item G8-0 criteria draft (Opus) → AWAITING_OWNER_REVIEW.

121. **G8-0 Gate 8 criteria draft (formulation lead Opus, 2026-12-24, scheduled; `docs/gates/gate-8.md`).** STATUS →
    AWAITING_OWNER_REVIEW (criteria approval, §12 q1–q15, all recommended yes). (1) Blocks: `my.foresight` ∈ {perfect, myopic,
    rolling(k)} (window loop over the Gate 7 builder, truncate at window end, vintage y_j fixed after window j), `my.ts = per_year`
    (re-cluster per year on the year's load and exogenous-fleet net load), `my.eoh = perpetuity` judged as an option. (2) Spec
    findings for F-0.9: F8-0-1 earlier vintages enter a window as fixed build columns with cost 0, never folded into K0 (F7-11-1
    trap); F8-0-2 regret = PF LP with builds fixed at the chain values − Z_PF, cross-checked against the chain sum (rel 1e-7), negative
    regret a hard fail; F8-0-3 window truncation gives the annual annuity-vs-saving argmin (no separate myopic cost rule); F8-0-4
    optional `load_hourly_by_year.csv` (RTS-GMLC has one weather year, so per_year is nearly vacuous without shape change);
    F8-0-5 F-0.8 `perpetuity` gives vintages alive at y_N infinite service for n annuities — fix: they pay forever. (3) New toys
    with closed forms [D]: T8b (N=3; rolling(2) = PF Z 44.28 M$, myopic 54.28 M$, regret 10.0 M$), T8c rolling k ≥ N ≡ perfect,
    T8d myopic PRM, T8e per_year identity on the collapse case, T8f per-year weights, T8g perpetuity steady state Z = (1+ρ)/ρ·Z_single;
    T7f rechecked (39.28 / 43.28 M$, regret 4.0 M$). (4) Cases: C8-1 foresight on `rts_gmlc_x_my` (+`_prm`); C8-2 shared vs
    per_year vs full-chronology X0^my on `rts_gmlc_x_my` and new `_my_shift` [A] (`_shift_1z` fallback). (5) GenX multi-stage at the
    v0.4.5 pin: myopic judged per stage at Gate 6 tolerances; perfect by our Z inside GenX's DDP bound bracket; new
    convention-independent cross-evaluation (GenX builds fixed in our LP ≤ 1e-3 Z). (6) Carries: F7-R-4 first item; F7-R-1 by
    solver options only or root cause + ruling; F7-R-2 Q20 re-judged, diagnosis on fail, restrictions stay; F7-R-3 Q19 by tech at
    system level; C7-P via prep P33. (7) P34 (Gate 8 outline) superseded by this draft; drop proposed (q15).

122. **Owner, 2026-12-24 (live reply to the G8-0 run): Gate 8 criteria approved — "Approve"** = yes to all 15 questions of
    `docs/gates/gate-8.md` §12, all as recommended. `gate-8.md` is frozen. (1) Scope as §1; no new accuracy feature for Q20 this gate.
    (2) F7-R-4 FY/X0 baseline refresh under presolve on is the first item (G8-1) and the only baseline change. (3) F8-0-1..F8-0-5
    accepted (fixed cost-0 vintage columns; regret by fixed-build PF LP, chain cross-check rel 1e-7, negative regret hard fail; window
    truncation; optional `load_hourly_by_year.csv`; perpetuity: vintages alive at y_N pay forever). (4) Toys T8b–T8g added to T7f.
    (5) `rts_gmlc_x_my_shift` [A]; X0^my in one 340-min Actions job, `_shift_1z` on time-out; `per_year` default-on only at ≥ 20 % Q16
    regret cut or a failing Q turned to pass. (6) GenX: v0.4.5 multi-stage example, else `genx_3zone` in GenX multi-stage mode;
    myopic per stage at Gate 6 tolerances, perfect by our Z inside the DDP bracket (GenX tol 1e-4), cross-evaluation ≤ 1e-3 Z.
    (7) F7-R-1 by solver options only, else root cause + owner ruling; F7-R-2 Q20 at 0.15, diagnosis on fail, restrictions stay.
    (8) Prep P34 dropped; work order G8-1 … G8-12 (gate-8.md §10) written into PLAN.md.

123. **Owner, 2026-12-24 20:24 UTC (live): parallel burst until ~04:30 UTC.** "Run continuously and use the Fable model until the end
    of the day … convene 4 to 8 agents … as much progress as we can over the next 8 hours." For this session only (ends ~04:30 UTC
    Dec 25), overriding CLAUDE.md where they conflict: (1) subagents run on Fable (`model: fable`), 4–8 at once; (2) independent Gate 8
    items run in parallel even when an earlier item is still open, provided each item's inputs exist (tests from the F-0.9 spec only after
    G8-2; builders only after their verifier tests; judges only after the code); (3) more than one deliverable per session. Kept: builder ≠
    verifier, linear builds (77), spec first, claims, fast tier only locally, solves > 5 min on Actions, never mark a gate done or merge.
    Coordination: each agent works in its own git worktree and pushes only its own files to `gate-8` (fetch + rebase); the main session
    alone edits PLAN.md, DECISIONS.md, the session log and the dashboard.

124. **G8-1 F7-R-4 baseline refresh (builder Fable, 2026-12-24, burst; FY run 51661462166, X0/X0r run 51661476006, summary run
    51679137961 → `12e5966`; harness `27eee02`).** All six X-family cases at (16, 4) re-solved once under presolve on (gate-8 @171bc0f);
    new accepted baselines in `reports/gate5b-data/*.k4.*` and gate-8 scoreboard rows (gate-6 rows unchanged). Q2, Q3, Q15, Q16, Q17r, Q18
    pass on all six; Q20 passes on five (worst +0.0745) and fails on `_lcstor` (−0.2136, the F7-R-2 carry). Z and MW by tech equal the
    Gate 6 presolve-off baselines (rel ≤ 5e-11); five cases differ only by a degenerate zone split (noted per file), `_green_cp` identical;
    `_lcstor` has an X0 baseline for the first time. `q_lines` Q3 regex fixed (114(4), 117(4)). Judgment calls: old presolve-off X(12)
    sections dropped from the files (kept in history); derived files (inventory, health digests, gas burn) refreshed with the same runs.
    Verifier tests: item G8-1v (builder had no spawn tool).

125. **G8-2 formulation F-0.9 (formulation lead Fable, 2026-12-24, burst; `4563886`; gate-8.md §2–§4).** (1) §7.0.11 `my.foresight` ∈
    {perfect, myopic, rolling} + `my.foresight_window`: J* = max(1, N−k+1) windows (the window holding y_N decides all its vintages,
    F8-2-1); window LP on the case discount base (F8-2-3), truncated at the window end; earlier vintages as fixed cost-0 build columns, never
    in K0; `cap_acc` form in every window when N ≥ 2 (F8-2-4). (2) Chain total = evaluation LP (rel 1e-7 Z_PF), regret ≥ 0 hard; health
    `my.chain` (four legs, F8-2-6), `my.regret_sign`, `my.fingerprint` (input + window fingerprints, F8-2-8), `my.window_feasible` (per-window
    PRM precheck, F8-2-7); outputs `foresight_chain.csv`, `regret.csv`, `stranded.csv`, `windows/`; M30–M32. New default-on sub-switch
    `my.regret` (off = windows only; needed for timing runs, F8-2-5). (3) §7.0.12 `my.ts = per_year` (needs `ts.mode = clustered`);
    `periods_by_year.csv`; `my.ts_year`; M33–M34; optional `load_hourly_by_year.csv` replaces `load_by_year` (exactly one, F8-2-10).
    (4) §7.0.5 perpetuity F8-0-5 only in F-0.9 cases (F-0.8 byte-identical, F8-2-9); M35. (5) F-0.8 amendments 1–2 renumbered §7.0.13/14.
    (6) Toys verified by an independent LP: T7f 39.28/43.28 M$; T8b 44.28/54.28; T8f 71,232,000 per_year vs 68,206,330.58 shared;
    T8g 21·Z_single at 5 %. (7) benchmarks row G8 (definitions F8-2-12); data-schema §3.8, §5, rule 14. Code version moves to F-0.9 in G8-4.
    All F8-2-n calls accepted by the coordinator under the owner's delegation ("do not wait on me", 2026-12-24 live).

126. **G8-7 data (data lead Fable, 2026-12-24, burst; last `1d2bbc3`; runs 51661618764, 51664592409, 51669965284).** (1)
    `rts_gmlc_x_my_shift` + `_shift_1z` (F-0.9; heating season Dec–Feb; existing wind/PV ×1.5/×2.0, CSP/hydro flat). Finding: the load
    peak stays in August; the net-load peak moves to winter only in tail year 2040 (11 of top-100 NL hours winter in 2035). (2) GenX v0.4.5
    has `6_three_zones_w_multistage` (3 × 10 yr, 4.5 %) → `genx_3zone_ms` (+`_myopic`); `cfix_override` per vintage = (DF·OCC + FOM·Ω)/PVA
    so our coefficient equals GenX's DDP cost; conventions in `reports/genx-data/multistage/conventions.md` (16 rows). (3) `Can_Retire = 0`
    also removes GenX lifetime retirement. (4) The example's stages are identical without the CO2 cap (myopic = perfect), so an assumed
    growth variant `genx_3zone_ms_growth` (load ×1.0/1.15/1.30, cost paths) was added. (5) GenX multi-stage prices from saved balance duals.
    (6) First runs: our Z inside the DDP bracket on both cases. **Coordinator rulings (owner delegation):** (a) the growth variant is judged
    in G8-9 alongside the plain example (the plain example cannot discriminate foresight); (b) the frozen `_shift` case stays as the judged
    C8-2 case; a stronger `_shift` variant is not added this gate (criteria frozen) — its weak peak shift is a review note.

127. **G8-10 Gate 7 carries (builder Fable, 2026-12-24, burst; runs 51662232300, 51664712063, 51677295016; `61f284a`…`995df90`).**
    (1) F7-R-1 **not met**: no solver-option set solves `pjm_scale_synth` N_y = 4 within 30 min (best 42.6 min IPM + crossover, tol 1e-4;
    simplex ≥ 86 min; all health and C1–C9 pass). Root cause: IPX time per iteration ∝ N_y^1.76 at linear nnz (iterations ∝ N_y^0.20),
    crossover < 0.3 %, tolerance/thread options without effect, HiPO missing from the highspy 1.16 wheel, runner spread ±25 %.
    **Coordinator ruling (owner delegation, per the gate text "root cause + ruling"):** root cause accepted; the monolithic N_y = 4 bar is
    recorded as not met and carried to Gate 20 (PJM zonal runtime); myopic/rolling N_y = 4 time is reported in G8-8; new prep item P35
    (HiPO-enabled HiGHS build probe). (2) F7-R-2 **not met**: Q20 −0.214 (`_lcstor`, `_lcstor_1z`), +0.201 (`_x` alt year). `_lcstor`: the
    FY peaker rent is non-unique at a kink (one-sided values contain C_fix) — a degenerate dual, not a scarcity miss; alt year: a real miss
    of ~10 MW CT (0.5 %). DECISIONS 101(3) restrictions stay; remedies (Q20 on the FY rent interval, gap in MW, larger `ts.shoulder` k/H on
    the alt year) in `reports/drafts/g8-q20-diagnosis.md`, proposed for Gate 9 scoping. (3) F7-R-3 Q19 by tech: PASS on `_lcstor`, `_x`,
    `_ret`, `_hgas` (`_green*` no storage); the `_lcstor_1z` fallback (outside the criterion list) fails on its co-located existing unit,
    reported. Verifier tests: item G8-10v.

128. **P33 C7-2 post-merge check (verifier Fable, 2026-12-24, burst; `prep` `17cd676`, `reports/drafts/g7-c72-judge.md`).** PASS: N_y = 6
    solve 9,402.7 s, health 28/28, RSS 1.79 GiB; nnz 669,257 / 1,246,854 / 2,494,068 / 3,741,522; b = 0.9634 over {1,2,4,6} (margin 0.013),
    1.0002 over {2,4,6}. No Gate 8 finding; solve-time exponent ≈ 2.3 feeds F7-R-1.

129. **G8-3 `my.foresight` tests (verifier Fable, 2026-12-24, burst; `220dad9`).** 113 strict-xfail tests + 21 verifier-own passing tests
    (own scipy window loop reproduces T7f/T8b numbers); `cases/T7f` (myopic), `cases/T8b` (rolling 2) from `tests/g8_toys.py`; M30–M32
    injected at the solver entry. Open spec points F8-3-1..10 → amendment G8-2a.

130. **G8-4 `my.foresight` built (builder Fable, 2026-12-24, burst; `4efe8b2`).** Code version F-0.9. Myopic/rolling = J* window LPs over
    the Gate 7 builder; fixed cost-0 columns, dead vintages no column (ragged build block, F8-4-1); chain, evaluation LP, PF LP, regret; health
    `my.chain`, `my.regret_sign`, `my.fingerprint`, `my.window_feasible`; outputs per F-0.9; dashboard highlight kind `foresight`.
    `perfect` byte-identical to F-0.8 on T7 toys, `rts_gmlc_x_my`, `_my_prm` (A10). All G8-3 tests pass (markers removed, no assertion
    edits); fast tier 2065 passed / 0 failed. Toys: T7f 39.28/43.28, regret 4.0, stranded G 6.0 M$; T8b rolling 44.28 regret 0, myopic 54.28
    regret 10.0; T8d κ 62,500. `genx_3zone_ms_growth_myopic`: regret 0.995 bn$ = 1.25 % of Z_PF. Builder calls F8-4-1..12 accepted by the
    coordinator (owner delegation); wording into amendment G8-2a.

131. **G8-5 per_year/perpetuity tests (verifier Fable, 2026-12-24, burst; `0d005b1`).** 13 pass, 36 strict xfail for G8-6, 1 tied to F-0.9
    acceptance; `cases/T8f`. Findings F8-5-1 (M33 leaves T8f Z unchanged — judged on `periods_by_year`/`my.ts_year`), F8-5-2..7 (seams,
    assumed output layouts, `period` vs `period_id`, bit-exactness only for power-of-two λ) → amendment G8-2a.

132. **G8-1v / G8-10v verifier pairs (verifier Fable, 2026-12-24, burst; `8c6c7ce`, `d6534eb`).** G8-1 baselines: 94 tests pass, 8 seeded
    mutations caught, no defect (notes: X0r/X16 health `warn` only; git-history tests skip on depth-1 CI). Q19-by-tech judge: 20 tests pass,
    no defect. G8-1 and G8-10 now each carry their DECISIONS 90 verifier tests.

133. **G8-6 `my.ts = per_year`, `load_hourly_by_year`, F-0.9 perpetuity built (builder Fable, 2026-12-24, burst; `abd289e`).** Per-year
    §7.1 transform on year data (load, fuel, K0_{r,y}); `periods_by_year.csv`, `year` key on block_map/ts_fit/ts_rescale, `by_year` meta;
    health `my.ts_year` and `ts` per year. Hourly table replaces `load_by_year` (exactly one). Perpetuity in F-0.9 cases: PVA = DF(v)(1+ρ)/ρ
    for vintages alive at y_N; F-0.8 unchanged. Works with all foresight modes. All 50 G8-5 tests pass (markers only removed); fast tier
    2112 / 0 failed; shared/truncate outputs byte-identical on eight toys; T8e LP byte-identical. `rts_gmlc_x_my_shift_1z` local: Z 20.003 bn$
    per_year vs 19.977 shared; 2040 CT 667 vs 159 MW (net-load peak in January by 2040). Calls F8-6-1..10 accepted; F8-6-9 (scoreboard
    per-year sample not built) is a review note.

134. **G8-9 GenX multi-stage judge (verifier Fable, 2026-12-24/25, burst; `c1073f3`…`fb494c7`; runs 51669965284, 51688022356).**
    (1) `genx_3zone_ms_growth`: myopic per stage 84/84, DDP bracket (Z_PF inside, gap 8.8e-5), cross-evaluation 1.3e-7, regret 394.6 vs
    393.0 M$ — PASS. (2) `genx_3zone_ms`: bracket and cross-evaluation (2.1e-5) pass; myopic objective/capacity/energy exact; two stage-3 ME
    mean-price rows (8.2 % / 12.2 %) outside 1e-2 — one zone-hour at the system peak whose price is non-unique (our dual interval
    [28.35, 31,747.70] $/MWh contains GenX's 24,610.75). **Coordinator ruling (owner delegation): accepted as explained** under the
    "every larger difference explained line by line" rule; the judge CSV keeps FAIL, the evidence carries the explanation. (3) GenX builds
    costed in our LP equal GenX's own totals to ≤ 3e-15. (4) Conventions row 17: storage duration bounded per vintage (ours) vs on total
    capacity (GenX); effect 2.4e-5. (5) DDP stage prices not comparable on the plain example (conventions open point 3 corrected).

135. **G8-2a F-0.9 amendment 1 (formulation lead Fable, 2026-12-25, burst; `34a83bd`).** Wording only: §7.0.15 resolves F8-3-1..10,
    F8-4-1..12, F8-5-1..7 (ragged fixed columns incl. zeros; fixed column audited as X^max = x̂ at cost 0; Z_j excludes sunk annuities;
    decision-window tables; fingerprint encoding; `my.regret: off` → `skipped`; stopped chain returns with health fail, no chain tables;
    stranded uses effective rent; M33 judged on `my.ts_year`; hourly outputs keep `period` + trailing `year`; hourly = scalar bit-exact only
    for power-of-two λ). Builder findings F8-2a-1..3 (stopped-chain health rows, integer columns, `z_total_usd_yr` null) → item G8-4f.

136. **G8-8 part A C8-1 foresight (verifier Fable, 2026-12-25, burst; run 51685381910; `bca7fe1`…`45bcead`).** PASS 8/8: `rts_gmlc_x_my` and
    `_my_prm` × perfect/myopic/rolling 2 — every §2 check every window, UNEXPLAINED = 0 every window-year, C1–C9, L1, Z_chain = Z_eval, regret
    ≥ 0, ≤ 2.2 GiB; perfect Z = Gate 7. Regret: myopic 0.003 % (PRM off), 0.84 % = 235 M$ PV (PRM on: 1.8 GW wind 15 years early, CC instead
    of 2.8 GW CT in 2025); rolling 2 ≤ 29 k$. Stranded value of the 2025 vintage 2.3–5.5 % myopic. `pjm_scale_synth` N_y = 4 (regret off):
    myopic 571 s, rolling 2 2,898 s. Ledger `my.foresight`: keep as option, default `perfect`. Fixed-column `status` label → G8-4f.

137. **P35 HiPO probe (builder Fable, 2026-12-25, burst; `prep` `0680957`; runs 51684977364, 51688317289).** HiGHS HiPO solves
    `pjm_scale_synth` N_y = 4 in 175–298 s (IPX 3,275–4,284 s same runner), objective rel 1.5e-12, `capex run` health 43/43, same Z; free wheel
    `highspy-extras==1.16.0` (Apache-2.0/BSD-3) supplies it, no source build. Caveats: vertex vs IPX not compared, C1–C9 not run on HiPO,
    `solver=ipm` may alias to HiPO on the extras binary. **Coordinator ruling (owner delegation; free dependency, DECISIONS 26 satisfied):**
    adopt as a non-feature solver-option item G8-10b (pinned extras, `solver: hipo` on `pjm_scale_synth`, re-judge F7-R-1 at N_y = 4 and 6,
    verifier compares builds/prices/C1–C9 vs IPX, pin `solver: ipm` cases explicitly). If it passes, F7-R-1 is met within the gate text
    ("any per-case solver setting that keeps every health check and C1–C9").

138. **G8-11 Gate 8 spec trace (formulation lead Fable + three Opus subagents, 2026-12-25, owner live; `reports/gate-8-spec-trace.md`).**
    152 clauses of F-0.9 traced for `my.foresight`, `my.ts = per_year`, `my.eoh` perpetuity: 126 MATCH, 8 MISMATCH, 14 GAP, 4 G8-4f rows
    re-checked MATCH at `acf204d`. The LP of all three blocks matches the spec; no finding moves an evidence number; every fix is non-feature.
    (1) Code mismatches A-1 (deficit 1e-6..1e-3 MW raises instead of stopping), A-2, A-3, A-7/C-1, B-4, B-6 and gaps A-4 (PF/evaluation LP
    audits not in chain health or `valid` — close before the review), A-5 (storage stranded value netted over P and E), A-6 → one item
    G8-11-fix1 with F-0.9 amendment 2 (wording A-8, B-3, B-7, B-8, C-2, C-3) and the verifier's tests for gaps A-9, B-1, B-2, C-6.
    (2) Review notes for G8-12: B-5 (`shared` `ts.fit` judges `load.csv` only; 2040 net-load peak missed by 5.1 % on `_shift_1z` while the
    check reports 0), A-10 (quote stranded value with its non-unique share), C-4 (superseded F-0.8 `perpetuity` rows in Gate 7 reports).

139. **G8-11-fix1 F-0.9 amendment 2 (builder: Fable main session + two Sonnet builders; verifier Sonnet, tests from the spec; 2026-12-25, owner live).**
    §7.0.16, outputs/audit/wording only — no LP, schema-string or version change; `perfect` runs unchanged. (1) A window with a UCAP deficit
    above 1e-6 MW stops the chain (was 1e-3 MW; deficits in between raised `SolverError`). (2) Top-level `periods_meta.json` and `stage_s` of
    a chain cover all years / sum the windows. (3) New chain health row `my.regret_runs` (failing audits of the PF and evaluation LPs now make
    the chain invalid); two verifier tests that pin the chain row set were updated by the verifier. (4) Storage stranded value netted over
    power and energy. (5) Worst-row ranking fail > warn > skipped > pass. (6) Undiscounted regret blank under `perpetuity`. (7) `load.csv`
    validated before the solve under `per_year` + hourly table; `ts.shoulder_short` names the shortest year. Tests: `test_g8_11_fix1.py` 18
    pass (14 failed pre-fix); fast tier 2179 passed, 0 failed. Left for G8-11-fix2: C8-1 judge reads `windows/pf`/`windows/eval` health and
    re-judges the artifacts; regression tests for the trace's test gaps. No evidence number moves.

140. **G8-11-fix2 C8-1 judge J11 and re-judge (verifier Sonnet, 2026-12-25, owner live; `scripts/g8/c81_judge.py`; judge-only run 51704985099 on
    the artifacts of 51685381910).** Trace finding A-4 closed on the evidence: the PF and evaluation LPs of all four RTS chains
    (`rts_gmlc_x_my`, `_my_prm` × myopic, rolling 2) have 0 failing health rows (44 / 31 rows PRM off, 47 / 32 PRM on); overall C8-1 verdict
    unchanged (PASS). `pjm_scale_synth` chains ran with `my.regret: off`, so J11 is n/a there. Artifacts predate amendment 2, so the
    `my.regret_runs` row itself is first written by the next solve run. Remaining test gaps → G8-11-fix3.

141. **G8-12 Gate 8 review (PM Fable; markets and consulting reviewers Opus; rigor audit Sonnet; 2026-12-25, owner live;
    `reports/gate-8-review.md`).** Recommendation: pass with findings; defaults `perfect` / `shared` / `truncate`; 14 yes/no decisions for
    the owner. Review-time additions (no model change): G8-11-fix4 tests (fail sides of g1(iv)/g2/g3, wrong-fleet mutant, storage stranded
    rent; §7.0.16 item 4 wording corrected — `valid` is the fingerprint flag); judge check J12 (stranded value with non-unique share: 2025
    vintage 2.26 % of cost of which 1.03 % non-unique with PRM off; 5.55 % of which 5.55 % with PRM on; run 51713104402); sensitivity case
    `rts_gmlc_x_my_prm_flatelcc` (ELCC/IRM/pool factor held at 2030 values: myopic regret 9.5 M$ = 0.034 % vs 235.3 M$ = 0.837 %; 2025
    wind 0 vs 1,844 MW; local run); export fixes (regret basis label on GenX twins, small unserved energy with PRM off = info, `_my` and
    `_my_prm` on the results tab at 12 periods); evidence drafts F and G; `reports/gate-8-evidence.md` assembled. STATUS:
    AWAITING_OWNER_REVIEW.

142. **G8-8 part B C8-2 (verifier, burst session 2026-12-25; runs 51698463071, 51698784877, 51701642397, judge 51711114785; recorded by the
    owner-live session from `reports/drafts/gate-8-evidence-B-C.md`, the burst claim being stale).** `shared` passes Q2/Q3/Q16/Q17r on
    `rts_gmlc_x_my` and `rts_gmlc_x_my_shift` against the verifier's decomposition reference for X0^my (gap ≤ 6.8e-7); `per_year` fails Q3
    on `_shift` (2030 CT 54 vs 208 MW; 2035 CC 264 vs 358 MW); on the fallback `_shift_1z` (monolithic IPX and HiPO, same vertex) both
    modes fail Q3 (2030 CT 101 / 116 vs 229 MW). Keep rule met as written (Q16tot 0.9824 % → 0.1013 %, cut 89.7 %) but the gain is in the
    tail year 2040. `my.eoh` perpetuity vs truncate on `rts_gmlc_x_my`: 4855.5 MW in reported years under both, 90.2 MW CC/CT re-split.
    Monolithic X0^my memory 9.5–10.3 GiB. Calls left to the gate review: DECISIONS 141 / 145.

143. **G8-4f stopped-chain fixes (builder + verifier, burst session 2026-12-25; `4ac2472`, `e787e37`, `1b05143`; recorded by the owner-live
    session).** F8-2a-1..3: a stopped chain writes worst-window health rows per `check_id`, integer chain columns and null
    `z_total_usd_yr`; fixed-column labels per §7.0.15. `tests/test_g8_4f_stopped_chain.py` 22 pass. No LP change.

144. **G8-10b HiPO solver option (builder + verifier, burst session 2026-12-25; runs 51698756876, 51701379470;
    `reports/gate8-data/g810b/verdict.md`; recorded by the owner-live session).** `solver: hipo` (pinned `highspy-extras==1.16.0`) on
    `pjm_scale_synth` only: N_y = 4 solve 212 s and 250 s on two runners, 42/42 health, 9/9 certificate checks; N_y = 6 737 s, 3.61 GiB.
    HiPO = IPX (Z rel 0, same vertex, same price hash) at N_y = 1 and 2 and on the 5.4 M-row `_shift_1z` X0^my LP; the N_y = 4 pair on
    the stress case was not run. Stored workflows pinned to `solver=ipx`. F7-R-1 met within the gate text.

145. **Gate 8 approved (owner live, 2026-12-25: "pass").** Read as yes to all 14 decisions of `reports/gate-8-review.md` §5, as recommended:
    pass with findings. (4) the decomposition reference is accepted as X0^my for the three-zone cases, so C8-2 passes with `shared`; the
    `_shift_1z` Q3 failure of both modes is a documented finding; `my.ts` default `shared`, `per_year` an option; the 9.5–10.3 GiB
    monolithic reference runs are an exception to the memory budget. (5) the two GenX plain-example price rows are accepted as explained.
    (6) F7-R-1 closed on HiPO (re-time at Gate 20), F7-R-3, F7-R-4, C7-P closed; F7-R-2 carried to Gate 9, both DECISIONS 101(3)
    restrictions stay. (7) defaults `perfect` / `shared` / `truncate`. (8) F-0.9 with amendments 1–2 accepted. (9) merge `gate-8` into
    `main` once CI is green on the head. Follow-up items approved: (10) rename stranded value to "unrecovered cost of new builds", always
    with its non-unique share; (11) per-year `ts_fit` under `shared` (warn only) and a full-chronology adequacy check in client studies
    with a changing shape; (12) label PRM cases "mixed-vintage ELCC/IRM", one delivery year per row by Gate 16; (13) a shift case whose
    net-load peak moves inside the reported years; (14) price-setter share-by-technology table for multi-year runs in the gate workflow.

146. **G9-0 Gate 9 criteria draft (formulation lead Opus, 2026-12-25, owner live; `docs/gates/gate-9.md`).** Proposed: reserves as linear
    co-optimized products — S1 = 10-minute spin per area, then S3 = S1 + regulation-up + flex-up, no down products; shortage pricing as a
    two-step ORDC of bounded slack (assumed test values $300 on a 10 % extension, $850 on the requirement; deepest step unbounded so the
    reserve price is defined when load is shed; 8-step curve as a sensitivity); default off; a one-row `online_proxy` sub-switch until
    Gate 11; PV/wind/CSP ineligible, candidate batteries eligible with 1 h of stored energy per reserve MW; Q20 judged as a range; a rule
    for lifting DECISIONS 101(3). Open: the vendored PLEXOS reference has no reserve results; PJM ORDC values are recalled, not sourced;
    F7-R-2 may still fail (steps narrow price kinks, they do not remove them). 15 owner questions → STATUS: AWAITING_OWNER_REVIEW.
    Same session: follow-ups 12, 13 (`rts_gmlc_x_my_shift2`; PRM labels) and 14 (price-setter share script and dispatch-only workflow).

147. **G9-F10 / G9-F11 F-0.9 amendment 3 (formulation lead Opus; two builders and one verifier Sonnet, tests from the spec; 2026-12-25, owner
    live; §7.0.17).** Outputs and audit only; no LP, schema-string or version change; `perfect` runs and every run without the hourly load
    table are unchanged. (1) "Stranded value" is now **unrecovered cost of new builds**: `unrecovered.csv` / `unrecovered_usd` (no alias),
    with `net_usd` (signed), `cost_usd`, `non_unique`, and `unrecovered_summary.csv` by vintage and technology with the non-unique share;
    readers of stored Gate 8 artifacts accept either name. (2) Under `shared` with `load_hourly_by_year` and clustered periods the audit
    writes `ts_fit_by_year.csv` and a warn-only health row `ts.fit_year`. **Assumed limit: net-load `peak_err` 0.03** (the `ts.fit` check
    has no peak limit; owner may change it). On `rts_gmlc_x_my_shift_1z` the row warns: 2040 net-load peak −5.13 %, pre-rescale energy
    −6.3 %, correlation error 0.283. (3) Required study step: full-chronology re-dispatch of the final builds when the load or VRE shape
    changes between years and `shared` is used. Tests: 70 in the new and renamed files; fast tier 2266 passed, 0 failed.
    Same session: G9-F13b workflow `gate9-c82-shift2.yml` started (run 51720349304); export carries every model year of multi-year cases.

148. **Gate 9 criteria approved (owner live, 2026-12-25: "yes").** Yes to all 15 questions of `docs/gates/gate-9.md` §12 as recommended; the
    file is frozen. In the same answer the owner confirmed the assumed net-load `peak_err` limit of 0.03 for `ts.fit_year` (DECISIONS 147).
    Scope: upward reserves only (S1 = 10-minute spin per area, then S3 = + regulation-up + flex-up), stepped ORDC with an unbounded deepest
    step (test curve O2: 300 $/MWh on a 10 % extension, 850 $/MWh on the requirement, assumed; O8 sensitivity), reserves default off,
    `online_proxy` sub-switch until Gate 11, PV/wind/CSP ineligible, candidate batteries eligible with 1 h of energy per reserve MW,
    scarcity rent judged as a range (Q20i), DECISIONS 101(3) lifted only by the §7 rule, no PLEXOS reserve comparison, tolerances and
    performance budget as drafted, work order G9-1 … G9-17.

149. **G9-3 F-0.10 (formulation lead Opus, 2026-12-25, owner live; `f9e15d1`).** §7.3 `reserves.*` specified in full, default off; an F-0.9
    case is unchanged. Unbounded deepest ORDC step, cumulative ramp, separate sustain duration. Class `RESERVE_ORDC` plus a reserve
    price-setter report; circular pairs get an interval test. Selectors `reserves.products` (S1 / S3), `reserves.curve` (O2 / O8).
    Reserves with `dcpf` or linked storage: `DataError`. Benchmarks Q20i, Q21. Findings F9-3-1..11; toys T9a–T9i and T9j(b) match a
    scratch LP. **Two rulings taken on the formulation lead's recommendation, for the owner to confirm at the gate review:** F9-3-1 —
    storage may hold reserve while load is shed (5 MW shed for 16 h with 13.5 MW of storage reserve in a test), which contradicts the
    gate-9.md §2.5 sentence "reserves run out first"; the LP is left as specified and the case is reported. F9-3-3 — a circular
    energy/reserve price pair is judged by an interval test instead of being counted `UNEXPLAINED` (read literally, `UNEXPLAINED` = 0 is
    unreachable). Same session: G9-7 reserve data (`cases/raw/rts_gmlc_reserves/`; spin = 3 % of load derived, regulation and flex
    series observed, ORDC values assumed; the 38-of-336-hour committed-headroom gap reproduced).

150. **G9-4 / G9-5 / G9-6 `reserves.enabled` built (verifier Sonnet: toys and tests from the F-0.10 spec; builders Sonnet: core, then audit;
    2026-12-25, owner live).** New `src/capex/reserves/` and `src/capex/audit/{reserves,reserve_setter}.py`; code version F-0.10 (every run
    fingerprint changes; the version pins in `test_g3_fix3.py` and `test_health_fingerprint.py` were updated by the builder, as at earlier
    version changes). Toys T9a–e, g–i and the §10 fixtures match the closed forms (Z, energy and reserve prices); `tests/test_g9_4_reserves.py`
    172 pass. Reserves off: LP and output hashes unchanged on T1, T5b_arb, T7h, T7p_a, T8b, pjm5bus. Two verifier expectations were wrong
    and were corrected by the verifier after its own reference LP: B9-6-1 (with a 25 $/MWh curve on T9a the 10 MW of free headroom is
    awarded: Z = 2050 × 8760, energy price 45) and B9-6-2 (with `ra.prm`, profit includes `cap_rev`, §7.9). Standing until the spec
    trace: verifier readings V9-4-1..8 (row order, CSV outputs, all 11 `reserves.*` health rows always emitted, ghost product = `DataError`,
    award split between nested or ramp-limited products not unique) and builder choices B9-5-1 (`online_proxy` rejected until G9-13),
    B9-5-2 (`*_res` cases default to S1 and O2; no alternate-year variant yet). Smoke `rts_gmlc_res` (fixed fleet, 65 s): 46 health rows
    pass, UNEXPLAINED 0, **no hour with a reserve price, payment 0** — spin does not bind on the fixed fleet without `online_proxy`
    (expected, gate-9.md q6; it matters for the non-vacuity criterion). **`rts_gmlc_x_lcstor_1z_res` did not finish in about 12 min on the
    2-core box (stage unknown): a risk against the S1 ≤ 2 × time budget; G9-8 measures build against solve time first.** Fast tier:
    2479 passed, 1 failed, 105 skipped, 29 xfailed (the one failure is the F9-2-1 test of DECISIONS 151).

151. **G9-2 price ranges and per_year audit re-derivation (builder and verifier Sonnet, 2026-12-25, owner live).** `run.json` gains
    `price_range` on every run (non-canonical: per zone and model year `mean_lo`, `mean_solver`, `mean_hi`, `hours_nonunique`; reserve
    (product, area) records since G9-6). Gate test met: on `genx_3zone` the ME range is 31.399 / 35.02 / 42.81 with 2 non-unique hours and
    contains 31.40 and 34.21. Trace B-2 closed: under `per_year`, `ts.data_copy` re-derives s_q and `my.ts_year` re-derives the whole
    period selection with the audit's own code (`audit/ts_select.py`); mutants b, c, d are caught; the selection matched production on 88
    single-year variants and five RTS `per_year` configurations. **Finding F9-2-1 (open; verifier test left failing):** an hour whose load
    exactly equals a capacity step is classed `TIE_AT_BOUND` and carries no `price_lo`/`price_hi`, so its non-unique price ([20, 80] in
    the verifier's toy; 121.67 h) is not counted and `mean_hi` is low by 0.83 $/MWh there. M8-7 is therefore only partly met → item
    G9-2-fix1 (rule in the spec first). Wording still open: where "the summary" prints the three means; the `null` rule for an infinite
    end is implemented but untested (it needs a failed dcpf loop).

152. **G9-F13b / G9-15 `shared` against `per_year` on the fair shift case (verifier Sonnet workflow `gate9-c82-shift2.yml`; Actions run
    51720349304; `reports/gate9-data/c82s2/judge_run51720349304.md`).** `rts_gmlc_x_my_shift2` moves the net-load peak to winter from
    2030, inside the reported years. Against the decomposition reference (gap 9.6e-7): **`shared` fails every measure in 2030 and 2035**
    — Q2 5.75 % / 6.50 %, Q16 7.53 % / 9.46 % (limit 1 %), full-chronology unserved energy 26124 / 32975 MWh against 1797 / 2050 in the
    reference (its own LP reported 917 / 1697), 2030 gas CT 171 MW against 897 MW. **`per_year` passes Q2, Q16 and Q17r in every reported
    year** (Q16 0.14 % / 0.19 %; unserved 4004 / 4676 MWh) and fails only Q3 in 2030 (gas CT 742 against 897 MW, limit 91 MW). Q16tot:
    `shared` 5.40 % (1139 M$ PV), `per_year` 0.11 % (23.6 M$ PV); on reported years 4.87 % against 0.094 %; the `per_year` builds are
    1115 M$ PV (5.0 %) cheaper on the full chronology. One-zone case (monolithic HiPO reference): same picture (`shared` Q16 5.14 % /
    3.84 %; `per_year` 0.14 % / 0.19 %, Q3 fails in 2030). Keep rule met on reported years too (cut 97.9 % and 95.9 %). **This reverses
    the Gate 8 reading that `per_year` shows no benefit in reported years (DECISIONS 145 (4b)); the `my.ts` default is question (7) of the
    Gate 9 review.** No model change in this entry.

153. **G9-8 reserve-run workflow and timing study (two builders Sonnet, 2026-12-25, owner live; beside G9-2-fix1).** `gate9-reserves.yml`
    with runner `scripts/g9/res_run.py`: part `smoke` (4 jobs), part `all` (37 jobs from gate-9.md §6; not yet in the matrix: S3 with the
    proxy, the VRE-eligible sensitivity, the `_x` alternate year and its shoulder grid, the Q20i ±1 MW re-solves), `judge` placeholder.
    Timing (local, 2 cores; Actions decides the criterion): LP build about 1 s; **the solve is the slow stage** — `res_head` rows cannot
    be presolved into bounds as `gen_max` can and zero-cost awards add degeneracy (1-zone presolved rows 208k → 733k). `rts_gmlc_res`:
    solve 3.2–4.1 × `rts_gmlc`, total 2.1 × (budget 2 ×), 3.5 GB, nnz 1.60 ×; dual simplex 25 s, HiPO 93 s, same Z. `rts_gmlc_x_lcstor_1z`
    solves in 192 s; its `_res` case did not finish under simplex, IPX or HiPO in the 215–300 s each was given. Audit table reads fixed:
    audit 9.5 → 4.6 s, LP and outputs hash-identical. Proposals not applied (they change the matrix): `res_ramp` as bounds, cached
    audit data. **Open for the owner:** reference runs with reserves stop on F9-0-5 because linked batteries are reserve-eligible
    (PLAN "Needs owner").
154. **G9-2-fix1 `TIE_AT_BOUND` price interval (finding F9-2-1; formulation lead rule + builder, verifier Sonnet tests from the spec; scheduled
    run 2026-12-25).** F-0.10 amendment 1 (§4 "`TIE_AT_BOUND` interval", audit only, LP unchanged): in an F-0.10 case a `TIE_AT_BOUND` hour writes
    the `CAPACITY_RENT` check interval [max MC at cap, min(VOLL, min MC with room)] in `price_lo`/`price_hi` when both ends are finite and hold
    the price; no flag added, so the scoreboard C2 midpoint is unchanged; under dcpf only in uncongested component-hours. **Version-gated to F-0.10**
    because goldens are refreshed only at gate boundaries (gate2 T1 has 34 tie hours); the A10 sentence (top, §7.3.12) now exempts these two
    cells. §4.1: the three means live only in `run.json`; the G9-9 judge/evidence and the results-tab export must print `mean_lo`/`mean_hi`
    beside each mean price (export: with G9-8). Verifier: `tests/test_g9_2_price_range_b2.py` single-year toy now declared F-0.10;
    `tests/test_g9_2_fix1_tie_interval.py` (F-0.10 hand interval, earlier versions empty, VOLL end, infinite end empty, scoreboard unchanged,
    dcpf uncongested [10, 14] / congested empty). Fast tier 2486 passed, 0 failed, 29 xfailed.
155. **G9-9 C9-1 / C9-2 judge and Q20i code (verifier Sonnet, scheduled run 2026-12-25; `5066427`…`32a2e8b`).** `scripts/g9/res_judge.py`
    (C9-1 criteria 1–3, C9-2 criteria 4–5, health and UNEXPLAINED per run, `mean_lo`/`mean_hi` beside every mean price, NOT RUN for any missing
    artifact), `scripts/g9/q20i.py` (R⁻, R⁺, distance, width, convexity check; Z^op = variable + unserved + reserve shortage) and
    `res_run.py run --fixed-fleet … --delta-mw ±1 --pk-from X0` (checked on `T5b_screen` against the closed form); workflow part `c912` and the
    judge job. Evidence run 51833868721 (12/12 jobs), judge 51835213115: health and UNEXPLAINED = 0 (energy, reserve) on all 12; C9-1 Z_off ≤ Z_S1
    ≤ Z_S3 holds (equal to rounding), C1 7.0968 % (px) / 7.1360 % (px_cp) against stored 7.10 / 7.14, every G1 equal to its stored gap, unserved 0;
    C9-2 Gate 5 Q-metrics 24/24 pass with S1 and S3 (Q11/Q12 judge nothing: no storage above the revenue floor). **Both are vacuous: λ > 0 in 0 h
    with S1 and S3, reserve payment 0** — plumbing evidence only, no evidence of reserve value. C9-1 compares the 336-h window cut from the
    full-year runs (valid: no storage, reserve rows do not link hours); Gate 4 stored values have two decimals, so C1/G1 are compared at that
    precision. **C9-5 budgets missed on these cases:** S3 peak RSS 5.07–5.54 GiB (budget 5.0), S3 solve 6–9 × off (4 ×), S1 solve 2.8–3.6 × (2 ×).
    Not run: S3 + proxy (G9-13/14); VRE-eligible sensitivity (the eligibility table carries no VRE capability). Matrix wiring of the Q20i re-solves
    and the battery power/energy variants: G9-11. Sessions cannot download Actions artifacts (proxy blocks the storage host); job logs work. Fast
    tier 2507 passed / 0 failed / 29 xfailed. No change under `src/capex/` or `cases/`.
156. **Storage rule in the Gate 9 reference runs (owner live, 2026-12-25; answers PLAN "Needs owner" F9-0-5 / dashboard d153).** Owner: batteries
    need not be linked across periods; they should have the same SOC at the start and end of each period, and be co-optimised across energy and
    reserves. Applied as `storage.inter_period = flagged` (the model default, §7.2) in every X-family X0 and FY run of Gate 9, reserves on **and**
    off (so Z_on ≥ Z_off and Q2/Q16/Q21 compare like with like): batteries keep the cyclic per-block rows and provide reserves through
    `res_st_head` / `res_st_soc`; only `long_duration` storage (`ldes_100h`) stays linked, and F9-0-5 (linked + eligible = DataError) now applies
    to it alone. `scripts/g9/res_run.py` mode `x0` (X0 jobs and every `--fixed-fleet` FY / Q20i re-solve); C9-2's R0 on `rts_gmlc` keeps `all`
    (already judged, no eligible storage). Checked: `rts_gmlc_x_res`, `_lcstor_res`, `_lcstor_1z_res` S1 now load and build, reaching the solve.
    Consequences stated: (1) the Gate 9 X0 is no longer the exact chronological dispatch of Gates 5–8 (`all`), so Gate 9 X(16) vs X0 measures
    period selection with the same battery rule, not the error of the cyclic-battery approximation; Gate 5–8 baselines are unchanged. (2) Runtime:
    the link rows are small (about 3 rows per block per battery); the slow part is the reserve headroom rows (DECISIONS 153), so the gain is
    expected to be modest; G9-10 records it. A reserves-off X0 `all` vs `flagged` control on one case would size effect (1) (optional, review).
157. **Reserve runtime measures (owner live, 2026-12-25, after the DECISIONS 153 timing study).** Owner: "Always pool identical units within a
    location. Add a tiny reserve cost. Only model a single spin reserve product. Do ramp limits as bounds." Read as: (1) **pooling**, default on
    for every case: resources in the same zone with identical tech, status, K0, heat rate, VOM, availability profile, ramp and reserve
    eligibility are merged into one resource before the LP (exact for this LP: no commitment); outputs report the pool with its member ids.
    Counted on the data: spin-eligible units 72 → 39 (`rts_gmlc_res`), 57 → 32 (`_lcstor_1z_res`); all resources 155 → 97 and 146 → 90.
    (2) **tie-break cost** ε on reserve awards, graded slightly by unit (a uniform ε only stops over-procurement; it does not break ties between
    units); value and grading set in the spec; prices of non-scarce hours become ≈ ε, so the "priced hour" threshold must sit above ε.
    (3) **spin only** in every judged Gate 9 run: S3 runs (C9-1, C9-3 on `_x`/`_lcstor_1z`, C9-5 S3 budget) are dropped from the criteria; the
    built multi-product code and toys T9c/T9g stay as tested options. (4) **`res_ramp` as column bounds** where it has one variable (existing
    units); rows with a build column stay rows. Spec first (formulation lead), then builder and verifier; items G9-8a…c in PLAN, before G9-10.
158. **Exact runtime items approved (owner live, 2026-12-25: "Yes").** After G9-8b, three items that change how the answer is reached, not the
    answer: (1) fixed-fleet full-year runs (FY, Q20i re-solves) solved block by block in parallel when no linked (`long_duration`) storage has
    capacity — exact under DECISIONS 156; a run with linked storage keeps the monolithic solve; (2) warm starts (HiGHS basis): reserves-on from
    the reserves-off solution, ±1 MW re-solves from their base run; (3) non-solver time: reserve audit data computed once per run, vectorised
    price-setter components, compact writing of large tables. Each keeps Z and canonical outputs identical (tests from the spec). Deferred until
    G9-8b is timed: reserve rows by constraint generation, fingerprint cache of identical runs, HiPO retry, wider pooling.
159. **Schedule and models (owner live, 2026-12-25).** Each scheduled work session does up to three plan items (in order, each with its own claim,
    commit, tick and log line; stop at a gate boundary or a blocking owner question). Main session model: Fable (`claude-fable-5-2`); subagents
    default to Opus, Fable allowed for the more intensive problems; [Sonnet]/[Haiku] labels on existing PLAN items are read as Opus. Subagent
    cap read as 2 per item (was 2 per session; assumption, owner may change). Replaces DECISIONS 87's one-deliverable rule and the Sonnet default.
    Applied to the three work-session scheduled tasks (prompt and model), `CLAUDE.md` and `.claude/agents/*.md`. The PM scrum main session also moved to Fable (owner, same day)
    . `main` still carries the old `CLAUDE.md` until the next gate merge; the scheduled prompt states the new rules.
160. **G9-8a F-0.10 amendment 2: pooling, tie-break cost, ramp bounds, spin-only criteria (formulation lead, 2026-12-26; spec only, no code; applies DECISIONS 157).**
    `docs/formulation.md` §7.3.16 (plus pointers in §0, §6.1, §7.3.1–§7.3.12, §8 hooks 19–20, §10 toys T9k–T9n), `docs/data-schema.md` (§1.1, §3.3, §5, rule 16),
    `docs/benchmarks.md` (§6.1), `docs/gates/gate-9.md` (amendment 2 block in §6; superseded words struck through). Three switches, one per measure, so each can be timed:
    (A) **`pool.identical`** (`on` by default in an F-0.10 case): resources equal in every value the active blocks read (all `resources.csv` columns except id, provenance and `x_`
    columns; availability series; by-year and by-vintage rows; reserve eligibility and ramp) become one LP resource; exact equality, no tolerance; capacities and build limits sum,
    per-MW data carry over; exact because every per-resource row is linear and homogeneous in the resource's variables and capacity (same $Z$, pro-rata member solution optimal,
    same optimal prices). Pool id `<first member>__x<n>`; outputs at pool level plus `pool_members.csv`; health `pool.identity`. (B) **`reserves.tiebreak_eps`** $\varepsilon_0$ = 0.01 \$/MW per h
    by default (0 = F-0.10 as built): $\varepsilon_{r,k}=\varepsilon_0(1+\tfrac12(n+\kappa/|\mathcal K|)/N)\in[0.010,0.015)$, $n$ = position of the provider among the $N$ providers of its product and
    area in table order; own objective component `reserve_tiebreak`; **judged cost $Z^{net}=Z-Z^{tb}$**, with $Z^*_0\le Z^{net}\le Z^*_0+B^{tb}$ reported per run; stationarity, revenue
    identity and price-setter checks use the net price $\lambda-\varepsilon$; reserve class `TIEBREAK`; **priced hour: $\lambda>\theta_\lambda=tol_\pi+1.5\varepsilon_0=0.025$**. (C) **`reserves.ramp_form: bound`** (default): a ramp
    limit with one award column on a resource without build column is the column's upper bound; its dual is the reduced cost, reported under the label `res_ramp`; same $Z$, prices, rents.
    Mutations M43–M46. Toys checked with scratch LPs (highspy 1.16.0, presolve on and off): T9k $Z$ = 63,951,504 pooled and unpooled, $\pi$ = 20 / 20.01 / 50; T9l $Z$ = 34,164,000
    ($\varepsilon_0=0$), 34,166,628 with $Z^{tb}$ = 2,628 (default), $\lambda$ = 30 / 30.01; T9m $Z$ = 76,971,200 ($\varepsilon_0=0$, awards non-unique), 76,973,779.33 with unique awards, $\lambda$ = 0.011667 /
    0.013333 / 850, $\pi$ = 22 / 24 / 873.986667; T9n $Z$ = 113,880,000, $\lambda=\rho^{rr}$ = 1000 in bound and row form. 300 random one-zone LPs: pooled = unpooled $Z$ and prices, bound = row,
    the $Z^{net}$ bounds and the revenue identity with the net price all hold.
    **Findings.** F9-8a-1 member outputs by pro-rata split cannot equal an unpooled golden byte for byte (a vertex against a non-vertex), so "default on, every case" cannot hold for
    earlier-version cases without refreshing goldens mid-gate. F9-8a-2 with the availability profile in the key the counts are 155 → 105 and 146 → 104 resources (157 said 97 and 90, counted on
    static columns); spin-eligible 72 → 39 and 57 → 32 confirmed. F9-8a-3 no pool outside the RTS cases, none among candidates or storage today. F9-8a-4 equal $K^0$ is not needed for
    exactness and dropping it pools nothing more on RTS. F9-8a-5 the tie-break cost is visible: $Z^{tb}$ is 3–5 × 10⁻⁵ of $Z$ on `rts_gmlc_res`, above the test tolerances. F9-8a-6 the grade
    spread is capped at $tol_\pi/2$, so the step between neighbours is $0.005/N$; above about 50 providers per area at $w=1$ it is below solver tolerance. F9-8a-7 Q21 and non-vacuity would
    count tie-break prices. F9-8a-8 the cost is a perturbation, which §6.1 (e) forbade; allowed on awards only. F9-8a-9 with a pool in a tied hour the price-setter technology split
    differs from an unpooled run. F9-8a-10 a basis cannot be reused between LPs with different partitions (G9-8d): the transform takes a finer partition as an internal argument.
    **Rulings taken on the formulation lead's recommendation, for the owner to confirm at the gate review (none blocks G9-8b):** (1) pooling is version-gated to F-0.10 cases, as
    amendment 1 was (DECISIONS 154); cases below F-0.10 are not pooled and keep their goldens; a pooled reserves-off reference is the `_res` case with reserves off. (2) The tie-break cost
    is **on by default** whenever reserves are on; toys T9a–T9j are defined at 0. (3) Priced hour at 0.025 \$/MW per h, and Q21 summed over priced hours only. (4) C9-5 ratios are taken
    against the same case with reserves off and pooled (the stricter ratio); the ratio against the unpooled Gate 8 run is printed beside it. (5) Spin only also means: the proxy run is
    S1 + proxy, and C9-2 is judged with S1 alone (its S3 result stays on record).
    **For G9-8b (builder, verifier).** The code version string stays `F-0.10`: no golden is refreshed, fingerprints change only with the commit, earlier-version cases must stay
    byte-identical. `pool.identity` and `pool_members.csv` are written only when a pool exists, so the T9j (a) identity tests stay green (none of their cases has a pool). The committed
    T9a–T9i case files need `reserves.tiebreak_eps: 0`, or their closed forms move by $\varepsilon$. Pooling runs after `ts` on the unpooled data, with the partition taken from the source
    tables. `scripts/g9/res_judge.py` must use $Z^{net}$ and $\theta_\lambda$; tools that pass resource ids between runs read `pool_members.csv`. Time each switch on its own
    (`rts_gmlc_res`, `_lcstor_1z_res`): the gain of each measure is not known. Not verified here: any runtime; the `TIEBREAK` class inside the full price-setter procedure; pooling of
    storage, candidates, multi-year and `dcpf` cases (by argument only; the random test had thermal units in one zone).
161. **G9-8b amendment 2 built (builder Opus; verifier Opus, tests from the spec; scheduled run 2026-12-26).** New `src/capex/pool.py` (transform with the finer-partition argument,
    `Case.unpooled`), `src/capex/audit/pools.py` (`pool.identity`), tie-break cost and ramp bounds in `src/capex/reserves/`, net price in the audit and the multi-year accounting,
    `run.json` `z_net_usd_yr`; `scripts/g9/pool_identity.py`, `pool_tables.py`; `res_judge.py` on $Z^{net}$ and $\theta_\lambda$; workflow parts `smoke` (14 timing jobs), `s3`, `pools`; S3 out of
    `all` and `c912` (8 jobs). Code version stays F-0.10; earlier-version outputs byte-identical on 40 case folders; with all three switches off the LP hashes as before on 7 reserve cases.
    **Pooling on = off (ε 0):** `rts_gmlc` 155 → 105, Z 400,788,145.47, rel. difference −2e-14; `_px`, `_px_cp`, `_res`, and at 12 periods `_x` (151 → 110), `_x_lcstor` (160 → 119),
    `_x_lcstor_1z` (146 → 104), `_x_lcstor_1z_res`: all below 1e-13; no pool on T1–T4, pjm5bus, T7b, T7h, T8b, genx_3zone (identical). Verifier: `tests/test_g9_8b_amendment2.py`
    (303 tests: toys T9k–T9n and M43–M46 at the spec values with its own LP, identity key, version gate, grades, net-price identities, bound = row, 26 golden and later toys with
    every resource split in two); `test_g9_4_reserves.py` layout and M40 tests now run in both ramp forms, `test_g9_9_judge.py` c912 = 8 named jobs (spec changed by amendment 2).
    **Timing, local 2 cores, `rts_gmlc_res` full year (solve s / total s; off pooled 5.4 / 19.0):** as built 29.5 / 55.8; pooling 17.1 / 37.3; bounds 28.5 / 54.1; pooling + bounds
    16.4 / 36.1 (1.9 × off: inside the 2 × budget); **tie-break cost alone 164.4 / 191.4; all three defaults 45.2 / 65.1 (3.4 ×: outside)**. Peak RSS 3.5 → 2.1 GB. `_x_lcstor_1z_res` at
    12 periods, solve s: built 25.8, pooling 15.5, pooling + bounds 15.4, ε alone 23.4, all 13.7. **Finding F9-8b-1: the graded tie-break cost slows the full-year fixed-fleet solve
    about 3 × and is neutral on the 12-period expansion case; pooling is the measure that pays (−40 %), bounds alone do little.** The default stays 0.01 (owner's instruction,
    DECISIONS 157) until the Actions timing run is read; **owner question (not blocking): keep ε on by default, or default 0 with ε as an option?** Recommendation: default 0 if
    Actions confirms the local result. Spec readings B9-8b-1..14 in §7.3.16 G (wording; schema key `tol_pi_abs`). Not done: `rts_gmlc_x_my*_res` solved with the new defaults; pooling
    with `per_year`, linked storage or PRM + reserves is untested beyond the split goldens.
162. **G9-8c fixed-fleet full-year runs solved block by block; Actions timing of amendment 2 read (builder and verifier Opus; scheduled run 2026-12-26).** Runner only, nothing under
    `src/capex/`: `scripts/g9/blocks.py` (`partition`, `solve_blocks`, `BlockSolver`, `certificate`), `block_compare.py`, `res_run.py --blocks auto|off --jobs N` (default `auto`;
    `smoke` jobs pinned to `off`), workflow part `blocks`. Separability is read from the LP (formulation §7.3.16 D.1); **ruling (formulation lead role): a linked storage present with
    zero capacity falls back to the monolithic solve** (exact, slower; reachable only in multi-year cases), and "outputs equal" means outputs unique at the optimum plus an optimality
    certificate of the stitched solution. Verifier `tests/test_g9_8c_blocks.py` (117 fast + 9 `ci`, all pass): 8 toys and 12 random fleets certified in its own LP, fallbacks, 1/2/3
    workers bit-identical, wrong-order and wrong-block guards. **Local (2 cores), monolithic → blocks, 122 blocks:** `rts_gmlc_res` S1 defaults solve 48.7 → 4.3 s, total 70.3 → 24.7 s; off
    5.9 → 3.1 s; `rts_gmlc_x_lcstor_1z` FY(12) 8.2 → 4.1 s; `_res` FY(12) S1 45.7 → 4.3 s. Z differs by at most 1.6e-15 relative, prices by at most 1.1e-14 $/MWh, health all pass,
    UNEXPLAINED 0 (`reports/gate9-data/reserves/block_timing.md`). By blocks S1 costs 1.3 × the off run in total time (monolithic 3.5 ×). Falls back: C9-2's R0 on `rts_gmlc`
    (`storage.inter_period: all`), any fleet that builds `ldes_100h`, any run with free builds. Actions part `blocks` started by this push; not read.
    **Actions timing of amendment 2 (run 51994578700, `reports/gate9-data/reserves/smoke_run51994578700.md`; solve s / total ÷ off):** `rts_gmlc_res` full year (off 4.7 s): as built
    17.3 / 1.50; pooling 11.0 / 1.29; pooling + bounds 11.2 / 1.25; ε alone 193 / 10.0; all three 31.9 / 2.19. `rts_gmlc_x_lcstor_1z_res` expansion (off 210 s): **as built 980 s /
    4.51 — it now finishes**; pooling 530 / 2.49; pooling + bounds 560 / 2.62; ε alone 630 / 2.90; **all three 459 / 2.14**; peak RSS 3.6 → 2.4 GB. Z^net equal in every variant of
    a case. **The expansion case is not vacuous: 58 priced reserve hours, reserve payment 5.8 M$/yr, Z^net 1,677.47 against 1,669.44 M$/yr off (+0.48 %).** Reading: pooling is the
    large gain on both; the tie-break cost helps the expansion solve (560 → 459 s) and hurts the monolithic fixed-fleet solve (11 → 32 s), a penalty the block solve removes. **This
    replaces the recommendation of DECISIONS 161: keep ε = 0.01 as the default** (owner's instruction stands; question closed unless the owner wants otherwise). **C9-5 time budget
    (≤ 2 ×) is still missed on the expansion case (2.14 ×) and on the monolithic fixed fleet (2.19 ×)**: carried to G9-8d/G9-8e and the gate review.
    **Addendum, same session — Actions part `blocks` read (run 51998154082, commit e7b2177, 4 workers; job logs):** every pair "solved as monolithic | blocks, 122 blocks".
    `rts_gmlc_res` S1: solve 31.1 → 3.26 s, total 47.8 → 19.4 s, peak RSS 2,037 → 948 MB; off: 5.29 → 3.98 s, total 22.7 → 20.4 s; Z rel 1.5e-16, 0 of 26,352 prices differ, health 48 / 36 pass.
    `rts_gmlc_x_lcstor_1z_res` FY(12) S1: solve 29.2 → 3.24 s, total 43.3 → 17.0 s, Z^net 1,354,821,599.41 both ways (rel 3.5e-16), 0 of 8,784 energy or reserve prices differ, 90 priced
    reserve hours; off: 4.07 → 3.49 s, rel 5.2e-16. **The G9-8c acceptance (Z and outputs equal within 1e-9 on the `_lcstor_1z` FY) is met on Actions.** By blocks the fixed-fleet S1 run
    takes 0.95 × the off run's total time on `rts_gmlc_res`, so the C9-5 time budget holds for fixed-fleet full-year runs; it is still missed on the expansion solve (2.14 ×).
163. **G9-8d warm start from a stored basis (formulation lead Fable = main session; builder and verifier Opus; scheduled run 2026-12-26/27).** Rule first: formulation §7.3.16 D.2
    (items 1–11), data-schema row `basis.npz` / `run.json` `warm_start`. A run may start its main solve from the basis of an earlier run; the LP is unchanged and every audit
    decides the run as before. Statuses are matched by family label and index ids, never by position; unmatched elements take defaults; nothing else is asked of the two LPs
    (the refinement argument of A.8 / F9-8a-10 is not needed). Case solver options stay (dual simplex); any problem falls back to a cold solve, never an error. `run.json`
    `warm_start` is written only when a warm start was asked for; a run without one is byte-identical to before (T1, T9a, T7b compared).
    **Finding F9-8d-1 (builder): the first draft of the rule gave no gain for reserves on from off** (12 periods: 37,561 → 44,514 iterations, 14.8 → 28.9 s), because with reserves
    on the capacity rows of eligible units are labelled `res_head`, not `gen_max`; the formulation lead's probe figure in the first draft (4,778 iterations) had matched those rows
    by position without saying so. **Amendment in the same item: twin row labels `res_head` ↔ `gen_max`** (own label wins; rows only). With it, local 2 cores, not judged
    (`reports/gate9-data/reserves/warm_timing.md`): `rts_gmlc_x_lcstor_1z_res` 12 periods S1 from off 37,561 → 4,778 iterations, solve 14.8 → 1.3 s; `rts_gmlc_res` full year
    monolithic 185,235 → 36,419 iterations, 55.2 → 6.4 s; by blocks 8.1 → 4.8 s; +1 MW on FY(12) 227,273 → 100 iterations, 38.7 → 2.3 s (by blocks 4.3 → 2.1 s). Z and Z^net equal
    to 4.5e-16, no price differs by more than 1e-6 $/MWh, health equal check by check in every pair.
    Code: `src/capex/warm.py`, `solver.py` (`make_solver(config, warm)`, `Solution.warm`), `run.py`, `multiyear/chain_io.py` (record only), `scripts/g9/blocks.py`, `res_run.py`
    (`basis.npz` always written; `--warm-from`), `scripts/g9/warm_compare.py`, workflow part `warm` (5 jobs: the 1-zone expansion case at its own time structure S1 from off — the
    run that misses the C9-5 2 × budget; `rts_gmlc_res` monolithic and by blocks; +1 MW monolithic and by blocks, a timing pair, not a judged Q20i; −1 MW not wired).
    Verifier `tests/test_g9_8d_warm.py` (189 tests, 150 fast + 39 `ci`, all pass; written from the spec without reading the code; W1–W8, M47, twin-rule mutants, hostile bases, blocks,
    runner CLI; RTS 1-zone at 4 periods: 14,697 → 1,872 iterations). Two code defects found by the verifier and fixed by the main session: default `source_case_id` null; twin rule
    on rows only. **Rulings for the gate review (not blocking):** (1) the run fingerprint is not changed by a warm start; (2) twin labels. Not verified: the judged expansion run
    (about 460 s cold) — Actions part `warm`, started by this push, to be read by a later session; a basis HiGHS itself rejects (never seen); warm starts are used by the runner
    only when `--warm-from` is given — G9-10/G9-11 must pass it for the on-from-off and ±1 MW runs to gain.
    **Addendum, same session — Actions part `warm` read (run 52047650264, commit ac265f4; job logs; table in `warm_timing.md`):** `rts_gmlc_x_lcstor_1z_res` expansion at its own
    time structure, S1 from the off run: **389,404 → 40,953 iterations, solve 506 → 31.7 s, total 527 → 52 s**; the off run takes 234 / 249 s, so the reserve run costs 0.21 × the
    off run when started from it (cold 2.12 ×). `rts_gmlc_res` full year monolithic: solve 35.7 → 5.2 s; by blocks 3.8 → 3.1 s. +1 MW on FY(12): 227,273 → 100 iterations, solve
    40.5 → 2.6 s (by blocks 3.2 → 2.3 s). Z^net equal to 1.5e-16, no price differs (largest 4.4e-11 $/MWh), health equal, no fallback in all five pairs. **Question for the gate
    review (not blocking): does C9-5 (reserve run ≤ 2 × the off run) count the warm-started run?** If yes the budget holds on the expansion case (0.21 × after the off run; off + on
    together 1.21 × the off run); cold it is still 2.12 ×. Recommendation: yes, with the cold ratio printed beside it — every judged reserve run has its off twin anyway.
164. **G9-8e non-solver time (builder and verifier Opus; scheduled run 2026-12-27; no LP change, no spec change).** Profile of the full-year reserve run by blocks: table writing
    (`to_csv`) first, then the run fingerprint (3.4 M input cells formatted one by one), the price-setter's island search per hour, `reserves.data` read 21 times per run, price-setter
    rows built one zone-hour at a time. Changes: `src/capex/cells.py` `write_csv` (each distinct value formatted once by `to_csv` itself, tables from 5,000 rows), the same lookup in
    `audit/fingerprint.py` (same hashes); `audit/pricesetter.py` islands once per distinct link pattern and row text once per distinct combination; reserve audit data kept on the
    solve (`Solved.reserve_data`; `audit/solved.py`, `reserves.py`, `reserve_setter.py`); `model.py` `Block.frame` / `RaggedBlock.view` only; `ts/source.py`.
    **Local, 2 cores, before → after (two runs each; `reports/gate9-data/reserves/nonsolver_timing.md`):** `rts_gmlc_res` full year S1 by blocks: audit 4.2 → 1.45 s, write 6.9 → 2.0 s,
    runner total 20.0 / 19.3 → 11.1 / 10.9 s; `rts_gmlc_x_lcstor_1z_res` 12 periods: audit 1.25 → 0.42 s, write 0.67 → 0.32 s, total 15.0 → 12.6 s (the solve is now 79 % there).
    **Identity:** builder, 60 cases old against new code, every output file byte-identical and every LP hash equal; verifier `tests/test_g9_8e_identity.py` with pins from commit
    `ac265f4` (`tests/golden/g9_8e/pins.json`; 41 cases, 1,498 fast + 422 `ci` tests, all pass): every file as written, canonical `run.json` / `summary.json`, the set of files, Z as an
    exact float, each health row, every LP handed to HiGHS; sensitivity shown (last-bit change, float format, row order, line endings, dropped file; a `%.15g` writer mutant gives 36
    failures). Health values are compared exactly (stricter than the 1e-12 of §8.10a). **Consequence: a later item that changes an output on purpose must retire its case from
    these pins explicitly.** On another machine a differing hash is re-checked against `ac265f4` code run there (DECISIONS 88); the fetch from a shallow clone is untested — watch the
    first CI run. **Proposals not built (they change what is written; owner or formulation lead):** (1) do not write the four dual tables the runner deletes (about 1.45 s of the 2.0 s
    write stage); (2) zero rows dropped or gzip/parquet for the dual tables (136 MB of the full-year output); (3) lower gzip level in the runner. Not compared: full-year nodal cases,
    RTS expansion at its own time structure, `res_run.py` with `--fixed-fleet`, `--delta-mw`, `--warm-from`.
165. **Schedule (owner live, 2026-12-27).** Work sessions run every other hour, every day, at :41 past the odd hours ET (1:41am … 11:41pm; 12 a day; three scheduled tasks by
    weekday group, `41 1-23/2`); the PM scrum runs twice daily at 6:45am and 6:45pm ET. Rules unchanged (DECISIONS 159: up to three items per run; claim before work). Runs can
    last longer than two hours, so runs will overlap: the claim rule of CLAUDE.md decides who works on what.
166. **Close gates first (owner live, 2026-12-27).** Owner: "Make sure the scrum is emphasizing the need to make progress in closing gates. It seems like we continuously get stuck
    going down rabbit holes. We have plenty of compute resources so make it thru the gates and keep pushing." Read as rules for the PM scrum (scheduled-task prompt and
    `.claude/agents/pm.md`): (1) every scrum reports the items left to the gate review and what it carried; (2) an item stays before the review only if a frozen exit criterion
    requires it — runtime tuning beyond a stated budget, extra sensitivities, extra test coverage, refactors and findings that change no verdict are carried to a later gate;
    a defect that makes a criterion's evidence wrong is still fixed; (3) a criterion failing after two attempts goes to the review as a documented failure (as Gate 5b,
    DECISIONS 93); (4) no new items in a gate unless a criterion requires them; (5) long Actions runs start early, items are ordered so nothing waits; (6) non-blocking owner
    questions take the recommended answer and wait for the review. Gate sign-off stays with the owner.
167. **The algorithm (owner live, 2026-12-27: "Make sure we're following Elon Musk's algorithm in this endeavor").** Five steps, strictly in order, for every scrum and work
    session (CLAUDE.md "The algorithm"; scrum prompt; `.claude/agents/pm.md`): (1) question every requirement — each item and criterion traces to a named owner decision and to a
    client question or the backcast; (2) delete what step 1 does not defend (carry list, one line each; if nothing ever comes back, not enough was deleted); (3) simplify and
    optimise only what survived; (4) accelerate cycle time; (5) automate last. Limits: frozen gate criteria and the owner's hard rules (builder ≠ verifier, spec first, linear
    builds, provenance, gate sign-off) are questioned to the owner, not deleted by a session. Work sessions no longer add items to the current gate unless a frozen criterion
    requires it; other findings are carries. **Example of the order broken (for the scrum): G9-8a–G9-8e spent five items making reserve runs faster (steps 3–4) to meet the C9-5
    2 × time budget before asking whether that budget is needed to answer the Gate 9 question (step 1).**
