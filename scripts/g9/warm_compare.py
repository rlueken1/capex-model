"""G9-8d: compare two `res_run.py run --out` folders of one run, the cold solve and the warm start (formulation 7.3.16 D.2 item 7).

  python scripts/g9/warm_compare.py DIR_COLD DIR_WARM DIR_SOURCE
Prints Z both ways, the prices that differ in hours whose price is unique, prices outside the cold run's price_lo..price_hi in the
other hours, health, iterations and times, also against the source run (the reserves-off twin). Exit code 1 when Z or Z_net
differs by more than 1e-9 relative, the health statuses differ, a run did not end `ok`, or the warm start was not used. Prices are
printed, not judged: a price can be non-unique without an interval in the price-setter table.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from block_compare import PRICE_TOL, TOL_REL, relative  # noqa: E402

Z_KEYS = ("z_total_usd_yr", "z_net_usd_yr")
SETTERS = {"energy price": "price_setter", "reserve price": "reserve_price_setter"}


def kept_table(folder: Path, name: str) -> pd.DataFrame | None:
    path = folder / "run" / f"{name}.csv.gz"
    return pd.read_csv(path) if path.exists() else None


def price_row(label: str, table: str, cold_dir: Path, warm_dir: Path) -> tuple[str, str, str, str] | None:
    """Hours whose cold price has no interval must agree; the others must lie inside it."""
    cold, warm = (kept_table(folder, table) for folder in (cold_dir, warm_dir))
    if cold is None or warm is None:
        return None
    lo, hi = (pd.to_numeric(cold[c], errors="coerce") for c in ("price_lo", "price_hi"))
    tied, gap = (lo < hi).to_numpy(), (cold["price"] - warm["price"]).abs().to_numpy()
    outside = tied & ((warm["price"] < lo - PRICE_TOL) | (warm["price"] > hi + PRICE_TOL)).to_numpy()
    unique = gap[~tied]
    return (label, f"mean {cold['price'].mean():.6f}", f"mean {warm['price'].mean():.6f}",
            f"unique hours: {int((unique > PRICE_TOL).sum())} of {len(unique)} differ, max {np.max(unique, initial=0.0):.2e}; "
            f"tied hours: {int((gap[tied] > PRICE_TOL).sum())} of {int(tied.sum())} differ, {int(outside.sum())} outside the interval")


def health_gap(cold_dir: Path, warm_dir: Path) -> list[str]:
    """Checks whose status is not the cold run's."""
    cold, warm = (kept_table(folder, "health").set_index("check_id")["status"].to_dict() for folder in (cold_dir, warm_dir))
    return sorted(k for k in cold.keys() | warm.keys() if cold.get(k) != warm.get(k))


def rows(cold: dict, warm: dict, source: dict, folders: list[Path]) -> list[tuple[str, str, str, str]]:
    out = [(k, f"{cold[k]!r}", f"{warm[k]!r}", f"rel {relative(cold[k], warm[k]):.2e}") for k in Z_KEYS]
    out += [r for r in (price_row(label, table, *folders) for label, table in SETTERS.items()) if r]
    out += [(k, str(cold.get(k)), str(warm.get(k)), "") for k in ("health_counts", "unexplained_energy_hours", "unexplained_reserve_hours")]
    before, after = (s["iterations"]["simplex"] for s in (cold, warm))
    out.append(("simplex iterations", f"{before:,}", f"{after:,}", f"{before / max(after, 1):.2f} x fewer"))
    for k in ("solve_time_s", "wall_s"):
        out.append((k, f"{cold[k]:.2f}", f"{warm[k]:.2f}", f"{cold[k] / warm[k]:.2f} x faster"))
        out.append((f"{k} / source run ({source[k]:.2f} s)", f"{cold[k] / source[k]:.2f}", f"{warm[k] / source[k]:.2f}", ""))
    how = warm["blocks"]
    return out + [("solved as", cold["blocks"]["mode"], f"{how['mode']}, {how['workers']} workers", f"warm start: {warm['warm_start']}")]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("cold", "warm", "source"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args(argv)
    cold, warm, source = (json.loads((f / "summary.json").read_text()) for f in (args.cold, args.warm, args.source))
    print(f"COMPARE WARM {cold['case']} {cold['set']} {cold['mode']} from {source['set']}: {cold['status']} / {warm['status']}, source {source['status']}")
    if not (cold["status"] == warm["status"] == source["status"] == "ok"):
        return 1
    print("| quantity | cold | warm | difference |\n|---|---|---|---|")
    print("\n".join("| " + " | ".join(r) + " |" for r in rows(cold, warm, source, [args.cold, args.warm])))
    changed = health_gap(args.cold, args.warm)
    print(f"health statuses that differ: {', '.join(changed) or 'none'}")
    same = all(relative(cold[k], warm[k]) <= TOL_REL for k in Z_KEYS)
    return 0 if same and not changed and warm["warm_start"]["used"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
