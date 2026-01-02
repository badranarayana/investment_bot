"""Configuration loader for the position sizing and tranche engine."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple


@dataclass(frozen=True)
class PositionConfig:
    """Immutable configuration for tranche sizing rules."""

    initial_tranche_pct: float
    max_tranches: int
    tranche_sequence: Tuple[float, ...]
    break_even_after_tranche: int


_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "position.yaml"
_FLOAT_FIELDS = {"initial_tranche_pct"}
_INT_FIELDS = {"max_tranches", "break_even_after_tranche"}
_REQUIRED_FIELDS = _FLOAT_FIELDS.union(_INT_FIELDS).union({"tranche_sequence"})


def _parse_simple_yaml(path: Path) -> Dict[str, Any]:
    """Parse the constrained YAML structure used for position config."""
    content = path.read_text(encoding="utf-8")
    config: Dict[str, Any] = {}
    current_list_key: str | None = None
    for line_number, line in enumerate(content.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if stripped.startswith("- "):
            if current_list_key is None:
                raise ValueError(f"Unexpected list item on line {line_number}")
            value = stripped[2:].strip()
            if not value:
                raise ValueError(f"Empty list value for '{current_list_key}' on line {line_number}")
            config.setdefault(current_list_key, []).append(value)
            continue
        if ":" not in stripped:
            raise ValueError(f"Invalid config entry on line {line_number}: '{line}'")
        key, raw_value = stripped.split(":", 1)
        key = key.strip()
        if not key:
            raise ValueError(f"Missing key on line {line_number}")
        value = raw_value.strip()
        if value:
            config[key] = value
            current_list_key = None
        else:
            current_list_key = key
            config[key] = []
    return config


def _coerce_float(value: Any, field_name: str) -> float:
    try:
        result = float(str(value).strip())
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"Invalid float for '{field_name}': {value}") from exc
    if result <= 0 or result > 1:
        raise ValueError(f"'{field_name}' must be between 0 and 1 (exclusive of 0).")
    return result


def _coerce_int(value: Any, field_name: str) -> int:
    try:
        result = int(str(value).strip())
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"Invalid integer for '{field_name}': {value}") from exc
    if result <= 0:
        raise ValueError(f"'{field_name}' must be greater than zero.")
    return result


def _parse_tranche_sequence(raw_sequence: Sequence[Any]) -> Tuple[float, ...]:
    if not isinstance(raw_sequence, Sequence) or isinstance(raw_sequence, (str, bytes)):
        raise ValueError("tranche_sequence must be a sequence of floats.")
    parsed: List[float] = []
    for index, value in enumerate(raw_sequence, start=1):
        try:
            pct = float(str(value).strip())
        except ValueError as exc:  # pragma: no cover - defensive
            raise ValueError(f"Invalid tranche percentage at index {index}: {value}") from exc
        if pct <= 0 or pct > 1:
            raise ValueError("All tranche percentages must be between 0 and 1.")
        parsed.append(pct)
    if not parsed:
        raise ValueError("tranche_sequence must include at least one tranche.")
    total = sum(parsed)
    if abs(total - 1.0) > 1e-9:
        raise ValueError("tranche_sequence percentages must sum to 1.0.")
    return tuple(parsed)


def _build_config_from_dict(raw_config: Dict[str, Any]) -> PositionConfig:
    missing = [field for field in _REQUIRED_FIELDS if field not in raw_config]
    if missing:
        raise ValueError(f"Missing configuration values: {', '.join(sorted(missing))}")

    parsed_floats = {
        field: _coerce_float(raw_config[field], field) for field in _FLOAT_FIELDS
    }
    parsed_ints = {field: _coerce_int(raw_config[field], field) for field in _INT_FIELDS}
    raw_sequence = raw_config["tranche_sequence"]
    tranche_sequence = _parse_tranche_sequence(raw_sequence)

    max_tranches = parsed_ints["max_tranches"]
    if len(tranche_sequence) != max_tranches:
        raise ValueError("Length of tranche_sequence must equal max_tranches.")

    break_even_after = parsed_ints["break_even_after_tranche"]
    if break_even_after > max_tranches:
        raise ValueError("break_even_after_tranche cannot exceed max_tranches.")

    initial_pct = parsed_floats["initial_tranche_pct"]
    return PositionConfig(
        initial_tranche_pct=initial_pct,
        max_tranches=max_tranches,
        tranche_sequence=tranche_sequence,
        break_even_after_tranche=break_even_after,
    )


@lru_cache(maxsize=None)
def load_position_config(config_path: str | Path | None = None) -> PositionConfig:
    """Load and cache the position configuration."""
    path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Position configuration file not found: {path}")
    raw_config = _parse_simple_yaml(path)
    return _build_config_from_dict(raw_config)


__all__ = ["PositionConfig", "load_position_config"]
