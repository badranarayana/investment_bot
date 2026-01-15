"""Position repositories."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import Position


class PositionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_positions(self, portfolio_id: str | None = None) -> list[Position]:
        stmt = select(Position)
        if portfolio_id:
            stmt = stmt.where(Position.portfolio_id == portfolio_id)
        stmt = stmt.order_by(desc(Position.updated_at))
        return list(self._session.scalars(stmt))
