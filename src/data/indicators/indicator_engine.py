"""Indicator engine orchestrating indicator calculations and caching."""

from __future__ import annotations

from collections import OrderedDict
from typing import Dict, Iterable, List, Mapping, MutableMapping, Sequence, Tuple

from data.market.models import Candle

from .config import IndicatorConfig, load_indicator_config
from .indicators.adx import compute_adx
from .indicators.atr import compute_atr
from .indicators.moving_average import compute_ema, compute_sma
from .indicators.psar import compute_psar
from .indicators.rsi import compute_rsi


IndicatorResult = Dict[str, List[float | None]]


class IndicatorEngine:
    def __init__(self, config: IndicatorConfig | None = None) -> None:
        self._config = config or load_indicator_config()
        self._cache: "OrderedDict[Tuple, IndicatorResult]" = OrderedDict()

    @staticmethod
    def _validate_candles(candles: Sequence[Candle]) -> None:
        for idx in range(1, len(candles)):
            if candles[idx].timestamp <= candles[idx - 1].timestamp:
                raise ValueError("Candles must be strictly increasing by timestamp.")

    @staticmethod
    def _serialize_candles(candles: Sequence[Candle]) -> Tuple[Tuple, ...]:
        return tuple(
            (
                candle.symbol,
                candle.timestamp.isoformat(),
                candle.open,
                candle.high,
                candle.low,
                candle.close,
                candle.volume,
                candle.timeframe.value,
            )
            for candle in candles
        )

    def _build_cache_key(
        self,
        candles: Sequence[Candle],
        indicator_name: str,
        params: Mapping[str, object],
    ) -> Tuple:
        serialized_params = tuple(sorted(params.items()))
        serialized_candles = self._serialize_candles(candles)
        return (indicator_name, serialized_params, serialized_candles)

    def _from_cache(self, key: Tuple) -> IndicatorResult | None:
        if not self._config.cache_enabled:
            return None
        cached = self._cache.get(key)
        if cached is None:
            return None
        self._cache.move_to_end(key)
        return {name: values[:] for name, values in cached.items()}

    def _store_cache(self, key: Tuple, value: IndicatorResult) -> None:
        if not self._config.cache_enabled:
            return
        self._cache[key] = {name: values[:] for name, values in value.items()}
        self._cache.move_to_end(key)
        while len(self._cache) > self._config.cache_max_size:
            self._cache.popitem(last=False)

    def _atr(self, candles: Sequence[Candle], params: Mapping[str, object]) -> IndicatorResult:
        period = int(params.get("period", self._config.atr_period))
        return {"atr": compute_atr(candles, period=period)}

    def _adx(self, candles: Sequence[Candle], params: Mapping[str, object]) -> IndicatorResult:
        period = int(params.get("period", self._config.adx_period))
        return compute_adx(candles, period=period)

    def _rsi(self, candles: Sequence[Candle], params: Mapping[str, object]) -> IndicatorResult:
        period = int(params.get("period", self._config.rsi_period))
        return {"rsi": compute_rsi(candles, period=period)}

    def _psar(self, candles: Sequence[Candle], params: Mapping[str, object]) -> IndicatorResult:
        af = float(params.get("af", 0.02))
        max_af = float(params.get("max_af", 0.2))
        values = compute_psar(candles, af=af, max_af=max_af)
        return {"psar": values}

    def _sma(self, candles: Sequence[Candle], params: Mapping[str, object]) -> IndicatorResult:
        period = int(params.get("period", self._config.sma_period))
        return {"sma": compute_sma(candles, period=period)}

    def _ema(self, candles: Sequence[Candle], params: Mapping[str, object]) -> IndicatorResult:
        period = int(params.get("period", self._config.ema_period))
        return {"ema": compute_ema(candles, period=period)}

    _HANDLERS = {
        "atr": _atr,
        "adx": _adx,
        "rsi": _rsi,
        "psar": _psar,
        "sma": _sma,
        "ema": _ema,
    }

    def get_indicator(
        self,
        candles: Sequence[Candle],
        indicator_name: str,
        params: Mapping[str, object] | None = None,
    ) -> IndicatorResult:
        if params is None:
            params = {}
        normalized_name = indicator_name.lower()
        handler = self._HANDLERS.get(normalized_name)
        if handler is None:
            raise ValueError(f"Unknown indicator: {indicator_name}")
        self._validate_candles(candles)
        cache_key = self._build_cache_key(candles, normalized_name, params)
        cached = self._from_cache(cache_key)
        if cached is not None:
            return cached
        result = handler(self, candles, params)
        for values in result.values():
            if len(values) != len(candles):
                raise ValueError("Indicator output length mismatch.")
        self._store_cache(cache_key, result)
        return {name: vals[:] for name, vals in result.items()}


_DEFAULT_ENGINE = IndicatorEngine()


def get_indicator(
    candles: Sequence[Candle],
    indicator_name: str,
    params: Mapping[str, object] | None = None,
) -> IndicatorResult:
    return _DEFAULT_ENGINE.get_indicator(candles, indicator_name, params)


__all__ = ["IndicatorEngine", "get_indicator"]
