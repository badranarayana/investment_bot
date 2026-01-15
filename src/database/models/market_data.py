"""Market data storage models."""

from __future__ import annotations

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column

from ..core import Base
from .enums import Timeframe


class Candle(Base):
    __tablename__ = "candles"

    symbol: Mapped[str] = mapped_column(sa.String(50), primary_key=True)
    timeframe: Mapped[Timeframe] = mapped_column(
        sa.Enum(Timeframe, name="timeframe", native_enum=False),
        primary_key=True,
    )
    timestamp: Mapped[sa.DateTime] = mapped_column(sa.DateTime(timezone=True), primary_key=True)
    open: Mapped[float] = mapped_column(sa.Float, nullable=False)
    high: Mapped[float] = mapped_column(sa.Float, nullable=False)
    low: Mapped[float] = mapped_column(sa.Float, nullable=False)
    close: Mapped[float] = mapped_column(sa.Float, nullable=False)
    volume: Mapped[float] = mapped_column(sa.Float, nullable=False)
    source: Mapped[str] = mapped_column(sa.String(50), primary_key=True)
