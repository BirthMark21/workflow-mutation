"""TransactionManager — convenience wrapper around the UnitOfWork port."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

from workflow_mutation.application.services.unit_of_work import UnitOfWork


class TransactionManager:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    @contextmanager
    def begin(self) -> Iterator[UnitOfWork]:
        with self._uow as uow:
            try:
                yield uow
                uow.commit()
            except Exception:
                uow.rollback()
                raise
