# DECISIONS (settled — append, don't rewrite)

Entries 1–144: `reports/decisions-archive.md` (numbers unchanged; look one up only when an item cites it).
**From entry 168 on (owner, DECISIONS 168): only the owner's decisions and rulings that need the owner, at most 3 lines each.** Findings, timings and build notes go in the item's report under `reports/`, not here.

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
168. **Restructure (owner live, 2026-12-27: "make all of the changes you recommend").** (1) **PJM sooner:** after Gate 9 the next gates are 13 (PJM one-zone slice) and 14 (scoreboard v0) with the model as it stands; the order of Gates 10, 11, 12, 12a is then set by the backcast errors (replaces DECISIONS 62's "12a before 14"). (2) **Gates close themselves** when every criterion passes: the review session merges to `main` and opens the next gate; the owner sees only failures and at most 3 judgement calls; criteria drafts need no owner approval and have at most 5 criteria. (3) **Parallel items** (`after:` tags), claims stale after 180 min, results export once a day in the scrum, one scrum a day, full test tier in CI only. (4) **Less paper:** this file for owner decisions only; ≤ 40 new tests per item; short log and dashboard rows. Details: CLAUDE.md.
169. **Gate 9 review (PM, scheduled run 2026-12-27; `reports/gate-9-review.md`): pass with one documented failure, owner to rule.** Q21 fails on the alternate year at X(16, 4) (+17.5 %); C9-5 time holds only with the warm start; no blocking reviewer finding.
    Owner questions: (1) accept the Q21 failure and close Gate 9; (2) count the warm-started run for C9-5; (3) `my.ts = per_year` default for new multi-year cases — all recommended yes.
    Taken by the PM pending that answer: defaults off for `reserves.enabled` and `online_proxy`; rulings of DECISIONS 149, 160, 163 confirmed; 101(3) restrictions stay; all trace and reviewer findings carried.
170. **Gate 9 approved (owner live, 2026-12-27: "Yes to all" to the three questions of `reports/gate-9-review.md` §3).** (1) Q21 on the alternate year at X(16, 4) (+17.5 %) is accepted as a documented failure; Gate 9 closes, `gate-9` merges into `main`, Gate 13 opens; the 101(3) restrictions stay; shoulder k = 8, 150 h goes to Gate 14 as a candidate to test.
    (2) The warm-started run counts for the C9-5 time budget, cold ratios printed beside it. (3) `my.ts = per_year` becomes the default for new multi-year cases; existing cases are pinned to `shared` (item G13-0a).
171. **Owner answers close the gate in the same session (owner live, 2026-12-27: "Yes").** When the owner answers a gate review's questions in a session and says yes to closing, that session records the answers, merges the gate branch into `main` and opens the next gate branch without a separate instruction. CLAUDE.md "Gates close themselves" updated.
172. **Gate 13 owner answers (owner live, 2026-12-28: "Follow your recommendation on all questions").** (1) Market Monitor tables are read in the live session: Table 12-1 transcribed (page 672, `cases/raw/pjm_dom_2023/market_monitor_table_12_1.csv`); Section 11 (Tables 11-6, 11-8) was not readable and waits for G13-5.
    (2) PJM Data Miner key: yes, free account, no membership; the owner adds the secret `PJM_DATAMINER_KEY` when he can reach the site; G13-5 waits. (3) C13-4 second attempt: daily gas is scaled month by month to the EIA-923 receipts cost of the in-zone plants instead of N3045VA3 (the band is unchanged; the check is now close to circular and the evidence says so).
173. **Owner questions take the recommended answer (owner live, 2026-12-28: "Yes").** A session acts on its own recommendation for a "Needs owner" question without waiting and lists it as "taken as recommended, owner may overrule". Still waiting for the owner: things only he can do (keys, accounts, settings, blocked pages), purchases, the other hard rules, and gate review questions (CLAUDE.md "Hard rules").
174. **Gate 13 approved (owner live, 2026-12-28: "Yes" = yes to both questions of `reports/gate-13-review.md` §3), "pass with one documented failure".** (1) Gate 13 closes with C13-5 recorded as not judged and moved to Gate 14 (C14-1), which scores on EIA's keyless copy of the prices (7,584 h, no August) until the PJM key exists.
    (2) C13-3: 49 filled load hours instead of 24 accepted as a documented failure; those hours are left out of hourly scoring and the annual-energy check is done in C14-1. `gate-13` merged into `main`, `gate-14` opened (DECISIONS 171).
175. **Gate 14 closed by rule (PM, scheduled run 2026-12-28; `reports/gate-14-review.md`; DECISIONS 168).** C14-1…C14-4 pass in Actions (runs 52342781753, 52344711159; C14-4 on its second attempt), no blocking finding open, CI green on `c40968c`; `gate-14` merged into `main`, `gate-10` opened.
    PM rulings on both reviewers' recommendation, owner may overrule: next gate is 10 (the scrum may reorder before its criteria are frozen); hydro derate of run (c) kept as frozen; gas price level settled in Gate 10's first item.
176. **Gate 10 criteria frozen (formulation lead with the data lead, PM check; scheduled run 2026-12-28; `docs/gates/gate-10.md`; DECISIONS 168).** Ruling for the owner to confirm, taken as recommended (DECISIONS 173): Gate 10 builds no model feature. The rest of PJM becomes a second zone at the actual hourly Western Hub price behind one link whose limit is a cited PJM transfer limit, never fitted; every run at two gas levels (the case keeps the receipts series, DECISIONS 172 (3)).
    Carried to Gate 20: `tx.losses`, `tx.hurdle`, `tx.interfaces`, `tx.expansion`. Judged: fleet output against EIA-923 given market prices (C10-3); prices of boundary runs are never an accuracy claim.
177. **Gate 10 review (PM, scheduled run 2026-12-28; `reports/gate-10-review.md`): two documented failures, owner to rule.** C10-1, C10-3 pass; C10-4 fails (link at its cited limit in 50–59 % of hours) and one check of C10-2 fails (remainder-day weight, 11 rows ≤ 0.14 pp); no defect, no blocking reviewer finding.
    Owner questions, all recommended yes: (1) accept C10-4 and close Gate 10; (2) accept the C10-2 check; (3) next gate 15 before 11 and 12a. Taken by the PM pending that answer: gas series stays `R` with `V` beside; the priced boundary is kept default off; all findings carried.
