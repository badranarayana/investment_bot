"""Broker simulator for deterministic fills with slippage and commission."""

from __future__ import annotations

from dataclasses import dataclass

from data.market.models import Candle

from .models import Fill, Order, OrderSide, OrderType


@dataclass(frozen=True)
class BrokerConfig:
    slippage_pct: float = 0.0
    commission_per_share: float = 0.0

    def __post_init__(self) -> None:
        if self.slippage_pct < 0:
            raise ValueError("slippage_pct must be non-negative.")
        if self.commission_per_share < 0:
            raise ValueError("commission_per_share must be non-negative.")


def _apply_slippage(price: float, side: OrderSide, slippage_pct: float) -> float:
    if side == OrderSide.BUY:
        return price * (1 + slippage_pct)
    return price * (1 - slippage_pct)


def simulate_fill(order: Order, candle: Candle, config: BrokerConfig | None = None) -> Fill | None:
    if config is None:
        config = BrokerConfig()

    if order.order_type == OrderType.MARKET:
        fill_price = _apply_slippage(candle.open, order.side, config.slippage_pct)
        return Fill(
            symbol=order.symbol,
            price=fill_price,
            quantity=order.quantity,
            timestamp=candle.timestamp,
        )

    if order.order_type == OrderType.LIMIT:
        assert order.price is not None
        if candle.low <= order.price <= candle.high:
            fill_price = _apply_slippage(order.price, order.side, config.slippage_pct)
            return Fill(
                symbol=order.symbol,
                price=fill_price,
                quantity=order.quantity,
                timestamp=candle.timestamp,
            )
        return None

    raise ValueError(f"Unsupported order type: {order.order_type}")


__all__ = ["BrokerConfig", "simulate_fill"]
