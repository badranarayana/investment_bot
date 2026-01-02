"""Execution engine coordinating adapters, order manager, and audit log."""

from __future__ import annotations

from typing import Mapping

from .adapters.base_adapter import BaseExecutionAdapter
from .adapters.live_adapter import LiveExecutionAdapter
from .adapters.paper_adapter import PaperExecutionAdapter
from .audit_log import AuditLog
from .config import ExecutionConfig, load_execution_config
from .models import ExecutionOrder, ExecutionResult, ExecutionStatus
from .order_manager import OrderManager


class ExecutionEngine:
    def __init__(
        self,
        config: ExecutionConfig | None = None,
        adapter: BaseExecutionAdapter | None = None,
        audit_log: AuditLog | None = None,
    ) -> None:
        self._config = config or load_execution_config()
        self._audit_log = audit_log or AuditLog()
        self._order_manager = OrderManager(
            order_timeout_seconds=self._config.order_timeout_seconds,
            max_retries=self._config.max_retries,
        )
        self._adapter = adapter or self._build_adapter()

    def _build_adapter(self) -> BaseExecutionAdapter:
        if self._config.mode == "PAPER":
            return PaperExecutionAdapter(self._config.paper)
        if self._config.mode == "LIVE":
            return LiveExecutionAdapter(self._config.live)
        raise ValueError(f"Unsupported execution mode: {self._config.mode}")

    def submit_order(self, order: ExecutionOrder) -> ExecutionResult:
        if self._order_manager.is_duplicate(order.tag):
            raise ValueError(f"Duplicate order tag '{order.tag}' detected.")
        self._order_manager.mark_submitted(order.tag)

        attempts = 0
        while True:
            result = self._adapter.place_order(order)
            self._audit_log.record(
                "submit",
                {"order_id": result.order_id, "status": result.status.value, "tag": order.tag},
                result.timestamp,
            )

            if result.status in {ExecutionStatus.PENDING, ExecutionStatus.PARTIAL}:
                self._order_manager.register_pending(result.order_id, order)
                return result

            if result.status == ExecutionStatus.REJECTED and "NETWORK" in result.message.upper():
                attempts += 1
                if self._order_manager.record_retry(order.tag):
                    continue
                return result

            self._order_manager.reset_retries(order.tag)
            return result

    def cancel_order(self, order_id: str) -> ExecutionResult:
        result = self._adapter.cancel_order(order_id)
        self._audit_log.record(
            "cancel",
            {"order_id": order_id, "status": result.status.value},
            result.timestamp,
        )
        if result.status == ExecutionStatus.CANCELLED:
            self._order_manager.mark_final(order_id)
        return result

    def audit_entries(self) -> list:
        return self._audit_log.entries()

    def check_timeouts(self, current_time) -> list[ExecutionResult]:
        results = self._order_manager.enforce_timeouts(current_time)
        for result in results:
            self._audit_log.record(
                "timeout",
                {"order_id": result.order_id, "status": result.status.value},
                result.timestamp,
            )
        return results


__all__ = ["ExecutionEngine"]
