#!/usr/bin/env python3
"""Convert the GenX example system `example_systems/1_three_zones` (MA, CT, ME) into the capex-model input schema S-0.1
(docs/data-schema.md) as the case `cases/genx_3zone/` (G6-7a; Gate 6 part B, docs/gates/gate-6.md section 4).

Usage:  python scripts/convert_genx.py [GENX_EXAMPLE_DIR] [--out cases/genx_3zone] [--retrieved YYYY-MM-DD] [--allow-other-commit]
Default GENX_EXAMPLE_DIR = /tmp/genx_src/g/example_systems/1_three_zones (a clone of github.com/GenXProject/GenX.jl at tag v0.4.5).
Deterministic (no randomness, no network); rerunning on the same clone reproduces every file byte for byte, sha256 pins included.

GenX files are read as DATA ONLY (no code is copied, DECISIONS 1). GenX.jl is GPL-2.0; the licence text is read from the clone
(LICENSE at the repo root) and its sha256 and first line are recorded in the case (assumption G1, case.yaml `source`).

Matched options (gate-6.md section 4) encoded here: clustered time (ts.n_periods 16, 72-h periods, no shoulder), cyclic storage within the period
(storage.inter_period off), no UC (start-up data kept as x_ columns, not used), no transmission expansion (Network.csv line limits are fixed
links), no losses, no CO2/ESR/min-cap/CRM, no reserves, no retirement, ONE non-served-energy segment at GenX's own first-segment VOLL, fuel prices as daily
values, annualised costs = GenX Inv_Cost + Fixed_OM taken as-is through `cfix_override_*` (annualisation override, flagged everywhere).
Every value carries source_id / vintage / method / basis / confidence (docs/data-sources.md): GenX numbers `observed`, aggregations `derived`,
our own choices `assumed`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[1]
DEFAULT_SRC = Path("/tmp/genx_src/g/example_systems/1_three_zones")
SRC_ID = "genx_examples"
PIN_TAG = "v0.4.5"
PIN_COMMIT = "c1000b9ce47d9c2bb616bf6914b7664f1bced6d0"
PIN_TAG_OBJECT = "8c3d5a7ce42277be8e7c645c9da7fa10a8524dac"
VINTAGE = f"genx@{PIN_TAG}+{PIN_COMMIT[:7]}"
CASE_ID = "genx_3zone"
BASE_YEAR = 2024
MODEL_YEAR = 2021            # 365 d (assumed calendar; GenX gives none): J = 121 blocks + 48-h remainder
T = 72
N_PERIODS = 16               # frozen N (DECISIONS 98)
HOURS = 8760
ZONES = {1: ("ma", "MA"), 2: ("ct", "CT"), 3: ("me", "ME")}      # GenX zone number -> (our id, GenX region label)
EX = "example_systems/1_three_zones"
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]


# ------------------------------------------------------------------------------------------------ small helpers
GENX_SOURCE_ROW = 'genx_examples,"GenX example system 1_three_zones (MA, CT, ME) of GenX.jl (GenXProject/GenX.jl, MIT/Princeton) at tag v0.4.5, commit c1000b9ce47d9c2bb616bf6914b7664f1bced6d0; GNU GPL v2: inputs used as data only, no code copied (DECISIONS 1); cross-check case cases/genx_3zone, converted by scripts/convert_genx.py"'


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(df: pd.DataFrame, path: Path) -> None:
    if path.suffix == ".gz":   # mtime=0 and no embedded filename -> byte-reproducible
        with open(path, "wb") as fh:
            df.to_csv(fh, index=False, compression={"method": "gzip", "mtime": 0, "filename": ""}, lineterminator="\n")
    else:
        df.to_csv(path, index=False, lineterminator="\n")


def rid(name: str) -> str:
    return name.lower()


def git(root: Path, *args: str) -> str | None:
    try:
        return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def block_of(h: int) -> tuple[int, int]:
    """0-based GenX hour -> (period index 0..121, t 1-based within the 72-h block); period 121 is the 48-h remainder."""
    return h // T, h % T + 1


# ------------------------------------------------------------------------------------------------ the converter
class Conv:
    def __init__(self, src: Path, out: Path, retrieved: str):
        self.src, self.out, self.retrieved = src, out, retrieved
        self.root = src.parents[1]                       # clone root (holds LICENSE)
        self.cells: list[dict] = []
        self.notes: list[dict] = []
        self.d = lambda f: self.src / f

    # provenance ---------------------------------------------------------------------------------------------
    def row_prov(self, basis: str, method: str = "observed", confidence: str = "high", est_level=None) -> dict:
        d = dict(source_id=SRC_ID, vintage=VINTAGE, retrieved=self.retrieved, method=method, basis=basis, confidence=confidence)
        if est_level is not None:
            d["est_level"] = est_level
        return d

    def cell(self, table: str, key: str, column: str, basis: str, method: str, confidence: str, est_level=None, source_id=SRC_ID) -> None:
        self.cells.append(dict(table=table, row_key=key, column=column, source_id=source_id, vintage=VINTAGE if source_id == SRC_ID else "G6-7a",
                               retrieved=self.retrieved, method=method, basis=basis, confidence=confidence, est_level=est_level))

    def note(self, id_: str, parameter: str, applies_to: str, value: str, method: str, confidence: str, basis: str, status: str,
             est_level=None) -> None:
        self.notes.append(dict(id=id_, parameter=parameter, applies_to=applies_to, value=value, method=method, est_level=est_level,
                               confidence=confidence, source_id=SRC_ID, basis=basis, status=status))

    # source guards ------------------------------------------------------------------------------------------
    def source_info(self, allow_other: bool) -> dict:
        lic = self.root / "LICENSE"
        commit = git(self.root, "rev-parse", "HEAD")
        tag = git(self.root, "describe", "--tags", "--exact-match")
        if commit is not None and not allow_other:
            assert commit == PIN_COMMIT, f"GenX clone at {commit}, pinned {PIN_COMMIT} (pass --allow-other-commit to override)"
        first = lic.read_text().splitlines()[0].strip() if lic.exists() else ""
        assert lic.exists() and "GNU GENERAL PUBLIC LICENSE" in first, "GenX LICENSE not found / not GPL"
        text = lic.read_text()
        version = "2" if "Version 2, June 1991" in text else "unknown"
        return dict(name="GenX.jl", url="https://github.com/GenXProject/GenX.jl", tag=tag or PIN_TAG, tag_object=PIN_TAG_OBJECT,
                    commit=commit or PIN_COMMIT, example=EX, license=f"GNU GPL v{version} (GPL-2.0; LICENSE at repo root)",
                    license_sha256=sha256(lic), data_use="inputs read as data only; no GenX code copied (DECISIONS 1)")

    # tables -------------------------------------------------------------------------------------------------
    def build(self, allow_other: bool = False) -> None:
        src = self.source_info(allow_other)
        self.source = src
        th = pd.read_csv(self.d("resources/Thermal.csv"))
        vre = pd.read_csv(self.d("resources/Vre.csv"))
        sto = pd.read_csv(self.d("resources/Storage.csv"))
        net = pd.read_csv(self.d("system/Network.csv"), encoding="utf-8-sig")
        dem = pd.read_csv(self.d("system/Demand_data.csv"))
        fuels = pd.read_csv(self.d("system/Fuels_data.csv"))
        var = pd.read_csv(self.d("system/Generators_variability.csv"))
        assert len(dem) == HOURS and len(fuels) == HOURS + 1 and len(var) == HOURS
        assert dem["Time_Index"].dropna().astype(int).tolist() == list(range(1, HOURS + 1))
        assert int(dem["Rep_Periods"].iloc[0]) == 1 and int(dem["Timesteps_per_Rep_Period"].iloc[0]) == HOURS
        self.settings = yaml.safe_load(self.d("settings/genx_settings.yml").read_text())
        self.periods()
        self.zones_links(net)
        self.load(dem)
        self.fuel(fuels, th)
        self.resources(th, vre, sto)
        self.availability(vre, var, th, sto)
        self.finance()
        self.register(dem, th, vre, sto, net, var, fuels)

    def periods(self) -> None:
        n_full, rem_h = divmod(HOURS, T)                           # 121 blocks, 48 h remainder (2021 = 365 d)
        d0 = dt.date(MODEL_YEAR, 1, 1)
        rows = [dict(period_id=f"p{j + 1:03d}", weight_blocks=1.0, rep_kind="full_block", days_represented=3.0,
                     source_start_date=(d0 + dt.timedelta(days=3 * j)).isoformat()) for j in range(n_full)]
        rows.append(dict(period_id=f"p{n_full + 1:03d}", weight_blocks=rem_h / T, rep_kind="remainder", days_represented=rem_h / 24,
                         source_start_date=(d0 + dt.timedelta(days=3 * n_full)).isoformat()))
        self.periods_df = pd.DataFrame(rows)
        self.n_full, self.rem_h = n_full, rem_h

    def pt(self, h: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        j, t = h // T, h % T + 1
        return np.array([f"p{x + 1:03d}" for x in j]), t

    def zones_links(self, net: pd.DataFrame) -> None:
        basis = f"published test-system value: GenX {EX}/system/Network.csv (zone rows: Network_zones; label only, no numeric value)"
        self.zones_df = pd.DataFrame([dict(zone_id=zid, name=f"{label} (GenX zone z{n})", rto="genx_example", **self.row_prov(basis))
                                      for n, (zid, label) in ZONES.items()])
        lines = net.dropna(subset=["Network_Lines"]).copy()
        assert len(lines) == 2 and (lines["Line_Max_Reinforcement_MW"] > 0).all()
        rows = []
        for _, r in lines.iterrows():
            a, b = ZONES[int(r["Start_Zone"])][0], ZONES[int(r["End_Zone"])][0]
            cap = float(r["Line_Max_Flow_MW"])
            rows.append(dict(link_id=f"{a}_{b}", zone_from=a, zone_to=b, ntc_fwd_mw=cap, ntc_rev_mw=cap, dollar_year=BASE_YEAR,
                             **self.row_prov(f"published test-system value: GenX {EX}/system/Network.csv, line {r['transmission_path_name']}: "
                                             "Line_Max_Flow_MW -> ntc_fwd_mw = ntc_rev_mw (GenX flow limit is symmetric); transmission is a "
                                             "pipe model in both tools; Line_Loss_Percentage, Line_Max_Reinforcement_MW and reinforcement cost "
                                             "are NOT used (no losses, no expansion; assumption G8)"),
                             x_genx_line_loss_frac=float(r["Line_Loss_Percentage"]),
                             x_genx_max_reinforcement_mw=float(r["Line_Max_Reinforcement_MW"]),
                             x_genx_reinforcement_usd_mw_yr=float(r["Line_Reinforcement_Cost_per_MWyr"])))
        self.links_df = pd.DataFrame(rows)

    def load(self, dem: pd.DataFrame) -> None:
        h = np.arange(HOURS)
        pid, t = self.pt(h)
        parts = []
        for n, (zid, _) in ZONES.items():
            parts.append(pd.DataFrame(dict(zone=zid, period_id=pid, t=t, demand_mw=dem[f"Demand_MW_z{n}"].to_numpy(float))))
        self.load_df = pd.concat(parts, ignore_index=True)
        basis = (f"published test-system value: GenX {EX}/system/Demand_data.csv Demand_MW_z<n> (MW, hourly, 8,760 h, Rep_Periods 1); hour h "
                 "-> (period, t) by consecutive 72-h blocks of a nominal 365-d year (assumption G3); gross load, no BTM solar in the case")
        self.load_meta_df = pd.DataFrame([dict(zone=zid, net_of_btm=False, year=MODEL_YEAR, **self.row_prov(basis))
                                          for zid, _ in ZONES.values()])

    def fuel(self, fuels: pd.DataFrame, th: pd.DataFrame) -> None:
        co2 = fuels.iloc[0]
        assert fuels["Time_Index"].iloc[0] == 0
        px = fuels.iloc[1:].reset_index(drop=True)
        hubs = sorted({str(f) for f in th["Fuel"]})
        day = np.arange(HOURS) // 24
        daily_rows, hourly_parts, meta = [], [], []
        h = np.arange(HOURS)
        pid, t = self.pt(h)
        self.fuel_const = {}
        for hub in hubs:
            s = px[hub].to_numpy(float)
            by_day = s.reshape(-1, 24)
            self.fuel_const[hub] = bool(np.all(by_day == by_day[:, :1]))
            mean_d = by_day.mean(axis=1)                      # daily mean ($/MMBtu); exact if constant within the day
            max_dev = float(np.abs(by_day - mean_d[:, None]).max())
            d0 = dt.date(MODEL_YEAR, 1, 1)
            for d, v in enumerate(mean_d):
                daily_rows.append(dict(fuel_hub=rid(hub), date=(d0 + dt.timedelta(days=d)).isoformat(), price_usd_mmbtu=float(v),
                                       dollar_year=BASE_YEAR, source_id=SRC_ID, vintage=VINTAGE, retrieved=self.retrieved, method="derived",
                                       confidence="high",
                                       basis=f"daily mean of the 24 hourly values of GenX Fuels_data.csv column {hub} (hours 24d+1..24d+24); "
                                             f"max |hourly - daily mean| over the year = {max_dev:.3g} $/MMBtu", est_level=1))
            hourly_parts.append(pd.DataFrame(dict(fuel_hub=rid(hub), period_id=pid, t=t, price_usd_mmbtu=np.repeat(mean_d, 24))))
            meta.append(dict(fuel_hub=rid(hub), dollar_year=BASE_YEAR, price_basis="nominal_as_reported", license_class="gpl2_data_only",
                             **self.row_prov(f"daily mean of GenX {EX}/system/Fuels_data.csv column {hub} ($/MMBtu hourly; "
                                             f"{'constant within every day, so the daily mean is exact' if self.fuel_const[hub] else f'NOT constant within a day: max deviation {max_dev:.3g}'}); "
                                             "CO2 content row (Time_Index 0) not used; dollar_year assumed (G2)", method="derived", confidence="high", est_level=1)))
        self.fuel_df = pd.concat(hourly_parts, ignore_index=True)
        self.fuel_daily_df = pd.DataFrame(daily_rows)
        self.fuel_meta_df = pd.DataFrame(meta)
        self.fuel_map_df = pd.DataFrame([dict(fuel=rid(h_), fuel_hub=rid(h_)) for h_ in hubs])
        self.co2_content = {h_: float(co2[h_]) for h_ in hubs}

    def resources(self, th: pd.DataFrame, vre: pd.DataFrame, sto: pd.DataFrame) -> None:
        rows = []
        zone_of = lambda n: ZONES[int(n)][0]  # noqa: E731
        common = dict(status="candidate", k0_mw=0.0, xmax_mw=np.inf, dollar_year=BASE_YEAR)
        ovr_cfix = "derived: cfix_override = GenX Inv_Cost_per_MWyr + Fixed_OM_Cost_per_MWyr (annualisation bypassed, FLAGGED; assumption G5)"
        for _, r in th.iterrows():
            assert r["Existing_Cap_MW"] == 0 and r["Max_Cap_MW"] == -1 and r["New_Build"] == 1 and r["Can_Retire"] == 0
            i = rid(r["Resource"])
            rows.append(dict(resource_id=i, zone=zone_of(r["Zone"]), type="TH", tech="gas_cc", fuel=rid(r["Fuel"]), **common,
                             heat_rate_mmbtu_mwh=float(r["Heat_Rate_MMBTU_per_MWh"]), vom_usd_mwh=float(r["Var_OM_Cost_per_MWh"]),
                             cfix_override_usd_mw_yr=float(r["Inv_Cost_per_MWyr"] + r["Fixed_OM_Cost_per_MWyr"]),
                             **self.row_prov(f"published test-system value: GenX {EX}/resources/Thermal.csv (Existing_Cap_MW 0 -> k0; Heat_Rate_MMBTU_per_MWh; "
                                             "Var_OM_Cost_per_MWh; Fuel). Row default; derived/assumed cells are overridden in provenance_cells.csv"),
                             x_genx_name=r["Resource"], x_genx_inv_usd_mw_yr=float(r["Inv_Cost_per_MWyr"]),
                             x_genx_fom_usd_mw_yr=float(r["Fixed_OM_Cost_per_MWyr"]), x_cap_size_mw=float(r["Cap_Size"]),
                             x_start_cost_usd_mw=float(r["Start_Cost_per_MW"]), x_start_fuel_mmbtu_mw=float(r["Start_Fuel_MMBTU_per_MW"]),
                             x_up_time_h=float(r["Up_Time"]), x_down_time_h=float(r["Down_Time"]),
                             x_ramp_up_frac_h=float(r["Ramp_Up_Percentage"]), x_ramp_dn_frac_h=float(r["Ramp_Dn_Percentage"]),
                             x_min_power_frac=float(r["Min_Power"])))
            self.cell("resources", i, "cfix_override_usd_mw_yr", ovr_cfix, "derived", "high", 1)
            self.cell("resources", i, "xmax_mw", "derived: GenX Max_Cap_MW = -1 means no limit -> inf (no sentinel, schema 6.2)", "derived", "high", 1)
        for _, r in vre.iterrows():
            assert r["Existing_Cap_MW"] == 0 and r["Max_Cap_MW"] == -1 and r["Num_VRE_Bins"] == 1
            i = rid(r["Resource"])
            wind = "wind" in r["Resource"]
            row = dict(resource_id=i, zone=zone_of(r["Zone"]), type="VRE", tech="wind" if wind else "solar_pv", **common,
                       cfix_override_usd_mw_yr=float(r["Inv_Cost_per_MWyr"] + r["Fixed_OM_Cost_per_MWyr"]),
                       **self.row_prov(f"published test-system value: GenX {EX}/resources/Vre.csv (Existing_Cap_MW 0 -> k0; Var_OM_Cost_per_MWh). "
                                       "Row default; derived/assumed cells are overridden in provenance_cells.csv"),
                       x_genx_name=r["Resource"], x_genx_inv_usd_mw_yr=float(r["Inv_Cost_per_MWyr"]),
                       x_genx_fom_usd_mw_yr=float(r["Fixed_OM_Cost_per_MWyr"]))
            if float(r["Var_OM_Cost_per_MWh"]) != 0:
                row["mc_override_usd_mwh"] = float(r["Var_OM_Cost_per_MWh"])
                self.cell("resources", i, "mc_override_usd_mwh",
                          "derived: GenX Var_OM_Cost_per_MWh used as the VRE marginal cost; the schema has no VOM column for VRE, so mc_override "
                          "(= VOM, VRE has no fuel) carries it exactly (assumption G13)", "derived", "high", 1)
            rows.append(row)
            self.cell("resources", i, "cfix_override_usd_mw_yr", ovr_cfix, "derived", "high", 1)
            self.cell("resources", i, "xmax_mw", "derived: GenX Max_Cap_MW = -1 means no limit -> inf (no sentinel, schema 6.2)", "derived", "high", 1)
        for _, r in sto.iterrows():
            assert r["Existing_Cap_MW"] == 0 and r["Existing_Cap_MWh"] == 0 and r["Max_Cap_MW"] == -1 and r["Max_Cap_MWh"] == -1
            i = rid(r["Resource"])
            ec, ed = float(r["Eff_Up"]), float(r["Eff_Down"])
            vom = float(r["Var_OM_Cost_per_MWh"]) + float(r["Var_OM_Cost_per_MWh_In"]) / (ec * ed)
            rows.append(dict(resource_id=i, zone=zone_of(r["Zone"]), type="ST", tech="battery", **common, e0_mwh=0.0, xmax_mwh=np.inf,
                             vom_usd_mwh=round(vom, 9), eta_c_frac=ec, eta_d_frac=ed, selfdis_frac_h=float(r["Self_Disch"]),
                             dur_min_h=float(r["Min_Duration"]), dur_max_h=float(r["Max_Duration"]),
                             cfix_override_usd_mw_yr=float(r["Inv_Cost_per_MWyr"] + r["Fixed_OM_Cost_per_MWyr"]),
                             cfix_e_override_usd_mwh_yr=float(r["Inv_Cost_per_MWhyr"] + r["Fixed_OM_Cost_per_MWhyr"]),
                             **self.row_prov(f"published test-system value: GenX {EX}/resources/Storage.csv (Eff_Up -> eta_c_frac; Eff_Down -> eta_d_frac; "
                                             "Self_Disch -> selfdis_frac_h; Min/Max_Duration -> dur_min_h/dur_max_h; Existing_Cap_MW/MWh 0). "
                                             "Row default; derived/assumed cells are overridden in provenance_cells.csv"),
                             x_genx_name=r["Resource"], x_genx_inv_usd_mw_yr=float(r["Inv_Cost_per_MWyr"]),
                             x_genx_fom_usd_mw_yr=float(r["Fixed_OM_Cost_per_MWyr"]), x_genx_inv_usd_mwh_yr=float(r["Inv_Cost_per_MWhyr"]),
                             x_genx_fom_usd_mwh_yr=float(r["Fixed_OM_Cost_per_MWhyr"]),
                             x_genx_vom_out_usd_mwh=float(r["Var_OM_Cost_per_MWh"]), x_genx_vom_in_usd_mwh=float(r["Var_OM_Cost_per_MWh_In"])))
            self.cell("resources", i, "cfix_override_usd_mw_yr", ovr_cfix.replace("MWyr", "MWyr (power)"), "derived", "high", 1)
            self.cell("resources", i, "cfix_e_override_usd_mwh_yr",
                      "derived: cfix_e_override = GenX Inv_Cost_per_MWhyr + Fixed_OM_Cost_per_MWhyr (energy capacity; annualisation bypassed, FLAGGED; "
                      "assumption G5)", "derived", "high", 1)
            self.cell("resources", i, "xmax_mw", "derived: GenX Max_Cap_MW = -1 means no limit -> inf (no sentinel, schema 6.2)", "derived", "high", 1)
            self.cell("resources", i, "xmax_mwh", "derived: GenX Max_Cap_MWh = -1 means no limit -> inf (no sentinel, schema 6.2)", "derived", "high", 1)
            self.cell("resources", i, "vom_usd_mwh",
                      f"derived: our VOM is per MWh discharged only; GenX charges Var_OM_Cost_per_MWh_In per MWh charged. With cyclic SOC closure "
                      f"each MWh discharged needs 1/(eta_c*eta_d) MWh charged, so vom = Var_OM_Cost_per_MWh + Var_OM_Cost_per_MWh_In/(Eff_Up*Eff_Down) "
                      f"= {r['Var_OM_Cost_per_MWh']} + {r['Var_OM_Cost_per_MWh_In']}/({ec}*{ed}) = {vom:.9f} (exact at the optimum; assumption G12)",
                      "derived", "high", 1)
        self.res_df = pd.DataFrame(rows)
        self.n_th, self.n_vre, self.n_st = len(th), len(vre), len(sto)

    def availability(self, vre: pd.DataFrame, var: pd.DataFrame, th: pd.DataFrame, sto: pd.DataFrame) -> None:
        h = np.arange(HOURS)
        pid, t = self.pt(h)
        parts, meta = [], []
        for _, r in vre.iterrows():
            s = var[r["Resource"]].to_numpy(float)
            assert ((s >= 0) & (s <= 1)).all()
            parts.append(pd.DataFrame(dict(resource_id=rid(r["Resource"]), period_id=pid, t=t, availability_frac=s)))
            meta.append(dict(resource_id=rid(r["Resource"]), profile_year=MODEL_YEAR, weather_year=np.nan,
                             **self.row_prov(f"published test-system value: GenX {EX}/system/Generators_variability.csv column {r['Resource']} "
                                             "(capacity factor, hourly, 8,760 h); hour -> (period, t) as the load (assumption G3)")))
        self.avail_df = pd.concat(parts, ignore_index=True)
        self.avail_meta_df = pd.DataFrame(meta)
        self.avail_tiny = int(((self.avail_df["availability_frac"] < 1e-3) & (self.avail_df["availability_frac"] > 0)).sum())
        # thermal and storage columns must be all 1 (then the schema default availability 1 is exact)
        for name in list(th["Resource"]) + list(sto["Resource"]):
            assert (var[name] == 1.0).all(), name

    def finance(self) -> None:
        self.fin_df = pd.DataFrame([dict(finance_class="genx_override_unused", mode="simple_crf", wacc_real_frac=0.07, source_id=SRC_ID,
                                         vintage="G6-7a", retrieved=self.retrieved, method="assumed", confidence="low",
                                         basis="PLACEHOLDER, NEVER USED: every candidate carries cfix_override_*, so annualisation (CRF) is bypassed and "
                                               "no WACC enters the objective; the loader needs a finance_default class (assumption G5)")])

    # assumptions book ---------------------------------------------------------------------------------------
    def register(self, dem, th, vre, sto, net, var, fuels) -> None:
        s = self.source
        n = self.note
        n("G1", "source", "case", f"{s['name']} {s['tag']} commit {s['commit']} (tag object {s['tag_object']}), {EX}; licence {s['license']}",
          "observed", "high", f"git clone of {s['url']} at the pinned tag; LICENSE sha256 {s['license_sha256']}; data used as inputs only, no code copied "
          "(DECISIONS 1); case records tag and commit in case.yaml `source` and source_files.csv lists every input file with sha256", "used")
        n("G2", "dollar_year", "resources, links, fuel_prices", str(BASE_YEAR), "assumed", "low",
          "GenX states no dollar year for the example costs; recorded 'as in GenX example, nominal unspecified' and set to the base year so the deflator "
          "factor is 1 (the only deflator row in data/common is 2024, a placeholder)", "used")
        n("G3", "calendar", "periods, load, availability, fuel_prices",
          f"nominal {MODEL_YEAR} (365 d): GenX hour 1 = 00:00 Jan 1; {self.n_full} full 72-h blocks + a {self.rem_h}-h remainder", "assumed", "low",
          "GenX data has 8,760 hourly rows and no calendar; the clustered time structure needs J full 72-h blocks (+ remainder iff D mod 3 > 0, schema 6.3); "
          "a 365-day year gives J = 121 + a 48-h remainder (period p122, weight 2/3). Dates are labels only: no value uses a weekday or date", "used")
        n("G4", "voll_usd_mwh", "case", "50000", "observed", "high",
          f"GenX Demand_data.csv: Voll 50000 x Cost_of_Demand_Curtailment_per_MW (segment 1) 1.0 = 50,000 $/MWh, Max_Demand_Curtailment 1.0 (100 % of "
          "demand may be curtailed); ONE segment only (gate-6.md section 4). The G6-7b workflow must set GenX to this single segment", "used")
        n("G5", "annualisation_override", "all 10 candidates",
          "cfix_override_usd_mw_yr (and cfix_e_override_usd_mwh_yr for storage) = GenX Inv_Cost + Fixed_OM, used as-is", "derived", "high",
          "FLAG (gate-6.md section 4): GenX gives annualised $/MW-yr and $/MWh-yr; our capex x CRF is bypassed through the existing cfix_override columns "
          "(data-schema 3.3; entered in the annualisation table as basis cfix_override). Candidates carry no capex_usd_*, life_yr or finance_class; the "
          "finance class genx_override_unused is a never-used placeholder. FOM columns are not set for candidates (the override already includes FOM)",
          "used", 1)
        n("G6", "start_costs_and_uc", "3 thermal", "dropped (kept as x_ columns)", "assumed", "high",
          "no unit commitment (matched option): Start_Cost_per_MW, Start_Fuel_MMBTU_per_MW, Up_Time, Down_Time, Cap_Size kept as x_* columns, not used. "
          "GenX example sets UCommit 2 (linearised); the G6-7b run must set UCommit 0", "used")
        n("G7", "ramps_and_min_power", "3 thermal", "NOT expressible; dropped (x_ columns)", "assumed", "medium",
          "GenX with UCommit 0 still enforces Ramp_Up/Dn_Percentage (0.64 per h) and Min_Power (0.338-0.474 of capacity) for non-UC thermal "
          "(thermal_no_commit.jl in the pinned clone). Our model has neither (ramps and Pmin arrive with UC, Gate 9). To match, the G6-7b GenX copy must "
          "set Min_Power 0 and Ramp_Up/Dn_Percentage 1 on the three thermal rows; otherwise the difference is explained line by line in G6-8", "used")
        n("G8", "transmission", "2 links", "limits fixed; losses, expansion dropped", "derived", "high",
          "Network.csv: Line_Max_Flow_MW (2950 MA-CT, 2000 MA-ME) -> symmetric ntc; Line_Loss_Percentage (0.0123, 0.0197), Line_Max_Reinforcement_MW and "
          "reinforcement cost kept as x_genx_* columns of links.csv, not used. GenX example sets NetworkExpansion 1 and Trans_Loss_Segments 1: the "
          "G6-7b run must set NetworkExpansion 0 and zero loss percentages", "used", 1)
        n("G9", "policies", "case", "CO2 cap, MinCapReq dropped", "assumed", "high",
          "GenX example enables CO2Cap 2 (rate-based 50 g/kWh) and MinCapReq 1 (policies/*.csv, policy_assignments/*.csv): not carried, matched option "
          "'no CO2/ESR/min-cap/CRM'; the G6-7b run must set CO2Cap 0, MinCapReq 0, EnergyShareRequirement 0, CapacityReserveMargin 0. Fuel CO2 "
          f"content (Fuels_data.csv row Time_Index 0: {', '.join(f'{k} {v:.5f}' for k, v in self.co2_content.items())} t/MMBtu) not carried", "used")
        n("G10", "reserves", "case", "none", "observed", "high",
          "Reg_Max, Rsv_Max, Reg_Cost, Rsv_Cost are 0 on every resource and OperationalReserves is not set in genx_settings.yml: nothing to drop", "used")
        n("G11", "other_nse_segments", "demand", "segments 2-4 dropped", "assumed", "high",
          "Demand_data.csv has 4 non-served-energy segments (cost fractions 1, 0.9, 0.55, 0.2 of Voll; max shares 1, 0.04, 0.024, 0.003); matched option "
          "is ONE segment at the first-segment value (G4). The G6-7b GenX copy keeps row 1 only", "used")
        n("G12", "storage_charge_vom", "3 storage", "folded into vom_usd_mwh (discharge)", "derived", "high",
          "see cell basis: vom = VOM_out + VOM_in/(eta_c*eta_d), exact when SOC closes in each period (cyclic)", "used", 1)
        n("G13", "vre_vom", "CT/ME wind", "0.1 $/MWh via mc_override_usd_mwh", "derived", "high",
          "VRE has no VOM column; mc_override replaces HR*phi+VOM and VRE has no fuel, so it equals the GenX Var_OM_Cost_per_MWh exactly. Solar VOM is 0", "used", 1)
        n("G14", "fuel_prices_daily", "3 gas hubs", "daily mean of GenX hourly values", "derived", "high",
          "gate-6.md section 4 'fuel prices as daily values'. Check: hourly values are constant within every 24-h day for "
          f"{', '.join(k for k, v in self.fuel_const.items() if v)}"
          f"{'' if all(self.fuel_const.values()) else '; NOT constant for ' + ', '.join(k for k, v in self.fuel_const.items() if not v)}; "
          "so the daily mean equals the GenX hourly price and the matched run needs no price change. The fuel_prices.csv rows repeat each daily value on its "
          "24 hours; fuel_prices_daily.csv keeps the 365 daily values with provenance", "used", 1)
        n("G15", "availability_default", "thermal, storage", "1.0 (omitted rows)", "observed", "high",
          "Generators_variability.csv columns of the 3 thermal and 3 storage resources are identically 1.0 (asserted by the converter), so the schema "
          "default availability 1 is exact; no forced-outage derate in GenX", "used")
        n("G16", "capacity_limits", "10 candidates", "xmax = inf", "derived", "high",
          "GenX Max_Cap_MW / Max_Cap_MWh = -1 (no limit), Existing_Cap_MW 0, Min_Cap_MW 0, New_Build 1, Can_Retire 0 on all 10 resources (asserted): "
          "pure greenfield build, nothing existing, nothing retires; matches the 'no retirement' option", "used", 1)
        n("G17", "tech_labels", "VRE", "onshore_wind -> tech 'wind'; solar_pv -> 'solar_pv'; CC -> 'gas_cc'; battery -> 'battery'", "assumed", "high",
          "our clustering identifies wind and solar by tech name (ts/source.py WIND_TECH / SOLAR_TECH); labels only, no numeric effect", "used")
        n("G18", "vre_availability_tiny", "VRE profiles", f"{self.avail_tiny} hourly values in (0, 1e-3)", "observed", "high",
          "values < 1e-3 are zeroed by the loader (schema 3.5; reported in the run as n_avail_zeroed); negligible against 1 % tolerances", "used")
        n("G19", "time_structure", "case", f"ts.mode clustered, ts.n_periods {N_PERIODS}, no shoulder; storage.inter_period off", "assumed", "high",
          "matched options of gate-6.md section 4 / DECISIONS 98: the case.yaml switches encode them; the full-year source tables are the GenX year as 121 "
          "blocks + remainder", "used")
        n("G20", "unused_genx_settings", "settings/*.yml", "not read", "assumed", "high",
          "genx_settings.yml: ParameterScale 1 (internal GW scaling only; every CSV value is MW or $/MW-yr, nothing rescaled here), TimeDomainReduction 1 and "
          "time_domain_reduction_settings.yml (GenX native TDR, reported-not-judged in G6-8), WriteShadowPrices, OutputFullTimeSeries: not carried", "used")
        self.notes_df = pd.DataFrame(self.notes)

    # output -------------------------------------------------------------------------------------------------
    def write(self) -> None:
        out = self.out
        out.mkdir(parents=True, exist_ok=True)
        files = {"periods": ("periods.csv", self.periods_df), "zones": ("zones.csv", self.zones_df), "links": ("links.csv", self.links_df),
                 "load": ("load.csv", self.load_df), "load_meta": ("load_meta.csv", self.load_meta_df),
                 "resources": ("resources.csv", self.res_df), "finance": ("finance.csv", self.fin_df),
                 "availability": ("availability.csv.gz", self.avail_df), "availability_meta": ("availability_meta.csv", self.avail_meta_df),
                 "fuel_map": ("fuel_map.csv", self.fuel_map_df), "fuel_prices": ("fuel_prices.csv", self.fuel_df),
                 "fuel_prices_meta": ("fuel_prices_meta.csv", self.fuel_meta_df)}
        for fn, df in files.values():
            write_csv(df, out / fn)
        write_csv(self.fuel_daily_df, out / "fuel_prices_daily.csv")
        cells = pd.DataFrame(self.cells)[["table", "row_key", "column"] + PROV + ["est_level"]]
        write_csv(cells, out / "provenance_cells.csv")
        write_csv(self.notes_df[["id", "parameter", "applies_to", "value", "method", "est_level", "confidence", "source_id", "basis", "status"]],
                  out / "assumptions.csv")
        write_csv(self.matched_options(), out / "genx_matched_options.csv")
        src_rows = []
        for f in ["resources/Thermal.csv", "resources/Vre.csv", "resources/Storage.csv", "system/Network.csv", "system/Demand_data.csv",
                  "system/Fuels_data.csv", "system/Generators_variability.csv", "settings/genx_settings.yml",
                  "settings/time_domain_reduction_settings.yml", "policies/CO2_cap.csv", "policies/Minimum_capacity_requirement.csv"]:
            src_rows.append(dict(genx_path=f"{EX}/{f}", sha256=sha256(self.d(f)), used="settings/policy file: read for the record, not converted"
                                 if f.startswith(("settings", "policies")) else "converted"))
        src_rows.append(dict(genx_path="LICENSE", sha256=self.source["license_sha256"], used="licence text (GPL-2.0), recorded"))
        write_csv(pd.DataFrame(src_rows), out / "source_files.csv")
        tables = {name: {"file": fn, "sha256": sha256(out / fn)} for name, (fn, _) in files.items()}
        # case-local source registry = data/common/sources.csv + the genx_examples row, so adding this case does not change the
        # shared registry (an input of every case) and leaves every other case fresh on the results tab
        common_src = (REPO / "data/common/sources.csv").read_text().rstrip("\n") + "\n"
        (out / "sources.csv").write_text(common_src + GENX_SOURCE_ROW + "\n")
        tables["sources"] = {"file": "sources.csv", "sha256": sha256(out / "sources.csv")}
        tables["deflator"] = {"file": "../../data/common/deflator.csv", "sha256": sha256(REPO / "data/common/deflator.csv")}
        manifest = {
            "case_id": CASE_ID,
            "description": (f"GenX example 1_three_zones (MA, CT, ME; {self.n_th} gas CC + {self.n_vre} VRE + {self.n_st} battery candidates, greenfield) "
                            f"at GenX.jl {self.source['tag']} commit {self.source['commit'][:7]}, converted by scripts/convert_genx.py; matched options of "
                            "gate-6.md section 4 (clustered 16 x 72 h, no UC/expansion/losses/policies/reserves/retirement, one NSE segment, "
                            "annualisation overridden with GenX $/MW-yr); G6-7a"),
            "schema_version": "S-0.1", "formulation_version": "F-0.7", "base_dollar_year": BASE_YEAR, "model_year": MODEL_YEAR, "dt_h": 1.0,
            "voll_usd_mwh": float(pd.read_csv(self.d("system/Demand_data.csv")).iloc[0]["Voll"]
                                  * pd.read_csv(self.d("system/Demand_data.csv")).iloc[0]["Cost_of_Demand_Curtailment_per_MW"]),
            "voll_dollar_year": BASE_YEAR, "finance_default": "genx_override_unused", "seed": 0, "solver": {"name": "highs"},
            "switches": {"ts.mode": "clustered", "ts.n_periods": N_PERIODS, "storage.inter_period": "off"},
            "audit_profile": "standard",
            "source": {k: self.source[k] for k in ("name", "url", "tag", "tag_object", "commit", "example", "license", "license_sha256", "data_use")}
                      | {"converter": "scripts/convert_genx.py", "annualisation_override": "FLAGGED: cfix_override_* = GenX Inv_Cost + Fixed_OM as-is"},
            "tables": tables,
        }
        (out / "case.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False, width=140))
        (out / "README.md").write_text(self.readme())

    def matched_options(self) -> pd.DataFrame:
        r = lambda k, f, ex, matched, why: dict(key=k, genx_file=f, example_value=ex, matched_value=matched, reason=why)  # noqa: E731
        st = self.settings
        g = "settings/genx_settings.yml"
        return pd.DataFrame([
            r("UCommit", g, st.get("UCommit"), 0, "no unit commitment (gate-6.md section 4)"),
            r("NetworkExpansion", g, st.get("NetworkExpansion"), 0, "no transmission expansion"),
            r("Trans_Loss_Segments / Line_Loss_Percentage", f"{g}; system/Network.csv", "1 / 0.0123, 0.0197", "any / 0, 0", "no losses"),
            r("CO2Cap", g, st.get("CO2Cap"), 0, "no CO2 policy"),
            r("MinCapReq", g, st.get("MinCapReq"), 0, "no min-capacity policy"),
            r("EnergyShareRequirement", g, st.get("EnergyShareRequirement"), 0, "no ESR"),
            r("CapacityReserveMargin", g, st.get("CapacityReserveMargin"), 0, "no CRM"),
            r("OperationalReserves", g, st.get("OperationalReserves", "absent"), 0, "no operating reserves"),
            r("TimeDomainReduction", g, st.get("TimeDomainReduction"), 0, "GenX reads OUR periods: Rep_Periods 16, Timesteps_per_Rep_Period 72, Sub_Weights = our weights x 72"),
            r("LongDurationStorage / OutputFullTimeSeries", g, st.get("OutputFullTimeSeries"), "off", "cyclic storage within each 72-h period"),
            r("Demand segments", "system/Demand_data.csv", "4 segments", "1 segment: Voll 50000, cost fraction 1, max share 1", "one NSE segment (G4, G11)"),
            r("Min_Power", "resources/Thermal.csv", "0.468, 0.338, 0.474", "0", "our model has no Pmin without UC (G7)"),
            r("Ramp_Up_Percentage / Ramp_Dn_Percentage", "resources/Thermal.csv", "0.64, 0.64", "1, 1", "our model has no ramp limits without UC (G7)"),
            r("Fuel prices", "system/Fuels_data.csv", "hourly, constant within each day", "unchanged (equal to the daily means)", "daily values (G14)"),
            r("Capacity limits / existing", "resources/*.csv", "Max_Cap -1, Existing 0, Can_Retire 0", "unchanged", "greenfield, no retirement (G16)"),
            r("Costs", "resources/*.csv", "Inv_Cost + Fixed_OM per MW-yr / MWh-yr", "unchanged", "our case uses them as-is (G5)"),
        ])

    def readme(self) -> str:
        s = self.source
        res = self.res_df
        return f"""# cases/{CASE_ID} -- GenX three-zone example, converted (G6-7a)

Generated by `python scripts/convert_genx.py [GENX_EXAMPLE_DIR]` (deterministic; rerunning on the same clone reproduces every file byte for byte).
Purpose: the cross-check case of Gate 6 part B (`docs/gates/gate-6.md` section 4, `docs/benchmarks.md` "GenX cross-check (G6)"): the same inputs are
solved by this model and, in G6-7b, by GenX itself.

## Source and licence
- **Source:** {s['name']} ({s['url']}), example `{EX}` (zones MA, CT, ME; `genx_examples` in `docs/data-sources.md`).
- **Tag / commit:** `{s['tag']}` (tag object `{s['tag_object']}`), commit `{s['commit']}`. To reproduce:
  `git clone --branch {s['tag']} {s['url']} /tmp/genx_src/g && python scripts/convert_genx.py` (the converter asserts the commit).
- **Licence:** {s['license']}; `LICENSE` sha256 `{s['license_sha256']}`. GenX files are used as **data only**; no GenX code is copied (DECISIONS 1).
  Whether the GPL covers input CSVs is not a legal opinion made here; internal test use.
- **Inputs read** (with sha256): `source_files.csv`. Provenance: every value carries source_id `genx_examples`, vintage `{VINTAGE}`, method
  `observed` (GenX numbers), `derived` (aggregations / unit transformations, est_level 1) or `assumed` (our choices); per-cell overrides in
  `provenance_cells.csv`, the assumptions register in `assumptions.csv` (G1-G20), GenX-side settings for the matched run in `genx_matched_options.csv`.

## ANNUALISATION OVERRIDE (flag)
GenX gives annualised costs. Our capex x CRF is **bypassed**: every candidate sets `cfix_override_usd_mw_yr` = `Inv_Cost_per_MWyr + Fixed_OM_Cost_per_MWyr`
and storage also `cfix_e_override_usd_mwh_yr` = `Inv_Cost_per_MWhyr + Fixed_OM_Cost_per_MWhyr` (data-schema 3.3; annualisation table basis
`cfix_override`). No `capex_usd_*`, `life_yr`, `finance_class` or `fom_*` on candidates; `finance.csv` holds one never-used placeholder class. Dollar year:
"as in GenX example, nominal unspecified", set to the base year 2024 (factor 1; assumption G2).

## Time and options (gate-6.md section 4)
`case.yaml` switches: `ts.mode: clustered`, `ts.n_periods: {N_PERIODS}` (frozen N, DECISIONS 98), 72-h periods, no `ts.shoulder` (k = 0),
`storage.inter_period: off` (cyclic within the period). The source tables are the GenX year (8,760 h) as a nominal 365-day year: {self.n_full} full
72-h blocks `p001..p{self.n_full:03d}` + a {self.rem_h}-h remainder `p{self.n_full + 1:03d}` (weight 2/3); dates are labels (G3). No UC, no expansion,
no losses, no CO2/ESR/min-cap/CRM, no reserves, no retirement, one non-served-energy segment: VOLL 50,000 $/MWh (GenX `Voll` x first segment cost fraction 1).

## Content
{len(ZONES)} zones (ma, ct, me), 2 links (ma_ct 2,950 MW, ma_me 2,000 MW, symmetric), {len(res)} candidate resources (no existing capacity):
{self.n_th} gas CC (one per zone), {self.n_vre} VRE (ma solar; ct wind, ct solar; me wind), {self.n_st} batteries (one per zone, 1-10 h duration, eta 0.92 each way).
Load 8,760 h x 3 zones (MW); VRE capacity-factor profiles 4 x 8,760; gas price hubs ma_ng, ct_ng, me_ng (daily).

## Mapping GenX column -> our column
| GenX file / column | Our table / column | Treatment |
|---|---|---|
| Thermal.csv `Resource`, `Zone` | resources `x_genx_name`, `resource_id` (lower case), `zone` (1,2,3 -> ma, ct, me) | label |
| Thermal.csv `Existing_Cap_MW` (0), `Max_Cap_MW` (-1), `New_Build`, `Can_Retire` | `k0_mw` 0, `xmax_mw` inf, `status` candidate | -1 = no limit -> inf; no retirement |
| Thermal.csv `Heat_Rate_MMBTU_per_MWh`, `Fuel` | `heat_rate_mmbtu_mwh`, `fuel` -> `fuel_map` hub (lower case) | as published (constant heat rate) |
| Thermal.csv `Var_OM_Cost_per_MWh` | `vom_usd_mwh` | as published |
| Thermal/Vre/Storage `Inv_Cost_per_MWyr` + `Fixed_OM_Cost_per_MWyr` | `cfix_override_usd_mw_yr` | sum, as-is (override flag); parts in `x_genx_inv_*`, `x_genx_fom_*` |
| Storage.csv `Inv_Cost_per_MWhyr` + `Fixed_OM_Cost_per_MWhyr` | `cfix_e_override_usd_mwh_yr` | sum, as-is |
| Storage.csv `Eff_Up`, `Eff_Down`, `Self_Disch` | `eta_c_frac`, `eta_d_frac`, `selfdis_frac_h` | as published |
| Storage.csv `Min_Duration`, `Max_Duration` | `dur_min_h`, `dur_max_h` | as published (energy between 1 and 10 x power) |
| Storage.csv `Var_OM_Cost_per_MWh`, `Var_OM_Cost_per_MWh_In` | `vom_usd_mwh` | out + in/(eta_c eta_d), exact with cyclic SOC (G12) |
| Vre.csv `Var_OM_Cost_per_MWh` (wind 0.1) | `mc_override_usd_mwh` | VRE VOM carrier (G13) |
| Generators_variability.csv (VRE columns) | `availability.csv.gz` | hour -> (period, t); thermal/storage columns all 1 -> omitted |
| Demand_data.csv `Demand_MW_z<n>` | `load.csv` `demand_mw` | MW, as published |
| Demand_data.csv `Voll`, segment 1 | `voll_usd_mwh` 50000 | other segments dropped (G11) |
| Fuels_data.csv hubs | `fuel_prices.csv` (+ `fuel_prices_daily.csv`) | daily means (constant within each day, G14) |
| Network.csv `Line_Max_Flow_MW`, `Start_Zone`, `End_Zone` | `links.csv` `ntc_fwd_mw = ntc_rev_mw` | fixed existing links |

## Dropped or approximated GenX features
- **Not expressible, approximated by dropping (G7):** thermal ramp limits (0.64/h) and `Min_Power` (non-UC thermal still has both in GenX); our model has neither
  without UC. Kept as `x_` columns. **G6-7b must neutralise them in the GenX run** (Min_Power 0, ramps 1) or G6-8 explains the difference.
- **Dropped by the matched options:** start costs / start fuel / min up-down / `Cap_Size` (no UC, G6); line losses, reinforcement limit and cost (G8);
  CO2 cap, min-capacity policy and fuel CO2 content (G9); reserves (all zero, G10); NSE segments 2-4 (G11); GenX native TDR and settings (G20);
  `ParameterScale` (internal only, no unit change; every CSV value is already MW or $/MW-yr).
- **Folded exactly:** storage charge VOM into the discharge VOM (G12); wind VOM via `mc_override` (G13).
- **Labels:** `onshore_wind` -> tech `wind`, `solar_pv`, CC -> `gas_cc`, `battery` (clustering reads wind/solar tech names, G17).
- Real-year calendar and dollar year are **assumed** (G2, G3); nothing else is assumed.

## Fixed numbers
{len(res)} resources; annual load {self.load_df['demand_mw'].sum() / 1e6:.3f} TWh, system peak (hourly sum) {self.load_df.groupby(['period_id', 't'])['demand_mw'].sum().max():,.0f} MW;
gas price range {self.fuel_df['price_usd_mmbtu'].min():.2f}-{self.fuel_df['price_usd_mmbtu'].max():.2f} $/MMBtu; {self.avail_tiny} VRE hours in (0, 1e-3) are zeroed by the loader (G18).
"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("genx_dir", nargs="?", default=str(DEFAULT_SRC), help="GenX example_systems/1_three_zones directory")
    ap.add_argument("--out", default=str(REPO / "cases" / CASE_ID))
    ap.add_argument("--retrieved", default="2026-12-18", help="date the GenX files were read (ISO)")
    ap.add_argument("--allow-other-commit", action="store_true")
    a = ap.parse_args(argv)
    c = Conv(Path(a.genx_dir).resolve(), Path(a.out), a.retrieved)
    c.build(a.allow_other_commit)
    c.write()
    print(f"wrote {a.out}: {len(c.res_df)} resources, {len(c.zones_df)} zones, {len(c.links_df)} links, {len(c.load_df)} load rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
