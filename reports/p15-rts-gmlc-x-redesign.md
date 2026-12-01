# P15: rts_gmlc_x redesign (case data only)

Date 2026-12-01, branch `prep`. Internal-use test system (DECISIONS 34); every number is illustrative.

## What changed and why
Before: X0 peak 9,421 MW vs 14,550 MW installed, max LMP $33.83/MWh, so no candidate earned rent (gate-5-evidence §8, gate-5-review).
The generator `scripts/convert_rts_gmlc.py` (`write_x_case`) now produces, deterministically:

| Change | Value | Assumptions row | Method / confidence |
|---|---|---|---|
| Load shape growth | x 1.15 (kept, DECISIONS 63(5)) | X1 | assumed / low |
| Flat large-load block | +2,500 MW at 100 % load factor, split over zones by mean load | X7 | assumed / low |
| Retirements | all oil steam (U12 class, 7 units) and all coal steam below 350 MW (U76, U155; 14 units): 21 units, 1,701 MW in total, removed from resources, provenance cells and availability_meta | X8 | assumed / low |
| Gas price | unchanged, rts_gas 3.89 $/MMBtu (shared table) | X9 | observed (RTS) / medium |

Result: peak 11,921 MW (published RTS 8,192), existing fleet 12,849 MW instead of 14,550 MW (21 units, 1,701 MW retired, listed in X8).
The case.yaml description, `README.md`, `assumptions.csv` (X1 reworded, X7-X9 new), `load_meta.csv` basis and
`data/common/sources.csv` row `rts_gmlc_x_assumed` (plus its mirror in `docs/data-sources.md`) were updated. Candidate rows and costs are unchanged.
`cases/rts_gmlc` is byte-identical (`git diff --stat cases/rts_gmlc` empty).

## Sources, honestly stated
- Load growth: PJM 2025 long-term load forecast (data-centre driven, flat load adds energy as well as peak). Magnitude "same order, scaled to the RTS system" and **recalled, not looked up** in this workspace (no network). Hence assumed / low, not derived.
- Retirements: RTS-GMLC publishes no unit ages (gen.csv has none). Selection by size class and fuel (smallest steam units belong to the oldest RTS-96 classes), in the direction of EIA-860 planned coal/steam retirements and PJM deactivations (not looked up). A design choice, assumed / low.
- Needs owner (optional): EIA-860 planned retirements for PJM steam units and the PJM 2025 forecast tables, to replace the recalled magnitudes.

## X(12) result (local, `scripts/gate5_fullyear.py solve X --n 12`, HiGHS 1.16.0, valid run)
Z_inv = 398.1 M$/yr (Z_use 32.6 M, Z_var 1,232.7 M, total 1,663.4 M). Solve wall time 33 s, peak RSS 505 MB.

Built MW (new_mw), none elsewhere (battery, LDES, wind, PV all 0):

| Tech | r1 | r2 | r3 | Total |
|---|---|---|---|---|
| gas CC | 975 | 0 | 0 | 975 |
| gas CT | 755 | 0 | 1,118 | 1,873 |

Unserved energy 3,257 MWh (r1 506, r2 1,303, r3 1,448) in 12 weighted VOLL hours (r1 3, r2 4, r3 5), against 8,784 h.
LMP: max $10,000/MWh (VOLL), min $26.8, demand-weighted mean about $53 (r1 54.1, r2 54.7, r3 50.6); 123 weighted zone-hours above $100.
The reduced costs show wind and PV still about $41-77k/MW-yr short of annualised cost (r1 wind 50.8k, r1 PV 51.6k, r3 wind 77k); batteries and LDES sit at zero build with zero reduced cost (non-unique).
Earlier iterations (energy only in the log): load x 1.30 with moderate retirements built CTs only (863 MW); adding the 1,500 MW flat block put CC at break-even (reduced cost 9 $/MW-yr); 2,500 MW tipped it into the build.

## Top finding
With the gas price fixed at the RTS 3.89 $/MMBtu, scarcity hours and coal/oil retirements make gas CT and CC pay (1.9 GW CT, 1.0 GW CC) but wind and PV remain about 30 % short of their cost, so a renewable-building case needs a higher gas price, a case-local fuel table or credits (none in this model).

## Tests
See the session's summary: the run touching `rts_gmlc_x` in `tests/` is `tests/test_gate5_comparison.py` (its X0 / X(n*) / FY cases are xfail until the Actions artifacts exist; it pins no sha, count or number of the old case).
Unrelated to this change: `tests/test_g4_pjm5_golden.py::test_pjm5_canonical_outputs_identical_to_gate3_golden[angle]` failed in this environment (PJM5 golden, no relation to rts_gmlc_x).
Generator drift, pre-existing: running the unmodified generator also rewrites `cases/rts_gmlc_nodal*/assumptions.csv` and `provenance_cells.csv` (not reproduced byte-for-byte on this checkout). Those were restored with `git checkout`; the owner should know the nodal cases do not regenerate identically.

## Needs owner
- Re-dispatch `gate5-fullyear.yml` on the redesigned case (about 1 h): X0 (full chronology), the X(n) sweep and FY(n*) for rts_gmlc_x, then the scoreboard, because every earlier X0 / X(n) artifact belongs to the old case. The regenerated case.yaml pins differ (load, resources, load_meta).
- Optional: EIA-860 retirement list and PJM 2025 load forecast tables to replace the recalled magnitudes (X7, X8); NREL ATB file for candidate costs (X2, unchanged).
