"""Zerodha execution adapter using Kite Connect."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, Iterable, List, Mapping, MutableMapping, Sequence

from ..audit_log import AuditLog
from ..models import (
    ExecutionOrder,
    ExecutionOrderType,
    ExecutionResult,
    ExecutionSide,
    ExecutionStatus,
)
from .base_adapter import BaseExecutionAdapter


@dataclass(frozen=True)
class ZerodhaCredentials:
    api_key: str
    api_secret: str
    access_token: str


@dataclass(frozen=True)
class ZerodhaAdapterConfig:
    mode: str
    max_retries: int = 2
    variety: str = "regular"
    exchange: str = "NSE"
    product: str = "MIS"
    validity: str = "DAY"


class ZerodhaExecutionAdapter(BaseExecutionAdapter):
    def __init__(
        self,
        credentials: ZerodhaCredentials,
        config: ZerodhaAdapterConfig,
        audit_log: AuditLog | None = None,
    ) -> None:
        super().__init__()
        if not credentials.api_key or not credentials.api_secret or not credentials.access_token:
            raise ValueError("Zerodha credentials are required.")
        self._credentials = credentials
        self._config = config
        self._audit_log = audit_log or AuditLog()
        self._kite = self._build_kite()
        self._status_cache: Dict[str, ExecutionStatus] = {}
        self._order_quantity: Dict[str, int] = {}
        self._paper_fills: Dict[str, ExecutionResult] = {}

        if self._config.max_retries < 0:
            raise ValueError("max_retries must be non-negative.")
        mode = self._config.mode.upper()
        if mode not in {"PAPER", "LIVE"}:
            raise ValueError("mode must be PAPER or LIVE.")
        if mode == "LIVE":
            self._validate_session()

    def _build_kite(self):
        try:
            from kiteconnect import KiteConnect  # type: ignore
        except Exception as exc:  # pragma: no cover - import validation
            raise ImportError("kiteconnect SDK is required for Zerodha adapter.") from exc

        kite = KiteConnect(api_key=self._credentials.api_key)
        kite.set_access_token(self._credentials.access_token)
        return kite

    def _validate_session(self) -> None:
        try:
            self._kite.profile()
        except Exception as exc:
            raise ValueError("Invalid or expired Zerodha access token.") from exc

    def place_order(self, order: ExecutionOrder) -> ExecutionResult:
        payload = self._build_payload(order)
        self._audit_log.record("submit_request", payload, order.timestamp)

        mode = self._config.mode.upper()
        if mode == "PAPER":
            result = self._simulate_paper_fill(order)
            self._audit_log.record(
                "submit_response",
                {"order_id": result.order_id, "status": result.status.value},
                result.timestamp,
            )
            return result

        attempts = 0
        while True:
            try:
                order_id = self._kite.place_order(**payload)
                result = ExecutionResult(
                    order_id=str(order_id),
                    status=ExecutionStatus.PENDING,
                    filled_quantity=0,
                    avg_fill_price=None,
                    message="LIVE order submitted.",
                    timestamp=order.timestamp,
                )
                self._order_quantity[result.order_id] = order.quantity
                self._audit_log.record(
                    "submit_response",
                    {"order_id": result.order_id, "status": result.status.value},
                    result.timestamp,
                )
                return result
            except Exception as exc:
                attempts += 1
                self._audit_log.record(
                    "submit_error",
                    {"error": str(exc), "attempts": attempts},
                    order.timestamp,
                )
                if attempts <= self._config.max_retries:
                    continue
                raise RuntimeError("Network error while placing Zerodha order.") from exc

    def cancel_order(self, order_id: str) -> ExecutionResult:
        mode = self._config.mode.upper()
        if mode == "PAPER":
            result = ExecutionResult(
                order_id=order_id,
                status=ExecutionStatus.CANCELLED,
                filled_quantity=0,
                avg_fill_price=None,
                message="PAPER order cancelled.",
                timestamp=datetime(1970, 1, 1),
            )
            self._audit_log.record(
                "cancel_response",
                {"order_id": order_id, "status": result.status.value},
                result.timestamp,
            )
            return result

        try:
            self._kite.cancel_order(variety=self._config.variety, order_id=order_id)
        except Exception as exc:
            self._audit_log.record(
                "cancel_error",
                {"order_id": order_id, "error": str(exc)},
                datetime(1970, 1, 1),
            )
            raise RuntimeError("Failed to cancel Zerodha order.") from exc

        result = ExecutionResult(
            order_id=order_id,
            status=ExecutionStatus.CANCELLED,
            filled_quantity=0,
            avg_fill_price=None,
            message="LIVE order cancelled.",
            timestamp=datetime(1970, 1, 1),
        )
        self._audit_log.record(
            "cancel_response",
            {"order_id": order_id, "status": result.status.value},
            result.timestamp,
        )
        return result

    def poll_order_status(self, order_id: str) -> ExecutionResult:
        mode = self._config.mode.upper()
        if mode == "PAPER":
            result = self._paper_fills.get(order_id)
            if result is None:
                raise ValueError("Unknown paper order id.")
            return result

        try:
            history = self._kite.order_history(order_id)
        except Exception as exc:
            self._audit_log.record(
                "status_error",
                {"order_id": order_id, "error": str(exc)},
                datetime(1970, 1, 1),
            )
            raise RuntimeError("Failed to fetch Zerodha order history.") from exc

        if not history:
            raise RuntimeError("Empty order history from Zerodha.")

        status = _map_status(history[-1].get("status"))
        fills = _extract_fills(history)
        filled_qty, avg_price = _aggregate_fills(fills)

        expected_qty = self._order_quantity.get(order_id)
        if status == ExecutionStatus.FILLED:
            if expected_qty is not None and filled_qty != expected_qty:
                raise RuntimeError("Quantity mismatch on completed order.")
        if status == ExecutionStatus.PARTIAL and filled_qty == 0:
            raise RuntimeError("Partial status with zero filled quantity.")

        result = ExecutionResult(
            order_id=order_id,
            status=status,
            filled_quantity=filled_qty,
            avg_fill_price=avg_price,
            message=f"Zerodha status {status.value}.",
            timestamp=datetime(1970, 1, 1),
        )

        previous = self._status_cache.get(order_id)
        if previous != status:
            self._status_cache[order_id] = status
            self._audit_log.record(
                "status_transition",
                {"order_id": order_id, "from": previous.value if previous else None, "to": status.value},
                result.timestamp,
            )
        return result

    def audit_entries(self):
        return self._audit_log.entries()

    def _build_payload(self, order: ExecutionOrder) -> Dict[str, Any]:
        order_type = _map_order_type(order.order_type)
        transaction_type = order.side.value
        payload: Dict[str, Any] = {
            "variety": self._config.variety,
            "exchange": self._config.exchange,
            "tradingsymbol": order.symbol,
            "transaction_type": transaction_type,
            "quantity": order.quantity,
            "order_type": order_type,
            "product": self._config.product,
            "validity": self._config.validity,
        }
        if order_type in {"LIMIT"}:
            if order.price is None:
                raise ValueError("Limit orders require a price.")
            payload["price"] = order.price
        elif order_type in {"SL", "SL-M"}:
            if order.price is None:
                raise ValueError("Stop orders require a price.")
            payload["trigger_price"] = order.price
            if order_type == "SL":
                payload["price"] = order.price
        return payload

    def _simulate_paper_fill(self, order: ExecutionOrder) -> ExecutionResult:
        if order.price is None:
            raise ValueError("Paper mode requires price for deterministic fills.")
        order_id = self._next_order_id()
        result = ExecutionResult(
            order_id=order_id,
            status=ExecutionStatus.FILLED,
            filled_quantity=order.quantity,
            avg_fill_price=order.price,
            message="PAPER Zerodha fill executed.",
            timestamp=order.timestamp,
        )
        self._paper_fills[order_id] = result
        return result


def _map_order_type(order_type: ExecutionOrderType) -> str:
    mapping = {
        ExecutionOrderType.MARKET: "MARKET",
        ExecutionOrderType.LIMIT: "LIMIT",
        ExecutionOrderType.SL: "SL",
        ExecutionOrderType.SL_M: "SL-M",
    }
    if order_type not in mapping:
        raise ValueError("Unsupported order type.")
    return mapping[order_type]


def _map_status(status: str | None) -> ExecutionStatus:
    if status is None:
        raise RuntimeError("Missing order status in history.")
    status = status.upper()
    if status in {"OPEN", "PENDING"}:
        return ExecutionStatus.PENDING
    if status == "COMPLETE":
        return ExecutionStatus.FILLED
    if status == "PARTIAL":
        return ExecutionStatus.PARTIAL
    if status == "CANCELLED":
        return ExecutionStatus.CANCELLED
    if status == "REJECTED":
        return ExecutionStatus.REJECTED
    raise RuntimeError(f"Unknown Zerodha status: {status}")


def _extract_fills(history: Sequence[Mapping[str, Any]]) -> List[tuple[int, float]]:
    fills: List[tuple[int, float]] = []
    for entry in history:
        if "fill_qty" in entry and "fill_price" in entry:
            fills.append((int(entry["fill_qty"]), float(entry["fill_price"])))
        elif "filled_quantity" in entry and "average_price" in entry and entry["filled_quantity"]:
            fills.append((int(entry["filled_quantity"]), float(entry["average_price"])))
    return fills


def _aggregate_fills(fills: Sequence[tuple[int, float]]) -> tuple[int, float | None]:
    if not fills:
        return 0, None
    total_qty = sum(qty for qty, _ in fills)
    if total_qty <= 0:
        return 0, None
    total_value = sum(qty * price for qty, price in fills)
    return total_qty, total_value / total_qty


__all__ = ["ZerodhaExecutionAdapter", "ZerodhaCredentials", "ZerodhaAdapterConfig"]
