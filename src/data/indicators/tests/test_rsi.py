import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from data.indicators.indicators.rsi import compute_rsi


def _candle(day: int, close: float) -> Candle:
    return Candle(
        symbol="RSI",
        timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
        open=close - 0.5,
        high=close + 1,
        low=close - 1,
        close=close,
        volume=500,
        timeframe=Timeframe.DAILY,
    )


def test_rsi_reflects_uptrend_strength() -> None:
    candles = [_candle(day, 100 + day) for day in range(1, 8)]
    values = compute_rsi(candles, period=3)
    assert len(values) == len(candles)
    assert all(value is None for value in values[:3])
    assert values[-1] is not None and values[-1] > 70
