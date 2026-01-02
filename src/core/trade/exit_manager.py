"""Exit logic covering partial and full exits."""

from __future__ import annotations

import math

from .config import TradeLifecycleConfig, load_trade_config
from .models import Trade, TradeAction, TradeDirection, TradeUpdate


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


def _stop_hit(trade: Trade, current_price: float) -> bool:
    if trade.direction == TradeDirection.LONG:
        return current_price <= trade.current_stop_price
    return current_price >= trade.current_stop_price


def _partial_exit_allowed(trade: Trade, config: TradeLifecycleConfig) -> bool:
    if not config.enable_partial_exits:
        return False
    if trade.partial_exit_count >= config.max_partial_exits:
        return False
    if trade.partial_exit_count >= len(config.partial_exit_rules):
        return False
    return True


def evaluate_exits(trade: Trade, current_price: float) -> TradeUpdate:
    """
    Evaluate whether the trade should partially or fully exit.
    """

    _validate_price(trade.entry_price, "trade.entry_price")
    _validate_price(trade.initial_stop_price, "trade.initial_stop_price")
    _validate_price(trade.current_stop_price, "trade.current_stop_price")
    _validate_price(current_price, "current_price")

    config = load_trade_config()

    if trade.remaining_quantity <= 0:
        return TradeUpdate(
            action=TradeAction.FULL_EXIT,
            new_stop_price=None,
            exit_quantity=trade.remaining_quantity,
            reason="Remaining quantity depleted; close trade.",
        )

    if _stop_hit(trade, current_price):
        return TradeUpdate(
            action=TradeAction.FULL_EXIT,
            new_stop_price=None,
            exit_quantity=trade.remaining_quantity,
            reason="Price hit stop; exit trade.",
        )

    if not _partial_exit_allowed(trade, config):
        return TradeUpdate(
            action=TradeAction.NONE,
            new_stop_price=None,
            exit_quantity=None,
            reason="Partial exits not permitted or already completed.",
        )

    r_multiple = _calculate_r_multiple(trade, current_price)
    next_rule = config.partial_exit_rules[trade.partial_exit_count]
    if r_multiple < next_rule.r_multiple:
        return TradeUpdate(
            action=TradeAction.NONE,
            new_stop_price=None,
            exit_quantity=None,
            reason="R-multiple target not reached for partial exit.",
        )

    exit_quantity = math.floor(trade.quantity * next_rule.exit_pct)
    if exit_quantity < 1:
        raise ValueError("Exit quantity rounded to zero; invalid partial exit rule.")
    exit_quantity = min(exit_quantity, trade.remaining_quantity)
    if exit_quantity <= 0:
        raise ValueError("Partial exit quantity must be positive.")

    return TradeUpdate(
        action=TradeAction.PARTIAL_EXIT,
        new_stop_price=None,
        exit_quantity=exit_quantity,
        reason=f"Partial exit triggered at {next_rule.r_multiple:.2f}R.",
    )


__all__ = ["evaluate_exits"]
