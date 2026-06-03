from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class WeightUpdated(DomainEvent):
    mutation_name: str
    alpha: float
    beta: float
    posterior_mean: float
    n_samples: int
