"""Portfolio repositories."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import BrokerCredentials, Portfolio


class PortfolioRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_portfolios(self) -> list[Portfolio]:
        stmt = select(Portfolio).order_by(Portfolio.name.asc())
        return list(self._session.scalars(stmt))

    def list_portfolio_details(self) -> list[Portfolio]:
        stmt = (
            select(Portfolio)
            .options(selectinload(Portfolio.broker_credentials))
            .order_by(Portfolio.name.asc())
        )
        return list(self._session.scalars(stmt))

    def create_portfolio(
        self,
        name: str,
        amount: float,
        broker: dict,
    ) -> Portfolio:
        portfolio = Portfolio(name=name, base_capital=amount)
        credentials = BrokerCredentials(
            broker=str(broker.get("broker") or "default"),
            api_key=str(broker.get("api_key") or ""),
            secret=str(broker.get("secret") or ""),
            token=str(broker.get("token") or ""),
            is_active=True,
            portfolio=portfolio,
        )
        self._session.add(portfolio)
        self._session.add(credentials)
        return portfolio
