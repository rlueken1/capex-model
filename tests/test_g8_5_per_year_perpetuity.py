"""Verifier tests, G8-5: `my.ts = per_year`, `load_hourly_by_year` and `my.eoh = perpetuity` under F-0.9
(formulation 7.0.1, 7.0.4, 7.0.5, 7.0.12, 8 hook 18, 10 T8e/T8f/T8g/T7c-perpetuity; data-schema 3.8, 5, 6 rule 14;
gate-8.md 3-4).

Written from the spec only, before the G8-6 code existed. Product tests of the new features carry
`xfail(strict=True, reason="Gate 8 G8-6 ...")`; the G8-6 builder removes a marker when its test passes and must not change an
assertion. Unmarked tests pass on the F-0.8 code: the verifier's own arithmetic (closed forms, own period selection, own
reference LP with scipy), the `cases/T8f` files (regenerated here byte for byte), each T8f year as a single-year clustered run
of the existing code, and A10 (an F-0.8 `perpetuity` case keeps the F-0.8 coefficients).

`cases/T8f` is written by this file: `python tests/test_g8_5_per_year_perpetuity.py --write`.

Interface assumptions (the spec gives names, not every layout; adjust only the named helper if the builder differs, and say so):
  - outputs: `periods_by_year.csv` = `year` + the data-schema 2.1 columns, in that order, and no `periods.csv`; `block_map.csv`,
    `ts_fit.csv`, `ts_rescale.csv` with leading column `year`; `periods_meta.json` with a `by_year` map keyed by the year;
    under `shared` with the hourly table `periods.csv` stays and only `ts_rescale.csv` gains `year`;
  - health rows `my.ts_year` (only under `per_year`), `ts.weights`, `ts.assignment`, `ts.data_copy`, `my.weights`, `my.omega`;
  - mutation seams (`_m33_seam`, `_m34_seam`, `_m35_pv_seam`): the per-year transform goes through
    `capex.ts.aggregate._clustered`, the load rescale factor through `capex.ts.profiles.factors`, and the F-0.9 perpetuity
    coefficient through `capex.econ.pv_factor(rho, v, 1, y1)` (7.0.5 names that expression). The seams are active only while
    the case is loaded, so an audit that recomputes with the same helpers is not disturbed. Each has a vacuity guard.

Open points decided here are listed as F8-5-n in the G8-5 report (PLAN / DECISIONS), and marked `F8-5-n` below.
"""
from __future__ import annotations

import datetime as dt
import gzip
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from scipy.optimize import linprog

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "cases"
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
PERIOD_COLUMNS = ["period_id", "weight_blocks", "rep_kind", "days_represented", "source_start_date", "forced_reason",
                  "cluster_size_blocks"]                                         # data-schema 2.1
Z_REL, BUILD_REL, RENT_REL, COEF_REL, CAP_ABS = 1e-9, 1e-9, 1e-6, 1e-12, 1e-6

# ================================================================ T8f data (formulation 10, T8f)
YEARS = [2025, 2026]
SOURCE_YEAR, J, T_BLOCK = 2024, 122, 72                    # leap year: 366 d, 122 blocks, no remainder
PEAK_BLOCK = {2025: 40, 2026: 90}                          # 1-based block that holds the 150 MW hours
PEAK_T = range(37, 49)                                     # hours 37-48 of the block
D_FLAT, D_PEAK, VOLL = 100.0, 150.0, 10_000.0
CAND = {"base": (150_000.0, 20.0), "peaker": (60_000.0, 80.0)}      # annuity a ($/MW-yr), MC ($/MWh)
Z_T8F_YEAR = 35_616_000.0
Z_T8F_PER_YEAR = 71_232_000.0
Z_T8F_SHARED = 68_206_330.58
S_2026 = 871_800.0 / 871_200.0


def year_series(year: int) -> np.ndarray:
    """(J, 72) hourly load of a T8f model year on the source blocks."""
    d = np.full((J, T_BLOCK), D_FLAT)
    d[PEAK_BLOCK[year] - 1, PEAK_T.start - 1:PEAK_T.stop - 1] = D_PEAK
    return d


def block_date(j: int) -> str:
    return (dt.date(SOURCE_YEAR, 1, 1) + dt.timedelta(days=3 * (j - 1))).isoformat()


def _pid(j: int) -> str:
    return f"p{j:03d}"


def _prov_row() -> dict:
    return dict(source_id="toy_spec", vintage="F-0.9", retrieved="2026-12-24", method="assumed",
                basis="docs/formulation.md section 10 T8f", confidence="low")


def _csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode()


def _load_long(series: np.ndarray, **lead) -> pd.DataFrame:
    j, t = np.indices(series.shape)
    return pd.DataFrame({**{k: v for k, v in lead.items()}, "period_id": [_pid(i + 1) for i in j.ravel()], "t": t.ravel() + 1,
                         "demand_mw": series.ravel()})


def hourly_table(series_by_year: dict[int, np.ndarray], zone: str = "A", prov: dict | None = None) -> pd.DataFrame:
    """`load_hourly_by_year` (data-schema 3.8): zone, year, period_id, t, demand_mw, P."""
    parts = []
    for y, s in series_by_year.items():
        df = _load_long(s, zone=zone, year=y)
        parts.append(df[["zone", "year", "period_id", "t", "demand_mw"]])
    out = pd.concat(parts, ignore_index=True)
    for k, v in (prov or _prov_row()).items():
        out[k] = v
    return out


def t8f_tables() -> dict[str, bytes]:
    """Every file of `cases/T8f` except `case.yaml` (uncompressed bytes; the hourly table is stored gzip-compressed)."""
    p = _prov_row()
    periods = pd.DataFrame({"period_id": [_pid(j) for j in range(1, J + 1)], "weight_blocks": 1.0, "rep_kind": "full_block",
                            "days_represented": 3.0, "source_start_date": [block_date(j) for j in range(1, J + 1)]})
    res = pd.DataFrame([dict(resource_id=r, zone="A", type="TH", tech=r, status="candidate", k0_mw=0, xmax_mw="inf",
                             mc_override_usd_mwh=mc, cfix_override_usd_mw_yr=a, life_yr=1, tech_life_yr=1, dollar_year=2024, **p)
                        for r, (a, mc) in CAND.items()])
    byv = pd.DataFrame([dict(resource_id=r, build_year=v, capex_usd_mw="", capex_usd_mwh="", fom_usd_mw_yr=0, fom_usd_mwh_yr="",
                             cfix_override_usd_mw_yr=a, cfix_e_override_usd_mwh_yr="", xmax_mw="inf", xmax_mwh="",
                             dollar_year=2024, **p) for r, (a, _mc) in CAND.items() for v in YEARS])
    return {
        "periods.csv": _csv(periods),
        "zones.csv": _csv(pd.DataFrame([dict(zone_id="A", name="toy zone A", rto="PJM", **p)])),
        "load.csv": _csv(_load_long(year_series(2025), zone="A")[["zone", "period_id", "t", "demand_mw"]]),
        "load_meta.csv": _csv(pd.DataFrame([dict(zone="A", net_of_btm=False, year=SOURCE_YEAR, **p)])),
        "resources.csv": _csv(res),
        "finance.csv": _csv(pd.DataFrame([dict(finance_class="toy_simple", mode="simple_crf", wacc_real_frac=0.07, pff=1, **p)])),
        "existing_by_year.csv": _csv(pd.DataFrame([dict(resource_id=r, year=y, k0_mw=0, e0_mwh="", **p)
                                                   for r in CAND for y in YEARS])),
        "fuel_by_year.csv": _csv(pd.DataFrame(columns=["fuel_hub", "year", "price_factor", *p])),
        "candidate_by_vintage.csv": _csv(byv),
        "load_hourly_by_year.csv": _csv(hourly_table({y: year_series(y) for y in YEARS})),
    }


T8F_SWITCHES = {"ts.mode": "clustered", "ts.n_periods": 2, "ts.shoulder.k": 0, "my.mode": "multi", "my.years": YEARS,
                "my.tail_years": 1, "my.discount_rate": 0.0, "my.ts": "per_year"}
T8F_TABLES = ["periods", "zones", "load", "load_meta", "resources", "finance", "existing_by_year", "load_hourly_by_year",
              "fuel_by_year", "candidate_by_vintage"]
GZ = {"load_hourly_by_year"}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_t8f(cd: Path) -> None:
    cd.mkdir(parents=True, exist_ok=True)
    tables = {}
    for name, data in t8f_tables().items():
        stem = name[:-4]
        file = name + (".gz" if stem in GZ else "")
        (cd / file).write_bytes(gzip.compress(data, mtime=0) if stem in GZ else data)
        tables[stem] = {"file": file, "sha256": _sha(cd / file)}
    tables = {t: tables[t] for t in T8F_TABLES}
    tables["deflator"] = {"file": "../../data/common/deflator.csv", "sha256": _sha(REPO / "data/common/deflator.csv")}
    tables["sources"] = {"file": "../../data/common/sources.csv"}
    cfg = dict(case_id="T8f", description="T8f per-year weights: a 150 MW peak moves from block 40 (2025) to block 90 (2026) "
               "(formulation 10, T8)", schema_version="S-0.1", formulation_version="F-0.9", base_dollar_year=2024,
               model_year=SOURCE_YEAR, dt_h=1.0, voll_usd_mwh=10000, voll_dollar_year=2024, finance_default="toy_simple",
               audit_profile="exact", seed=0, solver={"name": "highs"}, switches=T8F_SWITCHES, tables=tables)
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


# ================================================================ verifier's own closed forms (no capex code)
def pv(rho: float, start: int, span: int, base: int) -> float:
    df0 = (1.0 + rho) ** -(start - base)
    return df0 * span if rho == 0.0 else df0 * (1.0 - (1.0 + rho) ** -span) / (1.0 - 1.0 / (1.0 + rho))


def perp(rho: float, start: int, base: int) -> float:
    """DF(start) (1 + rho) / rho: one unit a year for ever from `start`, present value at `base` (7.0.2, 7.0.5)."""
    return (1.0 + rho) ** -(start - base) * (1.0 + rho) / rho


def pva_f09_perpetuity(rho, v, n, life, y_last, base):
    """F8-0-5: alive at the start of y_N -> perpetual; dead before -> its n annuities."""
    return perp(rho, v, base) if v <= y_last < v + life else pv(rho, v, n, base)


Y3, RHO = [2025, 2030, 2035], 0.05
H, MC = 8760.0, 30.0


def omegas_perp(years, rho):
    spans = [b - a for a, b in zip(years, years[1:])]
    return [pv(rho, y, d, years[0]) for y, d in zip(years, spans)] + [perp(rho, years[-1], years[0])]


def z_t7c_perp(rule: str) -> float:
    """T7c (n = L = 5, a = 60,000, D = 100, MC 30) under perpetuity; rule = 'F-0.9' or 'F-0.8'."""
    om = omegas_perp(Y3, RHO)
    last = perp(RHO, 2035, 2025) if rule == "F-0.9" else pv(RHO, 2035, 5, 2025)
    inv = 60_000.0 * 100 * (pv(RHO, 2025, 5, 2025) + pv(RHO, 2030, 5, 2025) + last)
    return inv + sum(om) * MC * H * 100


def z_t1_single() -> float:
    """T1 screening curve: base 120 MW, peaker 30 MW (formulation 10, T1)."""
    w = 365.0 / 3.0
    return 150_000.0 * 120 + 60_000.0 * 30 + w * (36 * 80 * 20 + 24 * 120 * 20 + 12 * (120 * 20 + 30 * 80))


def test_closed_forms_match_spec_numbers():
    om = omegas_perp(Y3, RHO)
    assert om[0] == pytest.approx(4.5459505, abs=5e-8) and om[1] == pytest.approx(3.5618712, abs=5e-8)
    assert om[2] == pytest.approx(12.8921783, abs=5e-8)
    assert sum(om) == pytest.approx(21.0, rel=1e-13)                       # 1 $/yr for ever from y1 = (1 + rho) / rho
    assert 60_000.0 * perp(RHO, 2035, 2025) == pytest.approx(773_530.6995, abs=5e-5)
    assert 60_000.0 * pv(RHO, 2035, 5, 2025) == pytest.approx(167_449.1559, abs=5e-5)          # the F-0.8 rule
    assert z_t7c_perp("F-0.9") == pytest.approx(677_880_000.0, rel=Z_REL)
    assert z_t7c_perp("F-0.9") == pytest.approx(21 * 100 * (60_000.0 + 262_800.0), rel=1e-13)
    assert z_t7c_perp("F-0.8") < z_t7c_perp("F-0.9") * (1 - 0.05)          # the two rules are far apart: A10 / M35 can tell
    assert (1 + RHO) / RHO == pytest.approx(21.0, rel=1e-15)
    assert 21 * z_t1_single() == pytest.approx(857_304_000.0, rel=1e-12)
    assert 21 * 27_525_000.0 == 578_025_000.0                              # T7p_off
    a_b, mc_b = CAND["base"]
    a_p, mc_p = CAND["peaker"]
    hours = J * T_BLOCK
    assert hours == 8784
    z_y = a_b * 100 + a_p * 50 + mc_b * 100 * hours + mc_p * 50 * len(PEAK_T)
    assert z_y == Z_T8F_YEAR and 2 * z_y == Z_T8F_PER_YEAR
    assert S_2026 == pytest.approx(1.000688705, abs=5e-10) and 100 * S_2026 == pytest.approx(100.0688705, abs=5e-8)
    z_26 = a_b * 100 * S_2026 + mc_b * (121 * 72 * 100 * S_2026 + 72 * 100)
    assert z_26 == pytest.approx(32_590_330.58, abs=5e-3)
    assert Z_T8F_YEAR + z_26 == pytest.approx(Z_T8F_SHARED, rel=Z_REL)
    # screening on the 12 peak hours: peaker beats base and unserved energy, so the peak is built for (7.0.12 toy premise)
    assert a_p + 12 * mc_p < min(a_b + 12 * mc_b, 12 * VOLL)


# ================================================================ own period selection (7.1.3, 7.1.4, 7.1.6; toy scope)
def own_periods(select_on: np.ndarray, data: np.ndarray, n_periods: int = 2):
    """The verifier's transform for the T8f family: one zone, no VRE (net load = load), no fuel, `ts.shoulder.k` 0.
    Periods are chosen on `select_on` (J, 72) and carry the hours of `data` (J, 72) on the same blocks (they differ only under
    `shared` with the hourly table, 7.0.12 item 4). Forced = the block of the maximum hourly load (first maximum; peak load and
    peak net load coincide). All other blocks of the toy are identical, so the one cluster's medoid is its first block.
    Returns [(block 1-based, weight, forced, 72 hourly MW after the 7.1.6 load rescale)] in representative-block order, and s."""
    assert n_periods == 2
    forced = int(np.argmax(select_on.max(axis=1)))
    rest = [j for j in range(len(select_on)) if j != forced]
    assert all(np.array_equal(select_on[j], select_on[rest[0]]) for j in rest), "toy premise: every unforced block identical"
    medoid, w_c = rest[0], float(len(rest))
    total, f, c = data.sum(), data[forced].sum(), w_c * data[medoid].sum()
    s = (total - f) / c
    s = 1.0 if abs(s - 1) <= 1e-12 else s
    out = [(medoid + 1, w_c, False, s * data[medoid]), (forced + 1, 1.0, True, data[forced].copy())]
    return sorted(out, key=lambda p: p[0]), s


def test_own_selection_matches_spec():
    for y in YEARS:
        per, s = own_periods(year_series(y), year_series(y))
        assert [(j, w, f) for j, w, f, _ in per] == [(1, 121.0, False), (PEAK_BLOCK[y], 1.0, True)]
        assert s == 1.0 and sum(w for _, w, _, _ in per) == J == 366 / 3
    per, s = own_periods(year_series(2025), year_series(2026))             # shared: periods of load.csv, hours of 2026
    assert [(j, w, f) for j, w, f, _ in per] == [(1, 121.0, False), (40, 1.0, True)]
    assert s == pytest.approx(S_2026, rel=1e-15) and per[1][3].max() == D_FLAT          # the moved peak is not sampled
    assert sum(w * d.sum() for _, w, _, d in per) == pytest.approx(year_series(2026).sum(), rel=1e-14)     # energy kept


# ================================================================ own reference LP (scipy), n = L = 1, rho = 0
def reference_lp(periods_by_year: list[list]) -> tuple[float, dict]:
    """min sum_v a x[r,v] + sum_y sum_p w sum_t (MC g + VOLL u); g <= x[r,y]; g + u = D. Returns (Z, {(r, year): x})."""
    cost, a_ub, a_eq, b_eq, xi = [], [], [], [], {}
    for y in range(len(periods_by_year)):
        for r, (a, _mc) in CAND.items():
            xi[(r, y)] = len(cost)
            cost.append(a)
    for y, periods in enumerate(periods_by_year):
        for _j, w, _f, d in periods:
            levels, counts = np.unique(d, return_counts=True)
            for level, count in zip(levels, counts):
                bal = {}
                for r, (_a, mc) in CAND.items():
                    gi = len(cost)
                    cost.append(w * count * mc)
                    a_ub.append({gi: 1.0, xi[(r, y)]: -1.0})
                    bal[gi] = 1.0
                bal[len(cost)] = 1.0
                cost.append(w * count * VOLL)
                a_eq.append(bal)
                b_eq.append(level)

    def dense(rows):
        m = np.zeros((len(rows), len(cost)))
        for i, row in enumerate(rows):
            for k, v in row.items():
                m[i, k] = v
        return m
    sol = linprog(cost, A_ub=dense(a_ub), b_ub=np.zeros(len(a_ub)), A_eq=dense(a_eq), b_eq=b_eq, method="highs")
    assert sol.status == 0, sol.message
    return sol.fun, {(r, YEARS[y]): sol.x[i] for (r, y), i in xi.items()}


def _own(mode: str, s_case_level: bool = False) -> list[list]:
    out = []
    for y in YEARS:
        per, _s = own_periods(year_series(y if mode == "per_year" else 2025), year_series(y))
        if s_case_level:                                                   # M34: the case-level s_z (= 1) in every year
            per = own_periods(year_series(2025), year_series(2025))[0][:1] + [per[1]] if y == 2025 else \
                [(j, w, f, d / _s if not f else d) for j, w, f, d in per]
        out.append(per)
    return out


def test_reference_lp_reproduces_t8f_per_year():
    z, x = reference_lp(_own("per_year"))
    assert z == pytest.approx(Z_T8F_PER_YEAR, rel=Z_REL)
    for y in YEARS:
        assert x[("base", y)] == pytest.approx(100, abs=CAP_ABS) and x[("peaker", y)] == pytest.approx(50, abs=CAP_ABS)
    for y in YEARS:                                                        # = sum of the two single-year optima
        z1, _ = reference_lp([own_periods(year_series(y), year_series(y))[0]])
        assert z1 == pytest.approx(Z_T8F_YEAR, rel=Z_REL)


def test_reference_lp_reproduces_t8f_shared_and_m34_moves_it():
    z, x = reference_lp(_own("shared"))
    assert z == pytest.approx(Z_T8F_SHARED, rel=Z_REL)
    assert x[("base", 2026)] == pytest.approx(100 * S_2026, rel=BUILD_REL) and x[("peaker", 2026)] == pytest.approx(0, abs=CAP_ABS)
    assert x[("base", 2025)] == pytest.approx(100, abs=CAP_ABS) and x[("peaker", 2025)] == pytest.approx(50, abs=CAP_ABS)
    z_m34, x_m34 = reference_lp(_own("shared", s_case_level=True))
    assert z_m34 == pytest.approx(Z_T8F_YEAR + 150_000.0 * 100 + 20.0 * 100 * 8784, rel=Z_REL)        # 68,184,000
    assert abs(z_m34 - Z_T8F_SHARED) > 1e-4 * Z_T8F_SHARED                 # the T8f shared value tells M34 from the spec


def test_m33_leaves_the_t8f_objective_unchanged_so_the_periods_must_be_judged():
    """F8-5-1. M33 feeds every year with the first year's load: both years are then the 2025 single-year LP, whose optimum
    equals the 2026 one (the swap is symmetric), so Z stays 71,232,000. T8f detects M33 through the 2026 rows of
    `periods_by_year.csv` (forced block 90) and `my.ts_year`, not through Z."""
    z, _ = reference_lp([own_periods(year_series(2025), year_series(2025))[0]] * 2)
    assert z == pytest.approx(Z_T8F_PER_YEAR, rel=Z_REL)


# ================================================================ cases/T8f files
def _cfg(cd: Path) -> dict:
    return yaml.safe_load((cd / "case.yaml").read_text())


def _read(cd: Path, cfg: dict, name: str) -> bytes:
    data = (cd / cfg["tables"][name]["file"]).read_bytes()
    return gzip.decompress(data) if cfg["tables"][name]["file"].endswith(".gz") else data


def test_t8f_case_files_are_the_generated_ones_pinned():
    cd = CASES / "T8f"
    cfg = _cfg(cd)
    assert cfg["case_id"] == "T8f" and cfg["formulation_version"] == "F-0.9" and cfg["audit_profile"] == "exact"
    assert cfg["model_year"] == SOURCE_YEAR and cfg["switches"] == T8F_SWITCHES
    assert "load_hourly_by_year" in cfg["tables"] and "load_by_year" not in cfg["tables"]       # exactly one (7.0.12 item 4)
    assert not {"availability", "fuel_prices", "fuel_map"} & set(cfg["tables"])                 # no VRE, no fuel hub
    want = t8f_tables()
    for name in T8F_TABLES:
        assert _read(cd, cfg, name) == want[name + ".csv"], name
        assert _sha(cd / cfg["tables"][name]["file"]) == cfg["tables"][name]["sha256"], f"stale pin {name}"
    assert _sha(cd / cfg["tables"]["deflator"]["file"]) == cfg["tables"]["deflator"]["sha256"]
    assert sorted(p.name for p in cd.iterdir()) == sorted(["case.yaml"] + [cfg["tables"][t]["file"] for t in T8F_TABLES])


def test_t8f_case_data_and_provenance():
    cd = CASES / "T8f"
    cfg = _cfg(cd)
    tab = lambda n: pd.read_csv(io.BytesIO(_read(cd, cfg, n)))             # noqa: E731
    per, load, hourly = tab("periods"), tab("load"), tab("load_hourly_by_year")
    assert len(per) == J and (per.rep_kind == "full_block").all() and (per.weight_blocks == 1).all()
    assert per.source_start_date.iloc[0] == "2024-01-01" and per.source_start_date.iloc[-1] == "2024-12-29"
    assert list(hourly.columns) == ["zone", "year", "period_id", "t", "demand_mw"] + PROV
    assert not hourly.duplicated(["zone", "year", "period_id", "t"]).any() and len(hourly) == 2 * J * T_BLOCK == 2 * len(load)
    for y in YEARS:
        h = hourly[hourly.year == y]
        assert set(zip(h.period_id, h.t)) == {(p, t) for p in per.period_id for t in range(1, 73)}
        peak = h[h.demand_mw == D_PEAK]
        assert set(peak.period_id) == {_pid(PEAK_BLOCK[y])} and sorted(peak.t) == list(PEAK_T)
        assert set(h.demand_mw) == {D_FLAT, D_PEAK} and h.demand_mw.sum() == 878_400 + 600
    first = hourly[hourly.year == 2025].merge(load, on=["zone", "period_id", "t"], suffixes=("", "_case"))
    assert (first.demand_mw == first.demand_mw_case).all()                 # load.csv = the 2025 series
    sources = set(pd.read_csv(cd / cfg["tables"]["sources"]["file"])["source_id"])
    for name in ("zones", "load_meta", "resources", "finance", "existing_by_year", "candidate_by_vintage", "load_hourly_by_year"):
        df = tab(name)
        assert set(PROV) <= set(df.columns) and not df[PROV].isna().any().any(), name
        assert set(df.method) == {"assumed"} and set(df.confidence) == {"low"} and set(df.source_id) <= sources
        assert df.basis.str.contains("T8f").all()
    res = tab("resources").set_index("resource_id")
    byv = tab("candidate_by_vintage")
    assert sorted(zip(byv.resource_id, byv.build_year)) == sorted((r, y) for r in CAND for y in YEARS)
    for r, (a, mc) in CAND.items():
        assert res.loc[r, "mc_override_usd_mwh"] == mc and res.loc[r, "life_yr"] == res.loc[r, "tech_life_yr"] == 1
        assert (byv[byv.resource_id == r].cfix_override_usd_mw_yr == a).all() and res.loc[r, "cfix_override_usd_mw_yr"] == a
        assert np.isinf(byv[byv.resource_id == r].xmax_mw).all()
    ex = tab("existing_by_year")
    assert (ex.k0_mw == 0).all() and len(ex) == 4 and len(tab("fuel_by_year")) == 0


# ================================================================ running the product
class Run:
    def __init__(self, cd: Path, out: Path, case=None):
        from capex import run as R
        if case is None:
            self.sv, self.health, self.fp = R.run_case(cd, out)
        else:                                                              # a case loaded by the caller (mutation seams)
            self.sv = R.solve_case(case)
            self.health = R.health_report(self.sv)
            self.fp = R.write_outputs(Path(out), self.sv, self.health)
        self.out, self.z = Path(out), float(self.sv.z_total)

    def csv(self, name):
        return pd.read_csv(self.out / f"{name}.csv", float_precision="round_trip")

    def has(self, name):
        return (self.out / f"{name}.csv").exists()

    def builds(self):
        return self.csv("builds").set_index(["resource_id", "vintage"])

    def status(self, check_id):
        s = self.health.checks.loc[self.health.checks["check_id"] == check_id, "status"].tolist()
        assert s, f"health check {check_id!r} missing"
        return "fail" if "fail" in s else ("warn" if "warn" in s else "pass")

    def failing(self):
        return self.health.checks.loc[self.health.checks["status"] == "fail", "check_id"].tolist()


def _write_cfg(cd: Path, cfg: dict) -> None:
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


def set_table(cd: Path, cfg: dict, name: str, df: pd.DataFrame | None, gz: bool = False) -> None:
    """Write (or, with None, drop) a table of a staged case and redo its pin."""
    if df is None:
        cfg["tables"].pop(name, None)
        return
    file = f"{name}.csv" + (".gz" if gz else "")
    data = _csv(df)
    (cd / file).write_bytes(gzip.compress(data, mtime=0) if gz else data)
    cfg["tables"][name] = {"file": file, "sha256": _sha(cd / file)}


def stage(name: str, tmp: Path, *, switches: dict | None = None, drop: tuple = (), version: str | None = None,
          edit=None, siblings: tuple = ()) -> Path:
    """Copy of `cases/<name>` under tmp/cases (tmp/data and the sibling case directories link to the repo)."""
    cd = tmp / "cases" / name
    shutil.copytree(CASES / name, cd)
    if not (tmp / "data").exists():
        (tmp / "data").symlink_to(REPO / "data")
    for s in siblings:
        (tmp / "cases" / s).symlink_to(CASES / s)
    cfg = _cfg(cd)
    cfg["switches"] = {k: v for k, v in {**(cfg.get("switches") or {}), **(switches or {})}.items() if k not in drop}
    if version:
        cfg["formulation_version"] = version
    if edit:
        edit(cd, cfg)
    _write_cfg(cd, cfg)
    return cd


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    cache: dict = {}

    def get(key: str, make):
        if key not in cache:
            tmp = tmp_path_factory.mktemp("g85_" + key)
            cache[key] = Run(make(tmp), tmp / "out")
        return cache[key]
    return get


def t8f(run, mode: str = "per_year") -> Run:
    return run("t8f_" + mode, lambda tmp: stage("T8f", tmp, switches={"my.ts": mode}))


# ---------------------------------------------------------------- each T8f year as a single-year run (existing code)
def _single_year(tmp: Path, year: int) -> Path:
    """The year's hourly series as the load of a single-year F-0.7 clustered case (no `my.*`, no year tables)."""
    def edit(cd, cfg):
        for t in ("existing_by_year", "load_hourly_by_year", "fuel_by_year", "candidate_by_vintage"):
            cfg["tables"].pop(t)
        set_table(cd, cfg, "load", _load_long(year_series(year), zone="A")[["zone", "period_id", "t", "demand_mw"]])
    return stage("T8f", tmp, drop=tuple(k for k in T8F_SWITCHES if k.startswith("my.")), version="F-0.7", edit=edit)


@pytest.mark.parametrize("year", YEARS)
def test_t8f_each_year_alone_is_the_single_year_optimum(run, year):
    """The Gate 6 code on one year's series: periods b1 (w = 121) and the year's peak block (forced, w = 1), Z_y = 35.616 M$.
    `per_year` must give the sum of the two (gate-8.md 3), and its `periods_by_year` rows must equal these `periods.csv` rows."""
    r = run(f"single_{year}", lambda tmp: _single_year(tmp, year))
    assert r.z == pytest.approx(Z_T8F_YEAR, rel=Z_REL)
    per = r.csv("periods")
    assert list(per.columns) == PERIOD_COLUMNS
    _check_year_periods(per, year)
    cap = r.csv("capacity").set_index("resource_id")
    assert cap.loc["base", "new_mw"] == pytest.approx(100, rel=BUILD_REL) and cap.loc["peaker", "new_mw"] == pytest.approx(50, rel=BUILD_REL)
    assert r.failing() == []


def _year_pv(pvc: pd.DataFrame, year: int) -> float:
    """PV cost of one model year from `pv_cost_by_year.csv` (the `total` row has no year)."""
    part = pvc[(pvc.component != "total") & (pd.to_numeric(pvc.year, errors="coerce") == year)]
    assert len(part), year
    return float(part.pv_usd.sum())


def _period(df: pd.DataFrame) -> pd.Series:
    """Period key of an hourly output table (`period_id` in data-schema 5; the Gate 1-7 files name it `period`)."""
    return df["period_id"] if "period_id" in df.columns else df["period"]


def _check_year_periods(per: pd.DataFrame, year: int, select_year: int | None = None) -> None:
    """Rows of one year: p001 = block 1 (medoid, w = 121), p002 = the peak block of `select_year` (forced, w = 1)."""
    peak = PEAK_BLOCK[select_year or year]
    per = per.reset_index(drop=True)
    assert list(per.period_id) == ["p001", "p002"]
    assert list(per.weight_blocks) == [121.0, 1.0] and list(per.days_represented) == [363.0, 3.0]
    assert list(per.rep_kind) == ["medoid", "forced"]
    assert list(per.source_start_date) == [block_date(1), block_date(peak)]
    assert pd.isna(per.forced_reason[0]) and per.forced_reason[1] == "peak_load|peak_net_load"
    assert list(per.cluster_size_blocks) == [121, 1]


# ---------------------------------------------------------------- T8f per_year
@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8f_per_year_objective_builds_no_unserved(run):
    r = t8f(run)
    assert r.z == pytest.approx(Z_T8F_PER_YEAR, rel=Z_REL)
    b = r.builds()
    assert sorted(b.index) == sorted((res, y) for res in CAND for y in YEARS)
    for y in YEARS:
        assert b.loc[("base", y), "x"] == pytest.approx(100, rel=BUILD_REL)
        assert b.loc[("peaker", y), "x"] == pytest.approx(50, rel=BUILD_REL)
    assert r.csv("unserved").unserved_mwh.abs().max() <= 1e-6
    pvc = r.csv("pv_cost_by_year")
    for y in YEARS:                                                        # Z = sum of the two single-year optima, year by year
        assert _year_pv(pvc, y) == pytest.approx(Z_T8F_YEAR, rel=Z_REL), y


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8f_periods_by_year_columns_rows_and_weight_identity(run):
    r = t8f(run)
    assert not r.has("periods"), "periods_by_year.csv replaces periods.csv under per_year (7.0.12 item 6)"
    per = r.csv("periods_by_year")
    assert list(per.columns) == ["year"] + PERIOD_COLUMNS                  # data-schema 5: leading key `year` + the 2.1 columns
    assert not per.duplicated(["year", "period_id"]).any() and sorted(per.year.unique()) == YEARS
    for y in YEARS:
        rows = per[per.year == y].drop(columns="year")
        _check_year_periods(rows, y)
        assert rows.weight_blocks.sum() == pytest.approx(366 / 3, abs=1e-9)                    # sum_p w_{y,p} = D_y / 3
        assert (rows.weight_blocks >= 1).all() and (rows.days_represented == 3 * rows.weight_blocks).all()
        assert (rows.weight_blocks[rows.rep_kind == "forced"] == 1.0).all()


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8f_periods_by_year_rows_equal_each_single_year_periods_csv(run):
    per = t8f(run).csv("periods_by_year")
    for y in YEARS:
        single = run(f"single_{y}", lambda tmp: _single_year(tmp, y)).csv("periods")
        pd.testing.assert_frame_equal(per[per.year == y].drop(columns="year").reset_index(drop=True), single)


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8f_block_map_rescale_fit_and_meta_carry_the_year(run):
    r = t8f(run)
    bm, rs, fit = r.csv("block_map"), r.csv("ts_rescale"), r.csv("ts_fit")
    for name, df in (("block_map", bm), ("ts_rescale", rs), ("ts_fit", fit)):
        assert df.columns[0] == "year" and sorted(df.year.unique()) == YEARS, name
    assert list(bm.columns) == ["year", "block_j", "block_start_date", "period_id", "weight_fraction", "hours"]
    per = r.csv("periods_by_year")
    for y in YEARS:
        m = bm[bm.year == y]
        assert list(m.block_j) == list(range(1, J + 1)) and (m.hours == 72).all() and (m.weight_fraction == 1).all()
        assert list(m.period_id) == ["p002" if j == PEAK_BLOCK[y] else "p001" for j in range(1, J + 1)]
        w = m.groupby("period_id").weight_fraction.sum()                   # w_{y,p} = sum of omega_j over the year's map
        assert w.to_dict() == per[per.year == y].set_index("period_id").weight_blocks.to_dict()
        s = rs[(rs.year == y) & (rs.series == "load:A")]
        assert len(s) == 1 and float(s.s_q.iloc[0]) == 1.0                 # every s_{q,y} = 1 (snap)
    meta = json.loads((r.out / "periods_meta.json").read_text())
    assert sorted(str(k) for k in meta["by_year"]) == [str(y) for y in YEARS]
    for y in YEARS:
        forced = meta["by_year"][str(y)]["forced"]
        assert sorted({f["block"] for f in forced}) == [PEAK_BLOCK[y]]
        assert sorted(f["reason"] for f in forced) == ["peak_load", "peak_net_load"]


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8f_per_year_health_ts_year_and_every_check_passes(run):
    r = t8f(run)
    for c in ("my.ts_year", "ts.weights", "ts.assignment", "ts.data_copy", "ts.fit", "my.weights", "my.omega", "my.capacity",
              "my.zero_profit", "my.decomposition", "storage.no_interyear", "price_setter.unexplained"):
        assert r.status(c) == "pass", c
    assert r.failing() == []
    ids = r.health.checks["check_id"]
    assert not ids.duplicated().any(), "one health row per check_id = the worst year (7.0.12 item 5)"


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8f_per_year_rents_and_prices_use_the_year_weights(run):
    """n = L = 1 and both builds interior: R_{r,y} = a_r with R = sum_p w_{y,p} sum_t mu (7.0.12 item 3), and the weighted
    price sums give the screening identities: 12 peak hours pay the peaker, all 8,784 hours pay the base unit."""
    r = t8f(run)
    rents = r.csv("rents").set_index(["resource_id", "year"]).rent_cap_usd_mw_yr
    zh = r.csv("zone_hourly")
    for y in YEARS:
        for res, (a, _mc) in CAND.items():
            assert rents.loc[(res, y)] == pytest.approx(a, rel=RENT_REL), (res, y)
        z = zh[zh.year == y]
        assert z.weight_hours.sum() == pytest.approx(8784, abs=1e-9)
        assert (z.weight_hours * (z.lmp_usd_mwh - 20.0)).sum() == pytest.approx(150_000.0, rel=RENT_REL)
        peak = z[(_period(z) == "p002") & z.t.between(PEAK_T.start, PEAK_T.stop - 1)]
        assert (peak.demand_mw == D_PEAK).all() and (z.demand_mw.drop(peak.index) == D_FLAT).all()
        assert (peak.weight_hours * (peak.lmp_usd_mwh - 80.0)).sum() == pytest.approx(60_000.0, rel=RENT_REL)


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_fingerprint_carries_periods_by_year_sha(run):
    """7.0.12 item 6. F8-5-5: read as the SHA-256 of the `periods_by_year.csv` bytes, as `periods_sha256` is today."""
    r = t8f(run)
    digest = hashlib.sha256((r.out / "periods_by_year.csv").read_bytes()).hexdigest()
    assert digest in json.dumps(r.fp.components, default=str)
    other = t8f(run, "shared")
    assert r.fp.sha256 != other.fp.sha256


# ---------------------------------------------------------------- T8f shared (hourly table on the case periods)
@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8f_shared_misses_the_moved_peak(run):
    r = t8f(run, "shared")
    assert r.z == pytest.approx(Z_T8F_SHARED, rel=Z_REL)
    b = r.builds()
    assert b.loc[("base", 2025), "x"] == pytest.approx(100, rel=BUILD_REL)
    assert b.loc[("peaker", 2025), "x"] == pytest.approx(50, rel=BUILD_REL)
    assert b.loc[("base", 2026), "x"] == pytest.approx(100 * S_2026, rel=BUILD_REL)
    assert b.loc[("peaker", 2026), "x"] == pytest.approx(0, abs=CAP_ABS)
    assert _year_pv(r.csv("pv_cost_by_year"), 2026) == pytest.approx(32_590_330.58, rel=Z_REL)
    zh = r.csv("zone_hourly")
    assert zh[zh.year == 2026].demand_mw.max() == pytest.approx(100 * S_2026, rel=1e-12)       # no 150 MW hour in 2026


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8f_shared_outputs_keep_periods_csv_and_rescale_per_year(run):
    r = t8f(run, "shared")
    assert r.has("periods") and not r.has("periods_by_year")
    _check_year_periods(r.csv("periods"), 2026, select_year=2025)          # the periods of load.csv: b1, b40
    assert "year" not in r.csv("block_map").columns
    rs = r.csv("ts_rescale")
    assert rs.columns[0] == "year"                                         # only ts_rescale gains `year` (7.0.12 item 6)
    s = rs[rs.series == "load:A"].set_index("year").s_q
    assert float(s[2025]) == 1.0 and float(s[2026]) == pytest.approx(S_2026, rel=1e-14)
    assert "my.ts_year" not in set(r.health.checks["check_id"])            # only under per_year (7.0.12 item 5)
    for c in ("ts.data_copy", "ts.weights", "ts.assignment", "my.weights"):
        assert r.status(c) == "pass", c
    assert r.failing() == []


# ---------------------------------------------------------------- identities (T8e; 7.0.12 item 8)
def assert_same_lp(a, b) -> None:
    """Byte-identical LP: matrix, bounds, costs and labels."""
    assert a.a.shape == b.a.shape
    ma, mb = a.a.tocsr().copy(), b.a.tocsr().copy()
    for m in (ma, mb):
        m.sum_duplicates()
        m.sort_indices()
    for f in ("indptr", "indices", "data"):
        assert np.array_equal(getattr(ma, f), getattr(mb, f)), f
    for f in ("c", "row_lo", "row_hi", "col_lo", "col_hi"):
        assert np.array_equal(getattr(a, f), getattr(b, f)), f
    for side in ("rows", "cols"):
        x, y = getattr(a, side), getattr(b, side)
        assert list(x) == list(y), side
        for k in x:
            assert (x[k].name, x[k].dims, x[k].offset, x[k].shape) == (y[k].name, y[k].dims, y[k].offset, y[k].shape), k
            assert x[k].ids == y[k].ids, f"labels of {side} block {k}"


def _lp(cd: Path):
    from capex.config import Scaling
    from capex.data import load_case
    from capex.model import build_lp
    case = load_case(cd)
    return case, build_lp(case, Scaling() if case.switches.get("scaling", True) else Scaling.off())


def _same_every_year(cd, cfg):
    set_table(cd, cfg, "load_hourly_by_year", hourly_table({y: year_series(2025) for y in YEARS}), gz=True)


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8e_small_identical_years_per_year_lp_and_z_equal_shared(tmp_path):
    """T8e on the toy (fast tier): the 2025 series in both years -> every year selects the shared periods; LP byte-identical to
    `shared`, Z bit-identical, `periods_by_year` rows = the `periods.csv` rows of `shared`, same `block_map` every year."""
    runs = {m: Run(stage("T8f", tmp_path / m, switches={"my.ts": m}, edit=_same_every_year), tmp_path / m / "out")
            for m in ("shared", "per_year")}
    assert_same_lp(runs["shared"].sv.lp, runs["per_year"].sv.lp)
    assert runs["shared"].z == runs["per_year"].z
    assert runs["shared"].z == pytest.approx(Z_T8F_PER_YEAR, rel=Z_REL)
    per, bm = runs["per_year"].csv("periods_by_year"), runs["per_year"].csv("block_map")
    for y in YEARS:
        pd.testing.assert_frame_equal(per[per.year == y].drop(columns="year").reset_index(drop=True), runs["shared"].csv("periods"))
        pd.testing.assert_frame_equal(bm[bm.year == y].drop(columns="year").reset_index(drop=True), runs["shared"].csv("block_map"))
    assert runs["per_year"].status("my.ts_year") == "pass" and runs["per_year"].failing() == []


COLLAPSE = "rts_gmlc_x_my_collapse"


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t8e_collapse_per_year_lp_is_byte_identical_to_shared(tmp_path):
    """T8e (formulation 10): identical data every year -> every year selects the shared periods; LP byte-identical.
    F8-5-2: load and build only (about 1.3 s per case on the F-0.8 code, so fast tier, no `ci` mark); no solve here
    (792,500 rows, minutes): with a byte-identical LP and a deterministic solver Z is bit-identical, and the solved identity
    is tested on the toy above. The solved run on this case belongs to the Actions runs (G8-8)."""
    shared_case, shared = _lp(CASES / COLLAPSE)
    case, lp = _lp(stage(COLLAPSE, tmp_path, switches={"my.ts": "per_year"}, version="F-0.9", siblings=("rts_gmlc", "rts_gmlc_x")))
    assert_same_lp(shared, lp)
    years = _cfg(CASES / COLLAPSE)["switches"]["my.years"]
    from capex import ts
    tables = _per_year_tables(case)
    per, bm = tables["periods_by_year"], tables["block_map"]
    assert list(per.columns) == ["year"] + PERIOD_COLUMNS and sorted(per.year.unique()) == years
    want_per, want_bm = (ts.output_tables(shared_case)[k].reset_index(drop=True) for k in ("periods", "block_map"))
    for y in years:
        pd.testing.assert_frame_equal(per[per.year == y].drop(columns="year").reset_index(drop=True), want_per)
        pd.testing.assert_frame_equal(bm[bm.year == y].drop(columns="year").reset_index(drop=True), want_bm)
        assert per[per.year == y].weight_blocks.sum() == pytest.approx(366 / 3, abs=1e-9)


def _per_year_tables(case) -> dict[str, pd.DataFrame]:
    """Helper (interface assumption): the hook-13 tables of a loaded `per_year` case, as `capex.ts.output_tables` gives them
    for a shared case (`periods_by_year`, `block_map` with `year`)."""
    from capex import ts
    return ts.output_tables(case)


# ---------------------------------------------------------------- load_hourly_by_year = scaled profile (7.0.12 item 4)
def _scaled_hourly(cd: Path, cfg: dict, factors: dict[int, float]) -> None:
    """Replace `load_by_year` by the hourly table lambda_y * load.csv (the product a scalar factor would form)."""
    load = pd.read_csv(cd / cfg["tables"]["load"]["file"], float_precision="round_trip")
    prov = {**_prov_row(), "basis": "docs/formulation.md section 7.0.12 item 4: scaled profile fixture"}
    parts = [load.assign(year=y, demand_mw=load.demand_mw * lam)[["zone", "year", "period_id", "t", "demand_mw"]]
             for y, lam in factors.items()]
    df = pd.concat(parts, ignore_index=True)
    for k, v in prov.items():
        df[k] = v
    set_table(cd, cfg, "load_by_year", None)
    set_table(cd, cfg, "load_hourly_by_year", df)


def _scalar_table(factors: dict[int, float]) -> pd.DataFrame:
    return pd.DataFrame([dict(zone="A", year=y, load_factor=lam, **_prov_row()) for y, lam in factors.items()])


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_hourly_table_equal_to_scaled_profile_is_the_scalar_lp_unclustered(tmp_path):
    """T7b (one 72-h period, lambda = 1.0, 1.2, 1.4): the hourly table lambda_y * D gives the F-0.8 LP exactly."""
    lam = dict(zip(Y3, pd.read_csv(CASES / "T7b" / "load_by_year.csv", float_precision="round_trip").load_factor))
    assert lam == {2025: 1.0, 2030: 1.2, 2035: 1.4}
    scalar = Run(stage("T7b", tmp_path / "scalar"), tmp_path / "scalar" / "out")
    hourly = Run(stage("T7b", tmp_path / "hourly", version="F-0.9", edit=lambda cd, cfg: _scaled_hourly(cd, cfg, lam)),
                 tmp_path / "hourly" / "out")
    assert_same_lp(scalar.sv.lp, hourly.sv.lp)
    assert scalar.z == hourly.z
    assert hourly.failing() == []


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_hourly_table_equal_to_scaled_profile_is_the_scalar_lp_clustered(tmp_path):
    """T8f under `shared`, lambda = 1, 2 (powers of two, so s_{z,y} = s_z and s (lambda D) = lambda (s D) hold bit for bit):
    the hourly table lambda_y * load.csv gives the LP of the same case with `load_by_year`. The scalar side is declared F-0.8
    (`my.ts: shared` and `load_by_year` are F-0.8 inputs, A10)."""
    lam = {2025: 1.0, 2026: 2.0}

    def scalar_edit(cd, cfg):
        set_table(cd, cfg, "load_hourly_by_year", None)
        set_table(cd, cfg, "load_by_year", _scalar_table(lam))
    scalar = Run(stage("T8f", tmp_path / "scalar", drop=("my.ts",), version="F-0.8", edit=scalar_edit), tmp_path / "scalar" / "out")
    hourly = Run(stage("T8f", tmp_path / "hourly", switches={"my.ts": "shared"}, edit=lambda cd, cfg: _scaled_hourly(cd, cfg, lam)),
                 tmp_path / "hourly" / "out")
    assert_same_lp(scalar.sv.lp, hourly.sv.lp)
    assert scalar.z == hourly.z
    assert scalar.z == pytest.approx(3 * Z_T8F_YEAR, rel=Z_REL)             # 2026 is 2025 doubled: Z = (1 + 2) Z_y
    assert hourly.failing() == []


def test_scalar_side_of_the_clustered_fixture_runs_today(tmp_path):
    """Control for the test above (F-0.8 code): T8f with `load_by_year` 1, 2 solves to 3 Z_y with all checks passing."""
    def scalar_edit(cd, cfg):
        set_table(cd, cfg, "load_hourly_by_year", None)
        set_table(cd, cfg, "load_by_year", _scalar_table({2025: 1.0, 2026: 2.0}))
    r = Run(stage("T8f", tmp_path, drop=("my.ts",), version="F-0.8", edit=scalar_edit), tmp_path / "out")
    assert r.z == pytest.approx(3 * Z_T8F_YEAR, rel=Z_REL) and r.failing() == []
    b = r.builds()
    assert b.loc[("base", 2026), "x"] == pytest.approx(200, rel=BUILD_REL) and b.loc[("peaker", 2026), "x"] == pytest.approx(100, rel=BUILD_REL)


# ---------------------------------------------------------------- loader rules (data-schema 6 rule 14; 7.0.1, 7.0.12)
def _both_tables(cd, cfg):
    set_table(cd, cfg, "load_by_year", _scalar_table({y: 1.0 for y in YEARS}))


def _neither_table(cd, cfg):
    set_table(cd, cfg, "load_hourly_by_year", None)


def _missing_hour(cd, cfg):
    df = hourly_table({y: year_series(y) for y in YEARS})
    set_table(cd, cfg, "load_hourly_by_year", df[~((df.year == 2026) & (df.period_id == "p090") & (df.t == 40))], gz=True)


def _missing_year(cd, cfg):
    set_table(cd, cfg, "load_hourly_by_year", hourly_table({2025: year_series(2025)}), gz=True)


def _switch(**sw):
    def edit(cd, cfg):
        cfg["switches"].update({k.replace("__", "."): v for k, v in sw.items()})
    return edit


def _drop_switch(*keys):
    def edit(cd, cfg):
        for k in keys:
            cfg["switches"].pop(k)
    return edit


def _version(v):
    def edit(cd, cfg):
        cfg["formulation_version"] = v
    return edit


def _single_with_table(cd, cfg):
    cfg["switches"] = {k: v for k, v in cfg["switches"].items() if not k.startswith("my.")}


# name -> (base my.ts of the control, edit that must be rejected)
BAD = {
    "both_load_tables": ("per_year", _both_tables),
    "both_load_tables_shared": ("shared", _both_tables),
    "neither_load_table": ("shared", _neither_table),
    "hourly_missing_one_hour": ("per_year", _missing_hour),
    "hourly_missing_a_year": ("shared", _missing_year),
    "hourly_table_at_f08": ("shared", _version("F-0.8")),
    "per_year_at_f08": ("per_year", _version("F-0.8")),
    "hourly_without_multi": ("shared", _single_with_table),
    "per_year_full_blocks": ("per_year", _drop_switch("ts.mode", "ts.n_periods", "ts.shoulder.k")),
    "per_year_ts_mode_full_blocks": ("per_year", _switch(ts__mode="full_blocks")),
    "my_ts_unknown_value": ("per_year", _switch(my__ts="by_year")),
    "perpetuity_rho_zero_at_f09": ("per_year", _switch(my__eoh="perpetuity")),
}


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
@pytest.mark.parametrize("fault", sorted(BAD))
def test_loader_rejects_with_dataerror_and_control_loads(tmp_path, fault):
    from capex.data import load_case
    from capex.errors import DataError
    mode, edit = BAD[fault]
    load_case(stage("T8f", tmp_path / "ok", switches={"my.ts": mode}))     # control: the unedited toy must load
    cd = stage("T8f", tmp_path / "bad", switches={"my.ts": mode}, edit=edit)
    with pytest.raises(DataError):
        load_case(cd)


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_both_load_tables_error_names_the_tables(tmp_path):
    from capex.data import load_case
    from capex.errors import DataError
    cd = stage("T8f", tmp_path, edit=_both_tables)
    with pytest.raises(DataError, match="load_by_year") as err:
        load_case(cd)
    assert "load_hourly_by_year" in str(err.value)


def test_explicit_shared_and_perfect_stay_valid_and_unchanged_in_an_f08_case(tmp_path):
    """7.0.1 last sentence + A10: explicit `my.ts: shared` / `my.foresight: perfect` in an F-0.8 case load and give the LP of
    the case without the keys. Passes on the F-0.8 code and must keep passing."""
    _c0, base = _lp(stage("T7b", tmp_path / "a"))
    _c1, explicit = _lp(stage("T7b", tmp_path / "b", switches={"my.ts": "shared", "my.foresight": "perfect"}))
    assert_same_lp(base, explicit)


def test_f09_declared_shared_case_without_hourly_table_is_the_f08_lp(tmp_path):
    """7.0.12 item 8: `my.ts` shared (or absent) and no hourly table = the F-0.8 LP, also when the case declares F-0.9.
    Whichever Gate 8 item first lets the loader read F-0.9 must satisfy this, so the expected failure is tied to the version
    list and not to G8-6 (F8-5-6)."""
    import capex
    if "F-0.9" not in capex.ACCEPTED_FORMULATIONS:
        pytest.xfail("Gate 8: the loader does not read formulation_version F-0.9 yet (G8-4 / G8-6)")
    _c0, base = _lp(stage("T7b", tmp_path / "a"))
    for i, sw in enumerate(({}, {"my.ts": "shared"})):
        _c, f09 = _lp(stage("T7b", tmp_path / f"f09_{i}", switches=sw, version="F-0.9"))
        assert_same_lp(base, f09)


# ---------------------------------------------------------------- mutation hooks M33, M34 (7.0.12 item 7)
def _capex_modules_with(name: str, obj) -> list:
    return [m for k, m in list(sys.modules.items()) if (k == "capex" or k.startswith("capex.")) and getattr(m, name, None) is obj]


def _load_with(monkeypatch, patches: list[tuple[object, str, object]], cd: Path):
    """`load_case(cd)` with the patches active only during the load (the transform runs before any LP, 7.0.12)."""
    from capex.data import load_case
    with monkeypatch.context() as m:
        for mod, name, new in patches:
            m.setattr(mod, name, new)
        return load_case(cd)


def _m33_seam(monkeypatch, cd: Path):
    """M33: every year's transform is fed with the first year's load and fleet. Seam: `capex.ts.aggregate._clustered`
    (tables, cfg, year, src, space, fleet), called once per model year under `per_year`; later calls get the first call's data."""
    import capex.ts.aggregate as agg
    orig, first, hits = agg._clustered, {}, {"calls": 0, "changed": 0}

    def bad(tables, cfg, year, src, space, fleet):
        hits["calls"] += 1
        if not first:
            first.update(tables=tables, src=src, space=space, fleet=fleet)
        elif not np.array_equal(src.demand, first["src"].demand):
            hits["changed"] += 1
        return orig(first["tables"], cfg, year, first["src"], first["space"], first["fleet"])
    case = _load_with(monkeypatch, [(agg, "_clustered", bad)], cd)
    assert hits["calls"] >= 2 and hits["changed"] >= 1, f"vacuity guard (adjust _m33_seam to the builder's per-year call): {hits}"
    return case


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_m33_first_year_data_in_every_year_fails_ts_year_and_t8f(run, tmp_path, monkeypatch):
    control = t8f(run)
    assert control.status("my.ts_year") == "pass" and control.failing() == []
    m = Run(None, tmp_path / "mut", case=_m33_seam(monkeypatch, stage("T8f", tmp_path)))
    assert m.status("my.ts_year") == "fail", m.failing()
    per = m.csv("periods_by_year")                                          # T8f itself: the 2026 forced block is not b90
    assert per[(per.year == 2026) & (per.rep_kind == "forced")].source_start_date.tolist() != [block_date(90)]
    with pytest.raises(AssertionError):
        _check_year_periods(per[per.year == 2026].drop(columns="year"), 2026)


def _m34_seam(monkeypatch, cd: Path):
    """M34: under `shared` with the hourly table, s_{z,y} replaced by the case-level s_z. Seam: `capex.ts.profiles.factors`
    (the 7.1.6 factor): after the first call (the case-level transform of `load.csv`) every call returns the first result."""
    import capex.ts.profiles as prof
    orig, first, hits = prof.factors, {}, {"calls": 0, "changed": 0}

    def bad(total, pre, w, forced):
        hits["calls"] += 1
        s = orig(total, pre, w, forced)
        if "s" not in first:
            first["s"] = s
        elif s.shape == first["s"].shape and not np.array_equal(s, first["s"]):
            hits["changed"] += 1
            return first["s"]
        return s
    case = _load_with(monkeypatch, [(mod, "factors", bad) for mod in _capex_modules_with("factors", orig)], cd)
    assert hits["calls"] >= 2 and hits["changed"] >= 1, f"vacuity guard (adjust _m34_seam to the builder's s_(z,y) code): {hits}"
    return case


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_m34_case_level_rescale_factor_fails_data_copy_and_t8f_shared(run, tmp_path, monkeypatch):
    control = t8f(run, "shared")
    assert control.status("ts.data_copy") == "pass" and control.failing() == []
    m = Run(None, tmp_path / "mut", case=_m34_seam(monkeypatch, stage("T8f", tmp_path, switches={"my.ts": "shared"})))
    assert m.status("ts.data_copy") == "fail", m.failing()
    assert m.z != pytest.approx(Z_T8F_SHARED, rel=1e-6)                    # the T8f shared value fails
    assert m.z == pytest.approx(68_184_000.0, rel=Z_REL)                    # and is the mutant's own optimum (s = 1 in 2026)


# ================================================================ perpetuity (7.0.5 F-0.9 rule, F8-0-5)
T8G = {"T1": 857_304_000.0, "T7p_off": 578_025_000.0, "T5b_screen": None}   # spec values; None = 21 x the product's single-year Z


def restate_years(cd: Path, rho: float, eoh: str | None, version: str = "F-0.9", life: int = 20) -> None:
    """A single-year toy as `my.mode: multi`, `my.years: [model_year]`, with year tables restating the case (7.0.10, T8g)."""
    cfg = _cfg(cd)
    years = [cfg["model_year"]]
    p = {**_prov_row(), "basis": "docs/formulation.md section 10 T8g restatement"}
    res = pd.read_csv(cd / "resources.csv", float_precision="round_trip")
    cand = res["status"] == "candidate"
    life_col = res["life_yr"].astype("float") if "life_yr" in res else pd.Series(np.nan, index=res.index)
    res["life_yr"] = life_col.where(~(cand & life_col.isna()), life).astype("Int64")
    res.to_csv(cd / "resources.csv", index=False)
    cfg["tables"]["resources"] = {"file": "resources.csv", "sha256": _sha(cd / "resources.csv")}
    col = lambda r, c: r[c] if c in r and pd.notna(r[c]) else ""           # noqa: E731
    names = ["capex_usd_mw", "capex_usd_mwh", "fom_usd_mw_yr", "fom_usd_mwh_yr", "cfix_override_usd_mw_yr",
             "cfix_e_override_usd_mwh_yr", "xmax_mw", "xmax_mwh", "dollar_year"]
    set_table(cd, cfg, "existing_by_year", pd.DataFrame(
        [dict(resource_id=r.resource_id, year=y, k0_mw=r.k0_mw, e0_mwh=col(r, "e0_mwh"), **p) for _, r in res.iterrows() for y in years]))
    set_table(cd, cfg, "load_by_year", pd.DataFrame(
        [dict(zone=z, year=y, load_factor=1.0, **p) for z in pd.read_csv(cd / "zones.csv")["zone_id"] for y in years]))
    set_table(cd, cfg, "fuel_by_year", pd.DataFrame(columns=["fuel_hub", "year", "price_factor", *p]))
    set_table(cd, cfg, "candidate_by_vintage", pd.DataFrame(
        [dict(resource_id=r.resource_id, build_year=y, **{c: col(r, c) for c in names}, **p)
         for _, r in res[cand].iterrows() for y in years], columns=["resource_id", "build_year", *names, *p]))
    cfg["formulation_version"] = version
    cfg["switches"] = {**(cfg.get("switches") or {}), "my.mode": "multi", "my.years": years, "my.discount_rate": rho}
    if eoh:
        cfg["switches"]["my.eoh"] = eoh
    _write_cfg(cd, cfg)


def _restated(name: str, tmp: Path, version: str) -> Path:
    cd = stage(name, tmp)
    restate_years(cd, RHO, "perpetuity", version)
    return cd


def _single(name: str, tmp: Path):
    from capex.data import load_case
    from capex.run import solve_case
    return solve_case(load_case(stage(name, tmp)))


def test_t8g_single_year_goldens_have_the_spec_objective(tmp_path):
    """Control (F-0.8 code): the single-year Z of the T8g base cases, on which the 21 x values rest."""
    assert float(_single("T1", tmp_path / "a").z_total) == pytest.approx(z_t1_single(), rel=Z_REL)
    assert float(_single("T7p_off", tmp_path / "b").z_total) == pytest.approx(27_525_000.0, rel=Z_REL)


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
@pytest.mark.parametrize("name", sorted(T8G))
def test_t8g_perpetuity_n1_is_the_single_year_lp_times_21(tmp_path, name):
    single = Run(stage(name, tmp_path / "s"), tmp_path / "s" / "out")
    r = Run(_restated(name, tmp_path / "m", "F-0.9"), tmp_path / "m" / "out")
    assert r.z == pytest.approx(21.0 * single.z, rel=Z_REL)
    if T8G[name] is not None:
        assert r.z == pytest.approx(T8G[name], rel=Z_REL)
    cap = single.csv("capacity").set_index("resource_id")
    b = r.builds()
    assert len(b) and (b["column"] == "x").all()
    for (rid, _v), row in b.iterrows():
        assert row["x"] == pytest.approx(cap.loc[rid, "new_mw"], rel=BUILD_REL, abs=CAP_ABS), rid          # builds = single-year builds
        assert row["pva"] == pytest.approx(21.0, rel=COEF_REL)                                           # DF(y1) (1 + rho) / rho
        assert row["omega_life"] == pytest.approx(21.0, rel=COEF_REL)
    # every coefficient is 21 x the single-year coefficient: the LP is the single-year LP times (1 + rho) / rho (7.0.5)
    assert r.sv.lp.a.shape == single.sv.lp.a.shape
    assert np.allclose(r.sv.lp.c, 21.0 * single.sv.lp.c, rtol=1e-12, atol=0.0)
    for c in ("my.omega", "my.zero_profit", "my.weights", "my.decomposition"):
        assert r.status(c) == "pass", c
    assert r.failing() == []


def _t7c(tmp: Path, version: str) -> Path:
    return stage("T7c", tmp, switches={"my.eoh": "perpetuity"}, version=version)


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t7c_perpetuity_f09_closed_form(tmp_path):
    r = Run(_t7c(tmp_path, "F-0.9"), tmp_path / "out")
    assert r.z == pytest.approx(677_880_000.0, rel=Z_REL)
    b = r.builds()
    om = omegas_perp(Y3, RHO)
    for v, w in zip(Y3, om):
        assert b.loc[("peaker", v), "x"] == pytest.approx(100, rel=BUILD_REL)
        assert b.loc[("peaker", v), "omega_life"] == pytest.approx(w, rel=COEF_REL)                      # L = 5: one model year each
    for v in (2025, 2030):                                                 # dead before y_N: n = 5 annuities, PVA = omega_v
        assert b.loc[("peaker", v), "pva"] == pytest.approx(pv(RHO, v, 5, 2025), rel=COEF_REL)
    assert b.loc[("peaker", 2035), "pva"] == pytest.approx(perp(RHO, 2035, 2025), rel=COEF_REL)
    assert b.loc[("peaker", 2035), "c_pv_usd"] == pytest.approx(60_000.0 * perp(RHO, 2035, 2025), rel=COEF_REL)
    assert b.loc[("peaker", 2035), "c_pv_usd"] == pytest.approx(773_530.6995, abs=5e-5)
    for c in ("my.omega", "my.zero_profit", "my.capacity", "my.decomposition"):
        assert r.status(c) == "pass", c
    assert r.failing() == []


def test_a10_f08_perpetuity_case_keeps_the_f08_coefficients(tmp_path):
    """A10 (7.0.5): a case declaring F-0.8 keeps the F-0.8 rule (every vintage pays n_r annuities) after F-0.9 is built.
    Passes on the F-0.8 code and must keep passing."""
    r = Run(_t7c(tmp_path, "F-0.8"), tmp_path / "out")
    b = r.builds()
    for v in Y3:
        assert b.loc[("peaker", v), "pva"] == pytest.approx(pv(RHO, v, 5, 2025), rel=COEF_REL), v
        assert b.loc[("peaker", v), "x"] == pytest.approx(100, rel=BUILD_REL)
    assert b.loc[("peaker", 2035), "c_pv_usd"] == pytest.approx(167_449.1559, abs=5e-5)
    assert b.loc[("peaker", 2035), "omega_life"] == pytest.approx(perp(RHO, 2035, 2025), rel=COEF_REL)   # omega_N was already infinite-span
    assert r.z == pytest.approx(z_t7c_perp("F-0.8"), rel=Z_REL)
    assert r.status("my.omega") == "pass"


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_a10_same_case_two_versions_differ_only_by_the_rule(tmp_path):
    """The F-0.8 and F-0.9 copies of T7c-perpetuity: same matrix, bounds and hourly costs; only the cost of the vintage alive
    at y_N differs, by the factor perp / pv_factor(n)."""
    _a, old = _lp(_t7c(tmp_path / "f08", "F-0.8"))
    _b, new = _lp(_t7c(tmp_path / "f09", "F-0.9"))
    xb = old.cols["x"]
    diff = np.flatnonzero(old.c != new.c)
    assert list(diff) == [xb.offset + 2], "only x[peaker, 2035] changes"
    assert new.c[diff[0]] / old.c[diff[0]] == pytest.approx(perp(RHO, 2035, 2025) / pv(RHO, 2035, 5, 2025), rel=COEF_REL)
    import dataclasses
    assert_same_lp(old, dataclasses.replace(new, c=old.c))


# ---------------------------------------------------------------- mutation hook M35 (8 hook 18)
def _m35_pv_seam(monkeypatch, cd: Path, y_last: int, n: int):
    """M35: a vintage alive at y_N charged n_r annuities (the F-0.8 rule) in an F-0.9 case. Seam: 7.0.5 evaluates the F-0.9
    coefficient as `pv_factor(rho, v, 1, y1) * (1 + rho) / rho`; calls with span 1 and v < y_N (not omega_N, whose start is
    y_N) return `pv_factor(rho, v, n, y1) * rho / (1 + rho)`, so the product is the F-0.8 value. Use a case whose spans are > 1."""
    import capex.econ as econ
    orig, hits = econ.pv_factor, {"n": 0}

    def bad(rho, start, span, base):
        if span == 1 and start < y_last:
            hits["n"] += 1
            return orig(rho, start, n, base) * rho / (1.0 + rho)
        return orig(rho, start, span, base)
    patches = [(mod, "pv_factor", bad) for mod in _capex_modules_with("pv_factor", orig)]
    case = _load_with(monkeypatch, patches, cd)
    assert hits["n"] >= 2, f"vacuity guard (adjust _m35_pv_seam to the builder's perpetuity code): {hits}"
    return case


def _t7b_perp(tmp: Path) -> Path:
    return stage("T7b", tmp, switches={"my.eoh": "perpetuity"}, version="F-0.9")


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_t7b_perpetuity_f09_coefficients_and_health(run):
    """T7b (n = L = 20, years 2025/2030/2035): every vintage is alive at y_N, so every PVA is DF(v) (1 + rho) / rho."""
    r = run("t7b_perp", _t7b_perp)
    b = r.builds()
    om = omegas_perp(Y3, RHO)
    for i, v in enumerate(Y3):
        assert b.loc[("peaker", v), "pva"] == pytest.approx(perp(RHO, v, 2025), rel=COEF_REL), v
        assert b.loc[("peaker", v), "c_pv_usd"] == pytest.approx(60_000.0 * perp(RHO, v, 2025), rel=COEF_REL), v
        assert b.loc[("peaker", v), "omega_life"] == pytest.approx(sum(om[i:]), rel=COEF_REL), v
    for c in ("my.omega", "my.zero_profit", "my.capacity", "my.decomposition"):
        assert r.status(c) == "pass", c
    assert r.failing() == []


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_m35_f08_rule_in_an_f09_case_fails_omega(run, tmp_path, monkeypatch):
    control = run("t7b_perp", _t7b_perp)
    assert control.status("my.omega") == "pass" and control.failing() == []
    m = Run(None, tmp_path / "mut", case=_m35_pv_seam(monkeypatch, _t7b_perp(tmp_path), y_last=2035, n=20))
    assert m.status("my.omega") == "fail", m.failing()
    b = m.builds()
    assert b.loc[("peaker", 2030), "pva"] == pytest.approx(pv(RHO, 2030, 20, 2025), rel=1e-9), "the mutant is not the F-0.8 rule"


@pytest.mark.xfail(strict=True, reason="Gate 8 G8-6: per_year, load_hourly_by_year and the F-0.9 perpetuity rule are not built yet")
def test_m35_fails_t8g(tmp_path, monkeypatch):
    """T8g must fail under M35. With N = 1 the pv_factor seam cannot tell PVA from omega_N (same arguments), so the mutant is
    made at the LP: each build column's cost becomes a * pv_factor(rho, y1, n, y1) instead of a * (1 + rho) / rho (cfix
    override, FOM term 0, T1). The T8g assertions (Z = 21 Z_single, builds = single-year builds) must then fail."""
    import capex.run as run_mod
    import dataclasses
    control = Run(_restated("T1", tmp_path / "c", "F-0.9"), tmp_path / "c" / "out")
    assert control.z == pytest.approx(T8G["T1"], rel=Z_REL) and control.failing() == []
    orig, hits = run_mod.build_lp, {"n": 0}

    def mutate(case, *a, **k):
        lp = orig(case, *a, **k)
        xb = lp.cols["x"]
        c = lp.c.copy()
        c[xb.offset:xb.offset + xb.size] *= pv(RHO, 2025, 20, 2025) / 21.0          # restate_years: life_yr 20
        hits["n"] += xb.size
        return dataclasses.replace(lp, c=c)
    monkeypatch.setattr(run_mod, "build_lp", mutate)
    m = Run(_restated("T1", tmp_path / "m", "F-0.9"), tmp_path / "m" / "out")
    assert hits["n"] == 2, f"vacuity guard: {hits}"
    assert m.z != pytest.approx(T8G["T1"], rel=1e-6)
    b = m.builds().reset_index().set_index("resource_id").x
    assert not (b["base"] == pytest.approx(120, rel=1e-6) and b["peaker"] == pytest.approx(30, rel=1e-6))


if __name__ == "__main__":
    if sys.argv[1:] == ["--write"]:
        write_t8f(CASES / "T8f")
        print("wrote", CASES / "T8f")
