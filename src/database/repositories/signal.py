"""Signal repository."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import Signal


class SignalRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_signals(self, limit: int, portfolio_id: str | None) -> list[Signal]:
        stmt = select(Signal).order_by(desc(Signal.timestamp))
        if portfolio_id:
            stmt = stmt.where(Signal.portfolio_id == portfolio_id)
        stmt = stmt.limit(limit)
        return list(self._session.scalars(stmt))
