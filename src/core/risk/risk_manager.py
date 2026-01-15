"""Core risk calculations and evaluation logic."""

from __future__ import annotations

import math
from typing import Iterable, Sequence

from .config import RiskConfig
from .models import OpenPosition, PortfolioState, RiskDecision, TradeRequest


def calculate_stop_distance(entry_price: float, stop_price: float) -> float:
    """Calculate the stop distance between entry and stop prices."""
    if entry_price is None or stop_price is None:
        raise ValueError("entry_price and stop_price must be provided.")
    if entry_price <= 0 or stop_price <= 0:
        raise ValueError("Prices must be positive.")
    if entry_price == stop_price:
        raise ValueError("entry_price and stop_price cannot be equal.")
    return abs(entry_price - stop_price)


def calculate_position_size(
    capital: float,
    risk_per_trade: float,
    stop_distance: float,
    lot_size: int,
) -> int:
    """Calculate the maximum safe quantity for a trade."""
    if capital <= 0:
        raise ValueError("capital must be positive.")
    if risk_per_trade <= 0 or risk_per_trade > 1:
        raise ValueError("risk_per_trade must be between 0 and 1 (exclusive of 0).")
    if stop_distance <= 0:
        raise ValueError("stop_distance must be positive.")
    if lot_size <= 0:
        raise ValueError("lot_size must be a positive integer.")

    risk_amount = capital * risk_per_trade
    raw_quantity = math.floor(risk_amount / stop_distance)
    if raw_quantity <= 0:
        return 0

    if lot_size == 1:
        return raw_quantity

    lots = raw_quantity // lot_size
    return lots * lot_size


def calculate_open_risk(open_positions: Iterable[OpenPosition]) -> float:
    """Calculate the aggregate open risk across positions."""
    total_risk = 0.0
    for position in open_positions:
        if position.entry_price <= 0 or position.stop_price <= 0:
            raise ValueError("Open position prices must be positive.")
        stop_distance = abs(position.entry_price - position.stop_price)
        total_risk += stop_distance * position.quantity
    return total_risk


def _build_decision(
    approved: bool,
    reason: str,
    quantity: int,
    risk_amount: float,
    stop_distance: float,
    portfolio_risk_after: float,
    symbol_risk_after: float,
) -> RiskDecision:
    return RiskDecision(
        approved=approved,
        reason=reason,
        quantity=quantity,
        risk_amount=risk_amount,
        stop_distance=stop_distance,
        portfolio_risk_pct_after=portfolio_risk_after,
        symbol_risk_pct_after=symbol_risk_after,
    )


def evaluate_trade(
    trade_request: TradeRequest,
    portfolio_state: PortfolioState,
    risk_config: RiskConfig,
) -> RiskDecision:
    """Evaluate whether a trade request satisfies the risk constraints."""
    if any(arg is None for arg in (trade_request, portfolio_state, risk_config)):
        raise ValueError("trade_request, portfolio_state, and risk_config are required.")

    capital = portfolio_state.capital
    if capital <= 0:
        raise ValueError("portfolio capital must be positive for risk evaluation.")

    stop_distance = calculate_stop_distance(trade_request.entry_price, trade_request.stop_price)
    risk_amount = capital * risk_config.risk_per_trade
    if risk_amount <= 0:
        raise ValueError("risk amount must be positive.")

    quantity = calculate_position_size(
        capital=capital,
        risk_per_trade=risk_config.risk_per_trade,
        stop_distance=stop_distance,
        lot_size=risk_config.lot_size,
    )

    open_positions: Sequence[OpenPosition] = portfolio_state.open_positions
    total_open_risk = calculate_open_risk(open_positions)
    symbol_open_risk = calculate_open_risk(
        position for position in open_positions if position.symbol == trade_request.symbol
    )

    new_trade_risk = quantity * stop_distance
    portfolio_risk_after_amount = total_open_risk + new_trade_risk
    symbol_risk_after_amount = symbol_open_risk + new_trade_risk
    portfolio_risk_pct_after = portfolio_risk_after_amount / capital
    symbol_risk_pct_after = symbol_risk_after_amount / capital

    if len(open_positions) >= risk_config.max_open_trades:
        return _build_decision(
            False,
            "Maximum open trades reached.",
            quantity,
            risk_amount,
            stop_distance,
            portfolio_risk_pct_after,
            symbol_risk_pct_after,
        )

    if quantity < 1:
        return _build_decision(
            False,
            "Calculated quantity violates minimum lot requirements.",
            0,
            risk_amount,
            stop_distance,
            total_open_risk / capital,
            symbol_open_risk / capital,
        )
    # TODO: why hardcoded value
    if new_trade_risk > risk_amount + 1e-9:
        return _build_decision(
            False,
            "Calculated quantity exceeds per-trade risk allowance.",
            0,
            risk_amount,
            stop_distance,
            total_open_risk / capital,
            symbol_open_risk / capital,
        )

    symbol_risk_cap = capital * risk_config.max_risk_per_symbol
    if symbol_risk_after_amount > symbol_risk_cap:
        return _build_decision(
            False,
            "Symbol risk limit exceeded.",
            quantity,
            risk_amount,
            stop_distance,
            portfolio_risk_pct_after,
            symbol_risk_pct_after,
        )

    portfolio_risk_cap = capital * risk_config.max_open_risk
    if portfolio_risk_after_amount > portfolio_risk_cap:
        return _build_decision(
            False,
            "Portfolio risk limit exceeded.",
            quantity,
            risk_amount,
            stop_distance,
            portfolio_risk_pct_after,
            symbol_risk_pct_after,
        )

    return _build_decision(
        True,
        "Approved",
        quantity,
        risk_amount,
        stop_distance,
        portfolio_risk_pct_after,
        symbol_risk_pct_after,
    )


__all__ = [
    "calculate_stop_distance",
    "calculate_position_size",
    "calculate_open_risk",
    "evaluate_trade",
]
