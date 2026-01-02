"""Data validation utilities for candles."""

from __future__ import annotations

from typing import Iterable, Sequence, Set, Tuple

from .models import Candle


def validate_candles(candles: Sequence[Candle]) -> None:
    """Validate candle integrity per specification."""

    seen: Set[Tuple[str, str, str]] = set()
    for candle in candles:
        identifier = (candle.symbol, candle.timeframe.value, candle.timestamp.isoformat())
        if identifier in seen:
            raise ValueError("Duplicate candle timestamp detected.")
        seen.add(identifier)
        if candle.open > candle.high:
            raise ValueError("Candle open exceeds high.")
        if candle.low > candle.high:
            raise ValueError("Candle low exceeds high.")
        if not (candle.low <= candle.close <= candle.high):
            raise ValueError("Candle close outside high/low range.")
        if candle.volume < 0:
            raise ValueError("Candle volume cannot be negative.")


__all__ = ["validate_candles"]
