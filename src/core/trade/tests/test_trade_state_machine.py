import sys
from dataclasses import replace
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from core.trade.config import load_trade_config
from core.trade.models import Trade, TradeAction, TradeDirection, TradeState
from core.trade.trade_state_machine import evaluate_trade_state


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


def test_open_transitions_to_trailing_when_partial_disabled(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    disabled_config = replace(
        load_trade_config(),
        enable_partial_exits=False,
        partial_exit_rules=(),
        max_partial_exits=0,
    )
    monkeypatch.setattr(
        "core.trade.trade_state_machine.load_trade_config",
        lambda: disabled_config,
    )
    trade = _trade(current_stop_price=100.0, state=TradeState.OPEN)
    update = evaluate_trade_state(trade, current_price=120.0)
    assert trade.state == TradeState.TRAILING
    assert update.action == TradeAction.NONE
    assert "TRAILING" in update.reason


def test_trade_closes_when_stop_hit() -> None:
    trade = _trade(current_stop_price=98.0)
    update = evaluate_trade_state(trade, current_price=97.5)
    assert update.action == TradeAction.FULL_EXIT
    assert trade.state == TradeState.CLOSED
