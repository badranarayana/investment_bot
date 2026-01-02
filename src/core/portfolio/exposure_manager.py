"""Exposure validation logic for symbols and sectors."""

from __future__ import annotations

from .config import load_portfolio_config
from .models import PortfolioState, PositionSnapshot

_CONFIG = load_portfolio_config()


def _ensure_positive_capital(portfolio_state: PortfolioState) -> None:
    if portfolio_state.capital <= 0:
        raise ValueError("Portfolio capital must be greater than zero to evaluate exposure.")


def _ensure_non_negative_position_value(new_position_value: float) -> None:
    if new_position_value < 0:
        raise ValueError("new_position_value cannot be negative.")


def _position_market_value(position: PositionSnapshot) -> float:
    return abs(position.quantity) * position.current_price


def _calculate_symbol_exposure_pct(portfolio_state: PortfolioState, symbol: str) -> float:
    symbol_value = sum(
        _position_market_value(position)
        for position in portfolio_state.positions
        if position.symbol == symbol
    )
    return symbol_value / portfolio_state.capital


def _calculate_sector_exposure_pct(portfolio_state: PortfolioState, sector: str) -> float:
    sector_value = sum(
        _position_market_value(position)
        for position in portfolio_state.positions
        if position.sector == sector
    )
    return sector_value / portfolio_state.capital


def check_symbol_exposure(
    portfolio_state: PortfolioState,
    symbol: str,
    new_position_value: float,
) -> bool:
    """
    Return True when taking an additional position value in the symbol respects the cap.
    """

    if not symbol:
        raise ValueError("Symbol must be provided for exposure checks.")
    _ensure_positive_capital(portfolio_state)
    _ensure_non_negative_position_value(new_position_value)

    current_pct = _calculate_symbol_exposure_pct(portfolio_state, symbol)
    new_position_pct = new_position_value / portfolio_state.capital
    total_pct = current_pct + new_position_pct
    return total_pct <= _CONFIG.max_exposure_per_symbol


def check_sector_exposure(
    portfolio_state: PortfolioState,
    sector: str,
    new_position_value: float,
) -> bool:
    """
    Return True when the sector exposure plus the new position value remains within the cap.
    """

    if not sector:
        return False
    _ensure_positive_capital(portfolio_state)
    _ensure_non_negative_position_value(new_position_value)

    current_pct = _calculate_sector_exposure_pct(portfolio_state, sector)
    new_position_pct = new_position_value / portfolio_state.capital
    total_pct = current_pct + new_position_pct
    return total_pct <= _CONFIG.max_exposure_per_sector


__all__ = ["check_sector_exposure", "check_symbol_exposure"]
