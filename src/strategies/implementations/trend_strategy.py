"""Trend continuation strategy using HH/HL structure."""

from __future__ import annotations

from typing import Mapping, Sequence

from data.market.models import Candle

from ..base_strategy import BaseStrategy
from ..registry import register_strategy
from ..signal import Signal, SignalConfidence, SignalDirection

_ADX_THRESHOLD = 30.0
_VOLUME_SMA_PERIOD = 20


class TrendStrategy(BaseStrategy):
    name = "trend_continuation"

    def generate_signals(
        self,
        candles: Sequence[Candle],
        indicators: Mapping[str, Sequence[float | None]],
    ) -> list[Signal]:
        self._validate_common_inputs(candles, indicators)
        self._require_indicators(indicators, ["adx", "rsi", "ema_50"])
        if len(candles) < 4:
            return []

        adx_values = indicators["adx"]
        rsi_values = indicators["rsi"]
        ema_50_values = indicators["ema_50"]
        if (
            len(adx_values) != len(candles)
            or len(rsi_values) != len(candles)
            or len(ema_50_values) != len(candles)
        ):
            raise ValueError("Indicator length mismatch.")

        last_adx = adx_values[-1]
        last_rsi = rsi_values[-1]
        last_ema_50 = ema_50_values[-1]
        if last_adx is None or last_rsi is None or last_ema_50 is None:
            return []
        if last_adx < _ADX_THRESHOLD or last_rsi < 50:
            return []

        last_candle = candles[-1]
        if last_candle.close <= last_ema_50:
            return []
        if not _hh_hl_hh(candles[-4:]):
            return []

        recent_high = last_candle.high
        last_higher_low = candles[-2].low
        volume_ratio = _volume_ratio(candles, _VOLUME_SMA_PERIOD)
        confidence = _confidence(last_adx, volume_ratio, _ADX_THRESHOLD)

        return [
            Signal(
                symbol=last_candle.symbol,
                direction=SignalDirection.LONG,
                entry_zone=(recent_high, recent_high * 1.005),
                invalidation_price=last_higher_low,
                confidence=confidence,
                timestamp=last_candle.timestamp,
                tags=["trend", "hh_hl", "continuation"],
                strategy_name=self.name,
            )
        ]


def _hh_hl_hh(candles: Sequence[Candle]) -> bool:
    if len(candles) < 4:
        return False
    first = candles[0]
    second = candles[1]
    third = candles[2]
    fourth = candles[3]
    return (
        second.high > first.high
        and third.low > second.low
        and fourth.high > second.high
    )


def _volume_ratio(candles: Sequence[Candle], period: int) -> float | None:
    if len(candles) < period:
        return None
    volume_sma = sum(candle.volume for candle in candles[-period:]) / period
    if volume_sma <= 0:
        return None
    return candles[-1].volume / volume_sma


def _confidence(adx_value: float, volume_ratio: float | None, threshold: float) -> SignalConfidence:
    if volume_ratio is None:
        return SignalConfidence.MEDIUM
    if adx_value >= threshold + 10 and volume_ratio >= 2.0:
        return SignalConfidence.HIGH
    if adx_value <= threshold + 2 or volume_ratio < 1.6:
        return SignalConfidence.LOW
    return SignalConfidence.MEDIUM


register_strategy(TrendStrategy)


__all__ = ["TrendStrategy"]
