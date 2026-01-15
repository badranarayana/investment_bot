"""Portfolio and broker credential models."""

from __future__ import annotations

from typing import List

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, IdMixin, TimestampMixin


class Portfolio(Base, IdMixin, TimestampMixin):
    __tablename__ = "portfolios"

    name: Mapped[str] = mapped_column(sa.String(120), nullable=False)
    base_capital: Mapped[float] = mapped_column(sa.Float, nullable=False)

    broker_credentials: Mapped[List[BrokerCredentials]] = relationship(
        "BrokerCredentials",
        back_populates="portfolio",
        cascade="all, delete-orphan",
    )
    run_sessions: Mapped[List[RunSession]] = relationship(
        "RunSession",
        back_populates="portfolio",
    )
    positions: Mapped[List[Position]] = relationship(
        "Position",
        back_populates="portfolio",
    )
    trades: Mapped[List[Trade]] = relationship(
        "Trade",
        back_populates="portfolio",
    )
    orders: Mapped[List[Order]] = relationship(
        "Order",
        back_populates="portfolio",
    )
    backtests: Mapped[List[Backtest]] = relationship(
        "Backtest",
        back_populates="portfolio",
    )
    strategy_configurations: Mapped[List[StrategyConfiguration]] = relationship(
        "StrategyConfiguration",
        back_populates="portfolio",
    )


class BrokerCredentials(Base, IdMixin):
    __tablename__ = "broker_credentials"

    portfolio_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("portfolios.id"),
        nullable=False,
    )
    broker: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    api_key: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    secret: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    token: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    )
    rotated_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True))
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=True)

    portfolio: Mapped[Portfolio] = relationship("Portfolio", back_populates="broker_credentials")


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .backtest import Backtest
    from .order import Order
    from .position import Position
    from .run import RunSession
    from .strategy import StrategyConfiguration
    from .trade import Trade
