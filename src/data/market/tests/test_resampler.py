import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from data.market.resampler import resample


def _intraday_candle(ts: datetime, open_price: float, high: float, low: float, close: float, volume: float) -> Candle:
    return Candle(
        symbol="MSFT",
        timestamp=ts,
        open=open_price,
        high=high,
        low=low,
        close=close,
        volume=volume,
        timeframe=Timeframe.INTRADAY,
    )


def test_resample_intraday_to_daily() -> None:
    start = datetime(2024, 1, 1, 9, 30, tzinfo=timezone.utc)
    candles = [
        _intraday_candle(start, 100, 105, 99, 103, 1_000),
        _intraday_candle(start + timedelta(hours=1), 103, 106, 101, 104, 1_200),
    ]
    result = resample(candles, Timeframe.DAILY)
    assert len(result) == 1
    daily = result[0]
    assert daily.open == 100
    assert daily.high == 106
    assert daily.low == 99
    assert daily.close == 104
    assert daily.volume == 2_200
    assert daily.timeframe == Timeframe.DAILY


def test_resample_rejects_downsampling() -> None:
    candle = Candle(
        symbol="MSFT",
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        open=100,
        high=101,
        low=99,
        close=100,
        volume=500,
        timeframe=Timeframe.DAILY,
    )
    with pytest.raises(ValueError):
        resample([candle], Timeframe.INTRADAY)
