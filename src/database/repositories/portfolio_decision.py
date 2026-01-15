"""Portfolio decision repositories."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import PortfolioDecision, PositionIntent, RiskDecision, Signal


class PortfolioDecisionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_decisions(
        self,
        limit: int,
        portfolio_id: str | None,
    ) -> list[tuple[PortfolioDecision, PositionIntent, Signal]]:
        stmt = (
            select(PortfolioDecision, PositionIntent, Signal)
            .join(PositionIntent)
            .join(RiskDecision)
            .join(Signal)
            .order_by(desc(PortfolioDecision.timestamp))
        )
        if portfolio_id:
            stmt = stmt.where(Signal.portfolio_id == portfolio_id)
        stmt = stmt.limit(limit)
        return list(self._session.execute(stmt).all())
