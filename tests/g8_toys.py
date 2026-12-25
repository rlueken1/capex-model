"""Generator of the Gate 8 foresight toy case directories (formulation 10 T8: `cases/T7f`, `cases/T8b`; G8-3, verifier).

Usage: python tests/g8_toys.py            (rewrites cases/T7f and cases/T8b; tests/test_g8_3_foresight.py checks that the
                                           committed directories equal this generator's output byte for byte)

Conventions of formulation 10 T8: one zone, one period of 72 h, flat load 100 MW, D_y = 365, w = 365/3, VOM 0, FOM 0, VOLL 10,000,
no existing units, candidate cost = annuity a by `cfix_override` in candidate_by_vintage.csv, life_yr = tech_life_yr = n = L,
MC by `mc_override`, X^max = inf unless stated, provenance assumed / low, audit_profile exact, formulation_version F-0.9.
Committed switch state (verifier decision F8-3-1): T7f = `my.foresight: myopic`, T8b = `my.foresight: rolling`, window 2;
the other modes of each toy are test fixtures (copies with the switches edited), as section 10 says.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
PROV_COLS = "source_id,vintage,retrieved,method,basis,confidence"
PROV = "toy_spec,F-0.9,2026-12-24,assumed,docs/formulation.md section 10 T8; docs/gates/gate-8.md section 2,low"

# name -> (description, years, foresight switches, [(resource, annuity, life, mc, {vintage: xmax})])
TOYS = {
    "T7f": ("T7f myopic vs perfect foresight: G then N strands G (formulation 10, T8)", [2025, 2026],
            {"my.foresight": "myopic"},
            [("G", 60000, 2, 30, {}), ("T", 80000, 1, 30, {}), ("N", 50000, 1, 0, {2025: "0"})]),
    "T8b": ("T8b rolling look-ahead: rolling(2) equals perfect, myopic regret 10 M$ (formulation 10, T8)", [2025, 2026, 2027],
            {"my.foresight": "rolling", "my.foresight_window": 2},
            [("G", 60000, 3, 30, {}), ("T", 80000, 1, 30, {}), ("Nw", 50000, 2, 0, {2025: "0"})]),
}


def tables(name: str) -> dict[str, str]:
    _desc, years, _sw, res = TOYS[name]
    out = {
        "periods": "period_id,weight_blocks,rep_kind,days_represented\np1,121.66666666666667,single,365\n",
        "zones": f"zone_id,name,rto,{PROV_COLS}\nA,toy zone A,PJM,{PROV}\n",
        "load": "zone,period_id,t,demand_mw\n" + "".join(f"A,p1,{t},100.0\n" for t in range(1, 73)),
        "load_meta": f"zone,net_of_btm,year,{PROV_COLS}\nA,False,2025,{PROV}\n",
        "resources": ("resource_id,zone,type,tech,status,k0_mw,xmax_mw,mc_override_usd_mwh,cfix_override_usd_mw_yr,life_yr,"
                      f"tech_life_yr,dollar_year,{PROV_COLS}\n"
                      + "".join(f"{r},A,TH,{r},candidate,0,inf,{mc},{a},{n},{n},2024,{PROV}\n" for r, a, n, mc, _ in res)),
        "finance": f"finance_class,mode,wacc_real_frac,pff,{PROV_COLS}\ntoy_simple,simple_crf,0.07,1,{PROV}\n",
        "existing_by_year": (f"resource_id,year,k0_mw,e0_mwh,{PROV_COLS}\n"
                             + "".join(f"{r},{y},0,,{PROV}\n" for r, *_ in res for y in years)),
        "load_by_year": f"zone,year,load_factor,{PROV_COLS}\n" + "".join(f"A,{y},1.0,{PROV}\n" for y in years),
        "fuel_by_year": f"fuel_hub,year,price_factor,{PROV_COLS}\n",
        "candidate_by_vintage": ("resource_id,build_year,capex_usd_mw,capex_usd_mwh,fom_usd_mw_yr,fom_usd_mwh_yr,"
                                 "cfix_override_usd_mw_yr,cfix_e_override_usd_mwh_yr,xmax_mw,xmax_mwh,dollar_year,"
                                 f"{PROV_COLS}\n"
                                 + "".join(f"{r},{y},,,0,,{a},,{xm.get(y, 'inf')},,2024,{PROV}\n"
                                           for r, a, _n, _mc, xm in res for y in years)),
    }
    return out


def manifest(name: str, files: dict[str, str]) -> str:
    desc, years, sw, _res = TOYS[name]
    common = REPO / "data" / "common"
    cfg = {
        "case_id": name, "description": desc, "schema_version": "S-0.1", "formulation_version": "F-0.9",
        "base_dollar_year": 2024, "model_year": 2025, "dt_h": 1.0, "voll_usd_mwh": 10000, "voll_dollar_year": 2024,
        "finance_default": "toy_simple", "audit_profile": "exact", "seed": 0, "solver": {"name": "highs"},
        "switches": {"my.mode": "multi", "my.years": years, "my.tail_years": 1, "my.discount_rate": 0.0, **sw},
        "tables": {**{t: {"file": f"{t}.csv", "sha256": hashlib.sha256(text.encode()).hexdigest()} for t, text in files.items()},
                   **{t: {"file": f"../../data/common/{t}.csv", "sha256": hashlib.sha256((common / f"{t}.csv").read_bytes()).hexdigest()}
                      for t in ("deflator", "sources")}},
    }
    return yaml.safe_dump(cfg, sort_keys=False, width=200)


def render(name: str) -> dict[str, bytes]:
    """File name -> bytes of the toy case directory."""
    files = tables(name)
    return {**{f"{t}.csv": text.encode() for t, text in files.items()}, "case.yaml": manifest(name, files).encode()}


def write(name: str, root: Path) -> Path:
    cd = root / name
    cd.mkdir(parents=True, exist_ok=True)
    for f, data in render(name).items():
        (cd / f).write_bytes(data)
    return cd


if __name__ == "__main__":
    for toy in TOYS:
        print(write(toy, REPO / "cases"), file=sys.stderr)
