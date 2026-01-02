"""Strategy registry utilities."""

from __future__ import annotations

from typing import Dict, Type

from .base_strategy import BaseStrategy


_REGISTRY: Dict[str, Type[BaseStrategy]] = {}


def register_strategy(strategy_class: Type[BaseStrategy]) -> None:
    if not issubclass(strategy_class, BaseStrategy):
        raise ValueError("Strategy class must inherit from BaseStrategy.")
    name = getattr(strategy_class, "name", "")
    if not name:
        raise ValueError("Strategy class must define a non-empty name.")
    if name in _REGISTRY:
        raise ValueError(f"Strategy name '{name}' is already registered.")
    _REGISTRY[name] = strategy_class


def get_registered_strategies() -> Dict[str, Type[BaseStrategy]]:
    return dict(_REGISTRY)


__all__ = ["register_strategy", "get_registered_strategies"]
