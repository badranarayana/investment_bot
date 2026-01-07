"""Configuration for the dashboard API."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class AppConfig:
    log_dir: Path


def load_config() -> AppConfig:
    override = os.getenv("INVESTMENT_BOT_LOG_DIR")
    if override:
        return AppConfig(log_dir=Path(override))
    default_root = Path(__file__).resolve().parents[3]
    return AppConfig(log_dir=default_root / "logs")


__all__ = ["AppConfig", "load_config"]
