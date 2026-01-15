"""Signal and decision models for the pipeline."""

from __future__ import annotations

from typing import List, Optional

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, IdMixin
from .enums import (
    PositionIntentStatus,
    RiskState,
    SignalConfidence,
    SignalDirection,
    TradeDirection,
)


class Signal(Base, IdMixin):
    __tablename__ = "signals"

    run_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("run_sessions.id"))
    cycle_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("run_cycles.id"))
    portfolio_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("portfolios.id"))
    strategy_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("strategies.id"))
    strategy_config_id: Mapped[str | None] = mapped_column(sa.String(36))
    strategy_name: Mapped[str] = mapped_column(sa.String(120), nullable=False)
    symbol: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    direction: Mapped[SignalDirection] = mapped_column(
        sa.Enum(SignalDirection, name="signal_direction", native_enum=False),
        nullable=False,
    )
    entry_low: Mapped[float] = mapped_column(sa.Float, nullable=False)
    entry_high: Mapped[float] = mapped_column(sa.Float, nullable=False)
    invalidation_price: Mapped[float] = mapped_column(sa.Float, nullable=False)
    confidence: Mapped[SignalConfidence] = mapped_column(
        sa.Enum(SignalConfidence, name="signal_confidence", native_enum=False),
        nullable=False,
    )
    timestamp: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    tags: Mapped[list | None] = mapped_column(sa.JSON)

    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["strategy_id", "strategy_config_id"],
            ["strategy_configurations.strategy_id", "strategy_configurations.id"],
            name="fk_signal_strategy_config",
        ),
        sa.Index("ix_signals_portfolio_ts", "portfolio_id", "timestamp"),
    )

    run_session: Mapped[RunSession | None] = relationship("RunSession", back_populates="signals")
    run_cycle: Mapped[RunCycle | None] = relationship("RunCycle", back_populates="signals")
    portfolio: Mapped[Portfolio | None] = relationship("Portfolio")
    strategy: Mapped[Strategy | None] = relationship(
        "Strategy",
        back_populates="signals",
        overlaps="strategy_configuration",
    )
    strategy_configuration: Mapped[StrategyConfiguration | None] = relationship(
        "StrategyConfiguration",
        back_populates="signals",
        overlaps="strategy",
    )
    risk_decision: Mapped[RiskDecision | None] = relationship(
        "RiskDecision",
        back_populates="signal",
        uselist=False,
    )


class RiskDecision(Base, IdMixin):
    __tablename__ = "risk_decisions"

    signal_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("signals.id"),
        nullable=False,
        unique=True,
    )
    approved: Mapped[bool] = mapped_column(sa.Boolean, nullable=False)
    reason: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    quantity: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    risk_amount: Mapped[float] = mapped_column(sa.Float, nullable=False)
    stop_distance: Mapped[float] = mapped_column(sa.Float, nullable=False)
    portfolio_risk_pct_after: Mapped[float] = mapped_column(sa.Float, nullable=False)
    symbol_risk_pct_after: Mapped[float] = mapped_column(sa.Float, nullable=False)

    signal: Mapped[Signal] = relationship("Signal", back_populates="risk_decision")
    position_intent: Mapped[PositionIntent | None] = relationship(
        "PositionIntent",
        back_populates="risk_decision",
        uselist=False,
    )


class PositionIntent(Base, IdMixin):
    __tablename__ = "position_intents"

    risk_decision_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("risk_decisions.id"),
        nullable=False,
        unique=True,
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
    status: Mapped[PositionIntentStatus] = mapped_column(
        sa.Enum(PositionIntentStatus, name="position_intent_status", native_enum=False),
        nullable=False,
    )
    timestamp: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)

    risk_decision: Mapped[RiskDecision] = relationship("RiskDecision", back_populates="position_intent")
    portfolio_decision: Mapped[PortfolioDecision | None] = relationship(
        "PortfolioDecision",
        back_populates="position_intent",
        uselist=False,
    )
    trades: Mapped[List[Trade]] = relationship("Trade", back_populates="position_intent")
    orders: Mapped[List[Order]] = relationship("Order", back_populates="position_intent")


class PortfolioDecision(Base, IdMixin):
    __tablename__ = "portfolio_decisions"

    position_intent_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("position_intents.id"),
        nullable=False,
        unique=True,
    )
    allowed: Mapped[bool] = mapped_column(sa.Boolean, nullable=False)
    reason: Mapped[str] = mapped_column(sa.String(255), nullable=False)
    risk_state: Mapped[RiskState] = mapped_column(
        sa.Enum(RiskState, name="risk_state", native_enum=False),
        nullable=False,
    )
    timestamp: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)

    position_intent: Mapped[PositionIntent] = relationship("PositionIntent", back_populates="portfolio_decision")


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .order import Order
    from .portfolio import Portfolio
    from .run import RunCycle, RunSession
    from .strategy import Strategy, StrategyConfiguration
    from .trade import Trade
