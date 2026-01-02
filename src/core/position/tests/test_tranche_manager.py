import sys
from pathlib import Path

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from core.position.config import load_position_config
from core.position.models import PositionState, TrancheState
from core.position.position_sizer import build_position_plan
from core.position.tranche_manager import can_add_tranche


def _build_plan(max_quantity: int = 100):
    config = load_position_config()
    plan = build_position_plan("AAPL", max_quantity, config.tranche_sequence)
    return config, plan


def _build_state(plan, tranche_count: int, avg_entry_price: float = 100.0) -> PositionState:
    tranches = tuple(
        TrancheState(
            tranche_number=index + 1,
            quantity=plan.tranche_quantity(index + 1),
            entry_price=avg_entry_price,
        )
        for index in range(tranche_count)
    )
    total_quantity = sum(tranche.quantity for tranche in tranches)
    avg_price = avg_entry_price if total_quantity > 0 else 0.0
    return PositionState(
        symbol=plan.symbol,
        total_quantity=total_quantity,
        avg_entry_price=avg_price,
        open_tranches=tranches,
    )


def test_first_tranche_allowed() -> None:
    _, plan = _build_plan()
    state = _build_state(plan, tranche_count=0)
    decision = can_add_tranche(plan, state, current_price=100.0, stop_distance=2.0)
    assert decision.allowed is True
    assert decision.quantity == plan.tranche_quantity(1)
    assert decision.tranche_number == 1


def test_rejects_tranche_when_profit_does_not_cover_risk() -> None:
    _, plan = _build_plan()
    state = _build_state(plan, tranche_count=1)
    decision = can_add_tranche(plan, state, current_price=101.0, stop_distance=5.0)
    assert decision.allowed is False
    assert decision.reason == "Insufficient unrealized profit to cover additional risk"
    assert decision.tranche_number == 2
    assert decision.quantity == 0


def test_allows_tranche_when_profit_covers_risk() -> None:
    _, plan = _build_plan()
    state = _build_state(plan, tranche_count=1)
    decision = can_add_tranche(plan, state, current_price=105.0, stop_distance=2.0)
    assert decision.allowed is True
    assert decision.quantity == plan.tranche_quantity(2)
    assert decision.tranche_number == 2


def test_rejects_when_max_tranches_reached() -> None:
    config, plan = _build_plan()
    state = _build_state(plan, tranche_count=config.max_tranches)
    decision = can_add_tranche(plan, state, current_price=110.0, stop_distance=2.0)
    assert decision.allowed is False
    assert decision.reason == "Maximum number of tranches already open."
    assert decision.tranche_number == config.max_tranches + 1


def test_rejects_after_break_even_violation() -> None:
    config, plan = _build_plan()
    state = _build_state(plan, tranche_count=config.break_even_after_tranche - 1, avg_entry_price=105.0)
    decision = can_add_tranche(plan, state, current_price=104.0, stop_distance=1.0)
    assert decision.allowed is False
    assert decision.reason == "Break-even condition not met."
    assert decision.tranche_number == config.break_even_after_tranche
