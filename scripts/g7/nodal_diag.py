"""G7-8f diagnosis (read-only): for a solved dcpf run folder, print the bus-hours behind `price_setter.unexplained` and
`price_setter.loop_alpha` and, for each of their component-hours, every CONGESTION_LOOP member with its own-bus price gap
pi_m - c_m, dispatch, capacity and the solver's reduced cost of g. A member with |pi_m - c_m| > 1e-7 is not an exact
stationarity tie (formulation 7.4a.7) and makes Phi z = c_B inconsistent.

Usage: python -I scripts/g7/nodal_diag.py RUN_DIR [RUN_DIR ...]   (each RUN_DIR holds price_setter.csv; searched recursively)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

KEY = ["zone", "period_id", "t"]
TOP = 12


def diag(run: Path) -> None:
    ps = pd.read_csv(run / "price_setter.csv")
    loop = pd.read_csv(run / "price_setter_loop.csv")
    zh = pd.read_csv(run / "zone_hourly.csv").rename(columns={"period": "period_id"})
    disp = pd.read_csv(run / "dispatch.csv").rename(columns={"period": "period_id", "resource": "resource_id"})
    cap = pd.read_csv(run / "capacity.csv")
    rc = pd.read_csv(run / "reduced_costs.csv")
    rc = rc[rc["label"] == "g"].rename(columns={"period": "period_id", "resource": "resource_id"})
    health = pd.read_csv(run / "health.csv")
    print(f"\n## {run}\n")
    print(health[health["status"] != "pass"][["check_id", "status", "value", "tolerance", "detail"]].to_string(index=False))

    unexp = ps[ps["primary_class"] == "UNEXPLAINED"]
    print(f"\nUNEXPLAINED rows: {len(unexp)}")
    cols = ["zone", "period_id", "t", "all_classes", "setter_ids", "setter_zone", "price", "setter_cost", "residual",
            "binding_links", "flags", "price_lo", "price_hi", "weight_hours"]
    if len(unexp):
        print(unexp[cols].to_string(index=False, max_colwidth=120))

    agg = loop.groupby(KEY + ["case"]).agg(sum_alpha=("alpha", "sum"),
                                           sac=("alpha", lambda a: float((a * loop.loc[a.index, "cost_usd_mwh"]).sum())),
                                           n_members=("alpha", "size")).reset_index()
    agg = agg.merge(ps[KEY + ["price", "primary_class"]], on=KEY, how="left")
    agg["res_alpha"] = (agg["sum_alpha"] - 1).abs()
    agg["res_price"] = (agg["price"] - agg["sac"]).abs()
    agg["resid"] = agg[["res_alpha", "res_price"]].max(axis=1)
    worst = agg.sort_values("resid", ascending=False).head(TOP)
    print(f"\nWorst {TOP} loop bus-hours by max(|sum alpha - 1|, |pi - sum alpha c|) (all classes):")
    print(worst.to_string(index=False))
    print("\nloop bus-hours with resid > 1e-6 by primary_class / case:")
    print(agg[agg["resid"] > 1e-6].groupby(["primary_class", "case"]).size().to_string())

    hours = pd.concat([unexp[["period_id", "t"]], worst[["period_id", "t"]].head(4)]).drop_duplicates()
    lmp = zh.set_index(["zone", "period_id", "t"])["lmp_usd_mwh"]
    kcap = cap.assign(k=cap["existing_mw"].fillna(0) + cap["new_mw"].fillna(0)).set_index("resource_id")["k"]
    for p, t in hours.itertuples(index=False):
        mem = loop[(loop["period_id"] == p) & (loop["t"] == t)][["resource_id", "setter_zone", "cost_usd_mwh", "case"]]
        mem = mem.drop_duplicates(["resource_id"])
        mem["pi_m"] = [lmp.get((b, p, t), np.nan) for b in mem["setter_zone"]]
        mem["pi_m_minus_c"] = mem["pi_m"] - mem["cost_usd_mwh"]
        d = disp[(disp["period_id"] == p) & (disp["t"] == t)].set_index("resource_id")
        r = rc[(rc["period_id"] == p) & (rc["t"] == t)].set_index("resource_id")
        mem["g_mw"] = [d["g_mw"].get(m, np.nan) if "g_mw" in d else np.nan for m in mem["resource_id"]]
        mem["discharge_mw"] = [d["discharge_mw"].get(m, np.nan) if "discharge_mw" in d else np.nan for m in mem["resource_id"]]
        mem["charge_mw"] = [d["charge_mw"].get(m, np.nan) if "charge_mw" in d else np.nan for m in mem["resource_id"]]
        mem["K_mw"] = [kcap.get(m, np.nan) for m in mem["resource_id"]]
        mem["rc_g"] = [r["reduced_cost"].get(m, np.nan) for m in mem["resource_id"]]
        print(f"\nmembers {p} t{t} (sorted by |pi_m - c_m|):")
        print(mem.reindex(mem["pi_m_minus_c"].abs().sort_values(ascending=False).index).to_string(index=False))
        rows = ps[(ps["period_id"] == p) & (ps["t"] == t)]
        print("classes that hour:", rows["primary_class"].value_counts().to_dict())


def main(argv: list[str]) -> int:
    runs = sorted({p.parent for a in argv for p in Path(a).rglob("price_setter.csv")})
    if not runs:
        print("no price_setter.csv under", argv)
        return 1
    for run in runs:
        diag(run)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
