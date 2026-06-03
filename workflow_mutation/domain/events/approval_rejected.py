from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class ApprovalRejected(DomainEvent):
    approval_request_id: str
    rejected_by: str
    reason: str
