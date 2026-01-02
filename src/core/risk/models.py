"""Data models for the risk engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Iterable, Tuple


class TradeDirection(str, Enum):
    """Direction of a trade request."""

    LONG = "LONG"
    SHORT = "SHORT"


def _normalise_symbol(symbol: str) -> str:
    if not symbol or not symbol.strip():
        raise ValueError("Symbol must be a non-empty string.")
    return symbol.upper()


@dataclass(frozen=True)
class TradeRequest:
    """Incoming trade request being evaluated."""

    symbol: str
    direction: TradeDirection
    entry_price: float
    stop_price: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "symbol", _normalise_symbol(self.symbol))
        direction = self.direction
        if isinstance(direction, str):
            direction = direction.upper()
            try:
                direction = TradeDirection(direction)
            except ValueError as exc:  # pragma: no cover - defensive path
                raise ValueError("direction must be LONG or SHORT") from exc
        elif not isinstance(direction, TradeDirection):
            raise TypeError("direction must be a TradeDirection or string literal.")
        object.__setattr__(self, "direction", direction)


@dataclass(frozen=True)
class OpenPosition:
    """Existing open position in the portfolio."""

    symbol: str
    quantity: int
    entry_price: float
    stop_price: float

    def __post_init__(self) -> None:
        object.__setattr__(self, "symbol", _normalise_symbol(self.symbol))
        if not isinstance(self.quantity, int) or self.quantity <= 0:
            raise ValueError("quantity must be a positive integer for open positions.")


@dataclass(frozen=True)
class PortfolioState:
    """Current portfolio state used by the risk engine."""

    capital: float
    open_positions: Tuple[OpenPosition, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.capital < 0:
            raise ValueError("capital cannot be negative.")
        positions: Iterable[OpenPosition] = self.open_positions or ()
        object.__setattr__(self, "open_positions", tuple(positions))


@dataclass(frozen=True)
class RiskDecision:
    """Result of evaluating a trade request."""

    approved: bool
    reason: str
    quantity: int
    risk_amount: float
    stop_distance: float
    portfolio_risk_pct_after: float
    symbol_risk_pct_after: float
