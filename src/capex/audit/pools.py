"""Hook 20, `pool.identity` (formulation 7.3.16 A.7): the identity classes and every pooled value recomputed from the case
tables and the unpooled case with this module's own code; nothing of the transform in `capex.pool` is called."""
from __future__ import annotations

from collections.abc import Iterator
from dataclasses import fields

import numpy as np
import pandas as pd

from ..data import CELL_FIELDS, Case
from .solved import Solved

SUM_REL = 1e-12
KEYS = {"resources": [], "existing_by_year": ["year"], "candidate_by_vintage": ["build_year"], "reserve_eligibility": ["product_id"]}
TABLE_SUMS = ("k0_mw", "e0_mwh", "xmax_mw", "xmax_mwh")


# ------------------------------------------------------------------------------------------------ (i) the classes
def _cells(table: pd.DataFrame, keys: list[str], values: list[str]) -> Iterator[tuple[str, tuple]]:
    """(resource_id, key and values) of every row; a blank is None."""
    for row in table.sort_values(keys).to_dict("records") if keys else table.to_dict("records"):
        yield row["resource_id"], tuple(None if pd.isna(row[c]) else row[c] for c in [*keys, *values])


def _own_classes(case: Case) -> set[frozenset[str]]:
    """Resources grouped by the tuple of all values the active blocks read for them, from the unpooled case tables."""
    read = {"resources": case.tables["resources"]}
    if case.my is not None:
        read |= {name: case.tables[name] for name in ("existing_by_year", "candidate_by_vintage")}
    if case.reserves is not None:
        table = case.tables["reserve_eligibility"]
        proxy = ["min_load_frac"] * (case.switches.get("reserves.online_proxy") in ("on", True))
        kept = [c for c in ("resource_id", "product_id", "eligible", "ramp_frac_min", *proxy) if c in table]
        read["reserve_eligibility"] = table.loc[table["product_id"].isin(case.reserves.products), kept]
    seen: dict[str, list] = {rid: [] for rid in read["resources"]["resource_id"]}
    for name, table in read.items():
        skip = {"resource_id", *KEYS[name], *CELL_FIELDS}
        values = [c for c in table.columns if c not in skip and not c.startswith("x_")]
        for rid, cells in _cells(table, KEYS[name], values):
            seen[rid].append((name, cells))
    if "availability" in case.tables:
        hourly = case.tables["availability"].sort_values(["resource_id", "period_id", "t"])
        for rid, series in hourly.groupby("resource_id")["availability_frac"]:
            seen[rid].append(tuple(series))
    groups: dict[tuple, set[str]] = {}
    for rid, values in seen.items():
        groups.setdefault(tuple(values), set()).add(rid)
    return {frozenset(g) for g in groups.values()}


def _class_violations(case: Case) -> int:
    """Classes that differ from the transform's; for a partition passed in (A.8), its parts that are not inside one class."""
    own, used = _own_classes(case.pool.source), {frozenset(m) for m in case.pool.members}
    if case.pool.given:
        return sum(not any(part <= group for group in own) for part in used)
    return len(own ^ used)


# ------------------------------------------------------------------------------------------------ (ii) the values
def _wrong(have: np.ndarray, want: np.ndarray, rel: float = 0.0) -> bool:
    """Any element that differs (NaN equals NaN); `rel` > 0 for sums."""
    with np.errstate(invalid="ignore"):
        same = (have == want) | (np.abs(have - want) <= rel * np.abs(want)) if rel else have == want
    return not (same | (pd.isna(have) & pd.isna(want))).all()


def _record_violations(pooled, source, ids: list[tuple[str, ...]], sums: tuple[str, ...], skip: tuple[str, ...] = ()) -> list[str]:
    """Fields of a Gen, Storage or Builds record that are not the sum over (`sums`) or the value of (others) the members."""
    position = {rid: i for i, rid in enumerate(source.ids)}
    out = []
    for name in (f.name for f in fields(source) if f.name not in ("ids", *skip)):
        have, own = getattr(pooled, name), getattr(source, name)
        for i, members in enumerate(ids):
            rows = own[[position[rid] for rid in members]]
            wrong = (_wrong(have[i], rows.sum(axis=0), SUM_REL) if name in sums else
                     any(_wrong(np.asarray(have[i]), np.asarray(row)) for row in rows))
            out += [f"{name} of {pooled.ids[i]}"] * wrong
    return out


def _case_violations(case: Case, skip: tuple[str, ...]) -> list[str]:
    """The LP inputs of one single-year case against its unpooled source."""
    source, n = case.pool.source, len(case.gen.ids)
    gens, stores = case.pool.members[:n], case.pool.members[n:]
    out = _record_violations(case.gen, source.gen, gens, ("k0", "xmax", "fom0"), skip)
    out += _record_violations(case.storage, source.storage, stores, ("p0", "e0", "xp_max", "xe_max", "fom0"), skip)
    position = {rid: i for i, rid in enumerate([*source.gen.ids, *source.storage.ids])}
    carried = []
    if case.reserves is not None:
        carried += [("eligible", case.reserves.eligible, source.reserves.eligible), ("ramp", case.reserves.ramp, source.reserves.ramp),
                    ("min_load", case.reserves.min_load, source.reserves.min_load)]
    if case.prm is not None:
        # a multi-year record carries the ELCC of its first year, and a foresight window starts at its own first year
        # (7.0.11), not at the case's: compare with the unpooled case of that year
        own = case.my.cases[0].pool.source if case.my is not None else source
        carried.append(("elcc", *(np.r_[c.prm.eps_gen, c.prm.eps_st] for c in (case, own))))
    return out + [f"{name} of {rid}" for name, have, own in carried for i, m in enumerate(case.pool.members)
                  for rid in m if _wrong(np.asarray(have[i]), np.asarray(own[position[rid]]))]


def _build_violations(case: Case) -> list[str]:
    """The build families of a multi-year case: a foresight window holds some years and vintages of the case, with its own
    cost coefficients and the earlier decisions as bounds, so those are left out there."""
    my, source, n = case.my, case.pool.source.my, len(case.gen.ids)
    years, vintages = ([axis.index(v) for v in mine] for axis, mine in ((source.cfg.years, my.cfg.years), (source.vintages, my.vintages)))
    out = []
    for name, b in my.builds.items():
        own = source.builds[name]
        for i, members in enumerate(case.pool.members[:n] if name == "x" else case.pool.members[n:]):
            rows = [own.ids.index(rid) for rid in members]
            free = ~b.fixed[i]
            bad = [_wrong(b.k0[i], own.k0[rows][:, years].sum(axis=0), SUM_REL),
                   _wrong(b.xmax[i][free], own.xmax[rows][:, vintages].sum(axis=0)[free], SUM_REL)]
            bad += [_wrong(getattr(b, f)[i], getattr(own, f)[r][vintages]) for f in ("ann", "fom") for r in rows]
            bad += [_wrong(np.asarray(getattr(b, f)[i]), np.asarray(getattr(own, f)[r])) for f in ("life_econ", "life_tech", "candidate")
                    for r in rows]
            bad += [_wrong(b.survival[i], own.survival[r][np.ix_(vintages, years)]) for r in rows]
            out += [f"builds of {b.ids[i]}"] * any(bad)
    return out


def _table_violations(case: Case) -> list[str]:
    """The pooled resource tables, which the certificates and the reserve audit read."""
    pool_of = {rid: i for i, m in zip(case.pool.ids, case.pool.members) for rid in m}
    out = []
    for name, table in case.pool.tables.items():
        keys, source = ["resource_id", *KEYS[name]], case.tables[name]
        values = [c for c in source.columns if c not in (*keys, *CELL_FIELDS) and not c.startswith("x_")
                  and (name != "reserve_eligibility" or c in ("eligible", "ramp_frac_min"))]
        mapped = source.assign(resource_id=source["resource_id"].map(pool_of)).set_index(keys)[values]
        have = table.set_index(keys)[values]
        of_member = have.loc[mapped.index]                                 # the pool's row beside every member's own
        for column in values:
            if column in TABLE_SUMS and name != "reserve_eligibility":
                total = mapped.groupby(level=list(range(len(keys))))[column].apply(lambda s: s.sum(min_count=1))
                bad = _wrong(have[column].to_numpy(float), total.loc[have.index].to_numpy(float), SUM_REL)
            else:
                bad = _wrong(of_member[column].to_numpy(object), mapped[column].to_numpy(object))
            out += [f"{name}.{column}"] * bad
    return out


# ------------------------------------------------------------------------------------------------ the check
def pool_checks(sv: Solved) -> list[dict]:
    """`pool.identity`: number of violations; no row without a pool of two or more members."""
    case = sv.case
    if case.pool is None:
        return []
    classes = _class_violations(case)
    values = _case_violations(case, ()) + _table_violations(case)
    if case.my is not None:
        values += [v for c in case.my.cases for v in _case_violations(c, ("xmax", "xp_max", "xe_max"))] + _build_violations(case)
    reserved = sum("__x" in rid and rid.rsplit("__x", 1)[1].isdigit() for m in case.pool.members for rid in m)
    bad, n_in = classes + len(values) + reserved, sum(map(len, case.pool.members))
    detail = f"{len(case.pool.pools)} pools, {n_in} resources to {len(case.pool.ids)}"
    if bad:
        detail += f"; classes {classes}, values {len(values)} ({', '.join(values[:3])}), reserved ids {reserved}"
    return [{"check_id": "pool.identity", "family": "pool", "status": "fail" if bad else "pass", "value": float(bad),
             "tolerance": 0.0, "detail": detail}]
