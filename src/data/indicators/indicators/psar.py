"""Parabolic SAR implementation."""

from __future__ import annotations

from typing import List, Sequence

from data.market.models import Candle


def compute_psar(candles: Sequence[Candle], af: float = 0.02, max_af: float = 0.2) -> List[float]:
    if af <= 0 or max_af <= 0 or af > max_af:
        raise ValueError("Invalid acceleration factor configuration.")
    length = len(candles)
    if length == 0:
        return []
    if length == 1:
        return [candles[0].low]

    psar_values: List[float] = [candles[0].low]
    trend_up = candles[1].close >= candles[0].close
    ep = max(candles[0].high, candles[1].high) if trend_up else min(candles[0].low, candles[1].low)
    sar = candles[0].low if trend_up else candles[0].high
    acc = af

    for idx in range(1, length):
        sar = sar + acc * (ep - sar)
        previous = candles[idx - 1]
        current = candles[idx]

        if trend_up:
            sar = min(sar, previous.low, current.low)
        else:
            sar = max(sar, previous.high, current.high)

        reverse = False
        if trend_up:
            if current.low < sar:
                reverse = True
        else:
            if current.high > sar:
                reverse = True

        if reverse:
            sar = ep
            trend_up = not trend_up
            acc = af
            ep = current.high if trend_up else current.low
            sar = sar + acc * (ep - sar)
        else:
            if trend_up:
                if current.high > ep:
                    ep = current.high
                    acc = min(acc + af, max_af)
            else:
                if current.low < ep:
                    ep = current.low
                    acc = min(acc + af, max_af)

        psar_values.append(sar)

    return psar_values


__all__ = ["compute_psar"]
