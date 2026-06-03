from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class ApprovalGranted(DomainEvent):
    """An analyst approved a pending mutation."""

    approval_request_id: str
    workflow_id: str
    mutation_name: str
    approved_by: str
