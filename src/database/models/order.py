"""Order and execution result models."""

from __future__ import annotations

from typing import List

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, IdMixin
from .enums import ExecutionStatus, OrderSide, OrderType


class Order(Base, IdMixin):
    __tablename__ = "orders"

    trade_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("trades.id"))
    position_intent_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("position_intents.id"))
    portfolio_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("portfolios.id"))
    external_order_id: Mapped[str | None] = mapped_column(sa.String(120))
    symbol: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    side: Mapped[OrderSide] = mapped_column(
        sa.Enum(OrderSide, name="order_side", native_enum=False),
        nullable=False,
    )
    order_type: Mapped[OrderType] = mapped_column(
        sa.Enum(OrderType, name="order_type", native_enum=False),
        nullable=False,
    )
    price: Mapped[float | None] = mapped_column(sa.Float)
    quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    tag: Mapped[str] = mapped_column(sa.String(200), nullable=False)
    timestamp: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)

    trade: Mapped[Trade | None] = relationship("Trade", back_populates="orders")
    position_intent: Mapped[PositionIntent | None] = relationship("PositionIntent", back_populates="orders")
    portfolio: Mapped[Portfolio | None] = relationship("Portfolio", back_populates="orders")
    execution_results: Mapped[List[ExecutionResult]] = relationship(
        "ExecutionResult",
        back_populates="order",
        cascade="all, delete-orphan",
    )
    stop_loss_events: Mapped[List[StopLossEvent]] = relationship("StopLossEvent", back_populates="order")


class ExecutionResult(Base, IdMixin):
    __tablename__ = "execution_results"

    order_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("orders.id"),
        nullable=False,
    )
    status: Mapped[ExecutionStatus] = mapped_column(
        sa.Enum(ExecutionStatus, name="execution_status", native_enum=False),
        nullable=False,
    )
    filled_quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    avg_fill_price: Mapped[float | None] = mapped_column(sa.Float)
    message: Mapped[str | None] = mapped_column(sa.String(255))
    timestamp: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)

    order: Mapped[Order] = relationship("Order", back_populates="execution_results")


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .portfolio import Portfolio
    from .signal import PositionIntent
    from .stop_loss import StopLossEvent
    from .trade import Trade
