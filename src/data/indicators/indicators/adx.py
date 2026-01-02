"""Average Directional Index and DI calculations."""

from __future__ import annotations

from typing import Dict, List, Sequence

from data.market.models import Candle


def _validate_period(period: int | None) -> int:
    if period is None or period <= 0:
        raise ValueError("ADX period must be positive.")
    return int(period)


def _true_range(current: Candle, previous: Candle) -> float:
    return max(
        current.high - current.low,
        abs(current.high - previous.close),
        abs(current.low - previous.close),
    )


def compute_adx(candles: Sequence[Candle], period: int | None = None) -> Dict[str, List[float | None]]:
    period = _validate_period(period)
    length = len(candles)
    plus_di: List[float | None] = [None] * length
    minus_di: List[float | None] = [None] * length
    adx: List[float | None] = [None] * length

    if length < 2:
        return {"adx": adx, "plus_di": plus_di, "minus_di": minus_di}

    tr_list = [0.0] * length
    plus_dm_list = [0.0] * length
    minus_dm_list = [0.0] * length

    for idx in range(1, length):
        current = candles[idx]
        previous = candles[idx - 1]
        tr_list[idx] = _true_range(current, previous)
        up_move = current.high - previous.high
        down_move = previous.low - current.low
        plus_dm_list[idx] = up_move if up_move > down_move and up_move > 0 else 0.0
        minus_dm_list[idx] = down_move if down_move > up_move and down_move > 0 else 0.0

    smoothed_tr = [0.0] * length
    smoothed_plus_dm = [0.0] * length
    smoothed_minus_dm = [0.0] * length

    initial_idx = period
    if initial_idx >= length:
        return {"adx": adx, "plus_di": plus_di, "minus_di": minus_di}

    smoothed_tr[initial_idx] = sum(tr_list[1 : period + 1])
    smoothed_plus_dm[initial_idx] = sum(plus_dm_list[1 : period + 1])
    smoothed_minus_dm[initial_idx] = sum(minus_dm_list[1 : period + 1])

    for idx in range(initial_idx + 1, length):
        smoothed_tr[idx] = smoothed_tr[idx - 1] - (smoothed_tr[idx - 1] / period) + tr_list[idx]
        smoothed_plus_dm[idx] = (
            smoothed_plus_dm[idx - 1] - (smoothed_plus_dm[idx - 1] / period) + plus_dm_list[idx]
        )
        smoothed_minus_dm[idx] = (
            smoothed_minus_dm[idx - 1] - (smoothed_minus_dm[idx - 1] / period) + minus_dm_list[idx]
        )

    dx_values: List[float | None] = [None] * length
    for idx in range(initial_idx, length):
        tr_value = smoothed_tr[idx]
        if tr_value == 0:
            plus = minus = 0.0
        else:
            plus = 100 * (smoothed_plus_dm[idx] / tr_value)
            minus = 100 * (smoothed_minus_dm[idx] / tr_value)
        plus_di[idx] = plus
        minus_di[idx] = minus
        denominator = plus + minus
        dx_values[idx] = 0.0 if denominator == 0 else 100 * abs(plus - minus) / denominator

    adx_start = period * 2 - 1
    if adx_start < length:
        valid_dx = [dx for dx in dx_values[initial_idx : adx_start + 1] if dx is not None]
        if len(valid_dx) == period:
            adx_value = sum(valid_dx) / period
            adx[adx_start] = adx_value
            for idx in range(adx_start + 1, length):
                current_dx = dx_values[idx]
                if current_dx is None:
                    continue
                adx_value = ((adx_value * (period - 1)) + current_dx) / period
                adx[idx] = adx_value

    return {"adx": adx, "plus_di": plus_di, "minus_di": minus_di}


__all__ = ["compute_adx"]
