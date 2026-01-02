"""Risk configuration loader."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict


@dataclass(frozen=True)
class RiskConfig:
    """Immutable configuration for the risk engine."""

    risk_per_trade: float
    max_open_risk: float
    max_risk_per_symbol: float
    max_open_trades: int
    lot_size: int


_PERCENT_FIELDS = {"risk_per_trade", "max_open_risk", "max_risk_per_symbol"}
_INT_FIELDS = {"max_open_trades", "lot_size"}
_REQUIRED_FIELDS = _PERCENT_FIELDS.union(_INT_FIELDS)
_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "risk.yaml"


def _parse_simple_yaml(path: Path) -> Dict[str, str]:
    """Parse a minimal YAML (key: value) file without external dependencies."""
    content = path.read_text(encoding="utf-8")
    config: Dict[str, str] = {}
    for line_number, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            raise ValueError(f"Invalid config entry on line {line_number}: '{line}'")
        key, value = stripped.split(":", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Missing key on line {line_number}")
        config[key] = value.strip()
    return config


def _coerce_value(key: str, raw_value: Any) -> Any:
    """Coerce raw string values coming from the YAML file."""
    if key in _INT_FIELDS:
        try:
            value = int(str(raw_value).strip())
        except ValueError as exc:  # pragma: no cover - defensive path
            raise ValueError(f"Invalid integer for '{key}': {raw_value}") from exc
        if value <= 0:
            raise ValueError(f"'{key}' must be greater than zero.")
        return value

    if key in _PERCENT_FIELDS:
        try:
            value = float(str(raw_value).strip())
        except ValueError as exc:  # pragma: no cover - defensive path
            raise ValueError(f"Invalid float for '{key}': {raw_value}") from exc
        if value <= 0 or value > 1:
            raise ValueError(f"'{key}' must be between 0 and 1 (exclusive of 0).")
        return value

    raise ValueError(f"Unexpected config field '{key}'.")


def _build_config_from_dict(raw_config: Dict[str, Any]) -> RiskConfig:
    """Validate and transform a raw config mapping into RiskConfig."""
    missing = [field for field in _REQUIRED_FIELDS if field not in raw_config]
    if missing:
        raise ValueError(f"Missing configuration values: {', '.join(sorted(missing))}")

    parsed: Dict[str, Any] = {}
    for field in sorted(_REQUIRED_FIELDS):
        parsed[field] = _coerce_value(field, raw_config[field])

    if parsed["max_risk_per_symbol"] > parsed["max_open_risk"]:
        raise ValueError("max_risk_per_symbol cannot exceed max_open_risk.")

    return RiskConfig(
        risk_per_trade=float(parsed["risk_per_trade"]),
        max_open_risk=float(parsed["max_open_risk"]),
        max_risk_per_symbol=float(parsed["max_risk_per_symbol"]),
        max_open_trades=int(parsed["max_open_trades"]),
        lot_size=int(parsed["lot_size"]),
    )


@lru_cache(maxsize=None)
def load_risk_config(config_path: str | Path | None = None) -> RiskConfig:
    """Load the risk configuration from disk once."""
    path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Risk configuration file not found: {path}")
    raw_config = _parse_simple_yaml(path)
    return _build_config_from_dict(raw_config)


__all__ = ["RiskConfig", "load_risk_config"]
