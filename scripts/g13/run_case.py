#!/usr/bin/env python3
"""Gate 13, G13-6 (criterion C13-2): full-year fixed-fleet run of `cases/pjm_dom_2023` with the model as it stands.

`python -m capex run`, with the solve handed to the Gate 9 block solver (scripts/g9/blocks.py, DECISIONS 162): the case has
no linked storage and no builds, so its 122 blocks are independent LPs and the stitched solution is the monolithic optimum.
If the LP does not separate the block solver solves it whole. One flushed log line per stage and one for the solve record.

Usage: python scripts/g13/run_case.py <case_dir> <out_dir> [jobs]
"""
from __future__ import annotations

import json
import sys
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "g9"))
import blocks  # noqa: E402


class LoggedSolver(blocks.BlockSolver):
    def solve(self, lp):
        sol = super().solve(lp)
        print("G13 SOLVE " + json.dumps(self.record, default=str), flush=True)
        return sol


def main(argv: list[str]) -> int:
    from capex import cli, perf, run
    case_dir, out_dir = argv[0], argv[1]
    jobs = int(argv[2]) if len(argv) > 2 else blocks.cores()
    run.make_solver = lambda config, warm=None: LoggedSolver(config, "auto", jobs, warm)
    original = perf.Stages.stage

    @contextmanager
    def marked(self, name):
        print(f"G13 STAGE {name}", flush=True)
        with original(self, name):
            yield

    perf.Stages.stage = marked
    return cli.main(["run", case_dir, "--out", out_dir])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
