"""SqliteUnitOfWork — single transaction across mutations.db tables."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from types import TracebackType
from typing import Self

from workflow_mutation.application.services.unit_of_work import UnitOfWork
from workflow_mutation.infrastructure.persistence.sqlite.provenance_repository import (
    SqliteProvenanceRepository,
)


class SqliteUnitOfWork(UnitOfWork):
    """Wraps a single sqlite3 connection in BEGIN ... COMMIT semantics.

    All repositories registered here share the same connection so writes
    commit atomically. For Phase 1 we wire only ProvenanceRepository; future
    phases extend to weights, calibration, KG.
    """

    def __init__(self, *, db_path: str | Path) -> None:
        self._db_path = str(db_path)
        self._conn: sqlite3.Connection | None = None
        # Repository is built per-transaction so it writes through our conn
        self.provenance_repo: SqliteProvenanceRepository  # set in __enter__

    def __enter__(self) -> Self:
        self._conn = sqlite3.connect(self._db_path, timeout=300.0)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.execute("PRAGMA busy_timeout=300000;")
        self._conn.execute("BEGIN")
        self.provenance_repo = SqliteProvenanceRepository(self._db_path)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if self._conn is None:
            return
        try:
            if exc is None:
                self._conn.commit()
            else:
                self._conn.rollback()
        finally:
            self._conn.close()
            self._conn = None

    def commit(self) -> None:
        if self._conn:
            self._conn.commit()

    def rollback(self) -> None:
        if self._conn:
            self._conn.rollback()
