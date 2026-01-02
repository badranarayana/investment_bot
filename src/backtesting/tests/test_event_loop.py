import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.models import Candle, Timeframe
from backtesting.event_loop import EventHandlers, run_event_loop


def _candles() -> list[Candle]:
    return [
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
        Candle(
            symbol="TEST",
            timestamp=datetime(2024, 1, 2, tzinfo=timezone.utc),
            open=101,
            high=102,
            low=100,
            close=101,
            volume=120,
            timeframe=Timeframe.DAILY,
        ),
    ]


def test_event_loop_ordering() -> None:
    calls: list[str] = []

    def handler(name: str):
        def _inner(_):
            calls.append(name)

        return _inner

    handlers = EventHandlers(
        market_data=handler("market"),
        indicators=handler("indicators"),
        strategy=handler("strategy"),
        risk=handler("risk"),
        position=handler("position"),
        portfolio=handler("portfolio"),
        trade=handler("trade"),
        execution=handler("execution"),
        metrics=handler("metrics"),
    )
    run_event_loop({"TEST": _candles()}, handlers, state={"equity": 100.0})
    assert calls == [
        "market",
        "indicators",
        "strategy",
        "risk",
        "position",
        "portfolio",
        "trade",
        "execution",
        "metrics",
        "market",
        "indicators",
        "strategy",
        "risk",
        "position",
        "portfolio",
        "trade",
        "execution",
        "metrics",
    ]


def test_event_loop_rejects_out_of_order() -> None:
    candles = _candles()
    candles[0], candles[1] = candles[1], candles[0]
    handlers = EventHandlers()
    with pytest.raises(ValueError, match="increasing"):
        run_event_loop({"TEST": candles}, handlers)
