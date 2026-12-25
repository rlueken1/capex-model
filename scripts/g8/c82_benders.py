"""G8-8 part B, verifier's decomposition reference for X0^my (not the gate's monolithic solve; a cross-check and a fallback).

  python scripts/g8/c82_benders.py CASE --label L --out DIR --start XN_RUN_DIR [--switch K=V ...] [--option K=V ...]
                                   [--gap 1e-6] [--max-iter 400] [--minutes 120] [--workers 4]

The multi-year LP couples its years only through the build columns (formulation 7.0.4; gate-8.md F8-0-2). So
    Z* = min_x  c'x + sum_y f_y(x),   f_y(x) = the model's own window LP on year y with every build column fixed at x (cost 0),
and each f_y is convex and piecewise linear in x with subgradient = the column duals of the fixed build columns. This script
solves that by cutting planes (Benders / Kelley with a box trust region):
  * year LPs: `capex.multiyear.foresight.window_case` + `capex.model.build_lp`, one persistent HiGHS instance per year in its
    own process; an iteration only moves the bounds of the build columns and re-solves from the last basis;
  * master: the build columns with the model's cost vector, bounds and every LP row that touches build columns only
    (read from the perfect-foresight LP of the case as committed, whose build rows do not depend on the time structure;
    cost and bounds are checked against that LP), plus one epigraph variable per year and the cuts;
  * LB = master optimum without the trust region (a valid lower bound on Z*), UB = best evaluated point. Stops at
    (UB - LB) / UB <= --gap, or at the iteration / time limit (then the bracket is what is reported).
Outputs: DIR/L/builds.csv (best point, every candidate column), pv_cost_by_year.csv (inv and fom rows of that point, from
`capex.multiyear.tables.investment`), benders.json (LB, UB, gap, history, scaled and $). The caller then runs
`c82_run.py eval --by-year --builds DIR/L` for the audited var / use rows of the best point and `digest` (below).

  python scripts/g8/c82_benders.py digest DIR/L --case CASE --eval DIR/L.EV --out FILE.json
        a reference digest in the layout of c82_digest.py (kind `benders`) for scripts/g8/c82_judge.py.

Units: the LP's scaled units (x~ = k_P x, Z~ = k_C s_obj Z). Nothing under src/capex/ is changed; `capex.solver._highs_lp`
(LP -> highspy model) is imported as is.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import scipy.optimize as spo
import scipy.sparse as sp
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import c82_run  # noqa: E402
import gate5b_run  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
BLOCKS = ("x", "xP", "xE")
BIG = {"x": 2.0e5, "xP": 2.0e5, "xE": 4.0e6}          # MW / MWh: init value so that no per-year capacity bound is ever active
_G: dict = {}                                          # per-process state (fork)


def _window(case, k: int):
    from capex.multiyear.foresight import Window
    years = case.my.cfg.years
    return Window(k + 1, k, k, (years[k],), k == len(years) - 1)


def _build_year(k: int):
    """LP of year k with every build column fixed (at BIG, moved before the first solve) and its build-column index arrays."""
    from capex.config import Scaling
    from capex.model import build_lp
    from capex.multiyear.foresight import window_case
    case = _G["case"]
    my = case.my
    big = {n: np.where(my.builds[n].candidate[:, None], np.minimum(my.builds[n].xmax, BIG[n]), 0.0) for n in BLOCKS}
    wcase = window_case(case, _window(case, k), big)
    lp = build_lp(wcase, Scaling())
    idx, pos = {}, {}
    for n in BLOCKS:
        blk = lp.cols[n]
        idx[n] = np.asarray(blk.view(np.arange(1.0, lp.n_cols + 1.0))).astype(np.int64) - 1   # (R, Vw) LP column, -1 = no column
        pos[n] = [my.vintages.index(v) for v in wcase.my.vintages]   # case vintage position of each window vintage
        b = wcase.my.builds[n]
        if not (b.fixed | ~(b.candidate[:, None] & b.present)).all():
            raise SystemExit(f"year {k}: a {n} build column is not fixed in the window LP")
        cols = idx[n][idx[n] >= 0]
        if len(set(cols.tolist())) != len(cols) or not ((cols >= blk.offset) & (cols < blk.offset + blk.size)).all():
            raise SystemExit(f"year {k}: {n} column numbers are not unique members of the block")
        alive = my.builds[n].survival[:, pos[n], k]                 # a vintage dead in year k has no column: f_k ignores it
        if (idx[n] < 0)[b.candidate[:, None] & alive].any() or (idx[n] < 0)[b.candidate[:, None] & b.present].any():
            raise SystemExit(f"year {k}: a present candidate {n} build has no LP column")
    return wcase, lp, idx, pos


def _worker_init(k: int) -> dict:
    import highspy
    from capex.solver import DEFAULT_HIGHS_OPTIONS, _highs_lp, normalize_options
    t0 = time.monotonic()
    wcase, lp, idx, pos = _build_year(k)
    h = highspy.Highs()
    opts = normalize_options({**DEFAULT_HIGHS_OPTIONS, **((_G["case"].solver_config or {}).get("options") or {})})
    for key, value in {"output_flag": False, **opts}.items():
        if h.setOptionValue(key, value) == highspy.HighsStatus.kError:
            raise SystemExit(f"HiGHS rejected option {key}={value!r}")
    h.passModel(_highs_lp(lp))
    _G.update(h=h, idx=idx, pos=pos, k=k, kp=lp.scaling.k_p, ncols=lp.n_cols)
    return {"year": k, "rows": lp.n_rows, "cols": lp.n_cols, "nnz": int(lp.a.nnz), "build_s": time.monotonic() - t0,
            "options": {a: str(b) for a, b in opts.items()}}


def _worker_solve(x: dict) -> dict:
    """f_k and its subgradient at the builds `x` (MW / MWh on the case axes)."""
    import highspy
    h, idx, pos, kp = _G["h"], _G["idx"], _G["pos"], _G["kp"]
    t0 = time.monotonic()
    for n in BLOCKS:
        has = idx[n] >= 0
        order = np.argsort(idx[n][has])
        cols = idx[n][has][order].astype(np.int32)
        vals = (x[n][:, pos[n]] * kp)[has][order].astype(np.float64)
        if len(cols) and h.changeColsBounds(len(cols), cols, vals, vals) != highspy.HighsStatus.kOk:
            return {"error": f"year {_G['k']}: HiGHS rejected the {n} bounds"}
    h.run()
    status = h.getModelStatus()
    if status != highspy.HighsModelStatus.kOptimal:
        return {"error": f"year {_G['k']}: status {status}"}
    info, sol = h.getInfo(), h.getSolution()
    duals = np.asarray(sol.col_dual)
    grad = {}
    for n in BLOCKS:
        g = np.zeros(x[n].shape)
        g[:, pos[n]] = np.where(idx[n] >= 0, duals[np.maximum(idx[n], 0)], 0.0)
        grad[n] = g                                                  # d f_k / d (x k_P)
    return {"f": float(info.objective_function_value), "grad": grad, "seconds": time.monotonic() - t0,
            "simplex_iterations": int(info.simplex_iteration_count)}


def _serve(k: int, conn) -> None:
    try:
        conn.send(_worker_init(k))
        while True:
            msg = conn.recv()
            if msg is None:
                break
            conn.send(_worker_solve(msg))
    except Exception as e:      # noqa: BLE001  (reported to the parent, which stops)
        conn.send({"error": f"year {k}: {type(e).__name__}: {e}"})


class Years:
    """One process per model year, each with its LP in a persistent HiGHS instance."""

    def __init__(self, n: int) -> None:
        ctx = mp.get_context("fork")
        self.conns, self.procs = [], []
        for k in range(n):
            a, b = ctx.Pipe()
            p = ctx.Process(target=_serve, args=(k, b), daemon=True)
            p.start()
            self.conns.append(a)
            self.procs.append(p)
        self.info = [self._get(c) for c in self.conns]

    @staticmethod
    def _get(conn) -> dict:
        out = conn.recv()
        if "error" in out:
            raise SystemExit(out["error"])
        return out

    def solve(self, x: dict) -> list[dict]:
        for c in self.conns:
            c.send(x)
        return [self._get(c) for c in self.conns]

    def close(self) -> None:
        for c in self.conns:
            c.send(None)
        for p in self.procs:
            p.join(timeout=30)


class Master:
    """min c'u + sum_k theta_k over the build columns u (scaled) with the build-only rows and the cuts."""

    def __init__(self, case, scaling, small) -> None:
        my = case.my
        self.small, self.scaling = small, scaling
        self.keys = [(n, i, j) for n in BLOCKS for i, j in zip(*np.nonzero(my.builds[n].candidate[:, None] & (my.builds[n].xmax > 0)))]
        self.n, self.ny, self.kp = len(self.keys), len(my.cfg.years), scaling.k_p
        self.c = np.array([my.builds[n].cost[i, j] * scaling.cost_factor for n, i, j in self.keys])
        self.hi = np.array([my.builds[n].xmax[i, j] * scaling.k_p for n, i, j in self.keys])
        self.shapes = {n: my.builds[n].xmax.shape for n in BLOCKS}
        self.rows_a, self.rows_lo, self.rows_hi = self._build_rows(case)
        self.cuts: list[tuple[int, np.ndarray, float]] = []       # (k, g, f - g'u)

    def _build_rows(self, case):
        """Rows of the perfect-foresight LP whose nonzeros are all build columns (storage duration per vintage). They do not
        depend on the time structure, so they are read from the case's own (clustered) PF LP, `self.small`."""
        from capex.model import build_lp
        small = self.small
        for n in BLOCKS:
            b0, b1 = case.my.builds[n], small.my.builds[n]
            if b0.ids != b1.ids or not np.array_equal(b0.cost, b1.cost) or not np.array_equal(b0.xmax, b1.xmax):
                raise SystemExit(f"{n}: build data of the master case differ from the reference case")
        lp = build_lp(small, self.scaling)
        col_of = {}
        for n in BLOCKS:
            idx = np.asarray(lp.cols[n].view(np.arange(1.0, lp.n_cols + 1.0))).astype(np.int64) - 1
            for (i, j), col in np.ndenumerate(idx):
                if col >= 0:
                    col_of[int(col)] = (n, i, j)
        where = {key: m for m, key in enumerate(self.keys)}
        for col, key in col_of.items():       # the PF LP's own cost and bounds of every master variable
            if key in where and not (np.isclose(lp.c[col], self.c[where[key]], rtol=1e-12, atol=0.0)
                                     and lp.col_lo[col] == 0.0 and (lp.col_hi[col] == self.hi[where[key]])):
                raise SystemExit(f"master cost / bounds differ from the PF LP at {key}")
        mask = np.zeros(lp.n_cols, bool)
        mask[list(col_of)] = True
        a = sp.csr_matrix(lp.a)
        other = np.diff(sp.csr_matrix(a[:, ~mask]).indptr)
        mine = np.diff(sp.csr_matrix(a[:, mask]).indptr)
        rows = np.nonzero((other == 0) & (mine > 0))[0]
        out = sp.lil_matrix((len(rows), self.n + self.ny))
        for r_out, r in enumerate(rows):
            for col, val in zip(a.indices[a.indptr[r]:a.indptr[r + 1]], a.data[a.indptr[r]:a.indptr[r + 1]]):
                key = col_of[int(col)]
                if key not in where:
                    raise SystemExit(f"build-only row {r} touches {key}, which is not a master variable")
                out[r_out, where[key]] = val
        self.n_build_rows = len(rows)
        return sp.csr_matrix(out), lp.row_lo[rows], lp.row_hi[rows]

    def vec(self, x: dict) -> np.ndarray:
        return np.array([x[n][i, j] * self.kp for n, i, j in self.keys])

    def arrays(self, u: np.ndarray) -> dict:
        x = {n: np.zeros(s) for n, s in self.shapes.items()}
        for (n, i, j), v in zip(self.keys, u):
            x[n][i, j] = max(v, 0.0) / self.kp + 0.0
        return x

    def add(self, u: np.ndarray, results: list[dict]) -> None:
        for k, r in enumerate(results):
            g = np.array([r["grad"][n][i, j] for n, i, j in self.keys])
            self.cuts.append((k, g, r["f"] - float(g @ u)))

    def solve(self, center: np.ndarray | None, radius: float) -> tuple[float, np.ndarray]:
        cost = np.concatenate([self.c, np.ones(self.ny)])
        a = sp.lil_matrix((len(self.cuts), self.n + self.ny))       # g'u - theta_k <= -(f - g'u_i)
        b = np.zeros(len(self.cuts))
        for m, (k, g, const) in enumerate(self.cuts):
            a[m, :self.n] = g
            a[m, self.n + k] = -1.0
            b[m] = -const
        lo, hi = np.zeros(self.n), self.hi.copy()
        if center is not None:
            lo, hi = np.maximum(lo, center - radius), np.minimum(hi, center + radius)
        bounds = [(l, None if np.isinf(h) else h) for l, h in zip(lo, hi)] + [(0.0, None)] * self.ny
        blocks, ub = [sp.csr_matrix(a)], [b]
        if self.n_build_rows:
            fin_hi, fin_lo = np.isfinite(self.rows_hi), np.isfinite(self.rows_lo)
            blocks += [self.rows_a[fin_hi], -self.rows_a[fin_lo]]
            ub += [self.rows_hi[fin_hi], -self.rows_lo[fin_lo]]
        res = spo.linprog(cost, A_ub=sp.vstack(blocks, format="csr"), b_ub=np.concatenate(ub), bounds=bounds, method="highs-ds",
                          options={"primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9})
        if res.status != 0:
            raise SystemExit(f"master LP: {res.message}")
        return float(res.fun), np.asarray(res.x[:self.n])


def cmd_solve(a: argparse.Namespace) -> int:
    from capex.config import Scaling
    from capex.data import load_case
    from capex.multiyear import tables
    t0 = time.monotonic()
    out = a.out / a.label
    out.mkdir(parents=True, exist_ok=True)
    switches, options = gate5b_run.parse_pairs(a.switch), gate5b_run.parse_pairs(a.option)
    with tempfile.TemporaryDirectory() as tmp:
        case = load_case(c82_run.stage_case(a.case, a.label, switches, options, Path(tmp), None))
        small = load_case(c82_run.stage_case(a.case, a.label + ".small", {}, {}, Path(tmp), None))     # the case as committed
    _G["case"] = case
    my, scaling = case.my, Scaling()
    to_usd = 1.0 / (scaling.k_c * scaling.s_obj)
    master = Master(case, scaling, small)
    del small
    master.small = None
    years = Years(len(my.cfg.years))
    print(json.dumps({"load_build_s": time.monotonic() - t0, "master_vars": master.n, "build_only_rows": master.n_build_rows,
                      "year_lps": years.info}), flush=True)

    def evaluate(u: np.ndarray) -> tuple[float, list[dict]]:
        res = years.solve(master.arrays(u))
        master.add(u, res)
        return float(master.c @ u) + sum(r["f"] for r in res), res

    u_best = master.vec(c82_run.xhat_from(a.start / "builds.csv", my))
    ub, res = evaluate(u_best)
    f_best = [r["f"] for r in res]
    radius, lb, hist, stop = a.radius * scaling.k_p, 0.0, [], "iteration limit"
    for it in range(1, a.max_iter + 1):
        lb = max(lb, master.solve(None, 0.0)[0])
        gap = (ub - lb) / ub
        hist.append({"iter": it, "lb": lb, "ub": ub, "gap": gap, "radius_mw": radius / scaling.k_p, "elapsed_s": time.monotonic() - t0})
        print(json.dumps(hist[-1]), flush=True)
        if gap <= a.gap:
            stop = "gap"
            break
        if time.monotonic() - t0 > a.minutes * 60:
            stop = "time limit"
            break
        model, u_new = master.solve(u_best, radius)
        pred = ub - model
        val, res = evaluate(u_new)
        at_box = bool(np.any(np.abs(np.abs(u_new - u_best) - radius) < 1e-9 * max(1.0, radius)))
        if val < ub - 0.1 * pred:
            u_best, ub, f_best = u_new, val, [r["f"] for r in res]
            if at_box:
                radius *= 2.0
        else:
            radius *= 0.5
    years.close()

    x = master.arrays(u_best)
    res_file = (REPO / "cases" / a.case / yaml.safe_load((REPO / "cases" / a.case / "case.yaml").read_text())["tables"]["resources"]["file"]).resolve()
    resources = pd.read_csv(res_file).set_index("resource_id")
    rows = []
    for n in BLOCKS:
        b = my.builds[n]
        for i, j in zip(*np.nonzero(b.candidate[:, None] & np.ones(b.xmax.shape, bool))):
            rid = b.ids[i]
            rows.append({"resource_id": rid, "vintage": my.vintages[j], "column": n, "zone": resources.loc[rid, "zone"],
                         "tech": resources.loc[rid, "tech"], "type": resources.loc[rid, "type"], "x": float(x[n][i, j]),
                         "x_max": float(b.xmax[i, j]), "ann_usd": float(b.ann[i, j]), "fom_usd": float(b.fom[i, j]),
                         "c_pv_usd": float(b.cost[i, j])})
    pd.DataFrame(rows).to_csv(out / "builds.csv", index=False)
    cost = tables.investment(my, x)
    pv = []
    for k, y in enumerate(my.cfg.years):
        for name, part, part_pv in (("inv", cost.inv, cost.inv_pv), ("fom", cost.fom, cost.fom_pv)):
            pv.append({"year": y, "component": name, "undiscounted_usd": float(sum(v[:, k].sum() for v in part.values())),
                       "pv_usd": float(sum(v[:, k].sum() for v in part_pv.values())), "omega": float(my.omega[k])})
    pd.DataFrame(pv).to_csv(out / "pv_cost_by_year.csv", index=False)
    alive = []
    for n in BLOCKS:
        b = my.builds[n]
        tot = np.einsum("ijk,ij->ik", b.survival.astype(float), x[n])
        for i in np.nonzero(b.candidate)[0]:
            for k, y in enumerate(my.cfg.years):
                alive.append({"year": y, "column": n, "tech": resources.loc[b.ids[i], "tech"], "type": resources.loc[b.ids[i], "type"],
                              "new": float(tot[i, k])})
    alive = pd.DataFrame(alive).groupby(["year", "column", "tech", "type"], as_index=False)["new"].sum()
    inv_pv_usd = float(sum(r["pv_usd"] for r in pv))
    record = {"label": a.label, "case": a.case, "kind": "benders", "switches": switches, "options": options, "stop": stop,
              "iterations": len(hist), "cuts": len(master.cuts), "lb_scaled": lb, "ub_scaled": ub, "gap": (ub - lb) / ub,
              "lb_usd_pv": lb * to_usd, "ub_usd_pv": ub * to_usd, "build_cost_scaled": float(master.c @ u_best),
              "build_cost_usd_pv": float(master.c @ u_best) * to_usd, "inv_fom_pv_usd_tables": inv_pv_usd,
              "f_year_usd_pv": [f * to_usd for f in f_best], "years": list(my.cfg.years), "tail_years": my.cfg.tail,
              "master_vars": master.n, "build_only_rows": master.n_build_rows, "year_lps": years.info,
              "wall_s": time.monotonic() - t0, "new_alive": alive.to_dict("records"), "history": hist, "start": str(a.start)}
    (out / "benders.json").write_text(json.dumps(record, indent=1, default=str))
    print(json.dumps({k: record[k] for k in ("label", "stop", "iterations", "cuts", "lb_usd_pv", "ub_usd_pv", "gap", "build_cost_usd_pv",
                                               "inv_fom_pv_usd_tables", "wall_s")}), flush=True)
    return 0


def cmd_digest(a: argparse.Namespace) -> int:
    """Reference digest (layout of c82_digest.py) from the Benders point and its audited by-year evaluation."""
    rec = json.loads((a.run / "benders.json").read_text())
    ev = json.loads((a.eval.parent / f"{a.eval.name}.record.json").read_text())
    pv = pd.read_csv(a.eval / "pv_cost_by_year.csv")
    cfg = yaml.safe_load((REPO / "cases" / a.case / "case.yaml").read_text())
    comp = pv[pv["component"].isin(["inv", "fom", "var", "use"])]
    z_eval = float(comp["pv_usd"].sum())
    d = {"case": a.case, "kind": "benders", "voll_usd_mwh": float(cfg["voll_usd_mwh"]), "years": cfg["switches"]["my.years"],
         "tail_years": cfg["switches"]["my.tail_years"], "missing": [],
         "run": {"status": ev.get("status"), "valid": bool(ev.get("status") == "Optimal" and not ev.get("health_fail")),
                 "health": "fail" if ev.get("health_fail") else ("warn" if ev.get("health_warn") else "pass"),
                 "rows": ev.get("rows"), "cols": ev.get("cols"), "nnz": ev.get("nnz"), "solve_time_s": rec.get("wall_s"),
                 "solver_options": {"solver": "benders (year LPs: " + str((rec["year_lps"][0].get("options") or {}).get("solver")) + ")",
                                    "presolve": (rec["year_lps"][0].get("options") or {}).get("presolve")},
                 "z_total_usd_yr": z_eval, "iterations": rec["iterations"]},
         "record": {"median_wall_s": rec.get("wall_s"), "peak_rss_mb": None},
         "benders": {k: rec[k] for k in ("stop", "iterations", "cuts", "lb_usd_pv", "ub_usd_pv", "gap", "build_cost_usd_pv",
                                         "inv_fom_pv_usd_tables", "f_year_usd_pv", "master_vars", "build_only_rows")}
         | {"z_eval_usd_pv": z_eval, "ub_vs_eval_rel": (rec["ub_usd_pv"] - z_eval) / z_eval},
         "pv_cost_by_year": pv.to_dict("records"), "builds": pd.read_csv(a.run / "builds.csv").assign(status="").to_dict("records"),
         "new_alive": rec["new_alive"],
         "health_not_pass": [{"check_id": c, "status": "fail"} for c in (ev.get("health_fail") or [])]
         + [{"check_id": c, "status": "warn"} for c in (ev.get("health_warn") or [])]}
    a.out.write_text(json.dumps(d, indent=1, default=str))
    print(f"benders digest {a.out}: LB {rec['lb_usd_pv']:.2f} UB {rec['ub_usd_pv']:.2f} gap {rec['gap']:.3e}; audited evaluation of the "
          f"best point {z_eval:.2f} (UB - eval rel {d['benders']['ub_vs_eval_rel']:.3e})")
    return 0


def main(argv: list[str]) -> int:
    if argv and argv[0] == "digest":
        ap = argparse.ArgumentParser()
        ap.add_argument("cmd")
        ap.add_argument("run", type=Path)
        ap.add_argument("--case", required=True)
        ap.add_argument("--eval", type=Path, required=True)
        ap.add_argument("--out", type=Path, required=True)
        return cmd_digest(ap.parse_args(argv))
    ap = argparse.ArgumentParser()
    ap.add_argument("case")
    ap.add_argument("--label", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--start", type=Path, required=True, help="run folder whose builds.csv is the first point")
    ap.add_argument("--switch", action="append", default=[])
    ap.add_argument("--option", action="append", default=[])
    ap.add_argument("--gap", type=float, default=1e-6)
    ap.add_argument("--max-iter", type=int, default=400)
    ap.add_argument("--minutes", type=float, default=120.0)
    ap.add_argument("--radius", type=float, default=400.0, help="first trust-region half width, MW (MWh for xE)")
    return cmd_solve(ap.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
