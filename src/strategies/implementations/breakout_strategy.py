"""Breakout strategy based on resistance breaks with momentum filters."""

from __future__ import annotations

from typing import Mapping, Sequence

from data.market.models import Candle

from ..base_strategy import BaseStrategy
from ..registry import register_strategy
from ..signal import Signal, SignalConfidence, SignalDirection

_LOOKBACK_CANDLES = 20
_VOLUME_SMA_PERIOD = 20
_ADX_THRESHOLD = 25.0


class BreakoutStrategy(BaseStrategy):
    name = "breakout"

    def generate_signals(
        self,
        candles: Sequence[Candle],
        indicators: Mapping[str, Sequence[float | None]],
    ) -> list[Signal]:
        self._validate_common_inputs(candles, indicators)
        self._require_indicators(indicators, ["adx"])
        if len(candles) < _LOOKBACK_CANDLES + 1 or len(candles) < _VOLUME_SMA_PERIOD:
            return []

        adx_values = indicators["adx"]
        if len(adx_values) != len(candles):
            raise ValueError("ADX indicator length mismatch.")
        last_adx = adx_values[-1]
        if last_adx is None or last_adx < _ADX_THRESHOLD:
            return []

        last_candle = candles[-1]
        resistance_window = candles[-(_LOOKBACK_CANDLES + 1) : -1]
        resistance = max(candle.high for candle in resistance_window)

        volume_sma = _volume_sma(candles, _VOLUME_SMA_PERIOD)
        if volume_sma is None or volume_sma <= 0:
            return []
        volume_ratio = last_candle.volume / volume_sma
        if volume_ratio < 1.5:
            return []

        if last_candle.close <= resistance or last_candle.close <= last_candle.open:
            return []

        return [
            Signal(
                symbol=last_candle.symbol,
                direction=SignalDirection.LONG,
                entry_zone=(resistance, resistance * 1.01),
                invalidation_price=resistance * 0.99,
                confidence=_confidence(last_adx, volume_ratio, _ADX_THRESHOLD),
                timestamp=last_candle.timestamp,
                tags=["breakout", "momentum", "volatility"],
                strategy_name=self.name,
            )
        ]


def _volume_sma(candles: Sequence[Candle], period: int) -> float | None:
    if len(candles) < period:
        return None
    volumes = [candle.volume for candle in candles[-period:]]
    return sum(volumes) / period


def _confidence(adx_value: float, volume_ratio: float, threshold: float) -> SignalConfidence:
    if adx_value >= threshold + 10 and volume_ratio >= 2.0:
        return SignalConfidence.HIGH
    if adx_value <= threshold + 2 or volume_ratio < 1.6:
        return SignalConfidence.LOW
    return SignalConfidence.MEDIUM


register_strategy(BreakoutStrategy)


__all__ = ["BreakoutStrategy"]
