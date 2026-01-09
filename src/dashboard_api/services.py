"""Service layer for dashboard queries."""

from __future__ import annotations

from typing import Iterable

from core.risk.config import load_risk_config

from .mock_data import MockDataStore
from .repositories import LogRepository


class SignalService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def list_signals(self, limit: int = 100, portfolio_id: str | None = None) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.signals(portfolio_id, limit)
        entries = self._repo.read_entries("signals.log", limit=limit)
        signals: list[dict] = []
        for entry in entries:
            signals.extend(_as_list(entry.get("signals")))
        return _tail(_filter_by_portfolio(signals, portfolio_id), limit)


class PositionService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def latest_positions(self, portfolio_id: str | None = None) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.positions(portfolio_id)
        entry = self._repo.read_latest("positions.log")
        if entry is None:
            return []
        positions = _as_list(entry.get("positions"))
        for position in positions:
            position.setdefault("status", "OPEN")
        return _filter_by_portfolio(positions, portfolio_id)


class OrderService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def list_orders(self, limit: int = 100, portfolio_id: str | None = None) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.orders(portfolio_id, limit)
        entries = self._repo.read_entries("orders.log", limit=limit)
        orders: list[dict] = []
        for entry in entries:
            orders.extend(_as_list(entry.get("orders")))
        return _tail(_filter_by_portfolio(orders, portfolio_id), limit)


class TrancheService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def list_tranches(
        self,
        symbol: str | None = None,
        limit: int = 100,
        portfolio_id: str | None = None,
    ) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.tranches(portfolio_id, symbol, limit)
        entries = self._repo.read_entries("signals.log", limit=limit)
        results: list[dict] = []
        for entry in entries:
            for signal in _as_list(entry.get("signals")):
                if symbol and signal.get("symbol") != symbol:
                    continue
                if portfolio_id and signal.get("portfolio_id") != portfolio_id:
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
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._config = load_risk_config()
        self._mock_data = mock_data

    def snapshot(self, limit: int = 50, portfolio_id: str | None = None) -> dict:
        if self._mock_data is not None:
            decisions = self._mock_data.risk_decisions(portfolio_id, limit)
        else:
            entries = self._repo.read_entries("risk.log", limit=limit)
            decisions = []
            for entry in entries:
                decisions.extend(_as_list(entry.get("risk")))
        return {
            "risk_per_trade": self._config.risk_per_trade,
            "max_open_risk": self._config.max_open_risk,
            "max_risk_per_symbol": self._config.max_risk_per_symbol,
            "latest_decisions": _tail(_filter_by_portfolio(decisions, portfolio_id), limit),
        }


class PortfolioService:
    def __init__(self, repo: LogRepository, mock_data: MockDataStore | None = None) -> None:
        self._repo = repo
        self._mock_data = mock_data

    def snapshot(self, portfolio_id: str | None = None) -> dict:
        if self._mock_data is not None:
            return self._mock_data.portfolio_snapshot(portfolio_id)
        entry = self._repo.read_latest("portfolio.log")
        decisions = _as_list(entry.get("portfolio") if entry else None)
        decisions = _filter_by_portfolio(decisions, portfolio_id)
        risk_state = None
        if decisions:
            risk_state = decisions[0].get("risk_state")
        return {
            "risk_state": risk_state,
            "decisions": decisions,
        }


class PortfolioCatalogService:
    def __init__(self, mock_data: MockDataStore | None = None) -> None:
        self._mock_data = mock_data
        self._fallback_details: list[dict] = []

    def list_portfolios(self) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.portfolios()
        if not self._fallback_details:
            self._fallback_details = _default_portfolio_details()
        return [{"id": detail["id"], "name": detail["name"]} for detail in self._fallback_details]

    def list_portfolio_details(self) -> list[dict]:
        if self._mock_data is not None:
            return self._mock_data.portfolio_details()
        if not self._fallback_details:
            self._fallback_details = _default_portfolio_details()
        return list(self._fallback_details)

    def create_portfolio(self, payload: dict) -> dict:
        if self._mock_data is not None:
            return self._mock_data.add_portfolio(
                payload.get("name", ""),
                payload.get("amount", 0.0),
                payload.get("broker", {}),
            )
        if not self._fallback_details:
            self._fallback_details = _default_portfolio_details()
        portfolio_id = _slugify(payload.get("name", "") or "portfolio")
        existing_ids = {detail["id"] for detail in self._fallback_details}
        candidate = portfolio_id
        counter = 2
        while candidate in existing_ids:
            candidate = f"{portfolio_id}-{counter}"
            counter += 1
        created = {
            "id": candidate,
            "name": payload.get("name", candidate),
            "amount": float(payload.get("amount") or 0.0),
            "broker": {
                "api_key": payload.get("broker", {}).get("api_key", ""),
                "secret": payload.get("broker", {}).get("secret", ""),
                "token": payload.get("broker", {}).get("token", ""),
            },
            "created_at": "mock",
        }
        self._fallback_details.append(created)
        return created


class BacktestService:
    def __init__(self, mock_data: MockDataStore | None = None) -> None:
        self._mock_data = mock_data

    def run(self, request: dict) -> dict:
        if self._mock_data is not None:
            return self._mock_data.backtest(request)
        return {
            "request": request,
            "metrics": {
                "total_return_pct": 0.0,
                "cagr_pct": 0.0,
                "max_drawdown_pct": 0.0,
                "win_rate_pct": 0.0,
                "trades": 0,
                "avg_hold_days": 0.0,
            },
            "equity_curve": [],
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


def _filter_by_portfolio(entries: list[dict], portfolio_id: str | None) -> list[dict]:
    if not portfolio_id:
        return entries
    filtered = []
    for entry in entries:
        entry_portfolio = entry.get("portfolio_id")
        if entry_portfolio is None or entry_portfolio == portfolio_id:
            filtered.append(entry)
    return filtered


def _slugify(raw: str) -> str:
    return "".join(ch.lower() if ch.isalnum() else "-" for ch in raw).strip("-") or "portfolio"


def _default_portfolio_details() -> list[dict]:
    return [
        {
            "id": "core",
            "name": "Core Portfolio",
            "amount": 125000.0,
            "broker": {"api_key": "core_key", "secret": "core_secret", "token": "core_token"},
            "created_at": "mock",
        },
        {
            "id": "growth",
            "name": "Growth Sleeve",
            "amount": 98000.0,
            "broker": {"api_key": "growth_key", "secret": "growth_secret", "token": "growth_token"},
            "created_at": "mock",
        },
        {
            "id": "income",
            "name": "Income Book",
            "amount": 156000.0,
            "broker": {"api_key": "income_key", "secret": "income_secret", "token": "income_token"},
            "created_at": "mock",
        },
        {
            "id": "test1",
            "name": "Test Portfolio 1",
            "amount": 50000.0,
            "broker": {"api_key": "test1_key", "secret": "test1_secret", "token": "test1_token"},
            "created_at": "mock",
        },
        {
            "id": "test2",
            "name": "Test Portfolio 2",
            "amount": 45000.0,
            "broker": {"api_key": "test2_key", "secret": "test2_secret", "token": "test2_token"},
            "created_at": "mock",
        },
    ]


__all__ = [
    "BacktestService",
    "OrderService",
    "PortfolioService",
    "PositionService",
    "RiskService",
    "SignalService",
    "TrancheService",
    "PortfolioCatalogService",
]
