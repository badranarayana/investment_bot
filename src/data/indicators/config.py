"""Configuration loader for indicator engine defaults."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict


@dataclass(frozen=True)
class IndicatorConfig:
    atr_period: int
    adx_period: int
    rsi_period: int
    sma_period: int
    ema_period: int
    cache_enabled: bool
    cache_max_size: int


_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "indicators.yaml"
_REQUIRED_FIELDS = {
    "default_periods",
    "cache_enabled",
    "cache_max_size",
}
_PERIOD_KEYS = {"atr", "adx", "rsi", "sma", "ema"}


def _parse_simple_yaml(path: Path) -> Dict[str, Any]:
    content = path.read_text(encoding="utf-8")
    config: Dict[str, Any] = {}
    current_block: str | None = None

    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("-"):
            raise ValueError("Lists are not supported in this configuration.")
        if ":" not in stripped:
            raise ValueError(f"Invalid config line {line_number}: {raw_line}")

        key, value = stripped.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            raise ValueError(f"Missing key on line {line_number}")

        if not value:
            config[key] = {}
            current_block = key
            continue

        if current_block and key in config[current_block]:
            raise ValueError(f"Duplicate key '{key}' in block '{current_block}'.")

        if current_block and raw_line.startswith("  "):
            block = config[current_block]
            if not isinstance(block, dict):
                raise ValueError("Invalid block structure.")
            block[key] = value
        else:
            config[key] = value
            current_block = None

    return config


def _coerce_bool(value: Any, field_name: str) -> bool:
    lowered = str(value).strip().lower()
    if lowered in {"true", "1", "yes"}:
        return True
    if lowered in {"false", "0", "no"}:
        return False
    raise ValueError(f"Invalid boolean for '{field_name}': {value}")


def _coerce_int(value: Any, field_name: str, *, min_value: int = 1) -> int:
    try:
        parsed = int(str(value).strip())
    except ValueError as exc:
        raise ValueError(f"Invalid integer for '{field_name}': {value}") from exc
    if parsed < min_value:
        raise ValueError(f"'{field_name}' must be >= {min_value}.")
    return parsed


def _build_config(raw: Dict[str, Any]) -> IndicatorConfig:
    missing = [field for field in _REQUIRED_FIELDS if field not in raw]
    if missing:
        raise ValueError(f"Missing configuration values: {', '.join(sorted(missing))}")

    default_periods = raw["default_periods"]
    if not isinstance(default_periods, dict):
        raise ValueError("default_periods must be a mapping.")
    period_values = {}
    for key in _PERIOD_KEYS:
        if key not in default_periods:
            raise ValueError(f"Missing default period for '{key}'.")
        period_values[key] = _coerce_int(default_periods[key], f"default_periods.{key}")

    cache_enabled = _coerce_bool(raw["cache_enabled"], "cache_enabled")
    cache_max_size = _coerce_int(raw["cache_max_size"], "cache_max_size", min_value=1)

    return IndicatorConfig(
        atr_period=period_values["atr"],
        adx_period=period_values["adx"],
        rsi_period=period_values["rsi"],
        sma_period=period_values["sma"],
        ema_period=period_values["ema"],
        cache_enabled=cache_enabled,
        cache_max_size=cache_max_size,
    )


@lru_cache(maxsize=None)
def load_indicator_config(config_path: str | Path | None = None) -> IndicatorConfig:
    path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Indicator configuration file not found: {path}")
    raw = _parse_simple_yaml(path)
    return _build_config(raw)


__all__ = ["IndicatorConfig", "load_indicator_config"]
