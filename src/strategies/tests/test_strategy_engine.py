import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

import strategies  # noqa: F401

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from strategies.registry import register_strategy
from strategies.strategy_engine import run_strategies


def _candles() -> list[Candle]:
    candles = []
    base = 100.0
    for day in range(1, 22):
        price = base + day
        candles.append(
            Candle(
                symbol="TEST",
                timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
                open=price - 0.5,
                high=price + 1.5,
                low=price - 1.5,
                close=price + (1.0 if day == 21 else 0.2),
                volume=200 if day == 21 else 100,
                timeframe=Timeframe.DAILY,
            )
        )
    return candles


def test_strategy_engine_aggregates_in_order() -> None:
    candles = _candles()
    indicators = {
        "adx": [None] * (len(candles) - 1) + [35.0],
        "rsi": [None] * (len(candles) - 1) + [55.0],
        "ema_20": [None] * (len(candles) - 1) + [121.0],
        "ema_50": [None] * (len(candles) - 1) + [120.0],
    }
    signals = run_strategies(
        candles,
        indicators,
        ["breakout", "trend_continuation", "pullback"],
    )
    assert [signal.strategy_name for signal in signals] == [
        "breakout",
        "trend_continuation",
        "pullback",
    ]


def test_registry_enforces_unique_names() -> None:
    from strategies.base_strategy import BaseStrategy

    class DuplicateStrategy(BaseStrategy):
        name = "breakout"

        def generate_signals(self, candles, indicators):
            return []

    with pytest.raises(ValueError, match="already registered"):
        register_strategy(DuplicateStrategy)
