"""Price-setter share of hours by class and by marginal technology (docs/gates/README.md; Gate 8 follow-up 14). Read-only.

Usage: python -I scripts/g8/setter_shares.py RUN_DIR [RUN_DIR ...]

Every folder under a RUN_DIR that holds a `price_setter_summary.csv` is reported: a run's top level (a foresight chain: the
decided years) and each `windows/wJ` and `windows/pf`. Hours and weights are the run's own `weighted_hours` (audit: the period
weight of each hour, a tie split equally between the setters, formulation section 4); zone rows use the run's own
`share_weighted_hours`; the system row is weighted by hours over the zones. One markdown table by class and one by technology
(`tech` or `tech/fuel`; `none` = no setting resource) per folder, rows = model year x zone. UNEXPLAINED always has a column.

Exit code: 1 if the shares of a year-zone do not sum to 1 (or disagree with the hours); 2 if no summary table is found; else 0.
"""
from __future__ import annotations

import csv
import sys
from collections import defaultdict
from pathlib import Path

NAME = "price_setter_summary.csv"
TOL = 1e-9
SYSTEM = "system"


def technology(row: dict) -> str:
    tech, fuel = row["tech"], row["fuel"]
    return tech if fuel in ("", "none", tech) else f"{tech}/{fuel}"


def shares(rows: list[dict]) -> tuple[dict, dict, dict, list[str]]:
    """({(year, zone): {class: share}}, {(year, zone): {technology: share}}, {(year, zone): hours}, problems)."""
    hours: dict = defaultdict(float)
    own: dict = defaultdict(float)
    by_class: dict = defaultdict(lambda: defaultdict(float))
    by_tech: dict = defaultdict(lambda: defaultdict(float))
    parts = []
    for r in rows:
        key = (r.get("year") or "-", r["zone"])
        h, s = float(r["weighted_hours"]), float(r["share_weighted_hours"])
        hours[key] += h
        own[key] += s
        parts.append((key, r["class"], technology(r), h, s))
    problems = [f"year {y} zone {z}: share_weighted_hours sums to {v!r}" for (y, z), v in own.items() if not abs(v - 1.0) <= TOL]
    for key, cls, tech, h, s in parts:
        if not abs(s - h / hours[key]) <= TOL:
            problems.append(f"year {key[0]} zone {key[1]} {cls} {tech}: share {s!r} != hours share {h / hours[key]!r}")
        by_class[key][cls] += s
        by_tech[key][tech] += s
    # system rows, weighted by hours
    total: dict = defaultdict(float)
    for (year, _), h in hours.items():
        total[year] += h
    for key, cls, tech, h, _ in parts:
        by_class[(key[0], SYSTEM)][cls] += h / total[key[0]]
        by_tech[(key[0], SYSTEM)][tech] += h / total[key[0]]
    hours.update({(year, SYSTEM): h for year, h in total.items()})
    return by_class, by_tech, hours, problems


def markdown(table: dict, hours: dict, first: tuple[str, ...] = ()) -> str:
    cols = [*first, *sorted({c for v in table.values() for c in v} - set(first))]
    out = ["| year | zone | weighted hours | " + " | ".join(cols) + " |", "|" + "---|" * (len(cols) + 3)]
    for key in sorted(table, key=lambda k: (k[0], k[1] == SYSTEM, k[1])):
        cells = [f"{table[key].get(c, 0.0):.4f}" for c in cols]
        out.append(f"| {key[0]} | {key[1]} | {hours[key]:,.1f} | " + " | ".join(cells) + " |")
    return "\n".join(out)


def report(path: Path, label: str) -> tuple[str, list[str]]:
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    by_class, by_tech, hours, problems = shares(rows)
    if not rows:
        problems = ["no rows"]
    text = (f"### {label}\n\nBy price-setter class (share of weighted hours)\n\n{markdown(by_class, hours, ('UNEXPLAINED',))}\n\n"
            f"By marginal technology (share of weighted hours)\n\n{markdown(by_tech, hours)}\n")
    return text, [f"{label}: {p}" for p in problems]


def main(argv: list[str]) -> int:
    found = [(p, f"{Path(root).name}/{p.parent.relative_to(root).as_posix()}".removesuffix("/."))
             for root in argv for p in sorted(Path(root).rglob(NAME))]
    if not found:
        print(f"no {NAME} under {argv}", file=sys.stderr)
        return 2
    problems: list[str] = []
    print("## Price-setter shares by model year and zone\n")
    for path, label in found:
        text, bad = report(path, label)
        print(text)
        problems += bad
    for p in problems:
        print(f"SHARE CHECK FAIL {p}", file=sys.stderr)
    print(f"Share rows sum to 1 in {len(found)} table(s): {'FAIL' if problems else 'PASS'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
