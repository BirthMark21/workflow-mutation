from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class MutationApplied(DomainEvent):
    """A mutation was successfully applied + verified.

    aggregate_id = mutation_run_id; aggregate_type = "mutation_run".
    """

    workflow_id: str
    mutation_name: str
    mutation_version: str
    diffs_count: int
    confidence_calibrated: float | None = None
