"""Strategy engine package exports."""

from .signal import Signal, SignalConfidence, SignalDirection
from .base_strategy import BaseStrategy
from .registry import get_registered_strategies, register_strategy
from .strategy_engine import run_strategies

# Ensure built-in strategies are registered on import.
from .implementations import breakout_strategy, pullback_strategy, trend_strategy  # noqa: F401

__all__ = [
    "Signal",
    "SignalConfidence",
    "SignalDirection",
    "BaseStrategy",
    "register_strategy",
    "get_registered_strategies",
    "run_strategies",
]
