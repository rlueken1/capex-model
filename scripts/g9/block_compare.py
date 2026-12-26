"""G9-8c: compare two `res_run.py run --out` folders of one run, the monolithic solve (--blocks off) and the solve by blocks.

  python scripts/g9/block_compare.py DIR_MONO DIR_BLOCKS
Prints Z both ways, the largest price differences, totals by technology, health, unexplained price hours and times. Exit code 1 when
Z or Z_net differs by more than 1e-9 relative, a run did not end `ok`, or the second run was not solved by blocks. Prices and
technology totals are printed, not judged: where the optimum is not unique the two solves may return different optimal vertices.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TOL_REL, PRICE_TOL = 1e-9, 1e-6                                     # price differences above PRICE_TOL $/MWh are counted
PRICES = {"energy price": ("zone_hourly", "lmp_usd_mwh"), "reserve price": ("reserve_prices", "price_usd_mwh")}


def relative(a: float, b: float) -> float:
    return abs(a - b) / max(abs(a), 1.0)


def price_row(label: str, table: str, column: str, folders: list[Path]) -> tuple[str, str, str, str] | None:
    files = [f / "run" / f"{table}.csv.gz" for f in folders]
    if not all(f.exists() for f in files):
        return None
    whole, split = (pd.read_csv(f)[column].to_numpy() for f in files)
    gap = np.abs(whole - split)
    return label, f"mean {whole.mean():.6f}", f"mean {split.mean():.6f}", f"max {gap.max():.2e}, {int((gap > PRICE_TOL).sum())} of {len(gap)} differ"


def share_gap(whole: dict, split: dict) -> str:
    shares = [{(r.get("year"), r["tech"]): r["share"] for r in s["generation_share_by_tech"]} for s in (whole, split)]
    return f"max {max(abs(shares[0][k] - shares[1][k]) for k in shares[0]):.2e}"


def rows(whole: dict, split: dict, folders: list[Path]) -> list[tuple[str, str, str, str]]:
    out = [(k, f"{whole[k]!r}", f"{split[k]!r}", f"rel {relative(whole[k], split[k]):.2e}") for k in ("z_total_usd_yr", "z_net_usd_yr")]
    out += [r for r in (price_row(label, *source, folders) for label, source in PRICES.items()) if r]
    out.append(("generation share by technology", "", "", share_gap(whole, split)))
    out += [(k, str(whole.get(k)), str(split.get(k)), "") for k in ("health_counts", "unexplained_energy_hours", "unexplained_reserve_hours")]
    out += [(k, f"{whole[k]:.2f}", f"{split[k]:.2f}", f"{whole[k] / split[k]:.2f} x faster") for k in ("solve_time_s", "wall_s")]
    how = split["blocks"]
    return out + [("solved as", whole["blocks"]["mode"], f"{how['mode']}, {how['blocks']} blocks, {how['workers']} workers", how["reason"] or "")]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("monolithic", type=Path)
    parser.add_argument("blocks", type=Path)
    args = parser.parse_args(argv)
    folders = [args.monolithic, args.blocks]
    whole, split = (json.loads((f / "summary.json").read_text()) for f in folders)
    print(f"COMPARE {whole['case']} {whole['set']} {whole['mode']}: {whole['status']} / {split['status']}")
    if not (whole["status"] == split["status"] == "ok"):
        return 1
    print("| quantity | monolithic | by blocks | difference |\n|---|---|---|---|")
    print("\n".join("| " + " | ".join(r) + " |" for r in rows(whole, split, folders)))
    same = all(relative(whole[k], split[k]) <= TOL_REL for k in ("z_total_usd_yr", "z_net_usd_yr"))
    return 0 if same and split["blocks"]["mode"] == "blocks" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
