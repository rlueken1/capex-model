# G8-10 draft — F7-R-2: Q20 on storage-heavy and alternate-year cases (diagnosis and proposed remedy)

Draft by the G8-10 builder, 2026-12-24, for the Gate 8 evidence and review. Gate-8.md §7 F7-R-2: Q20
$\lvert R^{FY}_{pk}-C^{fix}_{pk}\rvert/C^{fix}_{pk}\le0.15$ at (16, 4). No model feature was added. Judge:
`scripts/g8/g810_judge.py` (`q20`, `perturb`, `interval`); workflow `.github/workflows/gate8-g810-judge.yml`.

## 1. Verdict: Q20 fails on all three judged cases; DECISIONS 101(3) restrictions stay

| case | pk | X(16) pk MW | X0 pk MW | $C^{fix}$ \$/MW-yr | $R^{FY}$ \$/MW-yr | (R−C)/C | verdict | runs |
|---|---|---|---|---|---|---|---|---|
| `rts_gmlc_x_lcstor` | gas_ct | 1,876.0 | 1,851.9 | 129,762 | 102,041 | −0.2136 | FAIL | stored Gate 7 run 51564821965 |
| `rts_gmlc_x_lcstor_1z` | gas_ct | 1,842.7 | 1,854.8 | 129,762 | 102,054 | −0.2135 | FAIL | stored Gate 7 run 51564821965 |
| `rts_gmlc_x` alternate year | gas_ct | 2,132.1 | 2,115.2 | 129,762 | 155,861 | +0.2011 | FAIL | new run 51662232300 (job `altyear`) |

The `_lcstor` runs are the stored Gate 7 outputs (already presolve on, (16, 4), `ts.shoulder.hours` 100). The Gate 7
alternate-year run kept no artifacts, so it was solved again (same generator, seed 1); it reproduces +0.201. Health of X(16)
and FY(16) passes on all three. Judged in run 51664712063 (job `judge`).

## 2. Split of the peaker rent by hour class

Method: hourly price rent of one fully available MW, $\sum_p w_p\sum_t\max(0,\pi-MC)$, MC = the built candidate's own FY
variable cost (43.32 \$/MWh). It reproduces $R^{FY}$ to the dollar; the same sum over the X(16) run gives $C^{fix}$ (zero
profit). Every FY block is assigned to the X(16) period that stands for it (`block_map.csv`). All numbers \$/MW-yr.

**`rts_gmlc_x_lcstor`** (the one-zone case is the same to within 20 \$):

| X(16) period class | FY rent | X(16) rent | FY − X(16) | share of $C^{fix}$ |
|---|---|---|---|---|
| forced, not shoulder (3 periods, weight 1) | 60,270 | 60,270 | 0 | 0.000 |
| shoulder (4 periods, weight 1) | 41,520 | 69,490 | −27,980 | −0.216 |
| medoid clusters (9 periods, 115 blocks) | 254 | 0 | +254 | +0.002 |
| total | 102,041 | 129,762 | −27,721 | −0.2136 |

| storage class of the hour | FY rent | X(16) rent | FY − X(16) |
|---|---|---|---|
| price at VOLL (unserved), 10 hours in both runs | 99,570 | 99,570 | 0 |
| storage discharging, price below VOLL (storage-shifted hours) | 2,059 | 29,830 | −27,780 |
| storage idle or charging | 415 | 361 | +54 |

The whole gap is one shoulder period (2020-07-23, the block before the peak-net-load block): X(16) rent 48,479, FY rent of
the same block 20,504. The 4 VOLL hours of that block carry the same rent in both runs; the difference is in its 57 hours
with storage discharging: 29,411 in X(16), 1,382 in FY. Hours not covered by a forced or shoulder period add 254 (0.2 %).

**`rts_gmlc_x` alternate year:**

| X(16) period class | FY rent | X(16) rent | FY − X(16) | share of $C^{fix}$ |
|---|---|---|---|---|
| forced, not shoulder | 40,080 | 40,080 | 0 | 0.000 |
| shoulder | 80,830 | 89,680 | −8,854 | −0.068 |
| medoid clusters | 34,950 | 0 | +34,950 | +0.269 |
| total | 155,861 | 129,762 | +26,099 | +0.2011 |

Here the excess is in hours **outside** every forced and shoulder period: 7 hours at VOLL in five FY blocks (starting
2020-07-29, 08-13, 08-28, 09-15, 09-21) that X(16) sees only through one medoid period of weight 28 with no scarcity. The
resampled year repeats near-peak weeks (week of 07-22 → 07-01, 08-01 → 08-15, 08-08 → 08-22), so it has more near-peak
blocks than its 2 forced + 4 shoulder periods cover. The shoulder term (−0.068) is the storage-shifted effect of §3, smaller.

## 3. Why: two different causes

**(a) `_lcstor`, both variants: the FY rent is not unique at the X(16) fleet.** FY(16) was re-solved with the gas_ct fleet
shifted by ±1 and ±10 MW (run 51664712063, jobs `interval_*`; the one-zone numbers were also reproduced locally). Value of
one pk MW = −Δ(operating cost)/ΔMW:

| case | −10 MW | −1 MW | +1 MW | +10 MW | $C^{fix}$ |
|---|---|---|---|---|---|
| `rts_gmlc_x_lcstor` | 150,143 | 141,638 | 102,041 | 89,480 | 129,762 |
| `rts_gmlc_x` alternate year | 179,960 | 177,798 | 155,861 | 130,783 | 129,762 |

On `_lcstor` the FY cost has a kink exactly at the X(16) fleet: removing a MW costs 141,638, adding one saves 102,041. Any
rent between the two is a valid FY dual; $C^{fix}$ lies inside ([−0.214, +0.092] of $C^{fix}$). The solver reports the lower
end (the +1 MW value is the reported $R^{FY}$ to the dollar). The kink exists because the shoulder block is the same 72 hours in
X(16) and FY (weight 1) and X(16) sized CT and battery so that storage energy runs out exactly in that block: in X(16) the
zero-profit rows pick the price of the storage-shifted hours inside the interval; in the fixed-fleet run nothing does. A
control run of X(16) with `storage.inter_period: all` on the one-zone case (local, 12 s) gave the same −0.2135, so the
period-boundary treatment of storage is not the cause. So this FAIL measures a degenerate FY dual, not missing scarcity
hours: the FY run has the same 10 VOLL hours as X(16).

**(b) Alternate year: a real representative-period miss, small in MW.** $C^{fix}$ is outside the FY interval
([+0.201, +0.370]). The FY run has 19 hours at VOLL against 12 in X(16). But the +10 MW column shows the size: the average
value of the next 10 MW of CT is 130,783 ≈ $C^{fix}$, i.e. the fleet is about 10 MW (0.5 % of 2,132 MW of CT) short of
zero profit. Q17r and Q3 pass on this variant (Gate 7 D7-3). With VOLL 10,000 and $C^{fix}$ 129,762 the peaker recovers its
cost in 13.0 unserved hours a year, so the 15 % band is ±2 hours of unserved energy per year; Q20 is far more sensitive
than the build metrics.

## 4. Proposed remedy items (later gate; owner decides — nothing changed now)

1. **Q20 judged on the FY rent interval (judge change, no model feature) [recommend yes].** Compute the two one-sided FY
   values of a pk MW (two extra fixed-fleet solves of about 10 s each, ±1 MW) and judge the distance from $C^{fix}$ to that
   interval ≤ 0.15 $C^{fix}$; report the solver's rent as today. `_lcstor` and `_lcstor_1z` would then pass (distance 0);
   the alternate year would still fail (0.201). Needs a benchmarks.md wording change and verifier tests.
2. **Report the Q20 gap in MW [recommend yes].** Alongside the ratio, the pk MW shift that brings the FY value back to
   $C^{fix}$ (here ≈ +10 MW, 0.5 %), so that a rent miss can be read against the Q3 capacity tolerance.
3. **Alternate-year miss: test larger `ts.shoulder.k` / `ts.shoulder.hours` on this variant [recommend a test item, no new
   feature]:** existing switches only, e.g. k ∈ {6, 8} and hours ∈ {150, 200} at N = 16 and 20; pass = Q20 ≤ 0.15 with
   Q2/Q3/Q16/Q17r unchanged. If that fails, a new feature for a later gate: let a forced or shoulder period stand for its
   near-identical blocks (weight > 1) instead of weight 1 only.
4. Until 1–3 are decided, DECISIONS 101(3) (scarcity revenue and storage value per MW are not reported as results) stays.
