"""UnitOfWork — context manager wrapping multi-repository writes in one txn.

Usage:
    with unit_of_work as uow:
        ...
        uow.provenance_repo.append(...)
        uow.weights_repo.update(...)
        uow.commit()    # atomic across all repositories within the UoW

Implementations (concrete UoW classes) handle the underlying transaction
mechanics (BEGIN / COMMIT / ROLLBACK). The abstract base just defines the
contract.

For Phase 1 / v0.1, ProvenanceRepository writes are auto-commit per row; UoW
is a no-op shell that future phases will leverage when multiple repositories
need atomic writes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from workflow_mutation.application.ports.repositories.provenance_repository import (
    ProvenanceRepository,
)


class UnitOfWork(ABC):
    """Abstract Unit of Work.

    Adapters subclass and implement __enter__ / __exit__ / commit / rollback
    over whatever underlying transaction mechanism they use.
    """

    provenance_repo: ProvenanceRepository

    @abstractmethod
    def __enter__(self) -> Self: ...

    @abstractmethod
    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...

    @abstractmethod
    def commit(self) -> None: ...

    @abstractmethod
    def rollback(self) -> None: ...


class TrivialUnitOfWork(UnitOfWork):
    """Phase-1 stub: each repository commits per write; UoW is a no-op shell.

    Future phases will replace this with SqliteUnitOfWork that wraps the
    underlying connection in BEGIN ... COMMIT semantics across all repos.
    """

    def __init__(self, *, provenance_repo: ProvenanceRepository) -> None:
        self.provenance_repo = provenance_repo

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if exc is not None:
            self.rollback()

    def commit(self) -> None:
        pass  # no-op for Phase 1

    def rollback(self) -> None:
        pass  # no-op for Phase 1
