"""WorkflowRepository port — read-only access to workflows in a source store.

Implementations MUST be read-only with respect to their backing store
(e.g., `PRAGMA query_only=ON` on every SQLite connection).

Adapters:
- infrastructure.persistence.sqlite.SqliteWorkflowRepository
- infrastructure.persistence.memory.InMemoryWorkflowRepository
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from workflow_mutation.domain.entities.workflow import Workflow


@runtime_checkable
class WorkflowRepository(Protocol):
    def get(self, workflow_id: str) -> Workflow:
        """Load one workflow by id.

        Raises:
            WorkflowNotFound: if workflow_id doesn't exist in the source store
        """
        ...

    def exists(self, workflow_id: str) -> bool:
        """Cheap existence check (no full IR construction)."""
        ...

    def list_ids(self, *, limit: int | None = None) -> list[str]:
        """List available workflow IDs in the source store."""
        ...
