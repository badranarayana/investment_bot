"""Simple SMA and EMA calculations."""

from __future__ import annotations

from typing import List, Sequence

from data.market.models import Candle


def _extract_closes(candles: Sequence[Candle]) -> List[float]:
    return [candle.close for candle in candles]


def _validate_period(period: int) -> int:
    if period is None:
        raise ValueError("period must be provided.")
    if period <= 0:
        raise ValueError("period must be positive.")
    return int(period)


def compute_sma(candles: Sequence[Candle], period: int) -> List[float | None]:
    period = _validate_period(period)
    closes = _extract_closes(candles)
    result: List[float | None] = [None] * len(closes)
    window_sum = 0.0
    for idx, close in enumerate(closes):
        window_sum += close
        if idx >= period:
            window_sum -= closes[idx - period]
        if idx >= period - 1:
            result[idx] = window_sum / period
    return result


def compute_ema(candles: Sequence[Candle], period: int) -> List[float | None]:
    period = _validate_period(period)
    closes = _extract_closes(candles)
    result: List[float | None] = [None] * len(closes)
    if not closes:
        return result

    multiplier = 2 / (period + 1)
    ema_value: float | None = None
    for idx, close in enumerate(closes):
        if idx == period - 1:
            ema_value = sum(closes[:period]) / period
        elif idx >= period:
            assert ema_value is not None
            ema_value = (close - ema_value) * multiplier + ema_value
        if ema_value is not None:
            result[idx] = ema_value
    return result


__all__ = ["compute_sma", "compute_ema"]
