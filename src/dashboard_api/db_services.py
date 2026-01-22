"""DB-backed services for the dashboard API."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from core.risk.config import load_risk_config
from .services import BacktestService
from app.system_runner import DbStateStore
from database.core import get_session_factory
from database.repositories import (
    BacktestRepository,
    OrderRepository,
    PortfolioDecisionRepository,
    PortfolioRepository,
    PositionRepository,
    PositionTrancheRepository,
    RiskDecisionRepository,
    SignalRepository,
)


def _isoformat(value: datetime | None) -> str | None:
    if value is None:
        return None
    return value.isoformat()


class DbSignalService:
    def __init__(self, session: Session) -> None:
        self._repo = SignalRepository(session)

    def list_signals(self, limit: int = 100, portfolio_id: str | None = None) -> list[dict]:
        signals = self._repo.list_signals(limit=limit, portfolio_id=portfolio_id)
        return [
            {
                "symbol": signal.symbol,
                "direction": signal.direction.value,
                "entry_zone": [signal.entry_low, signal.entry_high],
                "invalidation_price": signal.invalidation_price,
                "confidence": signal.confidence.value,
                "timestamp": _isoformat(signal.timestamp),
                "tags": signal.tags or [],
                "strategy_name": signal.strategy_name,
                "portfolio_id": signal.portfolio_id,
            }
            for signal in signals
        ]


class DbPositionService:
    def __init__(self, session: Session) -> None:
        self._repo = PositionRepository(session)

    def latest_positions(self, portfolio_id: str | None = None) -> list[dict]:
        positions = self._repo.list_positions(portfolio_id)
        return [
            {
                "symbol": position.symbol,
                "sector": position.sector,
                "direction": position.direction.value,
                "entry_price": position.entry_price,
                "stop_price": position.stop_price,
                "max_quantity": position.max_quantity,
                "initial_quantity": position.initial_quantity,
                "timestamp": _isoformat(position.opened_at),
                "status": position.status.value,
                "portfolio_id": position.portfolio_id,
            }
            for position in positions
        ]


class DbOrderService:
    def __init__(self, session: Session) -> None:
        self._repo = OrderRepository(session)

    def list_orders(self, limit: int = 100, portfolio_id: str | None = None) -> list[dict]:
        orders = self._repo.list_orders(limit=limit, portfolio_id=portfolio_id)
        return [
            {
                "symbol": order.symbol,
                "side": order.side.value,
                "order_type": order.order_type.value,
                "price": order.price,
                "quantity": order.quantity,
                "tag": order.tag,
                "timestamp": _isoformat(order.timestamp),
                "portfolio_id": order.portfolio_id,
            }
            for order in orders
        ]


class DbTrancheService:
    def __init__(self, session: Session) -> None:
        self._repo = PositionTrancheRepository(session)

    def list_tranches(
        self,
        symbol: str | None = None,
        limit: int = 100,
        portfolio_id: str | None = None,
    ) -> list[dict]:
        tranches = self._repo.list_tranches(limit, portfolio_id, symbol)
        results = []
        for tranche, position in tranches:
            stop_price = tranche.stop_price if tranche.stop_price is not None else position.stop_price
            results.append(
                {
                    "symbol": position.symbol,
                    "tranche_number": tranche.tranche_number,
                    "entry_zone": [tranche.entry_price, tranche.entry_price],
                    "stop_price": stop_price,
                    "timestamp": _isoformat(tranche.entry_time),
                    "strategy_name": tranche.strategy_name or "",
                    "portfolio_id": position.portfolio_id,
                }
            )
        return results


class DbRiskService:
    def __init__(self, session: Session) -> None:
        self._repo = RiskDecisionRepository(session)
        self._config = load_risk_config()

    def snapshot(self, limit: int = 50, portfolio_id: str | None = None) -> dict:
        decisions = self._repo.list_decisions(limit=limit, portfolio_id=portfolio_id)
        latest = []
        for decision, signal in decisions:
            latest.append(
                {
                    "symbol": signal.symbol,
                    "approved": decision.approved,
                    "reason": decision.reason,
                    "quantity": decision.quantity,
                    "risk_amount": decision.risk_amount,
                    "stop_distance": decision.stop_distance,
                    "portfolio_risk_pct_after": decision.portfolio_risk_pct_after,
                    "symbol_risk_pct_after": decision.symbol_risk_pct_after,
                    "timestamp": _isoformat(signal.timestamp),
                    "portfolio_id": signal.portfolio_id,
                }
            )
        return {
            "risk_per_trade": self._config.risk_per_trade,
            "max_open_risk": self._config.max_open_risk,
            "max_risk_per_symbol": self._config.max_risk_per_symbol,
            "latest_decisions": latest,
        }


class DbPortfolioService:
    def __init__(self, session: Session) -> None:
        self._repo = PortfolioDecisionRepository(session)

    def snapshot(self, portfolio_id: str | None = None) -> dict:
        decisions = self._repo.list_decisions(limit=50, portfolio_id=portfolio_id)
        payload = []
        risk_state = None
        for decision, _intent, _signal in decisions:
            payload.append(
                {
                    "allowed": decision.allowed,
                    "reason": decision.reason,
                    "risk_state": decision.risk_state.value,
                    "timestamp": _isoformat(decision.timestamp),
                }
            )
        if payload:
            risk_state = payload[0]["risk_state"]
        return {
            "risk_state": risk_state,
            "decisions": payload,
        }


class DbPortfolioCatalogService:
    def __init__(self, session: Session) -> None:
        self._session = session
        self._repo = PortfolioRepository(session)

    def list_portfolios(self) -> list[dict]:
        portfolios = self._repo.list_portfolios()
        return [{"id": portfolio.id, "name": portfolio.name} for portfolio in portfolios]

    def list_portfolio_details(self) -> list[dict]:
        portfolios = self._repo.list_portfolio_details()
        results = []
        for portfolio in portfolios:
            credentials = next(
                (cred for cred in portfolio.broker_credentials if cred.is_active),
                None,
            )
            broker = {
                "api_key": credentials.api_key if credentials else "",
                "secret": credentials.secret if credentials else "",
                "token": credentials.token if credentials else "",
            }
            results.append(
                {
                    "id": portfolio.id,
                    "name": portfolio.name,
                    "amount": portfolio.base_capital,
                    "broker": broker,
                    "created_at": _isoformat(portfolio.created_at),
                }
            )
        return results

    def create_portfolio(self, payload: dict) -> dict:
        portfolio = self._repo.create_portfolio(
            name=str(payload.get("name") or "portfolio"),
            amount=float(payload.get("amount") or 0.0),
            broker=payload.get("broker") or {},
        )
        self._session.commit()
        self._session.refresh(portfolio)
        credentials = next(
            (cred for cred in portfolio.broker_credentials if cred.is_active),
            None,
        )
        broker = {
            "api_key": credentials.api_key if credentials else "",
            "secret": credentials.secret if credentials else "",
            "token": credentials.token if credentials else "",
        }
        return {
            "id": portfolio.id,
            "name": portfolio.name,
            "amount": portfolio.base_capital,
            "broker": broker,
            "created_at": _isoformat(portfolio.created_at),
        }


class DbBacktestService:
    def __init__(self, session: Session, base_service: BacktestService) -> None:
        self._base = base_service
        self._repo = BacktestRepository(session)
        self._session = session

    def run(self, request: dict) -> dict:
        bind = self._session.get_bind()
        session_factory = get_session_factory(bind) if bind is not None else get_session_factory()

        def _state_store_factory(metadata):
            return DbStateStore(session_factory, metadata)

        result = self._base.run(request, state_store_factory=_state_store_factory)
        self._repo.save_result(request, result)
        self._session.commit()
        return result
