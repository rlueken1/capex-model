"""DECISIONS 145(13): `rts_gmlc_x_my_shift2` and `_shift2_1z` (synthetic shape; net-load peak moves season inside reported years).

Fast data tests, no solve. The net load is recomputed here from the case tables: load minus existing wind, solar and CSP output at
the year's MW.
"""
from __future__ import annotations

import datetime as dt
import hashlib
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from capex.data import load_case

CASES = Path(__file__).resolve().parents[1] / "cases"
IDS = ["rts_gmlc_x_my_shift2", "rts_gmlc_x_my_shift2_1z"]
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
SEASON = {2025: "summer", 2030: "winter", 2035: "winter", 2040: "winter"}     # 2025-2035 reported, 2040 tail


def manifest(case):
    return yaml.safe_load((CASES / case / "case.yaml").read_text())


@lru_cache(maxsize=None)
def table(case, name):
    return pd.read_csv((CASES / case / manifest(case)["tables"][name]["file"]).resolve())


def net_load(case) -> pd.DataFrame:
    hourly, res, av = table(case, "load_hourly_by_year"), table(case, "resources"), table(case, "availability")
    ex = table(case, "existing_by_year")
    vre = res[(res["status"] == "existing") & res["tech"].isin(["wind", "solar_pv", "solar_rtpv", "csp"])]["resource_id"]
    a = av[av["resource_id"].isin(vre)].pivot_table(index=["period_id", "t"], columns="resource_id", values="availability_frac")
    start = table(case, "periods").set_index("period_id")["source_start_date"].map(dt.date.fromisoformat)
    out = []
    for y, g in hourly.groupby("year"):
        load = g.groupby(["period_id", "t"])["demand_mw"].sum()
        k0 = ex[ex["year"] == y].set_index("resource_id")["k0_mw"].reindex(a.columns)
        net = load - (a * k0).sum(axis=1).reindex(load.index)
        month = [(start[p] + dt.timedelta(days=int((t - 1) // 24))).month for p, t in net.index]
        out.append(pd.DataFrame({"year": y, "month": month, "load": load.to_numpy(), "net": net.to_numpy()}))
    return pd.concat(out)


@pytest.mark.parametrize("case", IDS)
def test_case_loads_and_pins(case):
    c = load_case(CASES / case)
    assert c.my.cfg.years == (2025, 2030, 2035, 2040)
    for name, entry in manifest(case)["tables"].items():
        if "sha256" in entry:
            assert hashlib.sha256((CASES / case / entry["file"]).read_bytes()).hexdigest() == entry["sha256"], name


@pytest.mark.parametrize("case", IDS)
@pytest.mark.parametrize("name", ["load_hourly_by_year", "existing_by_year"])
def test_changed_values_have_provenance(case, name):
    df = table(case, name)
    assert not df[PROV].isna().any().any()
    assert set(df["method"]) == {"assumed"} and set(df["confidence"]) == {"low"}
    assert set(df["vintage"]) == {"G8-13"}
    sources = set(table(case, "sources")["source_id"])
    assert set(df["source_id"]) <= sources
    if name == "load_hourly_by_year":
        assert df["basis"].str.contains("ASSUMED BANNER").all() and df["basis"].str.contains("synthetic").all()


@pytest.mark.parametrize("case", IDS)
def test_net_load_peak_season_by_year(case):
    n = net_load(case)
    peaks = pd.read_csv(CASES / case / "peak_by_year.csv").set_index("year")
    for y, g in n.groupby("year"):
        top = g.loc[g["net"] == g["net"].max(), "month"].iloc[0]
        summer, winter = (g[g["month"].isin(m)]["net"].max() for m in ((6, 7, 8), (12, 1, 2)))
        assert (top in (12, 1, 2)) == (SEASON[y] == "winter") and (top in (6, 7, 8)) == (SEASON[y] == "summer")
        assert (winter > 1.03 * summer) if SEASON[y] == "winter" else (summer > 1.1 * winter)     # a clear move, not a tie
        assert peaks.loc[y, "net_load_peak_season"] == SEASON[y]
        assert peaks.loc[y, "net_load_peak_mw"] == pytest.approx(g["net"].max(), abs=0.2)
        assert peaks.loc[y, "load_peak_mw"] == pytest.approx(g["load"].max(), abs=0.2)


def test_base_year_load_unchanged_and_one_zone_conserves():
    full, one = (table(c, "load_hourly_by_year") for c in IDS)
    key = ["zone", "period_id", "t"]
    base = full[full["year"] == 2025].merge(table(IDS[0], "load"), on=key, suffixes=("", "_base"), validate="one_to_one")
    assert (base["demand_mw"] == base["demand_mw_base"]).all()
    a = full.groupby(["year", "period_id", "t"])["demand_mw"].sum()
    b = one.set_index(["year", "period_id", "t"])["demand_mw"].reindex(a.index)
    assert np.abs(a - b).max() <= 1e-4
