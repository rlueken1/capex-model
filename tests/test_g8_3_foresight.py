"""Verifier tests, G8-3: foresight modes `my.foresight` (formulation F-0.9 7.0.1, 7.0.11, 10 T8; data-schema 5, 6 rule 14;
gate-8.md 2). Written from the spec only, before any foresight code existed: every test that needs the feature carries the
strict xfail `NEEDS` (the builder of G8-4 removes the markers as the feature lands; never edit an assertion to do so).

Parts: (1) the verifier's own closed forms and an own scipy window loop on the toy case files (no `capex` code) -- these pass
today and tie the case files to the spec numbers; (2) product tests on outputs: known answers T7f, T8b, T8d, health g1-g3 and
`my.window_feasible`, files and columns, `my.regret: off`; (3) window LP structure (7.0.11 item 2) read at the solver entry;
(4) identities T8c (rolling k >= N) and A10 (`perfect` = F-0.8); (5) loader rules; (6) mutations M30-M32.

Interface assumptions (the spec names files and checks, not code; change only the helpers below if the builder differs, and say so):
  - `capex.run.run_case(case_dir, out_dir)` runs every foresight mode and writes `out_dir` per formulation 7.0.11 item 9; its
    return value is not used here. Results are read from the written files only.
  - every LP of a run (each window, the perfect-foresight LP, the evaluation LP) is solved through `HighsSolver.solve(lp)` /
    `ScipyHighsSolver.solve(lp)` of `capex.solver` with the labelled `capex.model.LP` (blocks `x` (resource, vintage), `use`
    (..., year, ...), `K`). `solver_hook` records the LP there and, for mutations, edits it in place. The spec names no hook
    mechanism for M30-M32 ("verifier writes the tests"), so the faults are injected at this one point (F8-3-5).
  - `health.csv` holds one row per check_id (worst window); `run.json` holds `fingerprint`, `window_fingerprints`, `input_fingerprint`.
Fixtures (formulation 10 T8: variants are fixtures, not directories): `cases/T7f` is committed as myopic and `cases/T8b` as
rolling(2); the other modes are staged copies with the switches edited.
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from scipy.optimize import linprog

import g8_toys

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "cases"
NEEDS = pytest.mark.xfail(strict=True, reason="Gate 8: needs G8-4 (my.foresight build, formulation 7.0.11)")
Z_REL, RENT_REL, COEF_REL, CAP_ABS = 1e-9, 1e-6, 1e-12, 1e-6
H, D, VOLL = 8760.0, 100.0, 10_000.0
E30 = D * H * 30.0                                     # annual energy cost of 100 MW at MC 30 = 26.28 M$
G7_TOYS = ["T7b", "T7c", "T7d", "T7e", "T7g", "T7h", "T7i", "T7q"]
FORESIGHT_KEYS = ("my.foresight", "my.foresight_window", "my.regret")
CHAIN_FILES = ("foresight_chain.csv", "regret.csv", "stranded.csv")
G_CHECKS = ("my.chain", "my.regret_sign", "my.fingerprint", "my.window_feasible")
CHAIN_COLS = ["window", "first_year", "last_year", "years", "t_end", "eoh", "decided_vintages", "fixed_vintages", "n_fixed_cols",
              "n_free_cols", "rows", "cols", "nnz", "z_window_usd", "z_chain_term_usd", "status"]
REGRET_COLS = ["year", "z_pf_undisc_usd", "z_pf_pv_usd", "z_chain_undisc_usd", "z_chain_pv_usd", "z_eval_undisc_usd",
               "z_eval_pv_usd", "regret_undisc_usd", "regret_pv_usd", "regret_rel"]
STRANDED_COLS = ["resource_id", "vintage", "column", "zone", "tech", "x", "decision_window", "c_case_pv_usd", "c_window_pv_usd",
                 "pv_rent_chain_usd", "net_usd_per_unit", "stranded_usd", "rent_note"]


# ================================================================ verifier's own closed forms (no capex code)
def pv(rho: float, start: int, span: int, base: int) -> float:
    df0 = (1.0 + rho) ** -(start - base)
    return df0 * span if rho == 0.0 else df0 * (1.0 - (1.0 + rho) ** -span) / (1.0 - 1.0 / (1.0 + rho))


def omegas(years, tail, rho):
    spans = [b - a for a, b in zip(years, years[1:])] + [tail]
    return [pv(rho, y, d, years[0]) for y, d in zip(years, spans)]


def survives(v, y, life):
    return v <= y < v + life


def windows(years, k):
    """7.0.11 item 1: [(W_j, decided set, T_end_j or None for the case horizon end)], J* = max(1, N - k + 1)."""
    n = len(years)
    j_star = max(1, n - k + 1)
    out = []
    for j in range(1, j_star + 1):
        m = min(j + k - 1, n)
        w = years[j - 1:m]
        last = j == j_star
        out.append((w, w if last else [years[j - 1]], None if last else years[m] - 1))
    return out


def test_window_rule_own_code():
    y3 = [2025, 2026, 2027]
    assert windows(y3, 1) == [([2025], [2025], 2025), ([2026], [2026], 2026), ([2027], [2027], None)]
    assert windows(y3, 2) == [([2025, 2026], [2025], 2026), ([2026, 2027], [2026, 2027], None)]
    assert windows(y3, 3) == windows(y3, 4) == [(y3, y3, None)]
    assert windows([2025, 2030, 2035, 2040], 2)[0] == ([2025, 2030], [2025], 2034)      # end of the last span in the window
    assert [len(windows(list(range(n)), k)) for n, k in ((1, 1), (4, 1), (4, 3), (4, 9))] == [1, 4, 2, 1]


def _toy(name):
    _d, years, _sw, res = g8_toys.TOYS[name]
    return years, {r: dict(a=float(a), n=n, mc=float(mc), xmax={y: float(xm.get(y, "inf")) for y in years})
                   for r, a, n, mc, xm in res}


def expect(name: str, mode: str) -> dict:
    """Closed-form answers of T7f / T8b by mode (rho = 0, tail 1, flat 100 MW; an annuity is paid in each of n years to T_end)."""
    years, res = _toy(name)
    t_end = years[-1]
    c_case = {(r, v): p["a"] * min(p["n"], t_end - v + 1) for r, p in res.items() for v in years}
    new = "N" if name == "T7f" else "Nw"
    n_new = res[new]["n"]
    pf_builds = {("T", 2025): D, (new, 2026): D}
    z_pf = D * c_case[("T", 2025)] + E30 + D * c_case[(new, 2026)]
    out = dict(years=years, c_case=c_case, z_pf=z_pf, new=new)
    if mode == "perfect" or (mode == "rolling2" and name == "T7f"):
        return {**out, "builds": pf_builds, "z_chain": z_pf, "regret": 0.0}
    if mode == "rolling2":                                         # T8b: windows {2025, 2026}, {2026, 2027}
        return {**out, "builds": pf_builds, "z_chain": z_pf, "regret": 0.0,
                "z_win": [D * 80_000 + E30 + D * 50_000, D * c_case[(new, 2026)]],
                "chain_terms": [D * 80_000 + E30, D * c_case[(new, 2026)]],
                "win_years": ["2025;2026", "2026;2027"], "t_end": [2026, 2027], "decided": ["2025", "2026;2027"],
                "fixed_v": ["", "2025"], "n_fixed": [0, 2], "n_free": [6, 6],
                "stranded": {("T", 2025): dict(window=1, c_case=80_000, c_win=80_000, rent=80_000, usd=0.0, note=""),
                             (new, 2026): dict(window=2, c_case=100_000, c_win=100_000, rent=100_000, usd=0.0, note="")},
                "price": {2025: 30 + 80_000 / H}}
    assert mode == "myopic"
    builds = {("G", 2025): D, (new, 2026): D}
    z_chain = D * c_case[("G", 2025)] + E30 + D * c_case[(new, 2026)]
    out.update(builds=builds, z_chain=z_chain, regret=z_chain - z_pf, price={2025: 30 + 60_000 / H, 2026: 50_000 / H})
    g_strand = dict(window=1, c_case=c_case[("G", 2025)], c_win=60_000, rent=60_000, usd=D * (c_case[("G", 2025)] - 60_000), note="")
    if name == "T7f":
        out.update(z_win=[D * 60_000 + E30, D * 50_000], chain_terms=[D * 120_000 + E30, D * 50_000],
                   win_years=["2025", "2026"], t_end=[2025, 2026], decided=["2025", "2026"], fixed_v=["", "2025"],
                   n_fixed=[0, 1], n_free=[3, 3], regret_by_year={2025: -2e6, 2026: 6e6},
                   stranded={("G", 2025): g_strand, ("N", 2026): dict(window=2, c_case=50_000, c_win=50_000, rent=50_000, usd=0.0, note="")})
    else:
        out.update(z_win=[D * 60_000 + E30, D * 50_000, 0.0], chain_terms=[D * 180_000 + E30, D * n_new * 50_000, 0.0],
                   win_years=["2025", "2026", "2027"], t_end=[2025, 2026, 2027], decided=["2025", "2026", "2027"],
                   fixed_v=["", "2025", "2025;2026"], n_fixed=[0, 2, 3], n_free=[3, 3, 3],
                   regret_by_year={2025: -2e6, 2026: 6e6, 2027: 6e6},
                   stranded={("G", 2025): g_strand,
                             ("Nw", 2026): dict(window=2, c_case=100_000, c_win=50_000, rent=None, usd=None, note="non-unique")})
    return out


def test_closed_forms_match_spec_numbers():
    assert E30 == 26.28e6
    f, fp = expect("T7f", "myopic"), expect("T7f", "perfect")
    assert (fp["z_pf"], f["z_chain"], f["regret"]) == (39.28e6, 43.28e6, 4.0e6)
    assert f["z_win"] == [32.28e6, 5.0e6] and sum(f["chain_terms"]) == f["z_chain"]
    assert f["stranded"][("G", 2025)]["usd"] == 6.0e6 and f["c_case"][("G", 2025)] == 120_000
    assert f["price"][2025] == pytest.approx(36.8493, abs=5e-5) and f["price"][2026] == pytest.approx(5.7078, abs=5e-5)
    assert 30 + 80_000 / H == pytest.approx(39.1324, abs=5e-5)
    b, br = expect("T8b", "myopic"), expect("T8b", "rolling2")
    assert (b["z_pf"], b["z_chain"], b["regret"]) == (44.28e6, 54.28e6, 10.0e6)
    assert b["z_win"] == [32.28e6, 5.0e6, 0.0] and sum(b["chain_terms"]) == b["z_chain"]
    assert b["stranded"][("G", 2025)]["usd"] == 12.0e6 and b["c_case"][("G", 2025)] == 180_000
    assert br["z_win"] == [39.28e6, 10.0e6] and sum(br["chain_terms"]) == br["z_chain"] == 44.28e6 and br["regret"] == 0.0
    for e in (f, b):
        assert sum(e["regret_by_year"].values()) == e["regret"]
    assert (29_087_500 + 31_996_250) == 61_083_750                                     # T8d = T7q, separable years


# ================================================================ own window loop on the case files (scipy; no capex code)
def _cfg(cd: Path) -> dict:
    return yaml.safe_load((cd / "case.yaml").read_text())


def _case_data(cd: Path):
    sw = _cfg(cd)["switches"]
    years, tail, rho = sw["my.years"], sw["my.tail_years"], sw["my.discount_rate"]
    res = pd.read_csv(cd / "resources.csv").set_index("resource_id")
    assert (res.status == "candidate").all() and (res.type == "TH").all()
    byv = pd.read_csv(cd / "candidate_by_vintage.csv").set_index(["resource_id", "build_year"])
    load = pd.read_csv(cd / "load.csv").demand_mw
    assert load.nunique() == 1 and len(load) == 72
    lf = pd.read_csv(cd / "load_by_year.csv").set_index("year").load_factor
    hours = float(pd.read_csv(cd / "periods.csv").weight_blocks.iloc[0]) * 72
    assert pd.read_csv(cd / "existing_by_year.csv").k0_mw.eq(0).all()
    return years, tail, rho, res, byv, {y: float(load.iloc[0]) * float(lf.loc[y]) for y in years}, hours, float(_cfg(cd)["voll_usd_mwh"])


def _window_lp(data, w, t_end, fixed: dict, all_fixed: dict | None = None):
    """One window LP (7.0.11 item 2) in own form. Returns (Z, {(r, v): x}, {y: operating cost, undiscounted})."""
    years, tail, rho, res, byv, load, hours, voll = data
    om = dict(zip(years, omegas(years, tail, rho)))
    cost, bounds, xi = [], [], {}
    for r in res.index:
        n, life = int(res.loc[r, "life_yr"]), int(res.loc[r, "tech_life_yr"])
        for v in years:
            if v > w[-1] or not any(survives(v, y, life) for y in w):
                continue
            xi[(r, v)] = len(cost)
            if v < w[0] or all_fixed is not None:
                q = (all_fixed if all_fixed is not None else fixed)[(r, v)]
                cost.append(0.0)
                bounds.append((q, q))
            else:
                cost.append(float(byv.loc[(r, v), "cfix_override_usd_mw_yr"]) * pv(rho, v, min(n, t_end - v + 1), years[0]))
                xm = float(byv.loc[(r, v), "xmax_mw"])
                bounds.append((0.0, None if np.isinf(xm) else xm))
    a_ub, a_eq, b_eq, gcols = [], [], [], {}
    for y in w:
        bal = {}
        for r in res.index:
            gi = len(cost)
            gcols[(r, y)] = gi
            cost.append(om[y] * hours * float(res.loc[r, "mc_override_usd_mwh"]))
            bounds.append((0.0, None))
            row = {gi: 1.0}
            for v in years:
                if (r, v) in xi and survives(v, y, int(res.loc[r, "tech_life_yr"])):
                    row[xi[(r, v)]] = -1.0
            a_ub.append(row)
            bal[gi] = 1.0
        ui = len(cost)
        gcols[("use", y)] = ui
        cost.append(om[y] * hours * voll)
        bounds.append((0.0, None))
        bal[ui] = 1.0
        a_eq.append(bal)
        b_eq.append(load[y])

    def dense(rows):
        m = np.zeros((len(rows), len(cost)))
        for i, r in enumerate(rows):
            for j, val in r.items():
                m[i, j] = val
        return m
    sol = linprog(cost, A_ub=dense(a_ub), b_ub=np.zeros(len(a_ub)), A_eq=dense(a_eq), b_eq=b_eq, bounds=bounds, method="highs")
    assert sol.status == 0, sol.message
    oper = {y: sum(cost[i] * sol.x[i] for (_r, yy), i in gcols.items() if yy == y) / om[y] for y in w}
    return sol.fun, {key: float(sol.x[i]) for key, i in xi.items()}, oper


def ref_chain(cd: Path, k: int | None) -> dict:
    """Own chain: windows, fixed cost-0 earlier vintages, chain total at the case coefficients, evaluation and PF optimum.
    k = None is perfect foresight."""
    data = _case_data(cd)
    years, tail, rho, res, byv, _load, _h, _v = data
    t_case = years[-1] + tail - 1
    om = dict(zip(years, omegas(years, tail, rho)))
    c_case = {(r, v): float(byv.loc[(r, v), "cfix_override_usd_mw_yr"]) * pv(rho, v, min(int(res.loc[r, "life_yr"]), t_case - v + 1), years[0])
              for r in res.index for v in years}
    z_pf, x_pf, _ = _window_lp(data, years, t_case, {})
    xhat, z_win, oper = {}, [], {}
    for w, decided, t_end in windows(years, k or len(years)):
        z, x, op = _window_lp(data, w, t_case if t_end is None else t_end, xhat)
        z_win.append(z)
        xhat.update({key: q for key, q in x.items() if key[1] in decided})
        oper.update({y: op[y] for y in decided})
    full = {key: xhat.get(key, 0.0) for key in c_case}
    z_chain = sum(c_case[key] * q for key, q in full.items()) + sum(om[y] * oper[y] for y in years)
    z_eval_oper, _, _ = _window_lp(data, years, t_case, {}, all_fixed=full)
    return dict(z_pf=z_pf, x_pf=x_pf, xhat=full, z_win=z_win, z_chain=z_chain,
                z_eval=z_eval_oper + sum(c_case[key] * q for key, q in full.items()))


@pytest.mark.parametrize("name,mode,k", [("T7f", "myopic", 1), ("T7f", "rolling2", 2), ("T7f", "perfect", None),
                                         ("T8b", "myopic", 1), ("T8b", "rolling2", 2), ("T8b", "perfect", None), ("T8b", "perfect", 3)])
def test_own_window_loop_on_case_files_reproduces_closed_form(name, mode, k):
    e, r = expect(name, mode), ref_chain(CASES / name, k)
    assert r["z_pf"] == pytest.approx(e["z_pf"], rel=Z_REL)
    assert r["z_chain"] == pytest.approx(e["z_chain"], rel=Z_REL) and r["z_eval"] == pytest.approx(e["z_chain"], rel=Z_REL)
    assert r["z_eval"] - r["z_pf"] == pytest.approx(e["regret"], abs=Z_REL * e["z_pf"])
    for key, q in r["xhat"].items():
        assert q == pytest.approx(e["builds"].get(key, 0.0), abs=CAP_ABS), (name, mode, key)
    if "z_win" in e:
        assert r["z_win"] == pytest.approx(e["z_win"], rel=Z_REL, abs=1e-6)


def test_own_window_loop_m30_untruncated_window_builds_t_and_has_no_regret():
    """M30 in the verifier's own loop (c^(j) := c^case): the myopic chain then builds T, so the toys can see the mutation."""
    for name in ("T7f", "T8b"):
        data = _case_data(CASES / name)
        years = data[0]
        _z, x, _ = _window_lp(data, [years[0]], years[-1], {})
        assert x[("T", 2025)] == pytest.approx(D, abs=CAP_ABS) and x[("G", 2025)] == pytest.approx(0, abs=CAP_ABS)


# ================================================================ case files
@pytest.mark.parametrize("name", sorted(g8_toys.TOYS))
def test_committed_toy_equals_generator_and_pins(name):
    cd = CASES / name
    want = g8_toys.render(name)
    assert sorted(p.name for p in cd.iterdir()) == sorted(want)
    for f, data in want.items():
        assert (cd / f).read_bytes() == data, f"{name}/{f}: run python tests/g8_toys.py"
    cfg = _cfg(cd)
    assert cfg["case_id"] == name and cfg["formulation_version"] == "F-0.9" and cfg["audit_profile"] == "exact"
    for t, spec in cfg["tables"].items():
        assert hashlib.sha256((cd / spec["file"]).read_bytes()).hexdigest() == spec["sha256"], f"stale pin {name}/{t}"
    for t in ("resources", "zones", "finance", "load_meta", "existing_by_year", "load_by_year", "candidate_by_vintage"):
        df = pd.read_csv(cd / f"{t}.csv")
        assert (df["method"] == "assumed").all() and (df["confidence"] == "low").all() and (df["source_id"] == "toy_spec").all()
    sw = cfg["switches"]
    assert sw["my.discount_rate"] == 0.0 and sw["my.tail_years"] == 1
    assert {k: sw[k] for k in sw if k in FORESIGHT_KEYS} == (
        {"my.foresight": "myopic"} if name == "T7f" else {"my.foresight": "rolling", "my.foresight_window": 2})


def test_toy_data_is_the_spec_setup():
    for name, lives in (("T7f", {"G": 2, "T": 1, "N": 1}), ("T8b", {"G": 3, "T": 1, "Nw": 2})):
        res = pd.read_csv(CASES / name / "resources.csv").set_index("resource_id")
        assert res.life_yr.to_dict() == lives == res.tech_life_yr.to_dict()
        assert res.mc_override_usd_mwh.to_dict() == {"G": 30, "T": 30, expect(name, "perfect")["new"]: 0}
        byv = pd.read_csv(CASES / name / "candidate_by_vintage.csv")
        assert byv.groupby("resource_id").cfix_override_usd_mw_yr.unique().map(list).to_dict() == {
            "G": [60000], "T": [80000], expect(name, "perfect")["new"]: [50000]}
        zero = byv[byv.xmax_mw == 0]
        assert list(zip(zero.resource_id, zero.build_year)) == [(expect(name, "perfect")["new"], 2025)]
        assert np.isinf(byv[byv.xmax_mw != 0].xmax_mw).all() and (byv.fom_usd_mw_yr == 0).all()


# ================================================================ staging and running the product
def stage(name: str, tmp: Path, *, switches: dict | None = None, drop: tuple = (), version: str | None = "F-0.9", edit=None) -> Path:
    """Fixture copy tmp/cases/<name> (tmp/data and sibling case directories -> repo) with switches / version edited."""
    cd = tmp / "cases" / name
    shutil.copytree(CASES / name, cd)
    if not (tmp / "data").exists():
        (tmp / "data").symlink_to(REPO / "data")
    for sib in ("rts_gmlc", "rts_gmlc_x"):
        if name.startswith("rts_gmlc") and name != sib and not (tmp / "cases" / sib).exists():
            (tmp / "cases" / sib).symlink_to(CASES / sib)
    cfg = _cfg(cd)
    if version:
        cfg["formulation_version"] = version
    sw = {k: v for k, v in (cfg.get("switches") or {}).items() if k not in drop}
    sw.update(switches or {})
    cfg["switches"] = sw
    if edit:
        edit(cd, cfg)
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))
    return cd


MODES = {"perfect": dict(drop=FORESIGHT_KEYS),
         "perfect_explicit": dict(drop=FORESIGHT_KEYS, switches={"my.foresight": "perfect"}),
         "myopic": dict(drop=FORESIGHT_KEYS, switches={"my.foresight": "myopic"}),
         "myopic_noregret": dict(drop=FORESIGHT_KEYS, switches={"my.foresight": "myopic", "my.regret": "off"}),
         "rolling1": dict(drop=FORESIGHT_KEYS, switches={"my.foresight": "rolling", "my.foresight_window": 1}),
         "rolling2": dict(drop=FORESIGHT_KEYS, switches={"my.foresight": "rolling", "my.foresight_window": 2})}


def rolling(k: int) -> dict:
    return dict(drop=FORESIGHT_KEYS, switches={"my.foresight": "rolling", "my.foresight_window": k})


class Run:
    def __init__(self, cd: Path, out: Path, must_finish: bool = True):
        from capex.run import run_case
        self.cd, self.out, self.error = cd, out, None
        try:
            run_case(cd, out)
        except Exception as exc:                               # a stopped chain (my.window_feasible) may raise: outputs are judged
            if must_finish:
                raise
            self.error = exc

    def csv(self, name, sub="", **kw):
        return pd.read_csv(self.out / sub / f"{name}.csv", float_precision="round_trip", **kw)

    def text_csv(self, name):
        return pd.read_csv(self.out / f"{name}.csv", dtype=str, keep_default_na=False)

    def health(self, sub=""):
        return self.csv("health", sub)

    def status(self, check_id, sub=""):
        h = self.health(sub)
        s = h.loc[h["check_id"] == check_id, "status"].tolist()
        assert s, f"health check {check_id!r} missing"
        assert len(s) == 1, f"one health.csv row per check_id (7.0.11 item 8): {check_id} has {len(s)}"
        return s[0]

    def failing(self, sub=""):
        h = self.health(sub)
        return h.loc[h["status"] == "fail", "check_id"].tolist()

    def builds(self, sub=""):
        return self.csv("builds", sub).set_index(["resource_id", "vintage"])

    def run_json(self):
        return json.loads((self.out / "run.json").read_text())

    def total(self, col):
        t = self.csv("regret", dtype={"year": str})
        return float(t.loc[t.year == "total", col].iloc[0])

    def chain(self):
        return self.text_csv("foresight_chain")

    def block_price(self, year):
        z = self.csv("zone_hourly")
        z = z[z.year == year]
        return float(np.average(z.lmp_usd_mwh, weights=z.weight_hours))

    def rent(self, rid):
        t = self.csv("rents")
        t = t[t.resource_id == rid]
        return {int(y): float(v) for y, v in zip(t.year, t.rent_cap_usd_mw_yr)}


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    cache: dict = {}

    def get(name, mode, version="F-0.9"):
        key = (name, mode, version)
        if key not in cache:
            tmp = tmp_path_factory.mktemp(f"g83_{name}_{mode}")
            spec = MODES[mode] if isinstance(mode, str) and mode in MODES else rolling(int(str(mode).removeprefix("rolling")))
            cache[key] = Run(stage(name, tmp, version=version, **spec), tmp / "out")
        return cache[key]
    return get


# ---------------------------------------------------------------- LP capture at the solver entry
class Snap:
    """Copy of one LP as handed to the solver (before any mutation) and, after the solve, its solution."""
    def __init__(self, lp):
        self.lp = lp
        a = lp.a.tocsr().copy()
        a.sum_duplicates()
        a.sort_indices()
        self.a = a
        self.vec = {f: np.array(getattr(lp, f), copy=True) for f in ("c", "row_lo", "row_hi", "col_lo", "col_hi")}
        self.labels = {side: [(n, tuple(b.dims), tuple(tuple(i) for i in b.ids), int(b.offset)) for n, b in getattr(lp, side).items()]
                       for side in ("rows", "cols")}
        self.integrality = None if getattr(lp, "integrality", None) is None else np.array(lp.integrality, copy=True)
        self.years = lp_years(lp)
        self.x = x_columns(lp)
        self.k_p, self.cost_factor = lp.scaling.k_p, lp.scaling.cost_factor
        self.sol = None

    def use_cost(self, year):
        f = self.lp.cols["use"].frame()
        return self.vec["c"][self.lp.cols["use"].offset + np.flatnonzero((f["year"] == year).to_numpy())]

    def fixed(self):
        return self.vec["col_lo"][list(self.x.values())] == self.vec["col_hi"][list(self.x.values())]


def lp_years(lp) -> list[int]:
    b = lp.cols["use"]
    return sorted(int(y) for y in b.ids[b.dims.index("year")]) if "year" in b.dims else []


def x_columns(lp) -> dict:
    """{(resource, vintage): column index} of the thermal/VRE build block `x` (empty for a single-year LP)."""
    b = lp.cols["x"]
    if "vintage" not in b.dims:
        return {}
    f = b.frame()
    return {(r, int(v)): b.offset + i for i, (r, v) in enumerate(zip(f["resource"], f["vintage"]))}


class _Abort(Exception):
    pass


@pytest.fixture
def solver_hook(monkeypatch):
    """solver_hook(mutate=None, abort=False) -> list of Snap, filled as the run solves. `mutate(lp, snaps)` edits the LP in place
    after the snapshot; `abort` raises _Abort at the first solve (LP comparison without the solve)."""
    def install(mutate=None, abort=False):
        import capex.solver as solver
        snaps: list[Snap] = []
        for cls in (solver.HighsSolver, solver.ScipyHighsSolver):
            orig = cls.solve

            def solve(self, lp, _orig=orig):
                snap = Snap(lp)
                snaps.append(snap)
                if abort:
                    raise _Abort()
                if mutate:
                    mutate(lp, snaps)
                snap.sol = _orig(self, lp)
                return snap.sol
            monkeypatch.setattr(cls, "solve", solve)
        return snaps
    return install


def assert_same_lp(a: Snap, b: Snap):
    assert a.labels == b.labels, "labels differ"
    assert a.a.shape == b.a.shape
    for f in ("indptr", "indices", "data"):
        assert np.array_equal(getattr(a.a, f), getattr(b.a, f)), f"matrix {f}"
    for f, v in a.vec.items():
        assert np.array_equal(v, b.vec[f]), f


def test_harness_control_solver_hook_sees_the_one_lp_of_a_perfect_run(tmp_path, solver_hook):
    """Harness self-check on today's code: a Gate 7 run solves one LP through the hooked entry, with the labels used below."""
    snaps = solver_hook()
    r = Run(stage("T7b", tmp_path, version=None), tmp_path / "out")
    assert len(snaps) == 1 and snaps[0].years == [2025, 2030, 2035]
    assert sorted(snaps[0].x) == [(r, v) for r in ("gas", "peaker") for v in (2025, 2030, 2035)]   # block x: every TH/VRE resource
    assert snaps[0].sol.x[snaps[0].x[("peaker", 2030)]] / snaps[0].k_p == pytest.approx(r.builds().loc[("peaker", 2030), "x"], abs=CAP_ABS)
    assert r.failing() == []


def test_harness_control_toys_solve_today_as_f08_perfect(tmp_path):
    """The toy files are valid Gate 7 inputs: declared F-0.8 with no foresight key they give Z^PF of the closed form."""
    for name in ("T7f", "T8b"):
        r = Run(stage(name, tmp_path / name, drop=FORESIGHT_KEYS, version="F-0.8"), tmp_path / name / "out")
        e = expect(name, "perfect")
        t = r.csv("pv_cost_by_year")
        assert float(t.loc[t.component == "total", "pv_usd"].iloc[0]) == pytest.approx(e["z_pf"], rel=Z_REL)
        b = r.builds()
        for key in b.index:
            assert b.loc[key, "x"] == pytest.approx(e["builds"].get(key, 0.0), abs=CAP_ABS), (name, key)
        assert r.failing() == []


# ================================================================ known answers T7f, T8b (formulation 10 T8)
KA = [("T7f", "myopic"), ("T8b", "myopic"), ("T8b", "rolling2")]


def toy_matches(r: Run, e: dict) -> list[str]:
    """Differences between a run and the toy's closed form (empty = the toy is reproduced). Used by the mutation tests too."""
    bad = []
    b = r.builds()
    for key in b.index:
        if abs(b.loc[key, "x"] - e["builds"].get(key, 0.0)) > CAP_ABS:
            bad.append(f"x{key} = {b.loc[key, 'x']}")
    for col, want in (("z_pf_pv_usd", e["z_pf"]), ("z_chain_pv_usd", e["z_chain"]), ("z_eval_pv_usd", e["z_chain"])):
        if abs(r.total(col) - want) > Z_REL * want:
            bad.append(f"{col} = {r.total(col)} (want {want})")
    if abs(r.total("regret_pv_usd") - e["regret"]) > Z_REL * e["z_pf"]:
        bad.append(f"regret = {r.total('regret_pv_usd')} (want {e['regret']})")
    return bad


@NEEDS
@pytest.mark.parametrize("name,mode", KA + [("T7f", "perfect"), ("T8b", "perfect")])
def test_toy_builds_by_vintage(run, name, mode):
    r, e = run(name, mode), expect(name, mode)
    b = r.builds()
    assert sorted(b.index) == sorted(e["c_case"]), "builds.csv: one row per candidate and vintage"
    for key in b.index:
        assert b.loc[key, "x"] == pytest.approx(e["builds"].get(key, 0.0), abs=CAP_ABS), (name, mode, key)
        assert b.loc[key, "c_pv_usd"] == pytest.approx(e["c_case"][key], rel=COEF_REL), "c_pv_usd is the case coefficient (item 9)"


@NEEDS
@pytest.mark.parametrize("name,mode", KA)
def test_toy_chain_eval_pf_totals_and_regret(run, name, mode):
    r, e = run(name, mode), expect(name, mode)
    assert toy_matches(r, e) == []
    assert r.total("regret_pv_usd") == pytest.approx(r.total("z_eval_pv_usd") - r.total("z_pf_pv_usd"), abs=1e-6)
    assert r.total("regret_rel") == pytest.approx(e["regret"] / e["z_pf"], abs=1e-9)
    assert r.total("regret_undisc_usd") == pytest.approx(e["regret"], abs=Z_REL * e["z_pf"])       # rho = 0
    for sub, want in (("", e["z_chain"]), ("windows/pf", e["z_pf"]), ("windows/eval", e["z_chain"])):
        t = r.csv("pv_cost_by_year", sub)
        assert float(t.loc[t.component == "total", "pv_usd"].iloc[0]) == pytest.approx(want, rel=Z_REL), sub or "top level = chain"


@NEEDS
@pytest.mark.parametrize("name", ["T7f", "T8b"])
def test_toy_myopic_regret_by_year(run, name):
    """Investment is allocated to the calendar years its annuity is paid (data-schema 5 `pv_cost_by_year`): the myopic chain is
    2 M$ cheaper in 2025 (G annuity 6 vs T 8) and 6 M$ dearer in every later year (the stranded G annuity)."""
    r, e = run(name, "myopic"), expect(name, "myopic")
    t = r.csv("regret", dtype={"year": str}).set_index("year")
    assert list(t.index) == [str(y) for y in e["years"]] + ["total"]
    for y, want in e["regret_by_year"].items():
        assert t.loc[str(y), "regret_pv_usd"] == pytest.approx(want, abs=Z_REL * e["z_pf"]), y
        assert t.loc[str(y), "z_chain_pv_usd"] == pytest.approx(t.loc[str(y), "z_eval_pv_usd"], abs=Z_REL * e["z_pf"]), y
    for col in REGRET_COLS[1:-1]:
        assert t[col].iloc[:-1].sum() == pytest.approx(t.loc["total", col], abs=Z_REL * e["z_pf"]), col


@NEEDS
@pytest.mark.parametrize("name,mode", KA)
def test_toy_foresight_chain_rows(run, name, mode):
    r, e = run(name, mode), expect(name, mode)
    c = r.chain()
    assert list(c.columns) == CHAIN_COLS
    assert c["window"].astype(int).tolist() == list(range(1, len(e["z_win"]) + 1))
    assert c["years"].tolist() == e["win_years"]
    assert c["first_year"].astype(int).tolist() == [int(s.split(";")[0]) for s in e["win_years"]]
    assert c["last_year"].astype(int).tolist() == [int(s.split(";")[-1]) for s in e["win_years"]]
    assert c["t_end"].astype(int).tolist() == e["t_end"] and set(c["eoh"]) == {"truncate"}
    assert c["decided_vintages"].tolist() == e["decided"] and c["fixed_vintages"].tolist() == e["fixed_v"]
    assert c["n_fixed_cols"].astype(int).tolist() == e["n_fixed"], "fixed = earlier vintages alive in the window (item 2e)"
    assert c["n_free_cols"].astype(int).tolist() == e["n_free"]
    assert c["z_window_usd"].astype(float).tolist() == pytest.approx(e["z_win"], rel=Z_REL, abs=1e-3)
    assert c["z_chain_term_usd"].astype(float).tolist() == pytest.approx(e["chain_terms"], rel=Z_REL, abs=1e-3)
    assert c["z_chain_term_usd"].astype(float).sum() == pytest.approx(r.total("z_chain_pv_usd"), rel=Z_REL)
    assert (c[["rows", "cols", "nnz"]].astype(int) > 0).all().all() and (c["status"] != "").all()


@NEEDS
@pytest.mark.parametrize("name,mode", KA)
def test_toy_prices_come_from_the_decision_window(run, name, mode):
    r, e = run(name, mode), expect(name, mode)
    for y, p in e["price"].items():
        assert r.block_price(y) == pytest.approx(p, abs=1e-4), (name, mode, y)
    if (name, mode) == ("T8b", "rolling2"):                 # Nw@2026 interior at c = 100,000 over 2026-2027: PV zero profit, split free
        rent = r.rent("Nw")
        assert rent[2026] + rent[2027] == pytest.approx(100_000, rel=RENT_REL)
    if (name, mode) == ("T8b", "myopic"):
        assert -1e-4 <= r.block_price(2027) <= 30 + 1e-4     # G idle at MC 30, Nw at its limit: any price in [0, 30]


@NEEDS
@pytest.mark.parametrize("name,mode", KA)
def test_toy_stranded_value(run, name, mode):
    r, e = run(name, mode), expect(name, mode)
    s = r.csv("stranded", keep_default_na=False)
    assert list(s.columns) == STRANDED_COLS
    s = s.set_index(["resource_id", "vintage"])
    assert sorted(s.index) == sorted(e["stranded"]), "one row per decided build column with x > 0"
    for key, w in e["stranded"].items():
        row = s.loc[key]
        assert row["column"] == "x" and float(row["x"]) == pytest.approx(D, abs=CAP_ABS)
        assert int(row["decision_window"]) == w["window"]
        assert float(row["c_case_pv_usd"]) == pytest.approx(w["c_case"], rel=COEF_REL)
        assert float(row["c_window_pv_usd"]) == pytest.approx(w["c_win"], rel=COEF_REL)
        assert row["rent_note"] == w["note"], key
        if w["note"] == "":                                                     # `non-unique` rows are not judged (item 7)
            assert float(row["pv_rent_chain_usd"]) == pytest.approx(w["rent"], rel=RENT_REL)
            assert float(row["net_usd_per_unit"]) == pytest.approx(w["rent"] - w["c_case"], abs=RENT_REL * w["c_case"])
            assert float(row["stranded_usd"]) == pytest.approx(w["usd"], abs=RENT_REL * w["c_case"] * D)
            assert float(row["stranded_usd"]) == pytest.approx(max(0.0, -float(row["net_usd_per_unit"])) * float(row["x"]), abs=1e-3)


@NEEDS
@pytest.mark.parametrize("name,mode", KA)
def test_toy_chain_tables_capacity_and_window_outputs(run, name, mode):
    r, e = run(name, mode), expect(name, mode)
    years, res = _toy(name)
    cap = r.csv("capacity_by_year").set_index(["resource_id", "year"])
    for rid, p in res.items():
        for y in years:
            new = sum(q for (rr, v), q in e["builds"].items() if rr == rid and survives(v, y, p["n"]))
            assert cap.loc[(rid, y), "total"] == pytest.approx(new, abs=CAP_ABS), (rid, y)
    obj = r.csv("objective")
    assert float(obj.loc[obj.component == "total", "pv_usd"].sum()) == pytest.approx(e["z_chain"], rel=Z_REL)
    assert set(r.csv("zone_hourly").year) == set(years) and r.csv("zone_hourly").unserved_mw.abs().max() <= CAP_ABS
    n_win = len(e["z_win"])
    dirs = sorted(p.name for p in (r.out / "windows").iterdir())
    assert dirs == sorted([f"w{j:02d}" for j in range(1, n_win + 1)] + ["pf", "eval"])
    for j, (w, _dec, _t) in enumerate(windows(years, 1 if mode == "myopic" else 2), start=1):
        sub = f"windows/w{j:02d}"
        for f in ("builds", "capacity_by_year", "pv_cost_by_year", "objective", "health", "zone_hourly", "rents", "dispatch", "build_cert"):
            assert (r.out / sub / f"{f}.csv").exists(), (sub, f)
        assert sorted(set(r.csv("zone_hourly", sub).year)) == w, "a window writes its own years, provisional ones included"
        t = r.csv("pv_cost_by_year", sub)
        assert float(t.loc[t.component == "total", "pv_usd"].iloc[0]) == pytest.approx(e["z_win"][j - 1], rel=Z_REL, abs=1e-3)
        assert r.failing(sub) == []
    for f in ("objective", "pv_cost_by_year", "health"):
        assert (r.out / "windows" / "eval" / f"{f}.csv").exists(), f
    assert (r.out / "windows" / "pf" / "builds.csv").exists()
    w1 = r.builds("windows/w01")
    g_win = 60_000 if mode == "myopic" else 120_000          # window 1 of rolling(2) ends 2026: 2 annuities
    assert w1.loc[("G", 2025), "c_pv_usd"] == pytest.approx(g_win, rel=COEF_REL), "window outputs carry the window coefficient"
    if (name, mode) == ("T8b", "rolling2"):
        assert w1.loc[("Nw", 2026), "x"] == pytest.approx(D, abs=CAP_ABS) and w1.loc[("Nw", 2026), "c_pv_usd"] == pytest.approx(50_000, rel=COEF_REL)
        assert ("T", 2025) not in r.builds("windows/w02").index, "T@2025 is dead before window 2: no column (item 2e)"


# ================================================================ health g1-g3, fingerprints, regret switch
@NEEDS
@pytest.mark.parametrize("name,mode", KA + [("T7q", "myopic"), ("T7b", "myopic"), ("T7c", "rolling2")])
def test_health_g1_g2_g3_and_every_window_check_pass_on_good_runs(run, name, mode):
    r = run(name, mode)
    for c in G_CHECKS:
        assert r.status(c) == "pass", (name, mode, c)
    assert r.failing() == []
    assert r.status("price_setter.unexplained") == "pass" and r.status("my.zero_profit") == "pass"
    h = r.health()
    assert h.loc[h.check_id.isin(G_CHECKS[:3]), "family"].eq("my").all()
    assert h.check_id.is_unique
    assert r.run_json()["health"] == "pass"


@NEEDS
@pytest.mark.parametrize("name,mode,n_win", [("T7f", "myopic", 2), ("T8b", "myopic", 3), ("T8b", "rolling2", 2), ("T8b", "rolling3", 1)])
def test_fingerprints_per_window_and_chain(run, name, mode, n_win):
    j = run(name, mode).run_json()
    hexes = [j["fingerprint"], j["input_fingerprint"], *j["window_fingerprints"]]
    assert len(j["window_fingerprints"]) == n_win and len(set(j["window_fingerprints"])) == n_win
    assert all(re.fullmatch(r"[0-9a-f]{64}", h) for h in hexes)
    assert j["fingerprint"] not in j["window_fingerprints"] and j["fingerprint"] != j["input_fingerprint"]
    assert len(j["windows"]) == n_win


@NEEDS
def test_fingerprint_is_reproducible_and_separates_modes(run, tmp_path):
    a = run("T8b", "myopic")
    b = Run(stage("T8b", tmp_path, **MODES["myopic"]), tmp_path / "out")
    ja, jb, jr = a.run_json(), b.run_json(), run("T8b", "rolling2").run_json()
    for key in ("fingerprint", "window_fingerprints", "input_fingerprint"):
        assert ja[key] == jb[key], key
    assert ja["fingerprint"] != jr["fingerprint"] and ja["input_fingerprint"] != jr["input_fingerprint"]
    assert ja["window_fingerprints"][0] != jr["window_fingerprints"][0], "W_1 and T_end_1 differ between myopic and rolling(2)"
    for f in (*CHAIN_FILES, "builds.csv", "objective.csv", "zone_hourly.csv", "windows/w02/builds.csv"):
        assert (a.out / f).read_bytes() == (b.out / f).read_bytes(), f"canonical output {f} differs between two identical runs"


@NEEDS
def test_regret_off_solves_windows_only(run, tmp_path, solver_hook):
    on, e = run("T8b", "myopic"), expect("T8b", "myopic")
    snaps = solver_hook()
    off = Run(stage("T8b", tmp_path, **MODES["myopic_noregret"]), tmp_path / "out")
    assert len(snaps) == 3, "my.regret = off: J* solves, no PF and no evaluation LP (item 4)"
    assert off.status("my.regret_sign") == "skipped" and off.status("my.chain") != "fail" and off.failing() == []
    t = off.csv("regret", dtype={"year": str}).set_index("year")
    assert list(t.columns) == REGRET_COLS[1:]
    assert t.loc["total", "z_chain_pv_usd"] == pytest.approx(e["z_chain"], rel=Z_REL)
    blank = [c for c in t.columns if c.startswith(("z_pf", "z_eval", "regret"))]
    assert t[blank].isna().all().all(), "pf, eval and regret columns are blank under my.regret = off"
    assert sorted(p.name for p in (off.out / "windows").iterdir()) == ["w01", "w02", "w03"]
    for f in ("builds.csv", "foresight_chain.csv", "stranded.csv", "zone_hourly.csv"):
        assert (off.out / f).read_bytes() == (on.out / f).read_bytes(), f"{f}: the chain does not depend on my.regret"


@NEEDS
def test_regret_on_solves_j_star_plus_two(tmp_path, solver_hook):
    snaps = solver_hook()
    Run(stage("T8b", tmp_path, **MODES["myopic"]), tmp_path / "out")
    assert len(snaps) == 5, "solves per run: J* (+2 when my.regret = on)"


@NEEDS
def test_rolling_k1_equals_myopic(run):
    a, b = run("T8b", "myopic"), run("T8b", "rolling1")
    for f in (*CHAIN_FILES, "builds.csv", "capacity_by_year.csv", "objective.csv", "pv_cost_by_year.csv", "zone_hourly.csv",
              "dispatch.csv", "rents.csv", "health.csv", "windows/w03/builds.csv", "windows/pf/builds.csv"):
        assert (a.out / f).read_bytes() == (b.out / f).read_bytes(), f


# ================================================================ window LP structure (7.0.11 item 2), read at the solver entry
def _split(snaps, years):
    """(window snaps in solve order, PF snap, evaluation snap) of a run with regret on and no single-window chain."""
    full = [s for s in snaps if s.years == years]
    wins = [s for s in snaps if s.years != years]
    ev = [s for s in full if s.fixed().all()]
    pf = [s for s in full if not s.fixed().all()]
    assert len(ev) == 1 and len(pf) == 1, f"expected one PF and one evaluation LP, got {len(pf)} / {len(ev)}"
    return sorted(wins, key=lambda s: s.years), pf[0], ev[0]


@NEEDS
@pytest.mark.parametrize("name,mode,k", [("T7f", "myopic", 1), ("T8b", "myopic", 1), ("T8b", "rolling2", 2)])
def test_window_lp_columns_bounds_costs(tmp_path, solver_hook, name, mode, k):
    snaps = solver_hook()
    r = Run(stage(name, tmp_path, **MODES[mode]), tmp_path / "out")
    years, res = _toy(name)
    e = expect(name, mode)
    wins, pf, ev = _split(snaps, years)
    plan = windows(years, k)
    assert [s.years for s in wins] == [w for w, _d, _t in plan]
    xhat = r.builds()["x"].to_dict()
    seen_fixed: dict = {}
    for j, (s, (w, _dec, t_end)) in enumerate(zip(wins, plan), start=1):
        t_end = years[-1] if t_end is None else t_end
        free = {(rid, v) for rid in res for v in w}
        fixed = {(rid, v) for rid, p in res.items() for v in years if v < w[0] and any(survives(v, y, p["n"]) for y in w)}
        assert set(s.x) == free | fixed, f"window {j}: x columns = free vintages of W_j + earlier vintages alive in W_j, nothing else"
        assert s.lp.cols["K"].size == len(res) * len(w), "cap_acc form in every window, also a one-year window (item 2f)"
        assert s.integrality is None or not np.any(s.integrality), "L1: every window is a continuous LP"
        for key in free:
            i, p = s.x[key], res[key[0]]
            c_win = p["a"] * min(p["n"], t_end - key[1] + 1)
            assert s.vec["c"][i] == pytest.approx(c_win * s.cost_factor, rel=COEF_REL), f"window {j} cost of {key}"
            assert s.vec["col_lo"][i] == 0.0
            assert s.vec["col_hi"][i] == (np.inf if np.isinf(p["xmax"][key[1]]) else p["xmax"][key[1]] * s.k_p), f"case X^max of {key}"
        for key in fixed:
            i = s.x[key]
            assert s.vec["c"][i] == 0.0, f"window {j}: fixed column {key} has objective coefficient 0 (F8-0-1)"
            assert s.vec["col_lo"][i] == s.vec["col_hi"][i], f"window {j}: {key} not fixed"
            assert s.vec["col_lo"][i] / s.k_p == pytest.approx(xhat[key], rel=1e-12, abs=1e-12)
            assert seen_fixed.setdefault(key, s.vec["col_lo"][i]) == s.vec["col_lo"][i], "x-hat is carried without rounding"
        for y in w:
            assert np.array_equal(s.use_cost(y), pf.use_cost(y)), f"window {j}: omega w VOLL of {y} equals the PF coefficient bit for bit"
    assert set(ev.x) == set(pf.x) == {(rid, v) for rid in res for v in years}
    for key, i in ev.x.items():
        assert ev.vec["c"][i] == pf.vec["c"][pf.x[key]] == pytest.approx(e["c_case"][key] * ev.cost_factor, rel=COEF_REL)
        assert ev.vec["col_lo"][i] / ev.k_p == pytest.approx(xhat[key], rel=1e-12, abs=1e-12)
    assert np.array_equal(ev.a.data, pf.a.data) and np.array_equal(ev.a.indices, pf.a.indices), "evaluation LP = PF LP with builds fixed"


# ================================================================ T8d myopic PRM (fixture over T7q) and my.window_feasible
@NEEDS
def test_t8d_myopic_prm_on_t7q(run):
    r = run("T7q", "myopic")
    c = r.chain()
    assert c["z_window_usd"].astype(float).tolist() == pytest.approx([29_087_500, 31_996_250], rel=Z_REL)
    assert c["n_fixed_cols"].astype(int).tolist() == [0, 0], "n = L = 1: the 2025 vintage is dead before window 2"
    b = r.builds()
    for key, q in {("base", 2025): 100, ("peaker", 2025): 31.25, ("base", 2026): 110, ("peaker", 2026): 34.375}.items():
        assert b.loc[key, "x"] == pytest.approx(q, rel=1e-9), key
    cp = r.csv("capacity_price").set_index("year")
    for y in (2025, 2026):
        assert cp.loc[y, "kappa_mw_yr"] == pytest.approx(62_500, rel=RENT_REL)
        assert cp.loc[y, "class"] == "PRM_MARGINAL_BUILD"
        assert set(cp.loc[y, "setter_ids"].split(";")) == {f"base@{y}", f"peaker@{y}"}, "setters are the window's free columns"
    for col in ("z_pf_pv_usd", "z_chain_pv_usd", "z_eval_pv_usd"):
        assert r.total(col) == pytest.approx(61_083_750, rel=Z_REL), col
    assert abs(r.total("regret_pv_usd")) <= Z_REL * 61_083_750
    assert r.status("my.window_feasible") == "pass" and r.failing() == []


def _strand_the_requirement(cd: Path, cfg: dict) -> None:
    """T7q with n = L = 2 and nothing buildable in 2026: the case-level precheck passes (2025 vintages are unbounded and still
    alive in 2026), but a myopic window 1 builds UCAP for Req_2025 = 115 only, so window 2 misses Req_2026 = 126.5 by 11.5 MW."""
    for table, fn in (("resources", lambda d: d.assign(life_yr=2, tech_life_yr=2)),
                      ("candidate_by_vintage", lambda d: d.assign(xmax_mw=np.where(d.build_year == 2026, 0.0, d.xmax_mw.astype(float))))):
        f = cd / f"{table}.csv"
        fn(pd.read_csv(f, float_precision="round_trip")).to_csv(f, index=False)
        cfg["tables"][table]["sha256"] = hashlib.sha256(f.read_bytes()).hexdigest()


def test_harness_control_window_feasible_fixture_is_feasible_under_perfect(tmp_path):
    r = Run(stage("T7q", tmp_path, version=None, edit=_strand_the_requirement), tmp_path / "out")
    assert r.failing() == []
    b = r.builds()
    ucap_2026 = 0.9 * b.loc[("base", 2025), "x"] + 0.8 * b.loc[("peaker", 2025), "x"]
    assert ucap_2026 >= 126.5 - 1e-6 and b.loc[("base", 2026), "x"] == 0 == b.loc[("peaker", 2026), "x"]


@NEEDS
def test_window_feasible_fails_with_deficit_and_keeps_finished_windows(tmp_path):
    cd = stage("T7q", tmp_path, edit=_strand_the_requirement, **MODES["myopic"])
    r = Run(cd, tmp_path / "out", must_finish=False)
    assert r.status("my.window_feasible") == "fail"
    h = r.health().set_index("check_id").loc["my.window_feasible"]
    assert float(h["value"]) == pytest.approx(11.5, abs=1e-6), "deficit MW of window 2, year 2026"
    assert "2026" in str(h["detail"])
    w1 = r.builds("windows/w01")
    assert 0.9 * w1.loc[("base", 2025), "x"] + 0.8 * w1.loc[("peaker", 2025), "x"] == pytest.approx(115, abs=1e-6)
    assert not (r.out / "windows" / "w02" / "builds.csv").exists(), "the precheck runs before LP_2 is built"
    if (r.out / "run.json").exists():
        assert r.run_json().get("health") != "pass"


# ================================================================ T8c: rolling with k >= N is perfect foresight, byte for byte
def _mask_text(text: str) -> str:
    skip = ("- run_id:", "- fingerprint")
    return "\n".join(l for l in text.splitlines()
                     if not l.lower().startswith(skip) and not any(k in l for k in FORESIGHT_KEYS + ("my.ts", "my.eoh")))


def assert_same_canonical_outputs(base: Path, other: Path, extra_ok: bool) -> None:
    """Every Gate 7 canonical file of `base` equals `other` (run.json and health_report.md aside; assumptions.md masked).
    With `extra_ok` the item-9 files and the item-8 health rows of `other` are extra."""
    names = sorted(p.name for p in base.iterdir() if p.name not in ("run.json", "health_report.md"))
    got = sorted(p.name for p in other.iterdir() if p.name not in ("run.json", "health_report.md"))
    extra = sorted(set(got) - set(names))
    assert set(names) <= set(got), sorted(set(names) - set(got))
    assert extra == (sorted([*CHAIN_FILES, "windows"]) if extra_ok else []), extra
    for f in names:
        a, b = (base / f).read_bytes(), (other / f).read_bytes()
        if f == "assumptions.md":
            a, b = (_mask_text(t.decode()) for t in (a, b))
        elif f == "health.csv" and extra_ok:
            hb = pd.read_csv(other / f, dtype=str, keep_default_na=False)
            assert set(G_CHECKS[:3]) <= set(hb.check_id), "item-8 rows are written also for a single window"
            a = pd.read_csv(base / f, dtype=str, keep_default_na=False).to_csv(index=False)
            b = hb[~hb.check_id.isin(G_CHECKS)].to_csv(index=False)
        assert a == b, f"{f} differs"


@NEEDS
@pytest.mark.parametrize("extra", [0, 1], ids=["k=N", "k=N+1"])
@pytest.mark.parametrize("name", G7_TOYS + ["T7f", "T8b"])
def test_t8c_rolling_k_ge_n_is_perfect_byte_for_byte(tmp_path, solver_hook, name, extra):
    n = len(_cfg(CASES / name)["switches"]["my.years"])
    snaps = solver_hook()
    pf = Run(stage(name, tmp_path / "pf", **MODES["perfect"]), tmp_path / "pf" / "out")
    assert len(snaps) == 1
    ro = Run(stage(name, tmp_path / "ro", **rolling(n + extra)), tmp_path / "ro" / "out")
    assert len(snaps) == 2, "one window; no PF and no evaluation solve (item 11)"
    assert_same_lp(snaps[0], snaps[1])
    assert snaps[0].sol.objective == snaps[1].sol.objective, "Z bit-identical"
    c = ro.chain()
    assert len(c) == 1 and int(c.n_fixed_cols[0]) == 0 and c.years[0] == ";".join(map(str, snaps[0].years))
    z = [ro.total(col) for col in ("z_pf_pv_usd", "z_chain_pv_usd", "z_eval_pv_usd")]
    assert z[0] == z[1] == z[2] == float(c.z_window_usd[0]), "Z^PF = Z^eval = Z^chain := the window objective"
    t = pf.csv("pv_cost_by_year")
    z0 = float(t.loc[t.component == "z0", "pv_usd"].sum())
    assert z[0] + z0 == pytest.approx(float(t.loc[t.component == "total", "pv_usd"].iloc[0]), rel=1e-12)
    assert ro.total("regret_pv_usd") == 0.0, "regret is 0 exactly"
    assert_same_canonical_outputs(pf.out, ro.out, extra_ok=True)
    assert sorted(p.name for p in (ro.out / "windows").iterdir()) == ["w01"]
    assert ro.failing() == [] and len(ro.run_json()["window_fingerprints"]) == 1


def _first_lp(cd: Path, tmp: Path, solver_hook) -> Snap:
    from capex.run import run_case
    snaps = solver_hook(abort=True)
    with pytest.raises(_Abort):
        run_case(cd, tmp / "out")
    return snaps[-1]


def test_harness_control_rts_gmlc_x_my_lp_is_captured_without_a_solve(tmp_path, solver_hook):
    s = _first_lp(CASES / "rts_gmlc_x_my", tmp_path, solver_hook)
    assert s.years == [2025, 2030, 2035, 2040] and s.a.shape[0] > 100_000


@NEEDS
@pytest.mark.parametrize("k", [4, 5])
def test_t8c_rolling_k_ge_n_rts_gmlc_x_my_lp_identity(tmp_path, solver_hook, k):
    """T8c on `rts_gmlc_x_my` (N = 4): the single window LP is the perfect-foresight LP byte for byte. The LP is taken at the
    solver entry and the solve is skipped (fast tier); Z and the outputs of this case are judged in the Actions runs (C8-1)."""
    pf = _first_lp(stage("rts_gmlc_x_my", tmp_path / "pf", **MODES["perfect"]), tmp_path / "pf", solver_hook)
    f08 = _first_lp(CASES / "rts_gmlc_x_my", tmp_path / "f08", solver_hook)
    ro = _first_lp(stage("rts_gmlc_x_my", tmp_path / "ro", **rolling(k)), tmp_path / "ro", solver_hook)
    assert_same_lp(f08, pf)
    assert_same_lp(pf, ro)


# ================================================================ A10: `perfect` (default or explicit) is F-0.8
EXPLICIT_DEFAULTS = {"my.foresight": "perfect", "my.ts": "shared", "my.eoh": "truncate"}


@pytest.mark.parametrize("name", ["T7b", "T7h", "T7q"])
def test_a10_f08_explicit_defaults_equal_the_committed_case(tmp_path, solver_hook, name):
    """Passes on the Gate 7 code and must keep passing: explicit `perfect` / `shared` / `truncate` in an F-0.8 case change nothing."""
    snaps = solver_hook()
    a = Run(stage(name, tmp_path / "a", version=None), tmp_path / "a" / "out")
    b = Run(stage(name, tmp_path / "b", version=None, switches=EXPLICIT_DEFAULTS), tmp_path / "b" / "out")
    assert len(snaps) == 2
    assert_same_lp(snaps[0], snaps[1])
    assert snaps[0].sol.objective == snaps[1].sol.objective
    assert_same_canonical_outputs(a.out, b.out, extra_ok=False)


@NEEDS
@pytest.mark.parametrize("explicit", [False, True], ids=["default", "explicit"])
@pytest.mark.parametrize("name", G7_TOYS)
def test_a10_f09_perfect_equals_f08(tmp_path, solver_hook, name, explicit):
    """7.0.10 / 7.0.11 item 11 (T7a carry): no window loop, LP and canonical outputs of the F-0.8 case, none of the item-9 files or
    item-8 health rows."""
    snaps = solver_hook()
    a = Run(stage(name, tmp_path / "a", version=None), tmp_path / "a" / "out")
    b = Run(stage(name, tmp_path / "b", switches=EXPLICIT_DEFAULTS if explicit else None), tmp_path / "b" / "out")
    assert len(snaps) == 2, "perfect: one solve, no window loop"
    assert_same_lp(snaps[0], snaps[1])
    assert snaps[0].sol.objective == snaps[1].sol.objective
    assert_same_canonical_outputs(a.out, b.out, extra_ok=False)
    assert not set(G_CHECKS) & set(b.health().check_id)
    assert not any(k in b.run_json() for k in ("window_fingerprints", "windows"))


# ================================================================ loader rules (7.0.1; data-schema 6 rule 14)
def _load(tmp: Path, version: str, switches: dict, base: tuple = ("my.mode", "my.years", "my.tail_years", "my.discount_rate")):
    from capex.data import load_case
    keep = {k: v for k, v in _cfg(CASES / "T7f")["switches"].items() if k in base}
    return load_case(stage("T7f", tmp, version=version, drop=tuple(_cfg(CASES / "T7f")["switches"]), switches={**keep, **switches}))


VALID = {
    "myopic": {"my.foresight": "myopic"},
    "myopic_regret_on": {"my.foresight": "myopic", "my.regret": "on"},
    "myopic_regret_off": {"my.foresight": "myopic", "my.regret": "off"},
    "rolling_1": {"my.foresight": "rolling", "my.foresight_window": 1},
    "rolling_2_regret_off": {"my.foresight": "rolling", "my.foresight_window": 2, "my.regret": "off"},
    "rolling_window_beyond_n": {"my.foresight": "rolling", "my.foresight_window": 7},
    "perfect_explicit": {"my.foresight": "perfect"},
    "perfect_default": {},
}
INVALID = {                                                   # id -> (version, switches, text the DataError must contain or None)
    "rolling_without_window": ("F-0.9", {"my.foresight": "rolling"}, "my.foresight_window"),
    "window_with_perfect": ("F-0.9", {"my.foresight": "perfect", "my.foresight_window": 2}, "my.foresight_window"),
    "window_with_default_perfect": ("F-0.9", {"my.foresight_window": 2}, "my.foresight_window"),
    "window_with_myopic": ("F-0.9", {"my.foresight": "myopic", "my.foresight_window": 1}, "my.foresight_window"),
    "window_zero": ("F-0.9", {"my.foresight": "rolling", "my.foresight_window": 0}, "my.foresight_window"),
    "window_negative": ("F-0.9", {"my.foresight": "rolling", "my.foresight_window": -1}, "my.foresight_window"),
    "window_float": ("F-0.9", {"my.foresight": "rolling", "my.foresight_window": 2.0}, "my.foresight_window"),
    "window_str": ("F-0.9", {"my.foresight": "rolling", "my.foresight_window": "2"}, "my.foresight_window"),
    "window_bool": ("F-0.9", {"my.foresight": "rolling", "my.foresight_window": True}, "my.foresight_window"),
    "foresight_unknown": ("F-0.9", {"my.foresight": "limited"}, "my.foresight"),
    "regret_unknown": ("F-0.9", {"my.foresight": "myopic", "my.regret": "maybe"}, "my.regret"),
    "regret_with_perfect": ("F-0.9", {"my.foresight": "perfect", "my.regret": "on"}, "my.regret"),
    "regret_with_default_perfect": ("F-0.9", {"my.regret": "off"}, "my.regret"),
    "f08_myopic": ("F-0.8", {"my.foresight": "myopic"}, "my.foresight"),
    "f08_rolling": ("F-0.8", {"my.foresight": "rolling", "my.foresight_window": 2}, "my.foresight"),
    "f08_window_key": ("F-0.8", {"my.foresight_window": 2}, "my.foresight_window"),
    "f08_regret_key": ("F-0.8", {"my.regret": "on"}, "my.regret"),
}
SINGLE = {"foresight": {"my.foresight": "myopic"}, "foresight_perfect": {"my.foresight": "perfect"},
          "window": {"my.foresight_window": 2}, "regret": {"my.regret": "off"}}


@NEEDS
@pytest.mark.parametrize("key", sorted(VALID))
def test_loader_accepts_valid_foresight_configs(tmp_path, key):
    assert _load(tmp_path, "F-0.9", VALID[key]).my is not None


def test_loader_f08_explicit_perfect_stays_valid(tmp_path):
    assert _load(tmp_path, "F-0.8", {"my.foresight": "perfect"}).my is not None


@NEEDS
@pytest.mark.parametrize("key", sorted(INVALID))
def test_loader_rejects_invalid_foresight_configs(tmp_path, key):
    from capex.errors import DataError
    _load(tmp_path / "ok", "F-0.9", VALID["rolling_1"])              # control: the F-0.9 loader reads the valid neighbour
    version, switches, text = INVALID[key]
    with pytest.raises(DataError) as err:
        _load(tmp_path / "bad", version, switches)
    assert text in str(err.value), f"the DataError names the key: {err.value}"


@NEEDS
@pytest.mark.parametrize("key", sorted(SINGLE))
def test_loader_rejects_foresight_keys_without_multi(tmp_path, key):
    """Sub-switch rule A1: every my.* key other than my.mode is a DataError unless my.mode = multi (the toy loads as `single`)."""
    from capex.errors import DataError
    assert _load(tmp_path / "ok", "F-0.9", {"my.mode": "single"}, base=()).my is None          # control
    with pytest.raises(DataError) as err:
        _load(tmp_path / "bad", "F-0.9", {"my.mode": "single", **SINGLE[key]}, base=())
    assert next(iter(SINGLE[key])) in str(err.value)


# ================================================================ mutation hooks M30-M32 (7.0.11 item 10)
def _c_case_over_c_window(res, years, w, key) -> float:
    """c^case / c^(j) of a free column: annuities to the case horizon end over annuities to the window end (rho = 0, FOM 0)."""
    t_win = years[-1] if w[-1] == years[-1] else years[years.index(w[-1]) + 1] - 1
    n = res[key[0]]["n"]
    return min(n, years[-1] - key[1] + 1) / min(n, t_win - key[1] + 1)


def _mutated(tmp_path, solver_hook, name, mode, mutate) -> Run:
    solver_hook(mutate=mutate)
    return Run(stage(name, tmp_path, **MODES[mode]), tmp_path / "mut", must_finish=False)


def _control_clean(run, name, mode):
    r = run(name, mode)
    assert r.failing() == [] and all(r.status(c) == "pass" for c in G_CHECKS), "control run must be clean"
    assert toy_matches(r, expect(name, mode)) == []


@NEEDS
@pytest.mark.parametrize("name", ["T7f", "T8b"])
def test_m30_window_end_not_truncated_fails_the_toy_and_zero_profit(run, tmp_path, solver_hook, name):
    """M30: c^(j) := c^case in every window. The myopic chain then builds T (regret 0), and the window's zero-profit check
    against its own closed form c^(j) sees an unbuilt G whose rent (80,000) exceeds its window cost (60,000)."""
    _control_clean(run, name, "myopic")
    years, res = _toy(name)
    hits = {"n": 0}

    def mutate(lp, _snaps):
        w, xs = lp_years(lp), x_columns(lp)
        if w == years:
            return
        for key, i in xs.items():
            ratio = _c_case_over_c_window(res, years, w, key) if key[1] in w else 1.0
            if ratio != 1.0 and lp.col_lo[i] != lp.col_hi[i]:
                lp.c[i] *= ratio
                hits["n"] += 1
    m = _mutated(tmp_path, solver_hook, name, "myopic", mutate)
    assert hits["n"] >= 1, f"vacuity guard: {hits}"
    b = m.builds()
    assert b.loc[("T", 2025), "x"] == pytest.approx(D, abs=CAP_ABS) and b.loc[("G", 2025), "x"] == pytest.approx(0, abs=CAP_ABS)
    assert toy_matches(m, expect(name, "myopic")) != [], "the toy must see M30"
    assert abs(m.total("regret_pv_usd")) <= Z_REL * expect(name, "myopic")["z_pf"], "M30 chain = perfect foresight"
    failing = m.failing()
    assert "my.zero_profit" in failing or any(c.startswith("build.") for c in failing), f"my.zero_profit / C4 must fail: {failing}"


@NEEDS
@pytest.mark.parametrize("name", ["T7f", "T8b"])
def test_m31_fixed_vintage_keeps_its_cost_fails_chain(run, tmp_path, solver_hook, name):
    """M31: a fixed earlier vintage carries c^case instead of 0. The argmin is unchanged; only my.chain (legs i, iii) can see it."""
    _control_clean(run, name, "myopic")
    years, res = _toy(name)
    e = expect(name, "myopic")
    hits = {"n": 0, "unexpected": []}

    def mutate(lp, _snaps):
        w = lp_years(lp)
        if w == years:
            return
        for key, i in x_columns(lp).items():
            if key[1] < w[0]:
                if not (lp.c[i] == 0.0 and lp.col_lo[i] == lp.col_hi[i]):
                    hits["unexpected"].append(key)                  # asserted after the run (an exception here would be swallowed)
                lp.c[i] = e["c_case"][key] * lp.scaling.cost_factor
                hits["n"] += int(lp.col_lo[i] > 0)
    m = _mutated(tmp_path, solver_hook, name, "myopic", mutate)
    assert hits["unexpected"] == [], "before the mutation every earlier-vintage column must be fixed with cost 0"
    assert hits["n"] >= 1, f"vacuity guard (a fixed column with x-hat > 0 must be hit): {hits}"
    assert m.status("my.chain") == "fail", m.failing()
    b = m.builds()
    for key in b.index:
        assert b.loc[key, "x"] == pytest.approx(e["builds"].get(key, 0.0), abs=CAP_ABS), "M31 does not change the builds"


@NEEDS
def test_m32_next_vintage_fixed_instead_of_decided_one_fails_chain(run, tmp_path, solver_hook):
    """M32 on T8b rolling(2): after window 1 the vintage 2026 (provisional) is fixed instead of 2025, so in window 2 its columns
    arrive with bounds x = x-provisional and cost 0. my.chain legs (i) (fixed columns exactly those of item 2e) and (ii) (every
    free column carries the case bounds) must fail; the builds do not change (Nw@2026 = 100 either way)."""
    _control_clean(run, "T8b", "rolling2")
    years, _res = _toy("T8b")
    e = expect("T8b", "rolling2")
    hits = {"n": 0}

    def mutate(lp, snaps):
        if lp_years(lp) != [2026, 2027]:
            return
        first = [s for s in snaps if s.years == [2025, 2026] and s.sol is not None]
        if len(first) != 1:                                         # asserted after the run through the vacuity guard
            return
        for key, i in x_columns(lp).items():
            if key[1] == 2026:
                q = float(first[0].sol.x[first[0].x[key]])
                lp.col_lo[i] = lp.col_hi[i] = q
                lp.c[i] = 0.0
                hits["n"] += 1
    m = _mutated(tmp_path, solver_hook, "T8b", "rolling2", mutate)
    assert hits["n"] == 3, f"vacuity guard (window 1 solved first, then the three 2026 columns of window 2): {hits}"
    assert m.status("my.chain") == "fail", m.failing()
    b = m.builds()
    for key in b.index:
        assert b.loc[key, "x"] == pytest.approx(e["builds"].get(key, 0.0), abs=CAP_ABS), "M32 does not change the builds here"
