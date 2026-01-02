"""Append-only OHLC storage."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import DefaultDict, Dict, Iterable, List, Sequence, Tuple

from .models import Candle, Timeframe


class OHLCStore:
    """In-memory append-only OHLC store keyed by (symbol, timeframe)."""

    def __init__(self) -> None:
        self._data: DefaultDict[Tuple[str, Timeframe], List[Candle]] = defaultdict(list)

    def add_candles(self, candles: Sequence[Candle]) -> None:
        """Append candles for their respective symbol/timeframe."""

        for candle in candles:
            key = (candle.symbol, candle.timeframe)
            existing = self._data[key]
            if existing and candle.timestamp <= existing[-1].timestamp:
                raise ValueError("Candles must be appended in strictly increasing timestamp order.")
            existing.append(candle)

    def get_ohlc(
        self,
        symbol: str,
        timeframe: Timeframe,
        start_date: datetime,
        end_date: datetime,
    ) -> List[Candle]:
        """Return candles for the requested range, raising for missing data."""

        if start_date.tzinfo is None or end_date.tzinfo is None:
            raise ValueError("start_date and end_date must be timezone-aware.")
        if end_date < start_date:
            raise ValueError("end_date must be on or after start_date.")

        key = (symbol, timeframe)
        if key not in self._data:
            raise ValueError(f"No data for symbol={symbol} timeframe={timeframe}.")

        candles = self._data[key]
        result = [c for c in candles if start_date <= c.timestamp <= end_date]
        if not result:
            raise ValueError("Requested OHLC range is unavailable.")
        return result.copy()


__all__ = ["OHLCStore"]
