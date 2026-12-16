"""G6-4r: per-run health digest of one case ROOT (the layout `assemble_roots.py` writes: ROOT/<tag> -> run folder).
For every tag (X0, X0r, X<n>, FY<n>) prints the run-level health, size and solve time from `run.json`, every check that is
not `pass` (id, status, value, tolerance), and the gate-5b section 9 families read by gate-6.md section 3 rule 4:
C1-C9 (`strong_duality`, `build.*`), L1 (`build.linear`) and UNEXPLAINED (`price_setter.unexplained`).
Reads only the run folders' own CSV/JSON (no capex import). Usage: python -I scripts/gate5b/health_digest.py CASE ROOT"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

C_FAMILY = ("strong_duality", "build.")   # C1 strong duality + the build.* certificate rows (C2-C9)
L1, UNEXP = "build.linear", "price_setter.unexplained"


def digest(tag: str, d: Path) -> list[str]:
    rj = json.loads((d / "run.json").read_text())
    rows = list(csv.DictReader((d / "health.csv").open())) if (d / "health.csv").exists() else []
    st = {r["check_id"]: r for r in rows}
    cfam = [r for r in rows if r["check_id"].startswith(C_FAMILY)]
    cnt = {s: sum(r["status"] == s for r in rows) for s in ("pass", "warn", "fail")}
    out = [f"{tag:6s} health {rj.get('health', '?'):4s} | checks pass {cnt['pass']} warn {cnt['warn']} fail {cnt['fail']}"
           f" | solve {float(rj.get('solve_time_s') or 0):.1f} s | rows {rj.get('rows')} cols {rj.get('cols')} nnz {rj.get('nnz')}"]
    cbad = [r["check_id"] for r in cfam if r["status"] != "pass"]
    out.append(f"       C1-C9 rows {len(cfam)} not-pass {cbad or 'none'} | L1 {st.get(L1, {}).get('status', 'absent')}"
               f" | UNEXPLAINED {st.get(UNEXP, {}).get('status', 'absent')} value {st.get(UNEXP, {}).get('value', '-')}")
    for r in rows:
        if r["status"] != "pass":
            out.append(f"       {r['status']:4s} {r['check_id']} value {r['value']} tol {r['tolerance']}")
    return out


def main() -> int:
    case, root = sys.argv[1], Path(sys.argv[2])
    print(f"## {case} — health digest")
    if not root.exists():
        print("no run folders")
        return 0
    for d in sorted(p for p in root.iterdir() if (p / "run.json").exists()):
        print("\n".join(digest(d.name, d.resolve())))
    return 0


if __name__ == "__main__":
    sys.exit(main())
