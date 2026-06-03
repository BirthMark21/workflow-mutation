from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class WorkflowLoaded(DomainEvent):
    """A workflow was loaded from the source repository.

    aggregate_id = workflow_id; aggregate_type = "workflow".
    """

    source_pdd_id: str | None = None
    step_count: int = 0
