"""Hook 13 health checks for the time-series aggregation (formulation 8.13): `ts.weights`, `ts.assignment`, `ts.data_copy`, `ts.fit`
and (F-0.7, `ts.shoulder.k` > 0) `ts.shoulder` with the info `ts.shoulder_short`."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .. import econ
from ..data import AVAIL_ZERO_BELOW, Case, days_in_year, read_deflator
from ..ts.features import DAILY
from ..ts import shoulder as shoulder_mod
from ..ts.profiles import copy_blocks
from ..ts.source import DAY_H, Fleet, Source, read_fleet, read_source
from .solved import Solved

TOL_WEIGHT = 1e-9
TOL_COPY = 1e-12
FIT_LIMITS = {"dc_w1_rel": 0.03, "energy_err_pre": 0.05, "corr_max_abs": 0.10}
FIT_RESIDUAL = 0.005
FIT_SCALE = 0.05


def _row(check_id: str, status: str, value: float, tolerance: float, detail: str) -> dict:
    return {"check_id": check_id, "family": "ts", "status": status, "value": float(value), "tolerance": float(tolerance),
            "detail": detail}


def _hard(check_id: str, value: float, tolerance: float, detail: str) -> dict:
    return _row(check_id, "pass" if value <= tolerance else "fail", value, tolerance, detail)


def _is_window(case: Case) -> bool:
    """Real blocks each representing only themselves (the 1.2 window exception): the identity relaxes to <= D_y/3."""
    per = case.ts.periods
    return bool((per["rep_kind"] == "full_block").all() and (case.w == 1.0).all())


def weights_check(case: Case) -> dict:
    """sum w = D_y/3; w >= 1; forced w = 1 exactly; w_p = sum of omega_j over block_map rows of p."""
    w, target = np.asarray(case.w, float), days_in_year(case.model_year) / 3
    total = max(w.sum() - target, 0.0) if _is_window(case) else abs(w.sum() - target)
    floor = max(1.0 - w.min(), 0.0)
    forced = np.asarray(case.ts.periods["rep_kind"] == "forced")
    forced_dev = float(np.abs(w[forced] - 1.0).max(initial=0.0))
    fraction = case.block_map.groupby("period_id")["weight_fraction"].sum().reindex(list(case.periods)).fillna(0.0).to_numpy()
    recomputed = float(np.abs(w - fraction).max())
    worst = max(total, floor, forced_dev, recomputed)
    return _hard("ts.weights", worst, TOL_WEIGHT, f"identity {total:.3g}, floor {floor:.3g}, forced w != 1: {forced_dev:.3g}, "
                 f"w vs block_map {recomputed:.3g}")


def assignment_check(case: Case) -> dict:
    """Every block mapped once to an existing period; each representative block (so each forced block) maps to its own
    period; the remainder block is not on a forced period. Value = number of violations."""
    bm, pids = case.block_map, list(case.periods)
    n = len(bm)
    bad = int(bm["block_j"].duplicated().sum()) + int((np.sort(bm["block_j"].to_numpy()) != np.arange(1, n + 1)).any())
    bad += int((~bm["period_id"].isin(pids)).sum())
    by_block = bm.drop_duplicates("block_j").set_index("block_j")["period_id"]
    reps = case.ts.rep_block + 1
    bad += sum(1 for p, j in zip(pids, reps) if by_block.get(int(j)) != p)
    forced = set(case.ts.periods.loc[case.ts.periods["rep_kind"] == "forced", "period_id"])
    bad += int((bm["period_id"].isin(forced) & (bm["hours"] < 72)).sum())
    return _hard("ts.assignment", bad, 0, f"{bad} violations over {n} blocks")


def _expected(case: Case, src: Source, fleet: Fleet) -> dict[str, np.ndarray]:
    """Period data recomputed from the source tables: pre-rescale copy of each representative block times s_q (then clipped)."""
    pre = copy_blocks(src, case.ts.rep_block)
    s = case.ts.rescale.set_index("series")["s_q"] if case.ts.rescale is not None else {}
    free = ~(case.ts.periods["rep_kind"] == "forced").to_numpy()
    scale = lambda kind, ids: np.array([s.get(f"{kind}:{i}", 1.0) for i in ids])            # noqa: E731
    demand = pre.demand.copy()
    demand[:, free] = pre.demand[:, free] * scale("load", src.zones)[:, None, None]
    avail = pre.avail.copy()
    vre = [src.avail_ids.index(r) for r in fleet.vre_ids]
    avail[np.ix_(vre, free)] = np.minimum(1.0, pre.avail[np.ix_(vre, free)] * scale("vre", fleet.vre_ids)[:, None, None])
    avail[avail < AVAIL_ZERO_BELOW] = 0.0
    phi = pre.phi.copy()
    phi[:, free] = pre.phi[:, free] * scale("fuel", src.hubs)[:, None, None]
    return {"demand": demand, "avail": avail, "phi": phi[:, :, ::DAY_H]}


def _worst(got: np.ndarray, want: np.ndarray) -> float:
    return float((np.abs(got - want) / np.maximum(1.0, np.abs(want))).max(initial=0.0))


def fuel_factors(case: Case, hubs: tuple[str, ...]) -> np.ndarray:
    """(K,) factor from each hub's price dollar year to the case's base year."""
    deflator = read_deflator(case.tables, case.base_dollar_year)
    years = case.tables["fuel_prices_meta"].set_index("fuel_hub")["dollar_year"] if hubs else {}
    return np.array([econ.deflator_factor(int(years[h]), deflator) for h in hubs])


def data_copy_check(case: Case) -> dict:
    """Every period's D, A, phi equal the source representative block (times s_q on non-forced periods, then clipped)."""
    src, fleet = read_source(case.tables, days_in_year(case.model_year), list(case.zones)), read_fleet(case.tables)
    want = _expected(case, src, fleet)
    gen_rows = [list(case.gen.ids).index(r) for r in src.avail_ids]
    factor = fuel_factors(case, src.hubs)
    got_phi = np.array([case.phi[h][:, ::DAY_H] for h in src.hubs]).reshape(len(src.hubs), len(case.periods), DAILY)
    worst = {"demand": _worst(case.demand, want["demand"]),
             "availability": _worst(case.gen.avail[gen_rows], want["avail"]),
             "phi": _worst(got_phi, want["phi"] * factor[:, None, None])}
    return _hard("ts.data_copy", max(worst.values()), TOL_COPY, ", ".join(f"{k} {v:.3g}" for k, v in worst.items()))


def fit_check(case: Case) -> dict:
    """Warn-only fit thresholds (formulation 8.13)."""
    fit, rescale = case.ts.fit, case.ts.rescale
    system = fit[fit["series"] == "system_net_load"].set_index("metric")["value"]
    worst = {"dc_w1_rel": system.get("dc_w1_rel", 0.0), "energy_err_pre": fit.loc[fit["metric"] == "energy_err_pre", "value"].abs().max(),
             "corr_max_abs": fit.loc[fit["metric"] == "corr_max_abs", "value"].abs().max()}
    over = [f"{k} {v:.3g} > {FIT_LIMITS[k]}" for k, v in worst.items() if v > FIT_LIMITS[k]]
    over += [f"|s_q - 1| {abs(r.s_q - 1):.3g} for {r.series}" for r in rescale.itertuples() if abs(r.s_q - 1) > FIT_SCALE]
    over += [f"clipping residual {r.residual_rel:.3g} of {r.series}" for r in rescale.itertuples() if r.residual_rel > FIT_RESIDUAL]
    return _row("ts.fit", "warn" if over else "pass", len(over), 0, "; ".join(over) or "within warn thresholds")


def _system_nl(demand: np.ndarray, avail: np.ndarray, k0: np.ndarray) -> np.ndarray:
    """(P, 72) system net load from period demand (Z, P, 72) and VRE availability (R_vre, P, 72)."""
    return demand.sum(axis=0) - np.tensordot(k0, avail, axes=(0, 0))


@dataclass(frozen=True)
class _Pick:
    """The audit's own 7.1.3a result (amendment 3 item 4): H, L*, k, chosen blocks (0-based, greedy order), coverage."""
    hours: int
    l_star: float
    k: int
    blocks: tuple[int, ...]
    coverage: float

    @property
    def k_eff(self) -> int:
        return len(self.blocks)


def _audit_select(nl: np.ndarray, forced: set[int], hours: int, k: int) -> _Pick:
    """7.1.3a steps 1-5 written independently of `capex.ts.shoulder.select` (F-0.7 amendment 3 item 4): plain Python sort of
    (-NL, j, h) over all full-block hours, then the greedy rule by (-c_j, -max_h NL_j, j)."""
    n_blocks, n_h = nl.shape
    if hours > n_blocks * n_h:
        raise ValueError(f"ts.shoulder.hours = {hours} exceeds {n_blocks * n_h} full-block hours")
    ranked = sorted(((-float(nl[j, h]), j, h) for j in range(n_blocks) for h in range(n_h)))[:hours]
    c: dict[int, int] = {}
    for _, j, _h in ranked:
        c[j] = c.get(j, 0) + 1
    peak = {j: max(float(x) for x in nl[j]) for j in c}
    pool = [(-c[j], -peak[j], j) for j in c if j not in forced]
    chosen = tuple(j for _, _, j in sorted(pool)[:k])
    covered = sum(n for j, n in c.items() if j in forced or j in chosen)
    return _Pick(hours, -ranked[-1][0], k, chosen, covered / hours)


def shoulder_checks(case: Case) -> list[dict]:
    """`ts.shoulder` (7.1.3a, 8.13): recompute T*, c_j, the greedy list, k_eff and coverage from the source case; the periods
    with reason `shoulder` must be exactly that list, forced, w = 1, mapped only to themselves in `block_map`, and carry the
    source block's system net load unscaled. The selection is the audit's own code (`_audit_select`, F-0.7 amendment 3 item 4),
    never the production `capex.ts.shoulder.select`. Value = number of violations. Info `ts.shoulder_short` when k_eff < k."""
    cfg, per = case.ts.config, case.ts.periods
    src, fleet = read_source(case.tables, days_in_year(case.model_year), list(case.zones)), read_fleet(case.tables)
    reasons = per["forced_reason"].fillna("").astype(str).to_numpy()
    is_sh = reasons == shoulder_mod.REASON
    other = {int(j) for j, r in zip(case.ts.rep_block, reasons) if r and r != shoulder_mod.REASON}
    sh = _audit_select(shoulder_mod.system_net_load(src, fleet), other, cfg.shoulder_hours, cfg.shoulder_k)
    got = sorted(int(j) for j in case.ts.rep_block[is_sh])
    bad = int(got != sorted(sh.blocks))
    pids = np.asarray(list(case.periods))[is_sh]
    w = np.asarray(case.w, float)[is_sh]
    bad += int((np.abs(w - 1.0) > TOL_WEIGHT).sum()) + int((per["rep_kind"].to_numpy()[is_sh] != "forced").sum())
    bm = case.block_map
    bad += sum(list(bm.loc[bm["period_id"] == p, "block_j"]) != [int(j) + 1] for p, j in zip(pids, case.ts.rep_block[is_sh]))
    vre = [list(case.gen.ids).index(r) for r in fleet.vre_ids]
    p_idx = np.flatnonzero(is_sh)
    pre = copy_blocks(src, case.ts.rep_block[p_idx])
    want_av = pre.avail[[src.avail_ids.index(r) for r in fleet.vre_ids]]
    want_av = np.where(want_av < AVAIL_ZERO_BELOW, 0.0, want_av)
    want = _system_nl(pre.demand, want_av, fleet.vre_k0)
    have = _system_nl(case.demand[:, p_idx], case.gen.avail[vre][:, p_idx], fleet.vre_k0)
    data_dev = _worst(have, want)
    bad += int(data_dev > TOL_COPY)
    meta = case.ts.meta.get("shoulder", {})
    cov_dev = abs(float(meta.get("coverage", np.nan)) - sh.coverage)
    bad += int(not cov_dev <= TOL_COPY)
    rows = [_hard("ts.shoulder", bad, 0, f"{bad} violations: shoulder blocks {[j + 1 for j in got]} vs recomputed "
                  f"{sorted(j + 1 for j in sh.blocks)}, H {sh.hours}, L* {sh.l_star:.6g}, k {sh.k}, k_eff {sh.k_eff}, "
                  f"coverage {sh.coverage:.6g} (|diff| {cov_dev:.3g}), net-load copy {data_dev:.3g}")]
    if sh.k_eff < sh.k:
        rows.append(_row(shoulder_mod.SHORT, "pass", sh.k_eff, sh.k, f"info: k_eff = {sh.k_eff} < k = {sh.k} "
                         "(fewer unforced blocks hold top-H net-load hours)"))
    return rows


def ts_checks(sv: Solved) -> list[dict]:
    """The F-0.5 `ts` health family for a case carrying an aggregation record (+ `ts.shoulder` with k > 0, F-0.7)."""
    case = sv.case.unpooled          # the aggregation runs on the unpooled data (formulation 7.3.16 A.8)
    checks = [weights_check(case), assignment_check(case), data_copy_check(case)]
    if case.ts.config.shoulder_k > 0:
        checks += shoulder_checks(case)
    return checks + [fit_check(case)] if case.ts.fit is not None else checks
