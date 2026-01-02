import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.data_validator import validate_candles
from data.market.models import Candle, Timeframe


def _candle(value: float, timestamp: datetime | None = None) -> Candle:
    ts = timestamp or datetime(2024, 1, 1, tzinfo=timezone.utc)
    return Candle(
        symbol="TSLA",
        timestamp=ts,
        open=value + 2,
        high=value + 3,
        low=value + 1,
        close=value + 2.5,
        volume=value,
        timeframe=Timeframe.DAILY,
    )


def test_duplicate_timestamps_rejected() -> None:
    candle = _candle(1.0)
    with pytest.raises(ValueError, match="Duplicate"):
        validate_candles([candle, candle])


def test_negative_volume_rejected() -> None:
    bad = Candle(
        symbol="TSLA",
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        open=100,
        high=110,
        low=90,
        close=95,
        volume=-1,
        timeframe=Timeframe.DAILY,
    )
    with pytest.raises(ValueError, match="volume"):
        validate_candles([bad])


def test_open_above_high_rejected() -> None:
    bad = Candle(
        symbol="TSLA",
        timestamp=datetime(2024, 1, 2, tzinfo=timezone.utc),
        open=120,
        high=110,
        low=90,
        close=105,
        volume=500,
        timeframe=Timeframe.DAILY,
    )
    with pytest.raises(ValueError, match="open"):
        validate_candles([bad])
