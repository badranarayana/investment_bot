"""Order manager for tracking pending orders and enforcing safeguards."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Mapping

from .models import ExecutionOrder, ExecutionResult, ExecutionStatus


@dataclass
class _OrderState:
    order: ExecutionOrder
    submitted_at: datetime
    retries: int


class OrderManager:
    def __init__(self, order_timeout_seconds: int, max_retries: int) -> None:
        if order_timeout_seconds <= 0:
            raise ValueError("order_timeout_seconds must be positive.")
        if max_retries < 0:
            raise ValueError("max_retries must be non-negative.")
        self._timeout_seconds = order_timeout_seconds
        self._max_retries = max_retries
        self._pending: Dict[str, _OrderState] = {}
        self._tag_to_order_id: Dict[str, str] = {}
        self._retry_counts: Dict[str, int] = {}
        self._seen_tags: set[str] = set()

    def is_duplicate(self, tag: str) -> bool:
        return tag in self._seen_tags

    def mark_submitted(self, tag: str) -> None:
        self._seen_tags.add(tag)

    def register_pending(self, order_id: str, order: ExecutionOrder) -> None:
        self._pending[order_id] = _OrderState(order=order, submitted_at=order.timestamp, retries=0)
        self._tag_to_order_id[order.tag] = order_id
        self._seen_tags.add(order.tag)

    def mark_final(self, order_id: str) -> None:
        state = self._pending.pop(order_id, None)
        if state is not None:
            self._tag_to_order_id.pop(state.order.tag, None)

    def record_retry(self, tag: str) -> bool:
        count = self._retry_counts.get(tag, 0) + 1
        self._retry_counts[tag] = count
        return count <= self._max_retries

    def reset_retries(self, tag: str) -> None:
        self._retry_counts.pop(tag, None)

    def enforce_timeouts(self, current_time: datetime) -> List[ExecutionResult]:
        expired: List[ExecutionResult] = []
        for order_id, state in list(self._pending.items()):
            elapsed = (current_time - state.submitted_at).total_seconds()
            if elapsed > self._timeout_seconds:
                expired.append(
                    ExecutionResult(
                        order_id=order_id,
                        status=ExecutionStatus.CANCELLED,
                        filled_quantity=0,
                        avg_fill_price=None,
                        message="Order timeout; cancelled.",
                        timestamp=current_time,
                    )
                )
                self.mark_final(order_id)
        return expired


__all__ = ["OrderManager"]
