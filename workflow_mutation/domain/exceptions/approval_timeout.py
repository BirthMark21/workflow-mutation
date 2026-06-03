from __future__ import annotations

from workflow_mutation.domain.exceptions.base import DomainError


class ApprovalTimeout(DomainError):
    """The approval queue did not resolve within the policy's TTL."""
