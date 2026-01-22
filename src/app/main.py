"""Example entrypoint wiring the system runner with real engines."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Iterable, Mapping, Sequence
import os

try:
    from app.system_runner import (
        DbStateStore,
        FileStateStore,
        KillSwitch,
        RuntimeMode,
        RunSessionMetadata,
        SystemEngines,
        SystemRunner,
        SystemRunnerConfig,
    )
except ImportError:  # pragma: no cover - fallback for script execution
    from system_runner import (
        DbStateStore,
        FileStateStore,
        KillSwitch,
        RuntimeMode,
        RunSessionMetadata,
        SystemEngines,
        SystemRunner,
        SystemRunnerConfig,
    )
from core.portfolio.exposure_manager import check_sector_exposure, check_symbol_exposure
from core.portfolio.models import PortfolioDecision, PortfolioState, PositionSnapshot
from core.portfolio.portfolio_manager import evaluate_portfolio_state
from core.position.config import load_position_config
from core.position.position_sizer import build_position_plan
from core.position.models import PositionState, TrancheState
from core.risk.config import load_risk_config
from core.risk.models import PortfolioState as RiskPortfolioState
from core.risk.models import RiskDecision, TradeDirection, TradeRequest
from core.risk.risk_manager import evaluate_trade
from data.indicators.indicator_engine import IndicatorEngine
from data.market.data_validator import validate_candles
from data.market.models import Candle, Timeframe
from data.market.ohlc_store import OHLCStore
from database.core import get_engine, get_session_factory
from execution.execution_engine import ExecutionEngine
from execution.models import ExecutionOrder, ExecutionOrderType, ExecutionSide
import strategies.implementations.position_management_strategy  # noqa: F401
from strategies.position_management_context import (
    ManagedPosition,
    PositionManagementConfig,
    PositionManagementContext,
    StopMethod,
    set_position_management_context,
)
from strategies.signal import Signal
from strategies.strategy_engine import run_strategies


_STRATEGY_INDICATORS = {
    "breakout": {"adx"},
    "position_management": {"atr", "psar"},
    "pullback": {"adx", "rsi", "ema_20", "ema_50"},
    "trend_continuation": {"adx", "rsi", "ema_50"},
}


@dataclass(frozen=True)
class RiskEnvelope:
    signal: Signal
    entry_price: float
    stop_price: float
    decision: RiskDecision

    @property
    def approved(self) -> bool:
        return self.decision.approved


@dataclass(frozen=True)
class PositionEnvelope:
    symbol: str
    sector: str
    direction: TradeDirection
    entry_price: float
    stop_price: float
    max_quantity: int
    initial_quantity: int
    timestamp: datetime


@dataclass(frozen=True)
class PortfolioEnvelope:
    position: PositionEnvelope
    decision: PortfolioDecision
    risk_state: str

    @property
    def allowed(self) -> bool:
        return self.decision.allowed


class MarketDataEngine:
    def __init__(self, store: OHLCStore, timeframe: Timeframe, start_date: datetime) -> None:
        self._store = store
        self._timeframe = timeframe
        self._start_date = start_date

    def get_data(self, symbols: Sequence[str], timestamp: datetime) -> list[Candle]:
        candles: list[Candle] = []
        for symbol in symbols:
            candles.extend(
                self._store.get_ohlc(symbol, self._timeframe, self._start_date, timestamp)
            )
        return candles


class IndicatorEngineAdapter:
    def __init__(self, engine: IndicatorEngine, enabled_strategies: Sequence[str]) -> None:
        self._engine = engine
        indicators: set[str] = set()
        for name in enabled_strategies:
            indicators.update(_STRATEGY_INDICATORS.get(name, set()))
        self._indicators = indicators or {"adx"}

    def compute(self, candles: Sequence[Candle]) -> Mapping[str, Sequence[float | None]]:
        results: dict[str, list[float | None]] = {}
        if "atr" in self._indicators:
            results.update(self._engine.get_indicator(candles, "atr"))
        if "adx" in self._indicators:
            results.update(self._engine.get_indicator(candles, "adx"))
        if "psar" in self._indicators:
            results.update(self._engine.get_indicator(candles, "psar"))
        if "rsi" in self._indicators:
            results.update(self._engine.get_indicator(candles, "rsi"))
        if "ema_20" in self._indicators:
            ema_20 = self._engine.get_indicator(candles, "ema", {"period": 20})["ema"]
            results["ema_20"] = ema_20
        if "ema_50" in self._indicators:
            ema_50 = self._engine.get_indicator(candles, "ema", {"period": 50})["ema"]
            results["ema_50"] = ema_50
        return results


class StrategyEngineAdapter:
    def __init__(self, enabled_strategies: Sequence[str]) -> None:
        self._enabled = list(enabled_strategies)

    def generate_signals(
        self,
        candles: Sequence[Candle],
        indicators: Mapping[str, Sequence[float | None]],
    ) -> list[Signal]:
        return run_strategies(candles, indicators, self._enabled)


class RiskEngineAdapter:
    def __init__(self, capital: float, open_positions: Iterable = ()) -> None:
        self._config = load_risk_config()
        self._capital = capital
        self._open_positions = tuple(open_positions)

    def evaluate(self, signals: Sequence[Signal]) -> list[RiskEnvelope]:
        portfolio_state = RiskPortfolioState(
            capital=self._capital,
            open_positions=self._open_positions,
        )
        decisions: list[RiskEnvelope] = []
        for signal in signals:
            entry_price = _entry_price(signal)
            stop_price = signal.invalidation_price
            trade_request = TradeRequest(
                symbol=signal.symbol,
                direction=_direction(signal),
                entry_price=entry_price,
                stop_price=stop_price,
            )
            decision = evaluate_trade(trade_request, portfolio_state, self._config)
            decisions.append(RiskEnvelope(signal, entry_price, stop_price, decision))
        return decisions


class PositionEngineAdapter:
    def __init__(self, sector_map: Mapping[str, str]) -> None:
        self._config = load_position_config()
        self._sector_map = dict(sector_map)

    def calculate(self, risk_decisions: Sequence[RiskEnvelope]) -> list[PositionEnvelope]:
        outputs: list[PositionEnvelope] = []
        for envelope in risk_decisions:
            if not envelope.approved:
                continue
            plan = build_position_plan(
                symbol=envelope.signal.symbol,
                max_quantity=envelope.decision.quantity,
                tranche_sequence=self._config.tranche_sequence,
            )
            outputs.append(
                PositionEnvelope(
                    symbol=envelope.signal.symbol,
                    sector=self._sector_map.get(envelope.signal.symbol, "UNKNOWN"),
                    direction=_direction(envelope.signal),
                    entry_price=envelope.entry_price,
                    stop_price=envelope.stop_price,
                    max_quantity=envelope.decision.quantity,
                    initial_quantity=plan.tranche_quantity(1),
                    timestamp=envelope.signal.timestamp,
                )
            )
        return outputs


class PortfolioEngineAdapter:
    def __init__(
        self,
        capital: float,
        equity: float,
        equity_peak: float,
        positions: Sequence[PositionSnapshot] = (),
    ) -> None:
        self._capital = capital
        self._equity = equity
        self._equity_peak = equity_peak
        self._positions = tuple(positions)

    def validate(self, positions: Sequence[PositionEnvelope]) -> list[PortfolioEnvelope]:
        outputs: list[PortfolioEnvelope] = []
        for position in positions:
            portfolio_state = PortfolioState(
                capital=self._capital,
                equity=self._equity,
                equity_peak=self._equity_peak,
                positions=self._positions,
            )
            new_value = position.max_quantity * position.entry_price
            decision = evaluate_portfolio_state(portfolio_state, new_value)
            symbol_ok = check_symbol_exposure(portfolio_state, position.symbol, new_value)
            sector_ok = check_sector_exposure(portfolio_state, position.sector, new_value)
            if not (symbol_ok and sector_ok):
                decision = PortfolioDecision(
                    allowed=False,
                    reason="Exposure limits exceeded.",
                    risk_state=decision.risk_state,
                )
            outputs.append(
                PortfolioEnvelope(position=position, decision=decision, risk_state=decision.risk_state.value)
            )
        return outputs


class TradeEngineAdapter:
    def update(self, portfolio_decisions: Sequence[PortfolioEnvelope]) -> list[ExecutionOrder]:
        orders: list[ExecutionOrder] = []
        for decision in portfolio_decisions:
            if not decision.allowed:
                continue
            side = ExecutionSide.BUY if decision.position.direction == TradeDirection.LONG else ExecutionSide.SELL
            tag = f"{decision.position.symbol}-{decision.position.timestamp.isoformat()}"
            orders.append(
                ExecutionOrder(
                    symbol=decision.position.symbol,
                    side=side,
                    order_type=ExecutionOrderType.MARKET,
                    price=decision.position.entry_price,
                    quantity=decision.position.initial_quantity,
                    tag=tag,
                    timestamp=decision.position.timestamp,
                )
            )
        return orders


def _entry_price(signal: Signal) -> float:
    low, high = signal.entry_zone
    return high if _direction(signal) == TradeDirection.LONG else low


def _direction(signal: Signal) -> TradeDirection:
    return TradeDirection(signal.direction.value)


def _build_sample_candles(symbol: str, start: datetime, count: int) -> list[Candle]:
    candles: list[Candle] = []
    price = 100.0
    for offset in range(count):
        timestamp = start + timedelta(days=offset)
        open_price = price
        close_price = price + 0.5
        high = close_price + 1.0
        low = open_price - 1.0
        volume = 1000.0 + offset * 10.0
        candles.append(
            Candle(
                symbol=symbol,
                timestamp=timestamp,
                open=open_price,
                high=high,
                low=low,
                close=close_price,
                volume=volume,
                timeframe=Timeframe.DAILY,
            )
        )
        price = close_price
    return candles


class InMemoryPositionBook:
    def __init__(self, positions: Sequence[ManagedPosition]) -> None:
        self._positions = tuple(positions)

    def positions(self) -> Sequence[ManagedPosition]:
        return self._positions


def _seed_managed_position(
    symbol: str,
    entry_price: float,
    stop_price: float,
    direction: TradeDirection,
    max_quantity: int,
) -> ManagedPosition:
    config = load_position_config()
    plan = build_position_plan(symbol, max_quantity, config.tranche_sequence)
    first_quantity = plan.tranche_quantity(1)
    tranche = TrancheState(tranche_number=1, quantity=first_quantity, entry_price=entry_price)
    state = PositionState(
        symbol=symbol,
        total_quantity=first_quantity,
        avg_entry_price=entry_price,
        open_tranches=(tranche,),
    )
    return ManagedPosition(
        symbol=symbol,
        plan=plan,
        state=state,
        direction=direction,
        stop_price=stop_price,
        last_tranche_timestamp=None,
    )


def main(strategy_name: str = "breakout") -> None:
    symbol = "RELIANCE"
    start = datetime(2024, 1, 1, tzinfo=timezone.utc)
    candles = _build_sample_candles(symbol, start, 60)
    validate_candles(candles)

    store = OHLCStore()
    store.add_candles(candles)

    if strategy_name not in _STRATEGY_INDICATORS:
        raise ValueError(f"Unknown strategy '{strategy_name}'.")
    enabled_strategies = [strategy_name]
    if "position_management" not in enabled_strategies:
        enabled_strategies.append("position_management")

    seed_entry_price = candles[10].close
    seed_stop_price = max(1.0, seed_entry_price - 10.0)
    position_book = InMemoryPositionBook(
        [
            _seed_managed_position(
                symbol=symbol,
                entry_price=seed_entry_price,
                stop_price=seed_stop_price,
                direction=TradeDirection.LONG,
                max_quantity=100,
            )
        ]
    )
    set_position_management_context(
        PositionManagementContext(
            positions_provider=position_book.positions,
            config=PositionManagementConfig(stop_method=StopMethod.ATR),
        )
    )
    market_data = MarketDataEngine(store, Timeframe.DAILY, candles[0].timestamp)
    indicator_engine = IndicatorEngineAdapter(IndicatorEngine(), enabled_strategies)
    strategy_engine = StrategyEngineAdapter(enabled_strategies)
    risk_engine = RiskEngineAdapter(capital=100000.0)
    position_engine = PositionEngineAdapter({symbol: "TECH"})
    portfolio_engine = PortfolioEngineAdapter(capital=100000.0, equity=100000.0, equity_peak=100000.0)
    trade_engine = TradeEngineAdapter()
    execution_engine = ExecutionEngine()

    log_dir = Path(__file__).resolve().parents[2] / "logs"
    use_db = os.getenv("INVESTMENT_BOT_USE_DB", "0").lower() in {"1", "true", "yes"}
    if use_db:
        session_factory = get_session_factory(get_engine())
        state_store = DbStateStore(
            session_factory,
            RunSessionMetadata(
                mode=RuntimeMode.BACKTEST,
                timeframe=Timeframe.DAILY.value,
                data_source="synthetic",
                strategies=enabled_strategies,
                metadata={"symbol": symbol},
            ),
        )
    else:
        state_store = FileStateStore(log_dir)

    runner = SystemRunner(
        SystemRunnerConfig(
            mode=RuntimeMode.BACKTEST,
            engines=SystemEngines(
                market_data=market_data,
                indicator_engine=indicator_engine,
                strategy_engine=strategy_engine,
                risk_engine=risk_engine,
                position_engine=position_engine,
                portfolio_engine=portfolio_engine,
                trade_engine=trade_engine,
                execution_engine=execution_engine,
            ),
            state_store=state_store,
            kill_switch=KillSwitch(),
        )
    )

    runner.run([symbol], [candle.timestamp for candle in candles])


if __name__ == "__main__":
    main()
