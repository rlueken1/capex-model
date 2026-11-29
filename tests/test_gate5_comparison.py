"""Gate 5 RTS-GMLC full year vs clustered: Q1-Q15 harness (G5-4; docs/gates/gate-5.md sections 2 and 4, formulation F-0.5
7.1.8 and 7.1.10, benchmarks.md sections 2-3). Written from the spec only; the PDC/W1/calendar code is the independent
tests/g5pdc.py (unit-tested against hand values in tests/test_g5pdc.py). Nothing imports capex.

Layout
  Part 1 (runs now): the metric functions themselves, exercised on small synthetic run directories written by this file in
          the canonical output schema (tables as capex.run.write_outputs writes them plus the F-0.5 outputs periods.csv,
          block_map.csv, ts_fit.csv). Hand-derived expectations; the pass/fail boundary of every Q at its spec number.
  Part 2 (strict xfail until the code and the full-year artifacts exist): one test per Q on the real runs, comparing C(n*) with R0
          (fixed fleet), X(n*) with X0 (expansion) and X(n*) with FY(n*) (Q15). The runs are read from a directory of
          run-output folders, `CAPEX_GATE5_RUNS`, laid out as   R0/  C<n>/  X0/  X<n>/  FY<n>/   (each = the `outputs/<run_id>/`
          tables of that run), with `CAPEX_GATE5_NSTAR` = n*. R0, X0 and FY are produced by the dispatch-only
          `gate5-fullyear.yml` (gate-5.md section 2, DECISIONS 61(6)); until they exist every Part 2 test fails with RunsMissing
          and is a strict xfail. When the runs exist the verifier (G5-8) removes the marker and the number is judged as measured.
Tolerances (all [P], gate-5.md section 4) are NEVER loosened here: Q1 2%, Q2 2%, Q3 max(10%, 2% of total), Q4 3%, Q5 1%, Q6 2 pp,
Q7 0.05 (trimmed W1 / mean), Q8 5%, Q9 bias 15% and r >= 0.80, Q10 5 pp, Q11/Q12 10% (judged where the reference value is
>= 0.1% of Z^var), Q13 0 if the reference is 0, Q14 0.10, Q15 0.05.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date, timedelta
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import g5pdc as g

REPO = Path(__file__).resolve().parents[1]
RUNS_DIR = os.environ.get("CAPEX_GATE5_RUNS")
SWEEP = (4, 8, 12, 16, 24, 32, 48, 61)
LIM = dict(q1=0.02, q2=0.02, q3_rel=0.10, q3_abs=0.02, q4=0.03, q5=0.01, q6_pp=2.0, q7=0.05, q8=0.05, q9_bias=0.15,
           q9_r=0.80, q10_pp=5.0, q11=0.10, q12=0.10, floor=0.001, q14=0.10, q15=0.05)


def xf5(what: str):
    """strict xfail for a test that needs Gate 5 code or full-year artifacts (marker checker: reason cites `Gate 5`).
    G5-8: the Part 2 tests are strict xfail only while `CAPEX_GATE5_RUNS` is unset (the run folders of gate5-fullyear.yml are not in
    the repo); with the folders present the marker is off and the number is judged as measured (the module docstring's rule)."""
    return pytest.mark.xfail(condition=not RUNS_DIR, strict=True, reason=f"Gate 5: needs {what}")


NEEDS_TS = "G5-5 capex.ts (clustered mode, periods/block_map/ts_fit outputs) and G5-7/G5-8 full-year run artifacts R0/C(n*)"
NEEDS_X = "G5-5 capex.ts, G5-6 storage.inter_period and G5-7/G5-8 run artifacts X0/X(n*) of rts_gmlc_x"
NEEDS_SB = "G5-5 capex.ts, G5-6 capex.scoreboard inputs (weights, block_map, price_setter intervals) and G5-7/G5-8 run artifacts"
NEEDS_ST = "G5-6 storage.inter_period (linked R0/X0 storage dispatch) and G5-7/G5-8 run artifacts"


class RunsMissing(AssertionError):
    """The run-output folder of a Gate 5 reference or candidate run does not exist (it is produced by G5-5..G5-8)."""


# ================================================================================================== run reader
@dataclass
class Run:
    """One run-output folder (the `outputs/<run_id>/` CSV tables) + the case resource table (resource_id, zone, type, tech)."""
    d: Path
    res: pd.DataFrame
    voll: float = 10_000.0

    def t(self, name: str) -> pd.DataFrame:
        p = self.d / f"{name}.csv"
        if not p.exists():
            raise RunsMissing(f"{p} is missing")
        return pd.read_csv(p)

    @cached_property
    def periods(self) -> pd.DataFrame:
        return self.t("periods")

    @cached_property
    def pids(self) -> list[str]:
        return self.periods["period_id"].tolist()

    @cached_property
    def w(self) -> pd.Series:
        return self.periods.set_index("period_id")["weight_blocks"].astype(float)

    @cached_property
    def zh(self) -> pd.DataFrame:
        return self.t("zone_hourly")

    @cached_property
    def zones(self) -> list[str]:
        return list(dict.fromkeys(self.zh["zone"]))

    def _mat(self, df: pd.DataFrame, col: str, pcol: str = "period") -> np.ndarray:
        m = df.pivot(index=pcol, columns="t", values=col).reindex(self.pids)
        return m.to_numpy(float)

    def price(self, zone: str) -> np.ndarray:
        return self._mat(self.zh[self.zh["zone"] == zone], "lmp_usd_mwh")

    def demand(self, zone: str) -> np.ndarray:
        return self._mat(self.zh[self.zh["zone"] == zone], "demand_mw")

    def interval(self, zone: str) -> tuple[np.ndarray, np.ndarray]:
        """(lo, hi) price matrices of a zone: the solved price where no interval is reported, [price_lo, price_hi] (hi capped
        at VOLL, lo at -VOLL) at degenerate hours (formulation 7.1.10 C2)."""
        p = self.price(zone)
        lo, hi = p.copy(), p.copy()
        ps_path = self.d / "price_setter.csv"
        if ps_path.exists():
            ps = pd.read_csv(ps_path)
            ps = ps[(ps["zone"] == zone) & ps["price_lo"].notna() & ps["price_hi"].notna()]
            ps = ps[ps["price_lo"] != ps["price_hi"]]
            pi = {q: i for i, q in enumerate(self.pids)}
            for _, r in ps.iterrows():
                lo[pi[r["period_id"]], int(r["t"]) - 1] = max(float(r["price_lo"]), -self.voll)
                hi[pi[r["period_id"]], int(r["t"]) - 1] = min(float(r["price_hi"]), self.voll)
        return lo, hi

    def sample(self, zone: str | None = None) -> g.Sample:
        """Weighted rep-period sample of a zone, or 'system' (zone=None): load-weighted over zones (C1)."""
        w = self.w.reindex(self.pids).to_numpy()
        zs = [zone] if zone else self.zones
        d = np.array([self.demand(z) for z in zs])
        lo = np.array([self.interval(z)[0] for z in zs])
        hi = np.array([self.interval(z)[1] for z in zs])
        px = np.array([self.price(z) for z in zs])
        return g.make_sample(g.system_price(d, px), w, g.system_price(d, lo), g.system_price(d, hi))

    @cached_property
    def blocks(self) -> g.Blocks:
        bm = self.t("block_map").sort_values("block_j")
        pidx = {p: i for i, p in enumerate(self.pids)}
        start = {r["period_id"]: date.fromisoformat(str(r["source_start_date"])[:10]) for _, r in self.periods.iterrows()}
        return g.Blocks(start=tuple(date.fromisoformat(str(s)[:10]) for s in bm["block_start_date"]),
                        rep=bm["period_id"].map(pidx).to_numpy(), hours=bm["hours"].to_numpy(int),
                        rep_start=tuple(start[p] for p in self.pids))

    # ---- scalar totals
    def z(self, component: str) -> float:
        o = self.t("objective")
        return float(o.loc[o["component"] == component, "value_usd_yr"].sum())

    def tech_of(self, rid) -> pd.Series:
        return self.res.set_index("resource_id")["tech"].reindex(rid)

    def energy_by_tech(self) -> pd.Series:
        d = self.t("dispatch")
        d = d[d["g_mw"].notna()]
        e = d["g_mw"] * d["period"].map(self.w)
        return e.groupby(self.tech_of(d["resource"]).to_numpy()).sum()

    def storage(self) -> pd.DataFrame:
        """Per storage resource: revenue sum_p w sum_t pi (dis - ch) [$/yr], discharge MWh/yr, energy capacity MWh."""
        st = self.res[self.res["type"] == "ST"]
        d = self.t("dispatch")
        d = d[d["resource"].isin(st["resource_id"])].copy()
        d["zone"] = d["resource"].map(st.set_index("resource_id")["zone"])
        d = d.merge(self.zh[["zone", "period", "t", "lmp_usd_mwh"]], on=["zone", "period", "t"], how="left")
        d["w"] = d["period"].map(self.w)
        d["rev"] = d["w"] * d["lmp_usd_mwh"] * (d["discharge_mw"].fillna(0) - d["charge_mw"].fillna(0))
        d["dis"] = d["w"] * d["discharge_mw"].fillna(0)
        out = d.groupby("resource").agg(revenue=("rev", "sum"), discharge_mwh=("dis", "sum"))
        cap = self.t("capacity").set_index("resource_id")
        out["e_mwh"] = (cap["existing_mwh"].fillna(0) + cap["new_mwh"].fillna(0)).reindex(out.index)
        out["cycles"] = out["discharge_mwh"] / out["e_mwh"].where(out["e_mwh"] > 0)
        return out.reindex(st["resource_id"]).fillna({"revenue": 0.0, "discharge_mwh": 0.0})

    def unserved_mwh(self) -> float:
        return float((self.zh["unserved_mw"] * self.zh["period"].map(self.w)).sum())

    def built_by_tech(self) -> pd.Series:
        c = self.t("capacity")
        return c.groupby(self.tech_of(c["resource_id"]).to_numpy())["new_mw"].sum()

    def fit(self, series: str, metric: str) -> float:
        f = self.t("ts_fit")
        norm = f["series"].astype(str).str.lower().str.replace(r"[\s:/-]+", "_", regex=True)
        r = f[(norm == series) & (f["metric"] == metric)]
        if r.empty:
            raise RunsMissing(f"ts_fit.csv has no row series={series} metric={metric}")
        return float(r["value"].iloc[0])

    def fit_max(self, metric: str) -> float:
        f = self.t("ts_fit")
        r = f[f["metric"] == metric]
        if r.empty:
            raise RunsMissing(f"ts_fit.csv has no {metric} row")
        return float(r["value"].abs().max())


SYSTEM_NET = "system_net_load"


# ================================================================================================== metric functions (Q1-Q15)
def q1(c: Run, ref: Run) -> dict:
    v = abs(c.z("Z_var") - ref.z("Z_var")) / ref.z("Z_var")
    return dict(value=v, limit=LIM["q1"], ok=v <= LIM["q1"])


def q2(x: Run, x0: Run) -> dict:
    v = abs(x.z("total") - x0.z("total")) / x0.z("total")
    return dict(value=v, limit=LIM["q2"], ok=v <= LIM["q2"])


def q3(x: Run, x0: Run) -> pd.DataFrame:
    b, b0 = x.built_by_tech(), x0.built_by_tech()
    techs = sorted(set(b.index) | set(b0.index))
    b, b0 = b.reindex(techs).fillna(0.0), b0.reindex(techs).fillna(0.0)
    lim = np.maximum(LIM["q3_rel"] * b0, LIM["q3_abs"] * b0.sum())
    return pd.DataFrame({"x": b, "x0": b0, "diff": (b - b0).abs(), "limit": lim, "ok": (b - b0).abs() <= lim})


def q4(c: Run) -> dict:
    v = abs(c.fit(SYSTEM_NET, "dc_w1_rel"))
    return dict(value=v, limit=LIM["q4"], ok=v <= LIM["q4"])


def q5(c: Run) -> dict:
    v = abs(c.fit(SYSTEM_NET, "peak_err"))
    return dict(value=v, limit=LIM["q5"], ok=v <= LIM["q5"])


def q6(c: Run, ref: Run) -> pd.DataFrame:
    a, b = c.energy_by_tech(), ref.energy_by_tech()
    techs = sorted(set(a.index) | set(b.index))
    sa, sb = a.reindex(techs).fillna(0.0), b.reindex(techs).fillna(0.0)
    d = (sa / sa.sum() - sb / sb.sum()).abs() * 100.0
    return pd.DataFrame({"share_c_pct": sa / sa.sum() * 100, "share_ref_pct": sb / sb.sum() * 100, "abs_pp": d,
                         "limit_pp": LIM["q6_pp"], "ok": d <= LIM["q6_pp"]})


def q7(c: Run, ref: Run) -> pd.DataFrame:
    """Trimmed W1^[0,0.95]/mean for the system and every zone (judged); full W1, quantile errors, shares: reported."""
    rows = {}
    for name, z in [("system", None)] + [(z, z) for z in ref.zones]:
        m = g.pdc_metrics(c.sample(z), ref.sample(z))
        rows[name] = dict(w1_rel_trim=m["w1_rel_trim"], w1_rel=m["w1_rel"], degenerate_midpoint=m["degenerate_midpoint"],
                          q_err_p95=m["q_err"][0.95], q_err_p99=m["q_err"][0.99], ok=m["w1_rel_trim"] <= LIM["q7"])
    return pd.DataFrame(rows).T


def monthly_table(run: Run) -> pd.DataFrame:
    rows = []
    for z in run.zones:
        mm, share = g.monthly_onoff(run.price(z), run.blocks)
        mm["zone"], mm["onpeak_mismatch_share"] = z, share
        rows.append(mm)
    return pd.concat(rows, ignore_index=True)


def q8(c: Run, ref: Run) -> dict:
    a = monthly_table(c).set_index(["zone", "month", "block"])
    b = monthly_table(ref).set_index(["zone", "month", "block"])
    idx = a.index.intersection(b.index)
    v = g.mae_rel(a.loc[idx, "mean"], b.loc[idx, "mean"])
    return dict(value=v, limit=LIM["q8"], ok=v <= LIM["q8"], n_cells=len(idx),
                onpeak_mismatch_share=float(a["onpeak_mismatch_share"].max()))


def q9(c: Run, ref: Run, zone: str | None = None) -> dict:
    def series(r: Run) -> pd.Series:
        zs = [zone] if zone else r.zones
        d = np.array([r.demand(z) for z in zs])
        p = np.array([r.price(z) for z in zs])
        return g.monthly_daily_spread(g.system_price(d, p), r.blocks)
    a, b = series(c), series(ref)
    idx = a.index.intersection(b.index)
    bias, r = g.rel_bias(a[idx], b[idx]), g.pearson(a[idx], b[idx])
    return dict(bias=bias, r=r, n_months=len(idx), ok=abs(bias) <= LIM["q9_bias"] and r >= LIM["q9_r"])


def fuel_group(row: pd.Series, res: pd.DataFrame) -> str:
    """benchmarks M5 groups: gas, coal, nuclear/hydro/other, wind/solar, storage/DR, other (oil and unclassified -> other)."""
    cls = str(row["class"])
    if cls.startswith("STORAGE"):
        return "storage"
    tech = str(row["tech"])
    r = res.set_index("resource_id")["tech"]
    tech = r.get(tech, tech)
    return {"gas_cc": "gas", "gas_ct": "gas", "coal": "coal", "nuclear": "nuclear_hydro", "hydro": "nuclear_hydro",
            "wind": "wind_solar", "solar_pv": "wind_solar", "solar_rtpv": "wind_solar", "csp": "wind_solar",
            "battery_4h": "storage", "ldes_100h": "storage", "storage": "storage"}.get(tech, "other")


def marginal_shares(run: Run) -> pd.Series:
    s = run.t("price_setter_summary")
    grp = s.apply(lambda r: fuel_group(r, run.res), axis=1)
    sh = s.groupby(grp)["weighted_hours"].sum()
    return sh / sh.sum()


def q10(c: Run, ref: Run) -> dict:
    a, b = marginal_shares(c), marginal_shares(ref)
    groups = sorted(set(a.index) | set(b.index))
    d = (a.reindex(groups).fillna(0) - b.reindex(groups).fillna(0)).abs() * 100.0
    return dict(value_pp=float(d.max()), by_group=d.to_dict(), limit_pp=LIM["q10_pp"], ok=bool(d.max() <= LIM["q10_pp"]))


def _storage_cmp(c: Run, ref: Run, col: str, limit: float) -> pd.DataFrame:
    a, b = c.storage(), ref.storage()
    judged = b["revenue"].abs() >= LIM["floor"] * ref.z("Z_var")      # rule: reference revenue >= 0.1% of Z^var
    rel = ((a[col] - b[col]).abs() / b[col].abs().where(b[col] != 0)).where(judged)
    return pd.DataFrame({"c": a[col], "ref": b[col], "rel": rel, "judged": judged,
                         "ok": ~judged | (rel <= limit)})


def q11(c: Run, ref: Run) -> pd.DataFrame:
    return _storage_cmp(c, ref, "revenue", LIM["q11"])


def q12(c: Run, ref: Run) -> pd.DataFrame:
    return _storage_cmp(c, ref, "cycles", LIM["q12"])


def q13(c: Run, ref: Run) -> dict:
    u, u0 = c.unserved_mwh(), ref.unserved_mwh()
    return dict(c=u, ref=u0, ok=(u == 0.0) if u0 == 0.0 else True)


def q14(c: Run) -> dict:
    v = c.fit_max("corr_max_abs")
    return dict(value=v, limit=LIM["q14"], ok=v <= LIM["q14"])


def q15(x: Run, fy: Run) -> dict:
    m = g.pdc_metrics(x.sample(None), fy.sample(None))
    return dict(value=m["w1_rel_trim"], limit=LIM["q15"], ok=m["w1_rel_trim"] <= LIM["q15"], w1_rel=m["w1_rel"])


# ================================================================================================== synthetic run folders (Part 1)
D0 = date(2019, 12, 23)                                             # a Monday; 16 blocks span Dec, Jan and Feb
J0 = 16


def _res() -> pd.DataFrame:
    rows = [("coal1", "r1", "TH", "coal"), ("gas1", "r1", "TH", "gas_cc"), ("gas2", "r2", "TH", "gas_ct"),
            ("wind1", "r2", "VRE", "wind"), ("bat1", "r2", "ST", "battery_4h")]
    return pd.DataFrame(rows, columns=["resource_id", "zone", "type", "tech"])


def write_run(d: Path, *, price, demand, w, rep, gen=None, soc_dis=None, soc_ch=None, e_mwh=100.0, zvar=1000.0, ztot=5000.0,
              unserved=0.0, build=None, fit=None, shares=None, starts=None, interval=None) -> Run:
    """Write a synthetic run folder. price/demand: (2 zones, P, 72); w: (P,); rep: (J,) period index of each block;
    gen: dict resource -> (P,72) MW; soc_dis/ch: (P,72) battery MW; build: dict resource -> new MW; fit: dict (series, metric) -> value;
    shares: price-setter summary rows [(zone, tech, cls, weighted_hours)]; starts: (P,) source start dates of the periods."""
    d.mkdir(parents=True, exist_ok=True)
    P, J = len(w), len(rep)
    pids = [f"p{i + 1}" for i in range(P)]
    block_start = [D0 + timedelta(days=3 * j) for j in range(J)]
    starts = starts or [block_start[int(np.flatnonzero(np.asarray(rep) == p)[0])] if (np.asarray(rep) == p).any() else D0 for p in range(P)]
    pd.DataFrame({"period_id": pids, "weight_blocks": w, "rep_kind": "medoid", "days_represented": 3 * np.asarray(w),
                  "source_start_date": [s.isoformat() for s in starts]}).to_csv(d / "periods.csv", index=False)
    pd.DataFrame({"block_j": range(1, J + 1), "block_start_date": [s.isoformat() for s in block_start],
                  "period_id": [pids[int(i)] for i in rep], "weight_fraction": 1.0, "hours": 72}).to_csv(d / "block_map.csv", index=False)
    zones = ["r1", "r2"]
    rows = [(z, pids[p], t + 1, demand[i][p][t], 0.0 if unserved == 0 else unserved, price[i][p][t], 0.0, w[p])
            for i, z in enumerate(zones) for p in range(P) for t in range(72)]
    pd.DataFrame(rows, columns=["zone", "period", "t", "demand_mw", "unserved_mw", "lmp_usd_mwh", "bal_residual_mw", "weight_hours"]
                 ).to_csv(d / "zone_hourly.csv", index=False)
    gen = gen or {"coal1": np.full((P, 72), 100.0), "gas1": np.full((P, 72), 50.0)}
    disp = []
    for rid, m in gen.items():
        disp += [(rid, pids[p], t + 1, m[p][t], 0.0, np.nan, np.nan, np.nan) for p in range(P) for t in range(72)]
    sd = np.zeros((P, 72)) if soc_dis is None else soc_dis
    sc = np.zeros((P, 72)) if soc_ch is None else soc_ch
    disp += [("bat1", pids[p], t + 1, np.nan, np.nan, sc[p][t], sd[p][t], 0.0) for p in range(P) for t in range(72)]
    pd.DataFrame(disp, columns=["resource", "period", "t", "g_mw", "curtail_mw", "charge_mw", "discharge_mw", "soc_mwh"]
                 ).to_csv(d / "dispatch.csv", index=False)
    pd.DataFrame([("Z_var", "all", "", zvar), ("total", "", "", ztot)], columns=["component", "id", "fuel", "value_usd_yr"]
                 ).to_csv(d / "objective.csv", index=False)
    build = build or {}
    cap = [(r, 100.0, build.get(r, 0.0), np.nan, np.nan) for r in ("coal1", "gas1", "gas2", "wind1")] + \
          [("bat1", 10.0, build.get("bat1", 0.0), e_mwh, 0.0)]
    pd.DataFrame(cap, columns=["resource_id", "existing_mw", "new_mw", "existing_mwh", "new_mwh"]).to_csv(d / "capacity.csv", index=False)
    shares = shares or [("r1", "coal1", "MARGINAL_UNIT", 4000.0), ("r1", "gas1", "MARGINAL_UNIT", 4000.0),
                        ("r2", "gas2", "MARGINAL_UNIT", 4000.0), ("r2", "wind1", "MARGINAL_UNIT", 1000.0)]
    pd.DataFrame(shares, columns=["zone", "tech", "class", "weighted_hours"]).assign(fuel="x").to_csv(
        d / "price_setter_summary.csv", index=False)
    fit = fit or {(SYSTEM_NET, "dc_w1_rel"): 0.01, (SYSTEM_NET, "peak_err"): 0.0, ("corr", "corr_max_abs"): 0.02}
    pd.DataFrame([(s, m, v) for (s, m), v in fit.items()], columns=["series", "metric", "value"]).to_csv(d / "ts_fit.csv", index=False)
    if interval is not None:                                                    # (zone, period index, t) -> (lo, hi)
        rows = [(z, pids[p], t, "DEGENERATE", lo, hi) for (z, p, t), (lo, hi) in interval.items()]
        pd.DataFrame(rows, columns=["zone", "period_id", "t", "primary_class", "price_lo", "price_hi"]).to_csv(d / "price_setter.csv", index=False)
    return Run(d, _res())


def base_prices(P: int, shift: float = 0.0):
    """Zone r1: 20 + 2 k (k = period index) + (10 + 2 k) on hours 7..22 of each day (daily spread 10 + 2 k); zone r2 = r1 + 3."""
    t = np.arange(72)
    k = np.arange(P)[:, None]
    z1 = 20.0 + (10.0 + 2.0 * k) * (((t % 24) >= 7) & ((t % 24) <= 22)) + 2.0 * k + shift
    z2 = z1 + 3.0
    return [z1, z2]


def identity_run(d: Path, **kw) -> Run:
    J = J0
    P = J
    pr = base_prices(P)
    dem = [np.full((P, 72), 100.0), np.full((P, 72), 300.0)]
    return write_run(d, price=pr, demand=dem, w=np.ones(P), rep=np.arange(J), **kw)


def clustered_run(d: Path, **kw) -> Run:
    """16 blocks, 4 periods: blocks 4q..4q+3 -> period q (weights 4 each); the period's prices are those of the identity run's
    block 4q (the first block of its group)."""
    pr = [x[[0, 4, 8, 12]] for x in base_prices(J0)]
    dem = [np.full((4, 72), 100.0), np.full((4, 72), 300.0)]
    return write_run(d, price=pr, demand=dem, w=np.full(4, 4.0), rep=np.arange(J0) // 4, **kw)


@pytest.fixture
def pair(tmp_path):
    return clustered_run(tmp_path / "C8"), identity_run(tmp_path / "R0")


# ------------------------------------------------------------------------------------------------ harness self-tests
def test_runs_missing_is_raised_for_absent_artifacts(tmp_path):
    with pytest.raises(RunsMissing):
        Run(tmp_path / "nope", _res()).t("objective")


def test_synthetic_clustered_run_reproduces_the_hand_numbers(pair):
    c, r = pair
    assert c.w.tolist() == [4.0] * 4 and r.w.tolist() == [1.0] * J0
    assert c.blocks.rep.tolist() == [0] * 4 + [1] * 4 + [2] * 4 + [3] * 4 and r.blocks.rep.tolist() == list(range(J0))
    assert c.z("Z_var") == r.z("Z_var") == 1000.0
    s_c, s_r = c.sample(None), r.sample(None)
    assert s_c.w.sum() == s_r.w.sum() == J0 * 72 and g.mean(s_c.mid) != g.mean(s_r.mid)


def test_every_q_passes_for_a_run_against_itself(tmp_path):
    a = identity_run(tmp_path / "a")
    b = identity_run(tmp_path / "b")
    assert q1(a, b)["ok"] and q2(a, b)["ok"] and q3(a, b)["ok"].all() and q4(a)["ok"] and q5(a)["ok"]
    assert q6(a, b)["ok"].all() and q7(a, b)["ok"].all() and q8(a, b)["ok"]
    assert q9(a, b)["ok"] and q10(a, b)["ok"] and q11(a, b)["ok"].all() and q12(a, b)["ok"].all()
    assert q13(a, b)["ok"] and q14(a)["ok"] and q15(a, b)["ok"]
    assert q7(a, b)["w1_rel_trim"].astype(float).max() == 0.0 and q8(a, b)["value"] == 0.0
    assert q9(a, b)["bias"] == 0.0 and q9(a, b)["r"] == pytest.approx(1.0)


def test_q1_q2_boundary_is_the_spec_number(tmp_path):
    ref = identity_run(tmp_path / "ref", zvar=1000.0, ztot=5000.0)
    ok = identity_run(tmp_path / "ok", zvar=1019.0, ztot=5095.0)
    bad = identity_run(tmp_path / "bad", zvar=1021.0, ztot=5105.0)
    assert q1(ok, ref)["ok"] and q2(ok, ref)["ok"]
    assert q1(ok, ref)["value"] == pytest.approx(0.019) and q2(ok, ref)["value"] == pytest.approx(0.019)
    assert not q1(bad, ref)["ok"] and not q2(bad, ref)["ok"]
    assert q1(identity_run(tmp_path / "lo", zvar=979.5), ref)["ok"] is False             # absolute value: under-cost also fails


def test_q3_capacity_rule_is_max_of_10pct_and_2pct_of_total(tmp_path):
    ref = identity_run(tmp_path / "ref", build={"gas1": 1000.0, "wind1": 100.0, "coal1": 0.0})      # total 1100: 2% = 22
    # gas1: limit max(100, 22) = 100 ; wind1: max(10, 22) = 22 ; coal1: max(0, 22) = 22
    ok = identity_run(tmp_path / "ok", build={"gas1": 1100.0, "wind1": 122.0, "coal1": 22.0})
    bad_w = identity_run(tmp_path / "bw", build={"gas1": 1000.0, "wind1": 122.5, "coal1": 0.0})
    bad_g = identity_run(tmp_path / "bg", build={"gas1": 1100.5, "wind1": 100.0, "coal1": 0.0})
    assert q3(ok, ref)["ok"].all()
    t = q3(bad_w, ref)
    assert not t.loc["wind", "ok"] and t.drop("wind")["ok"].all()
    assert not q3(bad_g, ref).loc["gas_cc", "ok"]


def test_q4_q5_q14_read_ts_fit_and_judge_absolute_values(tmp_path):
    f = lambda a, b, c: {(SYSTEM_NET, "dc_w1_rel"): a, (SYSTEM_NET, "peak_err"): b, ("corr", "corr_max_abs"): c}      # noqa: E731
    ok = identity_run(tmp_path / "ok", fit=f(0.03, -0.01, 0.10))
    bad = identity_run(tmp_path / "bad", fit=f(0.0301, -0.0101, 0.1001))
    assert q4(ok)["ok"] and q5(ok)["ok"] and q14(ok)["ok"]
    assert not q4(bad)["ok"] and not q5(bad)["ok"] and not q14(bad)["ok"]
    assert q5(ok)["value"] == pytest.approx(0.01)                                           # sign ignored


def test_q6_generation_share_in_pp(tmp_path):
    ref = identity_run(tmp_path / "ref")                                                    # coal 2/3, gas 1/3
    mk = lambda coal, gas: identity_run(tmp_path / f"r{coal}", gen={"coal1": np.full((J0, 72), coal), "gas1": np.full((J0, 72), gas)})   # noqa: E731
    ok = mk(100.0 + 2.97, 50.0 - 2.97)           # coal share 102.97/150 = 68.647% vs 66.667%: 1.98 pp
    bad = mk(100.0 + 3.03, 50.0 - 3.03)          # 2.02 pp
    assert q6(ok, ref)["abs_pp"].max() == pytest.approx(1.98, abs=1e-9) and q6(ok, ref)["ok"].all()
    assert not q6(bad, ref)["ok"].any()


def _flat_run(d: Path, levels, w, rep, shift=0.0, **kw) -> Run:
    """Both zones at the same constant price per period (`levels`), equal demand: zone = system price."""
    pr = [np.repeat(np.asarray(levels, float)[:, None] + shift, 72, axis=1)] * 2
    dem = [np.full((len(levels), 72), 100.0)] * 2
    return write_run(d, price=pr, demand=dem, w=np.asarray(w, float), rep=np.asarray(rep), **kw)


def test_q7_trimmed_w1_hand_value_and_judgement(tmp_path):
    """Reference: four blocks at constant 10, 20, 30, 40 (Q = 10, 20, 30, 40 on quarters; mean 25). Model: two periods 10 and 40,
    weights 2 and 2. |Q_model - Q_ref| = 0, 10, 10, 0 on the four quarters -> W1 = 5 and, because the last quarter has diff 0,
    the trimmed W1 over [0, 0.95] = 5 too; relative 5/25 = 0.2 > 0.05 (fail), in system and in each zone."""
    ref = _flat_run(tmp_path / "ref", [10, 20, 30, 40], [1, 1, 1, 1], [0, 1, 2, 3])
    bad = _flat_run(tmp_path / "bad", [10, 40], [2, 2], [0, 0, 1, 1])
    t = q7(bad, ref)
    assert set(t.index) == {"system", "r1", "r2"}
    assert t["w1_rel_trim"].astype(float).tolist() == pytest.approx([0.2] * 3, abs=1e-12)
    assert t["w1_rel"].astype(float).tolist() == pytest.approx([0.2] * 3, abs=1e-12)
    assert not t["ok"].any()
    # a +s shift of every hour has W1 = s, trimmed 0.95 s: s = 1.3 -> 0.95*1.3/25 = 0.0494 (passes), s = 1.4 -> 0.0532 (fails)
    ok = _flat_run(tmp_path / "ok", [10, 20, 30, 40], [1, 1, 1, 1], [0, 1, 2, 3], shift=1.3)
    no = _flat_run(tmp_path / "no", [10, 20, 30, 40], [1, 1, 1, 1], [0, 1, 2, 3], shift=1.4)
    assert q7(ok, ref)["w1_rel_trim"].astype(float).tolist() == pytest.approx([0.95 * 1.3 / 25] * 3, abs=1e-12) and q7(ok, ref)["ok"].all()
    assert q7(ok, ref)["w1_rel"].astype(float).tolist() == pytest.approx([1.3 / 25] * 3, abs=1e-12)
    assert q7(no, ref)["w1_rel_trim"].astype(float).tolist() == pytest.approx([0.95 * 1.4 / 25] * 3, abs=1e-12) and not q7(no, ref)["ok"].any()
    assert q7(ref, ref)["w1_rel_trim"].astype(float).max() == 0.0


def test_q7_judges_a_single_bad_zone_even_when_the_system_passes(tmp_path):
    """Equal demand; r1 is shifted by +2.5 and r2 by -2.5, so the system price is unchanged (W1 = 0) but each zone has W1 = 2.5,
    i.e. 0.1 > 0.05: the per-zone judgement must catch it."""
    ref = _flat_run(tmp_path / "ref", [10, 20, 30, 40], [1] * 4, range(4))
    lv = np.asarray([10.0, 20.0, 30.0, 40.0])[:, None] * np.ones((1, 72))
    c = write_run(tmp_path / "c", price=[lv + 2.5, lv - 2.5], demand=[np.full((4, 72), 100.0)] * 2, w=np.ones(4), rep=np.arange(4))
    t = q7(c, ref)
    assert t.loc["system", "w1_rel_trim"] == pytest.approx(0.0, abs=1e-12) and bool(t.loc["system", "ok"])
    assert not bool(t.loc["r1", "ok"]) and not bool(t.loc["r2", "ok"])


def test_q7_uses_hour_weights(tmp_path):
    """M17-style guard: periods 10 and 40 with weights 3,1 give Q = 10 on (0, 0.75], 40 above, so |Q - Q_ref| = 0, 10, 20, 0 on the
    quarters, W1 = 7.5 (rel 0.3); with weights 2,2 it is 5 (rel 0.2). An implementation that ignores w_p sees the same curve for
    both and cannot match both."""
    ref = _flat_run(tmp_path / "ref", [10, 20, 30, 40], [1] * 4, range(4))
    a = _flat_run(tmp_path / "a", [10, 40], [3, 1], [0, 0, 0, 1])
    b = _flat_run(tmp_path / "b", [10, 40], [2, 2], [0, 0, 1, 1])
    assert q7(a, ref).loc["system", "w1_rel_trim"] == pytest.approx(0.3, abs=1e-12)
    assert q7(b, ref).loc["system", "w1_rel_trim"] == pytest.approx(0.2, abs=1e-12)


def test_q7_degenerate_interval_uses_midpoint_and_flags(tmp_path):
    ref = identity_run(tmp_path / "ref")
    c = identity_run(tmp_path / "c", interval={("r1", 1, 10): (0.0, 100.0)})
    s = c.sample("r1")
    assert s.degen.sum() == 1 and s.price[s.degen][0] == 50.0 and s.lo[s.degen][0] == 0.0 and s.hi[s.degen][0] == 100.0
    assert bool(q7(c, ref).loc["r1", "degenerate_midpoint"]) is True
    assert bool(q7(ref, ref).loc["r1", "degenerate_midpoint"]) is False


def test_q8_monthly_onoff_mae_on_a_one_block_perturbation(tmp_path):
    """Add +10 $/MWh to every hour of reference block 3 (index 2: Sun Dec 29 - Tue Dec 31 2019, all in December). Only the four
    December cells (2 zones x on/off-peak) change: by 10 * (block hours in the cell) / (cell hours). Block 3 has 32 on-peak hours
    (Mon, Tue) and 40 off-peak; December holds blocks 1-3 (Dec 23-31: seven weekdays, 112 on-peak and 104 off-peak hours). The MAE is
    the mean over all 2 zones x 3 months x 2 blocks = 12 cells of |change|, divided by the mean of the 12 reference cell means."""
    ref = identity_run(tmp_path / "ref")
    assert q8(identity_run(tmp_path / "c"), ref)["value"] == 0.0
    pr = [x.copy() for x in base_prices(J0)]
    for x in pr:
        x[2] += 10.0
    dem = [np.full((J0, 72), 100.0), np.full((J0, 72), 300.0)]
    c2 = write_run(tmp_path / "c2", price=pr, demand=dem, w=np.ones(J0), rep=np.arange(J0))
    mm = monthly_table(ref).set_index(["zone", "month", "block"])
    assert mm.loc[("r1", 12, "onpeak"), "n_hours"] == 112 and mm.loc[("r1", 12, "offpeak"), "n_hours"] == 104
    assert len(mm) == 12
    change = 2 * (10.0 * 32 / 112 + 10.0 * 40 / 104)
    expected = (change / 12) / mm["mean"].mean()
    out = q8(c2, ref)
    assert out["n_cells"] == 12 and out["value"] == pytest.approx(expected, rel=1e-12)


def test_q8_onpeak_mismatch_share_is_reported(pair):
    c, r = pair
    out = q8(c, r)
    assert 0.0 <= out["onpeak_mismatch_share"] <= 1.0


def test_q9_spread_bias_and_correlation_rules(tmp_path):
    ref = identity_run(tmp_path / "ref")
    assert q9(ref, ref)["ok"] and q9(ref, ref)["n_months"] == 3
    # scale every price of the candidate: spreads scale by 1.16 -> rel bias 0.16 > 0.15 fails; 1.14 passes (shape unchanged, r = 1)
    mk = lambda k: write_run(tmp_path / f"k{k}", price=[x * k for x in base_prices(J0)],    # noqa: E731
                             demand=[np.full((J0, 72), 100.0), np.full((J0, 72), 300.0)], w=np.ones(J0), rep=np.arange(J0))
    assert q9(mk(1.14), ref)["ok"] and q9(mk(1.14), ref)["bias"] == pytest.approx(0.14, abs=1e-12)
    assert not q9(mk(1.16), ref)["ok"]


def test_q10_marginal_share_difference_in_pp(tmp_path):
    ref = identity_run(tmp_path / "ref")                    # coal 4000, gas_cc 4000, gas_ct 4000, wind 1000 of 13000 -> gas 61.54%
    sh = [("r1", "coal1", "MARGINAL_UNIT", 4000.0 + 640.0), ("r1", "gas1", "MARGINAL_UNIT", 4000.0 - 640.0),
          ("r2", "gas2", "MARGINAL_UNIT", 4000.0), ("r2", "wind1", "MARGINAL_UNIT", 1000.0)]        # coal +4.92 pp, gas -4.92 pp
    ok = identity_run(tmp_path / "ok", shares=sh)
    assert q10(ok, ref)["value_pp"] == pytest.approx(640 / 13000 * 100, abs=1e-9) and q10(ok, ref)["ok"]
    sh[0], sh[1] = ("r1", "coal1", "MARGINAL_UNIT", 4660.0), ("r1", "gas1", "MARGINAL_UNIT", 3340.0)         # 5.08 pp
    assert not q10(identity_run(tmp_path / "bad", shares=sh), ref)["ok"]
    assert marginal_shares(ref).to_dict() == {"coal": 4000 / 13000, "gas": 8000 / 13000, "wind_solar": 1000 / 13000}


def test_q11_q12_storage_rule_and_floor(tmp_path):
    P = J0
    hi = np.zeros((P, 72)); hi[:, 17:20] = 40.0       # discharge 3 h at peak price, charge 3 h off-peak
    lo = np.zeros((P, 72)); lo[:, 3:6] = 40.0
    ref = identity_run(tmp_path / "ref", soc_dis=hi, soc_ch=lo, e_mwh=120.0, zvar=1000.0)
    ok = identity_run(tmp_path / "ok", soc_dis=hi * 1.09, soc_ch=lo * 1.09, e_mwh=120.0, zvar=1000.0)    # +9% volumes
    bad = identity_run(tmp_path / "bad", soc_dis=hi * 1.12, soc_ch=lo * 1.12, e_mwh=120.0, zvar=1000.0)
    sr = ref.storage().loc["bat1"]
    assert sr["discharge_mwh"] == J0 * 3 * 40.0 and sr["e_mwh"] == 120.0 and sr["cycles"] == pytest.approx(J0 * 3 * 40.0 / 120.0)
    assert sr["revenue"] > 0
    assert q11(ok, ref)["ok"].all() and q12(ok, ref)["ok"].all()
    assert q11(ok, ref).loc["bat1", "rel"] == pytest.approx(0.09, abs=1e-12) and q12(ok, ref).loc["bat1", "rel"] == pytest.approx(0.09, abs=1e-12)
    assert not q11(bad, ref)["ok"].any() and not q12(bad, ref)["ok"].any()
    # floor: a reference revenue below 0.1% of Z^var is reported, not judged
    big = identity_run(tmp_path / "big", soc_dis=hi, soc_ch=lo, e_mwh=120.0, zvar=1e12)
    bigc = identity_run(tmp_path / "bigc", soc_dis=hi * 3, soc_ch=lo * 3, e_mwh=120.0, zvar=1e12)
    assert not q11(bigc, big).loc["bat1", "judged"] and q11(bigc, big)["ok"].all()


def test_q13_unserved_rule(tmp_path):
    z0 = identity_run(tmp_path / "z0")
    assert q13(z0, z0)["ok"]
    u = identity_run(tmp_path / "u", unserved=1e-3)
    assert not q13(u, z0)["ok"]                                         # reference 0 -> must be 0
    assert q13(u, u)["ok"]                                              # reference > 0 -> reported only


def test_q15_uses_the_weighted_system_curve(tmp_path):
    fy = identity_run(tmp_path / "fy")
    x = clustered_run(tmp_path / "x")
    out = q15(x, fy)
    assert out["limit"] == 0.05 and out["value"] == q7(x, fy).loc["system", "w1_rel_trim"]


def test_smallest_passing_n_rule():
    def smallest(ok: dict[int, bool]) -> int | None:
        return next((n for n in SWEEP if ok.get(n)), None)
    assert smallest({4: False, 8: False, 12: True, 16: True, 24: False}) == 12
    assert smallest({n: False for n in SWEEP}) is None


# ================================================================================================== Part 2: the real runs (strict xfail)
def _need(name: str, case: str = "rts_gmlc") -> Run:
    if not RUNS_DIR:
        raise RunsMissing("CAPEX_GATE5_RUNS is not set: R0/C(n*)/X0/X(n*)/FY(n*) run folders do not exist yet")
    d = Path(RUNS_DIR) / name
    if not d.is_dir():
        raise RunsMissing(f"run folder {d} does not exist")
    res = pd.read_csv(REPO / "cases" / case / "resources.csv")
    return Run(d, res[["resource_id", "zone", "type", "tech"]])


def nstar() -> int:
    v = os.environ.get("CAPEX_GATE5_NSTAR")
    if not v:
        raise RunsMissing("CAPEX_GATE5_NSTAR is not set (n* is the sweep result of G5-8)")
    return int(v)


def fixed() -> tuple[Run, Run]:
    return _need(f"C{nstar()}"), _need("R0")


def expansion() -> tuple[Run, Run]:
    return _need(f"X{nstar()}", "rts_gmlc_x"), _need("X0", "rts_gmlc_x")


@xf5(NEEDS_TS)
def test_q1_annual_variable_cost_within_2pct():
    c, r = fixed()
    out = q1(c, r)
    assert out["ok"], f"Q1: |Zvar_C - Zvar_R0|/Zvar_R0 = {out['value']:.4f} > {out['limit']} [P]"


@xf5(NEEDS_X)
def test_q2_total_system_cost_within_2pct():
    x, x0 = expansion()
    out = q2(x, x0)
    assert out["ok"], f"Q2: |Z_X - Z_X0|/Z_X0 = {out['value']:.4f} > {out['limit']} [P]"


@xf5(NEEDS_X)
def test_q3_capacity_mix_per_tech():
    x, x0 = expansion()
    t = q3(x, x0)
    assert t["ok"].all(), f"Q3 [P]:\n{t}"


@xf5(NEEDS_TS)
@pytest.mark.parametrize("which", ["C", "X"])
def test_q4_net_load_duration_curve_w1(which):
    out = q4((fixed() if which == "C" else expansion())[0])
    assert out["ok"], f"Q4 {which}: dc_w1_rel(system net load) = {out['value']:.4f} > {out['limit']} [P]"


@xf5(NEEDS_TS)
@pytest.mark.parametrize("which", ["C", "X"])
def test_q5_peak_net_load(which):
    out = q5((fixed() if which == "C" else expansion())[0])
    assert out["ok"], f"Q5 {which}: |peak_err| = {out['value']:.4f} > {out['limit']} [P] (0 by construction with the forced peak on)"


@xf5(NEEDS_TS)
def test_q6_generation_share_by_tech():
    c, r = fixed()
    t = q6(c, r)
    assert t["ok"].all(), f"Q6 [P]:\n{t}"


@xf5(NEEDS_SB)
def test_q7_weighted_pdc_trimmed_w1_system_and_zones():
    """Primary price check (DECISIONS 45): trimmed W1^[0,0.95] / mean of C(n*) vs R0, system and every zone <= 0.05 [P]. Full W1, p95,
    p99, share > $100 and <= $0 are `baseline` (reported)."""
    c, r = fixed()
    t = q7(c, r)
    assert t["ok"].all(), f"Q7 [P]:\n{t}"


@xf5(NEEDS_SB)
def test_q7_q9_reported_for_expansion_runs(record_property):
    """Q7 and Q9 for X runs are reported only (prices at capacity); this asserts they are computable and finite."""
    x, x0 = expansion()
    t = q7(x, x0)
    record_property("Q7.X", t.to_dict("index"))
    record_property("Q9.X", q9(x, x0))
    assert np.isfinite(t["w1_rel_trim"].astype(float)).all() and np.isfinite(q9(x, x0)["bias"])


@xf5(NEEDS_SB)
@pytest.mark.parametrize("which", ["C", "X"])
def test_q8_monthly_onoff_peak_mae(which):
    c, r = fixed() if which == "C" else expansion()
    out = q8(c, r)
    assert out["ok"], (f"Q8 {which}: MAE/mean over {out['n_cells']} zone-month-blocks = {out['value']:.4f} > {out['limit']} [P]; "
                       f"onpeak_mismatch_share = {out['onpeak_mismatch_share']:.3f}")


@xf5(NEEDS_SB)
def test_q9_daily_spread_bias_and_correlation(record_property):
    c, r = fixed()
    out = q9(c, r)
    for z in r.zones:
        record_property(f"Q9.{z}", q9(c, r, z))                      # per zone: reported
    assert out["ok"], f"Q9 (system): rel bias {out['bias']:.3f} (<= 0.15), r = {out['r']:.3f} (>= 0.80) over {out['n_months']} months [P]"


@xf5(NEEDS_SB)
def test_q10_marginal_fuel_shares():
    c, r = fixed()
    out = q10(c, r)
    assert out["ok"], f"Q10: max abs share difference {out['value_pp']:.2f} pp > {out['limit_pp']} [P]: {out['by_group']}"


@xf5(NEEDS_ST)
@pytest.mark.parametrize("which", ["C", "X"])
def test_q11_storage_revenue(which):
    c, r = fixed() if which == "C" else expansion()
    t = q11(c, r)
    assert t["ok"].all(), f"Q11 {which} [P]:\n{t}"


@xf5(NEEDS_ST)
@pytest.mark.parametrize("which", ["C", "X"])
def test_q12_storage_cycling(which):
    c, r = fixed() if which == "C" else expansion()
    t = q12(c, r)
    assert t["ok"].all(), f"Q12 {which} [P]:\n{t}"


@xf5(NEEDS_TS)
@pytest.mark.parametrize("which", ["C", "X"])
def test_q13_unserved_energy(which):
    c, r = fixed() if which == "C" else expansion()
    out = q13(c, r)
    assert out["ok"], f"Q13 {which}: unserved {out['c']} MWh vs reference {out['ref']} MWh (must be 0 if the reference is 0)"


@xf5(NEEDS_TS)
@pytest.mark.parametrize("which", ["C", "X"])
def test_q14_correlation_preservation(which):
    out = q14((fixed() if which == "C" else expansion())[0])
    assert out["ok"], f"Q14 {which}: corr_max_abs = {out['value']:.4f} > {out['limit']} [P]"


@xf5("G5-5/G5-6 and the FY(n*) fixed-fleet full-year run (gate5-fullyear.yml, rts_gmlc_x with the X(n*) builds fixed)")
def test_q15_period_selection_check_on_the_expansion_fleet():
    x = _need(f"X{nstar()}", "rts_gmlc_x")
    fy = _need(f"FY{nstar()}", "rts_gmlc_x")
    out = q15(x, fy)
    assert out["ok"], f"Q15: trimmed W1(F_X(n*), F_FY(n*))/mean = {out['value']:.4f} > {out['limit']} [P]"


@xf5("G5-8 sweep runs C(n) and X(n) for every n in the sweep")
def test_default_n_periods_is_the_smallest_sweep_value_passing_every_judged_q_on_both_C_and_X():
    """gate-5.md section 2: n* = the smallest n in {4,8,12,16,24,32,48,61} for which every judged Q passes on BOTH C and X; the
    declared CAPEX_GATE5_NSTAR must equal it (else the evidence reports the best n and the failing metrics, no tolerance edit)."""
    r0, x0 = _need("R0"), _need("X0", "rts_gmlc_x")
    passing = {}
    for n in SWEEP:
        c, x = _need(f"C{n}"), _need(f"X{n}", "rts_gmlc_x")
        ok = (q1(c, r0)["ok"] and q2(x, x0)["ok"] and q3(x, x0)["ok"].all() and q4(c)["ok"] and q4(x)["ok"] and q5(c)["ok"]
              and q5(x)["ok"] and q6(c, r0)["ok"].all() and q7(c, r0)["ok"].all() and q8(c, r0)["ok"] and q8(x, x0)["ok"]
              and q9(c, r0)["ok"] and q10(c, r0)["ok"] and q11(c, r0)["ok"].all() and q11(x, x0)["ok"].all()
              and q12(c, r0)["ok"].all() and q12(x, x0)["ok"].all() and q13(c, r0)["ok"] and q13(x, x0)["ok"]
              and q14(c)["ok"] and q14(x)["ok"])
        passing[n] = bool(ok)
    first = next((n for n in SWEEP if passing[n]), None)
    assert first is not None and first == nstar(), f"smallest passing n = {first}, declared n* = {nstar()}: {passing}"
