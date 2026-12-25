"""Health checks of a foresight chain (formulation 7.0.11 item 8): every window check as its worst window, `my.chain`
(g1), `my.regret_sign` (g2), `my.fingerprint` (g3), `my.window_feasible` and `my.regret_runs`. Expected values come from the stored window
solutions and case data by the checks' own rules, never from the window builder."""
from __future__ import annotations

import hashlib
import json

import numpy as np
import pandas as pd

from ..audit import report
from ..audit.solved import Solved
from .audit import STATUS_RANK
from .chain import Totals
from .data import BUILD_BLOCKS
from .foresight import Chain, WindowRun
from .recompute import alive, recompute

TOL_WINDOW_OBJECTIVE = 1e-9
TOL_CHAIN = 1e-7                # legs (iv) and g2, relative to Z^PF: three separately solved LPs are compared


def worst_rows(chain: Chain) -> pd.DataFrame:
    """One row per check_id: the worst status, then the largest value, over windows; the detail names the window (and,
    from the window's own row, the year). A single window keeps its rows as they are (item 11)."""
    if chain.single:
        return chain.windows[0].health.checks
    table = pd.concat([w.health.checks.assign(window=w.window.index) for w in chain.windows], ignore_index=True)
    order = list(dict.fromkeys(table["check_id"]))
    table["rank"] = table["status"].map(STATUS_RANK).fillna(0)
    top = table.sort_values(["rank", "value"], ascending=False, kind="stable").drop_duplicates("check_id")
    top = top.set_index("check_id").loc[order].reset_index()
    top["detail"] = top["detail"] + "; worst window w" + top["window"].map("{:02d}".format)
    return top.drop(columns=["rank", "window"])


def _deciding(chain: Chain, vintage: int) -> WindowRun:
    """LP_{j(v)} by the rule of item 1: j(y_m) = min(m, J*)."""
    m = chain.case.my.cfg.years.index(vintage) + 1
    return chain.windows[min(m, len(chain.windows)) - 1]


def _decision(chain: Chain, name: str, i: int, vintage: int) -> float:
    """x^_{r,v} recomputed from the stored solution of LP_{j(v)}: the unscaled primal value clipped to [0, X^max]."""
    my, sv = chain.case.my, _deciding(chain, vintage).solved
    value = sv.var(name)[i, sv.case.my.vintages.index(vintage)]
    return float(np.clip(value, 0.0, my.builds[name].xmax[i, my.vintages.index(vintage)]) + 0.0)


def _expected_fixed(chain: Chain, run: WindowRun, name: str) -> dict[tuple[str, int], float]:
    """{(resource_id, vintage): x^} of the columns item 2e fixes in this window: earlier vintages alive in a window year."""
    my = chain.case.my
    b, survival = my.builds[name], alive(chain.case, my.builds[name].ids)
    years = [my.cfg.years.index(y) for y in run.window.years]
    out = {}
    for i in np.flatnonzero(b.candidate):
        for j, v in enumerate(my.vintages):
            if v < run.window.years[0] and survival[i, j, years].any():
                out[b.ids[i], v] = _decision(chain, name, int(i), v)
    return out


def _columns(sv: Solved, name: str) -> pd.DataFrame:
    """The candidate build columns of one family as the LP has them: scaled bounds and cost per (resource, vintage)."""
    block, lp = sv.lp.cols[name], sv.lp
    part = slice(block.offset, block.offset + block.size)
    frame = block.frame().assign(lo=lp.col_lo[part], hi=lp.col_hi[part], c=lp.c[part])
    b = sv.case.my.builds[name]
    return frame[frame["resource"].isin([rid for rid, c in zip(b.ids, b.candidate) if c])]


def _leg_fixed(chain: Chain, run: WindowRun) -> list[str]:
    """Leg (i): the fixed columns are exactly those of item 2e, their bounds equal x^ bitwise and their cost is 0."""
    bad, k_p = [], run.solved.lp.scaling.k_p
    for name in BUILD_BLOCKS:
        expected = _expected_fixed(chain, run, name)
        cols = _columns(run.solved, name)
        early = cols[cols["vintage"] < run.window.years[0]]
        have = dict(zip(zip(early["resource"], early["vintage"]), zip(early["lo"], early["hi"], early["c"])))
        bad += [f"{name}[{r},{v}] column set" for r, v in sorted(set(have) ^ set(expected))]
        bad += [f"{name}[{r},{v}] bounds or cost" for (r, v), x in sorted(expected.items())
                if (r, v) in have and have[r, v] != (x * k_p, x * k_p, 0.0)]
    return bad


def _leg_free(chain: Chain, run: WindowRun) -> list[str]:
    """Leg (ii): every window vintage is a free column with the case bounds [0, X^max]."""
    bad, my, k_p = [], chain.case.my, run.solved.lp.scaling.k_p
    for name in BUILD_BLOCKS:
        b, cols = my.builds[name], _columns(run.solved, name)
        have = dict(zip(zip(cols["resource"], cols["vintage"]), zip(cols["lo"], cols["hi"])))
        for i in np.flatnonzero(b.candidate):
            for v in run.window.years:
                if have.get((b.ids[i], v)) != (0.0, b.xmax[i, my.vintages.index(v)] * k_p):
                    bad.append(f"{name}[{b.ids[i]},{v}] bounds")
    return bad


def _leg_objective(run: WindowRun) -> float:
    """Leg (iii): |Z_j - (sum_{v in W_j} c^(j) x + sum_y omega_y (Z^var + Z^use))| / max(1, |Z_j|), c^(j) by closed form."""
    sv = run.solved
    my, own = sv.case.my, recompute(sv.case)
    invest = sum(float((own.families[n].cost * sv.var(n)).sum()) for n in BUILD_BLOCKS)
    operate = 0.0
    for k, table in enumerate(run.health.audit.objectives):
        operate += my.omega[k] * table.loc[table["component"].isin(["Z_var", "Z_use", "reserve_shortage"]), "value_usd_yr"].sum()
    return abs(sv.z_lp - invest - operate) / max(1.0, abs(sv.z_lp))


def chain_check(chain: Chain, total: Totals) -> dict:
    """`my.chain` (g1): legs (i)-(iv). The value is the number of failed legs; leg (iv) is skipped under my.regret = off,
    and the row then reads `skipped` (never `pass`) unless another leg fails."""
    fixed = [f"w{w.window.index:02d} {t}" for w in chain.windows for t in _leg_fixed(chain, w)]
    free = [f"w{w.window.index:02d} {t}" for w in chain.windows for t in _leg_free(chain, w)]
    gaps = [_leg_objective(w) for w in chain.windows]
    legs = {"i": bool(fixed), "ii": bool(free), "iii": max(gaps) > TOL_WINDOW_OBJECTIVE}
    detail = (f"(i) fixed columns: {fixed[0] if fixed else 'ok'}; (ii) free columns: {free[0] if free else 'ok'}; "
              f"(iii) window objective rel {max(gaps):.3g}")
    if total.z_pf is None:
        detail += "; (iv) skipped: my.regret = off"
    else:
        gap = abs(total.z_chain - total.z_eval) / abs(total.z_pf) if total.z_pf else abs(total.z_chain - total.z_eval)
        legs["iv"] = gap > TOL_CHAIN
        detail += f"; (iv) |Z_chain - Z_eval| / Z_PF {gap:.3g}"
    failed = [leg for leg, bad in legs.items() if bad]
    status = "fail" if failed else "skipped" if total.z_pf is None else "pass"
    return {"check_id": "my.chain", "family": "my", "status": status, "value": float(len(failed)), "tolerance": 0.0,
            "detail": detail + (f"; failed legs: {', '.join(failed)}" if failed else "")}


def regret_sign(total: Totals) -> dict:
    """`my.regret_sign` (g2): R >= -1e-7 Z^PF (x^ is feasible in the perfect-foresight LP)."""
    if total.z_pf is None:
        return {"check_id": "my.regret_sign", "family": "my", "status": "skipped", "value": np.nan, "tolerance": TOL_CHAIN,
                "detail": "skipped: my.regret = off"}
    shortfall = -total.regret / abs(total.z_pf) if total.z_pf else -total.regret
    return report._check("my.regret_sign", "my", shortfall, TOL_CHAIN,
                         f"regret {total.regret:.6f} $ PV; -R / Z_PF, Z_PF {total.z_pf:.6f}")


def fingerprint_check(chain: Chain, chain_sha: str) -> dict:
    """`my.fingerprint` (g3): J* window fingerprints, pairwise different, and the chain fingerprint recomputed from them."""
    prints = [w.fingerprint for w in chain.windows]
    extra = []
    if chain.pf is not None:
        extra = [_sha(chain.input_fingerprint, "pf"), _sha(chain.input_fingerprint, "eval", _fixed_columns(chain))]
    bad = int(len(set(prints)) != len(prints) or not all(prints)) + int(_sha(prints, extra) != chain_sha)
    return report._check("my.fingerprint", "my", bad, 0, f"{len(prints)} window fingerprint(s), chain fingerprint recomputed")


def _fixed_columns(chain: Chain) -> list[tuple[str, str, int, str]]:
    """The fixed vector of the evaluation LP: every candidate build column at its decision, sorted."""
    my, out = chain.case.my, []
    for name in BUILD_BLOCKS:
        b = my.builds[name]
        out += [(b.ids[i], name, v, repr(_decision(chain, name, int(i), v))) for i in np.flatnonzero(b.candidate)
                for v in my.vintages]
    return sorted(out)


def _sha(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


def regret_runs(chain: Chain) -> dict:
    """`my.regret_runs`: failing rows in the health reports of the perfect-foresight and the evaluation LP (7.0.16
    item 4). A single window solves neither: its own rows are already in the chain's table."""
    if not chain.case.my.cfg.regret:
        return {"check_id": "my.regret_runs", "family": "my", "status": "skipped", "value": np.nan, "tolerance": 0.0,
                "detail": "skipped: my.regret = off"}
    reports = [] if chain.pf is None else [chain.pf[1], chain.evaluation[1]]
    failed = sum(int((r.checks["status"] == "fail").sum()) for r in reports)
    return report._check("my.regret_runs", "my", failed, 0,
                         f"failing health rows of {len(reports)} regret LP(s) (windows/pf, windows/eval)")


def window_feasible(chain: Chain) -> dict:
    """`my.window_feasible`: the item 6 precheck of every window (the largest UCAP deficit, MW). The row fails whenever
    a window was stopped, also by a deficit below the reporting tolerance (7.0.16 item 1)."""
    tol = chain.case.tolerances.tol_q_abs_mw
    if chain.case.prm is None:
        return report._check("my.window_feasible", "my", 0.0, tol, "ra.prm off: no reserve margin row to precheck")
    worst = max(max(chain.deficits), 0.0)
    detail = f"{len(chain.deficits)} window(s) prechecked, MW UCAP deficit"
    if chain.stopped is not None:
        s = chain.stopped
        detail = f"window w{s.window.index:02d} year {s.year}: UCAP deficit {s.deficit_mw:.6g} MW; run stopped"
    row = report._check("my.window_feasible", "my", worst, tol, detail)
    return row if chain.stopped is None else row | {"status": "fail"}


def chain_checks(chain: Chain, total: Totals, chain_sha: str) -> pd.DataFrame:
    """health.csv of the chain."""
    own = [chain_check(chain, total), regret_sign(total), fingerprint_check(chain, chain_sha), window_feasible(chain),
           regret_runs(chain)]
    return pd.concat([worst_rows(chain), pd.DataFrame(own)], ignore_index=True)


def stopped_checks(chain: Chain) -> pd.DataFrame:
    """health.csv of a chain stopped by the precheck (7.0.15 item 8): one row per check_id, the worst finished window,
    and the failing `my.window_feasible` row."""
    return pd.concat([worst_rows(chain), pd.DataFrame([window_feasible(chain)])], ignore_index=True)
