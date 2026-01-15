"""Configuration for the dashboard API."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os


@dataclass(frozen=True)
class AppConfig:
    log_dir: Path
    use_mock_data: bool
    use_database: bool


def load_config() -> AppConfig:
    override = os.getenv("INVESTMENT_BOT_LOG_DIR")
    use_mock = os.getenv("INVESTMENT_BOT_USE_MOCKS", "1").lower() not in {"0", "false", "no"}
    use_db = True #os.getenv("INVESTMENT_BOT_USE_DB", "0").lower() in {"1", "true", "yes"}
    if override:
        return AppConfig(log_dir=Path(override), use_mock_data=use_mock, use_database=use_db)
    default_root = Path(__file__).resolve().parents[3]
    return AppConfig(log_dir=default_root / "logs", use_mock_data=use_mock, use_database=use_db)


__all__ = ["AppConfig", "load_config"]
