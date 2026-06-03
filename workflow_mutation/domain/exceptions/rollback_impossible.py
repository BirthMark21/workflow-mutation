from __future__ import annotations

from workflow_mutation.domain.exceptions.base import DomainError


class RollbackImpossible(DomainError):
    """The provenance entry cannot be rolled back.

    Reasons include: entry too old (past 90d retention), chain integrity broken,
    or downstream artifacts already consumed.
    """
