import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from data.indicators.indicators.psar import compute_psar


def _candle(day: int, base: float) -> Candle:
    return Candle(
        symbol="PSAR",
        timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
        open=base,
        high=base + 2,
        low=base - 1,
        close=base + 1,
        volume=300,
        timeframe=Timeframe.DAILY,
    )


def test_psar_tracks_uptrend_without_randomness() -> None:
    candles = [_candle(day, 100 + day) for day in range(1, 6)]
    psar = compute_psar(candles)
    assert len(psar) == len(candles)
    for val, candle in zip(psar, candles):
        assert val < candle.high
