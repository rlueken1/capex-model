"""P35: write the LP of CASE_DIR to an MPS file without solving it (HiPO probe input). Uses the gate-8 `capex` build path of
scripts/g8/g810_profile.py (same scaling switch), so the file is the LP that `capex run` hands to HiGHS.

  python scripts/p35/export_mps.py CASE_DIR OUT.mps"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def export(case_dir: Path, out: Path) -> dict:
    import highspy

    from capex.config import Scaling
    from capex.data import load_case
    from capex.model import build_lp
    from capex.solver import _highs_lp
    case = load_case(case_dir)
    lp = build_lp(case, Scaling() if case.switches.get("scaling", True) else Scaling.off())
    h = highspy.Highs()
    h.setOptionValue("output_flag", False)
    h.passModel(_highs_lp(lp))
    if h.writeModel(str(out)) == highspy.HighsStatus.kError:
        raise SystemExit(f"HiGHS could not write {out}")
    return {"case": case.case_id, "rows": lp.n_rows, "cols": lp.n_cols, "nnz": int(lp.a.nnz), "mps_bytes": out.stat().st_size}


if __name__ == "__main__":
    print("EXPORT", json.dumps(export(Path(sys.argv[1]), Path(sys.argv[2]))))
