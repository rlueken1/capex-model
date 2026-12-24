"""G7-9 verifier judge (gate-7.md section 5 D7-2 / D7-3; benchmarks.md Q20). Read-only on run folders; thresholds are the
spec numbers. ROOT holds <case>/{X0,X16,FY16}/ run folders (scripts/gate5b/assemble_roots.py layout).

  python scripts/g7/g79_judge.py q20 ROOT CASE [CASE ...]
  python scripts/g7/g79_judge.py robust ROOT CASE [CASE ...]
Exit code 0 always (verdicts are in the text)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

REPO = Path(__file__).resolve().parents[2]
for p in (REPO / "tests", REPO / "scripts", REPO / "scripts/gate5b"):
    sys.path.insert(0, str(p))
import g5pdc as g                              # noqa: E402
import g5b6b_q as q                            # noqa: E402
from g7_8_judge import health_report, pf, q_lines, table  # noqa: E402

Q20_MAX = 0.15


def price_rent(fy, zone: str, mc: float) -> float:
    """sum_p w_p sum_t max(0, lmp - MC) of one zone [$/MW-yr]: the rent of a fully available unit at MC."""
    price = fy.price(zone)
    w = fy.w.reindex(fy.pids).to_numpy()
    return float((w[:, None] * np.maximum(price - mc, 0.0)).sum())


def q20(root: Path, case: str) -> dict:
    d = root / case
    x0, x, fy = (q.load(case, d / t) for t in ("X0", "X16", "FY16"))
    if x0 is None or x is None or fy is None:
        return {"case": case, "verdict": "not judged (run missing)"}
    voll = float(yaml.safe_load((REPO / "cases" / case / "case.yaml").read_text())["voll_usd_mwh"])
    i = q.q17r_inputs(x0, voll)
    res = pd.read_csv(REPO / "cases" / case / "resources.csv").set_index("resource_id")
    pk_ids = res.index[(res["tech"] == i["pk"]) & (res["status"] == "candidate")]
    new = x.t("capacity").set_index("resource_id")["new_mw"].reindex(pk_ids).fillna(0.0)
    rents = fy.t("rents").set_index("resource_id")["rent_cap_usd_mw_yr"]
    built = new[new > 1e-9]
    # cross-check MC = the candidate's own FY variable cost per MWh (i["mc_pk"] blends existing units of the same tech)
    disp = fy.t("dispatch")
    energy = (disp["g_mw"] * disp["period"].map(fy.w)).groupby(disp["resource"]).sum()
    var = fy.t("rents").set_index("resource_id")["variable_cost"]
    mcs = {r: float(var[r] / energy[r]) for r in built.index if energy.get(r, 0.0) > 0}
    mc_c = float(np.mean(list(mcs.values()))) if mcs else i["mc_pk"]
    by_price = pd.Series({r: price_rent(fy, res.loc[r, "zone"], mcs.get(r, mc_c)) for r in pk_ids})
    if len(built):
        assert set(built.index) <= set(rents.index), "a built pk resource has no FY rents row"
        r_fy = float((rents.loc[built.index] * built).sum() / built.sum())
        r_px, how = float((by_price.loc[built.index] * built).sum() / built.sum()), "rents"
    else:                                      # FY drops unbuilt candidates: only prices can give the equal-weight rent
        r_fy = r_px = float(by_price.mean())
        how = "FY prices (X(16) built no pk)"
    model, ref = x.sample(None), fy.sample(None)
    mean = g.mean(ref.mid)
    tail = (g.w1(model.mid, ref.mid) - g.w1(model.mid, ref.mid, 0.95)) / mean
    ratio = (r_fy - i["cfix_pk"]) / i["cfix_pk"]
    ok_health = [health_report(d / t) for t in ("X16", "FY16")]
    return {"case": case, "pk": i["pk"], "X(16) pk MW": f"{built.sum():,.1f}", "X0 pk MW": f"{i['x_pk']:,.1f}",
            "C_fix $/MW-yr": f"{i['cfix_pk']:,.0f}", "R_FY $/MW-yr": f"{r_fy:,.0f}", "from": how,
            "R from FY prices": f"{r_px:,.0f}", "(R-C)/C": f"{ratio:+.4f}", "W1[.95,1]/mean": f"{tail:.4f}",
            "health X16/FY16": "/".join("ok" if h[0] else "FAIL" for h in ok_health),
            "verdict": pf(abs(ratio) <= Q20_MAX)}


def robust(root: Path, case: str) -> tuple[dict, str]:
    p = subprocess.run([sys.executable, "-I", str(REPO / "scripts/gate5b/g5b6b_q.py"), case, str(root / case), "--ns", "16",
                        "--nstar", "16"], capture_output=True, text=True)
    text = p.stdout + (p.stderr[-3000:] if p.returncode else "")
    lines = q_lines(text.split("### X(16)")[-1])
    one = lambda k: "not judged" if k not in lines else pf("FAIL" not in lines[k].split("old Q17")[0] and "PASS" in lines[k])
    # own Q3 row parse: the printed table rows have no leading blank (g7_8_judge.q_lines requires one and so sees no Q3 row)
    block = text.split("### X(16)")[-1]
    q3 = re.findall(r"^\s*(\w+)\s+-?[\d.]+\s+-?[\d.]+\s+[\d.]+\s+[\d.]+\s+(True|False)\b", block, re.M)
    row = {"case": case, "Q3g": "PASS" if "Q3g: PASS" in text else "**FAIL**", "Q2": one("Q2"),
           "Q3": pf(all(ok == "True" for _, ok in q3)) if q3 else "not judged", "Q16": one("Q16"), "Q17r": one("Q17r")}
    health = []
    for t in ("X0", "X16", "FY16"):
        if (root / case / t / "run.json").exists():
            ok, line = health_report(root / case / t)
            health.append(f"- {t} health {pf(ok)}: {line}")
        else:
            health.append(f"- {t}: run missing")
    return row, text + "\n".join(health)


def main() -> int:
    mode, root, cases = sys.argv[1], Path(sys.argv[2]), sys.argv[3:]
    if mode == "q20":
        rows = [q20(root, c) for c in cases]
        print(table(pd.DataFrame(rows).fillna("-")))
        print(f"\nQ20 limit |R-C|/C <= {Q20_MAX}; W1[.95,1]/mean is reported, not judged.")
    else:
        for c in cases:
            row, text = robust(root, c)
            print(table(pd.DataFrame([row])))
            print("\n```\n" + text + "\n```")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
