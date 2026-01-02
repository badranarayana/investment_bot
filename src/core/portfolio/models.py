"""Domain models for the portfolio engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Sequence, Tuple


class RiskState(str, Enum):
    NORMAL = "NORMAL"
    CAUTION = "CAUTION"
    RISK_OFF = "RISK_OFF"


@dataclass(frozen=True)
class PositionSnapshot:
    symbol: str
    sector: str
    quantity: int
    avg_entry_price: float
    current_price: float


@dataclass(frozen=True)
class PortfolioState:
    capital: float
    equity: float
    equity_peak: float
    positions: Tuple[PositionSnapshot, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        object.__setattr__(self, "positions", self._normalise_positions(self.positions))

    @staticmethod
    def _normalise_positions(
        positions: Sequence[PositionSnapshot] | Tuple[PositionSnapshot, ...],
    ) -> Tuple[PositionSnapshot, ...]:
        if isinstance(positions, tuple):
            return positions
        return tuple(positions)


@dataclass(frozen=True)
class PortfolioDecision:
    allowed: bool
    reason: str
    risk_state: RiskState


__all__ = [
    "PortfolioDecision",
    "PortfolioState",
    "PositionSnapshot",
    "RiskState",
]
