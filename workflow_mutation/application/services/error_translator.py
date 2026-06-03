"""ErrorTranslator — converts infra-level errors to domain exceptions.

Keeps domain-layer error types stable even when underlying adapters change
(SQLite ↔ Postgres etc.).
"""

from __future__ import annotations

import sqlite3
from typing import NoReturn

from workflow_mutation.domain.exceptions.base import DomainError
from workflow_mutation.domain.exceptions.workflow_not_found import WorkflowNotFound


class ErrorTranslator:
    def translate(self, exc: BaseException) -> NoReturn:
        if isinstance(exc, DomainError):
            raise exc
        if isinstance(exc, sqlite3.OperationalError):
            raise DomainError(f"persistence operational error: {exc}") from exc
        if isinstance(exc, sqlite3.IntegrityError):
            raise DomainError(f"persistence integrity error: {exc}") from exc
        if isinstance(exc, KeyError):
            raise WorkflowNotFound(str(exc)) from exc
        raise DomainError(f"unexpected error: {exc}") from exc
