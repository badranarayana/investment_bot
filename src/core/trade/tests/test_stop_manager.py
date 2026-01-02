import sys
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from core.trade.models import Trade, TradeAction, TradeDirection, TradeState
from core.trade.stop_manager import update_stop


def _trade(**overrides) -> Trade:
    defaults = dict(
        symbol="TEST",
        direction=TradeDirection.LONG,
        entry_price=100.0,
        initial_stop_price=95.0,
        current_stop_price=95.0,
        quantity=100,
        remaining_quantity=100,
        realized_pnl=0.0,
        state=TradeState.OPEN,
        partial_exit_count=0,
    )
    defaults.update(overrides)
    return Trade(**defaults)


def test_break_even_stop_update() -> None:
    trade = _trade()
    update = update_stop(trade, current_price=105.0)
    assert update.action == TradeAction.UPDATE_STOP
    assert update.new_stop_price == pytest.approx(trade.entry_price)
    assert "break-even" in update.reason.lower()


def test_trailing_stop_never_moves_backward() -> None:
    trade = _trade(current_stop_price=100.0, partial_exit_count=1, state=TradeState.PARTIAL)

    def trailing_logic(_, __) -> float:
        return 99.0

    with pytest.raises(ValueError, match="Stop cannot move backward"):
        update_stop(trade, current_price=120.0, trailing_logic_fn=trailing_logic)
