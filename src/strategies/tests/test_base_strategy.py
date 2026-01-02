import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from strategies.base_strategy import BaseStrategy
from strategies.signal import Signal


class DummyStrategy(BaseStrategy):
    name = "dummy"

    def generate_signals(self, candles, indicators):
        self._validate_common_inputs(candles, indicators)
        return []


def test_base_strategy_requires_candles() -> None:
    strategy = DummyStrategy()
    with pytest.raises(ValueError, match="Candles are required"):
        strategy.generate_signals([], {})


def test_base_strategy_detects_unsorted_candles() -> None:
    strategy = DummyStrategy()
    candles = [
        Candle(
            symbol="TEST",
            timestamp=datetime(2024, 1, 2, tzinfo=timezone.utc),
            open=100,
            high=101,
            low=99,
            close=100,
            volume=100,
            timeframe=Timeframe.DAILY,
        ),
        Candle(
            symbol="TEST",
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
            open=100,
            high=101,
            low=99,
            close=100,
            volume=100,
            timeframe=Timeframe.DAILY,
        ),
    ]
    with pytest.raises(ValueError, match="increasing"):
        strategy.generate_signals(candles, {})
