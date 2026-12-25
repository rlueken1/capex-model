"""G9-7: staged RTS-GMLC reserve tables (cases/raw/rts_gmlc_reserves) against gate-9.md sections 2, 3 and 5. Fast, no solve."""
from __future__ import annotations

import gzip
import importlib.util
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
CASES = ROOT / "cases"
RES = CASES / "raw" / "rts_gmlc_reserves"
RAW = CASES / "raw" / "rts_gmlc" / "RTS_Data"
spec = importlib.util.spec_from_file_location("mkres", ROOT / "scripts" / "make_rts_gmlc_reserves.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
SETS = {"": (["r1", "r2", "r3"], "rts_gmlc_x"), "1z": (["rts"], "rts_gmlc_x_lcstor_1z")}   # folder -> spin areas, a case using it
CASE_NAMES = list(gen.ELIG_CASES)
KEY = ["product_id", "reserve_area"]


@lru_cache(maxsize=None)
def read(name: str) -> pd.DataFrame:
    return pd.read_csv(RES / name)


def pairs(sub):
    return {("spin_up", a) for a in SETS[sub][0]} | {("reg_up", "system"), ("flex_up", "system")}


def path(sub, name):
    return f"{sub}/{name}" if sub else name


def case_table(case, name):
    man = yaml.safe_load((CASES / case / "case.yaml").read_text())
    return pd.read_csv((CASES / case / man["tables"][name]["file"]).resolve())


@pytest.mark.parametrize("sub", SETS)
def test_requirement_keys_complete_and_nonnegative(sub):
    q = read(path(sub, "reserve_requirements.csv.gz"))
    periods = pd.read_csv(CASES / "rts_gmlc" / "periods.csv")
    assert set(zip(q.product_id, q.reserve_area)) == pairs(sub)
    assert not q.duplicated(KEY + ["period_id", "t"]).any()
    assert (q.groupby(KEY).size() == len(periods) * 72).all()
    for _, g in q.groupby(KEY):
        assert set(zip(g.period_id, g.t)) == {(p, t) for p in periods.period_id for t in range(1, 73)}
    assert (q[["load_frac", "requirement_mw"]].to_numpy() >= 0).all() and q.notna().all().all()
    areas = read(path(sub, "reserve_areas.csv"))
    assert set(areas.reserve_area) == set(q.reserve_area)
    assert set(areas[areas.reserve_area == "system"].zone) == set(case_table(SETS[sub][1], "load").zone)


@pytest.mark.parametrize("area", [1, 2, 3])
def test_spin_load_fraction_reproduces_source(area):
    q = read("reserve_requirements.csv.gz")
    g = q[(q.product_id == "spin_up") & (q.reserve_area == f"r{area}")].sort_values(["period_id", "t"])
    load = case_table("rts_gmlc", "load")
    load = load[load.zone == f"r{area}"].sort_values(["period_id", "t"])
    src = pd.read_csv(RAW / "timeseries_data_files" / "Reserves" / f"DAY_AHEAD_regional_Spin_Up_R{area}.csv")
    assert (g.requirement_mw == 0).all()
    assert np.abs(g.load_frac.to_numpy() * load.demand_mw.to_numpy() - src[f"Spin_Up_R{area}"].to_numpy()).max() < 1e-3


@pytest.mark.parametrize("product,name,stats", [("reg_up", "Reg_Up", (29, 62.6, 119)), ("flex_up", "Flex_Up", (3, 64.9, 144))])
def test_system_series_equal_source(product, name, stats):
    q = read("reserve_requirements.csv.gz")
    g = q[q.product_id == product].sort_values(["period_id", "t"])
    d = pd.read_csv(RAW / "timeseries_data_files" / "Reserves" / f"DAY_AHEAD_regional_{name}.csv")
    wide = d.drop(columns=["Year", "Month", "Day"])
    assert np.array_equal(g.requirement_mw.to_numpy(), wide[[str(h) for h in range(1, 25)]].to_numpy().ravel())
    assert (g.load_frac == 0).all()
    assert (g.requirement_mw.min(), round(g.requirement_mw.mean(), 1), g.requirement_mw.max()) == stats


def test_products():
    p = read("reserve_products.csv").set_index("product_id")
    assert list(p.index) == ["spin_up", "reg_up", "flex_up"]
    assert p.response_time_min.to_dict() == {"spin_up": 10, "reg_up": 5, "flex_up": 20}
    assert (p.sustain_h == 1).all() and p.nests_into.isna().all()
    assert p.in_set_s1.to_dict() == {"spin_up": 1, "reg_up": 0, "flex_up": 0} and (p.in_set_s3 == 1).all()


@pytest.mark.parametrize("case", CASE_NAMES)
def test_eligibility(case):
    e = read(f"reserve_eligibility_{case}.csv")
    res = case_table(case, "resources").set_index("resource_id")
    assert not e.duplicated(["resource_id", "product_id"]).any()
    assert set(zip(e.resource_id, e.product_id)) == {(r, k) for r in res.index for k in gen.PRODUCTS}
    r = res.loc[e.resource_id]
    assert (e.tech.to_numpy() == r.tech.to_numpy()).all() and (e.zone.to_numpy() == r.zone.to_numpy()).all()
    on = e[e.eligible == 1]
    assert not on.tech.isin(["solar_pv", "solar_rtpv", "wind", "csp", "hydro", "nuclear", "storage", "ldes_100h"]).any()
    assert set(on.tech) <= {"gas_ct", "gas_cc", "oil_ct", "oil_st", "coal"} | {t for t in res.tech if t.startswith("battery")}
    cand_bat = res[(res.status == "candidate") & res.tech.str.startswith("battery")].index
    assert set(cand_bat) <= set(on.resource_id)
    assert (on.ramp_frac_min > 0).all() and on.capability_frac.between(0, 1).all()
    for col in ("capability_mw", "capability_10min_mw"):
        have = e[e.status == "existing"]
        assert (have[col] >= 0).all() and (have[col] <= have.k0_mw + 1e-9).all()
        assert (have.loc[have.eligible == 0, col] == 0).all()
    ex = on[on.status == "existing"]
    ramp = res.loc[ex.resource_id, "x_ramp_mw_min"].to_numpy()
    cap = np.minimum(ramp * ex.response_time_min.to_numpy(), ex.k0_mw.to_numpy())
    assert np.abs(cap - ex.capability_mw.to_numpy()).max() < 1e-6
    cand = on[(on.status == "candidate") & on.tech.isin(["gas_ct", "gas_cc"])]
    for tech, value in (("gas_ct", 0.067), ("gas_cc", 0.0117)):
        assert np.allclose(cand[cand.tech == tech].ramp_frac_min, value, atol=4e-4)
    assert (on[(on.status == "candidate") & on.tech.str.startswith("battery")].ramp_frac_min == 1).all()


def test_area_capability_matches_gate_text():
    e = read("reserve_eligibility_rts_gmlc.csv")
    s = e[e.product_id == "spin_up"].groupby("zone").capability_10min_mw.sum()
    assert s.round().to_dict() == {"r1": 652, "r2": 727, "r3": 774}


@pytest.mark.parametrize("sub", SETS)
def test_ordc_equals_gate_text(sub):
    o = read(path(sub, "ordc_curve.csv"))
    assert not o.duplicated(["curve_id"] + KEY + ["step_s"]).any()
    want = {("O2", "spin_up"): [(0.1, 300), (1.0, 850)], ("O2", "reg_up"): [(1.0, 900)], ("O2", "flex_up"): [(1.0, 250)],
            ("O8", "spin_up"): [(0.25, p) for p in (304, 521, 846, 1303, 1908, 2660, 3538, 4503)]}
    got = {}
    for (c, k, a), g in o.groupby(["curve_id"] + KEY):
        g = g.sort_values("step_s")
        assert list(g.step_s) == list(range(1, len(g) + 1))
        assert list(zip(g.width_req_frac, g.penalty_usd_mwh)) == want[c, k]
        assert (np.diff(g.penalty_usd_mwh) > 0).all()                      # F9-0-6
        assert list(g.unbounded) == [0] * (len(g) - 1) + [1]               # F9-0-1
        got.setdefault(c, set()).add((k, a))
    assert got == {"O2": pairs(sub), "O8": {(k, a) for k, a in pairs(sub) if k == "spin_up"}}
    assert (o.penalty_usd_mwh < 10000 - 200).all() and (o.dollar_year == 2024).all()
    text = (ROOT / "docs" / "gates" / "gate-9.md").read_text()
    assert "304, 521, 846, 1303, 1908, 2660, 3538, 4503" in text and "850 \\$/MWh on the requirement" in text


def test_provenance_complete():
    files = sorted(p for p in RES.rglob("*.csv*") if p.name not in ("sources.csv",))
    assert len(files) == 2 + 2 * 4 + len(CASE_NAMES)
    sources = set(read("sources.csv").source_id)
    checked = 0
    for p in files:
        if p.name == "reserve_requirements.csv.gz":
            continue                                                       # series: provenance in the meta table
        d = pd.read_csv(p)
        assert not d[PROV].isna().any().any(), p.name
        assert set(d.method) <= {"observed", "derived", "estimated", "assumed"} and set(d.confidence) <= {"high", "medium", "low"}
        assert set(d.source_id) <= sources
        assert d.loc[d.method.isin(["derived", "estimated"]), "est_level"].notna().all(), p.name
        checked += 1
    assert checked == len(files) - 2
    for sub in SETS:
        m = read(path(sub, "reserve_requirements_meta.csv"))
        q = read(path(sub, "reserve_requirements.csv.gz"))
        assert set(zip(m.product_id, m.reserve_area)) == set(zip(q.product_id, q.reserve_area))
    assert (read("ordc_curve.csv").method == "assumed").all()


def test_generator_reproduces_committed_tables(tmp_path):
    gen.build(tmp_path)
    want = sorted(p.relative_to(RES) for p in RES.rglob("*") if p.is_file() and p.suffix != ".md")
    assert sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.is_file()) == want
    for rel in want:
        a, b = (tmp_path / rel).read_bytes(), (RES / rel).read_bytes()
        if rel.suffix == ".gz":        # compare content: the deflate stream may differ between zlib builds
            a, b = gzip.decompress(a), gzip.decompress(b)
        assert a == b, str(rel)


def test_reference_gap_38_of_336_hours():
    """PLEXOS noTX: committed eligible 10-minute headroom (plus unused PV/wind) is below system spin in 38 h, worst -214.9 MW."""
    base = RAW / "FormattedData" / "PLEXOS" / "PLEXOS_Solution" / "DAY_AHEAD Solution Files" / "noTX"
    com, out = (pd.read_csv(base / f"PLEXOS_DA_solution_{n}.csv").set_index("time") for n in ("commitment", "generation"))
    units = pd.read_csv(RAW / "SourceData" / "gen.csv").set_index("GEN UID")
    idx = pd.to_datetime(out.index)

    def hourly(rel):
        d = pd.read_csv(RAW / "timeseries_data_files" / rel)
        d.index = pd.to_datetime(d[["Year", "Month", "Day"]]) + pd.to_timedelta(d.Period - 1, unit="h")
        return d.loc[idx]

    th = [u for u in units.index[units.Category.isin(["Gas CT", "Gas CC", "Oil CT", "Oil ST", "Coal"])] if u in out.columns]
    room = np.clip(units.loc[th, "PMax MW"].to_numpy() - out[th].to_numpy(), 0, None)
    head = (np.minimum(units.loc[th, "Ramp Rate MW/Min"].to_numpy() * 10, room) * (com[th].to_numpy() > 0)).sum(axis=1)
    for cat, rel in (("Solar PV", "PV/DAY_AHEAD_pv.csv"), ("Wind", "WIND/DAY_AHEAD_wind.csv")):
        us = [u for u in units.index[units.Category == cat] if u in out.columns]
        head = head + np.clip(hourly(rel)[us].to_numpy() - out[us].to_numpy(), 0, None).sum(axis=1)
    spin = sum(hourly(f"Reserves/DAY_AHEAD_regional_Spin_Up_R{a}.csv")[f"Spin_Up_R{a}"].to_numpy() for a in (1, 2, 3))
    gap = head - spin
    assert len(gap) == 336 and int((gap < -1e-6).sum()) == 38 and gap.min() == pytest.approx(-214.9, abs=0.1)
