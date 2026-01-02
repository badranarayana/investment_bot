"""State machine for managing trade lifecycle transitions."""

from __future__ import annotations

from .config import load_trade_config
from .models import Trade, TradeAction, TradeDirection, TradeState, TradeUpdate


def _validate_state(state: TradeState) -> None:
    if state not in {TradeState.OPEN, TradeState.PARTIAL, TradeState.TRAILING, TradeState.CLOSED}:
        raise ValueError(f"Invalid trade state: {state}")


def _validate_price(value: float, field_name: str) -> None:
    if value <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")


def _stop_hit(trade: Trade, current_price: float) -> bool:
    if trade.direction == TradeDirection.LONG:
        return current_price <= trade.current_stop_price
    return current_price >= trade.current_stop_price


def _break_even_applied(trade: Trade) -> bool:
    if trade.direction == TradeDirection.LONG:
        return trade.current_stop_price >= trade.entry_price
    return trade.current_stop_price <= trade.entry_price


def evaluate_trade_state(trade: Trade, current_price: float) -> TradeUpdate:
    """
    Evaluate the trade state and enforce deterministic transitions.
    """

    _validate_state(trade.state)
    _validate_price(trade.entry_price, "trade.entry_price")
    _validate_price(trade.initial_stop_price, "trade.initial_stop_price")
    _validate_price(trade.current_stop_price, "trade.current_stop_price")
    _validate_price(current_price, "current_price")

    if trade.state == TradeState.CLOSED:
        return TradeUpdate(
            action=TradeAction.NONE,
            new_stop_price=None,
            exit_quantity=None,
            reason="Trade already closed.",
        )

    if trade.remaining_quantity <= 0 or _stop_hit(trade, current_price):
        trade.state = TradeState.CLOSED
        return TradeUpdate(
            action=TradeAction.FULL_EXIT,
            new_stop_price=None,
            exit_quantity=trade.remaining_quantity,
            reason="Trade closed due to stop hit or zero quantity.",
        )

    config = load_trade_config()

    if config.enable_partial_exits:
        if trade.partial_exit_count > 0 and trade.state == TradeState.OPEN:
            trade.state = TradeState.PARTIAL
            return TradeUpdate(
                action=TradeAction.NONE,
                new_stop_price=None,
                exit_quantity=None,
                reason="Transitioned from OPEN to PARTIAL after partial exit.",
            )
        if (
            trade.state == TradeState.PARTIAL
            and trade.partial_exit_count > 0
            and config.allow_trailing_stop
        ):
            trade.state = TradeState.TRAILING
            return TradeUpdate(
                action=TradeAction.NONE,
                new_stop_price=None,
                exit_quantity=None,
                reason="Transitioned to TRAILING state.",
            )
    else:
        if trade.state == TradeState.OPEN and _break_even_applied(trade):
            trade.state = TradeState.TRAILING
            return TradeUpdate(
                action=TradeAction.NONE,
                new_stop_price=None,
                exit_quantity=None,
                reason="Partial exits disabled; moving to TRAILING after break-even.",
            )

    return TradeUpdate(
        action=TradeAction.NONE,
        new_stop_price=None,
        exit_quantity=None,
        reason="No state transition required.",
    )


__all__ = ["evaluate_trade_state"]
