"""Performance metrics for backtests."""

from __future__ import annotations

import math
import statistics
from datetime import datetime
from typing import Dict, Iterable, List, Sequence

from .models import TradeRecord


def _calculate_years(trades: Sequence[TradeRecord], equity_curve: Sequence[float]) -> float:
    if trades:
        start = min(trade.entry_time for trade in trades)
        end = max(trade.exit_time for trade in trades)
        delta_days = (end - start).days
        if delta_days <= 0:
            return 0.0
        return delta_days / 365.0
    periods = max(len(equity_curve) - 1, 0)
    return periods / 252.0 if periods > 0 else 0.0


def _max_drawdown(equity_curve: Sequence[float]) -> float:
    peak = equity_curve[0]
    max_dd = 0.0
    for equity in equity_curve:
        if equity > peak:
            peak = equity
        drawdown = (peak - equity) / peak if peak > 0 else 0.0
        if drawdown > max_dd:
            max_dd = drawdown
    return max_dd


def calculate_metrics(trades: Sequence[TradeRecord], equity_curve: Sequence[float]) -> Dict[str, float]:
    if not equity_curve:
        raise ValueError("Equity curve is required for metrics.")
    initial_equity = equity_curve[0]
    final_equity = equity_curve[-1]
    if initial_equity <= 0:
        raise ValueError("Initial equity must be positive.")

    total_return = (final_equity - initial_equity) / initial_equity
    years = _calculate_years(trades, equity_curve)
    if years > 0 and final_equity > 0:
        cagr = (final_equity / initial_equity) ** (1 / years) - 1
    else:
        cagr = 0.0

    max_drawdown = _max_drawdown(equity_curve)

    trade_count = len(trades)
    wins = [trade for trade in trades if trade.pnl > 0]
    losses = [trade for trade in trades if trade.pnl < 0]
    win_rate = len(wins) / trade_count if trade_count else 0.0

    gross_profit = sum(trade.pnl for trade in wins)
    gross_loss = abs(sum(trade.pnl for trade in losses))
    if gross_loss == 0:
        profit_factor = float("inf") if gross_profit > 0 else 0.0
    else:
        profit_factor = gross_profit / gross_loss

    avg_win = gross_profit / len(wins) if wins else 0.0
    avg_loss = gross_loss / len(losses) if losses else 0.0
    loss_rate = 1 - win_rate if trade_count else 0.0
    expectancy = (win_rate * avg_win) - (loss_rate * avg_loss)

    r_values = [trade.r_multiple for trade in trades]
    avg_r = sum(r_values) / trade_count if trade_count else 0.0
    if trade_count >= 2:
        std_r = statistics.pstdev(r_values)
        sqn = (avg_r * math.sqrt(trade_count) / std_r) if std_r > 0 else 0.0
    else:
        sqn = 0.0

    return {
        "total_return": total_return,
        "cagr": cagr,
        "max_drawdown": max_drawdown,
        "win_rate": win_rate,
        "profit_factor": profit_factor,
        "expectancy": expectancy,
        "average_r": avg_r,
        "sqn": sqn,
    }


__all__ = ["calculate_metrics"]
