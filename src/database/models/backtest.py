"""Backtesting result models."""

from __future__ import annotations

from typing import List

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, IdMixin


class Backtest(Base, IdMixin):
    __tablename__ = "backtests"

    portfolio_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("portfolios.id"))
    strategy_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("strategies.id"))
    strategy_config_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("strategy_configurations.id"))
    strategy: Mapped[str] = mapped_column(sa.String(120), nullable=False)
    symbol: Mapped[str | None] = mapped_column(sa.String(50))
    timeframe: Mapped[str | None] = mapped_column(sa.String(20))
    data_source: Mapped[str | None] = mapped_column(sa.String(50))
    start_date: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True))
    end_date: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True))
    capital: Mapped[float] = mapped_column(sa.Float, nullable=False)
    request_json: Mapped[dict | None] = mapped_column(sa.JSON)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    )

    portfolio: Mapped[Portfolio | None] = relationship("Portfolio", back_populates="backtests")
    strategy_ref: Mapped[Strategy | None] = relationship("Strategy", back_populates="backtests")
    strategy_configuration: Mapped[StrategyConfiguration | None] = relationship(
        "StrategyConfiguration",
        back_populates="backtests",
    )
    metrics: Mapped[BacktestMetrics | None] = relationship(
        "BacktestMetrics",
        back_populates="backtest",
        uselist=False,
        cascade="all, delete-orphan",
    )
    trades: Mapped[List[BacktestTrade]] = relationship(
        "BacktestTrade",
        back_populates="backtest",
        cascade="all, delete-orphan",
    )
    equity_points: Mapped[List[BacktestEquityPoint]] = relationship(
        "BacktestEquityPoint",
        back_populates="backtest",
        cascade="all, delete-orphan",
    )


class BacktestMetrics(Base):
    __tablename__ = "backtest_metrics"

    backtest_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("backtests.id"),
        primary_key=True,
    )
    total_return_pct: Mapped[float] = mapped_column(sa.Float, nullable=False)
    cagr_pct: Mapped[float] = mapped_column(sa.Float, nullable=False)
    max_drawdown_pct: Mapped[float] = mapped_column(sa.Float, nullable=False)
    win_rate_pct: Mapped[float] = mapped_column(sa.Float, nullable=False)
    trades: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    avg_hold_days: Mapped[float] = mapped_column(sa.Float, nullable=False)

    backtest: Mapped[Backtest] = relationship("Backtest", back_populates="metrics")


class BacktestTrade(Base, IdMixin):
    __tablename__ = "backtest_trades"

    backtest_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("backtests.id"),
        nullable=False,
    )
    symbol: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    entry_time: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    exit_time: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    entry_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    exit_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    pnl: Mapped[float] = mapped_column(sa.Float, nullable=False)
    r_multiple: Mapped[float] = mapped_column(sa.Float, nullable=False)

    __table_args__ = (
        sa.Index("ix_backtest_trade_entry", "backtest_id", "entry_time"),
    )

    backtest: Mapped[Backtest] = relationship("Backtest", back_populates="trades")


class BacktestEquityPoint(Base, IdMixin):
    __tablename__ = "backtest_equity_points"

    backtest_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("backtests.id"),
        nullable=False,
    )
    timestamp: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    equity: Mapped[float] = mapped_column(sa.Float, nullable=False)
    drawdown_pct: Mapped[float] = mapped_column(sa.Float, nullable=False)
    point_index: Mapped[int] = mapped_column(sa.Integer, nullable=False)

    __table_args__ = (
        sa.Index("ix_backtest_equity_point", "backtest_id", "point_index"),
    )

    backtest: Mapped[Backtest] = relationship("Backtest", back_populates="equity_points")


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .portfolio import Portfolio
    from .strategy import Strategy, StrategyConfiguration
