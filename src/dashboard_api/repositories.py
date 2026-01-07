"""Repository interfaces and log-backed implementations."""

from __future__ import annotations

from collections import deque
import json
from pathlib import Path
from typing import Iterable, Protocol


class LogRepository(Protocol):
    def read_entries(self, log_name: str, limit: int | None = None) -> list[dict]:
        """Return parsed log entries ordered oldest -> newest."""

    def read_latest(self, log_name: str) -> dict | None:
        """Return the most recent log entry if it exists."""


class FileLogRepository:
    def __init__(self, base_dir: Path) -> None:
        self._base_dir = Path(base_dir)

    def read_entries(self, log_name: str, limit: int | None = None) -> list[dict]:
        path = self._base_dir / log_name
        if not path.exists():
            return []
        if limit is None:
            lines = path.read_text(encoding="utf-8").splitlines()
        else:
            buffer: deque[str] = deque(maxlen=limit)
            with path.open("r", encoding="utf-8") as handle:
                for line in handle:
                    buffer.append(line.rstrip("\n"))
            lines = list(buffer)
        return _parse_lines(lines)

    def read_latest(self, log_name: str) -> dict | None:
        entries = self.read_entries(log_name, limit=1)
        return entries[0] if entries else None


def _parse_lines(lines: Iterable[str]) -> list[dict]:
    entries: list[dict] = []
    for line in lines:
        if not line:
            continue
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict):
            entries.append(payload)
    return entries


__all__ = ["FileLogRepository", "LogRepository"]
