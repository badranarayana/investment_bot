import sys
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from core.portfolio.models import PortfolioState, PositionSnapshot, RiskState
from core.portfolio.portfolio_manager import evaluate_portfolio_state


def _build_positions(count: int) -> tuple[PositionSnapshot, ...]:
    positions = []
    for index in range(count):
        positions.append(
            PositionSnapshot(
                symbol=f"SYM{index}",
                sector=f"SECTOR{index % 2}",
                quantity=10,
                avg_entry_price=1_000.0,
                current_price=1_000.0,
            )
        )
    return tuple(positions)


def _build_state(
    *,
    capital: float = 100_000.0,
    equity: float = 100_000.0,
    equity_peak: float = 100_000.0,
    position_count: int = 0,
) -> PortfolioState:
    return PortfolioState(
        capital=capital,
        equity=equity,
        equity_peak=equity_peak,
        positions=_build_positions(position_count),
    )


def test_allows_position_when_under_limits() -> None:
    state = _build_state(position_count=2, equity=120_000.0, equity_peak=120_000.0)
    decision = evaluate_portfolio_state(state, new_position_value=5_000.0)
    assert decision.allowed is True
    assert decision.risk_state == RiskState.NORMAL


def test_rejects_when_exceeding_max_positions() -> None:
    state = _build_state(position_count=10)
    decision = evaluate_portfolio_state(state, new_position_value=1_000.0)
    assert decision.allowed is False
    assert "Maximum number of positions" in decision.reason
    assert decision.risk_state == RiskState.NORMAL


@pytest.mark.parametrize(
    ("equity", "equity_peak", "expected_state"),
    [
        (100_000.0, 100_000.0, RiskState.NORMAL),
        (94_000.0, 100_000.0, RiskState.CAUTION),
    ],
)
def test_drawdown_state_transitions(
    equity: float,
    equity_peak: float,
    expected_state: RiskState,
) -> None:
    state = _build_state(equity=equity, equity_peak=equity_peak, position_count=1)
    decision = evaluate_portfolio_state(state, new_position_value=1_000.0)
    assert decision.allowed is True
    assert decision.risk_state == expected_state


def test_rejects_new_positions_in_risk_off() -> None:
    state = _build_state(equity=85_000.0, equity_peak=100_000.0, position_count=1)
    decision = evaluate_portfolio_state(state, new_position_value=500.0)
    assert decision.allowed is False
    assert decision.risk_state == RiskState.RISK_OFF
    assert "RISK_OFF state" in decision.reason
