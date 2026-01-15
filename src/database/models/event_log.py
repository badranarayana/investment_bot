"""Append-only event log model."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core import Base


class EventLog(Base):
    __tablename__ = "event_log"

    id: Mapped[int] = mapped_column(sa.Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str | None] = mapped_column(sa.String(36), sa.ForeignKey("run_sessions.id"))
    cycle_ts: Mapped[sa.DateTime | None] = mapped_column(sa.DateTime(timezone=True))
    event_type: Mapped[str] = mapped_column(sa.String(50), nullable=False)
    payload: Mapped[dict] = mapped_column(sa.JSON, nullable=False)
    created_at: Mapped[sa.DateTime] = mapped_column(
        sa.DateTime(timezone=True),
        nullable=False,
        server_default=sa.func.now(),
    )
    entity_type: Mapped[str | None] = mapped_column(sa.String(50))
    entity_id: Mapped[str | None] = mapped_column(sa.String(36))

    run_session: Mapped[RunSession | None] = relationship("RunSession", back_populates="event_logs")


from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .run import RunSession
