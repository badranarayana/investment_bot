import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from execution.config import ExecutionConfig, LiveConfig, PaperConfig
from execution.execution_engine import ExecutionEngine
from execution.models import ExecutionOrder, ExecutionOrderType, ExecutionSide, ExecutionStatus


def _config() -> ExecutionConfig:
    return ExecutionConfig(
        mode="PAPER",
        order_timeout_seconds=30,
        max_retries=1,
        paper=PaperConfig(slippage_pct=0.0, commission_pct=0.0),
        live=LiveConfig(require_exchange_ack=True, require_fill_confirmation=True),
    )


def _order(tag: str) -> ExecutionOrder:
    return ExecutionOrder(
        symbol="TEST",
        side=ExecutionSide.BUY,
        order_type=ExecutionOrderType.LIMIT,
        price=100.0,
        quantity=1,
        tag=tag,
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )


def test_submit_order_routes_and_logs() -> None:
    engine = ExecutionEngine(config=_config())
    result = engine.submit_order(_order("one"))
    assert result.status == ExecutionStatus.FILLED
    assert len(engine.audit_entries()) == 1


def test_duplicate_tag_rejected() -> None:
    engine = ExecutionEngine(config=_config())
    engine.submit_order(_order("dup"))
    with pytest.raises(ValueError, match="Duplicate order tag"):
        engine.submit_order(_order("dup"))
