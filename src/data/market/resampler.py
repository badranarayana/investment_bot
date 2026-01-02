"""Timeframe resampling for OHLC candles."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Sequence, Tuple

from .models import Candle, Timeframe

_TIMEFRAME_ORDER = {
    Timeframe.INTRADAY: 0,
    Timeframe.DAILY: 1,
    Timeframe.WEEKLY: 2,
    Timeframe.MONTHLY: 3,
}


def _ensure_timeframe_upgrade(source: Timeframe, target: Timeframe) -> None:
    if target not in _TIMEFRAME_ORDER:
        raise ValueError(f"Unsupported target timeframe: {target}")
    if _TIMEFRAME_ORDER[target] < _TIMEFRAME_ORDER[source]:
        raise ValueError("Resampling requires a higher or equal timeframe target.")


def _bucket_start(timestamp: datetime, timeframe: Timeframe) -> datetime:
    tzinfo = timestamp.tzinfo
    if timeframe == Timeframe.DAILY:
        return timestamp.replace(hour=0, minute=0, second=0, microsecond=0)
    if timeframe == Timeframe.WEEKLY:
        weekday = timestamp.weekday()
        start = timestamp - timedelta(days=weekday)
        return start.replace(hour=0, minute=0, second=0, microsecond=0)
    if timeframe == Timeframe.MONTHLY:
        return timestamp.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if timeframe == Timeframe.INTRADAY:
        return timestamp
    raise ValueError(f"Unsupported timeframe: {timeframe}")


def resample(candles: Sequence[Candle], target_timeframe: Timeframe) -> List[Candle]:
    """Resample ordered candles to a higher timeframe."""

    if not candles:
        return []
    if not isinstance(target_timeframe, Timeframe):
        raise ValueError("target_timeframe must be a Timeframe.")

    source_timeframe = candles[0].timeframe
    for candle in candles:
        if candle.timeframe != source_timeframe:
            raise ValueError("All candles must have the same source timeframe.")
    _ensure_timeframe_upgrade(source_timeframe, target_timeframe)
    if target_timeframe == source_timeframe:
        return list(candles)

    grouped: Dict[Tuple[str, datetime], List[Candle]] = defaultdict(list)
    for candle in candles:
        bucket = _bucket_start(candle.timestamp, target_timeframe)
        grouped[(candle.symbol, bucket)].append(candle)

    result: List[Candle] = []
    for (symbol, bucket_start), group in sorted(grouped.items(), key=lambda item: item[0][1]):
        ordered = sorted(group, key=lambda c: c.timestamp)
        open_price = ordered[0].open
        close_price = ordered[-1].close
        high_price = max(c.high for c in ordered)
        low_price = min(c.low for c in ordered)
        volume = sum(c.volume for c in ordered)
        result.append(
            Candle(
                symbol=symbol,
                timestamp=bucket_start,
                open=open_price,
                high=high_price,
                low=low_price,
                close=close_price,
                volume=volume,
                timeframe=target_timeframe,
            )
        )
    return result


__all__ = ["resample"]
