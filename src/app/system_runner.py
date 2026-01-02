"""End-to-end system orchestration layer."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, is_dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Mapping, MutableMapping, Sequence

from data.market.models import Candle
from execution.models import ExecutionOrder, ExecutionResult, ExecutionStatus
from strategies.signal import Signal


class RuntimeMode(str, Enum):
    BACKTEST = "BACKTEST"
    PAPER = "PAPER"
    LIVE = "LIVE"


class IndicatorValues(Mapping[str, Sequence[float | None]]):
    """Read-only wrapper for indicator values to avoid raw dict passing."""

    def __init__(self, values: Mapping[str, Sequence[float | None]]) -> None:
        self._items = tuple((key, tuple(vals)) for key, vals in values.items())
        self._lookup = {key: vals for key, vals in self._items}

    def __getitem__(self, key: str) -> Sequence[float | None]:
        return self._lookup[key]

    def __iter__(self):
        return iter(self._lookup)

    def __len__(self) -> int:
        return len(self._lookup)

    def __contains__(self, key: object) -> bool:
        return key in self._lookup


class KillSwitch:
    def __init__(self) -> None:
        self._triggered = False
        self._reason: str | None = None

    @property
    def triggered(self) -> bool:
        return self._triggered

    @property
    def reason(self) -> str | None:
        return self._reason

    def trigger(self, reason: str) -> None:
        if not reason:
            raise ValueError("Kill switch reason is required.")
        self._triggered = True
        self._reason = reason


class StateStore:
    def append(self, log_name: str, payload: Any) -> None:
        raise NotImplementedError


class InMemoryStateStore(StateStore):
    def __init__(self) -> None:
        self.logs: MutableMapping[str, list[Any]] = {}

    def append(self, log_name: str, payload: Any) -> None:
        self.logs.setdefault(log_name, []).append(payload)


class FileStateStore(StateStore):
    def __init__(self, base_dir: str | Path) -> None:
        self._base_dir = Path(base_dir)
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def append(self, log_name: str, payload: Any) -> None:
        path = self._base_dir / log_name
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(_serialize(payload)) + "\n")


@dataclass
class SystemEngines:
    market_data: Any
    indicator_engine: Any
    strategy_engine: Any
    risk_engine: Any
    position_engine: Any
    portfolio_engine: Any
    trade_engine: Any
    execution_engine: Any


@dataclass
class SystemRunnerConfig:
    mode: RuntimeMode
    engines: SystemEngines
    state_store: StateStore
    kill_switch: KillSwitch


class SystemRunner:
    def __init__(self, config: SystemRunnerConfig) -> None:
        if not isinstance(config.mode, RuntimeMode):
            raise ValueError("Runtime mode must be a RuntimeMode.")
        self._config = config
        self._pending_orders: list[str] = []

    def run(self, symbols: Sequence[str], timestamps: Sequence[datetime]) -> None:
        if not symbols:
            raise ValueError("symbols must be provided.")
        if not timestamps:
            raise ValueError("timestamps must be provided.")
        for timestamp in timestamps:
            if self._config.kill_switch.triggered:
                self._handle_kill_switch()
                break
            self._run_cycle(symbols, timestamp)
            if self._config.kill_switch.triggered:
                self._handle_kill_switch()
                break

    def _run_cycle(self, symbols: Sequence[str], timestamp: datetime) -> None:
        engines = self._config.engines
        candles = engines.market_data.get_data(symbols, timestamp)
        _ensure_sequence(candles, "candles")
        _ensure_not_dict_items(candles, "candles")
        _ensure_candles(candles)

        indicator_values = engines.indicator_engine.compute(candles)
        if isinstance(indicator_values, dict):
            indicator_values = IndicatorValues(indicator_values)
        if isinstance(indicator_values, dict):
            raise ValueError("Indicator values must not be raw dicts.")

        signals = engines.strategy_engine.generate_signals(candles, indicator_values)
        _ensure_sequence(signals, "signals")
        _ensure_not_dict_items(signals, "signals")
        _ensure_signal_types(signals)
        self._config.state_store.append("signals.log", {"timestamp": timestamp, "signals": signals})
        if not signals:
            return

        risk_decisions = engines.risk_engine.evaluate(signals)
        _ensure_sequence(risk_decisions, "risk_decisions")
        _ensure_not_dict_items(risk_decisions, "risk_decisions")
        self._config.state_store.append("risk.log", {"timestamp": timestamp, "risk": risk_decisions})
        if not _any_allowed(risk_decisions, "approved"):
            return

        position_decisions = engines.position_engine.calculate(risk_decisions)
        _ensure_sequence(position_decisions, "position_decisions")
        _ensure_not_dict_items(position_decisions, "position_decisions")
        self._config.state_store.append(
            "positions.log", {"timestamp": timestamp, "positions": position_decisions}
        )
        if not position_decisions:
            return

        portfolio_decisions = engines.portfolio_engine.validate(position_decisions)
        _ensure_sequence(portfolio_decisions, "portfolio_decisions")
        _ensure_not_dict_items(portfolio_decisions, "portfolio_decisions")
        self._config.state_store.append(
            "portfolio.log", {"timestamp": timestamp, "portfolio": portfolio_decisions}
        )
        if _risk_off_detected(portfolio_decisions):
            self._config.kill_switch.trigger("Portfolio drawdown breach.")
            return
        if not _any_allowed(portfolio_decisions, "allowed"):
            return

        trade_updates = engines.trade_engine.update(portfolio_decisions)
        _ensure_sequence(trade_updates, "trade_updates")
        _ensure_not_dict_items(trade_updates, "trade_updates")
        self._config.state_store.append("trades.log", {"timestamp": timestamp, "trades": trade_updates})
        if not trade_updates:
            return

        orders = _ensure_orders(trade_updates)
        self._config.state_store.append("orders.log", {"timestamp": timestamp, "orders": orders})

        results = self._submit_orders(orders)
        _ensure_sequence(results, "execution_results")
        self._config.state_store.append(
            "execution.log", {"timestamp": timestamp, "execution": results}
        )

    def _submit_orders(self, orders: Sequence[ExecutionOrder]) -> list[ExecutionResult]:
        engine = self._config.engines.execution_engine
        results: list[ExecutionResult] = []
        for order in orders:
            result = engine.submit_order(order)
            _validate_execution_result(order, result)
            results.append(result)
            if result.status in {ExecutionStatus.PENDING, ExecutionStatus.PARTIAL}:
                self._pending_orders.append(result.order_id)
        return results

    def _handle_kill_switch(self) -> None:
        engine = self._config.engines.execution_engine
        for order_id in list(self._pending_orders):
            engine.cancel_order(order_id)
        self._pending_orders.clear()
        self._config.state_store.append(
            "execution.log",
            {"timestamp": datetime(1970, 1, 1), "kill_switch": self._config.kill_switch.reason},
        )


def _ensure_sequence(values: Any, label: str) -> None:
    if values is None or not isinstance(values, Sequence):
        raise ValueError(f"{label} must be a sequence.")


def _ensure_not_dict_items(values: Sequence[Any], label: str) -> None:
    for item in values:
        if isinstance(item, dict):
            raise ValueError(f"{label} contains disallowed dict payloads.")


def _ensure_candles(candles: Sequence[Candle]) -> None:
    for candle in candles:
        if not isinstance(candle, Candle):
            raise ValueError("Market data must provide Candle objects.")


def _ensure_signal_types(signals: Sequence[Any]) -> None:
    for signal in signals:
        if not isinstance(signal, Signal):
            raise ValueError("Strategy output must be Signal objects only.")


def _any_allowed(decisions: Sequence[Any], attr: str) -> bool:
    allowed = False
    for decision in decisions:
        if hasattr(decision, attr):
            if bool(getattr(decision, attr)):
                allowed = True
        else:
            raise ValueError(f"Decision missing '{attr}' attribute.")
    return allowed


def _risk_off_detected(decisions: Sequence[Any]) -> bool:
    for decision in decisions:
        risk_state = getattr(decision, "risk_state", None)
        if isinstance(risk_state, str) and risk_state.upper() == "RISK_OFF":
            return True
    return False


def _ensure_orders(trade_updates: Sequence[Any]) -> list[ExecutionOrder]:
    orders: list[ExecutionOrder] = []
    for update in trade_updates:
        if not isinstance(update, ExecutionOrder):
            raise ValueError("Trade lifecycle output must be ExecutionOrder objects.")
        orders.append(update)
    return orders


def _validate_execution_result(order: ExecutionOrder, result: ExecutionResult) -> None:
    if not isinstance(result, ExecutionResult):
        raise ValueError("Execution result must be an ExecutionResult.")
    if result.status == ExecutionStatus.FILLED:
        if result.filled_quantity != order.quantity:
            raise ValueError("Execution filled quantity mismatch.")
    if result.status == ExecutionStatus.PARTIAL:
        if result.filled_quantity > order.quantity:
            raise ValueError("Execution filled quantity exceeds order quantity.")


def _serialize(value: Any) -> Any:
    if is_dataclass(value):
        return {key: _serialize(val) for key, val in asdict(value).items()}
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping):
        return {key: _serialize(val) for key, val in value.items()}
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
        return [_serialize(item) for item in value]
    return value


__all__ = [
    "RuntimeMode",
    "IndicatorValues",
    "KillSwitch",
    "StateStore",
    "InMemoryStateStore",
    "FileStateStore",
    "SystemEngines",
    "SystemRunnerConfig",
    "SystemRunner",
]
