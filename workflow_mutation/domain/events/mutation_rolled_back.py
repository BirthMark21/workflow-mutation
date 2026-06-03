from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class MutationRolledBack(DomainEvent):
    """A previously-applied mutation was reversed."""

    workflow_id: str
    mutation_name: str
    provenance_entry_id: int
    rollback_reason: str
