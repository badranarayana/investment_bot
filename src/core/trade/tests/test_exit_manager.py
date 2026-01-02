import sys
from dataclasses import replace
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from core.trade.config import load_trade_config
from core.trade.exit_manager import evaluate_exits
from core.trade.models import Trade, TradeAction, TradeDirection, TradeState


def _base_trade(**overrides) -> Trade:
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


def test_partial_exit_triggered_when_enabled() -> None:
    trade = _base_trade()
    update = evaluate_exits(trade, current_price=110.0)
    assert update.action == TradeAction.PARTIAL_EXIT
    assert update.exit_quantity == 25
    assert "Partial exit triggered" in update.reason


def test_no_partial_exit_when_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    disabled_config = replace(
        load_trade_config(),
        enable_partial_exits=False,
        partial_exit_rules=(),
        max_partial_exits=0,
    )
    monkeypatch.setattr(
        "core.trade.exit_manager.load_trade_config",
        lambda: disabled_config,
    )
    trade = _base_trade()
    update = evaluate_exits(trade, current_price=120.0)
    assert update.action == TradeAction.NONE
    assert update.exit_quantity is None


def test_full_exit_at_stop() -> None:
    trade = _base_trade(current_stop_price=94.5)
    update = evaluate_exits(trade, current_price=94.0)
    assert update.action == TradeAction.FULL_EXIT
    assert update.exit_quantity == trade.remaining_quantity
