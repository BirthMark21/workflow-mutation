from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class AutoBlocklistEvent(DomainEvent):
    mutation_name: str
    posterior_mean: float
    n_samples: int
    threshold: float
