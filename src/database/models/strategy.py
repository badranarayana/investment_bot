"""Strategy models and configuration storage."""

from __future__ import annotations

from typing import List, Optional

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base, CreatedAtMixin, IdMixin, TimestampMixin
from .enums import StrategyScope


class Strategy(Base, IdMixin, CreatedAtMixin):
    __tablename__ = "strategies"

    name: Mapped[str] = mapped_column(sa.String(120), nullable=False, unique=True)
    description: Mapped[str | None] = mapped_column(sa.String(500))
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=True)

    configurations: Mapped[List[StrategyConfiguration]] = relationship(
        "StrategyConfiguration",
        back_populates="strategy",
        cascade="all, delete-orphan",
    )
    run_links: Mapped[List[RunStrategy]] = relationship(
        "RunStrategy",
        back_populates="strategy",
        overlaps="configuration,run_links",
    )
    signals: Mapped[List[Signal]] = relationship(
        "Signal",
        back_populates="strategy",
        overlaps="strategy_configuration,signals",
    )
    positions: Mapped[List[Position]] = relationship(
        "Position",
        back_populates="strategy",
        overlaps="strategy_configuration,positions",
    )
    backtests: Mapped[List[Backtest]] = relationship(
        "Backtest",
        back_populates="strategy_ref",
    )


class StrategyConfiguration(Base, IdMixin, TimestampMixin):
    __tablename__ = "strategy_configurations"

    strategy_id: Mapped[str] = mapped_column(
        sa.String(36),
        sa.ForeignKey("strategies.id"),
        nullable=False,
    )
    scope: Mapped[StrategyScope] = mapped_column(
        sa.Enum(StrategyScope, name="strategy_scope", native_enum=False),
        nullable=False,
    )
    portfolio_id: Mapped[Optional[str]] = mapped_column(sa.String(36), sa.ForeignKey("portfolios.id"))
    run_id: Mapped[Optional[str]] = mapped_column(sa.String(36), sa.ForeignKey("run_sessions.id"))
    version: Mapped[int] = mapped_column(sa.Integer, nullable=False)
    name: Mapped[str | None] = mapped_column(sa.String(200))
    config_json: Mapped[dict] = mapped_column(sa.JSON, nullable=False)
    is_active: Mapped[bool] = mapped_column(sa.Boolean, nullable=False, default=True)

    __table_args__ = (
        sa.CheckConstraint(
            "(scope = 'GLOBAL' AND portfolio_id IS NULL AND run_id IS NULL) "
            "OR (scope = 'PORTFOLIO' AND portfolio_id IS NOT NULL AND run_id IS NULL) "
            "OR (scope = 'RUN' AND run_id IS NOT NULL)",
            name="strategy_scope_valid",
        ),
        sa.UniqueConstraint("strategy_id", "version", "scope", name="uq_strategy_scope_version"),
        sa.UniqueConstraint(
            "strategy_id",
            "portfolio_id",
            "version",
            "scope",
            name="uq_strategy_portfolio_version",
        ),
        sa.UniqueConstraint(
            "strategy_id",
            "run_id",
            "version",
            "scope",
            name="uq_strategy_run_version",
        ),
        sa.UniqueConstraint("strategy_id", "id", name="uq_strategy_config_pair"),
    )

    strategy: Mapped[Strategy] = relationship("Strategy", back_populates="configurations")
    portfolio: Mapped[Portfolio | None] = relationship("Portfolio", back_populates="strategy_configurations")
    run_session: Mapped[RunSession | None] = relationship("RunSession", back_populates="strategy_configurations")
    run_links: Mapped[List[RunStrategy]] = relationship(
        "RunStrategy",
        back_populates="configuration",
        overlaps="strategy,run_links",
    )
    signals: Mapped[List[Signal]] = relationship(
        "Signal",
        back_populates="strategy_configuration",
        overlaps="strategy,signals",
    )
    positions: Mapped[List[Position]] = relationship(
        "Position",
        back_populates="strategy_configuration",
        overlaps="strategy,positions",
    )
    backtests: Mapped[List[Backtest]] = relationship("Backtest", back_populates="strategy_configuration")


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .backtest import Backtest
    from .portfolio import Portfolio
    from .position import Position
    from .run import RunSession, RunStrategy
    from .signal import Signal
