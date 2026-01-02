"""Immutable configuration loader for the portfolio engine."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple


@dataclass(frozen=True)
class DrawdownLevels:
    normal: float
    caution: float
    risk_off: float


@dataclass(frozen=True)
class RiskStatePositionMultiplier:
    normal: float
    caution: float
    risk_off: float


@dataclass(frozen=True)
class PortfolioConfig:
    max_positions: int
    max_capital_usage_pct: float
    max_exposure_per_symbol: float
    max_exposure_per_sector: float
    drawdown_levels: DrawdownLevels
    risk_state_position_multiplier: RiskStatePositionMultiplier


_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "portfolio.yaml"
_REQUIRED_TOP_LEVEL_FIELDS = {
    "max_positions",
    "max_capital_usage_pct",
    "max_exposure_per_symbol",
    "max_exposure_per_sector",
    "drawdown_levels",
    "risk_state_position_multiplier",
}
_INDENT_SIZE = 2


def _parse_simple_yaml(path: Path) -> Dict[str, Any]:
    """Parse the constrained YAML structure used for portfolio config."""
    content = path.read_text(encoding="utf-8")
    root: Dict[str, Any] = {}
    stack: List[Tuple[int, Dict[str, Any]]] = [(0, root)]

    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        if indent % _INDENT_SIZE != 0:
            raise ValueError(
                f"Invalid indentation on line {line_number}; expected multiples of {_INDENT_SIZE} spaces."
            )
        while stack and indent < stack[-1][0]:
            stack.pop()
        if not stack:
            raise ValueError(f"Unexpected indentation on line {line_number}: {raw_line}")
        if ":" not in stripped:
            raise ValueError(f"Invalid config entry on line {line_number}: '{raw_line}'")
        key, raw_value = stripped.split(":", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Missing key on line {line_number}")
        value = raw_value.strip()
        current = stack[-1][1]
        if value:
            current[key] = value
        else:
            nested: Dict[str, Any] = {}
            current[key] = nested
            stack.append((indent + _INDENT_SIZE, nested))
    return root


def _coerce_positive_int(value: Any, field_name: str) -> int:
    try:
        parsed = int(str(value).strip())
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"Invalid integer for '{field_name}': {value}") from exc
    if parsed <= 0:
        raise ValueError(f"'{field_name}' must be greater than zero.")
    return parsed


def _coerce_float(
    value: Any,
    field_name: str,
    *,
    min_value: float,
    max_value: float | None = None,
    inclusive_min: bool = True,
    inclusive_max: bool = True,
) -> float:
    try:
        parsed = float(str(value).strip())
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"Invalid float for '{field_name}': {value}") from exc
    if inclusive_min:
        if parsed < min_value:
            raise ValueError(f"'{field_name}' must be >= {min_value}.")
    else:
        if parsed <= min_value:
            raise ValueError(f"'{field_name}' must be > {min_value}.")
    if max_value is not None:
        if inclusive_max:
            if parsed > max_value:
                raise ValueError(f"'{field_name}' must be <= {max_value}.")
        else:
            if parsed >= max_value:
                raise ValueError(f"'{field_name}' must be < {max_value}.")
    return parsed


def _parse_drawdown_levels(raw: Any) -> DrawdownLevels:
    if not isinstance(raw, dict):
        raise ValueError("drawdown_levels must be a mapping.")
    required = ("normal", "caution", "risk_off")
    missing = [key for key in required if key not in raw]
    if missing:
        raise ValueError(f"Missing drawdown level(s): {', '.join(missing)}")
    normal = _coerce_float(raw["normal"], "drawdown_levels.normal", min_value=0.0)
    caution = _coerce_float(raw["caution"], "drawdown_levels.caution", min_value=0.0)
    risk_off = _coerce_float(
        raw["risk_off"], "drawdown_levels.risk_off", min_value=0.0, max_value=1.0
    )
    if not (normal <= caution <= risk_off):
        raise ValueError("Drawdown levels must be non-decreasing (normal <= caution <= risk_off).")
    if risk_off <= 0:
        raise ValueError("drawdown_levels.risk_off must be greater than zero.")
    return DrawdownLevels(normal=normal, caution=caution, risk_off=risk_off)


def _parse_risk_multipliers(raw: Any) -> RiskStatePositionMultiplier:
    if not isinstance(raw, dict):
        raise ValueError("risk_state_position_multiplier must be a mapping.")
    required = ("normal", "caution", "risk_off")
    missing = [key for key in required if key not in raw]
    if missing:
        raise ValueError(f"Missing risk multiplier(s): {', '.join(missing)}")
    normal = _coerce_float(
        raw["normal"], "risk_state_position_multiplier.normal", min_value=0.0, max_value=1.0
    )
    caution = _coerce_float(
        raw["caution"], "risk_state_position_multiplier.caution", min_value=0.0, max_value=1.0
    )
    risk_off = _coerce_float(
        raw["risk_off"], "risk_state_position_multiplier.risk_off", min_value=0.0, max_value=1.0
    )
    if not (normal >= caution >= risk_off):
        raise ValueError("Risk multipliers must be non-increasing (normal >= caution >= risk_off).")
    return RiskStatePositionMultiplier(normal=normal, caution=caution, risk_off=risk_off)


def _build_config(raw_config: Dict[str, Any]) -> PortfolioConfig:
    missing = [field for field in _REQUIRED_TOP_LEVEL_FIELDS if field not in raw_config]
    if missing:
        raise ValueError(f"Missing configuration fields: {', '.join(sorted(missing))}")

    max_positions = _coerce_positive_int(raw_config["max_positions"], "max_positions")
    max_cap_usage = _coerce_float(
        raw_config["max_capital_usage_pct"],
        "max_capital_usage_pct",
        min_value=0.0,
        inclusive_min=False,
        max_value=1.0,
    )
    max_symbol_exposure = _coerce_float(
        raw_config["max_exposure_per_symbol"],
        "max_exposure_per_symbol",
        min_value=0.0,
        inclusive_min=False,
        max_value=1.0,
    )
    max_sector_exposure = _coerce_float(
        raw_config["max_exposure_per_sector"],
        "max_exposure_per_sector",
        min_value=0.0,
        inclusive_min=False,
        max_value=1.0,
    )
    if max_symbol_exposure > max_sector_exposure:
        raise ValueError("Symbol exposure cap cannot exceed sector exposure cap.")

    drawdown_levels = _parse_drawdown_levels(raw_config["drawdown_levels"])
    risk_multipliers = _parse_risk_multipliers(raw_config["risk_state_position_multiplier"])

    return PortfolioConfig(
        max_positions=max_positions,
        max_capital_usage_pct=max_cap_usage,
        max_exposure_per_symbol=max_symbol_exposure,
        max_exposure_per_sector=max_sector_exposure,
        drawdown_levels=drawdown_levels,
        risk_state_position_multiplier=risk_multipliers,
    )


@lru_cache(maxsize=None)
def load_portfolio_config(config_path: str | Path | None = None) -> PortfolioConfig:
    """Load and cache the portfolio configuration."""
    path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Portfolio configuration file not found: {path}")
    raw_config = _parse_simple_yaml(path)
    return _build_config(raw_config)


__all__ = [
    "PortfolioConfig",
    "DrawdownLevels",
    "RiskStatePositionMultiplier",
    "load_portfolio_config",
]
