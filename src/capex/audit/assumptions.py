"""Hook 11: assumptions-book stub (provenance mix, dollar-year conversions, annualization table, counts)."""
from __future__ import annotations

import pandas as pd

from .. import pool
from ..data import HOURLY_BY_YEAR, MY_TABLES, PROV, PROVENANCE_TABLES, Case
from ..reserves import outputs as reserve_outputs
from ..prm import TABLES as PRM_TABLES


FAMILY_COLUMNS = {"capacity": ("k0_mw", "e0_mwh", "xmax_mw", "xmax_mwh"), "heat rate": ("heat_rate_mmbtu_mwh",),
                  "VOM": ("vom_usd_mwh", "mc_override_usd_mwh"), "FOM": ("fom_usd_mw_yr", "fom_usd_mwh_yr"),
                  "capex": ("capex_usd_mw", "capex_usd_mwh", "cfix_override_usd_mw_yr", "cfix_e_override_usd_mwh_yr")}
FAMILY_TABLES = {"fuel_prices_meta": "fuel price", "load_meta": "load", "availability_meta": "profiles"}
METHOD_ORDER = ["observed", "derived", "estimated", "assumed"]


def _family(cell: pd.Series) -> str:
    """Parameter family of a resolved cell (data-sources.md section 2); everything else is `other`."""
    by_column = {c: f for f, cols in FAMILY_COLUMNS.items() for c in cols}
    return FAMILY_TABLES.get(cell["table"]) or (by_column.get(cell["column"], "other") if cell["table"] == "resources"
                                                else "other")


def provenance_mix(case: Case) -> pd.DataFrame:
    """Per parameter family, the share of cells and (resource families) of existing capacity k0_mw by method."""
    cells = case.resolved_provenance.assign(family=lambda d: d.apply(_family, axis=1))
    out = []
    for weight, label in (("count", "cells"), ("weight_mw", "MW")):
        w = pd.Series(1.0, index=cells.index) if weight == "count" else cells["weight_mw"]
        share = (cells.assign(w=w).dropna(subset=["w"]).pivot_table(index="family", columns="method", values="w",
                                                                    aggfunc="sum", fill_value=0.0)
                 .reindex(columns=METHOD_ORDER, fill_value=0.0))
        share = share[share.sum(axis=1) > 0]
        out.append((share.div(share.sum(axis=1), axis=0)).round(3).reset_index().assign(share_of=label))
    mix = pd.concat(out, ignore_index=True)
    return mix[["family", "share_of", *METHOD_ORDER]]


def override_lines(case: Case) -> list[str]:
    """One line per cell-level override of `provenance_cells.csv` (data-sources.md section 7), sorted by cell."""
    cells = case.resolved_provenance
    over = cells[cells["override"]].sort_values(["table", "row_key", "column"])
    return [f"- {r.table}.{r.row_key}.{r.column}: {r.method}, {r.confidence}"
            f"{'' if pd.isna(r.est_level) else f', est_level {int(r.est_level)}'}, {r.source_id}: {r.basis}"
            for r in over.itertuples()]


def counts(case: Case) -> pd.DataFrame:
    gen, st = case.gen, case.storage
    items = {
        "zones": len(case.zones), "periods": len(case.periods), "links": len(case.links.ids),
        "resources_thermal_vre": len(gen.ids), "resources_storage": len(st.ids),
        "candidates": int((gen.status == "candidate").sum() + (st.status == "candidate").sum()),
        "cfix_overrides": int((case.annualization["basis"] == "cfix_override").sum()) if len(case.annualization) else 0,
        "availability_values_zeroed": case.n_avail_zeroed, "weight_sum_blocks": float(case.w.sum())}
    return pd.DataFrame({"item": list(items), "value": list(items.values())})


TOY_BANNER = "Toy case: all inputs assumed; numbers are illustrative, not PJM estimates."


def is_toy(case: Case) -> bool:
    """True when no input cell has method observed, derived or estimated."""
    return not any(case.tables[name]["method"].isin(["observed", "derived", "estimated"]).any()
                   for name in PROVENANCE_TABLES if name in case.tables)


def dc_link_lines(case: Case) -> list[str]:
    """Header lines for controllable DC links (formulation 7.4a.12): treatment, and the lossless-link assumption."""
    if case.excluded_links:
        return [f"- tx.dc_links: exclude (dc rows dropped: {', '.join(case.excluded_links)})"]
    dc = [i for i, is_dc in zip(case.links.ids, case.links.is_dc) if is_dc]
    return [f"- tx.dc_links: controllable ({', '.join(dc)}; lossless, source resistance ignored)"] if dc else []


def run_header(case: Case, run_id: str, fingerprint: str) -> list[str]:
    """Run header (data-sources.md, assumptions book item 1), with the toy banner when applicable."""
    lines = [f"- run_id: {run_id}", f"- fingerprint: {fingerprint}", f"- case: {case.case_id}",
             f"- base dollar year: {case.base_dollar_year}", *dc_link_lines(case)]
    return lines + ([TOY_BANNER] if is_toy(case) else [])


def hourly_summary(table: pd.DataFrame) -> pd.DataFrame:
    """`load_hourly_by_year` by zone, year and provenance: hours, energy and peak (the table itself is a case input file)."""
    by = table.groupby(["zone", "year", *PROV], sort=True)["demand_mw"]
    return by.agg(hours="size", energy_mwh="sum", peak_mw="max").reset_index()


def assumptions_book(case: Case, run_id: str, fingerprint: str) -> str:
    """Markdown assumptions book for one run. Inputs are listed per resource as loaded, never per pool (7.3.16 A.6)."""
    pooling, case = case.pool, case.unpooled
    sections = [("Provenance mix by parameter family", provenance_mix(case)), ("Dollar-year conversions to base "
                f"{case.base_dollar_year}$", case.conversions), ("Annualization table (formulation 5.2)",
                case.annualization), ("Counts", counts(case))]
    if case.my is not None:
        sections += [(f"Year table {name} (formulation 7.0.8)", case.tables[name]) for name in MY_TABLES if name in case.tables]
        if HOURLY_BY_YEAR in case.tables:
            sections.append((f"Year table {HOURLY_BY_YEAR} (formulation 7.0.12 item 4; summary by zone and year)",
                             hourly_summary(case.tables[HOURLY_BY_YEAR])))
    if case.prm is not None:
        sections += [(f"Reserve margin table {name} (formulation 7.9.1)", case.tables[name]) for name in PRM_TABLES]
    if case.reserves is not None:
        sections += reserve_outputs.assumption_tables(case)
    if pooling is not None:
        sections.append(("Pools (formulation 7.3.16 A: identical resources solved as one)", pool.book_table(pooling)))
    parts = [f"# Assumptions book: {case.case_id}", "\n".join(run_header(case, run_id, fingerprint))]
    for title, table in sections:
        parts += [f"## {title}", table.to_string(index=False) if len(table) else "(none)"]
    parts += ["## Overrides and adjustments (cell-level provenance)", "\n".join(override_lines(case)) or "(none)"]
    return "\n\n".join(parts) + "\n"
