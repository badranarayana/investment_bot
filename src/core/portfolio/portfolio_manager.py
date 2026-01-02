"""Evaluate whether the portfolio can accommodate a new position value."""

from __future__ import annotations

from .config import load_portfolio_config
from .models import PortfolioDecision, PortfolioState, RiskState

_CONFIG = load_portfolio_config()


def _ensure_valid_portfolio_state(portfolio_state: PortfolioState) -> None:
    if portfolio_state.capital <= 0:
        raise ValueError("Portfolio capital must be positive.")
    if portfolio_state.equity <= 0:
        raise ValueError("Portfolio equity must be positive.")
    if portfolio_state.equity_peak <= 0:
        raise ValueError("Portfolio equity_peak must be positive.")


def _ensure_non_negative_position_value(new_position_value: float) -> None:
    if new_position_value < 0:
        raise ValueError("new_position_value must be non-negative.")


def _calculate_capital_used(portfolio_state: PortfolioState) -> float:
    return sum(position.quantity * position.avg_entry_price for position in portfolio_state.positions)


def _calculate_drawdown(portfolio_state: PortfolioState) -> float:
    drawdown = (portfolio_state.equity_peak - portfolio_state.equity) / portfolio_state.equity_peak
    return max(drawdown, 0.0)


def _determine_risk_state(drawdown: float) -> RiskState:
    levels = _CONFIG.drawdown_levels
    if drawdown < levels.caution:
        return RiskState.NORMAL
    if drawdown < levels.risk_off:
        return RiskState.CAUTION
    return RiskState.RISK_OFF


def _build_decision(allowed: bool, reason: str, risk_state: RiskState) -> PortfolioDecision:
    return PortfolioDecision(allowed=allowed, reason=reason, risk_state=risk_state)


def evaluate_portfolio_state(
    portfolio_state: PortfolioState,
    new_position_value: float,
) -> PortfolioDecision:
    """
    Evaluate portfolio constraints for the proposed position value.
    """

    _ensure_valid_portfolio_state(portfolio_state)
    _ensure_non_negative_position_value(new_position_value)
    drawdown = _calculate_drawdown(portfolio_state)
    risk_state = _determine_risk_state(drawdown)

    if risk_state == RiskState.RISK_OFF:
        return _build_decision(
            allowed=False,
            reason="Portfolio is in RISK_OFF state; new positions are blocked.",
            risk_state=risk_state,
        )

    if len(portfolio_state.positions) >= _CONFIG.max_positions:
        return _build_decision(
            allowed=False,
            reason="Maximum number of positions already held.",
            risk_state=risk_state,
        )

    capital_used = _calculate_capital_used(portfolio_state)
    permitted_capital = portfolio_state.capital * _CONFIG.max_capital_usage_pct
    if capital_used + new_position_value > permitted_capital:
        return _build_decision(
            allowed=False,
            reason="Capital usage cap would be exceeded by this position.",
            risk_state=risk_state,
        )

    return _build_decision(
        allowed=True,
        reason="Portfolio constraints satisfied for new position.",
        risk_state=risk_state,
    )


__all__ = ["evaluate_portfolio_state"]
