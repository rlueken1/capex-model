# Gate 5 code-vs-spec trace: F-0.5 (`capex.ts`, `storage.inter_period`, `capex.scoreboard`, loader rules), block contract A1–A10

Item G5-9 (formulation lead, 2026-12-01, no subagents). Spec: `docs/formulation.md` F-0.5 (§0, §1.4 `net_of_btm`, §7.1,
§7.2, §7.4a.9, §8 hooks 6/7/10/13), `docs/data-schema.md` §2/§7, `docs/benchmarks.md` §2/§8, `docs/gates/gate-5.md` §5,
DECISIONS 63, 64, 68, 73. Code at `gate-5` head `9505bdc` (G5-8c, `FORMULATION_VERSION = F-0.5`); no `src/capex/` change in
this item. Checks I ran (scratchpad, not committed): the T6b linked-storage case (`tests/test_gate5_known_answers._t6b_case`,
365 days, remainder 2 days, `inter_period = all`) through `run_case`, `soc_chron.csv` row count per block; the same case with
`ts.forced.fuel_hub: no_such_hub`; the Gate 5 test files (§6). This closes the "block contract A1–A10" row that
`reports/gate-5-evidence.md` §5 deferred to G5-9.

**Bottom line.** No blocker. The LP rows of §7.2 (non-cyclic `st_soc`, envelopes, `st_link` with $(1-\sigma)^{h_j}$, the two
link limits, `st_emax` replaced), the dual conversions ($v=-y/w_p$, $V=-y$, $\rho^E=-y$ per real block), the aggregation
pipeline (blocks, features, forced periods, Ward/medoid with the stated tie rules, remainder assignment, weights, rescale,
fit report), the seven F-0.5 health checks and the scoreboard (exact $W_1$ by step-function merge, trimmed form, envelopes,
calendar reconstruction, daily-spread day counts, must-run watch) all implement the spec. Both blocks satisfy A1–A10 (§4).
Findings: **2 should-fix code items** (F5-1 remainder rows in `soc_chron.csv`, F5-2 an unknown `ts.forced.fuel_hub` silently
skips a forced period) and **1 nit** (F5-3 must-run tolerance) → one fix item **G5-9-fix1**; **7 spec clarifications**
(S-a…S-g) where the code is right and the spec text was silent or loose — applied to `formulation.md` in this commit as
F-0.5 amendment 1 (DECISIONS 78), no code change; **2 carries** to later gates (C-1 BLACKOUT sample value → Gate 9, C-2 NERC
holidays in the on-peak calendar → Gate 13). None changes a Gate 5 evidence number (RTS-GMLC 2020 has $r_y=0$, no linked
storage, no blackout hour).

## 1. Trace table (F-0.5 additions)
| Spec clause | Code | Result | Note |
|---|---|---|---|
| §7.1.11 every `ts.*` / `storage.inter_period` key is an F-0.5 input (DataError naming the key) | ts/config.py:108-113 | MATCH | `rep_kind = remainder` gated in ts/aggregate.py:157-160 |
| §7.1.11 sub-keys only with `ts.mode = clustered` | ts/config.py:119-121 | MATCH | |
| §7.1.11 values and defaults (`n_periods` 12, forced defaults, rescale on, `energy`, `flagged`) | ts/config.py:11-23, 101-147 | MATCH | DECISIONS 73(1) default 12 |
| §0 A1 switch in `capex.data.SWITCH_KEYS`, unknown key a load error | data.py:59, 203-205 | MATCH | |
| §7.1.1 input contract: J `full_block` periods w = 1, consecutive start dates, one trailing `remainder` iff $D_y\bmod3>0$, Σw = D/3, else `ts.source_not_full_year` | ts/source.py:74-116 | MATCH | |
| §7.1.1 remainder consumed by the aggregator, never an LP period | ts/aggregate.py:85-93, 131, 144 | MATCH | |
| §7.1.2 series per group; CF weights $\kappa$ (K0, else 1 over candidates); net load on the existing fleet | ts/source.py:131-138; ts/features.py:41-87 | MATCH | |
| §7.1.2 fuel = 3 daily prices at hour 24(d−1)+1 | ts/source.py:53-55; features.py:36-38 | MATCH | |
| §7.1.2 z-score over full blocks, drop if $s\le10^{-9}\max(1,\lvert\mu\rvert)$, scale $\sqrt{\omega_g\zeta/n_g}$ | ts/features.py:31-32, 109-120 | MATCH | ζ renormalised over surviving series: **S-c** |
| §7.1.2 zone weights `energy` / `equal`; column order group, zone, hour; hubs sorted | ts/features.py:69-87, 113-115 | MATCH | |
| §7.1.3 forced rules, ties earliest, reasons joined in table order, events = every overlapping full block, remainder-touching event a DataError | ts/forced.py:50-103 | MATCH | unknown `fuel_hub` id: **F5-2** |
| §7.1.3 `ts.too_many_forced` unless $k_c\ge1$ | ts/plan.py:57-59 | MATCH | extra DataError when $k_c>$ pool: **S-b** |
| §7.1.3 forced $w=1$ exactly, never rescaled, never gets the remainder | ts/plan.py:72; profiles.py:42-45 | MATCH | |
| §7.1.4 Ward via Lance–Williams on $\Delta=\tfrac12d^2$; tie → smallest (min A, min B); new id = min; distances without BLAS | ts/ward.py:7-40 | MATCH | row-major argmin over the strict upper triangle gives the lexicographic tie rule |
| §7.1.4 medoid = least summed squared distance, tie earliest; no seed | ts/ward.py:43-49; aggregate.py:74 | MATCH | |
| §7.1.5 periods ordered by representative block, ids `p001…`; `cluster_size_blocks` = full blocks mapped | ts/plan.py:65-71; aggregate.py:140-143 | MATCH | ids and T6a identity: **S-a** |
| §7.1.5 remainder → nearest non-forced period on truncated coordinates (`full_blocks`: any period) | ts/plan.py:34-51, 72 | MATCH | |
| §7.1.5 $w_p=\sum_{\mathrm{rep}(j)=p}\omega_j$ | ts/plan.py:77-79 | MATCH | |
| §7.1.5 period data = representative block; φ daily-constant | ts/profiles.py:26-30 | MATCH | |
| §7.1.6 $s_q=(T_q-F_q)/C_q$, snap 1e-12, $C=0\Rightarrow1$, clip A ≤ 1, residual reported | ts/profiles.py:33-79 | MATCH | fuel $T_q$ time-weighted (24 × daily sum) |
| §7.1.7 objective form unchanged; per-hour duals $/w_p$ | model.py:331-339 (costs × w); audit/duals.py:55 | MATCH | |
| §7.1.8 fit metrics (energy pre-rescale, peak/trough, W1 and quantile RMSE of the duration curve, ramp W1, profile NRMSE, corr_max_abs) | ts/fit.py:46-136; dist.py | MATCH | `_wcorr` guard as G5-8a |
| §7.1.9 outputs: `periods.csv`, `block_map.csv`, `ts_fit.csv`, `ts_rescale.csv`, `periods_meta.json` (config, features, μ, s, ζ, dropped, forced picks with values, linkage + SHA-256) | ts/aggregate.py:64-82; ts/outputs.py:13-24; run.py:95-96, 115-116 | MATCH | |
| §8.10 fingerprint: `ts` config with defaults, `storage.inter_period`, aggregation version, `seed: none`, SHA-256 of `periods.csv`/`block_map.csv` | ts/outputs.py:31-36; audit/fingerprint.py:83 | MATCH | SHA over the same `to_csv(index=False)` bytes that run.py writes |
| §7.2 linked set (`off` / `flagged` / `all`; none below F-0.5) | storage_link.py:25-29 | MATCH | |
| §7.2 columns `soc_hi` ≥ 0, `soc_lo` ≤ 0, `soc_b` ≥ 0, linked `soc` free; appended after network columns | model.py:130-167, 341-366 | MATCH | |
| §7.2 `st_soc` non-cyclic ($e_0\equiv0$) for linked storage | model.py:262-265, 276-280 | MATCH | |
| §7.2 `st_imax`/`st_imin`, `st_link` with $(1-\sigma)^{h_j}$ and year cyclic, `st_link_hi`, `st_link_lo` with $(1-\sigma)^{72}$; `st_emax` only for unlinked | model.py:146-147, 291-313, 389-396 | MATCH | |
| §7.2 network: no network coefficient; S2 rows read $v$ from `st_soc` | model.py:315-322; audit/loopsetter.py:107 | MATCH | T5g green |
| §7.2 duals: $v=-y/w_p$; $V=-y$; $\rho^E_{r,j}=-y^{hi}$, $R^E=\sum_j\rho^E$ | audit/duals.py:39-55; audit/economics.py:70-73; audit/link.py:56 | MATCH | |
| §7.2 outputs `storage_link.csv` (B, V, ρE, residual; + cycles/yr, hook 13) and `soc_chron.csv` | audit/link.py:41-61; run.py:97-98 | MATCH except remainder rows | **F5-1** |
| §8.13 `ts.weights` (identity, w ≥ 1, forced w = 1, w vs `block_map`) | audit/ts.py:35-46 | MATCH | tolerance 1e-9: **S-f** |
| §8.13 `ts.assignment` | audit/ts.py:49-61 | MATCH | |
| §8.13 `ts.data_copy` from the **source** tables (`case.tables` are the pre-aggregation tables, data.py:724-725) | audit/ts.py:64-97 | MATCH | uses the recorded $s_q$ (spec: "$s_q\times$ pre"); 1e-12 rel: **S-f** |
| §8.13 `ts.fit` warn thresholds | audit/ts.py:100-109 | MATCH | |
| §8.13 `storage.link_recompute` from case η, σ and unscaled primal, `audit_profile` thresholds | audit/link.py:64-78; storage_link.py:51-79; audit/report.py:144-151 | MATCH | |
| §8.13 `storage.link_bounds`, `storage.link_duals` (interior equality, sign at the bound, rel 1e-7) | audit/link.py:26-38, 76 | MATCH | |
| §8.13 `storage.soc_recompute` on the non-cyclic form for linked storage | audit/economics.py:156-165 | MATCH | |
| §7.1.10 C1 weighted sample, system = load-weighted, interval midpoint | scoreboard/sample.py:51-81 | MATCH | `INVESTMENT_MARGIN` counted as interval: **S-g**; BLACKOUT value: **C-1** |
| §7.1.10 C2 exact $W_1$ (union of breakpoints), trimmed [0, 0.95], envelopes, signed quantile errors, shares | dist.py:9-34; scoreboard/pdc.py:13-50; rows.py:69-85 | MATCH | |
| §7.1.10 C3 reconstruction on the real calendar, remainder counted once, `onpeak_mismatch_share` | scoreboard/calendar.py:26-61 | MATCH | holidays: **C-2** |
| §7.1.10 C4 $n_{p,k}$, Σ = D_y, M1.5 per real day's month | scoreboard/spreads.py:13-48 | MATCH | T6b checks Σ = 365 |
| §7.1.10 C5 M1.3 `info` | not computed | OK | needs actual LMPs (Gate 13+); `info` only |
| §7.1.10 C6 period-selection check | `gate5-fullyear.yml` FY + `scoreboard.run(reference_dir=…)` | MATCH | |
| §7.1.10 C7 files outside `outputs/<run_id>/`, `curve_basis`, `lmp_components` | scoreboard/__init__.py:20-40; rows.py:16-32 | MATCH | |
| §7.1.10 must-run watch (π ≤ $0.01 hours; share and energy below Pmin incl. g = 0) | scoreboard/mustrun.py | MATCH | tolerance source: **F5-3** |
| §1.4 / data-schema §2 `net_of_btm` boolean, RTPV clash a DataError, every version | data.py:283-294, 711 | MATCH | DECISIONS 68 |
| §7.4a.9 loader accepts F-0.5; `FORMULATION_VERSION` F-0.5 | capex/__init__.py; G5-8c | MATCH | |

## 2. Findings → fix item G5-9-fix1 (should-fix, not blockers)
**F5-1 `soc_chron.csv` and `storage.link_bounds` include hours past $h_r$ of the remainder block.** `link_report` builds
$e^{chr}$ as (L, J̄, 72) for every block (audit/link.py:71-77, storage_link.py:76-79). Observed on the T6b case: block 122
($h_r=48$) has 72 rows, so the file has 8,784 rows per resource for an 8,760-hour year. Hours 49–72 of that block are not
real hours (they belong to the representative period, not the calendar). The LP is right (`st_link` reads $e$ at $h_j$),
the bounds check cannot fail spuriously (the envelopes bound those hours too), and RTS-GMLC 2020 has no remainder, so no
evidence number changes. It matters once a 365-day year with linked storage runs (Gate 5b expansion cases, PJM 2022–2024).
Fix: $e^{chr}_{r,j,t}$ for $t\le h_j$ only, in both the table and the bounds check (§7.2 text made explicit, S-d).

**F5-2 An unknown `ts.forced.fuel_hub` silently drops the `max_fuel_price` forced period.** ts/forced.py:79-83 treats a hub
id with no `fuel_prices` rows like a dropped constant series (info `ts.forced_skipped` in `periods_meta.json` only).
Observed: `ts.forced.fuel_hub: no_such_hub` loads and runs with one forced period fewer. A1 says unknown values are load
errors; a typo here changes the periods without any health signal. Fix: DataError when the given hub has no `fuel_prices`
rows or no mapped thermal unit; the info stays for a real hub whose series was dropped as constant (§7.1.3 made explicit).

**F5-3 (nit) Must-run watch uses the default `tol_q`, not the case's.** scoreboard/mustrun.py:248 passes
`Tolerances().tol_q_abs_mw`; a case that overrides `tolerances` gets a different below-Pmin count than its own audit.
Fix: read the case tolerances from `case.yaml` (the scoreboard already reads the case for `x_pmin_mw`).

## 3. Spec clarifications applied here (F-0.5 amendment 1, DECISIONS 78; code unchanged)
- **S-a** (§7.1.5): clustered period ids are `p001…` in representative-block order. The T6a identity therefore needs the
  source to name its full-block periods `p001…pJ` (every F-0.5 case does; `rts_gmlc`, T6_*). Stated as part of the identity.
- **S-b** (§7.1.3): $k_c>|\text{pool}|$ (more periods than blocks) is a DataError, as the code does.
- **S-c** (§7.1.2): zone weights ζ are renormalised over the group's surviving (not dropped) series.
- **S-d** (§7.2): $e^{chr}$ is defined for $t\le h_j$ (the remainder block has $h_r$ hours); outputs and `link_bounds` use
  those hours only (F5-1 brings the code in line).
- **S-e** (§7.1.11): the F-0.5 `full_blocks` identity holds "apart from the hook-13 files **and the `ts` family rows of
  `health.csv`/`health_report.md`**" — the code adds those rows for every F-0.5 case, which the old sentence did not allow.
  On a non-block period set (`single`, window) the trivial `block_map` has one row per period, so `storage.inter_period`
  links those periods in listed order (cyclic); allowed, and equal to cyclic storage with a free start level for one period.
- **S-f** (§8.13): "exactly" / "bit-for-bit" are checked at the stated tolerances: forced $w_p=1$ within 1e-9, data copy
  within 1e-12 relative (both are 0 in practice: ω = 1 sums and identical float products).
- **S-g** (§7.1.10 C2): every `CAPACITY_RENT` hour is an interval hour, whether its sub-tag is `DEGENERATE` or
  `INVESTMENT_MARGIN`; a `dcpf` loop hour with a non-unique case is also `DEGENERATE` (§7.4a.7).

## 4. Block contract A1–A10
| Item | `ts.*` (§7.1) | `storage.inter_period` (§7.2) |
|---|---|---|
| A1 switch | MATCH: `ts.mode` default `full_blocks`; sub-keys gated; values checked (config.py) | MATCH: default `flagged` (accepted deviation, §0); off below F-0.5 |
| A2 inputs | MATCH: no new table; reads the full-year source; `block_map.csv` is an output; off ⇒ trivial record, source tables unchanged | MATCH: `resources.long_duration` only |
| A3 variables | MATCH: none | MATCH: `soc_hi`, `soc_lo`, `soc_b` after block-0 and network columns |
| A4 rows | MATCH: none (declared replacement of period data) | MATCH: five families with W as declared; `st_emax`/cyclic `st_soc` replaced for linked storage only |
| A5 objective | MATCH: weights only | MATCH: none |
| A6 duals | MATCH: §3 conversions with the new $w_p$ | MATCH: §7.2 table (duals.py, economics.py, link.py) |
| A7 health | MATCH: `ts.weights`, `ts.assignment`, `ts.data_copy` (from the source case), `ts.fit` | MATCH: `link_recompute` (case data, profile), `link_bounds`, `link_duals` |
| A8 price-setter | MATCH: no hourly class; shares $w_p$-weighted | MATCH: no hourly class; STORAGE_* and S2 rows use linked $v$ |
| A9 audit/outputs/mutation | MATCH: hook 13 files; M12, M13′, M15, M17 in tests/test_gate5_mutations.py | MATCH: hook 6 additions; M11, M14 in the same file |
| A10 ablation identity | MATCH: T6a; `full_blocks` = Gate 4 (R0c = R4-F, G5-8; goldens T1–T4/pjm5 per G5-8c) | MATCH: T5d (`off` = Gate 1 storage); `flagged` without a flagged resource = `off` |

Performance-ledger and complexity-ledger rows for both switches exist (G5-8, `reports/complexity-ledger.md`).

## 5. Carries (not Gate 5 work)
- **C-1 → Gate 9 (ORDC).** §7.1.10 C2 says a `BLACKOUT` hour enters the sample at VOLL; scoreboard/sample.py uses the
  hour's LMP (VOLL + μ^use, can exceed VOLL) because the price-setter writes no interval for it. Affects only the upper
  tail, which is `baseline` until Gate 9; no Gate 5 run has a blackout hour. Fix with the Gate 9 scarcity-price rework.
- **C-2 → Gate 13 (first PJM data).** benchmarks §2 on-peak excludes NERC holidays; scoreboard/calendar.py has no holiday
  calendar (correct for RTS-GMLC, which the spec says uses no holidays). Add a cited NERC holiday list before any PJM
  M1.1/M1.2/M3.1 row is scored.

## 6. Test run
Gate 5 test files on `gate-5` head (`test_gate5_known_answers`, `test_gate5_mutations`, `test_gate5_carry`, `test_g5pdc`,
`test_gate5_wcorr`): **142 passed** (185 s, Python 3.13 locally). CI on push is the judge (Python 3.12).

## 7. Fix items (for PLAN.md)
- **G5-9-fix1** Builder [Sonnet] + verifier subagent [Sonnet] (tests from this trace and the amended spec, not from the
  builder's code), branch `gate-5`: F5-1 ($e^{chr}$ and `link_bounds` for $t\le h_j$), F5-2 (DataError for an unknown
  `ts.forced.fuel_hub`), F5-3 (case `tol_q` in the must-run watch). Case: new `cases/T6_365day_ld` (copy of `T6_365day` plus
  one `long_duration` storage, `storage.inter_period: all`) so the Model results tab shows a remainder year with linked
  storage. Canonical outputs of every existing case stay identical (none has a remainder with linked storage). pytest + CI
  green; dashboard export (`src/capex/` and `cases/` change).
