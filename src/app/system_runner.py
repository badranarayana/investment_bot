"""End-to-end system orchestration layer."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, MutableMapping, Sequence, TYPE_CHECKING

from data.market.models import Candle
from execution.models import ExecutionOrder, ExecutionResult, ExecutionStatus
from strategies.signal import Signal

if TYPE_CHECKING:
    from sqlalchemy.orm import Session

SessionFactory = Callable[[], "Session"]


class RuntimeMode(str, Enum):
    BACKTEST = "BACKTEST"
    PAPER = "PAPER"
    LIVE = "LIVE"


@dataclass(frozen=True)
class RunSessionMetadata:
    mode: RuntimeMode
    portfolio_id: str | None = None
    timeframe: str | None = None
    data_source: str | None = None
    strategies: list[str] | None = None
    metadata: dict | None = None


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

    def start_run(self, started_at: datetime | None = None) -> None:
        return None

    def end_run(self, ended_at: datetime | None = None) -> None:
        return None

    def start_cycle(self, timestamp: datetime, cycle_index: int | None = None) -> None:
        return None

    def end_cycle(self) -> None:
        return None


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


class DbStateStore(StateStore):
    def __init__(self, session_factory: SessionFactory, metadata: RunSessionMetadata) -> None:
        self._session_factory = session_factory
        self._metadata = metadata
        self._run_id: str | None = None
        self._cycle_ts: datetime | None = None
        self._cycle_index: int | None = None
        self._cycle_id: str | None = None
        self._strategy_cache: dict[str, tuple[str, str | None]] = {}
        self._signal_ids_by_key: dict[tuple[str, datetime, str], str] = {}
        self._risk_ids_by_key: dict[tuple[str, datetime], str] = {}
        self._position_intent_ids_by_key: dict[tuple[str, datetime], str] = {}
        self._strategy_by_key: dict[tuple[str, datetime], tuple[str, str | None, str]] = {}
        self._trade_ids_by_intent: dict[str, str] = {}
        self._order_ids: list[str] = []

    def start_run(self, started_at: datetime | None = None) -> None:
        if self._run_id is not None:
            return
        from database.models import RunMode, RunSession

        start_time = started_at or datetime.now(timezone.utc)
        run = RunSession(
            mode=RunMode(self._metadata.mode.value),
            portfolio_id=self._metadata.portfolio_id,
            timeframe=self._metadata.timeframe,
            data_source=self._metadata.data_source,
            strategies=self._metadata.strategies,
            started_at=start_time,
            metadata_json=self._metadata.metadata,
        )
        with self._session_factory() as session:
            session.add(run)
            session.commit()
            self._run_id = run.id

    def end_run(self, ended_at: datetime | None = None) -> None:
        if self._run_id is None:
            return
        from database.models import RunSession

        with self._session_factory() as session:
            run = session.get(RunSession, self._run_id)
            if run is None:
                return
            run.ended_at = ended_at or datetime.now(timezone.utc)
            session.commit()

    def start_cycle(self, timestamp: datetime, cycle_index: int | None = None) -> None:
        self._cycle_ts = timestamp
        self._cycle_index = cycle_index
        self._cycle_id = None
        self._signal_ids_by_key.clear()
        self._risk_ids_by_key.clear()
        self._position_intent_ids_by_key.clear()
        self._strategy_by_key.clear()
        self._trade_ids_by_intent.clear()
        self._order_ids.clear()
        if self._run_id is None:
            self.start_run(started_at=timestamp)
        from database.models import RunCycle
        from sqlalchemy import select

        with self._session_factory() as session:
            cycle = session.scalar(
                select(RunCycle).where(
                    RunCycle.run_id == self._run_id,
                    RunCycle.cycle_ts == timestamp,
                )
            )
            if cycle is None:
                cycle = RunCycle(
                    run_id=self._run_id,
                    cycle_ts=timestamp,
                    cycle_index=cycle_index,
                )
                session.add(cycle)
                session.flush()
            self._cycle_id = cycle.id
            session.commit()

    def end_cycle(self) -> None:
        self._cycle_ts = None
        self._cycle_index = None
        self._cycle_id = None

    def append(self, log_name: str, payload: Any) -> None:
        from database.models import EventLog

        if self._run_id is None:
            self.start_run(started_at=_extract_timestamp(payload))
        cycle_ts = self._cycle_ts or _extract_timestamp(payload)
        event_type = log_name[:-4] if log_name.endswith(".log") else log_name
        entry = EventLog(
            run_id=self._run_id,
            cycle_ts=cycle_ts,
            event_type=event_type,
            payload=_serialize(payload),
        )
        with self._session_factory() as session:
            session.add(entry)
            self._persist_stage_outputs(session, log_name, payload)
            session.commit()

    def _persist_stage_outputs(self, session: Any, log_name: str, payload: Any) -> None:
        if log_name == "signals.log":
            self._persist_signals(session, payload)
        elif log_name == "risk.log":
            self._persist_risk_decisions(session, payload)
        elif log_name == "positions.log":
            self._persist_position_intents(session, payload)
        elif log_name == "portfolio.log":
            self._persist_portfolio_decisions(session, payload)
        elif log_name == "orders.log":
            self._persist_orders(session, payload)
        elif log_name == "execution.log":
            self._persist_execution_results(session, payload)

    def _persist_signals(self, session: Any, payload: Mapping[str, Any]) -> None:
        from database.models import Signal as DbSignal

        signals = _coerce_list(payload.get("signals"))
        for signal in signals:
            if not isinstance(signal, Signal):
                continue
            strategy_id, config_id = self._ensure_strategy(session, signal.strategy_name)
            entry_low, entry_high = signal.entry_zone
            timestamp = _ensure_aware(signal.timestamp)
            db_signal = DbSignal(
                run_id=self._run_id,
                cycle_id=self._cycle_id,
                portfolio_id=self._metadata.portfolio_id,
                strategy_id=strategy_id,
                strategy_config_id=config_id,
                strategy_name=signal.strategy_name,
                symbol=signal.symbol,
                direction=_map_enum("SignalDirection", signal.direction),
                entry_low=entry_low,
                entry_high=entry_high,
                invalidation_price=signal.invalidation_price,
                confidence=_map_enum("SignalConfidence", signal.confidence),
                timestamp=timestamp,
                tags=list(signal.tags),
            )
            session.add(db_signal)
            session.flush()
            key = (signal.symbol, timestamp, signal.strategy_name)
            self._signal_ids_by_key[key] = db_signal.id
            self._strategy_by_key[(signal.symbol, timestamp)] = (
                strategy_id,
                config_id,
                signal.strategy_name,
            )

    def _persist_risk_decisions(self, session: Any, payload: Mapping[str, Any]) -> None:
        from database.models import RiskDecision as DbRiskDecision

        decisions = _coerce_list(payload.get("risk"))
        for decision in decisions:
            signal, risk = _extract_risk_pair(decision)
            if signal is None or risk is None:
                continue
            timestamp = _ensure_aware(signal.timestamp)
            signal_id = self._signal_ids_by_key.get((signal.symbol, timestamp, signal.strategy_name))
            if signal_id is None:
                continue
            if not _has_attrs(
                risk,
                "approved",
                "reason",
                "quantity",
                "risk_amount",
                "stop_distance",
                "portfolio_risk_pct_after",
                "symbol_risk_pct_after",
            ):
                continue
            db_decision = DbRiskDecision(
                signal_id=signal_id,
                approved=bool(risk.approved),
                reason=str(risk.reason),
                quantity=int(risk.quantity),
                risk_amount=float(risk.risk_amount),
                stop_distance=float(risk.stop_distance),
                portfolio_risk_pct_after=float(risk.portfolio_risk_pct_after),
                symbol_risk_pct_after=float(risk.symbol_risk_pct_after),
            )
            session.add(db_decision)
            session.flush()
            self._risk_ids_by_key[(signal.symbol, timestamp)] = db_decision.id

    def _persist_position_intents(self, session: Any, payload: Mapping[str, Any]) -> None:
        from database.models import PositionIntent as DbPositionIntent
        from database.models import PositionIntentStatus

        positions = _coerce_list(payload.get("positions"))
        for position in positions:
            if not _has_attrs(
                position,
                "symbol",
                "sector",
                "direction",
                "entry_price",
                "stop_price",
                "max_quantity",
                "initial_quantity",
                "timestamp",
            ):
                continue
            timestamp = _ensure_aware(position.timestamp)
            risk_id = self._risk_ids_by_key.get((position.symbol, timestamp))
            if risk_id is None:
                continue
            intent = DbPositionIntent(
                risk_decision_id=risk_id,
                symbol=position.symbol,
                sector=position.sector,
                direction=_map_enum("TradeDirection", position.direction),
                entry_price=float(position.entry_price),
                stop_price=float(position.stop_price),
                max_quantity=int(position.max_quantity),
                initial_quantity=int(position.initial_quantity),
                status=PositionIntentStatus.OPEN,
                timestamp=timestamp,
            )
            session.add(intent)
            session.flush()
            self._position_intent_ids_by_key[(position.symbol, timestamp)] = intent.id

    def _persist_portfolio_decisions(self, session: Any, payload: Mapping[str, Any]) -> None:
        from database.models import PortfolioDecision as DbPortfolioDecision
        from database.models import Position as DbPosition
        from database.models import PositionStatus, PositionTranche, TrancheStatus
        from database.models import Trade as DbTrade
        from database.models import TradeState
        from sqlalchemy import select

        decisions = _coerce_list(payload.get("portfolio"))
        for item in decisions:
            position, decision = _extract_portfolio_pair(item)
            if position is None or decision is None:
                continue
            timestamp = _ensure_aware(position.timestamp)
            position_intent_id = self._position_intent_ids_by_key.get((position.symbol, timestamp))
            if position_intent_id is None:
                continue
            if not _has_attrs(decision, "allowed", "reason", "risk_state"):
                continue
            db_decision = DbPortfolioDecision(
                position_intent_id=position_intent_id,
                allowed=bool(decision.allowed),
                reason=str(decision.reason),
                risk_state=_map_enum("RiskState", decision.risk_state),
                timestamp=timestamp,
            )
            session.add(db_decision)
            if not decision.allowed:
                continue
            existing_trade = session.scalar(
                select(DbTrade).where(DbTrade.position_intent_id == position_intent_id)
            )
            if existing_trade is None:
                trade = DbTrade(
                    position_intent_id=position_intent_id,
                    portfolio_id=self._metadata.portfolio_id,
                    symbol=position.symbol,
                    direction=_map_enum("TradeDirection", position.direction),
                    entry_price=float(position.entry_price),
                    initial_stop_price=float(position.stop_price),
                    current_stop_price=float(position.stop_price),
                    quantity=int(position.initial_quantity),
                    remaining_quantity=int(position.initial_quantity),
                    realized_pnl=0.0,
                    state=TradeState.OPEN,
                    partial_exit_count=0,
                    opened_at=timestamp,
                    closed_at=None,
                )
                session.add(trade)
                session.flush()
                self._trade_ids_by_intent[position_intent_id] = trade.id
            else:
                self._trade_ids_by_intent[position_intent_id] = existing_trade.id
            if not self._metadata.portfolio_id:
                continue
            strategy_info = self._strategy_by_key.get((position.symbol, timestamp))
            if strategy_info is None:
                continue
            strategy_id, config_id, strategy_name = strategy_info
            if not strategy_id or not config_id:
                continue
            existing = session.scalar(
                select(DbPosition).where(
                    DbPosition.portfolio_id == self._metadata.portfolio_id,
                    DbPosition.symbol == position.symbol,
                )
            )
            if existing is None:
                existing = DbPosition(
                    portfolio_id=self._metadata.portfolio_id,
                    symbol=position.symbol,
                    sector=position.sector,
                    direction=_map_enum("TradeDirection", position.direction),
                    entry_price=float(position.entry_price),
                    stop_price=float(position.stop_price),
                    max_quantity=int(position.max_quantity),
                    initial_quantity=int(position.initial_quantity),
                    current_quantity=int(position.initial_quantity),
                    avg_entry_price=float(position.entry_price),
                    status=PositionStatus.OPEN,
                    opened_at=timestamp,
                    closed_at=None,
                    strategy_id=strategy_id,
                    strategy_config_id=config_id,
                )
                session.add(existing)
                session.flush()
            else:
                existing.entry_price = float(position.entry_price)
                existing.stop_price = float(position.stop_price)
                existing.max_quantity = int(position.max_quantity)
                existing.initial_quantity = int(position.initial_quantity)
                existing.current_quantity = int(position.initial_quantity)
                existing.avg_entry_price = float(position.entry_price)
                existing.status = PositionStatus.OPEN
            tranche = session.scalar(
                select(PositionTranche).where(
                    PositionTranche.position_id == existing.id,
                    PositionTranche.tranche_number == 1,
                )
            )
            if tranche is None:
                session.add(
                    PositionTranche(
                        position_id=existing.id,
                        tranche_number=1,
                        quantity=int(position.initial_quantity),
                        entry_price=float(position.entry_price),
                        entry_time=timestamp,
                        stop_price=float(position.stop_price),
                        strategy_name=strategy_name,
                        status=TrancheStatus.OPEN,
                        closed_at=None,
                    )
                )

    def _persist_orders(self, session: Any, payload: Mapping[str, Any]) -> None:
        from database.models import Order as DbOrder
        from database.models import Trade as DbTrade
        from database.models import TradeState
        from sqlalchemy import desc, select

        self._order_ids.clear()
        orders = _coerce_list(payload.get("orders"))
        for order in orders:
            if not _has_attrs(order, "symbol", "side", "order_type", "price", "quantity", "tag", "timestamp"):
                continue
            timestamp = _ensure_aware(order.timestamp)
            position_intent_id = self._position_intent_ids_by_key.get((order.symbol, timestamp))
            trade_id = None
            if position_intent_id is not None:
                trade_id = self._trade_ids_by_intent.get(position_intent_id)
            if trade_id is None and self._metadata.portfolio_id:
                trade = session.scalar(
                    select(DbTrade)
                    .where(
                        DbTrade.portfolio_id == self._metadata.portfolio_id,
                        DbTrade.symbol == order.symbol,
                        DbTrade.state != TradeState.CLOSED,
                    )
                    .order_by(desc(DbTrade.opened_at))
                )
                if trade is not None:
                    trade_id = trade.id
            db_order = DbOrder(
                trade_id=trade_id,
                position_intent_id=position_intent_id,
                portfolio_id=self._metadata.portfolio_id,
                symbol=order.symbol,
                side=_map_enum("OrderSide", order.side),
                order_type=_map_enum("OrderType", order.order_type),
                price=None if order.price is None else float(order.price),
                quantity=int(order.quantity),
                tag=str(order.tag),
                timestamp=timestamp,
            )
            session.add(db_order)
            session.flush()
            self._order_ids.append(db_order.id)

    def _persist_execution_results(self, session: Any, payload: Mapping[str, Any]) -> None:
        from database.models import ExecutionResult as DbExecutionResult
        from database.models import Order as DbOrder
        from database.models import Trade as DbTrade
        from database.models import TradeState

        results = _coerce_list(payload.get("execution"))
        if not results:
            return
        for index, result in enumerate(results):
            if index >= len(self._order_ids):
                break
            if not _has_attrs(
                result,
                "status",
                "filled_quantity",
                "avg_fill_price",
                "message",
                "timestamp",
            ):
                continue
            order_id = self._order_ids[index]
            db_order = session.get(DbOrder, order_id)
            if db_order is None:
                continue
            if getattr(result, "order_id", None):
                db_order.external_order_id = str(result.order_id)
            db_result = DbExecutionResult(
                order_id=order_id,
                status=_map_enum("ExecutionStatus", result.status),
                filled_quantity=int(result.filled_quantity),
                avg_fill_price=None if result.avg_fill_price is None else float(result.avg_fill_price),
                message=str(result.message) if result.message is not None else None,
                timestamp=_ensure_aware(result.timestamp),
            )
            session.add(db_result)
            if (
                db_order.trade_id
                and result.status in {ExecutionStatus.FILLED, ExecutionStatus.PARTIAL}
                and result.filled_quantity > 0
            ):
                trade = session.get(DbTrade, db_order.trade_id)
                if trade is None:
                    continue
                fill_price = (
                    float(result.avg_fill_price)
                    if result.avg_fill_price is not None
                    else trade.entry_price
                )
                _apply_trade_fill(trade, db_order.side, fill_price, int(result.filled_quantity))
                if trade.remaining_quantity <= 0:
                    trade.state = TradeState.CLOSED
                    trade.closed_at = _ensure_aware(result.timestamp)
                elif trade.remaining_quantity < trade.quantity:
                    trade.state = TradeState.PARTIAL

    def _ensure_strategy(self, session: Any, strategy_name: str) -> tuple[str, str | None]:
        if strategy_name in self._strategy_cache:
            return self._strategy_cache[strategy_name]
        from database.models import RunStrategy, Strategy, StrategyConfiguration, StrategyScope
        from sqlalchemy import select

        strategy = session.scalar(select(Strategy).where(Strategy.name == strategy_name))
        if strategy is None:
            strategy = Strategy(name=strategy_name, description=None, is_active=True)
            session.add(strategy)
            session.flush()
        config_id = None
        if self._run_id is not None:
            config = session.scalar(
                select(StrategyConfiguration).where(
                    StrategyConfiguration.strategy_id == strategy.id,
                    StrategyConfiguration.run_id == self._run_id,
                    StrategyConfiguration.scope == StrategyScope.RUN,
                )
            )
            if config is None:
                config = StrategyConfiguration(
                    strategy_id=strategy.id,
                    scope=StrategyScope.RUN,
                    portfolio_id=self._metadata.portfolio_id,
                    run_id=self._run_id,
                    version=1,
                    name=f"{strategy_name}-run",
                    config_json={},
                    is_active=True,
                )
                session.add(config)
                session.flush()
            config_id = config.id
            existing_link = session.scalar(
                select(RunStrategy).where(
                    RunStrategy.run_id == self._run_id,
                    RunStrategy.strategy_id == strategy.id,
                )
            )
            if existing_link is None:
                session.add(
                    RunStrategy(
                        run_id=self._run_id,
                        strategy_id=strategy.id,
                        config_id=config_id,
                        priority=None,
                        enabled=True,
                    )
                )
        self._strategy_cache[strategy_name] = (strategy.id, config_id)
        return self._strategy_cache[strategy_name]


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

    def run(
        self,
        symbols: Sequence[str],
        timestamps: Sequence[datetime],
        manage_run_session: bool = True,
    ) -> None:
        if not symbols:
            raise ValueError("symbols must be provided.")
        if not timestamps:
            raise ValueError("timestamps must be provided.")
        if manage_run_session:
            self._config.state_store.start_run(started_at=timestamps[0])
        try:
            for index, timestamp in enumerate(timestamps):
                if self._config.kill_switch.triggered:
                    self._handle_kill_switch()
                    break
                self._config.state_store.start_cycle(timestamp, index)
                self._run_cycle(symbols, timestamp)
                self._config.state_store.end_cycle()
                if self._config.kill_switch.triggered:
                    self._handle_kill_switch()
                    break
        finally:
            if manage_run_session:
                self._config.state_store.end_run()

    def start_run(self, started_at: datetime | None = None) -> None:
        self._config.state_store.start_run(started_at=started_at)

    def end_run(self, ended_at: datetime | None = None) -> None:
        self._config.state_store.end_run(ended_at=ended_at)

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


def _has_attrs(value: Any, *attrs: str) -> bool:
    return all(hasattr(value, attr) for attr in attrs)


def _coerce_list(value: Any) -> list[Any]:
    if value is None:
        return []
    if isinstance(value, list):
        return value
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray, dict)):
        return list(value)
    return [value]


def _ensure_aware(value: datetime) -> datetime:
    if value.tzinfo is None or value.tzinfo.utcoffset(value) is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _map_enum(enum_name: str, value: Any) -> Any:
    from database import models as db_models

    enum_cls = getattr(db_models, enum_name, None)
    if enum_cls is None:
        raise ValueError(f"Unknown enum {enum_name}.")
    if isinstance(value, enum_cls):
        return value
    raw = value.value if isinstance(value, Enum) else value
    return enum_cls(str(raw))


def _apply_trade_fill(trade: Any, order_side: Any, fill_price: float, filled_qty: int) -> None:
    from database.models import OrderSide, TradeDirection

    if filled_qty <= 0:
        return
    direction = trade.direction
    side = order_side
    if not isinstance(direction, TradeDirection):
        direction = TradeDirection(str(direction))
    if not isinstance(side, OrderSide):
        side = OrderSide(str(side))
    is_entry = (direction == TradeDirection.LONG and side == OrderSide.BUY) or (
        direction == TradeDirection.SHORT and side == OrderSide.SELL
    )
    if is_entry:
        total_qty = int(trade.quantity) + filled_qty
        if total_qty > 0:
            weighted = (trade.entry_price * trade.quantity) + (fill_price * filled_qty)
            trade.entry_price = weighted / total_qty
        trade.quantity = total_qty
        trade.remaining_quantity = int(trade.remaining_quantity) + filled_qty
        return
    trade.remaining_quantity = max(0, int(trade.remaining_quantity) - filled_qty)
    if direction == TradeDirection.LONG:
        pnl_delta = (fill_price - trade.entry_price) * filled_qty
    else:
        pnl_delta = (trade.entry_price - fill_price) * filled_qty
    trade.realized_pnl = float(trade.realized_pnl) + pnl_delta
    trade.partial_exit_count = int(trade.partial_exit_count) + 1


def _extract_risk_pair(value: Any) -> tuple[Signal | None, Any | None]:
    signal = getattr(value, "signal", None)
    decision = getattr(value, "decision", None)
    if decision is None and _has_attrs(
        value,
        "approved",
        "reason",
        "quantity",
        "risk_amount",
        "stop_distance",
        "portfolio_risk_pct_after",
        "symbol_risk_pct_after",
    ):
        decision = value
    if not isinstance(signal, Signal):
        return None, None
    return signal, decision


def _extract_portfolio_pair(value: Any) -> tuple[Any | None, Any | None]:
    position = getattr(value, "position", None)
    decision = getattr(value, "decision", None)
    if decision is None and _has_attrs(value, "allowed", "reason", "risk_state"):
        decision = value
    if position is None:
        return None, None
    return position, decision


def _extract_timestamp(payload: Any) -> datetime | None:
    if isinstance(payload, Mapping):
        timestamp = payload.get("timestamp")
        if isinstance(timestamp, datetime):
            return _ensure_aware(timestamp)
        if isinstance(timestamp, str):
            try:
                parsed = datetime.fromisoformat(timestamp)
            except ValueError:
                return None
            if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
                return parsed.replace(tzinfo=timezone.utc)
            return parsed
    return None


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
    "RunSessionMetadata",
    "IndicatorValues",
    "KillSwitch",
    "StateStore",
    "InMemoryStateStore",
    "FileStateStore",
    "DbStateStore",
    "SystemEngines",
    "SystemRunnerConfig",
    "SystemRunner",
]
