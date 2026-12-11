# Gate 5b — Capacity expansion validation + performance: exit criteria

Status: **APPROVED by owner 2026-12-01 (DECISIONS 79, all 19 §12 questions yes). Frozen; on `gate-5b` since G5-11 (2026-12-01).**
Not frozen until approved; once approved, criteria do not move (docs/gates/README.md). Branch `gate-5b` (from `gate-5`,
DECISIONS 76). Spec base: formulation F-0.5 + amendment 1 (DECISIONS 64, 78); §2 (investment columns `x`, `xP`, `xE`),
§2.3 (objective $Z=Z^{inv}+Z^{var}+Z^{use}$), §3 (duals, checks 1–8), §5.2 (`capex.econ.annualize`), §7.1–§7.2.
Tags: **[P]** proposed tolerance/target, owner confirms; **[D]** derived here (derivation given); **[A]** assumed — owner to
confirm. Every case is internal-use test data (DECISIONS 34); stylised costs stay `assumed / low` (no paid data, DECISIONS 26).

Why this gate exists (DECISIONS 76, gate-5-review §3): `rts_gmlc_x` built nothing at Gate 5 ($Z^{inv}=0$ in X0 and every
X(n)), so Q3/Q15 passed vacuously and Gate 5 proved nothing about builds. Gate 5b proves that the LP builds are
**correct** (known answers, certificates, invariances, an independent LP), **stable under aggregation** (X(n) vs X0 on
cases that build several techs), and **fast enough** (a measured size/runtime/solver study against DECISIONS 44/47).

## 1. Scope
In: the X-family expansion cases (§2); known-answer expansion toys `T5b_*` (§3); optimality certificates on every run
(§4); invariance and perturbation tests (§5); the verifier's independent LP (§6); X(n)-vs-X0 build error with the
$n\in\{8,12,16,24\}$ re-sweep (§7); runtime/efficiency study and ledger rows (§8); markets items 2(a)–(d) and 4 from
gate-5-review §4, and forward note (A) (scoreboard reference fields).
**Linear builds only (DECISIONS 77):** every build column ($x$, $x^P$, $x^E$) is continuous with $0\le x\le X^{max}$; no
integer or binary column exists in any LP of this gate (check L1, §9). Zero-profit of interior builds is exact *because*
the builds are linear (§4).
**Gate 5b adds tests, not model features:** no new LP block, no new `ts.*`/`storage.*`/`tx.*` switch. Code added is audit
and tooling only (certificate table, build-range audit, ledger columns, solver-option passthrough) — §9.4.
Out: economic retirement (Gate 12), `ra.prm` (Gate 7), reserves/ORDC (Gate 9), UC (Gate 11), transmission expansion
(Gate 10, so §3's two-zone toy is build-*vs*-existing-link), multi-year (model years extrapolated only, §8), PJM data.

## 2. Expansion cases with expected builds (RTS-GMLC 2020, `transport`, $D=366$, $J=122$, n\* = 12 unless stated)
All derive from the P15 `rts_gmlc_x` (load × 1.15 + 2,500 MW flat block, 1,701 MW retired, gas 3.89 \$/MMBtu; P15 report)
through `scripts/convert_rts_gmlc.py`, with provenance rows per data-sources.md. Annualised costs from resources.csv /
finance.csv (simple CRF, real WACC 7%) **[D]**: CRF(7%,30) = 0.080586, CRF(7%,15) = 0.109795; $C^{fix}$ gas CC 158,938,
gas CT 129,762, wind 166,997, PV 126,762 \$/MW-yr; battery 33,449 \$/MW-yr + 46,428 \$/MWh-yr (4 h: 219,161 \$/MW-yr);
MC CC 27.90, CT 43.34 \$/MWh. Screening breakevens **[D]**: CC/CT 1,888.7 h; CT/unserved 13.03 h (consistent with the 12
weighted VOLL hours of P15's X(12)).

| Case dir | Change vs `rts_gmlc_x` | Expected (judged, from X0 of that case) | Why |
|---|---|---|---|
| `cases/rts_gmlc_x` | — (P15) | **non-vacuity:** $Z^{inv}>0$; ≥ 2 techs each ≥ 2% of $\sum x$ (P15 X(12): CC 975, CT 1,873 MW) | base expansion case |
| `cases/rts_gmlc_x_hgas` | case-local gas price 7.00 \$/MMBtu **[A]** (order of the 2022 Henry Hub annual mean, recalled — verify) | wind + PV build > 0; total gas fuel burn (MMBtu) ≤ base (theorem P2, §5); $Z\ge Z_{base}$ | renewables must build somewhere; P15 wind/PV ~30% short at 3.89 |
| `cases/rts_gmlc_x_ret` | also retire the remaining coal steam (350 MW class; MW listed by the data lead) | $Z\ge Z_{base}$ (theorem: fewer resources); $\Delta$ new firm MW (CC+CT+storage P) within $[0.8,1.1]\times\Delta$ retired MW **[P]** | retirement replacement |
| `cases/rts_gmlc_x_green` | no existing resources at all; candidates only; zones/links kept | every zone-hour served by candidates or USE; USE hours ≤ 13.03 h-equivalent per zone **[D]** | greenfield |
| `cases/rts_gmlc_x_green_cp` | `green`, one zone (copper plate), candidates CC + CT only | **exact answer** by the screening curve on the $w_p$-weighted load duration curve (§3 rule S), builds rel $10^{-6}$ | known answer at RTS scale |
| `cases/rts_gmlc_x_lcstor` | battery capex −30% **[A]** + fixed-duration candidates 4/6/8/10 h (DECISIONS 75) | battery build > 0 in ≥ 1 duration class | storage matters (markets 2a–b) |
| `cases/rts_gmlc_x_nodal` | 73-bus network, `dcpf`, candidates at every bus with an existing thermal unit | reported (network changes the answer); certificates and UNEXPLAINED = 0 judged | zone scaling (§8) |
| `cases/rts_gmlc_x_rep{k}` | generated: $k\in\{2,4,7\}$ copies of the 3 zones chained by 500 MW links (3k zones) | certificates judged; size/time only | PJM-zonal-size scaling, test-only (not the Gate 7 stress case) |
| `cases/rts_gmlc_x_tr{m}` | each candidate split into $m\in\{2,4,8\}$ cost tranches (+0, +2, +4 … % capex, equal $X^{max}$) | certificates judged; size/time only | candidate scaling |

Design rule for the [A] knobs (hgas price, lcstor capex): before freezing the case, the data lead runs one local X(12)
screen as P15 did; if the non-vacuity guard fails, the knob moves in fixed steps (gas +1.00 \$/MMBtu, capex −10 pp) and
the final value is recorded in `assumptions.csv`. The criterion is the guard, not the knob value. Negative control: the
pre-P15 case (git history) must still give $Z^{inv}=0$ with every reduced cost ≥ 0 (rent ≤ cost, C3).
Runs per case: X0 (`full_blocks`, `inter_period=all`, Actions, dispatch-only workflow), X(n), FY(n\*) (X(n\*) builds fixed,
full chronology) — as gate-5.md §2, extending the DECISIONS 63 (q4) X0 exception to the X-family (owner question 5);
never `nodal`/`rep`/`tr` X0.

## 3. Known-answer expansion toys (verifier; values reproduced by an independent `scipy.optimize.linprog(highs)` script, 2026-12-01)
Conventions as formulation §10: one period, 72 h, $D_y=365$, $w=365/3$, $A=1$, $\sigma=0$, VOM 0, $Z^0=0$, `audit_profile`
`exact`. (The Gate 5 toy id "T5b" — blocked seasonal storage — is unrelated; Gate 5b toys always carry a suffix.)
Tolerances: $Z$ and builds rel $10^{-7}$; block-average prices abs $10^{-4}$ \$/MWh; hourly prices only where unique.

**`cases/T5b_screen` — 3-tech screening curve + VOLL.** Demand 1 h @230, 5 h @200, 18 h @160, 24 h @120, 24 h @80 MW
(annual durations ≥230: 121.7 h, ≥200: 730, ≥160: 2,920, ≥120: 5,840, ≥80: 8,760). Candidates Base $C=300$k, MC 10; Mid
150k, 30; Peak 80k, 70 (\$/MW-yr, \$/MWh); VOLL 500. Breakevens: Base/Mid $150\text{k}/20=7{,}500$ h, Mid/Peak
$70\text{k}/40=1{,}750$ h, Peak/USE $80\text{k}/430=186$ h. Read off the LDC: Base 80, Mid 80, Peak 40 MW; USE 30 MW in the
230-MW hour. $Z = 39.2\text{M}+w\cdot175{,}800 = 60{,}589{,}000$. Block prices (zero-profit from the top down): 230 h: 500
(unique, `VOLL`); 200 h: $70+(80\text{k}-430w)/5w=115.5068$; 160 h: 48.6301; 120 h: 30 (unique, Mid interior); 80 h:
21.3699. Each candidate interior ⇒ $R=C$ exactly.

**`cases/T5b_arb` — storage-only arbitrage build (interior, power and energy free).** Demand 36 h @50, 36 h @150; existing
G1 100 MW MC 20, G2 200 MW MC 60; candidate storage $\eta^c=\eta^d=0.9$, $C^P=10{,}000$, $C^E=1{,}000$, no duration bound.
Per MW of charging over 36 h: $E=32.4$ MWh, discharge 0.81 MW; value $w\cdot36(60\cdot0.81-20)=125{,}268$ vs cost 42,400
⇒ build to G1's 50 MW headroom. **(a)** $x^P=50$, $x^E=1{,}620$; $Z=22{,}136{,}600$; high-hour $\pi=60$; low-hour mean
$\pi=48.6-42{,}400/(36w)=38.9196$ (storage zero-profit pins it inside G1's [20, 60] interval). **(b)** $C^E=4{,}000$: cost
139,600 > value ⇒ $x=0$, $Z=26{,}280{,}000$, rent ≤ cost. Breakeven $C^{E*}=(125{,}268-10{,}000)/32.4=3{,}557.65$ **[D]**.

**`cases/T5b_vres` — VRE + storage.** Demand 100 MW flat; sun $A=1$ in hours 7–18 of each day, else 0; existing gas 200 MW
MC 50; candidates PV $C=40{,}000$, storage $\eta=1$, $C^P=20{,}000$, $C^E$. Daytime PV is worth $4{,}380\cdot50$; shifting
1 MW to the 12-h night needs 1 MW PV + 1 MW / 12 MWh storage. **(a)** $C^E=5{,}000$ (bundle 120k < 219k): PV 200 MW,
storage 100 MW / 1,200 MWh, gas 0, $Z=16{,}000{,}000$; mean $\pi_{day}=40\text{k}/4{,}380=9.1324$, $\pi_{night}=9.1324+80\text{k}/4{,}380
=27.3973$. **(b)** $C^E=15{,}000$ (240k > 219k): PV 100, storage 0, $Z=25{,}900{,}000$, $\pi_{night}=50$. Breakeven $C^{E*}=13{,}250$ **[D]**.

**`cases/T5b_2zone` — build locally vs use the existing link.** A: demand 50 flat; B: 100 MW for 66 h, 160 MW for 6 h
(730 h/yr). Candidates A_base 100k / MC 20; B_base 100k / 30; B_peak 40k / 80; VOLL 10,000. **(a)** link 60 MW: A_base
110, B_base 40, B_peak 60; flow 60 all hours; $Z=50{,}688{,}000$; $\bar\pi_A=31.4155$, B off-peak 32.9265, B peak 134.7945;
$\sum_{p,t}w\mu=87{,}600$ \$/MW-yr = B_base minus A_base full-load cost (41.416 − 31.416) × 8,760 — the marginal value of
link capacity. **(b)** link 200 MW: A_base 150, B_base 0, B_peak 60, $Z=47{,}184{,}000$, $\sum w\mu=0$; $Z_a-Z_b=3{,}504{,}000
=40\times87{,}600$ (unique: $Z(F)$ is linear on $F\in[60,100]$).

**Rule S (`rts_gmlc_x_green_cp`; verifier's own code).** Single node, no existing units, no storage/VRE candidates: the LP
separates by hour, so builds follow the screening curve on the weighted LDC (Stoft 2002, ch. 3): CC = load level at weighted
duration 1,888.7 h, CT = level at 13.03 h minus CC, USE above it. Judged on X0 and every X(n) against *that run's own*
weighted LDC (rel $10^{-6}$); a level whose duration lies within 0.5 h of a breakeven is flagged non-unique and compared by
$Z$ only.

## 4. Optimality certificates (every run in this gate: toys, X-family, perturbations; output `build_cert.csv`)
A self-consistent LP passes zero-profit by construction, so certificates recompute both sides **from case data** (the
principle of formulation §3 check 8): $C^{data}_r$ from resources.csv/finance.csv with an independent annuity function, and
$R_r$ from unscaled duals × availability read from the case, never from matrix coefficients.
| Id | Certificate | Pass |
|---|---|---|
| C1 | Strong duality, LP objective (§3 check 2), plus HiGHS's own dual objective vs ours | rel ≤ $10^{-7}$ |
| C2 | Zero-profit, interior build ($10^{-3}$ MW $<x<X^{max}-10^{-3}$): $\lvert R-C^{data}\rvert/C^{data}$; storage combined $(R^P+\delta R^E)$ per §3 check 5, $R^E$ from `st_link_hi` when linked | ≤ $10^{-6}$ `exact`; ≤ $10^{-5}$ `standard` **[P]** |
| C3 | Rent ≤ cost at $x\le10^{-3}$ MW; rent ≥ cost at $X^{max}$ | $R\le C^{data}(1+10^{-6})$ |
| C4 | Data recompute: $\lvert C^{data}-C^{LP}\rvert$ (objective coefficient ÷ scaling) | rel ≤ $10^{-9}$ |
| C5 | Revenue identity per candidate (§3 check 6): $\sum w(\pi-MC)g=R\,K$ | rel ≤ $10^{-6}$ |
| C6 | Money closure (Schweppe et al. 1988): $\sum w\pi D = Z^{LP}+\sum_{exist}R K^0+\text{congestion rent}+\text{blackout rent}$, each term reported | rel ≤ $10^{-7}$ |
| C7 | Solver status Optimal; HiGHS `max_primal_infeasibility`, `max_dual_infeasibility` recorded | ≤ $10^{-7}$ (scaled) |
| C8 | Full-chronology dominance: $Z_{FY(n^*)}\ge Z_{X0}(1-10^{-7})$ (X0 is optimal over the same year) | no violation |
| C9 | Reduced-cost recompute (§3 check 5 storage formula) equals the solver's column dual | abs ≤ $10^{-6}C^{data}$ |
Columns: resource, zone, tech, $x$, $X^{max}$, status {interior, at_zero, at_max}, $C^{data}$, $C^{LP}$, $R$, $s^{solver}$,
$s^{recomp}$, rel gap, pass. Unbuilt storage at $P=E=0$ is dual-degenerate (§3 check 7): C3 tests the interval, not a point.

**Build ranges (`audit.build_range`, audit-only, default off).** Where builds are non-unique (e.g. P15: batteries at 0 with
zero reduced cost), compare *ranges*, not points: per tech group $k$, $\min/\max\sum_{r\in k}x_r$ s.t. the LP and
$Z\le Z^*(1+\varepsilon)$, $\varepsilon=10^{-6}$ **[P]** (2 LPs per tech; run on toys and X(n\*) of each X-family case; on
X0 only for techs that fail Q3). Output `build_range.csv`. A build is "unique" if the range width ≤ $10^{-3}\sum x$.

## 5. Invariance and perturbation tests (verifier; on all T5b toys and on X(12) of `rts_gmlc_x`, `_hgas`, `_lcstor`)
Unique builds compared rel $10^{-6}$; non-unique ones by $Z$ (rel $10^{-7}$) and range overlap.
| Id | Transformation | Must hold |
|---|---|---|
| I1 | split a candidate into two identical copies (same data, $X^{max}$ halved if finite) | sum of copies = original; $Z$ equal |
| I2 | merge two identical-cost candidates in one zone; cost tranches with total $X^{max}$ unchanged | $Z$ equal; cheapest tranche fills first |
| I3 | every \$ input × $\lambda\in\{10^{-3},10^{3}\}$ (capex, FOM, fuel, VOM, VOLL) | builds equal; $Z$, $\pi$, rents × $\lambda$ |
| I4 | every MW/MWh input × 10 (load, $K^0$, $E^0$, $X^{max}$, links) | builds × 10; $\pi$ equal |
| I5 | zone ids relabelled, rows of every unordered table shuffled (not `periods`/time series: their row order is chronology; DECISIONS 92) | builds per mapped zone equal; $Z$ rel $10^{-9}$ |
| I6 | all $w_p$ × 2 and all fixed costs × 2 | builds equal, $Z$ × 2 (annual-vs-weighted bookkeeping) |
| I7 | one period duplicated, each copy $w_p/2$ (`inter_period=off`) | builds and $Z$ equal |
| P1 | own capex ±10% for each built tech group (all zones) | $x_k(1.1C)\le x_k(C)\le x_k(0.9C)$ for **every** pair of optima; $\delta x'_k\le Z'-Z\le\delta x_k$ |
| P2 | gas price ±10% | gas fuel burn non-increasing in price; $Z$ bounds as P1 |
| P3 | VOLL ±10% | USE non-increasing in VOLL; $Z$ bounds |
| P4 | $X^{max}$ of the largest build capped at 50% of its value | $Z'\ge Z$ |
| P5 | load × 1.1 | **direction check, not a theorem:** total new MW non-decreasing; reported if not |
P1–P4 are theorems of parametric LP: for cost vectors $c,c'$ with optima $x,x'$, $(c'-c)^\top(x'-x)\le0$, and $Z(c)$ is concave
piecewise-linear in $c$ (Bertsimas & Tsitsiklis 1997, §5.4). P2 is P1 with $c'-c=\Delta\phi\cdot HR$ on gas columns.

## 6. Independent build cross-check (verifier's own LP, `tests/xcheck/`)
A compact LP (generation, storage incl. linking, transport links, USE, investment) written from formulation §2/§7.2 and
assembled directly in `highspy` (IPM + crossover, i.e. a different algorithm from the model's dual simplex). The test asserts
no `capex` module is imported. Inputs: case CSVs; for X(n) runs also the period tables written by `capex.ts` (so it checks
LP assembly and solve, not aggregation, which T6 covered at Gate 5). Scope: T1–T4, all `T5b_*`, `rts_gmlc_x_green_cp`, and
X(n\*) of `rts_gmlc_x`, `_hgas`, `_ret`, `_lcstor`. Pass: $Z$ rel ≤ $10^{-6}$; per tech-zone build inside the model's build
range ± $10^{-3}$ MW (toys: equal to the §3 value); toy block-average prices abs ≤ $10^{-4}$.

> **Owner 2026-12-11 (DECISIONS 89):** Q3 judged against the X0 point build (build ranges → Gate 6 carry C6-1); the §8 runtime study
> is reported from existing Actions data in the review, not judged; the full study is Gate 6 carry C6-3.

## 7. X(n) vs X0 build error (Q3/Q15 made real) and the re-sweep
Per X-family case except `nodal`/`rep`/`tr`. Gate-5 definitions kept; new rows Q16–Q19.
| Id | Metric | Tolerance |
|---|---|---|
| Q2 | $\lvert Z_X-Z_{X0}\rvert/Z_{X0}$ | ≤ 2% (approved, gate-5.md) |
| Q3 | per tech $\lvert x_X-x_{X0}\rvert\le\max(0.10\,x_{X0},\,0.02\sum x_{X0})$, $x_{X0}$ read as its build range | all techs (approved); per tech-zone reported |
| Q3g | **non-vacuity guard:** $\sum x_{X0}>0$ and ≥ 2 techs ≥ 2% of $\sum x_{X0}$ (`green_cp`: CC and CT) | must hold, else the case fails |
| Q15 | trimmed $W_1^{[0,0.95]}(\hat F_{X(n^*)},F^{FY(n^*)})/\bar\pi$ | ≤ 0.05 (approved) |
| Q16 | **regret:** $(Z_{FY(n^*)}-Z_{X0})/Z_{X0}$ — full-year cost of the X(n\*) fleet vs the optimum | ≤ 1% **[P]**; ≥ 0 by C8 |
| Q17 | **adequacy:** $USE_{FY(n^*)}$ vs $USE_{X0}$ | ≤ $1.25\,USE_{X0}+10^{-6}E_{annual}$ **[P]**; USE hours listed |
| Q18 | low tail (markets 2d): q05 abs error and share of hours ≤ \$0, X(n\*) vs X0 | ≤ $0.10\,\bar\pi$; ≤ 2 pp **[P]** |
| Q19 | storage per resource **without the 0.1% floor** (markets 2a), `_lcstor`: revenue and cycles vs X0 | ≤ 10% each **[P]** |
Q17 replaces the markets wording "zero USE in FY(n\*)": under energy-only VOLL pricing some USE is optimal (13.03 h breakeven,
§2), so the test is "no worse than X0". Reported, not judged: linked vs unlinked per duration class 4/6/8/10 h on `_lcstor`
(markets 2b; sets the `flagged` threshold on evidence, decision at Gate 15); TB4 daily spread next to max–min (2c); PDC with
lo/hi envelopes and the share of degenerate (INVESTMENT_MARGIN, VOLL) hours — envelopes must differ in those hours (4).
**Re-sweep:** X(n) for $n\in\{8,12,16,24\}$ on every judged X-family case (markets condition, Gate 5 decision 3). n\* stays
12 if every judged §7 metric passes on all of them; otherwise the smallest passing $n$ is **proposed** and the owner decides
(DECISIONS 73(1)); C(n) results from Gate 5 stand. If no $n\le24$ passes, Gate 5b reports the failing metrics; no tolerance edit.

**Accuracy risk (flag):** with energy-only pricing, CT and part of CC revenue come from ~12 VOLL hours that sit in $w=1$
forced peak periods. Q3 for CT is therefore driven by how the peak periods are picked, not by $n$; a CT miss is expected to
be a peak-selection effect, and the review must say so before anyone reads it as a clustering failure. Builds stay sensitive
to the stylised costs and VOLL until ATB costs (owner download) and PRM/ORDC (Gates 7/9) arrive.

## 8. Runtime and efficiency study (feeds `reports/performance-ledger.md`; DECISIONS 44(d), 47)
**Machines.** Judged timings: GitHub Actions `ubuntu-latest` hosted runner, recorded per job (`nproc`, CPU model from
`/proc/cpuinfo`, `MemTotal`, OS image, Python, HiGHS version, threads). Reported only: this cloud workspace (2 vCPU, recorded
the same way). GitHub's published standard sizes (4 vCPU / 16 GB public repos, 2 vCPU / 7 GB private) — verify against the
recorded values. Median of 3 solves (1 if > 5 min), each in a fresh process.
**Measured per run:** rows, cols, nnz (deterministic); wall time split into load, `ts` aggregation, LP build, solve
(HiGHS `run_time`; presolve and crossover time from the log), audit, write; simplex / IPM / crossover iteration counts;
peak RSS per stage (`VmHWM` after each stage); certificate pass (§4).
**Solver matrix** (on X(n\*) of `rts_gmlc_x`, `_hgas`, `_lcstor`, plus X(24) and `rep7`): S1 dual simplex, presolve on
(default); S2 presolve off; S3 IPM + crossover; S4 IPM, crossover off; S5 PDLP (report only); `parallel` on/off for S1.
An option may replace the default only if, on every listed run, it is ≥ 1.5× faster (median), passes C1–C9 at the same
tolerances, gives UNEXPLAINED = 0, and builds inside the default's build ranges **[P]**; the owner decides.
**Scaling** (S1): periods $n\in\{4,8,12,16,24,32,48\}$ and X0; zones 3 → 6/12/21 (`rep2/4/7`) and 73 (`nodal`, $n\le12$,
`dcpf` and `transport`); candidates ×1/2/4/8 (`tr{m}`). Fit $t=a\,\text{nnz}^b$ per dimension; report $b$ (warn if $b>1.5$).
Model years are not built yet: the projection multiplies by 4 years and says this is optimistic for a super-linear $b$.
| Target | Value | Source | Blocking |
|---|---|---|---|
| CI wall (all jobs incl. 5b toys and X(n\*) certificates) | ≤ 10 min | DECISIONS 47 | yes |
| X(n\*) per X-family case, Actions solve | ≤ 60 s | gate-5.md §6 (carried) | yes |
| X0 per X-family case, Actions | ≤ 60 min | gate-5.md §2 (carried) | yes |
| each `T5b_*` toy | ≤ 1 s | **[P]** | yes |
| `rep7` (21 zones), n = 12, 1 year | ≤ 3.75 min | **[D]** 30 min / 4 model years / 2× margin for super-linear growth (DECISIONS 47 zonal target) | no: warn + remedy item |
| peak RSS, any CI job | ≤ 4 GB | **[P]** (half of a 7 GB runner) | yes |
| LP build time vs solve time, X(n\*) | report; build > solve ⇒ optimisation item | **[P]** | no |
| size growth vs Gate 5 rows (unchanged cases) | identical; time ≤ 2× | README performance rule | yes |
PJM single-node (≤ 2 min) and zonal 4-year (≤ 30 min) targets are judged on PJM data at Gates 13/14; `rep7` is a proxy only.

## 9. Health checks, price-setter report, scoreboard, complexity ledger
9.1 **Health.** All Gate 1–5 checks keep their thresholds on every run (`standard` on RTS cases, `exact` on toys), plus
C1–C9 and **L1 linearity:** the HiGHS model of every run has an empty integrality vector (no integer column). 9.2
**Price-setter:** UNEXPLAINED = 0 on every run in §2–§8 incl. perturbations and solver options; share of zone-hours by class
per X-family case (expect INVESTMENT_MARGIN and VOLL hours, which Gate 5 never saw); each degenerate hour has lo ≤ $\pi$ ≤ hi.
9.3 **Scoreboard no-regression:** Gate 5 C(n\*) rows unchanged (no model change). The old `rts_gmlc_x` rows are superseded
(P15 changed the case); X-family rows are written as `status=baseline` with `ref_source_id` = reference run_id and `gate=5b`
(forward note A). If n\* moves, every RTS row is re-baselined at the owner's decision.
9.4 **Complexity ledger:** no feature rows (no model feature). Rows updated with expansion evidence: `ts.mode=clustered`,
`ts.n_periods` (re-sweep), `storage.inter_period` (per duration class, `_lcstor`). Audit/tooling switches are not features but
get identity tests: `audit.build_range=off` and default `solver.*` keys ⇒ LP fingerprint and every output byte-identical to
Gate 5 on T1–T4, `pjm5`, C(n\*).
9.5 **Audit mutations** (verifier; each must make at least one check fail): M18 one candidate's $C^{fix}$ × 1.01 in the LP only
(C4); M19 CRF from the nominal instead of the real WACC in the LP only (C4); M20 candidate VRE availability set to 1 in the LP
only (C2/C5 from case data); M21 $Z^{inv}$ multiplied by $\sum_pw_p/(D_y/3)$ (I6); M22 `st_dur_*` rows dropped (C9, T5b_vres).

## 10. Evidence file and work items
Evidence `reports/gate-5b-evidence.md`: as gate-5.md §9, plus §3 expected vs obtained; `build_cert.csv` summary per run;
build ranges; I/P table; xcheck table; Q2–Q19 per case and $n$; builds by tech-zone (X0, X(n), FY); price-setter shares;
scaling plots and fitted $b$; solver matrix; machine records; case provenance (knob values, retired unit list).
Proposed work items (PM writes them into PLAN.md on `gate-5b`; builder ≠ verifier; one item per session; each names its case):
- **G5b-1** Formulation lead [Opus]: spec F-0.6 — §3 adds C1–C9, `build_cert.csv`, build-range audit; §10 adds the T5b toys
  and rule S; benchmarks.md Q16–Q19; one DECISIONS entry.
- **G5b-2** Data lead [Sonnet]: the X-family cases (§2) incl. the [A] screens, `rep`/`tr` generators, and `cases/T5b_*` data
  from §3; provenance; `rts_gmlc` byte-identical.
- **G5b-3** Verifier [Sonnet]: tests for §3, §4 (independent recompute), §5, §6 (`tests/xcheck/`), §7 harness, M18–M22, L1;
  strict xfail until the code exists.
- **G5b-4** Builder [Sonnet]: `build_cert.csv` + C1–C9 audit rows; `audit.build_range`; solver-option passthrough (if missing);
  ledger writer columns (machine, stage times, iterations, method/presolve/crossover/threads, stage RSS); scoreboard ref fields.
- **G5b-5** Builder [Sonnet]: `gate5b-expansion.yml` (`workflow_dispatch` only: X0/FY/re-sweep per case, scaling and solver
  matrix); CI light job adds toys and X(n\*) certificates; owner copies the workflow to `main` (as DECISIONS 59(2)).
- **G5b-6** Verifier [Sonnet]: runs §2–§8, evidence file, ledger rows, n\* recommendation; dashboard export (DECISIONS 77(2)).
- **G5b-7** Formulation lead [Opus]: spec trace (`reports/gate-5b-spec-trace.md`).
- **G5b-8** PM + markets reviewer [Opus]: `reports/gate-5b-review.md`, build plausibility, decision list §11.

## 11. Review and sign-off — decision list (format as gate-1.md §6)
(1) T5b toys and rule S pass? (2) C1–C9 and L1 on every run, UNEXPLAINED = 0, M18–M22 caught? (3) I1–I7 and P1–P5 pass
(P5 explained if not)? (4) xcheck agrees? (5) Q2, Q3 (non-vacuous), Q15–Q19 at n\* — keep n\* or adopt the proposed one?
(6) blocking performance targets met; solver default kept or changed? (7) ledger rows and scoreboard baselines accepted?
(8) defaults and Gate 5 results unchanged? (9) F-0.6 and DECISIONS entry accepted? (10) merge `gate-5b` to `main`, mark DONE?

## 12. Owner questions (for approval of this draft; yes/no, recommendation in brackets)
1. X-family cases as in §2 (`_hgas`, `_ret`, `_green`, `_green_cp`, `_lcstor`, `_nodal`, `_rep{k}`, `_tr{m}`), all internal
   test data with stylised `assumed / low` costs [yes].
2. `_hgas` gas price 7.00 \$/MMBtu, raised in \$1 steps by the data lead's X(12) screen until wind/PV build [yes].
3. `_lcstor` battery capex −30% plus fixed 4/6/8/10 h candidates, stepped −10 pp until a battery builds [yes].
4. `_ret` retires the remaining 350 MW-class coal; expected firm replacement within [0.8, 1.1] × retired MW [yes].
5. Extend the X0 full-chronology exception (DECISIONS 63 q4) to the X-family cases; never PJM, nodal, rep or tr [yes].
6. Toy values and tolerances in §3, incl. rule S on the copper-plate greenfield case as an exact RTS-scale answer [yes].
7. Certificates C1–C9 on every run with C2 at $10^{-6}$ (`exact`) / $10^{-5}$ (`standard`) [yes].
8. Compare non-unique builds by build ranges ($\varepsilon=10^{-6}$), via an audit-only switch default off [yes].
9. Invariance I1–I7 and perturbation P1–P5 as in §5; P5 is a direction check, reported if it fails [yes].
10. Verifier's independent `highspy` LP (IPM + crossover, no `capex` import) as the cross-check [yes].
11. Q16 regret ≤ 1% and Q17 "USE no worse than X0" instead of "zero USE in FY(n\*)" [yes; economic USE is optimal here].
12. Q18 low tail and Q19 per-resource storage judged on the X-family (not on C runs) [yes].
13. Re-sweep n = 8/12/16/24 on the X-family; n\* = 12 kept if all pass, else the owner chooses from the proposal [yes].
14. Judged timings from GitHub Actions only, hardware recorded per job; workspace timings reported [yes].
15. Performance targets in §8: CI, X(n\*), X0, toys, RSS blocking; `rep7` projection a warning with a remedy item [yes].
16. Solver default changes only under the §8 rule (≥ 1.5× on all runs, certificates pass) [yes].
17. Synthetic `rep{k}` and `tr{m}` cases are scaling tests only, not the Gate 7 PJM-scale stress case [yes].
18. Gate 5b adds no model feature: no complexity-ledger feature rows; audit/solver switches carry identity tests [yes].
19. Scoreboard forward note (A) (reference run_id, `gate`) filled in this gate [yes].

### References
Bertsimas, D., Tsitsiklis, J.N. (1997). *Introduction to Linear Optimization*, Athena Scientific (§5.4, dependence on the
cost vector). Stoft, S. (2002). *Power System Economics*, IEEE/Wiley (ch. 3, screening curves). Schweppe et al. (1988),
Kotzur et al. (2018b), Poncelet et al. (2017), Teichgraeber & Brandt (2019): see formulation §10 references (the regret
metric Q16 follows the "evaluate the reduced-model design in full chronology" practice of the latter two).
