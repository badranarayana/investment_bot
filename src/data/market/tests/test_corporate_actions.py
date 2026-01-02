import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

PROJECT_SRC = Path(__file__).resolve().parents[3]
if str(PROJECT_SRC) not in sys.path:
    sys.path.insert(0, str(PROJECT_SRC))

from data.market.corporate_actions import (
    CorporateAction,
    CorporateActionType,
    apply_corporate_actions,
)
from data.market.models import Candle, Timeframe


def _candle(day: int, open_price: float, volume: float) -> Candle:
    return Candle(
        symbol="NFLX",
        timestamp=datetime(2024, 1, day, tzinfo=timezone.utc),
        open=open_price,
        high=open_price + 2,
        low=open_price - 2,
        close=open_price + 1,
        volume=volume,
        timeframe=Timeframe.DAILY,
    )


def test_apply_stock_split_and_dividend() -> None:
    candles = [_candle(1, 100, 1_000), _candle(3, 120, 1_200)]
    actions = [
        CorporateAction(
            action_type=CorporateActionType.STOCK_SPLIT,
            effective_date=datetime(2024, 1, 2, tzinfo=timezone.utc),
            value=2.0,
        ),
        CorporateAction(
            action_type=CorporateActionType.DIVIDEND,
            effective_date=datetime(2024, 1, 4, tzinfo=timezone.utc),
            value=1.0,
        ),
    ]
    adjusted = apply_corporate_actions(candles, actions)
    first = adjusted[0]
    assert pytest.approx(first.open) == 49.0  # (100 / 2) - 1 dividend
    assert pytest.approx(first.volume) == 2_000  # split doubles volume
    second = adjusted[1]
    assert pytest.approx(second.open) == 119.0  # only dividend applies
    assert second.volume == 1_200
