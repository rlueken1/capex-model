# cases/rts_gmlc_x_pre15 — pre-P15 negative control (G6-9a, C6-9)

`rts_gmlc_x` as it was before the P15 redesign (git `c1ccc5b`, G5-3), restored from git history so the gate-5b.md section 2
**negative control** can run on today's code: this case must build nothing — $Z^{inv}=0$ and every candidate's rent ≤ its
annualised cost (reduced cost ≥ 0, certificate C3 / `build.bound_rent`). Test system, internal use only (DECISIONS 34).

- **Restored byte-identical** from `c1ccc5b:cases/rts_gmlc_x/`: `load.csv` (`rts_gmlc` load × 1.15 only, no 2,500 MW flat
  block), `load_meta.csv`, `resources.csv` (the full fleet incl. the 21 small oil/coal steam units P15 retired, 1,701 MW; same
  17 candidates and costs as today), `provenance_cells.csv`, `assumptions.csv` (+ row N1 recording the restore).
- **Shared, hash-pinned:** finance and availability from `../rts_gmlc_x`; periods, zones, links, fuel tables from `../rts_gmlc`.
- **Only differences from the G5-3 `case.yaml`:** `case_id`, description, `formulation_version: F-0.7` (so today's certificates
  run; `switches` stay empty = feature defaults, `ts.shoulder` off) and the table paths.
- **Runs:** X(12) locally and on the results tab (override in `scripts/dashboard_cases.yaml`); X(12) and X0 (full chronology)
  on Actions, `gate5b-expansion.yml` `part=cert`, checked by `scripts/gate5b/g6_negctl.py`. Tests: `tests/test_g6_9a_pre15.py`.
- Build variables are continuous (DECISIONS 77). Every result here is illustrative (stylised candidate costs, see `rts_gmlc_x`).
