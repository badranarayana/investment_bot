import sys
from pathlib import Path

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

import pytest

from core.risk.config import RiskConfig
from core.risk.models import OpenPosition, PortfolioState, TradeDirection, TradeRequest
from core.risk.risk_manager import evaluate_trade


def make_config(**overrides) -> RiskConfig:
    base = dict(
        risk_per_trade=0.01,
        max_open_risk=0.06,
        max_risk_per_symbol=0.02,
        max_open_trades=10,
        lot_size=1,
    )
    base.update(overrides)
    return RiskConfig(**base)


def make_portfolio(capital: float, positions=None) -> PortfolioState:
    positions = tuple(positions or ())
    return PortfolioState(capital=capital, open_positions=positions)


def test_valid_trade_approval():
    config = make_config()
    portfolio = make_portfolio(100_000)
    request = TradeRequest("AAPL", TradeDirection.LONG, entry_price=100.0, stop_price=95.0)

    decision = evaluate_trade(request, portfolio, config)

    assert decision.approved is True
    assert decision.reason == "Approved"
    assert decision.quantity == 200  # (100_000 * 0.01) / 5
    assert decision.portfolio_risk_pct_after == pytest.approx(0.01)
    assert decision.symbol_risk_pct_after == pytest.approx(0.01)


def test_missing_or_equal_stop_rejected():
    config = make_config()
    portfolio = make_portfolio(50_000)
    request = TradeRequest("MSFT", TradeDirection.LONG, entry_price=50.0, stop_price=50.0)

    with pytest.raises(ValueError):
        evaluate_trade(request, portfolio, config)


def test_zero_or_negative_price_rejected():
    config = make_config()
    portfolio = make_portfolio(50_000)
    request = TradeRequest("MSFT", TradeDirection.LONG, entry_price=0.0, stop_price=45.0)

    with pytest.raises(ValueError):
        evaluate_trade(request, portfolio, config)


def test_symbol_risk_breach():
    config = make_config()
    existing = OpenPosition("AAPL", quantity=300, entry_price=100.0, stop_price=95.0)
    portfolio = make_portfolio(100_000, positions=[existing])
    request = TradeRequest("AAPL", TradeDirection.LONG, entry_price=105.0, stop_price=100.0)

    decision = evaluate_trade(request, portfolio, config)

    assert decision.approved is False
    assert decision.reason == "Symbol risk limit exceeded."
    assert decision.quantity == 200
    assert decision.symbol_risk_pct_after == pytest.approx(0.025)


def test_portfolio_risk_breach():
    config = make_config()
    positions = [
        OpenPosition("AAPL", quantity=300, entry_price=100.0, stop_price=95.0),  # 1500
        OpenPosition("MSFT", quantity=400, entry_price=50.0, stop_price=45.0),  # 2000
        OpenPosition("GOOG", quantity=200, entry_price=200.0, stop_price=190.0),  # 2000
    ]
    portfolio = make_portfolio(100_000, positions=positions)
    request = TradeRequest("TSLA", TradeDirection.SHORT, entry_price=250.0, stop_price=260.0)

    decision = evaluate_trade(request, portfolio, config)

    assert decision.approved is False
    assert decision.reason == "Portfolio risk limit exceeded."
    assert decision.portfolio_risk_pct_after > config.max_open_risk


def test_trade_count_breach():
    config = make_config(max_open_trades=1)
    existing = OpenPosition("AAPL", quantity=100, entry_price=100.0, stop_price=95.0)
    portfolio = make_portfolio(50_000, positions=[existing])
    request = TradeRequest("MSFT", TradeDirection.LONG, entry_price=50.0, stop_price=45.0)

    decision = evaluate_trade(request, portfolio, config)

    assert decision.approved is False
    assert decision.reason == "Maximum open trades reached."


def test_quantity_rounding_edge_case():
    config = make_config(lot_size=5)
    portfolio = make_portfolio(100_000)
    request = TradeRequest("AAPL", TradeDirection.LONG, entry_price=100.0, stop_price=96.29)

    decision = evaluate_trade(request, portfolio, config)

    assert decision.quantity % config.lot_size == 0
    assert decision.quantity * decision.stop_distance <= decision.risk_amount


def test_quantity_too_small_rejected():
    config = make_config(lot_size=10, risk_per_trade=0.0001)
    portfolio = make_portfolio(10_000)
    request = TradeRequest("AAPL", TradeDirection.LONG, entry_price=100.0, stop_price=99.5)

    decision = evaluate_trade(request, portfolio, config)

    assert decision.approved is False
    assert decision.reason == "Calculated quantity violates minimum lot requirements."


def test_empty_portfolio_allowed():
    config = make_config()
    portfolio = PortfolioState(capital=100_000)
    request = TradeRequest("TSLA", TradeDirection.SHORT, entry_price=200.0, stop_price=190.0)

    decision = evaluate_trade(request, portfolio, config)

    assert decision.approved is True
    assert decision.quantity > 0
