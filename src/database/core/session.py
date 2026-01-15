"""Session factory helpers."""

from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker

from .engine import get_engine


def get_session_factory(engine=None) -> sessionmaker[Session]:
    engine = engine or get_engine()
    return sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True,
    )
