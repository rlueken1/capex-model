#!/usr/bin/env python3
"""List blank or unverified ('verify'/'recalled'/'from memory') provenance cells over every cases/*/.

Usage: python scripts/provenance_audit.py REPO_ROOT [--out cells.csv]
Read-only on REPO_ROOT. Checks:
  blank    - a provenance column (docs/data-schema.md section 0) is present but empty
             (est_level only when method is derived/estimated);
  verify   - any cell, or any line of a non-CSV text file, matching the pattern below;
  no_meta  - a load/availability/fuel_prices series of a case.yaml with no row in its _meta table.
"""
import argparse
import csv
import re
from pathlib import Path

import pandas as pd
import yaml

FIELDS = ["source_id", "vintage", "retrieved", "method", "basis", "confidence"]
PATTERN = re.compile(r"\bverify\b|\brecall(?:ed)?\b|from memory|not looked up", re.I)
SERIES = {"load": "zone", "availability": "resource_id", "fuel_prices": "fuel_hub"}
TEXT_SUFFIXES = {".md", ".yaml", ".yml"}


def read(path):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def snippet(text):
    m = PATTERN.search(text)
    start = max(m.start() - 80, 0) if m else 0
    return " ".join(text[start:start + 160].split())


def row_key(df, i):
    r = df.iloc[i]
    if "table" in df and "row_key" in df:
        return f"{r['table']}/{r['row_key']}/{r.get('column', '')}"
    for c in ("id", "resource_id", "link_id", "zone_id", "zone", "fuel_hub", "finance_class", "class", "year", "period_id"):
        if c in df:
            return r[c]
    return f"line{i + 2}"


def audit_csv(path):
    df = read(path)
    cols = [c for c in FIELDS if c in df]
    if cols and "est_level" in df:
        cols.append("est_level")
    for c in cols:
        blank = df[c].str.strip() == ""
        if c == "est_level":
            if "method" not in df:
                continue
            blank &= df["method"].isin(["derived", "estimated"])
        for i in blank.to_numpy().nonzero()[0]:
            yield row_key(df, i), c, "blank", ""
    # A missing est_level column is as blank as an empty cell.
    if "method" in df and "est_level" not in df:
        for i in df["method"].isin(["derived", "estimated"]).to_numpy().nonzero()[0]:
            yield row_key(df, i), "est_level", "blank", "column absent"
    if path.name.split(".")[0] in SERIES and "source_id" not in df:
        return  # numeric series
    for c in df.columns:
        for i in df[c].str.contains(PATTERN).to_numpy().nonzero()[0]:
            yield row_key(df, i), c, "verify", snippet(df[c].iat[i])


def audit_series(case_dir):
    spec = case_dir / "case.yaml"
    if not spec.exists():
        return
    tables = yaml.safe_load(spec.read_text()).get("tables", {})
    for name, key in SERIES.items():
        if name not in tables:
            continue
        data = (case_dir / tables[name]["file"]).resolve()
        meta_name = f"{name}_meta"
        meta = ((case_dir / tables[meta_name]["file"]).resolve() if meta_name in tables
                else data.with_name(f"{meta_name}.csv"))
        have = set(read(meta)[key]) if meta.exists() else set()
        for s in sorted(set(read(data)[key]) - have):
            yield f"{name}.csv", s, meta_name, "no_meta", ""


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("root", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    rows = []
    for case in sorted(p for p in (a.root / "cases").iterdir() if p.is_dir()):
        for f in sorted(case.rglob("*")):
            rel = str(f.relative_to(case))
            if f.name.endswith((".csv", ".csv.gz")):
                # vendored upstream files under cases/raw are data, not provenance tables
                if case.name == "raw" and f.name != "MANIFEST.csv":
                    continue
                rows += [(case.name, rel, *x) for x in audit_csv(f)]
            elif f.suffix in TEXT_SUFFIXES:
                for n, line in enumerate(f.read_text(errors="replace").splitlines(), 1):
                    if PATTERN.search(line):
                        rows.append((case.name, rel, f"line{n}", "text", "verify", snippet(line)))
        rows += [(case.name, *x) for x in audit_series(case)]
    out = pd.DataFrame(rows, columns=["case", "file", "row_key", "field", "issue", "text"])
    if a.out:
        out.to_csv(a.out, index=False, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
    print(out.groupby(["case", "issue"]).size().unstack(fill_value=0).to_string() if len(out) else "no findings")
    print("total", len(out))


if __name__ == "__main__":
    main()
