"""Configuration loader for the execution engine."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict


@dataclass(frozen=True)
class PaperConfig:
    slippage_pct: float
    commission_pct: float


@dataclass(frozen=True)
class LiveConfig:
    require_exchange_ack: bool
    require_fill_confirmation: bool


@dataclass(frozen=True)
class ExecutionConfig:
    mode: str
    order_timeout_seconds: int
    max_retries: int
    paper: PaperConfig
    live: LiveConfig


_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[1] / "config" / "execution.yaml"
_REQUIRED_FIELDS = {"mode", "order_timeout_seconds", "max_retries", "paper", "live"}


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

        if current_block and raw_line.startswith("  "):
            block = config.get(current_block)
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


def _coerce_int(value: Any, field_name: str, *, min_value: int = 0) -> int:
    try:
        parsed = int(str(value).strip())
    except ValueError as exc:
        raise ValueError(f"Invalid integer for '{field_name}': {value}") from exc
    if parsed < min_value:
        raise ValueError(f"'{field_name}' must be >= {min_value}.")
    return parsed


def _coerce_float(value: Any, field_name: str, *, min_value: float = 0.0) -> float:
    try:
        parsed = float(str(value).strip())
    except ValueError as exc:
        raise ValueError(f"Invalid float for '{field_name}': {value}") from exc
    if parsed < min_value:
        raise ValueError(f"'{field_name}' must be >= {min_value}.")
    return parsed


def _build_config(raw: Dict[str, Any]) -> ExecutionConfig:
    missing = [field for field in _REQUIRED_FIELDS if field not in raw]
    if missing:
        raise ValueError(f"Missing configuration values: {', '.join(sorted(missing))}")

    mode = str(raw["mode"]).strip().upper()
    if mode not in {"PAPER", "LIVE"}:
        raise ValueError("mode must be PAPER or LIVE.")

    order_timeout_seconds = _coerce_int(raw["order_timeout_seconds"], "order_timeout_seconds", min_value=1)
    max_retries = _coerce_int(raw["max_retries"], "max_retries", min_value=0)

    paper_raw = raw["paper"]
    if not isinstance(paper_raw, dict):
        raise ValueError("paper configuration must be a mapping.")
    paper = PaperConfig(
        slippage_pct=_coerce_float(paper_raw.get("slippage_pct"), "paper.slippage_pct", min_value=0.0),
        commission_pct=_coerce_float(paper_raw.get("commission_pct"), "paper.commission_pct", min_value=0.0),
    )

    live_raw = raw["live"]
    if not isinstance(live_raw, dict):
        raise ValueError("live configuration must be a mapping.")
    live = LiveConfig(
        require_exchange_ack=_coerce_bool(live_raw.get("require_exchange_ack"), "live.require_exchange_ack"),
        require_fill_confirmation=_coerce_bool(
            live_raw.get("require_fill_confirmation"), "live.require_fill_confirmation"
        ),
    )

    return ExecutionConfig(
        mode=mode,
        order_timeout_seconds=order_timeout_seconds,
        max_retries=max_retries,
        paper=paper,
        live=live,
    )


@lru_cache(maxsize=None)
def load_execution_config(config_path: str | Path | None = None) -> ExecutionConfig:
    path = Path(config_path) if config_path else _DEFAULT_CONFIG_PATH
    if not path.is_file():
        raise FileNotFoundError(f"Execution configuration file not found: {path}")
    raw = _parse_simple_yaml(path)
    return _build_config(raw)


__all__ = ["ExecutionConfig", "PaperConfig", "LiveConfig", "load_execution_config"]
