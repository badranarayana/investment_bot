import math
import sys
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from core.position.config import load_position_config
from core.position.position_sizer import build_position_plan


def test_initial_tranche_quantity_matches_config() -> None:
    config = load_position_config()
    plan = build_position_plan("AAPL", 100, config.tranche_sequence)
    assert plan.tranche_quantity(1) == math.floor(
        plan.max_quantity * config.initial_tranche_pct
    )


def test_tranche_quantities_sum_to_max_quantity_when_even() -> None:
    config = load_position_config()
    plan = build_position_plan("MSFT", 100, config.tranche_sequence)
    total = sum(plan.tranche_quantity(idx + 1) for idx in range(plan.tranche_count))
    assert total == plan.max_quantity


def test_rounding_edge_case_never_exceeds_max_quantity() -> None:
    config = load_position_config()
    plan = build_position_plan("NVDA", 3, config.tranche_sequence)
    quantities = [plan.tranche_quantity(idx + 1) for idx in range(plan.tranche_count)]
    assert sum(quantities) <= plan.max_quantity
    assert quantities[0] >= 1
    assert quantities[-1] == 0


def test_rejects_when_initial_tranche_rounds_below_one() -> None:
    config = load_position_config()
    with pytest.raises(ValueError, match="Initial tranche quantity"):
        build_position_plan("TSLA", 1, config.tranche_sequence)
