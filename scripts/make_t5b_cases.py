"""Generate the Gate 5b known-answer expansion toys cases/T5b_* (G5b-2a; docs/gates/gate-5b.md section 3, formulation section 10 T5b).

Deterministic, closed form, no randomness. All values are `assumed` (synthetic, source_id toy_spec). Run from anywhere:
    python scripts/make_t5b_cases.py
Conventions (formulation section 10): one period of 72 h, D_y=365 so w=365/3, A=1 except PV, sigma=0, VOM 0, Z^0=0,
audit_profile exact, cfix_override / cfix_e_override costs, candidates unbounded (xmax inf).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
FV = "F-0.5"          # declared F-0.5 until G5b-4a switches the toys to F-0.6 (formulation section 10 T5b)
VINT = "F-0.6"
RET = "2026-12-01"
BASIS = "docs/gates/gate-5b.md section 3; docs/formulation.md section 10 T5b"
PROV = f"toy_spec,{VINT},{RET},assumed,{BASIS},low"
PROV_HDR = "source_id,vintage,retrieved,method,basis,confidence"
RES_HDR = ("resource_id,zone,type,tech,status,k0_mw,xmax_mw,mc_override_usd_mwh,cfix_override_usd_mw_yr,dollar_year,"
           + PROV_HDR + ",e0_mwh,xmax_mwh,vom_usd_mwh,eta_c_frac,eta_d_frac,selfdis_frac_h,cfix_e_override_usd_mwh_yr,"
           "dur_min_h,dur_max_h")
SHA_ORDER = ["periods", "zones", "load", "load_meta", "resources", "finance", "availability", "availability_meta", "links"]


def th(rid, zone, status, k0, xmax, mc, cfix=""):
    return f"{rid},{zone},TH,{rid},{status},{k0},{xmax},{mc},{cfix},2024,{PROV},,,,,,,,,"


def vre(rid, zone, cfix):
    return f"{rid},{zone},VRE,{rid},candidate,0,inf,0,{cfix},2024,{PROV},,,,,,,,,"


def st(rid, zone, eta, cp, ce):
    return f"{rid},{zone},ST,{rid},candidate,0,inf,,{cp},2024,{PROV},0.0,inf,0.0,{eta},{eta},0.0,{ce},,"


def demand(blocks):
    """blocks: list of (hours, MW) covering 72 h -> list of 72 values."""
    out = []
    for h, mw in blocks:
        out += [mw] * h
    assert len(out) == 72
    return out


def write_case(name, desc, voll, zones, load, res, avail=None, links=None):
    d = REPO / "cases" / name
    d.mkdir(parents=True, exist_ok=True)
    files = {}
    files["periods"] = "period_id,weight_blocks,rep_kind,days_represented\np1,121.66666666666667,single,365\n"
    files["zones"] = ("zone_id,name,rto," + PROV_HDR + "\n"
                      + "".join(f"{z},toy zone {z},PJM,{PROV}\n" for z in zones))
    files["load"] = "zone,period_id,t,demand_mw\n" + "".join(
        f"{z},p1,{t + 1},{float(v)}\n" for z in zones for t, v in enumerate(load[z]))
    files["load_meta"] = ("zone,net_of_btm,year," + PROV_HDR + "\n"
                          + "".join(f"{z},False,2025,{PROV}\n" for z in zones))
    files["resources"] = RES_HDR + "\n" + "\n".join(res) + "\n"
    files["finance"] = ("finance_class,mode,wacc_real_frac," + PROV_HDR + "\n"
                        f"toy_simple,simple_crf,0.07,toy_spec,{VINT},{RET},assumed,{BASIS},low\n")
    if avail:
        files["availability"] = "resource_id,period_id,t,availability_frac\n" + "".join(
            f"{r},p1,{t + 1},{float(v)}\n" for r, vals in avail.items() for t, v in enumerate(vals))
        files["availability_meta"] = (
            "resource_id,profile_year,weather_year,source_id,vintage,retrieved,method,confidence,basis\n"
            + "".join(f"{r},2025,,toy_spec,{VINT},{RET},assumed,low,\"{BASIS}; sun hours 7-18 of each 24 h day\"\n"
                      for r in avail))
    if links:
        files["links"] = ("link_id,zone_from,zone_to,ntc_fwd_mw,ntc_rev_mw," + PROV_HDR + "\n"
                          + f"ab,A,B,{links},{links},{PROV}\n")
    for k, v in files.items():
        (d / f"{k}.csv").write_text(v)
    tab = "".join(
        f"  {k}:\n    file: {k}.csv\n    sha256: {hashlib.sha256((d / (k + '.csv')).read_bytes()).hexdigest()}\n"
        for k in SHA_ORDER if k in files)
    tab += ("  deflator:\n    file: ../../data/common/deflator.csv\n    sha256: "
            + hashlib.sha256((REPO / "data/common/deflator.csv").read_bytes()).hexdigest() + "\n"
            "  sources:\n    file: ../../data/common/sources.csv\n")
    (d / "case.yaml").write_text(
        f"case_id: {name}\ndescription: {json.dumps(desc)}\nschema_version: S-0.1\nformulation_version: {FV}\nbase_dollar_year: 2024\n"
        f"model_year: 2025\ndt_h: 1.0\nvoll_usd_mwh: {voll}\nvoll_dollar_year: 2024\nfinance_default: toy_simple\n"
        f"audit_profile: exact\nseed: 0\nsolver:\n  name: highs\nswitches: {{}}\ntables:\n{tab}")


def main():
    # screening curve + VOLL
    write_case("T5b_screen", "T5b screening curve: 3 thermal candidates + VOLL 500 (gate-5b section 3)", 500, ["A"],
               {"A": demand([(1, 230), (5, 200), (18, 160), (24, 120), (24, 80)])},
               [th("base", "A", "candidate", 0, "inf", 10, 300000), th("mid", "A", "candidate", 0, "inf", 30, 150000),
                th("peak", "A", "candidate", 0, "inf", 70, 80000)])
    # storage-only arbitrage (36 h low, 36 h high; SOC cyclic within the period, as T2)
    for sfx, ce in (("", 1000), ("_b", 4000)):
        write_case(f"T5b_arb{sfx}", f"T5b storage arbitrage build, C^E={ce}" + (" (variant b: no build)" if sfx else ""),
                   10000, ["A"], {"A": demand([(36, 50), (36, 150)])},
                   [th("g1", "A", "existing", 100, 0, 20), th("g2", "A", "existing", 200, 0, 60),
                    st("bat", "A", 0.9, 10000, ce)])
    # VRE + storage; PV A=1 in hours 7-18 of each 24 h day
    sun = [1.0 if 7 <= (t % 24) + 1 <= 18 else 0.0 for t in range(72)]
    for sfx, ce in (("", 5000), ("_b", 15000)):
        write_case(f"T5b_vres{sfx}", f"T5b VRE + storage, C^E={ce}" + (" (variant b: no storage)" if sfx else ""),
                   10000, ["A"], {"A": [100.0] * 72},
                   [th("gas", "A", "existing", 200, 0, 50), vre("pv", "A", 40000), st("bat", "A", 1.0, 20000, ce)],
                   avail={"pv": sun})
    # two zones: build locally vs use the link
    for sfx, f in (("", 60), ("_b", 200)):
        write_case(f"T5b_2zone{sfx}", f"T5b two zones, link {f} MW" + (" (variant b)" if sfx else ""), 10000, ["A", "B"],
                   {"A": [50.0] * 72, "B": demand([(66, 100), (6, 160)])},
                   [th("a_base", "A", "candidate", 0, "inf", 20, 100000), th("b_base", "B", "candidate", 0, "inf", 30, 100000),
                    th("b_peak", "B", "candidate", 0, "inf", 80, 40000)], links=f)


if __name__ == "__main__":
    main()
