from __future__ import annotations

from workflow_mutation.domain.exceptions.base import DomainError


class MutationConflict(DomainError):
    """Two or more mutations target overlapping sites and cannot coexist."""
