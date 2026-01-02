import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from data.indicators.indicators.atr import compute_atr


def _candle(day: int, price: float) -> Candle:
    return Candle(
        symbol="TEST",
        timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
        open=price,
        high=price + 1,
        low=price - 1,
        close=price,
        volume=1_000,
        timeframe=Timeframe.DAILY,
    )


def test_atr_outputs_expected_length_and_values() -> None:
    candles = [_candle(day, 100 + day) for day in range(1, 6)]
    atr = compute_atr(candles, period=3)
    assert len(atr) == len(candles)
    assert atr[:2] == [None, None]
    for value in atr[2:]:
        assert value == pytest.approx(2.0)
