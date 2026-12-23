"""G6-9a (C6-9, gate-5b.md section 2 `_hgas` row; gate-6.md section 5): annual gas fuel burn of `rts_gmlc_x_hgas` vs the base
`rts_gmlc_x`, per run tag present in both case roots (X0, X<n>, FY<n>; layout as `assemble_roots.py` writes it).

Burn (MMBtu/yr) = sum over gas resources r, periods p, hours t of  w_p * g_{r,p,t} * HR_r * dt
with w_p = periods.csv `weight_blocks` (sum = 122 blocks on every run type), g from dispatch.csv, HR = the case's
`heat_rate_mmbtu_mwh` (the LP's fuel coefficient; equal in both cases), gas = resources with fuel == "gas".

Judged (theorem P2, gate-5b.md section 5: an LP with only the gas cost vector raised has weakly lower weighted gas burn):
**X0** only, where both cases solve the same LP structure (full chronology, w = 1). Pass: burn_hgas <= burn_base * (1 + 1e-6)
(solver tolerance). X<n> / FY<n> rows are reported: the theorem needs identical periods (X<n>; the script says whether
periods.csv matches) and holds for FY<n> only if the X<n> fleets were equal (they are not), so a breach there is a finding,
not a failure. Read-only on run folders; no capex import. Usage: python -I scripts/gate5b/g6_gas_burn.py ROOT_BASE ROOT_HGAS
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

REPO = Path(__file__).resolve().parents[2]
REL_TOL = 1e-6


def gas_ids(case: str) -> set[str]:
    r = pd.read_csv(REPO / "cases" / case / "resources.csv", usecols=["resource_id", "fuel"])
    return set(r.loc[r["fuel"] == "gas", "resource_id"])


def heat_rates(case: str) -> pd.Series:
    r = pd.read_csv(REPO / "cases" / case / "resources.csv", usecols=["resource_id", "heat_rate_mmbtu_mwh"])
    return r.set_index("resource_id")["heat_rate_mmbtu_mwh"]


def burn(run: Path, case: str) -> float:
    """Weighted annual gas burn (MMBtu/yr) of one run folder. FY runs carry built candidates as existing units with the
    candidate's resource id, so the case's resource table still gives fuel and heat rate."""
    gas, hr = gas_ids(case), heat_rates(case)
    w = pd.read_csv(run / "periods.csv", usecols=["period_id", "weight_blocks"]).set_index("period_id")["weight_blocks"]
    d = pd.read_csv(run / "dispatch.csv", usecols=["resource", "period", "t", "g_mw"])
    d = d[d["resource"].isin(gas)]
    missing = set(d["resource"]) - set(hr.index)
    if missing:
        raise SystemExit(f"{run}: gas resources without a heat rate: {sorted(missing)[:5]}")
    return float((d["g_mw"].fillna(0.0) * d["resource"].map(hr) * d["period"].map(w)).sum())


def same_periods(a: Path, b: Path) -> bool:
    cols = ["period_id", "weight_blocks", "source_start_date"]
    return pd.read_csv(a / "periods.csv", usecols=cols).equals(pd.read_csv(b / "periods.csv", usecols=cols))


def main() -> int:
    base, hgas = Path(sys.argv[1]), Path(sys.argv[2])
    print("# G6-9a `_hgas` gas burn vs base (theorem P2; judged on X0 only)")
    print(f"{'tag':6s} {'base MMBtu/yr':>16s} {'hgas MMBtu/yr':>16s} {'hgas/base':>10s}  same periods  verdict")
    tags = sorted({p.name for p in base.iterdir() if (p / "dispatch.csv").exists()}
                  & {p.name for p in hgas.iterdir() if (p / "dispatch.csv").exists()}) if base.exists() and hgas.exists() else []
    if not tags:
        print("no common run folders with dispatch.csv")
        return 0
    judged_fail = False
    for t in tags:
        b, h = burn(base / t, "rts_gmlc_x"), burn(hgas / t, "rts_gmlc_x_hgas")
        sp = same_periods(base / t, hgas / t)
        ok = h <= b * (1 + REL_TOL)
        if t == "X0" or t == "X0r":
            verdict = "PASS" if ok else "FAIL"
            judged_fail |= not ok
        else:
            verdict = "reported: " + ("<= base" if ok else "> base (finding, not a theorem here)")
        print(f"{t:6s} {b:16.1f} {h:16.1f} {h / b if b else float('nan'):10.4f}  {str(sp):12s}  {verdict}")
    print("JUDGED X0: " + ("FAIL" if judged_fail else ("PASS" if any(t.startswith("X0") for t in tags) else "not available")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
