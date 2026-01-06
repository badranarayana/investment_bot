"""Reusable tranche risk preservation helpers."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

from core.position.models import TrancheState
from core.risk.models import TradeDirection


@dataclass(frozen=True)
class RiskPreservingStop:
    stop_price: float
    tranche_quantity: int


def _tranche_quantity(
    tranche_weights: Sequence[float],
    max_quantity: int,
    tranche_number: int,
) -> int | None:
    try:
        weight = float(tranche_weights[tranche_number - 1])
    except (IndexError, TypeError, ValueError):
        return None
    if weight <= 0 or weight > 1:
        return None
    quantity = math.floor(max_quantity * weight)
    if quantity < 1:
        return None
    return quantity


def _weighted_average_entry(
    tranches: Sequence[TrancheState],
    next_entry_price: float,
    next_quantity: int,
) -> float | None:
    if next_entry_price <= 0 or next_quantity < 0:
        return None
    total_qty = next_quantity
    weighted_sum = next_entry_price * next_quantity
    for tranche in tranches:
        if tranche.quantity <= 0 or tranche.entry_price <= 0:
            return None
        total_qty += tranche.quantity
        weighted_sum += tranche.entry_price * tranche.quantity
    if total_qty <= 0:
        return None
    return weighted_sum / total_qty


def calculate_risk_preserving_stop(
    *,
    existing_tranches: Sequence[TrancheState],
    tranche_weights: Sequence[float],
    max_quantity: int,
    base_stop: float,
    next_entry_price: float,
    direction: TradeDirection,
) -> RiskPreservingStop | None:
    """
    Compute the next tranche stop using tranche-2, tranche-3, and tranche-4+ rules.

    Returns None when inputs cannot support a valid stop or quantity.
    """
    if not existing_tranches or not tranche_weights:
        return None
    if max_quantity <= 0 or base_stop <= 0 or next_entry_price <= 0:
        return None

    next_tranche_number = len(existing_tranches) + 1
    if next_tranche_number > len(tranche_weights):
        return None

    tranche_quantity = _tranche_quantity(tranche_weights, max_quantity, next_tranche_number)
    if tranche_quantity is None:
        return None

    if next_tranche_number == 2:
        first_tranche = existing_tranches[0]
        if first_tranche.quantity <= 0 or first_tranche.entry_price <= 0:
            return None

        combined_qty = first_tranche.quantity + tranche_quantity
        if combined_qty <= 0:
            return None

        if direction == TradeDirection.LONG:
            initial_risk = (first_tranche.entry_price - base_stop) * first_tranche.quantity
            if initial_risk <= 0:
                return None
            stop_price = (
                (first_tranche.entry_price * first_tranche.quantity + next_entry_price * tranche_quantity)
                - initial_risk
            ) / combined_qty
            if stop_price <= base_stop or stop_price >= next_entry_price:
                return None
        elif direction == TradeDirection.SHORT:
            initial_risk = (base_stop - first_tranche.entry_price) * first_tranche.quantity
            if initial_risk <= 0:
                return None
            stop_price = (
                (first_tranche.entry_price * first_tranche.quantity + next_entry_price * tranche_quantity)
                + initial_risk
            ) / combined_qty
            if stop_price >= base_stop or stop_price <= next_entry_price:
                return None
        else:
            return None

        if not math.isfinite(stop_price) or stop_price <= 0:
            return None
        return RiskPreservingStop(stop_price=stop_price, tranche_quantity=tranche_quantity)

    weighted_average = _weighted_average_entry(existing_tranches, next_entry_price, tranche_quantity)
    if weighted_average is None or not math.isfinite(weighted_average):
        return None

    if next_tranche_number == 3:
        if direction == TradeDirection.LONG:
            stop_price = max(base_stop, weighted_average)
            if stop_price < weighted_average or stop_price >= next_entry_price:
                return None
        elif direction == TradeDirection.SHORT:
            stop_price = min(base_stop, weighted_average)
            if stop_price > weighted_average or stop_price <= next_entry_price:
                return None
        else:
            return None
        if not math.isfinite(stop_price) or stop_price <= 0:
            return None
        return RiskPreservingStop(stop_price=stop_price, tranche_quantity=tranche_quantity)

    if next_tranche_number >= 4:
        if direction == TradeDirection.LONG:
            if base_stop <= weighted_average or base_stop >= next_entry_price:
                return None
        elif direction == TradeDirection.SHORT:
            if base_stop >= weighted_average or base_stop <= next_entry_price:
                return None
        else:
            return None
        if not math.isfinite(base_stop) or base_stop <= 0:
            return None
        return RiskPreservingStop(stop_price=base_stop, tranche_quantity=tranche_quantity)

    return None


__all__ = ["RiskPreservingStop", "calculate_risk_preserving_stop"]
