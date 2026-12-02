"""Gate 5b section 5: invariance I1-I7 and perturbation P1-P5 on every T5b toy (case transforms are written here, staged to
tmp_path, and solved with the production model). Unique builds compare rel 1e-6, Z rel 1e-7 (I5: 1e-9). P1-P4 are
theorems of parametric LP (Bertsimas and Tsitsiklis 1997, 5.4): for cost vectors c, c' with optima x, x',
(c'-c).(x'-x) <= 0 and (c'-c).x' <= Z' - Z <= (c'-c).x. P5 is a direction check, not a theorem.
The X-family X(12) runs (rts_gmlc_x, _hgas, _lcstor) are `slow`: a reduced battery (I4, I6, P2, P4) per case."""
from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import pytest

import g5blib as g

TOYS = g.TOYS
BT = 1e-6                                             # builds, relative
ZT = 1e-7


# ------------------------------------------------------------------------------------------------------ helpers
def bvec(sv) -> dict:
    """{column key: value} over every candidate build column (gen x; storage xP, xE)."""
    out = {}
    for rid, v in g.builds(sv).items():
        if isinstance(v, tuple):
            out[(rid, "xP")], out[(rid, "xE")] = v
        else:
            out[(rid, "x")] = v
    return out


def assert_builds_equal(a: dict, b: dict, scale: float = 1.0, tol: float = BT, idmap=None):
    idmap = idmap or {}
    for (rid, col), v in a.items():
        w = b[(idmap.get(rid, rid), col)]
        assert abs(w - scale * v) <= tol * max(1.0, abs(scale * v)), (rid, col, v, w, scale)


def block_means(sv, zmap=None) -> dict:
    """Block-average pi: hours grouped by (demand of every zone, availability of every resource); mean pi per zone name.
    Hourly duals can be degenerate; block means are what the toys' known answers are stated in."""
    case = sv.case
    zmap = zmap or {}
    zn = [zmap.get(z, z) for z in case.zones]
    pi = g.pi_hourly(sv)
    D, A = case.demand, case.gen.avail
    out = {}
    P, T = D.shape[1], D.shape[2]
    keys = {}
    for p in range(P):
        for t in range(T):
            k = (tuple(sorted((zn[z], round(float(D[z, p, t]), 6)) for z in range(len(zn)))),
                 tuple(sorted((str(case.gen.ids[i]), round(float(A[i, p, t]), 6)) for i in range(len(case.gen.ids)))))
            keys.setdefault(k, []).append((p, t))
    for k, hrs in keys.items():
        for z in range(len(zn)):
            out[(zn[z], k)] = float(np.mean([pi[z, p, t] for p, t in hrs]))
    return out


def rents_of(sv, case_dir) -> dict:
    c = g.certificates(sv, case_dir).rows
    return {(r.resource_id, r.column): r.rent for r in c.itertuples()}


def first_gen_candidate(sv):
    gen = sv.case.gen
    x = sv.var("x")
    for i, rid in enumerate(gen.ids):
        if gen.status[i] == "candidate" and x[i] > 1e-6:
            return rid, float(x[i])
    return None, 0.0


def dollar_edit(lam):
    cols = ["mc_override_usd_mwh", "cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr", "vom_usd_mwh", "capex_usd_mw",
            "fom_usd_mw_yr", "capex_usd_mwh", "fom_usd_mwh_yr"]

    def f(df):
        for c in cols:
            if c in df.columns:
                df[c] = df[c] * lam
        return df
    return f


def mw_edit(k):
    cols = ["k0_mw", "xmax_mw", "e0_mwh", "xmax_mwh"]

    def f(df):
        for c in cols:
            if c in df.columns:
                df[c] = df[c] * k            # inf stays inf
        return df
    return f


def scale_cols(df, cols, k):
    for c in cols:
        if c in df.columns:
            df[c] = df[c] * k
    return df


@pytest.fixture
def run(staged_solve):
    def go(case, key, **kw):
        return staged_solve(case, key, **kw)
    return go


# ============================================================================================ invariances I1-I7
@pytest.mark.parametrize("case", TOYS)
def test_i1_split_candidate_into_two_identical_copies(case, solved, run):
    """Sum of the copies equals the original; Z equal. A finite X^max is halved (T5b_screen uses finite X^max here)."""
    sv0 = solved(case)
    st = sv0.case.storage
    gen_c = [rid for i, rid in enumerate(sv0.case.gen.ids) if sv0.case.gen.status[i] == "candidate"]
    st_c = [rid for i, rid in enumerate(st.ids) if st.status[i] == "candidate"]
    target = (gen_c or st_c)[0]
    other = target + "_dup"

    def res(df):
        row = df[df["resource_id"] == target].copy()
        row["resource_id"] = other
        for c in ("xmax_mw", "xmax_mwh"):
            if c in row.columns:
                row[c] = row[c] * 0.5
        d2 = df.copy()
        d2.loc[d2["resource_id"] == target, [c for c in ("xmax_mw", "xmax_mwh") if c in d2.columns]] *= 0.5
        return pd.concat([d2, row], ignore_index=True)

    def dup_rows(df):
        row = df[df["resource_id"] == target].copy()
        row["resource_id"] = other
        return pd.concat([df, row], ignore_index=True)
    sv1, _ = run(case, "i1", edits={"resources": res, "availability": dup_rows, "availability_meta": dup_rows}
                 if case.startswith("T5b_vres") and target == "pv" else {"resources": res})
    b0, b1 = bvec(sv0), bvec(sv1)
    for col in ("x", "xP", "xE"):
        if (target, col) in b0:
            assert b1[(target, col)] + b1[(other, col)] == pytest.approx(b0[(target, col)], rel=BT, abs=1e-6)
    assert sv1.z_total == pytest.approx(sv0.z_total, rel=ZT)


@pytest.mark.parametrize("case", ["T5b_screen", "T5b_vres", "T5b_vres_b", "T5b_2zone", "T5b_2zone_b"])
def test_i2_merge_and_cost_tranches(case, solved, run):
    """(a) Two identical finite-X^max copies merged into one with the summed X^max: same Z and total. (b) Cost tranches with
    total X^max unchanged and the second 0.1% dearer: Z within [Z0, Z0 + 0.001 C x*], and the cheapest tranche fills first."""
    sv0 = solved(case)
    target, xs = first_gen_candidate(sv0)
    assert target
    other = target + "_t2"
    cap = 1.5 * xs

    def with_cap(df):
        df.loc[df["resource_id"] == target, "xmax_mw"] = cap
        return df

    def tranche(delta, half):
        def f(df):
            row = df[df["resource_id"] == target].copy()
            row["resource_id"] = other
            row["cfix_override_usd_mw_yr"] = row["cfix_override_usd_mw_yr"] * (1 + delta)
            d2 = df.copy()
            d2.loc[d2["resource_id"] == target, "xmax_mw"] = half
            row["xmax_mw"] = cap - half
            return pd.concat([d2, row], ignore_index=True)
        return f

    def dup(df):
        if "resource_id" not in df.columns:
            return df
        row = df[df["resource_id"] == target].copy()
        if not len(row):
            return df
        row["resource_id"] = other
        return pd.concat([df, row], ignore_index=True)
    extra = {"availability": dup, "availability_meta": dup} if case.startswith("T5b_vres") else {}
    merged, _ = run(case, "i2m", edits={"resources": with_cap})
    same, _ = run(case, "i2s", edits={"resources": tranche(0.0, cap / 2), **extra})
    assert same.z_total == pytest.approx(merged.z_total, rel=ZT)
    b = bvec(same)
    assert b[(target, "x")] + b[(other, "x")] == pytest.approx(bvec(merged)[(target, "x")], rel=BT, abs=1e-6)
    cost = float(g.c_data(g.CASES / case).set_index("resource_id").loc[target, "c_p"])
    tr, _ = run(case, "i2t", edits={"resources": tranche(1e-3, 0.6 * xs), **extra})
    bt = bvec(tr)
    assert merged.z_total * (1 - ZT) <= tr.z_total <= merged.z_total + 1e-3 * cost * xs * 1.001 + 1e-6
    if bt[(other, "x")] > 1e-6:
        assert bt[(target, "x")] >= 0.6 * xs - 1e-6, "dearer tranche used before the cheap one is full"
    assert bt[(target, "x")] >= min(0.6 * xs, bt[(target, "x")] + bt[(other, "x")]) - 1e-6


@pytest.mark.parametrize("lam", [1e-3, 1e3])
@pytest.mark.parametrize("case", TOYS)
def test_i3_dollar_scaling(case, lam, solved, run):
    """Every $ input x lambda (capex, FOM, fuel/MC, VOM, VOLL): builds equal; Z, pi, rents x lambda."""
    sv0 = solved(case)
    key = f"i3_{lam:g}"
    sv1, d1 = run(case, key, edits={"resources": dollar_edit(lam)}, top={"voll_usd_mwh": float(sv0.case.voll) * lam})
    assert_builds_equal(bvec(sv0), bvec(sv1))
    assert sv1.z_total == pytest.approx(lam * sv0.z_total, rel=ZT)
    m0, m1 = block_means(sv0), block_means(sv1)
    for k, v in m0.items():
        assert m1[k] == pytest.approx(lam * v, rel=1e-6, abs=1e-6 * lam), (k, v, m1[k])
    r0, r1 = rents_of(sv0, g.CASES / case), rents_of(sv1, d1)
    for k, v in r0.items():
        if k[1] == "xE" and abs(bvec(sv0)[k]) < 1e-6 and abs(bvec(sv0).get((k[0], "xP"), 1)) < 1e-6:
            continue                                  # storage at P = E = 0: dual-degenerate (check 7), not compared
        if bvec(sv0)[k] < 1e-6 and k[0] in {s for s in sv0.case.storage.ids}:
            continue
        assert r1[k] == pytest.approx(lam * v, rel=1e-6, abs=1e-6 * lam)


@pytest.mark.parametrize("case", TOYS)
def test_i4_mw_scaling(case, solved, run):
    """Every MW/MWh input x 10 (load, K0, E0, X^max, links): builds x 10; pi equal; Z x 10."""
    sv0 = solved(case)
    edits = {"resources": mw_edit(10.0), "load": lambda df: scale_cols(df, ["demand_mw"], 10.0)}
    if case.startswith("T5b_2zone"):
        edits["links"] = lambda df: scale_cols(df, ["ntc_fwd_mw", "ntc_rev_mw"], 10.0)
    sv1, _ = run(case, "i4", edits=edits)
    assert_builds_equal(bvec(sv0), bvec(sv1), scale=10.0)
    assert sv1.z_total == pytest.approx(10 * sv0.z_total, rel=ZT)
    m0, m1 = block_means(sv0), block_means(sv1)
    # keys carry the demand level: rebuild a comparable index by position (same hour grouping, demand x 10)
    v0 = sorted(m0.values())
    v1 = sorted(m1.values())
    assert v1 == pytest.approx(v0, rel=1e-6, abs=1e-6)


@pytest.mark.parametrize("case", TOYS)
def test_i5_relabel_zones_and_shuffle_rows(case, solved, run):
    """Zone ids relabelled, rows of every table shuffled: builds per mapped resource equal; Z rel 1e-9; block pi equal."""
    sv0 = solved(case)
    zmap = {z: f"zz_{9 - i}" for i, z in enumerate(sv0.case.zones)}
    rng = np.random.default_rng(5)

    def shuffle(df):
        return df.sample(frac=1.0, random_state=int(rng.integers(1 << 30))).reset_index(drop=True)

    def relabel(cols):
        def f(df):
            for c in cols:
                df[c] = df[c].map(zmap)
            return shuffle(df)
        return f
    edits = {"zones": relabel(["zone_id"]), "load": relabel(["zone"]), "load_meta": relabel(["zone"]),
             "resources": relabel(["zone"]), "finance": shuffle}
    if case.startswith("T5b_2zone"):
        edits["links"] = relabel(["zone_from", "zone_to"])
    if case.startswith("T5b_vres"):
        edits["availability"] = shuffle
    sv1, _ = run(case, "i5", edits=edits)
    assert_builds_equal(bvec(sv0), bvec(sv1), tol=1e-6)
    assert sv1.z_total == pytest.approx(sv0.z_total, rel=1e-9)
    m0, m1 = block_means(sv0, zmap), block_means(sv1)
    assert set(m0) == set(m1)
    for k, v in m0.items():
        assert m1[k] == pytest.approx(v, rel=1e-6, abs=1e-6)


@pytest.mark.parametrize("case", TOYS)
def test_i6_weights_and_fixed_costs_doubled(case, solved):
    """All w_p x 2 and every fixed cost x 2: builds equal, Z x 2 (annual-vs-weighted bookkeeping), pi equal.
    The loader rejects weight_blocks that do not sum to D_y/3, so the transform is applied to the in-memory Case."""
    sv0 = solved(case)
    sv1 = g.solve_case_object(g.double_w_and_fixed(sv0.case))
    assert_builds_equal(bvec(sv0), bvec(sv1))
    assert sv1.z_total == pytest.approx(2 * sv0.z_total, rel=ZT)
    assert sorted(block_means(sv1).values()) == pytest.approx(sorted(block_means(sv0).values()), rel=1e-6, abs=1e-6)


def test_i6_is_not_expressible_as_case_data(tmp_path):
    """Spec gap evidence: weight_blocks x 2 in periods.csv is a DataError (sum of weights != D_y/3)."""
    from capex.errors import DataError
    d = g.stage("T5b_screen", tmp_path, edits={"periods": lambda df: scale_cols(df, ["weight_blocks"], 2.0)})
    with pytest.raises(DataError, match="sum of weights"):
        g.solve(d)


@pytest.mark.parametrize("case", TOYS)
def test_i7_period_duplicated_with_half_weights(case, solved, run):
    """One period duplicated, each copy w_p/2 (storage.inter_period off): builds and Z equal."""
    sv0 = solved(case)

    def per(df):
        a, b = df.copy(), df.copy()
        a["weight_blocks"] /= 2
        b["weight_blocks"] /= 2
        b["period_id"] = "p2"
        return pd.concat([a, b], ignore_index=True)

    def dup(df):
        b = df.copy()
        b["period_id"] = "p2"
        return pd.concat([df, b], ignore_index=True)
    edits = {"periods": per, "load": dup}
    if case.startswith("T5b_vres"):
        edits["availability"] = dup
    sv1, _ = run(case, "i7", edits=edits, switches={"storage.inter_period": "off"})
    assert_builds_equal(bvec(sv0), bvec(sv1))
    assert sv1.z_total == pytest.approx(sv0.z_total, rel=ZT)


# ========================================================================================== perturbations P1-P5
def delta_dot(sv_x, c0: pd.DataFrame, c1: pd.DataFrame) -> float:
    """(c1 - c0) . x over the candidate build columns, cost vectors from the case data (own c_data)."""
    d0, d1 = c0.set_index("resource_id"), c1.set_index("resource_id")
    b = g.builds(sv_x)
    tot = 0.0
    for rid, v in b.items():
        if isinstance(v, tuple):
            tot += (d1.loc[rid, "c_p"] - d0.loc[rid, "c_p"]) * v[0] + (d1.loc[rid, "c_e"] - d0.loc[rid, "c_e"]) * v[1]
        else:
            tot += (d1.loc[rid, "c_p"] - d0.loc[rid, "c_p"]) * v
    return float(tot)


def built_techs(sv):
    gen, st = sv.case.gen, sv.case.storage
    x, xp = sv.var("x"), sv.var("xP")
    techs = {}
    for i in range(len(gen.ids)):
        if gen.status[i] == "candidate" and x[i] > 1e-6:
            techs.setdefault(gen.tech[i], []).append(gen.ids[i])
    for i in range(len(st.ids)):
        if st.status[i] == "candidate" and xp[i] > 1e-6:
            techs.setdefault(st.tech[i], []).append(st.ids[i])
    return techs


def capex_edit(ids, k):
    cols = ["cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr", "capex_usd_mw", "capex_usd_mwh"]

    def f(df):
        m = df["resource_id"].isin(ids)
        for c in cols:
            if c in df.columns:
                df[c] = df[c].astype(float)
                df.loc[m, c] = df.loc[m, c] * k
        return df
    return f


def weighted_build(sv, ids, cost: pd.DataFrame) -> float:
    """sum over the tech group's columns of (base-case cost) x (build): the quantity the parametric-LP theorem orders."""
    cd = cost.set_index("resource_id")
    b = g.builds(sv)
    tot = 0.0
    for rid in ids:
        v = b[rid]
        tot += cd.loc[rid, "c_p"] * (v[0] if isinstance(v, tuple) else v)
        if isinstance(v, tuple):
            tot += cd.loc[rid, "c_e"] * v[1]
    return float(tot)


@pytest.mark.parametrize("case", [c for c in TOYS if c != "T5b_arb_b"])
def test_p1_capex_pm10_per_built_tech(case, solved, run):
    """x_k(1.1C) <= x_k(C) <= x_k(0.9C) (cost-weighted per tech group at base prices, the theorem-backed form for storage;
    equal to the MW build for a single-column tech) and d.x' <= Z' - Z <= d.x with d = c' - c the cost change."""
    sv0 = solved(case)
    c0 = g.c_data(g.CASES / case)
    techs = built_techs(sv0)
    assert techs
    for k, ids in techs.items():
        up, d_up = run(case, f"p1u_{k}", edits={"resources": capex_edit(ids, 1.1)})
        dn, d_dn = run(case, f"p1d_{k}", edits={"resources": capex_edit(ids, 0.9)})
        q_up, q_0, q_dn = (weighted_build(sv, ids, c0) for sv in (up, sv0, dn))
        tol = 1e-6 * max(1.0, q_0)
        assert q_up <= q_0 + tol and q_0 <= q_dn + tol, (k, q_up, q_0, q_dn)
        tz = ZT * sv0.z_total
        for sv1, d1 in ((up, d_up), (dn, d_dn)):
            c1 = g.c_data(d1)
            dz = sv1.z_total - sv0.z_total
            lo, hi = delta_dot(sv1, c0, c1), delta_dot(sv0, c0, c1)
            assert lo - tz <= dz <= hi + tz, (k, lo, dz, hi)


def test_p1_arb_b_stays_unbuilt_when_capex_rises(run):
    """T5b_arb_b builds nothing: capex +10% keeps it at zero and leaves Z unchanged (x = 0 optimum, Z' = Z)."""
    sv, _ = run("T5b_arb_b", "p1u_all", edits={"resources": capex_edit(["bat"], 1.1)})
    assert abs(sv.var("xP").sum()) < 1e-6 and sv.z_total == pytest.approx(26_280_000.0, rel=ZT)


def gas_edit(k, case):
    cols = ["mc_override_usd_mwh"]

    def f(df):
        m = df["type"] == "TH"
        for c in cols:
            df.loc[m, c] = df.loc[m, c] * k
        return df
    return f


@pytest.mark.parametrize("case", TOYS)
def test_p2_fuel_price_pm10(case, solved, run):
    """All thermal marginal costs +-10% (toys carry MC overrides, heat rate 1): fuel-cost-weighted burn
    sum_TH MC0 w g is non-increasing in price; Z' - Z within [d.x', d.x] with d.x = 0.1 sum_TH MC0 w g."""
    sv0 = solved(case)
    gen = sv0.case.gen
    th = np.flatnonzero(gen.kind == "TH")
    w = sv0.case.w[None, :, None]

    def burn(sv):
        return float((gen.mc[th] * w * sv.var("g")[th]).sum())
    up, _ = run(case, "p2u", edits={"resources": gas_edit(1.1, case)})
    dn, _ = run(case, "p2d", edits={"resources": gas_edit(0.9, case)})
    b_up, b_0, b_dn = burn(up), burn(sv0), burn(dn)
    tol = 1e-6 * max(1.0, b_0)
    assert b_up <= b_0 + tol and b_0 <= b_dn + tol, (b_up, b_0, b_dn)
    tz = ZT * sv0.z_total
    for sv1, k, b1 in ((up, 0.1, b_up), (dn, -0.1, b_dn)):
        dz = sv1.z_total - sv0.z_total
        assert k * b1 - tz <= dz <= k * b_0 + tz, (k, k * b1, dz, k * b_0)


@pytest.mark.parametrize("case", TOYS)
def test_p3_voll_pm10(case, solved, run):
    """USE non-increasing in VOLL; Z' - Z within [dV USE', dV USE]."""
    sv0 = solved(case)
    voll = float(sv0.case.voll)
    w = sv0.case.w[None, :, None]
    use = lambda sv: float((w * sv.var("use")).sum())
    up, _ = run(case, "p3u", top={"voll_usd_mwh": voll * 1.1})
    dn, _ = run(case, "p3d", top={"voll_usd_mwh": voll * 0.9})
    assert use(up) <= use(sv0) + 1e-6 and use(sv0) <= use(dn) + 1e-6
    tz = ZT * sv0.z_total
    for sv1, k in ((up, 0.1), (dn, -0.1)):
        dz = sv1.z_total - sv0.z_total
        assert k * voll * use(sv1) - tz <= dz <= k * voll * use(sv0) + tz


@pytest.mark.parametrize("case", [c for c in TOYS if c != "T5b_arb_b"])
def test_p4_cap_largest_build_at_half(case, solved, run):
    """X^max of the largest build capped at 50%: Z' >= Z; the capped column is at its limit with R >= C (C3) and C6 holds
    with the at_max term (formulation 3.1: C6 gains sum_at_max (R - C) X^max)."""
    sv0 = solved(case)
    b = g.builds(sv0)
    rid = max(b, key=lambda r: b[r][0] if isinstance(b[r], tuple) else b[r])
    isst = isinstance(b[rid], tuple)
    big = b[rid][0] if isst else b[rid]
    col = "xmax_mw"

    def cap(df):
        df.loc[df["resource_id"] == rid, col] = 0.5 * big
        return df
    sv1, d1 = run(case, "p4", edits={"resources": cap})
    assert sv1.z_total >= sv0.z_total * (1 - 1e-9)
    c = g.certificates(sv1, d1)
    row = c.rows[(c.rows["resource_id"] == rid) & (c.rows["column"] == ("xP" if isst else "x"))].iloc[0]
    assert row["status"] == "at_max", row
    assert row["rent"] >= row["c_data"] * (1 - 1e-6)
    cr, br = g.congestion_rent(sv1), g.blackout_rent(sv1)
    s = c.summary
    assert abs(s["money"] - (s["z_lp"] + s["existing_rent"] + s["at_max_rent"] + cr + br)) <= 1e-7 * abs(s["money"])
    assert s["at_max_rent"] > 0, "capping an interior build makes its rent exceed its cost"


@pytest.mark.parametrize("case", TOYS)
def test_p5_load_up_10pct_adds_capacity(case, solved, run):
    """Direction check (not a theorem): total new MW does not fall when load rises 10%. Reported (warning) if it does; the
    only toy where it does (T5b_arb) must match its hand explanation."""
    sv0 = solved(case)
    sv1, _ = run(case, "p5", edits={"load": lambda df: scale_cols(df, ["demand_mw"], 1.1)})

    def new_mw(sv):
        return float(sv.var("x").sum() + sv.var("xP").sum())
    a, b = new_mw(sv0), new_mw(sv1)
    if b < a - 1e-6:
        warnings.warn(f"P5 direction violated on {case}: new MW {a:.3f} -> {b:.3f} at load x 1.1 (reported, not judged)")
    if b < a - 1e-6:
        # Explained, not a defect: in T5b_arb the storage charges into G1's headroom (100 MW less the low load); load x 1.1
        # lifts the low-hour load 50 -> 55 MW, so the headroom, and with it the build, falls 50 -> 45 MW.
        assert case == "T5b_arb" and b == pytest.approx(100.0 - 55.0, abs=1e-6)


# ================================================================================= X-family (slow, reduced battery)
XFAM = ["rts_gmlc_x", "rts_gmlc_x_hgas", "rts_gmlc_x_lcstor"]


@pytest.mark.slow
@pytest.mark.parametrize("case", XFAM)
def test_x12_invariance_and_perturbation_battery(case, staged_solve, tmp_path):
    """I4 (MW x 10), I6 (w and fixed costs x 2), P2 (gas price +10%: gas burn in MMBtu non-increasing) and P4 (cap the largest
    build at 50%) on X(12) of the X-family case. 5 solves of ~30 s each."""
    sw = g.x_switches(12)
    sv0, d0 = staged_solve(case, "x12", switches=sw, version="F-0.5")
    b0 = bvec(sv0)
    # I4
    edits = {"resources": mw_edit(10.0), "load": lambda df: scale_cols(df, ["demand_mw"], 10.0),
             "links": lambda df: scale_cols(df, ["ntc_fwd_mw", "ntc_rev_mw"], 10.0)}
    sv4, _ = staged_solve(case, "x12_i4", switches=sw, version="F-0.5", edits=edits)
    assert sv4.z_total == pytest.approx(10 * sv0.z_total, rel=1e-6)
    p12 = g.prob_clustered(case, 12, tmp_path)
    g.builds_equal_or_overlap(case, sv0, sv4, 10.0, tmp_path, p=p12)          # unique: equal x 10; non-unique: inside the range
    # I6
    # (w doubling is not expressible as case data, see test_i6_is_not_expressible_as_case_data; at the Case level on X(12):)
    sv6 = g.solve_case_object(g.double_w_and_fixed(sv0.case))
    assert sv6.z_total == pytest.approx(2 * sv0.z_total, rel=1e-6)
    g.builds_equal_or_overlap(case, sv0, sv6, 1.0, tmp_path, p=p12)
    # P2: gas fuel price +10%
    gas_hubs = pd.read_csv(g.CASES / "rts_gmlc" / "fuel_map.csv").set_index("fuel").loc["gas", "fuel_hub"]
    sv2, _ = staged_solve(case, "x12_p2", switches=sw, version="F-0.5", edits={
        "fuel_prices": lambda df: df.assign(price_usd_mmbtu=np.where(df["fuel_hub"] == gas_hubs, df["price_usd_mmbtu"] * 1.1,
                                                                    df["price_usd_mmbtu"]))})
    res = pd.read_csv(g.CASES / case / "resources.csv").set_index("resource_id")

    def burn(sv):
        gen = sv.case.gen
        hr = np.array([res.loc[i, "heat_rate_mmbtu_mwh"] if res.loc[i, "fuel"] == "gas" else 0.0 for i in gen.ids], float)
        return float((hr[:, None, None] * sv.case.w[None, :, None] * sv.var("g")).sum())
    assert burn(sv2) <= burn(sv0) * (1 + 1e-9)
    # P4
    big = max((k for k in b0 if k[1] == "x"), key=lambda k: b0[k])
    sv_p4, _ = staged_solve(case, "x12_p4", switches=sw, version="F-0.5", edits={
        "resources": lambda df: df.assign(xmax_mw=np.where(df["resource_id"] == big[0], 0.5 * b0[big], df["xmax_mw"]))})
    assert sv_p4.z_total >= sv0.z_total * (1 - 1e-9)
