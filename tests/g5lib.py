"""Gate 5 verifier library (G5-4). Written from docs/gates/gate-5.md (sections 3, 5) and docs/formulation.md F-0.5
(sections 7.1, 7.2, 8 hook 13) only. Nothing here derives an expected value from capex model code.

* T5 toys: `write_toy` builds the seasonal-storage toy family (122 blocks, one zone, demand 100 MW, wind, gas, linked storage)
  as an F-0.5 case directory; `chrono` is the INDEPENDENT route: a chronological 8784-h LP via scipy.optimize.linprog(highs).
* T6 helpers: `stage_t6` (temp copy of cases/T6_* with F-0.5 + ts.* switches), independent re-derivation of the forced-period
  rules (7.1.3), feature space for the remainder rule (7.1.2), rescale factors (7.1.6), block calendar (7.1.1, 7.1.10 C3/C4).
* PDC reference code (7.1.10 C1/C2): exact W1 by step-function merge, left-continuous weighted quantile, trimmed W1, envelopes.
* `capex_pdc` / `capex_scoreboard` are the ONLY places that name the not-yet-written `capex.scoreboard` API (SPEC-GAP-1: the
  formulation names no function signature for it); the G5-6 builder or the verifier adjusts these two adapters, nothing else.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import math
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.sparse as sp
import yaml
from scipy.optimize import linprog

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "cases"
COMMON = REPO / "data" / "common"

NB, HB = 122, 72                                      # RTS-style 2020: J = 122 blocks of 72 h
H = NB * HB                                           # 8784
P_W, P_B = 150.0, 50.0                                # wind MW in type-A / type-B blocks (K0 = 150, avail 1 or 1/3)
DEM, GAS_MW, GAS_MC, STO_MW = 100.0, 100.0, 50.0, 100.0
PROV = dict(source_id="toy_spec", vintage="F-0.5", retrieved="2026-11-28", method="assumed",
            basis="Gate 5 verifier fixture (G5-4)", confidence="low")

# the six gate-5.md section 3 toy values (T5a-d, T5f) the independent LP must reproduce
TABLE = {
    "T5a": dict(layout="blocked", e0=109_800.0, sigma=0.0, z=5_490_000.0, gas=109_800.0, re=50.0),
    "T5b": dict(layout="blocked", e0=1_800.0, sigma=0.0, z=10_890_000.0, gas=217_800.0),
    "T5c": dict(layout="alt", e0=1_800.0, sigma=0.0, z=5_490_000.0, gas=109_800.0, re=3_050.0),
    "T5f": dict(layout="blocked", e0=109_800.0, sigma=1e-4, z=6_017_174.77),
}
T5D_Z, T5D_GAS = 10_980_000.0, 219_600.0              # inter_period = off, every layout


# ===================================================================================== T5: layouts and the independent LP
def block_types(layout: str) -> np.ndarray:
    """0 = type A (wind 150 MW), 1 = type B (wind 50 MW). blocked: 1-61 A, 62-122 B; alt: A,B,A,B,... from block 1."""
    if layout == "blocked":
        return np.r_[np.zeros(61, int), np.ones(61, int)]
    if layout == "alt":
        return np.arange(NB) % 2
    raise ValueError(layout)


def avail_blocks(layout: str) -> np.ndarray:
    """(122, 72) availability fraction of the K0 = 150 MW wind (A: 1, B: 1/3)."""
    return np.repeat(np.where(block_types(layout) == 0, 1.0, 1.0 / 3.0)[:, None], HB, axis=1)


def chrono(avail_mw: np.ndarray, e0: float, sigma: float = 0.0, cyclic: str = "year", p_sto: float = STO_MW,
           demand: float = DEM) -> dict:
    """Independent chronological LP, all hours of the year: min 50 g s.t. g + w + d - c = D, e_t = (1-s) e_{t-1} + c - d,
    0 <= e <= E0, c,d <= P, 0 <= w <= avail, 0 <= g <= 100; eta = 1. `cyclic`: 'year' (e_0 = e_H) or 'block' (every 72-h
    block closes on its own start = storage with no transfer across periods). avail_mw: (n_blocks, 72) available wind MW."""
    a = np.asarray(avail_mw, float).ravel()
    n = a.size
    ix = np.arange(n)
    g, w, c, d, e = (k * n + ix for k in range(5))
    prev = ix - 1
    if cyclic == "year":
        prev[0] = n - 1
    else:
        starts = ix[ix % HB == 0]
        prev[starts] = starts + HB - 1
    rows = np.r_[ix, ix, ix, ix, n + ix, n + ix, n + ix, n + ix]
    cols = np.r_[g, w, d, c, e, e[prev], c, d]
    vals = np.r_[np.ones(n), np.ones(n), np.ones(n), -np.ones(n), np.ones(n), -(1 - sigma) * np.ones(n), -np.ones(n),
                 np.ones(n)]
    aeq = sp.csr_matrix((vals, (rows, cols)), shape=(2 * n, 5 * n))
    beq = np.r_[np.full(n, demand), np.zeros(n)]
    cost = np.zeros(5 * n)
    cost[g] = GAS_MC
    bounds = [(0, GAS_MW)] * n + [(0, x) for x in a] + [(0, p_sto)] * n + [(0, p_sto)] * n + [(0, e0)] * n
    r = linprog(cost, A_eq=aeq, b_eq=beq, bounds=bounds, method="highs")
    assert r.status == 0, r.message
    x = r.x
    return dict(z=float(r.fun), gas=float(x[g].sum()), cycles=float(x[d].sum() / e0) if e0 > 0 else 0.0,
                pi=np.asarray(r.eqlin.marginals[:n]), g=x[g], d=x[d], c=x[c], e=x[e])


_CACHE: dict = {}


def chrono_layout(layout: str, e0: float, sigma: float = 0.0, cyclic: str = "year") -> dict:
    key = (layout, e0, sigma, cyclic)
    if key not in _CACHE:
        _CACHE[key] = chrono(avail_blocks(layout) * 150.0, e0, sigma, cyclic)
    return _CACHE[key]


def energy_rent(layout: str, e0: float, sigma: float = 0.0) -> float:
    """R^E = -dZ/dE0 by a one-MWh finite difference of the independent LP (piecewise linear, interior slope)."""
    return chrono_layout(layout, e0, sigma)["z"] - chrono_layout(layout, e0 + 1.0, sigma)["z"]


# ===================================================================================== T5: case writer (F-0.5 toys)
def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_toy(dest: Path, avail: np.ndarray, e0: float, sigma: float = 0.0, switches: dict | None = None,
              dcpf: bool = False, k_wind: float = 150.0, long_duration: bool = True, case_id: str = "t5") -> Path:
    """One-zone (or 2-zone, `dcpf`: gas + wind + load at A, storage at B, 1000 MW line, uncongested) toy family of
    gate-5.md section 3: demand 100 MW every hour, VRE `wind` K0 = `k_wind` MW with availability `avail` (122, 72), MC 0;
    gas 100 MW, MC 50; storage P0 = 100 MW, E0 = `e0`, eta = 1, self-discharge `sigma`, VOM 0, long_duration; VOLL 10,000.
    122 `full_block` source periods of weight 1 (2020, D_y = 366). Declared formulation F-0.5."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    pids = [f"p{j + 1:03d}" for j in range(NB)]
    d0 = dt.date(2020, 1, 1)
    pd.DataFrame({"period_id": pids, "weight_blocks": 1.0, "rep_kind": "full_block", "days_represented": 3.0,
                  "source_start_date": [(d0 + dt.timedelta(days=3 * j)).isoformat() for j in range(NB)]}
                 ).to_csv(dest / "periods.csv", index=False)
    zones = ["A", "B"] if dcpf else ["A"]
    pd.DataFrame({"zone_id": zones, "name": [f"zone {z}" for z in zones], "rto": "PJM",
                  **{k: [v] * len(zones) for k, v in PROV.items()}}).to_csv(dest / "zones.csv", index=False)
    rows = [(z, p, t + 1, DEM if z == "A" else 0.0) for z in zones for p in pids for t in range(HB)]
    pd.DataFrame(rows, columns=["zone", "period_id", "t", "demand_mw"]).to_csv(dest / "load.csv", index=False)
    pd.DataFrame({"zone": zones, "net_of_btm": False, "year": 2020, **{k: [v] * len(zones) for k, v in PROV.items()}}
                 ).to_csv(dest / "load_meta.csv", index=False)
    pd.DataFrame([dict(finance_class="toy_simple", mode="simple_crf", wacc_real_frac=0.07, **PROV)]
                 ).to_csv(dest / "finance.csv", index=False)
    res = [dict(resource_id="wind", zone="A", type="VRE", tech="wind", status="existing", k0_mw=k_wind, xmax_mw=0.0,
                dollar_year=2024, mc_override_usd_mwh=0.0, **PROV),
           dict(resource_id="gas", zone="A", type="TH", tech="gas_ct", status="existing", k0_mw=GAS_MW, xmax_mw=0.0,
                dollar_year=2024, mc_override_usd_mwh=GAS_MC, **PROV),
           dict(resource_id="sto", zone="B" if dcpf else "A", type="ST", tech="battery", status="existing", k0_mw=STO_MW,
                xmax_mw=0.0, dollar_year=2024, e0_mwh=e0, xmax_mwh=0.0, vom_usd_mwh=0.0, eta_c_frac=1.0, eta_d_frac=1.0,
                selfdis_frac_h=sigma, long_duration=long_duration, **PROV)]
    pd.DataFrame(res).to_csv(dest / "resources.csv", index=False)
    av = np.asarray(avail, float)
    pd.DataFrame([("wind", pids[j], t + 1, float(av[j, t])) for j in range(NB) for t in range(HB)],
                 columns=["resource_id", "period_id", "t", "availability_frac"]).to_csv(dest / "availability.csv", index=False)
    tables = {n: {"file": f"{n}.csv"} for n in ("periods", "zones", "load", "load_meta", "resources", "finance", "availability")}
    tables["deflator"] = {"file": str(COMMON / "deflator.csv")}
    tables["sources"] = {"file": str(COMMON / "sources.csv")}
    sw = dict(switches or {})
    if dcpf:
        pd.DataFrame([dict(link_id="l1", zone_from="A", zone_to="B", ntc_fwd_mw=1000.0, ntc_rev_mw=1000.0,
                           reactance_pu=0.1, base_mva=100.0, **PROV)]).to_csv(dest / "links.csv", index=False)
        tables["links"] = {"file": "links.csv"}
        sw = {"tx.model": "dcpf", **sw}
    manifest = dict(case_id=case_id, description="Gate 5 verifier toy", schema_version="S-0.1", formulation_version="F-0.5",
                    base_dollar_year=2024, model_year=2020, dt_h=1.0, voll_usd_mwh=10000.0, voll_dollar_year=2024,
                    finance_default="toy_simple", seed=0, solver={"name": "highs"}, switches=sw, tables=tables)
    (dest / "case.yaml").write_text(yaml.safe_dump(manifest, sort_keys=False))
    return dest


def t5_switches(mode: str = "full_blocks", inter: str = "all", n: int | None = None) -> dict:
    sw = {"ts.mode": mode, "storage.inter_period": inter}
    if mode == "clustered":
        sw |= {"ts.n_periods": n, "ts.forced.peak_load": False, "ts.forced.peak_net_load": False,
               "ts.forced.min_vre": False, "ts.forced.max_fuel_price": False}
    return sw


def toy(dest, name: str, mode="full_blocks", inter="all", n=None, dcpf=False) -> Path:
    spec = TABLE[name]
    return write_toy(Path(dest), avail_blocks(spec["layout"]), spec["e0"], spec["sigma"], t5_switches(mode, inter, n),
                     dcpf=dcpf, case_id=name.lower())


def shape_avail() -> np.ndarray:
    """M14 toy: wind K0 = 300 MW, avail 2/3 (200 MW) in hours 1-36 of every block and 0 in hours 37-72 (intra-block arbitrage)."""
    a = np.zeros((NB, HB))
    a[:, :36] = 2.0 / 3.0
    return a


# ===================================================================================== T6: case staging and series
def stage_t6(tmp: Path, src: str, name: str, switches: dict | None = None, version: str = "F-0.5", edit=None) -> Path:
    """Copy cases/<src> to tmp/cases/<name> (data symlinked so '../../data/...' resolves), set formulation_version and
    `switches`; `edit(cd)` may rewrite CSVs (re-pinned afterwards). DECISIONS 66(3): T6_forced/_fuelconst/_calendar declare F-0.4."""
    dst = Path(tmp) / "cases" / name
    shutil.copytree(CASES / src, dst)
    if not (Path(tmp) / "data").exists():
        (Path(tmp) / "data").symlink_to(REPO / "data")
    cfg = yaml.safe_load((dst / "case.yaml").read_text())
    cfg["formulation_version"] = version
    cfg["switches"] = dict(switches or {})
    cfg["case_id"] = name
    (dst / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    if edit is not None:
        edit(dst)
    repin(dst)
    return dst


def repin(cd: Path) -> None:
    cfg = yaml.safe_load((cd / "case.yaml").read_text())
    for spec in cfg.get("tables", {}).values():
        f = spec.get("file", "")
        if "sha256" in spec and not f.startswith(".."):
            spec["sha256"] = _sha(cd / f)
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


def forced_off() -> dict:
    return {"ts.forced.peak_load": False, "ts.forced.peak_net_load": False, "ts.forced.min_vre": False,
            "ts.forced.max_fuel_price": False}


def block_slices(n_days: int):
    """Formulation 7.1.1: block j (1-based) = days 3j-2..3j; remainder block J+1 has 24 (n_days mod 3) hours."""
    J, r = divmod(n_days, 3)
    sl = {j: slice(72 * (j - 1), 72 * j) for j in range(1, J + 1)}
    if r:
        sl[J + 1] = slice(72 * J, 72 * J + 24 * r)
    return J, r, sl


def read_series(cd: Path) -> dict:
    """Flat hourly series of a (single-zone) T6 case from its CSVs, in source-period order (a `remainder` period contributes
    its truncated hours). Keys: load, wind, solar (availability fractions), gas (hourly $/MMBtu), gas_daily, n_days."""
    per = pd.read_csv(cd / "periods.csv")
    order = {p: i for i, p in enumerate(per["period_id"])}

    def flat(df, val, key=None):
        df = df if key is None else df[df[key[0]] == key[1]]
        df = df.assign(_o=df["period_id"].map(order)).sort_values(["_o", "t"])
        return df[val].to_numpy(float)
    ld = pd.read_csv(cd / "load.csv")
    av = pd.read_csv(cd / "availability.csv")
    fp = pd.read_csv(cd / "fuel_prices.csv")
    out = dict(load=flat(ld, "demand_mw"), wind=flat(av, "availability_frac", ("resource_id", "wind_1")),
               solar=flat(av, "availability_frac", ("resource_id", "solar_1")),
               gas=flat(fp, "price_usd_mmbtu", ("fuel_hub", "gas_hub")))
    out["n_days"] = len(out["load"]) // 24
    out["gas_daily"] = out["gas"][::24]
    return out


T6_K = dict(wind=500.0, solar=400.0)                  # K0 of wind_1, solar_1 in every T6 case (resources.csv)


def forced_rules(s: dict) -> dict[int, str]:
    """Independent re-derivation of formulation 7.1.3 (defaults: peak_load, peak_net_load, min_vre, max_fuel_price on) for a
    one-zone T6 series set; ties -> earliest block; reasons joined by '|' in the table order."""
    J, _, sl = block_slices(s["n_days"])
    D = s["load"]
    nl = D - T6_K["wind"] * s["wind"] - T6_K["solar"] * s["solar"]
    vre = T6_K["wind"] * s["wind"] + T6_K["solar"] * s["solar"]
    daily = s["gas_daily"]
    picks = [("peak_load", max(range(1, J + 1), key=lambda j: (D[sl[j]].max(), -j))),
             ("peak_net_load", max(range(1, J + 1), key=lambda j: (nl[sl[j]].max(), -j))),
             ("min_renewable", min(range(1, J + 1), key=lambda j: (vre[sl[j]].sum(), j)))]
    if daily.max() - daily.min() > 1e-9 * max(1.0, abs(daily.mean())):
        picks.append(("max_fuel_price", max(range(1, J + 1), key=lambda j: (daily[3 * (j - 1):3 * j].mean(), -j))))
    out: dict[int, list] = {}
    for reason, j in picks:
        out.setdefault(j, []).append(reason)
    return {j: "|".join(r) for j, r in sorted(out.items())}


def feature_matrix(s: dict, groups=("load", "wind", "solar", "net_load", "fuel")) -> tuple[np.ndarray, dict]:
    """Independent 7.1.2 feature space for ONE zone (zeta = 1), unit group weights: z-score per series over the J full blocks,
    coordinate (x-mu)/sd * sqrt(1/n_g) (n_g = 72 hourly, 3 fuel), constant series dropped. Returns X (J, F) and a dict with
    the (mu, sd) per column group plus the per-column layout for truncated (remainder) rows."""
    J, r, sl = block_slices(s["n_days"])
    nl = s["load"] - T6_K["wind"] * s["wind"] - T6_K["solar"] * s["solar"]
    ser = {"load": s["load"], "wind": s["wind"], "solar": s["solar"], "net_load": nl}
    cols, meta = [], {}
    for g in groups:
        if g == "fuel":
            v = s["gas_daily"][:3 * J].reshape(J, 3)
            ng = 3
        else:
            v = ser[g][:72 * J].reshape(J, 72)
            ng = 72
        mu, sd = v.mean(), v.std()
        if sd <= 1e-9 * max(1.0, abs(mu)):
            meta[g] = None
            continue
        meta[g] = (mu, sd, ng)
        cols.append((v - mu) / sd * math.sqrt(1.0 / ng))
    meta["_ser"], meta["_J"], meta["_r"] = ser, J, r
    return np.hstack(cols), meta


def remainder_coords(s: dict, meta: dict) -> np.ndarray:
    """Truncated feature coordinates of the remainder block (first h_r hours, first r_y fuel days), same scale factors."""
    J, r = meta["_J"], meta["_r"]
    out = []
    for g in ("load", "wind", "solar", "net_load", "fuel"):
        if meta.get(g) is None:
            continue
        mu, sd, ng = meta[g]
        v = s["gas_daily"][3 * J:3 * J + r] if g == "fuel" else meta["_ser"][g][72 * J:72 * J + 24 * r]
        out.append((v - mu) / sd * math.sqrt(1.0 / ng))
    return np.concatenate(out)


def truncated_rows(X: np.ndarray, meta: dict, s: dict) -> np.ndarray:
    """Each block's coordinates restricted to the remainder's hours/days (first 24 r hours, first r fuel days)."""
    r = meta["_r"]
    cols, off = [], 0
    for g in ("load", "wind", "solar", "net_load", "fuel"):
        if meta.get(g) is None:
            continue
        ng = meta[g][2]
        blk = X[:, off:off + ng]
        off += ng
        cols.append(blk[:, :r] if g == "fuel" else blk[:, :24 * r])
    return np.hstack(cols)


def block_of_date(date_str: str, year: int) -> int:
    return (dt.date.fromisoformat(date_str) - dt.date(year, 1, 1)).days // 3 + 1


# ===================================================================================== PDC reference code (7.1.10 C1-C2)
def wcdf(vals, w):
    v = np.asarray(vals, float)
    w = np.asarray(w, float)
    o = np.argsort(v, kind="stable")
    return v[o], np.cumsum(w[o]) / w.sum()


def wquantile(vals, w, u: float) -> float:
    """Left-continuous Q(u) = inf{x : F(x) >= u} of the weighted sample (no interpolation)."""
    v, cw = wcdf(vals, w)
    return float(v[min(np.searchsorted(cw, u, side="left"), len(v) - 1)])


def w1(vals_a, w_a, vals_b, w_b, lo: float = 0.0, hi: float = 1.0) -> float:
    """Exact int_lo^hi |Qa - Qb| du by merging the two step functions on the union of their breakpoints (no binning)."""
    va, ca = wcdf(vals_a, w_a)
    vb, cb = wcdf(vals_b, w_b)
    bp = np.unique(np.clip(np.r_[lo, hi, ca, cb], lo, hi))
    mid = (bp[:-1] + bp[1:]) / 2
    qa = va[np.minimum(np.searchsorted(ca, mid, side="left"), len(va) - 1)]
    qb = vb[np.minimum(np.searchsorted(cb, mid, side="left"), len(vb) - 1)]
    return math.fsum(np.abs(qa - qb) * np.diff(bp))


def pdc_ref(model_lo, model_mid, model_hi, w_model, ref, w_ref, degenerate: np.ndarray, trim: float = 0.95) -> dict:
    """The T6h metric set from independent code. `degenerate` flags sample points that are interval (midpoint) hours."""
    mean_ref = float(np.average(ref, weights=w_ref))
    out = dict(w1=w1(model_mid, w_model, ref, w_ref), w1_trim=w1(model_mid, w_model, ref, w_ref, 0.0, trim),
               w1_lo=w1(model_lo, w_model, ref, w_ref), w1_hi=w1(model_hi, w_model, ref, w_ref), norm=mean_ref,
               degenerate_midpoint=bool(np.asarray(degenerate).any()))
    out["w1_rel"], out["w1_trim_rel"] = out["w1"] / mean_ref, out["w1_trim"] / mean_ref
    return out


def t6h_inputs():
    """Hand-built T6h sample: 3 periods x 72 h, w = {1, 5, 116}, constant period prices 100 / 40 / 20 (period 2 is a degenerate
    hour set: interval [30, 50], midpoint 40); reference = 8784 hourly values (4392 @ 20, 2196 @ 30, 2196 @ 100)."""
    wts = np.repeat([1.0, 5.0, 116.0], 72)
    mid = np.repeat([100.0, 40.0, 20.0], 72)
    lo = np.repeat([100.0, 30.0, 20.0], 72)
    hi = np.repeat([100.0, 50.0, 20.0], 72)
    deg = np.repeat([False, True, False], 72)
    ref = np.r_[np.full(4392, 20.0), np.full(2196, 30.0), np.full(2196, 100.0)]
    return dict(w=wts, mid=mid, lo=lo, hi=hi, deg=deg, ref=ref, wref=np.ones(ref.size))


def t6h_hand() -> dict:
    """Hand values (Fractions; see the derivation in test_gate5_known_answers.t6h): Qhat = 20 on (0, 116/122], 40 on
    (116/122, 121/122], 100 above; Q = 20 on (0, .5], 30 on (.5, .75], 100 above."""
    from fractions import Fraction as F
    q = F(116, 122)
    r = F(121, 122)
    seg = lambda a, b, d: (b - a) * d                                            # noqa: E731
    w1_mid = seg(F(1, 2), F(3, 4), 10) + seg(F(3, 4), q, 80) + seg(q, r, 60)
    w1_lo = seg(F(1, 2), F(3, 4), 10) + seg(F(3, 4), q, 80) + seg(q, r, 70)
    w1_hi = seg(F(1, 2), F(3, 4), 10) + seg(F(3, 4), q, 80) + seg(q, r, 50)
    trim = seg(F(1, 2), F(3, 4), 10) + seg(F(3, 4), F(95, 100), 80)
    norm = F(425, 10)                                                            # 20*.5 + 30*.25 + 100*.25
    return dict(w1=float(w1_mid), w1_lo=float(w1_lo), w1_hi=float(w1_hi), w1_trim=float(trim), norm=float(norm),
                w1_rel=float(w1_mid / norm), w1_trim_rel=float(trim / norm))


# --- the only capex.scoreboard touch points (SPEC-GAP-1) ---------------------------------------------------------------
def capex_pdc(model_price, model_w, ref_price, ref_w, *, model_lo=None, model_hi=None, degenerate=None, trim=0.95) -> dict:
    """ASSUMED API (formulation 7.1.10 C2 gives no signature): capex.scoreboard.pdc_metrics(...) -> dict with keys
    w1, w1_rel, w1_trim, w1_trim_rel, w1_lo, w1_hi, degenerate_midpoint. Raises ModuleNotFoundError until G5-6."""
    from capex import scoreboard                                                  # noqa: PLC0415
    return scoreboard.pdc_metrics(model_price=model_price, model_weight=model_w, ref_price=ref_price, ref_weight=ref_w,
                                  model_lo=model_lo, model_hi=model_hi, degenerate=degenerate, trim=trim)


def capex_scoreboard(run_dir: Path, dest: Path, **kw) -> dict:
    """ASSUMED API: capex.scoreboard.run(run_dir, dest, **kw) writes pdc.csv / daily_spread.csv / must_run_watch.csv under
    `dest` and returns a dict of metric rows keyed by metric id (incl. `onpeak_mismatch_share`, monthly means)."""
    from capex import scoreboard                                                  # noqa: PLC0415
    return scoreboard.run(run_dir, dest, **kw)


# ===================================================================================== calendar mapping / daily counts (C3, C4)
def is_onpeak(date: dt.date, he: int) -> bool:
    """PJM on-peak: HE08-HE23, Monday-Friday, no holidays (benchmarks section 2)."""
    return date.weekday() < 5 and 8 <= he <= 23


def hour_calendar(start: dt.date, t: int) -> tuple[dt.date, int]:
    return start + dt.timedelta(days=(t - 1) // 24), (t - 1) % 24 + 1


def reconstruct(block_map: pd.DataFrame, periods: pd.DataFrame, price: dict[str, np.ndarray]):
    """Chronological reconstruction (7.1.7): every real block j gets its representative's prices, on the REAL block's calendar.
    Returns (monthly mean table with columns month, block in {onpeak, offpeak}, mean, n; onpeak_mismatch_share)."""
    start_of = {r.period_id: dt.date.fromisoformat(str(r.source_start_date)) for r in periods.itertuples()}
    rows, mism, n_on = [], 0, 0
    for b in block_map.itertuples():
        d0 = dt.date.fromisoformat(str(b.block_start_date))
        rep0 = start_of[b.period_id]
        for t in range(1, int(b.hours) + 1):
            d, he = hour_calendar(d0, t)
            on = is_onpeak(d, he)
            rows.append((d.month, "onpeak" if on else "offpeak", float(price[b.period_id][t - 1])))
            if on:
                n_on += 1
                rd, rhe = hour_calendar(rep0, t)
                mism += not is_onpeak(rd, rhe)
    df = pd.DataFrame(rows, columns=["month", "block", "p"])
    mon = df.groupby(["month", "block"])["p"].agg(mean="mean", n="size").reset_index()
    return mon, (mism / n_on if n_on else 0.0)


def daily_counts(block_map: pd.DataFrame) -> pd.DataFrame:
    """C4 n_{p,k}: real days standing for day k of period p = full blocks mapped to p, plus 1 for the remainder if k <= r_y."""
    rows = {}
    for b in block_map.itertuples():
        ndays = int(round(b.hours / 24))
        for k in range(1, ndays + 1):
            rows[(b.period_id, k)] = rows.get((b.period_id, k), 0) + 1
    return pd.DataFrame([(p, k, n) for (p, k), n in sorted(rows.items())], columns=["period_id", "day_k", "n_days"])


# ===================================================================================== small helpers
def failing(h) -> list[str]:
    return h.checks.loc[h.checks["status"] == "fail", "check_id"].tolist()


def status_of(h, check_id: str) -> str:
    s = h.checks.loc[h.checks["check_id"] == check_id, "status"]
    assert len(s) == 1, f"health check {check_id!r} missing or duplicated: {sorted(h.checks['check_id'])}"
    return s.iloc[0]


def annual(df: pd.DataFrame, resource: str, col: str, weights: dict) -> float:
    d = df[df["resource"] == resource]
    return float((d[col].fillna(0.0) * d["period"].map(weights)).sum())


def weights_of(sv) -> dict:
    return dict(zip(sv.case.periods, map(float, sv.case.w)))


def find_df(case, cols: set):
    """First DataFrame held by the case (attribute or `tables` entry) containing all `cols`; None if absent."""
    cands = list(vars(case).values())
    cands += list(getattr(case, "tables", {}).values())
    for v in cands:
        if isinstance(v, pd.DataFrame) and cols <= set(v.columns):
            return v
    return None
