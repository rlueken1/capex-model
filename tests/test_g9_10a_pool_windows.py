"""Verifier tests, G9-10a: `pool.identity` in foresight windows (formulation 7.3.16 A.3, A.7; 7.0.11 items 1, 2, 9).

Written from the spec only; the audit code of the check and the fix diff were not read. A.7 (ii): every summed value of A.3 and
every carried LP input of a pool equals the value built from the tables for each member. For a window LP the years are the
window's own years, so a correct pooled window passes and a wrong value in a later window still fails.

Toy (three years, PRM on, every by-year input of the pools differs between the years): identical existing thermal a1, a2;
identical storage s1, s2; identical candidates k1, k2 with costs and limits by vintage; b is alone. The PRM forces builds in
every one-year window, so later windows also hold fixed vintages of the candidate pool.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import g9_8b_toys as toys

YEARS = [2025, 2026, 2027]
POOLS = {"a1__x2": ["a1", "a2"], "k1__x2": ["k1", "k2"], "s1__x2": ["s1", "s2"]}
ELCC = {"base": [0.90, 0.80, 0.70], "peak": [0.95, 0.85, 0.75], "new": [0.92, 0.88, 0.84], "sto": [0.60, 0.50, 0.40]}
K0 = {"a": [100, 90, 80], "b": [200, 200, 200], "s": [20, 20, 18], "k": [0, 0, 0]}
E0 = {"s": [80, 80, 72]}
PEAK = [420, 450, 480]
CFIX = [60_000.0, 58_000.0, 56_000.0]
XMAX = [400, 350, 300]
MODES = {"perfect": {}, "myopic": {"my.foresight": "myopic"},
         "rolling2": {"my.foresight": "rolling", "my.foresight_window": 2}}
WINDOW_YEARS = {"myopic": [[2025], [2026], [2027]], "rolling2": [[2025, 2026], [2026, 2027]]}


def write_toy(cd: Path, mode: str) -> Path:
    k = {n: dict(toys.cand(n, 50, CFIX[0], XMAX[0], "k"), life_yr=20, tech_life_yr=20) for n in ("k1", "k2")}
    res = [toys.th("a1", 20, tech="a"), toys.th("a2", 20, tech="a"), toys.th("b", 60, 200), k["k1"], k["k2"],
           toys.sto("s1", 20, 80, "s"), toys.sto("s2", 20, 80, "s")]
    for r in res:
        r["elcc_class"] = {"a": "base", "b": "peak", "k": "new", "s": "sto"}[r["tech"]]
    s = dict(desc="G9-10a: pools, PRM and foresight windows", periods=toys.blocks([200, 300, 380], 24), resources=res,
             years=YEARS, rho=0.05, load_factor=[1.0, 1.05, 1.1], k0_by_year={},
             by_vintage=[dict(resource_id=n, build_year=y, fom_usd_mw_yr=0, cfix_override_usd_mw_yr=c, xmax_mw=x, dollar_year=2024)
                         for n in k for y, c, x in zip(YEARS, CFIX, XMAX)],
             switches={"ra.prm": "on", **MODES[mode]})
    files = toys.tables(s)
    files["existing_by_year"] = toys._csv(
        [dict(resource_id=r["resource_id"], year=y, k0_mw=K0[r["tech"]][i], e0_mwh=E0.get(r["tech"], [None] * 3)[i])
         for r in res for i, y in enumerate(YEARS)], ["resource_id", "year", "k0_mw", "e0_mwh"])
    files["elcc"] = toys._csv([{"class": c, "year": y, "elcc_frac": e} for c, v in ELCC.items() for y, e in zip(YEARS, v)],
                              ["class", "year", "elcc_frac"])
    files["ra_requirement"] = toys._csv([dict(year=y, peak_mw=p, irm_frac=0.15, pool_ucap_frac=1, area="system")
                                         for y, p in zip(YEARS, PEAK)], ["year", "peak_mw", "irm_frac", "pool_ucap_frac", "area"])
    cd.mkdir(parents=True)
    for t, text in files.items():
        (cd / f"{t}.csv").write_text(text)
    (cd / "case.yaml").write_text(toys.manifest("toy", s, files, common=str(toys.REPO / "data" / "common")))
    return cd


class Run:
    """A run and the solved LPs it returned: every window's under a foresight mode, else the one LP."""

    def __init__(self, root: Path, mode: str):
        from capex.data import load_case
        from capex.run import run_case
        self.out, self.mode = root / "out", mode
        cd = write_toy(root / "case", mode)
        self.last, self.report, _ = run_case(cd, self.out)
        self.case = load_case(cd)

    def windows(self) -> list[Path]:
        return sorted((self.out / "windows").glob("w[0-9]*"))

    def solved(self) -> list:
        if self.mode == "perfect":
            return [self.last]
        from capex.multiyear.foresight import run_chain
        return [w.solved for w in run_chain(self.case).windows]


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    cache = {}

    def get(mode):
        if mode not in cache:
            cache[mode] = Run(tmp_path_factory.mktemp(mode), mode)
        return cache[mode]
    return get


@pytest.fixture(scope="module")
def solved(run):
    cache = {}

    def get(mode):
        if mode not in cache:
            cache[mode] = run(mode).solved()
        return cache[mode]
    return get


def identity_row(d: Path) -> pd.Series:
    h = pd.read_csv(d / "health.csv")
    s = h[h.check_id == "pool.identity"]
    assert len(s) == 1, f"{d}: {len(s)} pool.identity rows"
    return s.iloc[0]


def failing(d: Path) -> list[str]:
    h = pd.read_csv(d / "health.csv")
    return sorted(h.loc[h.status == "fail", "check_id"])


def assert_passes(d: Path):
    row = identity_row(d)
    assert (row.status, float(row.value)) == ("pass", 0.0), f"{d}: {row.to_dict()}"
    members = pd.read_csv(d / "pool_members.csv")
    assert members.groupby("pool_id").resource_id.apply(list).to_dict() == POOLS                        # not vacuous


def identity(sv):
    """The `pool.identity` result of the product's check on a solved LP, as (status, value)."""
    from capex.audit.pools import pool_checks
    got = [c for c in pool_checks(sv) if c["check_id"] == "pool.identity"]
    assert len(got) == 1
    return got[0]["status"], got[0]["value"]


def with_year(sv, k: int, edit):
    """`sv` with year case k of its own years replaced by edit(year case); the LP and solution are untouched."""
    cases = list(sv.case.my.cases)
    cases[k] = edit(cases[k])
    return replace(sv, case=replace(sv.case, my=replace(sv.case.my, cases=tuple(cases)), prm=cases[0].prm))


def set_eps(rid: str, value: float):
    """Edit of a year case: the carried ELCC of one LP resource."""
    def edit(case):
        field, ids = ("eps_gen", case.gen.ids) if rid in case.gen.ids else ("eps_st", case.storage.ids)
        eps = getattr(case.prm, field).copy()
        assert eps[ids.index(rid)] != value                                                              # the edit is real
        eps[ids.index(rid)] = value
        return replace(case, prm=replace(case.prm, **{field: eps}))
    return edit


# ---------------------------------------------------------------- a correct pooled run passes
@pytest.mark.parametrize("mode", ["myopic", "rolling2"])
def test_identity_passes_in_the_chain_and_in_every_window(mode, run):
    r = run(mode)
    dirs = r.windows()
    assert len(dirs) == len(WINDOW_YEARS[mode]) >= 2
    for d in (r.out, *dirs, r.out / "windows" / "pf"):
        assert_passes(d)
        assert failing(d) == []
    chain = pd.read_csv(r.out / "foresight_chain.csv")
    assert chain[["first_year", "last_year"]].values.tolist() == [[w[0], w[-1]] for w in WINDOW_YEARS[mode]]
    assert (chain.n_fixed_cols.iloc[1:] > 0).all()                          # later windows hold fixed vintages of the pool


def test_identity_passes_under_perfect_foresight(run):
    r = run("perfect")
    assert_passes(r.out)
    assert failing(r.out) == [] and r.windows() == []


# ---------------------------------------------------------------- a wrong value still fails
@pytest.mark.parametrize("mode", ["myopic", "rolling2", "perfect"])
def test_wrong_elcc_of_a_later_year_fails(mode, solved):
    """Every pool, every LP, every year of it after 2025: the ELCC of the first case year (the value a check that ignores the
    window's years would expect) and a last-bit error are both violations."""
    n = 0
    for sv in solved(mode):
        assert identity(sv) == ("pass", 0)
        for k, y in enumerate(sv.case.my.cfg.years):
            i = YEARS.index(y)
            if i == 0:
                continue
            for rid, cls in (("a1__x2", "base"), ("k1__x2", "new"), ("s1__x2", "sto")):
                for wrong in (ELCC[cls][0], np.nextafter(ELCC[cls][i], 1.0)):
                    status, value = identity(with_year(sv, k, set_eps(rid, wrong)))
                    assert status == "fail" and value >= 1, (sv.case.my.cfg.years, y, rid, wrong)
                    n += 1
    assert n == {"myopic": 2, "rolling2": 3, "perfect": 2}[mode] * 3 * 2


def test_wrong_capacity_or_cost_in_a_later_window_fails(solved):
    """The other legs of A.7 (ii) in a window: the summed K^0 (one member's, or the first year's) and the carried MC."""
    for sv, i in zip(solved("myopic")[1:], (1, 2)):
        g = sv.case.my.cases[0].gen.ids.index("a1__x2")
        for name, wrong in (("k0", K0["a"][i]), ("k0", 2 * K0["a"][0]), ("mc", 20.5)):
            def edit(case):
                v = getattr(case.gen, name).copy()
                assert np.all(v[g] != wrong)
                v[g] = wrong
                return replace(case, gen=replace(case.gen, **{name: v}))
            assert identity(with_year(sv, 0, edit))[0] == "fail", (i, name, wrong)


def test_wrong_pooled_elcc_fails_the_myopic_run(tmp_path, monkeypatch):
    """End to end: the transform gives a pool the 2025 ELCC in 2027. Window 3 and the chain fail; windows 1 and 2 pass."""
    import capex.pool as pool_mod
    orig, hits = pool_mod.transform, []

    def patched(*a, **kw):
        case = orig(*a, **kw)
        cases = list(case.my.cases)
        cases[2] = set_eps("a1__x2", ELCC["base"][0])(cases[2])
        hits.append(1)
        return replace(case, my=replace(case.my, cases=tuple(cases)))
    monkeypatch.setattr(pool_mod, "transform", patched)
    r = Run(tmp_path, "myopic")
    assert hits
    assert [identity_row(d).status for d in r.windows()] == ["pass", "pass", "fail"]
    assert identity_row(r.out).status == "fail" and "pool.identity" in failing(r.out)
