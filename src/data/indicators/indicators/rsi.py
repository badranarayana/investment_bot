"""Relative Strength Index (RSI)."""

from __future__ import annotations

from typing import List, Sequence

from data.market.models import Candle


def _validate_period(period: int | None) -> int:
    if period is None or period <= 0:
        raise ValueError("RSI period must be positive.")
    return int(period)


def compute_rsi(candles: Sequence[Candle], period: int | None = None) -> List[float | None]:
    period = _validate_period(period)
    length = len(candles)
    result: List[float | None] = [None] * length
    if length < 2:
        return result

    gains = [0.0] * length
    losses = [0.0] * length

    for idx in range(1, length):
        change = candles[idx].close - candles[idx - 1].close
        gains[idx] = max(change, 0.0)
        losses[idx] = max(-change, 0.0)

    avg_gain = sum(gains[1 : period + 1]) / period if length > period else 0.0
    avg_loss = sum(losses[1 : period + 1]) / period if length > period else 0.0

    for idx in range(1, length):
        if idx == period:
            avg_gain = sum(gains[1 : period + 1]) / period
            avg_loss = sum(losses[1 : period + 1]) / period
        elif idx > period:
            avg_gain = ((avg_gain * (period - 1)) + gains[idx]) / period
            avg_loss = ((avg_loss * (period - 1)) + losses[idx]) / period

        if idx >= period:
            if avg_loss == 0:
                result[idx] = 100.0 if avg_gain > 0 else 0.0
            else:
                rs = avg_gain / avg_loss
                result[idx] = 100 - (100 / (1 + rs))
    return result


__all__ = ["compute_rsi"]
