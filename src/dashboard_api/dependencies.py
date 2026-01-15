"""FastAPI dependencies for database access."""

from __future__ import annotations

from typing import Generator

import os

from fastapi import Request
from sqlalchemy.orm import Session

from database.core import Base, get_engine, get_session_factory


def init_db(app, create_all: bool | None = None) -> None:
    """Attach the session factory to the FastAPI app state."""
    engine = get_engine()
    if create_all is None:
        create_all = os.getenv("INVESTMENT_BOT_DB_CREATE_ALL", "0").lower() in {
            "1",
            "true",
            "yes",
        }
    if create_all:
        Base.metadata.create_all(engine)
    app.state.session_factory = get_session_factory(engine)


def get_db(request: Request) -> Generator[Session, None, None]:
    """Provide a SQLAlchemy session scoped to the request."""
    factory = request.app.state.session_factory
    session = factory()
    try:
        yield session
    finally:
        session.close()
