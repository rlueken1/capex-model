"""G7-10a judge (gate-7.md section 5 D7-4, D7-5, D7-6; benchmarks.md Q19). Read-only on run folders; thresholds are the spec
numbers. ROOT is the merged artifacts of .github/workflows/gate7-g710a.yml:
  <case>/<label>/ + <label>.record.json   (lcstor cases: X0_presolve, X0_ipm, X16, FY16)
  hgas/hgas_<setting>_k<k>_s<i>.record.json
  rss/<job>.txt                           sampled VmHWM lines of the solve processes (also covers killed runs)
A missing or failed run is reported as such, never filled in.

  python scripts/g7/g710a_judge.py ROOT
Exit code 0 always (verdicts are in the text)."""
from __future__ import annotations

import json
import re
import statistics
import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
for p in (REPO / "tests", REPO / "scripts", REPO / "scripts/gate5b", REPO / "scripts/g7"):
    sys.path.insert(0, str(p))
import g5b6b_q as q                              # noqa: E402
import g79_judge as g79                          # noqa: E402
from g7_8_judge import pf, table                 # noqa: E402

FULL, REDUCED = "rts_gmlc_x_lcstor", "rts_gmlc_x_lcstor_1z"
ROUTES = ("X0_presolve", "X0_ipm")
Q19_MAX, ZERO = 0.10, 1e-6
RATIO_MAX, SAMPLES_MIN = 1.2, 3
RSS_MAX_GIB, RSS_WARN_GIB = 5.0, 4.0


def record(path: Path) -> dict | None:
    return json.loads(path.read_text()) if path.exists() else None


def solved(rec: dict | None) -> bool:
    """An optimal solve; a failed health check (exit 1) still counts as finished and is judged by the health rows."""
    return bool(rec) and rec.get("status") == "Optimal"


def finished(case_dir: Path, label: str) -> bool:
    return solved(record(case_dir / f"{label}.record.json")) and (case_dir / label / "run.json").exists()


def place_x0(case_dir: Path) -> str | None:
    """Link the first finished route (presolve, then IPM) as <case>/X0, the layout the Q judges read; return its label."""
    label = next((r for r in ROUTES if finished(case_dir, r)), None)
    if label and not (case_dir / "X0").exists():
        (case_dir / "X0").symlink_to((case_dir / label).resolve(), target_is_directory=True)
    return label


def route_table(root: Path) -> str:
    rows = []
    for case in (FULL, REDUCED):
        for label in ROUTES:
            rec = record(root / case / f"{label}.record.json")
            if rec:
                state = "finished" if finished(root / case, label) else f"failed (exit {rec['returncode']})"
            elif (root / case / f"{label}.log").exists():
                state = "not finished / time-out"
            else:
                state = "not run"
            rows.append({"case": case, "route": label, "state": state, "solve s": (rec or {}).get("median_solve_s") or "-",
                         "wall s": (rec or {}).get("median_wall_s") or "-", "health": (rec or {}).get("health") or "-"})
    return table(pd.DataFrame(rows))


def q19_rows(x: pd.DataFrame, x0: pd.DataFrame) -> pd.DataFrame:
    """Q19 per storage resource, no revenue floor: |X - X0| / |X0| <= 10 % for revenue and for cycles; a resource with no
    energy capacity in both runs is left out; one built in only one of them fails."""
    rows = []
    for r in x0.index:
        a, b = x.loc[r], x0.loc[r]
        if a["e_mwh"] <= ZERO and b["e_mwh"] <= ZERO:
            continue
        row = {"resource": r}
        ok = a["e_mwh"] > ZERO and b["e_mwh"] > ZERO
        for col in ("revenue", "cycles"):
            va, vb = (0.0 if pd.isna(v) else float(v) for v in (a[col], b[col]))
            rel = abs(va - vb) / abs(vb) if abs(vb) > ZERO else (0.0 if abs(va) <= ZERO else float("inf"))
            row |= {f"{col} X(16)": va, f"{col} X0": vb, f"{col} rel": f"{rel:.4f}"}
            ok = ok and rel <= Q19_MAX
        rows.append(row | {"e_mwh X(16)": float(a["e_mwh"]), "e_mwh X0": float(b["e_mwh"]), "verdict": pf(ok)})
    return pd.DataFrame(rows)


def judge_case(root: Path, case: str) -> str:
    """Q2/Q3/Q16/Q17r (g79 robust, which runs g5b6b_q), Q19 and Q20 of one lcstor case at (16, 4) against its X0."""
    route = place_x0(root / case)
    if route is None:
        return f"### {case}\n\nX0 not finished: Q2/Q3/Q16/Q17r/Q19/Q20 not judged."
    row, text = g79.robust(root, case)
    out = [f"### {case} (X0 = {route})", table(pd.DataFrame([row])), "```\n" + text + "\n```"]
    x0, x = q.load(case, root / case / "X0"), q.load(case, root / case / "X16")
    if x is None:
        out.append("Q19: not judged (X(16) missing).")
    else:
        rows = q19_rows(x.storage(), x0.storage())
        verdict = "not judged (no storage built or existing)" if rows.empty else pf(rows["verdict"].eq("PASS").all())
        out += [f"Q19 (limit {Q19_MAX:.0%} per resource, no floor): {verdict}", "" if rows.empty else table(rows)]
    out += ["Q20 (D7-2):", table(pd.DataFrame([g79.q20(root, case)]).fillna("-"))]
    return "\n\n".join(out)


def d74(root: Path) -> str:
    head = ["## D7-4 `_lcstor` X0", route_table(root)]
    full = place_x0(root / FULL)
    if full:
        head.append(f"Full case X0 finished ({full}): judged on `{FULL}`; the reduced-zone run is information only.")
    elif place_x0(root / REDUCED):
        head.append(f"Full case X0 not finished (recorded as time-out): judged on `{REDUCED}` (owner q9).")
    else:
        head.append("Neither X0 finished: D7-4 not met.")
    return "\n\n".join([*head, judge_case(root, FULL), judge_case(root, REDUCED)])


def d75(root: Path) -> str:
    lines = ["## D7-5 `_hgas` X(16) solve time, k = 4 vs k = 0"]
    rows = []
    for setting in ("presolve", "ipm"):
        times, notes = {}, []
        for k in (0, 4):
            recs = [record(p) for p in sorted((root / "hgas").glob(f"hgas_{setting}_k{k}_s*.record.json"))]
            times[k] = [r["median_solve_s"] for r in recs if solved(r) and r["median_solve_s"] is not None]
            notes.append({r.get("health") for r in recs})
        med = {k: statistics.median(v) if v else None for k, v in times.items()}
        enough = all(len(v) >= SAMPLES_MIN for v in times.values())
        ratio = med[4] / med[0] if med[0] and med[4] else None
        rows.append({"setting": setting, "k=0 samples s": ", ".join(f"{t:.1f}" for t in times[0]) or "-",
                     "k=4 samples s": ", ".join(f"{t:.1f}" for t in times[4]) or "-",
                     "median k=0": med[0] or "-", "median k=4": med[4] or "-", "ratio": f"{ratio:.2f}" if ratio else "-",
                     "health k=0 / k=4": " / ".join(",".join(sorted(map(str, n))) or "-" for n in notes),
                     "verdict": pf(ratio <= RATIO_MAX) + ("" if ratio <= RATIO_MAX else " (record root cause)") if enough and ratio
                     else f"not judged (< {SAMPLES_MIN} finished samples)"})
    return "\n\n".join([*lines, table(pd.DataFrame(rows)), f"Limit: median ratio <= {RATIO_MAX}."])


def rss_row(name: str, gib: float | None) -> dict:
    if gib is None:
        return {"name": name, "peak RSS GiB": "-", "verdict": "not measured"}
    verdict = pf(False) if gib > RSS_MAX_GIB else ("PASS (warn > 4.0)" if gib > RSS_WARN_GIB else "PASS")
    return {"name": name, "peak RSS GiB": f"{gib:.2f}", "verdict": verdict}


def d76(root: Path) -> str:
    jobs = []
    for path in sorted((root / "rss").glob("*.txt")):
        kib = [int(v) for v in re.findall(r"VmHWM:\s+(\d+) kB", path.read_text())]
        jobs.append(rss_row(path.stem, max(kib) / 1024**2 if kib else None))
    runs = [rss_row(f"{p.parent.name}/{p.name.removesuffix('.record.json')}", record(p)["peak_rss_mb"] / 1024)
            for p in sorted(root.glob("*/*.record.json"))]
    return "\n\n".join(["## D7-6 peak RSS (pass <= 5.0 GiB, warn > 4.0)", "Per job (sampled VmHWM of the solves, covers killed runs):",
                        table(pd.DataFrame(jobs)) if jobs else "no sampler files", "Per finished run (child rusage):",
                        table(pd.DataFrame(runs)) if runs else "no run records"])


def main() -> int:
    root = Path(sys.argv[1])
    for section in (d74, d75, d76):
        try:
            print(section(root), end="\n\n")
        except Exception as exc:                       # one broken input must not hide the other verdicts
            print(f"## {section.__name__}: judge error {type(exc).__name__}: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
