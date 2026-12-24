"""Verifier tests, G7-5: planning reserve margin `ra.prm` (formulation 7.9, 8 hook 17, 10 T7p/T7q; data-schema 3.7, 5, 6
rule 13; DECISIONS 104 F7-2-1 for M28/M29). Written from the spec only, before `ra.prm` was built.

Passing today: the verifier's closed forms (not `capex` code), case files/provenance, a scipy reference LP built from the case
files, and T7p_off solved by the product. Everything that needs `ra.prm` is strict xfail until G7-6.

Interface assumptions (the spec gives names, not all layouts; adjust the helpers only, and say so): outputs capacity_price.csv,
capacity_mix.csv (7.9.4 columns), rents.csv gains ucap_mw/cap_rev, builds.csv/capacity_price year keys as in G7-3; the
DEGENERATE sub-tag appears in the `class` string; health rows prm.recompute, prm.zero_profit, capacity_price.unexplained;
LP row block lp.rows["prm"] (one row per year). The M28/M29 mutations scale that row's lower bound by a unit-free ratio.
"""
from __future__ import annotations

import dataclasses
import hashlib
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from scipy.optimize import linprog

REPO = Path(__file__).resolve().parents[1]
CASES = REPO / "cases"
PRM_CASES = ["T7p_a", "T7p_b", "T7p_c", "T7p_inert", "T7q"]
ALL = ["T7p_off"] + PRM_CASES
PROV = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
Z_REL, REL, ABS = 1e-9, 1e-6, 1e-6
G76 = pytest.mark.xfail(strict=True, reason="Gate 7 G7-6: ra.prm not built")


# ================================================================ verifier's closed forms (formulation 7.9.3, 10)
H = 8760.0
C_B, C_P, MC_B, MC_P, EB, EP = 100_050.0, 50_000.0, 20.0, 60.0, 0.9, 0.8


def closed_a(load=100.0):
    req = load * 1.15
    xb = load
    xp = (req - EB * xb) / EP
    kappa = C_P / EP                                   # peaker never runs: R = 0
    price = MC_B + (C_B - EB * kappa) / H              # base interior: R + eps kappa = C
    z = C_B * xb + C_P * xp + MC_B * H * load
    return dict(xb=xb, xp=xp, kappa=kappa, price=price, z=z, req=req)


Z_OFF = C_B * 100 + MC_B * H * 100
PRICE_OFF = MC_B + C_B / H
DEFICIT_C = 115.0 - (EB * 100 + EP * 10)


def test_closed_forms_match_spec_numbers():
    a, a26 = closed_a(), closed_a(110.0)
    assert Z_OFF == 27_525_000 and PRICE_OFF == pytest.approx(31.4212, abs=5e-5)
    assert (a["xp"], a["kappa"], a["price"], a["z"]) == pytest.approx((31.25, 62_500, 25.0, 29_087_500), rel=1e-12)
    assert a["kappa"] / 365 == pytest.approx(171.23, abs=5e-3)
    assert (a26["xp"], a26["z"], a26["req"]) == pytest.approx((34.375, 31_996_250, 126.5), rel=1e-12)
    assert a["z"] + a26["z"] == pytest.approx(61_083_750, rel=1e-12)
    assert DEFICIT_C == pytest.approx(17.0)
    assert 100 * 0.8 < EB * 100                        # inert: Req 80 below UCAP 90 of the energy optimum
    assert C_P + MC_P * H > C_B + MC_B * H             # base is the energy-only choice
    assert C_B / EB > C_P / EP                         # peaker is the cheaper accredited MW


# ================================================================ case files
def _cfg(cd: Path) -> dict:
    return yaml.safe_load((cd / "case.yaml").read_text())


@pytest.mark.parametrize("name", ALL)
def test_case_files_pins_switches_provenance(name):
    cd = CASES / name
    cfg = _cfg(cd)
    assert cfg["case_id"] == name and cfg["formulation_version"] == "F-0.8" and cfg["audit_profile"] == "exact"
    assert cfg["model_year"] == 2025
    assert cfg["switches"].get("ra.prm", "off") == ("off" if name == "T7p_off" else "on")
    assert ("elcc" in cfg["tables"]) == ("ra_requirement" in cfg["tables"]) == (name != "T7p_off")
    for t, spec in cfg["tables"].items():
        f = cd / spec["file"]
        assert f.exists(), (t, f)
        if "sha256" in spec:
            assert hashlib.sha256(f.read_bytes()).hexdigest() == spec["sha256"], f"stale pin {name}/{t}"
        if t in ("deflator", "sources", "load", "periods", "finance"):
            continue
        df = pd.read_csv(f)
        assert set(PROV) <= set(df.columns), t
        if len(df):
            assert (df.method == "assumed").all() and (df.confidence == "low").all()
            assert (df.source_id == "toy_spec").all() and df.basis.str.contains("T7").all()


@pytest.mark.parametrize("name", PRM_CASES)
def test_case_prm_tables_complete(name):
    cd = CASES / name
    years = _cfg(cd)["switches"].get("my.years", [2025])
    res, elcc = pd.read_csv(cd / "resources.csv"), pd.read_csv(cd / "elcc.csv")
    req = pd.read_csv(cd / "ra_requirement.csv")
    assert sorted(zip(elcc["class"], elcc.year)) == sorted((c, y) for c in set(res.elcc_class) for y in years)
    assert sorted(req.year) == years and (req.area == "system").all()
    want = {"T7p_a": [115], "T7p_b": [100], "T7p_c": [115], "T7p_inert": [80], "T7q": [115, 126.5]}[name]
    req = req.sort_values("year")
    assert list(req.peak_mw * (1 + req.irm_frac) * req.pool_ucap_frac) == pytest.approx(want)


# ================================================================ reference LP from the case files (verifier's)
def reference_lp(cd: Path, prm: bool | None = None):
    """Per-year LP on a flat-load toy (n = L = 1, rho = 0, so years separate): x[r] candidates, g[r], u.
    Returns {year: dict(z, x, kappa, price, ucap, req)}; None for an infeasible year. Storage counts in UCAP only."""
    cfg = _cfg(cd)
    sw = cfg["switches"]
    prm = sw.get("ra.prm") == "on" if prm is None else prm
    years = sw.get("my.years", [2025])
    res = pd.read_csv(cd / "resources.csv").set_index("resource_id")
    load = float(pd.read_csv(cd / "load.csv").demand_mw.iloc[0])
    lf = pd.read_csv(cd / "load_by_year.csv").set_index("year").load_factor if "my.mode" in sw else None
    out = {}
    for y in years:
        eps, req = {r: 0.0 for r in res.index}, 0.0
        if prm:
            elcc = pd.read_csv(cd / "elcc.csv").set_index(["class", "year"]).elcc_frac
            q = pd.read_csv(cd / "ra_requirement.csv").set_index("year").loc[y]
            eps = {r: float(elcc.loc[(res.elcc_class[r], y)]) for r in res.index}
            req = float(q.peak_mw * (1 + q.irm_frac) * q.pool_ucap_frac)
        d = load * (float(lf.loc[y]) if lf is not None else 1.0)
        gen = [r for r in res.index if res.type[r] != "ST"]
        cand = [r for r in gen if res.status[r] == "candidate"]
        n, m = len(cand), len(gen)
        cost = [res.cfix_override_usd_mw_yr[r] for r in cand] + [H * res.mc_override_usd_mwh[r] for r in gen] + [H * 10_000.0]
        bounds = [(0, None if np.isinf(res.xmax_mw[r]) else float(res.xmax_mw[r])) for r in cand] + [(0, None)] * (m + 1)
        a_ub, b_ub = [], []
        for i, r in enumerate(gen):
            row = np.zeros(n + m + 1)
            row[n + i] = 1
            if r in cand:
                row[cand.index(r)] = -1
            a_ub.append(row)
            b_ub.append(float(res.k0_mw[r]))
        a_ub.append(np.r_[[-eps[r] for r in cand], np.zeros(m + 1)])
        credit = sum(eps[r] * res.k0_mw[r] for r in res.index)
        b_ub.append(-(req - credit) if prm else 0.0)
        a_eq = np.r_[np.zeros(n), np.ones(m + 1)][None, :]
        s = linprog(cost, A_ub=np.array(a_ub), b_ub=b_ub, A_eq=a_eq, b_eq=[d], bounds=bounds, method="highs")
        if s.status != 0:
            out[y] = None
            continue
        x = {r: float(s.x[i]) for i, r in enumerate(cand)}
        ucap = sum(eps[r] * (res.k0_mw[r] + x.get(r, 0.0)) for r in res.index)
        out[y] = dict(z=float(s.fun), x=x, kappa=float(-s.ineqlin.marginals[-1]),
                      price=float(s.eqlin.marginals[0]) / H, ucap=float(ucap), req=req)
    return out


def test_reference_lp_off():
    r = reference_lp(CASES / "T7p_off")[2025]
    assert r["z"] == pytest.approx(Z_OFF, rel=Z_REL)
    assert (r["x"]["base"], r["x"]["peaker"]) == pytest.approx((100, 0), abs=ABS)
    assert r["price"] == pytest.approx(PRICE_OFF, rel=REL)


@pytest.mark.parametrize("name,loads", [("T7p_a", [100.0]), ("T7q", [100.0, 110.0])])
def test_reference_lp_binding(name, loads):
    out = reference_lp(CASES / name)
    for r, load in zip(out.values(), loads):
        c = closed_a(load)
        assert r["z"] == pytest.approx(c["z"], rel=Z_REL)
        assert (r["x"]["base"], r["x"]["peaker"]) == pytest.approx((c["xb"], c["xp"]), abs=ABS)
        assert (r["kappa"], r["price"], r["ucap"]) == pytest.approx((c["kappa"], c["price"], c["req"]), rel=REL)


def test_reference_lp_b_c_inert():
    b = reference_lp(CASES / "T7p_b")[2025]
    assert b["z"] == pytest.approx(Z_OFF, rel=Z_REL) and b["x"]["peaker"] == pytest.approx(0, abs=ABS)
    assert -ABS <= b["kappa"] <= 62_500 * (1 + REL)
    assert b["price"] == pytest.approx(MC_B + (C_B - b["kappa"]) / H, rel=REL)   # R_base = C - kappa
    assert reference_lp(CASES / "T7p_c")[2025] is None
    i = reference_lp(CASES / "T7p_inert")[2025]
    assert i["z"] == pytest.approx(Z_OFF, rel=Z_REL) and i["kappa"] == pytest.approx(0, abs=1)
    assert (i["ucap"], i["req"]) == pytest.approx((90, 80))


# ================================================================ product
class Run:
    def __init__(self, cd: Path, out: Path):
        from capex.run import run_case
        self.sv, self.health, _ = run_case(cd, out)
        self.out, self.z = out, float(self.sv.z_total)

    def csv(self, name):
        return pd.read_csv(self.out / f"{name}.csv")

    def status(self, check_id):
        h = self.csv("health")
        s = h.loc[h.check_id == check_id, "status"]
        assert len(s), f"health row {check_id} missing"
        return "pass" if (s == "pass").all() else "fail"

    def failing(self):
        h = self.csv("health")
        return sorted(h.loc[h.status == "fail", "check_id"])

    def price(self, year=None):
        z = self.csv("zone_hourly")
        if year is not None:
            z = z[z.year == year]
        return float(np.average(z.lmp_usd_mwh, weights=z.weight_hours))

    def new_mw(self):
        return self.csv("capacity").set_index("resource_id").new_mw

    def cap_price(self, year=2025):
        t = self.csv("capacity_price")
        return t[t.year == year].iloc[0]


def test_off_product(tmp_path):
    r = Run(CASES / "T7p_off", tmp_path / "out")
    assert r.z == pytest.approx(Z_OFF, rel=Z_REL)
    assert (r.new_mw()["base"], r.new_mw()["peaker"]) == pytest.approx((100, 0), abs=ABS)
    # flat load, K = D in all 72 h: hourly prices are degenerate; only the capital recovery is unique
    z = r.csv("zone_hourly")
    assert float(((z.lmp_usd_mwh - MC_B) * z.weight_hours).sum()) == pytest.approx(C_B, rel=REL)
    assert r.price() == pytest.approx(PRICE_OFF, rel=REL)
    assert r.failing() == []
    assert not (r.out / "capacity_price.csv").exists() and not (r.out / "capacity_mix.csv").exists()
    assert not {"ucap_mw", "cap_rev"} & set(r.csv("rents").columns)


@G76
def test_a_closed_form(tmp_path):
    r, c = Run(CASES / "T7p_a", tmp_path / "out"), closed_a()
    assert r.z == pytest.approx(c["z"], rel=Z_REL)
    assert (r.new_mw()["base"], r.new_mw()["peaker"]) == pytest.approx((100, 31.25), abs=ABS)
    assert r.price() == pytest.approx(25.0, rel=REL)
    k = r.cap_price()
    assert k.area == "system" and k["class"] == "PRM_MARGINAL_BUILD"
    assert k.kappa_mw_yr == pytest.approx(62_500, rel=REL)
    assert k.kappa_mw_day == pytest.approx(62_500 / 365, rel=REL)
    assert "peaker" in str(k.setter_ids) and "base" in str(k.setter_ids)
    assert (k.req_mw, k.ucap_mw, k.slack_mw) == pytest.approx((115, 115, 0), abs=ABS)
    mix = r.csv("capacity_mix").set_index("class")
    assert list(mix.loc[["base", "peak"], "icap_mw"]) == pytest.approx([100, 31.25], abs=ABS)
    assert list(mix.loc[["base", "peak"], "ucap_mw"]) == pytest.approx([90, 25], abs=ABS)
    rents = r.csv("rents").set_index("resource_id")
    assert list(rents.loc[["base", "peaker"], "ucap_mw"]) == pytest.approx([90, 25], abs=ABS)
    assert list(rents.loc[["base", "peaker"], "cap_rev"]) == pytest.approx([5_625_000, 1_562_500], rel=REL)
    assert list(rents.profit) == pytest.approx([0, 0], abs=10)
    for cid in ("prm.recompute", "prm.zero_profit", "capacity_price.unexplained"):
        assert r.status(cid) == "pass"
    assert r.failing() == []


@G76
def test_b_degenerate_price(tmp_path):
    r = Run(CASES / "T7p_b", tmp_path / "out")
    assert r.z == pytest.approx(Z_OFF, rel=Z_REL)
    assert r.new_mw()["peaker"] == pytest.approx(0, abs=ABS)
    k = r.cap_price()
    assert "PRM_MARGINAL_BUILD" in k["class"] and "DEGENERATE" in k["class"]
    assert (k.kappa_lo, k.kappa_hi) == pytest.approx((0, 62_500), abs=1)
    assert -1 <= k.kappa_mw_yr <= 62_501
    base = r.csv("rents").set_index("resource_id").loc["base"]
    assert base.rent_cap_usd_mw_yr == pytest.approx(C_B - k.kappa_mw_yr, rel=REL)
    assert r.failing() == []


@G76
def test_c_precheck_dataerror_names_year_and_deficit():
    from capex.data import load_case
    from capex.errors import DataError
    with pytest.raises(DataError, match=r"(?s)(?=.*2025)(?=.*\b17(\.0+)?\b)"):
        load_case(CASES / "T7p_c")


@G76
def test_inert_equals_off(tmp_path):
    on, off = Run(CASES / "T7p_inert", tmp_path / "on"), Run(CASES / "T7p_off", tmp_path / "off")
    assert on.z == pytest.approx(off.z, rel=Z_REL)
    assert on.price() == pytest.approx(off.price(), rel=REL)
    k = on.cap_price()
    assert k["class"] == "PRM_SLACK" and abs(k.kappa_mw_yr) <= 1
    assert (k.req_mw, k.ucap_mw, k.slack_mw) == pytest.approx((80, 90, 10), abs=ABS)
    assert on.status("prm.recompute") == "pass" and on.failing() == []


@G76
def test_q_multiyear(tmp_path):
    r = Run(CASES / "T7q", tmp_path / "out")
    assert r.z == pytest.approx(61_083_750, rel=Z_REL)
    b = r.csv("builds").set_index(["resource_id", "vintage"]).x
    assert [b[("base", 2025)], b[("base", 2026)]] == pytest.approx([100, 110], abs=ABS)
    assert [b[("peaker", 2025)], b[("peaker", 2026)]] == pytest.approx([31.25, 34.375], abs=ABS)
    for y, req in ((2025, 115), (2026, 126.5)):
        k = r.cap_price(y)
        assert k["class"] == "PRM_MARGINAL_BUILD" and k.kappa_mw_yr == pytest.approx(62_500, rel=REL)
        assert (k.req_mw, k.ucap_mw) == pytest.approx((req, req), abs=ABS)
        assert r.price(y) == pytest.approx(25.0, rel=REL)
    for cid in ("prm.recompute", "prm.zero_profit", "capacity_price.unexplained", "my.zero_profit", "my.decomposition"):
        assert r.status(cid) == "pass"
    assert r.failing() == []


# ---------------------------------------------------------------- off is inert to the F-0.8 inputs; loader rules
def _pin(cd: Path, cfg: dict):
    for t, spec in cfg["tables"].items():
        if "sha256" in spec:
            spec["sha256"] = hashlib.sha256((cd / spec["file"]).read_bytes()).hexdigest()
    (cd / "case.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False))


def _copy(name: str, tmp: Path, edit=None, dst="case") -> Path:
    cd = tmp / dst
    shutil.copytree(CASES / name, cd)
    cfg = _cfg(cd)
    for t in ("deflator", "sources"):
        cfg["tables"][t]["file"] = str((CASES / name / cfg["tables"][t]["file"]).resolve())
    if edit:
        edit(cfg, cd)
    _pin(cd, cfg)
    return cd


def _edit_csv(table, fn):
    def edit(cfg, cd):
        f = cd / f"{table}.csv"
        fn(pd.read_csv(f)).to_csv(f, index=False)
    return edit


@G76
def test_off_with_elcc_class_column_is_t7p_off(tmp_path):
    cd = _copy("T7p_off", tmp_path, _edit_csv("resources", lambda d: d.assign(elcc_class=["base", "peak"])))
    r = Run(cd, tmp_path / "out")
    assert r.z == pytest.approx(Z_OFF, rel=Z_REL) and r.failing() == []


FAULTS = {
    "old_version": (lambda c, d: c.update(formulation_version="F-0.7"), r"F-0\.8"),
    "missing_elcc_row": (_edit_csv("elcc", lambda d: d[d["class"] != "peak"]), r"(?i)elcc"),
    "missing_class": (_edit_csv("resources", lambda d: d.assign(elcc_class=["base", ""])), r"(?i)elcc"),
    "missing_year": (_edit_csv("ra_requirement", lambda d: d.assign(year=2030)), r"(?i)ra_requirement|2025"),
}


@G76
@pytest.mark.parametrize("fault", sorted(FAULTS))
def test_loader_rejects(tmp_path, fault):
    from capex.data import load_case
    from capex.errors import DataError
    load_case(_copy("T7p_a", tmp_path, dst="control"))              # control: the unfaulted case loads
    edit, match = FAULTS[fault]
    with pytest.raises(DataError, match=match):
        load_case(_copy("T7p_a", tmp_path, edit))


# ================================================================ mutation hooks M28 / M29 (formulation 7.9.5)
# T7p toys have no existing fleet and no storage, so the hooks need verifier fixtures.
def _add_resource(rid, eps_cls, eps, fields):
    def edit(cfg, cd):
        f = cd / "resources.csv"
        res = pd.read_csv(f)
        row = {**res.iloc[0].to_dict(), "resource_id": rid, "status": "existing", "xmax_mw": 0,
               "cfix_override_usd_mw_yr": np.nan, "elcc_class": eps_cls, **fields}
        pd.concat([res, pd.DataFrame([row])], ignore_index=True).to_csv(f, index=False)
        e = pd.read_csv(cd / "elcc.csv")
        pd.concat([e, pd.DataFrame([{**e.iloc[0].to_dict(), "class": eps_cls, "elcc_frac": eps}])],
                  ignore_index=True).to_csv(cd / "elcc.csv", index=False)
    return edit


FIX = {
    # existing 20 MW of class eps 0.8 (credit 16): peaker (115 - 90 - 16)/0.8 = 11.25
    "M29": (_add_resource("old", "oldc", 0.8, dict(type="TH", tech="old", k0_mw=20, mc_override_usd_mwh=200)),
            11.25, 115.0 / (115.0 - 16.0)),
    # existing storage P0 = 10, E0 = 40, eps 0.5: credit on P = 5 (peaker 25); on E it would be 20
    "M28": (_add_resource("sto", "stor4", 0.5, dict(type="ST", tech="sto", k0_mw=10, mc_override_usd_mwh=np.nan,
                                                    e0_mwh=40, xmax_mwh=0, vom_usd_mwh=0, eta_c_frac=0.9,
                                                    eta_d_frac=0.9, selfdis_frac_h=0, long_duration=False)),
            25.0, (115.0 - 20.0) / (115.0 - 5.0)),
}


def test_fixture_m29_reference_lp(tmp_path):
    cd = _copy("T7p_a", tmp_path, FIX["M29"][0])
    r = reference_lp(cd)[2025]
    assert r["x"]["peaker"] == pytest.approx(11.25, abs=ABS)
    assert r["z"] == pytest.approx(29_087_500 - 20 * C_P, rel=Z_REL)
    assert r["kappa"] == pytest.approx(62_500, rel=REL)


def _mutated_run(tmp_path, monkeypatch, hook) -> Run:
    edit, xp, ratio = FIX[hook]
    cd = _copy("T7p_a", tmp_path, edit)
    clean = Run(cd, tmp_path / "clean")
    assert clean.new_mw()["peaker"] == pytest.approx(xp, abs=ABS) and clean.failing() == []
    import capex.run as run_mod
    orig, hits = run_mod.build_lp, []

    def mutated(case, *a, **k):
        lp = orig(case, *a, **k)
        rb = lp.rows["prm"]
        lo = lp.row_lo.copy()
        assert rb.size == 1 and lo[rb.offset] > 0
        lo[rb.offset] *= ratio
        hits.append(1)
        return dataclasses.replace(lp, row_lo=lo)
    monkeypatch.setattr(run_mod, "build_lp", mutated)
    m = Run(cd, tmp_path / "mut")
    assert hits and m.new_mw()["peaker"] != pytest.approx(xp, abs=1e-3), "mutation did not change the solution"
    return m


@G76
@pytest.mark.parametrize("hook", ["M28", "M29"])
def test_mutation_caught_by_recompute(tmp_path, monkeypatch, hook):
    m = _mutated_run(tmp_path, monkeypatch, hook)
    assert m.status("prm.recompute") == "fail", m.failing()


@G76
def test_m29_also_fails_zero_profit(tmp_path, monkeypatch):
    """Spec 7.9.5: M29 fails `prm.recompute` AND zero profit. Candidate stationarity alone is unaffected by an RHS edit,
    so the check must test the identity against data-recomputed UCAP (slack => kappa = 0)."""
    m = _mutated_run(tmp_path, monkeypatch, "M29")
    assert m.status("prm.zero_profit") == "fail", m.failing()
