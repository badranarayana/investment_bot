"""Pullback strategy using trend qualification and retracement checks."""

from __future__ import annotations

from typing import Mapping, Sequence

from data.market.models import Candle

from ..base_strategy import BaseStrategy
from ..registry import register_strategy
from ..signal import Signal, SignalConfidence, SignalDirection

_ADX_THRESHOLD = 25.0
_VOLUME_SMA_PERIOD = 20
_FIB_LOW = 0.382
_FIB_HIGH = 0.618
_STRUCTURE_LOOKBACK = 3


class PullbackStrategy(BaseStrategy):
    name = "pullback"

    def generate_signals(
        self,
        candles: Sequence[Candle],
        indicators: Mapping[str, Sequence[float | None]],
    ) -> list[Signal]:
        self._validate_common_inputs(candles, indicators)
        self._require_indicators(indicators, ["adx", "rsi", "ema_20", "ema_50"])
        if len(candles) < _STRUCTURE_LOOKBACK:
            return []

        adx_values = indicators["adx"]
        rsi_values = indicators["rsi"]
        ema_20_values = indicators["ema_20"]
        ema_50_values = indicators["ema_50"]
        if (
            len(adx_values) != len(candles)
            or len(rsi_values) != len(candles)
            or len(ema_20_values) != len(candles)
            or len(ema_50_values) != len(candles)
        ):
            raise ValueError("Indicator length mismatch.")

        last_adx = adx_values[-1]
        last_rsi = rsi_values[-1]
        last_ema_20 = ema_20_values[-1]
        last_ema_50 = ema_50_values[-1]
        if last_adx is None or last_adx < _ADX_THRESHOLD:
            return []
        if last_rsi is None or last_ema_20 is None or last_ema_50 is None:
            return []

        last_candle = candles[-1]
        if not _higher_high_higher_low(candles[-_STRUCTURE_LOOKBACK:]):
            return []

        price_above_ema = last_candle.close > last_ema_20 or last_candle.close > last_ema_50
        if not price_above_ema:
            return []

        pullback_hit_ema = (
            last_candle.low <= last_ema_20 <= last_candle.high
            or last_candle.low <= last_ema_50 <= last_candle.high
        )
        pullback_rsi = 40 <= last_rsi <= 50
        pullback_fib, last_swing_low = _fib_pullback(candles)
        if not (pullback_hit_ema or pullback_rsi or pullback_fib):
            return []

        volume_ratio = _volume_ratio(candles, _VOLUME_SMA_PERIOD)
        confidence = _confidence(last_adx, volume_ratio, _ADX_THRESHOLD)

        return [
            Signal(
                symbol=last_candle.symbol,
                direction=SignalDirection.LONG,
                entry_zone=(last_candle.low, last_candle.high),
                invalidation_price=last_swing_low,
                confidence=confidence,
                timestamp=last_candle.timestamp,
                tags=["pullback", "trend", "continuation"],
                strategy_name=self.name,
            )
        ]


def _higher_high_higher_low(candles: Sequence[Candle]) -> bool:
    if len(candles) < 3:
        return False
    highs = [candle.high for candle in candles]
    lows = [candle.low for candle in candles]
    return highs[0] < highs[1] < highs[2] and lows[0] < lows[1] < lows[2]


def _fib_pullback(candles: Sequence[Candle]) -> tuple[bool, float]:
    recent_high = max(candle.high for candle in candles)
    recent_low = min(candle.low for candle in candles)
    if recent_high <= recent_low:
        return False, recent_low
    last_close = candles[-1].close
    retracement = (recent_high - last_close) / (recent_high - recent_low)
    return _FIB_LOW <= retracement <= _FIB_HIGH, recent_low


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


register_strategy(PullbackStrategy)


__all__ = ["PullbackStrategy"]
