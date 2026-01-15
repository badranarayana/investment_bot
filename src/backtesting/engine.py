"""Backtesting engine orchestrator."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Callable, Mapping, MutableMapping, Sequence

from data.market.models import Candle, Timeframe

from .event_loop import EventHandlers, run_event_loop
from .metrics import calculate_metrics
from .models import BacktestResult, TradeRecord


@dataclass
class BacktestConfig:
    market_data_provider: Callable[[str, Timeframe, datetime, datetime], Sequence[Candle]]
    initial_capital: float
    handlers: EventHandlers | None = None


def _default_metrics_handler(context) -> None:
    state = context.state
    equity = state.get("equity")
    if equity is None:
        raise ValueError("Equity missing from backtest state.")
    if equity < 0:
        raise ValueError("Negative capital detected during backtest.")
    curve = state.setdefault("equity_curve", [])
    curve.append(float(equity))


def run_backtest(
    symbols: Sequence[str],
    timeframe: Timeframe,
    start_date: datetime,
    end_date: datetime,
    config: BacktestConfig,
) -> BacktestResult:
    import pdb;pdb.set_trace()
    if not symbols:
        raise ValueError("Symbols list cannot be empty.")
    if config.initial_capital <= 0:
        raise ValueError("Initial capital must be positive.")

    candles_by_symbol: dict[str, Sequence[Candle]] = {}
    for symbol in symbols:
        candles = config.market_data_provider(symbol, timeframe, start_date, end_date)
        if not candles:
            raise ValueError(f"Missing candles for symbol '{symbol}'.")
        candles_by_symbol[symbol] = candles

    state: MutableMapping[str, object] = {
        "equity": float(config.initial_capital),
        "equity_curve": [],
        "trades": [],
    }
    handlers = config.handlers or EventHandlers()
    if handlers.metrics is None:
        handlers.metrics = _default_metrics_handler

    run_event_loop(candles_by_symbol, handlers, state)

    trades = state.get("trades", [])
    equity_curve = state.get("equity_curve", [])
    metrics = calculate_metrics(trades, equity_curve)
    return BacktestResult(
        trades=list(trades),
        equity_curve=list(equity_curve),
        metrics=metrics,
    )


__all__ = ["BacktestConfig", "run_backtest"]
