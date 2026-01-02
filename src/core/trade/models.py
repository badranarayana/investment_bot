"""Data models for the trade lifecycle engine."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class TradeDirection(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class TradeState(str, Enum):
    OPEN = "OPEN"
    PARTIAL = "PARTIAL"
    TRAILING = "TRAILING"
    CLOSED = "CLOSED"


class TradeAction(str, Enum):
    NONE = "NONE"
    UPDATE_STOP = "UPDATE_STOP"
    PARTIAL_EXIT = "PARTIAL_EXIT"
    FULL_EXIT = "FULL_EXIT"


@dataclass
class Trade:
    symbol: str
    direction: TradeDirection
    entry_price: float
    initial_stop_price: float
    current_stop_price: float
    quantity: int
    remaining_quantity: int
    realized_pnl: float
    state: TradeState
    partial_exit_count: int


@dataclass
class TradeUpdate:
    action: TradeAction
    new_stop_price: Optional[float]
    exit_quantity: Optional[int]
    reason: str


__all__ = [
    "Trade",
    "TradeAction",
    "TradeDirection",
    "TradeState",
    "TradeUpdate",
]
