"""Position management strategy for tranche additions on open positions."""

from __future__ import annotations

import math
from typing import Iterable, Mapping, Sequence

from core.position.tranche_manager import can_add_tranche
from core.risk.models import TradeDirection
from data.market.models import Candle

from ..base_strategy import BaseStrategy
from ..position_management_context import (
    ManagedPosition,
    PositionManagementConfig,
    StopMethod,
    get_position_management_context,
)
from ..registry import register_strategy
from ..signal import Signal, SignalConfidence, SignalDirection
from ..tranche_risk import calculate_risk_preserving_stop


class PositionManagementStrategy(BaseStrategy):
    name = "position_management"

    def generate_signals(
        self,
        candles: Sequence[Candle],
        indicators: Mapping[str, Sequence[float | None]],
    ) -> list[Signal]:
        self._validate_common_inputs(candles, indicators)
        if len(candles) < 2:
            return []

        context = get_position_management_context()
        position = _position_for_symbol(context.positions_provider(), candles[-1].symbol)
        if position is None:
            return []
        if position.state.total_quantity <= 0:
            return []

        tranche_number = len(position.state.open_tranches) + 1
        if tranche_number > position.plan.tranche_count:
            return []

        try:
            tranche_quantity = position.plan.tranche_quantity(tranche_number)
        except ValueError:
            return []
        if tranche_quantity < 1:
            return []

        current_price = candles[-1].close
        if current_price <= 0:
            return []

        config = context.config
        if config.stop_method == StopMethod.PSAR:
            self._require_indicators(indicators, ["psar"])
        else:
            self._require_indicators(indicators, ["atr"])

        stop_price = _stop_price_for_tranche(
            position,
            candles,
            indicators,
            config,
            tranche_number,
            tranche_quantity,
            current_price,
        )
        if stop_price is None:
            return []

        stop_distance = abs(current_price - stop_price)
        if stop_distance <= 0:
            return []

        decision = can_add_tranche(
            position.plan,
            position.state,
            current_price=current_price,
            stop_distance=stop_distance,
        )
        if not decision.allowed:
            return []
        if decision.quantity != tranche_quantity:
            return []

        direction = _signal_direction(position.direction)
        return [
            Signal(
                symbol=position.plan.symbol,
                direction=direction,
                entry_zone=(current_price, current_price),
                invalidation_price=stop_price,
                confidence=SignalConfidence.MEDIUM,
                timestamp=candles[-1].timestamp,
                tags=["position_management", f"tranche_{tranche_number}"],
                strategy_name=self.name,
            )
        ]


def _position_for_symbol(positions: Iterable[ManagedPosition], symbol: str) -> ManagedPosition | None:
    lookup = {pos.symbol.upper(): pos for pos in positions}
    return lookup.get(symbol.upper())


def _signal_direction(direction: TradeDirection) -> SignalDirection:
    if direction == TradeDirection.LONG:
        return SignalDirection.LONG
    return SignalDirection.SHORT


def _stop_price_for_tranche(
    position: ManagedPosition,
    candles: Sequence[Candle],
    indicators: Mapping[str, Sequence[float | None]],
    config: PositionManagementConfig,
    tranche_number: int,
    tranche_quantity: int,
    current_price: float,
) -> float | None:
    min_gap = current_price * config.min_stop_gap_pct
    if tranche_number == 2:
        if not _is_new_extreme(candles, position):
            return None
        return _stop_for_second_tranche(
            position,
            tranche_quantity,
            current_price,
            min_gap,
        )

    trailing_stop = _trailing_stop(candles, indicators, config, position.direction, current_price)
    if trailing_stop is None:
        return None

    if position.direction == TradeDirection.LONG:
        min_stop = current_price - min_gap
        if position.state.avg_entry_price > min_stop:
            return None
        stop = min(trailing_stop, min_stop)
        if stop < position.state.avg_entry_price:
            stop = position.state.avg_entry_price
        return stop

    min_stop = current_price + min_gap
    if position.state.avg_entry_price < min_stop:
        return None
    stop = max(trailing_stop, min_stop)
    if stop > position.state.avg_entry_price:
        stop = position.state.avg_entry_price
    return stop


def _stop_for_second_tranche(
    position: ManagedPosition,
    tranche_quantity: int,
    current_price: float,
    min_gap: float,
) -> float | None:
    base_stop = position.stop_price
    if base_stop <= 0:
        return None

    result = calculate_risk_preserving_stop(
        existing_tranches=position.state.open_tranches,
        tranche_weights=position.plan.tranche_sequence,
        max_quantity=position.plan.max_quantity,
        base_stop=base_stop,
        next_entry_price=current_price,
        direction=position.direction,
    )
    if result is None:
        return None
    if result.tranche_quantity != tranche_quantity:
        return None

    if abs(current_price - result.stop_price) < min_gap:
        return None
    return result.stop_price


def _trailing_stop(
    candles: Sequence[Candle],
    indicators: Mapping[str, Sequence[float | None]],
    config: PositionManagementConfig,
    direction: TradeDirection,
    current_price: float,
) -> float | None:
    if config.stop_method == StopMethod.PSAR:
        psar_values = indicators["psar"]
        _ensure_length(psar_values, candles, "psar")
        stop = psar_values[-1]
        if stop is None or not math.isfinite(stop) or stop <= 0:
            return None
        return stop

    atr_values = indicators["atr"]
    _ensure_length(atr_values, candles, "atr")
    atr_value = atr_values[-1]
    if atr_value is None or not math.isfinite(atr_value) or atr_value <= 0:
        return None
    offset = atr_value * config.atr_multiplier
    if direction == TradeDirection.LONG:
        stop = current_price - offset
    else:
        stop = current_price + offset
    if stop <= 0:
        return None
    return stop


def _ensure_length(values: Sequence[float | None], candles: Sequence[Candle], label: str) -> None:
    if len(values) != len(candles):
        raise ValueError(f"{label.upper()} indicator length mismatch.")


def _is_new_extreme(candles: Sequence[Candle], position: ManagedPosition) -> bool:
    if len(candles) < 2:
        return False
    current = candles[-1]
    history = candles[:-1]
    if position.last_tranche_timestamp is not None:
        history = [candle for candle in history if candle.timestamp > position.last_tranche_timestamp]
        if not history:
            return False
    if position.direction == TradeDirection.LONG:
        return current.high > max(candle.high for candle in history)
    return current.low < min(candle.low for candle in history)


register_strategy(PositionManagementStrategy)


__all__ = ["PositionManagementStrategy"]
