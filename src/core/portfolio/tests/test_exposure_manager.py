import sys
from pathlib import Path

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from core.portfolio.exposure_manager import (
    check_sector_exposure,
    check_symbol_exposure,
)
from core.portfolio.models import PortfolioState, PositionSnapshot


def _portfolio_state(*positions: PositionSnapshot) -> PortfolioState:
    return PortfolioState(
        capital=100_000.0,
        equity=100_000.0,
        equity_peak=100_000.0,
        positions=positions,
    )


def test_symbol_exposure_breach_rejects() -> None:
    positions = (
        PositionSnapshot(
            symbol="AAPL",
            sector="TECH",
            quantity=200,
            avg_entry_price=100.0,
            current_price=100.0,
        ),
    )
    state = _portfolio_state(*positions)
    assert check_symbol_exposure(state, "AAPL", new_position_value=5_000.0) is False


def test_sector_exposure_breach_rejects() -> None:
    positions = (
        PositionSnapshot(
            symbol="MSFT",
            sector="TECH",
            quantity=150,
            avg_entry_price=120.0,
            current_price=120.0,
        ),
        PositionSnapshot(
            symbol="AAPL",
            sector="TECH",
            quantity=150,
            avg_entry_price=110.0,
            current_price=110.0,
        ),
    )
    state = _portfolio_state(*positions)
    assert check_sector_exposure(state, "TECH", new_position_value=10_000.0) is False


def test_valid_exposure_pass() -> None:
    positions = (
        PositionSnapshot(
            symbol="GOOGL",
            sector="TECH",
            quantity=100,
            avg_entry_price=90.0,
            current_price=90.0,
        ),
    )
    state = _portfolio_state(*positions)
    assert check_symbol_exposure(state, "GOOGL", new_position_value=5_000.0) is True
    assert check_sector_exposure(state, "TECH", new_position_value=5_000.0) is True
