from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class AnomalyFlagged(DomainEvent):
    workflow_id: str
    role: str
    z_score: float
    reason: str
