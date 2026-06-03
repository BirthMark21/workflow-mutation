from __future__ import annotations

from workflow_mutation.domain.exceptions.base import DomainError


class WorkflowNotFound(DomainError):
    """Raised when a requested workflow_id does not exist in the source repository."""

    def __init__(self, workflow_id: str) -> None:
        self.workflow_id = workflow_id
        super().__init__(f"workflow not found: {workflow_id!r}")
