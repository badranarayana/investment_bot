"""Core models for the backtesting engine."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Dict, List


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"


@dataclass(frozen=True)
class Order:
    symbol: str
    side: OrderSide
    order_type: OrderType
    price: float | None
    quantity: int
    timestamp: datetime

    def __post_init__(self) -> None:
        if not self.symbol:
            raise ValueError("Order symbol is required.")
        if not isinstance(self.side, OrderSide):
            raise ValueError("Order side must be OrderSide.")
        if not isinstance(self.order_type, OrderType):
            raise ValueError("Order type must be OrderType.")
        if self.quantity <= 0:
            raise ValueError("Order quantity must be positive.")
        if self.order_type == OrderType.LIMIT and self.price is None:
            raise ValueError("Limit orders require a price.")
        if self.order_type == OrderType.MARKET and self.price is not None:
            raise ValueError("Market orders must not specify a price.")
        if not isinstance(self.timestamp, datetime):
            raise ValueError("Order timestamp must be datetime.")


@dataclass(frozen=True)
class Fill:
    symbol: str
    price: float
    quantity: int
    timestamp: datetime

    def __post_init__(self) -> None:
        if not self.symbol:
            raise ValueError("Fill symbol is required.")
        if self.price <= 0:
            raise ValueError("Fill price must be positive.")
        if self.quantity <= 0:
            raise ValueError("Fill quantity must be positive.")
        if not isinstance(self.timestamp, datetime):
            raise ValueError("Fill timestamp must be datetime.")


@dataclass(frozen=True)
class TradeRecord:
    symbol: str
    entry_time: datetime
    exit_time: datetime
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    r_multiple: float


@dataclass(frozen=True)
class BacktestResult:
    trades: List[TradeRecord]
    equity_curve: List[float]
    metrics: Dict[str, float]


__all__ = [
    "Order",
    "OrderSide",
    "OrderType",
    "Fill",
    "TradeRecord",
    "BacktestResult",
]
