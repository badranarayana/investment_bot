"""Position tranche repositories."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import Position, PositionTranche


class PositionTrancheRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_tranches(
        self,
        limit: int,
        portfolio_id: str | None,
        symbol: str | None,
    ) -> list[tuple[PositionTranche, Position]]:
        stmt = select(PositionTranche, Position).join(Position)
        if portfolio_id:
            stmt = stmt.where(Position.portfolio_id == portfolio_id)
        if symbol:
            stmt = stmt.where(Position.symbol == symbol)
        stmt = stmt.order_by(desc(PositionTranche.entry_time)).limit(limit)
        return list(self._session.execute(stmt).all())
