"""G7-10a: the reduced-zone fallback case `rts_gmlc_x_lcstor_1z` loads and conserves the capacity of its source case."""
from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from capex.data import load_case

CASES = Path(__file__).resolve().parents[1] / "cases"


def test_one_zone_and_capacity_conserved():
    load_case(CASES / "rts_gmlc_x_lcstor_1z")
    res = {c: pd.read_csv(CASES / c / "resources.csv") for c in ("rts_gmlc_x_lcstor", "rts_gmlc_x_lcstor_1z")}
    full, one = res["rts_gmlc_x_lcstor"], res["rts_gmlc_x_lcstor_1z"]
    assert set(one["zone"]) == {"rts"}
    for col in ("k0_mw", "e0_mwh", "xmax_mw", "xmax_mwh"):
        assert one.groupby(["status", "tech"])[col].sum().to_dict() == pytest.approx(full.groupby(["status", "tech"])[col].sum().to_dict())
    load = [pd.read_csv(CASES / c / "load.csv")["demand_mw"].sum() for c in ("rts_gmlc_x/", "rts_gmlc_x_lcstor_1z")]
    assert load[1] == pytest.approx(load[0])
