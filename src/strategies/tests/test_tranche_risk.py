import sys
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from core.position.models import TrancheState
from core.risk.models import TradeDirection
from strategies.tranche_risk import calculate_risk_preserving_stop


def test_risk_preserving_stop_long() -> None:
    # Tranche-2 long: residual risk preserved with stop between S1 and E2.
    existing = (TrancheState(tranche_number=1, quantity=40, entry_price=100.0),)
    weights = (0.40, 0.25, 0.20, 0.15)
    result = calculate_risk_preserving_stop(
        existing_tranches=existing,
        tranche_weights=weights,
        max_quantity=100,
        base_stop=90.0,
        next_entry_price=110.0,
        direction=TradeDirection.LONG,
    )
    assert result is not None
    assert result.tranche_quantity == 25
    assert result.stop_price == pytest.approx(97.692307, rel=1e-6)


def test_risk_preserving_stop_short() -> None:
    # Tranche-2 short: residual risk preserved with stop between S1 and E2.
    existing = (TrancheState(tranche_number=1, quantity=40, entry_price=100.0),)
    weights = (0.40, 0.25, 0.20, 0.15)
    result = calculate_risk_preserving_stop(
        existing_tranches=existing,
        tranche_weights=weights,
        max_quantity=100,
        base_stop=110.0,
        next_entry_price=90.0,
        direction=TradeDirection.SHORT,
    )
    assert result is not None
    assert result.tranche_quantity == 25
    assert result.stop_price == pytest.approx(102.307692, rel=1e-6)


def test_risk_preserving_stop_rejects_zero_quantity() -> None:
    # Reject when weight rounds to zero quantity.
    existing = (TrancheState(tranche_number=1, quantity=1, entry_price=100.0),)
    weights = (0.40, 0.25)
    result = calculate_risk_preserving_stop(
        existing_tranches=existing,
        tranche_weights=weights,
        max_quantity=1,
        base_stop=90.0,
        next_entry_price=110.0,
        direction=TradeDirection.LONG,
    )
    assert result is None


def test_risk_preserving_stop_tranche_three_long() -> None:
    # Tranche-3 long: move stop to at least weighted-average entry (breakeven).
    existing = (
        TrancheState(tranche_number=1, quantity=40, entry_price=100.0),
        TrancheState(tranche_number=2, quantity=25, entry_price=110.0),
    )
    weights = (0.40, 0.25, 0.20, 0.15)
    result = calculate_risk_preserving_stop(
        existing_tranches=existing,
        tranche_weights=weights,
        max_quantity=100,
        base_stop=97.7,
        next_entry_price=120.0,
        direction=TradeDirection.LONG,
    )
    assert result is not None
    assert result.tranche_quantity == 20
    assert result.stop_price == pytest.approx(107.647059, rel=1e-6)


def test_risk_preserving_stop_tranche_three_keeps_better_stop() -> None:
    # Tranche-3 long: keep a better (higher) stop if already above breakeven.
    existing = (
        TrancheState(tranche_number=1, quantity=40, entry_price=100.0),
        TrancheState(tranche_number=2, quantity=25, entry_price=110.0),
    )
    weights = (0.40, 0.25, 0.20, 0.15)
    result = calculate_risk_preserving_stop(
        existing_tranches=existing,
        tranche_weights=weights,
        max_quantity=100,
        base_stop=115.0,
        next_entry_price=120.0,
        direction=TradeDirection.LONG,
    )
    assert result is not None
    assert result.stop_price == pytest.approx(115.0)


def test_risk_preserving_stop_tranche_four_profit_only() -> None:
    # Tranche-4+ long: allow only when existing stop already locks profit.
    existing = (
        TrancheState(tranche_number=1, quantity=40, entry_price=100.0),
        TrancheState(tranche_number=2, quantity=25, entry_price=110.0),
        TrancheState(tranche_number=3, quantity=20, entry_price=120.0),
    )
    weights = (0.40, 0.25, 0.20, 0.15)
    result = calculate_risk_preserving_stop(
        existing_tranches=existing,
        tranche_weights=weights,
        max_quantity=100,
        base_stop=112.0,
        next_entry_price=130.0,
        direction=TradeDirection.LONG,
    )
    assert result is not None
    assert result.tranche_quantity == 15
    assert result.stop_price == pytest.approx(112.0)


def test_risk_preserving_stop_tranche_four_rejects_without_profit_lock() -> None:
    # Tranche-4+ long: reject if stop is not beyond weighted-average entry.
    existing = (
        TrancheState(tranche_number=1, quantity=40, entry_price=100.0),
        TrancheState(tranche_number=2, quantity=25, entry_price=110.0),
        TrancheState(tranche_number=3, quantity=20, entry_price=120.0),
    )
    weights = (0.40, 0.25, 0.20, 0.15)
    result = calculate_risk_preserving_stop(
        existing_tranches=existing,
        tranche_weights=weights,
        max_quantity=100,
        base_stop=111.0,
        next_entry_price=130.0,
        direction=TradeDirection.LONG,
    )
    assert result is None


def test_risk_preserving_stop_tranche_five_profit_only() -> None:
    # Tranche-5+ long: profit-only rule holds for all later tranches.
    existing = (
        TrancheState(tranche_number=1, quantity=40, entry_price=100.0),
        TrancheState(tranche_number=2, quantity=25, entry_price=110.0),
        TrancheState(tranche_number=3, quantity=20, entry_price=120.0),
        TrancheState(tranche_number=4, quantity=15, entry_price=130.0),
    )
    weights = (0.40, 0.25, 0.20, 0.15, 0.10)
    result = calculate_risk_preserving_stop(
        existing_tranches=existing,
        tranche_weights=weights,
        max_quantity=110,
        base_stop=114.0,
        next_entry_price=140.0,
        direction=TradeDirection.LONG,
    )
    assert result is not None
    assert result.tranche_quantity == 11
    assert result.stop_price == pytest.approx(114.0)
