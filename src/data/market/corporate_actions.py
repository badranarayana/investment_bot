"""Corporate action adjustments for candles."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Iterable, List, Sequence

from .models import Candle


class CorporateActionType(str, Enum):
    STOCK_SPLIT = "STOCK_SPLIT"
    BONUS_ISSUE = "BONUS_ISSUE"
    DIVIDEND = "DIVIDEND"


@dataclass(frozen=True)
class CorporateAction:
    action_type: CorporateActionType
    effective_date: datetime
    value: float

    def __post_init__(self) -> None:
        if self.effective_date.tzinfo is None:
            raise ValueError("Corporate action effective_date must be timezone-aware.")
        if self.value <= 0:
            raise ValueError("Corporate action value must be positive.")


def _apply_split_or_bonus(price_values: List[float], volume: float, ratio: float) -> tuple[List[float], float]:
    adjusted_prices = [value / ratio for value in price_values]
    adjusted_volume = volume * ratio
    return adjusted_prices, adjusted_volume


def _apply_dividend(price_values: List[float], amount: float) -> List[float]:
    adjusted = [value - amount for value in price_values]
    if any(value <= 0 for value in adjusted):
        raise ValueError("Dividend adjustment produced non-positive price.")
    return adjusted


def apply_corporate_actions(
    candles: Sequence[Candle],
    actions: Sequence[CorporateAction],
) -> List[Candle]:
    """Return adjusted candles without mutating the originals."""

    if not actions:
        return list(candles)

    ordered_actions = sorted(actions, key=lambda action: action.effective_date)
    adjusted_candles: List[Candle] = []

    for candle in candles:
        open_price, high_price, low_price, close_price = candle.open, candle.high, candle.low, candle.close
        volume = candle.volume
        for action in ordered_actions:
            if candle.timestamp >= action.effective_date:
                continue
            if action.action_type in (CorporateActionType.STOCK_SPLIT, CorporateActionType.BONUS_ISSUE):
                (open_price, high_price, low_price, close_price), volume = _apply_split_or_bonus(
                    [open_price, high_price, low_price, close_price],
                    volume,
                    action.value,
                )
            elif action.action_type == CorporateActionType.DIVIDEND:
                open_price, high_price, low_price, close_price = _apply_dividend(
                    [open_price, high_price, low_price, close_price],
                    action.value,
                )
            else:  # pragma: no cover - defensive
                raise ValueError(f"Unsupported corporate action: {action.action_type}")
        adjusted_candles.append(
            Candle(
                symbol=candle.symbol,
                timestamp=candle.timestamp,
                open=open_price,
                high=high_price,
                low=low_price,
                close=close_price,
                volume=volume,
                timeframe=candle.timeframe,
            )
        )
    return adjusted_candles


__all__ = ["CorporateActionType", "CorporateAction", "apply_corporate_actions"]
