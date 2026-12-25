"""G8-10b compact run summary (DECISIONS 137). No judgement of its own: it copies what one `capex run` job of
`.github/workflows/gate8-g810b.yml` wrote into one JSON object, so the numbers can be committed under
`reports/gate8-data/g810b/` and compared across solvers without the run artifacts. The F7-R-1 row is the G8-10 judge's own
`stress_row` (scripts/g8/g810_judge.py), unchanged.

  python scripts/g8/g810b_summary.py JOB_DIR     writes JOB_DIR/summary.json and JOB_DIR/compare.json, prints
                                                 `G810B_SUMMARY <json>` and `G810B_COMPARE <json>`, one line each

`compare.json` is the same run in the input format of the verifier's `scripts/g8/g810b_compare.py` (a re-keying, no new
numbers): `mw` is the build `x`; a build column other than `x` (storage energy `x_e`, MWh) is kept apart as resource
`<resource_id>:<column>` of tech `<tech>:<column>`; `price_hash` is the PRICE_HASH_DECIMALS-decimal LMP hash.

JOB_DIR is named `y<N>_<solver>` and holds `<job>.record.json`, `machine.json`, `size.json`, `rss.txt` and the run folder
`<job>/`. Prices are summarised as the weighted mean LMP per zone and year plus a sha256 of the LMP column at each rounding of
PRICE_DECIMALS (rows in the file's order: zone, period, t, year), so two runs agree to 10^-d $/MWh when the d-decimal hashes match."""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import g810_judge  # noqa: E402

PRICE_DECIMALS = (2, 4, 6)
PRICE_HASH_DECIMALS = 6
PRICE_KEYS = ["zone", "year", "period", "t"]


def read_json(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def records(path: Path, columns: list[str]) -> list[dict]:
    """The named columns of a run CSV as JSON-ready rows ([] when the run wrote no such file)."""
    if not path.exists():
        return []
    return json.loads(pd.read_csv(path)[columns].to_json(orient="records", double_precision=15))


def prices(path: Path) -> dict:
    """LMP summary of `zone_hourly.csv`: row count, extremes, weighted mean per zone and year, hashes by rounding."""
    if not path.exists():
        return {}
    z = pd.read_csv(path).sort_values(PRICE_KEYS, kind="stable")
    lmp = z["lmp_usd_mwh"]
    mean = (z["lmp_usd_mwh"] * z["weight_hours"]).groupby([z["zone"], z["year"]]).sum() \
        / z["weight_hours"].groupby([z["zone"], z["year"]]).sum()
    hashes = {str(d): hashlib.sha256("\n".join(f"{v:.{d}f}" for v in lmp.round(d) + 0.0).encode()).hexdigest()
              for d in PRICE_DECIMALS}
    return {"rows": len(z), "min": float(lmp.min()), "max": float(lmp.max()),
            "weighted_mean": float((lmp * z["weight_hours"]).sum() / z["weight_hours"].sum()),
            "unserved_mwh": float((z["unserved_mw"] * z["weight_hours"]).sum()), "sha256_by_decimals": hashes,
            "weighted_mean_by_zone_year": [{"zone": zone, "year": int(year), "lmp_usd_mwh": float(v)}
                                           for (zone, year), v in mean.items()]}


def summary(job: Path) -> dict:
    run = job / job.name
    rec, run_json = read_json(job / f"{job.name}.record.json"), read_json(run / "run.json")
    health = records(run / "health.csv", ["check_id", "family", "status", "value", "tolerance"])
    cert = pd.read_csv(run / "build_cert.csv") if (run / "build_cert.csv").exists() else None
    return {
        "job": job.name, "n_years": int(job.name.split("_")[0][1:]), "case": rec.get("case"),
        "git_commit": run_json.get("git_commit"), "packages": run_json.get("packages"),
        "solver_version": run_json.get("solver_version"), "solver_options": run_json.get("solver_options"),
        "machine": read_json(job / "machine.json"), "size": read_json(job / "size.json"),
        "status": run_json.get("status"), "valid": run_json.get("valid"), "health": run_json.get("health"),
        "z_total_usd_yr": run_json.get("z_total_usd_yr"), "fingerprint": run_json.get("fingerprint"),
        "solve_time_s": run_json.get("solve_time_s"), "wall_s": rec.get("median_wall_s"), "stage_s": run_json.get("stage_s"),
        "iterations": run_json.get("iterations"), "crossover_ran": run_json.get("crossover_ran"),
        "stage_rss_mb": run_json.get("stage_rss_mb"), "peak_rss_mb": rec.get("peak_rss_mb"),
        "f7r1_row": g810_judge.stress_row(job),
        "health_counts": pd.Series([h["status"] for h in health], dtype=str).value_counts().to_dict(),
        "health_rows": health,
        "build_cert_summary": records(run / "build_cert_summary.csv", ["term", "value", "unit"]),
        "build_cert_rows": None if cert is None else {
            "n": len(cert), "pass": int(cert["pass"].sum()), "max_abs_rel_gap": float(cert["rel_gap"].abs().max()),
            "by_status": cert["status"].value_counts().to_dict()},
        "builds": records(run / "builds.csv", ["resource_id", "vintage", "column", "zone", "tech", "x", "x_max", "status"]),
        "objective_by_component": [] if not (run / "objective.csv").exists() else json.loads(
            pd.read_csv(run / "objective.csv").groupby(["component", "year"], as_index=False)["value_usd_yr"].sum()
            .to_json(orient="records", double_precision=15)),
        "prices": prices(run / "zone_hourly.csv"),
    }


def compare_record(s: dict) -> dict:
    """`summary` re-keyed to the run-summary format `scripts/g8/g810b_compare.py` reads."""
    def suffix(b: dict) -> str:
        return "" if b["column"] == "x" else f":{b['column']}"
    return {
        "case": s["case"], "n_years": s["n_years"], "solver": (s["solver_options"] or {}).get("solver"),
        "run_id": f"{os.environ.get('GITHUB_RUN_ID', 'local')}/{s['job']}",
        "finished": s["status"] == "Optimal", "z": s["z_total_usd_yr"], "solve_s": s["solve_time_s"],
        "health": [{k: h[k] for k in ("check_id", "family", "status")} for h in s["health_rows"]],
        "builds": [{"resource_id": b["resource_id"] + suffix(b), "zone": b["zone"], "tech": b["tech"] + suffix(b),
                    "vintage": b["vintage"], "mw": b["x"]} for b in s["builds"]],
        "price_hash": s["prices"].get("sha256_by_decimals", {}).get(str(PRICE_HASH_DECIMALS)),
    }


def main() -> int:
    job = Path(sys.argv[1])
    out = summary(job)
    (job / "summary.json").write_text(json.dumps(out, indent=1))
    (job / "compare.json").write_text(json.dumps(compare_record(out), indent=1))
    print("G810B_SUMMARY", json.dumps(out, separators=(",", ":")))
    print("G810B_COMPARE", json.dumps(compare_record(out), separators=(",", ":")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
