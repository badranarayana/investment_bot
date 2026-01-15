"""Zerodha historical data provider for backtests."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Mapping

from data.market.data_validator import validate_candles
from data.market.models import Candle, Timeframe
from execution.adapters.zerodha_adapter import ZerodhaCredentials

try:
    from zoneinfo import ZoneInfo
except Exception:  # pragma: no cover - fallback for older runtimes
    ZoneInfo = None

_DEFAULT_INTERVALS: dict[Timeframe, str] = {
    Timeframe.INTRADAY: "minute",
    Timeframe.DAILY: "day",
    Timeframe.WEEKLY: "week",
    Timeframe.MONTHLY: "month",
}


@dataclass(frozen=True)
class ZerodhaHistoricalConfig:
    exchange: str = "NSE"
    timezone_name: str = "Asia/Kolkata"
    interval_overrides: Mapping[Timeframe, str] | None = None


class ZerodhaHistoricalDataProvider:
    def __init__(
        self,
        credentials: ZerodhaCredentials,
        config: ZerodhaHistoricalConfig | None = None,
    ) -> None:
        if not credentials.api_key or not credentials.access_token:
            raise ValueError("Zerodha API key and access token are required.")
        self._credentials = credentials
        self._config = config or ZerodhaHistoricalConfig()
        self._kite = self._build_kite()
        self._instrument_tokens: dict[str, int] | None = None
        self._timezone = _resolve_timezone(self._config.timezone_name)
        self._intervals = dict(_DEFAULT_INTERVALS)
        if self._config.interval_overrides:
            self._intervals.update(self._config.interval_overrides)

    def fetch_candles(
        self,
        symbol: str,
        timeframe: Timeframe,
        start: datetime,
        end: datetime,
        interval: str | None = None,
    ) -> list[Candle]:
        if end < start:
            raise ValueError("end must be on or after start.")
        if not isinstance(timeframe, Timeframe):
            raise ValueError("timeframe must be a Timeframe enum instance.")
        selected_interval = interval or self._intervals.get(timeframe)
        if not selected_interval:
            raise ValueError(f"Unsupported timeframe for Zerodha history: {timeframe}.")

        token = self._instrument_token(symbol)
        start_local = _ensure_timezone(start, self._timezone)
        end_local = _ensure_timezone(end, self._timezone)

        try:
            history = self._kite.historical_data(
                token,
                start_local,
                end_local,
                selected_interval,
                continuous=False,
                oi=False,
            )
        except Exception as exc:
            raise RuntimeError("Failed to fetch Zerodha historical data.") from exc

        if not history:
            raise ValueError("No historical candles returned from Zerodha.")

        normalized_symbol = _normalize_symbol(symbol)
        candles: list[Candle] = []
        for entry in history:
            timestamp = entry.get("date")
            if not isinstance(timestamp, datetime):
                continue
            timestamp = _ensure_timezone(timestamp, self._timezone)
            candles.append(
                Candle(
                    symbol=normalized_symbol,
                    timestamp=timestamp,
                    open=float(entry.get("open", 0.0)),
                    high=float(entry.get("high", 0.0)),
                    low=float(entry.get("low", 0.0)),
                    close=float(entry.get("close", 0.0)),
                    volume=float(entry.get("volume", 0.0)),
                    timeframe=timeframe,
                )
            )

        candles.sort(key=lambda candle: candle.timestamp)
        validate_candles(candles)
        return candles

    def _build_kite(self):
        try:
            from kiteconnect import KiteConnect  # type: ignore
        except Exception as exc:  # pragma: no cover - import validation
            raise ImportError("kiteconnect SDK is required for Zerodha history.") from exc

        kite = KiteConnect(api_key=self._credentials.api_key)
        kite.set_access_token(self._credentials.access_token)
        return kite

    def _instrument_token(self, symbol: str) -> int:
        normalized = _normalize_symbol(symbol)
        if not normalized:
            raise ValueError("Symbol is required for Zerodha history.")
        if self._instrument_tokens is None:
            self._instrument_tokens = self._load_instrument_tokens()
        token = self._instrument_tokens.get(normalized)
        if token is None:
            raise ValueError(
                f"Unknown symbol '{normalized}' for Zerodha exchange {self._config.exchange}."
            )
        return token

    def _load_instrument_tokens(self) -> dict[str, int]:
        instruments = self._kite.instruments(self._config.exchange)
        tokens: dict[str, int] = {}
        for instrument in instruments:
            tradingsymbol = str(instrument.get("tradingsymbol") or "").upper()
            raw_token = instrument.get("instrument_token")
            if not tradingsymbol or raw_token is None:
                continue
            try:
                tokens[tradingsymbol] = int(raw_token)
            except (TypeError, ValueError):
                continue
        return tokens


def _normalize_symbol(symbol: str) -> str:
    cleaned = symbol.strip().upper()
    if ":" in cleaned:
        return cleaned.split(":", 1)[-1]
    return cleaned


def _resolve_timezone(name: str):
    if ZoneInfo is None:
        return timezone.utc
    try:
        return ZoneInfo(name)
    except Exception:
        return timezone.utc


def _ensure_timezone(timestamp: datetime, tzinfo) -> datetime:
    if timestamp.tzinfo is None or timestamp.tzinfo.utcoffset(timestamp) is None:
        return timestamp.replace(tzinfo=tzinfo)
    return timestamp.astimezone(tzinfo)


__all__ = ["ZerodhaHistoricalDataProvider", "ZerodhaHistoricalConfig"]
