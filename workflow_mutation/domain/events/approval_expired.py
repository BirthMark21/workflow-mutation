from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class ApprovalExpired(DomainEvent):
    approval_request_id: str
