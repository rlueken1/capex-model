"""Verifier tests, G9-12: sub-switch `reserves.online_proxy` (formulation 7.3.13, 7.3.1, 7.3.9, 10 T9f; data-schema 3.9 and
section 6 rule 15; gate-9.md section 2.4 and C9-1 as amended). Written from the spec only, before the feature is built (G9-13).

Passing today: the verifier's own reference LP against the closed forms, the seeded defects in that LP, the switch-absent
identity, S1 >= off. Everything that loads a case with the key set is a strict xfail that accepts only today's `DataError`.
G9-13 sets BUILT = True (and removes the `proxy_not_built` row of tests/test_g9_4_reserves.py); it edits no assertion.
"""
from __future__ import annotations

import numpy as np
import pytest
from scipy.optimize import linprog

import g9_toys as g9
import test_g9_4_reserves as t4
from capex.data import load_case
from capex.errors import DataError

BUILT = False
proxy = pytest.mark.xfail(not BUILT, strict=True, raises=DataError, reason="Gate 9: needs G9-13 online_proxy")

KEY = "reserves.online_proxy"
H, ABS, Z_REL = 8760, 1e-6, 1e-9
Z_ON, Z_S1 = 16_644_000, 14_016_000                       # section 10 T9f: proxy on; proxy off (= reserves off: spin is free)


# ================================================================ fixtures: T9f and variants (hand-derived from the 7.3.13 row)
def toy(name: str = "T9f") -> dict:
    s = g9.spec("T9f")
    if name == "blocks":                                  # every regime of the row, 18 h (2,190 h/yr) each; values in BLOCKS
        s["periods"] = g9._blocks([5, 80, 120, 142], 18)
    elif name == "years":                                 # two identical years, 7 %: sees a missing omega_y in the dual
        s |= dict(years=[2025, 2026], load_factor=[1.0, 1.0], rho=0.07)
    elif name == "products":                              # 5 MW + 10 MW from B: one row over the SUM of the awards
        s |= dict(products=[("reg", 5, 1, ""), ("spin", 10, 1, "")], elig={("B", "reg"): 1, ("B", "spin"): 1},
                  req={"reg": (0, 5, [(1, 1000)]), "spin": (0, 10, [(1, 1000)])})
    elif name == "m0":                                    # m = 0: no row, spin is free again
        s["min_load"]["B"] = 0
    elif name == "m1":                                    # m = 1: h = 0, B can hold nothing: 15 MW short at 1000
        s["min_load"]["B"] = 1
    else:
        assert name == "T9f"
    return s


VALUE = {"T9f": Z_ON, "blocks": 2190 * (7750 + 1900 + 3000 + 11_100), "years": Z_ON * (1 + 1 / 1.07), "products": Z_ON,
         "m0": Z_S1, "m1": H * 16_600}
# load -> g_A, g_B, awards (None where lambda = 0, F9-3-2), shortfall, pi, lambda, nu.
#   5: B runs all load to hold 1.5 x 5 MW, 7.5 MW short, one more MW of load is worth 50 - 1.5 x 1000
#  80: T9f.  120: A full, B runs anyway and holds the 15 MW free.  142: headroom 8 MW binds, not the proxy row
BLOCKS = {5: (0, 5, 7.5, 7.5, -1450, 1000, 1000), 80: (70, 10, 15, 0, 20, 20, 20), 120: (100, 20, None, 0, 50, 0, 0),
          142: (100, 42, 8, 7, 1050, 1000, 0)}


# ================================================================ the verifier's own LP, one hour at a time
def hour_lp(s: dict, load: float, coeff=lambda m: 1 / m - 1, no_row=(None, 0), per_product=False) -> dict:
    """min sum MC g + VOLL u + sum P delta of one hour (one-step curves, existing thermal units, no ramp limit)."""
    units, prods = s["resources"], [k for k, *_ in s["products"]]
    pairs = [(u["id"], k) for u in units for k in prods if (u["id"], k) in s["elig"]]
    names = [("g", u["id"]) for u in units] + [("u",)] + [("q", *p) for p in pairs] + [("d", k) for k in prods]
    at = {n: i for i, n in enumerate(names)}
    cost = [u["mc"] for u in units] + [10_000] + [0] * len(pairs) + [s["req"][k][2][0][1] for k in prods]
    rows, rhs, label = [], [], []

    def add(name, terms, b):
        row = np.zeros(len(names))
        for n, v in terms:
            row[at[n]] += v
        rows.append(row), rhs.append(b), label.append(name)

    for k in prods:                                       # no nesting in these toys
        add(("req", k), [(("q", *p), -1) for p in pairs if p[1] == k] + [(("d", k), -1)], -s["req"][k][1])
    for u in units:
        mine, m = [("q", *p) for p in pairs if p[0] == u["id"]], s["min_load"].get(u["id"])
        add(("head", u["id"]), [(("g", u["id"]), 1)] + [(q, 1) for q in mine], u["k0"])
        if mine and m not in no_row:
            for i, group in enumerate([[q] for q in mine] if per_product else [mine]):
                add(("online", u["id"], i), [(q, 1) for q in group] + [(("g", u["id"]), -coeff(m))], 0)
    balance = [[1.0 if n[0] in "gu" else 0.0 for n in names]]
    r = linprog(cost, A_ub=rows, b_ub=rhs, A_eq=balance, b_eq=[load], method="highs-ds")
    assert r.status == 0, r.message
    dual = dict(zip(label, -r.ineqlin.marginals))
    return {"z": r.fun, "pi": r.eqlin.marginals[0], **dict(zip(names, r.x)), **dual}


def ref_z(s: dict, **kw) -> float:
    omega = [(1 + s.get("rho", 0)) ** -i for i in range(len(s.get("years", [0])))]
    hourly = {d: hour_lp(s, d, **kw)["z"] for _, _, loads in s["periods"] for d in set(loads)}
    return sum(omega) * sum(w * hourly[d] for _, w, loads in s["periods"] for d in loads)


@pytest.mark.parametrize("name", list(VALUE))
def test_reference_lp_value(name):
    assert ref_z(toy(name)) == pytest.approx(VALUE[name], rel=Z_REL)


def test_reference_lp_dispatch_and_duals():
    """All columns of BLOCKS, the T9f line included, and both stationarity conditions of 7.3.13 on B."""
    for load, (ga, gb, q, short, pi, lam, nu) in BLOCKS.items():
        r = hour_lp(toy(), load)
        got = [r["g", "A"], r["g", "B"], r["d", "spin"], r["pi"], r["req", "spin"], r["online", "B", 0]]
        assert got == pytest.approx([ga, gb, short, pi, lam, nu], abs=ABS), load
        assert q is None or r["q", "B", "spin"] == pytest.approx(q, abs=ABS)
        mu = r["head", "B"]
        assert pi == pytest.approx(50 + mu - 1.5 * nu, abs=ABS) and lam == pytest.approx(mu + nu, abs=ABS)


@pytest.mark.parametrize("name,defect,z", [
    ("T9f", dict(coeff=lambda m: 1 / m), H * (74 * 20 + 6 * 50)),               # 1/m for 1/m - 1: g_B = 6
    ("T9f", dict(coeff=lambda m: 1 - m), H * (55 * 20 + 25 * 50)),              # (1 - m) for (1 - m)/m: g_B = 25
    ("T9f", dict(no_row=(None, 0, 0.4)), Z_S1),                                 # row not written
    ("products", dict(per_product=True), H * (80 * 20 + 30 * 10 / 1.5)),        # one row per product: g_B = 6.67
    ("m0", dict(no_row=(None,), coeff=lambda m: 0), H * 16_600),                # m = 0 read as "cannot hold reserve"
], ids=["inverse", "no_division", "missing", "per_product", "zero_share"])
def test_seeded_defects_move_the_toy_value(name, defect, z):
    """The spec lists no mutation for the proxy; these defects each move Z, so the values asserted on the product see them."""
    assert ref_z(toy(name), **defect) == pytest.approx(z, rel=Z_REL)
    assert abs(z - VALUE[name]) > 1e-3 * VALUE[name]


# ================================================================ passing today: the key absent
def without_key(s: dict) -> dict:
    s["switches"].pop(KEY)
    return s


@pytest.mark.parametrize("name", ["T9f", "products"])
def test_key_absent_ignores_min_load_frac(name, tmp_path):
    """A10 / 7.3.13 data rule: without the proxy the column does not reach the LP. The same toy with and without min_load_frac has
    one LP and byte-equal output tables, no `res_online` row and no `reserves.online` check; Z is the S1 value."""
    runs = {}
    for tag in ("filled", "blank"):
        s = without_key(toy(name))
        if tag == "blank":
            s["min_load"] = {}
        runs[tag] = t4.Run(g9.write(s, tmp_path / tag), tmp_path / f"out_{tag}")
    a, b = runs["filled"], runs["blank"]
    t4.assert_same_lp(a.sv.lp, b.sv.lp)
    assert not any(n.startswith("res_online") for n in a.sv.lp.rows)
    assert "reserves.online" not in set(a.csv("health").check_id) and a.failing() == []
    assert a.sv.z_total == pytest.approx(Z_S1, rel=Z_REL)
    files = sorted(p.name for p in a.out.glob("*.csv"))
    assert files == sorted(p.name for p in b.out.glob("*.csv"))
    assert [f for f in files if (a.out / f).read_bytes() != (b.out / f).read_bytes()] == []


Z_CHAIN = (2190 * 8_800, 2190 * 15_800, VALUE["blocks"])  # `blocks`: reserves off, S1, S1 + proxy


def z_net(run) -> float:
    """Z minus the tie-break cost (7.3.16 B), from the objective table."""
    o = run.csv("objective").groupby("component").value_usd_yr.sum()
    return o["total"] - o.get("reserve_tiebreak", 0.0)


def chain_run(tmp_path, step: int):
    """C9-1 settings on the toy: tie-break cost at its default 0.01, never 0."""
    s = toy("blocks") if step == 2 else without_key(toy("blocks"))
    cd = g9.write(s, tmp_path / str(step), switch="on" if step else "off")
    if step:
        t4._sw(reserves__tiebreak_eps=0.01)(cd)
    return t4.Run(cd, tmp_path / f"out{step}")


def test_monotone_off_to_s1(tmp_path):
    z = [z_net(chain_run(tmp_path, i)) for i in (0, 1)]
    assert z == pytest.approx(Z_CHAIN[:2], rel=Z_REL) and z[0] < z[1]


# ================================================================ awaiting G9-13
@proxy
def test_key_off_is_key_absent(tmp_path):
    """A10: `off` (text or YAML boolean) = the key left out."""
    absent = t4._lp(g9.write(without_key(toy()), tmp_path / "absent"))
    for i, value in enumerate(("off", False)):
        s = toy()
        s["switches"][KEY] = value
        t4.assert_same_lp(absent, t4._lp(g9.write(s, tmp_path / str(i))))


@proxy
def test_monotone_s1_to_proxy(tmp_path):
    z = [z_net(chain_run(tmp_path, i)) for i in (1, 2)]
    assert z == pytest.approx(Z_CHAIN[1:], rel=Z_REL) and z[0] < z[1]


@proxy
@pytest.mark.parametrize("name", list(VALUE))
def test_value_and_row_count(name, tmp_path):
    """Z of every variant; one row per hour for B only (A is not eligible), none at m = 0."""
    sv = t4.solve_dir(t4.CASES / "T9f" if name == "T9f" else g9.write(toy(name), tmp_path / "c"), toy(name))["sv"]
    assert sv.z_total == pytest.approx(VALUE[name], rel=Z_REL)
    size = sum(b.size for n, b in sv.lp.rows.items() if n.startswith("res_online"))
    assert size == {"m0": 0, "years": 144}.get(name, 72)


@proxy
@pytest.mark.parametrize("name", ["blocks", "years"])
def test_dispatch_awards_prices_and_dual(name, tmp_path):
    """Every value of BLOCKS on the product; `years` gives the T9f line undiscounted in both years."""
    r = t4.solve_dir(g9.write(toy(name), tmp_path / "c"), toy(name))
    nu = np.abs(r["sv"].y[t4.block_positions(r["sv"].lp.rows, "res_online")]) / r["w"]
    for load, (ga, gb, q, short, pi, lam, want_nu) in BLOCKS.items():
        if load not in r["load"]:
            continue
        for got, want in ((r["g"]["A"], ga), (r["g"]["B"], gb), (r["q"]["B", "spin"], q), (r["short"]["spin"][0], short),
                          (r["pi"], pi), (r["lam"]["spin"], lam), (nu, want_nu)):
            if want is not None:
                assert t4.at(got, r["load"], load) == pytest.approx(want, abs=ABS), load


@proxy
def test_health_and_price_setters(tmp_path):
    """7.3.13: `ONLINE` (setter B, cost (50 - 20) 0.4 / 0.6) with A alone setting the energy price; at load 5 B sets
    pi = MC - h lambda (`RESERVE_ORDC`, shortage); 0 UNEXPLAINED; `reserves.online` reported and clean; the payment identity holds."""
    r = t4.Run(g9.write(toy("blocks"), tmp_path / "c"), tmp_path / "out")
    assert r.failing() == []
    row = r.check("reserves.online")
    assert row.status == "pass" and row.family == "reserves" and row.value == pytest.approx(0, abs=ABS)
    res = t4.with_load(r.csv("reserve_price_setter"), r, "period_id").set_index("demand_mw")
    en = t4.with_load(r.csv("price_setter"), r, "period_id").set_index("demand_mw")
    for load, reserve, energy, setter in ((5, "ORDC_STEP", "RESERVE_ORDC", "B"), (80, "ONLINE", "MARGINAL_UNIT", "A"),
                                          (120, "ZERO", "MARGINAL_UNIT", "B"), (142, "ORDC_STEP", "RESERVE_ORDC", "B")):
        assert set(res.loc[load, "class"]) == {reserve} and set(en.loc[load, "primary_class"]) == {energy}, load
        assert set(en.loc[load, "setter_ids"]) == {setter}, load
        assert en.loc[load, "setter_cost"].to_numpy() == pytest.approx(BLOCKS[load][4], abs=0.01)
    assert set(res.loc[80, "setter_ids"]) == {"B"} and res.loc[80, "setter_cost"].to_numpy() == pytest.approx(20, abs=0.01)
    assert en.loc[5, "flags"].str.contains("SHORTAGE").all()
    rents = r.csv("rents").set_index("resource_id")
    assert rents.loc["B"].reserve_rev == pytest.approx(2190 * (7.5 * 1000 + 15 * 20 + 8 * 1000), rel=Z_REL)
    assert rents.revenue_identity_residual.abs().max() <= 1e-2


@proxy
def test_online_class_uses_the_net_price(tmp_path):
    """7.3.16 B with the proxy, default tie-break cost: lambda = 20 + 0.01, still `ONLINE`, and Z^net = the T9f value."""
    cd = g9.write(toy(), tmp_path / "c")
    t4._sw(reserves__tiebreak_eps=0.01)(cd)
    r = t4.Run(cd, tmp_path / "out")
    t = r.csv("reserve_price_setter")
    assert r.failing() == [] and set(t["class"]) == {"ONLINE"} and z_net(r) == pytest.approx(Z_ON, rel=Z_REL)
    assert t.price.to_numpy() == pytest.approx(20.01, abs=ABS) and t.setter_cost.to_numpy() == pytest.approx(20.01, abs=ABS)


@proxy
def test_health_check_reads_the_data_not_the_matrix(tmp_path, monkeypatch):
    """LP mutant h = 1/m, case data untouched: g_B = 6 holds 15 MW against 1.5 x 6 = 9, so `reserves.online` fails by 6 MW."""
    def inverse(lp):
        m = lp.a.tocoo(copy=True)
        rows, q = t4.block_positions(lp.rows, "res_online"), t4.block_positions(lp.cols, "res_q")
        hit = np.isin(m.row, rows) & ~np.isin(m.col, q)
        return {"a": t4._rebuild(m, data=np.where(hit, m.data * 2.5 / 1.5, m.data))}
    _, bad = t4._mutate("T9f", tmp_path, monkeypatch, inverse, toy())
    assert bad.sv.z_total == pytest.approx(H * 1_780, rel=Z_REL)
    assert bad.status("reserves.online") == "fail" and bad.check("reserves.online").value == pytest.approx(6, abs=1e-6)


@proxy
def test_storage_needs_no_min_load_frac(tmp_path):
    """The row is for thermal only: T9d under the proxy with A at 0.4 (slack: 16.5 <= 1.5 x 83.5) and a blank share for the store
    loads, writes 72 rows and keeps the T9d value."""
    s = g9.spec("T9d")
    s["switches"][KEY], s["min_load"] = "on", {"A": 0.4}
    r = t4.solve_dir(g9.write(s, tmp_path / "c"), s)
    assert r["z"] == pytest.approx(17_476_200, rel=Z_REL)
    assert len(t4.block_positions(r["sv"].lp.rows, "res_online")) == 72


@proxy
@pytest.mark.parametrize("shares,rows", [((0.8, 0.4), 144), ((0.4, 0.4), 72)], ids=["differ", "equal"])
def test_pooling_key_holds_min_load_frac(shares, rows, tmp_path):
    """7.3.16 A.2 item 4: two units equal in all but min_load_frac stay apart under the proxy; equal ones become one pool. Either way
    30 MW of 0.4 units carries the 15 MW as in T9f."""
    s = toy()
    s["resources"] = [g9.A, g9._th("B1", 50, k0=30), g9._th("B2", 50, k0=30)]
    s |= dict(elig={("B1", "spin"): 1, ("B2", "spin"): 1}, min_load=dict(zip(("B1", "B2"), shares)))
    cd = g9.write(s, tmp_path / "c")
    t4._csv("resources", lambda d: t4._set(d, "tech", "B", lambda x: x.resource_id != "A"))(cd)
    from capex.run import solve_case
    sv = solve_case(load_case(cd))
    assert len(t4.block_positions(sv.lp.rows, "res_online")) == rows and sv.z_total == pytest.approx(Z_ON, rel=Z_REL)


def _share(value):
    return t4._csv("reserve_eligibility", lambda d: t4._set(d, "min_load_frac", value, lambda x: x.resource_id == "B"))


FAULTS = {
    "reserves_off": (t4._cfg(lambda c: (c["switches"].pop("reserves.tiebreak_eps"), c["switches"].update({"reserves.enabled": "off"}))),
                     r"reserves\.online_proxy"),
    "reserves_absent": (t4._cfg(lambda c: [c["switches"].pop(k) for k in ("reserves.enabled", "reserves.tiebreak_eps")]),
                        r"reserves\.online_proxy"),
    "bad_value": (t4._sw(reserves__online_proxy="maybe"), r"reserves\.online_proxy"),
    "old_version": (t4._cfg(lambda c: c.update(formulation_version="F-0.9")), r"reserves\."),
    "uc_enabled": (t4._sw(uc__enabled="on"), r"uc\.enabled"),
    "blank_share": (_share(np.nan), r"min_load_frac"),
    "share_above_one": (_share(1.01), r"min_load_frac"),
    "negative_share": (_share(-0.1), r"min_load_frac"),
}


@proxy
@pytest.mark.parametrize("fault", list(FAULTS))
def test_loader_rejects(fault, tmp_path):
    edit, match = FAULTS[fault]
    load_case(g9.write(toy(), tmp_path / "control"))      # the unfaulted case loads, so the error below is the fault's
    cd = g9.write(toy(), tmp_path / "bad")
    edit(cd)
    with pytest.raises(DataError, match=match):
        load_case(cd)
