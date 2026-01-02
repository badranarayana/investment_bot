import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from data.market.ohlc_store import OHLCStore


def _candle(ts: datetime, open_price: float, close_price: float) -> Candle:
    return Candle(
        symbol="AAPL",
        timestamp=ts,
        open=open_price,
        high=max(open_price, close_price) + 1,
        low=min(open_price, close_price) - 1,
        close=close_price,
        volume=1_000.0,
        timeframe=Timeframe.DAILY,
    )


def test_get_ohlc_returns_range() -> None:
    store = OHLCStore()
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    candle1 = _candle(start, 100, 102)
    candle2 = _candle(start + timedelta(days=1), 103, 104)
    store.add_candles([candle1, candle2])

    fetched = store.get_ohlc("AAPL", Timeframe.DAILY, start, start + timedelta(days=1))
    assert fetched == [candle1, candle2]


def test_missing_data_raises() -> None:
    store = OHLCStore()
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    with pytest.raises(ValueError, match="No data"):
        store.get_ohlc("AAPL", Timeframe.DAILY, start, start)
