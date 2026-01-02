import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[2]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from strategies.signal import Signal, SignalConfidence, SignalDirection


def test_signal_validates_entry_zone() -> None:
    with pytest.raises(ValueError, match="entry_zone"):
        Signal(
            symbol="TEST",
            direction=SignalDirection.LONG,
            entry_zone=(1.0,),
            invalidation_price=0.9,
            confidence=SignalConfidence.MEDIUM,
            timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
            tags=["test"],
            strategy_name="strategy",
        )


def test_signal_accepts_valid_payload() -> None:
    signal = Signal(
        symbol="TEST",
        direction=SignalDirection.SHORT,
        entry_zone=(1.0, 2.0),
        invalidation_price=2.5,
        confidence=SignalConfidence.HIGH,
        timestamp=datetime(2024, 1, 1, tzinfo=timezone.utc),
        tags=["ok"],
        strategy_name="strategy",
    )
    assert signal.symbol == "TEST"
