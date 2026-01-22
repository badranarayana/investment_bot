"""Service layer for dashboard queries."""

from __future__ import annotations

from typing import Callable, Iterable

from datetime import datetime, timedelta, timezone
import math
import os

from app.main import (
    IndicatorEngineAdapter,
    MarketDataEngine,
    PortfolioEngineAdapter,
    PositionEngineAdapter,
    RiskEngineAdapter,
    StrategyEngineAdapter,
    TradeEngineAdapter,
)
from app.pipeline_wrapper import PipelineWrapper, PipelineWrapperConfig
from app.system_runner import (
    InMemoryStateStore,
    KillSwitch,
    RuntimeMode,
    RunSessionMetadata,
    StateStore,
    SystemEngines,
    SystemRunner,
    SystemRunnerConfig,
)
from backtesting.broker_simulator import simulate_fill
from backtesting.engine import BacktestConfig, run_backtest
from backtesting.event_loop import EventHandlers
from backtesting.models import Order, OrderSide, OrderType, TradeRecord
from data.market.models import Candle, Timeframe
from data.market.ohlc_store import OHLCStore
from data.market.zerodha_history import (
    ZerodhaHistoricalConfig,
    ZerodhaHistoricalDataProvider,
)
from data.indicators.indicator_engine import IndicatorEngine
from execution.models import ExecutionOrder, ExecutionResult, ExecutionStatus
from execution.adapters.zerodha_adapter import ZerodhaCredentials
from strategies.position_management_context import (
    PositionManagementConfig,
    PositionManagementContext,
    StopMethod,
    set_position_management_context,
)

from core.risk.config import load_risk_config

from .mock_data import MockDataStore
from .repositories import LogRepository

StateStoreFactory = Callable[[RunSessionMetadata], StateStore]


class SignalService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def list_signals(self, limit: int = 100, portfolio_id: str | None = None) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.signals(portfolio_id, limit)
        entries = self._repo.read_entries("signals.log", limit=limit)
        signals: list[dict] = []
        for entry in entries:
            signals.extend(_as_list(entry.get("signals")))
        return _tail(_filter_by_portfolio(signals, portfolio_id), limit)


class PositionService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def latest_positions(self, portfolio_id: str | None = None) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.positions(portfolio_id)
        entry = self._repo.read_latest("positions.log")
        if entry is None:
            return []
        positions = _as_list(entry.get("positions"))
        for position in positions:
            position.setdefault("status", "OPEN")
        return _filter_by_portfolio(positions, portfolio_id)


class OrderService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def list_orders(self, limit: int = 100, portfolio_id: str | None = None) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.orders(portfolio_id, limit)
        entries = self._repo.read_entries("orders.log", limit=limit)
        orders: list[dict] = []
        for entry in entries:
            orders.extend(_as_list(entry.get("orders")))
        return _tail(_filter_by_portfolio(orders, portfolio_id), limit)


class TrancheService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def list_tranches(
        self,
        symbol: str | None = None,
        limit: int = 100,
        portfolio_id: str | None = None,
    ) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.tranches(portfolio_id, symbol, limit)
        entries = self._repo.read_entries("signals.log", limit=limit)
        results: list[dict] = []
        for entry in entries:
            for signal in _as_list(entry.get("signals")):
                if symbol and signal.get("symbol") != symbol:
                    continue
                if portfolio_id and signal.get("portfolio_id") != portfolio_id:
                    continue
                tranche_number = _extract_tranche_number(signal.get("tags"))
                if tranche_number is None:
                    continue
                results.append(
                    {
                        "symbol": signal.get("symbol"),
                        "tranche_number": tranche_number,
                        "entry_zone": signal.get("entry_zone"),
                        "stop_price": signal.get("invalidation_price"),
                        "timestamp": signal.get("timestamp"),
                        "strategy_name": signal.get("strategy_name"),
                    }
                )
        return _tail(results, limit)


class RiskService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._config = load_risk_config()
        self._mock_data = mock_data

    def snapshot(self, limit: int = 50, portfolio_id: str | None = None) -> dict:
        if self._mock_data is not None:
            decisions = self._mock_data.risk_decisions(portfolio_id, limit)
        else:
            entries = self._repo.read_entries("risk.log", limit=limit)
            decisions = []
            for entry in entries:
                decisions.extend(_as_list(entry.get("risk")))
        return {
            "risk_per_trade": self._config.risk_per_trade,
            "max_open_risk": self._config.max_open_risk,
            "max_risk_per_symbol": self._config.max_risk_per_symbol,
            "latest_decisions": _tail(_filter_by_portfolio(decisions, portfolio_id), limit),
        }


class PortfolioService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def snapshot(self, portfolio_id: str | None = None) -> dict:
        if self._mock_data is not None:
            return self._mock_data.portfolio_snapshot(portfolio_id)
        entry = self._repo.read_latest("portfolio.log")
        decisions = _as_list(entry.get("portfolio") if entry else None)
        decisions = _filter_by_portfolio(decisions, portfolio_id)
        risk_state = None
        if decisions:
            risk_state = decisions[0].get("risk_state")
        return {
            "risk_state": risk_state,
            "decisions": decisions,
        }


class PortfolioCatalogService:
    def __init__(self, mock_data: MockDataStore | None = None) -> None:
        self._mock_data = mock_data
        self._fallback_details: list[dict] = []

    def list_portfolios(self) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.portfolios()
        if not self._fallback_details:
            self._fallback_details = _default_portfolio_details()
        return [{"id": detail["id"], "name": detail["name"]} for detail in self._fallback_details]

    def list_portfolio_details(self) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.portfolio_details()
        if not self._fallback_details:
            self._fallback_details = _default_portfolio_details()
        return list(self._fallback_details)

    def create_portfolio(self, payload: dict) -> dict:
        if self._mock_data is not None:
            return self._mock_data.add_portfolio(
                payload.get("name", ""),
                payload.get("amount", 0.0),
                payload.get("broker", {}),
            )
        if not self._fallback_details:
            self._fallback_details = _default_portfolio_details()
        portfolio_id = _slugify(payload.get("name", "") or "portfolio")
        existing_ids = {detail["id"] for detail in self._fallback_details}
        candidate = portfolio_id
        counter = 2
        while candidate in existing_ids:
            candidate = f"{portfolio_id}-{counter}"
            counter += 1
        created = {
            "id": candidate,
            "name": payload.get("name", candidate),
            "amount": float(payload.get("amount") or 0.0),
            "broker": {
                "api_key": payload.get("broker", {}).get("api_key", ""),
                "secret": payload.get("broker", {}).get("secret", ""),
                "token": payload.get("broker", {}).get("token", ""),
            },
            "created_at": "mock",
        }
        self._fallback_details.append(created)
        return created


class BacktestService:
    def __init__(self, mock_data: MockDataStore | None = None) -> None:
        self._mock_data = mock_data

    def run(
        self,
        request: dict,
        state_store_factory: StateStoreFactory | None = None,
    ) -> dict:
        return _run_backtest_request(request, self._mock_data, state_store_factory)


_LOSSY_STRATEGIES = {"mean_revert", "short", "contrarian"}
_LOSSY_SYMBOLS = {"NFLX", "AMC", "GME"}
_TIMEFRAME_STEPS = {
    Timeframe.INTRADAY: timedelta(hours=1),
    Timeframe.DAILY: timedelta(days=1),
    Timeframe.WEEKLY: timedelta(days=7),
    Timeframe.MONTHLY: timedelta(days=30),
}


class _PipelineExecutionEngine:
    def __init__(self) -> None:
        self._counter = 0

    def submit_order(self, order: ExecutionOrder) -> ExecutionResult:
        self._counter += 1
        return ExecutionResult(
            order_id=f"bt-{self._counter}",
            status=ExecutionStatus.FILLED,
            filled_quantity=order.quantity,
            avg_fill_price=order.price,
            message="BACKTEST fill executed.",
            timestamp=order.timestamp,
        )

    def cancel_order(self, order_id: str) -> ExecutionResult:
        return ExecutionResult(
            order_id=order_id,
            status=ExecutionStatus.CANCELLED,
            filled_quantity=0,
            avg_fill_price=None,
            message="BACKTEST order cancelled.",
            timestamp=datetime(1970, 1, 1, tzinfo=timezone.utc),
        )


def _parse_datetime(value: object, default: datetime) -> datetime:
    if isinstance(value, str) and value:
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            return default
        if parsed.tzinfo is None or parsed.tzinfo.utcoffset(parsed) is None:
            return parsed.replace(tzinfo=timezone.utc)
        return parsed
    return default


def _parse_timeframe(value: object) -> Timeframe:
    if isinstance(value, Timeframe):
        return value
    if isinstance(value, str) and value.strip():
        normalized = value.strip().upper()
        for option in Timeframe:
            if option.value == normalized:
                return option
    return Timeframe.DAILY


def _normalize_data_source(value: object) -> str:
    source = str(value or "").strip().lower()
    return source or "synthetic"


def _build_candles(
    symbol: str,
    timeframe: Timeframe,
    start_date: datetime,
    end_date: datetime,
    drift_sign: float,
) -> list[Candle]:
    step = _TIMEFRAME_STEPS.get(timeframe, timedelta(days=1))
    timestamp = start_date
    seed = sum(ord(ch) for ch in symbol)
    price = 100.0 + (seed % 25)
    candles: list[Candle] = []
    index = 0
    while timestamp <= end_date:
        wobble = math.sin(index / 4.0) * 0.004
        drift = (0.002 + (index % 5) * 0.0004) * drift_sign
        change = drift + wobble
        open_price = price
        close_price = max(1.0, open_price * (1 + change))
        high = max(open_price, close_price) * 1.01
        low = min(open_price, close_price) * 0.99
        candles.append(
            Candle(
                symbol=symbol,
                timestamp=timestamp,
                open=open_price,
                high=high,
                low=low,
                close=close_price,
                volume=1000.0 + index * 25.0,
                timeframe=timeframe,
            )
        )
        price = close_price
        timestamp = timestamp + step
        index += 1
    return candles


def _resolve_zerodha_credentials(
    request: dict,
    mock_data: MockDataStore | None,
) -> ZerodhaCredentials:
    api_key = str(request.get("zerodha_api_key") or "").strip()
    api_secret = str(request.get("zerodha_api_secret") or "").strip()
    access_token = str(request.get("zerodha_access_token") or "").strip()

    portfolio_id = request.get("portfolio_id")
    if mock_data is not None and portfolio_id:
        for detail in mock_data.portfolio_details():
            if detail.get("id") != portfolio_id:
                continue
            broker = detail.get("broker") or {}
            if not api_key:
                api_key = str(broker.get("api_key") or "").strip()
            if not api_secret:
                api_secret = str(broker.get("secret") or "").strip()
            if not access_token:
                access_token = str(broker.get("token") or "").strip()
            break

    if not api_key:
        api_key = str(os.getenv("ZERODHA_API_KEY") or "").strip()
    if not api_secret:
        api_secret = str(os.getenv("ZERODHA_API_SECRET") or "").strip()
    if not access_token:
        access_token = str(os.getenv("ZERODHA_ACCESS_TOKEN") or "").strip()

    if not api_key or not access_token:
        raise ValueError("Zerodha credentials missing for backtest history.")

    return ZerodhaCredentials(
        api_key=api_key,
        api_secret=api_secret,
        access_token=access_token,
    )


def _fetch_zerodha_candles(
    request: dict,
    symbol: str,
    timeframe: Timeframe,
    start_date: datetime,
    end_date: datetime,
    mock_data: MockDataStore | None,
) -> list[Candle]:
    credentials = _resolve_zerodha_credentials(request, mock_data)
    exchange = str(
        request.get("zerodha_exchange")
        or os.getenv("ZERODHA_EXCHANGE")
        or "NSE"
    ).strip()
    config = ZerodhaHistoricalConfig(exchange=exchange or "NSE")
    provider = ZerodhaHistoricalDataProvider(credentials, config)
    return provider.fetch_candles(symbol, timeframe, start_date, end_date)


def _build_backtest_handlers(symbol: str) -> EventHandlers:
    handlers = EventHandlers()

    def strategy_handler(context):
        state = context.state
        if context.index == 0 and state.get("position") is None:
            state["next_orders"] = [
                Order(
                    symbol=symbol,
                    side=OrderSide.BUY,
                    order_type=OrderType.MARKET,
                    price=None,
                    quantity=1,
                    timestamp=context.candle.timestamp,
                )
            ]
        elif context.index == context.total - 2 and state.get("position") is not None:
            state["next_orders"] = [
                Order(
                    symbol=symbol,
                    side=OrderSide.SELL,
                    order_type=OrderType.MARKET,
                    price=None,
                    quantity=1,
                    timestamp=context.candle.timestamp,
                )
            ]

    def execution_handler(context):
        state = context.state
        pending_orders = list(state.pop("pending_orders", []))
        for order in pending_orders:
            fill = simulate_fill(order, context.candle)
            if fill is None:
                continue
            if order.side == OrderSide.BUY:
                state["position"] = {
                    "entry_price": fill.price,
                    "quantity": order.quantity,
                    "entry_time": fill.timestamp,
                }
            elif order.side == OrderSide.SELL:
                position = state.get("position")
                if position is None:
                    continue
                entry_price = float(position["entry_price"])
                quantity = int(position["quantity"])
                pnl = (fill.price - entry_price) * quantity
                equity = float(state.get("equity", 0.0))
                state["equity"] = equity + pnl
                r_multiple = pnl / (entry_price * quantity) if entry_price > 0 else 0.0
                trades = state.setdefault("trades", [])
                trades.append(
                    TradeRecord(
                        symbol=symbol,
                        entry_time=position["entry_time"],
                        exit_time=fill.timestamp,
                        entry_price=entry_price,
                        exit_price=fill.price,
                        quantity=quantity,
                        pnl=pnl,
                        r_multiple=r_multiple,
                    )
                )
                state["position"] = None
        state["pending_orders"] = list(state.pop("next_orders", []))

    handlers.strategy = strategy_handler
    handlers.execution = execution_handler
    return handlers


def _run_pipeline_backtest(
    symbol: str,
    timeframe: Timeframe,
    candles: list[Candle],
    capital: float,
    strategy: str,
    state_store: StateStore | None = None,
) -> None:
    if not candles:
        return
    store = OHLCStore()
    store.add_candles(candles)

    enabled_strategies = [strategy]
    if "position_management" not in enabled_strategies:
        enabled_strategies.append("position_management")
    set_position_management_context(
        PositionManagementContext(
            positions_provider=lambda: (),
            config=PositionManagementConfig(stop_method=StopMethod.ATR),
        )
    )

    market_data = MarketDataEngine(store, timeframe, candles[0].timestamp)
    indicator_engine = IndicatorEngineAdapter(IndicatorEngine(), enabled_strategies)
    strategy_engine = StrategyEngineAdapter(enabled_strategies)
    risk_engine = RiskEngineAdapter(capital=capital)
    position_engine = PositionEngineAdapter({symbol: "UNKNOWN"})
    portfolio_engine = PortfolioEngineAdapter(
        capital=capital, equity=capital, equity_peak=capital
    )
    trade_engine = TradeEngineAdapter()
    execution_engine = _PipelineExecutionEngine()

    state_store = state_store or InMemoryStateStore()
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

    wrapper = PipelineWrapper(
        runner,
        PipelineWrapperConfig(mode=RuntimeMode.BACKTEST),
    )
    wrapper.run([symbol], timestamps=[candle.timestamp for candle in candles])


def _run_backtest_request(
    request: dict,
    mock_data: MockDataStore | None,
    state_store_factory: StateStoreFactory | None,
) -> dict:
    strategy = str(request.get("strategy") or "trend")
    symbol = str(request.get("symbol") or "TEST")
    now = datetime.now(timezone.utc)
    start_date = _parse_datetime(request.get("start_date"), now - timedelta(days=120))
    end_date = _parse_datetime(request.get("end_date"), now)
    if end_date < start_date:
        raise ValueError("end_date must be on or after start_date.")
    capital = float(request.get("capital") or 100000.0)
    if capital <= 0:
        raise ValueError("capital must be positive.")

    timeframe = _parse_timeframe(request.get("timeframe"))
    data_source = _normalize_data_source(request.get("data_source"))

    if data_source == "zerodha":
        if not symbol or symbol == "TEST":
            raise ValueError("symbol is required for Zerodha backtest history.")
        candles = _fetch_zerodha_candles(
            request,
            symbol,
            timeframe,
            start_date,
            end_date,
            mock_data,
        )
    else:
        force_loss = (
            strategy in _LOSSY_STRATEGIES
            or symbol.upper() in _LOSSY_SYMBOLS
            or request.get("portfolio_id") == "test2"
        )
        drift_sign = -1.0 if force_loss else 1.0
        candles = _build_candles(symbol, timeframe, start_date, end_date, drift_sign)
    state_store = None
    if state_store_factory is not None:
        state_store = state_store_factory(
            RunSessionMetadata(
                mode=RuntimeMode.BACKTEST,
                portfolio_id=request.get("portfolio_id"),
                timeframe=timeframe.value,
                data_source=data_source,
                strategies=[strategy, "position_management"],
                metadata={"symbol": symbol},
            )
        )
    _run_pipeline_backtest(symbol, timeframe, candles, capital, strategy, state_store=state_store)

    def provider(request_symbol, request_timeframe, start, end):
        if request_symbol != symbol:
            return []
        if request_timeframe != timeframe:
            return []
        return [c for c in candles if start <= c.timestamp <= end]

    handlers = _build_backtest_handlers(symbol)
    result = run_backtest(
        [symbol],
        timeframe,
        start_date,
        end_date,
        BacktestConfig(
            market_data_provider=provider,
            initial_capital=capital,
            handlers=handlers,
        ),
    )

    equity_points = []
    peak = 0.0
    for candle, equity in zip(candles, result.equity_curve):
        if equity > peak:
            peak = equity
        drawdown_pct = ((equity / peak) - 1.0) * 100.0 if peak else 0.0
        equity_points.append(
            {
                "timestamp": candle.timestamp.isoformat(),
                "equity": round(float(equity), 2),
                "drawdown_pct": round(drawdown_pct, 2),
            }
        )

    trade_count = len(result.trades)
    avg_hold_days = 0.0
    if trade_count:
        total_days = sum(
            max(0, (trade.exit_time - trade.entry_time).days)
            for trade in result.trades
        )
        avg_hold_days = total_days / trade_count

    metrics = result.metrics
    return {
        "request": {
            "strategy": strategy,
            "symbol": symbol,
            "start_date": request.get("start_date"),
            "end_date": request.get("end_date"),
            "timeframe": timeframe.value,
            "data_source": data_source,
            "capital": capital,
            "portfolio_id": request.get("portfolio_id"),
        },
        "metrics": {
            "total_return_pct": metrics.get("total_return", 0.0) * 100.0,
            "cagr_pct": metrics.get("cagr", 0.0) * 100.0,
            "max_drawdown_pct": metrics.get("max_drawdown", 0.0) * 100.0,
            "win_rate_pct": metrics.get("win_rate", 0.0) * 100.0,
            "trades": trade_count,
            "avg_hold_days": avg_hold_days,
        },
        "equity_curve": equity_points,
    }


def _as_list(value: object | None) -> list[dict]:
    if value is None:
        return []
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _tail(values: list[dict], limit: int) -> list[dict]:
    if limit <= 0:
        return []
    if len(values) <= limit:
        return values
    return values[-limit:]


def _extract_tranche_number(tags: object | None) -> int | None:
    if not isinstance(tags, Iterable) or isinstance(tags, (str, bytes)):
        return None
    for tag in tags:
        if not isinstance(tag, str):
            continue
        if tag.startswith("tranche_"):
            raw = tag.split("_", 1)[-1]
            try:
                number = int(raw)
            except ValueError:
                return None
            if number > 0:
                return number
    return None


def _filter_by_portfolio(entries: list[dict], portfolio_id: str | None) -> list[dict]:
    if not portfolio_id:
        return entries
    filtered = []
    for entry in entries:
        entry_portfolio = entry.get("portfolio_id")
        if entry_portfolio is None or entry_portfolio == portfolio_id:
            filtered.append(entry)
    return filtered


def _slugify(raw: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in raw).strip("-") or "portfolio"


def _default_portfolio_details() -> list[dict]:
    return [
        {
            "id": "core",
            "name": "Core Portfolio",
            "amount": 125000.0,
            "broker": {"api_key": "core_key", "secret": "core_secret", "token": "core_token"},
            "created_at": "mock",
        },
        {
            "id": "growth",
            "name": "Growth Sleeve",
            "amount": 98000.0,
            "broker": {"api_key": "growth_key", "secret": "growth_secret", "token": "growth_token"},
            "created_at": "mock",
        },
        {
            "id": "income",
            "name": "Income Book",
            "amount": 156000.0,
            "broker": {"api_key": "income_key", "secret": "income_secret", "token": "income_token"},
            "created_at": "mock",
        },
        {
            "id": "test1",
            "name": "Test Portfolio 1",
            "amount": 50000.0,
            "broker": {"api_key": "test1_key", "secret": "test1_secret", "token": "test1_token"},
            "created_at": "mock",
        },
        {
            "id": "test2",
            "name": "Test Portfolio 2",
            "amount": 45000.0,
            "broker": {"api_key": "test2_key", "secret": "test2_secret", "token": "test2_token"},
            "created_at": "mock",
        },
    ]


__all__ = [
    "BacktestService",
    "OrderService",
    "PortfolioService",
    "PositionService",
    "RiskService",
    "SignalService",
    "TrancheService",
    "PortfolioCatalogService",
]
