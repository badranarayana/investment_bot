"""Live trading adapter placeholder."""

from __future__ import annotations

from datetime import datetime

from ..config import LiveConfig
from ..models import ExecutionOrder, ExecutionResult, ExecutionStatus
from .base_adapter import BaseExecutionAdapter


class LiveExecutionAdapter(BaseExecutionAdapter):
    def __init__(self, config: LiveConfig) -> None:
        super().__init__()
        self._config = config

    def place_order(self, order: ExecutionOrder) -> ExecutionResult:
        message = "LIVE order submitted."
        if self._config.require_exchange_ack:
            message = "LIVE order submitted; awaiting exchange ack."
        return ExecutionResult(
            order_id=self._next_order_id(),
            status=ExecutionStatus.PENDING,
            filled_quantity=0,
            avg_fill_price=None,
            message=message,
            timestamp=order.timestamp,
        )

    def cancel_order(self, order_id: str) -> ExecutionResult:
        return ExecutionResult(
            order_id=order_id,
            status=ExecutionStatus.CANCELLED,
            filled_quantity=0,
            avg_fill_price=None,
            message="LIVE order cancelled.",
            timestamp=datetime(1970, 1, 1),
        )


__all__ = ["LiveExecutionAdapter"]
