"""G8-10b: which interior-point code HiGHS runs for each value of the `solver` option in this environment (DECISIONS 137).
Solves a 2-row LP per value and reads the engine from the HiGHS log. With `highspy-extras` installed `ipm` means HiPO,
without it IPX; `ipx` and `hipo` are explicit. Prints one JSON line `G810B_ALIAS {...}`.

  python scripts/g8/g810b_alias.py"""
from __future__ import annotations

import json
import tempfile
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import highspy

VALUES = ("ipm", "ipx", "hipo")
ENGINES = {"Running HiPO": "hipo", "IPX model has": "ipx"}


def toy_lp() -> highspy.HighsLp:
    """min x + y  s.t.  x + y >= 1,  x - y >= 0.5,  0 <= x, y <= 10."""
    lp = highspy.HighsLp()
    lp.num_col_, lp.num_row_ = 2, 2
    lp.col_cost_, lp.col_lower_, lp.col_upper_ = [1.0, 1.0], [0.0, 0.0], [10.0, 10.0]
    lp.row_lower_, lp.row_upper_ = [1.0, 0.5], [highspy.kHighsInf, highspy.kHighsInf]
    lp.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    lp.a_matrix_.start_, lp.a_matrix_.index_, lp.a_matrix_.value_ = [0, 2, 4], [0, 1, 0, 1], [1.0, 1.0, 1.0, -1.0]
    return lp


def engine(value: str) -> str:
    """`hipo`, `ipx`, `rejected` (HiGHS refuses the option value) or `unknown` (no engine banner in the log)."""
    h = highspy.Highs()
    with tempfile.TemporaryDirectory() as tmp:
        log = Path(tmp) / "highs.log"
        for key, setting in {"log_to_console": False, "log_file": str(log), "presolve": "off", "run_crossover": "on"}.items():
            h.setOptionValue(key, setting)
        if h.setOptionValue("solver", value) == highspy.HighsStatus.kError:
            return "rejected"
        h.passModel(toy_lp())
        h.run()
        h.setOptionValue("log_file", "")
        text = log.read_text()
    return next((name for banner, name in ENGINES.items() if banner in text), "unknown")


def installed(package: str) -> str | None:
    try:
        return version(package)
    except PackageNotFoundError:
        return None


def main() -> int:
    print("G810B_ALIAS", json.dumps({"highspy": installed("highspy"), "highspy-extras": installed("highspy-extras"),
                                     "engine_by_solver_value": {v: engine(v) for v in VALUES}}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
