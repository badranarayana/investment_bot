"""Pydantic schemas for dashboard API responses."""

from __future__ import annotations

from typing import Any, List, Optional

from pydantic import BaseModel


class SignalDTO(BaseModel):
    symbol: str
    direction: str
    entry_zone: List[float]
    invalidation_price: float
    confidence: str
    timestamp: str
    tags: List[str]
    strategy_name: str
    portfolio_id: str | None = None


class PositionDTO(BaseModel):
    symbol: str
    sector: str
    direction: str
    entry_price: float
    stop_price: float
    max_quantity: int
    initial_quantity: int
    timestamp: str
    status: str = "OPEN"
    portfolio_id: str | None = None


class OrderDTO(BaseModel):
    symbol: str
    side: str
    order_type: str
    price: Optional[float]
    quantity: int
    tag: str
    timestamp: str
    portfolio_id: str | None = None


class TrancheDTO(BaseModel):
    symbol: str
    tranche_number: int
    entry_zone: List[float]
    stop_price: float
    timestamp: str
    strategy_name: str
    portfolio_id: str | None = None


class RiskSnapshot(BaseModel):
    risk_per_trade: float
    max_open_risk: float
    max_risk_per_symbol: float
    latest_decisions: List[dict]


class PortfolioSnapshot(BaseModel):
    risk_state: Optional[str]
    decisions: List[dict]


class HealthResponse(BaseModel):
    status: str = "ok"


class ErrorResponse(BaseModel):
    detail: str


class RawList(BaseModel):
    items: List[Any]


class PortfolioOption(BaseModel):
    id: str
    name: str


class BrokerCredentials(BaseModel):
    api_key: str
    secret: str
    token: str


class PortfolioCreate(BaseModel):
    name: str
    amount: float
    broker: BrokerCredentials


class PortfolioDetail(BaseModel):
    id: str
    name: str
    amount: float
    broker: BrokerCredentials
    created_at: str


class BacktestRequest(BaseModel):
    strategy: str
    symbol: str | None = None
    start_date: str | None = None
    end_date: str | None = None
    timeframe: str | None = None
    data_source: str | None = None
    capital: float
    portfolio_id: str | None = None


class BacktestMetrics(BaseModel):
    total_return_pct: float
    cagr_pct: float
    max_drawdown_pct: float
    win_rate_pct: float
    trades: int
    avg_hold_days: float


class BacktestPoint(BaseModel):
    timestamp: str
    equity: float
    drawdown_pct: float


class BacktestResult(BaseModel):
    request: BacktestRequest
    metrics: BacktestMetrics
    equity_curve: List[BacktestPoint]
