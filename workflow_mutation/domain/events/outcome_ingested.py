from __future__ import annotations

from workflow_mutation.domain.events.base import DomainEvent


class OutcomeIngested(DomainEvent):
    mutation_run_id: str
    success_rate: float
    step_delta: int
    raw_signal: dict[str, float | int | str] = {}
