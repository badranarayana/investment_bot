"""Adapter interface for execution backends."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..models import ExecutionOrder, ExecutionResult


class BaseExecutionAdapter(ABC):
    def __init__(self) -> None:
        self._counter = 0

    def _next_order_id(self) -> str:
        self._counter += 1
        return f"ORD-{self._counter:06d}"

    @abstractmethod
    def place_order(self, order: ExecutionOrder) -> ExecutionResult:
        """Place an order via the adapter."""

    @abstractmethod
    def cancel_order(self, order_id: str) -> ExecutionResult:
        """Cancel an order via the adapter."""


__all__ = ["BaseExecutionAdapter"]
