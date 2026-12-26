# Gate 9 — Operating reserves + shortage pricing (ORDC) + Gate 8 carry: exit criteria

Status: **DRAFT, awaiting owner approval (§12).** Once approved the criteria are frozen (docs/gates/README.md). Drafted in G9-0
(formulation lead, Opus, 2026-12-25, owner live). Branch `gate-9` (from `gate-8`, DECISIONS 145). Spec base: F-0.9 + amendments 1–2;
the Gate 9 block lands as **F-0.10** (G9-3). Inputs: PLAN gate row 9; formulation §7.3 (sketch), §4 (class slot `RESERVE_ORDC`);
data-schema §4 (sketch tables; their "gate 7" labels are old numbers); `cases/raw/rts_gmlc/`; Gate 8 carries (DECISIONS 145,
`reports/gate-8-review.md`, `reports/drafts/g8-q20-diagnosis.md`). Tags: **[P]** proposed tolerance, owner confirms; **[D]** derived here
(toy values also reproduced with a scratch LP, not committed); **[A]** assumed; **[R]** recalled from public PJM/ERCOT rules, not
sourced: verify before any PJM gate. RTS-GMLC values quoted here were read from the named files. Everything stays an LP: no integer
or binary variable (DECISIONS 77).
**Amendments after approval (the approved text is kept; superseded words are struck through and marked):** amendment 1 — storage rule of the reference runs (owner, DECISIONS 156; §6);
**amendment 2 — spin only in every judged run, pooling, tie-break cost, ramp bounds, priced-hour threshold (owner, 2026-12-25, DECISIONS 157; text written in G9-8a, 2026-12-26,
DECISIONS 160; formulation F-0.10 amendment 2, §7.3.16): block "Amendment 2" at the end of §6.**

Why this gate exists: with energy only, a scarcity hour is priced either at a unit's MC or at VOLL (10,000 \$/MWh), and at a capacity
kink anywhere between. The peaker then lives on about 13 VOLL hours a year (g8-q20-diagnosis §3), and scarcity revenue and storage
value per MW may not be reported (DECISIONS 101(3)). Real markets hold reserves and price their shortage. Gate 9 adds the smallest
linear version of that: reserve awards sharing headroom with energy, and a stepped demand curve for reserves.

## 1. Scope
In: (A) feature block `reserves.*`: products, headroom, ramp and storage-energy limits, stepped ORDC (§2, §3); (B) sub-switch
`reserves.online_proxy`, built only after (A) passes its toys (§2.4); (C) toys (§4); (D) RTS-GMLC data and runs (§5, §6); (E) Gate 8
carries (§7).
Out, on purpose:
- **Commitment-dependent reserve capability** (offline units, start times, Pmin, non-spin vs spin) → Gate 11. An LP without commitment
  lets an idle unit offer "spinning" reserve; §2.4 is the only mitigation here.
- **Downward products** (`Reg_Down`, `Flex_Down`): without Pmin, down headroom is $q\le g$ and is nearly free. Their combined requirement is
  at most 363 MW and at most 11 % of load in any hour (computed from the hourly files). They would add columns and no information → Gate 11.
- **PJM products, requirements and ORDC parameters** → PJM gates (13–16). **Nodal/zonal deliverability** of reserves, reserve
  sharing between areas, interface-constrained sub-zones → Gate 10 or later.
- Regulation mileage/performance, deployment energy and its cost, reserve offers above zero, forced-outage-driven dynamic
  requirements, demand-side reserves, down-rating of reserve in ELCC (Gate 16).
- Reserves from linked long-duration storage (`storage.inter_period`): eligible **and** linked = `DataError` (F9-0-5).

**Product set (owner q2).** Products are data, not code. The block takes any list; the RTS-GMLC test uses two sets:
| Set | Products (source `SourceData/reserves.csv`, hourly DAY_AHEAD files) | Why |
|---|---|---|
| **S1** (first, judged) | `spin_up`: 600 s, one requirement per area (R1, R2, R3) | PJM counterpart: synchronized reserve. Smallest case that exercises area requirements, headroom, ORDC |
| **S3** (second, ~~judged~~ **not judged: tested option only, amendment 2**) | S1 + `reg_up` (300 s, system-wide) + `flex_up` (1200 s, system-wide) | regulation is where batteries earn first; `flex_up` tests a slower, lower-value product as a stand-in for PJM's 30-minute reserve (**not** the same product) |

PJM later needs *nested* products (synchronized counts toward primary, primary toward 30-minute [R]). RTS-GMLC products are not
documented as nested, so RTS uses no nesting and nesting is proven by toy T9c only.

**Order (simplest first, DECISIONS 26):** carries that touch reporting → F-0.10 → tests → core build → toys → RTS data → S1 runs → ~~S3
runs~~ [dropped, amendment 2] → `online_proxy` → trace → review. ~~No S3 run starts before S1 health passes;~~ no `online_proxy` code before the core toys pass.

## 2. (A) Feature block `reserves.*` (F-0.10 §7.3; contract A1–A10)
### 2.1 Switches
`reserves.enabled` ∈ {`off` (default), `on`}; sub-switch `reserves.online_proxy` ∈ {`off` (default), `on`}, a `DataError` unless enabled.
Needs case `formulation_version: F-0.10`. Off: the tables are not read or hashed and the LP is byte-identical to Gate 8 (A10).
**No `reserves.ordc` switch** (change to the §7.3 sketch): a hard requirement can make the LP infeasible, and "hard" is the same as one step
with a high penalty. The curve is data and always present.

### 2.2 Sets, parameters, variables
| Symbol | Meaning | Unit |
|---|---|---|
| $k\in\mathcal K$; $a\in\mathcal A_k$; $s=1..S$ | product; requirement area (a set of zones); ORDC step, shallow to deep | – |
| $\mathcal E_{k}$ | eligible resources (data) | – |
| $N_{k'k}\in\{0,1\}$ | award of $k'$ counts toward requirement $k$ ($N_{kk}=1$, transitive) | – |
| $\tau_k$, $\sigma_k$ | response time; sustain duration | min, h |
| $rr_r$ | ramp rate per MW of capacity | 1/min |
| $\bar R_{k,a,p,t}=\sum_s\Delta_{k,a,s,p,t}$ | top of the demand curve = requirement + extension; each = load fraction × zonal load + MW series | MW |
| $P_{k,s}$ | penalty, strictly increasing with depth | \$/MWh (real 2024\$) |
| $q_{r,k,p,t}\ge0$ | reserve award | MW |
| $\delta_{k,a,s,p,t}\ge0$ | shortfall on step $s$; $\delta_s\le\Delta_s$ for $s<S$, **no upper bound on the deepest step** | MW |

Hourly weight as every hourly quantity: $w_p$ ($\omega_yw_{p}$ under `my.mode = multi`). Reserve products carry no energy: nothing enters `bal`.

### 2.3 Rows, objective, duals
| Row | Form | Dual → economic meaning (raw dual $/(\omega_yw_p)$) |
|---|---|---|
| `res_req[k,a,p,t]` | $\sum_{k'}N_{k'k}\sum_{r\in a\cap\mathcal E_{k'}}q_{r,k'}+\sum_s\delta_{k,a,s}\ge\bar R_{k,a}$ | $\lambda_{k,a}\ge0$: marginal value of product $k$. **Clearing price** of an award: $\lambda^{eff}_{k'}=\sum_kN_{k'k}\lambda_k$ \$/MW-h |
| `res_head[r,p,t]` (thermal, VRE) | $g_r+\sum_kq_{r,k}\le A_rK_r$; **replaces** `gen_max` for eligible $r$ | $\mu_r$: capacity rent, energy **or** reserve |
| `res_ramp[r,k,p,t]` | cumulative: $\sum_{k':\tau_{k'}\le\tau_k}q_{r,k'}\le rr_r\tau_kK_r$; row omitted when $rr_r\tau_k\ge1$ | $\rho_{r,k}$: value of faster ramping |
| `res_st_head[r,p,t]` (storage) | $d_r-c_r+\sum_kq_{r,k}\le P_r$; `st_pwr` is kept | $\mu^h_r$: storage power rent from reserve |
| `res_st_soc[r,p,t]` (storage) | $\sum_k\sigma_kq_{r,k}/\eta^d_r\le e_{r,p,t}$ (end-of-hour SOC) | $\psi_r$: value of stored energy held for reserve |

Objective term (own decomposition line `reserve_shortage`): $\sum\omega_yw_p\sum_{k,a,s}P_{k,s}\delta_{k,a,s,p,t}$.
Stationarity the audit must use:
thermal/VRE $\pi=MC_r+\mu_r$ and $\lambda^{eff}_k=\mu_r+\sum_{j:\tau_j\ge\tau_k}\rho_{r,j}$ for $q_{r,k}>0$;
storage $\pi=VOM+v/\eta^d+\mu^{pwr}+\mu^h$ (discharging), $\pi=\eta^cv-\mu^{pwr}+\mu^h$ (charging), $\lambda^{eff}_k=\mu^h+(\sigma_k/\eta^d)\psi$; $\psi$ also enters the water-value recursion.
Zero profit of a build now reads: annualised cost = $\sum\omega w(A\mu+\sum_krr\,\tau_k\rho_k)$ (storage: $\mu^{pwr}+\mu^h$ and the energy rent).
Rents and certificates C1–C9 must include both terms.

**Spec items F-0.10 must fix (found in this draft):**
- **F9-0-1 unbounded deepest step [D].** The sketch bounds every step. Then in an unserved-energy hour, with all steps full, the reserve price
  can be anything from $P_S$ to VOLL − MC: a scratch solve of T9b returned 9,950 instead of 850. With no bound on the deepest
  step, $\delta_S$ is interior and $\lambda=P_S$ exactly. The LP optimum is unchanged ($q\ge0$ already limits $\delta$). Owner q4.
- **F9-0-2 response time ≠ sustain duration [D].** The sketch uses $\tau_k$ in the SOC row, so a 10-minute product would need 10 minutes of
  energy. Use a separate $\sigma_k$; RTS-GMLC gives only the response time ("Timeframe (sec)"). [A] $\sigma_k=1$ h for all products (one model
  time step, conservative). ⚠ Too low overstates short-duration storage value.
- **F9-0-3 cumulative ramp [D].** One ramp limit per product lets the same MW/min serve regulation and spin at once. The cumulative form is
  exact for simultaneous deployment and stays linear (toy T9g).
- **F9-0-4 requirement data [D].** `DAY_AHEAD_regional_Spin_Up_R{1,2,3}.csv` equals 3.000 % of area load in every hour (checked, all 8784), so
  spin is stored as a load fraction and follows load scaling, `load_by_year` and `ts` rescaling. `reg_up`, `flex_up` stay MW series sampled
  through `block_map` without rescaling. `reserves.csv` also has single MW values (e.g. Reg_Up 72) that differ from the hourly means (62.6); the hourly
  files are used because `timeseries_pointers.csv` points to them.
- **F9-0-5 linked storage.** The SOC row needs the chronological minimum SOC for linked resources. Not built this gate: `DataError`.
- **F9-0-6 step order.** The LP fills cheap steps first whatever the order, so a non-increasing curve would be silently re-sorted: `DataError`.
- **F9-0-7 VOLL ordering.** Reserves must be given up before load is shed: require $\max_{k'}\sum_kN_{k'k}P_{k,S}<\text{VOLL}-\max MC$. A violation is an
  **error** when reserves are on (data-schema rule 9 is only a warning on a single penalty today).

### 2.4 (B) Sub-switch `reserves.online_proxy`
Row `res_online[r,p,t]`, eligible thermal with Pmin fraction $m_r>0$: $\sum_{k}q_{r,k}\le(1/m_r-1)\,g_r$, dual $\nu_r$ (cost of being online to
hold reserve). It is the exact projection of continuous commitment $n$ ($P^{min}n\le g$, $g+q\le\bar Pn$, $n\le K/\bar P$) without start and
no-load cost, so it needs no commitment variable (relaxation idea: Palmintier & Webster 2014). $m_r$ is observed for RTS
(`x_pmin_mw`; gas CT 0.40, gas CC 0.479, coal ≈ 0.40). An idle CT then supplies no spin unless it generates.
⚠ It still allows fractional units, so reserve prices stay low against a real UC. Gate 11 replaces it (`uc.enabled` on with it = `DataError`).
Reason to include it: without it, reserves on the RTS fixed fleet are probably costless in almost every hour (thermal 10-minute capability 652 /
727 / 774 MW per area against at most 85.5 MW of spin per area; capability computed from `gen.csv`). Owner q6.

### 2.5 Interactions
- **Unserved energy.** $P_S\ll$ VOLL: reserves run out first, then load is shed; at that point $\pi=$ VOLL and $\lambda=P_S$. A unit is never paid twice for one MW.
- **`ra.prm`.** The PRM row does not change (reserves do not reduce UCAP). Reserve scarcity rent lowers the capacity price: κ is the cost **net of**
  energy **and** reserve rent (toy T9h). ⚠ PRM plus an ORDC with VOLL hours is how PJM works, but the split between κ and energy rent depends on the
  assumed curve; report both together.
- **Rep periods, years.** Requirement data are per $(y,p,t)$; `ts` features do not change. Shortage hours are few, so they come from forced
  and shoulder periods. ⚠ Main accuracy risk of this gate; judged by Q21.

### 2.6 Price-setter
- `MARGINAL_UNIT`, `TIE_AT_BOUND`, `CAPACITY_RENT`, `STORAGE_*` must read "at cap" from `res_head` / `res_st_head`: a unit with $g<AK$ that holds
  reserve up to its cap is **not** a marginal unit at its MC.
- New hourly class **`RESERVE_ORDC`** (before `CAPACITY_RENT`, §4 slot): an island resource with $g>tol$, $q_k>tol$, headroom binding and ramp slack; check
  $\lvert\pi-(MC_r+\lambda^{eff}_k)\rvert\le tol_\pi$; storage uses $VOM+v/\eta^d$ for MC. Under the proxy, $\pi=MC_r+\lambda^{eff}_k-\nu_r/m_r$.
  Sub-tags: `SHORTAGE` (the $\lambda$'s are set by ORDC steps; step ids listed) and `OPP_COST` (set by another provider).
- **Not enough:** stationarity holds for every basic variable, so a class that only restates it explains nothing. `RESERVE_ORDC` therefore needs the reserve
  price itself to be explained by the new report `reserve_price_setter.csv`, one row per $(k,a,y,p,t)$: `ZERO` (surplus), `ORDC_STEP` $s$
  (interior $\delta_s$, $\lambda=P_s$), `OPP_COST` (provider $r$ with energy price $\pi$ set elsewhere, $\lambda=\pi-MC_r$), `STORAGE_ENERGY` ($\psi$),
  `ONLINE` ($\nu$), `KINK` (interval reported). A circular pair (energy explained by reserve and that reserve by the same unit's energy) is `UNEXPLAINED`.
- **UNEXPLAINED = 0 in both reports** on every run.

### 2.7 Health checks, outputs, mutations
Checks (recomputed from case data and unscaled primal, A7): `reserves.balance` (requirement met by awards + shortfall), `reserves.headroom`,
`reserves.ramp`, `reserves.storage_soc`, `reserves.eligibility`, `reserves.ordc_order` (a deeper step is used only when shallower ones are full;
$\delta_s$ interior ⇒ $\lambda=P_s$), `reserves.duals` (§2.3 stationarity), `reserves.money` (reserve payments $\sum\lambda_k\sum N q$ = reserve revenue
summed over resources; and total revenue identity), `reserves.voll_order`. Zero profit, strong duality ($\bar R\lambda$ and $\Delta$ terms) and C1–C9 cover the new rows.
Outputs: `reserve_prices` ($\lambda$, $\lambda^{eff}$, requirement, shortfall), `reserve_awards` (by resource), `reserve_shortage.csv` (MWh, hours and cost by
product, area, step), `reserve_price_setter.csv`; `rents` gains `reserve_rev`, `energy_rev`. Empty or absent when off.
Mutation hooks (next free number M36): **M36** award missing from `res_head`; **M37** deepest step bounded; **M38** shortage cost not multiplied by $w_p$;
**M39** nesting matrix transposed; **M40** per-product ramp instead of cumulative; **M41** $\eta^d$ missing in the SOC row; **M42** load-fraction
requirement not following rescaled load. Each must fail a named check or toy.

## 3. ORDC form
Stepped (piecewise-linear cost), per product and area. Convex because penalties rise with depth, so no integers are needed. Co-optimised scarcity
pricing: Hogan (2013); stepped penalty factors as in PJM [R].
| Curve | Steps | Use |
|---|---|---|
| **O2** (default for tests) | spin: 300 \$/MWh on an extension of 10 % above the requirement, 850 \$/MWh on the requirement [A, shape and levels from PJM's two-step curve as recalled, R]; reg_up 900 and flex_up 250, one step [A: order by quality, distinct to avoid ties] | every judged run |
| **O8** (sensitivity, spin only) | 8 steps of width 0.25 × requirement over 0–2 × requirement; penalty = VOLL × P(loss > remaining reserve) with a normal error of σ = requirement [A]: 304, 521, 846, 1303, 1908, 2660, 3538, 4503 \$/MWh, shallow to deep [D] | `_lcstor`, `_lcstor_1z`, `_x` alternate year; shows how step height drives the F7-R-2 result |

⚠ A stepped curve narrows the non-unique price at a capacity kink; it does not remove it. The LP still sizes the fleet onto a kink, and the price there can lie anywhere
between two steps (or between the last step and VOLL). Taller steps = wider range. This is why O8 is run.

## 4. (C) Known-answer toys
Verifier's own closed forms. One zone, VOLL 10,000, FOM 0, η = 1 unless stated, $H=8760$, penalties in \$/MWh. A: MC 20, 100 MW; B: MC 50, 100 MW.
| Id | Setup | Must reproduce [D] | Tol |
|---|---|---|---|
| **T9a** opportunity cost | load 90, requirement 20, one step 1000; only A eligible | $g_A=80$, $q_A=20$, $g_B=10$; $\pi=50$, $\lambda=50-20=30$; $Z=18{,}396{,}000$ (reserves off: 15,768,000, $\pi=20$) | $Z$ rel $10^{-9}$, prices abs $10^{-6}$ |
| **T9b** ORDC steps | A, B eligible; $\bar R=30$: 10 MW @300, 20 MW @850; loads 150/175/190/205, 18 h each | $\pi=50/350/900/10{,}000$; $\lambda=0/300/850/850$; shortfall 0/5/20/30 MW; unserved 5 MW in the last block only; $Z=233{,}782{,}500$; class `RESERVE_ORDC/SHORTAGE` in blocks 2, 3, `VOLL` in 4 | as T9a |
| **T9c** nesting | B only; sync 10 MW @850, primary 15 MW @850, sync counts toward primary; loads 80/88/95, 24 h each | $\pi=50/900/1750$; primary price 0/850/850; sync price 0/850/1700; $Z=83{,}074{,}000$ | as T9a |
| **T9d** storage | T9a with requirement 30, plus existing storage 15 MW / 15 MWh, $\eta^c=\eta^d=0.9$, σ = 1 h | $q_{st}=0.9\cdot15=13.5$ (energy-limited), $q_A=16.5$, $g_B=6.5$; $\pi=50$, $\lambda=30$; $Z=17{,}476{,}200$ (no storage 21,024,000); value of 1 MWh = 27 × 8760 = 236,520 \$/yr | as T9a |
| **T9e** expansion | one candidate peaker, $a=60{,}000$ \$/MW-yr, MC 50; load 110 for 5 h, 100 for 40 h, 80 for 8715 h; requirement 20 MW @1000 | **off:** $K=100$, 5 VOLL hours, 50 MWh unserved, $\pi_{100}=306.25$, $Z=41{,}585{,}000$. **on:** $K=110$, **0** VOLL hours; $\pi_{100}=1050$, $\pi_{110}=4050$; peaker recovers 40,000 in the 40 shortage hours + 20,000 in the 5 peak hours; $Z=42{,}187{,}500$ | $Z$, $K$ rel $10^{-9}$; prices abs $10^{-4}$ |
| **T9f** online proxy | A not eligible; B 50 MW, $m=0.4$, eligible; load 80, requirement 15 | off: $g_B=0$, $\lambda=0$, 1,600 \$/h. on: $g_B=10$, $q_B=15$, $\pi=20$, $\lambda=(50-20)\cdot m/(1-m)=20$, 1,900 \$/h | as T9a |
| **T9g** cumulative ramp | one unit 100 MW, MC 20, $rr=0.01$/min; load 50; reg 4 MW (5 min), spin 8 MW (10 min), both @500, no nesting | 2 MW short; both reserve prices 500; $\pi=20$; $Z=17{,}520{,}000$ (per-product ramp would give 0 short, 8,760,000) | as T9a |
| **T9h** with `ra.prm` | T9e with 115 MW UCAP required, ELCC 1 | $K=115$; κ = 60,000 off, **15,000** on (40 h × 1000 + 5 h × 1000 of reserve rent); $Z$ = 41,987,500 / 42,262,500 | rel $10^{-9}$ |
| **T9i** multi-year | T9b as 2 identical years, $\rho=0$, $\Delta=1$ | $Z=467{,}565{,}000$; prices of T9b in each year | as T9a |
| **T9j** inert, identity | (a) switch off on the Gate 8 golden set; (b) on with zero requirement | (a) LP and canonical outputs byte-identical (A10); (b) $Z$ rel $10^{-9}$, prices within $tol_\pi$ | exact / as stated |

## 5. (D) RTS-GMLC reserve data (data lead)
Source: `cases/raw/rts_gmlc/RTS_Data/SourceData/reserves.csv`, `gen.csv`, `timeseries_data_files/Reserves/DAY_AHEAD_*.csv` (registry row `rts_gmlc`; internal use only, DECISIONS 34).
Read from the hourly files (MW, min / mean / max): spin R1 25.8 / 41.6 / 85.5, R2 24.2 / 41.6 / 85.5, R3 27.8 / 45.4 / 85.5; reg_up 29 / 62.6 / 119; flex_up 3 / 64.9 / 144.
All upward products together: 119.5 / 256.1 / 482.8 MW, 6.1 % of load on average.
| Input | Value | Tag |
|---|---|---|
| Eligible units | source list: gas CT, gas CC, oil CT, oil ST, coal, solar PV, wind, CSP. Hydro, nuclear, rooftop PV and storage are **not** in it | observed |
| VRE (PV, wind, CSP) | set **not** eligible: they have headroom only when curtailed, when thermal headroom is ample; removes 30 of 102 units' columns. One sensitivity run with the source list | [A], deviation |
| Existing pumped storage | not eligible (as source) | observed |
| Candidate batteries | eligible for all products, $rr=1$/min | [A], needed for client question Q1 |
| Candidate CT, CC | ramp and Pmin fraction of the existing units of that tech (`gen.csv`: CT 0.067/min, CC 0.0117/min) | derived |
| Sustain duration σ, ORDC levels, step widths | §2.3, §3 | [A] |
| X-family and multi-year requirement | spin 3 % of the **case** load by zone; reg_up, flex_up at source MW | derived / [A] |

Tables: `reserve_products.csv`, `reserve_requirements.csv`, `ordc_curve.csv`, new `reserve_eligibility.csv` (`tech` or `resource_id` × product, `ramp_frac_min`), with full
provenance columns. New case variants `*_res` share all other tables by relative path; no existing case changes.

**What reference exists (stated plainly).** The vendored PLEXOS day-ahead results (336 h, 2020-07-05..18) hold generation, commitment, flow, price and cost only:
**no reserve awards, no reserve prices, no shortfalls**. A check for this draft on `noTX` found that the committed eligible fleet (thermal plus unused PV/wind) has
less 10-minute headroom than the spin requirement in 38 of 336 h system-wide (worst −215 MW). So these files do not show that the requirement was held as we read it
(other providers, shortfalls or other settings are possible). The highest `noTX` price is 111.6 \$/MWh, with no sign of shortage pricing. Hence **no
reserve result is judged against PLEXOS**; correctness rests on toys, health checks and our own full-chronology runs.

## 6. RTS-GMLC runs and criteria
Default settings: O2, `online_proxy` off, X-family at (N, k) = (16, 4), presolve on. Every run: §2.7 checks, C1–C9 (expansion), L1, UNEXPLAINED = 0 (energy and reserve).

**C9-1 fixed fleet, 336-h window** (`rts_gmlc_px`, `_px_cp`): off, S1, ~~S3, S3 + proxy~~ **S1 + proxy [amendment 2]**.
1. ~~$Z_{off}\le Z_{S1}\le Z_{S3}\le Z_{S3+proxy}$~~ **$Z_{off}\le Z^{net}_{S1}\le Z^{net}_{S1+proxy}$ [amendment 2; $Z^{net}$ = cost without the tie-break term]** within rel $10^{-7}$ (each step only adds rows or cost); a violation is a bug.
2. Gate 4 cost gap C1 no larger than its stored value (7.10 % on R4-Z); tech-share gaps G1 no worse than stored + 0.5 pp [P].
3. Unserved energy 0. Reported: PLEXOS price comparison (label `expected gap: UC`), hours with $\lambda>0$, awards by tech, sensitivity with VRE eligible.

**C9-2 fixed fleet, full year** (`rts_gmlc`: rep-period C(n\*) vs full chronology R0, both with reserves).
4. The Gate 5 Q-metrics (benchmarks §6 G5) keep their thresholds with S1 ~~and S3~~ [amendment 2: S1 only; the S3 result of DECISIONS 155 stays on record].
5. Reported: weighted price duration curve on vs off, against the Gate 5/6 reference PDC: W1 distance, mean, top 1 % and top 5 %, hours by price-setter class.
   If reserves never bind ($\lambda>0$ in < 0.1 % of hours) the run is recorded as **vacuous**: a plumbing check, not evidence of value.

**C9-3 expansion** (`rts_gmlc_x`, `_lcstor`, `_lcstor_1z`, `_x` alternate year; X(16), X0, FY(16); S1 judged on all four, ~~S3 on `_x` and `_lcstor_1z`~~ [dropped, amendment 2]).
6. Q2 ≤ 2 %, Q3, Q16 ≤ 1 %, Q17r, Q18 and (`_lcstor`) Q19 by tech, with Gate 6–8 thresholds and an X0 that also has reserves on.
7. **Q21 (new)** reserve metric: annual reserve payment $\sum w\lambda\bar R$ in FY(16) vs X0 within 15 % [P], or within 0.1 % of $Z_{X0}$ if larger [P]; shortfall MWh by step reported.
8. **Non-vacuity:** at least one ORDC step is used and $\lambda>0$ in ≥ 10 h/yr in X0 [P] on `_x` and `_lcstor`. If not, the case cannot support the §7 F7-R-2 decision.
9. $Z_{on}\ge Z_{off}$ (hard). Expected and explained line by line if not seen: fewer VOLL hours, less unserved energy, more new firm MW, by at most about the peak requirement.
10. Reported: off vs on for new MW by tech, VOLL hours, unserved energy, peaker rent split (energy at MC, reserve shortage, VOLL), battery revenue split (arbitrage, reserve).
    Sensitivity: penalties × 0.5 and × 2 on `_lcstor_1z` [A].

**C9-4 multi-year** (`rts_gmlc_x_my`, `_my_prm`; S1).
11. All Gate 7/8 per-year checks and PV zero profit including reserve rent; reported: κ on vs off per year, builds by vintage. κ rising with reserves on is explained or is a finding.
    `my.foresight = myopic` on `_my_prm` once: chain and regret checks g1–g3 pass.

**C9-5 performance.** Per case: rows, cols, nnz, time, memory for off / S1 / ~~S3~~ / proxy [amendment 2]. Size estimate for `rts_gmlc_x` at (16, 4) (198,102 rows, 198,764 cols off; 72 existing eligible units ×
1,152 h) [D]: S1 about +83,000 cols, S3 about +249,000 cols (2.25 ×). Budget [P]: S1 ≤ 1.6 × size and ≤ 2 × time; ~~S3 ≤ 2.5 × size and ≤ 4 × time~~ [dropped, amendment 2] (> 2 × needs the ledger reason, README); memory ≤ 5.0 GiB.
Reference X0 runs on Actions, one 340-min job; on time-out the 1-zone case is judged.
**Amendment (owner, 2026-12-25, DECISIONS 156):** X-family X0 and FY use `storage.inter_period = flagged` (batteries cyclic per block, co-optimised for energy and reserves; only long-duration storage linked), reserves on and off.

**Amendment 2 (owner, 2026-12-25, DECISIONS 157: "Always pool identical units within a location. Add a tiny reserve cost. Only model a single spin reserve product. Do ramp limits as
bounds."; written by the formulation lead in G9-8a, 2026-12-26, DECISIONS 160; formulation F-0.10 amendment 2, §7.3.16).** It replaces the struck words above and changes no
tolerance. Reason: the reserve solve missed the time and memory budgets and one case did not finish (DECISIONS 153, 155).
- **(a) Spin only.** Every judged Gate 9 run uses **S1** (`reserves.products: [spin_up]`). No S3 run is required by any criterion: C9-1 runs off, S1 and S1 + proxy; C9-2 item 4 is judged
  with S1; C9-3 judges S1 on the four cases; C9-5 has no S3 budget; the tech-share check (C9-1 item 2) covers S1 and S1 + proxy. The multi-product code, nesting and the toys T9c and
  T9g stay as tested options (fast tier); the `reg_up` and `flex_up` data stay in the reserve tables. The S3 results already recorded (DECISIONS 155) are kept as plumbing evidence.
- **(b) Settings of every judged reserve run.** `pool.identical: on` (default of an F-0.10 case), `reserves.tiebreak_eps` at its default 0.01 \$/MW per h (graded),
  `reserves.ramp_form: bound`. Pooling and the ramp form do not change the optimum; the tie-break cost changes it by the stated $\varepsilon$ only (formulation §7.3.16 B.3).
  A reserves-off reference may be the base case (declared below F-0.10, not pooled) or the `_res` case with `reserves.enabled: 'off'` (pooled): both have the same $Z$.
- **(c) Costs.** Every cost that a criterion compares or reports ($Z_{off}\le Z_{on}$ in items 1 and 9, C1, Q2, Q16, Q16tot, Q20i) is $Z^{net}$ = objective total minus the component
  `reserve_tiebreak`. With it $Z_{off}\le Z^{net}_{on}$ holds exactly; the run reports the bound $B^{tb}$ on how far the tie-break cost can have moved $Z^{net}$.
- **(d) Priced hour.** With the tie-break cost a non-scarce hour has $\lambda\approx\varepsilon$ (0.010–0.015), not 0. Wherever §6 and §7 say "$\lambda>0$" (item 3 "hours with $\lambda>0$", item 5
  "vacuous", item 8 "non-vacuity ≥ 10 h/yr", the lifting rule of §7), read **$\lambda>\theta_\lambda=tol_\pi+1.5\,\varepsilon_0=0.025$ \$/MW per h**. Hours of reserve class `TIEBREAK` are never
  evidence of reserve value. **Q21** sums $\lambda\bar R$ over priced hours only (benchmarks §6.1). Levels unchanged: ≥ 10 h/yr, < 0.1 % of hours, 15 %.
- **(e) C9-5 budgets that remain.** S1 against off, per case: **size ≤ 1.6 ×** (rows, cols, nnz), **time ≤ 2 ×**, **peak memory ≤ 5.0 GiB**; S1 + proxy is reported with the same three
  numbers and no separate budget. Reference X0 runs on Actions in one 340-min job; on time-out the 1-zone case is judged. **Baseline (formulation lead's reading, owner to confirm at the
  review):** "off" is the same case file with `reserves.enabled: 'off'`, so both runs are pooled (like with like; this is the stricter ratio); the ratio against the stored unpooled
  Gate 8 run is printed beside it. The performance and complexity ledgers get one row per measure — `pool.identical` on/off, `reserves.tiebreak_eps` 0.01/0, `reserves.ramp_form`
  bound/row — on `rts_gmlc_res` and `rts_gmlc_x_lcstor_1z_res` (Δ rows, cols, nnz, time, memory; $Z$ or $Z^{net}$ equal).
- **(f) Not changed:** O2/O8, the proxy plan, C9-4, Q20i, the storage rule of amendment 1, every tolerance and every "[P]" level.

## 7. (E) Carries from Gate 8
| Item | Source | Gate 9 criterion |
|---|---|---|
| **F7-R-2** Q20 scarcity rent | DECISIONS 127(2), 145(6); g8-q20-diagnosis §4 | see below |
| **101(3) restrictions** | DECISIONS 101(3) | lifted only by the rule below; until then scarcity revenue and storage value/MW are shown as ranges or not at all |
| **M8-7** price ranges | review §4 | every run reports, for hours with a non-unique price, `price_lo`/`price_hi` and the annual mean price at low, solver and high ends (energy and reserve); in the summary next to every mean price. On the GenX plain example the range must contain both 31.40 and 34.21 |
| **Decision 10** | 145(10) | output, dashboard and docs say "unrecovered cost of new builds", always with the non-unique share; numbers unchanged |
| **Decision 11** | 145(11) | under `my.ts = shared` with a per-year load table, `ts_fit` per year (warn only); on `rts_gmlc_x_my_shift` it must show the 2040 peak miss (5.1 %, 11,576 vs 12,202 MW). Client-study rule on full-chronology adequacy written in docs |
| **Decision 13** | 145(13) | new case `rts_gmlc_x_my_shift2` [A]: net-load peak hour moves to another season **within reported years** (checked on data before any solve); `shared` vs `per_year` vs X0^my at the Gate 8 thresholds, reserves off. Default of `my.ts` reopened only if `per_year` passes a Q that `shared` fails |
| **Decision 14** | 145(14) | gate workflow writes price-setter share by technology, per zone and model year; shares sum to 100 % |
| **Trace B-2** | gate-8-spec-trace | `per_year` period selection recomputed independently from each year's data (min-renewable, fuel, margin and event periods and the clustering); the three surviving wrong-transform mutants must fail |
| Decision 12 label | 145(12) | PRM cases labelled "mixed-vintage ELCC/IRM" (text; with decision 10) |

**F7-R-2 re-judge (metric change, approved before any Gate 9 result; owner q9).** Gate 8 showed that on `_lcstor` the fixed-fleet peaker rent is a **range**, not a number: 102,041 to 141,638 \$/MW-yr,
with the cost 129,762 inside. The pointwise Q20 judged which end the solver returned. New **Q20i**: remove and add 1 MW of the peaker in FY(16) (two short re-solves); $R^-$ and $R^+$ are the change in operating cost per MW
(reserve shortage cost included). (a) *Distance* from $C^{fix}$ to $[R^+,R^-]$ ≤ 0.15 $C^{fix}$ [P, unchanged level]. (b) *Width* $(R^--R^+)/C^{fix}\le0.30$ [P]. Part (b) is needed because a wider range passes (a) more
easily; the Gate 8 `_lcstor` width is 0.305, so it would pass (a) and just fail (b). The pointwise Q20 and the gap in MW stay reported.
Runs: `_lcstor`, `_lcstor_1z`, `_x` alternate year × {off, S1 with O2, S1 with O8}. On `_x` alternate year (a real miss, +20.1 %) also `ts.shoulder` k ∈ {6, 8} and hours ∈ {150, 200} at N = 16 and 20 (existing switches).
- **Answer required:** is the range narrower with the ORDC on, and which hours carry what is left? "No" is a valid, reportable result.
- **Scarcity-revenue restriction lifts** if (a) and (b) pass with O2 on all three cases, criterion 8 holds, and Q21 passes. If (a) passes and (b) fails: may be reported **as a range only**.
- **Storage value/MW lifts** if in addition Q19 by tech passes with reserves on and the same ±1 MW test on battery power and on battery energy meets (a) and (b).
- PJM numbers stay restricted anyway until PJM's own ORDC and reserve data are in.

## 8. Scoreboard, ledgers
Scoreboard: all stored Gate 5–8 baselines unchanged with the switch off (hard). Default stays **off** this gate (q3). benchmarks §5 ("scoring before shortage pricing") is revisited at the review: hourly upper-tail metrics become
enforceable only if F7-R-2 passes. **Complexity ledger:** rows `reserves.enabled` (S1, ~~S3~~ [amendment 2]; Δ Q-metrics, size, time, builds, VOLL hours, storage value; client questions Q1, Q5), `reserves.online_proxy` (Δ hours with $\lambda>0$, Δ C1/G1, Δ builds), and the
O2/O8 comparison. Keep rule [P]: `reserves.enabled` is kept as an option on client need (storage value) even without a score gain; `online_proxy` is kept only if it changes reserve payments by ≥ 10 % or a build by more than the Q3 tolerance,
otherwise dropped in favour of Gate 11. **Performance ledger:** C9-5 rows.

**Modelling choices that will hurt a PJM backcast** (stated now, not fixed here): idle units can hold spin (reserve prices too low, storage arbitrage share too high); no down products; stepped curve from memory, not PJM's;
no deliverability by sub-zone; perfect foresight inside a period lets storage keep energy exactly for the shortage hours (overstates reserve and scarcity revenue); single day-ahead settlement.

## 9. Evidence
`reports/gate-9-evidence.md`: A (identity, toys, mutations), B (data and provenance, the PLEXOS statement), C (C9-1, C9-2), D (C9-3, Q21, off/on tables), E (C9-4), F (F7-R-2 with ranges; one part per carry), G (ledgers, price-setter tables for energy and reserves).

## 10. Work items (one session each; builder ≠ verifier; non-feature findings per DECISIONS 90; branch `gate-9`)
- **G9-1** Builder [Sonnet] + verifier subagent [Sonnet] (reporting, no feature): decisions 10, 12, 14 and per-year `ts_fit` (11).
- **G9-2** Builder [Sonnet] + verifier subagent [Sonnet] (audit, no feature): M8-7 price ranges; trace B-2 check.
- **G9-3** Formulation lead [Opus]: F-0.10 — §7.3 in full (§2, §3 here; F9-0-1..7), §4 classes, §3.1 rents and certificates, §8 hook, §10 toys T9a–j; data-schema tables; benchmarks Q20i, Q21; DECISIONS entry.
- **G9-4** Verifier [Sonnet]: tests for the core block (T9a–e, g–j, checks, M36–M42); strict xfail until code exists.
- **G9-5** Builder [Sonnet]: `reserves.enabled` in `src/capex/`: loader, LP rows, objective, duals. Done = T9 $Z$ and price tests pass.
- **G9-6** Builder [Sonnet]: `reserves.enabled` audit: health checks, both price-setter reports, rents and certificates, outputs. Done = all G9-4 tests pass, fast tier green.
- **G9-7** Data lead [Sonnet]: RTS reserve tables with provenance, `*_res` variants, O2 and O8, `rts_gmlc_x_my_shift2` with its peak-shift check.
- **G9-8** Builder [Sonnet], Actions: `gate9-reserves.yml` (cases × sets × curves, stored summaries, price-setter tables); smoke on `_1z`.
- **G9-9** Verifier [Sonnet], Actions: judge script and C9-1, C9-2; Q20i code.
- **G9-10** Verifier [Sonnet], Actions: C9-3, C9-4, Q21; evidence D, E.
- **G9-11** Verifier [Sonnet], Actions: F7-R-2 re-judge (Q20i, O2/O8, shoulder settings); restriction verdict.
- **G9-12** Verifier [Sonnet]: `online_proxy` tests (T9f, identity). **G9-13** Builder [Sonnet]: `online_proxy`. **G9-14** Verifier [Sonnet], Actions: proxy runs, ledger rows.
- **G9-15** Verifier [Sonnet], Actions: decision 13 case (`shared` vs `per_year` vs X0^my).
- **G9-16** Formulation lead [Opus]: spec trace `reports/gate-9-spec-trace.md` (A1–A10).
- **G9-17** PM + markets and consulting reviewers [Opus]: `reports/gate-9-review.md`, §11 → AWAITING_OWNER_REVIEW.

## 11. Review and sign-off — decision list
(1) Switch-off identity and T9a–T9j exact? (2) C9-1/C9-2 pass; vacuous or not? (3) C9-3 Q-metrics and Q21 pass? (4) C9-4 pass? (5) F7-R-2: Q20i result; lift, range-only or keep each 101(3) restriction? (6) UNEXPLAINED = 0 for energy and reserves?
(7) Carries M8-7, decisions 10–14, B-2 closed; `my.ts` default? (8) Ledger: defaults of `reserves.enabled`, `online_proxy`; is the cost within budget? (9) F-0.10 + DECISIONS accepted? (10) merge `gate-9` to `main`, mark DONE?

## 12. Owner questions (yes/no; recommendation in brackets)
1. Scope as §1: upward reserves, stepped ORDC, storage reserves, RTS-GMLC runs, Gate 8 carries; no commitment, no down products, no PJM data [yes].
2. Product sets: S1 = 10-minute spin per area first, then S3 = spin + regulation-up + flex-up [yes].
3. Reserves default **off** this gate; default-on considered with PJM data [yes — keeps every stored baseline].
4. Deepest ORDC step has no upper bound (F9-0-1), and there is no hard-requirement mode [yes — otherwise the reserve price is arbitrary when load is shed].
5. Test curve O2: 300 \$/MWh on a 10 % extension, 850 \$/MWh on the requirement, both assumed; O8 as a sensitivity only [yes — PJM's shape as recalled; replaced by sourced values at the PJM gates].
6. Idle units holding "spinning" reserve: add the one-row `online_proxy` as a sub-switch, default off, after the core passes; full treatment waits for Gate 11 [yes — otherwise reserves are probably free in most RTS hours].
7. RTS deviations: PV, wind and CSP not eligible (the source allows them); candidate batteries eligible (the source has no batteries) [yes].
8. Storage must hold 1 hour of energy per MW of reserve sold [yes — conservative; no value in the RTS data].
9. Judge scarcity rent as a range (Q20i: distance ≤ 15 %, width ≤ 30 % of cost) instead of the single solver value, old Q20 still reported [yes — the old metric scored an arbitrary choice between equally valid prices].
10. Lift the 101(3) restrictions only by the §7 rule; "range only" if the width test fails [yes].
11. Accept that no reserve result can be compared with PLEXOS: the vendored files hold no reserve data [yes].
12. New tolerances: Q21 reserve payment within 15 %; non-vacuity ≥ 10 h/yr with a reserve price; tech shares ≤ +0.5 pp vs Gate 4 [yes].
13. Performance: S1 ≤ 2 × time, S3 ≤ 4 × time and ≤ 2.5 × size, memory ≤ 5 GiB [yes].
14. Carries first: reporting items (decisions 10–12, 14, price ranges, B-2) as G9-1 and G9-2; the decision 13 case late, as G9-15 [yes].
15. Work order §10, G9-1 … G9-17 [yes].

Note (amendment 2, DECISIONS 157): the S3 parts of questions 2 and 13 are superseded — S3 is a tested option, not a judged run, and its performance budget is dropped.

References (verify page details before citing outside the repo): Hogan (2013), Electricity scarcity pricing through operating reserves, *Econ. Energy Environ. Policy* 2(2). Palmintier & Webster (2014), Heterogeneous unit clustering
for efficient operational flexibility modeling, *IEEE Trans. Power Syst.* 29(3). Barrows et al. (2020), The IEEE Reliability Test System: a proposed 2019 update, *IEEE Trans. Power Syst.* 35(1).
