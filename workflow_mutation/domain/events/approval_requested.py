from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class ApprovalRequested(DomainEvent):
    """A medium+ risk mutation needs human approval.

    aggregate_id = approval_request_id; aggregate_type = "approval_request".
    """

    workflow_id: str
    mutation_name: str
    mutation_version: str
    risk: str
    rationale: str
