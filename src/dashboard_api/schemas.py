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


class PositionDTO(BaseModel):
    symbol: str
    sector: str
    direction: str
    entry_price: float
    stop_price: float
    max_quantity: int
    initial_quantity: int
    timestamp: str


class OrderDTO(BaseModel):
    symbol: str
    side: str
    order_type: str
    price: Optional[float]
    quantity: int
    tag: str
    timestamp: str


class TrancheDTO(BaseModel):
    symbol: str
    tranche_number: int
    entry_zone: List[float]
    stop_price: float
    timestamp: str
    strategy_name: str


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

