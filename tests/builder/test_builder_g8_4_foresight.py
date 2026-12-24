"""Builder's unit tests of the G8-4 internals (formulation 7.0.11): window partition, switch parsing and the ragged
column block. Plain mechanics only: the tests that judge the foresight feature are the verifier's (G8-3)."""
from __future__ import annotations

import numpy as np
import pytest

from capex.errors import DataError
from capex.model import Block, RaggedBlock, _Layout
from capex.multiyear import foresight
from capex.multiyear.config import MyConfig, read_config


def _cfg(n: int, k: int) -> MyConfig:
    return MyConfig(tuple(range(2025, 2025 + n)), 1, 0.05, "truncate", "rolling", k)


@pytest.mark.parametrize("n,k", [(1, 1), (2, 1), (3, 1), (3, 2), (3, 3), (3, 5), (6, 4)])
def test_windows_partition_the_years(n, k):
    cfg = _cfg(n, k)
    windows = foresight.windows(cfg)
    assert len(windows) == max(1, n - k + 1)
    assert [w.index for w in windows] == list(range(1, len(windows) + 1))
    assert all(w.years == cfg.years[w.first:w.last + 1] and len(w.years) == min(k, n - w.first) for w in windows)
    assert [w.final for w in windows] == [False] * (len(windows) - 1) + [True]
    decided = [y for w in windows for y in foresight.decided_years(w)]
    assert tuple(decided) == cfg.years                                   # every year is decided exactly once, in order
    assert all(foresight.fixed_after(w) == foresight.decided_years(w) for w in windows)


def test_cost_horizon_and_window_config():
    cfg = MyConfig((2025, 2030, 2040), 7, 0.05, "truncate", "rolling", 2)
    first, last = foresight.windows(cfg)
    assert foresight.cost_horizon(cfg, first) == 2039 and foresight.cost_horizon(cfg, last) == 2046
    assert foresight.window_config(cfg, first).tail == 10 and foresight.window_config(cfg, first).years == (2025, 2030)
    assert foresight.window_config(cfg, last) == MyConfig((2030, 2040), 7, 0.05, "truncate", "rolling", 2)


def test_sunk_cost_zeroes_fixed_columns_only():
    cost, fixed = np.array([[1.0, 2.0], [3.0, 4.0]]), np.array([[True, False], [False, True]])
    assert foresight.sunk_cost(cost, fixed).tolist() == [[0.0, 2.0], [3.0, 0.0]]


def _manifest(version: str = "F-0.9", **switches) -> dict:
    base = {"my.mode": "multi", "my.years": [2025, 2026, 2027], "my.discount_rate": 0.05}
    return {"formulation_version": version, "switches": base | switches}


def test_read_config_foresight_values():
    assert read_config(_manifest()).foresight == "perfect" and read_config(_manifest()).window is None
    myopic = read_config(_manifest(**{"my.foresight": "myopic"}))
    assert (myopic.foresight, myopic.window, myopic.regret) == ("myopic", 1, True)
    rolling = read_config(_manifest(**{"my.foresight": "rolling", "my.foresight_window": 2, "my.regret": False}))
    assert (rolling.foresight, rolling.window, rolling.regret) == ("rolling", 2, False)
    assert read_config(_manifest("F-0.8", **{"my.foresight": "perfect", "my.ts": "shared"})).foresight == "perfect"


@pytest.mark.parametrize("version,switches", [
    ("F-0.8", {"my.foresight": "myopic"}),
    ("F-0.8", {"my.foresight": "rolling", "my.foresight_window": 2}),
    ("F-0.9", {"my.foresight": "rolling"}),
    ("F-0.9", {"my.foresight": "rolling", "my.foresight_window": 0}),
    ("F-0.9", {"my.foresight": "rolling", "my.foresight_window": True}),
    ("F-0.9", {"my.foresight": "myopic", "my.foresight_window": 1}),
    ("F-0.9", {"my.foresight_window": 2}),
    ("F-0.9", {"my.regret": "on"}),
    ("F-0.9", {"my.foresight": "myopic", "my.regret": "maybe"}),
    ("F-0.9", {"my.foresight": "sometimes"}),
    ("F-0.9", {"my.ts": "per_year"}),                       # not built until G8-6
    ("F-0.9", {"my.eoh": "perpetuity"}),                    # F8-0-5 rule: not built until G8-6
])
def test_read_config_rejects(version, switches):
    with pytest.raises(DataError):
        read_config(_manifest(version, **switches))


def test_f08_perpetuity_still_loads():
    assert read_config(_manifest("F-0.8", **{"my.eoh": "perpetuity"})).eoh == "perpetuity"


def test_ragged_block_members_positions_and_views():
    layout = _Layout()
    layout.add("first", ("resource",), (("a", "b"),))
    present = np.array([[True, False, True], [False, True, True]])
    block = layout.add("x", ("resource", "vintage"), (("g", "h"), (2025, 2026, 2027)), present)
    assert isinstance(block, RaggedBlock) and block.size == 4 and layout.size == 6
    assert block.idx(np.array([0, 0, 1, 1]), np.array([0, 2, 1, 2])).tolist() == [2, 3, 4, 5]
    with pytest.raises(IndexError):
        block.idx(0, 1)
    vec = np.arange(6.0)
    assert block.view(vec).tolist() == [[2.0, 0.0, 3.0], [0.0, 4.0, 5.0]]
    assert block.members(np.arange(6.0).reshape(2, 3)).tolist() == [0.0, 2.0, 4.0, 5.0]
    assert list(zip(block.frame()["resource"], block.frame()["vintage"])) == [("g", 2025), ("g", 2027), ("h", 2026), ("h", 2027)]


def test_full_presence_gives_a_plain_block():
    layout = _Layout()
    block = layout.add("x", ("resource", "vintage"), (("g",), (2025, 2026)), np.ones((1, 2), bool))
    assert type(block) is Block and block.members(np.array([[1.0, 2.0]])).tolist() == [1.0, 2.0]
    assert block.at(np.array([0, 1])).tolist() == [0, 1]
