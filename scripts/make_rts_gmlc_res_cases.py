#!/usr/bin/env python3
"""Write the `*_res` case variants of docs/gates/gate-9.md section 6: a base RTS-GMLC case declared F-0.10 with reserves on
(set S1, curve O2), its tables referenced by relative path and the reserve tables of cases/raw/rts_gmlc_reserves/ added.
Runs of S3 or O8 change the `reserves.*` switches of a staged copy. The alternate-year variant is not written here: its
reg_up and flex_up series must first be resampled with the day map of its load. Deterministic; no network.

Usage: python scripts/make_rts_gmlc_res_cases.py
"""
from __future__ import annotations

import shutil
from pathlib import Path

import yaml

CASES = Path(__file__).resolve().parents[1] / "cases"
RAW = "../raw/rts_gmlc_reserves"
# base case -> (eligibility file suffix, copper plate)
BASES = {"rts_gmlc": ("rts_gmlc", False), "rts_gmlc_px": ("rts_gmlc_px", False),
         "rts_gmlc_px_cp": ("rts_gmlc_px_cp", True), "rts_gmlc_x": ("rts_gmlc_x", False),
         "rts_gmlc_x_lcstor": ("rts_gmlc_x_lcstor", False), "rts_gmlc_x_lcstor_1z": ("rts_gmlc_x_lcstor_1z", True),
         "rts_gmlc_x_my": ("rts_gmlc_x", False), "rts_gmlc_x_my_prm": ("rts_gmlc_x_my_prm", False)}


def reserve_tables(elig: str, copper_plate: bool) -> dict[str, dict]:
    sets = f"{RAW}/1z" if copper_plate else RAW
    files = {"reserve_products": f"{RAW}/reserve_products.csv", "reserve_areas": f"{sets}/reserve_areas.csv",
             "reserve_requirements": f"{sets}/reserve_requirements.csv.gz",
             "reserve_requirements_meta": f"{sets}/reserve_requirements_meta.csv",
             "reserve_eligibility": f"{RAW}/reserve_eligibility_{elig}.csv", "ordc_curve": f"{sets}/ordc_curve.csv"}
    return {name: {"file": file} for name, file in files.items()}


def variant(base: str, elig: str, copper_plate: bool) -> dict:
    manifest = yaml.safe_load((CASES / base / "case.yaml").read_text())
    tables = {name: {**entry, "file": entry["file"] if entry["file"].startswith("../") else f"../{base}/{entry['file']}"}
              for name, entry in manifest["tables"].items()}
    tables["sources"] = {"file": f"{RAW}/sources.csv"}          # data/common registry plus the reserve assumptions
    tables.update(reserve_tables(elig, copper_plate))
    return {**manifest, "case_id": f"{base}_res",
            "description": f"{base} with operating reserves (formulation 7.3; gate-9.md section 6). Test system, internal "
                           "use only (DECISIONS 34).",
            "formulation_version": "F-0.10",
            "switches": {**(manifest.get("switches") or {}), "reserves.enabled": "on",
                         "reserves.products": ["spin_up"], "reserves.curve": "O2"},
            "tables": tables}


def main() -> None:
    for base, (elig, copper_plate) in BASES.items():
        out = CASES / f"{base}_res"
        out.mkdir(exist_ok=True)
        manifest = variant(base, elig, copper_plate)
        (out / "case.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False, width=120))
        cells = CASES / base / "provenance_cells.csv"
        if cells.exists():
            shutil.copyfile(cells, out / cells.name)


if __name__ == "__main__":
    main()
