"""FastAPI app for the trading dashboard."""

from __future__ import annotations

from fastapi import FastAPI, Query

from .config import AppConfig, load_config
from .repositories import FileLogRepository
from .schemas import (
    HealthResponse,
    OrderDTO,
    PortfolioSnapshot,
    PositionDTO,
    RiskSnapshot,
    SignalDTO,
    TrancheDTO,
)
from .services import (
    OrderService,
    PortfolioService,
    PositionService,
    RiskService,
    SignalService,
    TrancheService,
)


def create_app(config: AppConfig | None = None) -> FastAPI:
    config = config or load_config()
    repo = FileLogRepository(config.log_dir)
    signal_service = SignalService(repo)
    position_service = PositionService(repo)
    order_service = OrderService(repo)
    tranche_service = TrancheService(repo)
    risk_service = RiskService(repo)
    portfolio_service = PortfolioService(repo)

    app = FastAPI(title="Investment Bot Dashboard API", version="0.1.0")

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse()

    @app.get("/signals", response_model=list[SignalDTO])
    def signals(limit: int = Query(100, ge=1, le=1000)) -> list[dict]:
        return signal_service.list_signals(limit)

    @app.get("/positions", response_model=list[PositionDTO])
    def positions() -> list[dict]:
        return position_service.latest_positions()

    @app.get("/orders", response_model=list[OrderDTO])
    def orders(limit: int = Query(100, ge=1, le=1000)) -> list[dict]:
        return order_service.list_orders(limit)

    @app.get("/tranches", response_model=list[TrancheDTO])
    def tranches(
        symbol: str | None = None,
        limit: int = Query(100, ge=1, le=1000),
    ) -> list[dict]:
        return tranche_service.list_tranches(symbol=symbol, limit=limit)

    @app.get("/risk", response_model=RiskSnapshot)
    def risk(limit: int = Query(50, ge=1, le=500)) -> dict:
        return risk_service.snapshot(limit)

    @app.get("/portfolio", response_model=PortfolioSnapshot)
    def portfolio() -> dict:
        return portfolio_service.snapshot()

    return app


app = create_app()


__all__ = ["create_app"]
