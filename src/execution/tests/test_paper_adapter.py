import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from execution.adapters.paper_adapter import PaperExecutionAdapter
from execution.config import PaperConfig
from execution.models import ExecutionOrder, ExecutionOrderType, ExecutionSide, ExecutionStatus


def _order(side: ExecutionSide) -> ExecutionOrder:
    return ExecutionOrder(
        symbol="TEST",
        side=side,
        order_type=ExecutionOrderType.LIMIT,
        price=100.0,
        quantity=10,
        tag="order-1",
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )


def test_paper_order_fill_with_slippage_and_commission() -> None:
    adapter = PaperExecutionAdapter(PaperConfig(slippage_pct=0.01, commission_pct=0.001))
    buy_order = _order(ExecutionSide.BUY)
    result = adapter.place_order(buy_order)
    expected_price = 100.0 * (1 + 0.01) * (1 + 0.001)
    assert result.status == ExecutionStatus.FILLED
    assert result.avg_fill_price == pytest.approx(expected_price)

    sell_order = _order(ExecutionSide.SELL)
    result = adapter.place_order(sell_order)
    expected_price = 100.0 * (1 - 0.01) * (1 - 0.001)
    assert result.avg_fill_price == pytest.approx(expected_price)
