# cases/pjm_scale_synth_y1

**SYNTHETIC DATA. Every value is `assumed`; nothing here describes the real PJM system.** Use only for size, health and solve-time tests (gate-7.md section 4 C7-2), never for results about PJM.

Written by `scripts/gen_pjm_scale_synth.py --years 1` (seed 7702); do not edit by hand.

- 20 zones (ring plus 6 chords, transport links); zonal peaks sum to 150 GW.
- 60 thermal clusters: 40 existing (nuclear, coal, gas CC, gas CT; 2 per zone) and 20 gas candidates (1 per zone, CC and CT alternating).
- Per zone one wind, one solar and one 4-h battery candidate (finite build limits; gas unlimited).
- 16 representative 3-day periods given directly with weights (no clustering step).
- Solver: HiGHS `hipo` (interior point) with crossover, set in case.yaml; needs the pinned `highspy-extras`. The default simplex exceeds 5 min at N_y = 1; `ipx` takes over 30 min at N_y = 4.
- Model years 2025; load +1.5 %/yr; existing fleet flat; ra.prm on.

Provenance: source_id `pjm_scale_synth_assumed`, confidence low; see the `basis` columns and `assumptions.csv`. N_y = 2, 4, 6 are generated in GitHub Actions only and are not committed.
