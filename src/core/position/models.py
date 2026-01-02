"""Data models for the position sizing and tranche engine."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Iterable, Tuple


def _normalise_symbol(symbol: str) -> str:
    if not symbol or not isinstance(symbol, str):
        raise ValueError("symbol must be a non-empty string.")
    stripped = symbol.strip()
    if not stripped:
        raise ValueError("symbol must be a non-empty string.")
    return stripped.upper()


def _validate_percentage(value: float, label: str) -> float:
    if value <= 0 or value > 1:
        raise ValueError(f"{label} must be between 0 and 1.")
    return float(value)


@dataclass(frozen=True)
class PositionPlan:
    """Represents a planned position split into deterministic tranches."""

    symbol: str
    max_quantity: int
    tranche_sequence: Tuple[float, ...]

    def __post_init__(self) -> None:
        object.__setattr__(self, "symbol", _normalise_symbol(self.symbol))
        if not isinstance(self.max_quantity, int) or self.max_quantity <= 0:
            raise ValueError("max_quantity must be a positive integer.")
        if not isinstance(self.tranche_sequence, Iterable):
            raise ValueError("tranche_sequence must be iterable.")
        sequence = tuple(float(pct) for pct in self.tranche_sequence)
        if not sequence:
            raise ValueError("tranche_sequence cannot be empty.")
        validated = tuple(
            _validate_percentage(pct, f"tranche_sequence[{idx}]")
            for idx, pct in enumerate(sequence)
        )
        total = sum(validated)
        if not math.isclose(total, 1.0, rel_tol=1e-9, abs_tol=1e-9):
            raise ValueError("tranche_sequence must sum to 1.0.")
        object.__setattr__(self, "tranche_sequence", validated)

    def tranche_quantity(self, tranche_number: int) -> int:
        """Return the integer quantity allocated to a tranche."""
        if tranche_number <= 0:
            raise ValueError("tranche_number must be >= 1.")
        if tranche_number > len(self.tranche_sequence):
            raise ValueError("tranche_number exceeds planned tranches.")
        pct = self.tranche_sequence[tranche_number - 1]
        return math.floor(self.max_quantity * pct)

    @property
    def tranche_count(self) -> int:
        return len(self.tranche_sequence)


@dataclass(frozen=True)
class TrancheState:
    """Represents an already executed tranche."""

    tranche_number: int
    quantity: int
    entry_price: float

    def __post_init__(self) -> None:
        if not isinstance(self.tranche_number, int) or self.tranche_number <= 0:
            raise ValueError("tranche_number must be a positive integer.")
        if not isinstance(self.quantity, int) or self.quantity <= 0:
            raise ValueError("quantity must be a positive integer.")
        if self.entry_price <= 0:
            raise ValueError("entry_price must be positive.")


@dataclass(frozen=True)
class PositionState:
    """Runtime state of the active position for a symbol."""

    symbol: str
    total_quantity: int
    avg_entry_price: float
    open_tranches: Tuple[TrancheState, ...] = field(default_factory=tuple)

    def __post_init__(self) -> None:
        object.__setattr__(self, "symbol", _normalise_symbol(self.symbol))
        if not isinstance(self.total_quantity, int) or self.total_quantity < 0:
            raise ValueError("total_quantity must be a non-negative integer.")
        if self.total_quantity == 0:
            if self.avg_entry_price < 0:
                raise ValueError("avg_entry_price cannot be negative.")
        else:
            if self.avg_entry_price <= 0:
                raise ValueError("avg_entry_price must be positive for open positions.")
        tranches = tuple(self.open_tranches or ())
        ordered = tuple(sorted(tranches, key=lambda t: t.tranche_number))
        expected = 1
        running_quantity = 0
        for tranche in ordered:
            if tranche.tranche_number != expected:
                raise ValueError("open_tranches must be sequential starting at 1.")
            expected += 1
            running_quantity += tranche.quantity
        if running_quantity != self.total_quantity:
            raise ValueError("total_quantity must equal the sum of open tranche quantities.")
        object.__setattr__(self, "open_tranches", ordered)


@dataclass(frozen=True)
class TrancheDecision:
    """Result of evaluating whether a tranche can be added."""

    allowed: bool
    reason: str
    quantity: int
    tranche_number: int


__all__ = [
    "PositionPlan",
    "PositionState",
    "TrancheDecision",
    "TrancheState",
]
