"""Database enum definitions."""

from __future__ import annotations

from enum import Enum


class StrategyScope(str, Enum):
    GLOBAL = "GLOBAL"
    PORTFOLIO = "PORTFOLIO"
    RUN = "RUN"


class RunMode(str, Enum):
    BACKTEST = "BACKTEST"
    PAPER = "PAPER"
    LIVE = "LIVE"


class SignalDirection(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class SignalConfidence(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class TradeDirection(str, Enum):
    LONG = "LONG"
    SHORT = "SHORT"


class PositionIntentStatus(str, Enum):
    OPEN = "OPEN"
    CANCELLED = "CANCELLED"
    FILLED = "FILLED"


class PositionStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class TrancheStatus(str, Enum):
    OPEN = "OPEN"
    CLOSED = "CLOSED"


class RiskState(str, Enum):
    NORMAL = "NORMAL"
    CAUTION = "CAUTION"
    RISK_OFF = "RISK_OFF"


class TradeState(str, Enum):
    OPEN = "OPEN"
    PARTIAL = "PARTIAL"
    TRAILING = "TRAILING"
    CLOSED = "CLOSED"


class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    SL = "SL"
    SL_M = "SL-M"


class ExecutionStatus(str, Enum):
    PENDING = "PENDING"
    FILLED = "FILLED"
    PARTIAL = "PARTIAL"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class StopSource(str, Enum):
    STRATEGY = "STRATEGY"
    MANUAL = "MANUAL"
    EXECUTION = "EXECUTION"


class Timeframe(str, Enum):
    INTRADAY = "INTRADAY"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"
    MONTHLY = "MONTHLY"
