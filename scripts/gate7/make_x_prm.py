"""G7-8 (gate-7.md D7-7): write cases/_g7_x_prm, a throw-away single-year PRM-on variant of `rts_gmlc_x` for the reported
"does PRM alone close adequacy?" run. Generated at run time (Actions / smoke), never committed. ELCC classes, IRM and pool
UCAP factor are the 2025 rows of `rts_gmlc_x_my_prm` (all `assumed / low`), relabelled to the case's model year 2020; the
peak is that file's 2025 value (max hourly system load of rts_gmlc_x load.csv).
Usage: python scripts/gate7/make_x_prm.py"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]


def main() -> None:
    base, prm, dst = (REPO / "cases" / n for n in ("rts_gmlc_x", "rts_gmlc_x_my_prm", "_g7_x_prm"))
    shutil.rmtree(dst, ignore_errors=True)
    dst.mkdir()
    cfg = yaml.safe_load((base / "case.yaml").read_text())
    for spec in cfg["tables"].values():            # base tables stay where they are, original pins
        spec["file"] = str((base / spec["file"]).resolve())
    for f in base.iterdir():                       # side files read by convention (provenance_cells, assumptions)
        if f.name != "case.yaml":
            (dst / f.name).symlink_to(f.resolve())

    def put(key: str, name: str, df: pd.DataFrame) -> None:
        path = dst / name
        if path.is_symlink() or path.exists():
            path.unlink()
        df.to_csv(path, index=False)
        cfg["tables"][key] = {"file": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    res = pd.read_csv(base / "resources.csv", dtype=str, keep_default_na=False)
    cls = pd.read_csv(prm / "resources.csv", dtype=str, keep_default_na=False).set_index("resource_id")["elcc_class"]
    res["elcc_class"] = res["resource_id"].map(cls)
    assert res["elcc_class"].notna().all(), "resource without elcc_class"
    put("resources", "resources.csv", res)
    for key, year_col in (("elcc", "year"), ("ra_requirement", "year")):
        df = pd.read_csv(prm / f"{key}.csv", dtype=str, keep_default_na=False)
        df = df[df[year_col] == "2025"].assign(**{year_col: "2020"})
        put(key, f"{key}.csv", df)
    cfg.update(case_id="_g7_x_prm", formulation_version="F-0.8")
    cfg["switches"] = {**(cfg.get("switches") or {}), "ra.prm": "on"}
    (dst / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


if __name__ == "__main__":
    main()
