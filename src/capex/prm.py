"""Planning reserve margin `ra.prm` (formulation 7.9.1, 7.9.5 `prm.precheck`; data-schema 3.7, 6 rule 13): switch,
accreditation and requirement of one model year."""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .errors import DataError

TABLES = ("elcc", "ra_requirement")       # read under ra.prm = on only
VERSIONS = ("F-0.8", "F-0.9", "F-0.10")
AREA = "system"


@dataclass(frozen=True)
class Prm:
    """One model year of the row `prm[y]`."""
    year: int
    req: float                # MW UCAP
    eps_gen: np.ndarray       # (G,) class rating, share of ICAP
    eps_st: np.ndarray        # (S,)


def enabled(manifest: dict) -> bool:
    """Value of the switch `ra.prm` (YAML 1.1 reads an unquoted on/off as a boolean)."""
    switches = manifest.get("switches") or {}
    value = switches.get("ra.prm", "off")
    if value not in ("on", "off") and not isinstance(value, bool):
        raise DataError(f"switch ra.prm must be off or on, got {value!r}")
    if "ra.prm" in switches and manifest["formulation_version"] not in VERSIONS:
        raise DataError(f"switch ra.prm requires formulation_version in {VERSIONS}")
    return value in ("on", True)


def _requirement(table: pd.DataFrame, year: int) -> float:
    """Req = peak x (1 + IRM) x pool UCAP factor of one year."""
    rows = table[table["year"] == year]
    if len(rows) != 1:
        raise DataError(f"ra_requirement: needs exactly one row for year {year}")
    row = rows.iloc[0]
    pool = row.get("pool_ucap_frac", 1.0)
    peak, irm, pool = float(row["peak_mw"]), float(row["irm_frac"]), 1.0 if pd.isna(pool) else float(pool)
    if not (np.isfinite([peak, irm, pool]).all() and peak > 0 and irm >= 0 and pool > 0):
        raise DataError(f"ra_requirement {year}: needs peak_mw > 0, irm_frac >= 0, pool_ucap_frac > 0")
    if "area" in rows and row["area"] != AREA and pd.notna(row["area"]):
        raise DataError(f"ra_requirement: area must be {AREA!r}")
    return peak * (1.0 + irm) * pool


def _ratings(tables: dict[str, pd.DataFrame], ids: tuple[str, ...], year: int) -> np.ndarray:
    """epsilon_{c(r),year} of every resource in `ids`."""
    res = tables["resources"].set_index("resource_id")
    if "elcc_class" not in res:
        raise DataError("resources: elcc_class is required for every resource under ra.prm (elcc)")
    classes = res["elcc_class"].reindex(list(ids))
    if classes.isna().any():
        raise DataError(f"resources: missing elcc_class for {list(classes.index[classes.isna()])} (elcc)")
    elcc = tables["elcc"]
    frac = elcc[elcc["year"] == year].set_index("class")["elcc_frac"]
    out = frac.reindex(classes.to_numpy()).to_numpy(float)
    if np.isnan(out).any():
        raise DataError(f"elcc: no rating for (class, {year}) of {sorted(set(classes[np.isnan(out)]))}")
    if ((out < 0) | (out > 1)).any():
        raise DataError("elcc: elcc_frac must be in [0, 1]")
    return out


def ucap_deficit(case, record: Prm) -> float:
    """Req minus the accredited fleet at every build bound, MW UCAP (<= 0: feasible; unbounded candidates pass)."""
    gen, st = case.gen, case.storage
    best = sum(float(np.where(eps > 0, cap, 0.0) @ eps) for eps, cap in
               ((record.eps_gen, gen.k0 + gen.xmax), (record.eps_st, st.p0 + st.xp_max)))
    return record.req - best


def _precheck(case, record: Prm) -> None:
    """`prm.precheck`: the accredited fleet at every build bound covers Req (unbounded candidates pass)."""
    deficit = ucap_deficit(case, record)
    if deficit > case.tolerances.tol_q_abs_mw:
        raise DataError(f"prm.precheck: year {record.year} UCAP deficit {deficit:.6g} MW "
                        f"(requirement {record.req:.6g} MW)")


def _year(case, year: int):
    """`case` with the record of one model year, prechecked."""
    record = Prm(year, _requirement(case.tables["ra_requirement"], year),
                 _ratings(case.tables, case.gen.ids, year), _ratings(case.tables, case.storage.ids, year))
    _precheck(case, record)
    return replace(case, prm=record)


def attach(case):
    """The case with `prm`; under my.mode = multi every year case carries its own (the whole case: the first year's)."""
    missing = [t for t in TABLES if t not in case.tables]
    if missing:
        raise DataError(f"ra.prm = on needs tables {missing}")
    st = case.storage
    free = (st.status == "candidate") & ~(st.dur_lo == st.dur_hi)
    if free.any():
        raise DataError(f"ra.prm: candidate storage needs a fixed duration (dur_min_h = dur_max_h): "
                        f"{list(np.asarray(st.ids, dtype=object)[free])}")
    if case.my is None:
        return _year(case, case.model_year)
    cases = tuple(_year(c, y) for c, y in zip(case.my.cases, case.my.cfg.years))
    return replace(case, my=replace(case.my, cases=cases), prm=cases[0].prm)
