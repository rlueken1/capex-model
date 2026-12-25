"""Foresight modes `my.foresight = myopic | rolling` (formulation 7.0.11): a chain of Gate 7 LPs over year windows.

Each window is the multi-year LP of `lp.build_lp` on the window's years, truncated at the window end and discounted to
the case base year, with the vintages decided by earlier windows as fixed cost-0 build columns. The three mutation points
of item 10 are `cost_horizon` (M30), `sunk_cost` (M31) and `fixed_after` (M32)."""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, replace

import numpy as np

from .. import perf, prm, run
from ..audit.fingerprint import run_fingerprint
from ..audit.report import HealthReport, health_report
from ..audit.solved import Solved
from ..config import Scaling
from ..data import Case, DataError
from ..solver import DEFAULT_HIGHS_OPTIONS
from .audit import evaluation_report
from .config import MyConfig
from .data import BUILD_BLOCKS, Builds, MultiYear, annuity_pv

# item 6: UCAP deficit that stops a window, MW: the LP's own primal feasibility tolerance over the power scale k_P
TOL_STOP_MW = DEFAULT_HIGHS_OPTIONS["primal_feasibility_tolerance"] / Scaling().k_p


@dataclass(frozen=True)
class Window:
    """Window j of item 1: positions `first..last` of the case's model years."""
    index: int                    # j = 1..J*
    first: int
    last: int
    years: tuple[int, ...]        # W_j
    final: bool                   # j = J*: holds y_N, every vintage of it is decided


@dataclass(frozen=True)
class WindowRun:
    window: Window
    solved: Solved
    health: HealthReport
    fingerprint: str
    stages: perf.Stages
    decided: tuple[int, ...]      # the vintages fixed after this window


@dataclass(frozen=True)
class Infeasible:
    """A window stopped by the `my.window_feasible` precheck (item 6)."""
    window: Window
    year: int
    deficit_mw: float


@dataclass(frozen=True)
class Chain:
    case: Case
    windows: tuple[WindowRun, ...]
    xhat: dict[str, np.ndarray]                 # (resources, case vintages) decided builds; NaN where not decided
    input_fingerprint: str
    deficits: tuple[float, ...]                 # UCAP deficit of every prechecked window, MW (<= 0: feasible)
    stopped: Infeasible | None = None
    pf: tuple[Solved, HealthReport] | None = None            # perfect-foresight LP (my.regret = on, J* > 1)
    evaluation: tuple[Solved, HealthReport] | None = None    # evaluation LP (my.regret = on, J* > 1)

    @property
    def single(self) -> bool:
        """One window: the perfect-foresight LP itself (item 11)."""
        return len(self.windows) == 1 and self.windows[0].window.first == 0 and self.windows[0].window.final


def windows(cfg: MyConfig) -> list[Window]:
    """J* = max(1, N - k + 1) windows of k model years; the last one reaches y_N (item 1)."""
    n, k = len(cfg.years), cfg.window
    count = max(1, n - k + 1)
    return [Window(j + 1, j, min(j + k, n) - 1, cfg.years[j:min(j + k, n)], j + 1 == count) for j in range(count)]


def decided_years(window: Window) -> tuple[int, ...]:
    """D_j: the first year of the window, or the whole last window (item 1)."""
    return window.years if window.final else window.years[:1]


def fixed_after(window: Window) -> tuple[int, ...]:
    """The vintages fixed at x^ for the later windows: the decided set (item 2; mutation point M32)."""
    return decided_years(window)


def cost_horizon(cfg: MyConfig, window: Window) -> float:
    """T_end of the window's build coefficients: the end of the last span the window holds, or the case horizon in the
    last window (item 2c-d; mutation point M30)."""
    if window.final:
        return _horizon_end(cfg)
    return cfg.years[window.last + 1] - 1


def sunk_cost(cost: np.ndarray, fixed: np.ndarray) -> np.ndarray:
    """Objective coefficient 0 on the fixed columns: their cost enters the chain total, not the LP (item 2e; M31)."""
    return np.where(fixed, 0.0, cost)


def _horizon_end(cfg: MyConfig) -> float:
    return np.inf if cfg.eoh == "perpetuity" else cfg.years[-1] + cfg.tail - 1


def window_config(cfg: MyConfig, window: Window) -> MyConfig:
    """The window's years with the case span of its last year; `truncate` before the last window (item 2b-c)."""
    if window.final:
        return replace(cfg, years=window.years)
    return replace(cfg, years=window.years, tail=cfg.years[window.last + 1] - cfg.years[window.last], eoh="truncate")


def _axis(my: MultiYear, window: Window, xhat: dict[str, np.ndarray]) -> tuple[int, ...]:
    """Vintage axis of a window: the decided vintages with a candidate alive in some window year, then the window years."""
    years = slice(window.first, window.last + 1)
    alive = np.zeros(len(my.vintages), bool)
    for name in BUILD_BLOCKS:
        b = my.builds[name]
        alive |= (b.survival[:, :, years].any(axis=2) & ~np.isnan(xhat[name])).any(axis=0)
    return tuple(v for v, a in zip(my.vintages, alive) if a or v in window.years)


def _window_builds(my: MultiYear, window: Window, axis: tuple[int, ...], xhat: np.ndarray, b: Builds) -> Builds:
    """One build family on the window: free vintages at the window coefficient c^(j), fixed vintages at x^ and cost 0."""
    pos = [my.vintages.index(v) for v in axis]
    years = slice(window.first, window.last + 1)
    survival, omega, t_end = b.survival[:, pos, years], my.omega[years], cost_horizon(my.cfg, window)
    fixed = ~np.isnan(xhat[:, pos])
    present = np.array([v in window.years for v in axis])[None, :] | (fixed & survival.any(axis=2))
    pva, omega_life = np.zeros(fixed.shape), np.zeros(fixed.shape)
    for i, j in zip(*np.nonzero(b.candidate[:, None] & present)):
        omega_life[i, j] = sum(o for o, s in zip(omega, survival[i, j]) if s)
        pva[i, j] = annuity_pv(my.cfg, axis[j], b.life_econ[i], t_end, my.base_year, bool(survival[i, j, -1]))
    cost = sunk_cost(np.where(fixed, b.cost[:, pos], b.ann[:, pos] * pva + b.fom[:, pos] * omega_life), fixed)
    return replace(b, xmax=np.where(fixed, xhat[:, pos], b.xmax[:, pos]), ann=b.ann[:, pos], fom=b.fom[:, pos],
                   pva=np.where(fixed, 0.0, pva), omega_life=omega_life, cost=cost, survival=survival, k0=b.k0[:, years],
                   present=present, fixed=fixed, sunk=fixed)


def _year_cases(my: MultiYear, positions: range, builds: dict[str, Builds]) -> tuple[Case, ...]:
    """The single-year cases of the given model years with the build limits of `builds` (fixed columns: x^)."""
    out = []
    for k, pos in enumerate(positions):
        limit = {n: np.where(b.survival[:, :, k], b.xmax, 0.0).sum(axis=1) for n, b in builds.items()}
        year = my.cases[pos]
        out.append(replace(year, gen=replace(year.gen, xmax=limit["x"]),
                           storage=replace(year.storage, xp_max=limit["xP"], xe_max=limit["xE"])))
    return tuple(out)


def window_case(case: Case, window: Window, xhat: dict[str, np.ndarray]) -> Case:
    """The case of LP_j (item 2): years W_j, case discount base, window horizon end, decided vintages fixed."""
    my = case.my
    cfg = window_config(my.cfg, window)
    axis = _axis(my, window, xhat)
    builds = {n: _window_builds(my, window, axis, xhat[n], my.builds[n]) for n in BUILD_BLOCKS}
    positions = range(window.first, window.last + 1)
    cases = _year_cases(my, positions, builds)
    z0 = float(sum(my.omega[p] * (c.gen.fom0.sum() + c.storage.fom0.sum()) for p, c in zip(positions, cases)))
    record = replace(my, cfg=cfg, spans=my.spans[window.first:window.last + 1], omega=my.omega[window.first:window.last + 1],
                     cases=cases, builds=builds, z0=z0, vintages=axis)
    return replace(case, my=record, prm=cases[0].prm)


def evaluation_case(case: Case, xhat: dict[str, np.ndarray]) -> Case:
    """The perfect-foresight LP with every build column fixed at x^ and its case cost kept (item 4 ii)."""
    my = case.my
    builds = {}
    for name in BUILD_BLOCKS:
        b = my.builds[name]
        fixed = np.broadcast_to(b.candidate[:, None], b.xmax.shape)
        builds[name] = replace(b, xmax=np.where(fixed, xhat[name], b.xmax), fixed=fixed)
    cases = _year_cases(my, range(len(my.cfg.years)), builds)
    return replace(case, my=replace(my, cases=cases, builds=builds), prm=cases[0].prm)


def perfect_case(case: Case) -> Case:
    """The same case under perfect foresight (item 4 iii)."""
    return replace(case, my=replace(case.my, cfg=replace(case.my.cfg, foresight="perfect", window=None)))


def _deficit(wcase: Case) -> tuple[float, int]:
    """(largest UCAP deficit MW, its year) of the item 6 precheck on a window case; (-inf, first year) without ra.prm."""
    worst, year = -np.inf, wcase.my.cfg.years[0]
    for y, year_case in zip(wcase.my.cfg.years, wcase.my.cases):
        if year_case.prm is not None and prm.ucap_deficit(year_case, year_case.prm) > worst:
            worst, year = prm.ucap_deficit(year_case, year_case.prm), y
    return worst, year


def _fixed_vector(wcase: Case) -> list[tuple[str, str, int, str]]:
    """(resource_id, column, vintage, repr(x^)) of every fixed column, sorted (item 11)."""
    out = []
    for name in BUILD_BLOCKS:
        b = wcase.my.builds[name]
        out += [(b.ids[i], name, wcase.my.vintages[j], repr(float(b.xmax[i, j])))
                for i, j in zip(*np.nonzero(b.fixed & b.present & b.candidate[:, None]))]
    return sorted(out)


def _digest(*parts: object) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True, default=str).encode()).hexdigest()


def window_fingerprint(input_sha: str, window: Window, wcase: Case) -> str:
    """SHA-256 over the case inputs, the window index, W_j, T_end and the fixed vector (item 11)."""
    return _digest(input_sha, window.index, list(window.years), repr(_horizon_end(wcase.my.cfg)), _fixed_vector(wcase))


def chain_fingerprint(chain: Chain) -> str:
    """SHA-256 over the window fingerprints in order, then the PF and evaluation fingerprints when solved (item 11)."""
    extra = []
    if chain.pf is not None:
        extra = [_digest(chain.input_fingerprint, "pf"),
                 _digest(chain.input_fingerprint, "eval", _fixed_vector(chain.evaluation[0].case))]
    return _digest([w.fingerprint for w in chain.windows], extra)


def _decide(xhat: dict[str, np.ndarray], my: MultiYear, sv: Solved, years: tuple[int, ...]) -> dict[str, np.ndarray]:
    """x^ of the vintages decided by this window: the unscaled primal value clipped to [0, X^max] (item 2e)."""
    out = {}
    for name in BUILD_BLOCKS:
        b, values = my.builds[name], xhat[name].copy()
        for year in years:
            j, jw = my.vintages.index(year), sv.case.my.vintages.index(year)
            values[:, j] = np.clip(sv.var(name)[:, jw], 0.0, b.xmax[:, j]) + 0.0      # + 0.0: no negative zero
        out[name] = values
    return out


def _input_fingerprint(case: Case, sv: Solved) -> str:
    """The 8.10 hash of inputs and code alone (`run.json` `input_fingerprint`), on the whole case: every year's periods."""
    s = sv.lp.scaling
    return run_fingerprint(case, sv.sol, {"k_p": s.k_p, "k_c": s.k_c, "s_obj": s.s_obj}, valid=True).sha256


def _solve(case: Case) -> tuple[Solved, perf.Stages]:
    stages = perf.Stages()
    return run.solve_case(case, stages=stages), stages


def _regret_runs(chain: Chain) -> Chain:
    """The perfect-foresight and the evaluation LP (item 4 ii-iii); not solved for a single window (item 11)."""
    pf, _ = _solve(perfect_case(chain.case))
    evaluation, _ = _solve(evaluation_case(chain.case, chain.xhat))
    return replace(chain, pf=(pf, health_report(pf)), evaluation=(evaluation, evaluation_report(evaluation)))


def run_chain(case: Case) -> Chain:
    """Solve the windows in order, fixing the decided vintages after each (items 1-2), then the regret LPs (item 4)."""
    my = case.my
    xhat = {n: np.full(my.builds[n].xmax.shape, np.nan) for n in BUILD_BLOCKS}
    carried, runs, deficits, input_sha, stopped = xhat, [], [], "", None
    for window in windows(my.cfg):
        wcase = case if window.final and window.first == 0 else window_case(case, window, carried)
        deficit, year = _deficit(wcase)
        deficits.append(deficit)
        if deficit > TOL_STOP_MW:
            if not runs:        # nothing finished to report: the same stop as the load-time precheck
                raise DataError(f"prm.precheck: year {year} UCAP deficit {deficit:.6g} MW")
            stopped = Infeasible(window, year, deficit)
            break
        sv, stages = _solve(wcase)
        input_sha = input_sha or _input_fingerprint(case, sv)
        with stages.stage("audit"):
            health = health_report(sv)
        decided = decided_years(window)
        xhat, carried = _decide(xhat, my, sv, decided), _decide(carried, my, sv, fixed_after(window))
        runs.append(WindowRun(window, sv, health, window_fingerprint(input_sha, window, wcase), stages, decided))
    chain = Chain(case, tuple(runs), xhat, input_sha, tuple(deficits), stopped)
    return _regret_runs(chain) if my.cfg.regret and stopped is None and not chain.single else chain
