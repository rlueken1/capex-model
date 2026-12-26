"""Case loading and validation (docs/data-schema.md sections 1-3, 6) into dense arrays."""
from __future__ import annotations

import calendar
import hashlib
import time
import warnings
from dataclasses import dataclass, field, fields
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import ACCEPTED_FORMULATIONS, DCPF_FORMULATIONS, F04_FORMULATIONS, F06_FORMULATIONS, SCHEMA_VERSION, econ, multiyear, network, pool, prm, reserves
from . import ts as tsmod
from .config import NetworkTolerances, Tolerances
from .errors import DataError

T = 72
AVAIL_ZERO_BELOW = 1e-3
XMAX_SENTINEL = 1e6
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
METHODS = {"observed", "derived", "estimated", "assumed"}
CONFIDENCE = {"high", "medium", "low"}
RESOURCE_COSTS = ["vom_usd_mwh", "mc_override_usd_mwh", "fom_usd_mw_yr", "fom_usd_mwh_yr", "capex_usd_mw",
                  "capex_usd_mwh", "cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr"]
# table -> (required columns, optional columns, key columns)
SCHEMA: dict[str, tuple[list[str], list[str], list[str]]] = {
    "periods": (["period_id", "weight_blocks", "rep_kind", "days_represented"],
                ["source_start_date", "forced_reason", "cluster_size_blocks"], ["period_id"]),
    "load": (["zone", "period_id", "t", "demand_mw"], [], ["zone", "period_id", "t"]),
    "load_meta": (["zone", "net_of_btm", "year"] + PROV, ["est_level"], ["zone"]),
    "zones": (["zone_id", "name", "rto"], ["state_shares_ref", "reserve_area"] + PROV + ["est_level"], ["zone_id"]),
    "links": (["link_id", "zone_from", "zone_to", "ntc_fwd_mw", "ntc_rev_mw"] + PROV,
              ["reactance_pu", "base_mva", "link_type", "dollar_year", "est_level"], ["link_id"]),
    "existing_by_year": (["resource_id", "year", "k0_mw"] + PROV, ["e0_mwh", "est_level"], ["resource_id", "year"]),
    "load_by_year": (["zone", "year", "load_factor"] + PROV, ["est_level"], ["zone", "year"]),
    "load_hourly_by_year": (["zone", "year", "period_id", "t", "demand_mw"] + PROV, ["est_level"],
                            ["zone", "year", "period_id", "t"]),
    "fuel_by_year": (["fuel_hub", "year", "price_factor"] + PROV, ["est_level"], ["fuel_hub", "year"]),
    "candidate_by_vintage": (["resource_id", "build_year"] + PROV,
                             ["capex_usd_mw", "capex_usd_mwh", "fom_usd_mw_yr", "fom_usd_mwh_yr", "cfix_override_usd_mw_yr",
                              "cfix_e_override_usd_mwh_yr", "xmax_mw", "xmax_mwh", "dollar_year", "est_level"],
                             ["resource_id", "build_year"]),
    "resources": (["resource_id", "zone", "type", "tech", "status"] + PROV,
                  ["fuel", "k0_mw", "e0_mwh", "xmax_mw", "xmax_mwh", "heat_rate_mmbtu_mwh", "life_yr",
                   "finance_class", "construction_profile_id", "eta_c_frac", "eta_d_frac", "selfdis_frac_h",
                   "dur_min_h", "dur_max_h", "long_duration", "tech_life_yr", "elcc_class", "dollar_year", "est_level"]
                  + RESOURCE_COSTS,
                  ["resource_id"]),
    "elcc": (["class", "year", "elcc_frac"] + PROV, ["est_level"], ["class", "year"]),
    "ra_requirement": (["year", "peak_mw", "irm_frac"] + PROV, ["pool_ucap_frac", "area", "est_level"], ["year"]),
    "finance": (["finance_class", "mode"] + PROV,
                ["wacc_real_frac", "wacc_nominal_frac", "inflation_frac", "pff", "debt_frac", "debt_rate_nominal",
                 "equity_rate_nominal", "tax_rate", "macrs_class_yr", "est_level"], ["finance_class"]),
    "construction_profiles": (["profile_id", "k", "share_phi"], [], ["profile_id", "k"]),
    "availability": (["resource_id", "period_id", "t", "availability_frac"], [], ["resource_id", "period_id", "t"]),
    "availability_meta": (["resource_id"] + PROV, ["profile_year", "weather_year", "est_level"], ["resource_id"]),
    "fuel_prices": (["fuel_hub", "period_id", "t", "price_usd_mmbtu"], [], ["fuel_hub", "period_id", "t"]),
    "fuel_prices_meta": (["fuel_hub", "dollar_year", "price_basis", "license_class"] + PROV, ["est_level"],
                         ["fuel_hub"]),
    "fuel_map": (["fuel", "fuel_hub"], ["zone"], ["fuel"]),
    "deflator": (["year", "gdp_deflator_index", "is_projection"] + PROV, ["est_level"], ["year"]),
    "sources": (["source_id", "description"], [], ["source_id"]),
    "reserve_products": (["product_id", "direction", "response_time_min", "sustain_h", "nests_into"] + PROV,
                         ["area_scope", "in_set_s1", "in_set_s3", "est_level"], ["product_id"]),
    "reserve_areas": (["reserve_area", "zone"] + PROV, ["est_level"], ["reserve_area", "zone"]),
    "reserve_requirements": (["product_id", "reserve_area", "period_id", "t", "load_frac", "requirement_mw"], [],
                             ["product_id", "reserve_area", "period_id", "t"]),
    "reserve_requirements_meta": (["product_id", "reserve_area", "load_frac"] + PROV, ["est_level"],
                                  ["product_id", "reserve_area"]),
    "reserve_eligibility": (["resource_id", "product_id", "eligible"] + PROV,
                            ["zone", "tech", "status", "k0_mw", "eligible_source_list", "response_time_min", "ramp_frac_min",
                             "capability_frac", "capability_mw", "capability_10min_mw", "min_load_frac", "est_level"],
                            ["resource_id", "product_id"]),
    "ordc_curve": (["curve_id", "product_id", "reserve_area", "step_s", "width_req_frac", "penalty_usd_mwh", "unbounded",
                    "dollar_year"] + PROV, ["est_level"], ["curve_id", "product_id", "reserve_area", "step_s"]),
}
MY_TABLES = ("existing_by_year", "load_by_year", "fuel_by_year", "candidate_by_vintage")    # read under my.mode = multi only
HOURLY_BY_YEAR = multiyear.HOURLY_BY_YEAR               # optional F-0.9 table that replaces `load_by_year` (data-schema 3.8)
REQUIRED_TABLES = ["periods", "load", "load_meta", "zones", "resources", "finance", "deflator", "sources"]
NULLABLE = {"links": ["ntc_fwd_mw", "ntc_rev_mw"], "reserve_products": ["nests_into"]}      # blank rating = unlimited (data-schema 3.2)
TX_MODELS = ("transport", "dcpf")
DCPF_FORMS = ("angle", "ptdf")
F06_SOLVER_OPTIONS = ("solver", "simplex_strategy", "presolve", "run_crossover", "parallel", "threads",
                      "ipm_optimality_tolerance", "primal_feasibility_tolerance", "dual_feasibility_tolerance")
SWITCH_KEYS = ("tx.model", "tx.dcpf_form", "tx.ref_bus", "tx.dc_links", "scaling", "audit.build_range") + tsmod.SWITCH_KEYS + multiyear.SWITCH_KEYS + ("ra.prm",) + reserves.SWITCH_KEYS + pool.SWITCH_KEYS    # implemented switches (7.4a.1, 7.1.11)
DC_LINK_MODES = ("controllable", "exclude")
LINK_TYPES = ("ac", "dc")
AUDIT_PROFILES = ("exact", "standard")
MW_TOLERANCE_KEYS = ("bal_residual_mw", "kvl_residual_mw")    # not fields of the tolerance set under `standard`
PROVENANCE_TABLES = ["load_meta", "links", "resources", "finance", "availability_meta", "fuel_prices_meta", "deflator"]
CELLS_FILE = "provenance_cells.csv"
CELL_KEYS = ["table", "row_key", "column"]
CELL_FIELDS = PROV + ["est_level"]
NOT_CELLS = ("link_type",)      # format flag, not an input value: the book must not depend on its presence (7.4a.12)


@dataclass(frozen=True)
class Gen:
    """Thermal and VRE resources (index g)."""
    ids: tuple[str, ...]
    zone: np.ndarray
    kind: np.ndarray       # "TH" | "VRE"
    tech: np.ndarray
    fuel: np.ndarray
    status: np.ndarray
    k0: np.ndarray         # MW
    xmax: np.ndarray       # MW (may be inf)
    cfix: np.ndarray       # $/MW-yr of new capacity (0 for existing)
    fom0: np.ndarray       # $/yr: FOM_r K0_r (part of Z0)
    mc: np.ndarray         # (G,P,T) $/MWh
    avail: np.ndarray      # (G,P,T)


@dataclass(frozen=True)
class Storage:
    """Storage resources (index s)."""
    ids: tuple[str, ...]
    zone: np.ndarray
    tech: np.ndarray
    status: np.ndarray
    p0: np.ndarray
    e0: np.ndarray
    xp_max: np.ndarray
    xe_max: np.ndarray
    eta_c: np.ndarray
    eta_d: np.ndarray
    sigma: np.ndarray
    dur_lo: np.ndarray     # NaN = no bound
    dur_hi: np.ndarray
    vom: np.ndarray
    cp: np.ndarray
    ce: np.ndarray
    fom0: np.ndarray       # $/yr: FOM^P P0 + FOM^E E0
    long_duration: np.ndarray    # bool: `resources.long_duration` (linked under storage.inter_period = flagged, formulation 7.2)


@dataclass(frozen=True)
class Links:
    ids: tuple[str, ...]
    origin: np.ndarray
    end: np.ndarray
    f_plus: np.ndarray     # MW (inf = unlimited)
    f_minus: np.ndarray
    x_pu: np.ndarray       # series reactance (NaN if blank); used only under tx.model = dcpf
    base_mva: np.ndarray
    is_dc: np.ndarray      # (L,) bool: controllable DC link under dcpf (formulation 7.4a.12); all False under transport


@dataclass(frozen=True)
class Case:
    case_id: str
    formulation_version: str
    base_dollar_year: int
    model_year: int
    zones: tuple[str, ...]
    periods: tuple[str, ...]
    w: np.ndarray                  # (P,) blocks
    demand: np.ndarray             # (Z,P,T) MW
    voll: float
    gen: Gen
    storage: Storage
    links: Links
    tolerances: Tolerances
    switches: dict
    solver_config: dict
    seed: int
    config: dict                   # parsed manifest (fingerprint input)
    tables: dict[str, pd.DataFrame]          # tables exactly as read (fingerprint input)
    annualization: pd.DataFrame
    conversions: pd.DataFrame      # dollar-year conversions applied
    n_avail_zeroed: int
    audit_profile: str | None = None         # top-level `audit_profile`; None = key absent = exact (formulation 3)
    excluded_links: tuple[str, ...] = ()     # dc rows dropped by tx.dc_links = exclude
    resolved_provenance: pd.DataFrame = field(default_factory=pd.DataFrame)    # one row per value cell (data-schema 0)
    ts: tsmod.TsRecord | None = None            # F-0.5 cases: the aggregation record (formulation 7.1); None below F-0.5
    prm: prm.Prm | None = None                  # ra.prm = on: the row of the model year (formulation 7.9)
    reserves: reserves.Reserves | None = None   # reserves.enabled = on (formulation 7.3)
    ts_seconds: float = 0.0                     # wall time of the aggregation inside the load (performance record, non-canonical)
    block_map: pd.DataFrame | None = None    # F-0.5 cases: block_map.csv (data-schema 2.2)
    phi: dict[str, np.ndarray] = field(default_factory=dict)    # phi_{f,p,t} by hub, base-year $/MMBtu (data copy audit)

    my: object | None = None                 # multiyear.data.MultiYear under my.mode = multi (formulation 7.0)
    pool: pool.Pooling | None = None         # pools of identical resources (formulation 7.3.16 A); None when there is none

    @property
    def unpooled(self) -> "Case":
        """The case as loaded, one resource per `resources.csv` row (formulation 7.3.16 A.8)."""
        return self if self.pool is None else self.pool.source

    @property
    def lp_tables(self) -> dict[str, pd.DataFrame]:
        """`tables` keyed by the resources of the LP: the resource tables of the pools where there are any."""
        return self.tables if self.pool is None else {**self.tables, **self.pool.tables}

    @property
    def dcpf(self) -> bool:
        """True when the network is modelled as DC power flow (switch `tx.model`, formulation 7.4a.1)."""
        return self.switches.get("tx.model", "transport") == "dcpf"

    @property
    def dcpf_form(self) -> str:
        return self.switches.get("tx.dcpf_form", "angle")


def days_in_year(year: int) -> int:
    return 366 if calendar.isleap(year) else 365


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_manifest(case_dir: Path) -> dict:
    manifest = yaml.safe_load((case_dir / "case.yaml").read_text())
    required = ["case_id", "schema_version", "formulation_version", "base_dollar_year", "model_year", "dt_h",
                "tables", "voll_usd_mwh", "voll_dollar_year"]
    missing = [k for k in required if k not in manifest]
    if missing:
        raise DataError(f"case.yaml missing keys {missing}")
    if manifest["schema_version"] != SCHEMA_VERSION:
        raise DataError(f"schema_version {manifest['schema_version']} != {SCHEMA_VERSION}")
    if manifest["formulation_version"] not in ACCEPTED_FORMULATIONS:
        raise DataError(f"formulation_version {manifest['formulation_version']} not in {ACCEPTED_FORMULATIONS}")
    if float(manifest["dt_h"]) != 1.0:
        raise DataError("dt_h must be 1.0 (formulation 1.1)")
    check_network_switches(manifest)
    check_audit_profile(manifest)
    check_solver_options(manifest)
    tsmod.read_config(manifest)
    multiyear.read_config(manifest)
    prm.enabled(manifest)
    reserves.enabled(manifest)
    pool.enabled(manifest)
    return manifest


def check_solver_options(manifest: dict) -> None:
    """`solver.options` of an F-0.6 case may set only the keys of formulation 4 "Solver options"; earlier versions pass through."""
    if manifest["formulation_version"] not in F06_FORMULATIONS:
        return
    unknown = sorted(set((manifest.get("solver") or {}).get("options") or {}) - set(F06_SOLVER_OPTIONS))
    if unknown:
        raise DataError(f"solver option {unknown[0]!r} is not allowed (F-0.6 keys: {F06_SOLVER_OPTIONS})")


def check_audit_profile(manifest: dict) -> None:
    """Top-level `audit_profile` (formulation 3): exact | standard, F-0.4 and later."""
    if "audit_profile" not in manifest:
        return
    if manifest["audit_profile"] not in AUDIT_PROFILES:
        raise DataError(f"audit_profile must be one of {AUDIT_PROFILES}, got {manifest['audit_profile']!r}")
    if manifest["formulation_version"] not in F04_FORMULATIONS:
        raise DataError(f"audit_profile requires formulation_version in {F04_FORMULATIONS}")


def check_network_switches(manifest: dict) -> None:
    """Switch values of data-schema rule 11 that need no tables; dcpf needs formulation F-0.3."""
    switches = manifest.get("switches") or {}
    unknown = [k for k in switches if k not in SWITCH_KEYS]
    if unknown:
        raise DataError(f"switch {unknown[0]!r} is not implemented (implemented: {SWITCH_KEYS})")
    if "tx.ref_bus" in switches:
        ref = switches["tx.ref_bus"]
        if not isinstance(ref, str) and not (isinstance(ref, list) and all(isinstance(z, str) for z in ref)):
            raise DataError(f"switch tx.ref_bus must be a zone id or a list of zone ids, got {ref!r}")
        if not ref:
            raise DataError("switch tx.ref_bus names no zone; omit the key for the default")
    if not isinstance(switches.get("scaling", True), bool):
        raise DataError(f"switch scaling must be true or false, got {switches['scaling']!r}")
    check_build_range_switch(switches, manifest["formulation_version"])
    model, form = switches.get("tx.model", "transport"), switches.get("tx.dcpf_form", "angle")
    if model not in TX_MODELS:
        raise DataError(f"switch tx.model must be one of {TX_MODELS}, got {model!r}")
    if form not in DCPF_FORMS:
        raise DataError(f"switch tx.dcpf_form must be one of {DCPF_FORMS}, got {form!r}")
    if model == "dcpf" and manifest["formulation_version"] not in DCPF_FORMULATIONS:
        raise DataError(f"tx.model = dcpf requires formulation_version in {DCPF_FORMULATIONS}")
    if "tx.dc_links" in switches:
        if switches["tx.dc_links"] not in DC_LINK_MODES:
            raise DataError(f"switch tx.dc_links must be one of {DC_LINK_MODES}, got {switches['tx.dc_links']!r}")
        if model != "dcpf":
            raise DataError("switch tx.dc_links is a sub-switch of tx.model = dcpf")
        if manifest["formulation_version"] not in F04_FORMULATIONS:
            raise DataError(f"switch tx.dc_links requires formulation_version in {F04_FORMULATIONS}")


def build_range_mode(value) -> bool | tuple[str, ...]:
    """`audit.build_range` (formulation 3.1): False = off, True = on, else the tuple of listed techs. YAML 1.1 reads an
    unquoted `on`/`off` as a boolean, so booleans are accepted as the same words."""
    if value is None or value is False or value == "off":
        return False
    if value is True or value == "on":
        return True
    if isinstance(value, (list, tuple)) and value and all(isinstance(t, str) and t for t in value):
        return tuple(value)
    raise DataError(f"switch audit.build_range must be off, on or a non-empty list of tech names, got {value!r}")


def check_build_range_switch(switches: dict, formulation_version: str) -> None:
    if "audit.build_range" in switches and build_range_mode(switches["audit.build_range"]) \
            and formulation_version not in F06_FORMULATIONS:
        raise DataError(f"switch audit.build_range requires formulation_version in {F06_FORMULATIONS}")


def check_build_range_techs(case: "Case") -> None:
    """A tech named by `audit.build_range` must have a candidate column (formulation 3.1 item 5): a DataError at load."""
    mode = build_range_mode(case.switches.get("audit.build_range"))
    if mode is False or mode is True:
        return
    known = set(case.gen.tech[case.gen.status == "candidate"]) | set(case.storage.tech[case.storage.status == "candidate"])
    unknown = sorted(set(mode) - known)
    if unknown:
        raise DataError(f"switch audit.build_range names tech(s) without a candidate column: {unknown}")


def read_tolerances(manifest: dict, dcpf: bool) -> Tolerances:
    """The run's tolerance set; a key that is not one of its fields is a DataError (7.4a.1, amendment 2).
    Under audit_profile `standard` the two MW keys are not fields of the set (formulation 3, one source per threshold)."""
    kind = NetworkTolerances if dcpf else Tolerances
    given = manifest.get("tolerances") or {}
    known = {f.name for f in fields(kind)}
    if manifest.get("audit_profile") == "standard":
        known -= set(MW_TOLERANCE_KEYS)
    unknown = [k for k in given if k not in known]
    if unknown:
        raise DataError(f"tolerance {unknown[0]!r} is not a key of {kind.__name__}")
    return kind(**given)


def read_tables(case_dir: Path, manifest: dict) -> dict[str, pd.DataFrame]:
    """Read every listed table, verifying sha256 when the manifest gives one."""
    tables: dict[str, pd.DataFrame] = {}
    multi = multiyear.read_config(manifest) is not None
    multiyear.check_load_tables(manifest, multi)
    for name, entry in manifest["tables"].items():
        if name not in SCHEMA:
            raise DataError(f"unknown table '{name}'")
        if name in MY_TABLES and not multi:
            continue
        if name in prm.TABLES and not prm.enabled(manifest):
            continue
        if name in reserves.TABLES and not reserves.enabled(manifest):
            continue
        path = case_dir / entry["file"]
        if "sha256" in entry and _sha256(path) != entry["sha256"]:
            raise DataError(f"sha256 mismatch for {entry['file']}")
        tables[name] = pd.read_csv(path)
    missing = [n for n in REQUIRED_TABLES if n not in tables]
    if missing:
        raise DataError(f"missing tables {missing}")
    return tables


def check_schema(tables: dict[str, pd.DataFrame]) -> None:
    """Required columns present, no unknown columns (except x_ prefix), keys unique, no nulls in required."""
    for name, df in tables.items():
        required, optional, keys = SCHEMA[name]
        absent = [c for c in required if c not in df.columns]
        unknown = [c for c in df.columns if c not in required + optional and not c.startswith("x_")]
        if absent or unknown:
            raise DataError(f"{name}: missing columns {absent}, unknown columns {unknown}")
        if df[[c for c in required if c not in NULLABLE.get(name, [])]].isna().any().any():
            raise DataError(f"{name}: null in required columns")
        if df.duplicated(keys).any():
            raise DataError(f"{name}: duplicate keys {keys}")


def invalid_provenance(df: pd.DataFrame, sources: set[str]) -> pd.Series:
    """Rows of `df` (P columns, optional est_level) that break the provenance rules of data-schema section 6.7."""
    bad = ~df["method"].isin(METHODS) | ~df["confidence"].isin(CONFIDENCE)
    bad |= (df["method"] == "assumed") & (df["confidence"] == "high")
    bad |= ~df["source_id"].isin(sources)
    level = df["est_level"] if "est_level" in df.columns else pd.Series(np.nan, index=df.index)
    return bad | (df["method"].isin(["estimated", "derived"]) & (~level.isin([1, 2, 3, 4]) | df["basis"].isna()))


def check_load_meta(tables: dict[str, pd.DataFrame]) -> None:
    """`net_of_btm` is boolean, and a zone with `net_of_btm = true` has no `solar_rtpv` resource (BTM solar would be
    counted twice; formulation 1.4, DECISIONS 63(14), 68). Applies to every formulation version."""
    meta = tables["load_meta"]
    flag = meta["net_of_btm"]
    if not all(isinstance(v, (bool, np.bool_)) for v in flag):
        raise DataError(f"load_meta: net_of_btm must be true or false, got {sorted(set(map(str, flag)))}")
    res = tables["resources"]
    clash = res[(res["tech"] == "solar_rtpv") & res["zone"].isin(meta.loc[flag.astype(bool), "zone"])]
    if len(clash):
        raise DataError(f"load_meta: net_of_btm = true with solar_rtpv resources {list(clash['resource_id'])} in the same zone "
                        "(behind-the-meter solar would be counted twice)")


def check_provenance(tables: dict[str, pd.DataFrame]) -> None:
    """Provenance fields P on every row of value-bearing tables (data-schema section 6.7)."""
    sources = set(tables["sources"]["source_id"])
    today = date.today()
    for name in PROVENANCE_TABLES + list(MY_TABLES + (HOURLY_BY_YEAR,) + prm.TABLES + reserves.TABLES):
        if name not in tables or name == "reserve_requirements":     # provenance per series, in its _meta table
            continue
        df = tables[name]
        bad = invalid_provenance(df, sources)
        if bad.any() or pd.to_datetime(df["retrieved"]).dt.date.gt(today).any():
            raise DataError(f"{name}: invalid provenance on rows {list(df.index[bad])}")


def _row_defaults(name: str, df: pd.DataFrame) -> pd.DataFrame:
    """One row per non-null value cell of a provenance table, carrying the row's default P fields."""
    key = SCHEMA[name][2][0]
    df = df if "est_level" in df.columns else df.assign(est_level=np.nan)
    fields_ = CELL_FIELDS
    value_cols = [c for c in df.columns if c != key and c not in CELL_FIELDS + list(NOT_CELLS)
                  and not c.startswith("x_")]
    long = df.melt(id_vars=[key] + fields_, value_vars=value_cols, var_name="column",
                   value_name="value").dropna(subset=["value"]).rename(columns={key: "row_key"})
    weight = (df.set_index(key)["k0_mw"].reindex(long["row_key"]).to_numpy() if name == "resources" and "k0_mw" in df
              else np.nan)
    return long.drop(columns="value").assign(table=name, weight_mw=weight, override=False)


def _expand_cells(cells: pd.DataFrame, tables: dict[str, pd.DataFrame], excluded: tuple[str, ...]) -> pd.DataFrame:
    """Validate the `provenance_cells.csv` rows and expand `*` row keys and comma-separated column lists."""
    absent = [c for c in CELL_KEYS + PROV if c not in cells.columns]
    if absent:
        raise DataError(f"{CELLS_FILE}: missing columns {absent}")
    cells = cells if "est_level" in cells.columns else cells.assign(est_level=np.nan)
    if cells[CELL_KEYS + PROV].isna().any().any() or not cells["table"].isin(PROVENANCE_TABLES).all():
        raise DataError(f"{CELLS_FILE}: null in {CELL_KEYS + PROV} or table not in {PROVENANCE_TABLES}")
    bad = invalid_provenance(cells, set(tables["sources"]["source_id"]))
    if bad.any():
        raise DataError(f"{CELLS_FILE}: invalid provenance on rows {list(cells.index[bad])}")
    rows = []
    for rec in cells.assign(column=cells["column"].str.split(",")).explode("column").to_dict("records"):
        df, column = tables[rec["table"]], rec["column"].strip()
        keys = list(df[SCHEMA[rec["table"]][2][0]])
        if rec["row_key"] != "*" and rec["row_key"] not in keys:
            if rec["row_key"] in excluded:
                continue
            raise DataError(f"{CELLS_FILE}: unknown row_key {rec['table']}.{rec['row_key']}")
        if column not in df.columns:
            raise DataError(f"{CELLS_FILE}: unknown column {rec['table']}.{column}")
        rows += [{**rec, "row_key": k, "column": column} for k in (keys if rec["row_key"] == "*" else [rec["row_key"]])]
    out = pd.DataFrame(rows, columns=cells.columns)
    if out.duplicated(CELL_KEYS).any():
        raise DataError(f"{CELLS_FILE}: a cell is overridden more than once")
    return out


def resolve_provenance(tables: dict[str, pd.DataFrame], case_dir: Path, excluded: tuple[str, ...] = ()) -> pd.DataFrame:
    """`resolved_provenance`: one row per value cell (table, row_key, column) with its P fields, the row default unless
    the optional per-case `provenance_cells.csv` overrides that cell (data-schema section 0). Overrides on rows dropped
    by `tx.dc_links: exclude` are dropped with them; an override of a blank cell has no effect."""
    base = pd.concat([_row_defaults(n, tables[n]) for n in PROVENANCE_TABLES if n in tables],
                     ignore_index=True).set_index(CELL_KEYS)
    path = case_dir / CELLS_FILE
    if path.exists():
        over = _expand_cells(pd.read_csv(path), tables, excluded).assign(override=True).set_index(CELL_KEYS)
        hit = over.index.intersection(base.index)
        base.loc[hit, CELL_FIELDS + ["override"]] = over.loc[hit, CELL_FIELDS + ["override"]]
    return base.reset_index()[CELL_KEYS + CELL_FIELDS + ["weight_mw", "override"]]


def read_deflator(tables: dict[str, pd.DataFrame], base_year: int) -> econ.Deflator:
    df = tables["deflator"]
    return econ.Deflator(index=dict(zip(df["year"], df["gdp_deflator_index"])),
                         is_projection=dict(zip(df["year"], df["is_projection"])), base_year=base_year)


def check_periods(tables: dict[str, pd.DataFrame], model_year: int) -> np.ndarray:
    """Weight identity, floor and days cross-check (formulation 1.2). Returns w (P,)."""
    df = tables["periods"]
    w = df["weight_blocks"].to_numpy(float)
    total = days_in_year(model_year) / 3.0
    window = bool((df["rep_kind"] == "full_block").all() and (w == 1.0).all())    # real blocks, each its own (formulation 1.2)
    if (w.sum() > total + 1e-9) if window else (abs(w.sum() - total) > 1e-9):
        raise DataError(f"sum of weights {w.sum()!r} != D_y/3 = {total!r}")
    if (w < 1.0).any():
        raise DataError("weight floor violated: w_p >= 1 required")
    if (np.abs(df["days_represented"].to_numpy(float) - 3 * w) > 1e-9).any():
        raise DataError("days_represented != 3 w_p")
    return w


def _full_grid(df: pd.DataFrame, key: str, periods: list[str], name: str) -> None:
    """Every (key, period, t=1..72) present exactly once."""
    expected = len(df[key].unique()) * len(periods) * T
    ok = len(df) == expected and set(df["period_id"]) <= set(periods) and df["t"].between(1, T).all()
    if not ok:
        raise DataError(f"{name}: must cover every {key} x period x t=1..{T} exactly once")


def _grid(df: pd.DataFrame, key: str, ids: list[str], periods: list[str], value: str) -> np.ndarray:
    """Pivot a long (key, period_id, t) table into a dense (len(ids), P, T) array."""
    out = np.full((len(ids), len(periods), T), np.nan)
    ix = {k: i for i, k in enumerate(ids)}
    pix = {p: i for i, p in enumerate(periods)}
    out[df[key].map(ix).to_numpy(), df["period_id"].map(pix).to_numpy(), df["t"].to_numpy(int) - 1] = df[value]
    return out


def _factors(df: pd.DataFrame, deflator: econ.Deflator, cost_cols: list[str], name: str) -> np.ndarray:
    """Per-row deflator factor; rows with any cost value need a dollar_year (data-schema 6.6)."""
    has_cost = df[[c for c in cost_cols if c in df.columns]].notna().any(axis=1)
    if "dollar_year" not in df.columns:
        if has_cost.any():
            raise DataError(f"{name}: cost values without dollar_year")
        return np.ones(len(df))
    if (has_cost & df["dollar_year"].isna()).any():
        raise DataError(f"{name}: cost without dollar_year on rows {list(df.index[has_cost & df['dollar_year'].isna()])}")
    years = df["dollar_year"].fillna(deflator.base_year).astype(int)
    return np.asarray(econ.deflator_factor(years.to_numpy(), deflator))


def _num(df: pd.DataFrame, col: str, default: float = np.nan) -> np.ndarray:
    return df[col].to_numpy(float) if col in df.columns else np.full(len(df), default)


def _num0(df: pd.DataFrame, col: str) -> np.ndarray:
    """Numeric column with nulls as 0 (infinity preserved)."""
    return np.nan_to_num(_num(df, col), nan=0.0, posinf=np.inf, neginf=-np.inf)


def check_resources(res: pd.DataFrame, zones: set[str], finance: set[str], fuel_map: set[str], multi: bool = False) -> None:
    """Gate-1 data rule and referential integrity for resources (data-schema 6.4-6.5)."""
    if not res["zone"].isin(zones).all() or not res["type"].isin(["TH", "VRE", "ST"]).all() \
            or not res["status"].isin(["existing", "candidate"]).all():
        raise DataError("resources: unknown zone, type or status")
    xmax = np.nan_to_num(np.concatenate([_num(res, "xmax_mw", 0), _num(res, "xmax_mwh", 0)]), posinf=0)
    if (xmax >= XMAX_SENTINEL).any():
        raise DataError("resources: finite xmax >= 1e6 looks like a big-M sentinel; use inf")
    for _, r in res.iterrows():
        _check_resource_row(r, finance, fuel_map, multi)


def _check_resource_row(r: pd.Series, finance: set[str], fuel_map: set[str], multi: bool) -> None:
    rid, kind, existing = r["resource_id"], r["type"], r["status"] == "existing"
    g = lambda c: r.get(c, np.nan)  # noqa: E731
    cap_mw, cap_mwh = np.nan_to_num(g("k0_mw")), np.nan_to_num(g("e0_mwh"))
    xmax_mw, xmax_mwh = np.nan_to_num(g("xmax_mw")), np.nan_to_num(g("xmax_mwh"))
    if existing and not (cap_mw > 0 and xmax_mw == 0 and xmax_mwh == 0):
        raise DataError(f"{rid}: existing needs k0>0 and xmax=0")
    bounded = multi or (xmax_mw > 0 and (kind != "ST" or xmax_mwh > 0))    # multi: bounds come by vintage
    if not existing and not (cap_mw == 0 and cap_mwh == 0 and bounded):
        raise DataError(f"{rid}: candidate needs k0=0 and xmax>0")
    if kind == "TH" and pd.isna(g("mc_override_usd_mwh")) and (
            pd.isna(g("heat_rate_mmbtu_mwh")) or g("heat_rate_mmbtu_mwh") <= 0 or g("fuel") not in fuel_map):
        raise DataError(f"{rid}: thermal needs mc_override or heat rate with a mapped fuel")
    if kind == "ST":
        etas = [g("eta_c_frac"), g("eta_d_frac")]
        if any(pd.isna(e) or not 0 < e <= 1 for e in etas) or (existing and cap_mwh <= 0):
            raise DataError(f"{rid}: storage needs eta in (0,1] and e0>0 when existing")
        if not pd.isna(g("selfdis_frac_h")) and not 0 <= g("selfdis_frac_h") < 1:
            raise DataError(f"{rid}: selfdis_frac_h outside [0,1)")
        if not pd.isna(g("dur_min_h")) and not pd.isna(g("dur_max_h")) and g("dur_min_h") > g("dur_max_h"):
            raise DataError(f"{rid}: dur_min_h > dur_max_h")
    if not existing and not multi:
        _check_candidate_cost(r, kind, finance)


def _check_candidate_cost(r: pd.Series, kind: str, finance: set[str]) -> None:
    g = lambda c: r.get(c, np.nan)  # noqa: E731
    parts = [("capex_usd_mw", "cfix_override_usd_mw_yr")] + ([("capex_usd_mwh", "cfix_e_override_usd_mwh_yr")]
                                                             if kind == "ST" else [])
    for capex, override in parts:
        if pd.isna(g(override)) and (pd.isna(g(capex)) or pd.isna(g("life_yr")) or g("finance_class") not in finance):
            raise DataError(f"{r['resource_id']}: candidate needs ({capex}, life_yr, finance_class) or {override}")


def finance_params(row: pd.Series) -> tuple[float, float]:
    """Real WACC r and PFF for a finance class (formulation 5.2)."""
    g = lambda c: row.get(c, np.nan)  # noqa: E731
    inflation = 0.0 if pd.isna(g("inflation_frac")) else g("inflation_frac")
    derive = [g(c) for c in ("debt_frac", "debt_rate_nominal", "equity_rate_nominal", "tax_rate")]
    if pd.notna(g("wacc_real_frac")):
        r = float(g("wacc_real_frac"))
    elif pd.notna(g("wacc_nominal_frac")):
        r = econ.fisher_real_rate(g("wacc_nominal_frac"), inflation)
    elif not any(pd.isna(d) for d in derive):
        r = econ.fisher_real_rate(econ.nominal_wacc(*derive), inflation)
    else:
        raise DataError(f"finance class {row['finance_class']}: no WACC")
    if row["mode"] == "simple_crf":
        return r, 1.0
    if row["mode"] != "atb_pff":
        raise DataError(f"finance class {row['finance_class']}: unknown mode {row['mode']}")
    if pd.notna(g("pff")):
        return r, float(g("pff"))
    if any(pd.isna(d) for d in derive) or pd.isna(g("macrs_class_yr")):
        raise DataError(f"finance class {row['finance_class']}: atb_pff needs pff or tax/debt/equity/macrs inputs")
    return r, econ.atb_pff(derive[3], int(g("macrs_class_yr")), econ.nominal_wacc(*derive))


def _annualize_part(label: str, comp: str, capex: float, override: float, fom: float, r_row: pd.Series,
                    life: float, profile: list[float] | None, dollar_year: float, factor: float) -> dict:
    """One annualization-table row; cfix = ANN + FOM, or the override (bypass, flagged)."""
    base = {"resource_id": label, "component": comp, "dollar_year_in": dollar_year, "deflator_factor": factor,
            "fom": fom * factor}
    if pd.notna(override):
        return {**base, "I": np.nan, "r": np.nan, "n": np.nan, "kappa": np.nan, "pff": np.nan, "crf": np.nan,
                "ann": np.nan, "cfix": override * factor, "basis": "cfix_override"}
    r, pff = finance_params(r_row)
    ann = econ.annualize(capex * factor, r, life, profile, pff)
    return {**base, "I": capex * factor, "r": r, "n": life, "kappa": ann.kappa, "pff": ann.pff, "crf": ann.crf,
            "ann": ann.ann, "cfix": ann.ann + fom * factor, "basis": "annualize"}


def build_annualization(res: pd.DataFrame, factors: np.ndarray, tables: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Annualization table for every candidate (section 5.2 print); existing units carry no capex."""
    fin = tables["finance"].set_index("finance_class")
    prof = tables.get("construction_profiles")
    rows = []
    for (_, r), f in zip(res.iterrows(), factors):
        if r["status"] != "candidate":
            continue
        g = lambda c: r.get(c, np.nan)  # noqa: E731
        profile = None
        if pd.notna(g("construction_profile_id")):
            profile = prof[prof["profile_id"] == r["construction_profile_id"]].sort_values("k")["share_phi"].tolist()
        fin_row = fin.loc[g("finance_class")].copy() if pd.notna(g("finance_class")) else None
        if fin_row is not None:
            fin_row["finance_class"] = g("finance_class")
        common = dict(r_row=fin_row, life=g("life_yr"), profile=profile, dollar_year=g("dollar_year"), factor=f)
        rows.append(_annualize_part(r["resource_id"], "P" if r["type"] == "ST" else "cap", g("capex_usd_mw"),
                                    g("cfix_override_usd_mw_yr"), np.nan_to_num(g("fom_usd_mw_yr")), **common))
        if r["type"] == "ST":
            rows.append(_annualize_part(r["resource_id"], "E", g("capex_usd_mwh"), g("cfix_e_override_usd_mwh_yr"),
                                        np.nan_to_num(g("fom_usd_mwh_yr")), **common))
    return pd.DataFrame(rows)


def _ann_cfix(ann: pd.DataFrame, ids: list[str], comp: str) -> np.ndarray:
    sel = ann[ann["component"] == comp].set_index("resource_id")["cfix"] if len(ann) else pd.Series(dtype=float)
    return np.array([sel.get(i, 0.0) for i in ids])


def fuel_price_grid(tables: dict[str, pd.DataFrame], periods: list[str], deflator: econ.Deflator
                    ) -> dict[str, np.ndarray]:
    """phi_{f,p,t} by hub in base-year $/MMBtu (formulation 1.4)."""
    if "fuel_prices" not in tables:
        return {}
    meta = tables["fuel_prices_meta"].set_index("fuel_hub")
    out = {}
    for hub, df in tables["fuel_prices"].groupby("fuel_hub"):
        _full_grid(df, "fuel_hub", periods, f"fuel_prices[{hub}]")
        out[hub] = _grid(df, "fuel_hub", [hub], periods, "price_usd_mmbtu")[0] * econ.deflator_factor(
            int(meta.loc[hub, "dollar_year"]), deflator)
    return out


def build_availability(res: pd.DataFrame, tables: dict[str, pd.DataFrame], periods: list[str]
                       ) -> tuple[np.ndarray, int]:
    """A_{r,p,t}: default 1, explicit rows override, required for VRE; < 1e-3 zeroed and counted."""
    ids = list(res["resource_id"])
    avail = np.ones((len(ids), len(periods), T))
    if "availability" in tables:
        df = tables["availability"]
        if not df["resource_id"].isin(ids).all() or not df["availability_frac"].between(0, 1).all():
            raise DataError("availability: unknown resource or value outside [0,1]")
        for rid, sub in df.groupby("resource_id"):
            _full_grid(sub, "resource_id", periods, f"availability[{rid}]")
            avail[ids.index(rid)] = _grid(sub, "resource_id", [rid], periods, "availability_frac")[0]
    given = set(tables["availability"]["resource_id"]) if "availability" in tables else set()
    missing = [i for i, t in zip(ids, res["type"]) if t == "VRE" and i not in given]
    if missing:
        raise DataError(f"availability required for every VRE: missing {missing}")
    tiny = (avail < AVAIL_ZERO_BELOW) & (avail > 0)
    avail[avail < AVAIL_ZERO_BELOW] = 0.0
    return avail, int(tiny.sum())


def build_gen(res: pd.DataFrame, factors: np.ndarray, ann: pd.DataFrame, tables: dict[str, pd.DataFrame],
              zone_ix: dict[str, int], periods: list[str], phi: dict[str, np.ndarray]) -> tuple[Gen, int]:
    mask = (res["type"] != "ST").to_numpy()
    sub, f = res[mask].reset_index(drop=True), factors[mask]
    avail, n_zeroed = build_availability(sub, tables, periods)
    fuel_map = dict(zip(tables["fuel_map"]["fuel"], tables["fuel_map"]["fuel_hub"])) if "fuel_map" in tables else {}
    vom = np.nan_to_num(_num(sub, "vom_usd_mwh")) * f
    hr = np.nan_to_num(_num(sub, "heat_rate_mmbtu_mwh"))
    override = _num(sub, "mc_override_usd_mwh") * f
    fuel = sub["fuel"].fillna("none").to_numpy() if "fuel" in sub.columns else np.full(len(sub), "none")
    mc = np.zeros((len(sub), len(periods), T))
    for i in range(len(sub)):
        if pd.notna(override[i]):
            mc[i] = override[i]
        else:
            fuel_cost = phi[fuel_map[fuel[i]]] * hr[i] if fuel[i] in fuel_map else 0.0
            mc[i] = fuel_cost + vom[i]
    ids = list(sub["resource_id"])
    k0 = np.nan_to_num(_num(sub, "k0_mw"))
    xmax = _num0(sub, "xmax_mw")
    fom0 = np.nan_to_num(_num(sub, "fom_usd_mw_yr")) * f * k0
    gen = Gen(ids=tuple(ids), zone=sub["zone"].map(zone_ix).to_numpy(np.int64), kind=sub["type"].to_numpy(),
              tech=sub["tech"].to_numpy(), fuel=fuel, status=sub["status"].to_numpy(), k0=k0, xmax=xmax,
              cfix=_ann_cfix(ann, ids, "cap"), fom0=fom0, mc=mc, avail=avail)
    return gen, n_zeroed


def build_storage(res: pd.DataFrame, factors: np.ndarray, ann: pd.DataFrame, zone_ix: dict[str, int]) -> Storage:
    mask = (res["type"] == "ST").to_numpy()
    sub, f = res[mask].reset_index(drop=True), factors[mask]
    ids = list(sub["resource_id"])
    p0, e0 = np.nan_to_num(_num(sub, "k0_mw")), np.nan_to_num(_num(sub, "e0_mwh"))
    fom_p, fom_e = (np.nan_to_num(_num(sub, c)) * f for c in ("fom_usd_mw_yr", "fom_usd_mwh_yr"))
    return Storage(
        ids=tuple(ids), zone=sub["zone"].map(zone_ix).to_numpy(np.int64), tech=sub["tech"].to_numpy(),
        status=sub["status"].to_numpy(), p0=p0, e0=e0, xp_max=_num0(sub, "xmax_mw"),
        xe_max=_num0(sub, "xmax_mwh"), eta_c=_num(sub, "eta_c_frac"), eta_d=_num(sub, "eta_d_frac"),
        sigma=np.nan_to_num(_num(sub, "selfdis_frac_h")), dur_lo=_num(sub, "dur_min_h"), dur_hi=_num(sub, "dur_max_h"),
        vom=np.nan_to_num(_num(sub, "vom_usd_mwh")) * f, cp=_ann_cfix(ann, ids, "P"), ce=_ann_cfix(ann, ids, "E"),
        fom0=fom_p * p0 + fom_e * e0, long_duration=_flag_column(sub, "long_duration"))


def _flag_column(df: pd.DataFrame, col: str) -> np.ndarray:
    """Optional boolean column (blank or absent = false); anything but true/false is a load error."""
    if col not in df.columns:
        return np.zeros(len(df), dtype=bool)
    text = df[col].astype(str).str.strip().str.lower().where(df[col].notna(), "false")
    if not text.isin(("true", "false")).all():
        raise DataError(f"resources: {col} must be true or false")
    return (text == "true").to_numpy()


def _float_column(df: pd.DataFrame, col: str) -> np.ndarray:
    """Optional numeric column as floats (NaN where blank or absent); non-numeric text is a load error."""
    if col not in df.columns:
        return np.full(len(df), np.nan)
    parsed = pd.to_numeric(df[col], errors="coerce")
    if (parsed.isna() & df[col].notna()).any():
        raise DataError(f"links: {col} must be numeric")
    return parsed.to_numpy(float)


def link_types(df: pd.DataFrame) -> np.ndarray:
    """`link_type` per row as "ac" | "dc"; blank or absent column = ac (data-schema 3.2)."""
    if "link_type" not in df.columns:
        return np.full(len(df), "ac", dtype=object)
    kinds = df["link_type"].fillna("ac").astype(str)
    if not kinds.isin(LINK_TYPES).all():
        raise DataError(f"links: link_type must be one of {LINK_TYPES} or blank, got {sorted(set(kinds) - set(LINK_TYPES))}")
    return kinds.to_numpy(object)


def check_dc_rows(df: pd.DataFrame, dc: np.ndarray) -> None:
    """A `dc` row has no reactance or base_mva and positive-or-blank ratings (formulation 7.4a.12 A2)."""
    for col in ("reactance_pu", "base_mva"):
        if col in df.columns and df.loc[dc, col].notna().any():
            raise DataError(f"links: a dc row must have blank {col}")
    if (df.loc[dc, ["ntc_fwd_mw", "ntc_rev_mw"]] == 0).any().any():
        raise DataError("links: a dc row rating of 0 is an error (each of ntc_fwd_mw, ntc_rev_mw must be > 0 or blank)")


def check_link_inputs(manifest: dict, tables: dict[str, pd.DataFrame]) -> None:
    """`link_type` is an F-0.4 input; its values and dc-row rules hold in both network models."""
    df = tables.get("links")
    if df is None or "link_type" not in df.columns:
        return
    if manifest["formulation_version"] not in F04_FORMULATIONS:
        raise DataError(f"links.link_type requires formulation_version in {F04_FORMULATIONS}")
    check_dc_rows(df, link_types(df) == "dc")


def drop_excluded_links(manifest: dict, tables: dict[str, pd.DataFrame]) -> tuple[dict[str, pd.DataFrame], tuple[str, ...]]:
    """tx.dc_links = exclude: remove every dc row after validation, before anything downstream (7.4a.12)."""
    df = tables.get("links")
    if (manifest.get("switches") or {}).get("tx.dc_links") != "exclude" or df is None:
        return tables, ()
    dc = link_types(df) == "dc"
    return {**tables, "links": df[~dc].reset_index(drop=True)}, tuple(df.loc[dc, "link_id"])


def build_links(tables: dict[str, pd.DataFrame], zone_ix: dict[str, int], dcpf: bool = False) -> Links:
    df = tables.get("links", pd.DataFrame(columns=SCHEMA["links"][0]))
    if not (df["zone_from"].isin(zone_ix).all() and df["zone_to"].isin(zone_ix).all()):
        raise DataError("links: unknown zone")
    if (df["zone_from"] == df["zone_to"]).any() or (df[["ntc_fwd_mw", "ntc_rev_mw"]] < 0).any().any():
        raise DataError("links: endpoints must differ and NTC >= 0")
    return Links(ids=tuple(df["link_id"]), origin=df["zone_from"].map(zone_ix).to_numpy(int),
                 end=df["zone_to"].map(zone_ix).to_numpy(int),
                 f_plus=df["ntc_fwd_mw"].fillna(np.inf).to_numpy(float),
                 f_minus=df["ntc_rev_mw"].fillna(np.inf).to_numpy(float),
                 x_pu=_float_column(df, "reactance_pu"), base_mva=_float_column(df, "base_mva"),
                 is_dc=(link_types(df) == "dc") & dcpf)


def check_network(case: Case) -> None:
    """Data-schema rule 11 under dcpf: link parameters, symmetric positive ratings, reference buses."""
    lk, ac = case.links, ~case.links.is_dc
    if not (lk.x_pu[ac] > 0).all() or not (lk.base_mva[ac] > 0).all():
        raise DataError("dcpf: every ac link needs reactance_pu > 0 and base_mva > 0")
    if not (lk.f_plus[ac] == lk.f_minus[ac]).all() or (lk.f_plus[ac] == 0).any():
        raise DataError("dcpf: ntc_fwd_mw must equal ntc_rev_mw and a rating of 0 is an error (delete the row)")
    refs = network.ref_bus_ids(case)
    if not all(r in case.zones for r in refs):
        raise DataError(f"tx.ref_bus must name zone ids, got {refs}")
    if len({network.islands(case).node[case.zones.index(r)] for r in refs}) != len(refs):
        raise DataError(f"tx.ref_bus names more than one reference per island: {refs}")
    b = network.susceptance_mw_rad(case)[ac]
    if len(b) and (b.max() > 1e6 or b.max() / b.min() > 1e4):
        warnings.warn("dcpf: susceptance > 1e6 MW/rad or max/min > 1e4 (conditioning, formulation 6.2)", stacklevel=2)


def _per_year_periods(tables: dict[str, pd.DataFrame], manifest: dict, my_cfg: multiyear.MyConfig | None, year: int,
                      zones: list[str]) -> tuple[tsmod.Applied, ...] | None:
    """`my.ts = per_year`: the 7.1 transform of every model year (formulation 7.0.12); None under shared periods. The
    case-level period data are then those of the first model year."""
    if my_cfg is None or not my_cfg.per_year:
        return None
    from .multiyear import periods as multiyear_periods     # imports this module
    return multiyear_periods.transform(tables, manifest, my_cfg, year, zones)


def load_case(case_dir: str | Path) -> Case:
    """Read, validate and densify a case directory. Raises DataError on any violation."""
    case_dir = Path(case_dir)
    manifest = read_manifest(case_dir)
    tables = read_tables(case_dir, manifest)
    check_schema(tables)
    check_provenance(tables)
    check_load_meta(tables)
    check_link_inputs(manifest, tables)
    tables, excluded = drop_excluded_links(manifest, tables)
    base, year = int(manifest["base_dollar_year"]), int(manifest["model_year"])
    deflator = read_deflator(tables, base)
    zones = list(tables["zones"]["zone_id"])
    zone_ix = {z: i for i, z in enumerate(zones)}
    load = tables["load"]
    if not load["zone"].isin(zones).all() or set(load["zone"]) != set(zones):
        raise DataError("load: every zone needs load and no unknown zones")
    res = tables["resources"]
    fuel_map = set(tables["fuel_map"]["fuel"]) if "fuel_map" in tables else set()
    my_cfg = multiyear.read_config(manifest)
    check_resources(res, set(zones), set(tables["finance"]["finance_class"]), fuel_map, my_cfg is not None)
    t_ts = time.perf_counter()
    by_year = _per_year_periods(tables, manifest, my_cfg, year, zones)
    applied = by_year[0] if by_year else tsmod.apply(tables, manifest, year, days_in_year(year), zones)
    ts_seconds = time.perf_counter() - t_ts
    used = applied.tables if applied else tables           # the tables the LP is built from (source tables: fingerprint input)
    w = check_periods(used, year)
    periods = list(used["periods"]["period_id"])
    load = used["load"]
    _full_grid(load, "zone", periods, "load")
    if (load["demand_mw"] < 0).any():
        raise DataError("load: demand_mw must be >= 0")
    factors = _factors(res, deflator, RESOURCE_COSTS, "resources")
    ann = build_annualization(res, factors, tables) if my_cfg is None else pd.DataFrame()    # multi: by vintage
    phi = fuel_price_grid(used, periods, deflator)
    gen, n_zeroed = build_gen(res, factors, ann, used, zone_ix, periods, phi)
    dcpf = (manifest.get("switches") or {}).get("tx.model", "transport") == "dcpf"
    voll_factor = econ.deflator_factor(int(manifest["voll_dollar_year"]), deflator)
    years = res["dollar_year"].dropna().astype(int) if "dollar_year" in res.columns else pd.Series(dtype=int)
    conv = pd.DataFrame({"dollar_year": sorted(set(years) | {int(manifest["voll_dollar_year"])})})
    conv["factor"] = econ.deflator_factor(conv["dollar_year"].to_numpy(), deflator)
    case = Case(
        case_id=str(manifest["case_id"]), formulation_version=manifest["formulation_version"], base_dollar_year=base,
        model_year=year, zones=tuple(zones), periods=tuple(periods), w=w,
        demand=_grid(load, "zone", zones, periods, "demand_mw"), voll=float(manifest["voll_usd_mwh"]) * voll_factor,
        gen=gen, storage=build_storage(res, factors, ann, zone_ix), links=build_links(tables, zone_ix, dcpf),
        tolerances=read_tolerances(manifest, dcpf),
        switches=manifest.get("switches", {}),
        solver_config=manifest.get("solver", {}), seed=int(manifest.get("seed", 0)), config=manifest, tables=tables,
        annualization=ann, conversions=conv, n_avail_zeroed=n_zeroed, audit_profile=manifest.get("audit_profile"),
        excluded_links=excluded, resolved_provenance=resolve_provenance(tables, case_dir, excluded),
        ts=applied.record if applied else None, ts_seconds=ts_seconds, block_map=applied.block_map if applied else None, phi=phi)
    if my_cfg is not None:
        from .multiyear import data as multiyear_data     # imports this module
        case = multiyear_data.attach(case, my_cfg, used, deflator, by_year)
    if prm.enabled(manifest):
        case = prm.attach(case)
    if reserves.enabled(manifest):
        case = reserves.attach(case, deflator)
    check_build_range_techs(case)
    if case.dcpf:
        check_network(case)
    if pool.enabled(manifest):
        pool.check_ids(case)
        case = pool.transform(case)
    return case
