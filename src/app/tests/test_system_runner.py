import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from app.system_runner import (
    InMemoryStateStore,
    KillSwitch,
    RuntimeMode,
    SystemEngines,
    SystemRunner,
    SystemRunnerConfig,
)
from data.market.models import Candle, Timeframe
from execution.models import (
    ExecutionOrder,
    ExecutionOrderType,
    ExecutionResult,
    ExecutionSide,
    ExecutionStatus,
)
from strategies.signal import Signal, SignalConfidence, SignalDirection


@dataclass(frozen=True)
class RiskDecision:
    approved: bool


@dataclass(frozen=True)
class PositionDecision:
    symbol: str


@dataclass(frozen=True)
class PortfolioDecision:
    allowed: bool
    risk_state: str = "NORMAL"


def _make_candle(ts: datetime, price: float = 100.0) -> Candle:
    return Candle(
        symbol="TEST",
        timestamp=ts,
        open=price,
        high=price + 1,
        low=price - 1,
        close=price,
        volume=100.0,
        timeframe=Timeframe.DAILY,
    )


def _make_signal(ts: datetime) -> Signal:
    return Signal(
        symbol="TEST",
        direction=SignalDirection.LONG,
        entry_zone=(100.0, 101.0),
        invalidation_price=99.0,
        confidence=SignalConfidence.MEDIUM,
        timestamp=ts,
        tags=["test"],
        strategy_name="test_strategy",
    )


def _make_order(ts: datetime, tag: str = "order") -> ExecutionOrder:
    return ExecutionOrder(
        symbol="TEST",
        side=ExecutionSide.BUY,
        order_type=ExecutionOrderType.MARKET,
        price=None,
        quantity=10,
        tag=tag,
        timestamp=ts,
    )


class StaticMarketData:
    def __init__(self, candles_by_ts: dict[datetime, list[Candle]]) -> None:
        self._candles_by_ts = candles_by_ts

    def get_data(self, symbols, timestamp):
        return self._candles_by_ts[timestamp]


class SimpleIndicatorEngine:
    def compute(self, candles):
        return {"rsi": [50.0] * len(candles)}


class TimestampStrategyEngine:
    def generate_signals(self, candles, indicators):
        return [_make_signal(candles[-1].timestamp)]


class StaticStrategyEngine:
    def __init__(self, signals):
        self._signals = signals

    def generate_signals(self, candles, indicators):
        return self._signals


class StaticRiskEngine:
    def __init__(self, decisions):
        self._decisions = decisions

    def evaluate(self, signals):
        return self._decisions


class SequencePositionEngine:
    def __init__(self, outputs):
        self._outputs = list(outputs)
        self.calls = 0

    def calculate(self, risk_decisions):
        if self.calls >= len(self._outputs):
            raise AssertionError("Unexpected position engine call.")
        output = self._outputs[self.calls]
        self.calls += 1
        return output


class SequencePortfolioEngine:
    def __init__(self, outputs):
        self._outputs = list(outputs)
        self.calls = 0

    def validate(self, position_decisions):
        if self.calls >= len(self._outputs):
            raise AssertionError("Unexpected portfolio engine call.")
        output = self._outputs[self.calls]
        self.calls += 1
        return output


class SequenceTradeEngine:
    def __init__(self, outputs):
        self._outputs = list(outputs)
        self.calls = 0

    def update(self, portfolio_decisions):
        if self.calls >= len(self._outputs):
            raise AssertionError("Unexpected trade engine call.")
        output = self._outputs[self.calls]
        self.calls += 1
        return output


class QueueExecutionEngine:
    def __init__(self, results):
        self._results = list(results)
        self.submitted: list[ExecutionOrder] = []
        self.cancelled: list[str] = []

    def submit_order(self, order: ExecutionOrder):
        self.submitted.append(order)
        if not self._results:
            raise AssertionError("Unexpected order submission.")
        return self._results.pop(0)

    def cancel_order(self, order_id: str):
        self.cancelled.append(order_id)
        return ExecutionResult(
            order_id=order_id,
            status=ExecutionStatus.CANCELLED,
            filled_quantity=0,
            avg_fill_price=None,
            message="cancelled",
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        )


class FailingExecutionEngine:
    def submit_order(self, order):
        raise AssertionError("Execution engine should not be called.")

    def cancel_order(self, order_id):
        raise AssertionError("Cancel should not be called.")


def _build_runner(
    store,
    market_data,
    indicator_engine,
    strategy_engine,
    risk_engine,
    position_engine,
    portfolio_engine,
    trade_engine,
    execution_engine,
):
    engines = SystemEngines(
        market_data=market_data,
        indicator_engine=indicator_engine,
        strategy_engine=strategy_engine,
        risk_engine=risk_engine,
        position_engine=position_engine,
        portfolio_engine=portfolio_engine,
        trade_engine=trade_engine,
        execution_engine=execution_engine,
    )
    config = SystemRunnerConfig(
        mode=RuntimeMode.BACKTEST,
        engines=engines,
        state_store=store,
        kill_switch=KillSwitch(),
    )
    return SystemRunner(config)


def test_backtest_run_is_deterministic() -> None:
    ts1 = datetime(2024, 1, 1, tzinfo=timezone.utc)
    ts2 = datetime(2024, 1, 2, tzinfo=timezone.utc)
    candles_by_ts = {ts1: [_make_candle(ts1)], ts2: [_make_candle(ts2, 101.0)]}

    def build_runner(store):
        orders = [_make_order(ts1, "order-1"), _make_order(ts2, "order-2")]
        results = [
            ExecutionResult(
                order_id="order-1",
                status=ExecutionStatus.FILLED,
                filled_quantity=10,
                avg_fill_price=100.0,
                message="filled",
                timestamp=ts1,
            ),
            ExecutionResult(
                order_id="order-2",
                status=ExecutionStatus.FILLED,
                filled_quantity=10,
                avg_fill_price=101.0,
                message="filled",
                timestamp=ts2,
            ),
        ]
        return _build_runner(
            store,
            StaticMarketData(candles_by_ts),
            SimpleIndicatorEngine(),
            TimestampStrategyEngine(),
            StaticRiskEngine([RiskDecision(approved=True)]),
            SequencePositionEngine([[PositionDecision("TEST")], [PositionDecision("TEST")]]),
            SequencePortfolioEngine(
                [
                    [PortfolioDecision(allowed=True)],
                    [PortfolioDecision(allowed=True)],
                ]
            ),
            SequenceTradeEngine([[orders[0]], [orders[1]]]),
            QueueExecutionEngine(list(results)),
        )

    store_one = InMemoryStateStore()
    store_two = InMemoryStateStore()
    build_runner(store_one).run(["TEST"], [ts1, ts2])
    build_runner(store_two).run(["TEST"], [ts1, ts2])
    assert store_one.logs == store_two.logs


def test_risk_rejection_blocks_execution() -> None:
    ts = datetime(2024, 1, 1, tzinfo=timezone.utc)
    candles_by_ts = {ts: [_make_candle(ts)]}

    position_engine = SequencePositionEngine([])
    runner = _build_runner(
        InMemoryStateStore(),
        StaticMarketData(candles_by_ts),
        SimpleIndicatorEngine(),
        TimestampStrategyEngine(),
        StaticRiskEngine([RiskDecision(approved=False)]),
        position_engine,
        SequencePortfolioEngine([]),
        SequenceTradeEngine([]),
        FailingExecutionEngine(),
    )

    runner.run(["TEST"], [ts])
    assert position_engine.calls == 0


def test_strategy_outputs_must_be_signals() -> None:
    ts = datetime(2024, 1, 1, tzinfo=timezone.utc)
    candles_by_ts = {ts: [_make_candle(ts)]}
    bad_strategy = StaticStrategyEngine([_make_order(ts)])

    runner = _build_runner(
        InMemoryStateStore(),
        StaticMarketData(candles_by_ts),
        SimpleIndicatorEngine(),
        bad_strategy,
        StaticRiskEngine([RiskDecision(approved=True)]),
        SequencePositionEngine([]),
        SequencePortfolioEngine([]),
        SequenceTradeEngine([]),
        FailingExecutionEngine(),
    )

    with pytest.raises(ValueError, match="Signal objects"):
        runner.run(["TEST"], [ts])


def test_execution_quantity_mismatch_raises() -> None:
    ts = datetime(2024, 1, 1, tzinfo=timezone.utc)
    candles_by_ts = {ts: [_make_candle(ts)]}
    order = _make_order(ts, "order-1")

    runner = _build_runner(
        InMemoryStateStore(),
        StaticMarketData(candles_by_ts),
        SimpleIndicatorEngine(),
        TimestampStrategyEngine(),
        StaticRiskEngine([RiskDecision(approved=True)]),
        SequencePositionEngine([[PositionDecision("TEST")]]),
        SequencePortfolioEngine([[PortfolioDecision(allowed=True)]]),
        SequenceTradeEngine([[order]]),
        QueueExecutionEngine(
            [
                ExecutionResult(
                    order_id="order-1",
                    status=ExecutionStatus.FILLED,
                    filled_quantity=5,
                    avg_fill_price=100.0,
                    message="filled",
                    timestamp=ts,
                )
            ]
        ),
    )

    with pytest.raises(ValueError, match="filled quantity mismatch"):
        runner.run(["TEST"], [ts])


def test_kill_switch_halts_and_cancels_pending_orders() -> None:
    ts1 = datetime(2024, 1, 1, tzinfo=timezone.utc)
    ts2 = datetime(2024, 1, 2, tzinfo=timezone.utc)
    candles_by_ts = {ts1: [_make_candle(ts1)], ts2: [_make_candle(ts2, 101.0)]}

    pending_result = ExecutionResult(
        order_id="pending-1",
        status=ExecutionStatus.PENDING,
        filled_quantity=0,
        avg_fill_price=None,
        message="pending",
        timestamp=ts1,
    )
    execution_engine = QueueExecutionEngine([pending_result])

    trade_engine = SequenceTradeEngine([[_make_order(ts1, "pending-1")]])
    portfolio_engine = SequencePortfolioEngine(
        [
            [PortfolioDecision(allowed=True)],
            [PortfolioDecision(allowed=True, risk_state="RISK_OFF")],
        ]
    )

    runner = _build_runner(
        InMemoryStateStore(),
        StaticMarketData(candles_by_ts),
        SimpleIndicatorEngine(),
        TimestampStrategyEngine(),
        StaticRiskEngine([RiskDecision(approved=True)]),
        SequencePositionEngine([[PositionDecision("TEST")], [PositionDecision("TEST")]]),
        portfolio_engine,
        trade_engine,
        execution_engine,
    )

    runner.run(["TEST"], [ts1, ts2])
    assert execution_engine.cancelled == ["pending-1"]
    assert trade_engine.calls == 1
