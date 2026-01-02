import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from backtesting.broker_simulator import BrokerConfig, simulate_fill
from backtesting.models import Order, OrderSide, OrderType


def _candle() -> Candle:
    return Candle(
        symbol="TEST",
        timestamp=datetime(2024, 1, 2, tzinfo=timezone.utc),
        open=100,
        high=105,
        low=95,
        close=102,
        volume=100,
        timeframe=Timeframe.DAILY,
    )


def test_market_order_fills_with_slippage() -> None:
    order = Order(
        symbol="TEST",
        side=OrderSide.BUY,
        order_type=OrderType.MARKET,
        price=None,
        quantity=10,
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )
    candle = _candle()
    fill = simulate_fill(order, candle, BrokerConfig(slippage_pct=0.01))
    assert fill is not None
    assert fill.price == pytest.approx(101.0)


def test_limit_order_fills_only_if_touched() -> None:
    order = Order(
        symbol="TEST",
        side=OrderSide.SELL,
        order_type=OrderType.LIMIT,
        price=104,
        quantity=5,
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )
    candle = _candle()
    fill = simulate_fill(order, candle, BrokerConfig(slippage_pct=0.0))
    assert fill is not None
    assert fill.price == pytest.approx(104)


def test_limit_order_not_touched_returns_none() -> None:
    order = Order(
        symbol="TEST",
        side=OrderSide.BUY,
        order_type=OrderType.LIMIT,
        price=90,
        quantity=5,
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )
    candle = _candle()
    assert simulate_fill(order, candle) is None
