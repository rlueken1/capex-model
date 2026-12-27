"""G8-8 part A runner (gate-8.md section 5 C8-1): `scripts/gate5b_run.py` with F-0.9 staging for the foresight switches.

  run CASE --label L --out DIR [--switch K=V ...] [--option K=V ...]     as gate5b_run.py run; when a `my.foresight*` or `my.regret`
        switch is overridden the staged copy gets `formulation_version: F-0.9` (formulation 7.0.11 item 11: those values need an
        F-0.9 case; with `my.eoh = truncate` an F-0.9 case has the same LP as the F-0.8 case, 7.0.5). No other change to the case.
  slim RUN_DIR      keep the small files of a timing run: top level and every windows/<w>/ keep run.json, health.csv, the build
        certificates, builds/capacity, objective and the foresight tables; dispatch, duals and price tables are dropped.

Only `python -m capex run` is called (through gate5b_run); nothing under src/capex/ is changed.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gate5b_run  # noqa: E402

F09_KEYS = ("my.foresight", "my.foresight_window", "my.regret")
KEEP = (*gate5b_run.SLIM_KEEP, "builds.csv", "capacity_by_year.csv", "capacity_price.csv", "pv_cost_by_year.csv", "foresight_chain.csv",
        "regret.csv", "unrecovered.csv", "unrecovered_summary.csv", "stranded.csv", "price_setter_summary.csv", "health_report.md")
_stage = gate5b_run.stage_case


def stage_case(case, label, switches, options, dest, fixed_fleet):
    case_dir = _stage(case, label, switches, options, dest, fixed_fleet)
    if any(k in switches for k in F09_KEYS):
        path = case_dir / "case.yaml"
        cfg = yaml.safe_load(path.read_text())
        cfg["formulation_version"] = "F-0.9"
        path.write_text(yaml.safe_dump(cfg, sort_keys=False))
    return case_dir


def slim(run_dir: Path) -> None:
    for entry in run_dir.iterdir():
        if entry.name == "windows" and entry.is_dir():
            for w in entry.iterdir():
                slim(w)
        elif entry.name not in KEEP:
            shutil.rmtree(entry) if entry.is_dir() else entry.unlink()


def main(argv: list[str]) -> int:
    if argv and argv[0] == "slim":
        slim(Path(argv[1]))
        return 0
    gate5b_run.stage_case = stage_case
    return gate5b_run.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
