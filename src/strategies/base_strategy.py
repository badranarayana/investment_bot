"""Base strategy interface and shared validation helpers."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Mapping, Sequence

from data.market.models import Candle

from .signal import Signal


class BaseStrategy(ABC):
    name: str = ""

    def __init__(self) -> None:
        if not self.name:
            raise ValueError("Strategy name must be defined.")

    @abstractmethod
    def generate_signals(
        self,
        candles: Sequence[Candle],
        indicators: Mapping[str, Sequence[float | None]],
    ) -> list[Signal]:
        """Generate signals from candles and indicators."""

    @staticmethod
    def _validate_common_inputs(
        candles: Sequence[Candle],
        indicators: Mapping[str, Sequence[float | None]],
    ) -> None:
        if candles is None or len(candles) == 0:
            raise ValueError("Candles are required.")
        if indicators is None:
            raise ValueError("Indicators mapping is required.")
        for idx in range(1, len(candles)):
            if candles[idx].timestamp <= candles[idx - 1].timestamp:
                raise ValueError("Candles must be strictly increasing by timestamp.")

    @staticmethod
    def _require_indicators(
        indicators: Mapping[str, Sequence[float | None]],
        required: Sequence[str],
    ) -> None:
        missing = [name for name in required if name not in indicators]
        if missing:
            raise ValueError(f"Missing indicators: {', '.join(sorted(missing))}")


__all__ = ["BaseStrategy"]
