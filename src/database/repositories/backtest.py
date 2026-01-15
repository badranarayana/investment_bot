"""Backtest repositories."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from ..models import Backtest, BacktestEquityPoint, BacktestMetrics


def _parse_datetime(value: object) -> datetime | None:
    if isinstance(value, datetime):
        return value
    if isinstance(value, str) and value:
        try:
            return datetime.fromisoformat(value)
        except ValueError:
            return None
    return None


class BacktestRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def save_result(self, request: dict, result: dict) -> Backtest:
        payload = result.get("request", request)
        backtest = Backtest(
            portfolio_id=payload.get("portfolio_id"),
            strategy=payload.get("strategy") or "unknown",
            symbol=payload.get("symbol"),
            timeframe=payload.get("timeframe"),
            data_source=payload.get("data_source"),
            start_date=_parse_datetime(payload.get("start_date")),
            end_date=_parse_datetime(payload.get("end_date")),
            capital=float(payload.get("capital") or 0.0),
            request_json=payload,
        )
        metrics = result.get("metrics") or {}
        backtest.metrics = BacktestMetrics(
            total_return_pct=float(metrics.get("total_return_pct") or 0.0),
            cagr_pct=float(metrics.get("cagr_pct") or 0.0),
            max_drawdown_pct=float(metrics.get("max_drawdown_pct") or 0.0),
            win_rate_pct=float(metrics.get("win_rate_pct") or 0.0),
            trades=int(metrics.get("trades") or 0),
            avg_hold_days=float(metrics.get("avg_hold_days") or 0.0),
        )

        for index, point in enumerate(result.get("equity_curve") or []):
            backtest.equity_points.append(
                BacktestEquityPoint(
                    timestamp=_parse_datetime(point.get("timestamp")),
                    equity=float(point.get("equity") or 0.0),
                    drawdown_pct=float(point.get("drawdown_pct") or 0.0),
                    point_index=index,
                )
            )

        self._session.add(backtest)
        return backtest
