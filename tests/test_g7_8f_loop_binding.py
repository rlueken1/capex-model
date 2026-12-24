"""G7-8f verifier tests: CONGESTION_LOOP binding set K_i (formulation 7.4a.7, F-0.8 amendment 4, DECISIONS 113).

Written from the spec only. K_i = AC lines at their limit with |mu| > eps_mu = 1e-7 $/MWh (not tol_pi); the
"congested" component-hour test still uses tol_pi.

Toy (dcpf, all loads constant):   A --ab(50 MW)-- B --bc(40 MW, x=0.1)-- C
                                                   \\-- bd (x=0.1) -- D -- dc (x=0.3) --/
gen_a $10 at A, gen_b $30 at B, gen_c $30.005 at C, no unit at D. ab binds with mu = 20 (component congested);
bc binds with mu = 0.005/0.8 = 0.00625, i.e. 1e-7 < |mu| < tol_pi = 0.01. D is a CONGESTION_LOOP bus with price
30.00125; dropping bc from K gives 30.0025. Never loosen a tolerance to make a test pass.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
ZONES = list("ABCD")
LINES = [("ab", "A", "B", 0.1, 50.0), ("bc", "B", "C", 0.1, 40.0),
         ("bd", "B", "D", 0.1, None), ("dc", "D", "C", 0.3, None)]
LOAD = {"A": 0.0, "B": 100.0, "C": 100.0, "D": 10.0}
GENS = {"gen_a": ("A", 10.0), "gen_b": ("B", 30.0), "gen_c": ("C", 30.005)}
PROV = dict(source_id="toy", vintage="g7-8f", retrieved="2026-12-24", method="assumed", basis="hand-built toy",
            confidence="low")


def _write_case(cd: Path, form: str) -> Path:
    cd.mkdir(parents=True)

    def csv(name, rows):
        pd.DataFrame(rows).to_csv(cd / f"{name}.csv", index=False)

    csv("periods", [dict(period_id="p1", weight_blocks=365 / 3, rep_kind="single", days_represented=365)])
    csv("zones", [dict(zone_id=z, name=f"bus {z}", rto="PJM", **PROV) for z in ZONES])
    csv("load", [dict(zone=z, period_id="p1", t=t, demand_mw=LOAD[z]) for z in ZONES for t in range(1, 73)])
    csv("load_meta", [dict(zone=z, net_of_btm=False, year=2025, **PROV) for z in ZONES])
    csv("resources", [dict(resource_id=r, zone=z, type="TH", tech="test_system_unit", status="existing", k0_mw=500.0,
                           xmax_mw=0.0, mc_override_usd_mwh=c, dollar_year=2024, **PROV)
                      for r, (z, c) in GENS.items()])
    csv("finance", [dict(finance_class="unused", mode="simple_crf", wacc_real_frac=0.07, **PROV)])
    csv("sources", [dict(source_id="toy", description="hand-built G7-8f toy"),
                    dict(source_id="bea_gdpdef", description="BEA GDP implicit price deflator")])
    csv("links", [dict(link_id=i, zone_from=o, zone_to=e, ntc_fwd_mw=f, ntc_rev_mw=f, reactance_pu=x,
                       base_mva=100.0, **PROV) for i, o, e, x, f in LINES])
    names = ["periods", "zones", "load", "load_meta", "resources", "finance", "sources", "links"]
    tables = {n: {"file": f"{n}.csv"} for n in names}
    tables["deflator"] = {"file": str(REPO / "data" / "common" / "deflator.csv")}
    (cd / "case.yaml").write_text(yaml.safe_dump(dict(
        case_id="g7_8f_toy", description="G7-8f loop binding toy", schema_version="S-0.1",
        formulation_version="F-0.3", base_dollar_year=2024, model_year=2025, dt_h=1.0, voll_usd_mwh=10000,
        voll_dollar_year=2024, finance_default="unused", seed=0, solver={"name": "highs"},
        switches={"tx.model": "dcpf", "tx.dcpf_form": form}, tables=tables), sort_keys=False))
    return cd


@pytest.fixture(scope="module", params=["angle", "ptdf"])
def toy(request, tmp_path_factory):
    from capex.run import output_tables, run_case
    tmp = tmp_path_factory.mktemp(f"g78f_{request.param}")
    cd = _write_case(tmp / "case", request.param)
    sv, health, _ = run_case(cd, tmp / "out")
    files = list((tmp / "out").rglob("health.csv"))
    assert len(files) == 1
    return output_tables(sv, health), pd.read_csv(files[0])


def _ptdf():
    """PTDF_{l,n}, reference bus A, from the toy reactances (independent of capex)."""
    A = np.zeros((len(LINES), 4))
    for k, (_, o, e, _, _) in enumerate(LINES):
        A[k, ZONES.index(o)], A[k, ZONES.index(e)] = 1.0, -1.0
    b = np.array([100.0 / x for *_, x, _ in LINES])
    X = np.zeros((4, 4))
    X[1:, 1:] = np.linalg.inv((A.T @ np.diag(b) @ A)[1:, 1:])
    return np.diag(b) @ A @ X


def test_toy_exercises_small_and_large_mu(toy):
    t, _ = toy
    f = t["flows"]
    mu = f.set_index("link")["congestion_rent_usd_mwh"].abs()
    flow = f.set_index("link")["flow_mw"].abs()
    np.testing.assert_allclose(flow["ab"], 50.0, atol=1e-3)
    np.testing.assert_allclose(flow["bc"], 40.0, atol=1e-3)
    np.testing.assert_allclose(mu["ab"], 20.0, atol=1e-6)
    np.testing.assert_allclose(mu["bc"], 0.00625, atol=1e-6)          # 1e-7 < |mu| < tol_pi


def test_small_mu_line_in_binding_links(toy):
    t, _ = toy
    ps = t["price_setter"]
    assert len(ps) == 4 * 72
    assert set(ps["binding_links"]) == {"ab,bc"}                      # every row of a congested component-hour
    assert ps["flags"].astype(str).str.contains("CONGESTED").all()
    assert (ps[ps["zone"] == "D"]["primary_class"] == "CONGESTION_LOOP").all()
    assert (ps[ps["zone"] != "D"]["primary_class"] == "MARGINAL_UNIT").all()


def test_health_loop_alpha_and_unexplained(toy):
    _, h = toy
    h = h.set_index("check_id")
    for cid in ("price_setter.loop_alpha", "price_setter.unexplained"):
        assert h.loc[cid, "status"] == "pass", h.loc[cid].to_dict()
    assert float(h.loc["price_setter.loop_alpha", "value"]) <= 1e-6
    assert float(h.loc["price_setter.unexplained", "value"]) == 0
    assert (h["status"] == "pass").all(), h[h["status"] != "pass"]


def test_independent_alpha_recompute(toy):
    t, _ = toy
    ps, pl = t["price_setter"], t["price_setter_loop"]
    price = t["zone_hourly"].set_index(["zone", "t"])["lmp_usd_mwh"]
    loop = ps[ps["primary_class"] == "CONGESTION_LOOP"]
    assert len(loop) == 72
    for row in loop.itertuples():
        w = pl[(pl["zone"] == row.zone) & (pl["t"] == row.t)]
        assert sorted(w["resource_id"]) == sorted(GENS)
        cost = np.array([GENS[r][1] for r in w["resource_id"]])
        assert w["alpha"].sum() == pytest.approx(1.0, abs=1e-6)
        assert float(w["alpha"].to_numpy() @ cost) == pytest.approx(price[(row.zone, row.t)], abs=1e-6)
        assert price[(row.zone, row.t)] == pytest.approx(30.00125, abs=1e-6)


def test_tol_pi_binding_set_would_miss(toy):
    """Vacuity guard: the pre-amendment K (|mu| > tol_pi) cannot reproduce pi_D; the amended K (> 1e-7) does."""
    t, _ = toy
    mu = t["flows"].query("t == 1").set_index("link")["congestion_rent_usd_mwh"]
    pi_d = t["zone_hourly"].query("t == 1 and zone == 'D'")["lmp_usd_mwh"].iloc[0]
    H, c_b = _ptdf(), np.array([10.0, 30.0, 30.005])

    def implied(eps):
        K = [k for k, (i, *_) in enumerate(LINES) if abs(mu[i]) > eps]
        phi = np.array([np.r_[1.0, -H[K, n]] for n in range(4)])
        return float(phi[3] @ np.linalg.pinv(phi[:3]) @ c_b), len(K)

    new, n_new = implied(1e-7)
    old, n_old = implied(0.01)
    assert (n_new, n_old) == (2, 1)
    assert new == pytest.approx(pi_d, abs=1e-6)
    assert abs(old - pi_d) > 1e-6


def test_pjm5_regression(tmp_path):
    from capex.run import run_case
    _, health, _ = run_case(REPO / "cases" / "pjm5bus", tmp_path / "out")
    c = health.checks.set_index("check_id")
    assert (c["status"] == "pass").all(), c[c["status"] != "pass"]
    assert float(c.loc["price_setter.loop_alpha", "value"]) <= 1e-6
    assert float(c.loc["price_setter.unexplained", "value"]) == 0
