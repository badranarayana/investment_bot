"""Mock dashboard data for UI development."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
import re
from typing import Iterable


class MockDataStore:
    def __init__(self) -> None:
        self._now = datetime.now(timezone.utc)
        self._portfolio_details = _default_portfolio_details(self._now)

    def portfolios(self) -> list[dict]:
        return [
            {"id": detail["id"], "name": detail["name"]}
            for detail in self._portfolio_details
        ]

    def portfolio_details(self) -> list[dict]:
        return list(self._portfolio_details)

    def add_portfolio(self, name: str, amount: float, broker: dict) -> dict:
        trimmed = name.strip()
        portfolio_id = _slugify(trimmed or "portfolio")
        existing_ids = {detail["id"] for detail in self._portfolio_details}
        candidate = portfolio_id
        counter = 2
        while candidate in existing_ids:
            candidate = f"{portfolio_id}-{counter}"
            counter += 1
        portfolio_id = candidate
        created = {
            "id": portfolio_id,
            "name": trimmed or portfolio_id,
            "amount": amount,
            "broker": {
                "api_key": broker.get("api_key", ""),
                "secret": broker.get("secret", ""),
                "token": broker.get("token", ""),
            },
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        self._portfolio_details.append(created)
        return created

    def signals(self, portfolio_id: str | None, limit: int) -> list[dict]:
        signals = _flatten(self._signals_by_portfolio())
        return _tail(_filter_by_portfolio(signals, portfolio_id), limit)

    def positions(self, portfolio_id: str | None) -> list[dict]:
        positions = _flatten(self._positions_by_portfolio())
        return _filter_by_portfolio(positions, portfolio_id)

    def orders(self, portfolio_id: str | None, limit: int) -> list[dict]:
        orders = _flatten(self._orders_by_portfolio())
        return _tail(_filter_by_portfolio(orders, portfolio_id), limit)

    def tranches(
        self,
        portfolio_id: str | None,
        symbol: str | None,
        limit: int,
    ) -> list[dict]:
        tranches = _flatten(self._tranches_by_portfolio())
        filtered = _filter_by_portfolio(tranches, portfolio_id)
        if symbol:
            filtered = [item for item in filtered if item.get("symbol") == symbol]
        return _tail(filtered, limit)

    def risk_decisions(self, portfolio_id: str | None, limit: int) -> list[dict]:
        decisions = _flatten(self._risk_by_portfolio())
        return _tail(_filter_by_portfolio(decisions, portfolio_id), limit)

    def portfolio_snapshot(self, portfolio_id: str | None) -> dict:
        snapshots = self._portfolio_snapshots()
        if portfolio_id is None:
            return {
                "risk_state": "MIXED",
                "decisions": _flatten(snapshots),
            }
        for snapshot in snapshots:
            if snapshot.get("portfolio_id") == portfolio_id:
                return {
                    "risk_state": snapshot.get("risk_state"),
                    "decisions": [snapshot],
                }
        return {"risk_state": None, "decisions": []}

    def backtest(self, request: dict) -> dict:
        strategy = str(request.get("strategy") or "trend")
        symbol = request.get("symbol")
        start_date = _parse_date(request.get("start_date")) or (
            self._now - timedelta(days=120)
        )
        end_date = _parse_date(request.get("end_date")) or self._now
        capital = float(request.get("capital") or 100000.0)

        days = max(1, (end_date - start_date).days)
        lossy_strategies = {"mean_revert", "short", "contrarian"}
        lossy_symbols = {"NFLX", "AMC", "GME"}
        force_loss = (
            strategy in lossy_strategies
            or (symbol or "").upper() in lossy_symbols
            or request.get("portfolio_id") == "test2"
        )
        sample_returns = _SAMPLE_EQUITY_RETURNS.get(strategy)
        if sample_returns:
            if force_loss:
                sample_returns = [-abs(value) for value in sample_returns]
            points = _equity_curve_from_returns(start_date, days, capital, sample_returns)
        else:
            drift_sign = -1.0 if force_loss else 1.0
            points = _equity_curve(
                start_date, days, capital, strategy, symbol, drift_sign
            )
        total_return_pct = (points[-1]["equity"] / capital - 1.0) * 100.0
        years = days / 365.0
        if years <= 0:
            cagr_pct = total_return_pct
        else:
            cagr_pct = ((points[-1]["equity"] / capital) ** (1 / years) - 1) * 100.0
        max_drawdown_pct = min(point["drawdown_pct"] for point in points)

        seed = sum(ord(ch) for ch in strategy) + (len(symbol) if symbol else 0)
        trades = 18 + seed % 7
        win_rate_pct = 48.0 + (seed % 20)
        avg_hold_days = 5.0 + (seed % 6)

        return {
            "request": {
                "strategy": strategy,
                "symbol": symbol,
                "start_date": request.get("start_date"),
                "end_date": request.get("end_date"),
                "capital": capital,
                "portfolio_id": request.get("portfolio_id"),
            },
            "metrics": {
                "total_return_pct": total_return_pct,
                "cagr_pct": cagr_pct,
                "max_drawdown_pct": max_drawdown_pct,
                "win_rate_pct": win_rate_pct,
                "trades": trades,
                "avg_hold_days": avg_hold_days,
            },
            "equity_curve": points,
        }

    def _signals_by_portfolio(self) -> list[list[dict]]:
        base_time = self._now - timedelta(hours=4)
        return [
            [
                _signal("core", "AAPL", "LONG", (188.0, 189.5), 182.0, base_time, "trend"),
                _signal("core", "MSFT", "LONG", (410.0, 412.0), 398.0, base_time + timedelta(minutes=20), "breakout"),
            ],
            [
                _signal("growth", "TSLA", "LONG", (252.0, 256.0), 238.0, base_time + timedelta(hours=1), "momentum"),
            ],
            [
                _signal("income", "JNJ", "LONG", (152.0, 153.0), 147.5, base_time + timedelta(hours=2), "pullback"),
            ],
            [
                _signal("test1", "NVDA", "LONG", (790.0, 804.0), 760.0, base_time + timedelta(hours=3), "trend"),
                _signal("test1", "AMD", "LONG", (154.0, 158.0), 147.0, base_time + timedelta(hours=3, minutes=30), "breakout"),
            ],
            [
                _signal("test2", "NFLX", "SHORT", (608.0, 615.0), 630.0, base_time + timedelta(hours=3, minutes=40), "mean_revert"),
            ],
        ]

    def _positions_by_portfolio(self) -> list[list[dict]]:
        base_time = self._now - timedelta(hours=6)
        return [
            [
                _position("core", "AAPL", "TECH", "LONG", 188.5, 182.0, 100, 40, base_time, "OPEN"),
                _position("core", "MSFT", "TECH", "LONG", 409.0, 398.0, 80, 32, base_time + timedelta(minutes=40), "OPEN"),
            ],
            [
                _position("growth", "TSLA", "AUTO", "LONG", 252.0, 238.0, 60, 24, base_time + timedelta(hours=1), "OPEN"),
            ],
            [
                _position("income", "JNJ", "HEALTH", "LONG", 152.5, 147.5, 120, 48, base_time + timedelta(hours=2), "OPEN"),
            ],
            [
                _position("test1", "NVDA", "TECH", "LONG", 796.0, 760.0, 30, 12, base_time + timedelta(hours=3), "OPEN"),
                _position("test1", "AMD", "TECH", "LONG", 156.0, 147.0, 90, 36, base_time + timedelta(hours=3, minutes=20), "PENDING"),
            ],
            [
                _position("test2", "NFLX", "MEDIA", "SHORT", 612.0, 630.0, 50, 20, base_time + timedelta(hours=3, minutes=30), "OPEN"),
            ],
        ]

    def _tranches_by_portfolio(self) -> list[list[dict]]:
        base_time = self._now - timedelta(hours=5)
        return [
            [
                _tranche("core", "AAPL", 1, (188.0, 189.5), 182.0, base_time),
                _tranche("core", "AAPL", 2, (192.0, 193.0), 186.0, base_time + timedelta(minutes=45)),
                _tranche("core", "MSFT", 1, (408.0, 412.0), 398.0, base_time + timedelta(hours=1)),
            ],
            [
                _tranche("test1", "NVDA", 1, (790.0, 804.0), 760.0, base_time + timedelta(hours=2, minutes=20)),
                _tranche("test1", "NVDA", 2, (820.0, 826.0), 785.0, base_time + timedelta(hours=2, minutes=50)),
            ],
            [
                _tranche("test2", "NFLX", 1, (608.0, 615.0), 630.0, base_time + timedelta(hours=2, minutes=40)),
            ],
        ]

    def _orders_by_portfolio(self) -> list[list[dict]]:
        base_time = self._now - timedelta(hours=4, minutes=30)
        return [
            [
                _order("core", "AAPL", "BUY", "MARKET", 189.2, 40, "AAPL-001", base_time),
                _order("core", "MSFT", "BUY", "MARKET", 410.5, 32, "MSFT-001", base_time + timedelta(minutes=20)),
            ],
            [
                _order("growth", "TSLA", "BUY", "LIMIT", 253.5, 24, "TSLA-001", base_time + timedelta(hours=1)),
            ],
            [
                _order("test1", "NVDA", "BUY", "MARKET", 800.0, 12, "NVDA-001", base_time + timedelta(hours=2)),
                _order("test1", "AMD", "BUY", "LIMIT", 156.5, 36, "AMD-001", base_time + timedelta(hours=2, minutes=15)),
            ],
            [
                _order("test2", "NFLX", "SELL", "MARKET", 612.0, 20, "NFLX-001", base_time + timedelta(hours=2, minutes=30)),
            ],
        ]

    def _risk_by_portfolio(self) -> list[list[dict]]:
        return [
            [{"portfolio_id": "core", "approved": True, "symbol": "AAPL"}],
            [{"portfolio_id": "growth", "approved": True, "symbol": "TSLA"}],
            [{"portfolio_id": "income", "approved": True, "symbol": "JNJ"}],
            [{"portfolio_id": "test1", "approved": True, "symbol": "NVDA"}],
            [{"portfolio_id": "test2", "approved": True, "symbol": "NFLX"}],
        ]

    def _portfolio_snapshots(self) -> list[dict]:
        return [
            {"portfolio_id": "core", "risk_state": "NORMAL", "reason": "Within limits."},
            {"portfolio_id": "growth", "risk_state": "CAUTION", "reason": "Approaching cap."},
            {"portfolio_id": "income", "risk_state": "NORMAL", "reason": "Within limits."},
            {"portfolio_id": "test1", "risk_state": "NORMAL", "reason": "Mock data."},
            {"portfolio_id": "test2", "risk_state": "RISK_OFF", "reason": "Mock drawdown."},
        ]


def _signal(
    portfolio_id: str,
    symbol: str,
    direction: str,
    entry_zone: tuple[float, float],
    stop_price: float,
    timestamp: datetime,
    strategy: str,
) -> dict:
    return {
        "portfolio_id": portfolio_id,
        "symbol": symbol,
        "direction": direction,
        "entry_zone": list(entry_zone),
        "invalidation_price": stop_price,
        "confidence": "MEDIUM",
        "timestamp": timestamp.isoformat(),
        "tags": ["position_management"],
        "strategy_name": strategy,
    }


def _position(
    portfolio_id: str,
    symbol: str,
    sector: str,
    direction: str,
    entry_price: float,
    stop_price: float,
    max_quantity: int,
    initial_quantity: int,
    timestamp: datetime,
    status: str,
) -> dict:
    return {
        "portfolio_id": portfolio_id,
        "symbol": symbol,
        "sector": sector,
        "direction": direction,
        "entry_price": entry_price,
        "stop_price": stop_price,
        "max_quantity": max_quantity,
        "initial_quantity": initial_quantity,
        "timestamp": timestamp.isoformat(),
        "status": status,
    }


def _tranche(
    portfolio_id: str,
    symbol: str,
    tranche_number: int,
    entry_zone: tuple[float, float],
    stop_price: float,
    timestamp: datetime,
) -> dict:
    return {
        "portfolio_id": portfolio_id,
        "symbol": symbol,
        "tranche_number": tranche_number,
        "entry_zone": list(entry_zone),
        "stop_price": stop_price,
        "timestamp": timestamp.isoformat(),
        "strategy_name": "position_management",
    }


def _order(
    portfolio_id: str,
    symbol: str,
    side: str,
    order_type: str,
    price: float,
    quantity: int,
    tag: str,
    timestamp: datetime,
) -> dict:
    return {
        "portfolio_id": portfolio_id,
        "symbol": symbol,
        "side": side,
        "order_type": order_type,
        "price": price,
        "quantity": quantity,
        "tag": tag,
        "timestamp": timestamp.isoformat(),
    }


def _flatten(groups: Iterable[Iterable[dict]]) -> list[dict]:
    flattened: list[dict] = []
    for group in groups:
        flattened.extend(group)
    return flattened


def _filter_by_portfolio(entries: list[dict], portfolio_id: str | None) -> list[dict]:
    if not portfolio_id:
        return entries
    return [entry for entry in entries if entry.get("portfolio_id") == portfolio_id]


def _tail(entries: list[dict], limit: int) -> list[dict]:
    if limit <= 0:
        return []
    if len(entries) <= limit:
        return entries
    return entries[-limit:]


def _parse_date(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        if len(value) <= 10:
            return datetime.fromisoformat(value).replace(tzinfo=timezone.utc)
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def _equity_curve(
    start: datetime,
    days: int,
    capital: float,
    strategy: str,
    symbol: str | None,
    drift_sign: float,
) -> list[dict]:
    points: list[dict] = []
    equity = capital
    peak = capital
    seed = sum(ord(ch) for ch in strategy) + (len(symbol) if symbol else 0)
    drift = (0.0009 + (seed % 7) * 0.0001) * drift_sign
    cycles = 32
    for index in range(cycles):
        progress = index / max(1, cycles - 1)
        timestamp = start + timedelta(days=int(days * progress))
        wobble = math.sin(index / 4.0) * 0.006
        change = drift + wobble
        equity = max(0.0, equity * (1 + change))
        peak = max(peak, equity)
        drawdown_pct = ((equity / peak) - 1.0) * 100.0
        points.append(
            {
                "timestamp": timestamp.isoformat(),
                "equity": round(equity, 2),
                "drawdown_pct": round(drawdown_pct, 2),
            }
        )
    return points


def _equity_curve_from_returns(
    start: datetime,
    days: int,
    capital: float,
    returns: list[float],
) -> list[dict]:
    points: list[dict] = []
    equity = capital
    peak = capital
    steps = max(1, len(returns))
    step_days = max(1, days // steps)
    timestamp = start
    points.append(
        {
            "timestamp": timestamp.isoformat(),
            "equity": round(equity, 2),
            "drawdown_pct": 0.0,
        }
    )
    for index, change in enumerate(returns, start=1):
        timestamp = start + timedelta(days=step_days * index)
        equity = max(0.0, equity * (1 + change))
        peak = max(peak, equity)
        drawdown_pct = ((equity / peak) - 1.0) * 100.0
        points.append(
            {
                "timestamp": timestamp.isoformat(),
                "equity": round(equity, 2),
                "drawdown_pct": round(drawdown_pct, 2),
            }
        )
    return points


_SAMPLE_EQUITY_RETURNS = {
    "trend": [
        0.004,
        0.006,
        0.003,
        -0.002,
        0.005,
        0.002,
        0.004,
        -0.003,
        0.006,
        0.003,
        0.005,
        -0.001,
        0.002,
        0.004,
        0.006,
    ],
    "breakout": [
        0.012,
        -0.004,
        0.009,
        -0.006,
        0.011,
        -0.003,
        0.002,
        -0.005,
        0.013,
        -0.007,
        0.008,
        0.004,
        -0.003,
    ],
    "momentum": [
        0.006,
        0.007,
        0.005,
        -0.003,
        0.006,
        -0.002,
        0.004,
        0.005,
        -0.002,
        0.006,
        0.004,
        -0.001,
        0.005,
        0.003,
    ],
    "mean_revert": [
        -0.004,
        0.003,
        -0.006,
        0.002,
        -0.005,
        0.001,
        -0.004,
        0.002,
        -0.006,
        0.001,
        -0.004,
        0.002,
    ],
    "position_management": [
        0.005,
        -0.003,
        0.004,
        -0.002,
        0.006,
        -0.004,
        0.003,
        -0.001,
        0.005,
        -0.002,
        0.004,
        -0.003,
    ],
}


def _slugify(raw: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", raw.strip().lower()).strip("-")
    return slug or "portfolio"


def _default_portfolio_details(now: datetime) -> list[dict]:
    return [
        _portfolio_detail(
            "core",
            "Core Portfolio",
            125000.0,
            now - timedelta(days=20),
            "core_key",
            "core_secret",
            "core_token",
        ),
        _portfolio_detail(
            "growth",
            "Growth Sleeve",
            98000.0,
            now - timedelta(days=18),
            "growth_key",
            "growth_secret",
            "growth_token",
        ),
        _portfolio_detail(
            "income",
            "Income Book",
            156000.0,
            now - timedelta(days=12),
            "income_key",
            "income_secret",
            "income_token",
        ),
        _portfolio_detail(
            "test1",
            "Test Portfolio 1",
            50000.0,
            now - timedelta(days=4),
            "test1_key",
            "test1_secret",
            "test1_token",
        ),
        _portfolio_detail(
            "test2",
            "Test Portfolio 2",
            45000.0,
            now - timedelta(days=2),
            "test2_key",
            "test2_secret",
            "test2_token",
        ),
    ]


def _portfolio_detail(
    portfolio_id: str,
    name: str,
    amount: float,
    created_at: datetime,
    api_key: str,
    secret: str,
    token: str,
) -> dict:
    return {
        "id": portfolio_id,
        "name": name,
        "amount": amount,
        "broker": {
            "api_key": api_key,
            "secret": secret,
            "token": token,
        },
        "created_at": created_at.isoformat(),
    }
