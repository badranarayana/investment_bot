"""Signal data model for strategy outputs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import math
from typing import List, Tuple


class SignalDirection(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class SignalConfidence(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


@dataclass(frozen=True)
class Signal:
    symbol: str
    direction: SignalDirection
    entry_zone: Tuple[float, float]
    invalidation_price: float
    confidence: SignalConfidence
    timestamp: datetime
    tags: List[str]
    strategy_name: str

    def __post_init__(self) -> None:
        if not self.symbol:
            raise ValueError("Signal symbol is required.")
        if not isinstance(self.direction, SignalDirection):
            raise ValueError("Signal direction must be a SignalDirection.")
        if not isinstance(self.confidence, SignalConfidence):
            raise ValueError("Signal confidence must be a SignalConfidence.")
        if not isinstance(self.timestamp, datetime):
            raise ValueError("Signal timestamp must be a datetime.")
        if not isinstance(self.entry_zone, tuple) or len(self.entry_zone) != 2:
            raise ValueError("Signal entry_zone must be a tuple of (low, high).")
        low, high = self.entry_zone
        if low > high:
            raise ValueError("Signal entry_zone must be ordered low <= high.")
        if not math.isfinite(self.invalidation_price):
            raise ValueError("Signal invalidation_price must be finite.")
        if not isinstance(self.tags, list) or any(not isinstance(tag, str) for tag in self.tags):
            raise ValueError("Signal tags must be a list of strings.")
        if not self.strategy_name:
            raise ValueError("Signal strategy_name is required.")


__all__ = ["Signal", "SignalDirection", "SignalConfidence"]
