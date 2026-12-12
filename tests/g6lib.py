"""Gate 6 verifier library (G6-2). Written from docs/formulation.md F-0.7 (sections 0, 7.1.3a, 7.1.8, 7.1.9, 8 hook 13, 10 T6s),
docs/gates/gate-6.md (sections 2-3) and DECISIONS 94-95 only. Nothing here reads src/capex/ts.

* `t6s_load`, `stage_t6s`: the T6s toy (formulation section 10) as a full-year (366 d, J = 122) source case built from the
  cases/T6_forced skeleton: one zone, one existing coal unit, no VRE, constant fuel price, load 100 MW with the spike hours.
* `ref_select`: OWN reference implementation of the section 7.1.3a selection (T*, c_j, greedy list, k_eff, coverage).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

import g5lib as g

NB, HB = 122, 72

# (block j, hours h 1-based inclusive range, MW) of the T6s main case (formulation section 10)
T6S_SPIKES = [(50, (40, 40), 200.0), (60, (37, 41), 180.0), (61, (37, 39), 170.0), (70, (37, 40), 175.0), (80, (37, 38), 190.0)]
T6S_B_SPIKES = [(50, (40, 40), 200.0), (60, (37, 41), 180.0), (61, (37, 39), 170.0), (70, (37, 41), 180.0), (80, (37, 38), 190.0)]


def t6s_nl(spikes) -> np.ndarray:
    """(122, 72) system net load (= load: no VRE) of the T6s toy, 100 MW flat except the spike hours."""
    nl = np.full((NB, HB), 100.0)
    for j, (h0, h1), mw in spikes:
        nl[j - 1, h0 - 1:h1] = mw
    return nl


def ref_select(nl: np.ndarray, H: int, k: int, forced=()) -> dict:
    """Reference of formulation 7.1.3a. nl: (J, 72) system net load of the FULL blocks; forced: 1-based blocks already in F.
    Returns T* (list of (j, h), 1-based), L*, c (dict j -> count), greedy list (<= k), k_eff, coverage."""
    J = nl.shape[0]
    if H > J * HB:
        raise ValueError("H > J*72")
    order = sorted(((-nl[j, h], j + 1, h + 1) for j in range(J) for h in range(HB)))   # NL desc, ties (j, h) ascending
    tstar = [(j, h) for _, j, h in order[:H]]
    lstar = -order[H - 1][0]
    c: dict[int, int] = {}
    for j, _ in tstar:
        c[j] = c.get(j, 0) + 1
    cand = sorted((j for j in c if j not in set(forced)), key=lambda j: (-c[j], -nl[j - 1].max(), j))
    picked = cand[:k]
    covered = sum(c.get(j, 0) for j in set(forced) | set(picked))
    return dict(tstar=tstar, lstar=lstar, c=c, picked=picked, k_eff=len(picked), coverage=covered / H)


def _edit_t6s(spikes):
    def edit(cd: Path) -> None:
        nl = t6s_nl(spikes)
        per = pd.read_csv(cd / "periods.csv")
        rows = [("A", pid, t + 1, float(nl[j, t])) for j, pid in enumerate(per["period_id"]) for t in range(HB)]
        pd.DataFrame(rows, columns=["zone", "period_id", "t", "demand_mw"]).to_csv(cd / "load.csv", index=False)
        res = pd.read_csv(cd / "resources.csv")
        res[res["resource_id"] == "coal_1"].to_csv(cd / "resources.csv", index=False)      # one existing thermal, no VRE
        av = pd.read_csv(cd / "availability.csv")
        av.iloc[0:0].to_csv(cd / "availability.csv", index=False)
        am = pd.read_csv(cd / "availability_meta.csv")
        am.iloc[0:0].to_csv(cd / "availability_meta.csv", index=False)
        fp = pd.read_csv(cd / "fuel_prices.csv")
        fp = fp[fp["fuel_hub"] == "coal_hub"] if (fp["fuel_hub"] == "coal_hub").any() else fp.iloc[0:0]
        fp.to_csv(cd / "fuel_prices.csv", index=False)
    return edit


def stage_t6s(tmp: Path, name: str, switches: dict, spikes=T6S_SPIKES, version: str = "F-0.7") -> Path:
    return g.stage_t6(tmp, "T6_forced", name, switches, version=version, edit=_edit_t6s(spikes))


def block_of(per: pd.DataFrame) -> pd.Series:
    return pd.Series([g.block_of_date(str(d), 2020) for d in per["source_start_date"]], index=per.index)
