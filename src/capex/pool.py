"""Pooling of identical resources, `pool.identical` (formulation 7.3.16 A, F-0.10 amendment 2): a data transform between the
time-series aggregation and the LP. Resources equal in every value the active blocks read become one LP resource whose
capacities and build limits are the sums; every per-MW value is carried over. No variable, row or cost is new.

Mutation points: `identity_key` (M43: a value left out of the key, or compared with a tolerance) and `summed` (M44)."""
from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass, fields, replace
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from .errors import DataError

if TYPE_CHECKING:
    from .data import Case

KEY = "pool.identical"
SWITCH_KEYS = (KEY,)
VERSIONS = ("F-0.10",)
RESERVED_ID = re.compile(r"__x[0-9]+$")
GEN_SUMS = ("k0", "xmax", "fom0")
STORAGE_SUMS = ("p0", "e0", "xp_max", "xe_max", "fom0")
BUILD_SUMS = ("xmax", "k0")
RESOURCE_SUMS = ("k0_mw", "e0_mwh", "xmax_mw", "xmax_mwh")
# tables with one row per resource and key: (key columns after resource_id, columns that sum over the members)
KEYED_TABLES = {"resources": ((), RESOURCE_SUMS), "existing_by_year": (("year",), ("k0_mw", "e0_mwh")),
                "candidate_by_vintage": (("build_year",), ("xmax_mw", "xmax_mwh")), "reserve_eligibility": (("product_id",), ())}
MEMBER_COLUMNS = ("zone", "tech", "status", *RESOURCE_SUMS)

Partition = Sequence[Sequence[str]]


@dataclass(frozen=True)
class Pooling:
    """The pooled view of a case: its unpooled `source` and, per LP resource, the member ids (one id: not a pool)."""
    source: Case
    ids: tuple[str, ...]                       # LP resources, generators then storage
    members: tuple[tuple[str, ...], ...]
    tables: dict[str, pd.DataFrame]            # the resource-keyed tables with pool ids and summed capacities
    given: bool                                # the partition was passed in: a refinement of the identity classes (A.8)

    @property
    def pools(self) -> dict[str, tuple[str, ...]]:
        """Pool id -> members, for pools of two or more."""
        return {i: m for i, m in zip(self.ids, self.members) if len(m) > 1}


@dataclass(frozen=True)
class _Group:
    """Positions of one resource family (generators or storage) in its pooled form."""
    ids: tuple[str, ...]
    first: np.ndarray          # (pooled,) position of the first member
    label: np.ndarray          # (unpooled,) pooled position of every resource


def enabled(manifest: dict) -> bool:
    """`pool.identical` in effect: on unless switched off in an F-0.10 case, never below it."""
    switches = manifest.get("switches") or {}
    versioned = manifest["formulation_version"] in VERSIONS
    if KEY in switches and not versioned:
        raise DataError(f"switch {KEY} requires formulation_version in {VERSIONS}")
    value = switches.get(KEY, "on")
    if value not in ("on", "off") and not isinstance(value, bool):
        raise DataError(f"switch {KEY} must be on or off, got {value!r}")
    return versioned and value in ("on", True)


def check_ids(case: Case) -> None:
    """Ids ending in `__x<digits>` are reserved for pools (A.6)."""
    taken = [i for i in (*case.gen.ids, *case.storage.ids) if RESERVED_ID.search(i)]
    if taken:
        raise DataError(f"resources: resource_id {taken[0]!r} ends in __x<digits>, reserved for pools (switch {KEY})")


# ------------------------------------------------------------------------------------------------ identity (A.2)
def _value_columns(table: pd.DataFrame, keys: Sequence[str]) -> list[str]:
    from .data import CELL_FIELDS          # imports this module
    return [c for c in table.columns if c not in (*keys, *CELL_FIELDS) and not c.startswith("x_")]


def _wide(table: pd.DataFrame, by: str, ids: list[str], columns: Sequence[str]) -> pd.DataFrame:
    """One row per resource, one column per (value column, `by` key)."""
    return table.pivot(index="resource_id", columns=by, values=list(columns)).reindex(ids)


def _series_code(case: Case, ids: list[str]) -> np.ndarray:
    """An integer per resource: equal for equal availability series on the source periods; -1 without a series."""
    if "availability" not in case.tables:
        return np.full(len(ids), -1)
    wide = case.tables["availability"].pivot(index="resource_id", columns=["period_id", "t"], values="availability_frac")
    code = np.unique(wide.to_numpy(float), axis=0, return_inverse=True)[1]
    return pd.Series(code.ravel(), index=wide.index).reindex(ids, fill_value=-1).to_numpy()


def identity_key(case: Case) -> np.ndarray:
    """(resources, values) integer codes over [*generators, *storage]: two rows are equal exactly when every value the
    active blocks read for the two resources is equal; blank equals blank, floats without tolerance."""
    ids, tables = [*case.gen.ids, *case.storage.ids], case.tables
    res = tables["resources"].set_index("resource_id").loc[ids]
    frames = [res[_value_columns(res, ())]]
    if case.my is not None:
        for name, by in (("existing_by_year", "year"), ("candidate_by_vintage", "build_year")):
            frames.append(_wide(tables[name], by, ids, _value_columns(tables[name], ("resource_id", by))))
    if case.reserves is not None:
        elig = tables["reserve_eligibility"]
        elig = elig[elig["product_id"].isin(case.reserves.products)]
        read = ("eligible", "ramp_frac_min", *["min_load_frac"] * case.reserves.online_proxy)
        frames.append(_wide(elig, "product_id", ids, [c for c in read if c in elig]))
    codes = [pd.factorize(f.iloc[:, j])[0] for f in frames for j in range(f.shape[1])]
    return np.stack([*codes, _series_code(case, ids)], axis=1)


def classes(case: Case) -> list[tuple[str, ...]]:
    """The identity classes as member ids, in the order of their first member."""
    label = np.unique(identity_key(case), axis=0, return_inverse=True)[1].ravel()
    ids = np.asarray([*case.gen.ids, *case.storage.ids], dtype=object)
    order = pd.factorize(label)[0]
    return [tuple(ids[order == c]) for c in range(int(order.max(initial=-1)) + 1)]


def _refinement(own: list[tuple[str, ...]], partition: Partition) -> list[tuple[str, ...]]:
    """`partition` with its parts and members in resource order, after checking that it refines the classes `own`."""
    position = {rid: i for i, rid in enumerate(rid for part in own for rid in part)}
    class_of = {rid: c for c, part in enumerate(own) for rid in part}
    if sorted(rid for part in partition for rid in part) != sorted(position):
        raise ValueError("partition must hold every resource exactly once")
    if any(len({class_of[rid] for rid in part}) != 1 for part in partition):
        raise ValueError("partition must refine the classes of identical resources")
    return [tuple(sorted(part, key=position.__getitem__)) for part in partition]


# ------------------------------------------------------------------------------------------------ transform (A.3)
def summed(values: np.ndarray, group: _Group) -> np.ndarray:
    """Sum over the members of every pooled resource, in resource order."""
    out = np.zeros((len(group.first), *values.shape[1:]))
    np.add.at(out, group.label, values)
    return out


def _pooled(record, group: _Group, sums: tuple[str, ...]):
    """A Gen, Storage or Builds record on the pooled resources: `sums` add up, everything else is the first member's."""
    values = {f.name: getattr(record, f.name) for f in fields(record) if f.name != "ids"}
    return replace(record, ids=group.ids, **{k: summed(v, group) if k in sums else v[group.first] for k, v in values.items()})


def _pooled_table(table: pd.DataFrame, pool_of: dict[str, str], by: tuple[str, ...], sums: tuple[str, ...]) -> pd.DataFrame:
    """A resource-keyed table with one row per pooled resource (and key): the first member's row, `sums` added up
    (a blank stays blank)."""
    keyed = table.assign(resource_id=table["resource_id"].map(pool_of))
    label, _ = pd.factorize(pd.MultiIndex.from_frame(keyed[["resource_id", *by]]))
    first = np.flatnonzero(~pd.Series(label).duplicated().to_numpy())
    group = _Group((), first, label)
    out = keyed.iloc[first].reset_index(drop=True)
    for column in [c for c in sums if c in table]:
        values = keyed[column].to_numpy(float)
        out[column] = np.where(np.isnan(values[first]), np.nan, summed(np.nan_to_num(values, posinf=np.inf), group))
    return out


def _year_case(case: Case, gens: _Group, stores: _Group, record: dict) -> Case:
    """One single-year case on the pooled resources."""
    prm, reserves = case.prm, case.reserves
    if prm is not None:
        prm = replace(prm, eps_gen=prm.eps_gen[gens.first], eps_st=prm.eps_st[stores.first])
    if reserves is not None:
        first = np.r_[gens.first, len(case.gen.ids) + stores.first]
        reserves = replace(reserves, eligible=reserves.eligible[first], ramp=reserves.ramp[first],
                           min_load=reserves.min_load[first])
    return replace(case, gen=_pooled(case.gen, gens, GEN_SUMS), storage=_pooled(case.storage, stores, STORAGE_SUMS), prm=prm,
                   reserves=reserves, pool=Pooling(source=case, **record))


def _multi_year(my, gens: _Group, stores: _Group, record: dict):
    """The multi-year record on the pooled resources: every year case and the build families."""
    builds = {name: _pooled(b, gens if name == "x" else stores, BUILD_SUMS) for name, b in my.builds.items()}
    return replace(my, cases=tuple(_year_case(c, gens, stores, record) for c in my.cases), builds=builds,
                   existing=record["tables"]["existing_by_year"])


def _group(ids: tuple[str, ...], parts: list[tuple[str, ...]], pool_ids: dict[tuple[str, ...], str]) -> _Group:
    position = {rid: i for i, rid in enumerate(ids)}
    mine = sorted((p for p in parts if p[0] in position), key=lambda p: position[p[0]])
    label = np.empty(len(ids), dtype=np.int64)
    for k, part in enumerate(mine):
        label[[position[rid] for rid in part]] = k
    return _Group(tuple(pool_ids[p] for p in mine), np.array([position[p[0]] for p in mine], dtype=np.int64), label)


def transform(case: Case, partition: Partition | None = None) -> Case:
    """The unpooled `case` with every class of identical resources as one resource; `case` itself without such a class.
    `partition` (member ids, not a case key) replaces the classes by any refinement of them (A.8)."""
    parts = classes(case)
    if partition is not None:
        parts = _refinement(parts, partition)
    if all(len(p) == 1 for p in parts):
        return case
    pool_ids = {p: f"{p[0]}__x{len(p)}" if len(p) > 1 else p[0] for p in parts}
    pool_of = {rid: pool_ids[p] for p in parts for rid in p}
    gens, stores = (_group(ids, parts, pool_ids) for ids in (case.gen.ids, case.storage.ids))
    by_id = {pool_ids[p]: p for p in parts}
    ids = (*gens.ids, *stores.ids)
    tables = {name: _pooled_table(case.tables[name], pool_of, by, sums) for name, (by, sums) in KEYED_TABLES.items()
              if name in case.tables}
    record = {"ids": ids, "members": tuple(by_id[i] for i in ids), "tables": tables, "given": partition is not None}
    out = _year_case(case, gens, stores, record)
    if len(case.annualization):
        ann = case.annualization[case.annualization["resource_id"].isin([p[0] for p in parts])]
        out = replace(out, annualization=ann.assign(resource_id=ann["resource_id"].map(pool_of)).reset_index(drop=True))
    return out if case.my is None else replace(out, my=_multi_year(case.my, gens, stores, record))


# ------------------------------------------------------------------------------------------------ outputs (A.6)
def members_table(pool: Pooling) -> pd.DataFrame:
    """`pool_members.csv`: one row per member of every pool with two or more, the member's own input values."""
    res = pool.source.tables["resources"].set_index("resource_id").reindex(columns=list(MEMBER_COLUMNS))
    rows = [{"pool_id": i, "resource_id": rid, "n_members": len(m), "share": 1.0 / len(m)}
            for i, m in pool.pools.items() for rid in m]
    table = pd.DataFrame(rows)
    return table.join(res, on="resource_id")


def book_table(pool: Pooling) -> pd.DataFrame:
    """Assumptions-book section: the members and summed capacity of every pool, then the resource counts."""
    n = {i: len(m) for i, m in zip(pool.ids, pool.members)}
    capacity = pool.tables["resources"].set_index("resource_id")
    rows = [{"pool_id": i, "n_members": n[i], "k0_mw": capacity.loc[i].get("k0_mw"), "e0_mwh": capacity.loc[i].get("e0_mwh"),
             "members": ", ".join(m)} for i, m in pool.pools.items()]
    rows += [{"pool_id": f"({label})", "n_members": value, "members": ""}
             for label, value in (("resources before", sum(n.values())), ("resources after", len(n)))]
    return pd.DataFrame(rows)


def counts(case: Case) -> dict:
    """`run.json` `pool`: the switch in effect, resources and eligible reserve providers before and after."""
    def providers(c: Case) -> int:
        return 0 if c.reserves is None else int(c.reserves.eligible.any(axis=1).sum())
    source = case.unpooled
    return {"switch": "on" if enabled(case.config) else "off", "resources_in": len(source.gen.ids) + len(source.storage.ids),
            "resources_lp": len(case.gen.ids) + len(case.storage.ids), "providers_in": providers(source),
            "providers_lp": providers(case)}
