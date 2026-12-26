"""G9-8b: Z with pooling on against off (formulation 7.3.16 A.7) on the Gate 8 golden set and the reserve cases.

  python scripts/g9/pool_identity.py [CASE ...] [--switch K=V ...] [--option K=V ...] [--set NAME]
Each case is loaded as committed (reserves as declared; with reserves on, `reserves.tiebreak_eps: 0`, because the grades differ
between the two resource lists), `--switch` merged. The unpooled case is `Case.unpooled`; the pooled one is `capex.pool.transform`
of it, called directly, so a case declared below F-0.10 is pooled here although no case key can switch that on. Both are
solved with the solver of the case. Prints Z both ways, the relative difference, the resource counts and the solve times.
Exit code 1 when a difference exceeds 1e-9 rel or `pool.identity` fails.
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "src"), str(REPO / "scripts")]
import gate5b_run  # noqa: E402
from capex import pool  # noqa: E402
from capex.audit.pools import pool_checks  # noqa: E402
from capex.data import load_case  # noqa: E402
from capex.run import solve_case  # noqa: E402

TOL_REL = 1e-9
CLUSTERED = {"ts.mode": "clustered", "ts.n_periods": 12}
# (case, overrides). `toys`: no pool expected. `rts`: the RTS cases, at 12 periods where the committed full year is an expansion.
SETS: dict[str, list[tuple[str, dict]]] = {
    "toys": [(c, {}) for c in ("T1", "T2a", "T2b", "T2c", "T3a", "T3b", "T4", "pjm5bus", "T7b", "T7h", "T8b", "genx_3zone")],
    "rts": [("rts_gmlc", {}), ("rts_gmlc_px", {}), ("rts_gmlc_px_cp", {}), ("rts_gmlc_x", CLUSTERED),
            ("rts_gmlc_x_lcstor", CLUSTERED), ("rts_gmlc_x_lcstor_1z", CLUSTERED)],
    "res": [("rts_gmlc_res", {}), ("rts_gmlc_x_res", CLUSTERED), ("rts_gmlc_x_lcstor_1z_res", CLUSTERED)]}


def compare(name: str, overrides: dict, options: dict) -> tuple[str, bool]:
    """(table row, both runs agree) of one case."""
    reserves = (yaml.safe_load((REPO / "cases" / name / "case.yaml").read_text()).get("switches") or {}).get("reserves.enabled")
    switches = overrides | ({"reserves.tiebreak_eps": 0} if reserves in ("on", True) else {})
    with tempfile.TemporaryDirectory() as tmp:
        plain = load_case(gate5b_run.stage_case(name, "case", switches, options, Path(tmp), None)).unpooled
    pooled = pool.transform(plain)
    off = solve_case(plain)
    on = solve_case(pooled) if pooled.pool else off                     # no pool: the transform returns the case itself
    gap = (on.z_total - off.z_total) / max(abs(off.z_total), 1.0)
    health = pool_checks(on)
    ok = abs(gap) <= TOL_REL and all(r["status"] == "pass" for r in health)
    n_in, n_lp = (len(c.gen.ids) + len(c.storage.ids) for c in (plain, pooled))
    return (f"| {name} | {plain.formulation_version} | {n_in} -> {n_lp} | {off.z_total!r} | {on.z_total!r} | {gap:.2e} | "
            f"{off.sol.solve_time_s:.1f} | {on.sol.solve_time_s:.1f} | {health[0]['status'] if health else 'no pool'} |"), ok


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*")
    parser.add_argument("--set", choices=list(SETS))
    parser.add_argument("--switch", action="append", default=[])
    parser.add_argument("--option", action="append", default=[])
    args = parser.parse_args(argv)
    extra, options = gate5b_run.parse_pairs(args.switch), gate5b_run.parse_pairs(args.option)
    todo = [(c, {}) for c in args.cases] + (SETS[args.set] if args.set else [])
    print("| case | version | resources | Z off | Z on | rel diff | solve off s | solve on s | pool.identity |\n|" + "---|" * 9)
    agree = True
    for name, overrides in todo:
        row, ok = compare(name, overrides | extra, options)
        agree &= ok
        print(row, flush=True)
    return 0 if agree else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
