"""Helpers for .github/workflows/gate5-fullyear.yml and the light Gate 5 CI job (G5-7; docs/gates/gate-5.md section 2).

  solve RUN --out DIR [--n N]   RUN in R0, R0c, X0, RS, C, X, FY. Stages a variant of the base case with the run's switches
                                (F-0.5), runs `python -m capex run` in a child process, writes DIR/<label>/ (the run outputs),
                                DIR/<label>.perf.json (wall seconds, peak RSS of the child, exit code) and an unreferenced
                                scoreboard under DIR/scoreboard/<label>/. Labels: R0 R0c X0 RS C<n> X<n> FY<n>.
                                FY<n> solves X<n> first when DIR/X<n> is absent, then fixes its builds (full_blocks, all).
  score DIR                     scoreboard of every run folder in DIR, C<n> against R0 and X<n> against X0 when present.
  summary DIR                   markdown table for $GITHUB_STEP_SUMMARY (delegates to gate4_fullyear.summary).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import resource
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd
import yaml

from gate4_fullyear import summary

REPO = Path(__file__).resolve().parents[1]
F05 = "F-0.5"
F06 = ("F-0.6", "F-0.7", "F-0.8", "F-0.9", "F-0.10")      # G5b-4a: F-0.6+ cases keep their version when staged (F-0.8: G7-8; F-0.9: G8-4)
WINDOW = ("p063", "p064", "p065", "p066", "p067")          # Gate 4 PLEXOS reference window
FULL = {"ts.mode": "full_blocks"}
BASE = {"R0": ("rts_gmlc", {**FULL, "storage.inter_period": "all"}),
        "R0c": ("rts_gmlc", {**FULL, "storage.inter_period": "off"}),
        "X0": ("rts_gmlc_x", {**FULL, "storage.inter_period": "all"}),
        "RS": ("rts_gmlc_nodal", {**FULL, "storage.inter_period": "all"})}
CLUSTERED = {"C": "rts_gmlc", "X": "rts_gmlc_x"}


def _pin(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage_variant(case: str, label: str, switches: dict, dest: Path, window: tuple[str, ...] = (),
                  fixed_fleet: pd.DataFrame | None = None) -> Path:
    """Copy `cases/<case>` to dest/<label> as an F-0.5 case (an F-0.6 case keeps F-0.6, so its build certificates are written)
    with extra `switches`. Tables stay where they are (absolute paths,
    original pins); a table that is windowed or edited is rewritten into the variant dir and re-pinned."""
    src = REPO / "cases" / case
    cfg = yaml.safe_load((src / "case.yaml").read_text())
    dst = dest / label
    dst.mkdir(parents=True)
    kept: set[str] = set()                                     # resources kept by a fixed fleet ("resources" precedes its dependents)
    for entry in src.iterdir():
        if entry.name != "case.yaml":
            (dst / entry.name).symlink_to(entry.resolve())
    version = cfg.get("formulation_version") if cfg.get("formulation_version") in F06 else F05
    cfg.update(case_id=f"{case}_{label}", formulation_version=version)
    cfg["switches"] = {**(cfg.get("switches") or {}), **switches}
    for key, spec in cfg["tables"].items():
        file = (src / spec["file"]).resolve()
        spec["file"] = str(file)
        edit = (fixed_fleet is not None and key in ("resources", "availability", "availability_meta")) or (
            bool(window) and key not in ("sources", "deflator"))
        if not edit:
            continue
        df = pd.read_csv(file)
        if window and "period_id" in df.columns:
            df = df[df["period_id"].isin(window)]
        if key == "resources" and fixed_fleet is not None:
            df = fix_fleet(df, fixed_fleet)
            kept = set(df["resource_id"])
        elif fixed_fleet is not None and "resource_id" in df.columns:
            df = df[df["resource_id"].isin(kept)]
        out = dst / f"{key}_{label}{''.join(file.suffixes)}"
        if out.is_symlink() or out.exists():
            out.unlink()
        df.to_csv(out, index=False)
        spec.update(file=out.name, sha256=_pin(out))
    if fixed_fleet is not None and (dst / "provenance_cells.csv").exists():   # cell overrides of dropped candidates would be unknown row keys
        cells_file = dst / "provenance_cells.csv"
        cells = pd.read_csv(cells_file)
        cells_file.unlink()
        cells[(cells["table"] != "resources") | cells["row_key"].isin(kept)].to_csv(cells_file, index=False)
    (dst / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return dst


def fix_fleet(resources: pd.DataFrame, capacity: pd.DataFrame) -> pd.DataFrame:
    """Resources with every candidate replaced by its built size: built candidates become existing (k0 = new_mw, e0 = new_mwh,
    xmax = 0), unbuilt candidates are dropped. Existing rows are unchanged."""
    built = capacity.set_index("resource_id")
    cand = resources["status"] == "candidate"
    new_mw = resources["resource_id"].map(built["new_mw"]).fillna(0.0)
    new_mwh = resources["resource_id"].map(built["new_mwh"]).fillna(0.0)
    out = resources[~cand | (new_mw > 0)].copy()
    sized = [c for c in ("k0_mw", "e0_mwh", "xmax_mw", "xmax_mwh") if c in out.columns]
    out[sized] = out[sized].astype(float)      # integer toy columns would reject the float writes below (pandas 3)
    made = out["status"] == "candidate"
    out.loc[made, "k0_mw"] = new_mw[out.index[made]]
    storage = made & (out["type"] == "ST")
    out.loc[storage, "e0_mwh"] = new_mwh[out.index[storage]]
    out.loc[made, ["xmax_mw", "xmax_mwh"]] = 0.0
    out.loc[made, "status"] = "existing"
    return out


def run_cli(case_dir: Path, run_dir: Path, label: str, out: Path) -> int:
    """`python -m capex run` in a child process; perf json beside the run folder."""
    start = time.monotonic()
    proc = subprocess.run([sys.executable, "-m", "capex", "run", str(case_dir), "--out", str(run_dir)], check=False)
    wall = time.monotonic() - start
    peak_mb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024.0
    perf = {"case": label, "wall_s": wall, "peak_rss_mb": peak_mb, "returncode": proc.returncode}
    (out / f"{label}.perf.json").write_text(json.dumps(perf, indent=2))
    print(json.dumps(perf))
    return proc.returncode


def score_run(out: Path, label: str, reference: str | None = None) -> None:
    """Scoreboard of out/<label> into out/scoreboard/<label>, against out/<reference> when given. Skips runs without F-0.5 outputs."""
    from capex import scoreboard
    run_dir = out / label
    if not (run_dir / "block_map.csv").exists():
        print(f"no F-0.5 outputs in {run_dir}; scoreboard skipped")
        return
    ref = out / reference if reference else None
    scoreboard.run(run_dir, out / "scoreboard" / label, ref if ref is not None and ref.exists() else None, REPO / "cases" / _case_of(label))


def _case_of(label: str) -> str:
    if label in BASE:
        return BASE[label][0]
    return CLUSTERED.get(label[0]) or "rts_gmlc_x"       # FY<n> is an rts_gmlc_x run


def reference_of(label: str) -> str | None:
    return {"C": "R0", "X": "X0"}.get(label[0]) if label[1:].isdigit() else None


def solve_label(case: str, label: str, switches: dict, out: Path, **stage_kw) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        case_dir = stage_variant(case, label, switches, Path(tmp), **stage_kw)
        code = run_cli(case_dir, out / label, label, out)
    score_run(out, label)
    return code


def solve(run: str, out: Path, n: int | None) -> int:
    out.mkdir(parents=True, exist_ok=True)
    if run in BASE:
        case, switches = BASE[run]
        return solve_label(case, run, switches, out, window=WINDOW if run == "RS" else ())
    if n is None:
        raise SystemExit(f"run {run} needs --n")
    clustered = {"ts.mode": "clustered", "ts.n_periods": n}
    if run in CLUSTERED:
        return solve_label(CLUSTERED[run], f"{run}{n}", clustered, out)
    if run != "FY":
        raise SystemExit(f"unknown run {run}")
    code = 0 if (out / f"X{n}" / "capacity.csv").exists() else solve("X", out, n)
    capacity = pd.read_csv(out / f"X{n}" / "capacity.csv")
    return code or solve_label("rts_gmlc_x", f"FY{n}", {**FULL, "storage.inter_period": "all"}, out, fixed_fleet=capacity)


def score(out: Path) -> int:
    for run_dir in sorted(p for p in out.iterdir() if p.is_dir() and p.name != "scoreboard"):
        score_run(out, run_dir.name, reference_of(run_dir.name))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gate5_fullyear")
    sub = parser.add_subparsers(dest="command", required=True)
    s = sub.add_parser("solve")
    s.add_argument("run", choices=[*BASE, *CLUSTERED, "FY"])
    s.add_argument("--out", type=Path, required=True)
    s.add_argument("--n", type=int)
    for name in ("score", "summary"):
        sub.add_parser(name).add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    if args.command == "solve":
        return solve(args.run, args.out, args.n)
    if args.command == "score":
        return score(args.directory)
    print(summary(args.directory, 3600.0, None))
    return 0


if __name__ == "__main__":
    sys.exit(main())
