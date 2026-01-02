import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from data.indicators.indicators.moving_average import compute_ema, compute_sma


def _candle(day: int, close: float) -> Candle:
    return Candle(
        symbol="MA",
        timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
        open=close,
        high=close + 1,
        low=close - 1,
        close=close,
        volume=100,
        timeframe=Timeframe.DAILY,
    )


def test_sma_and_ema_lengths_and_values() -> None:
    candles = [_candle(day, 100 + day) for day in range(1, 6)]
    sma = compute_sma(candles, period=3)
    ema = compute_ema(candles, period=3)
    assert len(sma) == len(candles)
    assert len(ema) == len(candles)
    assert sma[:2] == [None, None]
    assert ema[:2] == [None, None]
    assert sma[-1] > sma[-2]
    assert ema[-1] > ema[-2]
