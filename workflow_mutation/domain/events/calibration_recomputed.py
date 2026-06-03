from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class CalibrationRecomputed(DomainEvent):
    mutation_name: str
    ece: float
    brier: float
    n_samples: int
