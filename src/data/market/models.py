"""Core data models for market data engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class Timeframe(str, Enum):
    INTRADAY = "INTRADAY"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"


@dataclass(frozen=True)
class Candle:
    symbol: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    timeframe: Timeframe

    def __post_init__(self) -> None:
        if not self.symbol:
            raise ValueError("Candle symbol cannot be empty.")
        if not isinstance(self.timeframe, Timeframe):
            raise ValueError("Candle timeframe must be a Timeframe enum instance.")
        if self.timestamp.tzinfo is None or self.timestamp.tzinfo.utcoffset(self.timestamp) is None:
            raise ValueError("Candle timestamp must be timezone-aware.")
        numeric_fields = (self.open, self.high, self.low, self.close, self.volume)
        if any(value is None for value in numeric_fields):
            raise ValueError("Candle numeric fields cannot be None.")


__all__ = ["Candle", "Timeframe"]
