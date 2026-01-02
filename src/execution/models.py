"""Execution engine models."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import math


class ExecutionSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class ExecutionOrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    SL = "SL"
    SL_M = "SL-M"


class ExecutionStatus(str, Enum):
    PENDING = "PENDING"
    FILLED = "FILLED"
    PARTIAL = "PARTIAL"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


@dataclass(frozen=True)
class ExecutionOrder:
    symbol: str
    side: ExecutionSide
    order_type: ExecutionOrderType
    price: float | None
    quantity: int
    tag: str
    timestamp: datetime

    def __post_init__(self) -> None:
        if not self.symbol:
            raise ValueError("ExecutionOrder symbol is required.")
        if not isinstance(self.side, ExecutionSide):
            raise ValueError("ExecutionOrder side must be ExecutionSide.")
        if not isinstance(self.order_type, ExecutionOrderType):
            raise ValueError("ExecutionOrder order_type must be ExecutionOrderType.")
        if self.quantity <= 0:
            raise ValueError("ExecutionOrder quantity must be positive.")
        if self.order_type in {ExecutionOrderType.LIMIT, ExecutionOrderType.SL, ExecutionOrderType.SL_M}:
            if self.price is None:
                raise ValueError("Limit/stop orders require a price.")
        if self.order_type == ExecutionOrderType.MARKET and self.price is not None:
            if self.price <= 0:
                raise ValueError("ExecutionOrder price must be positive when provided.")
        if not self.tag:
            raise ValueError("ExecutionOrder tag is required.")
        if not isinstance(self.timestamp, datetime):
            raise ValueError("ExecutionOrder timestamp must be datetime.")


@dataclass(frozen=True)
class ExecutionResult:
    order_id: str
    status: ExecutionStatus
    filled_quantity: int
    avg_fill_price: float | None
    message: str
    timestamp: datetime

    def __post_init__(self) -> None:
        if not self.order_id:
            raise ValueError("ExecutionResult order_id is required.")
        if not isinstance(self.status, ExecutionStatus):
            raise ValueError("ExecutionResult status must be ExecutionStatus.")
        if self.filled_quantity < 0:
            raise ValueError("ExecutionResult filled_quantity cannot be negative.")
        if self.avg_fill_price is not None and (
            not math.isfinite(self.avg_fill_price) or self.avg_fill_price <= 0
        ):
            raise ValueError("ExecutionResult avg_fill_price must be positive when provided.")
        if not isinstance(self.timestamp, datetime):
            raise ValueError("ExecutionResult timestamp must be datetime.")


__all__ = [
    "ExecutionOrder",
    "ExecutionResult",
    "ExecutionSide",
    "ExecutionOrderType",
    "ExecutionStatus",
]
