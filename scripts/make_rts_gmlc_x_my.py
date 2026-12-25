#!/usr/bin/env python3
"""Write cases/rts_gmlc_x_my, _my_prm, _my_collapse (G7-7a; gate-7.md section 4 C7-1) from cases/rts_gmlc_x, and
_my_prm_flatelcc (Gate 8 review sensitivity: _my_prm with class ELCC, IRM and pool factor held at 2030 values).

The PRM inputs are mixed-vintage ELCC/IRM (assumed; see MIXED below; DECISIONS 145(12)).

Deterministic. All new values are method=assumed (or derived for the peak); basis per row. No network use.
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from capex.data import load_case  # noqa: E402

BASE = ROOT / "cases" / "rts_gmlc_x"
SRC = "rts_gmlc_x_my_assumed"
RETRIEVED = "2026-12-24"
YEARS = [2025, 2030, 2035, 2040]
COLLAPSE_YEARS = [2025, 2026, 2027, 2028]
GROWTH = 0.015
RHO = 0.07

# Real-cost multipliers on the 2025 (= rts_gmlc_x, 2024$) candidate cost, by vintage 2025/2030/2035/2040.
# Recalled shape of NREL ATB 2024 Moderate; NOT looked up (verify). LDES is not in ATB: project assumption.
TRAJ = {"gas_cc": [1.0, 0.97, 0.95, 0.93], "gas_ct": [1.0, 0.97, 0.95, 0.93],
        "wind": [1.0, 0.92, 0.87, 0.83], "solar_pv": [1.0, 0.82, 0.73, 0.68],
        "battery_4h": [1.0, 0.80, 0.73, 0.68], "ldes_100h": [1.0, 0.90, 0.82, 0.76]}
FOM_FLAT = {"gas_cc", "gas_ct"}      # gas FOM flat real; others scale FOM with capex
TRAJ_BASIS = ("assumed; verify: real-cost multiplier {m} on the rts_gmlc_x 2025 cost ({tech}, build year {y}); shape of NREL "
              "ATB 2024 Moderate recalled from memory, not looked up{extra}; FOM {fom}")

# PJM class ratings (share of ICAP), docs/drafts/pjm-rpm-notes.md section 3.2: (2026/27 [S19], 2028/29 [S21]).
ELCC = {"nuclear": (0.95, 0.96), "coal": (0.83, 0.85), "gas_cc": (0.74, 0.78), "gas_ct": (0.60, 0.67),
        "oil_ct": (0.80, 0.83), "hydro": (0.38, 0.35), "wind_onshore": (0.41, 0.34), "solar_fixed": (0.08, 0.07),
        "solar_tracking": (0.11, 0.10), "storage_3h": (0.375, 0.4425), "storage_4h": (0.50, 0.59),
        "storage_10h": (0.72, 0.78)}
CLASS_OF_TECH = {"nuclear": "nuclear", "coal": "coal", "gas_cc": "gas_cc", "gas_ct": "gas_ct", "oil_ct": "oil_ct",
                 "hydro": "hydro", "wind": "wind_onshore", "solar_pv": "solar_tracking", "solar_rtpv": "solar_fixed",
                 "csp": "solar_tracking", "storage": "storage_3h", "battery_4h": "storage_4h",
                 "ldes_100h": "storage_10h"}
# (IRM, pool-wide accredited UCAP factor): 2025 <- DY 2025/26 IRM and 2026/27 factor; 2030+ <- DY 2027/28 / 2028/29.
REQ = {2025: (0.178, 0.7699), 2030: (0.20, 0.772), 2035: (0.20, 0.772), 2040: (0.20, 0.772)}
HOLD = 2030  # flatelcc sensitivity: the year whose accreditation values are used in every model year

F702 = ("F7-0-2 BANNER: no age retirement. RTS-GMLC has no commissioning years, so existing capacity is held at its "
        "base-year value in every model year (assumed; gate-7.md F7-0-2)")
MIXED = ("mixed-vintage ELCC/IRM (assumed; one delivery year per row required by Gate 16, DECISIONS 145(12))")
# Appended to the README of the PRM cases. Checked against ELCC / REQ above and docs/drafts/pjm-rpm-notes.md sections 2.4, 3.2.
MIXED_NOTE = {
    "prm": f"""
**PRM inputs: {MIXED}.** Label only; values unchanged.
- 2025: IRM 17.8 % (PJM DY 2025/26) with the pool UCAP factor 0.7699 and class ELCC of DY 2026/27 (oil CT: 2027/28 value). The
  product 1.178 x 0.7699 = 0.9069 is no published FPR (2026/27: IRM 19.1 %, FPR 0.9170).
- 2030 on: class ELCC of DY 2028/29 with the pool factor 0.772 of DY 2027/28 (FPR 1.20 x 0.772 = 0.9264, 2027/28 published
  0.9260). The FPR matching those ratings is the 2028/29 value 0.9401 (factor 0.7834): the requirement in the case is low by
  about 1.5 %, 176 MW UCAP in 2030 (12,841.9 MW x (0.9401 - 0.9264)).
- Gas CT uses the single-fuel class rating (60 % 2025, 67 % later), not the dual-fuel one (78 % / 79 %).
""",
    "flatelcc": f"""
**PRM inputs: {MIXED}.** Label only; values unchanged.
- Every year: class ELCC of DY 2028/29 with IRM 20 % and the pool factor 0.772 of DY 2027/28 (FPR 0.9264). The FPR matching
  those ratings is the 2028/29 value 0.9401: the requirement is low by about 1.5 % (176 MW UCAP in 2030).
- Gas CT uses the single-fuel class rating (67 %), not the dual-fuel one (79 %).
""",
}


def prov(df: pd.DataFrame, basis, method: str = "assumed", confidence: str = "low") -> pd.DataFrame:
    return df.assign(source_id=SRC, vintage="G7-7a", retrieved=RETRIEVED, method=method, basis=basis,
                     confidence=confidence)


def write(df: pd.DataFrame, path: Path) -> None:
    df.to_csv(path, index=False, lineterminator="\n")


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fuel_hubs() -> list[str]:
    return sorted(pd.read_csv(ROOT / "cases/rts_gmlc/fuel_prices.csv")["fuel_hub"].unique())


def candidate_table(res: pd.DataFrame, years: list[int]) -> pd.DataFrame:
    rows = []
    for r in res[res.status == "candidate"].itertuples():
        st = r.type == "ST"
        for k, y in enumerate(years):
            m = TRAJ[r.tech][k]
            f = 1.0 if r.tech in FOM_FLAT else m
            extra = "; ATB has no 100-h LDES, project assumption" if r.tech == "ldes_100h" else ""
            rows.append({"resource_id": r.resource_id, "build_year": y,
                         "capex_usd_mw": round(r.capex_usd_mw * m, 2),
                         "capex_usd_mwh": round(r.capex_usd_mwh * m, 2) if st else None,
                         "fom_usd_mw_yr": round(r.fom_usd_mw_yr * f, 2),
                         "fom_usd_mwh_yr": round(r.fom_usd_mwh_yr * f, 2) if st else None,
                         "cfix_override_usd_mw_yr": None, "cfix_e_override_usd_mwh_yr": None,
                         "xmax_mw": "inf", "xmax_mwh": "inf" if st else None, "dollar_year": 2024,
                         "_basis": TRAJ_BASIS.format(m=m, tech=r.tech, y=y, extra=extra,
                                                     fom="flat real" if r.tech in FOM_FLAT else "scaled with capex")})
    df = pd.DataFrame(rows)
    basis = df.pop("_basis")
    return prov(df, basis)


def collapse_table(res: pd.DataFrame, ann: pd.DataFrame, years: list[int]) -> pd.DataFrame:
    """Every vintage costs exactly the single-year annual fixed cost (cfix override; L = n = 1)."""
    cfix = ann.set_index(["resource_id", "component"])["cfix"]
    rows = []
    for r in res[res.status == "candidate"].itertuples():
        st = r.type == "ST"
        for y in years:
            rows.append({"resource_id": r.resource_id, "build_year": y, "capex_usd_mw": None, "capex_usd_mwh": None,
                         "fom_usd_mw_yr": 0, "fom_usd_mwh_yr": 0 if st else None,
                         "cfix_override_usd_mw_yr": repr(float(cfix[(r.resource_id, "P" if st else "cap")])),
                         "cfix_e_override_usd_mwh_yr": repr(float(cfix[(r.resource_id, "E")])) if st else None,
                         "xmax_mw": "inf", "xmax_mwh": "inf" if st else None, "dollar_year": 2024})
    return prov(pd.DataFrame(rows), "assumed (year-collapse check, gate-7.md section 4 C7-1 item 3): annual fixed cost = "
                "rts_gmlc_x single-year cfix (annuity + FOM) for every vintage; L = n = 1", "assumed", "low")


def hold_accreditation(own: dict[str, pd.DataFrame]) -> None:
    """Sensitivity: elcc_frac, irm_frac and pool_ucap_frac of every model year := the HOLD-year value (in place).
    Rows whose value changes get their own vintage and basis; unchanged rows keep the _my_prm provenance."""
    for name, keys, cols in (("elcc", ["class"], ["elcc_frac"]),
                             ("ra_requirement", ["area"], ["irm_frac", "pool_ucap_frac"])):
        df = own[name]
        held = df[df.year == HOLD].set_index(keys[0])
        for i, row in df.iterrows():
            changed = [c for c in cols if row[c] != held.loc[row[keys[0]], c]]
            if not changed:
                continue
            what = ", ".join(f"{c} {row[c]:g} -> {held.loc[row[keys[0]], c]:g}" for c in changed)
            for c in changed:
                df.loc[i, c] = held.loc[row[keys[0]], c]
            basis = (f"assumed (sensitivity: held at {HOLD} value): {what} in {row.year}; not a forecast; "
                     f"{HOLD} basis: {held.loc[row[keys[0]], 'basis']}")
            if name == "ra_requirement":     # the row also carries the derived peak, which does not change
                basis = f"peak_mw unchanged from rts_gmlc_x_my_prm (derived). {basis}"
            df.loc[i, ["vintage", "method", "confidence", "basis"]] = ["G8-review", "assumed", "low", basis]


def main() -> None:
    base_manifest = yaml.safe_load((BASE / "case.yaml").read_text())
    base = load_case(BASE)
    res = pd.read_csv(BASE / "resources.csv", dtype=str, keep_default_na=False)
    num = pd.read_csv(BASE / "resources.csv")
    cells = pd.read_csv(BASE / "provenance_cells.csv", dtype=str, keep_default_na=False)
    base_assumptions = pd.read_csv(BASE / "assumptions.csv", dtype=str, keep_default_na=False)
    load = pd.read_csv(BASE / "load.csv")
    peak = float(load.groupby(["period_id", "t"])["demand_mw"].sum().max())
    zones = list(pd.read_csv(ROOT / "cases/rts_gmlc/zones.csv")["zone_id"])

    for case_id, variant in (("rts_gmlc_x_my", "my"), ("rts_gmlc_x_my_prm", "prm"),
                             ("rts_gmlc_x_my_collapse", "collapse"),
                             ("rts_gmlc_x_my_prm_flatelcc", "flatelcc")):
        out = ROOT / "cases" / case_id
        out.mkdir(exist_ok=True)
        flat = variant == "collapse"
        years = COLLAPSE_YEARS if flat else YEARS
        tables = {}
        for name, entry in base_manifest["tables"].items():
            path = entry["file"] if entry["file"].startswith("..") else f"../rts_gmlc_x/{entry['file']}"
            tables[name] = {**entry, "file": path}

        own = {}
        own["existing_by_year"] = prov(pd.DataFrame(
            [{"resource_id": r.resource_id, "year": y, "k0_mw": r.k0_mw,
              "e0_mwh": r.e0_mwh if r.type == "ST" else None} for r in num.itertuples() for y in years]), F702)
        own["load_by_year"] = prov(pd.DataFrame(
            [{"zone": z, "year": y, "load_factor": 1.0 if flat else round((1 + GROWTH) ** (y - years[0]), 6)}
             for z in zones for y in years]),
            "assumed (year-collapse check): growth 0 %" if flat else
            f"assumed (DECISIONS 102(6)): +{GROWTH:.1%}/yr energy and peak from the 2025 base (= rts_gmlc_x load)")
        own["fuel_by_year"] = prov(pd.DataFrame(
            [{"fuel_hub": h, "year": y, "price_factor": 1.0} for h in fuel_hubs() for y in years]),
            "assumed (DECISIONS 102(6)): flat real fuel price at the rts_gmlc_x hourly values")
        own["candidate_by_vintage"] = (collapse_table(num, base.annualization, years) if flat
                                       else candidate_table(num, years))

        r2, c2 = res.copy(), cells.copy()
        extra_rows = [{"id": "M1", "parameter": "existing_by_year", "applies_to": "all existing resources",
                       "value": "k0 flat in every model year", "method": "assumed", "est_level": "",
                       "confidence": "low", "source_id": SRC, "basis": F702, "status": "used"}]

        def note(key, parameter, value, basis):
            extra_rows.append({"id": key, "parameter": parameter, "applies_to": "case", "value": value,
                               "method": "assumed", "est_level": "", "confidence": "low", "source_id": SRC,
                               "basis": basis, "status": "used"})

        if flat:
            cand = r2.status == "candidate"
            r2.loc[cand, "life_yr"] = "1"
            r2["tech_life_yr"] = ""
            r2.loc[cand, "tech_life_yr"] = "1"
            why = "assumed (year-collapse check): economic and technical life 1 year so model years separate"
            mask = (c2.table == "resources") & c2.row_key.isin(r2.resource_id[cand]) & (c2.column == "life_yr")
            c2.loc[mask, ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]] = \
                [SRC, "G7-7a", RETRIEVED, "assumed", why, "low"]
            c2 = pd.concat([c2, pd.DataFrame([{"table": "resources", "row_key": k, "column": "tech_life_yr",
                                               "source_id": SRC, "vintage": "G7-7a", "retrieved": RETRIEVED,
                                               "method": "assumed", "basis": why, "confidence": "low",
                                               "est_level": ""} for k in r2.resource_id[cand]])])
            note("M2", "years_rho_growth", "4 x 1-yr spans, rho 0, growth 0, L = n = 1", why)
        else:
            note("M2", "model_years", "2025, 2030, 2035 + tail 2040 (5 yr, truncate); report to 2035",
                 "assumed (DECISIONS 102(6); design O3)")
            note("M3", "discount_rate", f"{RHO} real", "assumed (design O4): real WACC of the case's finance class x_simple_crf")
            note("M4", "load_growth", "+1.5 %/yr", "assumed (DECISIONS 102(6))")
            note("M5", "capex_trajectory", "see candidate_by_vintage.csv",
                 "assumed; verify: NREL ATB 2024 Moderate shape, recalled, not looked up")
            note("M6", "fuel", "flat real", "assumed (DECISIONS 102(6))")

        if variant in ("prm", "flatelcc"):
            r2["elcc_class"] = [CLASS_OF_TECH[t] for t in r2.tech]
            c2 = pd.concat([c2, pd.DataFrame([{
                "table": "resources", "row_key": "*", "column": "elcc_class", "source_id": SRC, "vintage": "G7-7a",
                "retrieved": RETRIEVED, "method": "assumed", "confidence": "low", "est_level": "",
                "basis": "assumed: tech -> PJM ELCC class (solar_pv and csp as tracking solar, rtpv as fixed-tilt, "
                         "313_storage_1 (3 h) as 3/4 of the 4-h rating, 100-h LDES as the 10-h class, rounded down)"}])])
            used = set(r2.elcc_class)
            own["elcc"] = prov(pd.DataFrame(
                [{"class": k, "year": y, "elcc_frac": v[0 if y == 2025 else 1]} for k, v in ELCC.items() if k in used
                 for y in years]), [
                ("assumed; verify: " + ("PJM 2026/27 BRA class rating [S19] used for 2025" if y == 2025 else
                                        "PJM 2028/29 BRA class rating [S21] held flat from 2030")
                 + ", docs/drafts/pjm-rpm-notes.md section 3.2"
                 + ("; 3-h class = 0.75 x 4-h rating (project assumption)" if k == "storage_3h" else "")
                 + ("; oil CT not listed for 2026/27, 2027/28 value used" if k == "oil_ct" and y == 2025 else ""))
                for k in ELCC if k in used for y in years])
            req = pd.DataFrame([{"year": y, "peak_mw": round(peak * (1 + GROWTH) ** (y - years[0]), 1),
                                 "irm_frac": REQ[y][0], "pool_ucap_frac": REQ[y][1], "area": "system"}
                                for y in years])
            own["ra_requirement"] = prov(req, [
                f"peak_mw derived: max hourly system load of rts_gmlc_x load.csv ({peak:.1f} MW) x 1.015^(year-2025); "
                f"IRM and pool UCAP factor assumed; verify: PJM {'2025/26 IRM, 2026/27 factor' if y == 2025 else '2027/28-2028/29 values held flat'}"
                " (docs/drafts/pjm-rpm-notes.md section 2)" for y in years])
            note("M7", "ra.prm", "IRM 17.8 % (2025), 20 % after; class ELCC in elcc.csv",
                 f"assumed; verify: PJM public BRA parameters, docs/drafts/pjm-rpm-notes.md; {MIXED}")

        if variant == "flatelcc":
            hold_accreditation(own)
            extra_rows[-1]["value"] = "IRM 20 % in every year; class ELCC in elcc.csv (2030 values in every year)"
            note("M8", "ra accreditation trajectory", f"class ELCC, IRM, pool UCAP factor held at {HOLD} values",
                 f"assumed (sensitivity: held at {HOLD} value); peak_mw and every other input as rts_gmlc_x_my_prm")

        if variant != "my":
            write(r2, out / "resources.csv")
            tables["resources"] = {"file": "resources.csv", "sha256": sha(out / "resources.csv")}
        for name, df in own.items():
            write(df, out / f"{name}.csv")
            tables[name] = {"file": f"{name}.csv", "sha256": sha(out / f"{name}.csv")}
        write(c2, out / "provenance_cells.csv")
        write(pd.concat([base_assumptions, pd.DataFrame(extra_rows)]), out / "assumptions.csv")

        switches = {"ts.mode": "clustered", "ts.n_periods": 16, "ts.shoulder.k": 4, "ts.shoulder.hours": 100,
                    "my.mode": "multi", "my.years": years, "my.tail_years": 1 if flat else 5,
                    "my.discount_rate": 0.0 if flat else RHO}
        if variant in ("prm", "flatelcc"):
            switches["ra.prm"] = "on"
        what = {"my": "multi-year 2025/30/35 + tail 2040, load +1.5 %/yr, ATB-Moderate-shaped candidate costs, flat fuel",
                "prm": "rts_gmlc_x_my with the planning reserve margin ra.prm on (PJM-style ELCC and IRM)",
                "flatelcc": f"sensitivity: rts_gmlc_x_my_prm with class ELCC, IRM and pool UCAP factor held at {HOLD} values "
                            "in every model year",
                "collapse": "year-collapse check (growth 0, rho 0, L = n = 1): must equal 4 x rts_gmlc_x at (16, 4)"}[variant]
        manifest = {**base_manifest, "case_id": case_id, "formulation_version": "F-0.8",
                    "description": f"{what}; G7-7a. All trajectories assumed. F7-0-2: no age retirement.",
                    "switches": switches, "tables": tables}
        (out / "case.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False, width=110))
        (out / "README.md").write_text(
            f"# cases/{case_id}\n\n{what} (gate-7.md section 4 C7-1, G7-7a). Written by `scripts/make_rts_gmlc_x_my.py`; "
            "do not edit by hand.\nBase inputs are read from `../rts_gmlc_x` and `../rts_gmlc` (hash-pinned). Setting: "
            "ts.shoulder on, N = 16, k = 4.\nEvery new value is `assumed` (the peak is `derived`), confidence low; see "
            "`assumptions.csv` M rows and each row's `basis`.\n\n**F7-0-2: no age retirement.** RTS-GMLC has no "
            "commissioning years; existing capacity is flat across model years.\n"
            + ("\nResults are reported to 2035 (the last model year is distorted by the horizon end).\n" if not flat else "")
            + "\nTest system, internal use only (DECISIONS 34). Full-size solves run on Actions (G7-8).\n"
            + MIXED_NOTE.get(variant, ""))


if __name__ == "__main__":
    main()
