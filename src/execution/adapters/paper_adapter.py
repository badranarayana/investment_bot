"""Paper trading adapter with deterministic fills."""

from __future__ import annotations

from datetime import datetime

from ..config import PaperConfig
from ..models import ExecutionOrder, ExecutionResult, ExecutionSide, ExecutionStatus
from .base_adapter import BaseExecutionAdapter


class PaperExecutionAdapter(BaseExecutionAdapter):
    def __init__(self, config: PaperConfig) -> None:
        super().__init__()
        self._config = config

    def place_order(self, order: ExecutionOrder) -> ExecutionResult:
        base_price = order.price
        if base_price is None:
            raise ValueError("Paper adapter requires price for deterministic fills.")

        fill_price = _apply_costs(
            base_price,
            order.side,
            self._config.slippage_pct,
            self._config.commission_pct,
        )
        return ExecutionResult(
            order_id=self._next_order_id(),
            status=ExecutionStatus.FILLED,
            filled_quantity=order.quantity,
            avg_fill_price=fill_price,
            message="PAPER fill executed.",
            timestamp=order.timestamp,
        )

    def cancel_order(self, order_id: str) -> ExecutionResult:
        return ExecutionResult(
            order_id=order_id,
            status=ExecutionStatus.CANCELLED,
            filled_quantity=0,
            avg_fill_price=None,
            message="PAPER order cancelled.",
            timestamp=datetime(1970, 1, 1),
        )


def _apply_costs(
    price: float,
    side: ExecutionSide,
    slippage_pct: float,
    commission_pct: float,
) -> float:
    if side == ExecutionSide.BUY:
        adjusted = price * (1 + slippage_pct)
        return adjusted * (1 + commission_pct)
    adjusted = price * (1 - slippage_pct)
    return adjusted * (1 - commission_pct)


__all__ = ["PaperExecutionAdapter"]
