"""Event loop implementation for backtesting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Dict, Iterable, Mapping, MutableMapping, Sequence

from data.market.models import Candle


Handler = Callable[["EventContext"], None]


@dataclass
class EventContext:
    symbol: str
    candle: Candle
    index: int
    total: int
    state: MutableMapping[str, object]
    next_candle: Candle | None = None


@dataclass
class EventHandlers:
    market_data: Handler | None = None
    indicators: Handler | None = None
    strategy: Handler | None = None
    risk: Handler | None = None
    position: Handler | None = None
    portfolio: Handler | None = None
    trade: Handler | None = None
    execution: Handler | None = None
    metrics: Handler | None = None


def _validate_candles(candles_by_symbol: Mapping[str, Sequence[Candle]]) -> None:
    if not candles_by_symbol:
        raise ValueError("No candle data provided.")
    for symbol, candles in candles_by_symbol.items():
        if not candles:
            raise ValueError(f"Missing candles for symbol '{symbol}'.")
        for idx in range(1, len(candles)):
            if candles[idx].timestamp <= candles[idx - 1].timestamp:
                raise ValueError("Candles must be strictly increasing by timestamp.")


def _build_timeline(candles_by_symbol: Mapping[str, Sequence[Candle]]) -> list[tuple]:
    timeline: list[tuple] = []
    for symbol, candles in candles_by_symbol.items():
        for idx, candle in enumerate(candles):
            timeline.append((candle.timestamp, symbol, idx))
    timeline.sort(key=lambda item: (item[0], item[1]))
    return timeline


def _invoke(handler: Handler | None, context: EventContext) -> None:
    if handler is not None:
        handler(context)


def run_event_loop(
    candles_by_symbol: Mapping[str, Sequence[Candle]],
    handlers: EventHandlers,
    state: MutableMapping[str, object] | None = None,
) -> None:
    _validate_candles(candles_by_symbol)
    timeline = _build_timeline(candles_by_symbol)
    if state is None:
        state = {}

    for _, symbol, idx in timeline:
        candles = candles_by_symbol[symbol]
        candle = candles[idx]
        next_candle = candles[idx + 1] if idx + 1 < len(candles) else None
        context = EventContext(
            symbol=symbol,
            candle=candle,
            index=idx,
            total=len(candles),
            state=state,
            next_candle=next_candle,
        )
        _invoke(handlers.market_data, context)
        _invoke(handlers.indicators, context)
        _invoke(handlers.strategy, context)
        _invoke(handlers.risk, context)
        _invoke(handlers.position, context)
        _invoke(handlers.portfolio, context)
        _invoke(handlers.trade, context)
        _invoke(handlers.execution, context)
        _invoke(handlers.metrics, context)
        if "equity" in state and isinstance(state["equity"], (int, float)) and state["equity"] < 0:
            raise ValueError("Negative capital detected during backtest.")


__all__ = ["EventContext", "EventHandlers", "run_event_loop"]
