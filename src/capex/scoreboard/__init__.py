"""Scoreboard (formulation 7.1.10 C1-C7, benchmarks section 8): the weighted rep-period PDC, monthly means, daily spreads and the
must-run watch of one run, from its audit outputs only. One function, `run`, writes `pdc.csv`, `daily_spread.csv`,
`must_run_watch.csv` and `scoreboard.csv` under `dest` (outside the run's canonical outputs)."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .calendar import reconstruct
from .mustrun import must_run_watch
from .pdc import pdc_metrics
from .rows import COLUMNS, build, gate_meta, pdc_table, run_meta
from .sample import read_sample
from .spreads import spread_table

__all__ = ["pdc_metrics", "run"]


def run(run_dir: str | Path, dest: str | Path, reference_dir: str | Path | None = None, case_dir: str | Path | None = None,
        gate: str | None = None) -> dict:
    """Score `run_dir` (an F-0.5 run: `periods.csv`, `block_map.csv`, `zone_hourly.csv`, ...). `reference_dir` is a reference run
    (R0, X0, FY: its own weights) for the distance metrics; `case_dir` supplies `x_pmin_mw` for the must-run watch.
    Returns `onpeak_mismatch_share`, `monthly` (location, month, block, value, n_obs, degenerate_midpoint), the C2 metric dict
    per location (`pdc`, empty without a reference) and the scoreboard `rows`. `gate` (e.g. `5b`) fills the `gate` column and,
    with a `reference_dir`, `ref_source_id` / `ref_vintage` (forward note A); without it those columns stay empty."""
    run_dir, dest = Path(run_dir), Path(dest)
    sample = read_sample(run_dir)
    hours = reconstruct(sample)
    ref = None
    if reference_dir is not None:
        ref_sample = read_sample(Path(reference_dir))
        ref = (ref_sample, reconstruct(ref_sample))
    meta = run_meta(run_dir) | ({} if gate is None else gate_meta(gate, None if reference_dir is None else Path(reference_dir)))
    rows, metrics, monthly = build(sample, hours, meta, ref)
    dest.mkdir(parents=True, exist_ok=True)
    pdc_table(sample, ref[0] if ref else None).to_csv(dest / "pdc.csv", index=False)
    pd.concat([spread_table(sample, loc) for loc in sample.prices], ignore_index=True).to_csv(dest / "daily_spread.csv", index=False)
    must_run_watch(run_dir, sample, None if case_dir is None else Path(case_dir)).to_csv(dest / "must_run_watch.csv", index=False)
    table = pd.DataFrame(rows.rows, columns=COLUMNS)
    table.to_csv(dest / "scoreboard.csv", index=False)
    mismatch = table.loc[table["metric_id"] == "M1.1.onpeak_mismatch_share", "value"].iloc[0]
    return {"onpeak_mismatch_share": float(mismatch), "monthly": monthly, "pdc": metrics, "rows": table}
