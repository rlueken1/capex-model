#!/usr/bin/env python3
"""Convert the GenX multi-stage example `example_systems/6_three_zones_w_multistage` into `cases/genx_3zone_ms` (perfect
foresight) and `cases/genx_3zone_ms_myopic` (G8-7; docs/gates/gate-8.md section 6; DECISIONS 122(5),(6)).

Usage:  python scripts/convert_genx_multistage.py GENX_CLONE [--retrieved YYYY-MM-DD] [--allow-other-commit]
GENX_CLONE is a clone of github.com/GenXProject/GenX.jl at tag v0.4.5 (commit c1000b9, asserted when the clone has git metadata).
Deterministic; no network. GenX files are read as DATA ONLY (no code copied, DECISIONS 1; GPL-2.0).

What the example is (reports/genx-data/multistage/source/): 3 stages x 10 years (multi_stage_settings.yml), system discount rate
WACC 0.045, the ten resources of 1_three_zones with identical costs in every stage, per-resource WACC / Capital_Recovery_Period /
Lifetime in Resource_multistage_data.csv. Stage inputs differ only in the CO2 cap (dropped by the matched options) and in the
stage demand.

The case is built ON `cases/genx_3zone` (same zones, links, periods, base load, availability, gas prices: referenced and
hash-pinned, after this script has checked value by value that the multi-stage example's stage files equal them) plus:
  resources.csv             genx_3zone resources + life_yr (= Capital_Recovery_Period) and tech_life_yr (no retirement in the
                            horizon: GenX applies lifetime retirement only to Can_Retire = 1 resources, and the matched setting is
                            Can_Retire = 0, conventions.md row 5)
  existing_by_year.csv      greenfield: 0 for every resource and year
  load_by_year.csv          stage demand / base demand when that is one factor per zone in every stage (case stays F-0.8); else
  load_hourly_by_year.csv.gz  the stages' 8,760 hourly values on the source periods (key zone, year, period_id, t; F-0.9 section
                            7.0.12 item 4; replaces load_by_year.csv; the case then needs formulation F-0.9, i.e. G8-6)
  fuel_by_year.csv          1.0 (the stages' Fuels_data.csv are equal, checked)
  candidate_by_vintage.csv  cfix_override per vintage (see below)
Model years = stage starts (2021, 2031, 2041: calendar labels assumed, as the 2021 label of genx_3zone), spans = stage lengths,
my.tail_years = last stage length, my.discount_rate = GenX WACC, my.eoh = truncate, shared periods (my.ts default).

cfix_override per vintage -- the convention match (reports/genx-data/multistage/conventions.md):
  perfect (genx_3zone_ms): GenX DDP charges a stage-p build DF_p * [ OCC_p + FOM * sum_{k >= p} OPEXMULT_k DF_k / DF_p ] with
      OCC_p = AIC * sum_{i=1..min(CRP, H_p)} (1 + WACC_tech)^-i   (H_p = years from the stage start to the horizon end).
    Ours charges override * PVA_v (formulation 7.0.5; override paid n = life_yr years inside the horizon, FOM term 0). So
      override_v = ( DF_v * OCC_v + FOM * Omega_v ) / PVA_v,
    with DF, Omega = sum of the year multipliers omega_k of the stages the vintage is alive, and PVA all from
    `capex.econ.pv_factor` (the model's own discount function), so our build-column coefficient equals GenX's by construction.
  myopic (genx_3zone_ms_myopic): GenX myopic leaves costs annual (OPEXMULT 1, no discounting) and charges AIC on the stage's
    new MW and FOM on all MW; our myopic window charges override * omega_j for Delta_j years (gate-8.md F8-0-3). Same argmin
    with override = AIC + FOM, the GenX values as-is (as in genx_3zone). This case reuses every table of genx_3zone_ms except
    candidate_by_vintage.csv and sets my.foresight = myopic (needs F-0.9 code, G8-4).
Every value carries source_id / vintage / method / basis / confidence (docs/data-sources.md): GenX numbers `observed`, the
override `derived` (est_level 1), calendar labels and option choices `assumed`.

--variant growth (cases/genx_3zone_ms_growth, _growth_myopic; ASSUMED stage data, internal test only): the example's stages are
identical once the CO2 cap is dropped (stage-3 demand differs from stage 1 by 1 MW in one hour), so the plain case cannot show a
vintage, timing or foresight effect. The growth variant keeps every GenX number and adds two assumed stage paths, applied to BOTH
models (ours here; GenX's stage files in scripts/genx_multistage/make_genx_ms_case.py, which reads stage_cost_multipliers.csv
and load_by_year.csv of the case): stage demand = GROWTH_LOAD x the stage-1 demand (uniform, so load_by_year and formulation
F-0.8) and investment cost by stage = GROWTH_INV x the example's Inv_Cost (FOM unchanged).
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
from capex.econ import pv_factor  # noqa: E402

EX = "example_systems/6_three_zones_w_multistage"
PIN_TAG = "v0.4.5"
PIN_COMMIT = "c1000b9ce47d9c2bb616bf6914b7664f1bced6d0"
VINTAGE = f"genx@{PIN_TAG}+{PIN_COMMIT[:7]}"
SRC_ID = "genx_examples_ms"
BASE = REPO / "cases" / "genx_3zone"
OUT = REPO / "cases" / "genx_3zone_ms"
OUT_MYOPIC = REPO / "cases" / "genx_3zone_ms_myopic"
REPORT = REPO / "reports" / "genx-data" / "multistage"
Y1 = 2021                       # calendar label of stage 1 (assumed; genx_3zone uses the same label, its assumption G3)
T, HOURS = 72, 8760
ZONES = {1: "ma", 2: "ct", 3: "me"}
SOURCE_ROW = (SRC_ID, "GenX example system 6_three_zones_w_multistage (three 10-year stages on the MA, CT, ME system) of GenX.jl "
              f"(GenXProject/GenX.jl) at tag {PIN_TAG}, commit {PIN_COMMIT}; GNU GPL v2: inputs used as data only, no code copied "
              "(DECISIONS 1); multi-stage cross-check cases cases/genx_3zone_ms and cases/genx_3zone_ms_myopic, converted by "
              "scripts/convert_genx_multistage.py")
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
# --variant growth: assumed stage paths (not GenX data, not a forecast). Load: +15 % per 10-year stage (about +1.4 %/yr).
# Investment-cost multipliers by stage: flat gas, declining wind / solar / battery (shape of the rts_gmlc_x_my assumption).
GROWTH_LOAD = [1.0, 1.15, 1.30]
GROWTH_INV = {"gas_cc": [1.0, 1.0, 1.0], "wind": [1.0, 0.90, 0.85], "solar_pv": [1.0, 0.80, 0.70], "battery": [1.0, 0.75, 0.65]}
GROWTH_BANNER = "ASSUMED BANNER (G8-7 growth variant; internal test data, not GenX data, not a forecast): "


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_csv(df: pd.DataFrame, path: Path) -> None:
    if path.suffix == ".gz":
        with open(path, "wb") as fh:
            df.to_csv(fh, index=False, compression={"method": "gzip", "mtime": 0, "filename": ""}, lineterminator="\n")
    else:
        df.to_csv(path, index=False, lineterminator="\n")


def prov(basis, method="observed", confidence="high", retrieved="") -> dict:
    return dict(source_id=SRC_ID, vintage=VINTAGE, retrieved=retrieved, method=method, basis=basis, confidence=confidence)


def hour_index(load: pd.DataFrame) -> np.ndarray:
    """1-based hour of the source year for (period_id, t) rows: consecutive 72-h blocks p001.. (genx_3zone assumption G3)."""
    return (load["period_id"].str[1:].astype(int).to_numpy() - 1) * T + load["t"].to_numpy(int)


class MsConv:
    def __init__(self, clone: Path, retrieved: str, allow_other: bool, variant: str = "example"):
        self.clone, self.ex, self.retrieved = clone, clone / EX, retrieved
        self.growth = variant == "growth"
        self.out = Path(str(OUT) + ("_growth" if self.growth else ""))
        self.out_myopic = Path(str(self.out) + "_myopic")
        head = None
        try:
            head = subprocess.run(["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        except Exception:  # noqa: BLE001 -- a copy without git metadata is allowed (the workflow asserts the commit itself)
            pass
        if head is not None and not allow_other:
            assert head == PIN_COMMIT, f"GenX clone at {head}, pinned {PIN_COMMIT}"
        self.head = head or f"{PIN_COMMIT} (not checked: no git metadata)"
        self.ms = yaml.safe_load((self.ex / "settings" / "multi_stage_settings.yml").read_text())
        self.n = int(self.ms["NumStages"])
        self.lens = [int(x) for x in self.ms["StageLengths"]]
        self.rho = float(self.ms["WACC"])
        assert len(self.lens) == self.n
        self.years = [Y1 + sum(self.lens[:k]) for k in range(self.n)]
        self.t_end = self.years[-1] + self.lens[-1] - 1
        self.used: list[tuple[Path, str]] = []
        self.checks: list[str] = []
        self.notes: list[dict] = []

    def stage(self, p: int, rel: str) -> Path:
        return self.ex / "inputs" / f"inputs_p{p}" / rel

    def use(self, path: Path, how: str) -> Path:
        self.used.append((path, how))
        return path

    def note(self, id_, parameter, applies_to, value, method, confidence, basis, status="used", est_level=""):
        self.notes.append(dict(id=id_, parameter=parameter, applies_to=applies_to, value=value, method=method, est_level=est_level,
                               confidence=confidence, source_id=SRC_ID, basis=basis, status=status))

    # ------------------------------------------------------------------ checks against cases/genx_3zone
    def check_same_across_stages(self, rel: str) -> None:
        h = {p: sha256(self.use(self.stage(p, rel), "checked equal in every stage" if p > 1 else "converted / checked"))
             for p in range(1, self.n + 1)}
        assert len(set(h.values())) == 1, f"{rel} differs between stages: {h} (not expressible: our availability, fuel shape, " \
                                          "network and resource parameters are shared by all model years)"
        self.checks.append(f"{rel}: byte-identical in all {self.n} stages")

    def resources(self) -> pd.DataFrame:
        for rel in ("resources/Thermal.csv", "resources/Vre.csv", "resources/Storage.csv", "resources/Resource_multistage_data.csv",
                    "system/Network.csv", "system/Generators_variability.csv", "system/Fuels_data.csv"):
            self.check_same_across_stages(rel)
        res = pd.read_csv(BASE / "resources.csv")
        th = pd.read_csv(self.stage(1, "resources/Thermal.csv"))
        vre = pd.read_csv(self.stage(1, "resources/Vre.csv"))
        sto = pd.read_csv(self.stage(1, "resources/Storage.csv"))
        msd = pd.read_csv(self.stage(1, "resources/Resource_multistage_data.csv")).set_index("Resource")
        gx = pd.concat([th, vre, sto], ignore_index=True).set_index("Resource")
        assert sorted(gx.index) == sorted(res["x_genx_name"]) == sorted(msd.index), "resource names differ from 1_three_zones"
        assert (gx["Existing_Cap_MW"] == 0).all() and (gx["New_Build"] == 1).all() and (gx["Max_Cap_MW"] == -1).all()
        res = res.set_index("x_genx_name", drop=False)
        # value-by-value equality with the converted single-stage case (the multi-stage files have their own bytes)
        pairs = [("Inv_Cost_per_MWyr", "x_genx_inv_usd_mw_yr"), ("Fixed_OM_Cost_per_MWyr", "x_genx_fom_usd_mw_yr"),
                 ("Heat_Rate_MMBTU_per_MWh", "heat_rate_mmbtu_mwh"), ("Eff_Up", "eta_c_frac"), ("Eff_Down", "eta_d_frac"),
                 ("Self_Disch", "selfdis_frac_h"), ("Min_Duration", "dur_min_h"), ("Max_Duration", "dur_max_h"),
                 ("Inv_Cost_per_MWhyr", "x_genx_inv_usd_mwh_yr"), ("Fixed_OM_Cost_per_MWhyr", "x_genx_fom_usd_mwh_yr")]
        n_cmp = 0
        for g, o in pairs:
            if g not in gx.columns or o not in res.columns:
                continue
            for name in gx.index[gx[g].notna()]:
                ours = res.loc[name, o]
                if pd.isna(ours):
                    continue
                assert float(ours) == float(gx.loc[name, g]), f"{name} {g}: multi-stage {gx.loc[name, g]} != genx_3zone {ours}"
                n_cmp += 1
        # VOM: thermal as published; wind carried by mc_override; storage folded (out + in / (eta_c eta_d)), genx_3zone G12, G13
        for name in th["Resource"]:
            assert float(res.loc[name, "vom_usd_mwh"]) == float(gx.loc[name, "Var_OM_Cost_per_MWh"])
        for name in vre["Resource"]:
            v, o = float(gx.loc[name, "Var_OM_Cost_per_MWh"]), res.loc[name, "mc_override_usd_mwh"]
            assert (v == 0 and pd.isna(o)) or float(o) == v, f"{name} VOM {v} vs mc_override {o}"
        for name in sto["Resource"]:
            fold = float(gx.loc[name, "Var_OM_Cost_per_MWh"]) + float(gx.loc[name, "Var_OM_Cost_per_MWh_In"]) / (
                float(gx.loc[name, "Eff_Up"]) * float(gx.loc[name, "Eff_Down"]))
            assert abs(float(res.loc[name, "vom_usd_mwh"]) - fold) <= 1e-9, f"{name} folded VOM {fold}"
        self.checks.append(f"resources: {n_cmp} cost / performance values + VOM of the 10 resources equal cases/genx_3zone "
                           "(Thermal.csv, Vre.csv, Storage.csv of the multi-stage example vs 1_three_zones, value by value)")
        self.can_retire = sorted(set(int(x) for x in gx["Can_Retire"]))
        self.gx, self.msd = gx, msd
        assert (msd[["Min_Retired_Cap_MW", "Min_Retired_Energy_Cap_MW", "Min_Retired_Charge_Cap_MW"]] == 0).all().all()
        horizon = sum(self.lens)
        out = res.reset_index(drop=True).copy()
        out["life_yr"] = [int(msd.loc[n, "Capital_Recovery_Period"]) for n in out["x_genx_name"]]
        out["tech_life_yr"] = horizon
        out["x_genx_lifetime_yr"] = [int(msd.loc[n, "Lifetime"]) for n in out["x_genx_name"]]
        out["x_genx_wacc_frac"] = [float(msd.loc[n, "WACC"]) for n in out["x_genx_name"]]
        self.res = out
        return out

    def network(self) -> None:
        net = pd.read_csv(self.stage(1, "system/Network.csv"), encoding="utf-8-sig").dropna(subset=["Network_Lines"])
        links = pd.read_csv(BASE / "links.csv")
        got = sorted((ZONES[int(r.Start_Zone)], ZONES[int(r.End_Zone)], float(r.Line_Max_Flow_MW)) for r in net.itertuples())
        want = sorted((r.zone_from, r.zone_to, float(r.ntc_fwd_mw)) for r in links.itertuples())
        assert got == want, f"Network.csv lines {got} != genx_3zone links {want}"
        self.checks.append("system/Network.csv: 2 lines, Line_Max_Flow_MW equal to cases/genx_3zone links.csv (no expansion, no losses)")

    def variability(self) -> None:
        var = pd.read_csv(self.stage(1, "system/Generators_variability.csv"))
        av = pd.read_csv(BASE / "availability.csv.gz")
        assert len(var) == HOURS
        vcol = [c for c in av.columns if c not in ("resource_id", "period_id", "t")][0]
        av = av.assign(hour=hour_index(av))
        names = self.res.set_index("resource_id")["x_genx_name"]
        worst = 0.0
        for r, g in av.groupby("resource_id"):
            s = g.sort_values("hour")[vcol].to_numpy(float)
            worst = max(worst, float(np.abs(s - var[names[r]].to_numpy(float)).max()))
        assert worst == 0.0, f"Generators_variability.csv differs from genx_3zone availability (max abs {worst})"
        others = [c for c in var.columns if c != "Time_Index" and c not in set(names[av["resource_id"].unique()])]
        assert all((var[c] == 1).all() for c in others)
        self.checks.append("system/Generators_variability.csv: VRE columns equal cases/genx_3zone availability.csv.gz hour by hour "
                           "(max abs difference 0); thermal and storage columns all 1")

    def fuels(self) -> None:
        fu = pd.read_csv(self.stage(1, "system/Fuels_data.csv"))
        px = fu.iloc[1:].reset_index(drop=True)
        assert len(px) == HOURS and fu["Time_Index"].iloc[0] == 0
        ours = pd.read_csv(BASE / "fuel_prices.csv")
        ours = ours.assign(hour=hour_index(ours))
        worst, hubs = 0.0, []
        for hub, g in ours.groupby("fuel_hub"):
            col = [c for c in px.columns if c.lower() == hub]
            assert col, f"hub {hub} not in the multi-stage Fuels_data.csv"
            s = px[col[0]].to_numpy(float).reshape(-1, 24)
            daily = np.repeat(s.mean(axis=1), 24)
            worst = max(worst, float(np.abs(g.sort_values("hour")["price_usd_mmbtu"].to_numpy(float) - daily).max()))
            hubs.append(hub)
        assert worst <= 1e-12, f"Fuels_data.csv prices differ from genx_3zone fuel_prices (max abs {worst}): write own fuel tables"
        self.hubs = hubs
        self.checks.append(f"system/Fuels_data.csv: daily prices of {hubs} equal cases/genx_3zone fuel_prices.csv "
                           f"(max abs difference {worst:.3g} $/MMBtu); file bytes differ from 1_three_zones (other columns / CO2 row)")

    def demand(self) -> None:
        base = pd.read_csv(BASE / "load.csv")
        base = base.assign(hour=hour_index(base))
        voll_ours = float(yaml.safe_load((BASE / "case.yaml").read_text())["voll_usd_mwh"])
        rows, hourly, self.factor, self.need_hourly = [], [], {}, False
        for p in range(1, self.n + 1):
            dem = pd.read_csv(self.use(self.stage(p, "system/Demand_data.csv"), "converted (stage demand)"))
            assert len(dem) == HOURS and float(dem["Voll"].iloc[0]) == voll_ours
            assert int(dem["Rep_Periods"].iloc[0]) == 1 and int(dem["Timesteps_per_Rep_Period"].iloc[0]) == HOURS
            for n, z in ZONES.items():
                d = dem[f"Demand_MW_z{n}"].to_numpy(float)
                b = base[base["zone"] == z].sort_values("hour")["demand_mw"].to_numpy(float)
                ratio = d / b
                lam = float(d.sum() / b.sum())
                scalar = bool(np.abs(d - lam * b).max() <= 1e-9 * b.max())
                if d.tolist() == b.tolist():
                    lam, scalar = 1.0, True
                self.factor[(z, p)] = (lam, scalar)
                self.need_hourly |= not scalar
                rows.append(dict(stage=p, year=self.years[p - 1], zone=z, annual_mwh=float(d.sum()), peak_mw=float(d.max()),
                                 peak_hour=int(d.argmax()) + 1, energy_ratio_to_base=lam, min_hourly_ratio=float(ratio.min()),
                                 max_hourly_ratio=float(ratio.max()), scalar_multiple_of_base=scalar,
                                 hours_different_from_base=int((d != b).sum())))
                h0 = np.arange(HOURS)
                hourly.append(pd.DataFrame(dict(
                    zone=z, year=self.years[p - 1], period_id=[f"p{j + 1:03d}" for j in h0 // T], t=h0 % T + 1, demand_mw=d,
                    **prov(f"published test-system value: GenX {EX}/inputs/inputs_p{p}/system/Demand_data.csv Demand_MW_z{n} (MW, "
                           "hourly); GenX Time_Index h -> (period, t) by consecutive 72-h blocks, as load.csv (genx_3zone G3)",
                           retrieved=self.retrieved))))
        self.stage_summary = pd.DataFrame(rows)
        self.hourly = pd.concat(hourly, ignore_index=True)
        if self.growth:                # assumed uniform stage factors replace the example's (near-identical) stage demand
            assert len(GROWTH_LOAD) == self.n
            self.factor = {(z, p): (GROWTH_LOAD[p - 1], True) for z in ZONES.values() for p in range(1, self.n + 1)}
            self.need_hourly = False

    # ------------------------------------------------------------------ cost by vintage
    def vintage_tables(self) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
        """(perfect-matched candidate_by_vintage, myopic candidate_by_vintage, audit table of the factors)."""
        y1, rho = self.years[0], self.rho
        omega = [pv_factor(rho, y, d, y1) for y, d in zip(self.years, self.lens)]
        perfect, myopic, audit = [], [], []
        self.inv_mult: list[dict] = []
        for r in self.res.itertuples():
            st = r.type == "ST"
            g = self.gx.loc[r.x_genx_name]
            w, crp = float(self.msd.loc[r.x_genx_name, "WACC"]), int(self.msd.loc[r.x_genx_name, "Capital_Recovery_Period"])
            parts0 = [("P", float(g["Inv_Cost_per_MWyr"]), float(g["Fixed_OM_Cost_per_MWyr"]))]
            if st:
                parts0.append(("E", float(g["Inv_Cost_per_MWhyr"]), float(g["Fixed_OM_Cost_per_MWhyr"])))
            for k, v in enumerate(self.years):
                mult = GROWTH_INV[r.tech][k] if self.growth else 1.0
                parts = [(comp, aic * mult, fom) for comp, aic, fom in parts0]
                self.inv_mult.append(dict(resource_id=r.resource_id, x_genx_name=r.x_genx_name, build_year=v, stage=k + 1, inv_multiplier=mult))
                m = min(crp, self.t_end - v + 1)                    # annuity years inside the horizon (GenX min(CRP, H); ours 7.0.5)
                pva = pv_factor(rho, v, m, y1)                     # ours: override paid in years v .. v+m-1
                df_v = pv_factor(rho, v, 1, y1)                    # DF(v)
                big_omega = 0.0
                for j in range(k, self.n):                         # alive in every later stage (tech life = horizon)
                    big_omega += omega[j]
                occ_factor = 0.0
                for i in range(1, m + 1):                          # GenX compute_overnight_capital_cost: end-of-year, tech WACC
                    occ_factor += (1.0 + w) ** (-i)
                over, as_is = {}, {}
                for comp, aic, fom in parts:
                    over[comp] = (df_v * aic * occ_factor + fom * big_omega) / pva
                    as_is[comp] = aic + fom
                    audit.append(dict(resource_id=r.resource_id, component=comp, build_year=v, stage=k + 1, inv_multiplier=mult,
                                      genx_aic=aic, genx_fom=fom,
                                      genx_wacc_tech=w, capital_recovery_period=crp, annuity_years_in_horizon=m,
                                      genx_occ_factor=occ_factor, genx_occ=aic * occ_factor, df=df_v, omega_alive=big_omega,
                                      genx_pv_cost_per_unit=df_v * aic * occ_factor + fom * big_omega, pva_ours=pva,
                                      cfix_override_perfect=over[comp], cfix_override_myopic=as_is[comp]))
                for table, val, basis in (
                        (perfect, over,
                         f"derived: ( DF_v x AIC x sum_(i=1..{m}) (1+{w})^-i + FOM x Omega_v ) / PVA_v with AIC, FOM, tech WACC {w} and "
                         f"Capital_Recovery_Period {crp} of GenX {EX} (Thermal/Vre/Storage.csv, Resource_multistage_data.csv), "
                         f"rho {rho}, DF, Omega, PVA from capex.econ.pv_factor: equals GenX's DDP cost of a stage-{k + 1} build "
                         "(truncated overnight cost + FOM on every stage alive); conventions.md rows 1-4; factors in vintage_cost_audit.csv"),
                        (myopic, as_is,
                         "derived: GenX Inv_Cost_per_MWyr + Fixed_OM_Cost_per_MWyr as-is (GenX myopic keeps annual costs, OPEXMULT 1; "
                         f"same value every stage; {EX}); conventions.md row 6")):
                    table.append(dict(resource_id=r.resource_id, build_year=v, capex_usd_mw=None, capex_usd_mwh=None, fom_usd_mw_yr=0,
                                      fom_usd_mwh_yr=0 if st else None, cfix_override_usd_mw_yr=repr(float(val["P"])),
                                      cfix_e_override_usd_mwh_yr=repr(float(val["E"])) if st else None, xmax_mw="inf",
                                      xmax_mwh="inf" if st else None, dollar_year=2024,
                                      **(prov(GROWTH_BANNER + f"GenX Inv_Cost x {mult} in stage {k + 1} (assumed), then " + basis,
                                              "assumed", "low", self.retrieved) if self.growth
                                         else prov(basis, "derived", "high", self.retrieved)), est_level=None if self.growth else 1))
        return pd.DataFrame(perfect), pd.DataFrame(myopic), pd.DataFrame(audit)

    # ------------------------------------------------------------------ write
    def matched_options(self) -> pd.DataFrame:
        base = pd.read_csv(BASE / "genx_matched_options.csv")
        gs = yaml.safe_load((self.ex / "settings" / "genx_settings.yml").read_text())
        ex_val = {"UCommit": gs.get("UCommit"), "NetworkExpansion": gs.get("NetworkExpansion"), "CO2Cap": gs.get("CO2Cap"),
                  "MinCapReq": gs.get("MinCapReq"), "EnergyShareRequirement": gs.get("EnergyShareRequirement"),
                  "CapacityReserveMargin": gs.get("CapacityReserveMargin"), "TimeDomainReduction": gs.get("TimeDomainReduction")}
        for k, v in ex_val.items():
            base.loc[base["key"] == k, "example_value"] = "absent" if v is None else str(v)
        base.loc[base["key"] == "CO2Cap", "reason"] = ("no CO2 policy (the example's rate-based cap tightens by stage, CO_2_Max_tons_MWh 1.0 / "
                                                         "0.5 / 0.05 in policies/CO2_cap.csv; dropped, so the stages differ only in demand)")
        base.loc[base["key"].str.startswith("Capacity limits"), ["example_value", "matched_value", "reason"]] = [
            f"Max_Cap -1, Existing 0, Can_Retire {self.can_retire}", "Can_Retire 0",
            "no endogenous retirement (gate-8.md section 6); in GenX this also switches off lifetime retirement (conventions.md row 5)"]
        extra = [
            ("MultiStage", "settings/genx_settings.yml", gs.get("MultiStage"), 1, "multi-stage run"),
            ("NumStages / StageLengths", "settings/multi_stage_settings.yml", f"{self.n} / {self.lens}", "unchanged",
             f"our my.years {self.years}, spans {self.lens[:-1]}, my.tail_years {self.lens[-1]}"),
            ("WACC (system discount rate)", "settings/multi_stage_settings.yml", self.ms["WACC"], "unchanged",
             f"our my.discount_rate {self.rho}"),
            ("Myopic", "settings/multi_stage_settings.yml", self.ms["Myopic"], "1 (myopic run) and 0 (DDP run)",
             "both foresight modes are run (gate-8.md section 6)"),
            ("ConvergenceTolerance", "settings/multi_stage_settings.yml", self.ms["ConvergenceTolerance"], "0.0001",
             "DDP relative gap 1e-4 (gate-8.md section 6, owner q12)"),
            ("WriteIntermittentOutputs", "settings/multi_stage_settings.yml", self.ms.get("WriteIntermittentOutputs"), 0, "final outputs only"),
            ("Resource_multistage_data.csv WACC / Capital_Recovery_Period / Lifetime", "resources/Resource_multistage_data.csv",
             "tech WACC 0.017-0.039, CRP 20, Lifetime 20", "unchanged",
             "read by GenX as given; our side carries them through the derived cfix_override per vintage (perfect) and life_yr"),
            ("Min_Retired_Cap_MW (all three)", "resources/Resource_multistage_data.csv", 0, "unchanged", "no forced retirement"),
            ("Stage periods", "inputs/inputs_p*/system", "8,760 h per stage, TDR on", "our shared periods in every stage",
             "my.ts = shared: the same N x 72 h representative periods and weights in every stage"),
        ]
        add = pd.DataFrame(extra, columns=["key", "genx_file", "example_value", "matched_value", "reason"])
        return pd.concat([base, add], ignore_index=True)

    def write(self) -> None:
        res = self.resources()
        self.network()
        self.variability()
        self.fuels()
        self.demand()
        perfect, myopic, audit = self.vintage_tables()
        base_manifest = yaml.safe_load((BASE / "case.yaml").read_text())
        for out in (self.out, self.out_myopic):
            out.mkdir(parents=True, exist_ok=True)
        ret = self.retrieved
        years = self.years

        # resources + per-cell provenance + assumptions
        write_csv(res, self.out / "resources.csv")
        cells = pd.read_csv(BASE / "provenance_cells.csv", dtype=str, keep_default_na=False)
        new_cells = [
            dict(table="resources", row_key="*", column="life_yr", **prov(
                f"published test-system value: GenX {EX}/inputs/inputs_p1/resources/Resource_multistage_data.csv "
                "Capital_Recovery_Period (years the annualised investment cost is paid; our n_r)", retrieved=ret), est_level=""),
            dict(table="resources", row_key="*", column="tech_life_yr", **prov(
                f"assumed: {sum(self.lens)} yr = the model horizon, i.e. no retirement inside the horizon. GenX Lifetime is "
                "20 yr (x_genx_lifetime_yr) but GenX enforces lifetime retirement only on Can_Retire = 1 resources and the matched "
                "setting is Can_Retire = 0 (gate-8.md section 6; conventions.md row 5)", "assumed", "low", ret), est_level=""),
        ]
        write_csv(pd.concat([cells, pd.DataFrame(new_cells)], ignore_index=True), self.out / "provenance_cells.csv")

        self.note("MS1", "source", "case", f"GenX.jl {PIN_TAG} commit {self.head}, {EX}", "observed", "high",
                  "pinned clone; files and sha256 in source_files.csv; built on cases/genx_3zone after the value checks in conversion_checks.txt")
        self.note("MS2", "model_years", "case", f"{years}, spans {self.lens}, horizon end {self.t_end}", "assumed", "low",
                  f"GenX gives stage numbers and lengths only (NumStages {self.n}, StageLengths {self.lens}); the calendar label {Y1} "
                  "of stage 1 is assumed (same label as genx_3zone, its G3); my.tail_years = last stage length; my.eoh = truncate "
                  "(GenX: costs after the horizon are not counted)")
        self.note("MS3", "discount_rate", "case", f"{self.rho}", "observed", "high",
                  "GenX multi_stage_settings.yml WACC (system discount rate used for DF and OPEXMULT)")
        self.note("MS4", "cfix_override per vintage", "all candidates", "candidate_by_vintage.csv", "derived", "high",
                  "perfect case: GenX DDP present-value cost of a stage build divided by our PVA (formula in the script header and "
                  "conventions.md); myopic case: GenX annual Inv + FOM as-is. FLAGGED annualisation override as in genx_3zone (G5)",
                  est_level=1)
        self.note("MS5", "retirement", "all candidates", f"none (tech_life_yr {sum(self.lens)}); example Can_Retire {self.can_retire} -> 0",
                  "assumed", "low", "matched option of gate-8.md section 6: no endogenous retirement; GenX then has no lifetime "
                  "retirement either (constraints exist only for Can_Retire = 1), so capacity lives to the horizon end on both sides")
        hourly_txt = ("stage demand is not a scalar multiple of the base load in at least one zone: load_hourly_by_year.csv carries "
                      "the stage hours (F-0.9 section 7.0.12 item 4) and replaces load_by_year") if self.need_hourly else \
                     "every stage demand is a scalar multiple of the base load: load_by_year carries the factor, no hourly table"
        self.note("MS6", "stage demand", "all zones", "stage_summary.csv", "observed", "high", hourly_txt)
        if self.growth:
            self.note("MS8", "stage load growth", "all zones", f"x {GROWTH_LOAD} by stage", "assumed", "low",
                      GROWTH_BANNER + "uniform factor on the stage-1 demand; written to load_by_year.csv and to GenX's stage Demand_data")
            self.note("MS9", "investment cost by stage", "all candidates", f"Inv_Cost x {GROWTH_INV}", "assumed", "low",
                      GROWTH_BANNER + "multiplier on GenX Inv_Cost_per_MWyr / MWhyr of the stage (FOM unchanged); stage_cost_multipliers.csv; "
                      "applied to GenX's stage resource files by make_genx_ms_case.py and inside cfix_override here")
        self.note("MS7", "stage differences dropped", "case", "CO2 cap by stage", "assumed", "low",
                  "the example's only other stage difference, the tightening CO2 cap (policies/CO2_cap.csv), is dropped by the matched "
                  "options (no policies before Gate 12)")
        ass = pd.concat([pd.read_csv(BASE / "assumptions.csv", dtype=str, keep_default_na=False), pd.DataFrame(self.notes)],
                        ignore_index=True)
        write_csv(ass, self.out / "assumptions.csv")

        own = {"existing_by_year": pd.DataFrame(
            [dict(resource_id=r, year=y, k0_mw=0.0, e0_mwh=None, **prov(
                f"published test-system value: GenX {EX} Existing_Cap_MW = 0 in every stage (greenfield)", retrieved=ret))
             for r in res["resource_id"] for y in years])}
        if not self.need_hourly:
            lam_rows = [dict(zone=z, year=years[p - 1], load_factor=repr(lam), **(prov(
                GROWTH_BANNER + f"stage demand = {lam} x the stage-1 demand of GenX {EX} (uniform over hours and zones; +15 % per "
                "10-year stage); the example's own stage demand (stage_summary.csv) is not used", "assumed", "low", ret) if self.growth
                else prov(f"derived: stage-{p} Demand_data.csv / base load (cases/genx_3zone load.csv = stage 1), one factor per zone, "
                          "exact to 1e-9 of the peak in every hour", "derived", "high", ret)), est_level=None if self.growth else 1)
                        for (z, p), (lam, _) in self.factor.items()]
            own["load_by_year"] = pd.DataFrame(sorted(lam_rows, key=lambda d: (list(ZONES.values()).index(d["zone"]), d["year"])))
        own["fuel_by_year"] = pd.DataFrame(
            [dict(fuel_hub=h, year=y, price_factor=1.0, **prov(
                f"published test-system value: GenX {EX} Fuels_data.csv is byte-identical in every stage", retrieved=ret))
             for h in self.hubs for y in years])
        own["candidate_by_vintage"] = perfect
        if self.need_hourly:
            own["load_hourly_by_year"] = self.hourly          # replaces load_by_year (exactly one of the two, 7.0.12 item 4)

        tables = {}
        for name, entry in base_manifest["tables"].items():
            f = entry["file"]
            tables[name] = {"file": f if f.startswith("..") else f"../genx_3zone/{f}", "sha256": entry["sha256"]}
        write_csv(pd.concat([pd.read_csv(BASE / "sources.csv", dtype=str, keep_default_na=False),
                             pd.DataFrame([dict(source_id=SOURCE_ROW[0], description=SOURCE_ROW[1])])], ignore_index=True),
                  self.out / "sources.csv")
        tables["sources"] = {"file": "sources.csv", "sha256": sha256(self.out / "sources.csv")}
        tables["resources"] = {"file": "resources.csv", "sha256": sha256(self.out / "resources.csv")}
        for name, df in own.items():
            fn = f"{name}.csv.gz" if name == "load_hourly_by_year" else f"{name}.csv"
            write_csv(df, self.out / fn)
            tables[name] = {"file": fn, "sha256": sha256(self.out / fn)}
        version = "F-0.9" if self.need_hourly else "F-0.8"
        switches = {**base_manifest["switches"], "my.mode": "multi", "my.years": years, "my.tail_years": self.lens[-1],
                    "my.discount_rate": self.rho}
        source = {**base_manifest["source"], "example": EX, "commit": self.head, "converter": "scripts/convert_genx_multistage.py",
                  "built_on": "cases/genx_3zone (tables referenced and hash-pinned)",
                  "annualisation_override": "FLAGGED: cfix_override per vintage = GenX DDP present-value cost / our PVA (derived)"}
        desc = (("ASSUMED GROWTH VARIANT (stage load x " + str(GROWTH_LOAD) + ", Inv_Cost multipliers by stage; not GenX data) of the "
                 if self.growth else "") +
                f"GenX example 6_three_zones_w_multistage ({self.n} stages x {self.lens} yr, system discount rate {self.rho}) at GenX.jl "
                f"{PIN_TAG} commit c1000b9, converted by scripts/convert_genx_multistage.py on top of cases/genx_3zone; perfect foresight; "
                "matched options of gate-8.md section 6 (shared 16 x 72 h periods, no UC/expansion/losses/policies/reserves/retirement, "
                "cfix_override per vintage matched to GenX's DDP cost convention); G8-7")
        man = {**base_manifest, "case_id": self.out.name, "description": desc, "formulation_version": version, "switches": switches,
               "source": source, "tables": tables}
        (self.out / "case.yaml").write_text(yaml.safe_dump(man, sort_keys=False, width=150))

        # myopic twin: every table of genx_3zone_ms except candidate_by_vintage
        write_csv(myopic, self.out_myopic / "candidate_by_vintage.csv")
        t2 = {}
        for name, entry in tables.items():
            f = entry["file"]
            t2[name] = {"file": f if f.startswith("../../") else (f if f.startswith("../genx_3zone/") else f"../{self.out.name}/{f}"),
                        "sha256": entry["sha256"]}
        t2["candidate_by_vintage"] = {"file": "candidate_by_vintage.csv", "sha256": sha256(self.out_myopic / "candidate_by_vintage.csv")}
        write_csv(pd.read_csv(self.out / "provenance_cells.csv", dtype=str, keep_default_na=False), self.out_myopic / "provenance_cells.csv")
        write_csv(ass, self.out_myopic / "assumptions.csv")
        man2 = {**man, "case_id": self.out_myopic.name, "formulation_version": "F-0.9",
                "description": desc.replace("perfect foresight", "myopic foresight (my.foresight = myopic, F-0.9)").replace(
                    "cfix_override per vintage matched to GenX's DDP cost convention", "cfix_override = GenX annual Inv + FOM as-is, GenX's myopic cost convention"),
                "switches": {**switches, "my.foresight": "myopic"},
                "source": {**source, "annualisation_override": "FLAGGED: cfix_override = GenX Inv_Cost + Fixed_OM as-is (myopic convention)"},
                "tables": t2}
        (self.out_myopic / "case.yaml").write_text(yaml.safe_dump(man2, sort_keys=False, width=150))

        # records
        if self.growth:
            mult = pd.DataFrame(self.inv_mult)
            write_csv(mult.assign(**prov(GROWTH_BANNER + "investment-cost multiplier by stage on the GenX example value", "assumed", "low", ret)),
                      self.out / "stage_cost_multipliers.csv")
        write_csv(self.stage_summary, self.out / "stage_summary.csv")
        write_csv(audit, self.out / "vintage_cost_audit.csv")
        write_csv(self.matched_options(), self.out / "genx_matched_options.csv")
        seen, rows = set(), []
        for path, how in self.used + [(self.ex / "settings" / f, "settings: read for the record / matched options")
                                      for f in ("multi_stage_settings.yml", "genx_settings.yml", "time_domain_reduction_settings.yml")] \
                + [(self.stage(p, "policies/CO2_cap.csv"), "policy file: read for the record, not converted")
                   for p in range(1, self.n + 1)]:
            if path in seen or not path.exists():
                continue
            seen.add(path)
            rows.append(dict(genx_path=str(path.relative_to(self.clone)), sha256=sha256(path), used=how))
        write_csv(pd.DataFrame(rows), self.out / "source_files.csv")
        (self.out / "conversion_checks.txt").write_text("\n".join(self.checks) + "\n")
        REPORT.mkdir(parents=True, exist_ok=True)
        if not self.growth:
            write_csv(self.stage_summary, REPORT / "stage_summary.csv")
        (self.out / "README.md").write_text(self.readme(version))
        (self.out_myopic / "README.md").write_text(
            f"# cases/{self.out_myopic.name}\n\nMyopic twin of `cases/{self.out.name}` (G8-7; gate-8.md section 6). Written by "
            f"`scripts/convert_genx_multistage.py`; do not edit by hand.\nEvery table is the one of `../{self.out.name}` (hash-pinned) "
            "except `candidate_by_vintage.csv`: `cfix_override` = GenX `Inv_Cost + Fixed_OM` per MW-yr as-is in every vintage, because "
            "GenX's myopic mode keeps annual costs (no discounting, OPEX multiplier 1) while its DDP mode uses truncated overnight "
            "costs (`reports/genx-data/multistage/conventions.md` rows 1-6).\n`my.foresight: myopic` needs formulation F-0.9 code "
            "(G8-4): **the case loads only after G8-4"
            + (" and G8-6 (`load_hourly_by_year`)" if self.need_hourly else "") + "**.\n\n"
            "Per-stage objective mapping for the judge (G8-9): GenX stage objective = AIC x new MW + FOM x all MW + variable cost "
            "(annual $); ours = window objective / omega_j + sum over earlier vintages of GenX FOM x fixed MW (our fixed columns "
            "cost 0, gate-8.md F8-0-1).\nTest system, internal use only; GenX files used as data only (DECISIONS 1).\n")

    def readme(self, version: str) -> str:
        s = self.stage_summary
        lines = [f"| {r.stage} | {r.year} | {r.zone} | {r.annual_mwh / 1e6:.3f} | {r.peak_mw:,.0f} | {r.energy_ratio_to_base:.6f} | "
                 f"{r.min_hourly_ratio:.4f}-{r.max_hourly_ratio:.4f} | {r.scalar_multiple_of_base} |" for r in s.itertuples()]
        load_txt = ("`load_hourly_by_year.csv.gz` carries the stage hours on the source periods (key `zone, year, period_id, t`; F-0.9 "
                    "section 7.0.12 item 4) and replaces `load_by_year.csv`. **Needs formulation F-0.9: the case loads only after "
                    "G8-6.**") if self.need_hourly else \
                   "Every stage demand is one factor per zone times the base load: `load_by_year.csv` carries it; the case is F-0.8."
        growth_txt = ("**ASSUMED GROWTH VARIANT (internal test data; not GenX data, not a forecast).** Every GenX number is kept; two "
                      f"assumed stage paths are added to both models: stage demand = {GROWTH_LOAD} x the stage-1 demand (uniform; "
                      f"`load_by_year.csv`) and Inv_Cost multipliers by stage {GROWTH_INV} (`stage_cost_multipliers.csv`; FOM unchanged). "
                      "The stage table below is the example's own demand, shown for the record and NOT used here. Reported next to the "
                      "plain case `cases/genx_3zone_ms`; whether it is judged is an owner decision.\n\n") if self.growth else ""
        return (f"# cases/{self.out.name} -- GenX multi-stage three-zone example, converted (G8-7)\n\n" + growth_txt +
                "Written by `python scripts/convert_genx_multistage.py GENX_CLONE` (deterministic; run in `genx-multistage.yml`, part "
                "`convert`); do not edit by hand.\nPurpose: the GenX multi-stage cross-check of Gate 8 (`docs/gates/gate-8.md` section 6). "
                "Conventions: `reports/genx-data/multistage/conventions.md`.\n\n"
                f"## Source\nGenX.jl `{PIN_TAG}`, commit `{PIN_COMMIT}`, `{EX}` (GPL-2.0; inputs used as data only, DECISIONS 1). Files and "
                "sha256: `source_files.csv`. Built on `cases/genx_3zone` (zones, links, periods, base load, availability, gas prices "
                "referenced and hash-pinned) after the value checks in `conversion_checks.txt`.\n\n"
                f"## Stages\n{self.n} stages, lengths {self.lens} years, system discount rate {self.rho} -> `my.years` {self.years} (calendar "
                f"labels assumed), `my.tail_years` {self.lens[-1]}, `my.discount_rate` {self.rho}, `my.eoh` truncate, shared periods "
                "(16 x 72 h).\nResource costs and parameters are identical in every stage; the stages differ only in the CO2 cap "
                "(dropped: no policies) and in demand:\n\n"
                "| stage | year | zone | TWh | peak MW | energy / base | hourly ratio range | scalar multiple |\n|---|---|---|---|---|---|---|---|\n"
                + "\n".join(lines) + f"\n\n{load_txt}\nFormulation version `{version}`.\n\n"
                "## Cost by vintage (FLAGGED override)\n`candidate_by_vintage.csv` `cfix_override_*` = ( DF_v x OCC_v + FOM x Omega_v ) / "
                "PVA_v: GenX's DDP present-value cost of a stage build (overnight cost truncated at the horizon, discounted at the "
                "technology WACC, + FOM on every stage alive) expressed as our annual override. Factors per row: "
                "`vintage_cost_audit.csv`. `life_yr` = GenX Capital_Recovery_Period (20); `tech_life_yr` = horizon (30): no retirement, "
                "because GenX's lifetime retirement exists only for `Can_Retire = 1` and the matched setting is 0.\n"
                f"The myopic twin `cases/{self.out_myopic.name}` uses GenX's annual costs as-is.\n\n"
                "## Matched options\n`genx_matched_options.csv` (Gate 6 rows + multi-stage rows). Everything dropped or approximated in "
                "`cases/genx_3zone/README.md` applies here too.\n\nTest system, internal use only.\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("clone", type=Path)
    ap.add_argument("--retrieved", default="2026-12-24")
    ap.add_argument("--allow-other-commit", action="store_true")
    ap.add_argument("--variant", choices=("example", "growth"), default="example")
    a = ap.parse_args(argv)
    conv = MsConv(a.clone, a.retrieved, a.allow_other_commit, a.variant)
    conv.write()
    print(f"wrote {conv.out} and {conv.out_myopic}: years {conv.years}, rho {conv.rho}, hourly-by-year needed: {conv.need_hourly}")
    print("\n".join(conv.checks))
    print(conv.stage_summary.to_string(index=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
