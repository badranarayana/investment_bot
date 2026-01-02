"""Execution simulator that processes orders through the broker."""

from __future__ import annotations

from typing import Iterable, List, Sequence

from data.market.models import Candle

from .broker_simulator import BrokerConfig, simulate_fill
from .models import Fill, Order


_DEFAULT_BROKER_CONFIG = BrokerConfig()


def process_orders(trade_updates: Sequence[Order], candle: Candle) -> List[Fill]:
    fills: List[Fill] = []
    for order in trade_updates:
        fill = simulate_fill(order, candle, _DEFAULT_BROKER_CONFIG)
        if fill is not None:
            fills.append(fill)
    return fills


__all__ = ["process_orders"]
