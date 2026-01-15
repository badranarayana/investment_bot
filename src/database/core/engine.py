"""Database engine helpers."""

from __future__ import annotations

import os

from sqlalchemy import Engine, create_engine


DEFAULT_DB_URL = "sqlite:///investment_bot.db"


def get_database_url(default: str = DEFAULT_DB_URL) -> str:
    return os.getenv("DATABASE_URL", default)


def get_engine(database_url: str | None = None, echo: bool = False) -> Engine:
    url = database_url or get_database_url()
    connect_args = {}
    if url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
    return create_engine(url, echo=echo, future=True, connect_args=connect_args)
