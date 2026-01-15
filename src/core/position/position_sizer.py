"""Position sizing logic that builds deterministic tranche plans."""

from __future__ import annotations

import math
from typing import Sequence, Tuple

from .config import load_position_config
from .models import PositionPlan

# TODO: need to revist in future

def _normalise_tranche_sequence(sequence: Sequence[float]) -> Tuple[float, ...]:
    if sequence is None:
        raise ValueError("tranche_sequence must be provided.")
    try:
        parsed = tuple(float(value) for value in sequence)
    except TypeError as exc:  # pragma: no cover - defensive
        raise ValueError("tranche_sequence must be an iterable of floats.") from exc
    if not parsed:
        raise ValueError("tranche_sequence cannot be empty.")
    total = sum(parsed)
    if not math.isclose(total, 1.0, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError("tranche_sequence must sum to 1.0.")
    return parsed


def _validate_tranche_quantities(plan: PositionPlan) -> None:
    total = 0
    for tranche_number in range(1, plan.tranche_count + 1):
        quantity = plan.tranche_quantity(tranche_number)
        if quantity < 0:
            raise ValueError("Calculated tranche quantities cannot be negative.")
        total += quantity
    if total > plan.max_quantity:
        raise ValueError("Sum of tranche quantities exceeds max_quantity ceiling.")


def build_position_plan(
    symbol: str,
    max_quantity: int,
    tranche_sequence: Sequence[float],
) -> PositionPlan:
    """
    Build a position plan adhering to deterministic tranche allocation rules.

    Parameters
    ----------
    symbol:
        Trading symbol approved by the risk engine.
    max_quantity:
        Quantity approved by the risk engine (already respecting lot size).
    tranche_sequence:
        Ordered percentage weights for each tranche.
    """

    config = load_position_config()
    parsed_sequence = _normalise_tranche_sequence(tranche_sequence)
    if len(parsed_sequence) != config.max_tranches:
        raise ValueError("tranche_sequence length must equal configured max_tranches.")
    plan = PositionPlan(
        symbol=symbol,
        max_quantity=max_quantity,
        tranche_sequence=parsed_sequence,
    )

    initial_quantity = math.floor(plan.max_quantity * config.initial_tranche_pct)
    if initial_quantity < 1:
        raise ValueError(
            "Initial tranche quantity rounded to zero; reject entire position."
        )

    _validate_tranche_quantities(plan)
    return plan


__all__ = ["build_position_plan"]
