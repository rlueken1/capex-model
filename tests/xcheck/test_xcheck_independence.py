"""Gate 5b section 6: the verifier's LP must not import `capex`. Static scan plus a fresh interpreter that imports xlp and
then lists sys.modules."""
from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def test_xlp_source_has_no_capex_import():
    tree = ast.parse((HERE / "xlp.py").read_text())
    names = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            names.append(n.module or "")
    assert names, "scan found no imports"
    assert not [m for m in names if m == "capex" or m.startswith("capex.")], names


def test_importing_xlp_in_a_fresh_interpreter_loads_no_capex_module():
    code = ("import sys; sys.path.insert(0, %r); import xlp; "
            "bad = sorted(m for m in sys.modules if m == 'capex' or m.startswith('capex.')); "
            "print('CAPEX_MODULES', bad); sys.exit(1 if bad else 0)" % str(HERE))
    r = subprocess.run([sys.executable, "-I", "-c", code], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr


def test_xlp_solves_with_ipm_and_crossover():
    """A different algorithm from the model's dual simplex: HiGHS reports IPM iterations and, with crossover on, a basis."""
    sys.path.insert(0, str(HERE))
    import xlp
    p = xlp.read_case(HERE.parents[1] / "cases" / "T5b_screen")
    r = xlp.build_and_solve(p)
    assert r.status == "Optimal" and r.ipm_iters > 0 and r.crossover_iters >= 0 and r.basis_valid
