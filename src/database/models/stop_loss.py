"""Stop loss movement history."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, IdMixin
from .enums import StopSource


class StopLossEvent(Base, IdMixin):
    __tablename__ = "stop_loss_events"

    position_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("positions.id"),
        nullable=False,
    )
    tranche_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("position_tranches.id"))
    previous_stop: Mapped[float] = mapped_column(sa.Float, nullable=False)
    new_stop: Mapped[float] = mapped_column(sa.Float, nullable=False)
    reason: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    source: Mapped[StopSource] = mapped_column(
        sa.Enum(StopSource, name="stop_source", native_enum=False),
        nullable=False,
    )
    strategy_name: Mapped[str | None] = mapped_column(sa.String(120))
    run_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("run_sessions.id"))
    order_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("orders.id"))
    timestamp: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)

    __table_args__ = (
        sa.Index("ix_stop_loss_position_ts", "position_id", "timestamp"),
    )

    position: Mapped[Position] = relationship("Position", back_populates="stop_loss_events")
    tranche: Mapped[PositionTranche | None] = relationship("PositionTranche", back_populates="stop_loss_events")
    run_session: Mapped[RunSession | None] = relationship("RunSession", back_populates="stop_loss_events")
    order: Mapped[Order | None] = relationship("Order", back_populates="stop_loss_events")


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .order import Order
    from .position import Position, PositionTranche
    from .run import RunSession
