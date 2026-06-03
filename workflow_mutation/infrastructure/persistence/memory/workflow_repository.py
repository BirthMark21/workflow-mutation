"""InMemoryWorkflowRepository — dict-backed implementation for tests + dev.

Implements application.ports.repositories.WorkflowRepository.
"""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.exceptions.workflow_not_found import WorkflowNotFound


class InMemoryWorkflowRepository:
    def __init__(self, workflows: dict[str, Workflow] | None = None) -> None:
        self._store: dict[str, Workflow] = dict(workflows or {})

    def add(self, workflow: Workflow) -> None:
        """Test helper — register a workflow under its id."""
        self._store[workflow.id] = workflow

    def get(self, workflow_id: str) -> Workflow:
        if workflow_id not in self._store:
            raise WorkflowNotFound(workflow_id)
        return self._store[workflow_id]

    def exists(self, workflow_id: str) -> bool:
        return workflow_id in self._store

    def list_ids(self, *, limit: int | None = None) -> list[str]:
        ids = list(self._store.keys())
        return ids[:limit] if limit is not None else ids
