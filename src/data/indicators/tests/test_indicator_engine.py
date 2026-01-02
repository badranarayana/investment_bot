import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from data.indicators.config import IndicatorConfig
from data.indicators.indicator_engine import IndicatorEngine


def _candle(day: int, close: float) -> Candle:
    return Candle(
        symbol="ENGINE",
        timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
        open=close - 1,
        high=close + 1,
        low=close - 2,
        close=close,
        volume=200,
        timeframe=Timeframe.DAILY,
    )


def _config(cache_enabled: bool = True) -> IndicatorConfig:
    return IndicatorConfig(
        atr_period=3,
        adx_period=3,
        rsi_period=3,
        sma_period=3,
        ema_period=3,
        cache_enabled=cache_enabled,
        cache_max_size=10,
    )


def test_get_indicator_enforces_parameter_override() -> None:
    engine = IndicatorEngine(_config())
    candles = [_candle(day, 100 + day) for day in range(1, 6)]
    fast = engine.get_indicator(candles, "sma", {"period": 2})["sma"]
    slow = engine.get_indicator(candles, "sma", {"period": 4})["sma"]
    assert fast[-1] != slow[-1]


def test_unknown_indicator_raises() -> None:
    engine = IndicatorEngine(_config())
    candles = [_candle(1, 100)]
    with pytest.raises(ValueError):
        engine.get_indicator(candles, "unknown")


def test_cache_prevents_duplicate_computation(monkeypatch: pytest.MonkeyPatch) -> None:
    engine = IndicatorEngine(_config(cache_enabled=True))
    candles = [_candle(day, 100 + day) for day in range(1, 4)]

    call_counter = {"count": 0}

    def fake_handler(self, candles, params):
        call_counter["count"] += 1
        return {"atr": [0.0] * len(candles)}

    monkeypatch.setitem(IndicatorEngine._HANDLERS, "atr", fake_handler)
    try:
        engine.get_indicator(candles, "atr")
        engine.get_indicator(candles, "atr")
        assert call_counter["count"] == 1
    finally:
        monkeypatch.setitem(IndicatorEngine._HANDLERS, "atr", IndicatorEngine._atr)


def test_deterministic_results() -> None:
    engine = IndicatorEngine(_config())
    candles = [_candle(day, 50 + day) for day in range(1, 5)]
    first = engine.get_indicator(candles, "rsi")["rsi"]
    second = engine.get_indicator(candles, "rsi")["rsi"]
    assert first == second
