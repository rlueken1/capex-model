# Gate 8 evidence, section F: Gate 7 carries (draft)

Criteria: `docs/gates/gate-8.md` section 7 (frozen, DECISIONS 122). Numbers are from committed files, DECISIONS.md and Actions job
logs. Times are solve times on GitHub-hosted runners; CPU models differ between jobs.

| carry | verdict |
|---|---|
| F7-R-1 N_y = 4 stress solve <= 30 min | **MET** on HiPO (gate text allows any per-case HiGHS setting). HiPO vs IPX not compared at N_y = 4; no DECISIONS entry closes G8-10b yet |
| F7-R-2 Q20 storage-heavy + alternate year | **NOT MET (documented)** |
| F7-R-3 Q19 by tech | **MET** |
| F7-R-4 X-family FY baselines under presolve on | **MET** |
| C7-P C7-2 judge | **MET** |

## F.1 F7-R-1: N_y = 4 stress solve

**Criterion (gate-8.md section 7):** "`pjm_scale_synth` N_y = 4 solve <= 30 min on the Actions runner [P, owner-set in Gate 7] with
any per-case solver setting (HiGHS options only ...) that keeps every health check and C1-C9; **or** a root-cause record ... + owner
ruling. Myopic N_y = 4 time reported alongside (not a substitute: different answer)." Case data are synthetic (`assumed`).

**Evidence:** `reports/gate8-data/g810b/` (`summary.csv`, `verdict.md`, `compare/verdict_run51701379470.md`; runs 51698756876,
51701379470); DECISIONS 127, 136, 137; `reports/performance-ledger.md` rows G7-C72-*, G8-F7R1-*, G8-C81-synth-*.

**IPX (not met).** N_y = 4: 3,040 s (Gate 7, run 51566029986). G8-10 option study (run 51662232300): base 3,257 s; best 2,554 s
(42.6 min, `ipm_optimality_tolerance` 1e-4); no option set within 30 min; simplex >= 86 min (DECISIONS 127, which records the root
cause and the then ruling: not met, carried to Gate 20). DECISIONS 137 then adopted HiPO (`highspy-extras==1.16.0`) as item G8-10b.

**HiPO, and IPX in the same workflow** (solve seconds, run 51698756876 / run 51701379470):

| N_y | rows | HiPO s | IPX s | health (HiPO) | certificate rows pass | peak GiB (HiPO) |
|---|---|---|---|---|---|---|
| 1 | 207401 | 43.2 / 34.8 | 121.7 / 73.2 | 42/42 | 80/80 | 0.66 |
| 2 | 415002 | 190.8 / 147.8 | 671.5 / 732.1 | 42/42 | 160/160 | 1.33 / 1.34 |
| 4 (first job) | 830004 | 212.3 / 217.8 | not run | 42/42 | 320/320 | 2.29 / 2.27 |
| 4 (repeat job) | 830004 | 249.7 / 187.7 | not run | 42/42 | 320/320 | 2.29 / 2.28 |
| 6 (reported) | 1245006 | 737.5 / 877.8 | not run | 42/42 | 480/480 | 3.61 / 3.56 |

**HiPO vs IPX: what was compared.** N_y = 1 and 2 only, in both runs: PASS. Objective rel diff 0 to 3.1e-15 (limit 1e-9), builds max
rel diff <= 1.25e-14 (limit 1e-6), price hash equal. **N_y = 4 and 6: not compared** (no IPX job at those sizes in this workflow).
Their optimality rests on each HiPO run's own checks (C1 duality gap 1e-15 and 4e-15, C6 money closure, certificate rows, health),
and the N_y = 4 repeats give identical Z and price hash. The only HiPO/IPX number at N_y = 4 is the P35 probe (objective rel 1.5e-12,
DECISIONS 137; vertex not compared, C1-C9 not run). Closing it needs one IPX job at N_y = 4 (verdict.md estimates 55-70 min).

**Two record inconsistencies, not explained:** health is 42 rows here and 43 in the P35 probe; `verdict.md` (run 51698756876) prints
"C1-C9 11/11" in its single-run lines while its tables, `summary.csv` and the later run print 9/9. All listed rows pass in each.

**Myopic N_y = 4 alongside (IPX, `my.regret` off, run 51685381910):** 571 s myopic, 2,898 s rolling 2 (sum of window solves;
DECISIONS 136). These are different answers from the monolithic LP.

**Verdict: MET** (HiPO 188-250 s at N_y = 4 against 1,800 s; health and certificates pass). Open for the reviewer: accept HiPO = IPX
at N_y = 4 as not run, or run the IPX job; record the G8-10b closure in DECISIONS.md.

## F.2 F7-R-2: Q20 on storage-heavy and alternate-year cases

**Criterion:** "Q20 |R_FY,pk - C_fix,pk| / C_fix,pk <= 0.15 [P, Gate 7 value] judged on `_lcstor`, `_lcstor_1z` and the `_x`
alternate-year variant at (16, 4). No new feature this gate: on a fail, a diagnosis ... and a proposed remedy item for a later gate;
the DECISIONS 101(3) restrictions stay until all pass."

**Evidence:** `reports/drafts/g8-q20-diagnosis.md`; runs 51662232300 (alternate year), 51664712063 (judge and interval jobs);
DECISIONS 127.

| case | pk | C_fix $/MW-yr | R_FY $/MW-yr | (R - C)/C | verdict |
|---|---|---|---|---|---|
| `rts_gmlc_x_lcstor` | gas_ct | 129,762 | 102,041 | -0.2136 | FAIL |
| `rts_gmlc_x_lcstor_1z` | gas_ct | 129,762 | 102,054 | -0.2135 | FAIL |
| `rts_gmlc_x` alternate year | gas_ct | 129,762 | 155,861 | +0.2011 | FAIL |

The `_lcstor` pair uses the stored Gate 7 outputs (run 51564821965); health of X(16) and FY(16) passes on all three.

**Root cause (two different ones).** (a) `_lcstor` / `_1z`: the FY peaker rent is not unique at the X(16) fleet. One-sided values
on `_lcstor` are 141,638 (remove 1 MW) and 102,041 (add 1 MW) $/MW-yr; C_fix 129,762 lies between them. The gap sits in the
storage-discharging hours of one shoulder period; the run reports the lower end. (b) Alternate year: a real representative-period
miss, C_fix outside the FY interval: 7 VOLL hours in five FY blocks that X(16) sees only through a medoid period. In MW it is small:
the average value of the next 10 MW of CT is 130,783, about C_fix (about 10 MW of 2,132 MW, 0.5 %).

**Ruling (DECISIONS 127, coordinator under owner delegation):** not met; remedies (judge Q20 on the FY rent interval, report the
gap in MW, test larger `ts.shoulder` k / hours on the alternate year) are proposals for Gate 9 scoping. Nothing changed in the model
or the metric. **Restrictions that stay (DECISIONS 101(3)):** storage value per MW and scarcity revenue are not reported as results;
101(3) also lists per-zone VRE MW, tied in that entry to C6-1 X0 and F6-R-1 (this carry does not judge them).

**Verdict: NOT MET (documented).**

## F.3 F7-R-3: Q19 by tech, system level

**Criterion:** "Q19 for **candidate** storage judged per tech summed over zones: revenue per MW and cycles within 10 % (Gate 5b
value); existing storage stays per resource. Re-judged on `_lcstor` ... and every X-family case."

**Evidence:** job `judge` (159702231818) of run 51664712063, output of `scripts/g8/g810_judge.py q19`, copied below from the job log
(X-family artifacts of run 51544367252, `_lcstor` artifacts of run 51564821965); DECISIONS 127; verifier tests
`tests/test_g8_10_q19_by_tech.py` (20 pass, DECISIONS 132). The inputs are Gate 7 run outputs, not the F.4 refreshed baselines
(DECISIONS 124: those match the Gate 6 Z and MW by tech up to degenerate zone splits); Q19 by tech was not re-run on them.

| case | unit | level | rev/MW X | rev/MW X0 | rev rel | cycles X | cycles X0 | cycles rel | MW X / X0 | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| `rts_gmlc_x` | 313_storage_1 | resource | 129,099.46 | 129,402.99 | 0.0023 | 206.10 | 198.17 | 0.0400 | 50.0 / 50.0 | PASS |
| `rts_gmlc_x_ret` | 313_storage_1 | resource | 129,097.85 | 129,367.54 | 0.0021 | 206.10 | 197.97 | 0.0411 | 50.0 / 50.0 | PASS |
| `rts_gmlc_x_hgas` | 313_storage_1 | resource | 128,324.28 | 128,319.53 | 0.0000 | 77.52 | 80.39 | 0.0357 | 50.0 / 50.0 | PASS |
| `rts_gmlc_x_lcstor` | 313_storage_1 | resource | 93,879.65 | 93,727.07 | 0.0016 | 190.69 | 176.53 | 0.0802 | 50.0 / 50.0 | PASS |
| `rts_gmlc_x_lcstor` | battery_4h | tech | 110,464.45 | 110,464.45 | 0.0000 | 170.23 | 166.45 | 0.0227 | 382.0 / 387.4 | PASS |
| `rts_gmlc_x_green` | - | - | - | - | - | - | - | - | - | not judged (no storage) |
| `rts_gmlc_x_green_cp` | - | - | - | - | - | - | - | - | - | not judged (no storage) |
| `rts_gmlc_x_lcstor_1z` (outside the six X-family cases) | 313_storage_1 | resource | 93,585.64 | 93,727.43 | 0.0015 | 192.67 | 172.04 | 0.1199 | 50.0 / 50.0 | **FAIL** |
| `rts_gmlc_x_lcstor_1z` | battery_4h | tech | 110,464.45 | 110,464.45 | 0.0000 | 161.06 | 167.10 | 0.0362 | 382.0 / 387.4 | PASS |

**Verdict: MET** on `_lcstor` and every X-family case with storage. Reported: the copper-plate `_1z` variant fails on its existing
unit (cycles 12.0 % vs 10 %).

## F.4 F7-R-4: X-family FY baselines under presolve on

**Criterion:** "**first item** (non-feature, DECISIONS 90): all six X-family cases at (16, 4), FY and X0 re-solved with the
presolve-on default once; Q2/Q3/Q15/Q16/Q17r/Q18/Q20 recorded as the new accepted baselines with the degenerate zone split noted per
file; no other change in that commit."

**Evidence:** commit `12e59668` (`reports/gate5b-data/*.k4.*`, inventory, `reports/scoreboard/`); FY run 51661462166, X0/X0r run
51661476006, summary run 51679137961; DECISIONS 124 and 132. The commit touches only those report and scoreboard files.

| case | run_id | scoreboard rows | Q2 | Q15 | Q20 | M1.4 system |
|---|---|---|---|---|---|---|
| `rts_gmlc_x` | 2fb6d475b80f4c508575698ea963f5d2 | 229 | 2.472e-03 | 0.00352 | +0.0071 PASS | 0.003463 |
| `rts_gmlc_x_hgas` | fa3a99b9c98942e680d675436cf18371 | 229 | 3.938e-03 | 0.001897 | +0.0745 PASS | 0.002033 |
| `rts_gmlc_x_ret` | 76f8f179740a4b198e654736b3646391 | 229 | 2.300e-03 | 0.003198 | +0.0073 PASS | 0.003139 |
| `rts_gmlc_x_lcstor` | 01f05a6e15cc4b3d81f62ffd2ab27c09 | 229 | 2.632e-03 | 0.004172 | -0.2136 FAIL | 0.003631 |
| `rts_gmlc_x_green` | 9668ac80f3294d87b203754ff1a9df5a | 229 | 1.565e-04 | 0.004502 | -0.0058 PASS | 0.0002268 |
| `rts_gmlc_x_green_cp` | fb087c524bfa4b22bd30c5802804992b | 58 | 2.512e-04 | 0.0001701 | +0.0742 PASS | n/a |

**What moved (DECISIONS 124):** Q2, Q3, Q15, Q16, Q17r, Q18 pass on all six; Q20 passes on five and fails on `_lcstor` (carried to
F.2). Z and MW by tech equal the Gate 6 presolve-off baselines (rel <= 5e-11); five cases differ only by a degenerate zone split,
`_green_cp` is identical; `_lcstor` has an X0 baseline for the first time. The old presolve-off X(12) sections were dropped from the
files (kept in git history). Verifier tests: 94 pass, 8 seeded mutations caught (DECISIONS 132).

**Verdict: MET.**

## F.5 C7-P: C7-2 judge

**Criterion:** "the C7-2 judge (run 51566029986: N_y = 6 health, fitted b over {1,2,4,6} and {2,4,6}) recorded by prep P33 before the
Gate 8 review; b outside [0.95, 1.10] or an N_y = 6 health fail is a Gate 8 finding."

**Evidence:** `reports/drafts/g7-c72-judge.md`, on branch `prep` only (`17cd676` per DECISIONS 128; read at `prep` `0680957`); run
51566029986, judge job 159457776323.

| check | limit | value | result |
|---|---|---|---|
| b over {1,2,4,6} (log nnz on log N_y) | [0.95, 1.10] | 0.9634 | PASS (0.013 above the lower limit) |
| b over {2,4,6} | reported | 1.0002 | - |
| N_y = 6 health | pass | 28/28 | PASS |
| N_y = 6 peak RSS | reported | 1.79 GiB | within 5.0 |
| N_y = 6 solve (IPX) | reported | 9,402.7 s | - |

The one FAIL line of that judge (N_y = 4 solve 50.7 min) is F7-R-1 (F.1). **No Gate 8 finding. Verdict: MET.**
