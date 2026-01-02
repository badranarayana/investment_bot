import sys
from datetime import datetime, timezone
from pathlib import Path

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from backtesting.execution_simulator import process_orders
from backtesting.models import Order, OrderSide, OrderType


def _candle() -> Candle:
    return Candle(
        symbol="TEST",
        timestamp=datetime(2024, 1, 2, tzinfo=timezone.utc),
        open=100,
        high=103,
        low=97,
        close=102,
        volume=100,
        timeframe=Timeframe.DAILY,
    )


def test_process_orders_returns_fills() -> None:
    orders = [
        Order(
            symbol="TEST",
            side=OrderSide.BUY,
            order_type=OrderType.MARKET,
            price=None,
            quantity=5,
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        ),
        Order(
            symbol="TEST",
            side=OrderSide.SELL,
            order_type=OrderType.LIMIT,
            price=102,
            quantity=3,
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        ),
    ]
    fills = process_orders(orders, _candle())
    assert len(fills) == 2
    assert fills[0].symbol == "TEST"
