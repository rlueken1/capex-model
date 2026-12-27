"""Generator of the Gate 9 reserve toy case directories (formulation 10 T9; data-schema 3.9; G9-4, verifier).

Usage: python tests/g9_toys.py     (rewrites cases/T9a-T9i; tests/test_g9_4_reserves.py checks that the committed
                                    directories equal this generator's output byte for byte)

Formulation 10 T9 conventions: one zone `A`, periods of 72 h, D_y = 365, VOM 0, FOM 0, VOLL 10,000, no links, MC by
`mc_override`, reserve area `ar` = zone A, tau 10 min, sigma 1 h, `ramp_frac_min` 1 (no ramp row) unless stated, penalties in
$/MWh of 2024, provenance assumed / low, audit_profile exact, formulation_version F-0.10. Committed switch state: reserves on.
The fixtures of section 10 (T9a_lf, T9e_k, T9i_r, T9j) are NOT committed directories; `spec(name)` builds them for the tests.
T9f (`reserves.online_proxy`, G9-12) is in PROXY_SPECS, judged by tests/test_g9_12_online_proxy.py; `min_load` fills `min_load_frac`.
"""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
PROV_COLS = "source_id,vintage,retrieved,method,basis,confidence"
PROV = "toy_spec,F-0.10,2026-12-25,assumed,docs/formulation.md section 10 T9; docs/gates/gate-9.md section 4,low"
W1 = 365 / 3
COMMITTED = ["T9a", "T9b", "T9c", "T9d", "T9e", "T9f", "T9g", "T9h", "T9i"]
RESERVE_TABLES = ["reserve_products", "reserve_areas", "reserve_requirements", "reserve_requirements_meta",
                  "reserve_eligibility", "ordc_curve"]


def _th(rid, mc, k0=100, cfix=None):
    return dict(id=rid, type="TH", status="candidate" if cfix else "existing", k0=0 if cfix else k0, mc=mc, cfix=cfix)


def _sto(rid, p, e):
    return dict(id=rid, type="ST", status="existing", k0=p, e0=e, mc=None, cfix=None)


A, B = _th("A", 20), _th("B", 50)
# periods: [(period_id, weight_blocks, [72 loads])]; products: [(id, tau_min, sigma_h, nests_into)]
# req: {product: (load_frac, requirement_mw, [(width_req_frac, penalty)])}; elig: {(resource, product): ramp_frac_min}
FLAT = lambda v: [("p1", W1, [v] * 72)]
_SPIN = [("spin", 10, 1, "")]


def _blocks(values, n):
    return [("p1", W1, [v for v in values for _ in range(n)])]


_T9a = dict(desc="opportunity cost", periods=FLAT(90), resources=[A, B], products=_SPIN,
            req={"spin": (0, 20, [(1, 1000)])}, elig={("A", "spin"): 1}, switches={})
_T9b = dict(desc="ORDC steps", periods=_blocks([150, 175, 190, 205], 18), resources=[A, B], products=_SPIN,
            req={"spin": (0, 20, [(0.5, 300), (1.0, 850)])}, elig={("A", "spin"): 1, ("B", "spin"): 1}, switches={})
_T9c = dict(desc="nesting: sync counts toward primary", periods=_blocks([80, 88, 95], 24), resources=[B],
            products=[("sync", 10, 1, "primary"), ("primary", 10, 1, "")],
            req={"sync": (0, 10, [(1, 850)]), "primary": (0, 15, [(1, 850)])},
            elig={("B", "sync"): 1, ("B", "primary"): 1}, switches={})
_T9d = dict(desc="storage holds reserve", periods=FLAT(90), resources=[A, B, _sto("sto", 15, 15)], products=_SPIN,
            req={"spin": (0, 30, [(1, 1000)])}, elig={("A", "spin"): 1, ("sto", "spin"): 1}, switches={})
_E_PERIODS = [("p1", 1.0, [110] * 5 + [100] * 40 + [80] * 27), ("p2", (8760 - 72) / 72, [80] * 72)]
_T9e = dict(desc="expansion with reserves", periods=_E_PERIODS, resources=[_th("Peaker", 50, cfix=60000)],
            products=_SPIN, req={"spin": (0, 20, [(1, 1000)])}, elig={("Peaker", "spin"): 1}, switches={})
_T9g = dict(desc="cumulative ramp", periods=FLAT(50), resources=[A], products=[("reg", 5, 1, ""), ("spin", 10, 1, "")],
            req={"reg": (0, 4, [(1, 500)]), "spin": (0, 8, [(1, 500)])},
            elig={("A", "reg"): 0.01, ("A", "spin"): 0.01}, switches={})
_T9h = dict(_T9e, desc="reserves with ra.prm", switches={"ra.prm": "on"}, prm=115)
_T9i = dict(_T9b, desc="T9b over two identical years", years=[2025, 2026], load_factor=[1.0, 1.0], rho=0.0)

SPECS = {"T9a": _T9a, "T9b": _T9b, "T9c": _T9c, "T9d": _T9d, "T9e": _T9e, "T9g": _T9g, "T9h": _T9h, "T9i": _T9i,
         # fixtures of formulation 10 T9
         "T9a_lf": dict(_T9a, desc="load-fraction requirement under load growth", req={"spin": (0.2, 0, [(1, 1000)])},
                        years=[2025, 2026], load_factor=[1.0, 1.1], rho=0.0),
         "T9e_k": dict(_T9e, desc="step edge", resources=[_th("Peaker", 50, cfix=44000)]),
         "T9i_r": dict(_T9i, desc="T9i discounted", rho=0.07),
         "T9j_b": dict(_T9b, desc="inert: zero requirement", req={"spin": (0, 0, [(0.5, 300), (1.0, 850)])})}


# formulation 7.3.13: kept apart from SPECS, which the G9-4 tests run in full. A is not eligible, so its min_load_frac stays blank
PROXY_SPECS = {"T9f": dict(desc="online proxy", periods=FLAT(80), resources=[A, _th("B", 50, k0=50)], products=_SPIN,
                           req={"spin": (0, 15, [(1, 1000)])}, elig={("B", "spin"): 1}, min_load={"B": 0.4},
                           switches={"reserves.online_proxy": "on"})}


def spec(name: str) -> dict:
    return copy.deepcopy((SPECS | PROXY_SPECS)[name])


def tables(s: dict, reserves: bool = True) -> dict[str, str]:
    res, years = s["resources"], s.get("years", [2025])
    n = lambda x: "" if x is None else repr(x) if isinstance(x, float) else str(x)
    out = {
        "periods": "period_id,weight_blocks,rep_kind,days_represented\n" + "".join(
            f"{p},{w!r},single,{3 * w!r}\n" for p, w, _ in s["periods"]),
        "zones": f"zone_id,name,rto,{PROV_COLS}\nA,toy zone A,PJM,{PROV}\n",
        "load": "zone,period_id,t,demand_mw\n" + "".join(
            f"A,{p},{t},{float(d)}\n" for p, _, loads in s["periods"] for t, d in enumerate(loads, 1)),
        "load_meta": f"zone,net_of_btm,year,{PROV_COLS}\nA,False,2025,{PROV}\n",
        "finance": f"finance_class,mode,wacc_real_frac,pff,{PROV_COLS}\ntoy_simple,simple_crf,0.07,1,{PROV}\n",
    }
    prm = "prm" in s
    cols = ["resource_id", "zone", "type", "tech", "status", "k0_mw", "xmax_mw", "mc_override_usd_mwh",
            "cfix_override_usd_mw_yr", "dollar_year"]
    if any(r["type"] == "ST" for r in res):
        cols += ["e0_mwh", "xmax_mwh", "vom_usd_mwh", "eta_c_frac", "eta_d_frac", "selfdis_frac_h", "long_duration"]
    if prm:
        cols += ["elcc_class"]
    lines = []
    for r in res:
        row = dict(resource_id=r["id"], zone="A", type=r["type"], tech=r["id"], status=r["status"], k0_mw=r["k0"],
                   xmax_mw="inf" if r["status"] == "candidate" else 0, mc_override_usd_mwh=n(r["mc"]),
                   cfix_override_usd_mw_yr=n(r["cfix"]), dollar_year=2024, elcc_class=r["id"])
        if r["type"] == "ST":
            row.update(e0_mwh=r["e0"], xmax_mwh=0, vom_usd_mwh=0, eta_c_frac=0.9, eta_d_frac=0.9, selfdis_frac_h=0,
                       long_duration="False")
        lines.append(",".join(str(row.get(c, "")) for c in cols))
    out["resources"] = ",".join(cols) + f",{PROV_COLS}\n" + "".join(f"{x},{PROV}\n" for x in lines)
    if prm:
        out["elcc"] = f"class,year,elcc_frac,{PROV_COLS}\n" + "".join(f"{r['id']},{y},1,{PROV}\n" for r in res for y in years)
        out["ra_requirement"] = f"year,peak_mw,irm_frac,pool_ucap_frac,area,{PROV_COLS}\n" + "".join(
            f"{y},{s['prm']},0,1,system,{PROV}\n" for y in years)
    if "years" in s:
        out["existing_by_year"] = f"resource_id,year,k0_mw,e0_mwh,{PROV_COLS}\n" + "".join(
            f"{r['id']},{y},{r['k0']},,{PROV}\n" for r in res for y in years)
        out["load_by_year"] = f"zone,year,load_factor,{PROV_COLS}\n" + "".join(
            f"A,{y},{f},{PROV}\n" for y, f in zip(years, s["load_factor"]))
        out["fuel_by_year"] = f"fuel_hub,year,price_factor,{PROV_COLS}\n"
        out["candidate_by_vintage"] = (
            "resource_id,build_year,capex_usd_mw,capex_usd_mwh,fom_usd_mw_yr,fom_usd_mwh_yr,cfix_override_usd_mw_yr,"
            f"cfix_e_override_usd_mwh_yr,xmax_mw,xmax_mwh,dollar_year,{PROV_COLS}\n")
    if reserves:
        out["reserve_products"] = f"product_id,direction,response_time_min,sustain_h,nests_into,{PROV_COLS}\n" + "".join(
            f"{k},up,{tau},{sig},{nest},{PROV}\n" for k, tau, sig, nest in s["products"])
        out["reserve_areas"] = f"reserve_area,zone,{PROV_COLS}\nar,A,{PROV}\n"
        out["reserve_requirements"] = "product_id,reserve_area,period_id,t,load_frac,requirement_mw\n" + "".join(
            f"{k},ar,{p},{t},{s['req'][k][0]},{s['req'][k][1]}\n" for k, *_ in s["products"]
            for p, _, loads in s["periods"] for t in range(1, len(loads) + 1))
        out["reserve_requirements_meta"] = f"product_id,reserve_area,load_frac,{PROV_COLS}\n" + "".join(
            f"{k},ar,{s['req'][k][0]},{PROV}\n" for k, *_ in s["products"])
        out["reserve_eligibility"] = f"resource_id,product_id,eligible,ramp_frac_min,min_load_frac,{PROV_COLS}\n" + "".join(
            f"{r['id']},{k},{int((r['id'], k) in s['elig'])},{s['elig'].get((r['id'], k), '')},{s.get('min_load', {}).get(r['id'], '')},{PROV}\n"
            for r in res for k, *_ in s["products"])
        out["ordc_curve"] = ("curve_id,product_id,reserve_area,step_s,width_req_frac,penalty_usd_mwh,unbounded,dollar_year,"
                             f"{PROV_COLS}\n") + "".join(
            f"toy,{k},ar,{i},{a},{p},{int(i == len(s['req'][k][2]))},2024,{PROV}\n" for k, *_ in s["products"]
            for i, (a, p) in enumerate(s["req"][k][2], 1))
    return out


def manifest(case_id: str, s: dict, files: dict[str, str], version: str = "F-0.10", switch: str | None = "on",
             common_prefix: str = "../../data/common") -> str:
    sw = dict(s["switches"])
    if "years" in s:
        sw = {"my.mode": "multi", "my.years": s["years"], "my.tail_years": 1, "my.discount_rate": s["rho"], **sw}
    if switch is not None:
        sw["reserves.enabled"] = switch
        if switch in ("on", True):
            sw["reserves.tiebreak_eps"] = 0          # the closed forms are defined without a tie-break cost (7.3.16 B.7)
    pin = lambda b: hashlib.sha256(b).hexdigest()
    cfg = {
        "case_id": case_id, "description": f"{case_id} {s['desc']} (formulation 10, T9)", "schema_version": "S-0.1",
        "formulation_version": version, "base_dollar_year": 2024, "model_year": 2025, "dt_h": 1.0, "voll_usd_mwh": 10000,
        "voll_dollar_year": 2024, "finance_default": "toy_simple", "audit_profile": "exact", "seed": 0,
        "solver": {"name": "highs"}, "switches": sw,
        "tables": {**{t: {"file": f"{t}.csv", "sha256": pin(x.encode())} for t, x in files.items()},
                   **{t: {"file": f"{common_prefix}/{t}.csv", "sha256": pin((REPO / "data" / "common" / f"{t}.csv").read_bytes())}
                      for t in ("deflator", "sources")}},
    }
    return yaml.safe_dump(cfg, sort_keys=False, width=200)


def render(name: str) -> dict[str, bytes]:
    """File name -> bytes of a committed toy case directory."""
    s = spec(name)
    files = tables(s)
    return {**{f"{t}.csv": x.encode() for t, x in files.items()}, "case.yaml": manifest(name, s, files).encode()}


def write(s: dict, cd: Path, case_id: str = "toy", version: str = "F-0.10", switch: str | None = "on",
          reserves: bool = True) -> Path:
    """Stage a toy (or an edited spec) as a case directory anywhere."""
    cd.mkdir(parents=True)
    files = tables(s, reserves)
    for t, x in files.items():
        (cd / f"{t}.csv").write_text(x)
    (cd / "case.yaml").write_text(manifest(case_id, s, files, version, switch, str(REPO / "data" / "common")))
    return cd


if __name__ == "__main__":
    for name in COMMITTED:
        d = REPO / "cases" / name
        d.mkdir(exist_ok=True)
        for f, b in render(name).items():
            (d / f).write_bytes(b)
