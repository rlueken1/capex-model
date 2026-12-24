"""G7-1 (D7-1): re-solve every golden case with the current code and solver defaults, compare each to its stored golden
(scripts/g7/presolve_compare.py), and with --refresh overwrite the goldens once (DECISIONS 102(2), 63(13)).

  PYTHONPATH=src python scripts/g7/golden_rerun.py OUT_DIR [--refresh]

Goldens: tests/golden/gate2/{T1,T2a,T2b,T2c,T3a,T3b,T4} (run_case of cases/C; files = canonical outputs + components.json)
and tests/golden/gate3/pjm5bus/{angle,ptdf} (cases/pjm5bus staged with switches exactly {tx.model: dcpf, tx.dcpf_form: F,
tx.ref_bus: A}, as tests/golden/gate3/pjm5bus/SOURCE.txt). run.json is never stored. Writes OUT_DIR/compare.md.
"""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from presolve_compare import compare, md  # noqa: E402
from capex.run import run_case  # noqa: E402

LOOP = "price_setter.loop_interval"
GATE2 = ["T1", "T2a", "T2b", "T2c", "T3a", "T3b", "T4"]


def stage_pjm5(form: str, root: Path) -> Path:
    st = root / f"stage_{form}" / "cases" / "pjm5bus"
    if st.exists():
        shutil.rmtree(st.parents[1])
    shutil.copytree(REPO / "cases" / "pjm5bus", st)
    (st.parents[1] / "data").symlink_to(REPO / "data")
    cy = st / "case.yaml"
    c = yaml.safe_load(cy.read_text())
    c["switches"] = {"tx.model": "dcpf", "tx.dcpf_form": form, "tx.ref_bus": "A"}
    cy.write_text(yaml.safe_dump(c, sort_keys=False))
    return st


def main() -> None:
    out = Path(sys.argv[1])
    refresh = "--refresh" in sys.argv
    out.mkdir(parents=True, exist_ok=True)
    jobs = [(f"gate2/{c}", REPO / "cases" / c, REPO / "tests" / "golden" / "gate2" / c, True) for c in GATE2]
    jobs += [(f"gate3/pjm5bus/{f}", stage_pjm5(f, out), REPO / "tests" / "golden" / "gate3" / "pjm5bus" / f, False)
             for f in ("angle", "ptdf")]
    report, summary = ["# G7-1 golden re-solve (presolve on) vs stored goldens\n"], []
    for name, case, gold, comps in jobs:
        run = out / "runs" / name.replace("/", "_")
        if run.exists():
            shutil.rmtree(run)
        _, _, fp = run_case(case, run)
        if comps:
            (run / "components.json").write_text(json.dumps(fp.components, sort_keys=True, indent=1) + "\n")
        (run / "run.json").rename(out / (name.replace("/", "_") + ".run.json"))
        r = compare(gold, run)
        report.append(md(name, r))
        summary.append((name, r["pass"], r["z_rel"], [f["file"] for f in r["files"]]))
        if refresh:
            for p in gold.iterdir():
                if p.is_file() and p.name != "SOURCE.txt":
                    p.unlink()
            for p in run.iterdir():
                shutil.copy2(p, gold / p.name)
            if not comps:   # pjm5 golden keeps the Gate-3 health row set; tests/test_g4_pjm5_golden.py drops the F-0.4 row
                for f, key in (("health.csv", LOOP + ","), ("health_report.md", "| " + LOOP + " |")):
                    q = gold / f
                    q.write_text("".join(ln for ln in q.read_text().splitlines(keepends=True) if not ln.startswith(key)))
    (out / "compare.md").write_text("\n".join(report))
    for s in summary:
        print(s)


if __name__ == "__main__":
    main()
