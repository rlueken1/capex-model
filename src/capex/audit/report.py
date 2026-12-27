"""Aggregates all audit hooks for one solve and runs the health checks (section 8, gate-1 section 3)."""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from .. import F06_FORMULATIONS, storage_link
from ..data import build_range_mode
from ..reserves import outputs as reserve_outputs
from . import conditioning as cond
from . import duals, economics
from . import reserves as reserve_audit
from .build_cert import BuildCert, build_certificates
from .build_range import BuildRange, build_ranges
from .duality import DualityReport, duality_report
from .link import TOL_DUAL_REL, LinkReport, link_report
from .loopsetter import alpha_residual, dcpf_price_setter
from .network import NetworkReport, network_report
from .pools import pool_checks
from .pricesetter import PriceSetter, price_setter
from .prm import NOTE, TOL_ZERO_PROFIT, PrmReport, prm_report
from .solved import Solved
from .ts import ts_checks


@dataclass(frozen=True)
class Audit:
    """Every hook output for one solve."""
    economics: duals.Economics
    balance_residual: np.ndarray
    duality: DualityReport
    conditioning: cond.Conditioning
    raw_duals: pd.DataFrame
    reduced_costs: pd.DataFrame
    binding: pd.DataFrame
    binding_bounds: pd.DataFrame
    objective: pd.DataFrame
    rents: pd.DataFrame
    storage: economics.StorageReport
    storage_rc_residual: float
    soc_residual: float
    curtail_unserved: dict[str, pd.DataFrame]
    price_setter: PriceSetter | None      # None when the solution has no valid basis
    network: NetworkReport | None = None  # dcpf only
    link: LinkReport | None = None        # linked storage only (storage.inter_period, formulation 7.2)
    build_cert: BuildCert | None = None   # F-0.6 cases only (formulation 3.1)
    build_range: BuildRange | None = None  # only with switch audit.build_range (formulation 3.1)
    prm: PrmReport | None = None           # ra.prm only (formulation 7.9)


def _setter(sv: Solved, eco: duals.Economics, net: NetworkReport | None) -> PriceSetter | None:
    if not sv.sol.basis_valid:
        return None
    return price_setter(sv, eco) if net is None else dcpf_price_setter(sv, eco, net)


def run_audit(sv: Solved, whole_lp: bool = True) -> Audit:
    """Every hook on the main solve; the build-range auxiliary LPs run last and read, never change, the rest.
    `whole_lp=False` (one year of a multi-year solve) leaves out certificates and ranges, which judge the whole LP."""
    audit = _main_audit(sv, whole_lp)
    ranges = whole_lp and build_range_mode(sv.case.switches.get("audit.build_range"))
    return replace(audit, build_range=build_ranges(sv)) if ranges else audit


def _main_audit(sv: Solved, certificates: bool) -> Audit:
    eco = duals.economic_duals(sv)
    net = network_report(sv, eco) if sv.case.dcpf else None
    link = storage_link.linking(sv.case)
    duality = duality_report(sv)
    rents, setter = economics.rent_table(sv, eco), _setter(sv, eco, net)
    return Audit(
        economics=eco, balance_residual=duals.balance_residuals(sv), duality=duality,
        conditioning=cond.conditioning_report(sv), raw_duals=duals.raw_duals(sv), reduced_costs=duals.reduced_costs(sv),
        binding=duals.binding_report(sv), binding_bounds=duals.binding_bounds(sv),
        objective=economics.objective_decomposition(sv), rents=rents,
        storage=economics.storage_report(sv, eco), storage_rc_residual=economics.storage_reduced_cost_residual(sv, eco),
        soc_residual=economics.soc_recompute_residual(sv),
        curtail_unserved=economics.curtailment_unserved(sv),
        price_setter=setter, network=net,
        link=link_report(sv, eco, link) if link else None,
        build_cert=build_certificates(sv, eco, duality) if certificates and sv.case.formulation_version in F06_FORMULATIONS else None,
        prm=prm_report(sv, eco, rents, setter.table if setter else None) if sv.case.prm else None)


def _check(check_id: str, family: str, value: float, tolerance: float, detail: str = "") -> dict:
    return {"check_id": check_id, "family": family, "status": "pass" if value <= tolerance else "fail",
            "value": float(value), "tolerance": float(tolerance), "detail": detail}


def _profile_check(sv: Solved, check_id: str, family: str, value: float, exact_tol: float, detail: str) -> dict:
    """A recomputation check whose thresholds follow the case's audit profile (formulation 3): `exact` pass <= exact_tol;
    `standard` warn > 1e-3, fail > 1e-1 (the section 6.2 `bal` pair). Key absent: bytes of F-0.3."""
    profile = sv.case.audit_profile
    if profile != "standard":
        return _check(check_id, family, value, exact_tol, detail + (f"; audit_profile={profile}" if profile else ""))
    warn, fail = cond.THRESHOLDS["bal_residual_mw"]
    status = "fail" if value > fail else "warn" if value > warn else "pass"
    return {"check_id": check_id, "family": family, "status": status, "value": float(value), "tolerance": float(warn),
            "detail": f"{detail}; audit_profile=standard warn>{warn:g} fail>{fail:g}"}


def _info(check_id: str, family: str, value: float, detail: str) -> dict:
    return {"check_id": check_id, "family": family, "status": "pass", "value": float(value), "tolerance": np.nan,
            "detail": detail}


def _decomposition_gap(sv: Solved, audit: Audit) -> float:
    total = audit.objective.loc[audit.objective["component"] == "total", "value_usd_yr"].iloc[0]
    reference = sv.sol.objective / (sv.lp.scaling.k_c * sv.lp.scaling.s_obj) + sv.z0
    return abs(total - reference) / max(abs(reference), 1.0)


def _price_setter_checks(sv: Solved, audit: Audit) -> list[dict]:
    ps = audit.price_setter
    if ps is None:
        return [{"check_id": "price_setter.basis", "family": "price_setter", "status": "fail", "value": np.nan,
                 "tolerance": np.nan, "detail": "no valid basis; price-setter skipped (section 4)"}]
    share = ps.summary.groupby("zone")["share_weighted_hours"].sum()
    link_detail = "link-hours with inconsistent price gap / bound / congestion rent"
    if sv.case.dcpf:
        link_detail = ("DC links only under dcpf (AC lines: see lmp.decomposition, dcpf.line_duals)"
                       if sv.case.links.is_dc.any() else "n/a under dcpf (see lmp.decomposition, dcpf.line_duals)")
    checks = [_check("price_setter.unexplained", "price_setter", ps.unexplained, 0, "UNEXPLAINED zone-hours"),
              _check("price_setter.link_inconsistent", "price_setter", ps.link_inconsistent, 0,
                     link_detail),
              _check("price_setter.shares_sum_to_one", "price_setter", float(np.abs(share - 1.0).max()), 1e-9)]
    if sv.case.dcpf:
        checks.append(_check("price_setter.loop_alpha", "price_setter", alpha_residual(ps),
                             sv.case.tolerances.loop_alpha, "max(|sum alpha - 1|, |pi - sum alpha c|) over CONGESTION_LOOP"))
        checks.append(_check("price_setter.loop_interval", "price_setter", ps.loop_interval, 0,
                             "storage rows conditional on solved v" if ps.storage_rows_used else ""))
    return checks


def _network_checks(sv: Solved, audit: Audit) -> list[dict]:
    """Formulation 7.4a.6: recomputations from case data (dcpf only)."""
    rep, tol = audit.network, sv.case.tolerances
    m = rep.metrics
    return [_profile_check(sv, "kvl.recompute", "network", m["kvl"], tol.kvl_residual_mw,
                           "max |f - b(theta_o - theta_e)| MW, case b, theta from output angles"),
            _profile_check(sv, "ptdf.recompute", "network", m["ptdf"], tol.kvl_residual_mw,
                           "max |f - f_rc| MW, f_rc from B_red theta = inj (case b, solved inj)"),
            _check("lmp.decomposition", "network", m["lmp"], tol.lmp_decomposition_usd_mwh,
                   "max |pi - (lambda - sum_l H mu)| $/MWh, H from case data"),
            _check("congestion_rent", "network", m["rent"], tol.congestion_rent_rel,
                   "max |sum pi (-inj) - sum mu f| / max(1, sum |pi inj|, sum |mu f|)"),
            _check("dcpf.line_duals", "network", m["line_duals"], tol.line_dual_usd_mwh,
                   "mu != 0 only at a rating, mu sgn f >= 0"),
            _check("dcpf.islands", "network", rep.island_violations, 0, rep.island_detail)]


def _rent_checks(sv: Solved, audit: Audit) -> list[dict]:
    rents, tol = audit.rents, sv.case.tolerances
    failed = rents.loc[~rents["zero_profit_ok"].astype(bool), "resource_id"].tolist()
    scale = np.maximum(1.0, np.maximum(rents["energy_revenue"].abs(), rents["variable_cost"].abs()))
    identity = float((rents["revenue_identity_residual"].abs() / scale).max())
    return [_check("zero_profit", "zero_profit", len(failed), 0, f"failing: {failed}" if failed else "all candidates ok"),
            _check("revenue_identity", "revenue_identity", identity, tol.revenue_identity_rel),
            _check("storage_reduced_costs", "zero_profit",
                   audit.storage_rc_residual / sv.lp.scaling.dual_factor, 1e-6,
                   "recomputed vs solver reduced costs of xP, xE (scaled units)")]


def _link_checks(sv: Solved, audit: Audit) -> list[dict]:
    """Formulation 8.13 `storage` family for linked storage; recompute and bounds follow `audit_profile` (MWh)."""
    rep = audit.link
    return [_profile_check(sv, "storage.link_recompute", "storage", rep.recompute, 1e-6,
                           "st_soc (non-cyclic), B_j incl. year closure and e^chr vs the chronological recursion from case data, MWh"),
            _profile_check(sv, "storage.link_bounds", "storage", rep.bounds, 1e-6, "max violation of 0 <= e^chr <= E_r, MWh"),
            _check("storage.link_duals", "storage", rep.duals, TOL_DUAL_REL,
                   "soc_hi / soc_lo stationarity: sum_t y^imax = sum_{rep(j)=p} y^hi (likewise imin, lo), relative")]


def _conditioning_checks(c: cond.Conditioning) -> list[dict]:
    return [{"check_id": f"conditioning.{k}", "family": "conditioning", "status": status, "value": c.metrics[k],
             "tolerance": cond.THRESHOLDS[k][0], "detail": f"warn>{cond.THRESHOLDS[k][0]:g} fail>{cond.THRESHOLDS[k][1]:g}"}
            for k, status in c.status.items()]


NO_BASIS_SKIPPED = ("basis_valid", "price_setter.basis", "comp_slack", "zero_profit", "build.zero_profit_data",
                    "build.bound_rent", "build.reduced_cost", "reserves.price_setter")    # formulation 4: basis-dependent checks of a timing record


def _skip_without_basis(sv: Solved, checks: pd.DataFrame) -> pd.DataFrame:
    """F-0.6 run without a valid basis (IPM without crossover, PDLP): the basis-dependent rows read `skipped: no basis`."""
    if sv.sol.basis_valid or sv.case.formulation_version not in F06_FORMULATIONS:
        return checks
    rows = checks["check_id"].isin(NO_BASIS_SKIPPED)
    checks.loc[rows, ["status", "value", "tolerance", "detail"]] = ["skipped", np.nan, np.nan, "skipped: no basis"]
    return checks


def prm_checks(recompute: float, zero_profit: tuple[float, str], price: pd.DataFrame) -> list[dict]:
    """Formulation 7.9.5 health rows of `ra.prm` (`prm.precheck` is a load error)."""
    return [_check("prm.recompute", "prm", recompute, 1.0,
                   "max(UCAP shortfall / tol_q, kappa x slack / CS tolerance) from case data"),
            _check("prm.zero_profit", "prm", zero_profit[0], TOL_ZERO_PROFIT,
                   f"rent + eps kappa (0 if slack) vs cost, worst: {zero_profit[1]}"),
            _check("capacity_price.unexplained", "prm", int((price["class"] == "UNEXPLAINED").sum()), 0,
                   "UNEXPLAINED area-years")]


def health_checks(sv: Solved, audit: Audit) -> pd.DataFrame:
    """All checks as a table with status pass | warn | fail."""
    tol, d = sv.case.tolerances, audit.duality
    closure = float(np.nanmax(np.abs(audit.storage.closure["closure_residual_mwh"].to_numpy()), initial=0.0))
    n_simul = int(audit.storage.hourly["simul_chdis"].sum())
    checks = [
        _check("solver.optimal", "solver", float(not sv.sol.optimal), 0, sv.sol.status),
        _profile_check(sv, "balance", "balance", float(np.abs(audit.balance_residual).max(initial=0.0)),
                       tol.bal_residual_mw, "max |LHS-D| MW"),
        _check("strong_duality", "strong_duality", d.rel_gap, tol.strong_duality_rel,
               f"primal {d.z_primal_usd:.6f} dual {d.z_dual_usd:.6f} $ (excl. Z0)"),
        _check("comp_slack", "comp_slack", d.comp_slack, tol.comp_slack_scaled),
        _check("dual_sign", "dual_sign", d.sign_violation, tol.dual_sign_scaled),
        *_rent_checks(sv, audit),
        _check("decomposition", "decomposition", _decomposition_gap(sv, audit), tol.decomposition_rel,
               f"Z total {sv.z_total:.6f} incl. Z0 {sv.z0:.6f}"),
        _check("storage.closure", "storage", closure, 1e-6, "cyclic energy closure, MWh"),
        _profile_check(sv, "storage.soc_recompute", "storage", audit.soc_residual, 1e-6,
                       "st_soc residual recomputed from case eta_c, eta_d, sigma, MWh"),
        _info("storage.simul_chdis", "storage", n_simul, "hours with simultaneous charge and discharge (not an error)"),
        _check("basis_valid", "price_setter", float(not sv.sol.basis_valid), 0, "basic solution required (section 4)"),
        *_price_setter_checks(sv, audit), *_conditioning_checks(audit.conditioning), *(_network_checks(sv, audit) if sv.case.dcpf else []),
        *(ts_checks(sv) if sv.case.ts is not None else []), *(_link_checks(sv, audit) if audit.link else []),
        *(audit.build_cert.checks if audit.build_cert else []), *(audit.build_range.checks if audit.build_range else []),
        *(prm_checks(audit.prm.recompute, audit.prm.zero_profit, audit.prm.price) if audit.prm else []),
        *(reserve_audit.checks(sv, audit, reserve_outputs.output_tables(sv)) if sv.case.reserves is not None else [])]
    return _skip_without_basis(sv, pd.DataFrame(checks))


def run_checks(sv: Solved, objective: pd.DataFrame) -> list[dict]:
    """Checks of the whole run, once over every model year (formulation 7.3.16): the tie-break cost and the pools."""
    return [*reserve_audit.tiebreak_checks(sv, objective), *pool_checks(sv)]


@dataclass(frozen=True)
class HealthReport:
    checks: pd.DataFrame
    audit: Audit = field(repr=False)

    @property
    def status(self) -> str:
        values = set(self.checks["status"])
        return "fail" if "fail" in values else "warn" if "warn" in values else "pass"

    def to_markdown(self, title: str, prm: bool = False) -> str:
        lines = [f"# Health report: {title}", f"Overall: **{self.status}**", "", *([NOTE, ""] if prm else []),
                 "| check | status | value | tolerance | detail |", "|---|---|---|---|---|"]
        lines += [f"| {r.check_id} | {r.status} | {r.value:.6g} | {r.tolerance:.6g} | {r.detail} |"
                  for r in self.checks.itertuples()]
        return "\n".join(lines) + "\n"


def health_report(sv: Solved) -> HealthReport:
    """Run every audit hook and health check; returns pass/warn/fail per check."""
    if sv.case.my is not None:
        from ..multiyear import audit as multiyear_audit     # imports this module
        return multiyear_audit.health_report(sv)
    audit = run_audit(sv)
    checks = health_checks(sv, audit)
    whole = run_checks(sv, audit.objective)
    return HealthReport(checks=pd.concat([checks, pd.DataFrame(whole)], ignore_index=True) if whole else checks, audit=audit)
