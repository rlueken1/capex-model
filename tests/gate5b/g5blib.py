"""Gate 5b verifier library (G5b-3). Written from docs/gates/gate-5b.md (sections 3-6, 9) and docs/formulation.md F-0.6
(sections 2, 3, 3.1, 7.2, 8 hooks 14-15, 10) only. Nothing here reads the data lead's generator scripts or check scripts.

* `stage`: copy a case manifest into tmp_path with edited tables / switches / top-level keys (tables re-pinned).
* `solve`: capex.run.solve_case on a case directory (public API: load_case, build_lp, solve_case, Solved arrays).
* `rents` / `c_data` / `certificates`: the section 4 recompute. Cost side from the case CSVs with OWN annuity function
  (`crf`), rent side from the unscaled duals times availability. Neither side reads matrix coefficients.
* `lp_with`: rebuild the LP of a case and mutate it (audit mutations M18-M22), solve it with the production HiGHS adapter.
"""
from __future__ import annotations

import dataclasses
import hashlib
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
CASES = REPO / "cases"
sys.path.insert(0, str(REPO / "tests" / "xcheck"))      # independent LP module (never imports capex)

TOYS = ["T5b_screen", "T5b_arb", "T5b_arb_b", "T5b_vres", "T5b_vres_b", "T5b_2zone", "T5b_2zone_b"]
DY = 365.0                                              # D_y of the T5b toys (one period, w = 365/3)
W1 = DY / 3.0
PROV = dict(source_id="toy_spec", vintage="F-0.6", retrieved="2026-12-01", method="assumed",
            basis="Gate 5b verifier fixture (G5b-3)", confidence="low")


# ====================================================================================================== staging
def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage(case: str, tmp: Path, name: str | None = None, edits: dict | None = None, switches: dict | None = None,
          top: dict | None = None, version: str | None = None) -> Path:
    """Write tmp/<name>/case.yaml referencing the source case's tables by absolute path. `edits` maps a table key
    (`resources`, `load`, `periods`, `links`, `availability`, ...) to fn(DataFrame) -> DataFrame; an edited table is written
    into the staged directory and re-pinned. `switches` are merged into case.yaml `switches`; `top` into the top level."""
    src = CASES / case
    cfg = yaml.safe_load((src / "case.yaml").read_text())
    name = name or case
    dst = Path(tmp) / name
    dst.mkdir(parents=True, exist_ok=True)
    edits = edits or {}
    for key, spec in cfg["tables"].items():
        f = (src / spec["file"]).resolve()
        if key in edits:
            df = pd.read_csv(f)
            df = edits[key](df)
            out = dst / f"{key}.csv"
            df.to_csv(out, index=False)
            spec["file"] = str(out)
            if "sha256" in spec:
                spec["sha256"] = _sha(out)
        else:
            spec["file"] = str(f)
    missing = set(edits) - set(cfg["tables"])
    assert not missing, f"no such table in {case}: {missing}"
    cfg["case_id"] = name
    if version:
        cfg["formulation_version"] = version
    cfg["switches"] = {**(cfg.get("switches") or {}), **(switches or {})}
    cfg.update(top or {})
    (dst / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return dst


def x_switches(n: int | None = 12) -> dict:
    """X(n): the clustered run of the X-family cases (gate-5b section 2: X(n) = ts.mode clustered, ts.n_periods n)."""
    import os
    if os.environ.get("CAPEX_SLOW_N"):          # DECISIONS 87: local smoke of slow tests at a small n (value pins hold only at n=12)
        n = int(os.environ["CAPEX_SLOW_N"])
    return {"ts.mode": "clustered", "ts.n_periods": n}


def solve(case_dir):
    from capex.data import load_case
    from capex.run import solve_case
    return solve_case(load_case(Path(case_dir)))


def solve_health(case_dir, out_dir):
    from capex.run import run_case
    return run_case(Path(case_dir), Path(out_dir))


def lp_with(case_dir, mutate=None, solver_options: dict | None = None):
    """Build the LP of a case, apply `mutate(lp, case) -> lp` (an LP-only change, case data untouched), solve with the
    production adapter and return the Solved. Mirrors capex.run.solve_case without its objective-vector hook (G5b-4)."""
    from capex.audit.solved import Solved
    from capex.config import Scaling
    from capex.data import load_case
    from capex.model import build_lp
    from capex.solver import HighsSolver
    case = load_case(Path(case_dir))
    lp = build_lp(case, Scaling() if case.switches.get("scaling", True) else Scaling.off())
    if mutate is not None:
        lp = mutate(lp, case)
    sol = HighsSolver(solver_options).solve(lp)
    assert sol.optimal, sol.status
    return Solved(case, lp, sol)


# =================================================================================================== case data (own)
def crf(r: float, n: float) -> float:
    """Capital recovery factor (own copy; formulation 5.2 simple_crf: PFF = 1, no construction profile)."""
    if abs(r) < 1e-9:
        return 1.0 / n
    return r * (1 + r) ** n / ((1 + r) ** n - 1)


def _deflator(case_dir: Path, cfg: dict) -> dict:
    spec = cfg["tables"].get("deflator")
    f = (case_dir / spec["file"]).resolve() if spec else REPO / "data" / "common" / "deflator.csv"
    d = pd.read_csv(f)
    return dict(zip(d["year"].astype(int), d["gdp_deflator_index"]))


def c_data(case_dir) -> pd.DataFrame:
    """Annualised fixed cost of every candidate column from the case CSVs only (gate-5b section 4: C^data).
    Columns: resource_id, tech, kind, c_p (\\$/MW-yr; the x column for TH/VRE), c_e (\\$/MWh-yr, storage), dur_lo, dur_hi."""
    case_dir = Path(case_dir)
    cfg = yaml.safe_load((case_dir / "case.yaml").read_text())
    res = pd.read_csv((case_dir / cfg["tables"]["resources"]["file"]).resolve())
    fin = pd.read_csv((case_dir / cfg["tables"]["finance"]["file"]).resolve()).set_index("finance_class")
    defl = _deflator(case_dir, cfg)
    base = int(cfg["base_dollar_year"])
    rows = []

    def ann(capex, fom, row, ncol_year):
        if pd.isna(capex):
            return float("nan")
        fc = row["finance_class"] if "finance_class" in row and isinstance(row["finance_class"], str) else cfg["finance_default"]
        f = fin.loc[fc]
        assert f["mode"] == "simple_crf", "verifier annuity covers simple_crf only (toys and X-family)"
        dy = int(row["dollar_year"])
        fac = defl[base] / defl[dy]
        return float(capex) * fac * crf(float(f["wacc_real_frac"]), float(row["life_yr"])) + (0.0 if pd.isna(fom) else float(fom)) * fac

    for _, r in res[res["status"] == "candidate"].iterrows():
        fac = defl[base] / defl[int(r["dollar_year"])]
        if r["type"] in ("TH", "VRE"):
            if "cfix_override_usd_mw_yr" in r and not pd.isna(r.get("cfix_override_usd_mw_yr")):
                cp = float(r["cfix_override_usd_mw_yr"]) * fac
            else:
                cp = ann(r["capex_usd_mw"], r.get("fom_usd_mw_yr"), r, None)
            rows.append(dict(resource_id=r["resource_id"], tech=r["tech"], kind=r["type"], c_p=cp, c_e=float("nan"),
                             dur_lo=float("nan"), dur_hi=float("nan")))
        else:
            if "cfix_override_usd_mw_yr" in r and not pd.isna(r.get("cfix_override_usd_mw_yr")):
                cp = float(r["cfix_override_usd_mw_yr"]) * fac
                ce = float(r["cfix_e_override_usd_mwh_yr"]) * fac
            else:
                cp = ann(r["capex_usd_mw"], r.get("fom_usd_mw_yr"), r, None)
                ce = ann(r["capex_usd_mwh"], r.get("fom_usd_mwh_yr"), r, None)
            rows.append(dict(resource_id=r["resource_id"], tech=r["tech"], kind="ST", c_p=cp, c_e=ce,
                             dur_lo=float(r.get("dur_min_h", float("nan"))), dur_hi=float(r.get("dur_max_h", float("nan")))))
    return pd.DataFrame(rows)


# ===================================================================================================== rents (own)
def gen_rent(sv) -> np.ndarray:
    """R_r = sum_p w_p sum_t A rho, rho = -y/w  =>  R_r = -sum_{p,t} y_gen_max[r,p,t] * A[r,p,t]  ($/MW-yr, unscaled duals)."""
    y = sv.row_dual("gen_max")
    return -(y * sv.case.gen.avail).sum(axis=(1, 2))


def storage_rents(sv) -> pd.DataFrame:
    """R^P, R^E per storage resource from unscaled duals; R^E from `st_link_hi` for linked storage (rows exist only for the
    linked resources, ids in `lp.rows[...].ids[0]`), from `st_emax` for the others (formulation 3 and 7.2)."""
    st = sv.case.storage
    ids = list(st.ids)
    if not ids:
        return pd.DataFrame(columns=["resource_id", "rp", "re"])
    rp = -sv.row_dual("st_pwr").sum(axis=(1, 2))
    re = np.zeros(len(ids))
    for name in ("st_emax", "st_link_hi"):
        blk = sv.lp.rows.get(name)
        if blk is None or not blk.size:
            continue
        y = sv.row_dual(name)
        for k, rid in enumerate(blk.ids[0]):
            re[ids.index(rid)] = -float(y[k].sum())
    return pd.DataFrame({"resource_id": ids, "rp": rp, "re": re})


def pi_hourly(sv) -> np.ndarray:
    """pi[z,p,t] = y_bal / w_p ($/MWh), from unscaled duals."""
    return sv.row_dual("bal") / sv.case.w[None, :, None]


@dataclass
class Cert:
    rows: pd.DataFrame                   # one row per judged column
    summary: dict = field(default_factory=dict)


def certificates(sv, case_dir, eps_x: float = 1e-3) -> Cert:
    """Recompute C2-C6 and C9 for every candidate column of a solved run from case data + unscaled duals (gate-5b section 4)."""
    case, lp = sv.case, sv.lp
    cd = c_data(case_dir).set_index("resource_id")
    gen, st = case.gen, case.storage
    sc = lp.scaling.k_c * lp.scaling.s_obj
    cost_x = lp.cols["x"].view(lp.c * lp.col_scale) / sc            # C^LP of the x columns, I/O units
    cost_p = lp.cols["xP"].view(lp.c * lp.col_scale) / sc
    cost_e = lp.cols["xE"].view(lp.c * lp.col_scale) / sc
    x, xp, xe = sv.var("x"), sv.var("xP"), sv.var("xE")
    sx, sxp, sxe = sv.col_dual("x"), sv.col_dual("xP"), sv.col_dual("xE")
    R = gen_rent(sv)
    srents = storage_rents(sv).set_index("resource_id") if len(st.ids) else None
    out = []

    def status(v, vmax):
        if v <= eps_x:
            return "at_zero"
        if np.isfinite(vmax) and v >= vmax - eps_x:
            return "at_max"
        return "interior"

    for i, rid in enumerate(gen.ids):
        if rid not in cd.index:
            continue
        c = cd.loc[rid, "c_p"]
        stt = status(x[i], gen.xmax[i])
        s_re = c - R[i]
        out.append(dict(resource_id=rid, zone=case.zones[gen.zone[i]], tech=gen.tech[i], column="x", x=x[i], x_max=gen.xmax[i], status=stt,
                        c_data=c, c_lp=cost_x[i], rent=R[i], s_solver=sx[i], s_recomp=s_re,
                        rel_gap=abs(R[i] - c) / c, x_val=x[i], c_p=c, c_e=np.nan))
    for i, rid in enumerate(st.ids):
        if rid not in cd.index:
            continue
        cp, ce = cd.loc[rid, "c_p"], cd.loc[rid, "c_e"]
        rp, re = srents.loc[rid, "rp"], srents.loc[rid, "re"]
        ylo = sv.row_dual("st_dur_lo")
        yhi = sv.row_dual("st_dur_hi")
        lo_ids = list(sv.lp.rows["st_dur_lo"].ids[0]) if sv.lp.rows["st_dur_lo"].size else []
        hi_ids = list(sv.lp.rows["st_dur_hi"].ids[0]) if sv.lp.rows["st_dur_hi"].size else []
        ylo_r = float(ylo[lo_ids.index(rid)]) if rid in lo_ids else 0.0
        yhi_r = float(yhi[hi_ids.index(rid)]) if rid in hi_ids else 0.0
        dlo = cd.loc[rid, "dur_lo"] if rid in lo_ids else 0.0
        dhi = cd.loc[rid, "dur_hi"] if rid in hi_ids else 0.0
        s_p = cp - rp + dlo * ylo_r + dhi * yhi_r
        s_e = ce - re - ylo_r - yhi_r
        has_dur = (rid in lo_ids) or (rid in hi_ids)
        fixed_dur = (rid in lo_ids) and (rid in hi_ids) and abs(dlo - dhi) <= 1e-12
        if fixed_dur:
            # formulation 3.1: with delta_lo = delta_hi = delta the judged column is x^P + delta x^E ($/MW-yr); its reduced cost is
            # s_xP + delta s_xE = (C^P + delta C^E) - (R^P + delta R^E)  (check 5, combined test)
            d = float(dhi)
            c_comb, r_comb = cp + d * ce, rp + d * re
            stt = status(xp[i], st.xp_max[i])
            out.append(dict(resource_id=rid, zone=case.zones[st.zone[i]], tech=st.tech[i], column="xP+dxE", x=xp[i],
                            x_max=st.xp_max[i], status=stt, c_data=c_comb, c_lp=cost_p[i] + d * cost_e[i], rent=r_comb,
                            s_solver=sxp[i] + d * sxe[i], s_recomp=s_p + d * s_e, rel_gap=abs(r_comb - c_comb) / c_comb,
                            x_val=xp[i], c_p=cp, c_e=ce))
            continue
        for col, v, vmax, c, rent, s_rec, s_sol, c_lp in (
                ("xP", xp[i], st.xp_max[i], cp, rp, s_p, sxp[i], cost_p[i]),
                ("xE", xe[i], st.xe_max[i], ce, re, s_e, sxe[i], cost_e[i])):
            stt = status(v, vmax)
            # with unequal or one-sided duration bounds the single-column rent is not pinned by the bound-free zero-profit
            # condition (duration duals carry rent between P and E): such columns are judged by C4/C9 only
            out.append(dict(resource_id=rid, zone=case.zones[st.zone[i]], tech=st.tech[i], column=col, x=v, x_max=vmax,
                            status=("dur_linked" if has_dur else stt), c_data=c, c_lp=c_lp, rent=rent, s_solver=s_sol,
                            s_recomp=s_rec, rel_gap=abs(rent - c) / c, x_val=v, c_p=cp, c_e=ce))
    rows = pd.DataFrame(out)
    # C6 terms
    w = case.w
    pi = pi_hourly(sv)
    D = case.demand
    money = float((w[None, :, None] * pi * D).sum())
    exist_rent = float((R * gen.k0).sum())
    if len(st.ids):
        exist_rent += float((srents["rp"].to_numpy() * st.p0 + srents["re"].to_numpy() * st.e0).sum())
    at_max = 0.0
    if len(rows):
        for r in rows[rows["status"] == "at_max"].itertuples():
            if r.column == "x":
                at_max += (r.rent - r.c_data) * r.x_max
            elif r.column == "xP":
                at_max += (r.rent - r.c_data) * r.x_max
            else:
                at_max += (r.rent - r.c_data) * r.x_max
    summary = dict(money=money, z_lp=sv.z_lp, existing_rent=exist_rent, at_max_rent=at_max)
    return Cert(rows, summary)


def zone_index(case) -> dict:
    return {k: i for i, k in enumerate(case.zones)}


def congestion_rent(sv) -> float:
    """CR = sum_{p,t,l} w mu f with mu = pi_e(l) - pi_o(l) (flow positive from `origin` to `end`), from unscaled duals."""
    case = sv.case
    if not len(case.links.ids):
        return 0.0
    pi = pi_hourly(sv)
    f = sv.var("flow")
    tot = 0.0
    for k in range(len(case.links.ids)):
        o, e = int(case.links.origin[k]), int(case.links.end[k])
        tot += float((case.w[:, None] * (pi[e] - pi[o]) * f[k]).sum())
    return tot


def blackout_rent(sv) -> float:
    pi = pi_hourly(sv)
    u = sv.var("use")
    return float((sv.case.w[None, :, None] * (pi - sv.case.voll) * u).sum())


def revenue_identity(sv, cd: pd.DataFrame, case_dir) -> list[dict]:
    """C5: sum w (pi - MC) g = R K for every candidate generator (K = K0 + x), MC from the case tables (gen.mc)."""
    case = sv.case
    gen = case.gen
    pi = pi_hourly(sv)
    R = gen_rent(sv)
    g = sv.var("g")
    x = sv.var("x")
    out = []
    for i, rid in enumerate(gen.ids):
        if rid not in set(cd["resource_id"]):
            continue
        z = int(gen.zone[i])
        lhs = float((case.w[:, None] * (pi[z] - gen.mc[i]) * g[i]).sum())
        rhs = float(R[i] * (gen.k0[i] + x[i]))
        out.append(dict(resource_id=rid, lhs=lhs, rhs=rhs, gap=abs(lhs - rhs) / max(1.0, abs(rhs))))
    return out


# =============================================================================================== convenience readers
def builds(sv) -> dict:
    """{resource_id: MW} for candidate generators, {resource_id: (MW, MWh)} for storage; zeros kept."""
    out = {}
    gen = sv.case.gen
    x = sv.var("x")
    for i, rid in enumerate(gen.ids):
        if gen.status[i] == "candidate":
            out[rid] = float(x[i])
    st = sv.case.storage
    for i, rid in enumerate(st.ids):
        if st.status[i] == "candidate":
            out[rid] = (float(sv.var("xP")[i]), float(sv.var("xE")[i]))
    return out


def build_vector(sv) -> np.ndarray:
    """All candidate build columns in a fixed order (gen x, then xP, xE per candidate storage)."""
    parts = [v if isinstance(v, tuple) else (v,) for v in builds(sv).values()]
    return np.array([a for p in parts for a in p], float)


def rel(a, b, floor: float = 1.0) -> float:
    return abs(a - b) / max(floor, abs(b))


def double_w_and_fixed(case, k: float = 2.0):
    """I6 at the Case-object level: w_p x k and every fixed cost x k. The loader enforces sum(w) = D_y/3 (formulation 1.2),
    so `weight_blocks` x 2 cannot be expressed as case data (spec gap, reported); the in-memory Case can."""
    gen = dataclasses.replace(case.gen, cfix=case.gen.cfix * k, fom0=case.gen.fom0 * k)
    st = dataclasses.replace(case.storage, cp=case.storage.cp * k, ce=case.storage.ce * k, fom0=case.storage.fom0 * k)
    return dataclasses.replace(case, w=case.w * k, gen=gen, storage=st)


def solve_case_object(case, mutate=None):
    """Build the LP of an in-memory Case, optionally mutate the LP only, solve with the production adapter."""
    from capex.audit.solved import Solved
    from capex.config import Scaling
    from capex.model import build_lp
    from capex.solver import HighsSolver
    lp = build_lp(case, Scaling() if case.switches.get("scaling", True) else Scaling.off())
    if mutate is not None:
        lp = mutate(lp, case)
    sol = HighsSolver().solve(lp)
    assert sol.optimal, sol.status
    return Solved(case, lp, sol)


# ================================================================================================ LP-only mutations
def scale_x_cost(rid: str, factor: float):
    """M18: multiply one candidate's objective coefficient by `factor` in the LP only."""
    def mutate(lp, case):
        c = lp.c.copy()
        i = list(case.gen.ids).index(rid)
        c[lp.cols["x"].offset + i] *= factor
        return dataclasses.replace(lp, c=c)
    return mutate


def scale_inv_cost(factor: float):
    """M21: multiply every investment coefficient (x, xP, xE) by `factor` in the LP only."""
    def mutate(lp, case):
        c = lp.c.copy()
        for name in ("x", "xP", "xE"):
            b = lp.cols[name]
            c[b.offset:b.offset + b.size] *= factor
        return dataclasses.replace(lp, c=c)
    return mutate


def vre_avail_to_one(rid: str):
    """M20: availability of one candidate VRE set to 1 in every hour in the `gen_max` rows (coefficients of g and x and the
    A K0 right-hand side), LP only. The case data keep the true availability."""
    def mutate(lp, case):
        i = list(case.gen.ids).index(rid)
        gm, gb, xb = lp.rows["gen_max"], lp.cols["g"], lp.cols["x"]
        P, T = gm.shape[1], gm.shape[2]
        a = lp.a.tolil()
        av = case.gen.avail[i]
        # row i,p,t of gen_max: g - A x <= A K0; find the scaled coefficient of g and set the x coefficient to -(g coefficient)
        for p in range(P):
            for t in range(T):
                r = int(gm.idx(i, p, t))
                cg = int(gb.idx(i, p, t))
                coef_g = a[r, cg]
                a[r, xb.offset + i] = -coef_g
        lo, hi = lp.row_lo.copy(), lp.row_hi.copy()
        for p in range(P):
            for t in range(T):
                r = int(gm.idx(i, p, t))
                if av[p, t] > 0:
                    hi[r] = hi[r] / av[p, t]
                else:
                    hi[r] = 0.0                      # K0 = 0 for a candidate: A K0 = 0 either way
        return dataclasses.replace(lp, a=a.tocsr(), row_lo=lo, row_hi=hi)
    return mutate


def relax_rows(name: str):
    """M22: drop the rows of one family (relax to free rows) in the LP only."""
    def mutate(lp, case):
        b = lp.rows[name]
        lo, hi = lp.row_lo.copy(), lp.row_hi.copy()
        lo[b.offset:b.offset + b.size] = -np.inf
        hi[b.offset:b.offset + b.size] = np.inf
        return dataclasses.replace(lp, row_lo=lo, row_hi=hi)
    return mutate


def integrality_seen(case_dir):
    """L1: run the production adapter on a case with a spy on highspy.Highs; return (len of the integrality vector passed,
    set of integrality types the solver holds after the run)."""
    import highspy
    seen = {"passed": [], "held": set()}
    orig = highspy.Highs

    class Spy(orig):
        def passModel(self, model):
            seen["passed"].append(len(list(model.integrality_)))
            return super().passModel(model)

        def run(self):
            r = super().run()
            seen["held"].update(int(v) for v in self.getLp().integrality_)
            return r
    highspy.Highs = Spy
    try:
        sv = solve(case_dir)
    finally:
        highspy.Highs = orig
    return sv, seen


# ============================================================ non-unique builds: compare by range (gate-5b section 5)
def prob_clustered(case: str, n: int, tmp: Path):
    """xlp.Prob of X(n) of an X-family case: CSV-side data from xlp, period arrays from the clustered capex Case."""
    from capex.data import load_case
    import xlp
    d = stage(case, tmp, name=f"xp_{case}_{n}", switches=x_switches(n), version="F-0.5")
    p = xlp.read_case(d)
    c = load_case(d)
    bm = c.block_map[["period_id", "hours"]] if p.s_linked.any() else None
    return p.replace_periods(w=c.w, D=c.demand, g_mc=c.gen.mc, g_av=c.gen.avail, period_ids=list(c.periods), block_map=bm)


def tech_zone_groups(p) -> dict:
    gr = {}
    for i in range(len(p.g_id)):
        if not np.isnan(p.g_cost[i]):
            gr.setdefault(f"{p.g_tech[i]}|{p.zones[p.g_zone[i]]}|mw", []).append(("x", i))
    for i in range(len(p.s_id)):
        if not np.isnan(p.s_cp[i]):
            gr.setdefault(f"{p.s_tech[i]}|{p.zones[p.s_zone[i]]}|mw", []).append(("xP", i))
            gr.setdefault(f"{p.s_tech[i]}|{p.zones[p.s_zone[i]]}|mwh", []).append(("xE", i))
    return gr


def group_values(p, sv) -> dict:
    vals = {"x": np.asarray(sv.var("x"), float), "xP": np.asarray(sv.var("xP"), float), "xE": np.asarray(sv.var("xE"), float)}
    return {n: float(sum(vals[k][i] for k, i in m)) for n, m in tech_zone_groups(p).items()}


def builds_equal_or_overlap(case: str, sv0, sv1, scale: float, tmp: Path, p=None, rel_tol: float = 1e-3):
    """Unique builds: equal (scaled) within rel_tol of the total build. Tech-zone groups that differ more are non-unique by the
    definition of gate-5b section 4 and are compared by range: the second run's value must lie in the independent build
    range of the first run's problem (min/max of the group subject to cost <= Z*(1 + 1e-6)), +- 1e-3 MW."""
    import xlp
    p = p or prob_clustered(case, 12, tmp)
    v0, v1 = group_values(p, sv0), group_values(p, sv1)
    tot = sum(v for k, v in v0.items() if k.endswith("|mw"))
    bad = [k for k in v0 if abs(v1[k] - scale * v0[k]) > rel_tol * scale * max(tot, 1.0)]
    if not bad:
        return []
    ref = xlp.build_and_solve(p, presolve="on")
    gr = {k: m for k, m in tech_zone_groups(p).items() if k in bad}
    rng = xlp.build_range(p, gr, ref.z).set_index("group")
    for k in bad:
        val = v1[k] / scale
        assert rng.loc[k, "x_min"] - 1e-3 <= val <= rng.loc[k, "x_max"] + 1e-3, (k, val, rng.loc[k].to_dict())
    return bad
