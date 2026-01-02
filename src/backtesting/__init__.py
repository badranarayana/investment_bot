"""Backtesting engine package exports."""

from .broker_simulator import BrokerConfig, simulate_fill
from .engine import BacktestConfig, run_backtest
from .event_loop import EventContext, EventHandlers, run_event_loop
from .execution_simulator import process_orders
from .metrics import calculate_metrics
from .models import BacktestResult, Fill, Order, OrderSide, OrderType, TradeRecord

__all__ = [
    "BacktestConfig",
    "run_backtest",
    "EventContext",
    "EventHandlers",
    "run_event_loop",
    "BrokerConfig",
    "simulate_fill",
    "process_orders",
    "calculate_metrics",
    "Order",
    "OrderSide",
    "OrderType",
    "Fill",
    "TradeRecord",
    "BacktestResult",
]
