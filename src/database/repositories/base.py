"""Base repository utilities."""

from __future__ import annotations

from typing import Generic, Iterable, TypeVar

from sqlalchemy import Select, select
from sqlalchemy.orm import Session


T = TypeVar("T")


class BaseRepository(Generic[T]):
    def __init__(self, session: Session, model: type[T]) -> None:
        self._session = session
        self._model = model

    @property
    def session(self) -> Session:
        return self._session

    def add(self, entity: T) -> T:
        self._session.add(entity)
        return entity

    def get(self, entity_id: str) -> T | None:
        return self._session.get(self._model, entity_id)

    def list(
        self,
        limit: int | None = None,
        offset: int = 0,
        order_by: Iterable = (),
    ) -> list[T]:
        stmt: Select = select(self._model)
        if order_by:
            stmt = stmt.order_by(*order_by)
        if offset:
            stmt = stmt.offset(offset)
        if limit is not None:
            stmt = stmt.limit(limit)
        return list(self._session.scalars(stmt))

    def delete(self, entity: T) -> None:
        self._session.delete(entity)
