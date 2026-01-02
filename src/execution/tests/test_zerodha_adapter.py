import sys
from datetime import datetime, timezone
from types import ModuleType
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))


class _FakeKite:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.access_token = None
        self.last_place = None
        self.last_cancel = None
        self.history_map = {}
        self.profile_called = False

    def set_access_token(self, token: str) -> None:
        self.access_token = token

    def profile(self):
        self.profile_called = True
        if self.access_token == "bad":
            raise Exception("Invalid token")
        return {"user_id": "demo"}

    def place_order(self, **kwargs):
        self.last_place = kwargs
        return "OID123"

    def cancel_order(self, variety, order_id):
        self.last_cancel = (variety, order_id)
        return order_id

    def order_history(self, order_id):
        return self.history_map[order_id]


def _install_kite_stub(monkeypatch: pytest.MonkeyPatch) -> _FakeKite:
    kite_module = ModuleType("kiteconnect")
    fake_kite = _FakeKite(api_key="key")

    class KiteConnect:
        def __init__(self, api_key: str):
            fake_kite.api_key = api_key

        def set_access_token(self, token: str) -> None:
            fake_kite.set_access_token(token)

        def profile(self):
            return fake_kite.profile()

        def place_order(self, **kwargs):
            return fake_kite.place_order(**kwargs)

        def cancel_order(self, variety, order_id):
            return fake_kite.cancel_order(variety, order_id)

        def order_history(self, order_id):
            return fake_kite.order_history(order_id)

    kite_module.KiteConnect = KiteConnect
    monkeypatch.setitem(sys.modules, "kiteconnect", kite_module)
    return fake_kite


def _adapter(monkeypatch: pytest.MonkeyPatch):
    fake_kite = _install_kite_stub(monkeypatch)
    from execution.adapters.zerodha_adapter import (
        ZerodhaAdapterConfig,
        ZerodhaCredentials,
        ZerodhaExecutionAdapter,
    )

    adapter = ZerodhaExecutionAdapter(
        credentials=ZerodhaCredentials(
            api_key="key", api_secret="secret", access_token="token"
        ),
        config=ZerodhaAdapterConfig(mode="LIVE", max_retries=0),
    )
    return adapter, fake_kite


def test_order_mapping_correctness(monkeypatch: pytest.MonkeyPatch) -> None:
    adapter, fake_kite = _adapter(monkeypatch)
    from execution.models import ExecutionOrder, ExecutionOrderType, ExecutionSide

    order = ExecutionOrder(
        symbol="RELIANCE",
        side=ExecutionSide.BUY,
        order_type=ExecutionOrderType.SL_M,
        price=2500.0,
        quantity=10,
        tag="tag1",
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )
    adapter.place_order(order)
    payload = fake_kite.last_place
    assert payload["order_type"] == "SL-M"
    assert payload["trigger_price"] == 2500.0
    assert "price" not in payload


def test_unsupported_order_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    adapter, _ = _adapter(monkeypatch)

    class FakeOrder:
        symbol = "TEST"
        side = type("Side", (), {"value": "BUY"})()
        order_type = "ICEBERG"
        price = 100.0
        quantity = 1
        tag = "fake"
        timestamp = datetime(2024, 1, 1, tzinfo=timezone.utc)

    with pytest.raises(ValueError, match="Unsupported order type"):
        adapter.place_order(FakeOrder())


def test_status_transition_and_partial_fill(monkeypatch: pytest.MonkeyPatch) -> None:
    adapter, fake_kite = _adapter(monkeypatch)
    from execution.models import ExecutionOrder, ExecutionOrderType, ExecutionSide, ExecutionStatus

    order = ExecutionOrder(
        symbol="INFY",
        side=ExecutionSide.BUY,
        order_type=ExecutionOrderType.LIMIT,
        price=1500.0,
        quantity=5,
        tag="tag2",
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
    )
    result = adapter.place_order(order)
    fake_kite.history_map[result.order_id] = [
        {"status": "OPEN"},
        {"status": "PARTIAL", "fill_qty": 2, "fill_price": 1500.0},
    ]
    partial = adapter.poll_order_status(result.order_id)
    assert partial.status == ExecutionStatus.PARTIAL
    assert partial.filled_quantity == 2

    fake_kite.history_map[result.order_id] = [
        {"status": "OPEN"},
        {"status": "PARTIAL", "fill_qty": 2, "fill_price": 1500.0},
        {"status": "COMPLETE", "fill_qty": 3, "fill_price": 1501.0},
    ]
    filled = adapter.poll_order_status(result.order_id)
    assert filled.status == ExecutionStatus.FILLED
    assert filled.filled_quantity == 5
