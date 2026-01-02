import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from execution.models import ExecutionOrder, ExecutionOrderType, ExecutionSide, ExecutionStatus
from execution.order_manager import OrderManager


def _order(tag: str, timestamp: datetime) -> ExecutionOrder:
    return ExecutionOrder(
        symbol="TEST",
        side=ExecutionSide.BUY,
        order_type=ExecutionOrderType.LIMIT,
        price=100.0,
        quantity=1,
        tag=tag,
        timestamp=timestamp,
    )


def test_duplicate_prevention_by_tag() -> None:
    manager = OrderManager(order_timeout_seconds=30, max_retries=1)
    order = _order("dup", datetime(2024, 1, 1, tzinfo=timezone.utc))
    manager.register_pending("ORD-000001", order)
    assert manager.is_duplicate("dup") is True


def test_timeout_cancels_pending_orders() -> None:
    manager = OrderManager(order_timeout_seconds=30, max_retries=1)
    submitted = datetime(2024, 1, 1, tzinfo=timezone.utc)
    order = _order("timeout", submitted)
    manager.register_pending("ORD-000002", order)
    results = manager.enforce_timeouts(submitted + timedelta(seconds=31))
    assert len(results) == 1
    assert results[0].status == ExecutionStatus.CANCELLED
