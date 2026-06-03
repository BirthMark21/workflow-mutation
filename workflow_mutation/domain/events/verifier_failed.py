from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class VerifierFailed(DomainEvent):
    """Verifier rejected a mutation (tier 1 or tier 2)."""

    workflow_id: str
    mutation_name: str
    tier: int  # 1 or 2
    failure_reasons: tuple[str, ...] = ()
