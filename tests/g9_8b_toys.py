"""Generator and independent reference LP for the F-0.10 amendment 2 tests (formulation 7.3.16, 10 T9k-T9n; G9-8b, verifier).

Usage: python tests/g9_8b_toys.py    (rewrites cases/T9k, T9l, T9m, T9n; tests/test_g9_8b_amendment2.py checks that the committed
                                      directories equal this generator's output byte for byte)

Everything here is written from the spec text only and imports nothing from `capex`. Conventions of section 10 T9: zone A, one
period of 72 h, D_y = 365, VOLL 10,000, MC by `mc_override`, tau 10 min, sigma 1 h, provenance assumed / low, audit exact.
`RefLP` is a plain highspy model (unscaled, one row and column per hour) of formulation 2.2, 7.3.5, 7.3.6, 7.3.16 A-C.
"""
from __future__ import annotations

import copy
import hashlib
import math
from pathlib import Path

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[1]
PROV_COLS = "source_id,vintage,retrieved,method,basis,confidence"
PROV = "toy_spec,F-0.10,2026-12-26,assumed,docs/formulation.md section 10 T9k-T9n; section 7.3.16,low"
W1 = 365 / 3
VOLL = 10_000.0
COMMITTED = ["T9k", "T9l", "T9m", "T9n"]
EPS_DEFAULT = 0.01                                                    # 7.3.16 B
SPIN = [("spin", 10, 1, "")]


def th(rid, mc, k0=100, tech=None, **kw):
    return dict(resource_id=rid, zone="A", type="TH", tech=tech or rid, status="existing", k0_mw=k0, xmax_mw=0,
                mc_override_usd_mwh=mc, dollar_year=2024, **kw)


def cand(rid, mc, cfix, xmax="inf", tech=None, **kw):
    return dict(th(rid, mc, 0, tech), status="candidate", xmax_mw=xmax, cfix_override_usd_mw_yr=cfix, **kw)


def vre(rid, k0, tech=None, **kw):
    return dict(th(rid, 0, k0, tech), type="VRE", **kw)


def sto(rid, p, e, tech=None, **kw):
    return dict(resource_id=rid, zone="A", type="ST", tech=tech or rid, status="existing", k0_mw=p, xmax_mw=0, e0_mwh=e,
                xmax_mwh=0, vom_usd_mwh=0, eta_c_frac=0.9, eta_d_frac=0.9, selfdis_frac_h=0, long_duration="False",
                dollar_year=2024, **kw)


def blocks(values, n, w=W1):
    return [("p1", w, [float(v) for v in values for _ in range(n)])]


_a = lambda i, mc=20: th(f"a{i}", mc, tech="a")
_T9l = dict(desc="pooling with reserves", periods=blocks([180], 72), resources=[_a(1), _a(2), th("b", 50)], products=SPIN,
            req={("spin", "ar"): (0, 30, [(1, 1000)])}, elig={("a1", "spin"): 1, ("a2", "spin"): 1},
            switches={"reserves.enabled": "on", "reserves.tiebreak_eps": 0})
SPECS = {
    "T9k": dict(desc="pooling identity, reserves off", periods=blocks([250, 320, 450], 24),
                resources=[_a(1), _a(2), _a(3), _a(4, 20.01), th("b", 50)], switches={}),
    "T9l": _T9l,
    "T9m": dict(desc="graded tie-break cost", periods=blocks([150, 250, 290], 24),
                resources=[th("c1", 20), th("c2", 22), th("c3", 24)], products=SPIN,
                req={("spin", "ar"): (0, 20, [(0.5, 300), (1.0, 850)])}, elig={(c, "spin"): 1 for c in ("c1", "c2", "c3")},
                switches={"reserves.enabled": "on"}),
    "T9n": dict(_T9l, desc="ramp limit as a column bound", periods=blocks([150], 72),
                elig={("a1", "spin"): 0.01, ("a2", "spin"): 0.01}),
}
# ---- fixtures (not committed): pools of other kinds, several products and areas
_DAY = [40.0] * 8 + [95.0] * 8 + [130.0] * 8
SPECS |= {
    # two identical 30 MW candidates: 50 MW built, above one member's limit and below the pool's 60 MW
    "cand_in": dict(desc="candidate pool, interior", periods=blocks([100, 60, 60], 24),
                    resources=[th("base", 20, 50), cand("k1", 50, 60_000, 30, "p"), cand("k2", 50, 60_000, 30, "p")], switches={}),
    # demand asks for 90 MW, the pool limit is 60 MW: at the summed X^max
    "cand_max": dict(desc="candidate pool at X^max", periods=blocks([140, 60, 60], 24),
                     resources=[th("base", 20, 50), cand("k1", 50, 60_000, 30, "p"), cand("k2", 50, 60_000, 30, "p")], switches={}),
    # T9e of section 10 with its Peaker split in two unlimited candidates (infinity stays infinity)
    "cand_res": dict(desc="T9e with a candidate pool", periods=[("p1", 1.0, [110.0] * 5 + [100.0] * 40 + [80.0] * 27),
                                                             ("p2", (8760 - 72) / 72, [80.0] * 72)],
                     resources=[cand("k1", 50, 60_000, tech="p"), cand("k2", 50, 60_000, tech="p")], products=SPIN,
                     req={("spin", "ar"): (0, 20, [(1, 1000)])}, elig={("k1", "spin"): 1, ("k2", "spin"): 1},
                     switches={"reserves.enabled": "on", "reserves.tiebreak_eps": 0}),
    # storage arbitrage and reserve; ramp 0.05 x 10 = half the power
    "sto_res": dict(desc="storage pool with reserves", periods=blocks(_DAY * 3, 1),
                    resources=[th("a", 20), th("b", 50, 60), sto("s1", 10, 30, "s"), sto("s2", 10, 30, "s"), sto("s3", 10, 30, "s")],
                    products=SPIN, req={("spin", "ar"): (0.1, 5, [(1, 700)])},
                    elig={("a", "spin"): 0.02, ("s1", "spin"): 0.05, ("s2", "spin"): 0.05, ("s3", "spin"): 0.05},
                    switches={"reserves.enabled": "on", "reserves.tiebreak_eps": 0}),
    "sto_cand": dict(desc="storage candidate pool", periods=blocks(([50] * 12 + [150] * 12) * 3, 1),
                     resources=[th("a", 20), th("b", 60)] + [
                         dict(sto(i, 0, 0, "s"), status="candidate", xmax_mw=8, xmax_mwh=40, cfix_override_usd_mw_yr=10_000,
                              cfix_e_override_usd_mwh_yr=1000) for i in ("s1", "s2")], switches={}),
    "vre_res": dict(desc="VRE pool with reserves", periods=blocks(_DAY * 3, 1),
                    resources=[th("a", 20, 80), th("b", 50, 60), vre("v1", 40, "v"), vre("v2", 40, "v")],
                    avail={v: ([0.0] * 6 + [0.5] * 6 + [0.875] * 6 + [0.1] * 6) * 3 for v in ("v1", "v2")},
                    products=SPIN, req={("spin", "ar"): (0.1, 5, [(1, 700)])},
                    elig={("a", "spin"): 1, ("v1", "spin"): 1, ("v2", "spin"): 1},
                    switches={"reserves.enabled": "on", "reserves.tiebreak_eps": 0}),
    # two products, two zones, one area each for `spin`, `reg` in A only; storage after generators in the grade order
    "multi": dict(desc="two products, two areas", periods=blocks(_DAY * 3, 1), zones={"A": 1.0, "B": 0.5},
                  resources=[sto("s", 15, 30), th("a", 20), th("b", 50), dict(th("d", 25, 60), zone="B"),
                             dict(th("e", 45, 60), zone="B")],
                  products=[("reg", 5, 1, ""), ("spin", 10, 1, "")], areas=[("aa", "A"), ("bb", "B")],
                  req={("reg", "aa"): (0, 6, [(1, 900)]), ("spin", "aa"): (0, 15, [(0.5, 300), (1, 850)]),
                       ("spin", "bb"): (0, 10, [(1, 850)])},
                  elig={(r, k): 0.02 for r in ("a", "b", "s") for k in ("reg", "spin")} | {("d", "spin"): 1, ("e", "spin"): 1},
                  switches={"reserves.enabled": "on"}),
    "years": dict(desc="existing pool with a by-year capacity", periods=blocks([150, 250, 390], 24),
                  resources=[_a(1), _a(2), th("b", 50, 200)], years=[2025, 2026], rho=0.07, load_factor=[1.0, 1.05],
                  k0_by_year={"a1": [100, 80], "a2": [100, 80], "b": [200, 200]}, switches={}),
}


def spec(name: str, **switches) -> dict:
    s = copy.deepcopy(SPECS[name])
    s["switches"].update({k.replace("__", "."): v for k, v in switches.items()})
    return s


def reserves_on(s: dict) -> bool:
    return s["switches"].get("reserves.enabled") == "on"


def areas(s: dict) -> list:
    return s.get("areas", [("ar", "A")])


# ================================================================ case directory
def _csv(rows: list[dict], cols: list[str], prov: bool = True) -> str:
    f = lambda v: "" if v is None else repr(v) if isinstance(v, float) else str(v)
    out = ",".join(cols) + (f",{PROV_COLS}" if prov else "") + "\n"
    for r in rows:
        p = r.get("_prov", PROV)
        out += ",".join(f(r.get(c)) for c in cols) + (f",{p}" if prov else "") + "\n"
    return out


def tables(s: dict) -> dict[str, str]:
    res, zones = s["resources"], s.get("zones", {"A": 1.0})
    ids = [r["resource_id"] for r in res]
    cols = list(dict.fromkeys(c for r in res for c in r if c != "_prov"))
    hours = [(p, t, d) for p, _, loads in s["periods"] for t, d in enumerate(loads, 1)]
    out = {
        "periods": _csv([dict(period_id=p, weight_blocks=w, rep_kind="single", days_represented=3 * w) for p, w, _ in s["periods"]],
                        ["period_id", "weight_blocks", "rep_kind", "days_represented"], False),
        "zones": _csv([dict(zone_id=z, name=f"toy zone {z}", rto="PJM") for z in zones], ["zone_id", "name", "rto"]),
        "load": _csv([dict(zone=z, period_id=p, t=t, demand_mw=float(d * f)) for z, f in zones.items() for p, t, d in hours],
                     ["zone", "period_id", "t", "demand_mw"], False),
        "load_meta": _csv([dict(zone=z, net_of_btm=False, year=2025) for z in zones], ["zone", "net_of_btm", "year"]),
        "finance": _csv([dict(finance_class=c, mode="simple_crf", wacc_real_frac=0.07, pff=1) for c in ("toy_simple", "toy_other")],
                        ["finance_class", "mode", "wacc_real_frac", "pff"]),
        "resources": _csv(res, cols),
    }
    if s.get("avail"):
        out["availability"] = _csv([dict(resource_id=r, period_id=p, t=t, availability_frac=a[i]) for r, a in s["avail"].items()
                                    for i, (p, t, _) in enumerate(hours)], ["resource_id", "period_id", "t", "availability_frac"], False)
        out["availability_meta"] = _csv([dict(resource_id=r, profile_year=2025) for r in s["avail"]],
                                        ["resource_id", "profile_year", "weather_year"])
    if "years" in s:
        ys = s["years"]
        out["existing_by_year"] = _csv([dict(resource_id=r["resource_id"], year=y, k0_mw=s["k0_by_year"].get(r["resource_id"], [0] * len(ys))[i])
                                        for r in res for i, y in enumerate(ys)],
                                       ["resource_id", "year", "k0_mw", "e0_mwh"])
        out["load_by_year"] = _csv([dict(zone=z, year=y, load_factor=f) for z in zones for y, f in zip(ys, s["load_factor"])],
                                   ["zone", "year", "load_factor"])
        out["fuel_by_year"] = _csv([], ["fuel_hub", "year", "price_factor"])
        out["candidate_by_vintage"] = _csv(s.get("by_vintage", []), [
            "resource_id", "build_year", "capex_usd_mw", "capex_usd_mwh", "fom_usd_mw_yr", "fom_usd_mwh_yr",
            "cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr", "xmax_mw", "xmax_mwh", "dollar_year"])
    if s.get("products"):
        out["reserve_products"] = _csv([dict(product_id=k, direction="up", response_time_min=tau, sustain_h=sg, nests_into=nest)
                                        for k, tau, sg, nest in s["products"]],
                                       ["product_id", "direction", "response_time_min", "sustain_h", "nests_into"])
        out["reserve_areas"] = _csv([dict(reserve_area=a, zone=z) for a, z in areas(s)], ["reserve_area", "zone"])
        out["reserve_requirements"] = _csv([dict(product_id=k, reserve_area=a, period_id=p, t=t, load_frac=f, requirement_mw=m)
                                            for (k, a), (f, m, _) in s["req"].items() for p, t, _ in hours],
                                           ["product_id", "reserve_area", "period_id", "t", "load_frac", "requirement_mw"], False)
        out["reserve_requirements_meta"] = _csv([dict(product_id=k, reserve_area=a, load_frac=f) for (k, a), (f, _, _) in s["req"].items()],
                                                ["product_id", "reserve_area", "load_frac"])
        out["reserve_eligibility"] = _csv([dict(resource_id=r, product_id=k, eligible=int((r, k) in s["elig"]),
                                                ramp_frac_min=s["elig"].get((r, k))) for r in ids for k, *_ in s["products"]],
                                          ["resource_id", "product_id", "eligible", "ramp_frac_min", "min_load_frac"])
        out["ordc_curve"] = _csv([dict(curve_id="toy", product_id=k, reserve_area=a, step_s=i, width_req_frac=wd, penalty_usd_mwh=p,
                                       unbounded=int(i == len(st)), dollar_year=2024)
                                  for (k, a), (_, _, st) in s["req"].items() for i, (wd, p) in enumerate(st, 1)],
                                 ["curve_id", "product_id", "reserve_area", "step_s", "width_req_frac", "penalty_usd_mwh", "unbounded",
                                  "dollar_year"])
    return out


def manifest(case_id: str, s: dict, files: dict[str, str], version: str = "F-0.10", common: str = "../../data/common") -> str:
    sw = dict(s["switches"])
    if "years" in s:
        sw = {"my.mode": "multi", "my.years": s["years"], "my.tail_years": 1, "my.discount_rate": s["rho"], **sw}
    pin = lambda b: hashlib.sha256(b).hexdigest()
    cfg = {
        "case_id": case_id, "description": f"{case_id} {s['desc']} (formulation 7.3.16, 10 T9)", "schema_version": "S-0.1",
        "formulation_version": version, "base_dollar_year": 2024, "model_year": 2025, "dt_h": 1.0, "voll_usd_mwh": 10000,
        "voll_dollar_year": 2024, "finance_default": "toy_simple", "audit_profile": "exact", "seed": 0,
        "solver": {"name": "highs"}, "switches": sw,
        "tables": {**{t: {"file": f"{t}.csv", "sha256": pin(x.encode())} for t, x in files.items()},
                   **{t: {"file": f"{common}/{t}.csv", "sha256": pin((REPO / "data" / "common" / f"{t}.csv").read_bytes())}
                      for t in ("deflator", "sources")}},
    }
    if "tolerances" in s:
        cfg["tolerances"] = s["tolerances"]
    return yaml.safe_dump(cfg, sort_keys=False, width=200)


def render(name: str) -> dict[str, bytes]:
    s = spec(name)
    files = tables(s)
    return {**{f"{t}.csv": x.encode() for t, x in files.items()}, "case.yaml": manifest(name, s, files).encode()}


def write(s: dict, cd: Path, version: str = "F-0.10", case_id: str = "toy") -> Path:
    cd.mkdir(parents=True)
    files = tables(s)
    for t, x in files.items():
        (cd / f"{t}.csv").write_text(x)
    (cd / "case.yaml").write_text(manifest(case_id, s, files, version, str(REPO / "data" / "common")))
    return cd


# ================================================================ own partition and pooling (7.3.16 A.2, A.3)
SUMMED = ("k0_mw", "e0_mwh", "xmax_mw", "xmax_mwh")


def _val(v):
    """Parsed value: numbers as 64-bit floats, blank equals blank, everything else as text."""
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return str(v)


def identity_key(s: dict, r: dict):
    rid = r["resource_id"]
    cols = sorted({c for x in s["resources"] for c in x if c not in ("resource_id", "_prov") and not c.startswith("x_")})
    key = [tuple(_val(r.get(c)) for c in cols), tuple(s.get("avail", {}).get(rid, ()))]
    if "years" in s:
        key.append(tuple(s["k0_by_year"].get(rid, ())))
        key.append(tuple(tuple(_val(v) for c, v in sorted(row.items()) if c != "resource_id")
                         for row in s.get("by_vintage", []) if row["resource_id"] == rid))
    if reserves_on(s):
        key.append(tuple(_val(s["elig"].get((rid, k))) for k, *_ in s["products"]))
    return tuple(key)


def partition(s: dict) -> dict[str, list[str]]:
    """LP resource id -> member ids, in resource order; pools named `<first member>__x<n>`."""
    groups: dict = {}
    for r in s["resources"]:
        groups.setdefault(identity_key(s, r), []).append(r["resource_id"])
    return {(m[0] if len(m) == 1 else f"{m[0]}__x{len(m)}"): m for m in groups.values()}


def pooled(s: dict) -> dict:
    """The case with every class of identical resources replaced by its pool."""
    p, by = copy.deepcopy(s), {r["resource_id"]: r for r in s["resources"]}
    p["resources"], p["elig"], p["avail"], p["k0_by_year"] = [], {}, {}, {}
    for pid, mem in partition(s).items():
        r = dict(by[mem[0]], resource_id=pid)
        for c in SUMMED:
            if r.get(c) not in (None, ""):
                r[c] = sum(float(by[m][c]) for m in mem)
        p["resources"].append(r)
        p["elig"].update({(pid, k): v for (m, k), v in s.get("elig", {}).items() if m == mem[0]})
        if mem[0] in s.get("avail", {}):
            p["avail"][pid] = s["avail"][mem[0]]
        if "k0_by_year" in s:
            p["k0_by_year"][pid] = [sum(v) for v in zip(*(s["k0_by_year"][m] for m in mem))]
    if "years" not in s:
        p.pop("k0_by_year")
    return p


# ================================================================ grades (7.3.16 B.2)
def nesting(s: dict) -> dict[str, set]:
    """k' -> products its award counts toward (transitive closure, itself included)."""
    direct = {k: {x for x in nest.split(";") if x} for k, _, _, nest in s["products"]}
    out = {}
    for k in direct:
        seen, todo = {k}, list(direct[k])
        while todo:
            j = todo.pop()
            if j not in seen:
                seen.add(j)
                todo += direct[j]
        out[k] = seen
    return out


def pairs(s: dict) -> list[tuple[str, str]]:
    zone = {r["resource_id"]: r["zone"] for r in s["resources"]}
    order = [r["resource_id"] for r in s["resources"] if r["type"] != "ST"] + [r["resource_id"] for r in s["resources"] if r["type"] == "ST"]
    return [(r, k) for r in order for k, *_ in s["products"] if (r, k) in s["elig"] and area_of(s, k, zone[r])]


def area_of(s: dict, k: str, z: str) -> str | None:
    return next((a for a, zz in areas(s) if zz == z and (k, a) in s["req"]), None)


def grades(s: dict, eps0: float) -> dict[tuple[str, str], float]:
    zone, prods = {r["resource_id"]: r["zone"] for r in s["resources"]}, [k for k, *_ in s["products"]]
    out = {}
    for k in prods:
        for a, _ in dict(areas(s)).items():
            lst = [r for r, kk in pairs(s) if kk == k and area_of(s, k, zone[r]) == a]
            for n, r in enumerate(lst):
                out[(r, k)] = eps0 * (1 + 0.5 * (n + prods.index(k) / len(prods)) / len(lst))
    return out


# ================================================================ reference LP
class RefLP:
    """LP of a toy spec as given (pool it first with `pooled` if wanted). Names: columns (label, id, hour), rows alike, with
    hour = (year or None, period, t). Switches default to the spec's own; `uniform` and `ramp_k0` seed M45 and M46."""

    def __init__(self, s: dict, eps0: float | None = None, ramp_form: str | None = None, uniform: bool = False,
                 ramp_k0: dict | None = None):
        self.s, self.cost, self.lo, self.hi, self.cols = s, [], [], [], {}
        self.rows, self.rlo, self.rhi, self.terms = {}, [], [], []
        sw = s["switches"]
        on = reserves_on(s)
        eps0 = (sw.get("reserves.tiebreak_eps", EPS_DEFAULT) if eps0 is None else eps0) if on else 0
        ramp_form = ramp_form or sw.get("reserves.ramp_form", "bound")
        years = s.get("years", [None])
        zones = s.get("zones", {"A": 1.0})
        res, num = s["resources"], lambda r, c: float(r.get(c) or 0)
        gens, stos = [r for r in res if r["type"] != "ST"], [r for r in res if r["type"] == "ST"]
        self.eps = ({p: eps0 for p in pairs(s)} if uniform else grades(s, eps0)) if on else {}
        self.z0 = sum((1 + s.get("rho", 0)) ** -i * num(r, "fom_usd_mw_yr") * num(r, "k0_mw") for r in res for i in range(len(years)))
        self.w, self.lam_rows, self.short, hidx = {}, {}, {}, 0
        cand_ = {r["resource_id"] for r in res if r["status"] == "candidate"}
        for r in res:
            i = r["resource_id"]
            if i in cand_ and r["type"] != "ST":
                self.col(("x", i, None), 0, num(r, "xmax_mw"), num(r, "cfix_override_usd_mw_yr"))
            elif i in cand_:
                self.col(("xP", i, None), 0, num(r, "xmax_mw"), num(r, "cfix_override_usd_mw_yr"))
                self.col(("xE", i, None), 0, num(r, "xmax_mwh"), num(r, "cfix_e_override_usd_mwh_yr"))
        prods = s.get("products", []) if on else []
        tau, sig = {k: t for k, t, _, _ in prods}, {k: g for k, _, g, _ in prods}
        nest, inf = nesting(s) if on else {}, math.inf
        for iy, y in enumerate(years):
            omega = (1 + s.get("rho", 0)) ** -iy
            k0 = {r["resource_id"]: (s["k0_by_year"][r["resource_id"]][iy] if y else num(r, "k0_mw")) for r in res}
            n0 = 0
            for p, wp, loads in s["periods"]:
                hs = [(y, p, t) for t in range(1, len(loads) + 1)]
                for t, h in enumerate(hs):
                    w = self.w[h] = omega * wp
                    dem = {z: loads[t] * f * (s["load_factor"][iy] if y else 1) for z, f in zones.items()}
                    bal = {z: [] for z in zones}
                    for r in gens:
                        i = r["resource_id"]
                        c = self.col(("g", i, h), 0, inf, w * num(r, "mc_override_usd_mwh"))
                        bal[r["zone"]].append((c, 1.0))
                        a = s.get("avail", {}).get(i)
                        a = a[n0 + t] if a else 1.0
                        mine = [k for k in tau if (i, k) in self.eps]
                        q = {k: self.col(("res_q", (i, k), h), 0, inf, w * self.eps[(i, k)]) for k in mine}
                        cap = [(self.cols[("x", i, None)], -a)] if i in cand_ else []
                        self.row(("res_head" if mine else "gen_max", i, h), [(c, 1.0)] + [(j, 1.0) for j in q.values()] + cap,
                                 -inf, a * k0[i])
                        self.ramp(i, q, tau, 1, k0[i] if ramp_k0 is None else ramp_k0.get(i, k0[i]), "x" if i in cand_ else None,
                                  h, ramp_form)
                    for r in stos:
                        i, eta = r["resource_id"], num(r, "eta_d_frac")
                        c, d, e = (self.col((n, i, h), 0, inf, cc) for n, cc in (("ch", 0), ("dis", w * num(r, "vom_usd_mwh")), ("soc", 0)))
                        bal[r["zone"]] += [(d, 1.0), (c, -1.0)]
                        xp = [(self.cols[("xP", i, None)], -1.0)] if i in cand_ else []
                        xe = [(self.cols[("xE", i, None)], -1.0)] if i in cand_ else []
                        self.row(("st_pwr", i, h), [(c, 1.0), (d, 1.0)] + xp, -inf, k0[i])
                        self.row(("st_emax", i, h), [(e, 1.0)] + xe, -inf, num(r, "e0_mwh"))
                        mine = [k for k in tau if (i, k) in self.eps]
                        q = {k: self.col(("res_q", (i, k), h), 0, inf, w * self.eps[(i, k)]) for k in mine}
                        if mine:
                            self.row(("res_st_head", i, h), [(d, 1.0), (c, -1.0)] + [(j, 1.0) for j in q.values()] + xp, -inf, k0[i])
                            self.row(("res_st_soc", i, h), [(j, sig[k] / eta) for k, j in q.items()] + [(e, -1.0)], -inf, 0)
                        self.ramp(i, q, tau, 2, k0[i], "xP" if i in cand_ else None, h, ramp_form)
                    for z in zones:
                        self.row(("bal", z, h), bal[z] + [(self.col(("use", z, h), 0, dem[z], w * VOLL), 1.0)], dem[z], dem[z])
                    zone = {r["resource_id"]: r["zone"] for r in res}
                    for (k, a), (f, m, steps) in (s["req"].items() if on else ()):
                        rr = f * sum(dem[z] for aa, z in areas(s) if aa == a) + m
                        inside = [z for aa, z in areas(s) if aa == a]
                        tt = [(self.cols[("res_q", pr, h)], 1.0) for pr in self.eps if k in nest[pr[1]] and zone[pr[0]] in inside]
                        for i, (wd, pen) in enumerate(steps, 1):
                            tt.append((self.col(("res_short", (k, a, i), h), 0, inf if i == len(steps) else wd * rr, w * pen), 1.0))
                        self.row(("res_req", (k, a), h), tt, sum(wd for wd, _ in steps) * rr, inf)
                for r in stos:                                                             # cyclic SOC
                    i, ec, ed = r["resource_id"], num(r, "eta_c_frac"), num(r, "eta_d_frac")
                    for t, h in enumerate(hs):
                        self.row(("st_soc", i, h), [(self.cols[("soc", i, h)], 1.0), (self.cols[("soc", i, hs[t - 1])], -(1 - num(r, "selfdis_frac_h"))),
                                                    (self.cols[("ch", i, h)], -ec), (self.cols[("dis", i, h)], 1 / ed)], 0, 0)
                n0 += len(loads)

    def ramp(self, i, q, tau, redundant, k0, xname, h, form):
        rr = {self.s["elig"][(i, k)] for k in q}
        for t in sorted({tau[k] for k in q}):
            r_ = next(iter(rr)) * t
            if r_ >= redundant:
                continue
            mem = [k for k in q if tau[k] <= t]
            first = next(k for k in q if tau[k] == t)
            if form == "bound" and len(mem) == 1 and xname is None:
                self.hi[q[first]] = r_ * k0
            else:
                self.row(("res_ramp", (i, first), h), [(q[k], 1.0) for k in mem] + ([(self.cols[(xname, i, None)], -r_)] if xname else []),
                         -math.inf, r_ * k0)

    def col(self, name, lo, hi, cost):
        assert name not in self.cols
        self.cols[name] = len(self.cost)
        self.cost.append(cost)
        self.lo.append(lo)
        self.hi.append(hi)
        return self.cols[name]

    def row(self, name, terms, lo, hi):
        assert name not in self.rows
        self.rows[name] = len(self.terms)
        self.terms.append(terms)
        self.rlo.append(lo)
        self.rhi.append(hi)

    def matrix(self):
        import scipy.sparse as sp
        i = [n for n, t in enumerate(self.terms) for _ in t]
        return sp.csr_matrix(([v for t in self.terms for _, v in t], (i, [c for t in self.terms for c, _ in t])),
                             shape=(len(self.terms), len(self.cost)))

    def solve(self, cost=None, extra=None):
        """Dual simplex with highspy. `extra` = (terms, lo, hi) adds one row (optimal-face probes)."""
        import highspy
        h = highspy.Highs()
        h.setOptionValue("output_flag", False)
        h.setOptionValue("solver", "simplex")
        h.setOptionValue("threads", 1)              # HiGHS keeps one thread pool per process; the product uses 1 as well
        h.setOptionValue("parallel", "off")
        for o in ("primal_feasibility_tolerance", "dual_feasibility_tolerance"):
            h.setOptionValue(o, 1e-9)
        terms, rlo, rhi = list(self.terms), list(self.rlo), list(self.rhi)
        if extra:
            terms.append(extra[0])
            rlo.append(extra[1])
            rhi.append(extra[2])
        lp = highspy.HighsLp()
        lp.num_col_, lp.num_row_ = len(self.cost), len(terms)
        cost = self.cost if cost is None else cost
        lp.col_cost_, lp.col_lower_, lp.col_upper_ = (np.array(v, float) for v in (cost, self.lo, self.hi))
        lp.row_lower_, lp.row_upper_ = np.array(rlo, float), np.array(rhi, float)
        lp.a_matrix_.format_ = highspy.MatrixFormat.kRowwise
        lp.a_matrix_.start_ = np.cumsum([0] + [len(t) for t in terms])
        lp.a_matrix_.index_ = np.array([c for t in terms for c, _ in t])
        lp.a_matrix_.value_ = np.array([v for t in terms for _, v in t], float)
        assert h.passModel(lp) == highspy.HighsStatus.kOk
        h.run()
        assert h.getModelStatus() == highspy.HighsModelStatus.kOptimal, h.getModelStatus()
        sol = h.getSolution()
        self.x, self.y, self.d = np.array(sol.col_value), np.array(sol.row_dual), np.array(sol.col_dual)
        self.obj = float(np.dot(cost, self.x))
        self.z = self.obj + self.z0
        return self

    # ---- readers (per hour, in hour order)
    def hours(self):
        return list(self.w)

    def prim(self, label, i):
        return np.array([self.x[self.cols[(label, i, h)]] for h in self.w])

    def price(self, z="A"):
        return np.array([self.y[self.rows[("bal", z, h)]] / w for h, w in self.w.items()])

    def lam(self, k="spin", a="ar"):
        return np.array([self.y[self.rows[("res_req", (k, a), h)]] / w for h, w in self.w.items()])

    def ztb(self):
        return sum(w * e * self.x[self.cols[("res_q", p, h)]] for p, e in self.eps.items() for h, w in self.w.items())

    def btb(self):
        """B^tb of 7.3.16 B.3."""
        eps0 = min(self.eps.values())
        return 1.5 * eps0 * sum(self.w[n[2]] * self.rlo[j] for n, j in self.rows.items() if n[0] == "res_req") - self.ztb()

    def ramp_rent(self, i, k):
        """rho^rr of a limit held by one award, from the row dual or the column's reduced cost (7.3.16 C)."""
        name = lambda h: ("res_ramp", (i, k), h)
        return np.array([max(0.0, -(self.y[self.rows[name(h)]] if name(h) in self.rows else self.d[self.cols[("res_q", (i, k), h)]])) / w
                         for h, w in self.w.items()])

    def face_range(self, terms):
        """(min, max) of a linear form over the optimal face (second LP: cost row fixed at Z*)."""
        self.solve()
        z, out = self.obj, []
        row = [(j, c) for j, c in enumerate(self.cost) if c]
        for sign in (1, -1):
            c = np.zeros(len(self.cost))
            for j, v in terms:
                c[j] = sign * v
            other = copy.copy(self).solve(cost=c, extra=(row, -math.inf, z * (1 + 1e-12)))
            out.append(sign * other.obj)
        return tuple(out)

    def certificate(self, x: dict, y: dict) -> dict:
        """Primal feasibility, dual feasibility and both objectives of a named primal/dual point in THIS LP (no solve)."""
        a = self.matrix()
        xv, yv = np.zeros(len(self.cost)), np.zeros(len(self.terms))
        for n, v in x.items():
            if n in self.cols:
                xv[self.cols[n]] = v
            else:
                assert abs(v) <= 1e-9, f"primal value {v} for {n}, which the reference LP does not have"
        for n, v in y.items():
            if n in self.rows:
                yv[self.rows[n]] = v
            else:
                assert abs(v) <= 1e-9, f"dual value {v} for {n}, which the reference LP does not have"
        lo, hi, rlo, rhi, c = (np.array(v, float) for v in (self.lo, self.hi, self.rlo, self.rhi, self.cost))
        act, viol = a @ xv, 0.0
        for v, l, u in ((xv, lo, hi), (act, rlo, rhi)):
            for b, sgn in ((l, 1), (u, -1)):
                f = np.isfinite(b)
                viol = max(viol, np.max(sgn * (b[f] - v[f]) / np.maximum(1, np.abs(b[f])), initial=0))
        d, dviol, dobj = c - a.T @ yv, 0.0, 0.0
        for v, l, u, size in ((d, lo, hi, np.maximum(1, np.abs(c))), (yv, rlo, rhi, np.maximum(1, np.abs(yv)))):
            for b, part in ((l, np.maximum(v, 0)), (u, np.minimum(v, 0))):
                f = np.isfinite(b)
                dobj += float(np.sum(part[f] * b[f]))
                dviol = max(dviol, np.max(np.abs(part[~f]) / size[~f], initial=0))
        return dict(primal=float(viol), dual=float(dviol), z_primal=float(c @ xv) + self.z0, z_dual=dobj + self.z0)


def solve(s: dict, **kw) -> RefLP:
    return RefLP(s, **kw).solve()


if __name__ == "__main__":
    for name in COMMITTED:
        d = REPO / "cases" / name
        d.mkdir(exist_ok=True)
        for f, b in render(name).items():
            (d / f).write_bytes(b)
