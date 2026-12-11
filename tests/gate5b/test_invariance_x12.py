"""Gate 5b section 5 on X(12) of rts_gmlc_x, _hgas, _lcstor (F5b-1b-5): I1, I2, I3, I5, I7 and P1, P3, P5, one `slow` test per check,
parametrized over the case name (so CAPEX_SLOW_CASE=<case> selects them). I4, I6, P2, P4 stay in test_invariance.py.
Written from docs/gates/gate-5b.md section 5 and docs/formulation.md, not from capex internals; the only code facts used are the
Case array fields (w, demand, gen.mc, gen.avail) for I7, which the loader cannot express as case data (see I6).

Tolerances are the spec's: unique builds rel 1e-6, Z rel 1e-7 (I5: 1e-9). X(12) optima can be non-unique (the zone split of a tech
is degenerate, F5b-1b-2): a tech-zone build group that differs from the reference beyond 1e-6 rel is then compared by RANGE, i.e. it
must lie inside the independent build range (xlp: min/max of the group s.t. cost <= Z*(1+1e-6)) +- 1e-3 MW, same pattern as the
existing X(12) battery (`g.builds_equal_or_overlap`). P1/P3 are parametric-LP theorems (Bertsimas and Tsitsiklis 1997, 5.4) and
hold for every pair of optima, so they need no range handling. P5 is a direction check: recorded and printed, never failed.
Solves are not cached except the shared base X(12) (session cache `staged_solve(case, "x12", ...)`), to bound memory.
Per case: I1 1 solve, I2 3, I3 2 (+ certificates), I5 1, I7 2, P1 2 per built tech group, P3 2, P5 1."""
from __future__ import annotations

import dataclasses
import warnings

import numpy as np
import pandas as pd
import pytest
import yaml

import g5blib as g
from test_invariance import delta_dot, built_techs, scale_cols, weighted_build

XFAM = ["rts_gmlc_x", "rts_gmlc_x_hgas", "rts_gmlc_x_lcstor"]
BT, ZT = 1e-6, 1e-7
SW = lambda **kw: {**g.x_switches(12), **kw}                      # noqa: E731  X(12) (n=4 under CAPEX_SLOW_N)
FIXED_COLS = ["capex_usd_mw", "fom_usd_mw_yr", "capex_usd_mwh", "fom_usd_mwh_yr"]
DOLLAR_COLS = FIXED_COLS + ["vom_usd_mwh", "cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr", "mc_override_usd_mwh"]


# ------------------------------------------------------------------------------------------------------ fixtures
@pytest.fixture(scope="module")
def base(staged_solve):
    def get(case):
        return staged_solve(case, "x12", switches=g.x_switches(12), version="F-0.5")
    return get


@pytest.fixture
def solve_x(tmp_path_factory):
    """solve_x(case, key, switches=None, **stage_kwargs) -> (Solved, staged dir); uncached."""
    def go(case, key, switches=None, **kw):
        d = g.stage(case, tmp_path_factory.mktemp(f"{case}_{key}"), name=f"{case}_{key}", switches=SW(**(switches or {})),
                    version="F-0.5", **kw)
        return g.solve(d), d
    return go


class Oracle:
    """Independent build ranges (xlp, no capex import) of the problem staged in `d`, computed lazily and cached per group."""

    def __init__(self, d):
        self.d, self._p, self._z, self._rng = d, None, None, {}

    @property
    def p(self):
        if self._p is None:
            from capex.data import load_case
            import xlp
            p = xlp.read_case(self.d)
            c = load_case(self.d)
            bm = c.block_map[["period_id", "hours"]] if p.s_linked.any() else None
            self._p = p.replace_periods(w=c.w, D=c.demand, g_mc=c.gen.mc, g_av=c.gen.avail, period_ids=list(c.periods), block_map=bm)
        return self._p

    def ranges(self, keys):
        import xlp
        need = [k for k in keys if k not in self._rng]
        if need:
            if self._z is None:
                self._z = xlp.build_and_solve(self.p, presolve="on").z
            gr = {k: m for k, m in g.tech_zone_groups(self.p).items() if k in need}
            assert set(gr) == set(need), set(need) - set(gr)
            rng = xlp.build_range(self.p, gr, self._z).set_index("group")
            for k in need:
                self._rng[k] = (float(rng.loc[k, "x_min"]), float(rng.loc[k, "x_max"]))
        return {k: self._rng[k] for k in keys}


def groups_of(sv, inv: dict | None = None) -> dict:
    """{'tech|zone|mw' (storage also '|mwh'): summed candidate build}; zone names mapped back by `inv` (I5)."""
    inv = inv or {}
    case = sv.case
    zn = [inv.get(z, z) for z in case.zones]
    out = {}
    gen, st = case.gen, case.storage
    x, xp, xe = sv.var("x"), sv.var("xP"), sv.var("xE")
    for i in range(len(gen.ids)):
        if gen.status[i] == "candidate":
            k = f"{gen.tech[i]}|{zn[int(gen.zone[i])]}|mw"
            out[k] = out.get(k, 0.0) + float(x[i])
    for i in range(len(st.ids)):
        if st.status[i] == "candidate":
            k = f"{st.tech[i]}|{zn[int(st.zone[i])]}|"
            out[k + "mw"] = out.get(k + "mw", 0.0) + float(xp[i])
            out[k + "mwh"] = out.get(k + "mwh", 0.0) + float(xe[i])
    return out


def assert_groups_match(oracle: Oracle, v0: dict, v1: dict, scale: float = 1.0):
    """Unique tech-zone builds equal (rel 1e-6, floor 1 MW); groups that differ are non-unique and must lie in the independent
    build range of the reference problem (+- 1e-3 MW). Returns the list of groups compared by range."""
    assert set(v0) == set(v1), (set(v0) ^ set(v1))
    bad = [k for k in v0 if abs(v1[k] - scale * v0[k]) > BT * max(1.0, abs(scale * v0[k]))]
    if bad:
        rng = oracle.ranges(bad)
        for k in bad:
            val = v1[k] / scale
            lo, hi = rng[k]
            assert lo - 1e-3 <= val <= hi + 1e-3, (k, val, (lo, hi), v0[k])
    return bad


def pi_mean(sv, zmap=None) -> dict:
    """Weight-averaged hourly price per zone name."""
    zmap = zmap or {}
    pi = g.pi_hourly(sv)
    w = sv.case.w[None, :, None] * np.ones_like(pi)
    return {zmap.get(z, z): float((pi[i] * w[i]).sum() / w[i].sum()) for i, z in enumerate(sv.case.zones)}


def largest_gen_candidate(sv):
    gen, x = sv.case.gen, sv.var("x")
    cand = [(float(x[i]), gen.ids[i]) for i in range(len(gen.ids)) if gen.status[i] == "candidate"]
    v, rid = max(cand)
    assert v > 1e-3, "X(12) builds no candidate generator"
    return rid, v


def vre_tables_with(case, rid) -> list:
    """Availability tables that carry rows for `rid` (so a copy of the resource needs copied rows)."""
    out = []
    for key in ("availability", "availability_meta"):
        spec = yaml.safe_load((g.CASES / case / "case.yaml").read_text())["tables"].get(key)
        if spec:
            df = pd.read_csv((g.CASES / case / spec["file"]).resolve(), usecols=["resource_id"])
            if (df["resource_id"] == rid).any():
                out.append(key)
    return out


def dup_rows_of(rid, new):
    def f(df):
        row = df[df["resource_id"] == rid].copy()
        row["resource_id"] = new
        return pd.concat([df, row], ignore_index=True)
    return f


def x_of(sv, rid) -> float:
    return float(sv.var("x")[list(sv.case.gen.ids).index(rid)])


# ================================================================================================================ I1
@pytest.mark.slow
@pytest.mark.parametrize("case", XFAM)
def test_x12_i1_split_candidate(case, base, solve_x):
    """I1: the largest built candidate generator split into two identical copies (X^max halved if finite; here infinite):
    sum of the copies = the original (tech-zone group, equal or in range), Z equal rel 1e-7."""
    sv0, d0 = base(case)
    rid, v = largest_gen_candidate(sv0)
    new = rid + "_dup"
    res = lambda df: pd.concat([df.assign(xmax_mw=np.where(df["resource_id"] == rid, df["xmax_mw"] * 0.5, df["xmax_mw"])),     # noqa: E731
                                df[df["resource_id"] == rid].assign(resource_id=new, xmax_mw=lambda r: r["xmax_mw"] * 0.5)],
                               ignore_index=True)
    edits = {"resources": res, **{k: dup_rows_of(rid, new) for k in vre_tables_with(case, rid)}}
    sv1, _ = solve_x(case, "i1", edits=edits)
    assert sv1.z_total == pytest.approx(sv0.z_total, rel=ZT)
    assert_groups_match(Oracle(d0), groups_of(sv0), groups_of(sv1))
    tot = x_of(sv1, rid) + x_of(sv1, new)
    grp = groups_of(sv1)
    zone = sv1.case.zones[int(sv1.case.gen.zone[list(sv1.case.gen.ids).index(rid)])]
    tech = sv1.case.gen.tech[list(sv1.case.gen.ids).index(rid)]
    assert tot <= grp[f"{tech}|{zone}|mw"] + 1e-6 * max(1.0, v)                      # the two copies are part of the group


# ================================================================================================================ I2
@pytest.mark.slow
@pytest.mark.parametrize("case", XFAM)
def test_x12_i2_merge_and_cost_tranches(case, base, solve_x):
    """I2 on the largest built candidate (x*): (a) one resource with X^max = 1.5x* (merged) vs two identical copies with the same
    total X^max: Z equal rel 1e-7, tech-zone builds equal or in the merged problem's range. (b) tranches with total X^max
    unchanged, the second 0.1% dearer (capex and FOM x 1.001): Z in [Z_merged, Z_merged + 1e-3 C x* 1.001], and a dearer
    tranche is used only when the cheap one is at its cap (same zone and data, so this holds at every optimum)."""
    sv0, d0 = base(case)
    rid, xs = largest_gen_candidate(sv0)
    new = rid + "_t2"
    cap = 1.5 * xs
    cost = float(g.c_data(g.CASES / case).set_index("resource_id").loc[rid, "c_p"])
    extra = {k: dup_rows_of(rid, new) for k in vre_tables_with(case, rid)}

    def merged(df):
        df.loc[df["resource_id"] == rid, "xmax_mw"] = cap
        return df

    def tranche(delta, half):
        def f(df):
            row = df[df["resource_id"] == rid].copy()
            row["resource_id"] = new
            for c in FIXED_COLS:
                if c in row.columns:
                    row[c] = row[c] * (1 + delta)
            d2 = df.copy()
            d2.loc[d2["resource_id"] == rid, "xmax_mw"] = half
            row["xmax_mw"] = cap - half
            return pd.concat([d2, row], ignore_index=True)
        return f
    m, dm = solve_x(case, "i2m", edits={"resources": merged})
    s, _ = solve_x(case, "i2s", edits={"resources": tranche(0.0, cap / 2), **extra})
    assert s.z_total == pytest.approx(m.z_total, rel=ZT)
    assert_groups_match(Oracle(dm), groups_of(m), groups_of(s))
    t, _ = solve_x(case, "i2t", edits={"resources": tranche(1e-3, 0.6 * xs), **extra})
    assert m.z_total * (1 - ZT) <= t.z_total <= m.z_total + 1e-3 * cost * xs * 1.001 + 1e-6 * abs(m.z_total)
    cheap, dear = x_of(t, rid), x_of(t, new)
    if dear > 1e-6 * max(1.0, xs):
        assert cheap >= 0.6 * xs - 1e-6 * max(1.0, xs), ("dearer tranche used before the cheap one is full", cheap, dear)


# ================================================================================================================ I3
@pytest.mark.slow
@pytest.mark.parametrize("lam", [1e-3, 1e3])
@pytest.mark.parametrize("case", XFAM)
def test_x12_i3_dollar_scaling(case, lam, base, solve_x):
    """I3: every $ input x lambda (capex, FOM, VOM, fuel prices, VOLL): builds equal (or in range), Z and the zone-mean price x
    lambda, rents of interior / at-max build columns x lambda."""
    sv0, d0 = base(case)

    def res(df):
        for c in DOLLAR_COLS:
            if c in df.columns:
                df[c] = df[c] * lam
        return df
    sv1, d1 = solve_x(case, f"i3_{lam:g}", edits={"resources": res,
                                                  "fuel_prices": lambda df: scale_cols(df, ["price_usd_mmbtu"], lam)},
                      top={"voll_usd_mwh": float(sv0.case.voll) * lam})
    assert sv1.z_total == pytest.approx(lam * sv0.z_total, rel=ZT)
    assert_groups_match(Oracle(d0), groups_of(sv0), groups_of(sv1))
    m0, m1 = pi_mean(sv0), pi_mean(sv1)
    for z, v in m0.items():
        assert m1[z] == pytest.approx(lam * v, rel=1e-6), (z, v, m1[z])
    r0 = g.certificates(sv0, d0).rows.set_index(["resource_id", "column"])
    r1 = g.certificates(sv1, d1).rows.set_index(["resource_id", "column"])
    for k, r in r0.iterrows():
        if r["status"] == "interior" and r1.loc[k, "status"] == "interior":              # unique-rent rows (R = C, zero profit)
            assert r1.loc[k, "rent"] == pytest.approx(lam * r["rent"], rel=1e-5), (k, r["rent"], r1.loc[k, "rent"])
        assert r1.loc[k, "c_data"] == pytest.approx(lam * r["c_data"], rel=1e-9)


# ================================================================================================================ I5
@pytest.mark.slow
@pytest.mark.parametrize("case", XFAM)
def test_x12_i5_relabel_zones_and_shuffle_rows(case, base, solve_x):
    """I5: zone ids relabelled (order reversed), rows of every table except the chronological `periods` shuffled: builds per mapped tech-zone equal (or in range),
    Z rel 1e-9, zone-mean price equal."""
    sv0, d0 = base(case)
    zmap = {z: f"zz_{9 - i}" for i, z in enumerate(sv0.case.zones)}
    inv = {v: k for k, v in zmap.items()}
    rng = np.random.default_rng(5)
    keys = list(yaml.safe_load((g.CASES / case / "case.yaml").read_text())["tables"])

    def shuffle(df):
        return df.sample(frac=1.0, random_state=int(rng.integers(1 << 30))).reset_index(drop=True)

    def relabel(cols):
        def f(df):
            for c in cols:
                df[c] = df[c].map(zmap)
            return shuffle(df)
        return f
    # `periods` is the one table not shuffled: for a clustered run its row order IS the chronology (source_start_date must be the
    # consecutive block starts, DataError ts.source_not_full_year otherwise), so it is an ordered table, not a set of rows.
    edits = {k: shuffle for k in keys if k != "periods"}
    edits.update(zones=relabel(["zone_id"]), load=relabel(["zone"]), load_meta=relabel(["zone"]), resources=relabel(["zone"]),
                 links=relabel(["zone_from", "zone_to"]))
    sv1, _ = solve_x(case, "i5", edits=edits)
    assert sv1.z_total == pytest.approx(sv0.z_total, rel=1e-9)
    assert_groups_match(Oracle(d0), groups_of(sv0), groups_of(sv1, inv))
    m0, m1 = pi_mean(sv0), pi_mean(sv1, inv)
    for z, v in m0.items():
        assert m1[z] == pytest.approx(v, rel=1e-6), (z, v, m1[z])


# ================================================================================================================ I7
@pytest.mark.slow
@pytest.mark.parametrize("case", XFAM)
def test_x12_i7_period_duplicated_with_half_weights(case, solve_x):
    """I7 (`storage.inter_period = off` in both runs): the heaviest clustered period duplicated, each copy w_p/2: builds and Z
    equal. The transform is applied to the in-memory Case after clustering (duplicating a source block would change the
    clustering input, not the LP)."""
    off = {"storage.inter_period": "off"}
    sv0, d0 = solve_x(case, "i7_off", switches=off)
    c0 = sv0.case
    j = int(np.argmax(c0.w))
    w = np.append(c0.w, c0.w[j] / 2.0)
    w[j] /= 2.0
    cat = lambda a, axis: np.concatenate([a, np.take(a, [j], axis=axis)], axis=axis)         # noqa: E731
    gen = dataclasses.replace(c0.gen, mc=cat(c0.gen.mc, 1), avail=cat(c0.gen.avail, 1))
    c1 = dataclasses.replace(c0, periods=tuple(c0.periods) + (f"{c0.periods[j]}_dup",), w=w, demand=cat(c0.demand, 1), gen=gen)
    assert w.sum() == pytest.approx(c0.w.sum(), rel=1e-12)
    sv1 = g.solve_case_object(c1)
    assert sv1.z_total == pytest.approx(sv0.z_total, rel=ZT)
    assert_groups_match(Oracle(d0), groups_of(sv0), groups_of(sv1))


# ================================================================================================================ P1
def fixed_cost_edit(ids, k):
    """Scale every fixed-cost input (capex and FOM, MW and MWh) of the listed resources: the annualised cost vector of the group
    scales by exactly k, so (c' - c) = (k - 1) c on the group's columns, the form the theorem is stated for."""
    def f(df):
        m = df["resource_id"].isin(ids)
        for c in FIXED_COLS:
            if c in df.columns:
                df[c] = df[c].astype(float)
                df.loc[m, c] = df.loc[m, c] * k
        return df
    return f


@pytest.mark.slow
@pytest.mark.parametrize("case", XFAM)
def test_x12_p1_capex_pm10_per_built_tech(case, base, solve_x):
    """P1: own capital cost +-10% (capex and FOM, all zones) for each built tech group k: cost-weighted build
    x_k(1.1C) <= x_k(C) <= x_k(0.9C) (weights = base annualised costs, MW and MWh columns) and d.x' <= Z' - Z <= d.x with
    d = c' - c. Holds for every pair of optima, so no range handling."""
    sv0, d0 = base(case)
    c0 = g.c_data(d0)
    techs = built_techs(sv0)
    assert techs
    for k, ids in techs.items():
        up, d_up = solve_x(case, f"p1u_{k}", edits={"resources": fixed_cost_edit(ids, 1.1)})
        dn, d_dn = solve_x(case, f"p1d_{k}", edits={"resources": fixed_cost_edit(ids, 0.9)})
        q_up, q_0, q_dn = (weighted_build(sv, ids, c0) for sv in (up, sv0, dn))
        tol = 1e-6 * max(1.0, q_0)
        assert q_up <= q_0 + tol and q_0 <= q_dn + tol, (k, q_up, q_0, q_dn)
        tz = ZT * sv0.z_total
        for sv1, d1 in ((up, d_up), (dn, d_dn)):
            dz = sv1.z_total - sv0.z_total
            lo, hi = delta_dot(sv1, c0, g.c_data(d1)), delta_dot(sv0, c0, g.c_data(d1))
            assert lo - tz <= dz <= hi + tz, (k, lo, dz, hi)


# ================================================================================================================ P3
@pytest.mark.slow
@pytest.mark.parametrize("case", XFAM)
def test_x12_p3_voll_pm10(case, base, solve_x):
    """P3: VOLL +-10%: USE (weighted MWh) non-increasing in VOLL; Z' - Z within [dV USE', dV USE]."""
    sv0, _ = base(case)
    voll = float(sv0.case.voll)
    use = lambda sv: float((sv.case.w[None, :, None] * sv.var("use")).sum())       # noqa: E731
    up, _ = solve_x(case, "p3u", top={"voll_usd_mwh": voll * 1.1})
    dn, _ = solve_x(case, "p3d", top={"voll_usd_mwh": voll * 0.9})
    u0 = use(sv0)
    assert use(up) <= u0 + 1e-6 * max(1.0, u0) and u0 <= use(dn) + 1e-6 * max(1.0, use(dn)), (use(up), u0, use(dn))
    tz = ZT * sv0.z_total
    for sv1, k in ((up, 0.1), (dn, -0.1)):
        dz = sv1.z_total - sv0.z_total
        assert k * voll * use(sv1) - tz <= dz <= k * voll * u0 + tz, (k, k * voll * use(sv1), dz, k * voll * u0)


# ================================================================================================================ P5
@pytest.mark.slow
@pytest.mark.parametrize("case", XFAM)
def test_x12_p5_load_up_10pct_direction(case, base, solve_x, record_property):
    """P5 (direction check, NOT a theorem; REPORTED, never judged): total new MW (generators + storage power) at load x 1.1 is
    recorded in the junit properties and printed; a decrease emits a warning. The only assertions are that the solve is optimal
    and the numbers are finite."""
    sv0, _ = base(case)
    sv1, _ = solve_x(case, "p5", edits={"load": lambda df: scale_cols(df, ["demand_mw"], 1.1)})
    new_mw = lambda sv: float(sv.var("x").sum() + sv.var("xP").sum())               # noqa: E731
    a, b = new_mw(sv0), new_mw(sv1)
    record_property("p5_new_mw_base", a)
    record_property("p5_new_mw_load_x1.1", b)
    verdict = "holds" if b >= a - 1e-6 else "VIOLATED (reported, not judged)"
    print(f"\nP5 {case}: new MW {a:.3f} -> {b:.3f} at load x 1.1: direction {verdict}")
    if b < a - 1e-6:
        warnings.warn(f"P5 direction violated on {case}: new MW {a:.3f} -> {b:.3f} at load x 1.1 (reported, not judged)")
    assert np.isfinite(a) and np.isfinite(b) and sv1.sol.optimal
