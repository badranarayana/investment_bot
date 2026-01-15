"""Trade lifecycle models."""

from __future__ import annotations

from typing import List

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, IdMixin
from .enums import TradeDirection, TradeState


class Trade(Base, IdMixin):
    __tablename__ = "trades"

    position_intent_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("position_intents.id"))
    portfolio_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("portfolios.id"))
    symbol: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    direction: Mapped[TradeDirection] = mapped_column(
        sa.Enum(TradeDirection, name="trade_direction", native_enum=False),
        nullable=False,
    )
    entry_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    initial_stop_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    current_stop_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    remaining_quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    realized_pnl: Mapped[float] = mapped_column(sa.Float, nullable=False)
    state: Mapped[TradeState] = mapped_column(
        sa.Enum(TradeState, name="trade_state", native_enum=False),
        nullable=False,
    )
    partial_exit_count: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    opened_at: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    closed_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True))

    position_intent: Mapped[PositionIntent | None] = relationship("PositionIntent", back_populates="trades")
    portfolio: Mapped[Portfolio | None] = relationship("Portfolio", back_populates="trades")
    orders: Mapped[List[Order]] = relationship(
        "Order",
        back_populates="trade",
        cascade="all, delete-orphan",
    )


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .order import Order
    from .portfolio import Portfolio
    from .signal import PositionIntent
