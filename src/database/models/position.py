"""Position and tranche models."""

from __future__ import annotations

from typing import List

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, IdMixin
from .enums import PositionStatus, TrancheStatus, TradeDirection


class Position(Base, IdMixin):
    __tablename__ = "positions"

    portfolio_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("portfolios.id"),
        nullable=False,
    )
    symbol: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    sector: Mapped[str] = mapped_column(sa.String(100), nullable=False)
    direction: Mapped[TradeDirection] = mapped_column(
        sa.Enum(TradeDirection, name="trade_direction", native_enum=False),
        nullable=False,
    )
    entry_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    stop_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    max_quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    initial_quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    current_quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    avg_entry_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    status: Mapped[PositionStatus] = mapped_column(
        sa.Enum(PositionStatus, name="position_status", native_enum=False),
        nullable=False,
    )
    opened_at: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    closed_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True))
    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
    )
    strategy_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("strategies.id"),
        nullable=False,
    )
    strategy_config_id: Mapped[str] = mapped_column(sa.String(36), nullable=False)

    __table_args__ = (
        sa.UniqueConstraint("portfolio_id", "symbol", name="uq_position_portfolio_symbol"),
        sa.ForeignKeyConstraint(
            ["strategy_id", "strategy_config_id"],
            ["strategy_configurations.strategy_id", "strategy_configurations.id"],
            name="fk_position_strategy_config",
        ),
        sa.Index("ix_positions_portfolio_status", "portfolio_id", "status"),
    )

    portfolio: Mapped[Portfolio] = relationship("Portfolio", back_populates="positions")
    strategy: Mapped[Strategy] = relationship(
        "Strategy",
        back_populates="positions",
        overlaps="strategy_configuration",
    )
    strategy_configuration: Mapped[StrategyConfiguration] = relationship(
        "StrategyConfiguration",
        back_populates="positions",
        overlaps="strategy",
    )
    tranches: Mapped[List[PositionTranche]] = relationship(
        "PositionTranche",
        back_populates="position",
        cascade="all, delete-orphan",
    )
    stop_loss_events: Mapped[List[StopLossEvent]] = relationship(
        "StopLossEvent",
        back_populates="position",
        cascade="all, delete-orphan",
    )


class PositionTranche(Base, IdMixin):
    __tablename__ = "position_tranches"

    position_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("positions.id"),
        nullable=False,
    )
    tranche_number: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    entry_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    entry_time: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    stop_price: Mapped[float | None] = mapped_column(sa.Float)
    strategy_name: Mapped[str | None] = mapped_column(sa.String(120))
    status: Mapped[TrancheStatus] = mapped_column(
        sa.Enum(TrancheStatus, name="tranche_status", native_enum=False),
        nullable=False,
    )
    closed_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True))
    updated_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
        onupdate=sa.func.now(),
    )

    __table_args__ = (
        sa.UniqueConstraint("position_id", "tranche_number", name="uq_tranche_number"),
    )

    position: Mapped[Position] = relationship("Position", back_populates="tranches")
    stop_loss_events: Mapped[List[StopLossEvent]] = relationship(
        "StopLossEvent",
        back_populates="tranche",
        cascade="all, delete-orphan",
    )


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .portfolio import Portfolio
    from .stop_loss import StopLossEvent
    from .strategy import Strategy, StrategyConfiguration
