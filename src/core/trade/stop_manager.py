"""Stop management logic including break-even and trailing enforcement."""

from __future__ import annotations

from typing import Callable, Optional

from .config import TradeLifecycleConfig, load_trade_config
from .models import Trade, TradeAction, TradeDirection, TradeState, TradeUpdate

TrailingLogic = Callable[[Trade, float], Optional[float]]


def _validate_price(value: float, field_name: str) -> None:
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")


def _initial_stop_distance(trade: Trade) -> float:
    if trade.direction == TradeDirection.LONG:
        return trade.entry_price - trade.initial_stop_price
    return trade.initial_stop_price - trade.entry_price


def _calculate_r_multiple(trade: Trade, current_price: float) -> float:
    distance = _initial_stop_distance(trade)
    if distance <= 0:
        raise ValueError("Initial stop distance must be positive.")
    if trade.direction == TradeDirection.LONG:
        move = current_price - trade.entry_price
    else:
        move = trade.entry_price - current_price
    return move / distance


def _is_break_even_applied(trade: Trade) -> bool:
    if trade.direction == TradeDirection.LONG:
        return trade.current_stop_price >= trade.entry_price
    return trade.current_stop_price <= trade.entry_price


def _enforce_stop_direction(trade: Trade, new_stop_price: float) -> None:
    if trade.direction == TradeDirection.LONG and new_stop_price < trade.current_stop_price:
        raise ValueError("Stop cannot move backward for long trades.")
    if trade.direction == TradeDirection.SHORT and new_stop_price > trade.current_stop_price:
        raise ValueError("Stop cannot move backward for short trades.")


def _trailing_allowed(trade: Trade, config: TradeLifecycleConfig) -> bool:
    if not config.allow_trailing_stop:
        return False
    if config.enable_partial_exits:
        return trade.partial_exit_count > 0
    return _is_break_even_applied(trade)


def update_stop(
    trade: Trade,
    current_price: float,
    trailing_logic_fn: TrailingLogic | None = None,
) -> TradeUpdate:
    """
    Update stop price using break-even or trailing logic depending on trade progress.
    """

    _validate_price(trade.entry_price, "trade.entry_price")
    _validate_price(trade.initial_stop_price, "trade.initial_stop_price")
    _validate_price(trade.current_stop_price, "trade.current_stop_price")
    _validate_price(current_price, "current_price")

    config = load_trade_config()
    r_multiple = _calculate_r_multiple(trade, current_price)
    if (
        r_multiple >= config.move_stop_to_break_even_at_r
        and not _is_break_even_applied(trade)
    ):
        new_stop = trade.entry_price
        _enforce_stop_direction(trade, new_stop)
        return TradeUpdate(
            action=TradeAction.UPDATE_STOP,
            new_stop_price=new_stop,
            exit_quantity=None,
            reason="Moved stop to break-even.",
        )

    if trailing_logic_fn is None or not _trailing_allowed(trade, config):
        return TradeUpdate(
            action=TradeAction.NONE,
            new_stop_price=None,
            exit_quantity=None,
            reason="No stop update required.",
        )

    candidate_stop = trailing_logic_fn(trade, current_price)
    if candidate_stop is None:
        return TradeUpdate(
            action=TradeAction.NONE,
            new_stop_price=None,
            exit_quantity=None,
            reason="Trailing logic provided no update.",
        )
    _validate_price(candidate_stop, "candidate_stop_price")
    _enforce_stop_direction(trade, candidate_stop)
    if trade.direction == TradeDirection.LONG and candidate_stop > current_price:
        raise ValueError("Long trade stop cannot exceed current price.")
    if trade.direction == TradeDirection.SHORT and candidate_stop < current_price:
        raise ValueError("Short trade stop cannot be below current price.")
    if candidate_stop == trade.current_stop_price:
        return TradeUpdate(
            action=TradeAction.NONE,
            new_stop_price=None,
            exit_quantity=None,
            reason="Trailing stop unchanged.",
        )
    return TradeUpdate(
        action=TradeAction.UPDATE_STOP,
        new_stop_price=candidate_stop,
        exit_quantity=None,
        reason="Trailing stop updated.",
    )


__all__ = ["update_stop", "TrailingLogic"]
