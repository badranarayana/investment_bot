"""Context and configuration for position management strategies."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Callable, Iterable

from core.position.models import PositionPlan, PositionState
from core.risk.models import TradeDirection


class StopMethod(str, Enum):
    PSAR = "PSAR"
    ATR = "ATR"


@dataclass(frozen=True)
class ManagedPosition:
    symbol: str
    plan: PositionPlan
    state: PositionState
    direction: TradeDirection
    stop_price: float
    last_tranche_timestamp: datetime | None


PositionProvider = Callable[[], Iterable[ManagedPosition]]


@dataclass(frozen=True)
class PositionManagementConfig:
    stop_method: StopMethod
    atr_period: int = 14
    atr_multiplier: float = 1.0
    min_stop_gap_pct: float = 0.05
    psar_af: float = 0.02
    psar_max_af: float = 0.2

    def __post_init__(self) -> None:
        if not isinstance(self.stop_method, StopMethod):
            raise ValueError("stop_method must be a StopMethod.")
        if self.atr_period <= 0:
            raise ValueError("atr_period must be positive.")
        if self.atr_multiplier <= 0:
            raise ValueError("atr_multiplier must be positive.")
        if self.min_stop_gap_pct <= 0:
            raise ValueError("min_stop_gap_pct must be positive.")
        if self.psar_af <= 0 or self.psar_max_af <= 0:
            raise ValueError("PSAR acceleration factors must be positive.")


@dataclass(frozen=True)
class PositionManagementContext:
    positions_provider: PositionProvider
    config: PositionManagementConfig


_CONTEXT: PositionManagementContext | None = None


def set_position_management_context(context: PositionManagementContext) -> None:
    global _CONTEXT
    _CONTEXT = context


def get_position_management_context() -> PositionManagementContext:
    if _CONTEXT is None:
        raise ValueError("Position management context is not configured.")
    return _CONTEXT


__all__ = [
    "ManagedPosition",
    "PositionManagementConfig",
    "PositionManagementContext",
    "PositionProvider",
    "StopMethod",
    "get_position_management_context",
    "set_position_management_context",
]
