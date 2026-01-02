import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from data.indicators.indicators.adx import compute_adx


def _trend_candle(day: int, base: float) -> Candle:
    return Candle(
        symbol="TREND",
        timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
        open=base,
        high=base + day,
        low=base - 0.5,
        close=base + 0.5,
        volume=1_000,
        timeframe=Timeframe.DAILY,
    )


def test_adx_produces_directional_indices() -> None:
    candles = [_trend_candle(day, 100 + day) for day in range(1, 8)]
    result = compute_adx(candles, period=3)
    adx = result["adx"]
    plus_di = result["plus_di"]
    minus_di = result["minus_di"]

    assert len(adx) == len(candles) == len(plus_di) == len(minus_di)
    assert all(value is None for value in adx[:5])
    assert plus_di[-1] is not None and minus_di[-1] is not None
    assert plus_di[-1] > minus_di[-1]
