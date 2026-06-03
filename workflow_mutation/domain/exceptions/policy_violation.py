from __future__ import annotations

from workflow_mutation.domain.exceptions.base import DomainError


class PolicyViolation(DomainError):
    """The mutation cannot proceed under the given policy.

    Raised when, e.g., every available mutation is blocklisted, or the
    requested risk level exceeds policy.max_risk.
    """
