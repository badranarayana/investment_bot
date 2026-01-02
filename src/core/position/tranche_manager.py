"""Deterministic tranche sequencing and validation logic."""

from __future__ import annotations

from .config import load_position_config
from .models import PositionPlan, PositionState, TrancheDecision


def _decision(allowed: bool, reason: str, quantity: int, tranche_number: int) -> TrancheDecision:
    return TrancheDecision(
        allowed=allowed,
        reason=reason,
        quantity=quantity,
        tranche_number=tranche_number,
    )


def _ensure_inputs(
    position_plan: PositionPlan | None,
    current_price: float,
    stop_distance: float,
) -> None:
    if position_plan is None:
        raise ValueError("position_plan must be provided.")
    if current_price is None or stop_distance is None:
        raise ValueError("current_price and stop_distance must be provided.")
    if current_price <= 0 or stop_distance <= 0:
        raise ValueError("current_price and stop_distance must be positive.")


def _expected_tranche_number(position_state: PositionState) -> int:
    return len(position_state.open_tranches) + 1


def _validate_symbol_alignment(plan: PositionPlan, state: PositionState) -> None:
    if plan.symbol != state.symbol:
        raise ValueError("Position plan and position state symbols must match.")


def can_add_tranche(
    position_plan: PositionPlan | None,
    position_state: PositionState | None,
    current_price: float,
    stop_distance: float,
) -> TrancheDecision:
    """Determine whether the next tranche can be added safely."""
    if position_state is None:
        return _decision(False, "Position state is required.", 0, 0)

    _ensure_inputs(position_plan, current_price, stop_distance)
    assert position_plan  # for type checking
    _validate_symbol_alignment(position_plan, position_state)

    config = load_position_config()
    current_tranches = len(position_state.open_tranches)
    if current_tranches >= config.max_tranches:
        return _decision(
            False,
            "Maximum number of tranches already open.",
            0,
            current_tranches + 1,
        )

    tranche_number = _expected_tranche_number(position_state)
    tranche_quantity = position_plan.tranche_quantity(tranche_number)
    if tranche_quantity < 1:
        return _decision(False, "Tranche quantity rounded to zero; cannot add tranche.", 0, tranche_number)

    if tranche_number >= config.break_even_after_tranche and position_state.avg_entry_price > current_price:
        return _decision(False, "Break-even condition not met.", 0, tranche_number)

    if tranche_number == 1:
        return _decision(True, "Initial tranche approved.", tranche_quantity, tranche_number)

    if position_state.total_quantity <= 0:
        return _decision(False, "Cannot pyramid without an existing filled tranche.", 0, tranche_number)

    existing_unrealized_profit = (current_price - position_state.avg_entry_price) * position_state.total_quantity
    new_tranche_risk = tranche_quantity * stop_distance
    if existing_unrealized_profit < new_tranche_risk:
        return _decision(
            False,
            "Insufficient unrealized profit to cover additional risk",
            0,
            tranche_number,
        )

    return _decision(True, "Tranche approved.", tranche_quantity, tranche_number)


__all__ = ["can_add_tranche"]
