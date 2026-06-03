"""ConfidenceProtectedSpec — no high-confidence step removed by safe mutation."""

from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.base import Specification


class ConfidenceProtectedSpec(Specification):
    def __init__(self, *, threshold: float = 0.9) -> None:
        self._threshold = threshold

    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        after_ids = {s.id for s in after.steps}
        for s in before.steps:
            if s.id not in after_ids and (s.confidence or 0.0) >= self._threshold:
                return False
        return True
