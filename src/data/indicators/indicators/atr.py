"""Average True Range (ATR) indicator."""

from __future__ import annotations

from typing import List, Sequence

from data.market.models import Candle


def _validate_period(period: int | None) -> int:
    if period is None or period <= 0:
        raise ValueError("ATR period must be positive.")
    return int(period)


def compute_atr(candles: Sequence[Candle], period: int | None = None) -> List[float | None]:
    if not candles:
        return []
    period = _validate_period(period)
    result: List[float | None] = [None] * len(candles)
    tr_values: List[float] = []
    prev_atr: float | None = None
    for idx, candle in enumerate(candles):
        if idx == 0:
            tr = candle.high - candle.low
        else:
            prev_close = candles[idx - 1].close
            tr = max(
                candle.high - candle.low,
                abs(candle.high - prev_close),
                abs(candle.low - prev_close),
            )
        tr_values.append(tr)
        if idx == period - 1:
            prev_atr = sum(tr_values[-period:]) / period
            result[idx] = prev_atr
        elif idx >= period and prev_atr is not None:
            prev_atr = ((period - 1) * prev_atr + tr) / period
            result[idx] = prev_atr
    return result


__all__ = ["compute_atr"]
