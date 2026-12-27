"""Solver adapters. Every adapter returns duals in the canonical convention of formulation 1.3:
y_i = dZ*/db_i for rows, s_j = c_j - sum_i a_ij y_i for columns (all in scaled units of the LP it was given)."""
from __future__ import annotations

import re
import tempfile
import time
from enum import StrEnum
from dataclasses import dataclass, field, replace
from importlib.metadata import version
from pathlib import Path
from typing import Protocol

import numpy as np
import scipy.optimize as spo
import scipy.sparse as sp

from .errors import ModelError
from .model import LP
from .warm import Fitted, WarmSource, cold_record, highs_basis, prepare

DEFAULT_HIGHS_OPTIONS: dict = {
    "solver": "simplex", "simplex_strategy": 1, "presolve": "on", "run_crossover": "on", "parallel": "off",
    "threads": 1, "random_seed": 0, "primal_feasibility_tolerance": 1e-9, "dual_feasibility_tolerance": 1e-9,
}


class SolverError(RuntimeError):
    """Raised when a solve does not end optimal."""


ON_OFF_OPTIONS = ("presolve", "run_crossover", "parallel")


def normalize_options(options: dict) -> dict:
    """HiGHS takes "on"/"off" strings for these keys; YAML reads unquoted `off`/`on` as booleans, which HiGHS rejects
    (kError) and then silently keeps its own default "choose" (G7-1 finding, DECISIONS 103). Map booleans to the strings."""
    return {k: (("on" if v else "off") if k in ON_OFF_OPTIONS and isinstance(v, bool) else v) for k, v in options.items()}


def _set_option(h, key: str, value) -> None:
    """Set one HiGHS option; a rejected option is an error, never a silent fallback to the HiGHS default."""
    import highspy
    if h.setOptionValue(key, value) == highspy.HighsStatus.kError:
        raise SolverError(f"HiGHS rejected option {key}={value!r}")


class SolveStatus(StrEnum):
    """Adapter-independent solve status (formulation 7.4a.7 status map). Values are the strings written to run.json."""
    OPTIMAL = "Optimal"
    INFEASIBLE = "Infeasible"
    UNBOUNDED = "Unbounded"
    UNBOUNDED_OR_INFEASIBLE = "Primal infeasible or unbounded"
    OTHER = "Other"


@dataclass(frozen=True)
class Solution:
    x: np.ndarray
    row_dual: np.ndarray
    col_dual: np.ndarray
    row_activity: np.ndarray
    objective: float
    status: SolveStatus
    iterations: int
    basis_valid: bool
    crossover_ran: bool
    solver_name: str
    solver_version: str
    options: dict = field(default_factory=dict)
    solve_time_s: float = 0.0
    objective_gap: float | None = None              # solver's own relative primal-dual objective gap (C1); None = adapter exposes none
    max_primal_infeasibility: float | None = None   # solver-reported, scaled LP units; None = not exposed
    max_dual_infeasibility: float | None = None
    integrality: tuple[int, ...] = ()               # integrality vector the model held at the solve (empty = all continuous, L1)
    simplex_iterations: int = 0                     # performance record (formulation 8 hook 15); `iterations` = simplex + ipm
    ipm_iterations: int = 0
    crossover_iterations: int = 0
    presolve_s: float | None = None                 # from the HiGHS log where it reports them, else None
    crossover_s: float | None = None
    basis: object | None = field(default=None, repr=False, compare=False)   # HiGHS basis when valid (build-range warm start)
    warm: dict | None = None                        # warm-start record (7.3.16 D.2 item 6); None = no warm start asked

    @property
    def optimal(self) -> bool:
        return self.status is SolveStatus.OPTIMAL


def require_linear(lp: LP) -> None:
    """L1 (DECISIONS 77): an integer or binary column anywhere is a ModelError, raised before the solve."""
    integrality = getattr(lp, "integrality", None)       # solvers are also handed bare LP-like objects (adapter smoke tests)
    if integrality is not None and np.any(np.asarray(integrality) != 0):
        raise ModelError(f"L1: {int(np.count_nonzero(integrality))} integer/binary column(s); capacity expansion is an LP")


class Solver(Protocol):
    name: str

    def solve(self, lp: LP) -> Solution:
        ...


def _highs_status_map() -> dict:
    import highspy
    model_status = highspy.HighsModelStatus
    return {model_status.kOptimal: SolveStatus.OPTIMAL, model_status.kInfeasible: SolveStatus.INFEASIBLE,
            model_status.kUnbounded: SolveStatus.UNBOUNDED,
            model_status.kUnboundedOrInfeasible: SolveStatus.UNBOUNDED_OR_INFEASIBLE}


HIGHS_STATUS = _highs_status_map()
SCIPY_STATUS = {0: SolveStatus.OPTIMAL, 2: SolveStatus.INFEASIBLE, 3: SolveStatus.UNBOUNDED}    # linprog `status`


def scipy_status(res: spo.OptimizeResult) -> SolveStatus:
    """linprog folds HiGHS 'unbounded or infeasible' into status 4 (with numerical trouble); its message tells them apart."""
    if res.status == 4 and "unbounded or infeasible" in res.message:
        return SolveStatus.UNBOUNDED_OR_INFEASIBLE
    return SCIPY_STATUS.get(res.status, SolveStatus.OTHER)


_PRESOLVE_PASS = re.compile(r"^\d+ rows, \d+ cols, \d+ nonzeros (\d+)s$", re.M)
_IPM_ITERATION = re.compile(r"^\s+\d+\*?(?:\s+\S+){5}\s+([\d.]+)$", re.M)
_IPX_RUNTIME = re.compile(r"^\s+Runtime:\s+([\d.]+)s$", re.M)
_HIPO_BANNER = "Running HiPO"


def presolve_seconds(log: str) -> float | None:
    """Time of the last presolve pass line (whole seconds, the log's resolution); None when the log shows no presolve."""
    head, found, _ = log.partition("Presolve reductions:")
    passes = _PRESOLVE_PASS.findall(head)
    return float(passes[-1]) if found and passes else None


def crossover_seconds(log: str) -> float | None:
    """IPX runtime minus the time of its last interior-point iteration; None when the log shows no crossover, and None
    under HiPO (`solver: hipo`): there IPX runs the crossover only, its interior-point iterations are HiPO's and are timed
    on HiPO's own clock, so the log holds no IPX iteration time to subtract."""
    ipm, found, rest = log.partition("Running crossover")
    if _HIPO_BANNER in ipm:
        return None
    runtime, iterations = _IPX_RUNTIME.search(rest), _IPM_ITERATION.findall(ipm)
    return round(float(runtime[1]) - float(iterations[-1]), 3) if found and runtime and iterations else None


class HighsSolver:
    """HiGHS via highspy, dual simplex by default (a basic solution is required by the price-setter)."""
    name = "highs"

    def __init__(self, options: dict | None = None, warm: WarmSource | None = None) -> None:
        self.options = normalize_options({**DEFAULT_HIGHS_OPTIONS, **(options or {})})
        self.warm = warm

    def solve(self, lp: LP) -> Solution:
        require_linear(lp)
        return self._run(lp) if self.warm is None else self._solve_warm(lp, self.warm)

    def _solve_warm(self, lp: LP, source: WarmSource) -> Solution:
        """Solve from the stored basis, or cold when that fails for any reason (7.3.16 D.2 items 3, 5). `solve_time_s` is the
        whole route: reading and fitting the basis and a warm solve that was thrown away included."""
        t0 = time.perf_counter()
        fitted, record = prepare(source, lp)
        spent = time.perf_counter() - t0
        if fitted is not None:
            try:
                sol = self._run(lp, fitted)
                record |= {"used": sol.optimal, "fallback": None if sol.optimal else f"warm solve ended {sol.status}"}
                spent += sol.solve_time_s
            except SolverError as exc:
                record |= {"fallback": str(exc)}
        if not record["used"]:
            sol = self._run(lp)
            spent += sol.solve_time_s
        return replace(sol, solve_time_s=spent, warm=record | {"simplex_iterations": sol.simplex_iterations})

    def _run(self, lp: LP, start: Fitted | None = None) -> Solution:
        """One HiGHS run on the case options, from the basis `start` when given; a rejected basis is a SolverError."""
        import highspy
        model = _highs_lp(lp)
        h = highspy.Highs()
        with tempfile.TemporaryDirectory() as tmp:
            log_path = Path(tmp) / "highs.log"
            for key, value in {"output_flag": True, "log_to_console": False, "log_file": str(log_path), **self.options}.items():
                _set_option(h, key, value)
            h.passModel(model)
            t0 = time.perf_counter()
            if start is not None and h.setBasis(highs_basis(start.col_status, start.row_status)) == highspy.HighsStatus.kError:
                raise SolverError("HiGHS rejected the basis")
            h.run()
            elapsed = time.perf_counter() - t0
            h.setOptionValue("log_file", "")
            log = log_path.read_text() if log_path.exists() else ""
        info, sol = h.getInfo(), h.getSolution()
        status = HIGHS_STATUS.get(h.getModelStatus(), SolveStatus.OTHER)
        basis_valid = info.basis_validity == highspy.BasisValidity.kBasisValidityValid
        return Solution(
            x=np.array(sol.col_value), row_dual=np.array(sol.row_dual), col_dual=np.array(sol.col_dual),
            row_activity=np.array(sol.row_value), objective=float(info.objective_function_value), status=status,
            iterations=int(info.simplex_iteration_count + info.ipm_iteration_count),
            basis_valid=basis_valid,
            crossover_ran=info.crossover_iteration_count > 0, solver_name=self.name, solver_version=h.version(),
            options=dict(self.options), solve_time_s=elapsed, objective_gap=float(info.primal_dual_objective_error),
            max_primal_infeasibility=float(info.max_primal_infeasibility),
            max_dual_infeasibility=float(info.max_dual_infeasibility),
            integrality=tuple(int(v) for v in h.getLp().integrality_),
            simplex_iterations=int(info.simplex_iteration_count), ipm_iterations=int(info.ipm_iteration_count),
            crossover_iterations=int(info.crossover_iteration_count), presolve_s=presolve_seconds(log),
            crossover_s=crossover_seconds(log), basis=h.getBasis() if basis_valid else None)

    def extremes(self, lp: LP, objectives: list[np.ndarray], basis: object | None, time_limit_s: float) -> list[Extreme]:
        """Solve `lp` once per objective vector in turn on one HiGHS instance (formulation 3.1 build ranges, F-0.7 amdt).
        With `basis` (the main solve's, extended by one basic row per row `lp` has beyond it) every solve warm-starts
        by primal simplex from the previous optimal basis, presolve off; without it each runs on the case options.
        Each solve is capped at `time_limit_s`; a capped solve ends `Other`."""
        import highspy
        require_linear(lp)
        h = highspy.Highs()
        options = {**self.options, "time_limit": float(time_limit_s)}
        if basis is not None:
            options.update(solver="simplex", simplex_strategy=4, presolve="off")
        for key, value in {"output_flag": False, **options}.items():
            _set_option(h, key, value)
        h.passModel(_highs_lp(replace(lp, c=np.zeros(lp.n_cols))))
        if basis is not None:
            warm = highspy.HighsBasis()
            warm.col_status = list(basis.col_status)
            warm.row_status = list(basis.row_status) + [highspy.HighsBasisStatus.kBasic] * (lp.n_rows - len(basis.row_status))
            warm.valid = True
            if h.setBasis(warm) != highspy.HighsStatus.kOk:
                raise SolverError("build range: the main basis does not fit the capped LP")
        out, prev = [], np.zeros(lp.n_cols)
        for c in objectives:
            changed = np.flatnonzero(c != prev).astype(np.int32)
            h.changeColsCost(len(changed), changed, c[changed])
            prev = c
            t0 = time.perf_counter()
            h.run()
            elapsed = time.perf_counter() - t0
            status = HIGHS_STATUS.get(h.getModelStatus(), SolveStatus.OTHER)
            value = float(h.getInfo().objective_function_value) if status is SolveStatus.OPTIMAL else np.nan
            out.append(Extreme(value, status, elapsed, h.getModelStatus() == highspy.HighsModelStatus.kTimeLimit))
        return out


@dataclass(frozen=True)
class Extreme:
    """One auxiliary build-range solve: objective value (scaled LP units; NaN unless optimal), status, seconds, capped."""
    objective: float
    status: SolveStatus
    seconds: float
    time_limit: bool


def _highs_lp(lp: LP):
    import highspy
    inf = highspy.kHighsInf
    model = highspy.HighsLp()
    model.num_col_, model.num_row_ = lp.n_cols, lp.n_rows
    model.col_cost_ = lp.c
    model.col_lower_, model.col_upper_ = np.nan_to_num(lp.col_lo, neginf=-inf), np.nan_to_num(lp.col_hi, posinf=inf)
    model.row_lower_, model.row_upper_ = np.nan_to_num(lp.row_lo, neginf=-inf), np.nan_to_num(lp.row_hi, posinf=inf)
    csc = sp.csc_matrix(lp.a)
    model.a_matrix_.format_ = highspy.MatrixFormat.kColwise
    model.a_matrix_.start_, model.a_matrix_.index_, model.a_matrix_.value_ = csc.indptr, csc.indices, csc.data
    return model


class ScipyHighsSolver:
    """Independent route: scipy.optimize.linprog(method='highs-ds'); marginals already follow the convention."""
    name = "scipy-highs-ds"

    def __init__(self, warm: WarmSource | None = None) -> None:
        self.warm = warm

    def solve(self, lp: LP) -> Solution:
        """linprog takes no basis: a warm start that was asked for is only recorded (7.3.16 D.2 item 3)."""
        sol = self._run(lp)
        return sol if self.warm is None else replace(sol, warm=cold_record(lp, "adapter", sol.simplex_iterations))

    def _run(self, lp: LP) -> Solution:
        require_linear(lp)
        a = lp.a.tocsr()
        eq = lp.row_lo == lp.row_hi
        le = ~eq & np.isfinite(lp.row_hi)
        ge = ~eq & np.isfinite(lp.row_lo)
        a_ub = sp.vstack([a[le], -a[ge]]).tocsr()
        b_ub = np.concatenate([lp.row_hi[le], -lp.row_lo[ge]])
        t0 = time.perf_counter()
        res = spo.linprog(lp.c, A_ub=a_ub, b_ub=b_ub, A_eq=a[eq], b_eq=lp.row_lo[eq],
                          bounds=np.column_stack([lp.col_lo, lp.col_hi]), method="highs-ds")
        elapsed = time.perf_counter() - t0
        status = scipy_status(res)
        if status is not SolveStatus.OPTIMAL:
            nan_rows, nan_cols = np.full(lp.n_rows, np.nan), np.full(lp.n_cols, np.nan)
            return Solution(
                x=nan_cols, row_dual=nan_rows, col_dual=nan_cols, row_activity=nan_rows, objective=np.nan,
                status=status, iterations=int(res.nit), basis_valid=False, crossover_ran=False,
                solver_name=self.name, solver_version=version("scipy"), options={"method": "highs-ds"},
                solve_time_s=elapsed, simplex_iterations=int(res.nit))
        row_dual = np.zeros(lp.n_rows)
        row_dual[eq] = res.eqlin.marginals
        row_dual[le] = res.ineqlin.marginals[:le.sum()]
        row_dual[ge] += -res.ineqlin.marginals[le.sum():]
        return Solution(
            x=res.x, row_dual=row_dual, col_dual=res.lower.marginals + res.upper.marginals,
            row_activity=a @ res.x, objective=float(res.fun), status=status, iterations=int(res.nit),
            basis_valid=True, crossover_ran=False, solver_name=self.name, solver_version=version("scipy"),
            options={"method": "highs-ds"}, solve_time_s=elapsed,
            simplex_iterations=int(res.nit))


def make_solver(config: dict, warm: WarmSource | None = None) -> Solver:
    """Adapter factory from the case's `solver:` map (name, options); `warm`: the stored basis to start from."""
    name = config.get("name", "highs")
    if name == "highs":
        return HighsSolver(config.get("options"), warm)
    if name == "scipy":
        return ScipyHighsSolver(warm)
    raise ValueError(f"unknown solver '{name}'")
