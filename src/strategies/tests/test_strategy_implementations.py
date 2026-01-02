import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from strategies.implementations.breakout_strategy import BreakoutStrategy
from strategies.implementations.pullback_strategy import PullbackStrategy
from strategies.implementations.trend_strategy import TrendStrategy


def _breakout_candles() -> list[Candle]:
    candles = []
    base = 100.0
    for day in range(1, 22):
        price = base + day
        candles.append(
            Candle(
                symbol="TEST",
                timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
                open=price - 0.5,
                high=price + 1.0,
                low=price - 1.0,
                close=price + (1.2 if day == 21 else 0.2),
                volume=200 if day == 21 else 100,
                timeframe=Timeframe.DAILY,
            )
        )
    return candles


def test_breakout_signal_emitted_and_deterministic() -> None:
    candles = _breakout_candles()
    indicators = {"adx": [None] * (len(candles) - 1) + [30.0]}
    strategy = BreakoutStrategy()
    first = strategy.generate_signals(candles, indicators)
    second = strategy.generate_signals(candles, indicators)
    assert first == second
    assert len(first) == 1
    signal = first[0]
    resistance = max(candle.high for candle in candles[-21:-1])
    assert signal.entry_zone == (resistance, resistance * 1.01)
    assert signal.invalidation_price == resistance * 0.99


def test_breakout_no_signal_without_volume_expansion() -> None:
    candles = _breakout_candles()
    candles[-1] = Candle(
        symbol="TEST",
        timestamp=candles[-1].timestamp,
        open=candles[-1].open,
        high=candles[-1].high,
        low=candles[-1].low,
        close=candles[-1].close,
        volume=100,
        timeframe=Timeframe.DAILY,
    )
    indicators = {"adx": [None] * (len(candles) - 1) + [30.0]}
    strategy = BreakoutStrategy()
    assert strategy.generate_signals(candles, indicators) == []


def _pullback_candles() -> list[Candle]:
    candles = []
    base = 100.0
    for day in range(1, 10):
        price = base + day * 2
        candles.append(
            Candle(
                symbol="TEST",
                timestamp=datetime(2024, 2, day, tzinfo=timezone.utc),
                open=price - 1.0,
                high=price + 1.5,
                low=price - 2.0,
                close=price - 0.5,
                volume=150,
                timeframe=Timeframe.DAILY,
            )
        )
    return candles


def test_pullback_signal_emitted() -> None:
    candles = _pullback_candles()
    indicators = {
        "adx": [None] * (len(candles) - 1) + [28.0],
        "rsi": [None] * (len(candles) - 1) + [45.0],
        "ema_20": [None] * (len(candles) - 1) + [105.0],
        "ema_50": [None] * (len(candles) - 1) + [103.0],
    }
    strategy = PullbackStrategy()
    signals = strategy.generate_signals(candles, indicators)
    assert len(signals) == 1
    signal = signals[0]
    assert signal.entry_zone == (candles[-1].low, candles[-1].high)
    assert signal.invalidation_price == min(candle.low for candle in candles)


def test_pullback_no_signal_when_structure_fails() -> None:
    candles = _pullback_candles()
    candles[-1] = Candle(
        symbol="TEST",
        timestamp=candles[-1].timestamp,
        open=candles[-1].open,
        high=candles[-1].high,
        low=candles[-1].low - 10,
        close=candles[-1].close,
        volume=candles[-1].volume,
        timeframe=Timeframe.DAILY,
    )
    indicators = {
        "adx": [None] * (len(candles) - 1) + [28.0],
        "rsi": [None] * (len(candles) - 1) + [45.0],
        "ema_20": [None] * (len(candles) - 1) + [105.0],
        "ema_50": [None] * (len(candles) - 1) + [103.0],
    }
    strategy = PullbackStrategy()
    assert strategy.generate_signals(candles, indicators) == []


def test_trend_continuation_signal_emitted() -> None:
    candles = [
        Candle(
            symbol="TEST",
            timestamp=datetime(2024, 3, 1, tzinfo=timezone.utc),
            open=100,
            high=102,
            low=99,
            close=101,
            volume=100,
            timeframe=Timeframe.DAILY,
        ),
        Candle(
            symbol="TEST",
            timestamp=datetime(2024, 3, 2, tzinfo=timezone.utc),
            open=101,
            high=104,
            low=100,
            close=103,
            volume=100,
            timeframe=Timeframe.DAILY,
        ),
        Candle(
            symbol="TEST",
            timestamp=datetime(2024, 3, 3, tzinfo=timezone.utc),
            open=103,
            high=105,
            low=102,
            close=104,
            volume=100,
            timeframe=Timeframe.DAILY,
        ),
        Candle(
            symbol="TEST",
            timestamp=datetime(2024, 3, 4, tzinfo=timezone.utc),
            open=104,
            high=107,
            low=103,
            close=106,
            volume=200,
            timeframe=Timeframe.DAILY,
        ),
    ]
    indicators = {
        "adx": [None, None, None, 32.0],
        "rsi": [None, None, None, 55.0],
        "ema_50": [None, None, None, 100.0],
    }
    strategy = TrendStrategy()
    signals = strategy.generate_signals(candles, indicators)
    assert len(signals) == 1
    signal = signals[0]
    assert signal.entry_zone == (candles[-1].high, candles[-1].high * 1.005)
    assert signal.invalidation_price == candles[-2].low
