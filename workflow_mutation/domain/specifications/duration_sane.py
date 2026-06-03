from __future__ import annotations

from workflow_mutation.domain.entities.workflow import Workflow
from workflow_mutation.domain.specifications.base import Specification


class DurationSaneSpec(Specification):
    """Holds when total observed duration didn't drop more than max_drop_pct."""

    def __init__(self, *, max_drop_pct: float = 80.0) -> None:
        self._max_drop_pct = max_drop_pct

    def is_satisfied_by(self, before: Workflow, after: Workflow) -> bool:
        bt = sum((s.duration_observed_ms or 0) for s in before.steps)
        at = sum((s.duration_observed_ms or 0) for s in after.steps)
        if bt <= 0:
            return True
        drop_pct = ((bt - at) / bt) * 100.0
        return drop_pct <= self._max_drop_pct
