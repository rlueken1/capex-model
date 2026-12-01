#!/usr/bin/env python3
"""Generate the synthetic Gate 5 T6 cases and the daily-gas fixture (G5-3; docs/gates/gate-5.md section 3, rows T6b/T6d/T6e/T6f/T6i).

Usage:  python scripts/make_t6_cases.py [--out-root cases]
Deterministic (closed-form series, no randomness, no network); rerunning reproduces every output byte-for-byte, including the sha256 values
in case.yaml. Stdlib + pandas/numpy/yaml only. Every value is `assumed` (source_id `synthetic_t6`, confidence low): these are fixtures, not data.

Cases written (one zone `A`, existing fleet only; coal 500 MW, gas CC 600, gas CT 300, wind 500, PV 400; firm 1400 MW vs load <= ~1250 MW):
  T6_365day_ld  T6_365day plus one long-duration storage, storage.inter_period = all (G5-9-fix1; remainder year with linked storage)
  T6_365day   2021 (365 d): J = 121 full blocks + remainder period (r_y = 2 d, h_r = 48 h, weight 2/3). T6b, T6e. formulation_version F-0.5
              (the `remainder` rep_kind is an F-0.5 input), so the *current* loader rejects it until G5-5; see README.md.
  T6_forced   2020 (366 d, J = 122): unique load peak in block 40, net-load peak in 77, VRE drought in 95, 3-day gas spike in block 12. T6d, T6f.
  T6_fuelconst  = T6_forced with a constant gas price (no spike): fuel series dropped, `max_fuel_price` skipped. T6f.
  T6_calendar 2020: weekday-shaped vs weekend-shaped load on the real calendar, flat seasons/VRE/fuel. T6i (k = 2 clusters).
Each case dir also holds fuel_prices_daily.csv (the daily-gas fixture in the data-schema 3.6 raw-daily layout; fuel_prices.csv is derived from it).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[1]
SRC = "synthetic_t6"
VINTAGE = "G5-3"
RETRIEVED = "2026-11-28"
P = dict(source_id=SRC, vintage=VINTAGE, retrieved=RETRIEVED, method="assumed", confidence="low")
CAP = dict(coal_1=500.0, gas_cc_1=600.0, gas_ct_1=300.0, wind_1=500.0, solar_1=400.0)
GAS0, COAL0 = 3.5, 2.2          # $/MMBtu, constant series level
SPIKE = (22.0, 26.0, 24.0)      # T6d: 3-day gas spike, $/MMBtu on days 34-36 (block 12)


LD_CASE = "T6_365day_ld"
LD_STORAGE = dict(resource_id="ld_1", zone="A", type="ST", tech="storage", status="existing", k0_mw=200.0, e0_mwh=2400.0, xmax_mw=0.0,
                  xmax_mwh=0.0, vom_usd_mwh=0.0, eta_c_frac=0.92, eta_d_frac=0.92, selfdis_frac_h=0.0002, long_duration=True,
                  dollar_year=2024, **{**P, "basis": "synthetic fixture unit: 200 MW / 2400 MWh (12 h) long-duration storage with round-number "
                                       "efficiency (0.92 each way) and self-discharge, sized to cycle against the daily-varying gas price"})
def prov(basis: str) -> dict:
    return {**P, "basis": basis}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, lineterminator="\n")


# ---------------------------------------------------------------------------------------------- hourly series (closed form)
def day_hour_grid(year: int):
    d0 = dt.date(year, 1, 1)
    n = 366 if (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)) else 365
    dates = [d0 + dt.timedelta(days=i) for i in range(n)]
    d = np.repeat(np.arange(n), 24)          # 0-based day of year per hour
    h = np.tile(np.arange(24), n)            # 0-based clock hour (t = h + 1, hour-ending)
    return dates, n, d, h


def shape_hour(h):
    """Daily load shape (relative), max ~1: morning ramp and an evening peak."""
    return 0.78 + 0.10 * np.maximum(0.0, np.sin(np.pi * (h - 6) / 16.0)) + 0.12 * np.exp(-(((h - 19) / 2.0) ** 2))


def solar_cf(d, h, seasonal=True, cloud=True):
    day = np.maximum(0.0, np.sin(np.pi * (h - 6) / 12.0)) ** 1.2
    s = 0.75 + 0.25 * np.sin(2 * np.pi * (d - 80) / 365.0) if seasonal else 1.0
    c = 0.70 + 0.30 * (0.5 + 0.5 * np.sin(2 * np.pi * d / 5.3)) if cloud else 1.0
    return np.clip(day * s * c, 0.0, 1.0)


def wind_cf(d, h):
    return np.clip(0.32 + 0.25 * np.sin(2 * np.pi * d / 9.3 + 1.1) + 0.08 * np.sin(2 * np.pi * h / 24.0 + 2.0), 0.02, 1.0)


def gas_daily(n, seasonal=True):
    d = np.arange(n)
    if not seasonal:
        return np.full(n, GAS0)
    return GAS0 + 0.8 * np.sin(2 * np.pi * d / 365.0 + 4.0) + 0.4 * np.sin(2 * np.pi * d / 6.7)


def block_slices(n_days: int):
    """Block j (1-based) = days 3j-2..3j; remainder block J+1 has 24 (n_days mod 3) hours (formulation 7.1.1)."""
    J, r = divmod(n_days, 3)
    sl = {j: slice(72 * (j - 1), 72 * j) for j in range(1, J + 1)}
    if r:
        sl[J + 1] = slice(72 * J, 72 * J + 24 * r)
    return J, r, sl


# ---------------------------------------------------------------------------------------------- the four series sets
def build_series(kind: str, year: int) -> dict:
    dates, n, d, h = day_hour_grid(year)
    wk = np.array([dates[i].weekday() for i in d])          # 0 = Monday
    weekend = wk >= 5
    gas = gas_daily(n)
    wind, solar = wind_cf(d, h), solar_cf(d, h)
    day_factor = 1.0 + 0.12 * np.cos(2 * np.pi * (d - 20) / 365.0)
    load = 1000.0 * day_factor * np.where(weekend, 0.95, 1.0) * shape_hour(h)
    info = {}
    if kind == "calendar":
        # two day types on the real calendar (PJM on-peak = HE08-HE23 = h 7..22, Mon-Fri, no holidays); flat season/VRE/fuel; NO trend
        # (G5-8b): blocks of the same start weekday are identical, so the medoid tie rule (formulation 7.1.4(3): earliest block) fixes the
        # representatives and the on-peak mismatch is hand-countable (n_periods = 2: Sat-start rep for Sun-start blocks, 17/262)
        onpk = (h >= 7) & (h <= 22)
        weekday_shape = np.where(onpk, 1000.0 + 150.0 * np.exp(-(((h - 19) / 2.5) ** 2)), 650.0)
        weekend_shape = 650.0 + 60.0 * np.maximum(0.0, np.sin(np.pi * (h - 8) / 14.0))
        load = np.where(weekend, weekend_shape, weekday_shape)
        wind = np.full(n * 24, 0.30)
        solar = solar_cf(d, h, seasonal=False, cloud=False)
        gas = np.full(n, GAS0)
    elif kind == "forced":
        J, _, sl = block_slices(n)
        gas = gas_daily(n)
        gas[33:36] = SPIKE                                   # days 34-36 = block 12
        base_max = load.max()
        # block 40 (days 118-120): unique load peak, wind high so its net load stays below block 77's
        i40 = 118 * 24 + 19
        load[i40 - 1], load[i40], load[i40 + 1] = 0.97 * 1.06 * base_max, 1.06 * base_max, 0.97 * 1.06 * base_max
        wind[i40 - 1:i40 + 2] = 0.5
        # block 77 (days 229-231): unique net-load peak (evening, no wind, no sun), load below block 40's peak
        i77 = 229 * 24 + 19
        load[i77 - 1:i77 + 2] = 1.03 * base_max
        wind[i77 - 2:i77 + 3] = 0.0
        # block 95 (days 283-285): VRE drought, all 72 h (calm, cloudy)
        s95 = slice(282 * 24, 285 * 24)
        wind[s95] = 0.02
        solar[s95] = solar[s95] * 0.15
    elif kind == "fuelconst":
        return {**build_series("forced", year), "gas": np.full(n, GAS0), "kind": "fuelconst"}
    elif kind == "365":
        gas = gas_daily(n)
        # wind storms (CF = 1 for 14 h) in blocks 10, 50 and 100 so that rescaling can clip at A = 1 (T6e residual)
        for blk in (10, 50, 100):
            i = (3 * blk - 2) * 24 + 4                       # day 2 of the block, from 04:00
            wind[i:i + 14] = 1.0
    wind = np.where(wind < 1e-3, 0.0, np.round(wind, 6))
    solar = np.where(solar < 1e-3, 0.0, np.round(solar, 6))
    return dict(kind=kind, dates=dates, n=n, load=np.round(load, 4), wind=wind, solar=solar, gas=np.round(gas, 6),
                weekend=weekend, d=d, h=h)


def check_forced(s: dict) -> dict:
    """Independent re-derivation of the formulation 7.1.3 rules on the generated series (generator self-check; not a test of `capex`)."""
    J, _, sl = block_slices(s["n"])
    D, W, S = s["load"], s["wind"], s["solar"]
    NL = D - CAP["wind_1"] * W - CAP["solar_1"] * S
    blk = range(1, J + 1)
    peak = {j: D[sl[j]].max() for j in blk}
    peak_nl = {j: NL[sl[j]].max() for j in blk}
    vre = {j: (CAP["wind_1"] * W[sl[j]] + CAP["solar_1"] * S[sl[j]]).sum() for j in blk}
    gasm = {j: s["gas"][3 * (j - 1):3 * j].mean() for j in blk}
    out = dict(peak_load=max(blk, key=lambda j: (peak[j], -j)), peak_net_load=max(blk, key=lambda j: (peak_nl[j], -j)),
               min_renewable=min(blk, key=lambda j: (vre[j], j)), max_fuel_price=max(blk, key=lambda j: (gasm[j], -j)))
    srt = lambda m, rev: sorted(m.values(), reverse=rev)  # noqa: E731
    out["margins"] = dict(peak_load=srt(peak, True)[:2], peak_net_load=srt(peak_nl, True)[:2], min_renewable=srt(vre, False)[:2],
                          max_fuel_price=srt(gasm, True)[:2])
    return out


# ---------------------------------------------------------------------------------------------- tables
def tables_for(s: dict, case_id: str, year: int) -> dict:
    n, dates = s["n"], s["dates"]
    J, r, sl = block_slices(n)
    pid = {j: f"p{j:03d}" for j in range(1, J + (1 if r else 0) + 1)}
    rows = [dict(period_id=pid[j], weight_blocks=1.0, rep_kind="full_block", days_represented=3.0,
                 source_start_date=dates[3 * (j - 1)].isoformat()) for j in range(1, J + 1)]
    if r:
        rows.append(dict(period_id=pid[J + 1], weight_blocks=r / 3.0, rep_kind="remainder", days_represented=float(r),
                         source_start_date=dates[3 * J].isoformat()))
    periods = pd.DataFrame(rows)

    def long(vals_by_key: dict, keycol: str, valcol: str, per_day: bool = False) -> pd.DataFrame:
        parts = []
        for key, arr in vals_by_key.items():
            for j, sli in sl.items():
                seg = arr[sli] if not per_day else np.repeat(arr[3 * (j - 1):3 * (j - 1) + (sli.stop - sli.start) // 24], 24)
                parts.append(pd.DataFrame({keycol: key, "period_id": pid[j], "t": np.arange(1, len(seg) + 1), valcol: seg}))
        return pd.concat(parts, ignore_index=True)

    load = long({"A": s["load"]}, "zone", "demand_mw")
    avail = long({"wind_1": s["wind"], "solar_1": s["solar"]}, "resource_id", "availability_frac")
    fuel = long({"gas_hub": s["gas"], "coal_hub": np.full(n, COAL0)}, "fuel_hub", "price_usd_mmbtu", per_day=True)
    zones = pd.DataFrame([dict(zone_id="A", name="Synthetic single zone", rto="synthetic", **prov("synthetic fixture: single zone"))])
    load_meta = pd.DataFrame([dict(zone="A", net_of_btm=False, year=year,
                                   **prov("synthetic hourly load (closed form, scripts/make_t6_cases.py); gross load, no BTM solar in the case"))])
    spec = [("coal_1", "TH", "coal", "coal", 500.0, 10.0, 3.0), ("gas_cc_1", "TH", "gas_cc", "gas", 600.0, 7.0, 2.0),
            ("gas_ct_1", "TH", "gas_ct", "gas", 300.0, 10.5, 5.0), ("wind_1", "VRE", "wind", None, 500.0, None, None),
            ("solar_1", "VRE", "solar_pv", None, 400.0, None, None)]
    res = pd.DataFrame([dict(resource_id=i, zone="A", type=t, tech=tech, fuel=f, status="existing", k0_mw=k, xmax_mw=0.0,
                             heat_rate_mmbtu_mwh=hr, vom_usd_mwh=vom, dollar_year=2024,
                             **prov("synthetic fixture unit: round-number capacity, heat rate and VOM chosen so the merit order is coal < gas CC < gas CT "
                                    "at the constant fuel prices"))
                        for i, t, tech, f, k, hr, vom in spec])
    if case_id == LD_CASE:
        res = pd.concat([res, pd.DataFrame([LD_STORAGE])], ignore_index=True)
    finance = pd.DataFrame([dict(finance_class="synth_unused", mode="simple_crf", wacc_real_frac=0.07,
                                 **prov("placeholder required by the loader; existing fleet only, never used"))])
    avm = pd.DataFrame([dict(resource_id=i, profile_year=year, weather_year=np.nan,
                             **prov(f"synthetic closed-form {i.split('_')[0]} capacity factor (scripts/make_t6_cases.py, kind {s['kind']})"))
                        for i in ("wind_1", "solar_1")])
    fuel_map = pd.DataFrame({"fuel": ["gas", "coal"], "fuel_hub": ["gas_hub", "coal_hub"]})
    series_note = "constant 3.5 $/MMBtu" if s["kind"] in ("fuelconst", "calendar") else "daily-varying, seasonal + 6.7-day cycle"
    if s["kind"] == "forced":
        series_note += "; 3-day spike 22/26/24 $/MMBtu on days 34-36 = block 12"
    fuel_basis = {"gas_hub": f"synthetic daily gas fixture ({series_note})",
                  "coal_hub": "synthetic constant coal price 2.2 $/MMBtu (zero variance: always dropped from the clustering features)"}
    fpm = pd.DataFrame([dict(fuel_hub=hub, dollar_year=2024, price_basis="nominal_as_reported", license_class="synthetic", **prov(fuel_basis[hub]))
                        for hub in ("gas_hub", "coal_hub")])
    daily = pd.DataFrame({"fuel_hub": np.repeat(["gas_hub", "coal_hub"], n), "date": [x.isoformat() for x in dates] * 2,
                          "price_usd_mmbtu": np.concatenate([s["gas"], np.full(n, COAL0)]), "dollar_year": 2024})
    for k, v in prov("synthetic daily fuel price fixture; fuel_prices.csv repeats each daily value on its 24 hours").items():
        daily[k] = v
    return dict(periods=periods, zones=zones, load=load, load_meta=load_meta, resources=res, finance=finance, availability=avail,
                availability_meta=avm, fuel_map=fuel_map, fuel_prices=fuel, fuel_prices_meta=fpm), daily


FILES = {"periods": "periods.csv", "zones": "zones.csv", "load": "load.csv", "load_meta": "load_meta.csv", "resources": "resources.csv",
         "finance": "finance.csv", "availability": "availability.csv", "availability_meta": "availability_meta.csv",
         "fuel_map": "fuel_map.csv", "fuel_prices": "fuel_prices.csv", "fuel_prices_meta": "fuel_prices_meta.csv"}

README = {
    "T6_365day": """# T6_365day (synthetic, G5-3)
Built to test gate-5.md T6b (remainder) and T6e (rescale). 2021 has 365 days: J = 121 full 3-day blocks `p001..p121` plus one
`rep_kind = remainder` period `p122` (r_y = 2 days, h_r = 48 h, `weight_blocks` = 2/3, t = 1..48 only), so sum w = 365/3.
`formulation_version: F-0.5` because `remainder` is an F-0.5 input: **the current loader rejects this case** (version not accepted, and the
remainder period breaks the weight-floor and the t = 1..72 grid rules) until the G5-5 loader accepts F-0.5; it is the source-case format of
formulation 7.1.1. Wind storms (CF = 1 for 14 h) sit in blocks 10, 50, 100 so that rescaling can hit A = 1 (clipping residual).
Gas is daily-varying (seasonal + 6.7-day cycle), coal constant. One zone, existing fleet only. All values `assumed` (synthetic_t6).
Regenerate: `python scripts/make_t6_cases.py`.
""",
    LD_CASE: """# T6_365day_ld (synthetic, G5-9-fix1)
T6_365day (J = 121 full blocks + 2-day remainder, h_r = 48) plus one existing `long_duration` storage `ld_1` (200 MW / 2400 MWh, eta 0.92 each
way, self-discharge 0.0002/h) and `storage.inter_period: all`, so the Model results tab shows a remainder year with linked storage:
`soc_chron.csv` must have 8,760 rows per resource (e^chr only for t <= h_j) and `storage.link_bounds` judges those hours only. Every storage
value is `assumed` (synthetic_t6). Regenerate: `python scripts/make_t6_cases.py`.
""",
    "T6_forced": """# T6_forced (synthetic, G5-3)
Built to test gate-5.md T6d (forced periods) and T6f (fuel mapping). 2020 (366 d, J = 122, no remainder), one zone, existing fleet.
By construction (self-checked in the generator against the formulation 7.1.3 rules; blocks are 1-based):
- block 12 = days 34-36: 3-day gas spike 22 / 26 / 24 $/MMBtu on `gas_hub` (base ~2.7-4.3) -> `max_fuel_price`;
- block 40 = days 118-120: unique system load peak (hour t = 20 of day 119), wind 0.5 there so its net load stays lower -> `peak_load`;
- block 77 = days 229-231: unique net-load peak (day 230, t = 18-22, wind 0, no sun, load below block 40's peak) -> `peak_net_load`;
- block 95 = days 283-285: VRE drought, wind CF 0.02 and solar x 0.15 for all 72 h -> `min_renewable`.
Expected forced set {12, 40, 77, 95}. To test coinciding peaks, edit the load/wind in one block in a test copy. `fuel_prices_daily.csv` is the
daily-gas fixture; `fuel_prices.csv` repeats each day's price on its 24 hours. `formulation_version: F-0.4` so the current loader reads it;
a test copy sets F-0.5 and the `ts.*` switches once the loader accepts them. All values `assumed` (synthetic_t6).
""",
    "T6_fuelconst": """# T6_fuelconst (synthetic, G5-3)
T6_forced with a constant gas price (3.5 $/MMBtu, no spike); every other table identical to T6_forced. Built to test gate-5.md T6f: the gas
series has zero variance, so it is dropped from the clustering features (`ts.feature_dropped`) and the `max_fuel_price` rule is skipped
(`ts.forced_skipped`); the other three forced blocks (40, 77, 95) remain. `formulation_version: F-0.4` (see T6_forced). `assumed`.
""",
    "T6_calendar": """# T6_calendar (synthetic, G5-3)
Built to test gate-5.md T6i (calendar mapping, `onpeak_mismatch_share`, monthly on/off-peak means). 2020 (J = 122), load follows the real
calendar (2020-01-01 is a Wednesday): weekday days (Mon-Fri, no holidays) 1000 MW on-peak (HE08-HE23, t = 8..23) with an evening bump to
~1150 and 650 MW off-peak; weekend days 650-710 MW. Season, wind (0.30) and fuel are flat and solar has a fixed daily shape, so 3-day blocks
differ only by their weekend-day count (0, 1 or 2) and its position; there is no trend (G5-8b), so blocks with the same start weekday are
identical and the medoid tie rule (formulation 7.1.4(3), earliest block) fixes the representatives. With `n_periods = 2` the clusters are the
blocks starting Mon-Fri (rep: Wed 2020-01-01) and the blocks starting Sat/Sun (rep: Sat 2020-01-04 = Sat,Sun,Mon). The 17 Sun-start blocks
(Sun,Mon,Tue) have their real Monday on-peak hours represented by the rep's Sunday: 17 x 16 = 272 of the 262 x 16 = 4192 real on-peak hours
mismatch, share 17/262 (hand count, T6i). Earlier version (G5-3) had a +0.02 %/day trend that made a Sun-start medoid and share 0 (vacuous).
`formulation_version: F-0.4`; a test copy sets F-0.5 and `ts.*`. All values `assumed`.
""",
}


def write_case(root: Path, case_id: str, description: str, kind: str, year: int, formulation_version: str, switches: dict | None = None) -> dict:
    switches = switches or {}
    s = build_series(kind, year)
    out = root / case_id
    out.mkdir(parents=True, exist_ok=True)
    tabs, daily = tables_for(s, case_id, year)
    for name, df in tabs.items():
        write_csv(df, out / FILES[name])
    write_csv(daily, out / "fuel_prices_daily.csv")
    (out / "README.md").write_text(README[case_id])
    tables = {n: {"file": FILES[n], "sha256": sha256(out / FILES[n])} for n in FILES}
    tables["sources"] = {"file": "../../data/common/sources.csv"}
    tables["deflator"] = {"file": "../../data/common/deflator.csv", "sha256": sha256(REPO / "data/common/deflator.csv")}
    manifest = {"case_id": case_id, "description": description, "schema_version": "S-0.1", "formulation_version": formulation_version,
                "base_dollar_year": 2024, "model_year": year, "dt_h": 1.0, "voll_usd_mwh": 10000, "voll_dollar_year": 2024,
                "finance_default": "synth_unused", "seed": 0, "solver": {"name": "highs"}, "switches": switches, "tables": tables}
    (out / "case.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False))
    return s


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-root", default=str(REPO / "cases"))
    root = Path(ap.parse_args().out_root)
    write_case(root, "T6_365day", "Synthetic 365-day year: J=121 blocks + 2-day remainder (h_r=48); T6b/T6e source case", "365", 2021, "F-0.5")
    write_case(root, LD_CASE, "T6_365day plus one long-duration storage with storage.inter_period = all (remainder year, linked storage)",
               "365", 2021, "F-0.5", {"storage.inter_period": "all"})
    s = write_case(root, "T6_forced", "Synthetic leap year with forced extremes in blocks 12/40/77/95 and a daily-gas spike; T6d/T6f",
                   "forced", 2020, "F-0.4")
    chk = check_forced(s)
    assert (chk["peak_load"], chk["peak_net_load"], chk["min_renewable"], chk["max_fuel_price"]) == (40, 77, 95, 12), chk
    s = write_case(root, "T6_fuelconst", "T6_forced with a constant gas price: fuel series dropped, max_fuel_price skipped; T6f", "fuelconst", 2020, "F-0.4")
    chk2 = check_forced(s)
    assert (chk2["peak_load"], chk2["peak_net_load"], chk2["min_renewable"]) == (40, 77, 95), chk2
    write_case(root, "T6_calendar", "Synthetic weekday/weekend calendar year for the T6i on-peak mapping test", "calendar", 2020, "F-0.4")
    print("forced check", {k: v for k, v in chk.items() if k != "margins"}, "margins (best, runner-up):", chk["margins"])


if __name__ == "__main__":
    main()
