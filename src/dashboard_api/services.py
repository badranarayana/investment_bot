"""Service layer for dashboard queries."""

from __future__ import annotations

from typing import Iterable

from core.risk.config import load_risk_config

from .repositories import LogRepository


class SignalService:
    def __init__(self, repo: LogRepository) -> None:
        self._repo = repo

    def list_signals(self, limit: int = 100) -> list[dict]:
        entries = self._repo.read_entries("signals.log", limit=limit)
        signals: list[dict] = []
        for entry in entries:
            signals.extend(_as_list(entry.get("signals")))
        return _tail(signals, limit)


class PositionService:
    def __init__(self, repo: LogRepository) -> None:
        self._repo = repo

    def latest_positions(self) -> list[dict]:
        entry = self._repo.read_latest("positions.log")
        if entry is None:
            return []
        return _as_list(entry.get("positions"))


class OrderService:
    def __init__(self, repo: LogRepository) -> None:
        self._repo = repo

    def list_orders(self, limit: int = 100) -> list[dict]:
        entries = self._repo.read_entries("orders.log", limit=limit)
        orders: list[dict] = []
        for entry in entries:
            orders.extend(_as_list(entry.get("orders")))
        return _tail(orders, limit)


class TrancheService:
    def __init__(self, repo: LogRepository) -> None:
        self._repo = repo

    def list_tranches(self, symbol: str | None = None, limit: int = 100) -> list[dict]:
        entries = self._repo.read_entries("signals.log", limit=limit)
        results: list[dict] = []
        for entry in entries:
            for signal in _as_list(entry.get("signals")):
                if symbol and signal.get("symbol") != symbol:
                    continue
                tranche_number = _extract_tranche_number(signal.get("tags"))
                if tranche_number is None:
                    continue
                results.append(
                    {
                        "symbol": signal.get("symbol"),
                        "tranche_number": tranche_number,
                        "entry_zone": signal.get("entry_zone"),
                        "stop_price": signal.get("invalidation_price"),
                        "timestamp": signal.get("timestamp"),
                        "strategy_name": signal.get("strategy_name"),
                    }
                )
        return _tail(results, limit)


class RiskService:
    def __init__(self, repo: LogRepository) -> None:
        self._repo = repo
        self._config = load_risk_config()

    def snapshot(self, limit: int = 50) -> dict:
        entries = self._repo.read_entries("risk.log", limit=limit)
        decisions: list[dict] = []
        for entry in entries:
            decisions.extend(_as_list(entry.get("risk")))
        return {
            "risk_per_trade": self._config.risk_per_trade,
            "max_open_risk": self._config.max_open_risk,
            "max_risk_per_symbol": self._config.max_risk_per_symbol,
            "latest_decisions": _tail(decisions, limit),
        }


class PortfolioService:
    def __init__(self, repo: LogRepository) -> None:
        self._repo = repo

    def snapshot(self) -> dict:
        entry = self._repo.read_latest("portfolio.log")
        decisions = _as_list(entry.get("portfolio") if entry else None)
        risk_state = None
        if decisions:
            risk_state = decisions[0].get("risk_state")
        return {
            "risk_state": risk_state,
            "decisions": decisions,
        }


def _as_list(value: object | None) -> list[dict]:
    if value is None:
        return []
    if isinstance(value, list):
        return [item for item in value if isinstance(item, dict)]
    return []


def _tail(values: list[dict], limit: int) -> list[dict]:
    if limit <= 0:
        return []
    if len(values) <= limit:
        return values
    return values[-limit:]


def _extract_tranche_number(tags: object | None) -> int | None:
    if not isinstance(tags, Iterable) or isinstance(tags, (str, bytes)):
        return None
    for tag in tags:
        if not isinstance(tag, str):
            continue
        if tag.startswith("tranche_"):
            raw = tag.split("_", 1)[-1]
            try:
                number = int(raw)
            except ValueError:
                return None
            if number > 0:
                return number
    return None


__all__ = [
    "OrderService",
    "PortfolioService",
    "PositionService",
    "RiskService",
    "SignalService",
    "TrancheService",
]
