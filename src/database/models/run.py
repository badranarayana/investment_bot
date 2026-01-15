"""Runtime session and cycle models."""

from __future__ import annotations

from typing import List, Optional

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, IdMixin
from .enums import RunMode


class RunSession(Base, IdMixin):
    __tablename__ = "run_sessions"

    mode: Mapped[RunMode] = mapped_column(
        sa.Enum(RunMode, name="run_mode", native_enum=False),
        nullable=False,
    )
    portfolio_id: Mapped[Optional[str]] = mapped_column(sa.String(36), sa.ForeignKey("portfolios.id"))
    timeframe: Mapped[str | None] = mapped_column(sa.String(20))
    data_source: Mapped[str | None] = mapped_column(sa.String(50))
    strategies: Mapped[list | None] = mapped_column(sa.JSON)
    started_at: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    ended_at: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True))
    metadata_json: Mapped[dict | None] = mapped_column("metadata", sa.JSON)

    portfolio: Mapped[Portfolio | None] = relationship("Portfolio", back_populates="run_sessions")
    cycles: Mapped[List[RunCycle]] = relationship(
        "RunCycle",
        back_populates="run_session",
        cascade="all, delete-orphan",
    )
    signals: Mapped[List[Signal]] = relationship("Signal", back_populates="run_session")
    run_strategies: Mapped[List[RunStrategy]] = relationship(
        "RunStrategy",
        back_populates="run_session",
        cascade="all, delete-orphan",
    )
    strategy_configurations: Mapped[List[StrategyConfiguration]] = relationship(
        "StrategyConfiguration",
        back_populates="run_session",
    )
    event_logs: Mapped[List[EventLog]] = relationship("EventLog", back_populates="run_session")
    stop_loss_events: Mapped[List[StopLossEvent]] = relationship(
        "StopLossEvent",
        back_populates="run_session",
    )


class RunCycle(Base, IdMixin):
    __tablename__ = "run_cycles"

    run_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("run_sessions.id"),
        nullable=False,
    )
    cycle_ts: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), nullable=False)
    cycle_index: Mapped[int | None] = mapped_column(sa.Integer)

    __table_args__ = (
        sa.UniqueConstraint("run_id", "cycle_ts", name="uq_run_cycle_ts"),
    )

    run_session: Mapped[RunSession] = relationship("RunSession", back_populates="cycles")
    signals: Mapped[List[Signal]] = relationship("Signal", back_populates="run_cycle")


class RunStrategy(Base):
    __tablename__ = "run_strategies"

    run_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("run_sessions.id"),
        primary_key=True,
    )
    strategy_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("strategies.id"),
        primary_key=True,
    )
    config_id: Mapped[str | None] = mapped_column(sa.String(36))
    priority: Mapped[int | None] = mapped_column(sa.Integer)
    enabled: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=True)

    __table_args__ = (
        sa.ForeignKeyConstraint(
            ["strategy_id", "config_id"],
            ["strategy_configurations.strategy_id", "strategy_configurations.id"],
            name="fk_run_strategy_config",
        ),
    )

    run_session: Mapped[RunSession] = relationship("RunSession", back_populates="run_strategies")
    strategy: Mapped[Strategy] = relationship(
        "Strategy",
        back_populates="run_links",
        overlaps="configuration",
    )
    configuration: Mapped[StrategyConfiguration | None] = relationship(
        "StrategyConfiguration",
        back_populates="run_links",
        overlaps="strategy,run_links",
    )


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .event_log import EventLog
    from .portfolio import Portfolio
    from .signal import Signal
    from .stop_loss import StopLossEvent
    from .strategy import Strategy, StrategyConfiguration
