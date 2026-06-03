from __future__ import annotations

from pydantic import ConfigDict

from workflow_mutation.domain.events.base import DomainEvent


class PlanBuilt(DomainEvent):
    model_config = ConfigDict(frozen=True)

    workflow_id: str
    mutation_count: int
    plan_score_total: float
