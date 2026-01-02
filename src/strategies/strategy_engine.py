"""Strategy engine to dispatch enabled strategy evaluations."""

from __future__ import annotations

from typing import Mapping, Sequence

from data.market.models import Candle

from .registry import get_registered_strategies
from .signal import Signal


def run_strategies(
    candles: Sequence[Candle],
    indicators: Mapping[str, Sequence[float | None]],
    enabled_strategies: Sequence[str],
) -> list[Signal]:
    if enabled_strategies is None:
        raise ValueError("enabled_strategies must be provided.")

    registry = get_registered_strategies()
    signals: list[Signal] = []

    for name in enabled_strategies:
        strategy_class = registry.get(name)
        if strategy_class is None:
            raise ValueError(f"Strategy '{name}' is not registered.")
        strategy = strategy_class()
        strategy_signals = strategy.generate_signals(candles, indicators)
        if strategy_signals:
            signals.extend(strategy_signals)
    return signals


__all__ = ["run_strategies"]
