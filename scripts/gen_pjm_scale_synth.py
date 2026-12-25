#!/usr/bin/env python3
"""Generate the synthetic PJM-scale stress case `pjm_scale_synth` (G7-7b; docs/gates/gate-7.md section 4 C7-2).

    python scripts/gen_pjm_scale_synth.py --years 1 --out cases/pjm_scale_synth_y1      # the committed case
    python scripts/gen_pjm_scale_synth.py --years 4 --out /tmp/pjm_scale_synth_y4      # Actions only for N_y > 1

ALL DATA ARE SYNTHETIC AND `assumed`: nothing here is a measurement of PJM. Deterministic (numpy default_rng, fixed
SEED); no network use. 20 zones, 60 thermal clusters (40 existing + 20 gas candidates), per zone one wind, solar and
4-h battery candidate, 26 transport links, 16 representative 3-day periods given directly (no clustering), model years
2025 + 5 k (k < N_y), my.mode = multi, ra.prm = on. Cost trajectories, ELCC class ratings and IRM are those of
scripts/make_rts_gmlc_x_my.py (beyond 2040 the 2040 value is held).
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from make_rts_gmlc_x_my import CLASS_OF_TECH, ELCC, FOM_FLAT, REQ, TRAJ  # noqa: E402

SEED = 7702
SRC = "pjm_scale_synth_assumed"
RETRIEVED = "2026-12-24"
VINTAGE = "G7-7b"
Z, P, T = 20, 16, 72
FIRST_YEAR, SPAN = 2025, 5
YEARS_ALLOWED = (1, 2, 4, 6)
GROWTH = 0.015
RHO = 0.07
SYSTEM_PEAK_MW = 150_000.0      # sum of zonal peaks
ZONES = [f"z{i:02d}" for i in range(1, Z + 1)]
CHORDS = [(0, 5), (3, 11), (6, 14), (9, 17), (2, 16), (8, 19)]

# Existing fleet: (tech, clusters, total MW, fuel, heat rate MMBtu/MWh, VOM $/MWh, FOM $/MW-yr, availability)
EXISTING = [("nuclear", 8, 33_000, "uranium", 10.4, 2.5, 130_000, 0.93),
            ("coal", 10, 34_000, "coal", 10.0, 5.0, 60_000, 0.87),
            ("gas_cc", 14, 55_000, "gas", 6.8, 3.0, 30_000, 0.92),
            ("gas_ct", 8, 27_000, "gas", 10.5, 6.0, 22_000, 0.92)]
# Candidates: (tech, type, capex $/MW, capex $/MWh, FOM $/MW-yr, FOM $/MWh-yr, life, heat rate, VOM, availability, xmax MW)
# Costs are the stylised rts_gmlc_x values (source rts_gmlc_x_assumed, order of magnitude of NREL ATB 2024).
CANDIDATES = {"gas_cc": ("TH", 1_600_000, None, 30_000, None, 30, 6.4, 3.0, 0.92, np.inf),
              "gas_ct": ("TH", 1_300_000, None, 25_000, None, 30, 9.6, 6.0, 0.92, np.inf),
              "wind": ("VRE", 1_700_000, None, 30_000, None, 30, None, None, None, 6_000.0),
              "solar_pv": ("VRE", 1_300_000, None, 22_000, None, 30, None, None, None, 8_000.0),
              "battery_4h": ("ST", 250_000, 350_000, 6_000, 8_000, 15, None, 0.0, None, 5_000.0)}
FUELS = {"gas": "syn_gas", "coal": "syn_coal", "uranium": "syn_uranium"}
BASE_PRICE = {"syn_gas": 3.2, "syn_coal": 2.4, "syn_uranium": 0.7}
SEASONS = ["winter"] * 4 + ["spring"] * 4 + ["summer"] * 4 + ["autumn"] * 4
LOAD_LEVEL = {"winter": 0.78, "spring": 0.62, "summer": 0.76, "autumn": 0.63}
PEAK_PERIODS = {0: 1.10, 8: 1.24}      # period index -> load multiplier (winter and summer peak blocks)
WIND_MEAN = {"winter": 0.40, "spring": 0.36, "summer": 0.22, "autumn": 0.33}
SUN_PEAK = {"winter": 0.55, "spring": 0.72, "summer": 0.80, "autumn": 0.62}
GAS_SEASON = {"winter": 1.45, "spring": 0.90, "summer": 1.05, "autumn": 0.95}
MONTHS = [1, 1, 2, 2, 3, 4, 5, 5, 6, 7, 7, 8, 9, 10, 11, 12]

SYNTH = "SYNTHETIC, assumed (G7-7b stress case, scripts/gen_pjm_scale_synth.py, seed %d): " % SEED


def prov(df: pd.DataFrame, basis: str | list[str]) -> pd.DataFrame:
    text = SYNTH + basis if isinstance(basis, str) else [SYNTH + b for b in basis]
    return df.assign(source_id=SRC, vintage=VINTAGE, retrieved=RETRIEVED, method="assumed", basis=text,
                     confidence="low")


def years_of(n: int) -> list[int]:
    return [FIRST_YEAR + SPAN * k for k in range(n)]


def periods_table() -> pd.DataFrame:
    total = 365 / 3
    special = {0: 1.5, 8: 1.5}
    w = [special.get(p, round((total - 3.0) / (P - 2), 4)) for p in range(P)]
    w[-1] = total - sum(w[:-1])     # sum of weights = D_y / 3 exactly
    return pd.DataFrame({"period_id": [f"p{p + 1:02d}" for p in range(P)], "weight_blocks": w,
                         "rep_kind": "medoid", "days_represented": [3 * v for v in w],
                         "source_start_date": [f"2025-{MONTHS[p]:02d}-{(1 if p % 2 else 13):02d}" for p in range(P)]})


def _ar1(rng: np.random.Generator, n: int, phi: float, sd: float) -> np.ndarray:
    eps = rng.normal(0.0, sd * np.sqrt(1 - phi ** 2), n)
    out = np.empty(n)
    prev = rng.normal(0.0, sd)
    for i in range(n):
        prev = phi * prev + eps[i]
        out[i] = prev
    return out


def series(rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(demand (Z,P,T) MW, wind cf (Z,P,T), solar cf (Z,P,T), gas price (P,T) $/MMBtu)."""
    size = rng.lognormal(0.0, 0.6, Z)
    peak = SYSTEM_PEAK_MW * size / size.sum()
    hod = np.arange(T) % 24
    diurnal = 0.82 + 0.13 * np.exp(-((hod - 18) / 4.0) ** 2) + 0.07 * np.exp(-((hod - 9) / 3.0) ** 2) \
        - 0.12 * np.exp(-((hod - 3.5) / 3.0) ** 2)
    shape = np.empty((Z, P, T))
    wind, solar = np.empty((Z, P, T)), np.empty((Z, P, T))
    for p, season in enumerate(SEASONS):
        common = _ar1(rng, T, 0.95, 0.03)                        # system weather
        wcommon = _ar1(rng, T, 0.93, 0.10)
        cloud = np.clip(rng.uniform(0.55, 1.1, 3), 0, 1).repeat(24)
        for z in range(Z):
            shape[z, p] = LOAD_LEVEL[season] * PEAK_PERIODS.get(p, 1.0) * diurnal * (1 + common + _ar1(rng, T, 0.8, 0.02))
            zonal = 0.85 + 0.30 * z / (Z - 1)                      # windier towards the higher zone numbers
            wind[z, p] = np.clip(WIND_MEAN[season] * zonal + wcommon + _ar1(rng, T, 0.85, 0.07), 0.0, 0.95)
            sun = np.where((hod >= 6) & (hod <= 18), np.sin(np.pi * (hod - 6) / 12.0), 0.0)
            solar[z, p] = np.clip(SUN_PEAK[season] * sun * cloud * (1 + _ar1(rng, T, 0.7, 0.08)), 0.0, 0.95)
    demand = shape * (peak / shape.max(axis=(1, 2)))[:, None, None]       # each zone's maximum = its peak
    gas = np.empty((P, T))
    for p, season in enumerate(SEASONS):
        daily = BASE_PRICE["syn_gas"] * GAS_SEASON[season] * (1.6 if p == 0 else 1.0) * rng.lognormal(0.0, 0.08, 3)
        gas[p] = daily.repeat(24)
    return demand, wind, solar, gas


def fleet(rng: np.random.Generator) -> pd.DataFrame:
    """Resources: 40 existing thermal clusters (2 per zone), then per zone gas, wind, solar, battery candidates."""
    rows = []
    techs = [t for t, n, *_ in EXISTING for _ in range(n)]
    order = rng.permutation(len(techs))
    spec = {e[0]: e for e in EXISTING}
    sizes: dict[str, np.ndarray] = {}
    for tech, n, total, *_ in EXISTING:
        s = rng.uniform(0.6, 1.4, n)
        sizes[tech] = np.round(total * s / s.sum(), 0)
    used = dict.fromkeys(spec, 0)
    count: dict[tuple, int] = {}
    for slot, i in enumerate(order):
        tech, zone = techs[i], ZONES[slot % Z]
        _, _, _, fuel, hr, vom, fom, _ = spec[tech]
        count[zone, tech] = count.get((zone, tech), 0) + 1
        rows.append({"resource_id": f"{zone}_{tech}_{count[zone, tech]}", "zone": zone, "type": "TH", "tech": tech,
                     "fuel": fuel, "status": "existing", "k0_mw": sizes[tech][used[tech]], "xmax_mw": 0.0,
                     "heat_rate_mmbtu_mwh": round(hr * rng.uniform(0.95, 1.08), 3), "vom_usd_mwh": vom,
                     "fom_usd_mw_yr": fom, "dollar_year": 2024})
        used[tech] += 1
    for z, zone in enumerate(ZONES):
        for tech in ("gas_cc" if z % 2 == 0 else "gas_ct", "wind", "solar_pv", "battery_4h"):
            kind, capex, capex_e, fom, fom_e, life, hr, vom, _, xmax = CANDIDATES[tech]
            st = kind == "ST"
            rows.append({"resource_id": f"{zone}_{tech}_new", "zone": zone, "type": kind, "tech": tech,
                         "fuel": "gas" if kind == "TH" else None, "status": "candidate", "k0_mw": 0.0,
                         "e0_mwh": 0.0 if st else None, "xmax_mw": xmax, "xmax_mwh": 4 * xmax if st else None,
                         "heat_rate_mmbtu_mwh": round(hr * rng.uniform(0.98, 1.02), 3) if hr else None,
                         "vom_usd_mwh": vom, "eta_c_frac": 0.921954 if st else None,
                         "eta_d_frac": 0.921954 if st else None, "selfdis_frac_h": 0.0 if st else None,
                         "dur_min_h": 4.0 if st else None, "dur_max_h": 4.0 if st else None,
                         "long_duration": False if st else None, "dollar_year": 2024, "life_yr": life,
                         "finance_class": "syn_simple_crf", "capex_usd_mw": capex, "capex_usd_mwh": capex_e,
                         "fom_usd_mw_yr": fom, "fom_usd_mwh_yr": fom_e})
    res = pd.DataFrame(rows)
    res["life_yr"] = res["life_yr"].astype("Int64")
    res["elcc_class"] = [CLASS_OF_TECH[t] for t in res["tech"]]
    return prov(res, "cluster size, heat rate, costs and performance stylised (PJM-shaped, not PJM data); candidate "
                     "costs as rts_gmlc_x (order of magnitude of NREL ATB 2024, recalled, verify); VRE and storage "
                     "xmax per zone and vintage is a project assumption; ELCC class mapping by tech")


def links_table(rng: np.random.Generator) -> pd.DataFrame:
    pairs = [(i, (i + 1) % Z) for i in range(Z)] + CHORDS
    mw = np.round(rng.uniform(2000, 7000, len(pairs)), -2)
    return prov(pd.DataFrame([{"link_id": f"l_{ZONES[a]}_{ZONES[b]}", "zone_from": ZONES[a], "zone_to": ZONES[b],
                               "ntc_fwd_mw": v, "ntc_rev_mw": v} for (a, b), v in zip(pairs, mw)]),
                "ring of the 20 zones plus 6 chords; symmetric NTC drawn uniformly in 2000-7000 MW; lossless transport")


def vintage_table(res: pd.DataFrame, years: list[int]) -> pd.DataFrame:
    rows, basis = [], []
    for r in res[res["status"] == "candidate"].itertuples():
        st = r.type == "ST"
        for k, y in enumerate(years):
            m = TRAJ[r.tech][min(k, len(TRAJ[r.tech]) - 1)]
            f = 1.0 if r.tech in FOM_FLAT else m
            rows.append({"resource_id": r.resource_id, "build_year": y,
                         "capex_usd_mw": round(r.capex_usd_mw * m, 2),
                         "capex_usd_mwh": round(r.capex_usd_mwh * m, 2) if st else None,
                         "fom_usd_mw_yr": round(r.fom_usd_mw_yr * f, 2),
                         "fom_usd_mwh_yr": round(r.fom_usd_mwh_yr * f, 2) if st else None,
                         "xmax_mw": r.xmax_mw, "xmax_mwh": r.xmax_mwh if st else None, "dollar_year": 2024})
            basis.append(f"real-cost multiplier {m} ({r.tech}, build year {y}; shape of NREL ATB 2024 Moderate recalled, "
                         "verify; held at the 2040 value after 2040, as scripts/make_rts_gmlc_x_my.py)")
    return prov(pd.DataFrame(rows), basis)


def _long(ids: list[str], periods: list[str], key: str, value: str, data: np.ndarray) -> pd.DataFrame:
    n = len(ids)
    return pd.DataFrame({key: np.repeat(ids, P * T), "period_id": np.tile(np.repeat(periods, T), n),
                         "t": np.tile(np.arange(1, T + 1), n * P), value: data.reshape(-1)})


def _write(df: pd.DataFrame, path: Path) -> None:
    text = df.to_csv(index=False, lineterminator="\n").encode()
    if path.suffix == ".gz":
        with path.open("wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as f:
            f.write(text)
    else:
        path.write_bytes(text)


def build_tables(years: list[int]) -> dict[str, pd.DataFrame]:
    rng = np.random.default_rng(SEED)
    demand, wind, solar, gas = series(rng)
    res = fleet(rng)
    links = links_table(rng)
    periods = periods_table()
    pid = list(periods["period_id"])
    th = res[res["type"] == "TH"]
    avail_of = {t[0]: t[7] for t in EXISTING}
    vre = res[res["type"] == "VRE"]
    profile = {r.resource_id: (wind if r.tech == "wind" else solar)[ZONES.index(r.zone)] for r in vre.itertuples()}
    derate = {r.resource_id: avail_of[r.tech] if r.status == "existing" else CANDIDATES[r.tech][8]
              for r in th.itertuples()}
    ids = list(th["resource_id"]) + list(vre["resource_id"])
    values = np.stack([np.full((P, T), derate[i]) if i in derate else profile[i] for i in ids])
    hubs = list(FUELS.values())
    price = np.stack([gas if h == "syn_gas" else np.full((P, T), BASE_PRICE[h]) for h in hubs])

    t = {"periods": periods}
    t["zones"] = prov(pd.DataFrame({"zone_id": ZONES, "name": [f"synthetic zone {z}" for z in ZONES],
                                    "rto": "PJM-synthetic"}), "20 synthetic zones; not PJM transmission zones")
    t["links"] = links
    t["load"] = _long(ZONES, pid, "zone", "demand_mw", np.round(demand, 1))
    t["load_meta"] = prov(pd.DataFrame({"zone": ZONES, "net_of_btm": False, "year": FIRST_YEAR}),
                          "zonal peaks lognormal shares of 150 GW; season x diurnal shape plus AR(1) noise; 16 blocks")
    t["resources"] = res
    t["finance"] = prov(pd.DataFrame([{"finance_class": "syn_simple_crf", "mode": "simple_crf",
                                       "wacc_real_frac": RHO}]), "real WACC 7 % for every candidate (simple CRF)")
    t["availability"] = _long(ids, pid, "resource_id", "availability_frac", np.round(values, 4))
    t["availability_meta"] = prov(pd.DataFrame({"resource_id": ids, "profile_year": FIRST_YEAR}),
                                  ["flat availability = 1 - assumed outage rate (nuclear 0.07, coal 0.13, gas 0.08; "
                                   "stylised, GADS order of magnitude, verify)" if i in derate else
                                   "synthetic capacity-factor series (season mean + AR(1) noise; solar half-sine 06-18h)"
                                   for i in ids])
    t["fuel_map"] = pd.DataFrame({"fuel": list(FUELS), "fuel_hub": list(FUELS.values())})
    t["fuel_prices"] = _long(hubs, pid, "fuel_hub", "price_usd_mmbtu", np.round(price, 4))
    t["fuel_prices_meta"] = prov(pd.DataFrame({"fuel_hub": hubs, "dollar_year": 2024,
                                               "price_basis": "nominal_as_reported", "license_class": "open"}),
                                 ["gas base 3.2 $/MMBtu x season factor x daily lognormal noise (winter peak block x 1.6)"
                                  if h == "syn_gas" else f"flat {BASE_PRICE[h]} $/MMBtu" for h in hubs])
    t["existing_by_year"] = prov(pd.DataFrame(
        [{"resource_id": r.resource_id, "year": y, "k0_mw": r.k0_mw, "e0_mwh": r.e0_mwh if r.type == "ST" else None}
         for r in res.itertuples() for y in years]), "existing capacity held flat: no age retirement (as F7-0-2)")
    t["load_by_year"] = prov(pd.DataFrame(
        [{"zone": z, "year": y, "load_factor": round((1 + GROWTH) ** (y - FIRST_YEAR), 6)}
         for z in ZONES for y in years]), "+1.5 %/yr energy and peak from 2025 (as DECISIONS 102(6))")
    t["fuel_by_year"] = prov(pd.DataFrame([{"fuel_hub": h, "year": y, "price_factor": 1.0}
                                           for h in sorted(hubs) for y in years]), "flat real fuel price")
    t["candidate_by_vintage"] = vintage_table(res, years)
    used = set(res["elcc_class"])
    cells = [(k, y) for k in ELCC if k in used for y in years]
    t["elcc"] = prov(pd.DataFrame([{"class": k, "year": y, "elcc_frac": ELCC[k][0 if y == FIRST_YEAR else 1]}
                                   for k, y in cells]),
                     "PJM BRA class ratings as in scripts/make_rts_gmlc_x_my.py (docs/drafts/pjm-rpm-notes.md "
                     "section 3.2; verify); 2028/29 values held after 2025")
    peak = float(np.round(demand, 1).sum(axis=0).max())
    t["ra_requirement"] = prov(pd.DataFrame(
        [{"year": y, "peak_mw": round(peak * (1 + GROWTH) ** (y - FIRST_YEAR), 1), "irm_frac": REQ.get(y, REQ[2040])[0],
          "pool_ucap_frac": REQ.get(y, REQ[2040])[1], "area": "system"} for y in years]),
        f"coincident peak of the synthetic load ({peak:.1f} MW) grown 1.5 %/yr; IRM and pool UCAP factor as "
        "scripts/make_rts_gmlc_x_my.py (verify)")
    return t


def assumptions_rows(years: list[int]) -> pd.DataFrame:
    items = [("S1", "all inputs", "synthetic", "no value is a PJM observation; stress case for size and solve time"),
             ("S2", "model_years", " ".join(map(str, years)), "5-year spans, tail 5 yr, truncate"),
             ("S3", "discount_rate", f"{RHO} real", "assumed, equal to the candidate WACC"),
             ("S4", "load_growth", "+1.5 %/yr", "as DECISIONS 102(6)"),
             ("S5", "outage derate", "nuclear 0.93, coal 0.87, gas 0.92 availability", "stylised, verify against GADS"),
             ("S6", "ra.prm", "IRM 17.8 % (2025), 20 % after; class ELCC", "docs/drafts/pjm-rpm-notes.md, verify"),
             ("S7", "retirement", "none", "existing fleet flat over the model years")]
    return pd.DataFrame([{"id": i, "parameter": p, "applies_to": "case", "value": v, "method": "assumed",
                          "est_level": "", "confidence": "low", "source_id": SRC, "basis": SYNTH + b, "status": "used"}
                         for i, p, v, b in items])


def generate(n_years: int, out: Path) -> Path:
    """Write the case with `n_years` model years into `out` (created if needed)."""
    if n_years not in YEARS_ALLOWED:
        raise ValueError(f"--years must be one of {YEARS_ALLOWED}")
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    years = years_of(n_years)
    manifest_tables = {}
    for name, df in build_tables(years).items():
        file = f"{name}.csv.gz" if name in ("load", "availability", "fuel_prices") else f"{name}.csv"
        _write(df, out / file)
        manifest_tables[name] = {"file": file, "sha256": hashlib.sha256((out / file).read_bytes()).hexdigest()}
    common = Path(os.path.relpath(ROOT / "data" / "common", out)).as_posix()
    manifest_tables["sources"] = {"file": f"{common}/sources.csv"}
    manifest_tables["deflator"] = {"file": f"{common}/deflator.csv", "sha256": hashlib.sha256(
        (ROOT / "data" / "common" / "deflator.csv").read_bytes()).hexdigest()}
    case_id = f"pjm_scale_synth_y{n_years}"
    manifest = {
        "case_id": case_id,
        "description": f"SYNTHETIC PJM-scale stress case (all data assumed): 20 zones, 60 thermal clusters, 16 periods, "
                       f"{n_years} model year(s), ra.prm on; G7-7b",
        "schema_version": "S-0.1", "formulation_version": "F-0.8", "base_dollar_year": 2024, "model_year": FIRST_YEAR,
        "dt_h": 1.0, "voll_usd_mwh": 10000, "voll_dollar_year": 2024, "finance_default": "syn_simple_crf",
        "seed": SEED, "solver": {"name": "highs", "options": {"solver": "hipo"}},   # needs highspy-extras (DECISIONS 137)
        "switches": {"my.mode": "multi", "my.years": years, "my.tail_years": SPAN, "my.discount_rate": RHO,
                     "ra.prm": "on"},
        "audit_profile": "standard", "tables": manifest_tables}
    (out / "case.yaml").write_bytes(yaml.safe_dump(manifest, sort_keys=False, width=110).encode())
    _write(assumptions_rows(years), out / "assumptions.csv")
    (out / "README.md").write_bytes((
        f"# cases/{case_id}\n\n**SYNTHETIC DATA. Every value is `assumed`; nothing here describes the real PJM system.** "
        "Use only for size, health and solve-time tests (gate-7.md section 4 C7-2), never for results about PJM.\n\n"
        f"Written by `scripts/gen_pjm_scale_synth.py --years {n_years}` (seed {SEED}); do not edit by hand.\n\n"
        "- 20 zones (ring plus 6 chords, transport links); zonal peaks sum to 150 GW.\n"
        "- 60 thermal clusters: 40 existing (nuclear, coal, gas CC, gas CT; 2 per zone) and 20 gas candidates "
        "(1 per zone, CC and CT alternating).\n"
        "- Per zone one wind, one solar and one 4-h battery candidate (finite build limits; gas unlimited).\n"
        "- 16 representative 3-day periods given directly with weights (no clustering step).\n"
        "- Solver: HiGHS `hipo` (interior point) with crossover, set in case.yaml; needs the pinned `highspy-extras`. The "
        "default simplex exceeds 5 min at N_y = 1; `ipx` takes over 30 min at N_y = 4.\n"
        f"- Model years {', '.join(map(str, years))}; load +1.5 %/yr; existing fleet flat; ra.prm on.\n\n"
        "Provenance: source_id `pjm_scale_synth_assumed`, confidence low; see the `basis` columns and "
        "`assumptions.csv`. N_y = 2, 4, 6 are generated in GitHub Actions only and are not committed.\n").encode())
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--years", type=int, choices=YEARS_ALLOWED, default=1)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args(argv)
    print(generate(args.years, args.out))


if __name__ == "__main__":
    main()
