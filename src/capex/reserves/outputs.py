"""Reserve prices from the scaled duals (formulation 7.3.7) and the raw output tables (data-schema 5)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .lp import grades

AWARD_MIN_MW = 1e-6     # `reserve_awards` keeps awards above this (data-schema 5)


@dataclass(frozen=True)
class Prices:
    """Reserve prices, $/MW per hour; under my.mode = multi a year axis precedes (P,72)."""
    requirement: np.ndarray    # lambda_{k,a}: (K,A,...), 0 where a is not in A_k
    clearing: np.ndarray       # lambda_eff_{k',z}: (K,Z,...), paid to an award of k' in zone z


def prices(sv) -> Prices:
    """lambda = y / (omega_y w_p) of `res_req`; the clearing price adds every requirement an award counts toward."""
    block = sv.lp.rows["res_req"]
    lam = sv.row_dual("res_req") / sv.weights(block)
    if sv.case.my is not None:
        omega = sv.case.my.omega
        lam = lam / omega.reshape([len(omega) if d == "year" else 1 for d in block.dims])
    res = (sv.case.my.cases[0] if sv.case.my is not None else sv.case).reserves
    return Prices(lam, np.einsum("jk,kz...->jz...", res.nests.astype(float), res.in_zone(lam)))


def shortage_cost(sv) -> list[tuple[str, str, float]]:
    """("reserve_shortage", product@area, sum w P delta) rows of the objective decomposition."""
    res = sv.case.reserves
    cost = (sv.case.w[:, None] * res.penalty[:, :, :, None, None] * sv.var("res_short")).sum(axis=(2, 3, 4))
    return [("reserve_shortage", f"{res.products[k]}@{res.areas[a]}", float(cost[k, a]))
            for k, a in zip(*np.nonzero(res.has_req))]


def tiebreak_cost(sv) -> list[tuple[str, str, float]]:
    """("reserve_tiebreak", product@area, sum w eps q) rows of the objective decomposition; none at eps_0 = 0 (7.3.16 B.3)."""
    res = sv.case.reserves
    if not res.tiebreak_eps:
        return []
    zone = np.r_[sv.case.gen.zone, sv.case.storage.zone]
    cost = grades(sv.case) * (sv.case.w[:, None] * sv.var("res_q")).sum(axis=(2, 3))
    return [("reserve_tiebreak", f"{res.products[k]}@{res.areas[a]}", float(cost[res.in_area[a][zone], k].sum()))
            for k, a in zip(*np.nonzero(res.has_req))]


def tiebreak_total(objective: pd.DataFrame) -> float:
    """Z_tb of an `objective` table: PV over the years where it has them, else $/yr. Z_net = total - Z_tb."""
    rows = objective[objective["component"] == "reserve_tiebreak"]
    return float(rows["pv_usd" if "pv_usd" in rows else "value_usd_yr"].sum())


def _price_table(sv) -> pd.DataFrame:
    res, block = sv.case.reserves, sv.lp.rows["res_req"]
    zone = np.r_[sv.case.gen.zone, sv.case.storage.zone]
    award, short = sv.var("res_q"), sv.var("res_short").sum(axis=2)
    lam, eff = sv.reserve_prices.requirement, sv.reserve_prices.clearing
    counted = np.stack([np.stack([np.einsum("r,k,rkpt->pt", res.in_area[a][zone].astype(float),
                                            res.nests[:, k].astype(float), award) for a in range(len(res.areas))])
                        for k in range(len(res.products))])
    area_zone = res.in_area.argmax(axis=1)            # the clearing price is the same in every zone of an area
    requirement = res.requirement(sv.case.demand)
    columns = {"requirement_mw": requirement, "curve_top_mw": res.widths(sv.case.demand).sum(axis=2),
               "award_mw": counted, "shortfall_mw": short, "price_usd_mwh": lam,
               "clearing_price_usd_mwh": eff[:, area_zone], "weight_hours": sv.weights(block)}
    return block.frame().drop(columns="label").assign(**{k: block.members(v) for k, v in columns.items()})


def _award_table(sv) -> pd.DataFrame:
    res, block = sv.case.reserves, sv.lp.cols["res_q"]
    zone = np.r_[sv.case.gen.zone, sv.case.storage.zone]
    values = block.members(sv.var("res_q"))
    r, k = np.nonzero(res.eligible)
    area = np.full(res.eligible.shape, "", dtype=object)
    for i, j in zip(r, k):
        a = np.flatnonzero(res.has_req[j] & res.in_area[:, zone[i]])[0]
        area[i, j] = res.areas[a]
    paid = sv.reserve_prices.clearing[:, zone].swapaxes(0, 1)          # (R,K,P,72)
    table = block.frame().drop(columns="label").rename(columns={"resource": "resource_id"}).assign(
        reserve_area=block.members(area[:, :, None, None]), award_mw=values, clearing_price_usd_mwh=block.members(paid))
    columns = ["resource_id", "product", "period", "t", "reserve_area", "award_mw", "clearing_price_usd_mwh"]
    return table.loc[values > AWARD_MIN_MW, columns]


def _shortage_table(sv) -> pd.DataFrame:
    res, tol = sv.case.reserves, sv.case.tolerances.tol_q_abs_mw
    short, w = sv.var("res_short"), sv.case.w[:, None]
    mwh = (w * short).sum(axis=(3, 4))
    hours = (w * (short > tol)).sum(axis=(3, 4))
    rows = [(res.products[k], res.areas[a], s + 1, res.penalty[k, a, s], mwh[k, a, s], hours[k, a, s],
             res.penalty[k, a, s] * mwh[k, a, s])
            for k, a in zip(*np.nonzero(res.has_req)) for s in range(res.n_steps[k, a])]
    return pd.DataFrame(rows, columns=["product", "reserve_area", "step_s", "penalty_usd_mwh", "shortfall_mwh", "hours",
                                       "cost_usd_yr"])


def output_tables(sv) -> dict[str, pd.DataFrame]:
    """The raw reserve tables of a single-year solve (one model year of a multi-year solve)."""
    return {"reserve_prices": _price_table(sv), "reserve_awards": _award_table(sv),
            "reserve_shortage": _shortage_table(sv)}


def _online_counts(case) -> pd.DataFrame:
    """Eligible thermal units by technology and `min_load_frac`, with or without a `res_online` row."""
    res, gen = case.reserves, case.gen
    units = np.flatnonzero(res.eligible[:len(gen.ids)].any(axis=1) & (gen.kind == "TH"))
    share = res.min_load[units]
    return pd.DataFrame({"tech": gen.tech[units], "min_load_frac": share, "res_online_row": (share > 0).astype(int)}
                        ).value_counts(sort=False).rename("eligible_units").reset_index()


def assumption_tables(case) -> list[tuple[str, pd.DataFrame]]:
    """Sections of the assumptions book (formulation 7.3.11)."""
    res = case.reserves
    techs = np.r_[case.gen.tech, case.storage.tech]
    r, k = np.nonzero(res.eligible)
    counts = pd.DataFrame({"tech": techs[r], "product": np.asarray(res.products, dtype=object)[k]}
                          ).value_counts(sort=False).rename("eligible_resources").reset_index()
    tiebreak = [("Reserve tie-break cost (formulation 7.3.16 B; a model parameter, not a market cost)", pd.DataFrame([
        {"parameter": "reserves.tiebreak_eps", "value": res.tiebreak_eps, "unit": "$/MW per h", "method": "assumed",
         "grades": "eps_0 to 1.5 eps_0 by provider"}]))] if res.tiebreak_eps else []
    online = [("Online proxy: res_online rows by minimum-load share (formulation 7.3.13; share 0 = no row)", _online_counts(case))
              ] if res.online_proxy else []
    curve = case.tables["ordc_curve"]
    curve = curve[(curve["curve_id"].astype(str) == res.curve_id) & curve["product_id"].isin(res.products)]
    return [("Reserve products (formulation 7.3.2)",
             case.tables["reserve_products"].query("product_id in @res.products")),
            ("Reserve areas", case.tables["reserve_areas"]),
            ("Reserve requirement series", case.tables["reserve_requirements_meta"]),
            ("Reserve eligibility counts", counts),
            (f"ORDC curve {res.curve_id}; VOLL-order margin {res.voll_margin:.6g} $/MWh (formulation F9-0-7)", curve), *tiebreak, *online]
