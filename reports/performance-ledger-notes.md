# Performance ledger — hand tables and notes

Moved here from `reports/performance-ledger.md` by G6-9b (C6-2, 2026-12-20) so that `capex.ledger.read_ledger` parses the
machine table (it read every `| ` line, so the Gate 5 hand table broke it, and `write_ledger` dropped this text on rewrite).
The machine-written table stays in `reports/performance-ledger.md`; hand-written rows and notes go here.

Not in the table (the writer drops free text on rewrite; values in `reports/gate-4-evidence.md` section 9): R4-F on GitHub Actions (run 46095301368): rts_gmlc wall 169 s, solve 148.4 s, 2,725 MB; rts_gmlc_px wall 174 s, solve 151 s, 2,292 MB. R4-NF (rts_gmlc_nodal, dcpf): did not finish within the 30-min job limit (run 46095301368); owner question open. Window and R4-F rows above are the local 2-cpu sandbox; previous-gate columns empty (no RTS run before Gate 4).

T1–T4 and pjm5 rows (G4-7-fix3, F4-4; median of 7 solves, each row in its own process, local 2-cpu sandbox, 2026-11-28): T1, T2a, T2b, T2c, T3a, T3b, T4 previous gate s = n/a (not measured at Gate 3); size identity holds against the golden LP shapes (`tests/golden/gate2/<case>/conditioning.json` rows/cols/nnz, all 7 equal). pjm5 previous gate s from gate-3-evidence section 8: transport 3.2 ms (720 x 1,157, nnz 2,304), dcpf angle 11.5 ms (1,224 x 1,517, nnz 3,672), dcpf ptdf 4.4 ms (864 x 1,157, nnz 4,896); all three sizes identical to Gate 3 (angle/ptdf also equal `tests/golden/gate3/pjm5bus/{angle,ptdf}/conditioning.json`), time ratios 1.15 / 1.00 / 0.90, all within the README rule (size identical, time <= 2x). Run labels: pjm5-transport = `tx.model: transport`; pjm5-dcpf = case default (angle); pjm5-ptdf = `tx.dcpf_form: ptdf`, `tx.ref_bus: A`. Sub-millisecond times are noise-dominated. Checked by `tests/test_g4_ledger_rows.py`.

Gate 5 rows (G5-10 PM, 2026-12-01, from `reports/gate-5-evidence.md` §1, §4, §16; free text because the `capex ledger` writer drops hand rows on rewrite). Sizes are deterministic; CI = Actions run 46284648516 (ubuntu-24.04, HiGHS 1.16.0, Python 3.12) solve s / wall s / RSS MB; local = 2-cpu sandbox (Python 3.13).

| case | run | rows | cols | nnz | CI solve / wall / RSS | local solve / wall / RSS | budget [P] | note |
|---|---|---|---|---|---|---|---|---|
| rts_gmlc | R0 (full_blocks, inter_period all) | 1,414,590 | 1,441,098 | 3,993,883 | 124 / 135 / 2,382 | 323 / 346 / 2,413 (concurrent with X0) | ≤ 5 min: pass | +0.65% rows vs R0c |
| rts_gmlc | R0c (= Gate 4 R4-F) | 1,405,440 | 1,440,732 | 3,975,461 | 198 / 218 / 2,729 | 221 / n.m. / n.m. | — | size = R4-F; time 1.3x R4-F (148 s) |
| rts_gmlc | C12 (n\*) | 138,240 | 141,852 | 390,708 | 3 / 8 / 415 | 5.2 / 10.4 / 474 | ≤ 60 s: pass | 10.2x fewer rows than R0 |
| rts_gmlc_x | X0 | 1,724,238 | 1,698,053 | 4,958,769 | 1,194 / 1,218 / 3,316 | 1,483 / 1,508 / 3,341 | ≤ 60 min: pass | no thermal aggregation needed |
| rts_gmlc_x | X12 (n\*) | 166,998 | 167,369 | 482,925 | 11 / 15 / 469 | 16.1 / 21.5 / 534 | ≤ 60 s: pass | |
| rts_gmlc_x | FY16 / FY12 | 1,414,590 | 1,441,098 | 3,993,883 | 219 / 233 / 2,782 (FY16) | 306 / 327 / 2,770; 375 / 399 / 2,771 | — | no builds, so FY fleet = X0 fleet |
| rts_gmlc_nodal | RS (window, dcpf, linked) | 126,735 | 152,811 | 404,617 | CI light job green | 36 / 41 / 407 | — | vs R4-NS 30.1 s (1.2x) |

Sweep (CI solve s, C / X): n = 4: 1 / 3; 8: 2 / 7; 12: 3 / 11; 16: 5 / 15; 24: 13 / 38; 32: 19 / 63; 48: 33 / 129; 61: 47 / 164. Rows grow ~linearly in n (C 46 k to 703 k, X 56 k to 844 k). T1–T4 and pjm5: sizes identical to the Gate 4 rows above, solve ratios 0.74–1.50 (≤ 2x).

Gate 6 rows (G6-9b, 2026-12-20): the Gate 5b §8 runtime study (C6-3: machines, solver matrix, scaling fits, targets, build-range
timing before/after C6-1) is in `reports/gate6-data/c63-runtime.md` and summarised in `reports/gate-6-evidence.md` Part C.2. Sizes of the
`rep`/`tr`/`pre15` certificate runs (Actions run 50520549589): same table there.

Gate 7 rows (G7-10b, 2026-12-24): `G7-single16`, `G7-C71-my` (N = 4) and `G7-C71-prm` (`ra.prm` on) are one sample each from Actions
run 51544367252 (judge: `reports/gate-7-evidence.md` section C). Peak RSS in GiB: 0.50 / 1.37 / 1.36 (D7-6 target 5.0, warn 4.0).

| case | run (Gate 7) | rows / cols / nnz | solve s | peak RSS GiB | note |
|---|---|---|---|---|---|
| rts_gmlc_x_tr4 | D7-1 presolve on vs off | unchanged | 177.6 vs 107.4 (median of 3) | n.m. | 1.65x: finding F-D71-1 |
| rts_gmlc_x_tr8 | D7-1 presolve on vs off | unchanged | 709.6 vs 523.1 (1 sample) | n.m. | 1.36x: finding F-D71-1 |
| pjm_scale_synth_y1, y2, y4, y6 | C7-2 stress, IPM + crossover | pending run 51566029986 | pending run 51566029986 | pending run 51566029986 | simplex and presolve-off at N_y = 1, 2 in the same run |

Gate 8 rows (G8-10, 2026-12-24, F7-R-1 stress study; Actions run 51662232300, judge run 51670715322): `G8-F7R1-y4_*` are one
`capex run` each of `pjm_scale_synth` N_y = 4 under one HiGHS option set (F-0.6 keys only); previous gate s = the Gate 7
C7-2 solve (3040 s). No option set meets the 30-min bar: 2554–3719 s, health pass and 9/9 build-certificate rows on every
one, same Z (389,723,477,830). The same LP and option set took 1981 s in the profile job and 3040–3257 s in two `capex run`
jobs, so runner-to-runner spread (CPU model, neighbours) is about ±25 % and larger than any option effect measured.
`ipm_optimality_tolerance` does not change the IPM iteration count (117) with crossover on. IPM profile (one HiGHS solve
with the log kept, `scripts/g8/g810_profile.py`; timing records, not ledger rows):

| N_y | CPU | nnz | presolved nnz | IPX dense columns | IPM iterations | s / iteration | s / iteration by quarter of the iterations | crossover s | total s |
|---|---|---|---|---|---|---|---|---|---|
| 1 | EPYC 7763 | 669,257 | 551,243 | 80 | 89 | 1.48 | 1.1, 2.4, 1.3, 1.0 | 0.27 | 131.9 |
| 2 | EPYC 7763 | 1,246,854 | 1.103 M | 180 | 107 | 6.45 | 3.9, 13.7, 5.2, 2.9 | 0.65 | 690.7 |
| 4 | EPYC 9V45 | 2,494,068 | 2.206 M | 380 | 117 | 16.91 | 8.1, 47.6, 7.9, 4.3 | 1.18 | 1,981 |

Exponents of N_y over {1, 2, 4}: nnz 0.95, IPM iterations 0.20, seconds per iteration 1.76, total 1.95. Crossover is under
0.3 % of the solve at every N_y. Presolve off (N_y 1, 2): 194.4 s and 743.9 s, slower than presolve on.
IPM with crossover off (timing record, no basis, health rows `skipped: no basis`): 4940 s on a Xeon 8370C, 116 iterations.
Simplex at N_y = 4: dual SIP with 4 threads 5171 s (802,179 iterations, health pass); serial dual, dual PAMI (4 threads),
primal and the 1e-7 feasibility variants were still running past 100 min when G8-10 reported (run 51662232300, 170-min cap).

Gate 8 rows (G8-8 part A, 2026-12-24, C8-1 foresight; Actions run 51685381910, `gate8-c81.yml`, judge `scripts/g8/c81_judge.py`):
`G8-C81-*` are one `capex run` each at `bca7fe1`. For a `myopic` / `rolling2` row the size is the largest window LP and solve s is
the sum of the window solves (per window: `reports/gate8-data/c81/judge_*_run51685381910.md` section 4); peak RSS is the whole
run (wait4), which for the RTS rows includes the PF and evaluation LPs of `my.regret = on`. Previous gate s = the Gate 7 C7-1
solve of the same case (264.6 s, 96.97 s) or the Gate 7 C7-2 monolithic N_y = 4 solve (3040 s); every job ran on a different
CPU model, one sample each, so the ratios carry the +-25 % runner spread and are no speed claim. `pjm_scale_synth` N_y = 4 with
`my.regret = off` (timing only, F7-R-1 companion, DECISIONS 127(1)): myopic 571 s = 9.5 min (windows 176, 131, 128, 135 s; IPM
77-95 iterations each), rolling k = 2 2898 s = 48.3 min (windows 950, 955, 992 s at N_y = 2 size, IPM 102-109 iterations).
A rolling window of two model years costs about 7x a one-year window (N_y^2.8 on this pair, CPUs differ), so rolling 2 is no faster
than the monolithic LP here and is over the 30-min bar; myopic is under it. These chains give a different answer from the
monolithic perfect-foresight LP and do not meet F7-R-1. Health pass, 9/9 build-certificate rows in every window, `my.chain`
leg (iv) and `my.regret_sign` `skipped` as the spec requires.

Gate 8 rows (G8-8 part B, 2026-12-25, C8-2 per-year periods and `my.eoh`; Actions runs 51698463071 (X0^my), 51698784877 (X(16), evaluation,
`my.eoh`), 51701642397 (decomposition reference); `gate8-c82.yml`, judge `scripts/g8/c82_judge.py`, output
`reports/gate8-data/c82/judge_run51711114785.md`): `G8-C82-*` are one sample each on different CPU models, so no speed claim. `*-X16` =
one `capex run` at (16, 4); previous gate s for `rts_gmlc_x_my` = the G8-C81 `perfect` solve (231.3 s, same LP). `*-EV` = the Q16
evaluation, four full-chronology year LPs with every build fixed: size is one year LP, solve s the sum of the four, peak RSS the whole
process. `*-X0-ipx` / `*-X0-hipo` = the monolithic X0^my (`full_blocks`, all years, presolve on, interior point + crossover; HiPO from
`highspy-extras==1.16.0`): 5243 s vs 2236 s on `rts_gmlc_x_my_shift_1z`, same vertex, **peak RSS 9.5 and 10.3 GiB, above the 5.0 GiB
budget** (DECISIONS 102(10)). `*-X0-benders` = the verifier's decomposition reference (`scripts/g8/c82_benders.py`, cutting planes over the
build columns, four warm-started year LPs in parallel): size is one year LP, solve s the whole run (17 / 27 / 24 iterations, gap <= 6.8e-7),
memory not measured (four processes of about 2.5-3 GiB by the `*-EV` rows). The three-zone monolithic X0^my jobs (6.16 M rows) were
still running when these rows were written.
