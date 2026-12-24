"""Verifier tests, G7-11-fix1 (F7-11-1): candidate rows of `existing_by_year` under `my.mode: multi`.

Formulation 7.0.8: "A candidate resource (`existing = false`) must have `k0_mw = 0` and `e0_mwh` 0 or blank in every
`existing_by_year` row, as resources.csv already requires for a single year; otherwise a `DataError` names the resource
and year." Written from the spec only; loading only, no solves.
"""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

import pandas as pd
import pytest
import yaml

import capex

from capex.data import load_case
from capex.errors import DataError

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "cases"
T7C_YEARS = (2025, 2030, 2035)
MULTI = sorted(p.parent.name for p in CASES.glob("*/case.yaml")
               if ((yaml.safe_load(p.read_text()) or {}).get("switches") or {}).get("my.mode") == "multi")


def _copy(name: str, tmp: Path) -> Path:
    cd = tmp / "cases" / name
    shutil.copytree(CASES / name, cd)
    (tmp / "data").symlink_to(REPO / "data")
    return cd


def _write(cd: Path, table: str, df: pd.DataFrame) -> None:
    """Rewrite a case table and redo its sha256 pin (so the only possible load error is the content)."""
    cfg = yaml.safe_load((cd / "case.yaml").read_text())
    f = cd / cfg["tables"][table]["file"]
    df.to_csv(f, index=False)
    cfg["tables"][table]["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


def _set_existing(cd: Path, rid: str, col: str, value: float, years) -> None:
    df = pd.read_csv(cd / "existing_by_year.csv")
    df[col] = df[col].astype(float)
    hit = (df.resource_id == rid) & df.year.isin(years)
    assert hit.sum() == len(years)
    df.loc[hit, col] = value
    _write(cd, "existing_by_year", df)


def _storage_candidate_case(tmp: Path) -> Path:
    """T7h with its existing storage `sto` turned into a candidate (K^0 = 0, E^0 blank); wind and gas stay existing."""
    cd = _copy("T7h", tmp)
    res = pd.read_csv(cd / "resources.csv")
    sto = res.resource_id == "sto"
    for c in ("cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr", "life_yr", "tech_life_yr"):
        if c not in res:
            res[c] = float("nan")
        res[c] = res[c].astype(float)
    for c in ("k0_mw", "e0_mwh", "xmax_mw", "xmax_mwh"):
        res[c] = res[c].astype(float)
    res.loc[sto, "status"] = "candidate"
    res.loc[sto, ["k0_mw", "e0_mwh"]] = 0.0
    res.loc[sto, ["xmax_mw", "xmax_mwh"]] = float("inf")
    res.loc[sto, ["cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr"]] = [60_000.0, 1_000.0]
    res.loc[sto, ["life_yr", "tech_life_yr"]] = 5.0
    _write(cd, "resources", res)

    byv = pd.read_csv(cd / "candidate_by_vintage.csv")
    prov = pd.read_csv(cd / "existing_by_year.csv").iloc[0]
    years = yaml.safe_load((cd / "case.yaml").read_text())["switches"]["my.years"]
    rows = []
    for y in years:
        row = {c: float("nan") for c in byv.columns}
        row.update({c: prov[c] for c in ("source_id", "vintage", "retrieved", "method", "basis", "confidence")})
        row.update(resource_id="sto", build_year=y, fom_usd_mw_yr=0, fom_usd_mwh_yr=0, cfix_override_usd_mw_yr=60_000,
                   cfix_e_override_usd_mwh_yr=1_000, xmax_mw=float("inf"), xmax_mwh=float("inf"), dollar_year=2024)
        rows.append(row)
    _write(cd, "candidate_by_vintage", pd.DataFrame(rows, columns=byv.columns))

    ex = pd.read_csv(cd / "existing_by_year.csv")
    ex[["k0_mw", "e0_mwh"]] = ex[["k0_mw", "e0_mwh"]].astype(float)
    ex.loc[ex.resource_id == "sto", "k0_mw"] = 0.0
    ex.loc[ex.resource_id == "sto", "e0_mwh"] = float("nan")
    _write(cd, "existing_by_year", ex)
    return cd


def _assert_names(exc: pytest.ExceptionInfo, rid: str, years) -> None:
    msg = str(exc.value)
    assert rid in msg, msg
    assert any(str(y) in msg for y in years), msg


# 1. candidate K^0 > 0 in every year
def test_candidate_k0_every_year_raises(tmp_path):
    cd = _copy("T7c", tmp_path)
    _set_existing(cd, "peaker", "k0_mw", 50.0, T7C_YEARS)
    with pytest.raises(DataError) as exc:
        load_case(cd)
    _assert_names(exc, "peaker", T7C_YEARS)


# 2. candidate K^0 > 0 in one year only (each position, including the first)
@pytest.mark.parametrize("year", T7C_YEARS)
def test_candidate_k0_one_year_raises_and_names_it(tmp_path, year):
    cd = _copy("T7c", tmp_path)
    _set_existing(cd, "peaker", "k0_mw", 50.0, (year,))
    with pytest.raises(DataError) as exc:
        load_case(cd)
    _assert_names(exc, "peaker", (year,))


# 3. storage candidate energy
@pytest.mark.parametrize("years", [(2025, 2026), (2026,)], ids=["every_year", "second_year"])
def test_storage_candidate_e0_positive_raises(tmp_path, years):
    cd = _storage_candidate_case(tmp_path)
    _set_existing(cd, "sto", "e0_mwh", 200.0, years)
    with pytest.raises(DataError) as exc:
        load_case(cd)
    _assert_names(exc, "sto", years)


@pytest.mark.parametrize("e0", [float("nan"), 0.0], ids=["blank", "zero"])
def test_storage_candidate_e0_blank_or_zero_loads(tmp_path, e0):
    """Also the no-false-positive control: existing wind/gas in the same case keep K^0 > 0."""
    cd = _storage_candidate_case(tmp_path)
    _set_existing(cd, "sto", "e0_mwh", e0, (2025, 2026))
    case = load_case(cd)
    assert case.my.cfg.years == (2025, 2026)


# 4. committed multi-year cases still load
def test_multi_year_case_list_is_not_empty():
    assert {"T7c", "T7h", "T7q", "rts_gmlc_x_my", "rts_gmlc_x_my_prm"} <= set(MULTI)


@pytest.mark.parametrize("name", MULTI)
def test_committed_multi_year_case_loads(name):
    cfg = yaml.safe_load((CASES / name / "case.yaml").read_text())
    version = cfg["formulation_version"]
    if version not in capex.ACCEPTED_FORMULATIONS:      # G8-7: F-0.9 data cases are committed before the F-0.9 loader (G8-4, G8-6)
        pytest.skip(f"Gate 8 (G8-7): {name} declares {version}; this code's loader accepts {capex.ACCEPTED_FORMULATIONS[-1]} at most")
    if cfg["switches"].get("my.ts") == "per_year" or "load_hourly_by_year" in cfg["tables"]:   # G8-4 reads F-0.9, G8-6 these inputs
        pytest.skip(f"Gate 8 (G8-6): {name} needs my.ts = per_year or load_hourly_by_year, built after the G8-4 foresight loader")
    assert load_case(CASES / name).my is not None


# 5. existing resources with K^0 > 0 (and storage E^0 > 0) still load, also when changed from the committed values
def test_existing_resources_with_k0_and_e0_load(tmp_path):
    cd = _copy("T7h", tmp_path)
    _set_existing(cd, "gas", "k0_mw", 75.0, (2026,))
    _set_existing(cd, "sto", "e0_mwh", 900.0, (2026,))
    ex = load_case(cd).tables["existing_by_year"].set_index(["resource_id", "year"])
    assert ex.loc[("gas", 2026), "k0_mw"] == 75.0 and ex.loc[("sto", 2026), "e0_mwh"] == 900.0
