"""G7-7a data smoke: the three RTS multi-year cases load (and pass `prm.precheck`). No solve."""
from pathlib import Path

import pytest

from capex.data import load_case

CASES = Path(__file__).resolve().parents[1] / "cases"


@pytest.mark.parametrize("case_id,years,prm", [("rts_gmlc_x_my", (2025, 2030, 2035, 2040), False),
                                               ("rts_gmlc_x_my_prm", (2025, 2030, 2035, 2040), True),
                                               ("rts_gmlc_x_my_collapse", (2025, 2026, 2027, 2028), False)])
def test_case_loads(case_id, years, prm):
    case = load_case(CASES / case_id)
    assert case.my.cfg.years == years
    assert (case.prm is not None) is prm
    assert case.tables["existing_by_year"]["basis"].str.contains("F7-0-2").all()
