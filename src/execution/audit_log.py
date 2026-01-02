"""Append-only audit log for execution events."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Mapping


@dataclass(frozen=True)
class AuditEntry:
    timestamp: datetime
    event: str
    details: Dict[str, Any]


class AuditLog:
    def __init__(self) -> None:
        self._entries: List[AuditEntry] = []

    def record(self, event: str, details: Mapping[str, Any], timestamp: datetime) -> None:
        if not event:
            raise ValueError("Audit event name is required.")
        if not isinstance(timestamp, datetime):
            raise ValueError("Audit timestamp must be datetime.")
        self._entries.append(
            AuditEntry(
                timestamp=timestamp,
                event=event,
                details=dict(details),
            )
        )

    def entries(self) -> List[AuditEntry]:
        return list(self._entries)


__all__ = ["AuditEntry", "AuditLog"]
