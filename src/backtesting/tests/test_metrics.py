import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from backtesting.metrics import calculate_metrics
from backtesting.models import TradeRecord


def test_metrics_calculations() -> None:
    trades = [
        TradeRecord(
            symbol="TEST",
            entry_time=datetime(2024, 1, 1, tzinfo=timezone.utc),
            exit_time=datetime(2024, 6, 1, tzinfo=timezone.utc),
            entry_price=100,
            exit_price=110,
            quantity=1,
            pnl=10,
            r_multiple=1.0,
        ),
        TradeRecord(
            symbol="TEST",
            entry_time=datetime(2024, 6, 2, tzinfo=timezone.utc),
            exit_time=datetime(2025, 1, 1, tzinfo=timezone.utc),
            entry_price=110,
            exit_price=105,
            quantity=1,
            pnl=-5,
            r_multiple=-0.5,
        ),
    ]
    equity_curve = [100.0, 110.0, 90.0, 120.0]
    metrics = calculate_metrics(trades, equity_curve)

    assert metrics["total_return"] == pytest.approx(0.2)
    assert metrics["max_drawdown"] == pytest.approx((110 - 90) / 110)
    assert metrics["win_rate"] == pytest.approx(0.5)
    assert metrics["profit_factor"] == pytest.approx(2.0)
    assert metrics["expectancy"] == pytest.approx(2.5)
    assert metrics["average_r"] == pytest.approx(0.25)
    assert metrics["sqn"] == pytest.approx(0.4714045, rel=1e-4)
