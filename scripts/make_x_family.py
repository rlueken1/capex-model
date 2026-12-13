#!/usr/bin/env python3
"""Generate the X-family expansion cases (G5b-2b, docs/gates/gate-5b.md section 2) from the P15 case `cases/rts_gmlc_x`.

Usage:  python scripts/make_x_family.py [--only hgas,lcstor,...] [--gas-price 7.00] [--lcstor-cut 0.30]

Reads cases/rts_gmlc, cases/rts_gmlc_x and cases/rts_gmlc_nodal (never writes to them) and writes
cases/rts_gmlc_x_{hgas,lcstor,ret,green,green_cp,nodal,rep2,rep4,rep7,tr2,tr4,tr8}. Deterministic (no randomness, no network);
rerunning reproduces every file byte for byte, sha256 pins included. Case files go through convert_rts_gmlc.write_case, then
case.yaml is stamped `formulation_version: F-0.6` (build certificates, G5b-4a); the judged six are F-0.7 (`ts.shoulder`, DECISIONS 95(2)). All build decisions stay linear (DECISIONS 77).
Every new cell carries source_id / vintage / method / basis / confidence (docs/data-sources.md); the [A] knobs are recorded in each
case's assumptions.csv together with the screen that fixed them.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_rts_gmlc as C  # noqa: E402

REPO = C.REPO
CASES = REPO / "cases"
XSRC = C.XSRC
VINT = "G5b-2b"
RETRIEVED = "2026-12-01"
ASSUME = dict(source_id=XSRC, vintage=VINT, retrieved=RETRIEVED, method="assumed", confidence="low")

# ------------------------------------------------------------------------------------------------ frozen [A] knobs (gate-5b.md section 2)
# Each value was fixed by one local X(12) screen (clustered, 12 representative 3-day periods), as P15 did; the screen log is quoted
# in the case's assumptions.csv. The criterion is the non-vacuity guard, not the knob value.
GAS_PRICE = 7.00            # $/MMBtu, rts_gas hub, case-local (rts_gmlc_x_hgas)
GAS_PRICE_STEPS = ("7.00 $/MMBtu: X(12) builds CC 2,270.5 + CT 487.0 + PV 706.5 + wind 317.6 MW, Z_inv 566.67 M$/yr; wind+PV > 0 and Q3g met at the "
                   "first value, no step taken")
LCSTOR_CUT = 0.60           # battery capex cut vs rts_gmlc_x (power and energy capex columns); start -30 %, stepped -10 pp (below)
LCSTOR_STEPS = ("X(12) screen: -30 % no battery build (builds = base, CC 975.4 + CT 1,873.0 MW, Z_inv 398.07 M$/yr); -40 %: none; -50 %: none; "
                "-60 %: battery_4h 111.7 MW / 447 MWh built (CC 951.6, CT 1,831.3 MW, Z_inv 401.22 M$/yr); guard met, frozen at -60 %")
BATT_DURS = (4, 6, 8, 10)   # h, fixed-duration classes (dur_min = dur_max; DECISIONS 75)
TR_STEP = 0.02              # +2 % capex per tranche
TR_TOTAL_MW = 2000.0        # total X^max per original candidate, split equally over its m tranches (power; energy = duration x power)
REP_LINK_MW = 500.0         # chain link between consecutive copies (r1 <-> r1)
SCREEN = {}                 # case -> text, filled by --screen-note

REGISTER_COLS = ["id", "parameter", "applies_to", "value", "method", "est_level", "confidence", "source_id", "basis", "status"]


# ------------------------------------------------------------------------------------------------ io helpers
def rd(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def load_x() -> dict:
    x = CASES / "rts_gmlc_x"
    return dict(res=rd(x / "resources.csv"), cells=rd(x / "provenance_cells.csv"), notes=rd(x / "assumptions.csv"),
                load=rd(x / "load.csv"), load_meta=rd(x / "load_meta.csv"), av=rd(x / "availability.csv.gz"),
                avm=rd(x / "availability_meta.csv"), zones=rd(CASES / "rts_gmlc/zones.csv"), links=rd(CASES / "rts_gmlc/links.csv"))


def xshared() -> dict:
    """Every table shared with the base cases (relative to cases/<new case>/)."""
    b, x = "../rts_gmlc/", "../rts_gmlc_x/"
    return {"periods": b + "periods.csv", "zones": b + "zones.csv", "links": b + "links.csv", "load": x + "load.csv",
            "load_meta": x + "load_meta.csv", "resources": x + "resources.csv", "finance": x + "finance.csv",
            "availability": x + "availability.csv.gz", "availability_meta": x + "availability_meta.csv",
            "fuel_map": b + "fuel_map.csv", "fuel_prices": b + "fuel_prices.csv", "fuel_prices_meta": b + "fuel_prices_meta.csv"}


def owned_of(shared: dict, **tables) -> tuple[dict, dict]:
    """tables = {name: DataFrame}: move them from shared to owned."""
    sh = dict(shared)
    ow = {}
    for name, df in tables.items():
        sh.pop(name, None)
        ow[name] = (C.FILES[name], df)
    return ow, sh


def note(id_, parameter, applies_to, value, basis, method="assumed", confidence="low", source_id=XSRC, status="used", est_level=""):
    return dict(id=id_, parameter=parameter, applies_to=applies_to, value=value, method=method, est_level=est_level,
                confidence=confidence, source_id=source_id, basis=basis, status=status)


def notes_df(base_notes: pd.DataFrame, extra: list, patch: dict | None = None) -> pd.DataFrame:
    rows = []
    for r in base_notes.to_dict("records"):
        r = {k: ("" if (isinstance(v, float) and math.isnan(v)) else v) for k, v in r.items()}
        r.update((patch or {}).get(r["id"], {}))
        rows.append(r)
    return pd.DataFrame(rows + extra)[REGISTER_COLS]


def cell(table, row_key, column, basis, **kw):
    d = dict(table=table, row_key=row_key, column=column, **{**ASSUME, **kw})
    d["basis"] = basis
    return d


def cells_of(df: pd.DataFrame, drop_keys=(), table="resources") -> list:
    recs = df.to_dict("records")
    return [r for r in recs if not (r["table"] == table and r["row_key"] in set(drop_keys))]


JUDGED_F07 = ("rts_gmlc_x_ret", "rts_gmlc_x_hgas", "rts_gmlc_x_green", "rts_gmlc_x_green_cp", "rts_gmlc_x_lcstor")   # DECISIONS 95(2)


def emit(cid: str, desc: str, owned: dict, shared: dict, switches: dict, cells: list, notes: pd.DataFrame, readme: str) -> Path:
    out = CASES / cid
    C.write_case(out, cid, desc, owned, shared, switches, cells, notes, finance_default="x_simple_crf")
    cfg = yaml.safe_load((out / "case.yaml").read_text())
    cfg["formulation_version"] = "F-0.7" if cid in JUDGED_F07 else "F-0.6"
    (out / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    (out / "README.md").write_text(readme)
    print(f"wrote {cid}")
    return out


def cand_mask(res: pd.DataFrame) -> pd.Series:
    return res["status"] == "candidate"


def sort_res(res: pd.DataFrame) -> pd.DataFrame:
    res = res.sort_values("resource_id").reset_index(drop=True)
    res["long_duration"] = res["long_duration"].map(lambda v: v if pd.isna(v) else bool(v))
    return res


def clone_cells(cells: pd.DataFrame, src_key: str, new_key: str, patch: dict | None = None) -> list:
    out = []
    for r in cells[(cells["table"] == "resources") & (cells["row_key"] == src_key)].to_dict("records"):
        r = dict(r, row_key=new_key)
        r.update((patch or {}).get(r["column"], {}))
        out.append(r)
    return out


def readme_common(title: str, body: str) -> str:
    return (f"# cases/{title}\n\nGenerated by `python scripts/make_x_family.py` (G5b-2b; deterministic, from `cases/rts_gmlc_x`; formulation "
            f"F-0.6, `transport`, build variables continuous: DECISIONS 77). Test system, internal use only (DECISIONS 34). All new cells are "
            f"`{XSRC}` / vintage `{VINT}` / method `assumed` or `derived`, confidence `low` unless stated; the assumptions book is "
            f"`assumptions.csv` (X1-X9 inherited from `rts_gmlc_x`, new rows named below); per-cell provenance in `provenance_cells.csv`.\n\n"
            f"{body}\n\nRun: `X(12)` = `ts.mode=clustered`, `ts.n_periods=12` (`scripts/gate5_fullyear.py` `stage_variant`, as the dashboard does).\n")


# ------------------------------------------------------------------------------------------------ hgas
def make_hgas(X):
    fp = rd(CASES / "rts_gmlc/fuel_prices.csv")
    fp.loc[fp["fuel_hub"] == "rts_gas", "price_usd_mmbtu"] = GAS_PRICE
    fm = rd(CASES / "rts_gmlc/fuel_prices_meta.csv")
    basis = (f"assumed (G5b-2b [A] knob): {GAS_PRICE:.2f} $/MMBtu, constant all year, case-local; order of the 2022 Henry Hub annual mean "
             f"(about 6.4-6.5 $/MMBtu nominal), recalled not looked up - verify against EIA Natural Gas Spot Price (RNGWHHD); replaces the "
             f"RTS-GMLC 3.887 $/MMBtu of the shared fuel_prices.csv, which is untouched. Screen history: {GAS_PRICE_STEPS}")
    m = fm["fuel_hub"] == "rts_gas"
    for k, v in dict(source_id=XSRC, vintage=VINT, retrieved=RETRIEVED, method="assumed", confidence="low", basis=basis).items():
        fm.loc[m, k] = v
    res = X["res"].copy()
    g = (res["fuel"] == "gas") & (res["status"] == "existing")
    res.loc[g, "x_fuel_price_usd_mmbtu"] = GAS_PRICE
    res.loc[g, "x_mc_usd_mwh"] = np.round(res.loc[g, "heat_rate_mmbtu_mwh"] * GAS_PRICE + res.loc[g, "vom_usd_mwh"], 4)
    res = sort_res(res)
    cells = cells_of(X["cells"])
    for rk in res.loc[g, "resource_id"]:
        cells.append(cell("resources", rk, "x_mc_usd_mwh", f"derived: heat_rate x case-local gas price {GAS_PRICE:.2f} + VOM (informational column; "
                          "the model recomputes marginal cost from fuel_prices)", method="derived", confidence="medium", est_level=1))
    ow, sh = owned_of(xshared(), resources=res, fuel_prices=fp, fuel_prices_meta=fm)
    notes = notes_df(X["notes"], [
        note("HG1", "gas_price_hgas", "fuel hub rts_gas", f"{GAS_PRICE:.2f} $/MMBtu",
             f"[A] knob, gate-5b.md section 2: order of the 2022 Henry Hub annual mean, recalled, verify (EIA RNGWHHD); case-local fuel_prices table. "
             f"Design rule: X(12) screen, guard = wind+PV build > 0 and Q3g (sum x > 0 and >= 2 techs each >= 2 % of sum x); step +1.00 $/MMBtu "
             f"until it holds. Screen: {SCREEN.get('hgas', GAS_PRICE_STEPS)}"),
        note("HG2", "gas_price_effect_on_existing", "existing gas units", "heat_rate x 7.00 (x_mc column updated)",
             "the whole gas hub moves, existing and candidate units alike; the oil, coal and nuclear hubs are unchanged", method="derived",
             est_level=1, confidence="medium")],
        patch={"X9": dict(status="superseded in rts_gmlc_x_hgas (HG1)", value=f"{GAS_PRICE:.2f} $/MMBtu case-local")})
    return emit("rts_gmlc_x_hgas", "rts_gmlc_x with a case-local high gas price (rts_gas hub, [A] knob frozen in assumptions.csv HG1); Gate 5b X-family",
                ow, sh, {}, cells, notes, readme_common("rts_gmlc_x_hgas", f"""Change vs `rts_gmlc_x`: gas hub price {GAS_PRICE:.2f} $/MMBtu (case-local `fuel_prices.csv`, `fuel_prices_meta.csv`; the shared
`cases/rts_gmlc/fuel_prices.csv` is untouched). Everything else is shared with `rts_gmlc_x`. Expected (gate-5b.md section 2): wind and PV build > 0, total gas
fuel burn <= base (theorem P2), Z >= Z_base. The value is an [A] knob (recalled, low confidence), fixed by an X(12) screen."""))


# ------------------------------------------------------------------------------------------------ lcstor
def make_lcstor(X):
    res = X["res"].copy()
    cells = cells_of(X["cells"])
    cdf = X["cells"]
    keep = 1 - LCSTOR_CUT
    new_rows = []
    cut_basis = (f"assumed (G5b-2b [A] knob): battery capex {-LCSTOR_CUT:+.0%} vs rts_gmlc_x (power and energy capex; FOM unchanged); "
                 f"a deliberately aggressive low-cost-storage sensitivity (the depth is set by the non-vacuity screen, not by a literature value; the NREL ATB / Cole & Karmakar 2023 advanced-cost scenarios are the nearest public reference, recalled, verify). Screen: "
                 f"{SCREEN.get('lcstor', LCSTOR_STEPS)}")
    for z in sorted(res.loc[cand_mask(res), "zone"].unique()):
        src = res[res["resource_id"] == f"x_{z}_battery_4h"].iloc[0].to_dict()
        for d in BATT_DURS:
            rid_ = f"x_{z}_battery_{d}h"
            row = dict(src, resource_id=rid_, tech=f"battery_{d}h", dur_min_h=float(d), dur_max_h=float(d),
                       capex_usd_mw=round(src["capex_usd_mw"] * keep, 2), capex_usd_mwh=round(src["capex_usd_mwh"] * keep, 2),
                       vintage=VINT, retrieved=RETRIEVED,
                       basis=f"stylised candidate battery_{d}h in {z}: fixed duration {d} h (dur_min = dur_max, DECISIONS 75); costs as battery_4h "
                             f"of rts_gmlc_x less {LCSTOR_CUT:.0%} on capex ([A] knob LS1); cell overrides name the basis per column")
            if d == 4:
                res.loc[res["resource_id"] == rid_, ["capex_usd_mw", "capex_usd_mwh", "vintage", "retrieved", "basis"]] = [
                    row["capex_usd_mw"], row["capex_usd_mwh"], VINT, RETRIEVED, row["basis"]]
                cells = [c for c in cells if not (c["row_key"] == rid_ and c["column"] in ("capex_usd_mw", "capex_usd_mwh"))]
                for col in ("capex_usd_mw", "capex_usd_mwh"):
                    cells.append(cell("resources", rid_, col, cut_basis))
            else:
                new_rows.append(row)
                for c in clone_cells(cdf, f"x_{z}_battery_4h", rid_):
                    if c["column"] in ("capex_usd_mw", "capex_usd_mwh"):
                        c = cell("resources", rid_, c["column"], cut_basis)
                    elif c["column"] in ("dur_min_h", "dur_max_h"):
                        c = cell("resources", rid_, c["column"], f"assumed: fixed duration {d} h, dur_min = dur_max (DECISIONS 75 fixed-duration class)")
                    cells.append(c)
    res = sort_res(pd.concat([res, pd.DataFrame(new_rows)], ignore_index=True))
    ow, sh = owned_of(xshared(), resources=res)
    notes = notes_df(X["notes"], [
        note("LS1", "battery_capex_cut", "x_*_battery_{4,6,8,10}h", f"{-LCSTOR_CUT:+.0%} on capex_usd_mw and capex_usd_mwh",
             f"[A] knob, gate-5b.md section 2: start -30 % battery capex, step -10 pp more while no battery builds in the X(12) screen. Screen: "
             f"{SCREEN.get('lcstor', LCSTOR_STEPS)}"),
        note("LS2", "battery_duration_classes", "battery candidates", "4, 6, 8, 10 h per zone, one candidate per class",
             "dur_min = dur_max (DECISIONS 75: one candidate per duration class); same $/kW and $/kWh, FOM and RTE (85 %) as battery_4h, so the "
             "classes differ only by energy/power ratio; the existing battery_4h candidate is the 4 h class")],
        patch={"X2": dict(value="stylised 2024$ (battery capex cut, LS1)")})
    return emit("rts_gmlc_x_lcstor", "rts_gmlc_x with battery capex cut ([A] knob in assumptions.csv LS1) and fixed-duration battery candidates 4/6/8/10 h per zone; Gate 5b X-family",
                ow, sh, {}, cells, notes, readme_common("rts_gmlc_x_lcstor", f"""Change vs `rts_gmlc_x`: battery power and energy capex {-LCSTOR_CUT:+.0%} ([A] knob LS1) and, per zone r1-r3, fixed-duration battery
candidates `x_<zone>_battery_{{4,6,8,10}}h` (`dur_min = dur_max`, one per class, DECISIONS 75). LDES and all other rows are unchanged.
Expected (gate-5b.md section 2): battery build > 0 in at least one duration class."""))


# ------------------------------------------------------------------------------------------------ ret
def make_ret(X):
    res = X["res"]
    ret = res[(res["tech"] == "coal") & (res["status"] == "existing")]
    ids = sorted(ret["resource_id"])
    mw = float(ret["k0_mw"].sum())
    out = sort_res(res[~res["resource_id"].isin(ids)].copy())
    cells = cells_of(X["cells"], drop_keys=ids)
    ow, sh = owned_of(xshared(), resources=out)
    desc = "; ".join(f"{r.resource_id} ({r.zone}, {r.k0_mw:.0f} MW)" for r in ret.itertuples())
    notes = notes_df(X["notes"], [
        note("RT1", "retirements_ret", f"{len(ids)} coal steam units, {mw:.0f} MW", "removed from the case",
             f"gate-5b.md section 2: also retire the remaining coal steam (350 MW class) on top of X8: {desc}. Same assumed design choice as X8 "
             f"(no unit ages in RTS-GMLC). Coal units have no availability rows, so availability tables are unchanged and shared. Expected: "
             f"Delta new firm MW (CC+CT+storage P) within [0.8, 1.1] x {mw:.0f} MW retired (judged by the verifier)")],
        patch={"X8": dict(status="extended in rts_gmlc_x_ret (RT1)")})
    return emit("rts_gmlc_x_ret", "rts_gmlc_x with the remaining coal steam units (350 MW class) also retired; Gate 5b X-family",
                ow, sh, {}, cells, notes, readme_common("rts_gmlc_x_ret", f"""Change vs `rts_gmlc_x`: the remaining coal steam units are retired as well: {desc} ({mw:.0f} MW). Nothing else changes (candidates,
load, fuel prices, availability are shared). Expected (gate-5b.md section 2): Z >= Z_base; added firm capacity (gas CC + CT + storage power)
within [0.8, 1.1] x {mw:.0f} MW.""")), ids, mw


# ------------------------------------------------------------------------------------------------ green
def cand_only(X):
    res = X["res"]
    cr = sort_res(res[cand_mask(res)].copy())
    keys = set(cr["resource_id"])
    cells = [c for c in cells_of(X["cells"]) if c["row_key"] in keys]
    av = X["av"][X["av"]["resource_id"].isin(keys)].reset_index(drop=True)
    avm = X["avm"][X["avm"]["resource_id"].isin(keys)].reset_index(drop=True)
    return cr, cells, av, avm


def make_green(X):
    cr, cells, av, avm = cand_only(X)
    ow, sh = owned_of(xshared(), resources=cr, availability=av, availability_meta=avm)
    notes = notes_df(X["notes"], [
        note("GR1", "no_existing_resources", "all existing units (incl. 313_storage_1, hydro, CSP, RTPV)", "removed; candidates only",
             f"gate-5b.md section 2: greenfield. {len(cr)} candidates x_<zone>_<tech> of rts_gmlc_x remain with their X2/X3 values; zones, links "
             "and load are unchanged (shared). Expected: every zone-hour served by candidates or USE; USE hours <= 13.03 h-equivalent per zone [D]")],
        patch={"X8": dict(status="moot in rts_gmlc_x_green (no existing units)"), "A7": dict(status="unused (no existing hydro)"),
               "A8": dict(status="unused (no existing RTPV)"), "A9": dict(status="unused (no existing storage)")})
    return emit("rts_gmlc_x_green", "rts_gmlc_x greenfield: no existing resources, candidates only, 3 zones and links kept; Gate 5b X-family",
                ow, sh, {}, cells, notes, readme_common("rts_gmlc_x_green", f"""Change vs `rts_gmlc_x`: every existing resource is removed; the {len(cr)} candidates remain (gas CT/CC, wind r1/r3, PV, 4-h battery, 100-h
LDES per zone). Zones, links (3 AC + DC1 at zonal ratings) and load are unchanged. Availability tables hold the candidate profiles only. Expected
(gate-5b.md section 2): every zone-hour served by candidates or unserved energy, USE hours <= 13.03 h-equivalent per zone."""))


# ------------------------------------------------------------------------------------------------ green_cp
def make_green_cp(X):
    zid = "rts"
    res = X["res"]
    keep = res[cand_mask(res) & res["tech"].isin(["gas_cc", "gas_ct"]) & (res["zone"] == "r1")].copy()
    cells = []
    rows = []
    for r in keep.to_dict("records"):
        new = f"x_{zid}_{r['tech']}"
        r.update(resource_id=new, zone=zid, vintage=VINT, retrieved=RETRIEVED,
                 basis=f"stylised candidate {r['tech']} in the single copper-plate zone {zid}: same costs as rts_gmlc_x x_r1_{r['tech']}")
        rows.append(r)
        for c in clone_cells(X["cells"], f"x_r1_{r['tech']}", new):
            if c["column"] == "zone":
                c = cell("resources", new, "zone", "assumed: one candidate of each type, single copper-plate zone, unlimited (xmax = inf)")
            cells.append(c)
    cr = sort_res(pd.DataFrame(rows))
    ld = X["load"].groupby(["period_id", "t"], as_index=False, sort=False)["demand_mw"].sum()
    ld.insert(0, "zone", zid)
    ld["demand_mw"] = np.round(ld["demand_mw"], 4)
    lm = pd.DataFrame([dict(zone=zid, net_of_btm=False, year=C.MODEL_YEAR, **dict(ASSUME, retrieved=RETRIEVED,
                      basis="derived: sum of the three zone loads of rts_gmlc_x (load x 1.15 + 2,500 MW flat block; gross, copper plate)"),
                            )])
    lm["method"] = "derived"
    lm["est_level"] = 1
    zn = pd.DataFrame([dict(zone_id=zid, name="RTS-GMLC single zone (copper plate, regions 1-3 merged), greenfield", rto="RTS-GMLC",
                            source_id=XSRC, vintage=VINT, retrieved=RETRIEVED, method="derived", confidence="medium",
                            basis="derived: the three rts_gmlc zones merged, no links (copper plate)")])
    sh = {k: v for k, v in xshared().items() if k in ("periods", "finance", "fuel_map", "fuel_prices", "fuel_prices_meta")}
    ow = {"zones": (C.FILES["zones"], zn), "load": (C.FILES["load"], ld), "load_meta": (C.FILES["load_meta"], lm),
          "resources": (C.FILES["resources"], cr)}
    notes = notes_df(X["notes"], [
        note("CP1", "green_cp_design", "case", "one zone, no links, no existing units, candidates gas CC + gas CT only",
             "gate-5b.md section 2/3 rule S: the exact answer is the screening curve on the w_p-weighted load duration curve of the 12 periods "
             "(breakevens CC/CT 1,888.7 h, CT/unserved 13.03 h [D]); candidates carry the rts_gmlc_x gas CC/CT costs and gas price 3.887 $/MMBtu "
             "(MC CC 27.90, CT 43.34 $/MWh); VOLL 10,000 $/MWh; no availability or links table (nothing to profile or connect)",
             method="derived", est_level=1, confidence="medium")],
        patch={"X8": dict(status="moot in rts_gmlc_x_green_cp"), "A3": dict(status="unused (no links)"), "A4": dict(status="unused (no links)")})
    return emit("rts_gmlc_x_green_cp", "rts_gmlc_x greenfield on one copper-plate zone, gas CC + CT candidates only (known-answer case, gate-5b.md rule S); Gate 5b X-family",
                ow, sh, {}, cells, notes, readme_common("rts_gmlc_x_green_cp", """Change vs `rts_gmlc_x_green`: one zone `rts` (sum of the three zone loads, no links) and only the gas CC and gas CT candidates.
The optimum has a closed form (gate-5b.md section 3 rule S): sort the weighted hours of the clustered periods by load; CC covers the load up to the
level exceeded for 1,888.7 h/yr, CT the next slice up to the level exceeded for 13.03 h/yr, unserved energy above. Judged by builds to rel 1e-6."""))


# ------------------------------------------------------------------------------------------------ nodal
def make_nodal(X):
    nz = rd(CASES / "rts_gmlc_nodal/zones.csv")
    nl_cells = rd(CASES / "rts_gmlc_nodal/provenance_cells.csv")
    nload = rd(CASES / "rts_gmlc_nodal/load.csv")
    res = X["res"].copy()
    ex = res[res["status"] == "existing"].copy()
    ex["zone"] = ["b%d" % int(b) for b in ex["x_bus_id"]]
    bus_area = dict(zip(nz["zone_id"], nz["x_area"]))
    th_buses = sorted(ex.loc[ex["type"] == "TH", "zone"].unique(), key=lambda s: int(s[1:]))
    cands = res[cand_mask(res) & ~res["tech"].isin(["ldes_100h"])]
    rows, cells = [], []
    zonecell = lambda rid_: cell("resources", rid_, "zone", "assumed: one candidate of each type at every bus that has an existing thermal unit "  # noqa: E731
                                 "(post-retirement fleet), unlimited (xmax = inf); LDES not offered at nodes (size)")
    for b in th_buses:
        a = int(bus_area[b])
        for r in cands[cands["zone"] == f"r{a}"].to_dict("records"):
            tech = r["tech"]
            new = f"x_{b}_{tech}"
            rows.append(dict(r, resource_id=new, zone=b, vintage=VINT, retrieved=RETRIEVED,
                             basis=f"stylised candidate {tech} at bus {b[1:]} (area {a}): costs and profile of rts_gmlc_x x_r{a}_{tech}"))
            for c in clone_cells(X["cells"], r["resource_id"], new):
                cells.append(zonecell(new) if c["column"] == "zone" else c)
    cres = pd.DataFrame(rows)
    allres = sort_res(pd.concat([ex, cres], ignore_index=True))
    # cells: existing rows from rts_gmlc_x (zone cell = bus) + candidate cells + the nodal links cells
    zbus = C.prov("derived: gen.csv Bus ID (one zone per bus)", method="derived", est_level=1)
    ecells = [dict(c, **zbus) if (c["column"] == "zone" and c["table"] == "resources" and c["row_key"] in set(ex["resource_id"])) else c
              for c in cells_of(X["cells"], drop_keys=set(res.loc[cand_mask(res), "resource_id"]))]
    lcells = nl_cells[nl_cells["table"] == "links"].to_dict("records")
    # profiles: candidate rows from the area candidate profile; existing from rts_gmlc_x
    zc = set(res.loc[cand_mask(res), "resource_id"])          # the zonal candidates are replaced by the bus candidates
    avs = [X["av"][~X["av"]["resource_id"].isin(zc)]]
    avms = [X["avm"][~X["avm"]["resource_id"].isin(zc)]]
    for r in cres[cres["type"] == "VRE"].to_dict("records"):
        src = r["resource_id"].split("_", 2)[2]
        a = int(bus_area[r["zone"]])
        s = X["av"][X["av"]["resource_id"] == f"x_r{a}_{src}"].copy()
        s["resource_id"] = r["resource_id"]
        avs.append(s)
        m = X["avm"][X["avm"]["resource_id"] == f"x_r{a}_{src}"].copy()
        m["resource_id"] = r["resource_id"]
        avms.append(m)
    av = pd.concat(avs, ignore_index=True)
    avm = pd.concat(avms, ignore_index=True)
    # load: nodal area series x bus share (rts_gmlc_nodal) x 1.15 + flat 2,500 MW split by bus mean load (X1/X7 rule applied per bus)
    zmean = nload.groupby("zone")["demand_mw"].mean()
    ld = nload.copy()
    ld["demand_mw"] = np.round(ld["demand_mw"] * C.X_LOAD_FACTOR + ld["zone"].map(C.X_FLAT_MW * zmean / zmean.sum()), 4)
    lm = rd(CASES / "rts_gmlc_nodal/load_meta.csv")
    for k, v in dict(ASSUME, retrieved=RETRIEVED, vintage="P15 stress / " + VINT,
                     basis="assumed (P15 stress design, applied per bus): rts_gmlc_nodal bus load x 1.15 plus a flat 2,500 MW block split over buses by mean "
                           "load (same X1/X7 rule as rts_gmlc_x, which splits it over zones); zero-load buses stay at zero; gross load").items():
        lm[k] = v
    fin = {"finance": "../rts_gmlc_x/finance.csv"}
    sh = {**xshared(), **fin, "zones": "../rts_gmlc_nodal/zones.csv", "links": "../rts_gmlc_nodal/links.csv"}
    ow, sh = owned_of(sh, load=ld, load_meta=lm, resources=allres, availability=av, availability_meta=avm)
    notes = notes_df(X["notes"], [
        note("ND1", "nodal_candidates", f"{len(cres)} candidates at {len(th_buses)} buses", "gas CT, gas CC, battery_4h at every bus with an existing thermal unit; wind/PV where the bus' area has a candidate",
             f"gate-5b.md section 2: 73-bus network (zones, 120 AC branches + DC1 shared with rts_gmlc_nodal), tx.model dcpf. Buses with an existing thermal unit "
             f"in the post-retirement fleet: {len(th_buses)} of 73. Candidate costs, profiles (area candidate profile) and X^max = inf as rts_gmlc_x; LDES omitted at "
             "nodes to bound size (X5 stays for the zonal cases). Existing units sit at their gen.csv bus (zone = bus)"),
        note("ND2", "nodal_load", "load", "bus load x 1.15 + 2,500 MW flat by bus mean load", "see load_meta basis: X1/X7 applied per bus on rts_gmlc_nodal's load")],
        patch={"A3": dict(applies_to="links (each AC branch: own Cont Rating)")})
    notes = pd.concat([notes, pd.DataFrame([note("A10", "bus_load_share", "load (nodal)", "area DA series x MW Load share (constant)",
                                                "inherited from rts_gmlc_nodal A10/A11/A15 (PLEXOS back-tests of load shares, lossless DC, DC1)",
                                                method="derived", confidence="high", source_id=C.SRC, est_level=1)])], ignore_index=True)[REGISTER_COLS]
    return emit("rts_gmlc_x_nodal", "rts_gmlc_x on the 73-bus network (dcpf) with candidates at every bus that has an existing thermal unit; Gate 5b X-family",
                ow, sh, {"tx.model": "dcpf"}, ecells + cells + lcells, notes, readme_common("rts_gmlc_x_nodal", f"""Change vs `rts_gmlc_x`: the network is `rts_gmlc_nodal` (73 buses = 73 zones, 120 AC branches + DC1, `tx.model: dcpf`; zones and
links shared with it). Existing units sit at their bus. Load = nodal load x 1.15 + 2,500 MW flat split by bus mean load. {len(cres)} candidates at the
{len(th_buses)} buses that have an existing thermal unit (gas CT, gas CC, 4-h battery; wind and PV with the area candidate profile). The X8 retirements apply. Expected (gate-5b.md section 2): reported only; certificates and UNEXPLAINED = 0 judged. Zone-scaling case (section 8): do not run X0."""))


# ------------------------------------------------------------------------------------------------ rep{k}
def make_rep(X, k):
    sfx = lambda j: f"_c{j}"  # noqa: E731
    res, cdf = X["res"], X["cells"]
    rparts, cparts, avparts, avmparts, lparts, lnparts, lmparts, zparts = [], [], [], [], [], [], [], []
    for j in range(1, k + 1):
        r = res.copy()
        r["resource_id"] += sfx(j)
        r["zone"] += sfx(j)
        rparts.append(r)
        c = cdf.copy()
        c["row_key"] += sfx(j)
        cparts.append(c)
        a = X["av"].copy()
        a["resource_id"] += sfx(j)
        avparts.append(a)
        m = X["avm"].copy()
        m["resource_id"] += sfx(j)
        avmparts.append(m)
        ld = X["load"].copy()
        ld["zone"] += sfx(j)
        lnparts.append(ld)
        lm = X["load_meta"].copy()
        lm["zone"] += sfx(j)
        lmparts.append(lm)
        lk = X["links"].copy()
        lk["link_id"] += sfx(j)
        lk["zone_from"] += sfx(j)
        lk["zone_to"] += sfx(j)
        lparts.append(lk)
        z = X["zones"].copy()
        z["zone_id"] += sfx(j)
        z["name"] += f" (copy {j} of {k})"
        zparts.append(z)
    chain = pd.DataFrame([dict(link_id=f"ac_chain_c{j}_c{j + 1}", zone_from=f"r1{sfx(j)}", zone_to=f"r1{sfx(j + 1)}", ntc_fwd_mw=REP_LINK_MW,
                               ntc_rev_mw=REP_LINK_MW, source_id=XSRC, vintage=VINT, retrieved=RETRIEVED, method="assumed", confidence="low",
                               basis=f"assumed (G5b-2b): chain link between region 1 of copy {j} and copy {j + 1}, {REP_LINK_MW:.0f} MW symmetric (test-only scaling case)",
                               est_level=np.nan) for j in range(1, k)])
    links = pd.concat(lparts + [chain], ignore_index=True)
    zones = pd.concat(zparts, ignore_index=True)
    ow, sh = owned_of(xshared(), zones=zones, links=links, load=pd.concat(lnparts, ignore_index=True), load_meta=pd.concat(lmparts, ignore_index=True),
                      resources=sort_res(pd.concat(rparts, ignore_index=True)), availability=pd.concat(avparts, ignore_index=True),
                      availability_meta=pd.concat(avmparts, ignore_index=True))
    cells = pd.concat(cparts, ignore_index=True).to_dict("records")
    notes = notes_df(X["notes"], [
        note(f"RP{k}", "replication", f"{k} copies of rts_gmlc_x", f"{3 * k} zones, {len(links)} links, {len(rparts[0]) * k} resources",
             f"gate-5b.md section 2: generated, test-only (PJM-zonal-size scaling; not the Gate 7 stress case). Every resource, load series, availability profile and "
             f"zone of rts_gmlc_x is copied {k} times with suffix _c1.._c{k}; the 3 intra-copy links are copied; copies are chained by {REP_LINK_MW:.0f} MW "
             "symmetric links between region 1 of consecutive copies (assumed). All copies see identical load and weather, so builds repeat per copy up to "
             "link effects and the per-copy answer is the rts_gmlc_x answer. Size and time only", confidence="low")])
    return emit(f"rts_gmlc_x_rep{k}", f"rts_gmlc_x replicated {k} times ({3 * k} zones chained by {REP_LINK_MW:.0f} MW links); scaling case, Gate 5b X-family",
                ow, sh, {}, cells, notes, readme_common(f"rts_gmlc_x_rep{k}", f"""Change vs `rts_gmlc_x`: {k} copies of the whole case (zones `r1_c1`..`r3_c{k}`, ids suffixed `_c<j>`), copies chained by {REP_LINK_MW:.0f} MW links
`ac_chain_c<j>_c<j+1>` between `r1_c<j>` and `r1_c<j+1>`. {3 * k} zones, {len(res) * k} resources, {len(links)} links. Test-only scaling case (size/time);
never run X0 (gate-5b.md section 2). Certificates judged by the verifier."""))


# ------------------------------------------------------------------------------------------------ tr{m}
def make_tr(X, m):
    res, cdf = X["res"], X["cells"]
    ex = res[~cand_mask(res)]
    rows, cells = [], cells_of(cdf, drop_keys=set(res.loc[cand_mask(res), "resource_id"]))
    avs = [X["av"][~X["av"]["resource_id"].isin(res.loc[cand_mask(res), "resource_id"])]]
    avms = [X["avm"][~X["avm"]["resource_id"].isin(res.loc[cand_mask(res), "resource_id"])]]
    for r in res[cand_mask(res)].to_dict("records"):
        for j in range(m):
            f = 1 + TR_STEP * j
            new = f"{r['resource_id']}_t{j + 1}"
            nr = dict(r, resource_id=new, vintage=VINT, retrieved=RETRIEVED, xmax_mw=TR_TOTAL_MW / m,
                      capex_usd_mw=round(r["capex_usd_mw"] * f, 2),
                      basis=f"{r['basis']}; tranche {j + 1} of {m}: capex x {f:.2f}, X^max {TR_TOTAL_MW / m:g} MW")
            if r["type"] == "ST":
                nr["capex_usd_mwh"] = round(r["capex_usd_mwh"] * f, 2)
                nr["xmax_mwh"] = TR_TOTAL_MW / m * r["dur_max_h"]
            rows.append(nr)
            tb = f"tranche {j + 1} of {m} of {r['resource_id']}: capex x {f:.2f} (+{TR_STEP * j:.0%}) vs the rts_gmlc_x candidate"
            for c in clone_cells(cdf, r["resource_id"], new):
                if c["column"] in ("capex_usd_mw", "capex_usd_mwh"):
                    c = cell("resources", new, c["column"], f"assumed (G5b-2b): {tb}; base value from the cell basis of rts_gmlc_x")
                cells.append(c)
            cells.append(cell("resources", new, "xmax_mw", f"assumed (G5b-2b): equal X^max per tranche = {TR_TOTAL_MW:g} MW (total per original candidate) / {m}; rts_gmlc_x has "
                              "inf, which would leave the dearer tranches unused"))
            if r["type"] == "ST":
                cells.append(cell("resources", new, "xmax_mwh", f"assumed (G5b-2b): duration {r['dur_max_h']:g} h x tranche power X^max"))
            if r["type"] == "VRE":
                a = X["av"][X["av"]["resource_id"] == r["resource_id"]].copy()
                a["resource_id"] = new
                avs.append(a)
                am = X["avm"][X["avm"]["resource_id"] == r["resource_id"]].copy()
                am["resource_id"] = new
                avms.append(am)
    allres = sort_res(pd.concat([ex, pd.DataFrame(rows)], ignore_index=True))
    ow, sh = owned_of(xshared(), resources=allres, availability=pd.concat(avs, ignore_index=True), availability_meta=pd.concat(avms, ignore_index=True))
    ncand = int(cand_mask(res).sum())
    notes = notes_df(X["notes"], [
        note(f"TR{m}", "cost_tranches", f"{ncand} candidates -> {ncand * m}", f"{m} tranches, capex +0, +{TR_STEP:.0%}, ... +{TR_STEP * (m - 1):.0%}; X^max {TR_TOTAL_MW / m:g} MW each",
             f"gate-5b.md section 2: each candidate split into {m} tranches (capex x 1 + {TR_STEP:.2f} j, j = 0..{m - 1}; storage: power and energy capex both). rts_gmlc_x has "
             f"X^max = inf, under which only the cheapest tranche is ever used, so a finite equal X^max is needed: {TR_TOTAL_MW:g} MW of power in total per original candidate "
             f"(x_<zone>_<tech>), split equally ({TR_TOTAL_MW / m:g} MW per tranche; storage energy X^max = duration x power). 2,000 MW exceeds every P15 X(12) build "
             "(largest 1,118 MW) so the cap alone does not change the answer; the tranche premium does. Size and time only")])
    return emit(f"rts_gmlc_x_tr{m}", f"rts_gmlc_x with every candidate split into {m} capex tranches (+2 % each, equal X^max); scaling case, Gate 5b X-family",
                ow, sh, {}, cells, notes, readme_common(f"rts_gmlc_x_tr{m}", f"""Change vs `rts_gmlc_x`: each of the {ncand} candidates becomes {m} (`<id>_t1`..`_t{m}`), capex x (1, 1.02, ...), equal finite X^max = {TR_TOTAL_MW / m:g} MW
(total {TR_TOTAL_MW:g} MW per original candidate; storage energy X^max = duration x power). Existing fleet, load, fuel are shared. Test-only scaling
case (size/time); never run X0."""))


MAKERS = {"hgas": make_hgas, "lcstor": make_lcstor, "ret": make_ret, "green": make_green, "green_cp": make_green_cp, "nodal": make_nodal,
          **{f"rep{k}": (lambda X, k=k: make_rep(X, k)) for k in (2, 4, 7)}, **{f"tr{m}": (lambda X, m=m: make_tr(X, m)) for m in (2, 4, 8)}}


def main() -> None:
    global GAS_PRICE, LCSTOR_CUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", default=",".join(MAKERS))
    ap.add_argument("--gas-price", type=float, default=GAS_PRICE)
    ap.add_argument("--lcstor-cut", type=float, default=LCSTOR_CUT)
    a = ap.parse_args()
    GAS_PRICE, LCSTOR_CUT = a.gas_price, a.lcstor_cut
    X = load_x()
    for name in a.only.split(","):
        MAKERS[name](X)


if __name__ == "__main__":
    main()
