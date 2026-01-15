"""Order repositories."""

from __future__ import annotations

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from ..models import Order


class OrderRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_orders(self, limit: int, portfolio_id: str | None) -> list[Order]:
        stmt = select(Order).order_by(desc(Order.timestamp))
        if portfolio_id:
            stmt = stmt.where(Order.portfolio_id == portfolio_id)
        stmt = stmt.limit(limit)
        return list(self._session.scalars(stmt))
