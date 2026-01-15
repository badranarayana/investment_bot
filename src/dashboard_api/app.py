"""FastAPI app for the trading dashboard."""

from __future__ import annotations

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware

from .config import AppConfig, load_config
from .dependencies import get_db, init_db
from .mock_data import MockDataStore
from .repositories import FileLogRepository
from .schemas import (
    BacktestRequest,
    BacktestResult,
    HealthResponse,
    OrderDTO,
    PortfolioCreate,
    PortfolioDetail,
    PortfolioOption,
    PortfolioSnapshot,
    PositionDTO,
    RiskSnapshot,
    SignalDTO,
    TrancheDTO,
)
from .services import (
    BacktestService,
    OrderService,
    PortfolioCatalogService,
    PortfolioService,
    PositionService,
    RiskService,
    SignalService,
    TrancheService,
)


def create_app(config: AppConfig | None = None) -> FastAPI:
    config = config or load_config()
    repo = FileLogRepository(config.log_dir)
    mock_data = MockDataStore() if config.use_mock_data else None
    signal_service = SignalService(repo, mock_data)
    position_service = PositionService(repo, mock_data)
    order_service = OrderService(repo, mock_data)
    tranche_service = TrancheService(repo, mock_data)
    risk_service = RiskService(repo, mock_data)
    portfolio_service = PortfolioService(repo, mock_data)
    portfolio_catalog = PortfolioCatalogService(mock_data)
    backtest_service = BacktestService(mock_data)

    app = FastAPI(title="Investment Bot Dashboard API", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return HealthResponse()

    if config.use_database:
        init_db(app)
        from fastapi import Depends
        from sqlalchemy.orm import Session

        from .db_services import (
            DbBacktestService,
            DbOrderService,
            DbPortfolioCatalogService,
            DbPortfolioService,
            DbPositionService,
            DbRiskService,
            DbSignalService,
            DbTrancheService,
        )

        def _signal_service(db: Session = Depends(get_db)) -> DbSignalService:
            return DbSignalService(db)

        def _position_service(db: Session = Depends(get_db)) -> DbPositionService:
            return DbPositionService(db)

        def _order_service(db: Session = Depends(get_db)) -> DbOrderService:
            return DbOrderService(db)

        def _tranche_service(db: Session = Depends(get_db)) -> DbTrancheService:
            return DbTrancheService(db)

        def _risk_service(db: Session = Depends(get_db)) -> DbRiskService:
            return DbRiskService(db)

        def _portfolio_service(db: Session = Depends(get_db)) -> DbPortfolioService:
            return DbPortfolioService(db)

        def _portfolio_catalog(db: Session = Depends(get_db)) -> DbPortfolioCatalogService:
            return DbPortfolioCatalogService(db)

        def _backtest_service(db: Session = Depends(get_db)) -> DbBacktestService:
            return DbBacktestService(db, backtest_service)

        @app.get("/signals", response_model=list[SignalDTO])
        def signals(
            limit: int = Query(100, ge=1, le=1000),
            portfolio_id: str | None = None,
            service: DbSignalService = Depends(_signal_service),
        ) -> list[dict]:
            return service.list_signals(limit, portfolio_id)

        @app.get("/positions", response_model=list[PositionDTO])
        def positions(
            portfolio_id: str | None = None,
            service: DbPositionService = Depends(_position_service),
        ) -> list[dict]:
            return service.latest_positions(portfolio_id)

        @app.get("/orders", response_model=list[OrderDTO])
        def orders(
            limit: int = Query(100, ge=1, le=1000),
            portfolio_id: str | None = None,
            service: DbOrderService = Depends(_order_service),
        ) -> list[dict]:
            return service.list_orders(limit, portfolio_id)

        @app.get("/tranches", response_model=list[TrancheDTO])
        def tranches(
            symbol: str | None = None,
            limit: int = Query(100, ge=1, le=1000),
            portfolio_id: str | None = None,
            service: DbTrancheService = Depends(_tranche_service),
        ) -> list[dict]:
            return service.list_tranches(
                symbol=symbol,
                limit=limit,
                portfolio_id=portfolio_id,
            )

        @app.get("/risk", response_model=RiskSnapshot)
        def risk(
            limit: int = Query(50, ge=1, le=500),
            portfolio_id: str | None = None,
            service: DbRiskService = Depends(_risk_service),
        ) -> dict:
            return service.snapshot(limit, portfolio_id)

        @app.get("/portfolio", response_model=PortfolioSnapshot)
        def portfolio(
            portfolio_id: str | None = None,
            service: DbPortfolioService = Depends(_portfolio_service),
        ) -> dict:
            return service.snapshot(portfolio_id)

        @app.get("/portfolios", response_model=list[PortfolioOption])
        def portfolios(service: DbPortfolioCatalogService = Depends(_portfolio_catalog)) -> list[dict]:
            return service.list_portfolios()

        @app.get("/portfolio-details", response_model=list[PortfolioDetail])
        def portfolio_details(
            service: DbPortfolioCatalogService = Depends(_portfolio_catalog),
        ) -> list[dict]:
            return service.list_portfolio_details()

        @app.post("/portfolios", response_model=PortfolioDetail)
        def create_portfolio(
            payload: PortfolioCreate,
            service: DbPortfolioCatalogService = Depends(_portfolio_catalog),
        ) -> dict:
            return service.create_portfolio(payload.model_dump())

        @app.post("/backtests", response_model=BacktestResult)
        def backtests(
            payload: BacktestRequest,
            service: DbBacktestService = Depends(_backtest_service),
        ) -> dict:
            return service.run(payload.model_dump())
    else:
        @app.get("/signals", response_model=list[SignalDTO])
        def signals(
            limit: int = Query(100, ge=1, le=1000),
            portfolio_id: str | None = None,
        ) -> list[dict]:
            return signal_service.list_signals(limit, portfolio_id)

        @app.get("/positions", response_model=list[PositionDTO])
        def positions(portfolio_id: str | None = None) -> list[dict]:
            return position_service.latest_positions(portfolio_id)

        @app.get("/orders", response_model=list[OrderDTO])
        def orders(
            limit: int = Query(100, ge=1, le=1000),
            portfolio_id: str | None = None,
        ) -> list[dict]:
            return order_service.list_orders(limit, portfolio_id)

        @app.get("/tranches", response_model=list[TrancheDTO])
        def tranches(
            symbol: str | None = None,
            limit: int = Query(100, ge=1, le=1000),
            portfolio_id: str | None = None,
        ) -> list[dict]:
            return tranche_service.list_tranches(
                symbol=symbol,
                limit=limit,
                portfolio_id=portfolio_id,
            )

        @app.get("/risk", response_model=RiskSnapshot)
        def risk(
            limit: int = Query(50, ge=1, le=500),
            portfolio_id: str | None = None,
        ) -> dict:
            return risk_service.snapshot(limit, portfolio_id)

        @app.get("/portfolio", response_model=PortfolioSnapshot)
        def portfolio(portfolio_id: str | None = None) -> dict:
            return portfolio_service.snapshot(portfolio_id)

        @app.get("/portfolios", response_model=list[PortfolioOption])
        def portfolios() -> list[dict]:
            return portfolio_catalog.list_portfolios()

        @app.get("/portfolio-details", response_model=list[PortfolioDetail])
        def portfolio_details() -> list[dict]:
            return portfolio_catalog.list_portfolio_details()

        @app.post("/portfolios", response_model=PortfolioDetail)
        def create_portfolio(payload: PortfolioCreate) -> dict:
            return portfolio_catalog.create_portfolio(payload.model_dump())

        @app.post("/backtests", response_model=BacktestResult)
        def backtests(payload: BacktestRequest) -> dict:
            return backtest_service.run(payload.model_dump())

    return app


app = create_app()


__all__ = ["create_app"]
