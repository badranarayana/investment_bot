"""Configuration loader for the trade lifecycle engine."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Tuple


@dataclass(frozen=True)
class PartialExitRule:
    r_multiple: float
    exit_pct: float


@dataclass(frozen=True)
class TradeLifecycleConfig:
    move_stop_to_break_even_at_r: float
    enable_partial_exits: bool
    partial_exit_rules: Tuple[PartialExitRule, ...]
    max_partial_exits: int
    allow_trailing_stop: bool


_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "trade.yaml"


def _parse_simple_yaml(path: Path) -> Dict[str, Any]:
    """Parse the limited YAML structure required for the trade config."""

    content = path.read_text(encoding="utf-8")
    root: Dict[str, Any] = {}
    current_list_key: str | None = None
    current_item: Dict[str, Any] | None = None

    for line_number, raw_line in enumerate(content.splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        leading_spaces = len(raw_line) - len(raw_line.lstrip(" "))

        if (
            current_list_key is not None
            and current_item is not None
            and leading_spaces >= 4
            and not stripped.startswith("- ")
            and ":" in stripped
        ):
            key, value = stripped.split(":", 1)
            current_item[key.strip()] = value.strip()
            continue

        if stripped.startswith("- "):
            if current_list_key is None:
                raise ValueError(f"Unexpected list item on line {line_number}")
            item: Dict[str, Any] = {}
            remainder = stripped[2:].strip()
            if remainder:
                if ":" not in remainder:
                    raise ValueError(f"Invalid list item on line {line_number}: '{raw_line}'")
                key, value = remainder.split(":", 1)
                item[key.strip()] = value.strip()
            root.setdefault(current_list_key, []).append(item)
            current_item = item
            continue

        if ":" not in stripped:
            raise ValueError(f"Invalid config entry on line {line_number}: '{raw_line}'")

        key, raw_value = stripped.split(":", 1)
        key = key.strip()
        value = raw_value.strip()
        if not key:
            raise ValueError(f"Missing key on line {line_number}")

        if not value:
            root[key] = []
            current_list_key = key
            current_item = None
        else:
            root[key] = value
            current_list_key = None
            current_item = None

    return root


def _coerce_float(value: Any, field_name: str, *, min_value: float | None = None) -> float:
    try:
        parsed = float(str(value).strip())
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"Invalid float for '{field_name}': {value}") from exc
    if min_value is not None and parsed <= min_value:
        raise ValueError(f"'{field_name}' must be greater than {min_value}.")
    return parsed


def _coerce_pct(value: Any, field_name: str) -> float:
    parsed = _coerce_float(value, field_name, min_value=0.0)
    if parsed > 1.0:
        raise ValueError(f"'{field_name}' cannot exceed 1.0.")
    return parsed


def _coerce_int(value: Any, field_name: str, *, min_value: int = 0) -> int:
    try:
        parsed = int(str(value).strip())
    except ValueError as exc:  # pragma: no cover - defensive
        raise ValueError(f"Invalid integer for '{field_name}': {value}") from exc
    if parsed < min_value:
        raise ValueError(f"'{field_name}' must be >= {min_value}.")
    return parsed


def _coerce_bool(value: Any, field_name: str) -> bool:
    lowered = str(value).strip().lower()
    if lowered in {"true", "yes", "1"}:
        return True
    if lowered in {"false", "no", "0"}:
        return False
    raise ValueError(f"Invalid boolean for '{field_name}': {value}")


def _parse_partial_exit_rules(raw: Any) -> Tuple[PartialExitRule, ...]:
    if raw is None:
        return ()
    if not isinstance(raw, list):
        raise ValueError("partial_exit_rules must be a list.")
    rules: List[PartialExitRule] = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise ValueError("Each partial exit rule must be a mapping.")
        if "r_multiple" not in item or "exit_pct" not in item:
            raise ValueError("partial_exit_rules entries must define 'r_multiple' and 'exit_pct'.")
        r_multiple = _coerce_float(item["r_multiple"], f"partial_exit_rules[{index}].r_multiple", min_value=0.0)
        exit_pct = _coerce_pct(item["exit_pct"], f"partial_exit_rules[{index}].exit_pct")
        rules.append(PartialExitRule(r_multiple=r_multiple, exit_pct=exit_pct))
    return tuple(rules)


def _build_config(raw: Dict[str, Any]) -> TradeLifecycleConfig:
    required_fields = {
        "move_stop_to_break_even_at_r",
        "enable_partial_exits",
        "partial_exit_rules",
        "max_partial_exits",
        "allow_trailing_stop",
    }
    missing = [field for field in required_fields if field not in raw]
    if missing:
        raise ValueError(f"Missing configuration values: {', '.join(sorted(missing))}")

    move_stop_to_break_even_at_r = _coerce_float(
        raw["move_stop_to_break_even_at_r"],
        "move_stop_to_break_even_at_r",
        min_value=0.0,
    )
    enable_partial_exits = _coerce_bool(raw["enable_partial_exits"], "enable_partial_exits")
    partial_exit_rules = _parse_partial_exit_rules(raw["partial_exit_rules"])
    max_partial_exits = _coerce_int(raw["max_partial_exits"], "max_partial_exits", min_value=0)
    allow_trailing_stop = _coerce_bool(raw["allow_trailing_stop"], "allow_trailing_stop")

    if enable_partial_exits and not partial_exit_rules:
        raise ValueError("partial_exit_rules must be provided when partial exits are enabled.")

    if not enable_partial_exits:
        partial_exit_rules = ()
        max_partial_exits = 0

    if enable_partial_exits and max_partial_exits > len(partial_exit_rules):
        # Limit max partial exits to available rules to keep behavior deterministic.
        max_partial_exits = len(partial_exit_rules)

    return TradeLifecycleConfig(
        move_stop_to_break_even_at_r=move_stop_to_break_even_at_r,
        enable_partial_exits=enable_partial_exits,
        partial_exit_rules=partial_exit_rules,
        max_partial_exits=max_partial_exits,
        allow_trailing_stop=allow_trailing_stop,
    )


@lru_cache(maxsize=None)
def load_trade_config(config_path: str | Path | None = None) -> TradeLifecycleConfig:
    """Load and cache the trade lifecycle configuration."""

    path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Trade configuration file not found: {path}")
    raw_config = _parse_simple_yaml(path)
    return _build_config(raw_config)


__all__ = ["PartialExitRule", "TradeLifecycleConfig", "load_trade_config"]
