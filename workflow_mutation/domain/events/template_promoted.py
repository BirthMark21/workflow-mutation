from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class TemplatePromoted(DomainEvent):
    template_id: str
    cluster_id: str
    fitness_score: float
    members: int
